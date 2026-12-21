/**
 * Peintures, sols, façade et toit. Le nom de matière d'un maillage dit à quelle surface il appartient et dans quelle
 * pièce : `wall_default@sejour`, `floor_default@ch2`, `facade_default`, `roof_default`.
 *
 * Le choix le plus précis gagne : la pièce, puis l'étage (sols), puis le réglage général. Chaque niveau de choix a son
 * propre matériau, modifié sur place : changer une couleur ne recompile rien.
 */
import { MeshStandardMaterial, RepeatWrapping, SRGBColorSpace, type Mesh, type Object3D, type Texture } from 'three';
import type { MaterialDef, MaterialTarget, RoomFinish } from '../../types';
import { levelOf, resolveKind } from '../conventions';
import { proceduralTexture } from '../procedural';
import { parseLibName } from '../render/libMaterials';

export interface SurfaceChoice {
  materialId: string;
  color?: string;
}

export interface SurfaceOptions {
  /** Matières communes (acier, verre dépoli, gazon…) : `lib_<nom>`. */
  lib: { get(name: string, options?: { vertexColors?: boolean }): MeshStandardMaterial | null } | null;
  /** Éclairage par le volume de lumière, appliqué une fois à chaque matériau. */
  patch: (material: MeshStandardMaterial) => void;
  /** Charge une image de public/textures/. */
  loadTexture: (path: string) => Promise<Texture>;
  anisotropy?: number;
}

interface Surface {
  mesh: Mesh;
  target: MaterialTarget;
  room: string | null;
  level: number;
}

interface Slot {
  material: MeshStandardMaterial;
  choice: SurfaceChoice | null;
}

/** Une couleur choisie sans matière est une peinture unie. */
const PAINT = 'wall-plain-white';
const DEFAULT_COLOR: Record<MaterialTarget, string> = { wall: '#f2efe9', facade: '#e4dccb', floor: '#cfae82', roof: '#6b4a3a' };

export function parseSurface(materialName: string): { target: MaterialTarget; room: string | null } | null {
  const m = /^(wall|floor|facade|roof)(?:_\w+)?(?:@(\w+))?$/i.exec(materialName);
  return m ? { target: m[1].toLowerCase() as MaterialTarget, room: m[2] ?? null } : null;
}

/** Maison modélisée à la main, matière sans nom utile (« Material.001 ») : on se fie au type de l'objet. */
function surfaceOf(mesh: Mesh, name: string): { target: MaterialTarget; room: string | null } | null {
  const named = parseSurface(name);
  if (named || !/^(material[\s_.\d]*)?$/i.test(name) || mesh.userData.keepMaterial) return named;
  const kind = resolveKind(mesh);
  return kind === 'wall' || kind === 'floor' || kind === 'roof' ? { target: kind, room: null } : null;
}

export class Surfaces {
  private readonly bank: ReadonlyMap<string, MaterialDef>;
  private readonly slots = new Map<string, Slot>();
  private readonly textures = new Map<string, Promise<Texture>>();
  private readonly drawn = new Map<string, Texture>();
  private surfaces: readonly Surface[] = [];

  constructor(bank: readonly MaterialDef[], private readonly options: SurfaceOptions) {
    this.bank = new Map(bank.map((m) => [m.id, m]));
    for (const target of ['wall', 'facade', 'floor', 'roof'] as const) this.slot(target).material.color.set(DEFAULT_COLOR[target]);
  }

  /** Prend en main les matières d'une maison. */
  attach(root: Object3D): void {
    const surfaces: Surface[] = [];
    root.traverse((o) => {
      const mesh = o as Mesh;
      if (!mesh.isMesh || Array.isArray(mesh.material)) return;
      const material = mesh.material as MeshStandardMaterial;
      const surface = surfaceOf(mesh, material.name);
      if (surface) {
        surfaces.push({ mesh, ...surface, level: levelOf(mesh) ?? 0 });
        return;
      }
      const lib = parseLibName(material.name);
      const shared = lib && this.options.lib?.get(lib.name, { vertexColors: !!mesh.geometry.getAttribute('color') });
      if (shared) mesh.material = shared;
      else if (material.isMeshStandardMaterial) this.options.patch(material);
    });
    this.surfaces = surfaces;
    this.dress();
  }

  /** Réglage général d'une surface. */
  set(target: MaterialTarget, choice: SurfaceChoice): void {
    this.paint(target, choice);
  }

  /** Sol propre à un étage (carrelage en bas, stratifié en haut). null : l'étage suit le réglage général. */
  setLevelFloor(level: number, materialId: string | null): void {
    this.paint(`floor#${level}`, materialId ? { materialId } : null);
    this.dress();
  }

  /** Finitions de toutes les pièces ; une pièce absente revient au réglage de l'étage ou général. */
  setRooms(finishes: Readonly<Record<string, RoomFinish>>): void {
    for (const key of this.slots.keys()) if (key.includes('@') && !choiceIn(finishes, key)) this.paint(key, null);
    for (const [room, { wall, floor }] of Object.entries(finishes)) {
      if (wall) this.paint(`wall@${room}`, { materialId: wall.materialId ?? PAINT, color: wall.color });
      if (floor) this.paint(`floor@${room}`, { materialId: floor.materialId });
    }
    this.dress();
  }

