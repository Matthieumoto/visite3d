import { describe, expect, test } from 'vitest';
import { boxPlan, placed } from './__fixtures__/boxPlan';
import type { Body } from './bodies';
import { levelSpace } from './level';
import { isFree, type Scene } from './placement';
import { slideTo } from './slide';

const space = levelSpace(boxPlan(), 0);
const sceneOf = (...others: Body[]): Scene => ({ space, others });
const place = (body: Body | null) => body && [body.pose.x, body.pose.y, body.pose.z].map((v) => Math.round(v * 100) / 100);

describe('amener un objet à un endroit précis', () => {
  const chest = placed('coffre', [0.8, 0.5, 0.5], [1, 1.5]);

  test('place libre : exactement là', () => {
    expect(place(slideTo(sceneOf(), chest, 2.31, 1.77))).toEqual([2.31, 1.77, 0]);
  });

  test('derrière un mur : il s’arrête avant', () => {
    const stopped = slideTo(sceneOf(), chest, 6, 0.4)!;
    expect(stopped.pose.x).toBeLessThan(4);
    expect(isFree(sceneOf(), stopped)).toBe(true);
  });

  test('un autre meuble : il peut passer de l’autre côté, jamais s’arrêter dedans', () => {
    const scene = sceneOf(placed('armoire', [0.6, 2, 1], [2.5, 1.5]));
    expect(place(slideTo(scene, chest, 3.4, 1.5))).toEqual([3.4, 1.5, 0]);
    const touching = slideTo(scene, chest, 2.4, 1.5)!;
    expect(isFree(scene, touching)).toBe(true);
    expect(touching.pose.x).toBeLessThan(2.2 - 0.38 + 0.01);
  });

  test('un tapis passe sous les meubles', () => {
    const rug = placed('tapis', [1, 0.01, 0.6], [1, 1.5], { mount: 'rug', slot: 'rug' });
    expect(place(slideTo(sceneOf(placed('table', [1, 0.7, 1], [2.5, 1.5])), rug, 2.5, 1.5))).toEqual([2.5, 1.5, 0]);
  });

  test('un cadre va sur le mur le plus proche du point, à la même hauteur ; sans mur connu il ne bouge pas', () => {
    const picture = placed('cadre', [0.6, 0.8, 0.03], [3.2, 2.98], { mount: 'wall', slot: 'wall_art' }, { z: 1.4 });
    const hung = slideTo(sceneOf(), picture, 0.3, 1.2)!;
    expect([place(hung), hung.pose.rot]).toEqual([[0.02, 1.2, 1.4], 90]);
    expect(slideTo({ space: null, others: [] }, picture, 0.3, 1.2)).toBeNull();
  });

  test('un cadre ne va pas sur un autre : il s’arrête à côté', () => {
    const picture = placed('cadre', [0.6, 0.8, 0.03], [3.2, 2.98], { mount: 'wall', slot: 'wall_art' }, { z: 1.4 });
    const mirror = placed('miroir', [0.6, 0.8, 0.03], [0.02, 1.2], { mount: 'wall', slot: 'mirror' }, { rot: 90, z: 1.4 });
    const beside = slideTo(sceneOf(mirror), picture, 0.3, 1.3)!;
    expect(isFree(sceneOf(mirror), beside)).toBe(true);
    expect(beside.pose.y).toBeCloseTo(1.8, 2);
  });

  test('un objet posé garde son étagère, change de meuble, ou descend par terre', () => {
    const shelf = placed('etagere', [1, 1.8, 0.4], [1, 1.5], { slot: 'shelf', surfaces: [0.4, 0.8, 1.2] });
    const table = placed('table', [1, 0.7, 1], [3, 1.5], { slot: 'dining_table' });
    const vase = placed('vase', [0.1, 0.2, 0.1], [0.8, 1.5], { mount: 'surface', slot: 'decor' }, { z: 0.4 });
    const scene = sceneOf(shelf, table);
    expect(place(slideTo(scene, vase, 1.3, 1.5))).toEqual([1.3, 1.5, 0.4]);
    expect(place(slideTo(scene, vase, 3.1, 1.6))).toEqual([3.1, 1.6, 0.7]);
    expect(place(slideTo(scene, vase, 2, 2.2))).toEqual([2, 2.2, 0]);
    // Un mur l'arrête comme les autres.
    expect(slideTo(scene, vase, 6, 0.4)!.pose.x).toBeLessThan(4);
  });
});
