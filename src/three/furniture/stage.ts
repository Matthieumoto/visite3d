/**
 * Les meubles dans la scène : un objet 3D par meuble chargé, créé, habillé, déplacé ou retiré pour coller à l'aménagement.
 * L'aménagement est la seule vérité ; ici on ne décide de rien.
 */
import { MathUtils, Vector3, type Matrix4, type Object3D, type Raycaster } from 'three';
import type { Bodies } from '../../layout/arrangement';
import type { Pose } from '../../layout/bodies';
import type { Ray } from '../../layout/drag';
import type { ResolvedItem } from '../../layout/state';
import type { FurnitureDef, Point2 } from '../../types';
import type { FurnitureModels, ModelCopy } from './models';
import type { FurnitureHost, FurnitureObstacle, ObstacleOptions, PlacedItem } from './types';

/** Un meuble plus bas que ça ne gêne pas la marche (m). */
const STEP_OVER = 0.15;

interface Entry {
  readonly placed: PlacedItem;
  readonly copy: ModelCopy;
  hidden: boolean;
  /** Dernière place donnée à l'objet 3D. */
  pose: Pose | null;
}

export interface SyncResult {
  /** Quelque chose a bougé, changé d'aspect, ou est apparu. */
  readonly changed: boolean;
  /** Modèles à charger pour que tout soit affiché. */
  readonly missing: FurnitureDef[];
}

/** Obstacles déjà calculés, avec la place des étages à ce moment-là. */
interface Blocking {
  readonly bodies: Bodies;
  readonly fixedOnly: boolean;
  readonly levels: ReadonlyMap<Object3D, Matrix4>;
  readonly list: FurnitureObstacle[];
}

const samePose = (a: Pose | null, b: Pose) => !!a && a.x === b.x && a.y === b.y && a.z === b.z && a.rot === b.rot;

/** Place d'un étage dans le monde, à jour même juste après que la vue éclatée l'a soulevé. */
function worldOf(level: Object3D): Matrix4 {
  level.updateWorldMatrix(true, false);
  return level.matrixWorld;
}

export class FurnitureStage {
  private readonly entries = new Map<string, Entry>();
  private order: readonly string[] = [];
  private blocking: Blocking | null = null;

  constructor(private readonly host: FurnitureHost, private readonly models: FurnitureModels) {}

  get(uid: string): PlacedItem | null {
    return this.entries.get(uid)?.placed ?? null;
  }

  /** Meubles chargés, dans l'ordre de l'aménagement : l'origine d'abord, puis les ajouts. */
  get items(): PlacedItem[] {
    return this.order.flatMap((uid) => this.get(uid) ?? []);
  }

  /** Met la scène à jour. Un meuble garde son ancien modèle tant que le nouveau n'est pas chargé. */
  sync(items: readonly ResolvedItem[], bodies: Bodies): SyncResult {
    this.order = items.map((r) => r.uid);
    const missing = new Set<FurnitureDef>();
    const kept = new Set<string>();
    let changed = false;
    for (const item of items) {
      const entry = this.entries.get(item.uid);
      if (entry?.placed.def !== item.def) {
        if (item.hidden) continue;
        if (!this.models.isReady(item.def)) {
          missing.add(item.def);
          kept.add(item.uid);
          continue;
        }
        this.build(item, entry);
        changed = true;
      }
      kept.add(item.uid);
      changed = this.update(this.entries.get(item.uid)!, item, bodies.get(item.uid)?.pose) || changed;
    }
    for (const uid of [...this.entries.keys()]) if (!kept.has(uid)) changed = this.drop(uid) || changed;
    return { changed, missing: [...missing] };
  }

  clear(): void {
    for (const uid of [...this.entries.keys()]) this.drop(uid);
  }

  // ---------------------------------------------------------------- repères

  /** Plan -> repère du groupe d'étage [x, z]. */
  toLocal(level: number, x: number, y: number): [number, number] {
    const at = this.host.levelGroup(level)?.position;
    return [x - (at?.x ?? 0), -y - (at?.z ?? 0)];
  }

  toPlan(level: number, x: number, z: number): Point2 {
    const at = this.host.levelGroup(level)?.position;
    return [x + (at?.x ?? 0), -(z + (at?.z ?? 0))];
  }

