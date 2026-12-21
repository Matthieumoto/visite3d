/** Où se tenir pour bien voir une pièce : dos à un mur, le regard dans la plus grande longueur. */
import { closestOnSegment } from '../layout/geometry';
import { roomCenter } from '../layout/rooms';
import type { Point2 } from '../types';

export interface Viewpoint {
  at: Point2;
  /** Lacet de la caméra (rad) : 0 = vers le fond (+Y), sens trigonométrique. */
  yaw: number;
}

/** Distance gardée derrière soi (m). */
const BACK = 0.55;
const DIRECTIONS = 24;

/** Distance du point au contour, dans une direction. */
function reach(polygon: readonly Point2[], [x, y]: Point2, [dx, dy]: Point2): number {
  let best = Infinity;
  polygon.forEach(([x0, y0], i) => {
    const [x1, y1] = polygon[(i + 1) % polygon.length]!;
    const [ex, ey] = [x1 - x0, y1 - y0];
    const cross = dx * ey - dy * ex;
    if (Math.abs(cross) < 1e-9) return;
    const along = ((x0 - x) * ey - (y0 - y) * ex) / cross;
    const onEdge = ((x0 - x) * dy - (y0 - y) * dx) / cross;
    if (along > 0 && onEdge >= 0 && onEdge <= 1) best = Math.min(best, along);
  });
  return best;
}

/**
 * `doors` : ouvertures de la pièce. À longueur égale, on se place côté porte, comme quelqu'un qui entre.
 */
export function viewpointOf(room: { id: string; name: string; polygon: Point2[] }, doors: readonly Point2[] = []): Viewpoint {
  const center = roomCenter(room);
  let best: Viewpoint = { at: center, yaw: 0 }, score = -Infinity;
  for (let i = 0; i < DIRECTIONS; i++) {
    const yaw = (i * 2 * Math.PI) / DIRECTIONS;
    const look: Point2 = [-Math.sin(yaw), Math.cos(yaw)];
    const back = Math.max(0, reach(room.polygon, center, [-look[0], -look[1]]) - BACK);
    const at: Point2 = [center[0] - look[0] * back, center[1] - look[1] * back];
    const length = back + reach(room.polygon, center, look);
    const toDoor = Math.min(3, ...doors.map((d) => Math.hypot(d[0] - at[0], d[1] - at[1])));
    const value = length - toDoor * 0.5;
    if (value > score) [best, score] = [{ at, yaw }, value];
  }
  return best;
}

/** Portes et passages qui donnent sur une pièce. */
export function doorsOf(polygon: readonly Point2[], openings: readonly { type: string; at: Point2; thickness: number }[]): Point2[] {
  return openings
    .filter((o) => o.type !== 'window' && polygon.some((p, i) => closestOnSegment(o.at, p, polygon[(i + 1) % polygon.length]!).distance < o.thickness / 2 + 0.1))
    .map((o) => o.at);
}
