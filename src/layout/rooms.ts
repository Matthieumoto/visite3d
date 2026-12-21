/** Pièces du plan : dans laquelle tombe un point, laquelle est la plus proche, où est son milieu. */
import type { PlanData, PlanLevel, PlanRoom, Point2 } from '../types';
import { boundsOf, closestOnSegment, pointInPolygon } from './geometry';

/** Pas de la grille qui cherche le milieu d'une pièce (m). */
const CENTER_STEP = 0.1;

export function planLevel(plan: PlanData | null | undefined, index: number): PlanLevel | null {
  return plan?.levels.find((l) => l.index === index) ?? null;
}

/** Pièces d'un niveau (liste vide si le niveau ou le plan n'existe pas). */
export function roomsOf(plan: PlanData | null | undefined, level: number): PlanRoom[] {
  return planLevel(plan, level)?.rooms ?? [];
}

/** Pièce qui contient un point du plan, ou null (dans un mur, dehors). */
export function roomAt(plan: PlanData | null | undefined, level: number, point: Point2): PlanRoom | null {
  return roomsOf(plan, level).find((r) => pointInPolygon(point, r.polygon)) ?? null;
}

/** Distance d'un point au contour d'une pièce. */
export function distanceToEdge(point: Point2, polygon: readonly Point2[]): number {
  let best = Infinity;
  for (let i = 0; i < polygon.length; i++) best = Math.min(best, closestOnSegment(point, polygon[i], polygon[(i + 1) % polygon.length]).distance);
  return best;
}

/** Pièce qui contient le point, sinon la plus proche à moins de `maxDistance`. */
export function nearestRoom(plan: PlanData | null | undefined, level: number, point: Point2, maxDistance = Infinity): PlanRoom | null {
  const inside = roomAt(plan, level, point);
  if (inside) return inside;
  let best: PlanRoom | null = null, distance = maxDistance;
  for (const room of roomsOf(plan, level)) {
    const d = distanceToEdge(point, room.polygon);
    if (d <= distance) { best = room; distance = d; }
  }
  return best;
}

/** Milieu utile d'une pièce : le point le plus loin des murs, et le plus central s'il y en a plusieurs. */
export function roomCenter(room: PlanRoom): Point2 {
  const b = boundsOf([room.polygon]);
  const middle: Point2 = [(b.minX + b.maxX) / 2, (b.minY + b.maxY) / 2];
  let best: Point2 = middle, score = -Infinity;
  const nx = Math.ceil((b.maxX - b.minX) / 2 / CENTER_STEP), ny = Math.ceil((b.maxY - b.minY) / 2 / CENTER_STEP);
  for (let i = -nx; i <= nx; i++) {
    for (let j = -ny; j <= ny; j++) {
      const p: Point2 = [middle[0] + i * CENTER_STEP, middle[1] + j * CENTER_STEP];
      if (!pointInPolygon(p, room.polygon)) continue;
      // À distance égale des murs, le point le plus central gagne.
      const value = distanceToEdge(p, room.polygon) - 0.01 * Math.hypot(p[0] - middle[0], p[1] - middle[1]);
      if (value > score) { score = value; best = p; }
    }
  }
  return best;
}