  /** Rayon du pointeur vu depuis un étage, même soulevé par la vue éclatée. */
  rayIn(level: number, { ray }: Raycaster): Ray | null {
    const group = this.host.levelGroup(level);
    if (!group) return null;
    const toGroup = worldOf(group).clone().invert();
    const o = ray.origin.clone().applyMatrix4(toGroup), d = ray.direction.clone().transformDirection(toGroup);
    return { o: [...this.toPlan(level, o.x, o.z), o.y - this.host.floorLocalY(level)], d: [d.x, -d.z, d.y] };
  }

  /** Boîtes à contourner pendant la marche, dans le repère du monde. Lues à chaque pas : recalculées seulement si quelque chose bouge. */
  obstacles(bodies: Bodies, { fixedOnly = false }: ObstacleOptions = {}): FurnitureObstacle[] {
    const known = this.blocking;
    if (known?.bodies === bodies && known.fixedOnly === fixedOnly && [...known.levels].every(([level, at]) => worldOf(level).equals(at))) return known.list;
    const levels = new Map<Object3D, Matrix4>();
    const list: FurnitureObstacle[] = [];
    for (const { uid, level, mount, pose, feet, size: [, h] } of bodies.values()) {
      const group = this.host.levelGroup(level), placed = this.get(uid);
      if (mount !== 'floor' || h <= STEP_OVER || !group || !placed || (fixedOnly && !placed.item.fixed)) continue;
      const world = levels.get(group) ?? worldOf(group).clone();
      levels.set(group, world);
      for (const foot of feet) {
        const [x, z] = this.toLocal(level, foot.x, foot.y);
        const at = new Vector3(x, this.host.floorLocalY(level) + pose.z, z).applyMatrix4(world);
        list.push({ x: at.x, z: at.z, halfX: foot.hw, halfZ: foot.hd, rot: MathUtils.degToRad(pose.rot), minY: at.y, maxY: at.y + h });
      }
    }
    this.blocking = { bodies, fixedOnly, levels, list };
    return list;
  }

  // ---------------------------------------------------------------- objets 3D

  private build(item: ResolvedItem, old: Entry | undefined): void {
    const { uid, def, origin } = item;
    const copy = this.models.create(def)!;
    const { node } = copy;
    node.name = `furniture_${def.id}`;
    node.userData = { furnitureId: def.id, uid, dynamic: true };
    // L'interface peut avoir masqué l'ancien (étage caché, plantes masquées) : le nouveau reprend son réglage.
    if (old && !old.hidden) node.visible = old.placed.node.visible;
    this.drop(uid);
    const [width, height, depth] = def.dimensions;
    const placed: PlacedItem = {
      uid, item: item.item, def, origin, node, variant: item.variant, half: [width / 2, depth / 2],
      height, ...this.models.paint(copy, item.variant?.color),
    };
    this.entries.set(uid, { placed, copy, hidden: false, pose: null });
  }

  /** Rend true si quelque chose a changé à l'écran. */
  private update(entry: Entry, item: ResolvedItem, pose: Pose | undefined): boolean {
    const { placed, copy } = entry;
    const { node } = placed;
    let changed = false;
    if (placed.variant?.id !== item.variant?.id) {
      Object.assign(placed, this.models.paint(copy, item.variant?.color), { variant: item.variant });
      changed = true;
    }
    if (entry.hidden !== item.hidden) {
      entry.hidden = item.hidden;
      node.visible = !item.hidden;
      entry.pose = null;
      changed = true;
    }
    const group = this.host.levelGroup(item.level);
    if (!pose || !group || (samePose(entry.pose, pose) && node.parent === group)) return changed;
    if (node.parent !== group) group.add(node);
    const [x, z] = this.toLocal(item.level, pose.x, pose.y);
    node.position.set(x, this.host.floorLocalY(item.level) + pose.z, z);
    node.rotation.y = MathUtils.degToRad(pose.rot);
    entry.pose = pose;
    this.host.decorate?.(placed);
    return true;
  }

  private drop(uid: string): boolean {
    this.entries.get(uid)?.placed.node.removeFromParent();
    return this.entries.delete(uid);
  }
}
