import { describe, expect, test } from 'vitest';
import { issuesOf, refusalOf } from './messages';
import { boxPlan, placed } from './__fixtures__/boxPlan';
import { levelSpace } from './level';
import type { Scene } from './placement';

const space = levelSpace(boxPlan(), 0);
const labels: Record<string, string> = { canape: 'Canapé trois places', hotte: 'Hotte' };
const labelOf = (uid: string) => labels[uid] ?? 'un autre meuble';
const sofa = placed('canape', [2, 0.8, 0.9], [2.5, 2.4]);
const scene = (...others: Scene['others']): Scene => ({ space, others });

describe('expliquer ce qui ne va pas', () => {
  test('un meuble bien placé : rien à dire', () => {
    expect(issuesOf(scene(), sofa, labelOf)).toEqual([]);
    expect(refusalOf(scene(), sofa, labelOf)).toBeNull();
  });

  test('dans un autre meuble : le meuble gêné est nommé', () => {
    const table = placed('table', [1, 0.75, 1], [2.5, 2]);
    expect(issuesOf(scene(sofa), table, labelOf)).toEqual([{ blocking: true, message: 'Touche : Canapé trois places.' }]);
    expect(refusalOf(scene(sofa), table, labelOf)).toBe('Touche : Canapé trois places.');
  });

  test('dans un mur, dehors, devant une porte', () => {
    expect(refusalOf(scene(), placed('m', [1, 1, 1], [4, 0.5]), labelOf)).toMatch(/mur/);
    expect(refusalOf(scene(), placed('m', [1, 1, 1], [30, 30]), labelOf)).toMatch(/maison/);
    expect(refusalOf(scene(), placed('armoire', [0.8, 2, 0.5], [1, 0.4]), labelOf)).toMatch(/porte/);
  });

  test('un arbre ou un abri de jardin dans une pièce', () => {
    const garden = { category: 'outdoor' } as const;
    expect(refusalOf(scene(), placed('arbre', [1, 2, 1], [2, 1.5], { ...garden, slot: 'tree' }), labelOf)).toBe('Se plante au jardin.');
    expect(refusalOf(scene(), placed('abri', [1, 3, 1], [2, 1.5], { ...garden, slot: 'outdoor_decor' }), labelOf)).toBe('Trop haut pour la pièce.');
  });

  test('au-delà de la clôture, un meuble de jardin sort du terrain, pas de la maison', () => {
    const bench = (x: number) => placed('banc', [1.6, 0.8, 0.6], [x, 1.5], { category: 'outdoor', slot: 'outdoor_seat' });
    const { maxX } = space!.garden;
    expect(refusalOf(scene(), bench(maxX - 1), labelOf)).toBeNull();
    expect(refusalOf(scene(), bench(maxX), labelOf)).toBe('Sort du terrain.');
    expect(refusalOf(scene(), placed('m', [1, 1, 1], [maxX, 1.5]), labelOf)).toBe('Sort de la maison.');
  });

  test('gêne sans bloquer : meuble bas devant une porte, meuble haut sous un élément mural', () => {
    expect(issuesOf(scene(), placed('coffre', [0.8, 0.5, 0.5], [1, 0.4]), labelOf)).toEqual([{ blocking: false, message: 'Gêne le passage d’une porte.' }]);
    const hood = placed('hotte', [0.6, 0.6, 0.35], [2.5, 2.82], { mount: 'wall', slot: 'kitchen_wall' }, { z: 1.45 });
    const wardrobe = placed('armoire', [1, 2, 0.6], [2.5, 2.7]);
    expect(issuesOf(scene(hood), wardrobe, labelOf)).toEqual([{ blocking: false, message: 'Touche ce qui est accroché au-dessus : Hotte.' }]);
    expect(refusalOf(scene(hood), wardrobe, labelOf)).toBeNull();
  });

  test('une phrase par problème, sans répétition', () => {
    const corner = placed('m', [3, 1, 3], [0.2, 0.2]);
    const messages = issuesOf(scene(), corner, labelOf).map((i) => i.message);
    expect(new Set(messages).size).toBe(messages.length);
  });
});
