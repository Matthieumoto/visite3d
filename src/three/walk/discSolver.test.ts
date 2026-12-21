import { describe, expect, test } from 'vitest';
import { balusters, box, slab, worldOf } from './__fixtures__/shapes';
import { PLAYER_RADIUS, RUN_SPEED } from './constants';
import { DiscSolver, type DiscPosition } from './discSolver';
import { groundAt } from './ground';
import type { Obstacle } from './types';

const R = PLAYER_RADIUS;
const START: DiscPosition = { x: 0, y: 0, z: 0 };
/** Cloison de 10 cm : de x = 1 à 1,1. */
const PARTITION = box([1, 1.1], [0, 2.5], [-5, 5]);

const sofa = (over: Partial<Obstacle> = {}): Obstacle => ({ x: 1.5, z: 0, halfX: 0.5, halfZ: 1, rot: 0, minY: 0, maxY: 0.8, ...over });

/** Pousse dans une direction pendant `seconds`, par pas de 1/60 s. */
function push(solver: DiscSolver, from: DiscPosition, dx: number, dz: number, seconds: number, obstacles: Obstacle[] = []) {
  const step = RUN_SPEED / 60;
  const path = [from];
  for (let i = 0; i < seconds * 60; i++) path.push(solver.move(path[path.length - 1], dx * step, dz * step, { obstacles }));
  return path;
}

describe('resolve', () => {
  test("repousse le joueur à un rayon du mur", () => {
    const at = new DiscSolver(worldOf(PARTITION)).resolve(0.9, 0, 0);
    expect(at?.x).toBeCloseTo(1 - R, 4);
    expect(at?.z).toBeCloseTo(0, 6);
  });

  test('ne bouge pas un joueur déjà libre', () => {
    expect(new DiscSolver(worldOf(PARTITION)).resolve(0.5, 0, 0)).toEqual({ x: 0.5, z: 0 });
  });

  test("rend null quand il n'y a pas la place du corps", () => {
    const corridor = worldOf(box([-0.5, -0.2], [0, 2.5], [-3, 3]), box([0.2, 0.5], [0, 2.5], [-3, 3]));
    expect(new DiscSolver(corridor).resolve(0, 0, 0)).toBeNull();
  });

  test('rend null sous un plafond trop bas', () => {
    expect(new DiscSolver(worldOf(box([-2, 2], [1.4, 1.5], [-2, 2]))).resolve(0, 0, 0)).toBeNull();
  });

  test('passe sous un linteau à 1,80 m et par-dessus une marche de 18 cm', () => {
    const world = worldOf(box([-1, 1], [1.8, 2.5], [-0.1, 0.1]), box([-1, 1], [0, 0.18], [-0.1, 0.1]));
    expect(new DiscSolver(world).resolve(0, 0, 0)).toEqual({ x: 0, z: 0 });
  });
});

