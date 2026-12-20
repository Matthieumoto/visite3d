/**
 * Meubles posés à l'exécution, hors du .glb de la maison : aménagement d'origine d'un bien
 * (public/data/layouts/<id>.json), styles de mobilier, et modifications de l'acheteur
 * (retirer, remplacer, déplacer, pivoter), sauvegardées dans le navigateur (localStorage).
 *
 * Repère : le layout est en coordonnées du plan (Blender, X droite, Y vers le fond, rot autour de Z).
 * Three.js : x = x, z = -y, rotation.y = rot. Face avant d'un meuble : -Y Blender = +Z Three.js.
 */
import { Box3, BoxGeometry, Group, MathUtils, Mesh, MeshStandardMaterial, Object3D, Raycaster, Vector3, type WebGLRenderer } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import type { AppData, FurnitureDef, FurnitureStyle, Layout, LayoutItem } from '../types';
import { resolveKind } from './conventions';
import { buildProceduralFurniture } from './proceduralFurniture';

const BASE = import.meta.env.BASE_URL;
/** Jeu laissé entre l'emprise d'un meuble et les murs (m). */
const MARGIN = 0.02;
/** Hauteurs (au-dessus du sol) auxquelles on teste les collisions. */
const PROBE_HEIGHTS = [0.12, 0.7];

// ------------------------------------------------------------------ chargeurs partagés

let shared: { gltf: GLTFLoader; ktx2: KTX2Loader; draco: DRACOLoader } | null = null;

/** GLTFLoader + Draco + KTX2 (Basis), un seul jeu de workers pour tout le viewer. */
export function sharedLoaders(renderer: WebGLRenderer) {
  if (!shared) {
    const draco = new DRACOLoader();
    const ktx2 = new KTX2Loader().detectSupport(renderer);
    const gltf = new GLTFLoader().setDRACOLoader(draco).setKTX2Loader(ktx2);
    shared = { gltf, ktx2, draco };
  }
  return shared;
}

export function disposeSharedLoaders() {
  shared?.draco.dispose();
  shared?.ktx2.dispose();
  shared = null;
}

// ------------------------------------------------------------------ état sauvegardé

export interface ItemState {
  removed?: boolean;
  /** Id catalogue choisi à la place du meuble du style. */
  model?: string;
  /** Position modifiée, coordonnées du plan. */
  at?: [number, number];
  /** Rotation modifiée, degrés (plan). */
  rot?: number;
  variant?: string;
}

export interface LayoutState {
  version: 1;
  style: string;
  emptied: boolean;
  items: Record<string, ItemState>;
}

const storageKey = (property: string) => `visite3d:layout:${property}`;

function readState(property: string): LayoutState | null {
  try {
    const raw = localStorage.getItem(storageKey(property));
    const s = raw ? (JSON.parse(raw) as LayoutState) : null;
    return s && s.version === 1 && s.items ? s : null;
  } catch {
    return null;
  }
}

// ------------------------------------------------------------------ instances

export interface PlacedItem {
  uid: string;
  item: LayoutItem;
  def: FurnitureDef;
  /** Pivot au sol, au centre de l'emprise ; nommé `furniture_<id>` (convention). */
  node: Group;
  /** Demi-emprise locale [x, z] (m), avant rotation. */
  half: [number, number];
  materials: MeshStandardMaterial[];
  tintMaterials: MeshStandardMaterial[];
}

export interface FurnitureHost {
  /** Groupe `level_N` de la maison. */
  levelGroup(index: number): Object3D | null;
  /** Hauteur du dessus du sol du niveau, dans le repère du groupe `level_N`. */
  floorLocalY(index: number): number;
  onChange(): void;
}

export class FurnitureManager {
  private placed = new Map<string, PlacedItem>();
  private pending = new Map<string, number>();
  private templates = new Map<string, Promise<Object3D>>();
  private ray = new Raycaster();
  private obstacles = new Map<number, Object3D[]>();
  private floors = new Map<number, Object3D[]>();
  state: LayoutState;

