import { Mesh, PlaneGeometry } from 'three';
import { describe, expect, test } from 'vitest';
import { box, door, openStairs, scene, slab, worldOf } from './__fixtures__/shapes';
import { EYE_HEIGHT, PLAYER_RADIUS, RUN_SPEED, WALK_SPEED } from './constants';
import { doorsFromScene } from './doors';
import type { Obstacle, WalkInput } from './types';
import { WalkController, type WalkOptions } from './WalkController';

const FRAME = 1 / 60;
const FORWARD: WalkInput = { forward: 1, strafe: 0 };
const IDLE: WalkInput = { forward: 0, strafe: 0 };
const PLAIN = slab([-50, 50], [-50, 50]);

function walker(meshes: Mesh[] = [PLAIN], options: Partial<WalkOptions> = {}, at: [number, number, number] = [0, 0, 0]) {
  const walk = new WalkController({ world: worldOf(...meshes), ...options });
  walk.teleport(...at);
  return walk;
}

/** Avance pendant `seconds` et renvoie la position à chaque image. */
function go(walk: WalkController, seconds: number, input: WalkInput = FORWARD, yaw = 0, dt = FRAME) {
  const path = [{ x: walk.feet.x, y: walk.feet.y, z: walk.feet.z, eye: walk.eyeY }];
  for (let i = 0; i < Math.round(seconds / dt); i++) {
    walk.update(dt, input, yaw);
    path.push({ x: walk.feet.x, y: walk.feet.y, z: walk.feet.z, eye: walk.eyeY });
  }
  return path;
}

const speedOver = (path: { x: number; z: number }[], dt = FRAME) => {
  const [a, b] = [path[path.length - 61], path[path.length - 1]];
  return Math.hypot(b.x - a.x, b.z - a.z) / (60 * dt);
};

describe('déplacement', () => {
  test.each([
    ['en marchant', FORWARD, WALK_SPEED],
    ['en courant', { ...FORWARD, run: true }, RUN_SPEED],
    ['en diagonale, pas plus vite', { forward: 1, strafe: 1 }, WALK_SPEED],
    ['à demi-joystick', { forward: 0.5, strafe: 0 }, WALK_SPEED / 2],
  ])('avance à la bonne vitesse %s', (_, input, speed) => {
    expect(speedOver(go(walker(), 2, input))).toBeCloseTo(speed, 2);
  });

  test.each([
    ['yaw 0, avancer : vers -Z', FORWARD, 0, 0, -1],
    ['yaw 0, à droite : vers +X', { forward: 0, strafe: 1 }, 0, 1, 0],
    ['yaw 90°, avancer : vers -X', FORWARD, Math.PI / 2, -1, 0],
    ['yaw 90°, à droite : vers -Z', { forward: 0, strafe: 1 }, Math.PI / 2, 0, -1],
  ])('%s', (_, input, yaw, dx, dz) => {
    const end = go(walker(), 1, input, yaw).pop()!;
    const length = Math.hypot(end.x, end.z);
    expect(end.x / length).toBeCloseTo(dx, 5);
    expect(end.z / length).toBeCloseTo(dz, 5);
  });

  test('part et s’arrête avec un peu d’inertie', () => {
    const walk = walker();
    const start = go(walk, 0.1);
    const early = (start[5].z - start[6].z) / FRAME;
    expect(early).toBeGreaterThan(WALK_SPEED * 0.45);
    expect(early).toBeLessThan(WALK_SPEED * 0.8);
    go(walk, 1);
    const stop = go(walk, 0.5, IDLE);
    const glide = Math.abs(stop[stop.length - 1].z - stop[0].z);
    expect(glide).toBeGreaterThan(0.05);
    expect(glide).toBeLessThan(0.25);
    expect(stop[stop.length - 1].z).toBeCloseTo(stop[stop.length - 5].z, 3);
  });

  test('parcourt la même distance à 20, 30, 60 et 144 images par seconde', () => {
    const lengths = [20, 30, 60, 144].map((fps) => Math.abs(go(walker(), 2, FORWARD, 0, 1 / fps).pop()!.z));
    for (const length of lengths) expect(length).toBeCloseTo(lengths[2], 1);
  });

  test('avance à chaque image, même plus vite que le pas de calcul (écran 144 Hz)', () => {
    const path = go(walker(), 1, FORWARD, 0, 1 / 144).slice(40);
    const steps = path.slice(1).map((p, i) => path[i].z - p.z);
    expect(Math.min(...steps)).toBeGreaterThan(0.6 * (WALK_SPEED / 144));
    expect(Math.max(...steps)).toBeLessThan(1.4 * (WALK_SPEED / 144));
  });

  test('un onglet figé 5 s ne fait pas de bond', () => {
    const walk = walker();
    go(walk, 1);
    const before = walk.feet.z;
    walk.update(5, FORWARD, 0);
    expect(before - walk.feet.z).toBeLessThan(WALK_SPEED * 0.12);
  });

  test.each([Number.NaN, 0, -1, Number.POSITIVE_INFINITY])('un dt de %f ne casse rien', (dt) => {
    const walk = walker();
    walk.update(dt, FORWARD, 0);
    expect(Number.isFinite(walk.feet.x + walk.feet.y + walk.feet.z + walk.eyeY)).toBe(true);
  });
});

