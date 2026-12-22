/** Où écrire le nom d'une pièce sur le plan : au plus près de son milieu, sans passer sur un mur, la course d'une porte ou l'escalier. */
import { boundsOf, corners, coverPolygon, obb, obbAlong, penetration, pointInPolygon, type Obb } from '../../layout/geometry';
import { roomCenter } from '../../layout/rooms';
import type { PlanLevel, PlanOpening, PlanRoom, Point2 } from '../../types';

/** Pas de recherche, et jour laissé autour du nom (m). */
const STEP = 0.1;
const MARGIN = 0.06;
/** Un nom peut effleurer un trait d'autant (m). */
const TOUCH = 0.01;

/** Place prise par un battant quand il tourne, du côté où il s'ouvre. */
function swept({ type, at: [x, y], dir: [dx, dy], width, leaves, open = 75 }: PlanOpening): Obb[] {
  if (type !== 'door') return [];
  const reach = leaves === 2 ? width / 2 : width, side = Math.sign(open);
  const turn = (Math.atan2(dy, dx) * 180) / Math.PI;
  return [obb(x - (dy * side * reach) / 2, y + (dx * side * reach) / 2, width / 2, reach / 2, turn)];
}

/** Ce sur quoi on n'écrit pas : murs (un bout de cloison peut avancer dans une pièce), portes et marches. */
export const obstaclesOf = ({ walls, stairs }: PlanLevel): Obb[] =>
  [...walls.flatMap((w) => [obbAlong(w.from, w.to, w.thickness), ...w.openings.flatMap(swept)]), ...stairs.flatMap((s) => coverPolygon(s.outer))];

/** Milieu d'un nom de `width` × `height` mètres ; null s'il ne tient nulle part dans la pièce. */
export function labelSpot(room: PlanRoom, level: PlanLevel, [width, height]: readonly [number, number]): Point2 | null {
  const middle = roomCenter(room);
  const obstacles = obstaclesOf(level);
  const fits = ([x, y]: Point2) => {
    const label = obb(x, y, width / 2 + MARGIN, height / 2 + MARGIN);
    return corners(label).every((c) => pointInPolygon(c, room.polygon)) && !obstacles.some((o) => (penetration(label, o)?.depth ?? 0) > TOUCH);
  };
  const { minX, minY, maxX, maxY } = boundsOf([room.polygon]);
  const steps = (from: number, to: number, centre: number) =>
    Array.from({ length: Math.floor((to - centre) / STEP) + Math.floor((centre - from) / STEP) + 1 }, (_, i) => centre + (i - Math.floor((centre - from) / STEP)) * STEP);
  const spots = steps(minX, maxX, middle[0]).flatMap((x) => steps(minY, maxY, middle[1]).map((y): Point2 => [x, y])).filter(fits);
  const away = ([x, y]: Point2) => Math.hypot(x - middle[0], y - middle[1]);
  return spots.length ? spots.reduce((best, spot) => (away(spot) < away(best) ? spot : best)) : null;
}
