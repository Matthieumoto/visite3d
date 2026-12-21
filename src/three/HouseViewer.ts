/**
 * HouseViewer : toute la partie Three.js, sans dépendance à React.
 * L'UI appelle les méthodes publiques (setFurnished, applyPreset, setMode…).
 */
import {
  ACESFilmicToneMapping,
  Box3,
  Color,
  DirectionalLight,
  Euler,
  HemisphereLight,
  MathUtils,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  Object3D,
  PCFShadowMap,
  PMREMGenerator,
  PerspectiveCamera,
  Plane,
  PlaneGeometry,
  Quaternion,
  Raycaster,
  RepeatWrapping,
  SRGBColorSpace,
  Scene,
  Texture,
  TextureLoader,
  Vector2,
  Vector3,
  WebGLRenderer,
} from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import type { AppData, Layout, MaterialDef, MaterialTarget, Preset } from '../types';
import { FurnitureManager, disposeSharedLoaders, sharedLoaders } from './FurnitureManager';
import { furnitureIdOf, furnitureRoot, kindOf, levelIndexOf, levelOf as levelOfNode, resolveKind } from './conventions';
import { buildDemoHouse } from './demoHouse';
import { proceduralTexture } from './procedural';

export type NavMode = 'orbit' | 'walk';
export type ViewMode = 'model' | 'exploded' | 'plan';

export interface ViewerEvents {
  /** `uid` : emplacement de l'aménagement (meubles posés à l'exécution), absent pour les meubles du .glb. */
  onSelectFurniture?: (furnitureId: string | null, uid?: string) => void;
  /** L'aménagement a changé (retrait, remplacement, déplacement, style…). */
  onLayoutChange?: () => void;
  onModeChange?: (mode: NavMode) => void;
}

interface LevelEntry {
  index: number;
  group: Object3D;
  baseY: number;
  offset: number;
}

interface FurnitureEntry {
  node: Object3D;
  id: string | null;
  isPlant: boolean;
  tintMaterials: MeshStandardMaterial[];
  allMaterials: MeshStandardMaterial[];
  uid?: string;
}

const BASE = import.meta.env.BASE_URL;
const EYE = 1.62;
const BODY_RADIUS = 0.28;
/** Descente maximale d'un pas (une marche fait 18 cm). */
const MAX_STEP_DOWN = 0.35;
const FOOT_SAMPLES: [number, number][] = [[0, 0], [0.12, 0], [-0.12, 0], [0, 0.12], [0, -0.12]];
const EXPLODE_GAP = 3.4;
const HIGHLIGHT = new Color('#0a84ff');
const reducedMotion = () => typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const coarsePointer = typeof window !== 'undefined' && window.matchMedia('(pointer: coarse)').matches;

export class HouseViewer {
  readonly renderer: WebGLRenderer;
  private scene = new Scene();
  private camera = new PerspectiveCamera(42, 1, 0.05, 300);
  private orbit: OrbitControls;
  private sun = new DirectionalLight('#fff6ea', 2.6);
  private hemi = new HemisphereLight('#ffffff', '#c9ccd2', 0.55);
  private raycaster = new Raycaster();
  private resizeObserver: ResizeObserver;
  private raf = 0;
  private lastTime = performance.now();
  private disposed = false;

  private house: Object3D | null = null;
  private levels: LevelEntry[] = [];
  private roofNodes: { node: Object3D; baseY: number }[] = [];
  private ceilingNodes: Object3D[] = [];
  private furniture: FurnitureEntry[] = [];
  private spawn = new Vector3(0, 0, 0);
  private spawnYaw = 0;
  private bounds = new Box3();
  /** Cibles de matériau : les 4 du preset + `floor@N` (sol propre à un niveau, ex. stratifié à l'étage). */
  private mats: Record<string, MeshStandardMaterial> = {
    wall: new MeshStandardMaterial({ name: 'web_wall' }),
    facade: new MeshStandardMaterial({ name: 'web_facade' }),
    floor: new MeshStandardMaterial({ name: 'web_floor' }),
    roof: new MeshStandardMaterial({ name: 'web_roof' }),
  };
  private textureCache = new Map<string, Promise<Texture>>();
  private textureLoader = new TextureLoader();
  private matRequest: Record<string, string> = {};
  /** Dalles de sol par niveau, pour les sols propres à un niveau (`setLevelFloor`). */
  private floorMeshes = new Map<number, Mesh[]>();
  private furnisher: FurnitureManager | null = null;
  private drag: { uid: string; plane: Plane; grab: Vector3; pointerId: number } | null = null;
  /** Empreinte au sol du meuble sélectionné (1 × 1 m, mise à l'échelle). */
  private footprint = (() => {
    const geo = new PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
    const m = new Mesh(geo, new MeshBasicMaterial({ color: HIGHLIGHT, transparent: true, opacity: 0.28, depthWrite: false }));
    m.position.y = 0.006;
    m.renderOrder = 1;
    m.raycast = () => {}; // jamais cliquable ni obstacle
    return m;
  })();

  private data: AppData | null = null;
  private mode: NavMode = 'orbit';
  private view: ViewMode = 'model';
  private furnished = true;
  private plants = true;
  private roofVisible = true;
  private ambient = 0.55;
  /** Niveau « coupé » (maison de poupée) : on masque ce qui est au-dessus, toit compris. null = tout. */
  private focusLevel: number | null = null;
  private hiddenLevels = new Set<number>();
  private terrainNodes: Object3D[] = [];
  private levelMinY = new Map<number, number>();
  private roofLift = 0;
  private selected: FurnitureEntry | null = null;

