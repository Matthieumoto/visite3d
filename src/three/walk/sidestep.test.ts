/** Contourner un petit meuble : le visiteur regarde devant lui, il ne voit pas le tabouret qui l'arrête. */
import type { Mesh } from 'three';
import { describe, expect, test } from 'vitest';
import { box, openStairs, slab, worldOf } from './__fixtures__/shapes';
import { PLAYER_RADIUS, WALK_SPEED } from './constants';
import type { Obstacle, WalkInput } from './types';
import { WalkController } from './WalkController';

const FRAME = 1 / 60;
const AHEAD: WalkInput = { forward: 1, strafe: 0 };
const PLAIN = slab([-20, 20], [-20, 20]);
/** Meuble de `width` sur `depth` (m), centré en (x, z). Le visiteur part de (0, 0) vers -Z. */
const piece = (x: number, z: number, width: number, depth: number, change: Partial<Obstacle> = {}): Obstacle =>
  ({ x, z, halfX: width / 2, halfZ: depth / 2, rot: 0, minY: 0, maxY: 0.7, ...change });
const stoolAt = (x: number, z: number, y = 0) => piece(x, z, 0.37, 0.37, { minY: y, maxY: y + 0.7 });

interface Stroll {
  walls?: Mesh[];
  ground?: Mesh[];
  /** Portes fermées. */
  doors?: Obstacle[];
  input?: WalkInput;
  seconds?: number;
  yaw?: number;
  at?: [number, number, number];
}

function walk(obstacles: Obstacle[], { walls = [], ground = [PLAIN], doors = [], input = AHEAD, seconds = 3, yaw = 0, at = [0, 0, 0] }: Stroll = {}) {
  const walker = new WalkController({ world: worldOf(...ground, ...walls), obstacles: () => obstacles, doors: { blockers: () => doors } });
  walker.teleport(...at);
  const path = [{ x: walker.feet.x, y: walker.feet.y, z: walker.feet.z }];
  for (let t = 0; t < seconds; t += FRAME) {
    walker.update(FRAME, input, yaw);
    path.push({ x: walker.feet.x, y: walker.feet.y, z: walker.feet.z });
  }
  return { path, end: path[path.length - 1] };
}

function gap({ x, z, halfX, halfZ, rot }: Obstacle, p: { x: number; z: number }): number {
  const [dx, dz, cos, sin] = [p.x - x, p.z - z, Math.cos(rot), Math.sin(rot)];
  return Math.hypot(Math.max(0, Math.abs(dx * cos - dz * sin) - halfX), Math.max(0, Math.abs(dx * sin + dz * cos) - halfZ));
}

/** Allure à chaque image (m/s), une fois lancé. */
const speedsOf = (path: { x: number; z: number }[]): number[] =>
  path.slice(1).map((p, i) => Math.hypot(p.x - path[i].x, p.z - path[i].z) / FRAME).slice(20);

/** Marche tout droit vers -Z sans jamais s'écarter ; rend l'endroit où l'on s'arrête. */
function stays(obstacles: Obstacle[], options: Stroll = {}): number {
  const { path, end } = walk(obstacles, { seconds: 4, ...options });
  expect(Math.max(...path.map((p) => Math.abs(p.x)))).toBeLessThan(0.02);
  return end.z;
}

