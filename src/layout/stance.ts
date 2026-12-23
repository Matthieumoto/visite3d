/**
 * D'où regarder, debout, un grand meuble qui vient d'être posé à ses pieds. Dans une pièce meublée, la seule place libre est
 * souvent celle où l'on se tient : sans reculer, on ne verrait que son assise.
 */
import type { Point2 } from '../types';
import { bodyAt, type Body, type Shape } from './bodies';
import { pointInPolygon, segmentHitsObb, toBox } from './geometry';
import { isFree, pathClear, type Scene } from './placement';

/** Le visiteur, tenu pour un meuble : ce qui gêne l'un gêne l'autre. */
export const VISITOR: Omit<Shape, 'level'> = { uid: '', mount: 'floor', category: 'decor', size: [0.5, 1.7, 0.5], surfaces: [], outside: true };
/** Plus petit, on le voit en entier même de près (m). */
const LARGE = 0.8;
/** Plus près de son bord, on est dessus ou collé à lui (m). */
const TOO_CLOSE = 0.7;
/** Recul depuis son bord : au moins, l'idéal pour 1 m de meuble, au plus (m). */
const NEAREST = 1.1, IDEAL = 1.2, FARTHEST = 3;
/** Pas d'essai autour de lui (m). */
const STEP = 0.2;
/** Plus haut, un autre meuble cache ce qui est derrière (m). */
const SCREEN = 1.2;
/** Prix d'une vue de côté ou de dos, en mètres. */
const ASKEW = 1.5;

/** Du visiteur au bord du meuble, vu de dessus (m). */
function gapTo({ box }: Body, [x, y]: Point2): number {
  const [u, v] = toBox(box, x, y);
  return Math.hypot(Math.max(0, Math.abs(u) - box.hw), Math.max(0, Math.abs(v) - box.hd));
}

/** Points d'une grille centrée sur le meuble. */
function around({ box }: Body): Point2[] {
  const n = Math.ceil((Math.max(box.hw, box.hd) + FARTHEST) / STEP);
  const steps = Array.from({ length: 2 * n + 1 }, (_, i) => (i - n) * STEP);
  return steps.flatMap((dx) => steps.map((dy): Point2 => [box.x + dx, box.y + dy]));
}

/**
 * Où reculer pour voir ce meuble en entier, sans changer de pièce : une place libre, d'où ni mur ni rien de haut ne le cache,
 * plutôt en face de lui et près de `from`. null si l'on est bien où l'on est, ou s'il n'y a pas mieux.
 */
export function stanceFor({ space, others }: Scene, body: Body, from: Point2): Point2 | null {
  const span = Math.max(...body.size);
  if (body.mount !== 'floor' || span < LARGE || gapTo(body, from) >= TOO_CLOSE) return null;
  const { box, level } = body, middle: Point2 = [box.x, box.y];
  /** Pièce de ce point ; aucune au jardin. */
  const roomOf = (at: Point2) => space?.rooms.find((r) => pointInPolygon(at, r.polygon));
  const room = roomOf(from);
  const ideal = Math.max(NEAREST, IDEAL * span);
  const screens = others.filter((o) => o.uid !== body.uid && o.mount !== 'ceiling' && o.z1 > SCREEN);
  const costOf = (at: Point2): number => {
    const [, ahead] = toBox(box, at[0], at[1]), away = Math.hypot(at[0] - box.x, at[1] - box.y);
    return Math.hypot(at[0] - from[0], at[1] - from[1]) + Math.abs(gapTo(body, at) - ideal) + ASKEW * (1 + ahead / away);
  };
  const suits = (at: Point2): boolean =>
    roomOf(at) === room && pathClear(space, at, middle) && !screens.some((o) => o.feet.some((foot) => segmentHitsObb(at, middle, foot))) &&
    isFree({ space, others }, bodyAt({ ...VISITOR, level }, { x: at[0], y: at[1], rot: 0, z: 0 }));
  return around(body)
    .filter((at) => gapTo(body, at) >= NEAREST && gapTo(body, at) <= FARTHEST)
    .map((at) => ({ at, cost: costOf(at) }))
    .sort((a, b) => a.cost - b.cost)
    .find(({ at }) => suits(at))?.at ?? null;
}
