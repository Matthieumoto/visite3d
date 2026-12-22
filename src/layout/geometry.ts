/**
 * Géométrie du plan : boîtes orientées, polygones, segments. Aucune dépendance à Three.js ni au DOM.
 * Repère du plan : X droite, Y vers le fond, mètres, rotations en degrés dans le sens trigonométrique.
 */
import type { Point2 } from '../types';

const RAD = Math.PI / 180;
/** En dessous, deux abscisses d'un polygone sont la même (1 mm). */
const SAME = 1e-3;

/** Rectangle tourné. Axes : u = (c, s) dans la largeur, v = (-s, c) dans la profondeur (vers l'arrière du meuble). */
export interface Obb {
  readonly x: number;
  readonly y: number;
  /** Demi-largeur et demi-profondeur. */
  readonly hw: number;
  readonly hd: number;
  readonly c: number;
  readonly s: number;
  /** Rayon du cercle qui contient la boîte (tri rapide). */
  readonly r: number;
}

/** Plus petite poussée qui sépare deux boîtes : direction unitaire et longueur (m). */
export interface Push {
  readonly nx: number;
  readonly ny: number;
  readonly depth: number;
}

export interface Bounds {
  readonly minX: number;
  readonly minY: number;
  readonly maxX: number;
  readonly maxY: number;
}

// ------------------------------------------------------------------ boîtes orientées

export function obb(x: number, y: number, hw: number, hd: number, rot = 0): Obb {
  return { x, y, hw, hd, c: Math.cos(rot * RAD), s: Math.sin(rot * RAD), r: Math.hypot(hw, hd) };
}

/** Boîte dont l'axe va de `from` à `to`, avec une épaisseur (mur, garde-corps). */
export function obbAlong(from: Point2, to: Point2, thickness: number): Obb {
  const dx = to[0] - from[0], dy = to[1] - from[1];
  const length = Math.hypot(dx, dy) || 1e-9;
  const hw = length / 2, hd = thickness / 2;
  return { x: (from[0] + to[0]) / 2, y: (from[1] + to[1]) / 2, hw, hd, c: dx / length, s: dy / length, r: Math.hypot(hw, hd) };
}

export function moved(box: Obb, dx: number, dy: number): Obb {
  return { ...box, x: box.x + dx, y: box.y + dy };
}

/** Demi-longueur de la boîte vue depuis la direction unitaire (nx, ny). */
export function extentAlong(box: Obb, nx: number, ny: number): number {
  return box.hw * Math.abs(nx * box.c + ny * box.s) + box.hd * Math.abs(ny * box.c - nx * box.s);
}

/**
 * Recouvrement de deux boîtes (théorème des axes séparateurs). null si elles ne se touchent pas.
 * La poussée va de `b` vers `a` : déplacer `a` de `depth` dans cette direction les sépare.
 */
export function penetration(a: Obb, b: Obb): Push | null {
  const dx = a.x - b.x, dy = a.y - b.y;
  const reach = a.r + b.r;
  if (dx * dx + dy * dy >= reach * reach) return null;
  let depth = Infinity, px = 0, py = 0;
  for (let i = 0; i < 4; i++) {
    const o = i < 2 ? a : b;
    const nx = i % 2 ? -o.s : o.c, ny = i % 2 ? o.c : o.s;
    const gap = dx * nx + dy * ny;
    const overlap = extentAlong(a, nx, ny) + extentAlong(b, nx, ny) - Math.abs(gap);
    if (overlap <= 1e-9) return null;
    if (overlap < depth - 1e-9) {
      depth = overlap;
      px = gap < 0 ? -nx : nx;
      py = gap < 0 ? -ny : ny;
    }
  }
  return { nx: px, ny: py, depth };
}

export function corners(box: Obb): Point2[] {
  return ([[-1, -1], [1, -1], [1, 1], [-1, 1]] as const).map(([i, j]) => [
    box.x + i * box.hw * box.c - j * box.hd * box.s,
    box.y + i * box.hw * box.s + j * box.hd * box.c,
  ]);
}

/** Coordonnées d'un point dans le repère de la boîte (largeur, profondeur). */
export function toBox(box: Obb, x: number, y: number): Point2 {
  const dx = x - box.x, dy = y - box.y;
  return [dx * box.c + dy * box.s, dy * box.c - dx * box.s];
}

export function containsPoint(box: Obb, x: number, y: number, margin = 0): boolean {
  const [u, v] = toBox(box, x, y);
  return Math.abs(u) <= box.hw + margin && Math.abs(v) <= box.hd + margin;
}

