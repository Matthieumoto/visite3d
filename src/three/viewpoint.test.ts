import { describe, expect, test } from 'vitest';
import planFile from '../../public/data/plans/vm3562.json';
import { pointInPolygon } from '../layout/geometry';
import type { PlanData, Point2 } from '../types';
import { doorsOf, viewpointOf } from './viewpoint';

const plan = planFile as unknown as PlanData;
const box: Point2[] = [[0, 0], [6, 0], [6, 2], [0, 2]];
const room = (polygon: Point2[]) => ({ id: 'r', name: 'R', polygon });

describe('viewpointOf', () => {
  test('regarde dans la longueur, dos au mur du côté de la porte', () => {
    const { at, yaw } = viewpointOf(room(box), [[0, 1]]);
    expect(at[0]).toBeLessThan(1.2);
    expect(-Math.sin(yaw)).toBeGreaterThan(0.9); // vers +X, l'autre bout
    const other = viewpointOf(room(box), [[6, 1]]);
    expect(other.at[0]).toBeGreaterThan(4.8);
    expect(-Math.sin(other.yaw)).toBeLessThan(-0.9);
  });

  test('pour chaque pièce de la vraie maison : debout dans la pièce, avec du recul', () => {
    for (const level of plan.levels) {
      const openings = level.walls.flatMap((w) => w.openings);
      for (const r of level.rooms) {
        const { at } = viewpointOf(r, doorsOf(r.polygon, openings));
        expect(pointInPolygon(at, r.polygon), r.id).toBe(true);
      }
    }
  });
});

describe('doorsOf', () => {
  test('retient les portes de la pièce, pas les fenêtres ni les portes d’à côté', () => {
    const openings = [
      { type: 'door', at: [0, 1] as Point2, thickness: 0.14 },
      { type: 'window', at: [3, 0] as Point2, thickness: 0.4 },
      { type: 'door', at: [9, 1] as Point2, thickness: 0.14 },
      { type: 'arch', at: [6.07, 1] as Point2, thickness: 0.14 },
    ];
    expect(doorsOf(box, openings)).toEqual([[0, 1], [6.07, 1]]);
  });

  test('chaque pièce de la vraie maison a au moins une porte', () => {
    for (const level of plan.levels) {
      const openings = level.walls.flatMap((w) => w.openings);
      for (const r of level.rooms) expect(doorsOf(r.polygon, openings).length, r.id).toBeGreaterThan(0);
    }
  });
});
