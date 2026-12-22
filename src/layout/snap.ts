/**
 * Aimantation : dos au mur, meubles de cuisine et modules de terrasse bord à bord, objets accrochés au mur, calage au plafond.
 * Ces fonctions proposent une place ; elles ne vérifient pas qu'elle est libre (voir placement.ts).
 */
import type { Point2 } from '../types';
import { isDeck, isParasolTable, KITCHEN, type Body, type Pose, type Shape } from './bodies';
import { angleBetween, extentAlong, normalizeDeg, pointInPolygon, toBox } from './geometry';
import { faceRotation, onFloor, type LevelSpace, type WallFace } from './level';
import { CONTACT, sharesWall, type Scene } from './placement';

/** Un meuble dont le dos est plus près que ça d'un mur s'y colle (m). */
export const SNAP_DISTANCE = 0.25;
/** Jeu entre le dos d'un meuble et le mur (plinthe), et entre un cadre et le mur (m). */
export const WALL_GAP = 0.01;
export const HANG_GAP = 0.004;
/** Deux meubles de cuisine plus proches que ça se touchent (m). */
export const KITCHEN_SNAP = 0.06;
/** Deux modules de terrasse plus proches que ça se touchent (m) : ils sont grands, on les lâche de plus loin. */
export const DECK_SNAP = 0.2;
/** Un parasol lâché à moins de ça du milieu d'une table de jardin entre dans le trou (m). */
export const MAST_SNAP = 0.35;
/** Pas de rotation à la main (degrés). */
export const TURN_STEP = 15;
/** Écart d'angle maximal pour considérer que le dos regarde le mur (degrés). */
const BACK_ANGLE = 46;
/** Hauteur du centre d'un cadre quand le catalogue ne dit rien (m). */
const EYE_LINE = 1.5;
/**
 * De la hauteur du niveau au plafond que l'on voit (m) : il a 2 cm d'épaisseur, et le sol fini 6 mm. Sans ça, la rosace d'une
 * suspension disparaît dans le plafond et son fil semble en sortir.
 */
const CEILING_DROP = 0.026;
/** Un rideau vise la fenêtre la plus proche dans ce rayon (m). */
const CURTAIN_REACH = 1.5;

export const snapAngle = (deg: number, step = TURN_STEP): number => normalizeDeg(Math.round(deg / step) * step);

/** Bas d'un objet suspendu : son haut touche le dessous du plafond. */
export const ceilingZ = (levelHeight: number, objectHeight: number): number => Math.max(0, levelHeight - CEILING_DROP - objectHeight);

/** Position le long d'une face, et distance devant elle. */
export function onFace(face: WallFace, [x, y]: Point2): { along: number; away: number } {
  const dx = x - face.a[0], dy = y - face.a[1];
  return { along: dx * face.dir[0] + dy * face.dir[1], away: dx * face.normal[0] + dy * face.normal[1] };
}

/** Pose d'un objet de profondeur `depth` adossé à la face, centré à `along`. */
export function against(face: WallFace, along: number, depth: number, z: number, gap = WALL_GAP): Pose {
  const away = depth / 2 + gap;
  return {
    x: face.a[0] + face.dir[0] * along + face.normal[0] * away,
    y: face.a[1] + face.dir[1] * along + face.normal[1] * away,
    rot: faceRotation(face),
    z,
  };
}

// ------------------------------------------------------------------ meubles au sol

function wallSnap(space: LevelSpace, body: Body): Pose | null {
  const depth = body.size[2];
  let best: Pose | null = null, closest = Infinity;
  for (const face of space.faces) {
    if (angleBetween(body.pose.rot, faceRotation(face)) > BACK_ANGLE) continue;
    const { along, away } = onFace(face, [body.pose.x, body.pose.y]);
    const gap = away - depth / 2;
    if (gap > SNAP_DISTANCE || away < -0.05 || along < 0 || along > face.length) continue;
    if (Math.abs(gap) >= closest) continue;
    closest = Math.abs(gap);
    best = against(face, along, depth, body.pose.z);
  }
  return best;
}

