/** Ce que les murs laissent voir : deux points sont-ils dans la même pièce ? Un point est-il dans l'épaisseur d'un mur ? */
import { Ray, Vector3 } from 'three';
import type { CollisionWorld } from './CollisionWorld';

/** Hauteur du regard au-dessus des pieds : plus haut qu'un garde-corps, plus bas qu'un linteau. */
const SIGHT_HEIGHT = 1.2;
/** Un mur n'est jamais plus épais que deux fois cette distance. */
const WALL_REACH = 2;

// Tampons réutilisés d'un appel à l'autre.
const ray = new Ray();
const [target, hit, a, b, c] = Array.from({ length: 5 }, () => new Vector3());
const near: number[] = [];

/** Distance de la première face vue de face (`front`), et de la première vue de dos (`back`), Infinity si aucune. */
interface FirstFaces {
  front: number;
  back: number;
}

/** Suit un trait horizontal de (x0, z0) à (x1, z1), pour des pieds à `feetY`. */
function lookAlong(world: CollisionWorld, x0: number, z0: number, x1: number, z1: number, feetY: number): FirstFaces {
  const y = feetY + SIGHT_HEIGHT;
  const first: FirstFaces = { front: Number.POSITIVE_INFINITY, back: Number.POSITIVE_INFINITY };
  ray.origin.set(x0, y, z0);
  ray.lookAt(target.set(x1, y, z1));
  const count = world.collect(Math.min(x0, x1), Math.max(x0, x1), Math.min(z0, z1), Math.max(z0, z1), y, y, near);
  for (let k = 0; k < count; k++) {
    const i = near[k] * 9;
    a.fromArray(world.vertices, i);
    b.fromArray(world.vertices, i + 3);
    c.fromArray(world.vertices, i + 6);
    if (ray.intersectTriangle(a, b, c, true, hit)) first.front = Math.min(first.front, ray.origin.distanceTo(hit));
    else if (ray.intersectTriangle(a, c, b, true, hit)) first.back = Math.min(first.back, ray.origin.distanceTo(hit));
  }
  return first;
}

/**
 * Vrai si aucun mur ne sépare (x0, z0) de (x1, z1), pour des pieds à `feetY`. Seule compte l'entrée dans un mur :
 * depuis l'intérieur d'un mur, on voit dehors des deux côtés.
 */
export const isInSight = (world: CollisionWorld, x0: number, z0: number, x1: number, z1: number, feetY: number): boolean =>
  lookAlong(world, x0, z0, x1, z1, feetY).front >= Math.hypot(x1 - x0, z1 - z0);

/** Vrai si (x, z) est dans l'épaisseur d'un mur : d'un côté et du côté opposé, la première face rencontrée est vue de dos. */
export function isInsideWall(world: CollisionWorld, x: number, z: number, feetY: number): boolean {
  const isBackFirst = (dx: number, dz: number): boolean => {
    const { front, back } = lookAlong(world, x, z, x + dx, z + dz, feetY);
    return back < front;
  };
  return (isBackFirst(WALL_REACH, 0) && isBackFirst(-WALL_REACH, 0)) || (isBackFirst(0, WALL_REACH) && isBackFirst(0, -WALL_REACH));
}
