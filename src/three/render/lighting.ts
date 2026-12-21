/**
 * Tout l'éclairage de la scène : soleil et ombres, ciel, lampes du soir, volume de lumière intérieure, exposition.
 *
 * Les ombres ne sont recalculées que si on le demande (`requestShadows`) : une porte qui bouge, un meuble déplacé, une
 * autre heure. Le reste du temps elles ne coûtent rien.
 */
import {
  Box3, Color, DirectionalLight, HemisphereLight, MathUtils, NeutralToneMapping, PCFShadowMap, PMREMGenerator, Vector3,
  type MeshStandardMaterial, type Object3D, type Scene, type WebGLRenderer,
} from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { daylightAt, solarPosition, sunVector, type Daylight, type SunSite } from './daylight';
import { EXPOSURE, exposureFor, followExposure } from './exposure';
import { LampPool, type Lamp } from './lamps';
import type { LightVolume } from './lightVolume';
import { Sky } from './sky';

const SUN_DISTANCE = 30;
/** Soleil par défaut, si le bien n'a pas de lieu : mi-hauteur, de trois quarts. */
const DEFAULT_SUN = { altitude: 38, direction: new Vector3(9, 14, 8).normalize() };
/** Lumière des plafonniers (blanc chaud, 2700 K) au plus fort. */
const CEILING_LIGHT = new Color(1, 0.8, 0.58);
/** Part de la clarté du plein air rendue à l'intérieur vu d'en haut, toit et plafonds ôtés. */
const OPEN = { walk: 0, orbit: 0.6 };
const ENVIRONMENT = { withVolume: 0.75, orbit: 0.35, walk: 0.9 };
const SHADOW = { bias: -0.0003, normalBias: 0.025, margin: 1.5 };

/** auto : les lampes s'allument quand le jour baisse. */
export type LampMode = 'auto' | 'on' | 'off';

export interface LightingOptions {
  /** Téléphone : ombres plus légères, moins de lampes. */
  light: boolean;
}

export class Lighting {
  readonly sun = new DirectionalLight('#ffffff', 2.6);
  private readonly hemi = new HemisphereLight('#ffffff', '#c9ccd2', 0.55);
  private readonly sky = new Sky();
  private readonly lamps: LampPool;
  private volume: LightVolume | null = null;

  private readonly center = new Vector3();
  private day: Daylight = daylightAt(DEFAULT_SUN.altitude);
  private readonly sunDirection = DEFAULT_SUN.direction.clone();
  private mood = { sun: 2.6, sunColor: new Color('#ffffff'), ambient: 0.55 };
  private walking = false;
  private lampMode: LampMode = 'auto';
  private readonly viewer = new Vector3();

  constructor(private readonly renderer: WebGLRenderer, private readonly scene: Scene, { light }: LightingOptions) {
    renderer.toneMapping = NeutralToneMapping;
    renderer.toneMappingExposure = EXPOSURE.orbit;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = PCFShadowMap;
    renderer.shadowMap.autoUpdate = false;

    const pmrem = new PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    pmrem.dispose();

    this.sun.castShadow = true;
    this.sun.shadow.mapSize.setScalar(light ? 1024 : 2048);
    this.sun.shadow.bias = SHADOW.bias;
    this.sun.shadow.normalBias = SHADOW.normalBias;
    this.sun.shadow.radius = light ? 1.5 : 2.5;
    scene.add(this.sun, this.sun.target, this.hemi, this.sky.group);
    this.lamps = new LampPool(scene, light ? 2 : 5);
    this.apply();
  }

  /** Lumière intérieure de la maison ; sans elle, un éclairage uniforme prend le relais. */
  setVolume(volume: LightVolume | null): void {
    this.volume?.dispose();
    this.volume = volume;
    this.apply();
  }

  /** À appeler sur tout matériau de la scène, avant son premier affichage. */
  readonly patch = (material: MeshStandardMaterial): void => {
    this.volume?.patch(material);
  };

