import { BufferAttribute, BufferGeometry, Mesh, Object3D } from 'three';
import { describe, expect, test } from 'vitest';
import { box, door, scene, slab, worldOf } from './__fixtures__/shapes';
import { CollisionWorld, collisionWorldFromScene, isStaticCollider } from './CollisionWorld';

const EVERYWHERE = [-100, 100, -100, 100, -100, 100] as const;
const count = (world: CollisionWorld, ...zone: number[]) => {
  const [a, b, c, d, e, f] = zone.length ? zone : EVERYWHERE;
  return world.collect(a, b, c, d, e, f, []);
};

describe('CollisionWorld', () => {
  test('rend chaque triangle une seule fois, même étalé sur plusieurs cases', () => {
    const world = worldOf(slab([-5, 5], [-5, 5]));
    const found: number[] = [];
    const n = world.collect(-6, 6, -6, 6, -1, 1, found);
    expect(n).toBe(12);
    expect(new Set(found.slice(0, n)).size).toBe(12);
    // Au milieu, il ne reste que le dessus et le dessous (les chants sont à 5 m).
    expect(count(world, -4, 4, -4, 4, -1, 1)).toBe(4);
  });

  test('ne rend que les triangles proches de la zone demandée', () => {
    const world = worldOf(box([0, 0.1], [0, 2.5], [0, 1]), box([8, 8.1], [0, 2.5], [0, 1]));
    expect(count(world, -0.5, 0.5, -0.5, 1.5, 0, 3)).toBe(12);
    expect(count(world, 3, 5, 0, 1, 0, 3)).toBe(0);
  });

  test('filtre aussi en hauteur', () => {
    const world = worldOf(box([0, 1], [0, 1], [0, 1]), box([0, 1], [3, 4], [0, 1]));
    expect(count(world, 0, 1, 0, 1, 2.5, 5)).toBe(12);
  });

  test('prend la matrice monde du mesh : position, rotation et échelle des parents', () => {
    const parent = new Object3D();
    parent.position.set(10, 0, 0);
    parent.rotation.y = Math.PI / 2;
    parent.scale.setScalar(2);
    const mesh = box([0, 1], [0, 1], [0, 1]);
    parent.add(mesh);
    parent.updateMatrixWorld(true);
    const world = worldOf(mesh);
    // x local → -z monde, doublé et décalé de 10.
    expect(count(world, 10.5, 11.5, -1.5, -0.5, 0, 2)).toBeGreaterThan(0);
    for (const [key, value] of Object.entries({ minX: 10, maxX: 12, minZ: -2, maxZ: 0, minY: 0, maxY: 2 }))
      expect(world.bounds[key as keyof typeof world.bounds], key).toBeCloseTo(value, 6);
  });

  test('garde le dessus vers le haut quand un parent est en miroir', () => {
    const mirror = new Object3D();
    mirror.scale.x = -1;
    const mesh = slab([1, 2], [0, 1]);
    mirror.add(mesh);
    mirror.updateMatrixWorld(true);
    const world = worldOf(mesh);
    const top: number[] = [];
    const n = world.collect(-2, -1, 0, 1, -0.05, 0.05, top);
    expect(top.slice(0, n).filter((t) => world.normalsY[t] > 0.9)).toHaveLength(2);
  });

  test('accepte une géométrie sans index et ignore les triangles plats', () => {
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0, 2, 0, 0, 2, 0, 0, 2, 0, 0]), 3));
    const world = worldOf(new Mesh(geometry));
    expect(world.triangleCount).toBe(1);
  });

  test('addTriangles accepte des tableaux bruts, avec ou sans index', () => {
    const world = new CollisionWorld();
    const quad = [0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0];
    world.addTriangles(quad, [0, 1, 2, 0, 2, 3]);
    world.addTriangles(quad.slice(0, 9));
    world.build();
    expect(world.triangleCount).toBe(3);
  });

  test('un mesh sans position ne casse rien', () => {
    expect(worldOf(new Mesh(new BufferGeometry())).triangleCount).toBe(0);
  });

  test('clear() vide tout, et on peut reconstruire après', () => {
    const world = worldOf(box([0, 1], [0, 1], [0, 1]));
    world.clear();
    expect(world.triangleCount).toBe(0);
    expect(count(world)).toBe(0);
    world.addMesh(box([0, 1], [0, 1], [0, 1]));
    world.build();
    expect(count(world)).toBe(12);
  });

  test('on peut ajouter des meshes après un premier build()', () => {
    const world = worldOf(box([0, 1], [0, 1], [0, 1]));
    world.addMesh(box([3, 4], [0, 1], [0, 1]));
    world.build();
    expect(world.triangleCount).toBe(24);
  });

  test('un sommet infini ou illisible ne fait pas disparaître le reste de la maison', () => {
    const world = new CollisionWorld();
    world.addMesh(box([0, 1], [0, 1], [0, 1]));
    for (const broken of [Number.POSITIVE_INFINITY, Number.NaN]) world.addTriangles([0, 0, 0, broken, 0, 0, 0, 1, 0]);
    world.build();
    expect(count(world)).toBe(12);
  });

  test('un terrain immense ne fait pas exploser la grille', () => {
    const world = worldOf(slab([-3000, 3000], [-3000, 3000]));
    expect(world.cellCount).toBeLessThanOrEqual(1_000_000);
    expect(count(world, 0, 1, 0, 1, -1, 1)).toBe(4);
  });
});

describe('collisionWorldFromScene', () => {
  const named = (name: string) => box([0, 1], [0, 1], [0, 1], name);

  test('prend murs, vitrages, garde-corps, escaliers, sols, plafonds et terrain', () => {
    const names = ['wall_a', 'window_a_glass', 'railing_a', 'stairs_a', 'floor_a', 'ceiling_a', 'terrain_a'];
    expect(collisionWorldFromScene(scene(...names.map(named))).triangleCount).toBe(12 * names.length);
  });

  test('laisse de côté les battants, leur vitrage, leur poignée, les meubles et le toit', () => {
    const root = scene(door({ name: 'ch1', parts: ['glass', 'handle'] }), named('furniture_bed_01'), named('roof_main'));
    expect(collisionWorldFromScene(root).triangleCount).toBe(0);
  });

  test('une porte de garage sans vantail est solide, « garage_cuisine » avec vantail est une porte battante', () => {
    const garage = new Object3D();
    garage.name = 'door_garage_garage';
    garage.add(named('door_garage_garage_panel'));
    const root = scene(garage, door({ name: 'garage_cuisine' }));
    expect(collisionWorldFromScene(root).triangleCount).toBe(12);
  });

  test.each([
    ['floor_a', 1], ['stairs_a', 1], ['terrain_a', 1],
    ['wall_plinth_a', 0], ['window_a_appui', 0], ['railing_a', 0], ['ceiling_a', 0],
  ])('%s compte comme un vrai sol : %i', (name, expected) => {
    const world = collisionWorldFromScene(scene(named(name)));
    expect([...new Set(world.isFloor)]).toEqual([expected]);
  });

  test('isStaticCollider ignore les objets qui ne sont pas des meshes', () => {
    const group = new Object3D();
    group.name = 'wall_group';
    expect(isStaticCollider(group)).toBe(false);
    expect(isStaticCollider(named('wall_a'))).toBe(true);
  });

  test('prend aussi les plafonds masqués en vue extérieure', () => {
    const ceiling = named('ceiling_a');
    ceiling.visible = false;
    expect(collisionWorldFromScene(scene(ceiling)).triangleCount).toBe(12);
  });
});
