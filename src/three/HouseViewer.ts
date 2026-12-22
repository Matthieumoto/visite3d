/**
 * HouseViewer : la maison en 3D, sans dépendance à React. L'interface appelle les méthodes publiques.
 *
 * Il assemble des pièces indépendantes : HouseModel (étages, visibilité), Surfaces (peintures, sols, façade, boiseries),
 * Lighting (soleil, lampes, lumière intérieure), WalkController et DoorSystem (visite à pied), OrbitView (vue d'en haut),
 * FurnitureManager (meubles), Pointer et WalkKeys (souris, doigt, clavier).
 */
import {
  MathUtils, PerspectiveCamera, Raycaster, SRGBColorSpace, Scene, Vector2, Vector3, WebGLRenderer,
  type Mesh, type MeshStandardMaterial, type Object3D,
} from 'three';
import { nearestRoom } from '../layout/rooms';
import type { AppData, Layout, MaterialTarget, PlanData, Point2, Property, SurfaceFinish } from '../types';
import { within } from '../patience';
import type { NavMode, Place, Touched, UiInset, ViewMode, ViewerEvents, ViewerOptions } from './viewerTypes';
import { FurnitureManager, type PlacedItem, type Standpoint } from './FurnitureManager';
import { OrbitView } from './OrbitView';
import { Pointer } from './Pointer';
import { SelectionFrame } from './SelectionFrame';
import { WalkKeys } from './WalkKeys';
import { furnitureRoot, levelOf } from './conventions';
import { OUTSIDE } from './furniture/arrival';
import { castersOf, groundKeyOf, rugsOf } from './furniture/groundMarks';
import { canBeSeen, indoorsOf } from './furniture/visibility';
import { loadHouseFiles, type HouseFiles } from './house/files';
import { HouseModel } from './house/HouseModel';
import { Surfaces } from './house/Surfaces';
import { lookOf } from './house/look';
import { mergeStatic } from './house/mergeStatic';
import { stairsCenter } from './house/stairs';
import { blocksSun } from './render/blocksSun';
import { ContactShadows } from './render/contactShadows';
import type { SunSite } from './render/daylight';
import { LibMaterials } from './render/libMaterials';
import { Lighting, lampsOf, type LampMode } from './render/lighting';
import { Mirrors } from './render/mirrors';
import { loadPicture } from './render/pictures';
import { doorsOf, viewpointOf } from './viewpoint';
import { WalkController, collisionWorldFromScene, doorsFromScene, type DoorSystem } from './walk';

export type { NavMode, Place, Touched, UiInset, ViewMode, ViewerEvents, ViewerOptions } from './viewerTypes';

const BASE = import.meta.env.BASE_URL;
/** Champ de vision vertical pendant la visite : plus ouvert sur un écran en hauteur. */
const WALK_FOV = { landscape: 66, portrait: 80 };
const MAX_PITCH = 1.35;
/** Une porte s'ouvre au clic ou à la touche E jusqu'à cette distance (m). */
const DOOR_REACH = { click: 8, key: 2.4 };
const MAX_FRAME = 0.05;
/** Dans l'épaisseur d'une porte, on est encore dans une pièce (m). */
const DOORWAY = 0.5;
/** Vitesse à laquelle la vue se recentre quand un panneau s'ouvre (1/s), et la tête tourne avec les flèches (rad/s). */
const RECENTER_RATE = 9;
const TURN_RATE = 1.7;
/** Ce qu'on voit autour d'un meuble cadré seul, au jardin (m). */
const ITEM_AROUND = 2.2;
/** Place toujours comptée pour la maison, même si un panneau couvre tout un petit écran (part de sa hauteur). */
const MIN_FREE = 0.2;
/** Autour de l'escalier (m), on voit les deux étages : leurs meubles restent affichés. */
const STAIR_VIEW = 3.2;
/** Finesse de ce qu'on dessine par les fenêtres de la maison fermée, et pas (m) auquel on revoit ce choix en bougeant. */
const DETAIL = { desktop: 30, phone: 18, step: 1 };
/** Les images de la maison en retard de plus de ça se poseront plus tard, sur une couleur unie (ms). */
const PICTURES = 8000;
/** Miroirs calculés à la fois, et finesse de leur reflet. */
const REFLECTIONS = { desktop: { count: 2, scale: 0.75 }, phone: { count: 1, scale: 0.45 } };

