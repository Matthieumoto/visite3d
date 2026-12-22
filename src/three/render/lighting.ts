/**
 * Tout l'éclairage de la scène : soleil et ombres, ciel, lampes du soir, volume de lumière intérieure, exposition.
 *
 * Les ombres ne sont recalculées que si on le demande (`requestShadows`) : une porte qui bouge, un meuble déplacé, une
 * autre heure. Le reste du temps elles ne coûtent rien.
 */
import {
  Box3, Color, CustomToneMapping, DirectionalLight, HemisphereLight, MathUtils, PCFShadowMap, PMREMGenerator, ShaderChunk, Vector3,
  type MeshStandardMaterial, type Object3D, type Scene, type WebGLRenderer,
} from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { daylightAt, solarPosition, sunVector, type Daylight, type SunSite } from './daylight';
import { EXPOSURE, exposureFor, followExposure } from './exposure';
import { LampPool, MAX_LAMPS, type Lamp } from './lamps';
import type { LightVolume } from './lightVolume';
import { shadowFrame } from './shadowFrame';
import { Sky } from './sky';

/** Soleil par défaut, si le bien n'a pas de lieu : mi-hauteur, de trois quarts. */
const DEFAULT_SUN = { altitude: 38, direction: new Vector3(9, 14, 8).normalize() };
/** Lumière des plafonniers au plus fort : le ton doré du soir, en plus de celui du calcul (blender/bake_light.py). */
const CEILING_LIGHT = new Color(1, 0.91, 0.78);
/** Le même vu de dehors, la nuit : l'œil est fait au noir, les fenêtres paraissent plus vives et plus dorées. */
const WINDOW_GLOW = new Color(1.75, 1.26, 0.74);
/** Vitres éclairées de l'intérieur, vues de dehors : nom de leur matière dans le modèle, teinte et force. */
const PANE = { name: 'glass', color: '#ffb964', power: 2 };
/** À pied dehors, l'œil est déjà plus ouvert que vu d'en haut : la même lumière en demande moins, et le séjour reste lisible. */
const FROM_GARDEN = { glow: 0.58, pane: 0.3 };
/** En sortant à pied le soir, les fenêtres prennent cette teinte peu à peu (1/s). */
const STEP_OUT = 3;
/** Part de la clarté du plein air rendue à l'intérieur vu d'en haut, toit et plafonds ôtés. */
const OPEN = { walk: 0, orbit: 0.6 };
const ENVIRONMENT = { withVolume: 0.75, orbit: 0.35, walk: 0.9 };
const SHADOW = { bias: -0.0003, normalBias: 0.025, margin: 1 };

/** Lumière d'une ambiance, par rapport à l'ordinaire : `sun` et `ambient` à 1, soleil blanc. */
export interface Mood {
  sun: number;
  sunColor: string;
  ambient: number;
}

const ORDINARY: Mood = { sun: 1, sunColor: '#ffffff', ambient: 1 };
/** Force du soleil : à pied, l'œil est fait à la pénombre des pièces et ses taches au sol paraissent plus vives. */
const SUNLIGHT = { walk: 3.8, orbit: 2.6 };
/** Lumière du ciel quand la maison n'a pas de volume de lumière. */
const SKYLIGHT = 0.55;

/**
 * Courbe de tons : la « neutral » de Khronos, dont on ne garde qu'une part du retrait dans les tons sombres. Entier, il
 * suppose un reflet blanc partout ; ici les reflets sont limités à la clarté de la pièce, et le bois virait à l'orange.
 */
const TONE_CURVE = /* glsl */ `vec3 CustomToneMapping( vec3 color ) {
  color *= toneMappingExposure;
  float low = min( color.r, min( color.g, color.b ) );
  color -= 0.3 * ( low < 0.08 ? low - 6.25 * low * low : 0.04 );
  float peak = max( color.r, max( color.g, color.b ) );
  const float start = 0.76;
  if ( peak < start ) return color;
  float d = 1.0 - start;
  float newPeak = 1.0 - d * d / ( peak + d - start );
  color *= newPeak / peak;
  return mix( color, vec3( newPeak ), 1.0 - 1.0 / ( 0.15 * ( peak - newPeak ) + 1.0 ) );
}`;
ShaderChunk.tonemapping_pars_fragment = ShaderChunk.tonemapping_pars_fragment.replace(/vec3 CustomToneMapping\([^}]*\}/, TONE_CURVE);

/** auto : les lampes s'allument quand le jour baisse. */
export type LampMode = 'auto' | 'on' | 'off';

