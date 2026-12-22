/** Objets posés sur un meuble : à quelle hauteur, sur lequel, et comment ils le suivent quand il bouge. */
import { carries, isDeck, topsOf, type Body, type Pose, type Shape } from './bodies';
import { containsPoint, extentAlong, normalizeDeg, toBox, type Obb } from './geometry';

/** Hauteur visée quand on ne précise rien (m). */
const HAND_HEIGHT = 0.9;
/** Un objet plus bas que ça est par terre (m). */
const ON_FLOOR = 0.05;
/** Écart toléré entre un objet et le plateau qui le porte (m). */
const CONTACT = 0.03;

const canCarry = (b: Body) => b.surfaces.length > 0 && b.mount !== 'surface';

/** Meubles sur lesquels on peut poser cet objet. Ce qui est déjà posé se lit avec `supportOf`, sans ce tri. */
export const holders = (others: readonly Body[], item: Shape): Body[] => others.filter((o) => carries(o, item));

/** Plateaux sous un point : le meuble et la hauteur absolue de chaque plateau. */
function platesUnder(others: readonly Body[], x: number, y: number) {
  return others.filter((o) => canCarry(o) && topsOf(o).some((top) => containsPoint(top, x, y))).flatMap((o) => o.surfaces.map((s) => ({ body: o, height: o.z0 + s })));
}

/** Hauteur du sol en ce point : celui de la maison, ou le dessus des lames et des dalles qu'on y a posées. */
export const floorAt = (others: readonly Body[], x: number, y: number, ground: number): number =>
  others.reduce((top, o) => (isDeck(o) && containsPoint(o.box, x, y) ? Math.max(top, o.z1) : top), ground);

/** Endroit du plateau le plus proche de (x, y) où l'objet tient en entier (centré s'il est trop grand), et de combien il faut le décaler. */
export function ontoTop(support: Body, item: Obb, x: number, y: number): { x: number; y: number; moved: number } {
  const room = (half: number, dx: number, dy: number) => Math.max(0, half - extentAlong(item, dx, dy));
  const clamped = (t: number, limit: number) => Math.max(-limit, Math.min(limit, t));
  return topsOf(support).map((top) => {
    const [u, v] = toBox(top, x, y);
    const cu = clamped(u, room(top.hw, top.c, top.s)), cv = clamped(v, room(top.hd, -top.s, top.c));
    return { x: top.x + cu * top.c - cv * top.s, y: top.y + cu * top.s + cv * top.c, moved: Math.hypot(cu - u, cv - v) };
  }).reduce((a, b) => (b.moved < a.moved ? b : a));
}

const closestTo = <T extends { height: number }>(plates: readonly T[], z: number): T | null =>
  plates.reduce<T | null>((best, p) => (!best || Math.abs(p.height - z) < Math.abs(best.height - z) ? p : best), null);

/**
 * Hauteur réelle d'un objet `surface` posé en (x, y) quand on le veut à `z`. Pour lui choisir une place, donner `holders(…)`.
 * `masked` = meubles masqués (logement vidé) : un objet qui reposait dessus descend au sol. `ground` = hauteur du sol en ce point.
 */
export function restHeight(others: readonly Body[], x: number, y: number, z: number | undefined, masked: readonly Body[] = [], ground = 0): number {
  const floor = floorAt(others, x, y, ground);
  if (z !== undefined && z <= ON_FLOOR) return floor;
  const plate = closestTo(platesUnder(others, x, y), z ?? HAND_HEIGHT);
  if (plate) return plate.height;
  if (z === undefined) return floor;
  return platesUnder(masked, x, y).some((p) => Math.abs(p.height - z) < CONTACT) ? floor : z;
}

/** Meuble qui porte cet objet, ou null (au sol, ou posé sur la maison elle-même). */
export function supportOf(others: readonly Body[], item: Body): Body | null {
  if (item.mount !== 'surface') return null;
  const plate = closestTo(platesUnder(others, item.box.x, item.box.y), item.z0);
  return plate && Math.abs(plate.height - item.z0) < CONTACT ? plate.body : null;
}

/** Objets posés sur ce meuble. */
export function carried(all: readonly Body[], support: Body): Body[] {
  if (!canCarry(support)) return [];
  const above = all.filter((b) => b.mount === 'surface' && b.uid !== support.uid && containsPoint(support.box, b.box.x, b.box.y));
  return above.filter((b) => supportOf(all, b)?.uid === support.uid);
}

/** Nouvelle place d'un objet porté quand son meuble passe de `before` à `after`. */
export function carriedPose(before: Body, after: Body, item: Body): Pose {
  const [u, v] = toBox(before.box, item.box.x, item.box.y);
  return {
    x: after.box.x + u * after.box.c - v * after.box.s,
    y: after.box.y + u * after.box.s + v * after.box.c,
    rot: normalizeDeg(item.pose.rot + after.pose.rot - before.pose.rot),
    z: item.pose.z + after.pose.z - before.pose.z,
  };
}
