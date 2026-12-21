/** Place d'un nouveau meuble : celle que l'on demande si elle convient, sinon la meilleure que l'on trouve. */
import type { FurnitureDef, Point2 } from '../types';
import { bodyAt, shapeOf, type Pose, type Shape } from './bodies';
import { roomsFor } from './catalog';
import { normalizeDeg } from './geometry';
import { GARDEN_REACH, isFree, settle, type Scene } from './placement';
import { roomCenter } from './rooms';
import { hangHeight } from './snap';
import { DEFAULT_CEILING, defaultZ, suggestPose } from './suggest';
import { restHeight } from './support';

/** Une place demandée mais gênée est décalée de ça au plus ; au-delà, on en propose une autre (m). */
const NUDGE = 0.6;

/** Place d'un objet, en coordonnées du plan. */
export interface Spot {
  level: number;
  at: Point2;
  /** Degrés, sens trigonométrique, 0 = face avant vers -Y. */
  rot: number;
  /** Bas de l'objet au-dessus du sol (m), seulement pour un objet au mur ou posé sur un meuble. */
  z?: number;
}

/** Où l'on voudrait un nouveau meuble. Seul l'étage est obligatoire : le reste est proposé. */
export interface Wish {
  level: number;
  /** Point visé. Absent : la pièce la plus adaptée du niveau. */
  at?: Point2;
  /** Avec `at` : place exacte, prise telle quelle si elle est libre. */
  rot?: number;
  z?: number;
  /** Direction du regard en degrés, 0 = vers le fond (+Y) : un fauteuil se tourne vers le visiteur. */
  yaw?: number;
}

function heightAt({ space, others }: Scene, shape: Shape, [x, y]: Point2, z: number | undefined): number {
  const ceiling = space?.height ?? DEFAULT_CEILING;
  if (shape.mount === 'wall') return hangHeight(shape, ceiling, z);
  if (shape.mount === 'surface') return Math.max(0, Math.min(restHeight(others, x, y, z), ceiling - shape.size[1]));
  return defaultZ(space, shape);
}

/** Un objet accroché ou posé n'est arrêté par rien : on vérifie au moins qu'il est dans la maison ou son jardin. */
function withinReach({ space }: Scene, [x, y]: Point2): boolean {
  if (!space) return true;
  const { minX, minY, maxX, maxY } = space.bounds;
  return x > minX - GARDEN_REACH && x < maxX + GARDEN_REACH && y > minY - GARDEN_REACH && y < maxY + GARDEN_REACH;
}

function exactPose(scene: Scene, shape: Shape, at: Point2, rot: number, z: number | undefined): Pose | null {
  if (!withinReach(scene, at)) return null;
  const body = bodyAt(shape, { x: at[0], y: at[1], rot: normalizeDeg(rot), z: heightAt(scene, shape, at, z) });
  return (isFree(scene, body) ? body : settle(scene, body, NUDGE))?.pose ?? null;
}

/** Points à essayer quand le visiteur n'en vise aucun : le milieu des pièces, la plus adaptée d'abord. */
function centres(def: FurnitureDef, { space }: Scene): Point2[] {
  if (space?.rooms.length) return roomsFor(def, space.rooms).map(roomCenter);
  const b = space?.bounds;
  return [b ? [(b.minX + b.maxX) / 2, (b.minY + b.maxY) / 2] : [0, 0]];
}

function findPose(scene: Scene, def: FurnitureDef, shape: Shape, { at, rot, z, yaw = rot ?? 0 }: Wish): Pose | null {
  if (at && rot !== undefined) return exactPose(scene, shape, at, rot, z) ?? suggestPose(scene, shape, at, yaw);
  const wanted: Shape = z !== undefined && shape.mount === 'wall' ? { ...shape, mountHeight: z } : shape;
  for (const point of at ? [at] : centres(def, scene)) {
    const pose = suggestPose(scene, wanted, point, yaw);
    if (pose) return pose;
  }
  return null;
}

/** null si rien ne rentre, ou si une des valeurs n'est pas un nombre. */
export function spotFor(scene: Scene, def: FurnitureDef, wish: Wish): Spot | null {
  const { level, at, rot = 0, z = 0, yaw = 0 } = wish;
  if (![...(at ?? []), rot, z, yaw].every(Number.isFinite)) return null;
  const shape = shapeOf('', level, def);
  const pose = findPose(scene, def, shape, wish);
  if (!pose) return null;
  const spot: Spot = { level, at: [pose.x, pose.y], rot: pose.rot };
  return shape.mount === 'wall' || shape.mount === 'surface' ? { ...spot, z: pose.z } : spot;
}
