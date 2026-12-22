/**
 * Carte des pièces, pour l'éclairage intérieur. La sonde de lumière la plus proche d'un coin peut se trouver de l'autre
 * côté d'une cloison : sans cette carte, le coin prend la clarté de la pièce d'à côté et un filet clair apparaît.
 *
 * Elle dit, en tout point du plan, dans quelle partie de pièce lire la lumière, et à quelle distance est le mur : les
 * coins sont un peu plus sombres, comme en vrai. Fonctions pures ; lue par lightVolume.ts.
 */
import { boundsOf, closestOnSegment, pointInPolygon } from '../../layout/geometry';
import type { PlanData, PlanLevel, PlanOpening, PlanRoom, Point2 } from '../../types';

/** Côté d'une case (m). */
const CELL = 0.04;
/** Bande gardée autour de la maison (m). */
const MARGIN = 0.6;
/** Au-delà, un mur n'assombrit plus rien (m). */
export const REACH = 0.42;
/** Une case à cheval sur le mur appartient encore à la pièce (m). */
const EDGE = 0.06;
/** Écart sous lequel deux abscisses sont la même (m). */
const SAME = 1e-3;
/** Une ouverture dont le bas est plus haut que ça laisse un mur sous elle (m). */
const LOW_SILL = 0.1;

