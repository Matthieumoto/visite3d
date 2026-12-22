/** Un meuble vu par les règles de pose : sa taille, comment il tient, et la boîte qu'il occupe une fois posé. */
import type { FurnitureCategory, FurnitureDef, FurnitureSlot, Mount } from '../types';
import { extentAlong, moved, obb, toBox, type Obb } from './geometry';

/** Place d'un objet : centre de l'emprise (plan), rotation (degrés), bas au-dessus du sol du niveau (m). */
export interface Pose {
  readonly x: number;
  readonly y: number;
  readonly rot: number;
  readonly z: number;
}

/** Ce qui ne change pas quand on déplace l'objet. */
export interface Shape {
  readonly uid: string;
  readonly level: number;
  readonly mount: Mount;
  readonly slot?: FurnitureSlot;
  readonly category: FurnitureCategory;
  /** [largeur, hauteur, profondeur] (m). */
  readonly size: readonly [number, number, number];
  /** Hauteurs des plateaux, du plus bas au plus haut. */
  readonly surfaces: readonly number[];
  /** Hauteur de pose conseillée par le catalogue. */
  readonly mountHeight?: number;
  /** Pieds, ou bras d'un meuble en L (voir FurnitureDef). */
  readonly footprint?: FurnitureDef['feet'];
  /** Débord d'un îlot côté tabourets (m) : voir `solidFor`. */
  readonly legroom?: number;
  /** Meuble de la maison qui peut aussi sortir : vélo, voiture, chien (voir OUTSIDE_TAGS). */
  readonly outside?: boolean;
}

export interface Body extends Shape {
  readonly pose: Pose;
  readonly box: Obb;
  /** Ce qui gêne un autre meuble ou le visiteur : toute l'emprise, les pieds d'un parasol ou d'un arbre, les bras d'un canapé d'angle. */
  readonly feet: readonly Obb[];
  /** Bas et haut au-dessus du sol du niveau. */
  readonly z0: number;
  readonly z1: number;
}

type Slots = ReadonlySet<FurnitureSlot | undefined>;
const slots = (...list: FurnitureSlot[]): Slots => new Set(list);

export const SEATS = slots('chair', 'stool', 'desk_chair', 'outdoor_seat', 'bench');
/** Tables où l'on s'assoit : voir `tucksUnder`. */
export const TABLES = slots('dining_table', 'desk', 'outdoor_table', 'console');
export const KITCHEN = slots('kitchen_base', 'kitchen_wall', 'kitchen_tall', 'appliance');
/** Mots du catalogue qui laissent sortir un meuble de la maison. */
const OUTSIDE_TAGS: ReadonlySet<string> = new Set(['extérieur', 'jardin', 'terrasse']);
/** Plantés en pleine terre. */
export const ROOTED = slots('tree', 'hedge');
const WALL_BACKED = slots(
  'bed', 'sofa', 'media', 'nightstand', 'wardrobe', 'dresser', 'desk', 'shelf', 'sideboard', 'console', 'bench',
  'kitchen_base', 'kitchen_wall', 'kitchen_tall', 'appliance',
  'toilet', 'washbasin', 'shower', 'bathtub', 'radiator', 'mirror', 'utility',
);
/** Meubles dont le dessus sert de plateau même si le catalogue ne le dit pas. */
const FLAT_TOPS = slots(
  'coffee_table', 'side_table', 'media', 'dining_table', 'nightstand', 'dresser', 'desk', 'shelf', 'sideboard', 'console',
  'kitchen_base', 'outdoor_table',
);

/** Assises et matelas (m) : hauteurs mesurées sur les modèles du catalogue, pour les coussins et les plaids. */
const SEAT_TOPS: Partial<Record<FurnitureSlot, number>> = { sofa: 0.4, armchair: 0.5, chair: 0.45, bench: 0.45, bed: 0.54 };

/** À partir de cette hauteur, un meuble déborde au-dessus de ses pieds ; en dessous, ses morceaux sont les bras d'un L (m). Comme scripts/lib/feet.mjs. */
const OVERHANG = 1.9;

/** Table basse en dessous de cette hauteur ; pied de parasol compté au milieu en dessous de cet écart (m). */
const LOW_TABLE = 0.5;
const MAST_OFFSET = 0.05;
/** Hauteur libre sous la première tablette d'une étagère qui enjambe les WC (m). */
const UNDER_SHELF = 0.93;
/** Place d'un montant de cette étagère, à chaque bout (m). */
const UPRIGHT = 0.03;
/** Bord d'une baignoire, de chaque côté (m). */
const BATH_RIM = 0.1;

export const mountOf = (def: FurnitureDef): Mount => def.mount ?? 'floor';

/** Sol à poser (terrasse en bois, dalles) : il se pose comme un tapis, et des meubles se posent dessus. */
export const isDeck = ({ mount, surfaces }: Shape): boolean => mount === 'rug' && surfaces.length > 0;

export const isLowTable = ({ slot, size }: Shape): boolean => TABLES.has(slot) && size[1] <= LOW_TABLE;

/** Un siège se glisse sous une table, sauf si elle est basse. Dans les deux sens. */
export const tucksUnder = (a: Shape, b: Shape): boolean =>
  SEATS.has(a.slot) ? TABLES.has(b.slot) && !isLowTable(b) : SEATS.has(b.slot) && TABLES.has(a.slot) && !isLowTable(a);

/** Ce que `shape` ne traverse pas chez l'autre meuble. Un siège s'avance sous le débord d'un îlot : pour lui, seul le caisson compte. */
export function solidFor(shape: Shape, { box, feet, legroom }: Body): readonly Obb[] {
  if (!legroom || !SEATS.has(shape.slot)) return feet;
  const cut = legroom / 2;
  return [{ ...box, x: box.x + box.s * cut, y: box.y - box.c * cut, hd: box.hd - cut }];
}

