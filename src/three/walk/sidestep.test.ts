/** Contourner un petit meuble : le visiteur regarde devant lui, il ne voit pas le tabouret qui l'arrête. */
import { describe, expect, test } from 'vitest';
import { box, slab, worldOf } from './__fixtures__/shapes';
import { enter, loadHouse, loadPlan, planDoors, realFurniture } from './__fixtures__/house';
import { PLAYER_RADIUS } from './constants';
import type { Obstacle } from './types';
import { WalkController } from './WalkController';

const FRAME = 1 / 60;
const PLAIN = slab([-20, 20], [-20, 20]);
/** Meuble de `width` sur `depth` (m), centré en (x, z). Le visiteur part de (0, 0) vers -Z. */
const piece = (x: number, z: number, width: number, depth: number, change: Partial<Obstacle> = {}): Obstacle =>
  ({ x, z, halfX: width / 2, halfZ: depth / 2, rot: 0, minY: 0, maxY: 0.7, ...change });

function walk(obstacles: Obstacle[], { walls = [], seconds = 3, yaw = 0, at = [0, 0] }: { walls?: ReturnType<typeof box>[]; seconds?: number; yaw?: number; at?: [number, number] } = {}) {
  const walker = new WalkController({ world: worldOf(PLAIN, ...walls), obstacles: () => obstacles });
  walker.teleport(at[0], 0, at[1]);
  const path = [{ x: walker.feet.x, z: walker.feet.z }];
  for (let t = 0; t < seconds; t += FRAME) {
    walker.update(FRAME, { forward: 1, strafe: 0 }, yaw);
    path.push({ x: walker.feet.x, z: walker.feet.z });
  }
  return { path, end: path[path.length - 1] };
}

function gap({ x, z, halfX, halfZ, rot }: Obstacle, p: { x: number; z: number }): number {
  const [dx, dz, cos, sin] = [p.x - x, p.z - z, Math.cos(rot), Math.sin(rot)];
  return Math.hypot(Math.max(0, Math.abs(dx * cos - dz * sin) - halfX), Math.max(0, Math.abs(dx * sin + dz * cos) - halfZ));
}

describe('un petit meuble en plein sur le chemin', () => {
  test.each([0, 0.05, -0.05, 0.15, -0.2])('un tabouret pris de face (décalé de %f m) : on passe à côté sans le toucher', (offset) => {
    const stool = piece(offset, -2, 0.37, 0.37);
    const { path, end } = walk([stool], { seconds: 4 });
    expect(end.z).toBeLessThan(-4);
    expect(Math.abs(end.x)).toBeLessThan(0.65);
    for (const p of path) expect(gap(stool, p)).toBeGreaterThan(PLAYER_RADIUS - 0.005);
  });

  test('deux tabourets l’un derrière l’autre, comme devant l’îlot : on longe les deux', () => {
    const stools = [piece(0.02, -2, 0.37, 0.37), piece(0.02, -2.42, 0.37, 0.37)];
    expect(walk(stools, { seconds: 4 }).end.z).toBeLessThan(-4);
  });

  test('une chaise de travers, abordée en biais', () => {
    const yaw = -0.6, chair = piece(Math.sin(-yaw) * 2, -Math.cos(yaw) * 2, 0.5, 0.55, { rot: 0.4 });
    const { end } = walk([chair], { seconds: 4, yaw });
    expect(Math.hypot(end.x, end.z)).toBeGreaterThan(4);
  });

  test('un mur d’un côté : on passe de l’autre, même si c’est plus long', () => {
    const wall = box([0.35, 0.45], [0, 2.5], [-6, 2]);
    const { end } = walk([piece(0.08, -2, 0.4, 0.4)], { walls: [wall], seconds: 4 });
    expect(end.z).toBeLessThan(-4);
    expect(end.x).toBeLessThan(-0.2);
  });

  test('on glisse sans à-coups : la vitesse ne tombe jamais longtemps à zéro et ne dépasse jamais celle de la marche', () => {
    const { path } = walk([piece(0, -2, 0.37, 0.37)], { seconds: 3 });
    const speeds = path.slice(1).map((p, i) => Math.hypot(p.x - path[i].x, p.z - path[i].z) / FRAME).slice(20);
    expect(Math.min(...speeds)).toBeGreaterThan(0.5);
    expect(Math.max(...speeds)).toBeLessThan(1.95);
  });
});

describe('ce qui ne se contourne pas arrête comme avant', () => {
  const stays = (obstacles: Obstacle[], options = {}) => {
    const { path, end } = walk(obstacles, { seconds: 4, ...options });
    expect(Math.max(...path.map((p) => Math.abs(p.x)))).toBeLessThan(0.02);
    return end.z;
  };

  test('un canapé pris au milieu', () => {
    expect(stays([piece(0, -2, 2.2, 0.9)])).toBeCloseTo(-1.55 + PLAYER_RADIUS, 2);
  });

  test('une commode contre un mur : on s’approche pour la regarder, on ne glisse pas dans l’angle', () => {
    expect(stays([piece(0, -2, 0.8, 0.4)], { walls: [box([-5, 5], [0, 2.5], [-2.3, -2.2])] })).toBeCloseTo(-1.8 + PLAYER_RADIUS, 2);
  });

  test('une chaise rangée contre une table', () => {
    expect(stays([piece(0, -2, 0.45, 0.5), piece(0, -2.6, 1.6, 0.9)])).toBeCloseTo(-1.75 + PLAYER_RADIUS, 2);
  });

  test('un tabouret qui bouche un couloir étroit : ni passage, ni tremblement', () => {
    const walls = [box([0.45, 0.55], [0, 2.5], [-6, 2]), box([-0.55, -0.45], [0, 2.5], [-6, 2])];
    const { path } = walk([piece(0, -2, 0.4, 0.4)], { walls, seconds: 4 });
    const late = path.slice(-60);
    expect(Math.max(...late.map((p) => p.x)) - Math.min(...late.map((p) => p.x))).toBeLessThan(0.002);
    expect(late[0].z).toBeGreaterThan(-1.8 + PLAYER_RADIUS - 0.01);
  });
});

describe('vraie maison meublée', async () => {
  const root = await loadHouse(), plan = loadPlan();
  const doors = planDoors(plan);
  const at = (name: string) => doors.find((d) => d.name === name)!;
  const furniture = realFurniture();

  test('de la porte d’entrée au jardin, tout droit : les tabourets de la cuisine n’arrêtent pas', () => {
    const { walk: walker, doors: leaves } = enter(root, () => furniture);
    const front = at('entree'), garden = at('cuisine_jardin');
    walker.teleport(front.x, 0, front.z - 0.8);
    for (let t = 0; t < 9 && walker.feet.z > garden.z - 0.6; t += FRAME) {
      walker.update(FRAME, { forward: 1, strafe: 0 }, 0);
      leaves.update(FRAME, walker.player);
    }
    expect(walker.feet.z).toBeLessThan(garden.z - 0.5);
  });
});
