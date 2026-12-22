import { Vector3, type Mesh, type Object3D } from 'three';
import { resolveKind } from '../conventions';

/** Milieu de l'escalier dans la scène ; à l'infini si la maison n'en a pas. */
export function stairsCenter(root: Object3D): Vector3 {
  const sum = new Vector3();
  let count = 0;
  root.traverse((o) => {
    if (!(o as Mesh).isMesh || resolveKind(o) !== 'stairs') return;
    const { geometry } = o as Mesh;
    geometry.computeBoundingSphere();
    sum.add(geometry.boundingSphere!.center.clone().applyMatrix4(o.matrixWorld));
    count++;
  });
  return count ? sum.divideScalar(count) : new Vector3(Infinity, 0, Infinity);
}
