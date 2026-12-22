import { describe, expect, it } from 'vitest';
import { Box3, BoxGeometry, Group, Mesh, MeshStandardMaterial, type Object3D } from 'three';
import { resolveKind } from '../conventions';
import { mergeStatic } from './mergeStatic';

const paint = (name: string) => new MeshStandardMaterial({ name });
const box = (name: string, material: MeshStandardMaterial, x = 0) => {
  const m = new Mesh(new BoxGeometry(1, 1, 1), material);
  m.name = name;
  m.position.x = x;
  return m;
};
const meshes = (root: Object3D) => {
  const found: Mesh[] = [];
  root.traverse((o) => { if ((o as Mesh).isMesh) found.push(o as Mesh); });
  return found;
};
const triangles = (root: Object3D) => meshes(root).reduce((n, m) => n + (m.geometry.getIndex()?.count ?? m.geometry.getAttribute('position').count) / 3, 0);

function house() {
  const root = new Group();
  const level = new Group();
  level.name = 'level_0';
  level.position.y = 2;
  root.add(level);
  return { root, level };
}

describe('mergeStatic', () => {
  it('une vitre laisse entrer le soleil : elle ne porte pas ombre, son cadre si', () => {
    const { root, level } = house();
    const glass = Object.assign(paint('glass'), { transparent: true, opacity: 0.3 });
    level.add(box('window_a_frame', paint('window_frame')), box('window_a_glass', glass, 3));
    mergeStatic(root);
    const cast = Object.fromEntries(meshes(root).map((m) => [(m.material as MeshStandardMaterial).name, m.castShadow]));
    expect(cast).toEqual({ window_frame: true, glass: false });
  });

  it('réunit les maillages de même matière sans perdre un triangle ni bouger un point', () => {
    const { root, level } = house();
    level.add(box('wall_a', paint('wall_default@sejour')), box('wall_b', paint('wall_default@sejour'), 3), box('wall_c', paint('facade_default'), 6));
    root.updateMatrixWorld(true);
    const before = new Box3().setFromObject(root, true);
    const count = triangles(root);

    mergeStatic(root);
    root.updateMatrixWorld(true);

    expect(meshes(root)).toHaveLength(2);
    expect(triangles(root)).toBe(count);
    const after = new Box3().setFromObject(root, true);
    expect(after.min.distanceTo(before.min)).toBeLessThan(1e-5);
    expect(after.max.distanceTo(before.max)).toBeLessThan(1e-5);
  });

  it('garde le type de l’objet et la pièce', () => {
    const { root, level } = house();
    level.add(box('floor_a', paint('floor_default@cuisine')));
    mergeStatic(root);
    const [floor] = meshes(root);
    expect(resolveKind(floor)).toBe('floor');
    expect(floor.userData.room).toBe('cuisine');
    expect((floor.material as MeshStandardMaterial).name).toBe('floor_default@cuisine');
  });

  it('ne touche ni aux portes ni aux meubles, et garde les étages séparés', () => {
    const { root, level } = house();
    const up = new Group();
    up.name = 'level_1';
    root.add(up);
    const door = new Group();
    door.name = 'door_entree';
    door.add(box('door_entree_leaf', paint('door_wood')));
    level.add(door, box('furniture_x', paint('lib_oak')), box('wall_a', paint('wall_default')));
    up.add(box('wall_b', paint('wall_default')));
    mergeStatic(root);
    expect(door.children[0].name).toBe('door_entree_leaf');
    expect(root.getObjectByName('furniture_x')).toBeTruthy();
    expect(meshes(level).filter((m) => resolveKind(m) === 'wall')).toHaveLength(1);
    expect(meshes(up)).toHaveLength(1);
  });

  it('garde les enfants d’un maillage réuni, à leur place', () => {
    const { root, level } = house();
    const wall = box('wall_a', paint('wall_default'), 3);
    const lamp = box('furniture_applique', paint('lib_steel'), 1);
    wall.add(lamp);
    level.add(wall);
    mergeStatic(root);
    root.updateMatrixWorld(true);
    expect(lamp.parent).toBe(level);
    expect(lamp.matrixWorld.elements[12]).toBeCloseTo(4);
  });

  it('sépare toit et murs même s’ils ont la même matière', () => {
    const { root, level } = house();
    level.add(box('roof_a', paint('lib_pine')), box('wall_a', paint('lib_pine')));
    mergeStatic(root);
    expect(meshes(root).map((m) => resolveKind(m)).sort()).toEqual(['roof', 'wall']);
  });

  it('remet à l’endroit un maillage en miroir', () => {
    const { root, level } = house();
    const mirrored = box('wall_a', paint('wall_default'));
    mirrored.scale.x = -1;
    level.add(mirrored);
    root.updateMatrixWorld(true);
    mergeStatic(root);
    const g = meshes(root)[0].geometry;
    const p = g.getAttribute('position'), n = g.getAttribute('normal'), index = g.getIndex()!;
    const at = (i: number) => [p.getX(i), p.getY(i), p.getZ(i)];
    for (let i = 0; i < index.count; i += 3) {
      const [a, b, c] = [0, 1, 2].map((k) => at(index.getX(i + k)));
      const u = b.map((v, k) => v - a[k]), v = c.map((w, k) => w - a[k]);
      const face = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
      const k = index.getX(i);
      expect(face[0] * n.getX(k) + face[1] * n.getY(k) + face[2] * n.getZ(k)).toBeGreaterThan(0);
    }
  });
});
