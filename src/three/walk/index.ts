/**
 * Marche à la première personne : collisions, sol, portes et déplacement. Aucun DOM, aucun rendu.
 *
 *   const world = collisionWorldFromScene(house);
 *   const doors = doorsFromScene(house);
 *   const walk = new WalkController({ world, doors, obstacles: () => meubles });
 *   walk.teleport(spawn.x, spawn.y, spawn.z);
 *
 * Puis, à chaque image : walk.update(), doors.update(dt, walk.player), et la caméra en (feet.x, eyeY, feet.z).
 */
export {
  CollisionWorld, collisionWorldFromScene, isStaticCollider, isSwingingDoor, type AddOptions, type WorldBounds,
} from './CollisionWorld';
export { EYE_HEIGHT, PLAYER_RADIUS, RUN_SPEED, STEP_DOWN, STEP_UP, WALK_SPEED } from './constants';
export { DiscSolver, type DiscPosition, type FloorProbe, type MoveOptions } from './discSolver';
export { doorsFromScene, DoorSystem, type DoorInfo, type DoorListener, type DoorOptions } from './doors';
export { groundAt, nearestFloor } from './ground';
export type { DoorPlayer, DoorState, Obstacle, WalkInput } from './types';
export { WalkController, type WalkOptions } from './WalkController';
