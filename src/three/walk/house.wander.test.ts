/** Vraie maison, vide puis meublée : 10 minutes de marche au hasard (graine fixe), sorties par les portes extérieures, et coût de calcul. */
import { describe, expect, test } from 'vitest';
import { doorSight, enter, inside, loadHouse, loadPlan, middleOf, planDoors, realFurniture, report, seeded, wallGauge } from './__fixtures__/house';
import { collisionWorldFromScene } from './CollisionWorld';
import type { Obstacle } from './types';
import { WalkController } from './WalkController';

const FRAME = 1 / 60;
const MINUTES = 10;
/** Dehors, on revient dans une pièce après ce délai : le but est de parcourir la maison, pas le jardin. */
const OUTSIDE_LIMIT = 5;

const root = await loadHouse();
const plan = loadPlan();
const gauge = wallGauge(root);
const canSee = doorSight(root);
const targets = planDoors(plan);
const exits = targets.filter((d) => d.exterior);

const levelAt = (feetY: number) => plan.levels[feetY > 1.35 ? 1 : 0];
const rooms = plan.levels.flatMap((level) => level.rooms.map((room) => ({ id: room.id, z: level.z, at: middleOf(room) })));
/** Pièces qui ont une porte sur l'extérieur : les seules d'où l'on peut sortir. */
const roomsWithExit = rooms.filter((r) => r.z === 0 && exits.some((d) => {
  const [level] = plan.levels;
  const polygon = level.rooms.find((room) => room.id === r.id)!.polygon;
  return [1, -1].some((side) => inside(d.x + d.normal.x * side * 0.6, -(d.z + d.normal.z * side * 0.6), polygon));
}));

/** Distance de l'axe du joueur à un battant fermé (0 = dedans). */
function gapTo(o: Obstacle, x: number, z: number): number {
  const [dx, dz, cos, sin] = [x - o.x, z - o.z, Math.cos(o.rot), Math.sin(o.rot)];
  return Math.hypot(Math.max(0, Math.abs(dx * cos - dz * sin) - o.halfX), Math.max(0, Math.abs(dx * sin + dz * cos) - o.halfZ));
}

/** Visiteur indécis : change de cap toutes les 0,3 à 1,5 s, et tourne franchement quand il n'avance plus. */
function wanderer(random: () => number) {
  let heading = random() * Math.PI * 2, run = false, next = 0, clock = 0, anchor = { x: 0, z: 0, at: 0 };
  return (dt: number, x: number, z: number) => {
    clock += dt;
    if (Math.hypot(x - anchor.x, z - anchor.z) > 0.05) anchor = { x, z, at: clock };
    const blocked = clock - anchor.at > 0.3;
    if (clock >= next || blocked) {
      heading += blocked ? 1.2 + random() * 0.8 : (random() - 0.5) * 2.4;
      run = random() < 0.2;
      next = clock + 0.3 + random() * 1.2;
      if (blocked) anchor = { ...anchor, at: anchor.at + 0.3 };
    }
    return { input: { forward: 1, strafe: 0, run }, yaw: heading };
  };
}

type Visit = ReturnType<typeof enter>;

/** Où l'on s'est arrêté, et vers où l'on poussait. */
interface Stop {
  x: number;
  y: number;
  z: number;
  yaw: number;
}

/** Le même visiteur, qui bute sur les meubles sans jamais les contourner : pour lui, ce sont des portes fermées. */
function enterStubborn(furniture: readonly Obstacle[]): Visit {
  const { doors } = enter(root);
  const blockers = () => [...furniture, ...doors.blockers()];
  return { doors, walk: new WalkController({ world: collisionWorldFromScene(root), doors: { blockers } }) };
}

/** Distance faite en une demi-seconde quand on pousse depuis cette place, portes fermées (m). */
function push({ walk, doors }: Visit, { x, y, z, yaw }: Stop): number {
  doors.closeAll({ instant: true });
  walk.teleport(x, y, z);
  const from = walk.feet.clone();
  for (let t = 0; t < 0.5; t += FRAME) walk.update(FRAME, { forward: 1, strafe: 0 }, yaw);
  return walk.feet.distanceTo(from);
}

