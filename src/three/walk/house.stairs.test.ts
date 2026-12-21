/** Vraie maison : escalier, garde-corps et placard sous l'escalier. */
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { Mesh, Object3D } from 'three';
import { describe, expect, test } from 'vitest';
import type { Point2 } from '../../types';
import { enter, HOUSE_ID, loadHouse, loadPlan, report, seeded } from './__fixtures__/house';
import { slab } from './__fixtures__/shapes';
import { CollisionWorld } from './CollisionWorld';
import { PLAYER_RADIUS } from './constants';
import { WalkController } from './WalkController';

const FRAME = 1 / 60;
const FORWARD = { forward: 1, strafe: 0 };
const UPSTAIRS = 2.7;
/** Un revêtement de sol ajoute quelques millimètres à la hauteur du plan. */
const COVERING = 0.01;

const root = await loadHouse();
const plan = loadPlan();
const { doors, walk } = enter(root);
doors.setAuto(false);

/** Fiche source : elle seule donne le tracé des garde-corps de l'escalier (bords intérieur et extérieur des marches). */
const source = JSON.parse(readFileSync(resolve(import.meta.dirname, `../../../blender/plans/${HOUSE_ID}.json`), 'utf8'));
const stairs = source.levels[0].stairs[0] as { inner: Point2[]; outer: Point2[]; outerRailUpTo: number };
const walkline = plan.levels[0].stairs[0].walkline;

/** Oriente la caméra vers un point du plan. */
const yawTo = (x: number, planY: number) => Math.atan2(-(x - walk.feet.x), -(-planY - walk.feet.z));

/** Point de la polyligne à l'abscisse `s`, avec sa direction. */
function along(line: Point2[], s: number) {
  let rest = s;
  for (let i = 0; i < line.length - 1; i++) {
    const [a, b] = [line[i], line[i + 1]];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    const dir: Point2 = [(b[0] - a[0]) / length, (b[1] - a[1]) / length];
    if (rest <= length || i === line.length - 2) return { x: a[0] + dir[0] * rest, y: a[1] + dir[1] * rest, dir };
    rest -= length;
  }
  throw new Error('polyligne vide');
}
const lengthOf = (line: Point2[]) => line.slice(1).reduce((sum, p, i) => sum + Math.hypot(p[0] - line[i][0], p[1] - line[i][1]), 0);

function nearestParam(line: Point2[], x: number, y: number): number {
  let best = 0, gap = Number.POSITIVE_INFINITY;
  for (let s = 0; s <= lengthOf(line); s += 0.02) {
    const p = along(line, s);
    const d = Math.hypot(p.x - x, p.y - y);
    if (d < gap) [best, gap] = [s, d];
  }
  return best;
}

/** Suit la ligne de foulée comme un visiteur : regard 35 cm devant, avec un écart latéral qui varie. */
function follow(line: Point2[], random: () => number, run: boolean) {
  const [phase, rate, size] = [random() * 6.28, 2 + random() * 5, 0.05 + random() * 0.13];
  const total = lengthOf(line);
  let jump = 0, eye = walk.eyeY, seconds = 0, lag = 0;
  for (; seconds < 15; seconds += FRAME) {
    const s = nearestParam(line, walk.feet.x, -walk.feet.z);
    if (s > total - 0.1) return { arrived: true, jump, seconds, lag };
    const target = along(line, Math.min(total, s + 0.35));
    const side = Math.sin(phase + seconds * rate) * size;
    walk.update(FRAME, { ...FORWARD, run }, yawTo(target.x - target.dir[1] * side, target.y + target.dir[0] * side));
    doors.update(FRAME, walk.player);
    jump = Math.max(jump, Math.abs(walk.eyeY - eye));
    lag = Math.max(lag, Math.abs(walk.eyeY - 1.62 - walk.feet.y));
    eye = walk.eyeY;
  }
  return { arrived: false, jump, seconds, lag };
}

