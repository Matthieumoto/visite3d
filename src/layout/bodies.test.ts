import { describe, expect, test } from 'vitest';
import { fakeDef } from './__fixtures__/realData';
import { bodyAt, isWallBacked, mountOf, shapeOf, surfacesOf } from './bodies';

describe('mountOf', () => {
  test('un meuble sans précision se pose au sol', () => {
    expect(mountOf(fakeDef('a', { mount: undefined }))).toBe('floor');
    expect(mountOf(fakeDef('a', { mount: 'ceiling' }))).toBe('ceiling');
  });
});

describe('surfacesOf', () => {
  test('prend les plateaux du catalogue quand ils sont donnés, triés du plus bas au plus haut', () => {
    expect(surfacesOf(fakeDef('etagere', { slot: 'shelf', surfaces: [1.2, 0.4] }))).toEqual([0.4, 1.2]);
  });

  test('sans plateau déclaré : le dessus d’une table, l’assise d’un canapé ou d’un lit, rien pour une plante', () => {
    expect(surfacesOf(fakeDef('t', { slot: 'coffee_table', dimensions: [1, 0.4, 0.6] }))).toEqual([0.4]);
    expect(surfacesOf(fakeDef('s', { slot: 'sofa', dimensions: [2, 0.8, 0.9] }))).toEqual([0.4]);
    expect(surfacesOf(fakeDef('l', { slot: 'bed', dimensions: [1.4, 0.3, 2] }))).toEqual([0.3]);
    expect(surfacesOf(fakeDef('p', { slot: 'plant' }))).toEqual([]);
  });
});

describe('bodyAt', () => {
  test('la largeur suit X, la profondeur suit Y, et la rotation les échange à 90°', () => {
    const shape = shapeOf('m', 0, fakeDef('m', { dimensions: [2, 0.8, 0.5] }));
    const body = bodyAt(shape, { x: 1, y: 2, rot: 90, z: 0.1 });
    expect([body.box.hw, body.box.hd]).toEqual([1, 0.25]);
    expect(body.box.s).toBeCloseTo(1, 6);
    expect([body.z0, body.z1]).toEqual([0.1, 0.9]);
  });
});

describe('isWallBacked', () => {
  test('lits, canapés, rangements et cuisine vont contre un mur ; tables et chaises non', () => {
    for (const slot of ['bed', 'sofa', 'wardrobe', 'media', 'kitchen_base', 'appliance'] as const) expect(isWallBacked(slot), slot).toBe(true);
    for (const slot of ['dining_table', 'coffee_table', 'chair', 'plant', undefined] as const) expect(isWallBacked(slot), String(slot)).toBe(false);
  });
});