/** `minutes` de marche. Toutes les `every` secondes, on repart d'une pièce de `from` tirée au sort. */
function wander(seed: number, minutes: number, { check = true, from = rooms, every = 60, visit = enter(root) } = {}) {
  const { walk, doors } = visit;
  const random = seeded(seed);
  const steer = wanderer(random);
  const visited = new Set<string>();
  const stats = {
    closest: 9, closestDoor: 9, stuck: 0, badExits: [] as string[], exits: 0, frames: 0, cost: 0, worst: 0, jump: 0, distance: 0, ungrounded: 0,
    openings: 0, hiddenOpenings: [] as string[], stops: [] as Stop[],
  };
  let still = { x: 0, z: 0, since: 0 }, outsideSince = -1, clock = 0, leg = -1, isIndoors = false;
  const enterRoom = () => {
    const room = from[Math.floor(random() * from.length)];
    walk.teleport(room.at[0], room.z, -room.at[1]);
    outsideSince = -1;
    still = { x: walk.feet.x, z: walk.feet.z, since: clock };
  };
  if (check) doors.onChange((id, state) => {
    if (state !== 'opening') return;
    stats.openings++;
    if (!canSee(targets.find((d) => d.name === id)!, walk.feet.x, walk.feet.y, walk.feet.z)) stats.hiddenOpenings.push(id);
  });
  while (clock < minutes * 60) {
    if (Math.floor(clock / every) > leg) {
      leg++;
      enterRoom();
    }
    const dt = random() < 0.95 ? FRAME : random() < 0.5 ? 1 / 30 : 0.1;
    clock += dt;
    const [x0, z0, eye0] = [walk.feet.x, walk.feet.z, walk.eyeY];
    const { input, yaw } = steer(dt, x0, z0);
    const t0 = performance.now();
    walk.update(dt, input, yaw);
    doors.update(dt, walk.player);
    const cost = performance.now() - t0;
    stats.cost += cost;
    stats.worst = Math.max(stats.worst, cost);
    stats.frames++;
    const { x, y, z } = walk.feet;
    stats.distance += Math.hypot(x - x0, z - z0);
    if (dt === FRAME) stats.jump = Math.max(stats.jump, Math.abs(walk.eyeY - eye0));
    if (!walk.grounded) stats.ungrounded++;
    if (Math.hypot(x - still.x, z - still.z) > 0.05) still = { x, z, since: clock };
    // Un arrêt compte une fois, quand il dépasse 0,3 s.
    if (clock - still.since > 0.3 && clock - still.since - dt <= 0.3) stats.stops.push({ x, y, z, yaw });
    stats.stuck = Math.max(stats.stuck, clock - still.since);
    // Sortie : on était dans une pièce, on est hors du contour. Le renfoncement extérieur d'une fenêtre ne compte pas.
    const isOut = !inside(x, -z, levelAt(y).footprint);
    if (isIndoors && isOut) {
      stats.exits++;
      const door = exits.find((d) => Math.abs((x - d.x) * d.dir.x + (z - d.z) * d.dir.z) < d.width / 2 && Math.hypot(x - d.x, z - d.z) < 0.7);
      if (!door || y > 1) stats.badExits.push(`(${x.toFixed(2)}, ${(-z).toFixed(2)}, ${y.toFixed(2)})`);
    }
    const room = levelAt(y).rooms.find((r) => inside(x, -z, r.polygon));
    if (room) visited.add(room.id);
    isIndoors = !isOut && (isIndoors || room !== undefined);
    if (!isOut) outsideSince = -1;
    else if (outsideSince < 0) outsideSince = clock;
    else if (clock - outsideSince > OUTSIDE_LIMIT) enterRoom();
    if (!check) continue;
    stats.closest = Math.min(stats.closest, gauge(x, y, z));
    for (const b of doors.blockers()) if (y + 1.7 > b.minY && y < b.maxY) stats.closestDoor = Math.min(stats.closestDoor, gapTo(b, x, z));
  }
  return { ...stats, visited: visited.size, mean: stats.cost / stats.frames };
}