describe('un petit meuble en plein sur le chemin', () => {
  test.each([0, 0.05, -0.05, 0.15, -0.2])('un tabouret pris de face (décalé de %f m) : on passe à côté sans le toucher', (offset) => {
    const stool = stoolAt(offset, -2);
    const { path, end } = walk([stool], { seconds: 4 });
    expect(end.z).toBeLessThan(-4);
    expect(Math.abs(end.x)).toBeLessThan(0.65);
    for (const p of path) expect(gap(stool, p)).toBeGreaterThan(PLAYER_RADIUS - 0.005);
  });

  // À la souris, on n'avance jamais pile dans l'axe : à 6° près, le second tabouret arrêtait encore.
  test.each([0, 0.1, -0.1, 0.2, -0.2])('deux tabourets au bout de l’îlot, à %f rad de leur axe : on longe les deux', (yaw) => {
    const island = piece(1.2, -2.2, 1.7, 1, { maxY: 0.9 });
    expect(walk([stoolAt(0.02, -2), stoolAt(0.02, -2.42), island], { seconds: 4, yaw }).end.z).toBeLessThan(-4);
  });

  test('une chaise de travers, abordée en biais', () => {
    const yaw = -0.6, chair = piece(Math.sin(-yaw) * 2, -Math.cos(yaw) * 2, 0.5, 0.55, { rot: 0.4 });
    const { end } = walk([chair], { seconds: 4, yaw });
    expect(Math.hypot(end.x, end.z)).toBeGreaterThan(4);
  });

  // Contre une face à peine tournée, on glissait de quelques centimètres par seconde : c'est rester planté.
  test.each([0.03, -0.03, 0.1])('une chaise à peine tournée (%f rad), déjà contre soi : on repart aussitôt', (rot) => {
    const chair = piece(0, -0.5, 0.5, 0.5, { rot });
    expect(walk([chair], { seconds: 1.3, at: [Math.sign(rot) * 0.1, 0, 0] }).end.z).toBeLessThan(-1);
  });

  test('un mur d’un côté : on passe de l’autre, même si c’est plus long', () => {
    const wall = box([0.35, 0.45], [0, 2.5], [-6, 2]);
    const { end } = walk([piece(0.08, -2, 0.4, 0.4)], { walls: [wall], seconds: 4 });
    expect(end.z).toBeLessThan(-4);
    expect(end.x).toBeLessThan(-0.2);
  });

  // On suit rarement un mur bien droit : poussé contre lui à quelques degrés près, on glisse jusqu'au carton.
  test.each([0, 0.05, 0.1, 0.15])('un carton contre le mur que l’on longe (à %f rad près) : on en fait le tour', (yaw) => {
    const wall = box([-0.5, -0.4], [0, 2.5], [-8, 2]);
    expect(walk([piece(-0.17, -2, 0.46, 0.62)], { walls: [wall], yaw, seconds: 4 }).end.z).toBeLessThan(-4);
  });

  test('on glisse sans à-coups : la vitesse ne tombe jamais longtemps à zéro et ne dépasse jamais celle de la marche', () => {
    const speeds = speedsOf(walk([stoolAt(0, -2)], { seconds: 3 }).path);
    expect(Math.min(...speeds)).toBeGreaterThan(0.5);
    expect(Math.max(...speeds)).toBeLessThan(1.95);
  });

  test('joystick à moitié poussé : on passe aussi, à la même allure réduite', () => {
    const { path, end } = walk([stoolAt(0, -1.5)], { seconds: 4, input: { forward: 0.5, strafe: 0 } });
    expect(end.z).toBeLessThan(-3);
    expect(Math.min(...speedsOf(path))).toBeGreaterThan(0.25);
    expect(Math.max(...speedsOf(path))).toBeLessThan(WALK_SPEED / 2 + 0.01);
  });

  test('en courant aussi', () => {
    expect(walk([stoolAt(0, -3)], { seconds: 3, input: { ...AHEAD, run: true } }).end.z).toBeLessThan(-8);
  });

  test.each([
    ['en biais', { forward: 1, strafe: 1 }, Math.SQRT1_2, -Math.SQRT1_2],
    ['de côté', { forward: 0, strafe: -1 }, -1, 0],
    ['à reculons', { forward: -1, strafe: 0 }, 0, 1],
  ])('%s : c’est la marche qui compte, pas le regard', (_, input, x, z) => {
    const { end } = walk([stoolAt(x * 2, z * 2)], { seconds: 4, input });
    expect(end.x * x + end.z * z).toBeGreaterThan(5);
  });
});