describe('murs, vide et étages', () => {
  test("ne s'approche pas à moins de 25 cm d'un mur et ne traverse pas à 100 ms par image", () => {
    // Mur de 40 m : en 4 s de course en biais, on n'en atteint pas le bout.
    const walk = walker([PLAIN, box([-20, 20], [0, 2.5], [-3.1, -3])]);
    for (const p of go(walk, 4, { ...FORWARD, run: true }, 0.4, 0.1)) expect(p.z).toBeGreaterThan(-3 + PLAYER_RADIUS - 0.005);
    expect(walk.feet.z).toBeCloseTo(-3 + PLAYER_RADIUS, 2);
  });

  test('retenu au bord du vide, puis glisse le long du bord', () => {
    const walk = walker([slab([-5, 5], [-2, 5])]);
    go(walk, 3);
    expect(walk.feet.z).toBeGreaterThan(-2.13);
    expect(walk.feet.y).toBeCloseTo(0, 5);
    expect(walk.grounded).toBe(true);
    const x = walk.feet.x;
    go(walk, 1, FORWARD, -Math.PI / 4);
    expect(walk.feet.x - x).toBeGreaterThan(1);
    expect(walk.feet.z).toBeGreaterThan(-2.13);
  });

  test.each([['en marchant', false], ['en courant', true]])('monte et redescend un escalier, caméra lissée, pieds posés : %s', (_, run) => {
    const walk = walker([slab([-3, 3], [0, 5]), ...openStairs()], {}, [0, 0, 1]);
    const up = go(walk, 5, { ...FORWARD, run });
    expect(walk.feet.y).toBeCloseTo(2.7, 4);
    const down = go(walk, 6, { ...FORWARD, run }, Math.PI);
    expect(walk.feet.y).toBeCloseTo(0, 4);
    for (const path of [up, down]) {
      const jumps = path.slice(1).map((p, i) => Math.abs(p.eye - path[i].eye));
      expect(Math.max(...jumps)).toBeLessThanOrEqual(0.03);
      // La caméra suit sans décrocher.
      for (const p of path) expect(Math.abs(p.eye - EYE_HEIGHT - p.y)).toBeLessThan(0.45);
      // Les pieds, eux, sont toujours exactement sur une marche.
      for (const p of path) expect(Math.abs(p.y / 0.18 - Math.round(p.y / 0.18))).toBeLessThan(0.001);
    }
    go(walk, 1, IDLE);
    expect(walk.eyeY).toBeCloseTo(EYE_HEIGHT, 3);
  });

  test('sous un escalier, on ne remonte pas à travers les marches', () => {
    const walk = walker([PLAIN, ...openStairs()], {}, [0, 0, -4]);
    // On fonce vers le bas de l'escalier par l'arrière, là où les marches sont les plus basses.
    for (const p of go(walk, 4, FORWARD, Math.PI)) expect(p.y).toBeCloseTo(0, 5);
    expect(walk.feet.z).toBeLessThan(-2);
  });
});

