/** Un parasol droit passe par le trou du milieu d'une table de jardin, et nulle part ailleurs. */
import { describe, expect, test } from 'vitest';
import { placed } from './__fixtures__/boxPlan';
import { bodyAt, type Body } from './bodies';
import { isFree } from './placement';
import { snapPose } from './snap';
import { suggestPose } from './suggest';

const OUTSIDE = { slot: 'outdoor_decor', category: 'outdoor' } as const;
const parasol = (x: number, y: number): Body => placed('parasol', [2.5, 2.55, 2.5], [x, y], { ...OUTSIDE, feet: [[0, 0, 0.5, 0.5]] });
const table = (height = 0.75, slot: 'outdoor_table' | 'dining_table' = 'outdoor_table'): Body =>
  placed('table', [1.8, height, 0.9], [0, 0], { slot, category: slot === 'outdoor_table' ? 'outdoor' : 'table' });
const scene = (...others: Body[]) => ({ space: null, others });

describe('parasol dans une table de jardin', () => {
  test('le mât tient au centre, pas à côté', () => {
    expect(isFree(scene(table()), parasol(0, 0))).toBe(true);
    expect(isFree(scene(table()), parasol(0.5, 0))).toBe(false);
    expect(isFree(scene(parasol(0, 0)), table())).toBe(true);
  });

  test('ni dans une table basse, ni dans une table de salle à manger', () => {
    expect(isFree(scene(table(0.35)), parasol(0, 0))).toBe(false);
    expect(isFree(scene(table(0.75, 'dining_table')), parasol(0, 0))).toBe(false);
  });

  test('un parasol excentré ou une guirlande sur deux poteaux n’ont pas de mât à y passer', () => {
    const cantilever = placed('deporte', [2.5, 2.8, 3.1], [0, 0], { ...OUTSIDE, feet: [[0, 1.17, 0.77, 0.77]] });
    const lights = placed('guirlande', [3.8, 2.3, 0.5], [0, 0], { ...OUTSIDE, feet: [[1.75, 0, 0.34, 0.34], [-1.75, 0, 0.34, 0.34]] });
    const wide = placed('table', [3.2, 0.75, 2.4], [0, 0], { slot: 'outdoor_table', category: 'outdoor' });
    expect(isFree(scene(wide), cantilever)).toBe(false);
    expect(isFree(scene(placed('table', [3.6, 0.75, 0.9], [0, 0], { slot: 'outdoor_table', category: 'outdoor' })), lights)).toBe(false);
  });

  test('lâché près du centre, il s’y met ; la table aussi vient se mettre dessous', () => {
    expect(snapPose(scene(table()), parasol(0.2, -0.15))).toMatchObject({ x: 0, y: 0 });
    expect(snapPose(scene(parasol(3, 1)), bodyAt(table(), { x: 2.9, y: 1.2, rot: 90, z: 0 }))).toMatchObject({ x: 3, y: 1, rot: 90 });
    expect(snapPose(scene(table()), parasol(0.6, 0))).toMatchObject({ x: 0.6, y: 0 });
  });

  test('on le propose d’abord dans la table, et le deuxième à côté', () => {
    const first = suggestPose(scene(table()), parasol(4, 4), [1.5, 1.2])!;
    expect([first.x, first.y]).toEqual([0, 0]);
    const second = suggestPose(scene(table(), parasol(0, 0)), { ...parasol(4, 4), uid: 'autre' }, [1.5, 1.2])!;
    expect(Math.hypot(second.x, second.y)).toBeGreaterThan(0.6);
  });
});
