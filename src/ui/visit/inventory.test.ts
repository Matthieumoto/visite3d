import { describe, expect, test } from 'vitest';
import { boxPlan } from '../../layout/__fixtures__/boxPlan';
import type { Point2 } from '../../types';
import { inventoryOf, type Listed } from './inventory';

const plan = boxPlan();
const item = (uid: string, label: string, at: Point2, level = 0): Listed => ({ uid, label, level, at });
const items = [item('lit', 'Lit', [5, 1]), item('b2', 'Chaise 10', [1, 1]), item('b1', 'Chaise 2', [2, 1]), item('ecran', 'Écran', [3, 2]), item('banc', 'Banc', [-6, 1])];

describe('ce qu’il y a dans chaque pièce', () => {
  test('la pièce regardée d’abord seule, rangée comme on lit', () => {
    expect(inventoryOf(items, plan, 'a')).toEqual([{ name: 'Séjour', items: [{ uid: 'b1', label: 'Chaise 2' }, { uid: 'b2', label: 'Chaise 10' }, { uid: 'ecran', label: 'Écran' }] }]);
  });

  test('sans pièce regardée : toute la maison, pièce par pièce, le jardin à la fin', () => {
    expect(inventoryOf(items, plan, null).map((r) => [r.name, r.items.length])).toEqual([['Séjour', 3], ['Chambre', 1], ['Dehors', 1]]);
  });

  test('un objet accroché dans l’épaisseur du mur reste dans sa pièce', () => {
    expect(inventoryOf([item('cadre', 'Cadre', [4.03, 1.5])], plan, null)[0].name).toBe('Séjour');
  });

  test('une pièce vide, ou un bien sans plan', () => {
    expect(inventoryOf([], plan, 'a')).toEqual([]);
    expect(inventoryOf(items, null, null)).toEqual([{ name: 'Dehors', items: expect.any(Array) }]);
  });
});