  constructor(
    private renderer: WebGLRenderer,
    private data: AppData,
    readonly layout: Layout,
    private host: FurnitureHost,
  ) {
    const styles = this.styles();
    const saved = readState(layout.property);
    const validStyle = (id?: string) => (id && styles.some((s) => s.id === id) ? id : null);
    this.state = saved
      ? { ...saved, style: validStyle(saved.style) ?? layout.defaultStyle }
      : { version: 1, style: validStyle(layout.defaultStyle) ?? styles[0]?.id ?? '', emptied: false, items: {} };
  }

  styles(): FurnitureStyle[] {
    return this.data.presets.furnitureStyles ?? [];
  }

  /** Pose tout l'aménagement (à appeler une fois la maison chargée). */
  async init() {
    this.indexLevels();
    await Promise.all(this.layout.items.map((it) => this.spawn(it)));
  }

  items(): PlacedItem[] {
    return this.layout.items.map((it) => this.placed.get(it.uid)).filter((p): p is PlacedItem => !!p);
  }

  get(uid: string) {
    return this.placed.get(uid) ?? null;
  }

  isHidden(uid: string) {
    return this.state.emptied || !!this.state.items[uid]?.removed;
  }

  /** Meubles interchangeables pour cet emplacement, tous styles confondus. */
  alternatives(uid: string): FurnitureDef[] {
    const slot = this.placed.get(uid)?.item.slot;
    return this.data.furniture.items.filter((f) => f.slot === slot && (f.file || f.procedural));
  }

  // ---------------------------------------------------------------- actions

  remove(uid: string) {
    this.patch(uid, { removed: true });
  }

  restore(uid: string) {
    this.patch(uid, { removed: false });
  }

  async replace(uid: string, furnitureId: string) {
    const it = this.layout.items.find((i) => i.uid === uid);
    if (!it) return;
    this.patch(uid, { model: furnitureId, variant: undefined, removed: false }, false);
    await this.spawn(it);
    this.commit();
  }

  /** Pivote de `deg` (sens trigonométrique vu de dessus). Refusé (false) si le meuble heurte un mur. */
  rotate(uid: string, deg: number): boolean {
    const p = this.placed.get(uid);
    if (!p) return false;
    const rot = p.node.rotation.y + MathUtils.degToRad(deg);
    if (this.collides(p, p.node.position.x, p.node.position.z, rot)) return false;
    p.node.rotation.y = rot;
    this.patch(uid, { rot: Math.round(MathUtils.radToDeg(rot) * 10) / 10 });
    return true;
  }

  /**
   * Déplace vers (x, z) en coordonnées locales du niveau, en glissant le long des murs.
   * Retourne false si aucun déplacement n'a été possible.
   */
  moveTo(uid: string, x: number, z: number, save = true): boolean {
    const p = this.placed.get(uid);
    if (!p) return false;
    const { x: x0, z: z0 } = p.node.position;
    const r = p.node.rotation.y;
    let nx = x0, nz = z0;
    if (!this.collides(p, x, z, r, x0, z0)) { nx = x; nz = z; }
    else {
      // Bloqué : on avance jusqu'au contact (dichotomie sur le trajet), puis on glisse le long du mur.
      let lo = 0, hi = 1;
      for (let i = 0; i < 8; i++) {
        const t = (lo + hi) / 2;
        if (this.collides(p, x0 + (x - x0) * t, z0 + (z - z0) * t, r, x0, z0)) hi = t;
        else lo = t;
      }
      nx = x0 + (x - x0) * lo;
      nz = z0 + (z - z0) * lo;
      if (!this.collides(p, x, nz, r, nx, nz)) nx = x;
      else if (!this.collides(p, nx, z, r, nx, nz)) nz = z;
    }
    if (Math.abs(nx - x0) < 1e-4 && Math.abs(nz - z0) < 1e-4) return false;
    p.node.position.x = nx;
    p.node.position.z = nz;
    if (save) this.saveMove(uid);
    return true;
  }

