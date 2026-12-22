/** Sur une baignoire, on pose un pont en travers, et rien d'autre : une bougie flotterait au-dessus de l'eau. */
import { describe, expect, test } from 'vitest';
import type { Point2 } from '../types';
import { boxPlan, placed } from './__fixtures__/boxPlan';
import { realCatalog } from './__fixtures__/realData';
import { bodyAt, bridges, shapeOf, type Body } from './bodies';
import { dragged, grabAt, type Ray } from './drag';
import { levelSpace } from './level';
import type { Scene } from './placement';
import { slideTo } from './slide';
import { suggestPose } from './suggest';

const RIM = 0.58;
const space = levelSpace(boxPlan(), 0)!;
const scene = (...others: Body[]): Scene => ({ space, others });
const bath = (rot = 0) => placed('bain', [1.7, 1, 0.86], [2, 1.5], { slot: 'bathtub', category: 'bathroom', surfaces: [RIM] }, { rot });
const small = { mount: 'surface', category: 'bathroom' } as const;
const tray = (at: Point2 = [1, 2.6]) => placed('pont', [0.75, 0.19, 0.21], at, { ...small, slot: 'bath_accessory', surfaces: [0.02] });
const candle = (at: Point2 = [1, 2.6]) => placed('bougie', [0.1, 0.1, 0.1], at, { ...small, slot: 'decor' });

/** On saisit l'objet et on vise ce point, d'en haut. */
function dropOn(where: Scene, body: Body, target: [number, number, number]): Body {
  const eye: [number, number, number] = [3, -4, 9];
  const look = (to: readonly number[]): Ray => {
    const d = to.map((v, i) => v - eye[i]), length = Math.hypot(...d);
    return { o: eye, d: d.map((v) => v / length) as [number, number, number] };
  };
  const hold = grabAt(body, look([body.pose.x, body.pose.y, body.pose.z]));
  return dragged(where, body, look(target), hold)!.body;
}

describe('sur le bord d’une baignoire', () => {
  test.each([0, 90, 180])('le pont se propose en travers, côté dossier (baignoire tournée de %i°)', (rot) => {
    const tub = bath(rot), pose = suggestPose(scene(tub), tray(), [2, 1.5])!;
    expect([pose.z, Math.abs(Math.round(pose.rot - rot)) % 180]).toEqual([RIM, 90]);
    const c = Math.cos((rot * Math.PI) / 180), s = Math.sin((rot * Math.PI) / 180), [dx, dy] = [pose.x - 2, pose.y - 1.5];
    expect(dx * c + dy * s).toBeLessThan(0);
    expect(Math.abs(dy * c - dx * s)).toBeLessThan(0.06);
  });

  test('glissé dessus, il se met en travers ; ramené par terre, il garde ce sens', () => {
    const on = dropOn(scene(bath()), tray(), [1.6, 1.4, RIM]);
    expect([on.pose.z, Math.abs(on.pose.rot)]).toEqual([RIM, 90]);
    expect(Math.abs(on.pose.y - 1.5)).toBeLessThan(0.06);
    expect(Math.abs(dropOn(scene(bath()), on, [3.4, 0.6, 0]).pose.rot)).toBe(90);
  });

  test('une bougie n’y tient pas, ni proposée ni glissée', () => {
    expect(suggestPose(scene(bath()), candle(), [2, 1.5])!.z).toBe(0);
    expect(dropOn(scene(bath()), candle(), [2, 1.5, RIM]).pose.z).toBeLessThan(0.05);
    const table = placed('table', [1.2, 0.75, 0.8], [3.2, 0.6], { slot: 'dining_table', surfaces: [0.75] });
    expect(suggestPose(scene(bath(), table), candle(), [2, 1.5])!.z).toBe(0.75);
  });

  test.each([0.75, RIM + 0.02, RIM])('aux flèches, une bougie venue de %f m ne s’arrête pas sur le bord ; un pont, si', (z) => {
    const from = (body: Body) => bodyAt(body, { ...body.pose, z });
    expect(slideTo(scene(bath()), from(candle()), 2, 1.5)!.pose.z).toBe(0);
    expect(slideTo(scene(bath()), from(tray()), 2, 1.5)!.pose.z).toBe(RIM);
  });

  test('aux flèches, une tablette murale au-dessus de la baignoire garde la bougie', () => {
    const shelf = placed('tablette', [0.8, 0.04, 0.3], [2, 1.5], { slot: 'shelf', mount: 'wall', surfaces: [0.04] }, { z: 1.4 });
    const held = bodyAt(candle(), { ...candle().pose, z: 1.44 });
    expect(slideTo(scene(bath(), shelf), held, 2, 1.5)!.pose.z).toBeCloseTo(1.44);
  });

  test('vrai catalogue : le pont va sur toutes les baignoires à bord libre, et lui seul', () => {
    const items = realCatalog().items.filter((d) => !d.hidden);
    const tubs = items.filter((d) => d.slot === 'bathtub' && d.surfaces?.length);
    const fit = items.filter((d) => tubs.every((t) => bridges(shapeOf('p', 0, d), shapeOf('b', 0, t)))).map((d) => d.id);
    expect(tubs.length).toBeGreaterThan(2);
    expect(fit).toEqual(['plateau_baignoire']);
  });

  test('il n’est pas en travers d’une table', () => {
    const table = bodyAt(shapeOf('table', 0, realCatalog().items.find((d) => d.slot === 'dining_table')!), { x: 2, y: 1.5, rot: 0, z: 0 });
    expect(suggestPose(scene(table), tray(), [2, 1.5])!.rot).toBe(0);
  });
});
