/**
 * Places évidentes près d'un meuble déjà là : chaises autour de la table, chevets à la tête du lit, table basse devant
 * le canapé, tapis sous la table basse. Ce sont des propositions : rien n'est vérifié ici (voir suggest.ts).
 */
import type { FurnitureSlot } from '../types';
import { isLowTable, isParasolTable, type Body, type Pose, type Shape } from './bodies';
import { normalizeDeg } from './geometry';

/** Une chaise rangée entre de 20 cm sous la table (m). */
const TUCK = 0.2;
/** Place d'un convive le long de la table (m). */
const SEAT_PITCH = 0.55;
/** Place des jambes entre un siège et une table basse (m). */
const LEG_ROOM = 0.35;
/** Passage entre le canapé et la table basse, jeu entre le lit et le chevet (m). */
const SOFA_GAP = 0.4;
const BED_GAP = 0.04;

type Size = Shape['size'];
type Places = (anchor: Body, size: Size) => Pose[];

/** Place dans le repère du meuble de référence : `u` dans sa largeur, `v` vers son dos, `turn` par rapport à lui. */
function beside(anchor: Body, u: number, v: number, turn: number): Pose {
  const { x, y, c, s } = anchor.box;
  return { x: x + u * c - v * s, y: y + u * s + v * c, rot: normalizeDeg(anchor.pose.rot + turn), z: 0 };
}

const around: Places = (table, [w, , d]) => {
  const { hw, hd } = table.box;
  const out = d / 2 + (isLowTable(table) ? LEG_ROOM : -TUCK);
  const row = (length: number) => {
    const n = Math.max(1, Math.floor(length / Math.max(SEAT_PITCH, w + 0.05)));
    return Array.from({ length: n }, (_, i) => ((i + 0.5) / n - 0.5) * length);
  };
  return [
    ...row(2 * hw).flatMap((u) => [beside(table, u, -hd - out, 180), beside(table, u, hd + out, 0)]),
    ...row(2 * hd).flatMap((v) => [beside(table, hw + out, v, -90), beside(table, -hw - out, v, 90)]),
  ];
};

/** Milieu et bord avant de ce devant quoi on s'installe : toute la largeur, ou le creux d'un meuble en L. */
function frontOf({ box, footprint }: Body): { u: number; v: number } {
  const [back, side] = footprint ?? [];
  if (!back || !side || back[1] <= side[1]) return { u: 0, v: -box.hd };
  return { u: (-Math.sign(side[0]) * side[2]) / 2, v: back[1] - back[3] / 2 };
}

const facing: Places = (desk, [, , d]) => {
  const { u, v } = frontOf(desk);
  return [beside(desk, u, v - d / 2 + TUCK, 180)];
};
const inFront: Places = (sofa, [, , d]) => {
  const { u, v } = frontOf(sofa);
  return [beside(sofa, u, v - SOFA_GAP - d / 2, 0)];
};
const atHead: Places = (bed, [w, , d]) => [1, -1].map((side) => beside(bed, side * (bed.box.hw + BED_GAP + w / 2), bed.box.hd - d / 2, 0));
/** Au centre, les grands côtés dans le même sens. */
const centred: Places = (table, [w, , d]) => [beside(table, 0, 0, w >= d === table.box.hw >= table.box.hd ? 0 : 90)];

const RULES: Partial<Record<FurnitureSlot, readonly [readonly FurnitureSlot[], Places]>> = {
  chair: [['dining_table'], around],
  outdoor_seat: [['outdoor_table'], around],
  desk_chair: [['desk'], facing],
  coffee_table: [['sofa'], inFront],
  nightstand: [['bed'], atHead],
  rug: [['coffee_table', 'dining_table'], centred],
  lamp_ceiling: [['dining_table'], centred],
};

export function anchorPoses(others: readonly Body[], shape: Shape): Pose[] {
  if (shape.slot === 'outdoor_decor') return others.filter((o) => isParasolTable(shape, o)).map((o) => beside(o, 0, 0, 0));
  const rule = shape.slot && RULES[shape.slot];
  if (!rule) return [];
  const [anchors, places] = rule;
  return others.filter((o) => o.slot && anchors.includes(o.slot)).flatMap((o) => places(o, shape.size));
}