  saveMove(uid: string) {
    const p = this.placed.get(uid);
    if (!p) return;
    const w = this.toPlan(p.item.level, p.node.position.x, p.node.position.z);
    this.patch(uid, { at: [round(w[0]), round(w[1])] });
  }

  setVariant(uid: string, variantId: string) {
    const p = this.placed.get(uid);
    const v = p?.def.variants.find((x) => x.id === variantId);
    if (!p || !v) return;
    for (const m of p.tintMaterials) m.color.set(v.color);
    this.patch(uid, { variant: variantId });
  }

  /** Remet ce meuble comme dans l'aménagement d'origine (modèle du style, place, rotation). */
  async reset(uid: string) {
    const it = this.layout.items.find((i) => i.uid === uid);
    if (!it) return;
    delete this.state.items[uid];
    await this.spawn(it);
    this.commit();
  }

  setEmptied(on: boolean) {
    this.state.emptied = on;
    this.commit();
  }

  /** « Remeubler » : aménagement d'origine dans le style courant. */
  async refurnish(styleId = this.state.style) {
    this.state = { version: 1, style: styleId, emptied: false, items: {} };
    await Promise.all(this.layout.items.map((it) => this.spawn(it)));
    this.commit();
  }

  /** Change de style : chaque emplacement prend le meuble du style ; places et retraits sont conservés. */
  async setStyle(styleId: string) {
    this.state.style = styleId;
    for (const s of Object.values(this.state.items)) {
      delete s.model;
      delete s.variant;
    }
    await Promise.all(this.layout.items.map((it) => this.spawn(it)));
    this.commit();
  }

  dispose() {
    for (const p of this.placed.values()) p.node.removeFromParent();
    this.placed.clear();
  }

  // ---------------------------------------------------------------- interne

  private patch(uid: string, change: Partial<ItemState>, commit = true) {
    const s = { ...(this.state.items[uid] ?? {}), ...change };
    for (const k of Object.keys(s) as (keyof ItemState)[]) if (s[k] === undefined || s[k] === false) delete s[k];
    if (Object.keys(s).length) this.state.items[uid] = s;
    else delete this.state.items[uid];
    if (commit) this.commit();
  }

  private commit() {
    try {
      localStorage.setItem(storageKey(this.layout.property), JSON.stringify(this.state));
    } catch {
      /* stockage indisponible (navigation privée) : les changements restent en mémoire */
    }
    this.host.onChange();
  }

  private defFor(it: LayoutItem): FurnitureDef | null {
    const items = this.data.furniture.items;
    const usable = (id?: string) => {
      const d = id ? items.find((f) => f.id === id) : undefined;
      return d && (d.file || d.procedural) ? d : null;
    };
    const style = this.styles().find((s) => s.id === this.state.style);
    return (
      usable(this.state.items[it.uid]?.model) ??
      usable(style?.slots[it.slot]) ??
      items.find((f) => f.slot === it.slot && (f.file || f.procedural)) ??
      null
    );
  }

  /** (Re)crée l'instance d'un emplacement selon l'état courant. */
  private async spawn(it: LayoutItem) {
    const def = this.defFor(it);
    const token = (this.pending.get(it.uid) ?? 0) + 1;
    this.pending.set(it.uid, token);
    if (!def) return;
    let built: Omit<PlacedItem, 'uid' | 'item' | 'def'>;
    try {
      built = await this.instantiate(def);
    } catch (e) {
      console.warn(`Meuble ${def.id} : chargement impossible`, e);
      return;
    }
    if (this.pending.get(it.uid) !== token) return; // une demande plus récente a pris le relais
    const group = this.host.levelGroup(it.level);
    if (!group) return;
    const s = this.state.items[it.uid] ?? {};
    const [px, py] = s.at ?? it.at;
    const [lx, lz] = this.toLocal(it.level, px, py);
    built.node.position.set(lx, this.host.floorLocalY(it.level), lz);
    built.node.rotation.y = MathUtils.degToRad(s.rot ?? it.rot);
    built.node.name = `furniture_${def.id}`;
    built.node.userData = { furnitureId: def.id, uid: it.uid, dynamic: true };
    const variant = def.variants.find((v) => v.id === s.variant);
    if (variant) for (const m of built.tintMaterials) m.color.set(variant.color);
    this.placed.get(it.uid)?.node.removeFromParent();
    group.add(built.node);
    this.placed.set(it.uid, { uid: it.uid, item: it, def, ...built });
    this.host.onChange();
  }

