/**
 * Peintures, sols, façade, toit et boiseries. Le nom de matière d'un maillage dit à quelle surface il appartient et dans
 * quelle pièce : `wall_default@sejour`, `floor_default@ch2`, `facade_default`, `roof_default`, `door_wood`, `shutter_wood`…
 *
 * Le choix le plus précis gagne : la pièce, puis l'étage (sols), puis le réglage général. Chaque niveau de choix a son
 * propre matériau, modifié sur place : changer une couleur ne recompile rien.
 */
import { MeshStandardMaterial, RepeatWrapping, SRGBColorSpace, type Mesh, type Object3D, type Texture } from 'three';
import type { MaterialDef, MaterialTarget, RoomFinish, SurfaceFinish, WoodworkTarget } from '../../types';
import { levelOf, resolveKind } from '../conventions';
import { parseLibName } from '../render/libMaterials';

/** Surface touchée du doigt ou de la souris. */
export interface SurfaceRef {
  target: MaterialTarget;
  room: string | null;
  level: number;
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

interface Surface extends SurfaceRef {
  mesh: Mesh;
}

interface Slot {
  material: MeshStandardMaterial;
  choice: SurfaceFinish | null;
}

/** Une couleur choisie sans matière est une peinture unie. */
const PAINT = 'wall-plain-white';
/** Aspect de départ, avant celui du bien. */
const DEFAULT: Record<MaterialTarget, SurfaceFinish> = {
  wall: { materialId: PAINT, color: '#f2efe9' },
  facade: { materialId: 'facade-roughcast-beige', color: '#e4dccb' },
  floor: { materialId: 'floor-oak-light', color: '#cfae82' },
  roof: { materialId: 'roof-tiles-brown', color: '#6b4a3a' },
  door: { materialId: 'wood-oak-honey', color: '#b98a58' },
  front_door: { materialId: 'wood-oak-honey', color: '#b98a58' },
  garage_door: { materialId: 'wood-painted', color: '#e9e6de' },
  shutter: { materialId: 'wood-painted', color: '#efece5' },
  frame: { materialId: 'wood-painted', color: '#f1f1ec' },
  stairs: { materialId: 'wood-oak-honey', color: '#b98a58' },
};

/** Boiseries et fermetures : nom de matière dans le .glb (blender/plan_to_house.py, `mats`). */
const WOODWORK: Readonly<Record<string, WoodworkTarget>> = {
  door_wood: 'door', plinth_wood: 'door', front_door_wood: 'front_door', garage_door: 'garage_door',
  shutter_wood: 'shutter', frame_alu: 'frame', stairs_wood: 'stairs',
};

export function parseSurface(materialName: string): { target: MaterialTarget; room: string | null } | null {
  const woodwork = WOODWORK[materialName];
  if (woodwork) return { target: woodwork, room: null };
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
  /** Matières dont les images arrivent. */
  private readonly dressing = new Set<Promise<void>>();
  private surfaces: readonly Surface[] = [];

  constructor(bank: readonly MaterialDef[], private readonly options: SurfaceOptions) {
    this.bank = new Map(bank.map((m) => [m.id, m]));
    for (const [target, finish] of Object.entries(DEFAULT)) {
      this.slot(target).material.color.set(finish.color ?? '#ffffff');
      this.paint(target, finish);
    }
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
  set(target: MaterialTarget, choice: SurfaceFinish): void {
    this.paint(target, choice);
  }

  /** Réglage général de toute la maison ; ce qui n'est pas dit reprend son aspect de départ. */
  setHouse(finishes: Partial<Record<MaterialTarget, SurfaceFinish>>): void {
    for (const target of Object.keys(DEFAULT) as MaterialTarget[]) this.paint(target, finishes[target] ?? DEFAULT[target]);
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
      if (floor) this.paint(`floor@${room}`, { materialId: floor.materialId, color: floor.color });
    }
    this.dress();
  }

  /** Attend les images demandées jusqu'ici. Une image introuvable ne bloque rien : la surface garde une couleur unie. */
  async ready(): Promise<void> {
    await Promise.all(this.dressing);
  }

  /** Ce qui habille une surface en ce moment (pour l'affichage du choix courant). */
  choiceFor(target: MaterialTarget, room: string | null, level: number): SurfaceFinish | null {
    return this.slots.get(this.keyFor({ target, room, level }))?.choice ?? null;
  }

  /** Surface à laquelle appartient un maillage de la maison. */
  at(mesh: Object3D): SurfaceRef | null {
    const found = this.surfaces.find((s) => s.mesh === mesh);
    return found ? { target: found.target, room: found.room, level: found.level } : null;
  }

  dispose(): void {
    for (const { material } of this.slots.values()) material.dispose();
    for (const t of this.textures.values()) t.then((x) => x.dispose(), () => undefined);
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

  private paint(key: string, choice: SurfaceFinish | null): void {
    if (!choice) {
      if (this.slots.has(key)) this.slots.set(key, { ...this.slot(key), choice: null });
      return;
    }
    const def = this.bank.get(choice.materialId);
    if (!def) return;
    const { material, choice: before } = this.slot(key);
    this.slots.set(key, { material, choice });
    // La couleur teinte la matière : la changer ne recharge et ne recompile rien.
    material.color.set(choice.color ?? def.color);
    if (before?.materialId === choice.materialId) return;
    const dressed: Promise<void> = this.load(key, def).then(() => { this.dressing.delete(dressed); });
    this.dressing.add(dressed);
  }

  private async load(key: string, def: MaterialDef): Promise<void> {
    const { map, normalMap, roughnessMap, aoMap } = def.maps ?? {};
    try {
      const maps = await Promise.all([map, normalMap, roughnessMap, aoMap].map((path) => (path ? this.texture(def, path) : null)));
      if (this.slots.get(key)?.choice?.materialId === def.id) this.apply(key, def, maps); // sinon, un autre choix est arrivé entre-temps
    } catch (e) {
      console.warn(`Matière ${def.id} : fichiers indisponibles, couleur unie à la place`, e);
      if (this.slots.get(key)?.choice?.materialId === def.id) this.apply(key, def, []);
    }
  }

  private apply(key: string, def: MaterialDef, [map, normalMap, roughnessMap, aoMap]: readonly (Texture | null)[]): void {
    const { material } = this.slot(key);
    Object.assign(material, { map: map ?? null, normalMap: normalMap ?? null, roughnessMap: roughnessMap ?? null, aoMap: aoMap ?? null });
    // Le vert de la carte de normales pointe vers le haut de l'image, alors que v descend (convention glTF).
    material.normalScale.set(1, -1);
    material.roughness = def.roughness;
    material.metalness = def.metalness;
    material.needsUpdate = true;
  }

  /** Un même fichier à la même échelle n'est chargé qu'une fois, même s'il sert à plusieurs matières. */
  private texture(def: MaterialDef, path: string): Promise<Texture> {
    const key = `${path}@${def.tileSizeM}`;
    const known = this.textures.get(key);
    if (known) return known;
    const loading = this.options.loadTexture(path).then((t) => this.tiled(t, def, path === def.maps?.map));
    this.textures.set(key, loading);
    loading.catch(() => this.textures.delete(key));
    return loading;
  }

  /** Échelle réelle, haut de l'image vers le haut du mur, premier rang entier au ras du sol. */
  private tiled(t: Texture, { tileSizeM = 1 }: MaterialDef, srgb: boolean): Texture {
    const [w, h] = typeof tileSizeM === 'number' ? [tileSizeM, tileSizeM] : tileSizeM;
    t.flipY = false;
    t.wrapS = t.wrapT = RepeatWrapping;
    t.repeat.set(1 / w, 1 / h);
    t.offset.set(0, -1 / h);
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
