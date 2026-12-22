import { describe, expect, test } from 'vitest';
import { arrowOf, stepToward } from './nudge';

const rounded = ([x, z]: readonly [number, number]) => [x, z].map((v) => Math.round(v * 1000) / 1000 || 0);

describe('déplacer un meuble pas à pas', () => {
  test('vu de la rue (caméra vers +z), les flèches suivent l’écran', () => {
    expect(rounded(stepToward('up', 0, 0.1))).toEqual([0, -0.1]);
    expect(rounded(stepToward('down', 0, 0.1))).toEqual([0, 0.1]);
    expect(rounded(stepToward('left', 0, 0.1))).toEqual([-0.1, 0]);
    expect(rounded(stepToward('right', 0, 0.1))).toEqual([0.1, 0]);
  });

  test('vu de l’autre côté, elles s’inversent ; de profil, elles tournent d’un quart', () => {
    expect(rounded(stepToward('up', Math.PI, 0.1))).toEqual([0, 0.1]);
    expect(rounded(stepToward('right', Math.PI, 0.1))).toEqual([-0.1, 0]);
    expect(rounded(stepToward('up', Math.PI / 2, 0.1))).toEqual([-0.1, 0]);
    expect(rounded(stepToward('right', Math.PI / 2, 0.1))).toEqual([0, -0.1]);
  });

  test('vu de biais, le meuble reste parallèle aux murs', () => {
    expect(rounded(stepToward('up', 0.64, 0.01))).toEqual([0, -0.01]);
    expect(rounded(stepToward('up', -0.9, 0.01))).toEqual([0.01, 0]);
  });

  test('seules les flèches déplacent', () => {
    expect(['ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'a', 'Enter'].map(arrowOf)).toEqual(['up', 'down', 'left', 'right', null, null]);
  });
});