  private template(def: FurnitureDef): Promise<Object3D> {
    const key = def.file!;
    let t = this.templates.get(key);
    if (!t) {
      t = sharedLoaders(this.renderer).gltf.loadAsync(`${BASE}models/furniture/${def.file}`).then((g) => g.scene);
      this.templates.set(key, t);
      t.catch(() => this.templates.delete(key));
    }
    return t;
  }

  private async instantiate(def: FurnitureDef) {
    const model = def.procedural
      ? buildProceduralFurniture(def.procedural, def.variants[0]?.color ?? '#c9c7c2')
      : (await this.template(def)).clone(true);
    const materials: MeshStandardMaterial[] = [];
    const copies = new Map<MeshStandardMaterial, MeshStandardMaterial>();
    model.traverse((o) => {
      if (o !== model) o.name = ''; // les noms internes (« door », « drawer »…) ne doivent pas imiter la convention
      const mesh = o as Mesh;
      if (!mesh.isMesh) return;
      mesh.castShadow = mesh.receiveShadow = true;
      const src = mesh.material as MeshStandardMaterial;
      if (!copies.has(src)) {
        const c = def.procedural ? src : src.clone();
        copies.set(src, c);
        materials.push(c);
      }
      mesh.material = copies.get(src)!;
    });
    model.name = '';
    if (def.fileRotation) model.rotation.y = MathUtils.degToRad(def.fileRotation);
    // Normalisation : centre de l'emprise à l'origine, base au sol.
    const node = new Group();
    node.add(model);
    node.updateMatrixWorld(true);
    const box = new Box3().setFromObject(model, true);
    const c = box.getCenter(new Vector3());
    model.position.x -= c.x;
    model.position.z -= c.z;
    model.position.y -= box.min.y;
    const size = box.getSize(new Vector3());
    // Meuble TV bas : on pose un téléviseur 55" dessus (aucun modèle CC0 de TV crédible), face avant vers +Z.
    if (def.slot === 'media' && size.x >= 1.3 && size.y <= 1.0) node.add(buildTv(size.y));
    return {
      node,
      half: [size.x / 2, size.z / 2] as [number, number],
      materials,
      tintMaterials: materials.filter((m) => /^tint/i.test(m.name)),
    };
  }

  private toLocal(level: number, x: number, y: number): [number, number] {
    const g = this.host.levelGroup(level);
    return [x - (g?.position.x ?? 0), -y - (g?.position.z ?? 0)];
  }

  private toPlan(level: number, lx: number, lz: number): [number, number] {
    const g = this.host.levelGroup(level);
    return [lx + (g?.position.x ?? 0), -(lz + (g?.position.z ?? 0))];
  }

  /** Murs, fenêtres, garde-corps, escaliers et portes de chaque niveau (obstacles), et sols. */
  private indexLevels() {
    this.obstacles.clear();
    this.floors.clear();
    for (const it of this.layout.items) {
      if (this.obstacles.has(it.level)) continue;
      const group = this.host.levelGroup(it.level);
      const obs: Object3D[] = [];
      const floors: Object3D[] = [];
      group?.traverse((o) => {
        if (!(o as Mesh).isMesh || o.userData?.dynamic) return;
        const k = resolveKind(o);
        if (k === 'wall' || k === 'window' || k === 'railing' || k === 'stairs' || k === 'door') obs.push(o);
        else if (k === 'floor') floors.push(o);
      });
      this.obstacles.set(it.level, obs);
      this.floors.set(it.level, floors);
    }
  }

