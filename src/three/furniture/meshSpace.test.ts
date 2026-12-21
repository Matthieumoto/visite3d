import { BoxGeometry, Group, Mesh, type Object3D } from 'three';
import { describe, expect, test } from 'vitest';
import { placed } from '../../layout/__fixtures__/boxPlan';
import { isFree, march, pathClear, type Scene } from '../../layout/placement';
import { spaceFromMeshes } from './meshSpace';

/** Boîte de la maison, en coordonnées du plan : [x0, y0, x1, y1], du bas `z0` au haut `z1`. */
function block(name: string, [x0, y0, x1, y1]: [number, number, number, number], z0 = 0, z1 = 2.5): Mesh {
  const mesh = new Mesh(new BoxGeometry(x1 - x0, z1 - z0, y1 - y0));
  mesh.name = name;
  mesh.position.set((x0 + x1) / 2, (z0 + z1) / 2, -(y0 + y1) / 2);
  return mesh;
}

/** Deux pièces de 4 x 3 m, séparées par une cloison percée d'une porte entre y = 1 et y = 2. */
function house(...extra: Object3D[]): Group {
  const level = new Group();
  level.name = 'level_0';
  level.add(
    block('floor_rdc', [-0.2, -0.2, 8.3, 3.2], -0.2, 0),
    block('wall_sud', [-0.2, -0.2, 8.3, 0]), block('wall_nord', [-0.2, 3, 8.3, 3.2]),
    block('wall_ouest', [-0.2, 0, 0, 3]), block('wall_est', [8.1, 0, 8.3, 3]),
    block('wall_cloison_a', [4, 0, 4.1, 1]), block('wall_cloison_b', [4, 2, 4.1, 3]), block('wall_linteau', [4, 1, 4.1, 2], 2.1, 2.5),
    ...extra,
  );
  return level;
}

const sceneOf = (level: Group, floorY = 0): Scene => ({ space: spaceFromMeshes(0, level, floorY, 2.5), others: [] });
const table = (x: number, y: number) => placed('table', [1, 0.75, 0.6], [x, y]);

describe('bien sans plan : murs et sol lus dans la maison', () => {
  test('un meuble est libre dans la pièce, pas dans un mur ni hors du plancher', () => {
    const scene = sceneOf(house());
    expect(scene.space).toMatchObject({ index: 0, height: 2.5, ground: true, rooms: [], faces: [], passages: [] });
    expect(isFree(scene, table(2, 1.5))).toBe(true);
    expect(isFree(scene, table(0.3, 1.5))).toBe(false);
    expect(isFree(scene, table(4, 0.5))).toBe(false);
    expect(isFree(scene, table(20, 1.5))).toBe(false);
  });

  test('il s’arrête contre la cloison mais passe par l’ouverture, sous le linteau', () => {
    const scene = sceneOf(house());
    const { space } = scene;
    expect(pathClear(space, [2, 0.5], [6, 0.5])).toBe(false);
    expect(pathClear(space, [2, 1.5], [6, 1.5])).toBe(true);
    expect(march(scene, table(2, 0.5), 6, 0.5).pose.x).toBeLessThan(3.53);
    expect(march(scene, table(2, 1.5), 6, 1.5).pose.x).toBeCloseTo(6, 2);
  });

  test('vitres, garde-corps et escaliers arrêtent aussi ; une porte gêne sans couper le chemin', () => {
    const scene = sceneOf(house(block('window_baie', [1, 2, 2, 2.02], 0, 2), block('railing_1', [5, 1, 5.05, 2], 0, 1), block('door_1', [4.04, 1, 4.08, 2], 0, 2.1)));
    expect(isFree(scene, table(1.5, 2))).toBe(false);
    expect(isFree(scene, table(5, 1.5))).toBe(false);
    expect(isFree(scene, table(4, 1.5))).toBe(false);
    expect(pathClear(scene.space, [3, 1.5], [4.5, 1.5])).toBe(true);
  });

  test('ne compte ni les meubles, ni ce qui est posé à l’exécution, ni un appui de fenêtre au-dessus des coupes', () => {
    const added = block('wall_provisoire', [2, 1, 3, 2]);
    added.userData.dynamic = true;
    const scene = sceneOf(house(added, block('furniture_lit', [2, 1, 3, 2], 0, 1), block('window_haute', [2, 1, 3, 1.1], 0.9, 2)));
    expect(isFree(scene, table(2.5, 1.5))).toBe(true);
  });

  test('sol introuvable dans la maison : seuls les murs arrêtent', () => {
    const level = house();
    level.children.find((c) => c.name.startsWith('floor'))!.removeFromParent();
    const scene = sceneOf(level);
    expect(isFree(scene, table(2, 1.5))).toBe(true);
    expect(isFree(scene, table(0.3, 1.5))).toBe(false);
  });

  test('un mur donne peu d’obstacles, même coupé à deux hauteurs', () => {
    expect(sceneOf(house()).space!.solids.length).toBeLessThanOrEqual(6 * 4);
  });

  test('tient compte de la place du groupe d’étage et de la hauteur de son sol', () => {
    const level = house();
    level.children.forEach((c) => { c.position.x -= 10; c.position.y += 2.7; });
    level.position.set(10, 0, 0);
    const scene = sceneOf(level, 2.7);
    expect(scene.space!.ground).toBe(false);
    expect(isFree(scene, table(2, 1.5))).toBe(true);
    expect(isFree(scene, table(0.3, 1.5))).toBe(false);
  });
});
