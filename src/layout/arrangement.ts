/**
 * L'aménagement tel qu'on le voit : la boîte de chaque objet affiché, hauteur comprise,
 * et ce qui doit suivre quand un meuble qui porte des objets bouge ou change de modèle.
 */
import { bodyAt, shapeOf, type Body, type Pose, type Shape } from './bodies';
import { extentAlong, penetration, toBox } from './geometry';
import { groundAt, type LevelSpace } from './level';
import { hangHeight } from './snap';
import type { Move, ResolvedItem } from './state';
import { DEFAULT_CEILING, defaultZ } from './suggest';
import { carried, carriedPose, restHeight } from './support';

/** Décalage entre deux tapis qui se recouvrent : sans lui, l'image scintille (m). */
const RUG_LIFT = 0.004;
/** Deux places plus proches que ça sont la même (m ou degrés). */
const SAME = 1e-6;

export type Bodies = ReadonlyMap<string, Body>;

interface LevelBodies {
  readonly shown: Body[];
  readonly masked: Body[];
}

function heightOf(item: ResolvedItem, shape: Shape, space: LevelSpace | null): number {
  if (shape.mount === 'ceiling') return defaultZ(space, shape);
  if (shape.mount === 'wall') return hangHeight(shape, space?.height ?? DEFAULT_CEILING, item.z);
  return item.z ?? groundAt(space, item.at[0], item.at[1]);
}

/** Tapis posé par-dessus ceux qui sont déjà là. */
function stacked(rug: Body, under: readonly Body[]): Body {
  const layers = under.filter((o) => o.mount === 'rug' && penetration(rug.box, o.box)).length;
  return layers ? bodyAt(rug, { ...rug.pose, z: rug.pose.z + layers * RUG_LIFT }) : rug;
}

/** Boîte de chaque objet affiché. Un objet « à poser » prend la hauteur du meuble qui est dessous. */
export function arrange(items: readonly ResolvedItem[], spaceOf: (level: number) => LevelSpace | null): Map<string, Body> {
  const bodies = new Map<string, Body>();
  const levels = new Map<number, LevelBodies>();
  const onFurniture: { item: ResolvedItem; shape: Shape }[] = [];
  for (const item of items) {
    const shape = shapeOf(item.uid, item.level, item.def);
    if (shape.mount === 'surface') {
      if (!item.hidden) onFurniture.push({ item, shape });
      continue;
    }
    const level = levels.get(item.level) ?? { shown: [], masked: [] };
    levels.set(item.level, level);
    const body = bodyAt(shape, { x: item.at[0], y: item.at[1], rot: item.rot, z: heightOf(item, shape, spaceOf(item.level)) });
    if (item.hidden) {
      level.masked.push(body);
      continue;
    }
    const placed = body.mount === 'rug' ? stacked(body, level.shown) : body;
    level.shown.push(placed);
    bodies.set(item.uid, placed);
  }
  for (const { item, shape } of onFurniture) {
    const [x, y] = item.at;
    const level = levels.get(item.level);
    const z = restHeight(level?.shown ?? [], x, y, item.z, level?.masked, groundAt(spaceOf(item.level), x, y));
    bodies.set(item.uid, bodyAt(shape, { x, y, rot: item.rot, z }));
  }
  return bodies;
}

const samePose = (a: Pose, b: Pose) =>
  Math.abs(a.x - b.x) < SAME && Math.abs(a.y - b.y) < SAME && Math.abs(a.rot - b.rot) < SAME && Math.abs(a.z - b.z) < SAME;

/** Place d'un objet sur le meuble qui le porte, une fois ce meuble changé : toujours sur le plateau, ou par terre s'il n'y en a plus. */
function seat(before: Body, support: Body, item: Body): Pose {
  const wanted = carriedPose(before, support, item);
  const { box, surfaces } = support;
  if (!surfaces.length) return { ...wanted, z: 0 };
  const turned = bodyAt(item, wanted).box;
  const [u, v] = toBox(box, wanted.x, wanted.y);
  const clamp = (t: number, room: number) => Math.max(-Math.max(0, room), Math.min(Math.max(0, room), t));
  const [cu, cv] = [clamp(u, box.hw - extentAlong(turned, box.c, box.s)), clamp(v, box.hd - extentAlong(turned, -box.s, box.c))];
  const fits = Math.abs(cu - u) < SAME && Math.abs(cv - v) < SAME;
  const plates = surfaces.map((s) => support.z0 + s);
  const z = plates.reduce((best, p) => (Math.abs(p - wanted.z) < Math.abs(best - wanted.z) ? p : best));
  // Un objet qui dépassait déjà du bord sur le même meuble garde sa place exacte.
  if (fits || before.size === support.size) return { ...wanted, z };
  return { ...wanted, x: box.x + cu * box.c - cv * box.s, y: box.y + cu * box.s + cv * box.c, z };
}

/**
 * Déplacements à ajouter pour que les objets posés suivent leur meuble (déplacé, tourné, remplacé, remis à sa place).
 * `subject` = l'objet que l'utilisateur manipule lui-même. `placed` : ce qu'il a placé. Un objet et son meuble que personne
 * n'a touchés gardent la place prévue dans le nouveau style.
 */
export function follow(before: Bodies, after: Bodies, subject?: string, placed: (uid: string) => boolean = () => true): Record<string, Move> {
  const moves: Record<string, Move> = {};
  const all = [...before.values()];
  for (const support of all) {
    const next = after.get(support.uid);
    if (!next || support.mount === 'surface' || (next.size === support.size && samePose(next.pose, support.pose))) continue;
    for (const item of carried(all.filter((b) => b.level === support.level), support)) {
      const now = after.get(item.uid);
      if (!now || item.uid === subject || !(placed(support.uid) || placed(item.uid))) continue;
      const pose = seat(support, next, item);
      if (!samePose(pose, now.pose)) moves[item.uid] = { at: [pose.x, pose.y], rot: pose.rot, z: pose.z };
    }
  }
  return moves;
}