describe('teleport', () => {
  const house = [PLAIN, slab([-5, 5], [-5, 5], 2.7), box([-5, 5], [0, 2.5], [-0.2, 0.2]), box([-5, 5], [2.7, 5], [-0.2, 0.2])];

  test.each([[0.4, 0], [2.2, 2.7], [3, 2.7]])('depuis y = %f, pose sur le sol à %f', (y, floor) => {
    const walk = walker(house, {}, [1, y, 2]);
    expect(walk.feet.y).toBeCloseTo(floor, 5);
    expect(walk.eyeY).toBeCloseTo(floor + EYE_HEIGHT, 5);
    expect(walk.grounded).toBe(true);
  });

  test("sort d'un mur, au même étage", () => {
    const walk = walker(house, {}, [1, 2.7, 0.05]);
    expect(walk.feet.y).toBeCloseTo(2.7, 5);
    expect(Math.abs(walk.feet.z)).toBeGreaterThanOrEqual(0.2 + PLAYER_RADIUS - 0.005);
    expect(Math.hypot(walk.feet.x - 1, walk.feet.z)).toBeLessThan(0.7);
  });

  test('sans aucun sol, reste sur place, non posé, mais peut encore bouger', () => {
    const walk = walker([slab([100, 101], [100, 101])]);
    expect(walk.grounded).toBe(false);
    go(walk, 1);
    expect(walk.feet.z).toBeLessThan(-1);
    expect(walk.feet.y).toBe(0);
  });

  test('ignore une position illisible : le joueur reste où il est', () => {
    const walk = walker(house, {}, [1, 0, 2]);
    walk.teleport(Number.NaN, 0, 0);
    walk.teleport(0, Number.POSITIVE_INFINITY, 0);
    expect(walk.feet.x).toBeCloseTo(1, 5);
    expect(walk.feet.z).toBeCloseTo(2, 5);
  });

  test('un cap ou une touche illisible ne déplace pas le joueur', () => {
    const walk = walker(house, {}, [1, 0, 2]);
    go(walk, 0.2, { forward: Number.NaN, strafe: 0 });
    expect(walk.feet.x).toBeCloseTo(1, 5);
    expect(walk.feet.z).toBeCloseTo(2, 5);
    go(walk, 0.2, FORWARD, Number.NaN);
    expect(Number.isFinite(walk.feet.x + walk.feet.z + walk.eyeY)).toBe(true);
  });

  test('évite de se poser dans un meuble ou dans une porte fermée', () => {
    const wardrobe = { x: 1, z: 2, halfX: 0.5, halfZ: 0.3, rot: 0, minY: 0, maxY: 2 };
    const walk = walker(house, { obstacles: () => [wardrobe] }, [1, 0, 2]);
    const gap = Math.hypot(Math.max(0, Math.abs(walk.feet.x - 1) - 0.5), Math.max(0, Math.abs(walk.feet.z - 2) - 0.3));
    expect(gap).toBeGreaterThan(PLAYER_RADIUS - 0.005);
    expect(gap).toBeLessThan(0.5);
  });

  test('reste dans la pièce demandée, même si un meuble la remplit', () => {
    // Pièce close de 1,4 m de côté, prise en entier par un lit ; tout est libre derrière ses cloisons.
    const room = [box([-0.8, 0.8], [0, 2.5], [-0.8, -0.7]), box([-0.8, 0.8], [0, 2.5], [0.7, 0.8]), box([-0.8, -0.7], [0, 2.5], [-0.8, 0.8]), box([0.7, 0.8], [0, 2.5], [-0.8, 0.8])];
    const bed: Obstacle = { x: 0, z: 0, halfX: 0.7, halfZ: 0.7, rot: 0, minY: 0, maxY: 0.6 };
    const walk = walker([PLAIN, ...room], { obstacles: () => [bed] }, [0, 0, 0]);
    expect(Math.max(Math.abs(walk.feet.x), Math.abs(walk.feet.z))).toBeLessThan(0.7);
    // Posé dans le lit, il peut quand même bouger.
    const path = go(walk, 1);
    expect(path[0].z - path[path.length - 1].z).toBeGreaterThan(0.2);
  });

  test("sort d'un mur de pierre plus épais que le joueur", () => {
    const walk = walker([PLAIN, box([-5, 5], [0, 2.5], [-0.4, 0.4])], {}, [0, 0, 0.05]);
    expect(Math.abs(walk.feet.z)).toBeGreaterThanOrEqual(0.4 + PLAYER_RADIUS - 0.005);
    expect(Math.abs(walk.feet.z)).toBeLessThan(0.8);
  });

  test("sous un étage fait d'un simple plan, sans plafond, reste au rez-de-chaussée", () => {
    // Un plan n'a que son dessus : vu d'en bas, il ressemble au sommet d'un mur.
    const upstairs = new Mesh(new PlaneGeometry(10, 10).rotateX(-Math.PI / 2).translate(0, 2.7, 0));
    expect(walker([PLAIN, upstairs], {}, [1, 0, 2]).feet.y).toBeCloseTo(0, 5);
  });

  test('pose le joueur à l’arrêt, pour les portes aussi', () => {
    const walk = walker(house, {}, [1, 0, 2]);
    go(walk, 0.5);
    walk.teleport(1, 0, 2);
    expect(walk.player).toMatchObject({ vx: 0, vz: 0 });
  });

  test('retrouve le sol dès qu’on repasse au-dessus', () => {
    const walk = walker([slab([-1, 1], [-20, -8])], {}, [0, 0, 0]);
    expect(walk.grounded).toBe(false);
    go(walk, 6);
    expect(walk.grounded).toBe(true);
  });

  test('se remet à sa place si la maison change et le retrouve dans un mur', () => {
    const world = worldOf(PLAIN);
    const walk = new WalkController({ world });
    walk.teleport(0, 0, 0);
    world.addMesh(box([-1, 1], [0, 2.5], [-0.1, 0.1]));
    world.build();
    go(walk, 0.5);
    expect(Math.abs(walk.feet.z)).toBeGreaterThan(0.1 + PLAYER_RADIUS - 0.005);
  });
});