export interface LightingOptions {
  /** Téléphone : ombres plus légères, moins de lampes. */
  light: boolean;
}

export class Lighting {
  readonly sun = new DirectionalLight('#ffffff', SUNLIGHT.orbit);
  private readonly hemi = new HemisphereLight('#ffffff', '#c9ccd2', SKYLIGHT);
  private readonly sky = new Sky();
  private readonly lamps: LampPool;
  private volume: LightVolume | null = null;
  private readonly panes = new Set<MeshStandardMaterial>();

  private readonly site = new Box3();
  private day: Daylight = daylightAt(DEFAULT_SUN.altitude);
  private readonly sunDirection = DEFAULT_SUN.direction.clone();
  private mood = ORDINARY;
  private walking = false;
  /** 0 = l'œil est dans la maison, 1 = il la regarde de dehors. */
  private outside = 1;
  private lampMode: LampMode = 'auto';
  private readonly viewer = new Vector3();

  constructor(private readonly renderer: WebGLRenderer, private readonly scene: Scene, { light }: LightingOptions) {
    renderer.toneMapping = CustomToneMapping;
    renderer.toneMappingExposure = EXPOSURE.orbit;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = PCFShadowMap;
    renderer.shadowMap.autoUpdate = false;

    this.surround();
    renderer.domElement.addEventListener('webglcontextrestored', this.onRestored);

    // Toujours vrai, même la nuit : changer le nombre d'ombres recompilerait toutes les matières.
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.setScalar(light ? 1024 : 2048);
    this.sun.shadow.bias = SHADOW.bias;
    this.sun.shadow.normalBias = SHADOW.normalBias;
    this.sun.shadow.radius = light ? 1.5 : 2.5;
    scene.add(this.sun, this.sun.target, this.hemi, this.sky.group);
    this.lamps = new LampPool(scene, light ? 2 : MAX_LAMPS);
    this.apply();
  }

  /** Lumière intérieure de la maison ; sans elle, un éclairage uniforme prend le relais. */
  setVolume(volume: LightVolume | null): void {
    this.volume?.dispose();
    this.volume = volume;
    this.panes.clear();
    this.apply();
  }

  /** À appeler sur tout matériau de la scène, avant son premier affichage. */
  readonly patch = (material: MeshStandardMaterial): void => {
    this.volume?.patch(material);
    if (material.name !== PANE.name) return;
    material.emissive.set(PANE.color);
    this.panes.add(material);
    this.lightPanes();
  };

  private lightPanes(): void {
    const power = PANE.power * (this.walking ? FROM_GARDEN.pane : 1);
    for (const pane of this.panes) pane.emissiveIntensity = power * this.lampLevel * this.outside;
  }

  /** Clarté des pièces : le jour des fenêtres, et le soir les plafonniers, plus dorés vus de dehors. */
  private lightRooms(): void {
    const glow = WINDOW_GLOW.clone().multiplyScalar(this.walking ? FROM_GARDEN.glow : 1);
    const night = CEILING_LIGHT.clone().lerp(glow, this.outside).multiplyScalar(this.lampLevel);
    this.volume?.setLight(this.day.sky.clone().multiplyScalar(this.mood.ambient), night, this.walking ? OPEN.walk : OPEN.orbit);
  }

  /** À pied, l'œil passe du dedans au dehors. */
  private stepOut(dt: number): void {
    const wanted = Number(this.volume?.isOutside(this.viewer) ?? false);
    if (this.outside === wanted) return;
    const next = MathUtils.damp(this.outside, wanted, STEP_OUT, dt);
    this.outside = Math.abs(next - wanted) < 0.01 ? wanted : next;
    this.lightPanes();
    this.lightRooms();
  }

  /** Cale les ombres sur la maison et son terrain, et la rue le long de la façade d'entrée. */
  frame(site: Box3): void {
    this.site.copy(site);
    this.sky.setStreet(site.max.z);
    this.placeSun();
  }

  /** `eye` : où est l'œil à cet instant, car `update` ne l'a pas encore vu. */
  setWalking(walking: boolean, eye: Vector3): void {
    this.walking = walking;
    this.viewer.copy(eye);
    this.sky.group.visible = walking;
    this.outside = Number(!walking || (this.volume?.isOutside(this.viewer) ?? false));
    this.apply();
    // Après la lumière des pièces : l'exposition s'y règle.
    this.renderer.toneMappingExposure = walking ? this.wantedExposure() : EXPOSURE.orbit;
  }