/** Écart entre deux intervalles centrés, signé : négatif = recouvrement. */
const spanGap = (center: number, halfA: number, halfB: number) => Math.abs(center) - halfA - halfB;

/** Colle l'objet au voisin le plus proche s'il en est à moins de `within`, et aligne leurs côtés s'ils le sont presque. */
function edgeSnap(neighbours: readonly Body[], body: Body, pose: Pose, within: number): Pose | null {
  let best: Pose | null = null, closest = within;
  for (const o of neighbours) {
    const turn = angleBetween(pose.rot, o.pose.rot);
    const parallel = turn < 3 || turn > 177;
    if (!parallel && Math.abs(turn - 90) > 3) continue;
    // Demi-tailles de l'objet dans le repère du voisin.
    const hu = (parallel ? body.size[0] : body.size[2]) / 2, hv = (parallel ? body.size[2] : body.size[0]) / 2;
    const [u, v] = toBox(o.box, pose.x, pose.y);
    const gapU = spanGap(u, hu, o.box.hw), gapV = spanGap(v, hv, o.box.hd);
    const side = Math.abs(gapU) <= Math.abs(gapV);
    const gap = side ? gapU : gapV;
    if (Math.abs(gap) >= closest || (side ? gapV : gapU) > -within) continue;
    let nu = side ? Math.sign(u) * (hu + o.box.hw) : u;
    let nv = side ? v : Math.sign(v) * (hv + o.box.hd);
    // Dos (ou côtés) presque alignés : on aligne exactement. Un module de terrasse n'a pas de dos : ses deux bords comptent.
    const back = o.box.hd - hv, flank = o.box.hw - hu;
    const line = isDeck(body) ? Math.sign(v || 1) * back : back;
    if (side && Math.abs(v - line) < within) nv = line;
    if (!side && Math.abs(Math.abs(u) - flank) < within) nu = Math.sign(u) * flank;
    closest = Math.abs(gap);
    best = { ...pose, x: o.box.x + nu * o.box.c - nv * o.box.s, y: o.box.y + nu * o.box.s + nv * o.box.c };
  }
  return best;
}

/** Place aimantée : dos au mur pour un meuble au sol, puis bord à bord en cuisine et sur la terrasse, parasol au milieu de sa table. Rend la place de départ si rien n'attire. */
export function snapPose({ space, others }: Scene, body: Body): Pose {
  const pose = (body.mount === 'floor' && space && wallSnap(space, body)) || body.pose;
  const beside = others.filter((o) => o.uid !== body.uid && o.mount === body.mount);
  const mate = beside.find((o) => isParasolTable(o, body) && Math.hypot(o.box.x - pose.x, o.box.y - pose.y) < MAST_SNAP);
  if (mate) return { ...pose, x: mate.box.x, y: mate.box.y };
  if (isDeck(body)) return edgeSnap(beside.filter(isDeck), body, pose, DECK_SNAP) ?? pose;
  return (KITCHEN.has(body.slot) && edgeSnap(beside.filter((o) => KITCHEN.has(o.slot)), body, pose, KITCHEN_SNAP)) || pose;
}

// ------------------------------------------------------------------ objets accrochés au mur

/** Hauteur de pose : celle demandée, sinon celle du catalogue, sinon centrée à hauteur d'œil ; toujours sous le plafond. */
export function hangHeight(shape: Shape, levelHeight: number, z?: number): number {
  const wanted = z ?? shape.mountHeight ?? EYE_LINE - shape.size[1] / 2;
  return Math.max(0, Math.min(wanted, levelHeight - shape.size[1]));
}

/** Bout de mur déjà pris : une ouverture, ou un objet accroché. */
interface Taken {
  readonly from: number;
  readonly to: number;
  readonly bottom: number;
  readonly top: number;
}

