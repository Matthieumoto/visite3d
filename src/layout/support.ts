/** Objets posés sur un meuble : à quelle hauteur, sur lequel, et comment ils le suivent quand il bouge. */
import type { Body, Pose } from './bodies';
import { containsPoint, normalizeDeg, toBox } from './geometry';

/** Hauteur visée quand on ne précise rien (m). */
const HAND_HEIGHT = 0.9;
/** Un objet plus bas que ça est par terre (m). */
const ON_FLOOR = 0.05;
/** Écart toléré entre un objet et le plateau qui le porte (m). */
const CONTACT = 0.03;

const canCarry = (b: Body) => b.surfaces.length > 0 && b.mount !== 'surface';

/** Plateaux sous un point : le meuble et la hauteur absolue de chaque plateau. */
function platesUnder(others: readonly Body[], x: number, y: number) {
  return others.filter((o) => canCarry(o) && containsPoint(o.box, x, y)).flatMap((o) => o.surfaces.map((s) => ({ body: o, height: o.z0 + s })));
}

const closestTo = <T extends { height: number }>(plates: readonly T[], z: number): T | null =>
  plates.reduce<T | null>((best, p) => (!best || Math.abs(p.height - z) < Math.abs(best.height - z) ? p : best), null);

/**
 * Hauteur réelle d'un objet `surface` posé en (x, y) quand on le veut à `z`.
 * `masked` = meubles masqués (logement vidé) : un objet qui reposait dessus descend au sol. `ground` = hauteur du sol en ce point.
 */
export function restHeight(others: readonly Body[], x: number, y: number, z: number | undefined, masked: readonly Body[] = [], ground = 0): number {
  if (z !== undefined && z <= ON_FLOOR) return ground;
  const plate = closestTo(platesUnder(others, x, y), z ?? HAND_HEIGHT);
  if (plate) return plate.height;
  if (z === undefined) return ground;
  return platesUnder(masked, x, y).some((p) => Math.abs(p.height - z) < CONTACT) ? ground : z;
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