  /** Heure et date réelles au lieu du bien. */
  setSun(date: Date, site: SunSite): { altitude: number; azimuth: number } {
    const position = solarPosition(date, site.lat, site.lon);
    const altitude = MathUtils.radToDeg(position.alt);
    this.day = daylightAt(altitude);
    this.sunDirection.copy(sunVector(position, site.northDeg));
    this.placeSun();
    this.apply();
    return { altitude, azimuth: MathUtils.radToDeg(position.az) };
  }

  /** Lumière de l'ambiance choisie ; null : l'ordinaire. */
  setMood(mood: Mood | null): void {
    if ((mood ?? ORDINARY) === this.mood) return;
    this.mood = mood ?? ORDINARY;
    this.apply();
  }

  /** 0 = lampes éteintes, 1 = allumées (les ampoules des meubles suivent). */
  get lampLevel(): number {
    return this.lampMode === 'auto' ? this.day.lamps : Number(this.lampMode === 'on');
  }

  setLampMode(mode: LampMode): void {
    this.lampMode = mode;
    this.apply();
  }

  setLamps(lamps: readonly Lamp[]): void {
    this.lamps.setLamps(lamps);
    this.placeLamps(0);
  }

  requestShadows(): void {
    // La nuit, personne ne les verrait.
    if (this.sun.intensity > 0) this.renderer.shadowMap.needsUpdate = true;
  }

  /** À chaque image. `eye` : position de la caméra. */
  update(dt: number, eye: Vector3): void {
    this.viewer.copy(eye);
    this.placeLamps(dt);
    if (!this.walking) return;
    this.sky.follow(eye);
    this.stepOut(dt);
    this.renderer.toneMappingExposure = followExposure(this.renderer.toneMappingExposure, this.wantedExposure(), dt);
  }

  dispose(): void {
    this.renderer.domElement.removeEventListener('webglcontextrestored', this.onRestored);
    this.volume?.dispose();
    this.lamps.dispose();
    this.sky.dispose();
    this.sun.dispose();
    this.scene.environment?.dispose();
  }

  // ------------------------------------------------------------------ interne

  /** Ce que reflètent les matières. */
  private surround(): void {
    const pmrem = new PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    pmrem.dispose();
  }

  /** Le navigateur a repris puis rendu la carte graphique (onglet en arrière-plan sur téléphone) : ce qui y était dessiné est perdu. */
  private readonly onRestored = (): void => {
    this.surround();
    this.requestShadows();
  };

  private wantedExposure(): number {
    return this.volume ? exposureFor(this.volume.brightness(this.viewer)) : EXPOSURE.indoor;
  }

  private placeLamps(dt: number): void {
    const { volume, viewer } = this;
    this.lamps.update(viewer, this.walking && volume ? (at) => volume.sameRoom(at, viewer) : undefined, dt);
    if (this.lampLevel > 0) volume?.setLamps(this.lamps.positions);
  }

  private placeSun(): void {
    const { sun, site } = this;
    if (site.isEmpty()) return;
    const center = site.getCenter(new Vector3());
    const distance = site.getSize(new Vector3()).length() / 2 + 2 * SHADOW.margin;
    sun.position.copy(center).addScaledVector(this.sunDirection, distance);
    sun.target.position.copy(center);
    sun.target.updateMatrixWorld();
    Object.assign(sun.shadow.camera, shadowFrame(site, sun.position, center, SHADOW.margin));
    sun.shadow.camera.updateProjectionMatrix();
    this.requestShadows();
  }

  private apply(): void {
    const { day, mood, walking, lampLevel } = this;
    this.sun.color.copy(day.sunColor).multiply(new Color(mood.sunColor));
    this.sun.intensity = (walking ? SUNLIGHT.walk : SUNLIGHT.orbit) * mood.sun * day.sunPower;
    this.sky.set(day, this.sunDirection);
    this.lamps.setLevel(lampLevel);
    this.lightPanes();

    if (this.volume) {
      this.hemi.intensity = 0;
      this.scene.environmentIntensity = ENVIRONMENT.withVolume;
      this.lightRooms();
    } else {
      const level = Math.max(day.sky.g, lampLevel * 0.5);
      this.hemi.intensity = SKYLIGHT * mood.ambient * level * (walking ? 1.5 : 1);
      this.scene.environmentIntensity = (walking ? ENVIRONMENT.walk : ENVIRONMENT.orbit) * level;
    }
    this.requestShadows();
  }
}

/** Lampes d'un ensemble de meubles posés. */
export function lampsOf(placed: Iterable<{ node: Object3D; def: { light?: Omit<Lamp, 'node'> } }>): Lamp[] {
  return [...placed].flatMap(({ node, def }) => (def.light ? [{ ...def.light, node }] : []));
}