const media = (query: string) => typeof window !== 'undefined' && window.matchMedia(query).matches;
const reducedMotion = () => media('(prefers-reduced-motion: reduce)');
const coarsePointer = media('(pointer: coarse)');

export class HouseViewer {
  readonly renderer: WebGLRenderer;
  readonly camera = new PerspectiveCamera(42, 1, 0.05, 400);
  private readonly scene = new Scene();
  private readonly lighting: Lighting;
  private readonly mirrors: Mirrors;
  /** La vue d'en haut : l'interface la tourne et l'approche au clavier. */
  readonly orbit: OrbitView;
  private readonly pointer: Pointer;
  private readonly keys: WalkKeys;
  private readonly selection = new SelectionFrame();
  private readonly contact = new ContactShadows();
  private readonly raycaster = new Raycaster();
  private readonly resizeObserver: ResizeObserver;

  private data: AppData | null = null;
  private property: Property | null = null;
  private plan: PlanData | null = null;
  private house: HouseModel | null = null;
  private surfaces: Surfaces | null = null;
  private lib: LibMaterials | null = null;
  private furnisher: FurnitureManager | null = null;
  private walker: WalkController | null = null;
  /** Portes de la maison (état, ouverture, écoute des changements). */
  doors: DoorSystem | null = null;

  private mode: NavMode = 'orbit';
  private view: ViewMode = 'model';
  private focusLevel: number | null = null;
  private readonly hiddenLevels = new Set<number>();
  private roofVisible = true;
  private furnished = true;
  private readonly stairs = new Vector3(Infinity, 0, Infinity);
  /** Étages dont on montre les meubles pendant la visite. */
  private shownLevels = '';
  /** D'où l'on a choisi les meubles à dessiner. */
  private readonly lookedFrom = new Vector3();
  /** Le toit ou un étage se soulève, se repose ou s'écarte. */
  private lifting = false;
  private standpoint: Standpoint = OUTSIDE;
  /** Dernier étage et dernière pièce annoncés. */
  private whereabouts = '';
  private doorNear: string | null = null;

  private yaw = 0;
  private pitch = 0;
  private selectedUid: string | null = null;
  private dragged: string | null = null;
  /** Bords recouverts par des panneaux (px), et décalage de la vue qui en découle. */
  private inset: UiInset = { left: 0, right: 0, bottom: 0 };
  private readonly shift = new Vector2();
  /** Où sont les meubles : rien à recalculer au sol quand seule une couleur change. */
  private groundKey = '';

  private raf = 0;
  private lastTime = performance.now();
  private active = true;
  /** Rien ne se dessine avant `warmUp` : préparer deux fois les matières ralentirait l'arrivée. */
  private warm = false;
  private disposed = false;

