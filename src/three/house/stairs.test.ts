import { BoxGeometry, Group, Mesh } from 'three';
import { describe, expect, test } from 'vitest';
import { stairsCenter } from './stairs';

const box = (name: string, x: number, y: number): Mesh => {
  const mesh = new Mesh(new BoxGeometry(1, 0.2, 0.3));
  mesh.name = name;
  mesh.position.set(x, y, 0);
  return mesh;
};

describe('milieu de l’escalier', () => {
  test('au milieu des marches, où que soit la maison', () => {
    const house = new Group().add(box('stairs_0_a', 1, 0), box('stairs_0_b', 3, 2), box('wall_0_a', 90, 0));
    house.position.set(10, 0, 0);
    house.updateMatrixWorld(true);
    const center = stairsCenter(house);
    expect([center.x, center.y]).toEqual([12, 1]);
  });

  test('sans escalier, il est trop loin pour gêner', () => {
    expect(stairsCenter(new Group().add(box('wall_0_a', 0, 0))).x).toBe(Infinity);
  });
});
