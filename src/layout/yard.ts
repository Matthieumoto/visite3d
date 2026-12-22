/** Terrain autour de la maison : jusqu'où un meuble de jardin peut aller, et à quelle hauteur il se pose. */
import type { PlanData, PlanYard } from '../types';
import { boundsOf, pointInPolygon, type Bounds } from './geometry';

/** Sans parcelle connue, un meuble de jardin reste à cette distance de la maison (m). */
const REACH = 5;

/** Le même rectangle, plus grand de `margin` de chaque côté. */
export const widened = ({ minX, minY, maxX, maxY }: Bounds, margin = REACH): Bounds =>
  ({ minX: minX - margin, minY: minY - margin, maxX: maxX + margin, maxY: maxY + margin });

/** Où poser un meuble de jardin : la parcelle, sinon une bande autour de la maison. */
export function gardenOf(plan: PlanData): Bounds {
  if (!plan.yard) return widened(boundsOf(plan.levels.map((l) => l.footprint)));
  const [minX, minY, maxX, maxY] = plan.yard.rect;
  return { minX, minY, maxX, maxY };
}

/** Hauteur du terrain en ce point, par rapport au sol du rez-de-chaussée (m). */
export function yardHeight(yard: PlanYard | null | undefined, x: number, y: number): number {
  if (!yard) return 0;
  const area = yard.areas.find((a) => pointInPolygon([x, y], a.polygon));
  if (!area?.slope) return area?.top ?? yard.ground;
  const [y0, z0, y1, z1] = area.slope;
  const t = Math.max(0, Math.min(1, (y - y0) / (y1 - y0)));
  return z0 + (z1 - z0) * t;
}
