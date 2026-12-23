/**
 * Règles de pose : ce qui bloque un meuble, ce qui mérite un avertissement, et comment l'amener au plus près
 * de l'endroit voulu. Au sol, les meubles se gênent entre eux ; au mur et au plafond, rien ne se traverse. Les murs
 * arrêtent meubles et tapis.
 */
import type { Point2 } from '../types';
import { bodyAt, isParasolTable, ROOTED, shifted, solidFor, straddles, tucksUnder, type Body, type Shape } from './bodies';
import { containsPoint, extentAlong, penetration, segmentHitsObb, toBox, type Obb, type Push } from './geometry';
import { onFloor, type LevelSpace } from './level';

/** Recouvrement toléré entre deux objets, ou avec un mur (m). */
export const TOLERANCE = 0.02;
/** Entre deux objets accrochés, plus minces que ça ne se voit : un cadre fait parfois 15 mm (m). */
export const CONTACT = 0.005;
/** Une chaise peut entrer sous une table jusqu'à cette profondeur (m). */
export const SEAT_DEPTH = 0.35;
/** À partir de cette hauteur, un meuble bouche vraiment une porte (m). */
export const TALL = 1.2;
/** Décalage accepté pour qu'un meuble puisse pivoter (m). */
const TURN_SHIFT = 0.35;
/** Écart accepté entre le mât d'un parasol et le trou de la table (m). */
const MAST_PLAY = 0.05;
/** Un élément mural plus épais que ça gêne un meuble haut placé dessous (m). */
const BULKY_WALL_UNIT = 0.15;
/** À partir de cette taille au sol, un objet du jardin est une grande pièce : piscine, trampoline, serre, abri, pergola (m). */
const LARGE = 2;
/** Un meuble qui entre de moins que ça devant une porte ne la barre pas (m). */
const DOORSTEP = 0.2;
/** Largeur d'un seul tenant qu'il faut laisser pour passer une porte (m). */
const WALKWAY = 0.55;
const MAX_PUSHES = 12;
/** Un déplacement plus petit que ça ne compte pas (m). */
const STILL = 0.002;

export interface Scene {
  /** null : bien sans plan, seuls les meubles se gênent. */
  readonly space: LevelSpace | null;
  /** Autres objets visibles du même niveau. */
  readonly others: readonly Body[];
}

/** Sol qui ne convient pas : hors de la maison ou du terrain, dans une pièce alors que l'objet se plante, ou sous un plafond trop bas. */
type Misplaced = 'outside' | 'rooted' | 'tall';

export interface Blocker {
  readonly kind: 'wall' | 'furniture' | 'passage' | Misplaced;
  /** Mur, porte ou uid du meuble. */
  readonly name: string;
  /**
   * Poussée qui dégage l'objet, ou le ramène dans le terrain ; absente quand c'est le sol qui ne convient pas, ou pour un
   * objet accroché (il glisse le long du mur).
   */
  readonly push?: Push;
}

export interface PlacementWarning {
  /** `passage` : gêne une porte. `overlap` : touche ce qui est accroché au-dessus, au mur ou au plafond. `beside` : touche un meuble à ses pieds. */
  readonly kind: 'passage' | 'overlap' | 'beside';
  readonly name: string;
  /** De combien l'objet empiète (m). */
  readonly depth: number;
}

// ------------------------------------------------------------------ règles

/** Recouvrement permis entre deux meubles au sol. */
function allowance(a: Body, b: Body): number {
  if (isParasolTable(a, b) && Math.hypot(a.box.x - b.box.x, a.box.y - b.box.y) < MAST_PLAY) return Infinity;
  return tucksUnder(a, b) ? SEAT_DEPTH : TOLERANCE;
}

/** Les deux objets occupent-ils les mêmes hauteurs ? */
export const sameHeights = (a: Body, b: Body): boolean => Math.min(a.z1, b.z1) - Math.max(a.z0, b.z0) > TOLERANCE + 1e-6;

/** De combien deux objets se traversent (m). */
const crossing = (a: Body, b: Body): number => (sameHeights(a, b) ? penetration(a.box, b.box)?.depth ?? 0 : 0);

/** Une crédence habille le mur : on accroche par-dessus. */
const isTiling = (shape: Shape): boolean => shape.slot === 'kitchen_wall' && shape.size[2] <= TOLERANCE;

/** Un objet accroché peut-il en gêner un autre ? */
export const sharesWall = (a: Shape, b: Shape): boolean => a.mount === 'wall' && b.mount === 'wall' && isTiling(a) === isTiling(b);