  /**
   * L'emprise (rectangle tourné) en (x, z, rot) coupe-t-elle un mur, ou sort-elle du plancher ?
   * Si (fromX, fromZ) est donné, le trajet du centre est aussi testé (pas de saut à travers un mur).
   */
  private collides(p: PlacedItem, x: number, z: number, rot: number, fromX?: number, fromZ?: number): boolean {
    const group = p.node.parent;
    if (!group) return true;
    group.updateWorldMatrix(true, false);
    const obstacles = this.obstacles.get(p.item.level) ?? [];
    const floors = this.floors.get(p.item.level) ?? [];
    const y = p.node.position.y;
    const hx = Math.max(0.05, p.half[0] - MARGIN), hz = Math.max(0.05, p.half[1] - MARGIN);
    const cos = Math.cos(rot), sin = Math.sin(rot);
    const corner = (sx: number, sz: number, h: number) =>
      group.localToWorld(new Vector3(x + sx * hx * cos + sz * hz * sin, y + h, z - sx * hx * sin + sz * hz * cos));

    // Doit rester au-dessus du plancher du niveau.
    const center = group.localToWorld(new Vector3(x, y + 0.5, z));
    this.ray.set(center, new Vector3(0, -1, 0));
    this.ray.near = 0;
    this.ray.far = 0.8;
    if (!this.ray.intersectObjects(floors, false).length) return true;

    const segs: [Vector3, Vector3][] = [];
    for (const h of PROBE_HEIGHTS) {
      const c = [corner(-1, -1, h), corner(1, -1, h), corner(1, 1, h), corner(-1, 1, h)];
      for (let i = 0; i < 4; i++) segs.push([c[i], c[(i + 1) % 4]]);
      segs.push([c[0], c[2]], [c[1], c[3]]);
    }
    if (fromX !== undefined && fromZ !== undefined && (fromX !== x || fromZ !== z))
      segs.push([group.localToWorld(new Vector3(fromX, y + 0.3, fromZ)), group.localToWorld(new Vector3(x, y + 0.3, z))]);

    const dir = new Vector3();
    for (const [a, b] of segs) {
      dir.subVectors(b, a);
      const len = dir.length();
      if (len < 1e-4) continue;
      // Dans les deux sens : un rayon ne voit que les faces tournées vers lui.
      for (const [o, d] of [[a, dir.clone().divideScalar(len)], [b, dir.clone().divideScalar(-len)]] as const) {
        this.ray.set(o, d);
        this.ray.far = len;
        if (this.ray.intersectObjects(obstacles, false).length) return true;
      }
    }
    return false;
  }
}

/** Téléviseur 55" (1,23 × 0,71 m) sur pied central, posé à la hauteur `top`. */
function buildTv(top: number): Group {
  const g = new Group();
  const black = new MeshStandardMaterial({ name: 'tv_frame', color: '#141416', roughness: 0.35, metalness: 0.3 });
  const glass = new MeshStandardMaterial({ name: 'tv_screen', color: '#0b0d12', roughness: 0.12, metalness: 0.1 });
  const W = 1.23, H = 0.71, T = 0.03, lift = 0.07;
  const part = (geo: BoxGeometry, m: MeshStandardMaterial, y: number, z: number) => {
    const mesh = new Mesh(geo, m);
    mesh.position.set(0, top + y, z);
    mesh.castShadow = mesh.receiveShadow = true;
    g.add(mesh);
  };
  part(new BoxGeometry(0.32, 0.012, 0.2), black, 0.006, 0);
  part(new BoxGeometry(0.06, lift, 0.025), black, lift / 2, -0.02);
  part(new BoxGeometry(W, H, T), black, lift + H / 2, 0);
  part(new BoxGeometry(W - 0.02, H - 0.02, 0.002), glass, lift + H / 2, T / 2 + 0.001);
  return g;
}

const round = (v: number) => Math.round(v * 1000) / 1000;
