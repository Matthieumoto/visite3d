import { describe, expect, test } from 'vitest';
import type { FurnitureCategory } from '../types';
import { fakeDef, realCatalog } from './__fixtures__/realData';
import { aislesOf, OTHERS } from './aisles';
import { CATEGORIES, isOffered } from './catalog';

const real = realCatalog().items.filter(isOffered);
const inCategory = (category: FurnitureCategory) => real.filter((d) => d.category === category);
const names = (...args: Parameters<typeof aislesOf>) => aislesOf(...args).map((a) => `${a.name} : ${a.defs.map((d) => d.id).join(' ')}`);
const aisleOf = (id: string) => {
  const def = real.find((d) => d.id === id)!;
  return aislesOf(def.category, [def])[0]!.name;
};

describe('rayons d’une famille', () => {
  test('les canapés avec les canapés, dans l’ordre reçu ; un rayon vide ne se montre pas', () => {
    const seats = [
      fakeDef('chaise', { category: 'seating', slot: 'chair' }), fakeDef('bleu', { category: 'seating', slot: 'sofa' }),
      fakeDef('vert', { category: 'seating', slot: 'sofa' }),
    ];
    expect(names('seating', seats)).toEqual(['Canapés : bleu vert', 'Chaises : chaise']);
  });

  test('un mot-clé l’emporte sur l’emplacement, avec ou sans accents', () => {
    const units = [
      fakeDef('bas', { category: 'kitchen', slot: 'kitchen_base', tags: ['cuisine'] }),
      fakeDef('four', { category: 'kitchen', slot: 'kitchen_base', tags: ['Electromenager'] }),
    ];
    expect(names('kitchen', units)).toEqual(['Meubles bas : bas', 'Électroménager : four']);
  });

  test('ce qui ne va nulle part reste visible, à la fin', () => {
    const odd = fakeDef('bizarre', { category: 'seating', slot: undefined });
    expect(names('seating', [odd, fakeDef('chaise', { category: 'seating', slot: 'chair' })])).toEqual(['Chaises : chaise', `${OTHERS} : bizarre`]);
    expect(names('plant', [fakeDef('ficus', { category: 'plant', slot: 'plant' })])).toEqual([`${OTHERS} : ficus`]);
  });

  test.each(CATEGORIES.map((c) => [c.name, c.id] as const))('vrai catalogue, %s : chaque meuble est dans un rayon, et un seul', (_, id) => {
    const placed = aislesOf(id, inCategory(id)).flatMap((a) => a.defs);
    expect(placed.map((d) => d.id).sort()).toEqual(inCategory(id).map((d) => d.id).sort());
  });

  test.each(CATEGORIES.filter((c) => c.id !== 'plant').map((c) => [c.name, c.id] as const))('vrai catalogue, %s : presque rien dans « Autres »', (_, id) => {
    const left = aislesOf(id, inCategory(id)).find((a) => a.name === OTHERS)?.defs ?? [];
    expect(left.length, left.map((d) => `${d.id} (${d.slot} : ${d.tags?.join(', ')})`).join('\n')).toBeLessThanOrEqual(inCategory(id).length / 12);
  });

  test('vrai catalogue : quelques meubles faciles à mal ranger', () => {
    expect(['lit_cabane_90', 'lit_simple_90', 'lit_140_lattes', 'ilot_120', 'frigo_60', 'porte_manteau', 'dressing_ouvert_200', 'haie_200', 'brouette', 'chevalet', 'machine_coudre'].map(aisleOf)).toEqual([
      'Enfants', 'Lits simples', 'Lits doubles', 'Îlots', 'Électroménager', 'Entrée', 'Armoires', 'Haies et fleurs', 'Pots et potager', 'Création', 'Création',
    ]);
    for (const id of ['piscine_ronde_360', 'pataugeoire', 'douche_jardin']) expect(aisleOf(id), id).toBe('Piscines et spas');
    for (const id of ['parasol', 'pergola_300', 'voile_ombrage_300', 'four_pizza', 'barbecue']) expect(aisleOf(id), id).toBe('Ombre et grillades');
    for (const id of ['abri_jardin_200', 'coffre_jardin_120', 'abri_buches']) expect(aisleOf(id), id).toBe('Abris et coffres');
    for (const id of ['balancelle', 'fauteuil_suspendu', 'table_pique_nique_180']) expect(aisleOf(id), id).toBe('Tables et assises');
    for (const id of ['niche_chien', 'poulailler']) expect(aisleOf(id), id).toBe('Animaux');
  });
});