/** Ce que les objets accrochés occupent de cette face, à la profondeur de `shape` : ses voisins, ce qui dépasse du mur d'à côté, une suspension toute proche. */
function hungOn(face: WallFace, shape: Shape, others: readonly Body[]): Taken[] {
  return others.filter((o) => (sharesWall(shape, o) || o.mount === 'ceiling') && o.uid !== shape.uid).flatMap((o) => {
    const { along, away } = onFace(face, [o.box.x, o.box.y]);
    const deep = extentAlong(o.box, face.normal[0], face.normal[1]), wide = extentAlong(o.box, face.dir[0], face.dir[1]);
    const inFront = away + deep > HANG_GAP + CONTACT && away - deep < shape.size[2] - CONTACT;
    return inFront ? [{ from: along - wide, to: along + wide, bottom: o.z0, top: o.z1 }] : [];
  });
}

/** Endroit libre de la face le plus proche de `along` : ni porte, ni fenêtre (sauf pour un rideau), ni autre objet accroché, ni bout de mur. */
export function freeAlong(face: WallFace, shape: Shape, along: number, z: number, others: readonly Body[] = []): number | null {
  const half = shape.size[0] / 2;
  if (face.length < 2 * half) return null;
  const curtain = shape.slot === 'curtain';
  if (curtain) {
    const windows = face.openings.filter((o) => o.type === 'window').map((o) => (o.from + o.to) / 2);
    const near = windows.sort((p, q) => Math.abs(p - along) - Math.abs(q - along))[0];
    if (near !== undefined && Math.abs(near - along) < CURTAIN_REACH) along = near;
  }
  const clamp = (t: number) => Math.max(half, Math.min(face.length - half, t));
  const taken: Taken[] = curtain ? [] : [...face.openings, ...hungOn(face, shape, others)];
  const holes = taken.filter((o) => o.top > z + 0.01 && o.bottom < z + shape.size[1] - 0.01);
  const fits = (t: number) => t >= half - 1e-9 && t <= face.length - half + 1e-9 && !holes.some((o) => t > o.from - half + 1e-6 && t < o.to + half - 1e-6);
  const options = [clamp(along), ...holes.flatMap((o) => [o.from - half, o.to + half])].filter(fits);
  return options.sort((p, q) => Math.abs(p - along) - Math.abs(q - along))[0] ?? null;
}

/** Pose d'un objet mural sur une face donnée, au plus près de `along`, sans recouvrir `others`. */
export function hangOn(face: WallFace, shape: Shape, along: number, levelHeight: number, z?: number, others?: readonly Body[]): Pose | null {
  const height = hangHeight(shape, levelHeight, z);
  const t = freeAlong(face, shape, along, height, others);
  return t === null ? null : against(face, t, shape.size[2], height, HANG_GAP);
}

/** Faces visibles depuis un point : celles de sa pièce, la façade s'il est dehors, toutes s'il est dans un mur. */
export function facesNear(space: LevelSpace, point: Point2): readonly WallFace[] {
  const room = space.rooms.find((r) => pointInPolygon(point, r.polygon));
  if (room) return space.faces.filter((f) => f.room === room.id);
  const inside = onFloor(space, point[0], point[1]);
  return space.faces.filter((f) => (f.room !== null) === inside);
}

/** Pose sur le mur le plus proche du point visé, face à la pièce, sans recouvrir `others`. null si aucun mur ne convient. */
export function nearestWallPose(space: LevelSpace | null, shape: Shape, point: Point2, z?: number, others?: readonly Body[]): Pose | null {
  if (!space) return null;
  let best: Pose | null = null, closest = Infinity;
  for (const face of facesNear(space, point)) {
    const pose = hangOn(face, shape, onFace(face, point).along, space.height, z, others);
    if (!pose) continue;
    const distance = Math.hypot(pose.x - point[0], pose.y - point[1]);
    if (distance < closest) { closest = distance; best = pose; }
  }
  return best;
}
