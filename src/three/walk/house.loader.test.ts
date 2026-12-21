/**
 * Les autres tests lisent le .glb avec gltf-transform, le site avec GLTFLoader, qui renomme des morceaux de mesh.
 * Ce test garantit que les deux donnent la même maison à la marche.
 */
import type { Object3D } from 'three';
import { expect, test } from 'vitest';
import { loadHouse, loadHouseLikeTheSite } from './__fixtures__/house';
import { collisionWorldFromScene } from './CollisionWorld';
import { doorsFromScene } from './doors';

const doorsOf = (root: Object3D) => doorsFromScene(root).list().sort((a, b) => a.id.localeCompare(b.id));

test('GLTFLoader donne les mêmes triangles, les mêmes sols et les mêmes portes que la lecture des tests', async () => {
  const [site, mine] = [await loadHouseLikeTheSite(), await loadHouse()];
  const [a, b] = [collisionWorldFromScene(site), collisionWorldFromScene(mine)];

  expect(a.triangleCount).toBeGreaterThan(1000);
  expect(a.triangleCount).toBe(b.triangleCount);
  expect(a.isFloor.filter(Boolean)).toHaveLength(b.isFloor.filter(Boolean).length);
  expect(a.bounds).toEqual(b.bounds);
  expect(doorsOf(site)).toEqual(doorsOf(mine));
});
