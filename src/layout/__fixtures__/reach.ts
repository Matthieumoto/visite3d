/** Où peut aller un visiteur à pied sur un niveau (et dans le jardin), portes ouvertes et meubles en place : remplissage d'une grille. */
import type { Point2 } from '../../types';
import type { Body } from '../bodies';
import { insideBounds, toBox, type Obb } from '../geometry';
import { onFloor, type LevelSpace } from '../level';

/** Pas de la grille (m). */
const STEP = 0.05;
/** On enjambe ce qui est plus bas que ça, comme pendant la visite (m). */
const STEP_OVER = 0.15;
/** Plus grand que le nombre de cases d'un côté : une case tient dans un seul nombre. */
const ROW = 100_000;
const SIDES: readonly Point2[] = [[1, 0], [-1, 0], [0, 1], [0, -1]];

/** Distance d'un point à une boîte, nulle dedans. */
function distanceTo(box: Obb, x: number, y: number): number {
  const [u, v] = toBox(box, x, y);
  return Math.hypot(Math.max(0, Math.abs(u) - box.hw), Math.max(0, Math.abs(v) - box.hd));
}

/** Tous les points atteints depuis `start` par un disque de rayon `radius`. */
export function reachable(space: LevelSpace, bodies: readonly Body[], start: Point2, radius: number): Point2[] {
  const solid: Obb[] = [
    ...space.pierced,
    ...space.solids.filter((s) => s.kind !== 'wall').map((s) => s.box),
    ...bodies.filter((b) => b.mount === 'floor' && b.size[1] > STEP_OVER).flatMap((b) => b.feet),
  ];
  const at = (i: number, j: number): Point2 => [start[0] + i * STEP, start[1] + j * STEP];
  const isOut = (box: Obb, x: number, y: number) => Math.abs(x - box.x) > box.r + radius || Math.abs(y - box.y) > box.r + radius;
  const isGround = (x: number, y: number) => onFloor(space, x, y) || (space.ground && insideBounds(space.garden, x, y));
  const isFree = ([x, y]: Point2) => isGround(x, y) && solid.every((box) => isOut(box, x, y) || distanceTo(box, x, y) >= radius);
  const seen = new Set<number>([0]);
  const reached: Point2[] = [];
  const queue: [number, number][] = [[0, 0]];
  for (let next = queue.pop(); next; next = queue.pop()) {
    const [i, j] = next;
    const point = at(i, j);
    if (!isFree(point)) continue;
    reached.push(point);
    for (const [di, dj] of SIDES) {
      const key = (i + di) * ROW + j + dj;
      if (seen.has(key)) continue;
      seen.add(key);
      queue.push([i + di, j + dj]);
    }
  }
  return reached;
}
