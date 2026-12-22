import { describe, expect, test } from 'vitest';
import { boxPlan } from '../../layout/__fixtures__/boxPlan';
import { realPlan } from '../../layout/__fixtures__/realData';
import { obb, penetration, pointInPolygon } from '../../layout/geometry';
import { roomCenter } from '../../layout/rooms';
import type { PlanLevel, PlanOpening } from '../../types';
import { labelSpot, obstaclesOf } from './planLabels';

const SIZE: [number, number] = [1.2, 0.36];
/** Étage d'une seule pièce de 2 × 1,7 m, avec une porte au milieu du mur du bas. */
const cell = (open: number): PlanLevel => {
  const level = boxPlan().levels[0];
  const door: PlanOpening = { ...level.walls[0].openings[0], at: [1, -0.1], dir: [1, 0], width: 0.9, open };
  return {
    ...level, rooms: [{ id: 'wc', name: 'WC', polygon: [[0, 0], [2, 0], [2, 1.7], [0, 1.7]] }],
    walls: [{ ...level.walls[0], from: [-0.2, -0.1], to: [2.2, -0.1], openings: [door] }],
  };
};
const crosses = (level: PlanLevel, [x, y]: readonly [number, number], [w, h] = SIZE) =>
  obstaclesOf(level).some((o) => (penetration(obb(x, y, w / 2, h / 2), o)?.depth ?? 0) > 0.01);

describe('nom des pièces sur le plan', () => {
  test('au milieu quand rien ne gêne', () => {
    const level = cell(-80);                       // la porte s'ouvre dehors
    expect(labelSpot(level.rooms[0], level, SIZE)).toEqual(roomCenter(level.rooms[0]));
  });

  test('à côté de la course d’une porte, sans sortir de la pièce', () => {
    const level = cell(85);
    const spot = labelSpot(level.rooms[0], level, SIZE)!;
    expect(crosses(level, roomCenter(level.rooms[0]))).toBe(true);
    expect(crosses(level, spot)).toBe(false);
    expect(pointInPolygon(spot, level.rooms[0].polygon)).toBe(true);
  });

  test('pièce trop petite pour son nom : pas de place', () => {
    const level = cell(85);
    expect(labelSpot(level.rooms[0], level, [3, 0.36])).toBeNull();
  });

  test('à côté d’un bout de cloison qui avance dans la pièce', () => {
    const level = cell(-80), [wall] = level.walls;
    const split: PlanLevel = { ...level, walls: [wall, { ...wall, name: 'retour', from: [1, 0.85], to: [2, 0.85], thickness: 0.14, openings: [] }] };
    const spot = labelSpot(split.rooms[0], split, SIZE)!;
    expect(crosses(split, spot)).toBe(false);
    expect(Math.abs(spot[1] - 0.85)).toBeGreaterThan(0.07 + SIZE[1] / 2);
  });

  test('vraie maison : aucun nom ne passe sur un mur, une porte ou l’escalier', () => {
    for (const level of realPlan().levels) {
      for (const room of level.rooms) expect(crosses(level, labelSpot(room, level, [0.9, 0.36])!, [0.9, 0.36]), room.name).toBe(false);
    }
  });
});