describe('move contre les murs', () => {
  test.each([
    ['un pas de course à 60 images/s', RUN_SPEED / 60],
    ['une image de 100 ms en courant', RUN_SPEED * 0.1],
    ['un bond de 5 m', 5],
  ])('ne traverse pas une cloison de 10 cm : %s', (_, dx) => {
    const solver = new DiscSolver(worldOf(PARTITION));
    let at = START;
    for (let i = 0; i < 50; i++) at = solver.move(at, dx, 0);
    expect(at.x).toBeLessThanOrEqual(1 - R + 0.001);
    expect(at.x).toBeCloseTo(1 - R, 2);
  });

  test('ne saute pas un panneau bas sans épaisseur, même par grands bonds', () => {
    // 35 cm de haut : il passe sous le corps et n'arrête que les pieds, plus étroits.
    const panel = worldOf(box([1, 1], [0, 0.35], [-3, 3]));
    for (const start of [0, 0.03, 0.05, 0.08, 0.11]) for (const dx of [0.05, 0.34, 1, 3]) {
      let at: DiscPosition = { ...START, x: start };
      const solver = new DiscSolver(panel);
      for (let i = 0; i < 4 / dx; i++) at = solver.move(at, dx, 0);
      expect(at.x, `départ ${start}, bonds de ${dx} m`).toBeLessThan(1);
    }
  });

  test('arrête aussi en venant de l’autre côté', () => {
    const at = new DiscSolver(worldOf(PARTITION)).move({ x: 2, y: 0, z: 0 }, -5, 0);
    expect(at.x).toBeCloseTo(1.1 + R, 2);
  });

  test('glisse le long du mur en gardant toute la vitesse parallèle', () => {
    const at = new DiscSolver(worldOf(PARTITION)).move({ x: 1 - R, y: 0, z: 0 }, 1, 1);
    expect(at.x).toBeCloseTo(1 - R, 3);
    expect(at.z).toBeCloseTo(1, 2);
  });

  test("ne vibre pas quand on pousse dans un angle", () => {
    const corner = new DiscSolver(worldOf(PARTITION, box([-5, 5], [0, 2.5], [1, 1.1])));
    const path = push(corner, START, 0.6, 0.8, 2).slice(-60);
    const spread = (axis: 'x' | 'z') => Math.max(...path.map((p) => p[axis])) - Math.min(...path.map((p) => p[axis]));
    expect(spread('x')).toBeLessThan(0.0005);
    expect(spread('z')).toBeLessThan(0.0005);
    expect(path[0].x).toBeCloseTo(1 - R, 2);
    expect(path[0].z).toBeCloseTo(1 - R, 2);
  });

  test('ne force pas un passage plus étroit que le corps', () => {
    const slit = worldOf(box([1, 1.1], [0, 2.5], [-5, -0.2]), box([1, 1.1], [0, 2.5], [0.2, 5]));
    for (const dz of [-0.1, 0, 0.1]) {
      const path = push(new DiscSolver(slit), { x: 0, y: 0, z: dz }, 1, 0, 3);
      expect(path[path.length - 1].x).toBeLessThan(1);
    }
  });

  test.each([-0.2, -0.1, 0, 0.1, 0.2])('entre dans une ouverture de 60 cm en partant décalé de %f m', (offset) => {
    const wall = worldOf(box([1, 1.14], [0, 2.5], [-5, -0.3]), box([1, 1.14], [0, 2.5], [0.3, 5]));
    const path = push(new DiscSolver(wall), { x: 0, y: 0, z: offset }, 1, 0, 2);
    expect(path[path.length - 1].x).toBeGreaterThan(1.6);
  });
});

describe('move contre les garde-corps', () => {
  test.each([[0, 1], [2, -1]])('des balustres espacés de 12 cm arrêtent le joueur (départ x = %f)', (from, dir) => {
    const solver = new DiscSolver(worldOf(...balusters(1, [-1, 1])));
    for (let z = -0.6; z <= 0.6; z += 0.07) {
      const path = push(solver, { x: from, y: 0, z }, dir, 0, 3);
      for (const p of path) expect((p.x - 1) * dir).toBeLessThan(0);
    }
  });

  test('un rebord de 35 cm, trop haut pour une marche, arrête les pieds', () => {
    const at = new DiscSolver(worldOf(box([1, 2], [0, 0.35], [-3, 3]))).move(START, 3, 0);
    expect(at.x).toBeGreaterThan(0.8);
    expect(at.x).toBeLessThan(0.9);
  });
});