/** Longueur que `b` partage avec le mur de `a` (m). */
const shared = ({ box }: Body, b: Body): number => box.hw + extentAlong(b.box, box.c, box.s) - Math.abs(toBox(box, b.box.x, b.box.y)[0]);

/** Les deux objets se traversent-ils pour de bon ? Entre objets accrochés, la largeur en commun compte plus que l'épaisseur. */
export function touches(a: Body, b: Body): boolean {
  if (straddles(a, b) || straddles(b, a)) return false;
  if (a.mount !== 'wall' || b.mount !== 'wall') return crossing(a, b) > TOLERANCE + 1e-6;
  return sharesWall(a, b) && crossing(a, b) > CONTACT + 1e-6 && Math.max(shared(a, b), shared(b, a)) > TOLERANCE + 1e-6;
}

/** Objet qui a sa place dans le jardin : meuble d'extérieur, plante, ou ce que le catalogue laisse sortir. */
export const isOutdoor = ({ mount, category, outside }: Shape): boolean => mount !== 'ceiling' && (category === 'outdoor' || category === 'plant' || !!outside);

const isTooTall = ({ height }: Pick<LevelSpace, 'height'>, { mount, size }: Shape): boolean => mount === 'floor' && size[1] > height + TOLERANCE;

/** N'a rien à faire dans une pièce : planté en pleine terre, ou plus haut que le plafond. */
export const mustStayOut = (space: Pick<LevelSpace, 'height'>, shape: Shape): boolean => ROOTED.has(shape.slot) || isTooTall(space, shape);

/** Prend au sol la place d'une piscine ou d'un trampoline : ses pieds comptent, pas le feuillage d'un arbre ni la toile d'un parasol. */
export function isLarge({ size: [w, , d], footprint = [[0, 0, w, d]] }: Shape): boolean {
  const span = (axis: 0 | 1) =>
    Math.max(...footprint.map((f) => f[axis] + f[axis + 2] / 2)) - Math.min(...footprint.map((f) => f[axis] - f[axis + 2] / 2));
  return Math.max(span(0), span(1)) >= LARGE - TOLERANCE;
}

/** De combien l'emprise dépasse du terrain, et par où la rentrer ; null si elle y tient tout entière. */
function overflow({ garden }: LevelSpace, { box }: Body): Push | null {
  const w = extentAlong(box, 1, 0), d = extentAlong(box, 0, 1);
  const sides: Push[] = [
    { nx: 1, ny: 0, depth: garden.minX - box.x + w }, { nx: -1, ny: 0, depth: box.x + w - garden.maxX },
    { nx: 0, ny: 1, depth: garden.minY - box.y + d }, { nx: 0, ny: -1, depth: box.y + d - garden.maxY },
  ];
  const worst = sides.reduce((a, b) => (b.depth > a.depth ? b : a));
  return worst.depth > TOLERANCE ? worst : null;
}

/** Pourquoi l'endroit ne convient pas (sol, terrain, ou plafond pour ce qui y pend), ou null s'il convient. */
function misplaced(space: LevelSpace | null, body: Body): Blocker | null {
  if (!space || body.mount === 'wall' || body.mount === 'surface') return null;
  const wrong = (kind: Misplaced): Blocker => ({ kind, name: '' });
  if (!onFloor(space, body.box.x, body.box.y)) {
    if (!space.ground || !isOutdoor(body)) return wrong('outside');
    const push = overflow(space, body);
    return push && { ...wrong('outside'), push };
  }
  if (ROOTED.has(body.slot)) return wrong('rooted');
  return isTooTall(space, body) ? wrong('tall') : null;
}

/** Déjà mal placé, il peut bouger tant que ça n'empire pas : `now` ne dépasse pas plus du terrain que `before`. */
const noWorse = (now: Blocker, before: Blocker): boolean => !now.push || !before.push || before.push.depth > now.push.depth - 1e-3;

/** `part` : la partie de l'objet qui compte, toute son emprise ou l'un de ses pieds. */
type Visit = (kind: Blocker['kind'], name: string, box: Obb, allowed: number, part: (body: Body) => Obb) => void;

const whole = (body: Body): Obb => body.box;