  constructor(private readonly container: HTMLElement, private readonly events: ViewerEvents = {}, { showcase = false }: ViewerOptions = {}) {
    this.renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
    // Téléphone : moins de pixels et une ombre plus légère, sa carte graphique est vite saturée.
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, coarsePointer ? 1.5 : 2));
    this.renderer.outputColorSpace = SRGBColorSpace;
    this.renderer.setClearColor(0x000000, 0);
    const el = this.renderer.domElement;
    container.appendChild(el);

    this.lighting = new Lighting(this.renderer, this.scene, { light: coarsePointer });
    this.mirrors = new Mirrors(this.renderer, this.scene, { ...(coarsePointer ? REFLECTIONS.phone : REFLECTIONS.desktop), patch: this.lighting.patch });
    this.camera.rotation.order = 'YXZ';
    this.orbit = new OrbitView(this.camera, el, reducedMotion);
    this.pointer = new Pointer(el, {
      isWalking: () => this.mode === 'walk',
      look: (yaw, pitch) => this.look(yaw, pitch),
      click: (ndc) => { if (!showcase) this.pick(ndc); },
      grab: (ndc) => !showcase && this.grab(ndc),
      drag: (ndc) => this.drag(ndc),
      release: (cancelled) => this.release(cancelled),
    });
    this.keys = new WalkKeys({
      active: () => this.mode === 'walk',
      leave: () => {
        if (this.selectedUid) this.choose(null);
        else this.setMode('orbit');
      },
      door: () => this.toggleNearestDoor(),
    });
    if (showcase) {
      this.orbit.controls.enableZoom = this.orbit.controls.enablePan = false;
      el.style.touchAction = 'pan-y';
    }

    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(container);
    this.resize();
    this.loop();
  }

  // ------------------------------------------------------------------ chargement

  /** Charge la maison d'un bien, sa lumière et ses matières. Les meubles viennent ensuite (`openLayout`) : ils retarderaient tout. */
  async load(property: Property, data: AppData, plan: PlanData | null = null): Promise<void> {
    if (!property.model) throw new Error(`Le bien ${property.id} n’a pas encore de modèle 3D.`);
    const [files] = await Promise.all([loadHouseFiles(BASE, property, plan), this.contact.load(BASE)]);
    if (this.disposed) {
      files.volume?.dispose();
      return;
    }
    this.data = data;
    this.property = property;
    this.plan = plan;
    this.build(files);
    await within(Promise.all([this.surfaces!.ready(), this.lib?.ready()]), PICTURES);
  }

  /** Prépare les matières, puis montre la maison : la première image ne saccade pas. */
  async warmUp(): Promise<void> {
    const { renderer, scene, camera } = this;
    if (this.surfaces) await within(this.surfaces.ready(), PICTURES);
    if (this.disposed) return;
    await renderer.compileAsync(scene, camera);
    if (this.disposed) return;
    renderer.render(scene, camera);
    this.warm = true;
  }

  /** Hors de l'écran, rien ne tourne. */
  setActive(active: boolean): void {
    this.active = active;
  }

  private build({ root, volume, library }: HouseFiles): void {
    this.clear();
    this.lighting.setVolume(volume);
    const anisotropy = Math.min(8, this.renderer.capabilities.getMaxAnisotropy());
    this.lib = library && new LibMaterials(library, { base: BASE, patch: this.lighting.patch, anisotropy });
    this.surfaces = new Surfaces(this.data?.materials.materials ?? [], {
      lib: this.lib, patch: this.lighting.patch, anisotropy, loadTexture: (path) => loadPicture(`${BASE}textures/${path}`),
    });

    // Collisions et portes se lisent sur la maison d'origine, avant la fusion des maillages.
    const world = collisionWorldFromScene(root);
    this.doors = doorsFromScene(root, { initial: 'open', duration: reducedMotion() ? 0 : undefined });
    root.traverse((o) => {
      if (!(o as Mesh).isMesh) return;
      o.castShadow = blocksSun((o as Mesh).material);
      o.receiveShadow = true;
    });
    this.stairs.copy(stairsCenter(root));
    mergeStatic(root);

    this.house = new HouseModel(root);
    this.surfaces.attach(root);
    this.paintHouse();
    this.scene.add(root);
    this.walker = new WalkController({ world, doors: this.doors, obstacles: () => this.furnisher?.obstacles({ fixedOnly: !this.furnished }) ?? [] });
    this.lighting.frame(this.house.site);
    this.refreshView();
    this.frame(false);
  }

  private clear(): void {
    this.select(null);
    this.mirrors.collect([]);
    this.furnisher?.dispose();
    this.furnisher = null;
    this.surfaces?.dispose();
    this.lib?.dispose();
    const root = this.house?.root;
    if (!root) return;
    root.removeFromParent();
    root.traverse((o) => { if ((o as Mesh).isMesh) (o as Mesh).geometry.dispose(); });
    this.house = null;
  }

  // ------------------------------------------------------------------ aménagement

  /**
   * Ouvre l'aménagement du bien, avec les modifications enregistrées. Les meubles arrivent quand on appelle ensuite `init`, ou
   * `importState` pour un lien reçu. `keep: false` : rien n'est lu ni enregistré.
   */
  openLayout(layout: Layout, { keep = true }: { keep?: boolean } = {}): FurnitureManager | null {
    const { data, house } = this;
    if (!data || !house) return null;
    const f = new FurnitureManager(data, layout, {
      levelGroup: (i) => house.level(i)?.group ?? null,
      floorLocalY: (i) => house.floorY(i) - (house.level(i)?.baseY ?? 0),
      libMaterial: (name, color) => this.lib?.get(name, { color }) ?? null,
      dress: async (names) => { await this.lib?.ready(names); },
      decorate: (placed) => placed.materials.forEach(this.lighting.patch),
      onChange: () => this.refreshLayout(),
      onArrival: (arrival) => this.events.onArrival?.(arrival),
      shutDoors: () => this.doors?.shut,
    }, this.plan, keep ? {} : { storage: null });
    f.favour(this.standpoint);
    this.furnisher = f;
    this.paintHouse();
    return f;
  }

  /** Gestionnaire de l'aménagement (null si le bien n'en a pas). */
  get layout(): FurnitureManager | null {
    return this.furnisher;
  }

  /** Montre ou cache les meubles, sans rien enregistrer. */
  setFurnished(on: boolean): void {
    this.furnished = on;
    if (!on) this.choose(null);
    this.refreshLayout();
  }

  /** Tout ce qui dépend des meubles : visibilité, ombres au sol, lampes, peintures de pièce, sélection. */
  private refreshLayout(): void {
    this.showFurniture();
    this.mirrors.collect((this.furnisher?.items() ?? []).map((p) => p.node));
    this.paintHouse();
    this.refreshChoice();
    const ground = (this.furnisher?.items() ?? []).filter((p) => this.isShown(p)).map(groundKeyOf).join();
    if (ground !== this.groundKey) this.refreshGround();
    this.groundKey = ground;
    this.events.onLayoutChange?.();
  }

  /** Ce que le visiteur a sous les yeux change : si des meubles arrivent encore, ceux-là passent devant. */
  private favour(level: number | null, room: string | null = null): void {
    this.standpoint = { level, room };
    this.furnisher?.favour(this.standpoint);
  }

  private isShown(p: PlacedItem): boolean {
    if (this.furnisher?.isHidden(p.uid)) return false;
    return this.furnished || !!p.item.fixed;
  }

  private showFurniture(): void {
    const levels = this.shownLevels ? new Set(this.shownLevels.split(',').map(Number)) : null;
    const sight = {
      levels, indoors: this.fromOutside && this.house ? indoorsOf(this.plan, this.house.bounds) : null,
      eye: this.lookedFrom.copy(this.camera.position), finest: coarsePointer ? DETAIL.phone : DETAIL.desktop,
    };
    for (const p of this.furnisher?.items() ?? []) p.node.visible = this.isShown(p) && canBeSeen(p, sight);
  }

  /** Vrai quand on regarde la maison fermée de dehors : du jardin, ou d'en haut avec son toit. */
  private get fromOutside(): boolean {
    if (this.mode === 'walk') return this.whereabouts.endsWith(':null');
    return this.view === 'model' && this.focusLevel === null && this.roofVisible && !this.hiddenLevels.size && !this.lifting;
  }

  /** Ombres de contact, ombres portées et lampes : à refaire dès qu'un meuble bouge. */
  private refreshGround(): void {
    const { house, furnisher } = this;
    if (!house || !furnisher) return;
    const shown = furnisher.items().filter((p) => this.isShown(p));
    for (const { index, group } of house.levels) {
      const here = shown.filter((p) => p.item.level === index);
      this.contact.update(index, group, castersOf(here), rugsOf(here));
    }
    this.lib?.setLamps(this.lighting.lampLevel);
    this.lighting.setLamps(lampsOf(shown));
    this.lighting.requestShadows();
  }

  /** null si le meuble est retiré, caché, ou parti avec son étage. */
  private visibleItem(uid: string): PlacedItem | null {
    const p = this.furnisher?.get(uid);
    return p && this.isShown(p) && this.house?.level(p.item.level)?.lid.wanted ? p : null;
  }

  /** Ce qu'on ne voit plus n'est plus choisi. */
  private refreshChoice(): void {
    const item = this.selectedUid ? this.visibleItem(this.selectedUid) : null;
    if (this.selectedUid && !item) this.choose(null);
    else this.selection.show(item);
  }

  // ------------------------------------------------------------------ vue

  getLevelIndexes(): number[] {
    return this.house?.levels.map((l) => l.index) ?? [];
  }

  setLevelVisible(index: number, visible: boolean): void {
    if (visible) this.hiddenLevels.delete(index);
    else this.hiddenLevels.add(index);
    this.refreshView();
  }

  /** Maison de poupée : montre les étages jusqu'à `index`, sans toit. null = toute la maison. */
  setFocusLevel(index: number | null): void {
    this.focusLevel = index;
    this.favour(index);
    this.refreshView();
  }

  getFocusLevel(): number | null {
    return this.focusLevel;
  }

  isBelowGround(index: number): boolean {
    return this.house?.isBelowGround(index) ?? false;
  }

  setRoofVisible(visible: boolean): void {
    this.roofVisible = visible;
    this.refreshView();
  }

  setView(view: ViewMode): void {
    this.view = view;
    this.refreshView();
    if (this.mode === 'orbit') this.frame(true);
  }

  getView(): ViewMode {
    return this.view;
  }

  setAutoRotate(on: boolean): void {
    this.orbit.setAutoRotate(on);
  }

  setMode(mode: NavMode): void {
    if (mode === this.mode || !this.house) return;
    this.mode = mode;
    this.pointer.cancel();
    this.keys.reset();
    if (mode === 'walk') this.startWalk();
    else this.endWalk();
    this.fitCamera();
    this.events.onModeChange?.(mode);
  }

  private startWalk(): void {
    const { house } = this;
    this.orbit.leave();
    this.view = 'model';
    house!.snap();
    this.refreshView();
    this.doors?.closeAll({ instant: true });
    this.doors?.setAuto(true);
    this.teleport(house!.spawn.x, house!.spawn.y, house!.spawn.z, house!.spawnYaw);
    this.lighting.setWalking(true, this.camera.position);
  }

  getMode(): NavMode {
    return this.mode;
  }

  /** Emmène dans une pièce : debout près de sa porte pendant la visite, au-dessus d'elle sinon. */
  goTo(roomId: string): void {
    const level = this.plan?.levels.find((l) => l.rooms.some((r) => r.id === roomId));
    const room = level?.rooms.find((r) => r.id === roomId);
    if (!level || !room || !this.house) return;
    const floor = this.house.floorY(level.index);
    if (this.mode === 'walk') {
      const { at, yaw } = viewpointOf(room, doorsOf(room.polygon, level.walls.flatMap((w) => w.openings)));
      this.teleport(at[0], floor, -at[1], yaw, -0.06);
      return;
    }
    this.setFocusLevel(level.index);
    this.favour(level.index, roomId);
    const xs = room.polygon.map((p) => p[0]), ys = room.polygon.map((p) => p[1]);
    this.orbit.room({ floor: [Math.min(...xs), Math.max(...xs), -Math.max(...ys), -Math.min(...ys)], y: floor, free: this.freeArea });
  }

  /** Place du visiteur, lue à chaque image par la carte, et inclinaison de sa tête (rad, vers le haut). */
  get place(): Place & { pitch: number } {
    const { feet } = this;
    return { level: this.house?.levelAt(feet.y) ?? 0, at: [feet.x, -feet.z], yaw: this.yaw, pitch: this.pitch };
  }

  /** D'où l'on regarde (rad), 0 = depuis la rue, sens trigonométrique vu de dessus. */
  get azimuth(): number {
    return this.mode === 'walk' ? this.yaw : this.orbit.azimuth;
  }

  /** Étage et point du plan sous le pointeur : où poser un meuble lâché sur la maison. */
  planPointAt(clientX: number, clientY: number): { level: number; at: Point2 } | null {
    const hit = this.hitUnder(this.pointer.ndc({ clientX, clientY }));
    const level = hit && levelOf(hit.object);
    if (level === null || !this.house) return null;
    const local = this.house.level(level)!.group.worldToLocal(hit!.point.clone());
    return this.furnisher ? { level, at: this.furnisher.toPlan(level, local.x, local.z) } : null;
  }

  /** Montre un meuble : tourne la tête vers lui pendant la visite, cadre ses abords sinon. */
  lookAt(uid: string): void {
    const item = this.furnisher?.get(uid);
    if (!item) return;
    const { x, y, z } = item.node.getWorldPosition(new Vector3());
    if (this.mode === 'walk') {
      const eye = this.camera.position;
      this.yaw = Math.atan2(eye.x - x, eye.z - z);
      this.pitch = 0;
      this.look(0, Math.atan2(y + item.height / 2 - eye.y, Math.hypot(x - eye.x, z - eye.z)));
      return;
    }
    const reach = Math.hypot(...item.half) + ITEM_AROUND;
    this.orbit.room({ floor: [x - reach, x + reach, z - reach, z + reach], y, free: this.freeArea });
  }

  private endWalk(): void {
    this.shownLevels = '';
    this.whereabouts = '';
    this.favour(this.focusLevel);
    this.announceDoor(null);
    this.doors?.setAuto(false);
    this.doors?.openAll();
    this.lighting.setWalking(false, this.camera.position);
    this.refreshView();
    this.orbit.back();
    this.frame(true);
  }

  /** Pose le visiteur (coordonnées de la scène) sur la place libre la plus proche. */
  teleport(x: number, y: number, z: number, yaw = this.yaw, pitch = 0): void {
    this.walker?.teleport(x, y, z);
    this.yaw = yaw;
    this.pitch = pitch;
    this.placeEye();
  }

  /** Position des pieds du visiteur. */
  get feet(): Vector3 {
    return this.walker?.feet ?? new Vector3();
  }

  /** Bords de l'écran recouverts par des panneaux (px) : la vue se centre dans ce qui reste. */
  setUiInset(inset: UiInset): void {
    this.inset = inset;
    if (this.orbit.framed) this.frame(true);
  }

  private get freeArea(): [number, number] {
    const w = this.container.clientWidth || 1, h = this.container.clientHeight || 1;
    const { left = 0, right = 0, bottom = 0 } = this.inset;
    return [Math.max(MIN_FREE, (w - left - right) / h), Math.max(MIN_FREE, (h - bottom) / h)];
  }

  /** Fait glisser la vue vers le centre de la partie visible. */
  private recenter(dt: number): void {
    const { left = 0, right = 0, bottom = 0 } = this.inset;
    const wanted = new Vector2((right - left) / 2, bottom / 2);
    if (wanted.distanceTo(this.shift) < 0.5) return;
    this.shift.lerp(wanted, reducedMotion() ? 1 : 1 - Math.exp(-RECENTER_RATE * dt));
    if (wanted.distanceTo(this.shift) < 0.5) this.shift.copy(wanted);
    this.fitCamera();
  }

  private refreshView(): void {
    this.house?.show({
      walking: this.mode === 'walk', exploded: this.view === 'exploded', plan: this.view === 'plan',
      focus: this.focusLevel, roof: this.roofVisible, hidden: this.hiddenLevels,
    }, this.mode === 'orbit' && !reducedMotion());
    this.lifting = this.mode === 'orbit';
    this.showFurniture();
    this.refreshChoice();
    this.lighting.requestShadows();
  }

  private frame(animate: boolean): void {
    const { house } = this;
    if (!house) return;
    this.orbit.frame({ bounds: house.bounds, plan: this.view === 'plan', extra: this.view === 'exploded' ? house.explodedExtra : 0, free: this.freeArea }, animate);
  }

  private resize(): void {
    const w = this.container.clientWidth || 1, h = this.container.clientHeight || 1;
    this.renderer.setSize(w, h, false);
    Object.assign(this.renderer.domElement.style, { width: '100%', height: '100%', display: 'block' });
    this.camera.aspect = w / h;
    this.fitCamera();
    if (this.orbit.framed && this.mode === 'orbit') this.frame(false);
  }

  private fitCamera(): void {
    const w = this.container.clientWidth || 1, h = this.container.clientHeight || 1;
    this.camera.fov = this.mode === 'walk' ? (w >= h ? WALK_FOV.landscape : WALK_FOV.portrait) : this.orbit.fov;
    if (this.shift.lengthSq()) this.camera.setViewOffset(w, h, this.shift.x, this.shift.y, w, h);
    else this.camera.clearViewOffset();
    this.camera.updateProjectionMatrix();
  }

  // ------------------------------------------------------------------ surfaces et lumière

  /** Peint une surface de toute la maison, sans rien enregistrer. */
  setMaterial(target: MaterialTarget, materialId: string, color?: string): void {
    this.surfaces?.set(target, { materialId, color });
  }

  /** Ce qui habille une surface en ce moment. */
  surfaceOf({ target, room, level }: Touched): SurfaceFinish | null {
    return this.surfaces?.choiceFor(target, room, level) ?? null;
  }

  /** L'aspect réel du bien, puis les choix du visiteur : toute la maison, puis pièce par pièce. L'ambiance colore aussi le jour. */
  private paintHouse(): void {
    const { surfaces, property, furnisher } = this;
    if (!surfaces) return;
    surfaces.setHouse({ ...lookOf(property), ...furnisher?.houseFinishes() });
    for (const [level, id] of Object.entries(property?.look?.floorByLevel ?? {})) surfaces.setLevelFloor(Number(level), id);
    surfaces.setRooms(furnisher?.finishes() ?? {});
    this.lighting.setMood(furnisher?.ambiances().find((a) => a.id === furnisher.ambiance)?.light ?? null);
  }

  /** Lampes : allumées quand le jour baisse, toujours, ou jamais. */
  setLampMode(mode: LampMode): void {
    this.lighting.setLampMode(mode);
    this.lib?.setLamps(this.lighting.lampLevel);
  }

  /** Soleil réel à cette date et cette heure. Le soir, les lampes s'allument. */
  setSun(date: Date, site: SunSite): { altitude: number; azimuth: number } {
    const position = this.lighting.setSun(date, site);
    this.lib?.setLamps(this.lighting.lampLevel);
    return position;
  }

  // ------------------------------------------------------------------ sélection

  getSelectedUid(): string | null {
    return this.selectedUid;
  }

  /** Choisit un meuble depuis l'interface (sans la prévenir en retour). */
  selectUid(uid: string | null): void {
    this.select(uid);
  }

  private choose(uid: string | null): void {
    this.select(uid);
    this.events.onSelectFurniture?.(uid);
  }

  private select(uid: string | null): void {
    const item = uid ? this.visibleItem(uid) : null;
    this.selectedUid = item?.uid ?? null;
    this.selection.show(item);
    this.selection.setBlocked(false);
  }

  /** Clic : pendant la visite une porte s'ouvre ou se ferme ; un meuble se choisit ; un mur, un sol, une porte se peint. */
  pick(ndc: Vector2): void {
    const hit = this.hitUnder(ndc);
    const door = hit && this.mode === 'walk' ? this.doors?.byNode(hit.object) ?? null : null;
    if (door && hit!.distance < DOOR_REACH.click) {
      this.doors!.toggle(door);
      return;
    }
    const uid = (hit && furnitureRoot(hit.object)?.userData.uid as string | undefined) ?? null;
    this.choose(uid);
    this.events.onSelectSurface?.(uid || !hit ? null : this.surfaces?.at(hit.object) ?? null);
  }

  /** Premier objet visible sous le pointeur. On clique à travers les fenêtres, pas à travers une porte vitrée. */
  private hitUnder(ndc: Vector2) {
    if (!this.house) return null;
    this.raycaster.setFromCamera(ndc, this.camera);
    return this.raycaster.intersectObject(this.house.root, true).find(({ object }) => {
      for (let o: Object3D | null = object; o; o = o.parent) if (!o.visible) return false;
      const { transparent, opacity } = (object as Mesh).material as MeshStandardMaterial;
      return !(transparent && opacity < 0.5) || !!this.doors?.byNode(object);
    }) ?? null;
  }

  // ------------------------------------------------------------------ glisser un meuble

  private grab(ndc: Vector2): boolean {
    const uid = this.selectedUid;
    if (!uid || !this.furnisher) return false;
    const hit = this.hitUnder(ndc);
    if (!hit || furnitureRoot(hit.object)?.userData.uid !== uid) return false;
    this.furnisher.beginGesture();
    this.furnisher.dragTo(uid, this.raycaster);
    this.dragged = uid;
    this.orbit.held = true;
    this.renderer.domElement.style.cursor = 'grabbing';
    return true;
  }

  private drag(ndc: Vector2): void {
    if (!this.dragged || !this.furnisher) return;
    this.orbit.enabled = false;
    this.raycaster.setFromCamera(ndc, this.camera);
    const free = this.furnisher.dragTo(this.dragged, this.raycaster);
    this.selection.setBlocked(!free);
    this.refreshGround();
  }

  private release(cancelled: boolean): void {
    this.dragged = null;
    this.orbit.held = false;
    this.orbit.enabled = this.mode === 'orbit';
    this.renderer.domElement.style.cursor = '';
    if (cancelled) this.furnisher?.cancelGesture();
    else this.furnisher?.endGesture();
    this.selection.setBlocked(false);
    this.refreshGround();
  }

  /** Pousse le meuble choisi de (dx, dz) mètres, comme s'il glissait. Faux s'il est bloqué. `layout.saveMove` termine la série. */
  pushSelected(dx: number, dz: number): boolean {
    const item = this.selectedUid ? this.furnisher?.get(this.selectedUid) : null;
    if (!item) return false;
    const { x, z } = item.node.position;
    const moved = this.furnisher!.moveTo(item.uid, x + dx, z + dz, false);
    this.refreshGround();
    return moved;
  }

  // ------------------------------------------------------------------ visite à pied

  /** Joystick tactile : x = côté, y = avant / arrière, de -1 à 1. */
  readonly setMoveInput = (x: number, y: number): void => this.keys.setStick(x, y);

  /** Ouvre ou ferme la porte la plus proche devant soi (touche E). */
  toggleNearestDoor(): void {
    const id = this.nearestDoor();
    if (id) this.doors!.toggle(id);
  }

  private nearestDoor(): string | null {
    return (this.walker && this.doors?.nearest({ ...this.walker.player, yaw: this.yaw }, DOOR_REACH.key)) ?? null;
  }

  /** Prévient l'interface quand la porte à portée de main, ou son état, change. */
  private announceDoor(id: string | null): void {
    const open = id !== null && this.doors!.get(id)!.state.startsWith('open');
    const key = id && `${id}:${open}`;
    if (key === this.doorNear) return;
    this.doorNear = key;
    this.events.onDoorNear?.(id ? { open } : null);
  }

  setDoorsOpen(open: boolean): void {
    this.doors?.[open ? 'openAll' : 'closeAll']();
  }

  private look(yaw: number, pitch: number): void {
    this.yaw += yaw;
    this.pitch = MathUtils.clamp(this.pitch + pitch, -MAX_PITCH, MAX_PITCH);
  }

  private placeEye(): void {
    const { walker } = this;
    if (!walker) return;
    this.camera.position.set(walker.feet.x, walker.eyeY, walker.feet.z);
    this.camera.rotation.set(this.pitch, this.yaw, 0);
    this.showNearLevels();
  }

  /** Pendant la visite, les meubles de l'autre étage ne se voient que depuis l'escalier : ailleurs on les cache. */
  private showNearLevels(): void {
    const { house, walker } = this;
    if (!house || !walker) return;
    const here = house.levelAt(walker.feet.y);
    const room = nearestRoom(this.plan, here, [walker.feet.x, -walker.feet.z], DOORWAY)?.id ?? null;
    const moved = `${here}:${room}` !== this.whereabouts;
    if (moved) {
      this.whereabouts = `${here}:${room}`;
      this.favour(room ? here : null, room);
      this.events.onRoomChange?.(here, room);
    }
    const nearStairs = Math.hypot(walker.feet.x - this.stairs.x, walker.feet.z - this.stairs.z) < STAIR_VIEW;
    const levels = nearStairs ? house.levels.map((l) => l.index) : [here];
    const key = levels.join(',');
    if (key === this.shownLevels && !moved) return;
    this.shownLevels = key;
    this.showFurniture();
  }

  // ------------------------------------------------------------------ boucle

  private loop = (): void => {
    if (this.disposed) return;
    this.raf = requestAnimationFrame(this.loop);
    const now = performance.now();
    if (!this.active) {
      this.lastTime = now;
      return;
    }
    this.update(Math.min(MAX_FRAME, (now - this.lastTime) / 1000));
    this.lastTime = now;
    if (!this.warm) return;
    this.mirrors.render(this.camera, this.mode === 'walk');
    this.renderer.render(this.scene, this.camera);
  };

  /** Avance la simulation de `dt` secondes (exposé pour les tests). */
  update(dt: number): void {
    const walking = this.mode === 'walk';
    this.recenter(dt);
    const lifting = this.house?.animate(dt, this.view === 'exploded' && !walking, reducedMotion()) ?? false;
    if (walking && this.walker) {
      this.look(this.keys.turn * TURN_RATE * dt, 0);
      this.walker.update(dt, this.keys.input, this.yaw);
      this.placeEye();
      this.announceDoor(this.nearestDoor());
    } else this.orbit.update(dt);
    const swinging = this.doors?.update(dt, walking && this.walker ? this.walker.player : null) ?? false;
    if (lifting || swinging) this.lighting.requestShadows();
    if (lifting !== this.lifting || (this.fromOutside && this.camera.position.distanceTo(this.lookedFrom) > DETAIL.step)) {
      this.lifting = lifting;
      this.showFurniture();
    }
    this.lighting.update(dt, this.camera.position);
  }

  dispose(): void {
    this.disposed = true;
    cancelAnimationFrame(this.raf);
    this.resizeObserver.disconnect();
    this.pointer.dispose();
    this.keys.dispose();
    this.orbit.dispose();
    this.clear();
    this.selection.dispose();
    this.contact.dispose();
    this.mirrors.dispose();
    this.lighting.dispose();
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }
}