describe('escalier', () => {
  const first = walkline[0], last = walkline[walkline.length - 1];
  const up: Point2[] = [[first[0] - 0.6, first[1]], ...walkline, [last[0] - 0.7, last[1]]];
  const down = [...up].reverse();

  test.each([['en marchant', false], ['en courant', true]])('20 montées et 20 descentes sur 20, caméra sans saccade : %s', (label, run) => {
    const random = seeded(2712);
    const runs = Array.from({ length: 20 }, () => {
      walk.teleport(up[0][0], 0, -(up[0][1] + (random() - 0.5) * 0.3));
      expect(walk.feet.y).toBeLessThan(COVERING);
      const climb = { ...follow(up, random, run), top: walk.feet.y };
      walk.teleport(down[0][0], UPSTAIRS, -(down[0][1] + (random() - 0.5) * 0.3));
      expect(Math.abs(walk.feet.y - UPSTAIRS)).toBeLessThan(COVERING);
      const descent = { ...follow(down, random, run), bottom: walk.feet.y };
      return { climb, descent };
    });
    const arrived = runs.filter((r) => r.climb.arrived && Math.abs(r.climb.top - UPSTAIRS) < COVERING).length;
    const descended = runs.filter((r) => r.descent.arrived && Math.abs(r.descent.bottom) < COVERING).length;
    const all = runs.flatMap((r) => [r.climb, r.descent]);
    const jump = Math.max(...all.map((r) => r.jump));
    report(`escalier ${label}`, `montées ${arrived}/20, descentes ${descended}/20, eyeY au plus ${(jump * 100).toFixed(2)} cm par image, retard caméra au plus ${(Math.max(...all.map((r) => r.lag)) * 100).toFixed(0)} cm, durée ${Math.min(...all.map((r) => r.seconds)).toFixed(1)} à ${Math.max(...all.map((r) => r.seconds)).toFixed(1)} s`);
    expect(arrived).toBe(20);
    expect(descended).toBe(20);
    expect(jump).toBeLessThanOrEqual(0.03);
  }, 60_000);

  test("depuis le placard sous l'escalier, impossible de monter", () => {
    const random = seeded(7);
    let highest = 0;
    const seen = { minX: 9, maxX: -9, minY: 9, maxY: -9 };
    walk.teleport(1.4, 0, -0.1);
    expect(walk.feet.y).toBeLessThan(COVERING);
    for (let push = 0; push < 120; push++) {
      // 16 directions depuis le centre, puis au hasard depuis l'endroit où l'on est arrivé.
      if (push < 16) walk.teleport(1.4, 0, -0.1);
      const yaw = push < 16 ? (push / 16) * Math.PI * 2 : random() * Math.PI * 2;
      for (let t = 0; t < (push < 16 ? 3 : 1); t += FRAME) {
        walk.update(FRAME, { ...FORWARD, run: push % 3 === 0 }, yaw);
        highest = Math.max(highest, walk.feet.y);
        const [x, y] = [walk.feet.x, -walk.feet.z];
        Object.assign(seen, { minX: Math.min(seen.minX, x), maxX: Math.max(seen.maxX, x), minY: Math.min(seen.minY, y), maxY: Math.max(seen.maxY, y) });
      }
    }
    report('placard sous escalier', `hauteur maximale atteinte ${highest.toFixed(3)} m, zone x ${seen.minX.toFixed(2)}..${seen.maxX.toFixed(2)}, y ${seen.minY.toFixed(2)}..${seen.maxY.toFixed(2)}`);
    expect(highest).toBeLessThan(COVERING);
    // On reste dans le placard : entre la rampe intérieure, le mur de la cuisine et ses deux cloisons.
    expect(seen.minY).toBeGreaterThan(-0.38);
    expect(seen.maxY).toBeLessThan(0.535);
    expect(seen.minX).toBeGreaterThan(0.43);
    expect(seen.maxX).toBeLessThan(2.41);
  }, 60_000);
});

interface Rail { name: string; from: Point2; to: Point2; /** Hauteur du bas du garde-corps à l'abscisse u (0..1). */ base: number }

const POINTS = 10;

/** Le joueur touche la rampe : son rayon, plus la demi-largeur de la main courante. */
const CONTACT = PLAYER_RADIUS + 0.05;

/**
 * Pousse le joueur 3 s contre un garde-corps depuis l'endroit où il est. `crossed` : il a changé de côté, dans la
 * longueur du garde-corps, alors que celui-ci est à hauteur du corps. `touched` : il est bien allé jusqu'à la rampe.
 */
function pushInto(player: WalkController, rail: Rail, heading: Point2, level: (feet: number) => boolean) {
  const L = Math.hypot(rail.to[0] - rail.from[0], rail.to[1] - rail.from[1]);
  const dir: Point2 = [(rail.to[0] - rail.from[0]) / L, (rail.to[1] - rail.from[1]) / L];
  const local = () => {
    const [x, y] = [player.feet.x - rail.from[0], -player.feet.z - rail.from[1]];
    return { u: x * dir[0] + y * dir[1], side: -x * dir[1] + y * dir[0] };
  };
  const yaw = Math.atan2(-heading[0], heading[1]);
  let before = local();
  let touched = false;
  for (let t = 0; t < 3; t += FRAME) {
    player.update(FRAME, FORWARD, yaw);
    const now = local();
    const isAlong = now.u > 0 && now.u < L;
    if (Math.sign(now.side) !== Math.sign(before.side) && isAlong && level(player.feet.y)) return { crossed: true, touched: true };
    touched ||= isAlong && Math.abs(now.side) < CONTACT;
    before = now;
  }
  return { crossed: false, touched };
}

