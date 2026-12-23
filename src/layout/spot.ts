/**
 * Place d'un nouveau meuble : celle que l'on demande si elle convient, sinon la meilleure que l'on trouve. Et quand il n'y en
 * a pas, le meuble déjà là qu'il pourrait remplacer.
 */
import type { FurnitureDef, Point2 } from '../types';
import { bodyAt, shapeOf, swapPose, type Body, type Pose, type Shape } from './bodies';
import { roomsFor, sameUse } from './catalog';
import { insideBounds, normalizeDeg } from './geometry';
import { onFloor } from './level';
import { yardNooks, type Nook } from './outside';
import { isFree, isLarge, isOutdoor, mustStayOut, settle, shutsDoor, type Scene } from './placement';
import { roomCenter } from './rooms';
import { hangHeight, nearestWallPose } from './snap';
import { bodiesIn, DEFAULT_CEILING, defaultZ, suggestPose, targetRoom } from './suggest';
import { carried, holders, restHeight } from './support';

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
  /** Le visiteur montre `at` lui-même (meuble lâché à la souris) : ni devant une porte ni sur l'allée, rien ne lui est refusé pour ça. */
  aimed?: boolean;
  /** Avec `at` : place exacte, prise telle quelle si elle est libre. */
  rot?: number;
  z?: number;
  /** Direction du regard en degrés, 0 = vers le fond (+Y) : un fauteuil se tourne vers le visiteur. */
  yaw?: number;
}

function heightAt({ space, others }: Scene, shape: Shape, [x, y]: Point2, z: number | undefined): number {
  const ceiling = space?.height ?? DEFAULT_CEILING;
  if (shape.mount === 'wall') return hangHeight(shape, ceiling, z);
  if (shape.mount === 'surface') return Math.max(0, Math.min(restHeight(z === undefined ? holders(others, shape) : others, x, y, z), ceiling - shape.size[1]));
  return defaultZ(space, shape);
}

/** Un objet accroché ou posé n'est arrêté par rien : on vérifie au moins qu'il est dans la maison ou son jardin. */
const withinReach = ({ space }: Scene, [x, y]: Point2): boolean => !space || insideBounds(space.garden, x, y);

function exactPose(scene: Scene, shape: Shape, at: Point2, rot: number, z: number | undefined): Pose | null {
  if (!withinReach(scene, at)) return null;
  const body = bodyAt(shape, { x: at[0], y: at[1], rot: normalizeDeg(rot), z: heightAt(scene, shape, at, z) });
  return (isFree(scene, body) ? body : settle(scene, body, NUDGE))?.pose ?? null;
}

/** Points à essayer dans la maison quand le visiteur n'en vise aucun : le milieu des pièces, la plus adaptée d'abord. */
function centres(def: FurnitureDef, { space }: Scene): Point2[] {
  if (space?.rooms.length) return roomsFor(def, space.rooms).map(roomCenter);
  const b = space?.bounds;
  return [b ? [(b.minX + b.maxX) / 2, (b.minY + b.maxY) / 2] : [0, 0]];
}

/**
 * Endroits à essayer, du meilleur au dernier recours. Un meuble d'extérieur va dehors, sauf si l'on se tient dans une pièce où
 * il peut être ; un vélo rentre au garage, et sort s'il n'y tient plus.
 */
function nooksFor(scene: Scene, def: FurnitureDef, shape: Shape, { at, aimed }: Wish): Nook[] {
  const { space } = scene;
  const here = (at ? [at] : centres(def, scene)).map((point) => ({ at: point }));
  if (aimed || !space?.ground || !isOutdoor(shape)) return here;
  const yard = yardNooks(scene, def, shape, at);
  const outside = !!at && !onFloor(space, at[0], at[1]);
  const goesOut = shape.category === 'outdoor' && (!at || isLarge(shape) || mustStayOut(space, shape));
  return outside || goesOut ? yard : [...here, ...yard];
}

function findPose(scene: Scene, def: FurnitureDef, shape: Shape, wish: Wish): Pose | null {
  const { at, rot, z, yaw = rot ?? 0, aimed } = wish;
  if (at && rot !== undefined) return exactPose(scene, shape, at, rot, z) ?? suggestPose(scene, shape, at, yaw, { aimed: true });
  const wanted: Shape = z !== undefined && shape.mount === 'wall' ? { ...shape, mountHeight: z } : shape;
  for (const { at: point, ...limits } of nooksFor(scene, def, wanted, wish)) {
    const pose = suggestPose(scene, wanted, point, yaw, { aimed, ...limits });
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

/**
 * Le nouveau tiendrait-il là où est l'ancien, une fois celui-ci retiré avec ce qu'il porte ? Mêmes essais que pour un vrai
 * remplacement (refit.ts) : dos au même mur, à peine décalé, sinon ailleurs dans la pièce. Au jardin, là ou rien.
 */
function takesOver({ space, others }: Scene, shape: Shape, old: Body, within?: Nook['within']): boolean {
  const gone = new Set([old, ...carried(others, old)].map((b) => b.uid));
  const scene: Scene = { space, others: others.filter((o) => !gone.has(o.uid)) };
  const wanted = bodyAt(shape, swapPose(old, shape.size)), { x, y, z, rot } = wanted.pose;
  if (shape.mount === 'wall') {
    const hung = nearestWallPose(space, wanted, [x, y], z, scene.others);
    return hung !== null && isFree(scene, bodyAt(shape, hung));   // un long rideau traverserait l'étagère sous un store
  }
  const there = settle(scene, wanted, NUDGE);
  if (there) return (!within || within(there)) && !shutsDoor(space, there, scene.others);
  return !within && suggestPose(scene, shape, [x, y], rot) !== null;
}

/**
 * Pas de place libre : l'objet en place que ce meuble remplacerait bien, dans la pièce visée. Il sert à la même chose et,
 * lui parti, le nouveau tiendrait. `defOf` : le modèle d'un objet déjà là. null s'il n'y en a pas.
 */
export function rivalFor(scene: Scene, def: FurnitureDef, wish: Wish, defOf: (uid: string) => FurnitureDef | undefined): string | null {
  const shape = shapeOf('', wish.level, def);
  for (const { at, within } of nooksFor(scene, def, shape, wish)) {
    const away = ({ box }: Body) => Math.hypot(box.x - at[0], box.y - at[1]);
    const rival = [...bodiesIn(scene, targetRoom(scene.space, shape, at))].sort((a, b) => away(a) - away(b)).find((o) => {
      const model = defOf(o.uid);
      return o.mount === shape.mount && !!model && sameUse(def, model) && takesOver(scene, shape, o, within);
    });
    if (rival) return rival.uid;
  }
  return null;
}