describe('marche au hasard dans la vraie maison', () => {
  test("10 minutes : ni sortie par un mur, ni nez dans un mur, ni blocage", () => {
    const r = wander(20261221, MINUTES);
    report('marche au hasard 10 min', `${r.frames} images, ${r.distance.toFixed(0)} m, ${r.visited}/${rooms.length} pièces, ${r.exits} sorties, dont ${r.badExits.length} ailleurs que par une porte extérieure`);
    report('marche au hasard, axe → mur au plus près', `${r.closest.toFixed(3)} m (battant fermé : ${r.closestDoor.toFixed(3)} m)`);
    report('marche au hasard, plus long arrêt', `${r.stuck.toFixed(2)} s`);
    report('marche au hasard, eyeY', `${(r.jump * 100).toFixed(2)} cm par image au plus`);
    report('marche au hasard, portes', `${r.openings} ouvertures automatiques, dont ${r.hiddenOpenings.length} à travers un mur`);
    expect(r.badExits).toEqual([]);
    expect(r.hiddenOpenings).toEqual([]);
    expect(r.openings).toBeGreaterThan(20);
    expect(r.closest).toBeGreaterThanOrEqual(0.2);
    expect(r.closestDoor).toBeGreaterThanOrEqual(0.2);
    expect(r.stuck).toBeLessThan(2);
    expect(r.jump).toBeLessThanOrEqual(0.03);
    expect(r.ungrounded).toBe(0);
    expect(r.visited).toBeGreaterThanOrEqual(rooms.length - 2);
  }, 120_000);

  test('depuis les pièces qui donnent dehors, on sort, et seulement par la porte', () => {
    const r = wander(7, 5, { from: roomsWithExit, every: 10 });
    report('marche au hasard près des portes extérieures, 5 min', `départ de ${roomsWithExit.map((room) => room.id).join(', ')} : ${r.exits} sorties, dont ${r.badExits.length} ailleurs que par la porte, mur au plus près ${r.closest.toFixed(3)} m`);
    expect(r.exits).toBeGreaterThan(5);
    expect(r.badExits).toEqual([]);
    expect(r.hiddenOpenings).toEqual([]);
    expect(r.closest).toBeGreaterThanOrEqual(0.2);
  }, 120_000);

  test('le calcul coûte moins de 0,3 ms par image', () => {
    const r = wander(42, 3, { check: false });
    report('coût de update()', `${r.mean.toFixed(4)} ms en moyenne, ${r.worst.toFixed(2)} ms au pire, ${r.frames} images`);
    expect(r.mean).toBeLessThan(0.3);
  }, 60_000);
});

// Un meuble déplacé change toute la suite de la marche : ce qui se compte (arrêts, sorties) garde de la marge. Les portes
// ouvertes sans être vues se jugent dans la maison vide, elles ne regardent pas les meubles.
describe('marche au hasard dans la maison meublée', () => {
  const furniture = realFurniture();

  test('10 minutes : contourner les petits meubles ne fait ni passer un mur, ni se coincer', () => {
    const [visit, stubborn] = [enter(root, () => furniture), enterStubborn(furniture)];
    const r = wander(20261221, MINUTES, { visit });
    const before = wander(20261221, MINUTES, { check: false, visit: stubborn });
    report('maison meublée 10 min', `${r.distance.toFixed(0)} m, ${r.visited}/${rooms.length} pièces, ${r.exits} sorties, dont ${r.badExits.length} ailleurs que par une porte, mur au plus près ${r.closest.toFixed(3)} m`);
    report('maison meublée, arrêts', `${r.stops.length}, le plus long ${r.stuck.toFixed(2)} s ; sans contourner : ${before.stops.length}, le plus long ${before.stuck.toFixed(2)} s`);
    expect(r.badExits).toEqual([]);
    expect(r.closest).toBeGreaterThanOrEqual(0.2);
    expect(r.closestDoor).toBeGreaterThanOrEqual(0.2);
    expect(r.jump).toBeLessThanOrEqual(0.03);
    expect(r.ungrounded).toBe(0);
    // Là où l'on s'arrête, celui qui ne contourne pas, mis à la même place et poussé dans le même sens, n'avance pas non plus.
    expect(r.stops.filter((stop) => push(visit, stop) < 0.05 && push(stubborn, stop) > 0.05)).toEqual([]);
    // Arrêté, le visiteur essaie un autre cap toutes les 0,3 s : au plus deux essais de plus. Sur 42 marches : un seul.
    expect(r.stuck).toBeLessThan(before.stuck + 0.6);
    // Sur 42 marches, de 0,79 à 1,15 fois les arrêts du visiteur qui ne contourne pas.
    expect(r.stops.length).toBeLessThan(before.stops.length * 1.3);
  }, 120_000);

  test('depuis les pièces qui donnent dehors, on sort toujours, et seulement par la porte', () => {
    const r = wander(7, MINUTES, { from: roomsWithExit, every: 10, visit: enter(root, () => furniture) });
    report('maison meublée, près des portes extérieures, 10 min', `${r.exits} sorties, dont ${r.badExits.length} ailleurs que par la porte, mur au plus près ${r.closest.toFixed(3)} m`);
    // Sur 60 marches, de 10 à 29.
    expect(r.exits).toBeGreaterThan(5);
    expect(r.badExits).toEqual([]);
    expect(r.closest).toBeGreaterThanOrEqual(0.2);
  }, 120_000);

  test('le calcul coûte moins de 0,3 ms par image, sondes comprises', () => {
    const r = wander(42, 3, { check: false, visit: enter(root, () => furniture) });
    report('coût de update(), maison meublée', `${r.mean.toFixed(4)} ms en moyenne, ${r.worst.toFixed(2)} ms au pire, ${furniture.length} meubles`);
    expect(r.mean).toBeLessThan(0.3);
  }, 60_000);
});