/** Le mât d'un parasol droit passe par le trou du milieu d'une table de jardin ; une table basse n'en a pas. Dans les deux sens. */
export function isParasolTable(a: Shape, b: Shape): boolean {
  if (a.slot === 'outdoor_table') return b.slot !== 'outdoor_table' && isParasolTable(b, a);
  const [foot, second] = a.footprint ?? [];
  return b.slot === 'outdoor_table' && !isLowTable(b)
    && a.slot === 'outdoor_decor' && a.size[1] >= OVERHANG && !!foot && !second && Math.hypot(foot[0], foot[1]) < MAST_OFFSET;
}

/** L'étagère sur pieds d'une salle de bains peut enjamber les WC, si le réservoir passe sous ses tablettes et la cuvette entre ses montants. */
export const canStraddle = (shelf: Shape, bowl: Shape): boolean =>
  shelf.slot === 'bath_accessory' && shelf.mount === 'wall' && shelf.mountHeight === 0
  && bowl.slot === 'toilet' && bowl.size[1] <= UNDER_SHELF && bowl.size[0] <= shelf.size[0] - 2 * UPRIGHT;

/** Elle les enjambe bien : là où sont les deux, la cuvette est entre les montants. */
export const straddles = (shelf: Body, bowl: Body): boolean =>
  canStraddle(shelf, bowl)
  && Math.abs(toBox(shelf.box, bowl.box.x, bowl.box.y)[0]) + extentAlong(bowl.box, shelf.box.c, shelf.box.s) <= shelf.box.hw - UPRIGHT + 1e-6;

/** Un pont de baignoire va d'un bord à l'autre de celle-ci. */
export const bridges = (item: Shape, bath: Shape): boolean =>
  bath.slot === 'bathtub' && item.slot === 'bath_accessory' && item.mount === 'surface' && item.size[0] >= bath.size[2] - 2 * BATH_RIM;

/** Ce meuble peut-il porter cet objet ? Sur une baignoire, tout le reste flotterait au-dessus de l'eau. */
export const carries = (support: Shape, item: Shape): boolean => support.slot !== 'bathtub' || bridges(item, support);

/** Meuble qui se range contre un mur (lit, canapé, rangement, cuisine, sanitaire). */
export const isWallBacked = (slot: FurnitureSlot | undefined): boolean => WALL_BACKED.has(slot);

/** Plateaux où poser un objet : ceux du catalogue, sinon le dessus d'une table ou l'assise d'un canapé. */
export function surfacesOf(def: FurnitureDef): number[] {
  if (def.surfaces?.length) return [...def.surfaces].sort((a, b) => a - b);
  const top = def.dimensions[1], seat = def.slot && SEAT_TOPS[def.slot];
  if (seat !== undefined) return [Math.min(seat, top)];
  return FLAT_TOPS.has(def.slot) ? [top] : [];
}

export function shapeOf(uid: string, level: number, def: FurnitureDef): Shape {
  return {
    uid, level, mount: mountOf(def), slot: def.slot, category: def.category, size: def.dimensions, surfaces: surfacesOf(def),
    ...(def.mountHeight === undefined ? {} : { mountHeight: def.mountHeight }),
    ...(def.feet?.length ? { footprint: def.feet } : {}),
    ...(def.legroom ? { legroom: def.legroom } : {}),
    ...(def.tags?.some((tag) => OUTSIDE_TAGS.has(tag)) ? { outside: true } : {}),
  };
}

export function bodyAt(shape: Shape, pose: Pose): Body {
  const [w, h, d] = shape.size;
  const box = obb(pose.x, pose.y, w / 2, d / 2, pose.rot);
  const feet = shape.footprint?.map(([x, y, width, depth]) =>
    obb(pose.x + x * box.c - y * box.s, pose.y + x * box.s + y * box.c, width / 2, depth / 2, pose.rot));
  return {
    uid: shape.uid, level: shape.level, mount: shape.mount, slot: shape.slot, category: shape.category, size: shape.size,
    surfaces: shape.surfaces, mountHeight: shape.mountHeight, footprint: shape.footprint, legroom: shape.legroom, outside: shape.outside,
    pose, box, feet: feet ?? [box], z0: pose.z, z1: pose.z + h,
  };
}

/** Rectangles que couvre le dessus d'un meuble : toute son emprise, ou les deux bras d'un L, qui se recouvrent dans l'angle. */
export function topsOf({ box, feet: [back], footprint, size: [, height, depth] }: Body): readonly Obb[] {
  const side = footprint?.[1];
  if (!back || !side || height >= OVERHANG) return [box];
  return [back, obb(box.x + side[0] * box.c, box.y + side[0] * box.s, side[2] / 2, depth / 2, (Math.atan2(box.s, box.c) * 180) / Math.PI)];
}

/** Place d'un meuble remplacé par un autre de taille `size` : adossé ou accroché, son dos reste où il était ; sinon, son centre. */
export function swapPose(before: Body, size: Shape['size']): Pose {
  if (before.mount !== 'wall' && (before.mount !== 'floor' || !isWallBacked(before.slot))) return before.pose;
  const forward = (size[2] - before.size[2]) / 2;
  return { ...before.pose, x: before.pose.x + before.box.s * forward, y: before.pose.y - before.box.c * forward };
}

/** Le même objet, déplacé sans tourner. */
export function shifted(body: Body, dx: number, dy: number): Body {
  return {
    ...body, pose: { ...body.pose, x: body.pose.x + dx, y: body.pose.y + dy },
    box: moved(body.box, dx, dy), feet: body.feet.map((foot) => moved(foot, dx, dy)),
  };
}