describe('meubles et portes', () => {
  const wardrobe: Obstacle = { x: 0, z: -2, halfX: 0.6, halfZ: 0.3, rot: 0, minY: 0, maxY: 2 };

  test('un meuble arrête le joueur', () => {
    const walk = walker([PLAIN], { obstacles: () => [wardrobe] });
    for (const p of go(walk, 3)) expect(p.z).toBeGreaterThan(-1.7 + PLAYER_RADIUS - 0.005);
  });

  test('un meuble posé sur le joueur ne le coince pas', () => {
    let furniture: Obstacle[] = [];
    const walk = walker([PLAIN], { obstacles: () => furniture });
    go(walk, 0.5, IDLE);
    furniture = [{ ...wardrobe, z: 0.1 }];
    const from = walk.feet.z;
    go(walk, 1);
    expect(from - walk.feet.z).toBeGreaterThan(1.4);
    for (const p of go(walk, 3, FORWARD, Math.PI)) expect(p.z).toBeLessThan(-0.2 - PLAYER_RADIUS + 0.005);
  });

  test('une porte fermée à la main bloque sans auto, et laisse passer dès qu’elle bouge', () => {
    const node = door({ name: 'ch1', at: [-0.4, 0, -2] });
    const doors = doorsFromScene(scene(node));
    doors.setAuto(false);
    const walk = walker([PLAIN, box([-5, -0.42], [0, 2.5], [-2.07, -1.93]), box([0.42, 5], [0, 2.5], [-2.07, -1.93])], { doors });
    for (let i = 0; i < 180; i++) {
      walk.update(FRAME, FORWARD, 0);
      doors.update(FRAME, walk.player);
    }
    expect(walk.feet.z).toBeCloseTo(-2 + 0.02 + PLAYER_RADIUS, 2);
    doors.toggle('ch1');
    go(walk, 1);
    expect(walk.feet.z).toBeLessThan(-2.5);
  });

  test('avec les portes automatiques, on passe sans ralentir', () => {
    const node = door({ name: 'ch1', at: [-0.4, 0, -2] });
    const doors = doorsFromScene(scene(node));
    const walk = walker([PLAIN, box([-5, -0.42], [0, 2.5], [-2.07, -1.93]), box([0.42, 5], [0, 2.5], [-2.07, -1.93])], { doors });
    const speeds: number[] = [];
    for (let i = 0; i < 150; i++) {
      const z = walk.feet.z;
      walk.update(FRAME, FORWARD, 0);
      doors.update(FRAME, walk.player);
      speeds.push((z - walk.feet.z) / FRAME);
    }
    expect(walk.feet.z).toBeLessThan(-4);
    expect(Math.min(...speeds.slice(30))).toBeGreaterThan(WALK_SPEED * 0.98);
  });

  test('une porte de l’autre côté d’un mur ne s’ouvre pas toute seule, et nearest ne la propose pas', () => {
    const doors = doorsFromScene(scene(door({ name: 'voisine', at: [-0.4, 0, -0.9] })));
    const walk = walker([PLAIN, box([-5, 5], [0, 2.5], [-0.6, -0.5])], { doors });
    for (let i = 0; i < 60; i++) {
      walk.update(FRAME, FORWARD, 0);
      doors.update(FRAME, walk.player);
    }
    // Le joueur pousse contre le mur, à 65 cm de la porte.
    expect(walk.feet.z).toBeCloseTo(-0.25, 2);
    expect(doors.get('voisine')?.state).toBe('closed');
    expect(doors.nearest(walk.player, 2)).toBeNull();
  });

  test('player donne aux portes la vitesse voulue, même contre un mur', () => {
    const walk = walker([PLAIN, box([-5, 5], [0, 2.5], [-0.4, -0.3])]);
    go(walk, 0.5);
    expect(walk.player).toMatchObject({ y: expect.closeTo(0, 6), yaw: 0, vx: expect.closeTo(0, 6), vz: expect.closeTo(-WALK_SPEED, 6) });
    go(walk, 0.1, IDLE);
    expect(walk.player).toMatchObject({ vx: expect.closeTo(0, 6), vz: expect.closeTo(0, 6) });
  });
});
