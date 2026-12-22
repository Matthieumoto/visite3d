import { describe, expect, test } from 'vitest';
import { boxPlan } from '../../layout/__fixtures__/boxPlan';
import type { PlanData, Point2 } from '../../types';
import { FREE, isOutside, OUTSIDE, REACH, rectanglesOf, roomAt, roomMap, type RoomMap } from './roomMap';

/** Case de la carte sous un point du plan. */
const cellAt = (map: RoomMap, level: number, [x, y]: Point2) => {
  const i = Math.floor(((x - map.min[0]) / map.size[0]) * map.width);
  const j = Math.floor(((y - map.min[1]) / map.size[1]) * map.height);
  return (level * map.height + j) * map.width + i;
};
const zoneAt = (map: RoomMap, level: number, at: Point2) => map.zones[map.zone[cellAt(map, level, at)]!]!;
/** Distance au mur lue dans la carte (m), plafonnée à REACH. */
const wallAt = (map: RoomMap, level: number, at: Point2) => (map.wall[cellAt(map, level, at)]! / 255) * REACH;

/** Une seule pièce en L : une salle de 4 × 2 m et un couloir de 1 × 3 m qui la prolonge vers le haut. */
const L_SHAPE: Point2[] = [[0, 0], [4, 0], [4, 2], [1, 2], [1, 5], [0, 5]];
const withRoom = (polygon: Point2[], change: Partial<PlanData['levels'][number]> = {}): PlanData => {
  const plan = boxPlan();
  return { ...plan, levels: [{ ...plan.levels[0]!, footprint: [[-1, -1], [8, -1], [8, 6], [-1, 6]], walls: [], rooms: [{ id: 'l', name: 'L', polygon }], ...change }] };
};

describe('découpe d’une pièce en rectangles', () => {
  test('une pièce rectangulaire est un seul rectangle', () => {
    expect(rectanglesOf([[0, 0], [4, 0], [4, 3], [0, 3]])).toEqual([{ x0: 0, y0: 0, x1: 4, y1: 3 }]);
  });

  test('une pièce en L donne ses deux plus grands rectangles, qui se recouvrent dans l’angle', () => {
    expect(rectanglesOf(L_SHAPE)).toEqual(expect.arrayContaining([{ x0: 0, y0: 0, x1: 4, y1: 2 }, { x0: 0, y0: 0, x1: 1, y1: 5 }]));
    expect(rectanglesOf(L_SHAPE)).toHaveLength(2);
  });

  test('une pièce de biais n’est pas découpée', () => {
    expect(rectanglesOf([[0, 0], [4, 1], [3, 4], [-1, 3]])).toEqual([]);
  });
});

describe('carte des pièces', () => {
  const map = roomMap(boxPlan());

  test('chaque point d’une pièce lit la lumière dans cette pièce, même collé au mur', () => {
    expect(zoneAt(map, 0, [2, 1.5])).toMatchObject({ x0: 0, y0: 0, x1: 4, y1: 3, bottom: 0, top: 2.5 });
    expect(zoneAt(map, 0, [3.99, 0.3])).toMatchObject({ x1: 4 });
    expect(zoneAt(map, 0, [4.11, 0.3])).toMatchObject({ x0: 4.1, x1: 7.1 });
  });

  test('dans une porte, la lumière se lit librement ; dehors, c’est le plein air', () => {
    for (const at of [[4.05, 1.5], [1, -0.1]] as Point2[]) expect(map.zone[cellAt(map, 0, at)]).toBe(FREE);
    for (const at of [[-0.5, 1], [2, -0.5]] as Point2[]) expect(map.zone[cellAt(map, 0, at)]).toBe(OUTSIDE);
  });

  test('mesure la distance au mur, et une porte n’est pas un mur', () => {
    expect(wallAt(map, 0, [2, 1.5])).toBeCloseTo(REACH, 2);
    expect(wallAt(map, 0, [3, 0.1])).toBeGreaterThan(0.05);
    expect(wallAt(map, 0, [3, 0.1])).toBeLessThan(0.15);
    // Devant la porte de 80 cm : le bord du mur est à 40 cm de chaque côté.
    expect(wallAt(map, 0, [1, 0.1])).toBeGreaterThan(0.35);
    expect(wallAt(map, 0, [-0.55, 1.5])).toBeCloseTo(REACH, 2);
  });

  test('dans un L, chaque bras lit sa propre partie', () => {
    const l = roomMap(withRoom(L_SHAPE));
    expect(zoneAt(l, 0, [3.5, 1])).toMatchObject({ x1: 4, y1: 2 });
    expect(zoneAt(l, 0, [0.5, 4.5])).toMatchObject({ x1: 1, y1: 5 });
  });

  test('dit dans quelle pièce est une lampe, les deux bras d’un L étant la même pièce', () => {
    const [left, right] = [roomAt(map, 2, 1.5, 1), roomAt(map, 5, 1.5, 1)];
    expect(left).toBeGreaterThan(0);
    expect(right).toBeGreaterThan(0);
    expect(left).not.toBe(right);

    const l = roomMap(withRoom(L_SHAPE));
    expect(roomAt(l, 3.5, 1, 1)).toBe(roomAt(l, 0.5, 4.5, 1));
  });

  test('une lampe de jardin, ou au-delà de la carte, n’est dans aucune pièce', () => {
    expect(roomAt(map, -0.5, 1, 1)).toBe(0);
    expect(roomAt(map, 40, 40, 1)).toBe(0);
  });

  test('sait si l’on est dehors : ni dans une pièce, ni dans un mur, ni dans une porte', () => {
    expect(isOutside(map, -0.5, 1, 1)).toBe(true);
    expect(isOutside(map, 40, 40, 1)).toBe(true);
    expect(isOutside(map, 2, 1.5, 1)).toBe(false);
    expect(isOutside(map, 4.05, 1.5, 1)).toBe(false);
  });

  test('deux pièces l’une au-dessus de l’autre ne se confondent pas', () => {
    const base = boxPlan().levels[0]!;
    const two = roomMap({ ...boxPlan(), levels: [base, { ...base, index: 1, z: 2.7, height: 2.4 }] });
    expect(roomAt(two, 2, 1.5, 1)).not.toBe(roomAt(two, 2, 1.5, 3.5));
  });

  test('une pièce de biais garde ses coins sombres, sans limite de lecture', () => {
    const slanted = roomMap(withRoom([[0, 0], [4, 1], [3, 4.8], [-0.8, 3.8]]));
    expect(slanted.zone[cellAt(slanted, 0, [2, 2])]).toBe(FREE);
    expect(wallAt(slanted, 0, [0.12, 0.2])).toBeLessThan(0.25);
  });

  test('dans la cage d’escalier, la lumière passe d’un étage à l’autre', () => {
    const base = boxPlan().levels[0]!;
    const well: Point2[] = [[1, 1], [2, 1], [2, 2], [1, 2]];
    const two = roomMap({ ...boxPlan(), levels: [base, { ...base, index: 1, z: 2.7, height: 2.4, stairwells: [well] }] });
    expect(two.splits).toEqual([2.6]);
    expect(zoneAt(two, 0, [1.5, 1.5])).toMatchObject({ bottom: 0, top: 2.6, ceiling: null, floor: 0 });
    expect(zoneAt(two, 1, [1.5, 1.5])).toMatchObject({ bottom: 2.6, floor: null });
    expect(zoneAt(two, 1, [3, 1.5])).toMatchObject({ bottom: 2.7, floor: 2.7 });
  });
});
