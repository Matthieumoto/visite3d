import { describe, expect, test } from 'vitest';
import type { PlanData, PlanYard } from '../types';
import { boxPlan } from './__fixtures__/boxPlan';
import { gardenOf, yardHeight } from './yard';

/** Parcelle autour de la petite maison de test : pelouse à -15 cm, terrasse au nord, allée en pente au sud. */
const YARD: PlanYard = {
  rect: [-6, -8, 12, 15],
  ground: -0.15,
  areas: [
    { name: 'terrasse', polygon: [[0, 3.2], [5, 3.2], [5, 6], [0, 6]], top: -0.03 },
    { name: 'allee', polygon: [[0, -8], [2, -8], [2, -0.2], [0, -0.2]], top: -0.13, slope: [-0.2, -0.01, -2.2, -0.13] },
  ],
};
const withYard = (): PlanData => ({ ...boxPlan(), yard: YARD });

describe('jusqu’où va le jardin', () => {
  test('toute la parcelle quand le plan la donne', () => {
    expect(gardenOf(withYard())).toEqual({ minX: -6, minY: -8, maxX: 12, maxY: 15 });
  });

  test('sinon une bande autour de la maison', () => {
    const garden = gardenOf(boxPlan());
    expect(garden.minX).toBeCloseTo(-5.2);
    expect(garden.maxY).toBeCloseTo(8.2);
  });
});

describe('hauteur du terrain', () => {
  test('pelouse, terrasse', () => {
    expect(yardHeight(YARD, 8, 10)).toBe(-0.15);
    expect(yardHeight(YARD, 2, 5)).toBe(-0.03);
  });

  test('une allée en pente descend de la maison vers la rue, puis reste à plat', () => {
    expect(yardHeight(YARD, 1, -0.21)).toBeCloseTo(-0.01);
    expect(yardHeight(YARD, 1, -1.2)).toBeCloseTo(-0.07);
    expect(yardHeight(YARD, 1, -6)).toBeCloseTo(-0.13);
  });

  test('sans parcelle connue, le terrain est au niveau du sol', () => {
    expect(yardHeight(undefined, 8, 10)).toBe(0);
  });
});
