import { describe, expect, test } from 'vitest';
import { boxPlan } from '../../layout/__fixtures__/boxPlan';
import { fakeDef } from '../../layout/__fixtures__/realData';
import type { PlanData } from '../../types';
import { wishFor } from './placing';

/** Séjour « a » [0, 0]-[4, 3], cuisine « b » [4.1, 0]-[7.1, 3] ; une chambre au-dessus. */
const plan = (): PlanData => {
  const base = boxPlan();
  const ground = { ...base.levels[0]!, rooms: base.levels[0]!.rooms.map((r) => (r.id === 'b' ? { ...r, name: 'Cuisine' } : r)) };
  const upstairs = { ...ground, index: 1, name: 'Étage', rooms: [{ ...ground.rooms[0]!, id: 'ch1', name: 'Chambre 1' }] };
  return { ...base, levels: [ground, upstairs] };
};
const sofa = fakeDef('canape', { slot: 'sofa' });
const bed = fakeDef('lit', { slot: 'bed' });
const rounded = (at: readonly number[] | undefined) => at?.map((v) => Math.round(v * 100) / 100);

describe('où poser un nouveau meuble', () => {
  test('pendant la visite : à un pas et demi devant soi, et on dit où l’on regarde', () => {
    const wish = wishFor(sofa, plan(), { walker: { level: 0, at: [1, 1], yaw: -Math.PI / 2 }, room: null, level: null });
    expect(wish.level).toBe(0);
    expect(rounded(wish.at)).toEqual([2.6, 1]);
    expect(wish.yaw).toBeCloseTo(-90);
  });

  test('jamais dans la pièce d’à côté : on se rapproche du visiteur', () => {
    const { at } = wishFor(sofa, plan(), { walker: { level: 0, at: [3.4, 1], yaw: -Math.PI / 2 }, room: null, level: null });
    expect(at![0]).toBeLessThan(4);
    expect(at![0]).toBeGreaterThan(3.4);
  });

  test('vue d’en haut : au milieu de la pièce que l’on regarde', () => {
    const wish = wishFor(bed, plan(), { walker: null, room: 'b', level: 1 });
    expect(wish.level).toBe(0);
    expect(rounded(wish.at)).toEqual([5.6, 1.5]);
  });

  test('sans pièce choisie : l’étage ouvert s’il convient, sinon celui où ce meuble a sa place', () => {
    expect(wishFor(bed, plan(), { walker: null, room: null, level: 0 })).toEqual({ level: 1 });
    expect(wishFor(bed, plan(), { walker: null, room: null, level: 1 })).toEqual({ level: 1 });
    expect(wishFor(bed, plan(), { walker: null, room: 'inconnue', level: null })).toEqual({ level: 1 });
  });

  test('sans plan, ou si aucun étage ne convient, l’étage ouvert ou le premier', () => {
    expect(wishFor(bed, null, { walker: null, room: null, level: 1 })).toEqual({ level: 1 });
    expect(wishFor(fakeDef('baignoire', { slot: 'bathtub' }), plan(), { walker: null, room: null, level: null })).toEqual({ level: 0 });
  });
});
