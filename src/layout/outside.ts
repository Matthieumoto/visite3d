/**
 * Où proposer un meuble dehors tant que le visiteur n'a pas montré d'endroit : la terrasse pour s'attabler, le jardin
 * derrière la maison pour le reste. Une piscine ne va que derrière ; un pot peut aller devant s'il n'y a plus que ça. Rien
 * sur l'allée du garage, ni sur le chemin de l'entrée.
 */
import type { FurnitureDef, FurnitureSlot, PlanYard, Point2, YardArea } from '../types';
import type { Body, Shape } from './bodies';
import { boundsOf, corners, coverPolygon, extentAlong, penetration, pointInPolygon, toBox, type Bounds, type Obb } from './geometry';
import { onFloor, type LevelSpace } from './level';
import { isLarge, isOutdoor, TOLERANCE, type Scene } from './placement';
import { roomCenter } from './rooms';
import { bodiesIn, type Aim } from './suggest';

/** Un endroit à essayer, et jusqu'où l'on peut s'en écarter. */
export interface Nook extends Omit<Aim, 'aimed'> {
  readonly at: Point2;
}

const TERRACE = 'terrasse';
/** Zones du plan où l'on roule et où l'on marche. */
const PATHS = /^(allee|marche)/;
const TERRACE_SLOTS: ReadonlySet<FurnitureSlot | undefined> = new Set<FurnitureSlot>(['outdoor_table', 'outdoor_seat']);
const TERRACE_TAGS: ReadonlySet<string> = new Set(['parasol', 'barbecue', 'plancha', 'brasero', 'tapis']);
/** Pas de la grille qui cherche le coin le plus dégagé (m). */
const STEP = 0.5;

type Rule = (body: Body) => boolean;

/** La terrasse, si le plan en donne une. */
export const terraceOf = (yard: PlanYard | undefined): YardArea | undefined => yard?.areas.find((area) => area.name === TERRACE);

const isForTerrace = ({ slot, tags }: FurnitureDef): boolean => TERRACE_SLOTS.has(slot) || !!tags?.some((tag) => TERRACE_TAGS.has(tag));

const distanceTo = (box: Obb, x: number, y: number): number => {
  const [u, v] = toBox(box, x, y);
  return Math.hypot(Math.max(0, Math.abs(u) - box.hw), Math.max(0, Math.abs(v) - box.hd));
};

/** Le point le plus loin de tout : des bords, et de ce qui est déjà là. */
function openSpot({ minX, minY, maxX, maxY }: Bounds, others: readonly Body[]): Point2 {
  let best: Point2 = [(minX + maxX) / 2, (minY + maxY) / 2], widest = -1;
  for (let x = minX + STEP; x < maxX; x += STEP) for (let y = minY + STEP; y < maxY; y += STEP) {
    const free = Math.min(x - minX, maxX - x, y - minY, maxY - y, ...others.map((o) => distanceTo(o.box, x, y)));
    if (free > widest) { widest = free; best = [x, y]; }
  }
  return best;
}

const standsOn = ({ feet }: Body, { polygon }: YardArea): boolean => feet.every((foot) => corners(foot).every((p) => pointInPolygon(p, polygon)));

/** D'aplomb et hors du chemin : un pied sur la terrasse et l'autre dans l'herbe, un meuble pencherait. */
function clearOfPaths({ yard }: LevelSpace): Rule {
  const areas = (yard?.areas ?? []).map((area) => ({ area, boxes: coverPolygon(area.polygon) }));
  const reaches = ({ feet }: Body, boxes: readonly Obb[]) => feet.some((foot) => boxes.some((box) => (penetration(foot, box)?.depth ?? 0) > TOLERANCE));
  return (body) => areas.every(({ area, boxes }) => !reaches(body, boxes) || (!PATHS.test(area.name) && standsOn(body, area)));
}

const isBehind = ({ bounds }: LevelSpace): Rule => ({ box }) => box.y - extentAlong(box, 0, 1) >= bounds.maxY - TOLERANCE;

/**
 * Endroits du terrain où proposer ce meuble, du meilleur au dernier recours ; aucun s'il reste dans la maison. `at` : là où
 * se tient le visiteur, s'il est dehors.
 */
export function yardNooks(scene: Scene, def: FurnitureDef, shape: Shape, at?: Point2): Nook[] {
  const { space } = scene;
  if (!space?.ground || !isOutdoor(shape)) return [];
  const clear = clearOfPaths(space), behind = isBehind(space);
  const large = isLarge(shape), garden = def.category === 'outdoor';
  const back: Rule = (body) => behind(body) && clear(body);
  const outside = at && !onFloor(space, at[0], at[1]) ? at : null;
  // Une voiture garde le droit d'être dans l'allée, là où est le visiteur.
  const here: Nook[] = outside && (!large || !garden || outside[1] > space.bounds.maxY) ? [{ at: outside, within: large ? (garden ? back : undefined) : clear }] : [];
  if (!garden && (large || !shape.outside)) return here;
  const terrace = isForTerrace(def) ? terraceOf(space.yard) : undefined;
  const lawn: Bounds = { ...space.garden, minY: space.bounds.maxY };
  const open = openSpot(lawn, bodiesIn(scene, null));
  return [
    ...here,
    ...(terrace ? [{ at: roomCenter({ id: TERRACE, name: TERRACE, polygon: terrace.polygon }), within: (body: Body) => standsOn(body, terrace), area: boundsOf([terrace.polygon]) }] : []),
    { at: open, within: back, area: lawn },
    ...(large ? [] : [{ at: open, within: clear }]),
  ];
}
