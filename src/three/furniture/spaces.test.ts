import { BoxGeometry, Group, Mesh } from 'three';
import { describe, expect, test, vi } from 'vitest';
import { boxPlan } from '../../layout/__fixtures__/boxPlan';
import type { PlanData } from '../../types';
import { LevelSpaces } from './spaces';
import type { FurnitureHost } from './types';

function build(plan: PlanData | null, host: Partial<FurnitureHost> = {}) {
  const group = new Group();
  const wall = new Mesh(new BoxGeometry(2, 2.5, 0.2));
  wall.name = 'wall_1';
  wall.position.y = 1.25;
  group.add(wall);
  const levelGroup = vi.fn((i: number) => (i === 0 ? group : null));
  return { levelGroup, spaces: new LevelSpaces({ levelGroup, floorLocalY: () => 0, onChange: () => {}, ...host }, plan) };
}

describe('murs et pièces de chaque étage', () => {
  test('lus dans le plan, une seule fois', () => {
    const { spaces } = build(boxPlan());
    const space = spaces.of(0)!;
    expect([space.rooms.length, space.height, spaces.of(0)]).toEqual([2, 2.5, space]);
    spaces.clear();
    expect(spaces.of(0)).not.toBe(space);
  });

  test('sans plan : lus dans la maison ; étage inconnu : null, et on redemande plus tard', () => {
    const { spaces, levelGroup } = build(null);
    expect(spaces.of(0)).toMatchObject({ height: 2.5, rooms: [] });
    expect(spaces.of(0)!.solids.length).toBeGreaterThan(0);
    expect(spaces.of(4)).toBeNull();
    levelGroup.mockReturnValueOnce(new Group());
    expect(spaces.of(4)).not.toBeNull();
  });

  test('la hauteur sous plafond du viewer passe avant celle du plan, si elle a un sens', () => {
    expect(build(boxPlan(), { ceilingHeight: () => 3.1 }).spaces.of(0)!.height).toBe(3.1);
    for (const wrong of [0, NaN, Infinity, -2]) expect(build(boxPlan(), { ceilingHeight: () => wrong }).spaces.of(0)!.height).toBe(2.5);
  });
});
