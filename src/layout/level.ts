/**
 * Un niveau du plan vu par les meubles : ce qui est plein (murs, escalier, trémie, garde-corps),
 * les passages à laisser libres devant les portes, et les faces de murs où s'adosser ou accrocher.
 */
import type { PlanData, PlanOpening, PlanRoom, PlanWall, PlanYard, Point2 } from '../types';
import { boundsOf, coverPolygon, normalizeDeg, obb, obbAlong, pointInPolygon, signedArea, type Bounds, type Obb } from './geometry';
import { planLevel } from './rooms';
import { gardenOf, yardHeight } from './yard';

/** Débattement à laisser libre devant une porte, de chaque côté du mur (m). */
export const DOOR_CLEARANCE = 0.7;
/** Un point à cette distance derrière une porte, sous le toit mais dans aucune pièce, est au fond d'un placard (m). */
const CLOSET_PROBE = 0.25;
/** Une fenêtre qui descend plus bas que ça est une porte-fenêtre : on y passe. */
const PASSAGE_SILL = 0.1;
const RAILING_THICKNESS = 0.05;
/** Écart toléré entre le contour d'une pièce et la face du mur qui la borde (m). */
const FACE_TOLERANCE = 0.03;
/** Une altitude de sol sous ce seuil (m) : le niveau est de plain-pied avec le jardin. */
const GROUND_Z = 0.5;

export interface Solid {
  readonly name: string;
  readonly kind: 'wall' | 'stairs' | 'stairwell' | 'railing';
  readonly box: Obb;
}

/** Zone à laisser libre devant une ouverture. */
export interface Passage {
  readonly name: string;
  readonly type: PlanOpening['type'];
  readonly box: Obb;
}

export interface FaceOpening {
  readonly name: string;
  readonly type: PlanOpening['type'];
  /** Début et fin le long de la face (m). */
  readonly from: number;
  readonly to: number;
  /** Bas et haut au-dessus du sol (m). */
  readonly bottom: number;
  readonly top: number;
  /** On passe par là (porte, arche, porte-fenêtre). */
  readonly passage: boolean;
}

/** Face d'un mur, vue d'une pièce (ou de dehors si `room` est null). */
export interface WallFace {
  readonly room: string | null;
  readonly a: Point2;
  /** Direction le long du mur, et normale qui s'éloigne du mur (unitaires). */
  readonly dir: Point2;
  readonly normal: Point2;
  readonly length: number;
  readonly openings: readonly FaceOpening[];
}

export interface LevelSpace {
  readonly index: number;
  /** Hauteur sous plafond (m). */
  readonly height: number;
  /** De plain-pied : un meuble d'extérieur peut sortir dans le jardin. */
  readonly ground: boolean;
  /** Contours du plancher. */
  readonly floors: readonly (readonly Point2[])[];
  readonly bounds: Bounds;
  /** Jusqu'où un meuble de jardin peut aller. */
  readonly garden: Bounds;
  /** Terrasse, allées et pelouse, si le plan les donne. */
  readonly yard?: PlanYard;
  readonly solids: readonly Solid[];
  /** Murs sans leurs passages : pour savoir si un trajet traverse un mur. */
  readonly pierced: readonly Obb[];
  readonly passages: readonly Passage[];
  readonly faces: readonly WallFace[];
  readonly rooms: readonly PlanRoom[];
}

const isPassage = (o: PlanOpening) => o.type !== 'window' || o.sill <= PASSAGE_SILL;

/** Morceaux de [from, to] qui restent quand on enlève les intervalles donnés. */
function remaining(from: number, to: number, holes: readonly (readonly [number, number])[]): [number, number][] {
  const parts: [number, number][] = [];
  let start = from;
  for (const [a, b] of [...holes].sort((p, q) => p[0] - q[0])) {
    if (a > start) parts.push([start, Math.min(a, to)]);
    start = Math.max(start, b);
  }
  if (start < to) parts.push([start, to]);
  return parts.filter(([a, b]) => b - a > 1e-6);
}

function wallLine(wall: PlanWall) {
  const dx = wall.to[0] - wall.from[0], dy = wall.to[1] - wall.from[1];
  const length = Math.hypot(dx, dy) || 1e-9;
  return { dir: [dx / length, dy / length] as Point2, length };
}

function piercedBoxes(wall: PlanWall): Obb[] {
  const { dir, length } = wallLine(wall);
  const at = (t: number): Point2 => [wall.from[0] + dir[0] * t, wall.from[1] + dir[1] * t];
  const holes = wall.openings.filter(isPassage).map((o) => {
    const t = (o.at[0] - wall.from[0]) * dir[0] + (o.at[1] - wall.from[1]) * dir[1];
    return [t - o.width / 2, t + o.width / 2] as const;
  });
  return remaining(0, length, holes).map(([a, b]) => obbAlong(at(a), at(b), wall.thickness));
}

/** Zones à laisser libres de part et d'autre des portes d'un mur. `isCloset` dit si un point est au fond d'un placard : là, on range. */
function passagesOf(wall: PlanWall, isCloset: (at: Point2) => boolean): Passage[] {
  return wall.openings.filter(isPassage).flatMap((o) => {
    const rot = (Math.atan2(o.dir[1], o.dir[0]) * 180) / Math.PI;
    const beside = (side: number, away: number): Point2 => [o.at[0] - o.dir[1] * away * side, o.at[1] + o.dir[0] * away * side];
    return [1, -1].filter((side) => !isCloset(beside(side, o.thickness / 2 + CLOSET_PROBE))).map((side) => ({
      name: o.name,
      type: o.type,
      box: obb(...beside(side, (o.thickness + DOOR_CLEARANCE) / 2), o.width / 2, DOOR_CLEARANCE / 2, rot),
    }));
  });
}