/** Passe en revue tout ce que cet objet n'a pas le droit de traverser. */
function eachObstacle({ space, others }: Scene, body: Body, visit: Visit) {
  const onGround = body.mount === 'floor' || body.mount === 'rug';
  if (space && (onGround || body.mount === 'ceiling'))
    for (const s of space.solids) if (onGround || s.kind === 'wall') visit('wall', s.name, s.box, TOLERANCE, whole);
  if (body.mount !== 'floor') return;
  const near = others.filter((o) => o.mount === 'floor' && o.uid !== body.uid && sameHeights(body, o));
  body.feet.forEach((_, i) => {
    const foot = (b: Body) => b.feet[i];
    if (space && body.z1 >= TALL) for (const p of space.passages) visit('passage', p.name, p.box, TOLERANCE, foot);
    for (const o of near) for (const other of solidFor(body, o)) visit('furniture', o.uid, other, allowance(body, o), (b) => solidFor(o, b)[i]);
  });
}

/**
 * Tout ce qui empêche de poser l'objet là. `from` = sa place actuelle : s'il est déjà en collision avec un obstacle,
 * on accepte tout ce qui n'aggrave pas (il faut pouvoir l'en sortir).
 */
export function blockersOf(scene: Scene, body: Body, from?: Body): Blocker[] {
  const found: Blocker[] = [];
  eachObstacle(scene, body, (kind, name, box, allowed, part) => {
    const push = penetration(part(body), box);
    if (!push || push.depth <= allowed + 1e-6) return;
    const before = from && penetration(part(from), box);
    if (before && before.depth > push.depth - 1e-3) return;
    // Sous une table on garde la partie permise ; ailleurs on dégage complètement.
    found.push({ kind, name, push: { ...push, depth: push.depth - (allowed > TOLERANCE ? allowed : 0) } });
  });
  const wrong = misplaced(scene.space, body), before = from && misplaced(scene.space, from);
  if (wrong && !(before && noWorse(wrong, before))) found.push(wrong);
  return [...found, ...covered(scene, body, from)];
}

const hangs = ({ mount }: Shape): boolean => mount === 'wall' || mount === 'ceiling';

/** Objets accrochés que celui-ci traverserait : deux cadres ne partagent pas le même bout de mur, ni deux suspensions le même plafond. */
function covered({ others }: Scene, body: Body, from?: Body): Blocker[] {
  if (!hangs(body)) return [];
  const free = body.mount === 'ceiling';
  return others
    .filter((o) => hangs(o) && o.uid !== body.uid && touches(body, o) && !(from && crossing(from, o) > crossing(body, o) - 1e-3))
    .map((o) => ({ kind: 'furniture', name: o.uid, ...(free ? { push: penetration(body.box, o.box)! } : {}) }));
}

export const isFree = (scene: Scene, body: Body, from?: Body): boolean => blockersOf(scene, body, from).length === 0;

/** Rangé contre le mur, mais les pieds au sol : étagère à cheval sur les WC, treillis. */
const standsAtWall = ({ mount, mountHeight }: Shape): boolean => mount === 'wall' && mountHeight === 0;

/** Ce qui est permis mais gênant : meuble bas devant une porte, meuble haut dans un élément mural ou une suspension, montant dans un meuble. */
export function warningsOf({ space, others }: Scene, body: Body): PlacementWarning[] {
  const leans = standsAtWall(body);
  if (body.mount !== 'floor' && !leans) return [];
  const touched = (kind: PlacementWarning['kind'], name: string, box: Obb): PlacementWarning[] => {
    const depth = Math.max(...body.feet.map((foot) => penetration(foot, box)?.depth ?? 0));
    return depth > TOLERANCE ? [{ kind, name, depth }] : [];
  };
  const inWay = (space?.passages ?? []).flatMap((p) => touched('passage', p.name, p.box));
  const near = others.filter((o) => sameHeights(body, o));
  if (leans) return [...inWay, ...near.filter((o) => o.mount === 'floor' && !straddles(body, o)).flatMap((o) => o.feet.flatMap((foot) => touched('beside', o.uid, foot)))];
  const above = near.filter((o) => (o.mount === 'ceiling' || (o.mount === 'wall' && o.size[2] > BULKY_WALL_UNIT)) && !straddles(o, body));
  return [...inWay, ...above.flatMap((o) => touched('overlap', o.uid, o.box))];
}

// ------------------------------------------------------------------ portes

/** Ce pied entre-t-il pour de bon dans le passage ? Un meuble mince, plaqué contre l'ouverture, y est dès qu'il y tient tout entier. */
function enters(foot: Obb, door: Obb): boolean {
  if (!penetration(foot, door)) return false;
  const [u, v] = toBox(door, foot.x, foot.y).map(Math.abs);
  const deep = extentAlong(foot, -door.s, door.c);
  return door.hw + extentAlong(foot, door.c, door.s) - u > DOORSTEP && (door.hd + deep - v > DOORSTEP || v + deep <= door.hd);
}