  /** Cale les ombres sur la maison : un cadre serré donne des ombres nettes. */
  frame(bounds: Box3): void {
    if (bounds.isEmpty()) return;
    bounds.getCenter(this.center);
    const radius = bounds.getSize(new Vector3()).length() / 2 + SHADOW.margin;
    const cam = this.sun.shadow.camera;
    cam.left = cam.bottom = -radius;
    cam.right = cam.top = radius;
    cam.near = SUN_DISTANCE - radius;
    cam.far = SUN_DISTANCE + radius;
    cam.updateProjectionMatrix();
    this.placeSun();
  }

  setWalking(walking: boolean): void {
    this.walking = walking;
    this.sky.group.visible = walking;
    if (!walking) this.renderer.toneMappingExposure = EXPOSURE.orbit;
    else this.renderer.toneMappingExposure = this.wantedExposure();
    this.apply();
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

  /** Réglages de l'ambiance choisie. */
  setMood({ sun, sunColor, ambient }: { sun: number; sunColor: string; ambient: number }): void {
    this.mood = { sun, sunColor: new Color(sunColor), ambient };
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
    this.lamps.update(this.viewer);
  }

  requestShadows(): void {
    this.renderer.shadowMap.needsUpdate = true;
  }

  /** À chaque image. `eye` : position de la caméra. */
  update(dt: number, eye: Vector3): void {
    this.viewer.copy(eye);
    this.lamps.update(eye);
    if (!this.walking) return;
    this.sky.follow(eye);
    this.renderer.toneMappingExposure = followExposure(this.renderer.toneMappingExposure, this.wantedExposure(), dt);
  }

  dispose(): void {
    this.volume?.dispose();
    this.lamps.dispose();
    this.sky.dispose();
    this.sun.dispose();
    this.scene.environment?.dispose();
  }

  // ------------------------------------------------------------------ interne

  private wantedExposure(): number {
    return this.volume ? exposureFor(this.volume.brightness(this.viewer)) : EXPOSURE.indoor;
  }

  private placeSun(): void {
    this.sun.position.copy(this.center).addScaledVector(this.sunDirection, SUN_DISTANCE);
    this.sun.target.position.copy(this.center);
    this.sun.target.updateMatrixWorld();
    this.requestShadows();
  }

  private apply(): void {
    const { day, mood, walking, lampLevel } = this;
    this.sun.color.copy(day.sunColor).multiply(mood.sunColor);
    this.sun.intensity = mood.sun * day.sunPower;
    this.sun.castShadow = day.sunPower > 0;
    this.sky.set(day, this.sunDirection);
    this.lamps.setLevel(lampLevel);

    const ambient = mood.ambient / 0.55;
    if (this.volume) {
      this.hemi.intensity = 0;
      this.scene.environmentIntensity = ENVIRONMENT.withVolume;
      const night = CEILING_LIGHT.clone().multiplyScalar(lampLevel);
      this.volume.setLight(day.sky.clone().multiplyScalar(MathUtils.lerp(1, ambient, 0.5)), night, walking ? OPEN.walk : OPEN.orbit);
    } else {
      const level = Math.max(day.sky.g, lampLevel * 0.5);
      this.hemi.intensity = mood.ambient * level * (walking ? 1.5 : 1);
      this.scene.environmentIntensity = (walking ? ENVIRONMENT.walk : ENVIRONMENT.orbit) * level;
    }
    this.requestShadows();
  }
}

/** Lampes d'un ensemble de meubles posés, dans le repère de la scène. */
export function lampsOf(placed: Iterable<{ node: Object3D; def: { light?: { at: [number, number, number]; color: string; intensity: number; distance: number } } }>): Lamp[] {
  const lamps: Lamp[] = [];
  for (const { node, def } of placed) {
    if (!def.light) continue;
    node.updateWorldMatrix(true, false);
    lamps.push({ ...def.light, position: node.localToWorld(new Vector3(...def.light.at)) });
  }
  return lamps;
}