/** Faces de murs le long d'un contour. `side` = 1 pour l'intérieur du contour, -1 pour l'extérieur. */
function facesAlong(polygon: readonly Point2[], walls: readonly PlanWall[], room: string | null, side: 1 | -1): WallFace[] {
  const turn = (signedArea(polygon) > 0 ? 1 : -1) * side;
  return polygon.flatMap((a, i) => {
    const b = polygon[(i + 1) % polygon.length];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (length < 1e-6) return [];
    const dir: Point2 = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
    const normal: Point2 = [-dir[1] * turn, dir[0] * turn];
    const along = (p: Point2) => (p[0] - a[0]) * dir[0] + (p[1] - a[1]) * dir[1];
    const away = (p: Point2) => (p[0] - a[0]) * normal[0] + (p[1] - a[1]) * normal[1];
    const backing = walls.filter((w) =>
      Math.abs(away(w.from) + w.thickness / 2) < FACE_TOLERANCE && Math.abs(away(w.to) + w.thickness / 2) < FACE_TOLERANCE);
    const covered = mergeSpans(backing.map((w) => {
      const p = along(w.from), q = along(w.to);
      return [Math.max(0, Math.min(p, q)), Math.min(length, Math.max(p, q))];
    }));
    const openings = backing.flatMap((w) => w.openings).map((o): FaceOpening => ({
      name: o.name, type: o.type, from: along(o.at) - o.width / 2, to: along(o.at) + o.width / 2,
      bottom: o.sill, top: o.sill + o.height, passage: isPassage(o),
    }));
    return covered.map(([from, to]): WallFace => ({
      room, dir, normal, length: to - from,
      a: [a[0] + dir[0] * from, a[1] + dir[1] * from],
      openings: openings.filter((o) => o.to > from && o.from < to).map((o) => ({ ...o, from: o.from - from, to: o.to - from })),
    }));
  });
}

function mergeSpans(spans: number[][]): [number, number][] {
  const merged: [number, number][] = [];
  for (const [from, to] of spans.filter(([p, q]) => q - p > FACE_TOLERANCE).sort((p, q) => p[0] - q[0])) {
    const last = merged[merged.length - 1];
    if (last && from <= last[1] + FACE_TOLERANCE) last[1] = Math.max(last[1], to);
    else merged.push([from, to]);
  }
  return merged;
}

/** Géométrie utile d'un niveau, à calculer une fois. null si le plan ou le niveau manque. */
export function levelSpace(plan: PlanData | null | undefined, index: number): LevelSpace | null {
  const level = planLevel(plan, index);
  if (!plan || !level) return null;
  const polygons = (kind: Solid['kind'], list: readonly { name: string; outer: readonly Point2[] }[]) =>
    list.flatMap((s) => coverPolygon(s.outer).map((box): Solid => ({ name: s.name, kind, box })));
  const isCloset = (at: Point2) => pointInPolygon(at, level.footprint) && !level.rooms.some((r) => pointInPolygon(at, r.polygon));
  return {
    index,
    height: level.height,
    ground: Math.abs(level.z) < GROUND_Z,
    floors: [level.footprint],
    bounds: boundsOf([level.footprint]),
    garden: gardenOf(plan),
    yard: plan.yard,
    solids: [
      ...level.walls.map((w): Solid => ({ name: w.name, kind: 'wall', box: obbAlong(w.from, w.to, w.thickness) })),
      ...polygons('stairs', level.stairs),
      ...polygons('stairwell', level.stairwells.map((outer, i) => ({ name: `tremie_${i}`, outer }))),
      ...level.railings.map((r): Solid => ({ name: r.name, kind: 'railing', box: obbAlong(r.from, r.to, RAILING_THICKNESS) })),
    ],
    pierced: level.walls.flatMap(piercedBoxes),
    passages: level.walls.flatMap((w) => passagesOf(w, isCloset)),
    faces: [
      ...level.rooms.flatMap((r) => facesAlong(r.polygon, level.walls, r.id, 1)),
      ...facesAlong(level.footprint, level.walls.filter((w) => w.exterior), null, -1),
    ],
    rooms: level.rooms,
  };
}

/** Le même étage, ces portes fermées : le regard s'y arrête comme sur un mur. */
export function withShutDoors(space: LevelSpace, shut: ReadonlySet<string>): LevelSpace {
  if (!shut.size) return space;
  const faces = space.faces.map((face) => ({ ...face, openings: face.openings.map((o) => (shut.has(o.name) ? { ...o, passage: false } : o)) }));
  return { ...space, faces };
}

/** Le point est-il au-dessus du plancher du niveau ? (la trémie est un plein, pas un trou du plancher) */
export function onFloor(space: LevelSpace, x: number, y: number): boolean {
  return space.floors.some((f) => pointInPolygon([x, y], f));
}

/** Hauteur du sol sous un objet, par rapport au sol du niveau : 0 dans la maison, celle de la terrasse ou de la pelouse dehors (m). */
export function groundAt(space: LevelSpace | null, x: number, y: number): number {
  return space?.ground && !onFloor(space, x, y) ? yardHeight(space.yard, x, y) : 0;
}

/** Rotation (degrés) d'un meuble adossé à cette face : il regarde la pièce. */
export function faceRotation(face: WallFace): number {
  return normalizeDeg((Math.atan2(face.normal[0], -face.normal[1]) * 180) / Math.PI);
}
