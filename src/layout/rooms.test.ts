import { describe, expect, test } from 'vitest';
import { realPlan } from './__fixtures__/realData';
import { pointInPolygon } from './geometry';
import { nearestRoom, roomAt, roomCenter, roomsOf } from './rooms';

const plan = realPlan();

describe('roomAt', () => {
  test('trouve la pièce qui contient un point, niveau par niveau', () => {
    expect(roomAt(plan, 0, [-3, 1])?.id).toBe('sejour');
    expect(roomAt(plan, 1, [-3, 1])?.id).toBe('ch1');
    expect(roomAt(plan, 0, plan.spawn.at)?.id).toBe('entree');
  });

  test('rend null dans un mur, dehors, sur un niveau inconnu ou sans plan', () => {
    expect(roomAt(plan, 0, [-0.642, -3])).toBeNull();
    expect(roomAt(plan, 0, [0, 12])).toBeNull();
    expect(roomAt(plan, 7, [-3, 1])).toBeNull();
    expect(roomAt(null, 0, [-3, 1])).toBeNull();
  });
});

describe('roomsOf', () => {
  test('liste les pièces d’un niveau, rien pour un niveau inconnu', () => {
    expect(roomsOf(plan, 0).map((r) => r.id)).toContain('cuisine');
    expect(roomsOf(plan, 0).map((r) => r.id)).not.toContain('ch1');
    expect(roomsOf(plan, 9)).toEqual([]);
    expect(roomsOf(null, 0)).toEqual([]);
  });
});

describe('nearestRoom', () => {
  test('rend la pièce voisine quand on vise un mur ou l’extérieur', () => {
    expect(nearestRoom(plan, 0, [-0.69, -3])?.id).toBe('sejour');
    expect(nearestRoom(plan, 0, [-3, 6])?.id).toBe('sejour');
  });

  test('respecte la distance maximale', () => {
    expect(nearestRoom(plan, 0, [-3, 6], 1)).toBeNull();
  });
});

describe('roomCenter', () => {
  test('est toujours dans la pièce, même en L, et au milieu d’un rectangle', () => {
    for (const level of plan.levels)
      for (const room of level.rooms) expect(pointInPolygon(roomCenter(room), room.polygon), room.id).toBe(true);
    const [x, y] = roomCenter({ id: 'r', name: 'R', polygon: [[0, 0], [4, 0], [4, 2], [0, 2]] });
    expect(x).toBeCloseTo(2, 1);
    expect(y).toBeCloseTo(1, 1);
  });
});
