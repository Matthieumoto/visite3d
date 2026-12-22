import { describe, expect, test } from 'vitest';
import { boxPlan } from '../../layout/__fixtures__/boxPlan';
import { fakeDef } from '../../layout/__fixtures__/realData';
import type { ResolvedItem } from '../../layout/state';
import type { Point2 } from '../../types';
import { inOrder, OUTSIDE, ranksOf, type Standpoint } from './arrival';

/** Pièce « a » : [0, 0]-[4, 3], pièce « b » : [4.1, 0]-[7.1, 3], murs extérieurs de 0,2 m. */
const plan = boxPlan();
const at = (id: string, level: number, point: Point2, width = 1, hidden = false): ResolvedItem => {
  const def = fakeDef(id, { dimensions: [width, 0.5, 0.5] });
  return { uid: id, origin: 'layout', item: { uid: id, slot: 'sideboard', label: id, level, at: point, rot: 0, why: '' } as ResolvedItem['item'], def, level, at: point, rot: 0, variant: null, hidden };
};
const items = [
  at('vase', 0, [1, 1], 0.2), at('canape', 0, [2, 2], 2), at('lit', 0, [6, 1], 1.6), at('cadre', 0, [4.02, 1], 0.6),
  at('chene', 0, [2, -4], 5), at('pot', 0, [1, 5], 0.3), at('lampe', 1, [1, 1], 0.4),
];
const order = (from: Standpoint, list = items) => inOrder(list.filter((i) => !i.hidden).map((i) => i.def), ranksOf(plan, from, list)).map((d) => d.id);

describe('ordre d’arrivée des meubles', () => {
  test('devant la maison fermée : le jardin, puis le rez-de-chaussée, puis l’étage ; les plus grands d’abord', () => {
    expect(order(OUTSIDE)).toEqual(['chene', 'pot', 'canape', 'lit', 'cadre', 'vase', 'lampe']);
  });

  test('de dehors, la maison se montre dès que les grands objets du jardin sont là', () => {
    const ranks = ranksOf(plan, OUTSIDE, items);
    expect(Object.fromEntries([...ranks].map(([d, rank]) => [d.id, rank]))).toEqual({ chene: 0, pot: 1, canape: 2, lit: 2, cadre: 2, vase: 2, lampe: 3 });
  });

  test('dans une pièce : ce qu’elle contient, tableaux aux murs compris, puis le reste de l’étage', () => {
    const inRoom = order({ level: 0, room: 'a' });
    expect(inRoom.slice(0, 3)).toEqual(['canape', 'cadre', 'vase']);
    expect(inRoom.at(-1)).toBe('lampe');
  });

  test('un étage vu d’en haut passe avant tout le reste', () => {
    expect(order({ level: 1, room: null })[0]).toBe('lampe');
    expect(order({ level: 0, room: null }).slice(-3)).toEqual(['chene', 'pot', 'lampe']);
  });

  test('un modèle présent à plusieurs endroits prend le meilleur rang, un objet retiré n’en a pas', () => {
    const chair = at('banc', 1, [1, 1], 2), garden = { ...chair, uid: 'banc2', level: 0, at: [2, -4] as Point2 };
    const ranks = ranksOf(plan, OUTSIDE, [chair, garden, at('retire', 0, [2, -4], 1, true)]);
    expect([...ranks].map(([d, rank]) => [d.id, rank])).toEqual([['banc', 0]]);
  });

  test('sans plan, tout a le même rang', () => {
    expect(new Set(ranksOf(null, OUTSIDE, items.filter((i) => i.level === 0)).values())).toEqual(new Set([2]));
  });
});