describe('ce qui ne se contourne pas arrête comme avant', () => {
  test('un canapé pris au milieu', () => {
    expect(stays([piece(0, -2, 2.2, 0.9)])).toBeCloseTo(-1.55 + PLAYER_RADIUS, 2);
  });

  test('une commode contre un mur : on s’approche pour la regarder, on ne glisse pas dans l’angle', () => {
    expect(stays([piece(0, -2, 0.8, 0.4)], { walls: [box([-5, 5], [0, 2.5], [-2.3, -2.2])] })).toBeCloseTo(-1.8 + PLAYER_RADIUS, 2);
  });

  test('une chaise rangée contre une table', () => {
    expect(stays([piece(0, -2, 0.45, 0.5), piece(0, -2.6, 1.6, 0.9)])).toBeCloseTo(-1.75 + PLAYER_RADIUS, 2);
  });

  test('une porte fermée : elle s’ouvre, elle ne se contourne pas', () => {
    expect(stays([], { doors: [piece(0, -2, 0.7, 0.04, { maxY: 2.1 })] })).toBeCloseTo(-1.98 + PLAYER_RADIUS, 2);
  });

  // Palier de la vraie maison : on touche d'abord le montant, qui guide dans la porte ; la sellette est derrière lui.
  test('une sellette à côté d’une porte prise en biais ne détourne pas de la porte', () => {
    const jambs = [box([-3, -0.545], [0, 2.5], [-0.73, -0.59]), box([0.255, 3], [0, 2.5], [-0.73, -0.59])];
    const { end } = walk([piece(-0.83, -0.43, 0.3, 0.3)], { walls: jambs, at: [0.26, 0, -0.33], yaw: 1, seconds: 2 });
    expect(end.z).toBeLessThan(-1);
  });

  // Le long d'un mur regardé de biais, passer devant le carton ferait partir presque en arrière de ce que l'on vise.
  test.each([0.3, 0.5, 0.8, 1])('un carton dans l’angle d’un mur, à %f rad du mur : on s’arrête plutôt que de reculer', (yaw) => {
    const wall = box([-0.5, -0.4], [0, 2.5], [-6, 2]);
    const { path } = walk([piece(-0.17, -2, 0.46, 0.62)], { walls: [wall], yaw, seconds: 4 });
    const reached = path.map((p) => -p.x * Math.sin(yaw) - p.z * Math.cos(yaw));
    const recoils = reached.map((at, i) => Math.max(...reached.slice(0, i)) - at);
    expect(Math.max(...recoils)).toBeLessThan(0.02);
  });

  test('un tabouret qui bouche un couloir étroit : ni passage, ni tremblement', () => {
    const walls = [box([0.45, 0.55], [0, 2.5], [-6, 2]), box([-0.55, -0.45], [0, 2.5], [-6, 2])];
    const { path } = walk([piece(0, -2, 0.4, 0.4)], { walls, seconds: 4 });
    const late = path.slice(-60);
    expect(Math.max(...late.map((p) => p.x)) - Math.min(...late.map((p) => p.x))).toBeLessThan(0.002);
    expect(late[0].z).toBeGreaterThan(-1.8 + PLAYER_RADIUS - 0.01);
  });

  test('un meuble accroché plus haut que la tête ne dévie personne', () => {
    expect(stays([piece(0, -2, 0.4, 0.4, { minY: 2.2, maxY: 2.6 })])).toBeLessThan(-7);
  });
});

describe('au bord du vide', () => {
  const bridge = (left: number, right: number): Stroll => ({ ground: [slab([left, right], [-20, 1])] });

  test('le vide des deux côtés : on s’arrête devant, sans tanguer', () => {
    expect(stays([stoolAt(0, -2)], bridge(-0.3, 0.3))).toBeCloseTo(-1.815 + PLAYER_RADIUS, 2);
  });

  test('le vide du côté le plus court : on passe de l’autre', () => {
    const { path, end } = walk([stoolAt(0.1, -2)], { ...bridge(-0.2, 3), seconds: 4 });
    expect(Math.min(...path.map((p) => p.x))).toBeGreaterThan(-0.02);
    expect(end.z).toBeLessThan(-4);
  });

  test.each([1, 4])('en haut d’un escalier de %d m de large, qu’on longe : on passe côté palier', (width) => {
    // Palier à 2,70 m, bordé par l'escalier en z = -3,92 ; le côté le plus court est au-dessus des marches.
    const { path, end } = walk([stoolAt(0, -4.2, 2.7)], {
      ground: openStairs(15, 0.18, 0.28, width), at: [-1.5, 2.7, -4.12], yaw: -Math.PI / 2, seconds: 2,
    });
    expect(end.x).toBeGreaterThan(1);
    expect(Math.min(...path.map((p) => p.y))).toBeCloseTo(2.7, 5);
  });
});