  // Visite à pied
  private feet = new Vector3();
  private yaw = 0;
  private pitch = 0;
  private keys = new Set<string>();
  private moveInput = new Vector2();
  /** Portes battantes : clic (ou touche E en visite) pour ouvrir / fermer. Fermées, elles bloquent le passage. */
  private doors: { root: Object3D; openY: number; closedY: number; open: boolean }[] = [];
  private wallColliders: Object3D[] = [];
  private groundColliders: Object3D[] = [];
  private savedOrbit: { pos: Vector3; target: Vector3 } | null = null;

  // Pointeur
  private pointerDown: { x: number; y: number; moved: boolean } | null = null;

  // Transition caméra
  private tween: { fromPos: Vector3; toPos: Vector3; fromTarget: Vector3; toTarget: Vector3; t: number } | null = null;

  constructor(private container: HTMLElement, private events: ViewerEvents = {}) {
    this.renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
    // Profil mobile : moins de pixels et une ombre plus légère (le GPU d'un téléphone est vite saturé).
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, coarsePointer ? 1.5 : 2));
    this.renderer.outputColorSpace = SRGBColorSpace;
    this.renderer.toneMapping = ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 0.92;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = PCFShadowMap;
    this.renderer.setClearColor(0x000000, 0);
    container.appendChild(this.renderer.domElement);
    this.renderer.domElement.style.touchAction = 'none';

    const pmrem = new PMREMGenerator(this.renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.35;
    pmrem.dispose();

    this.sun.position.set(9, 16, 7);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(coarsePointer ? 1024 : 2048, coarsePointer ? 1024 : 2048);
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.04;
    const sc = this.sun.shadow.camera;
    sc.left = sc.bottom = -16;
    sc.right = sc.top = 16;
    sc.near = 1;
    sc.far = 60;
    this.scene.add(this.sun, this.sun.target, this.hemi);

    this.camera.rotation.order = 'YXZ';
    this.orbit = new OrbitControls(this.camera, this.renderer.domElement);
    this.orbit.enableDamping = true;
    this.orbit.dampingFactor = 0.08;
    this.orbit.maxPolarAngle = Math.PI / 2 - 0.03;
    this.orbit.minDistance = 4;
    this.orbit.maxDistance = 60;

    const el = this.renderer.domElement;
    el.addEventListener('pointerdown', this.onPointerDown);
    el.addEventListener('pointermove', this.onPointerMove);
    el.addEventListener('pointerup', this.onPointerUp);
    window.addEventListener('keydown', this.onKeyDown);
    window.addEventListener('keyup', this.onKeyUp);
    window.addEventListener('blur', this.onBlur);

    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(container);
    this.resize();
    this.loop();
  }

  // ------------------------------------------------------------------ chargement

  /** Charge un .glb (chemin relatif à public/models/) ou la maison témoin si `model` est null. */
  async load(model: string | null, data: AppData): Promise<void> {
    this.data = data;
    let root: Object3D;
    if (model) {
      const gltf = await sharedLoaders(this.renderer).gltf.loadAsync(`${BASE}models/${model}`);
      root = gltf.scene;
      root.traverse((o) => {
        if ((o as Mesh).isMesh) {
          o.castShadow = true;
          o.receiveShadow = true;
        }
      });
    } else {
      root = buildDemoHouse();
    }
    if (this.disposed) return;
    this.ingest(root);
  }

  /** Indexe la scène d'après la convention de nommage. */
  private ingest(root: Object3D) {
    if (this.house) this.scene.remove(this.house);
    this.furnisher?.dispose();
    this.furnisher = null;
    this.house = root;
    this.scene.add(root);
    this.levels = [];
    this.doors = [];
    this.roofNodes = [];
    this.ceilingNodes = [];
    this.furniture = [];
    const catalog = this.data?.furniture.items ?? [];
    const furnitureRoots: Object3D[] = [];
    let spawn: Object3D | null = null;

    root.traverse((o) => {
      const idx = levelIndexOf(o.name);
      if (idx !== null) this.levels.push({ index: idx, group: o, baseY: o.position.y, offset: 0 });
      const own = kindOf(o.name);
      if (own === 'furniture' && !furnitureRoot(o.parent ?? new Object3D())) furnitureRoots.push(o);
      if (own === 'spawn' && !spawn) spawn = o;
      if (own === 'door' && o.children.some((c) => c.name === `${o.name}_leaf`)) {
        const deg = Number(o.userData?.openDeg ?? 75);
        this.doors.push({ root: o, openY: o.rotation.y, closedY: o.rotation.y - MathUtils.degToRad(deg), open: true });
      }

      const mesh = o as Mesh;
      if (!mesh.isMesh) return;
      const kind = resolveKind(o);
      if (o.userData?.keepMaterial) return;
      if (kind === 'wall') {
        const name = (mesh.material as MeshStandardMaterial).name ?? '';
        mesh.material = /^facade/i.test(name) ? this.mats.facade : this.mats.wall;
      } else if (kind === 'floor' || kind === 'roof') {
        mesh.material = this.mats[kind];
        if (kind === 'floor') {
          const lv = levelOfNode(o) ?? 0;
          this.floorMeshes.set(lv, [...(this.floorMeshes.get(lv) ?? []), mesh]);
        }
      }
    });

    // Toit et plafonds : on prend le nœud le plus haut portant le préfixe.
    root.traverse((o) => {
      const k = kindOf(o.name);
      if (k === 'roof' && kindOf(o.parent?.name ?? '') !== 'roof') this.roofNodes.push({ node: o, baseY: o.position.y });
      if (k === 'ceiling' && kindOf(o.parent?.name ?? '') !== 'ceiling') this.ceilingNodes.push(o);
    });
    this.levels.sort((a, b) => a.index - b.index);
    this.terrainNodes = [];
    root.traverse((o) => { if (kindOf(o.name) === 'terrain') this.terrainNodes.push(o); });
    root.updateMatrixWorld(true);
    this.levelMinY.clear();
    for (const l of this.levels) {
      const b = new Box3();
      l.group.traverse((o) => { if ((o as Mesh).isMesh && resolveKind(o) === 'floor') b.expandByObject(o, true); });
      if (!b.isEmpty()) this.levelMinY.set(l.index, b.max.y);
    }

    for (const node of furnitureRoots) {
      const id = furnitureIdOf(node, catalog);
      const def = catalog.find((f) => f.id === id);
      const cloned = new Map<MeshStandardMaterial, MeshStandardMaterial>();
      node.traverse((o) => {
        const mesh = o as Mesh;
        if (!mesh.isMesh) return;
        const src = mesh.material as MeshStandardMaterial;
        if (!cloned.has(src)) {
          const c = src.clone();
          c.name = src.name;
          cloned.set(src, c);
        }
        mesh.material = cloned.get(src)!;
      });
      const all = [...cloned.values()];
      this.furniture.push({
        node,
        id,
        isPlant: def ? def.category === 'plant' : /plant/i.test(node.name),
        tintMaterials: all.filter((m) => /^tint/i.test(m.name)),
        allMaterials: all,
      });
    }

    // Emprise de la maison (sans le terrain) pour cadrer la caméra.
    this.bounds.makeEmpty();
    root.updateMatrixWorld(true);
    root.traverse((o) => {
      const m = o as Mesh;
      if (m.isMesh && resolveKind(o) !== 'terrain') this.bounds.expandByObject(o, true);
    });

    if (spawn) {
      (spawn as Object3D).getWorldPosition(this.spawn);
      this.spawnYaw = new Euler().setFromQuaternion((spawn as Object3D).getWorldQuaternion(new Quaternion()), 'YXZ').y;
    }
    else this.bounds.getCenter(this.spawn).setY(this.bounds.min.y + 0.2);

    this.applyVisibility();
    this.frame(false);
  }

  // ------------------------------------------------------------------ API publique

  getLevelIndexes(): number[] {
    return this.levels.map((l) => l.index);
  }

  // --- Aménagement modifiable (meubles posés à l'exécution)

  /** Pose l'aménagement d'origine du bien (et les modifications sauvegardées de l'acheteur). */
  async loadLayout(layout: Layout) {
    if (!this.data || !this.house) return;
    const levelOf = (i: number) => this.levels.find((l) => l.index === i) ?? null;
    const f = new FurnitureManager(this.renderer, this.data, layout, {
      levelGroup: (i) => levelOf(i)?.group ?? null,
      floorLocalY: (i) => (this.levelMinY.get(i) ?? 0) - (levelOf(i)?.baseY ?? 0),
      onChange: () => this.syncLayout(),
    });
    this.furnisher = f;
    await f.init();
    if (this.furnisher !== f) return;
    if (f.state.emptied) this.furnished = false;
    this.syncLayout();
  }

  /** Gestionnaire de l'aménagement (null si le bien n'en a pas). */
  get layout() {
    return this.furnisher;
  }

  /** « Vider » / « Remeubler » : vide tout, ou remet l'aménagement d'origine dans le style courant. */
  async setEmptied(empty: boolean) {
    if (empty) {
      this.furnisher?.setEmptied(true);
      this.setFurnished(false);
    } else {
      this.setFurnished(true);
      await this.furnisher?.refurnish();
    }
  }

  /** Meuble sélectionné (uid d'emplacement) : null si rien, ou un meuble du .glb. */
  getSelectedUid() {
    return this.selected?.uid ?? null;
  }

  private syncLayout() {
    const f = this.furnisher;
    if (!f) return;
    const selectedUid = this.selected?.uid;
    if (selectedUid) this.select(null);
    this.furniture = this.furniture.filter((e) => !e.uid);
    for (const p of f.items())
      this.furniture.push({
        node: p.node,
        id: p.def.id,
        isPlant: p.def.category === 'plant',
        tintMaterials: p.tintMaterials,
        allMaterials: p.materials,
        uid: p.uid,
      });
    const again = selectedUid ? this.furniture.find((e) => e.uid === selectedUid) : undefined;
    if (again && !f.isHidden(again.uid!)) this.select(again.id, again);
    else if (selectedUid) this.events.onSelectFurniture?.(null);
    this.applyVisibility();
    this.events.onLayoutChange?.();
  }

  setFurnished(on: boolean) {
    this.furnished = on;
    if (this.furnisher && this.furnisher.state.emptied === on) this.furnisher.setEmptied(!on);
    if (!on) this.select(null);
    this.applyVisibility();
  }

  setPlants(on: boolean) {
    this.plants = on;
    this.applyVisibility();
  }

  setLevelVisible(index: number, visible: boolean) {
    if (visible) this.hiddenLevels.delete(index);
    else this.hiddenLevels.add(index);
    this.applyVisibility();
  }

  /** Maison de poupée : affiche les niveaux jusqu'à `index` inclus, sans toit. null = toute la maison. */
  setFocusLevel(index: number | null) {
    this.focusLevel = index;
    this.applyVisibility();
  }

  getFocusLevel() {
    return this.focusLevel;
  }

  /** true si le niveau est sous le terrain (sous-sol). */
  isBelowGround(index: number) {
    return (this.levelMinY.get(index) ?? 0) < -0.3;
  }

  setRoofVisible(visible: boolean) {
    this.roofVisible = visible;
    this.applyVisibility();
  }

  setView(view: ViewMode) {
    this.view = view;
    this.applyVisibility();
    if (this.mode === 'orbit') this.frame(true);
  }

  setMode(mode: NavMode) {
    if (mode === this.mode) return;
    this.mode = mode;
    this.tween = null;
    if (mode === 'walk') {
      this.savedOrbit = { pos: this.camera.position.clone(), target: this.orbit.target.clone() };
      this.orbit.enabled = false;
      this.view = 'model';
      this.snapOffsets();
      this.applyVisibility();
      this.feet.copy(this.spawn);
      this.yaw = this.spawnYaw;
      this.pitch = 0;
      this.camera.fov = 68;
      // À l'intérieur, plafonds visibles : sans appoint la pièce serait sombre (pas de lampes modélisées).
      this.scene.environmentIntensity = 0.9;
      this.hemi.intensity = this.ambient * 1.5;
    } else {
      this.keys.clear();
      this.orbit.enabled = true;
      this.camera.fov = 42;
      this.scene.environmentIntensity = 0.35;
      this.hemi.intensity = this.ambient;
      this.applyVisibility();
      if (this.savedOrbit) {
        this.camera.position.copy(this.savedOrbit.pos);
        this.orbit.target.copy(this.savedOrbit.target);
      }
      this.frame(true);
    }
    this.camera.updateProjectionMatrix();
    this.events.onModeChange?.(mode);
  }

  /** Entrée du joystick tactile : x = latéral, y = avant/arrière, de -1 à 1. */
  setMoveInput(x: number, y: number) {
    this.moveInput.set(x, y);
  }

  /**
   * Sol propre à un niveau (ex. carrelage au RDC, stratifié à l'étage). Ce niveau ne suit plus
   * le choix « Sol » général ; `null` le remet sur le sol général.
   */
  setLevelFloor(level: number, materialId: string | null) {
    const key = `floor@${level}` as const;
    const meshes = this.floorMeshes.get(level) ?? [];
    if (!materialId) {
      meshes.forEach((m) => { m.material = this.mats.floor; });
      delete this.matRequest[key];
      return;
    }
    this.mats[key] ??= new MeshStandardMaterial({ name: `web_floor_${level}` });
    meshes.forEach((m) => { m.material = this.mats[key]; });
    this.setMaterial(key, materialId);
  }

  setMaterial(target: MaterialTarget | `floor@${number}`, materialId: string, colorOverride?: string) {
    const def = this.data?.materials.materials.find((m) => m.id === materialId);
    if (!def) return;
    const m = this.mats[target];
    const tile = Array.isArray(def.tileSizeM) ? def.tileSizeM[0] : def.tileSizeM ?? 1;
    const prep = (t: Texture | null, srgb: boolean) => {
      if (!t) return null;
      t.wrapS = t.wrapT = RepeatWrapping;
      t.repeat.set(1 / tile, 1 / tile);
      if (srgb) t.colorSpace = SRGBColorSpace;
      t.needsUpdate = true;
      return t;
    };
    const request = `${materialId}|${colorOverride ?? ''}`;
    this.matRequest[target] = request;
    const finish = (map: Texture | null, normal: Texture | null, rough: Texture | null, ao: Texture | null, color: string) => {
      if (this.matRequest[target] !== request) return; // un autre choix est arrivé entre-temps
      m.map = prep(map, true);
      m.normalMap = prep(normal, false);
      m.roughnessMap = prep(rough, false);
      m.aoMap = prep(ao, false);
      m.color.set(color);
      m.roughness = def.roughness;
      m.metalness = def.metalness;
      m.needsUpdate = true;
    };
    const maps = def.maps;
    if (maps?.map || maps?.normalMap) {
      const load = (path?: string) => (path ? this.fileTexture(def, path) : Promise.resolve(null));
      Promise.all([load(maps.map), load(maps.normalMap), load(maps.roughnessMap), load(maps.aoMap)])
        .then(([a, b, c, d]) => finish(a, b, c, d, colorOverride ?? (a ? '#ffffff' : def.color)))
        .catch((e) => {
          console.warn(`Texture ${def.id} indisponible, repli procédural`, e);
          finish(this.proceduralFor(def), null, null, null, colorOverride ?? def.color);
        });
    } else {
      finish(this.proceduralFor(def), null, null, null, colorOverride ?? def.color);
    }
  }

  private proceduralTextures = new Map<string, Texture>();

  private proceduralFor(def: MaterialDef): Texture | null {
    let tex = this.proceduralTextures.get(def.id) ?? null;
    if (!tex) {
      const src = proceduralTexture(def.procedural);
      if (src) {
        tex = src.clone();
        this.proceduralTextures.set(def.id, tex);
      }
    }
    return tex;
  }

  setFurnitureVariant(furnitureId: string, variantId: string) {
    const def = this.data?.furniture.items.find((f) => f.id === furnitureId);
    const variant = def?.variants.find((v) => v.id === variantId);
    if (!variant) return;
    for (const f of this.furniture)
      if (f.id === furnitureId) for (const m of f.tintMaterials) m.color.set(variant.color);
  }

  private sunBase = 2.6;
  private sunState: { date: Date; site: SunSite } | null = null;

  /**
   * Soleil réel : position calculée pour la date / l'heure et le lieu, maison orientée par
   * `northDeg` (angle du nord dans le repère du plan, compté depuis +Y vers la gauche).
   */
  setSun(date: Date, site: SunSite) {
    this.sunState = { date, site };
    const { alt, az } = solarPosition(date, site.lat, site.lon);
    const n = MathUtils.degToRad(site.northDeg);
    const N = [-Math.sin(n), Math.cos(n)], E = [Math.cos(n), Math.sin(n)];
    const h = Math.cos(alt);
    const px = h * (Math.sin(az) * E[0] + Math.cos(az) * N[0]);
    const py = h * (Math.sin(az) * E[1] + Math.cos(az) * N[1]);
    const c = this.bounds.isEmpty() ? new Vector3() : this.bounds.getCenter(new Vector3());
    this.sun.position.set(c.x + px * 30, c.y + Math.sin(alt) * 30, c.z - py * 30);
    this.sun.target.position.copy(c);
    this.sun.target.updateMatrixWorld();
    const up = Math.max(0, Math.sin(alt));
    this.sun.intensity = this.sunBase * Math.min(1, up * 2.2);
    this.sun.color.setHSL(0.09, 0.9 - 0.6 * Math.min(1, up * 2), 0.75 + 0.2 * Math.min(1, up * 2));
    this.sun.castShadow = up > 0.02;
    return { altitude: MathUtils.radToDeg(alt), azimuth: MathUtils.radToDeg(az) };
  }

  applyPreset(preset: Preset) {
    // Ambiance = intérieur seulement : la façade et le toit gardent l'aspect réel du bien.
    this.setMaterial('wall', preset.wall.materialId, preset.wall.color);
    this.setMaterial('floor', preset.floor.materialId);
    for (const [id, variant] of Object.entries(preset.furnitureVariants)) this.setFurnitureVariant(id, variant);
    this.setPlants(preset.plants);
    this.sunBase = preset.lighting.sun;
    this.sun.intensity = preset.lighting.sun;
    this.sun.color.set(preset.lighting.sunColor);
    if (this.sunState) this.setSun(this.sunState.date, this.sunState.site);
    this.ambient = preset.lighting.ambient;
    this.hemi.intensity = this.mode === 'walk' ? this.ambient * 1.5 : this.ambient;
  }

  select(furnitureId: string | null, entry?: FurnitureEntry) {
    if (this.selected) for (const m of this.selected.allMaterials) m.emissive.set(0x000000);
    this.footprint.removeFromParent();
    this.selected = furnitureId ? entry ?? this.furniture.find((f) => f.id === furnitureId) ?? null : null;
    const placed = this.selected?.uid ? this.furnisher?.get(this.selected.uid) : null;
    if (placed) {
      // Meuble déplaçable : empreinte au sol (lisible même sur un meuble sombre) et léger reflet.
      this.footprint.scale.set(placed.half[0] * 2 + 0.12, 1, placed.half[1] * 2 + 0.12);
      placed.node.add(this.footprint);
    }
    if (this.selected)
      for (const m of this.selected.allMaterials) {
        m.emissive.copy(HIGHLIGHT);
        m.emissiveIntensity = placed ? 0.05 : 0.14;
      }
  }

  /** Rotation lente automatique (vitrine de la page d'accueil). */
  setAutoRotate(on: boolean) {
    this.orbit.autoRotate = on && !reducedMotion();
    this.orbit.autoRotateSpeed = 0.7;
  }

  dispose() {
    this.disposed = true;
    cancelAnimationFrame(this.raf);
    this.resizeObserver.disconnect();
    const el = this.renderer.domElement;
    el.removeEventListener('pointerdown', this.onPointerDown);
    el.removeEventListener('pointermove', this.onPointerMove);
    el.removeEventListener('pointerup', this.onPointerUp);
    window.removeEventListener('keydown', this.onKeyDown);
    window.removeEventListener('keyup', this.onKeyUp);
    window.removeEventListener('blur', this.onBlur);
    this.orbit.dispose();
    this.scene.traverse((o) => {
      const mesh = o as Mesh;
      if (mesh.isMesh) mesh.geometry.dispose();
    });
    for (const t of this.textureCache.values()) t.then((x) => x.dispose(), () => undefined);
    for (const t of this.proceduralTextures.values()) t.dispose();
    this.furnisher?.dispose();
    disposeSharedLoaders();
    this.renderer.dispose();
    el.remove();
  }

  // ------------------------------------------------------------------ interne

  /** Texture de public/textures (KTX2 compressée ou image), une instance par matériau (répétition propre). */
  private fileTexture(def: MaterialDef, path: string): Promise<Texture> {
    const key = `file:${def.id}:${path}`;
    let t = this.textureCache.get(key);
    if (!t) {
      const url = `${BASE}textures/${path}`;
      t = /\.ktx2$/i.test(path) ? sharedLoaders(this.renderer).ktx2.loadAsync(url) : this.textureLoader.loadAsync(url);
      this.textureCache.set(key, t);
      t.catch(() => this.textureCache.delete(key));
    }
    return t;
  }

  private applyVisibility() {
    const walking = this.mode === 'walk';
    for (const f of this.furniture)
      f.node.visible =
        this.furnished && (!f.isPlant || this.plants) && !(f.uid && this.furnisher?.isHidden(f.uid));
    // En vue extérieure les plafonds sont masqués pour voir l'intérieur d'en haut.
    for (const c of this.ceilingNodes) c.visible = walking;
    const focus = walking ? null : this.focusLevel;
    for (const l of this.levels) l.group.visible = walking || ((focus === null || l.index <= focus) && !this.hiddenLevels.has(l.index));
    const topVisible = this.levels.filter((l) => l.group.visible).map((l) => l.index);
    const roofLevelShown = topVisible.includes(this.levels[this.levels.length - 1]?.index ?? 0);
    for (const r of this.roofNodes)
      r.node.visible = walking || (focus === null && roofLevelShown && this.roofVisible && this.view !== 'plan');
    // Sous-sol : on retire le terrain pour le voir en maquette.
    const underground = focus !== null && this.isBelowGround(focus);
    for (const t of this.terrainNodes) t.visible = walking || !underground;
    this.rebuildColliders();
  }

  private rebuildColliders() {
    this.wallColliders = [];
    this.groundColliders = [];
    if (!this.house) return;
    const visible = (o: Object3D) => {
      for (let p: Object3D | null = o; p; p = p.parent) if (!p.visible) return false;
      return true;
    };
    this.house.traverse((o) => {
      if (!(o as Mesh).isMesh || !visible(o)) return;
      const k = resolveKind(o);
      if (k === 'wall' || k === 'window' || k === 'railing' || k === 'furniture' || k === 'door') this.wallColliders.push(o);
      else if (k === 'floor' || k === 'stairs' || k === 'terrain') this.groundColliders.push(o);
    });
  }

  private targetOffset(l: LevelEntry) {
    return this.view === 'exploded' && this.mode === 'orbit' ? this.levels.indexOf(l) * EXPLODE_GAP : 0;
  }

  private snapOffsets() {
    for (const l of this.levels) {
      l.offset = 0;
      l.group.position.y = l.baseY;
    }
    this.roofLift = 0;
    for (const r of this.roofNodes) r.node.position.y = r.baseY;
    this.house?.updateMatrixWorld(true);
  }

  /** Cadre la maison selon la vue courante. */
  private frame(animate: boolean) {
    if (this.bounds.isEmpty()) return;
    const center = this.bounds.getCenter(new Vector3());
    const size = this.bounds.getSize(new Vector3());
    const extra = this.view === 'exploded' ? (this.levels.length - 1) * EXPLODE_GAP + 2 : 0;
    const radius = Math.max(size.x, size.z, size.y + extra) * 0.5;
    const aspect = this.camera.aspect || 1;
    const fit = radius / Math.tan(MathUtils.degToRad(this.camera.fov / 2)) / Math.min(1, aspect * 0.9);
    const target = center.clone();
    target.y += extra / 2;
    let pos: Vector3;
    if (this.view === 'plan') {
      target.y = this.bounds.min.y;
      pos = target.clone().add(new Vector3(0, fit * 1.7, 0.01));
    } else {
      pos = target.clone().add(new Vector3(0.75, 0.62, 1).normalize().multiplyScalar(fit * 1.8));
    }
    if (animate && !reducedMotion()) {
      this.tween = { fromPos: this.camera.position.clone(), toPos: pos, fromTarget: this.orbit.target.clone(), toTarget: target, t: 0 };
    } else {
      this.camera.position.copy(pos);
      this.orbit.target.copy(target);
      this.orbit.update();
    }
  }

  private resize() {
    const w = this.container.clientWidth || 1;
    const h = this.container.clientHeight || 1;
    this.renderer.setSize(w, h, false);
    this.renderer.domElement.style.width = '100%';
    this.renderer.domElement.style.height = '100%';
    this.camera.aspect = w / h;
    this.applyInset(w, h);
    this.camera.updateProjectionMatrix();
  }

  private uiInset = 0;

  /** Décale le centre de la vue vers la gauche quand un panneau recouvre le bord droit (en px). */
  setUiInset(rightPx: number) {
    this.uiInset = rightPx;
    this.resize();
  }

  private applyInset(w: number, h: number) {
    if (this.uiInset > 0) this.camera.setViewOffset(w, h, this.uiInset / 2, 0, w, h);
    else this.camera.clearViewOffset();
  }

  private loop = () => {
    if (this.disposed) return;
    this.raf = requestAnimationFrame(this.loop);
    const now = performance.now();
    const dt = Math.min(0.05, (now - this.lastTime) / 1000);
    this.lastTime = now;
    this.update(dt);
    this.renderer.render(this.scene, this.camera);
  };

  /** Avance la simulation (exposé pour les tests : `viewer.update(dt)`). */
  update(dt: number) {
    // Vue éclatée : interpolation douce des niveaux et du toit.
    const k = reducedMotion() ? 1 : 1 - Math.exp(-dt * 7);
    for (const l of this.levels) {
      l.offset += (this.targetOffset(l) - l.offset) * k;
      l.group.position.y = l.baseY + l.offset;
    }
    const lift = this.view === 'exploded' && this.mode === 'orbit' ? 1.6 : 0;
    this.roofLift += (lift - this.roofLift) * k;
    for (const r of this.roofNodes) r.node.position.y = r.baseY + this.roofLift;

    for (const d of this.doors) {
      const target = d.open ? d.openY : d.closedY;
      const r = d.root.rotation;
      r.y += (target - r.y) * (reducedMotion() ? 1 : Math.min(1, dt * 8));
    }
    if (this.mode === 'walk') {
      this.updateWalk(dt);
      return;
    }
    if (this.tween) {
      const tw = this.tween;
      tw.t = Math.min(1, tw.t + dt / 0.9);
      const e = 1 - Math.pow(1 - tw.t, 3);
      this.camera.position.lerpVectors(tw.fromPos, tw.toPos, e);
      this.orbit.target.lerpVectors(tw.fromTarget, tw.toTarget, e);
      if (tw.t >= 1) this.tween = null;
    }
    this.orbit.update();
  }

  // --- Visite à la première personne

  private hitDistance(origin: Vector3, dir: Vector3, far: number): number | null {
    this.raycaster.set(origin, dir);
    this.raycaster.near = 0;
    this.raycaster.far = far;
    const hit = this.raycaster.intersectObjects(this.wallColliders, false)[0];
    return hit ? hit.distance : null;
  }

  private blocked(from: Vector3, dir: Vector3, dist: number): boolean {
    const origin = new Vector3();
    for (const h of [0.5, 1.3]) {
      origin.set(from.x, from.y + h, from.z);
      if (this.hitDistance(origin, dir, dist + BODY_RADIUS) !== null) return true;
    }
    return false;
  }

  private groundAt(x: number, y: number, z: number): number | null {
    this.raycaster.set(new Vector3(x, y + 0.7, z), new Vector3(0, -1, 0));
    this.raycaster.near = 0;
    this.raycaster.far = 6;
    const hit = this.raycaster.intersectObjects(this.groundColliders, false)[0];
    return hit ? hit.point.y : null;
  }

  /**
   * Sol sous le corps (centre + 4 points à 12 cm) : on garde le plus haut, pour ne pas
   * tomber dans une fente de quelques centimètres (jonction marche / palier, seuils).
   */
  private groundUnder(x: number, y: number, z: number): number | null {
    let best: number | null = null;
    for (const [dx, dz] of FOOT_SAMPLES) {
      const g = this.groundAt(x + dx, y, z + dz);
      if (g !== null && (best === null || g > best)) best = g;
    }
    return best;
  }

  /**
   * Un pas est permis s'il y a un sol et qu'il ne descend pas de plus d'une marche :
   * on ne tombe ni dans la trémie, ni entre les volées, ni par-dessus un garde-corps.
   */
  private canStep(x: number, z: number): boolean {
    const g = this.groundUnder(x, this.feet.y, z);
    return g !== null && g >= this.feet.y - MAX_STEP_DOWN;
  }

  private updateWalk(dt: number) {
    const k = this.keys;
    const fwd = (k.has('KeyW') || k.has('ArrowUp') ? 1 : 0) - (k.has('KeyS') || k.has('ArrowDown') ? 1 : 0) + this.moveInput.y;
    const side = (k.has('KeyD') || k.has('ArrowRight') ? 1 : 0) - (k.has('KeyA') || k.has('ArrowLeft') ? 1 : 0) + this.moveInput.x;
    const speed = k.has('ShiftLeft') || k.has('ShiftRight') ? 3.4 : 1.9;
    const sin = Math.sin(this.yaw), cos = Math.cos(this.yaw);
    const move = new Vector3(-sin * fwd + cos * side, 0, -cos * fwd - sin * side);
    if (move.lengthSq() > 1) move.normalize();
    move.multiplyScalar(speed * dt);

    // Collision axe par axe : on glisse le long des murs.
    if (move.x !== 0 && !this.blocked(this.feet, new Vector3(Math.sign(move.x), 0, 0), Math.abs(move.x))) {
      if (this.canStep(this.feet.x + move.x, this.feet.z)) this.feet.x += move.x;
    }
    if (move.z !== 0 && !this.blocked(this.feet, new Vector3(0, 0, Math.sign(move.z)), Math.abs(move.z))) {
      if (this.canStep(this.feet.x, this.feet.z + move.z)) this.feet.z += move.z;
    }

    const ground = this.groundUnder(this.feet.x, this.feet.y, this.feet.z);
    if (ground !== null) {
      if (ground >= this.feet.y) this.feet.y += (ground - this.feet.y) * Math.min(1, dt * 14);
      else this.feet.y = Math.max(ground, this.feet.y - 6 * dt);
    }

    this.camera.position.set(this.feet.x, this.feet.y + EYE, this.feet.z);
    this.camera.rotation.set(this.pitch, this.yaw, 0);
  }

  // --- Événements

  private ndcOf(e: PointerEvent) {
    const rect = this.renderer.domElement.getBoundingClientRect();
    return new Vector2(((e.clientX - rect.left) / rect.width) * 2 - 1, -((e.clientY - rect.top) / rect.height) * 2 + 1);
  }

  /** Premier objet visible et opaque sous le pointeur. */
  private hitUnder(ndc: Vector2) {
    if (!this.house) return null;
    this.raycaster.setFromCamera(ndc, this.camera);
    this.raycaster.near = 0;
    this.raycaster.far = 200;
    for (const hit of this.raycaster.intersectObject(this.house, true)) {
      let visible = true;
      for (let o: Object3D | null = hit.object; o; o = o.parent) if (!o.visible) visible = false;
      if (!visible) continue;
      const mat = (hit.object as Mesh).material as MeshStandardMaterial;
      if (mat?.transparent && mat.opacity < 0.5) continue; // on clique à travers les vitres
      return hit;
    }
    return null;
  }

  /** Glisser un meuble sélectionné : on l'attrape là où on a cliqué, sur le plan de son sol. */
  private startDrag(e: PointerEvent): boolean {
    const sel = this.selected;
    if (!sel?.uid || !this.furnisher) return false;
    const hit = this.hitUnder(this.ndcOf(e));
    if (!hit || furnitureRoot(hit.object) !== sel.node) return false;
    const floor = sel.node.getWorldPosition(new Vector3());
    const plane = new Plane(new Vector3(0, 1, 0), -floor.y);
    const at = this.raycaster.ray.intersectPlane(plane, new Vector3());
    if (!at) return false;
    this.drag = { uid: sel.uid, plane, grab: at.sub(floor), pointerId: e.pointerId };
    this.orbit.enabled = false;
    this.renderer.domElement.setPointerCapture(e.pointerId);
    this.renderer.domElement.style.cursor = 'grabbing';
    return true;
  }

  private updateDrag(e: PointerEvent) {
    const d = this.drag!;
    const sel = this.selected;
    if (!sel?.node.parent) return;
    this.raycaster.setFromCamera(this.ndcOf(e), this.camera);
    const at = this.raycaster.ray.intersectPlane(d.plane, new Vector3());
    if (!at) return;
    const local = sel.node.parent.worldToLocal(at.sub(d.grab));
    this.furnisher?.moveTo(d.uid, local.x, local.z, false);
  }

  private endDrag() {
    const d = this.drag;
    if (!d) return;
    this.drag = null;
    this.orbit.enabled = this.mode === 'orbit';
    this.renderer.domElement.style.cursor = '';
    this.furnisher?.saveMove(d.uid);
  }

  private onPointerDown = (e: PointerEvent) => {
    this.pointerDown = { x: e.clientX, y: e.clientY, moved: false };
    if (e.button === 0 && this.startDrag(e)) {
      this.pointerDown.moved = true; // un glisser n'est pas un clic de sélection
      return;
    }
    if (this.mode === 'walk') this.renderer.domElement.setPointerCapture(e.pointerId);
  };

  private onPointerMove = (e: PointerEvent) => {
    if (this.drag) {
      if (e.pointerId === this.drag.pointerId) this.updateDrag(e);
      return;
    }
    const p = this.pointerDown;
    if (!p) return;
    if (Math.hypot(e.clientX - p.x, e.clientY - p.y) > 5) p.moved = true;
    if (this.mode === 'walk') {
      this.yaw -= e.movementX * 0.0042;
      this.pitch = MathUtils.clamp(this.pitch - e.movementY * 0.0042, -1.35, 1.35);
    }
  };

  private onPointerUp = (e: PointerEvent) => {
    if (this.drag) this.endDrag();
    const p = this.pointerDown;
    this.pointerDown = null;
    if (!p || p.moved) return;
    this.pick(this.ndcOf(e));
  };

  /** Sélection d'un meuble (coordonnées normalisées -1..1). */
  pick(ndc: Vector2) {
    const hit = this.hitUnder(ndc);
    const door = hit ? this.doorOf(hit.object) : null;
    if (door && hit!.distance < 8) {
      door.open = !door.open;
      return;
    }
    const rootNode = hit ? furnitureRoot(hit.object) : null;
    const entry = rootNode ? this.furniture.find((f) => f.node === rootNode) : undefined;
    if (entry?.id) {
      this.select(entry.id, entry);
      this.events.onSelectFurniture?.(entry.id, entry.uid);
    } else {
      this.select(null);
      this.events.onSelectFurniture?.(null);
    }
  }

  private doorOf(o: Object3D | null) {
    for (let p = o; p; p = p.parent) {
      const d = this.doors.find((x) => x.root === p);
      if (d) return d;
    }
    return null;
  }

  /** Ouvre ou ferme la porte la plus proche devant soi (touche E en visite). */
  toggleNearestDoor() {
    const fwd = new Vector3(-Math.sin(this.yaw), 0, -Math.cos(this.yaw));
    let best: (typeof this.doors)[number] | null = null, bestD = 2.2;
    for (const d of this.doors) {
      const p = d.root.getWorldPosition(new Vector3()).sub(this.feet);
      p.y = 0;
      const dist = p.length();
      if (dist < bestD && p.normalize().dot(fwd) > 0.2) { best = d; bestD = dist; }
    }
    if (best) best.open = !best.open;
  }

  /** Ouvre (true) ou ferme (false) toutes les portes. */
  setDoorsOpen(open: boolean) {
    for (const d of this.doors) d.open = open;
  }

  /** Sélectionne un emplacement de l'aménagement (depuis l'UI). */
  selectUid(uid: string | null) {
    const entry = uid ? this.furniture.find((f) => f.uid === uid) : undefined;
    this.select(entry?.id ?? null, entry);
  }

  private onKeyDown = (e: KeyboardEvent) => {
    if (this.mode !== 'walk') return;
    if ((e.target as HTMLElement)?.tagName === 'INPUT') return;
    if (e.code === 'Escape') {
      this.setMode('orbit');
      return;
    }
    if (e.code === 'KeyE') {
      this.toggleNearestDoor();
      return;
    }
    if (e.code.startsWith('Arrow')) e.preventDefault();
    this.keys.add(e.code);
  };

  private onKeyUp = (e: KeyboardEvent) => {
    this.keys.delete(e.code);
  };

  private onBlur = () => {
    this.keys.clear();
    this.endDrag();
  };
}



export interface SunSite { lat: number; lon: number; northDeg: number }

/** Position du soleil (approximation NOAA, ± 1°) : altitude et azimut (depuis le nord, sens horaire), en radians. */
export function solarPosition(date: Date, lat: number, lon: number) {
  const rad = Math.PI / 180;
  const start = Date.UTC(date.getUTCFullYear(), 0, 0);
  const day = Math.floor((date.getTime() - start) / 86400000);
  const utcMin = date.getUTCHours() * 60 + date.getUTCMinutes();
  const decl = 23.44 * rad * Math.sin((2 * Math.PI * (284 + day)) / 365);
  const B = (2 * Math.PI * (day - 81)) / 364;
  const eot = 9.87 * Math.sin(2 * B) - 7.53 * Math.cos(B) - 1.5 * Math.sin(B);
  const H = ((utcMin + 4 * lon + eot) / 4 - 180) * rad;
  const phi = lat * rad;
  const alt = Math.asin(Math.sin(phi) * Math.sin(decl) + Math.cos(phi) * Math.cos(decl) * Math.cos(H));
  const az = Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(phi) - Math.tan(decl) * Math.cos(phi)) + Math.PI;
  return { alt, az };
}