/** Le segment passe-t-il dans la boîte ? (découpage par bandes, dans le repère de la boîte) */
export function segmentHitsObb(from: Point2, to: Point2, box: Obb): boolean {
  const a = toBox(box, from[0], from[1]), b = toBox(box, to[0], to[1]);
  let enter = 0, leave = 1;
  for (const [axis, half] of [[0, box.hw], [1, box.hd]] as const) {
    const delta = b[axis] - a[axis];
    if (Math.abs(delta) < 1e-9) {
      if (Math.abs(a[axis]) > half) return false;
      continue;
    }
    const t1 = (-half - a[axis]) / delta, t2 = (half - a[axis]) / delta;
    enter = Math.max(enter, Math.min(t1, t2));
    leave = Math.min(leave, Math.max(t1, t2));
    if (enter > leave) return false;
  }
  return true;
}

// ------------------------------------------------------------------ polygones

export function signedArea(poly: readonly Point2[]): number {
  let area = 0;
  for (let i = 0; i < poly.length; i++) {
    const [x, y] = poly[i], [nx, ny] = poly[(i + 1) % poly.length];
    area += (x * ny - nx * y) / 2;
  }
  return area;
}

export function pointInPolygon([x, y]: Point2, poly: readonly Point2[]): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

export const insideBounds = ({ minX, minY, maxX, maxY }: Bounds, x: number, y: number): boolean => x > minX && x < maxX && y > minY && y < maxY;

export function boundsOf(polygons: readonly (readonly Point2[])[]): Bounds {
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const polygon of polygons) for (const [x, y] of polygon) {
    minX = Math.min(minX, x);
    minY = Math.min(minY, y);
    maxX = Math.max(maxX, x);
    maxY = Math.max(maxY, y);
  }
  return { minX, minY, maxX, maxY };
}

/** Point le plus proche sur un segment, et abscisse le long du segment (m). */
export function closestOnSegment([px, py]: Point2, [ax, ay]: Point2, [bx, by]: Point2): { point: Point2; along: number; distance: number } {
  const dx = bx - ax, dy = by - ay;
  const length = Math.hypot(dx, dy);
  const t = length < 1e-9 ? 0 : Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (length * length)));
  const point: Point2 = [ax + dx * t, ay + dy * t];
  return { point, along: t * length, distance: Math.hypot(px - point[0], py - point[1]) };
}

/** Angle (degrés) du plus long côté d'un polygone. */
export function mainAngle(poly: readonly Point2[]): number {
  let best = 0, angle = 0;
  for (let i = 0; i < poly.length; i++) {
    const [ax, ay] = poly[i], [bx, by] = poly[(i + 1) % poly.length];
    const length = Math.hypot(bx - ax, by - ay);
    if (length > best + SAME) { best = length; angle = Math.atan2(by - ay, bx - ax) / RAD; }
  }
  return angle;
}

const distinct = (values: number[]) => values.sort((p, q) => p - q).filter((v, i, all) => i === 0 || v - all[i - 1] > SAME);

/**
 * Recouvre un polygone par des rectangles : exact quand ses côtés sont à angle droit (escaliers, trémies),
 * approché sinon (une case compte si son centre est dans le polygone).
 */
export function coverPolygon(poly: readonly Point2[]): Obb[] {
  if (poly.length < 3 || Math.abs(signedArea(poly)) < SAME) return [];
  const rot = mainAngle(poly);
  const c = Math.cos(rot * RAD), s = Math.sin(rot * RAD);
  const local = poly.map(([x, y]): Point2 => [x * c + y * s, y * c - x * s]);
  const xs = distinct(local.map((p) => p[0])), ys = distinct(local.map((p) => p[1]));
  const boxes: Obb[] = [];
  for (let j = 0; j + 1 < ys.length; j++) {
    const cy = (ys[j] + ys[j + 1]) / 2;
    let start: number | null = null;
    for (let i = 0; i < xs.length; i++) {
      const inside = i + 1 < xs.length && pointInPolygon([(xs[i] + xs[i + 1]) / 2, cy], local);
      if (inside) { start ??= xs[i]; continue; }
      if (start === null) continue;
      const cx = (start + xs[i]) / 2;
      boxes.push(obb(cx * c - cy * s, cx * s + cy * c, (xs[i] - start) / 2, (ys[j + 1] - ys[j]) / 2, rot));
      start = null;
    }
  }
  return boxes;
}

// ------------------------------------------------------------------ angles

/** Angle ramené dans ]-180, 180], arrondi au dixième de degré. */
export function normalizeDeg(deg: number): number {
  const rounded = Math.round(deg * 10) / 10;
  const turned = ((rounded % 360) + 360) % 360;
  return Math.round((turned > 180 ? turned - 360 : turned) * 10) / 10;
}

/** Écart entre deux directions, entre 0 et 180. */
export function angleBetween(a: number, b: number): number {
  return Math.abs(normalizeDeg(a - b));
}