describe('move et les meubles', () => {
  const empty = () => new DiscSolver(worldOf());

  test('un meuble bloque sur sa vraie emprise, même tourné', () => {
    const straight = empty().move(START, 3, 0, { obstacles: [sofa()] });
    expect(straight.x).toBeCloseTo(1 - R, 2);
    const turned = empty().move(START, 3, 0, { obstacles: [sofa({ rot: Math.PI / 2 })] });
    expect(turned.x).toBeCloseTo(0.5 - R, 2);
  });

  test('la rotation suit celle de Three.js', () => {
    // Boîte longue tournée de 45° : +X local part vers +X et -Z. Le coin (1, -1) est occupé, (1, 1) est libre.
    const plank = sofa({ x: 0, z: 0, halfX: 2, halfZ: 0.1, rot: Math.PI / 4 });
    const onPlank = empty().resolve(1.2, 0, -1, [plank]);
    expect(Math.hypot((onPlank?.x ?? 0) - 1.2, (onPlank?.z ?? 0) + 1)).toBeGreaterThan(0.05);
    expect(empty().resolve(1, 0, 1, [plank])).toEqual({ x: 1, z: 1 });
  });

  test('un tapis et un lustre ne gênent pas', () => {
    const rug = sofa({ maxY: 0.02 });
    const lamp = sofa({ minY: 2, maxY: 2.4 });
    expect(empty().move(START, 3, 0, { obstacles: [rug, lamp] }).x).toBeCloseTo(3, 6);
  });

  test("un meuble d'un autre étage ne gêne pas", () => {
    expect(empty().move(START, 3, 0, { obstacles: [sofa({ minY: 2.7, maxY: 3.5 })] }).x).toBeCloseTo(3, 6);
  });

  test.each([[1, 0], [-1, 0], [0, 1], [0.6, -0.8]])('un meuble posé sur le joueur : on en sort vers (%f, %f), puis il redevient solide', (dx, dz) => {
    const solver = empty();
    const over = sofa({ x: 0, z: 0 });
    const gap = (p: DiscPosition) => Math.hypot(Math.max(0, Math.abs(p.x) - over.halfX), Math.max(0, Math.abs(p.z) - over.halfZ));
    const out = push(solver, START, dx, dz, 2, [over]).pop() as DiscPosition;
    expect(gap(out)).toBeGreaterThan(1);
    for (const p of push(solver, out, -dx, -dz, 3, [over])) expect(gap(p)).toBeGreaterThan(R - 0.005);
  });

  describe.each([0.2, 0.215, 0.221, 0.23, 0.24, 0.245, 0.249])('dos au mur, un meuble posé à %f m de soi', (gap) => {
    const from: DiscPosition = { x: 1 - R, y: 0, z: 0 };
    const crate = sofa({ x: from.x - gap - 0.5, halfZ: 0.4 });
    const solver = () => new DiscSolver(worldOf(PARTITION));

    // En courant, puis en marchant : les petits pas passent plus de temps au coin du meuble.
    test.each([1, 0.56, 0.3])('ne coince pas : on s’en va le long du mur, et on dépasse le coin du meuble (allure %f)', (pace) => {
      for (const side of [pace, -pace]) {
        const path = push(solver(), from, 0, side, 1.5 / pace, [crate]);
        expect(Math.abs(path[path.length - 1].z)).toBeGreaterThan(4);
        for (const p of path) expect(p.x).toBeLessThanOrEqual(1 - R + 0.005);
      }
    });

    test('redevient solide une fois quitté', () => {
      const out = push(solver(), from, 0, 1, 1, [crate]).pop() as DiscPosition;
      const back = push(solver(), { ...out, x: crate.x }, 0, -1, 2, [crate]).pop() as DiscPosition;
      expect(back.z).toBeGreaterThan(0.4 + R - 0.005);
    });
  });

  test.each([0.2, 0.22, 0.235, 0.244])('dans une niche, un meuble posé devant soi à %f m : on en sort quand même', (gap) => {
    // Renfoncement de fenêtre : un mur derrière, un de chaque côté. La seule sortie est à travers le meuble.
    const niche = worldOf(box([0.25, 0.35], [0, 2.5], [-1, 1]), box([-0.3, 0.35], [0, 2.5], [0.4, 0.5]), box([-0.3, 0.35], [0, 2.5], [-0.5, -0.4]));
    const wardrobe = sofa({ x: -gap - 0.3, halfX: 0.3, halfZ: 0.6 });
    const path = push(new DiscSolver(niche), START, -1, 0, 1.5, [wardrobe]);
    expect(path[path.length - 1].x).toBeLessThan(-gap - 0.6 - R);
  });

  test('coincé entre un meuble et un mur, on ne passe pas à travers le mur', () => {
    const solver = new DiscSolver(worldOf(PARTITION));
    const path = push(solver, { x: 0.5, y: 0, z: -2 }, 0.3, 0.95, 3, [sofa({ x: 0.35, z: 0, halfX: 0.25, halfZ: 0.6 })]);
    for (const p of path) expect(p.x).toBeLessThanOrEqual(1 - R + 0.01);
  });
});

describe('move au bord du vide', () => {
  const world = worldOf(slab([-3, 1], [-5, 5]));
  const floor = (x: number, z: number, y: number) => groundAt(world, x, z, y);

  test('est retenu au bord', () => {
    const at = new DiscSolver(world).move(START, 4, 0, { floor });
    expect(at.x).toBeGreaterThan(0.95);
    expect(at.x).toBeLessThan(1.13);
    expect(at.y).toBeCloseTo(0, 6);
  });

  test('glisse le long du bord', () => {
    const at = new DiscSolver(world).move(START, 3, 3, { floor });
    expect(at.x).toBeLessThan(1.13);
    expect(at.z).toBeCloseTo(3, 1);
  });

  test("glisse aussi le long d'un bord en biais", () => {
    const tilted = slab([-6, 0], [-6, 6]);
    tilted.rotation.y = Math.PI / 5;
    tilted.updateMatrixWorld(true);
    const diagonal = worldOf(tilted);
    const solver = new DiscSolver(diagonal);
    const from = { x: -3, y: 0, z: 0 };
    const at = solver.move(from, 6, 0, { floor: (x, z, y) => groundAt(diagonal, x, z, y) });
    // Bord atteint après 3,7 m ; les 2,3 m restants se transforment en glissade vers +Z.
    expect(at.z).toBeGreaterThan(0.7);
    expect(groundAt(diagonal, at.x, at.z, 0)).toBeCloseTo(0, 5);
  });
});