export interface Rect {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

/** Partie de pièce où lire la lumière. Hauteurs en mètres ; `floor` ou `ceiling` nul : ouvert (cage d'escalier). */
export interface Zone extends Rect {
  bottom: number;
  top: number;
  floor: number | null;
  ceiling: number | null;
  /** Numéro de la pièce, à partir de 1 ; 0 : aucune. */
  room: number;
}

export interface RoomMap {
  /** Cases d'un étage ; les étages sont empilés, du plus bas au plus haut. */
  width: number;
  height: number;
  levels: number;
  /** Coin et taille de la carte, dans le plan (m). */
  min: Point2;
  size: Point2;
  /** Hauteurs qui séparent les étages. */
  splits: number[];
  /** Numéro de zone par case : FREE, OUTSIDE, ou celui d'une partie de pièce. */
  zone: Uint8Array<ArrayBuffer>;
  /** Distance au mur par case : 0 = contre le mur, 255 = REACH ou plus. */
  wall: Uint8Array<ArrayBuffer>;
  zones: Zone[];
}

/** Zone des cases où la lumière se lit librement : dans une ouverture, dans un mur. */
export const FREE = 0;
/** Zone des cases hors de la maison : une façade ne reçoit pas la lumière des pièces qui sont derrière elle. */
export const OUTSIDE = 1;
const NOWHERE: Zone = { x0: 0, y0: 0, x1: 0, y1: 0, bottom: 1, top: 0, floor: null, ceiling: null, room: 0 };

const distinct = (values: number[]) => [...values].sort((a, b) => a - b).filter((v, i, all) => i === 0 || v - all[i - 1] > SAME);
const covers = (a: Rect, b: Rect) => a !== b && a.x0 <= b.x0 && a.y0 <= b.y0 && a.x1 >= b.x1 && a.y1 >= b.y1;

/** Les plus grands rectangles d'une pièce à angles droits. Vide si un mur est de biais. */
export function rectanglesOf(polygon: readonly Point2[]): Rect[] {
  const straight = polygon.every(([x, y], i) => {
    const [nx, ny] = polygon[(i + 1) % polygon.length];
    return Math.abs(x - nx) < SAME || Math.abs(y - ny) < SAME;
  });
  if (!straight) return [];
  const xs = distinct(polygon.map((p) => p[0])), ys = distinct(polygon.map((p) => p[1]));
  const isFull = (i0: number, i1: number, j0: number, j1: number) => {
    for (let i = i0; i < i1; i++) for (let j = j0; j < j1; j++)
      if (!pointInPolygon([(xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2], polygon)) return false;
    return true;
  };
  const found: Rect[] = [];
  for (let i0 = 0; i0 < xs.length; i0++) for (let i1 = i0 + 1; i1 < xs.length; i1++)
    for (let j0 = 0; j0 < ys.length; j0++) for (let j1 = j0 + 1; j1 < ys.length; j1++)
      if (isFull(i0, i1, j0, j1)) found.push({ x0: xs[i0], y0: ys[j0], x1: xs[i1], y1: ys[j1] });
  return found.filter((r) => !found.some((other) => covers(other, r)));
}

/** Distance d'un point au bord d'un rectangle, positive dedans. */
const depthIn = ({ x0, y0, x1, y1 }: Rect, x: number, y: number) => Math.min(x - x0, x1 - x, y - y0, y1 - y);

/** Côtés d'une pièce, sans les passages : une porte ne fait pas d'ombre. */
function solidSides({ polygon }: PlanRoom, openings: readonly PlanOpening[]): [Point2, Point2][] {
  const passages = openings.filter((o) => o.type !== 'window' || o.sill < LOW_SILL);
  return polygon.flatMap((a, i): [Point2, Point2][] => {
    const b = polygon[(i + 1) % polygon.length];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const u: Point2 = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
    const at = (t: number): Point2 => [a[0] + u[0] * t, a[1] + u[1] * t];
    const holes = passages.flatMap(({ at: [x, y], dir, width, thickness }): [number, number][] => {
      const isParallel = Math.abs(u[0] * dir[1] - u[1] * dir[0]) < 0.05;
      const away = Math.abs((x - a[0]) * u[1] - (y - a[1]) * u[0]);
      const along = (x - a[0]) * u[0] + (y - a[1]) * u[1];
      return isParallel && away < thickness / 2 + EDGE ? [[along - width / 2, along + width / 2]] : [];
    });
    const cuts = [0, ...holes.sort((p, q) => p[0] - q[0]).flat(), length].map((t) => Math.max(0, Math.min(length, t)));
    return Array.from({ length: cuts.length / 2 }, (_, k): [number, number] => [cuts[k * 2], cuts[k * 2 + 1]])
      .filter(([from, to]) => to - from > SAME)
      .map(([from, to]): [Point2, Point2] => [at(from), at(to)]);
  });
}

/** Distance au montant le plus proche pour un point pris dans une ouverture ; null s'il n'y est pas. */
function jambDistance({ at, dir, width, thickness }: PlanOpening, x: number, y: number): number | null {
  const along = Math.abs((x - at[0]) * dir[0] + (y - at[1]) * dir[1]);
  const across = Math.abs((x - at[0]) * dir[1] - (y - at[1]) * dir[0]);
  return across < thickness / 2 && along < width / 2 ? width / 2 - along : null;
}

const shade = (distance: number) => Math.round(255 * Math.min(1, distance / REACH));

function areaOf(polygon: readonly Point2[], margin = 0): Rect {
  const { minX, minY, maxX, maxY } = boundsOf([polygon]);
  return { x0: minX - margin, y0: minY - margin, x1: maxX + margin, y1: maxY + margin };
}

export function roomMap(plan: PlanData): RoomMap {
  const levels = [...plan.levels].sort((a, b) => a.z - b.z);
  const house = areaOf(levels.flatMap((l) => l.footprint), MARGIN);
  const width = Math.ceil((house.x1 - house.x0) / CELL), height = Math.ceil((house.y1 - house.y0) / CELL);
  const splits = levels.slice(1).map((l, i) => (levels[i].z + levels[i].height + l.z) / 2);
  const zone = new Uint8Array(width * height * levels.length).fill(OUTSIDE);
  const wall = new Uint8Array(zone.length).fill(255);
  const zones: Zone[] = [NOWHERE, NOWHERE];

  /** Parcourt les cases d'un étage qui touchent un rectangle. */
  const each = (k: number, area: Rect, visit: (cell: number, x: number, y: number) => void) => {
    const i0 = Math.max(0, Math.floor((area.x0 - house.x0) / CELL)), i1 = Math.min(width, Math.ceil((area.x1 - house.x0) / CELL));
    const j0 = Math.max(0, Math.floor((area.y0 - house.y0) / CELL)), j1 = Math.min(height, Math.ceil((area.y1 - house.y0) / CELL));
    for (let j = j0; j < j1; j++) for (let i = i0; i < i1; i++)
      visit((k * height + j) * width + i, house.x0 + (i + 0.5) * CELL, house.y0 + (j + 0.5) * CELL);
  };
  /** Trémie dans le plancher de l'étage `k` : la lumière y passe d'un étage à l'autre. */
  const isWell = (level: PlanLevel | undefined, x: number, y: number) => !!level?.stairwells.some((well) => pointInPolygon([x, y], well));

  let rooms = 0;
  const drawRoom = (room: PlanRoom, k: number, openings: readonly PlanOpening[]) => {
    const { z, height: h } = levels[k];
    const number = ++rooms;
    const sides = solidSides(room, openings);
    const rects = rectanglesOf(room.polygon);
    /** Zones de cette pièce : une par rectangle, et par ouverture vers le haut ou le bas. */
    const known = new Map<string, number>();
    each(k, areaOf(room.polygon, EDGE), (cell, x, y) => {
      const isInside = pointInPolygon([x, y], room.polygon);
      if (isInside) wall[cell] = shade(Math.min(...sides.map(([a, b]) => closestOnSegment([x, y], a, b).distance)));
      const depths = rects.map((r) => depthIn(r, x, y));
      const best = depths.indexOf(Math.max(...depths));
      if (best < 0 || depths[best] < -EDGE || (!isInside && zone[cell] > OUTSIDE)) return;
      const down = isWell(levels[k], x, y), up = isWell(levels[k + 1], x, y);
      const key = `${best}${down}${up}`;
      const id = known.get(key) ?? zones.push({
        ...rects[best],
        bottom: down && k > 0 ? splits[k - 1] : z,
        top: up ? splits[k] : z + h,
        floor: down ? null : z,
        ceiling: up ? null : z + h,
        room: number,
      }) - 1;
      known.set(key, id);
      zone[cell] = id;
    });
  };

  levels.forEach((level, k) => {
    const openings = level.walls.flatMap((w) => w.openings);
    // Dans les murs, distance nulle. Les pièces, puis les ouvertures, passent par-dessus.
    each(k, areaOf(level.footprint), (cell, x, y) => {
      if (!pointInPolygon([x, y], level.footprint)) return;
      zone[cell] = FREE;
      wall[cell] = 0;
    });
    for (const room of level.rooms) drawRoom(room, k, openings);
    for (const o of openings) {
      const reach = Math.max(o.width, o.thickness);
      each(k, { x0: o.at[0] - reach, y0: o.at[1] - reach, x1: o.at[0] + reach, y1: o.at[1] + reach }, (cell, x, y) => {
        const jamb = jambDistance(o, x, y);
        if (jamb === null) return;
        zone[cell] = FREE;
        wall[cell] = shade(jamb);
      });
    }
  });
  return { width, height, levels: levels.length, min: [house.x0, house.y0], size: [width * CELL, height * CELL], splits, zone, wall, zones };
}

/** Numéro de zone d'un point du plan, à cette hauteur. */
function zoneAt(map: RoomMap, x: number, y: number, height: number): number {
  const level = map.splits.filter((split) => height >= split).length;
  const i = Math.floor(((x - map.min[0]) / map.size[0]) * map.width);
  const j = Math.floor(((y - map.min[1]) / map.size[1]) * map.height);
  if (i < 0 || i >= map.width || j < 0 || j >= map.height) return OUTSIDE;
  return map.zone[(level * map.height + j) * map.width + i];
}

/** Pièce où se trouve un point du plan, à cette hauteur ; 0 dehors, dans un mur ou dans une porte. */
export const roomAt = (map: RoomMap, x: number, y: number, height: number): number => map.zones[zoneAt(map, x, y, height)].room;

/** Le point est-il hors de la maison ? Faux dans un mur ou dans une porte. */
export const isOutside = (map: RoomMap, x: number, y: number, height: number): boolean => zoneAt(map, x, y, height) === OUTSIDE;