/** La plus large bande libre d'une porte, une fois ôté ce que ces pieds occupent (m). */
function widestGap(door: Obb, feet: readonly Obb[]): number {
  const taken = feet.filter((foot) => (penetration(foot, door)?.depth ?? 0) > TOLERANCE).map((foot) => {
    const [u] = toBox(door, foot.x, foot.y), half = extentAlong(foot, door.c, door.s);
    return [u - half, u + half] as const;
  }).sort((a, b) => a[0] - b[0]);
  let widest = 0, edge = -door.hw;
  for (const [start, end] of taken) {
    widest = Math.max(widest, start - edge);
    edge = Math.max(edge, end);
  }
  return Math.max(widest, door.hw - edge);
}

/**
 * Ce meuble barre-t-il une porte ? Oui s'il entre dans son passage et n'y laisse plus de quoi marcher. `others` : ceux qui y
 * sont peut-être déjà, à deux on barre aussi bien. Ce n'est pas interdit : c'est ce qu'on ne propose jamais.
 */
export function shutsDoor(space: LevelSpace | null, body: Body, others: readonly Body[] = []): boolean {
  if (!space || body.mount !== 'floor') return false;
  return space.passages.some(({ box }) => body.feet.some((foot) => enters(foot, box))
    && widestGap(box, [body, ...others.filter((o) => o.mount === 'floor' && o.uid !== body.uid)].flatMap((b) => b.feet)) < WALKWAY);
}

// ------------------------------------------------------------------ trajets

/** Le trajet droit entre deux points évite-t-il les murs ? Les portes laissent passer. */
export function pathClear(space: LevelSpace | null, from: Point2, to: Point2): boolean {
  return !space?.pierced.some((box) => segmentHitsObb(from, to, box));
}

/** Les deux points sont-ils du même côté de tous les murs, portes fermées ? */
function sameSide(space: LevelSpace | null, from: Point2, to: Point2): boolean {
  return !space?.solids.some((s) => s.kind === 'wall' && !containsPoint(s.box, from[0], from[1]) && segmentHitsObb(from, to, s.box));
}

/** Repousse l'objet hors des obstacles, de `maxShift` au plus et sans changer de pièce. null si rien ne convient. */
export function settle(scene: Scene, wanted: Body, maxShift: number, from?: Body): Body | null {
  let body = wanted;
  for (let i = 0; i < MAX_PUSHES; i++) {
    const blockers = blockersOf(scene, body, from);
    if (!blockers.length)
      return body === wanted || sameSide(scene.space, [wanted.box.x, wanted.box.y], [body.box.x, body.box.y]) ? body : null;
    let worst: Push | undefined;
    for (const { push } of blockers) if (push && (!worst || push.depth > worst.depth)) worst = push;
    if (!worst) return null;
    const length = worst.depth + 5e-4;
    body = shifted(body, worst.nx * length, worst.ny * length);
    if (Math.hypot(body.box.x - wanted.box.x, body.box.y - wanted.box.y) > maxShift) return null;
  }
  return null;
}

/** Avance vers (x, y) sans jamais traverser d'obstacle, en glissant le long de ceux qu'on touche. */
export function march(scene: Scene, start: Body, x: number, y: number): Body {
  let body = start;
  const step = Math.min(0.2, Math.max(0.04, Math.min(start.box.hw, start.box.hd) * 0.6));
  const budget = Math.ceil(Math.hypot(x - start.box.x, y - start.box.y) / step) + 40;
  for (let i = 0; i < budget; i++) {
    const dx = x - body.box.x, dy = y - body.box.y;
    const left = Math.hypot(dx, dy);
    if (left < 1e-4) break;
    const t = Math.min(1, step / left);
    const next = settle(scene, shifted(body, dx * t, dy * t), step * 1.5, body);
    if (!next || Math.hypot(next.box.x - body.box.x, next.box.y - body.box.y) < Math.min(STILL, left / 2)) break;
    body = next;
  }
  return body;
}

/** Pivote sur place vers `rot` (degrés), en se décalant un peu si un obstacle gêne. null s'il n'y a pas la place. */
export function turned(scene: Scene, body: Body, rot: number, maxShift = TURN_SHIFT): Body | null {
  return settle(scene, bodyAt(body, { ...body.pose, rot }), maxShift, body);
}