describe('garde-corps', () => {
  const landing = plan.levels[1].railings;
  const bodyMeets = (base: number) => (feet: number) => feet + 1.7 > base && feet < base + 0.95;

  // Côté trémie, on ne tient debout que par endroits : le test suivant pousse, lui, en 10 points de chaque côté.
  test.each(landing.map((r) => [r.name, r] as const))('%s : 10 points poussés 3 s depuis le palier, et depuis la trémie là où on tient debout : 0 traversée', (name, rail) => {
    const L = Math.hypot(rail.to[0] - rail.from[0], rail.to[1] - rail.from[1]);
    const normal: Point2 = [-(rail.to[1] - rail.from[1]) / L, (rail.to[0] - rail.from[0]) / L];
    let tried = 0, crossed = 0, touched = 0;
    for (let i = 0; i < POINTS; i++) for (const side of [1, -1]) for (const slant of [0, 0.5, -0.5]) {
      const u = (i + 0.5) / POINTS;
      const [x, y] = [rail.from[0] + (rail.to[0] - rail.from[0]) * u, rail.from[1] + (rail.to[1] - rail.from[1]) * u];
      walk.teleport(x + normal[0] * side * 0.4, UPSTAIRS, -(y + normal[1] * side * 0.4));
      const started = (walk.feet.x - x) * normal[0] + (-walk.feet.z - y) * normal[1];
      if (Math.sign(started) !== side) continue;
      tried++;
      const heading: Point2 = [-normal[0] * side + normal[1] * slant, -normal[1] * side - normal[0] * slant];
      const push = pushInto(walk, { ...rail, base: UPSTAIRS }, heading, bodyMeets(UPSTAIRS));
      if (push.crossed) crossed++;
      if (push.touched) touched++;
    }
    report(`garde-corps ${name}`, `${crossed} traversée(s) sur ${tried} poussées, dont ${touched} jusqu'à la rampe`);
    expect(crossed).toBe(0);
    // Presque toutes celles du palier : en biais près d'un bout, on glisse au-delà. Côté trémie, le vide arrête souvent avant.
    expect(touched).toBeGreaterThanOrEqual(POINTS * 2.5);
  }, 60_000);

  test.each(landing.map((r) => [r.name, r] as const))('%s seul, avec un plancher des deux côtés : 0 traversée', (name, rail) => {
    const node = root.getObjectByName(`railing_${name}`) as Object3D;
    const world = new CollisionWorld();
    node.traverse((o) => { if (o instanceof Mesh) world.addMesh(o); });
    world.addMesh(slab([-10, 10], [-10, 10], UPSTAIRS));
    world.build();
    const player = new WalkController({ world });
    const L = Math.hypot(rail.to[0] - rail.from[0], rail.to[1] - rail.from[1]);
    const normal: Point2 = [-(rail.to[1] - rail.from[1]) / L, (rail.to[0] - rail.from[0]) / L];
    let crossed = 0, touched = 0;
    for (let i = 0; i < POINTS; i++) for (const side of [1, -1]) {
      const u = (i + 0.5) / POINTS;
      const [x, y] = [rail.from[0] + (rail.to[0] - rail.from[0]) * u, rail.from[1] + (rail.to[1] - rail.from[1]) * u];
      player.teleport(x + normal[0] * side * 0.7, UPSTAIRS, -(y + normal[1] * side * 0.7));
      const push = pushInto(player, { ...rail, base: UPSTAIRS }, [-normal[0] * side, -normal[1] * side], () => true);
      if (push.crossed) crossed++;
      if (push.touched) touched++;
    }
    report(`garde-corps ${name} isolé`, `${crossed} traversée(s) sur ${POINTS * 2} poussées, dont ${touched} jusqu'à la rampe`);
    expect(crossed).toBe(0);
    expect(touched).toBe(POINTS * 2);
  }, 60_000);

  /** Balustrade de l'escalier : [nom, début, fin, y de départ de part et d'autre, hauteur visée]. */
  const [innerA, innerB, innerC, innerD] = stairs.inner;
  const [outerA] = stairs.outer;
  const outerB: Point2 = [outerA[0] + stairs.outerRailUpTo, outerA[1]];
  const flight1 = walkline[0][1], flight2 = walkline[2][1];
  test.each([
    ['rampe intérieure, 1re volée, depuis les marches', innerA, innerB, flight1, 1],
    ['rampe intérieure, 1re volée, depuis le placard', innerA, innerB, 0.1, 0],
    ['rampe intérieure, 2e volée, depuis les marches', innerD, innerC, flight2, 2.4],
    ['rampe extérieure, depuis les marches', outerA, outerB, flight1, 1],
    ['rampe extérieure, depuis le vestibule', outerA, [1.5, outerA[1]] as Point2, -1.75, 0],
  ] as const)('escalier, %s : 0 traversée', (name, from, to, startY, height) => {
    let tried = 0, crossed = 0, touched = 0;
    for (let i = 0; i < POINTS; i++) for (const slant of [0, 0.5, -0.5]) {
      const x = from[0] + ((to[0] - from[0]) * (i + 0.5)) / POINTS;
      walk.teleport(x, height, -startY);
      const side = Math.sign(startY - from[1]);
      if (Math.abs(walk.feet.x - x) > 0.4 || Math.sign(-walk.feet.z - from[1]) !== side) continue;
      tried++;
      const push = pushInto(walk, { name, from, to, base: 0 }, [slant, -side], () => true);
      if (push.crossed) crossed++;
      if (push.touched) touched++;
    }
    report(`escalier, ${name}`, `${crossed} traversée(s) sur ${tried} poussées, dont ${touched} jusqu'à la rampe`);
    expect(crossed).toBe(0);
    expect(touched).toBeGreaterThanOrEqual(POINTS * 2);
  }, 60_000);
});
