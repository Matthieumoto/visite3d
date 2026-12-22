import { describe, expect, test } from 'vitest';
import { fakeDef } from '../../layout/__fixtures__/realData';
import { initialState, layoutContext } from '../../layout/state';
import type { Layout } from '../../types';
import { collectWarnings } from './warnings';

const layout: Layout = {
  version: 1, property: 'boite', zone: 'Test', defaultStyle: '',
  items: [
    { uid: 'canape', slot: 'sofa', label: 'Canapé', level: 0, at: [1, 1], rot: 0 },
    { uid: 'lit', slot: 'bed', label: 'Lit double', level: 0, at: [1, 1], rot: 0 },
    { uid: 'haut', slot: 'sofa', label: 'Canapé du haut', level: 7, at: [1, 1], rot: 0 },
  ],
};
const ctx = layoutContext(layout, { version: 1, items: [fakeDef('canape', { slot: 'sofa' })] }, []);
const nothing = { failures: [], notices: [], unsaved: null, dropped: 0, hasLevel: () => true };

describe('ce que le visiteur doit savoir', () => {
  test('meuble sans modèle, étage inconnu, fichier illisible, sauvegarde abîmée ou impossible : une phrase chacun', () => {
    const sources = { ...nothing, failures: [fakeDef('table', { name: 'Table ronde' })], notices: ['Sauvegarde illisible.'], unsaved: 'La mémoire est pleine.', hasLevel: (i: number) => i === 0 };
    const found = collectWarnings(ctx, initialState(ctx), sources);
    expect(found.map((w) => w.kind)).toEqual(['model', 'data', 'data', 'data', 'storage']);
    expect(found.map((w) => w.message).join(' ')).toMatch(/Table ronde.*Lit double.*Canapé du haut.*illisible.*pleine/);
  });

  test('objets ignorés à l’ouverture d’un lien : accordé au singulier et au pluriel', () => {
    const last = (dropped: number) => collectWarnings(ctx, initialState(ctx), { ...nothing, dropped }).at(-1)!.message;
    expect(last(1)).toBe('1 élément de cet aménagement n’existe plus et a été ignoré.');
    expect(last(3)).toBe('3 éléments de cet aménagement n’existent plus et ont été ignorés.');
  });
});