  /** Ce qui habille une surface en ce moment (pour l'affichage du choix courant). */
  choiceFor(target: MaterialTarget, room: string | null, level: number): SurfaceChoice | null {
    return this.slots.get(this.keyFor({ target, room, level }))?.choice ?? null;
  }

  dispose(): void {
    for (const { material } of this.slots.values()) material.dispose();
    for (const t of this.textures.values()) t.then((x) => x.dispose(), () => undefined);
    for (const t of this.drawn.values()) t.dispose();
    this.slots.clear();
    this.surfaces = [];
  }

  // ------------------------------------------------------------------ interne

  private keyFor({ target, room, level }: Pick<Surface, 'target' | 'room' | 'level'>): string {
    const candidates = [room && `${target}@${room}`, `${target}#${level}`, target];
    return candidates.find((key) => key && this.slots.get(key)?.choice) || target;
  }

  private dress(): void {
    for (const s of this.surfaces) s.mesh.material = this.slot(this.keyFor(s)).material;
  }

  private slot(key: string): Slot {
    const known = this.slots.get(key);
    if (known) return known;
    const slot: Slot = { material: new MeshStandardMaterial({ name: key }), choice: null };
    this.slots.set(key, slot);
    this.options.patch(slot.material);
    return slot;
  }

  private paint(key: string, choice: SurfaceChoice | null): void {
    if (!choice) {
      if (this.slots.has(key)) this.slots.set(key, { ...this.slot(key), choice: null });
      return;
    }
    const def = this.bank.get(choice.materialId);
    if (!def) return;
    const { material, choice: before } = this.slot(key);
    if (before?.materialId === choice.materialId && before.color === choice.color) return;
    this.slots.set(key, { material, choice });
    // Même matière, autre couleur : rien à recharger.
    if (before?.materialId === choice.materialId && choice.color) {
      material.color.set(choice.color);
      return;
    }
    void this.load(key, def, choice);
  }

  private async load(key: string, def: MaterialDef, choice: SurfaceChoice): Promise<void> {
    const { maps } = def;
    if (!maps?.map && !maps?.normalMap) {
      this.apply(key, def, choice, { map: this.pattern(def) }, choice.color ?? def.color);
      return;
    }
    const get = (path?: string) => (path ? this.texture(def, path) : null);
    try {
      const [map, normalMap, roughnessMap, aoMap] = await Promise.all([get(maps.map), get(maps.normalMap), get(maps.roughnessMap), get(maps.aoMap)]);
      if (this.slots.get(key)?.choice?.materialId !== choice.materialId) return; // un autre choix est arrivé entre-temps
      this.apply(key, def, choice, { map, normalMap, roughnessMap, aoMap }, this.slots.get(key)?.choice?.color ?? (map ? '#ffffff' : def.color));
    } catch (e) {
      console.warn(`Texture ${def.id} indisponible, motif simple à la place`, e);
      this.apply(key, def, choice, { map: this.pattern(def) }, choice.color ?? def.color);
    }
  }

  private apply(key: string, def: MaterialDef, _choice: SurfaceChoice, maps: { map?: Texture | null; normalMap?: Texture | null; roughnessMap?: Texture | null; aoMap?: Texture | null }, color: string): void {
    const { material } = this.slot(key);
    material.map = maps.map ?? null;
    material.normalMap = maps.normalMap ?? null;
    material.roughnessMap = maps.roughnessMap ?? null;
    material.aoMap = maps.aoMap ?? null;
    material.color.set(color);
    material.roughness = def.roughness;
    material.metalness = def.metalness;
    material.needsUpdate = true;
  }

  private texture(def: MaterialDef, path: string): Promise<Texture> {
    const key = `${def.id}:${path}`;
    const known = this.textures.get(key);
    if (known) return known;
    const srgb = path === def.maps?.map;
    const loading = this.options.loadTexture(path).then((t) => this.tiled(t, def, srgb));
    this.textures.set(key, loading);
    loading.catch(() => this.textures.delete(key));
    return loading;
  }

  /** Motif dessiné dans le navigateur, pour les matières sans image. */
  private pattern(def: MaterialDef): Texture | null {
    const known = this.drawn.get(def.id);
    if (known) return known;
    const source = proceduralTexture(def.procedural);
    if (!source) return null;
    const t = this.tiled(source.clone(), def, true);
    this.drawn.set(def.id, t);
    return t;
  }

  private tiled(t: Texture, def: MaterialDef, srgb: boolean): Texture {
    const size = def.tileSizeM ?? 1;
    t.wrapS = t.wrapT = RepeatWrapping;
    t.repeat.set(1 / size, 1 / size);
    t.anisotropy = this.options.anisotropy ?? 4;
    if (srgb) t.colorSpace = SRGBColorSpace;
    t.needsUpdate = true;
    return t;
  }
}

/** La clé `wall@sejour` est-elle encore demandée ? */
function choiceIn(finishes: Readonly<Record<string, RoomFinish>>, key: string): boolean {
  const [target, room] = key.split('@');
  const finish = finishes[room];
  return target === 'wall' ? !!finish?.wall : !!finish?.floor;
}
