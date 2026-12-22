/** Vraie maison : chaque porte du plan se ferme dans son mur et se franchit, dans les deux sens. */
import { Vector3 } from 'three';
import { describe, expect, test } from 'vitest';
import { enter, loadHouse, loadPlan, planDoors, report, wallGauge, type PlanDoor } from './__fixtures__/house';
import { PLAYER_RADIUS } from './constants';

const root = await loadHouse();
const plan = loadPlan();
const targets = planDoors(plan);
const gauge = wallGauge(root);
const { doors, walk } = enter(root);

const OFFSETS = [-0.2, -0.1, 0, 0.1, 0.2];
const SIDES = [1, -1] as const;
const MAX_START = 1.3;
const FORWARD = { forward: 1, strafe: 0 };

/** Point à `depth` m du plan de la porte (côté `side`), décalé de `offset` le long du mur. */
const spot = (d: PlanDoor, side: number, depth: number, offset: number) =>
  new Vector3(d.x, d.y, d.z).addScaledVector(d.normal, side * depth).addScaledVector(d.dir, offset);

/** Départ : le plus loin possible en ligne droite devant la porte (un placard n'a que 50 cm de fond). */
function startOf(d: PlanDoor, side: number, offset: number): Vector3 {
  let best = spot(d, side, d.thickness / 2 + PLAYER_RADIUS + 0.004, offset);
  for (let depth = d.thickness / 2 + PLAYER_RADIUS + 0.004; depth <= MAX_START; depth += 0.05) {
    const p = spot(d, side, depth, offset);
    if (gauge(p.x, d.y, p.z) < PLAYER_RADIUS) break;
    best = p;
  }
  return best;
}

interface Crossing { passed: boolean; seconds: number; closest: number; closedAtStart: boolean }

function cross(d: PlanDoor, side: number, offset: number, { dt = 1 / 60, run = false } = {}): Crossing {
  doors.update(0, null);
  doors.closeAll({ instant: true });
  const closedAtStart = doors.list().every((other) => other.state === 'closed');
  const from = startOf(d, side, offset);
  walk.teleport(from.x, d.y, from.z);
  const heading = d.normal.clone().multiplyScalar(-side);
  const yaw = Math.atan2(-heading.x, -heading.z);
  const goal = d.thickness / 2 + PLAYER_RADIUS - 0.01;
  let closest = Number.POSITIVE_INFINITY;
  for (let t = 0; t < 4; t += dt) {
    walk.update(dt, { ...FORWARD, run }, yaw);
    doors.update(dt, walk.player);
    closest = Math.min(closest, gauge(walk.feet.x, walk.feet.y, walk.feet.z));
    const beyond = (walk.feet.x - d.x) * heading.x + (walk.feet.z - d.z) * heading.z;
    if (beyond >= goal) return { passed: true, seconds: t + dt, closest, closedAtStart };
  }
  return { passed: false, seconds: 4, closest, closedAtStart };
}

function crossAll(options?: { dt?: number; run?: boolean }) {
  return targets.flatMap((d) => SIDES.flatMap((side) => OFFSETS.map((offset) => ({ door: d.name, side, offset, ...cross(d, side, offset, options) }))));
}

describe('portes de la vraie maison', () => {
  test('les 17 portes du plan sont dans le .glb', () => {
    expect(targets).toHaveLength(17);
    expect([...doors.ids].sort()).toEqual(targets.map((d) => d.name).sort());
  });

  test('fermées, tous les battants sont dans le plan du mur (moins de 1°) et bouchent la baie', () => {
    doors.update(0, null);
    doors.closeAll({ instant: true });
    root.updateMatrixWorld(true);
    let worst = 0;
    for (const d of targets) {
      const leaves = [`door_${d.name}`, `door_${d.name}_2`].map((n) => root.getObjectByName(n)).filter((n) => n !== undefined);
      expect(leaves.length).toBeGreaterThan(0);
      for (const leaf of leaves) {
        const dir = new Vector3(1, 0, 0).transformDirection(leaf.matrixWorld);
        const degrees = (Math.asin(Math.min(1, dir.clone().cross(d.dir).length())) * 180) / Math.PI;
        worst = Math.max(worst, degrees);
        expect(degrees, d.name).toBeLessThan(1);
      }
      const { center, width } = doors.get(d.name)!;
      const shift = new Vector3(center.x - d.x, 0, center.z - d.z);
      expect(Math.abs(shift.dot(d.dir)), d.name).toBeLessThan(0.02);
      // Une porte extérieure est posée au nu intérieur du mur, pas dans son axe.
      expect(Math.abs(shift.dot(d.normal)), d.name).toBeLessThan(d.thickness / 2);
      // Un léger jour sous la porte, ou un revêtement de sol, relève le bas du battant de quelques millimètres.
      expect(Math.abs(center.y - d.y), d.name).toBeLessThan(0.02);
      expect(Math.abs(width - d.width), d.name).toBeLessThan(0.08);
    }
    report('portes : angle maximal battant fermé / mur (°)', worst.toFixed(4));
  });

  test('ouvertes, elles retrouvent la position du .glb', () => {
    doors.openAll({ instant: true });
    for (const d of targets) expect(doors.get(d.name)?.state).toBe('open');
    expect(doors.blockers()).toHaveLength(0);
    doors.closeAll({ instant: true });
  });

  test.each([
    ['en marchant, 60 images/s', {}],
    ['en courant, 60 images/s', { run: true }],
    ['en courant, 10 images/s', { run: true, dt: 0.1 }],
  ])('chaque porte se franchit dans les deux sens, départ fermée, 5 décalages : %s', (label, options) => {
    const all = crossAll(options);
    const failed = all.filter((c) => !c.passed).map((c) => `${c.door} côté ${c.side} décalage ${c.offset}`);
    const closest = Math.min(...all.map((c) => c.closest));
    report(`portes : franchies ${label}`, `${all.length - failed.length}/${all.length}, au plus près d'un mur ${closest.toFixed(3)} m, plus lente ${Math.max(...all.map((c) => c.seconds)).toFixed(2)} s`);
    expect(all.every((c) => c.closedAtStart)).toBe(true);
    expect(failed).toEqual([]);
    expect(all).toHaveLength(170);
    expect(closest).toBeGreaterThan(0.2);
  }, 60_000);
});
