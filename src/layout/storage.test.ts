import { describe, expect, test } from 'vitest';
import type { FurnitureStyle, Layout, LayoutStateV2 } from '../types';
import { boxPlan } from './__fixtures__/boxPlan';
import { fakeDef } from './__fixtures__/realData';
import { readState, type StateRules } from './sanitize';
import { addItem, initialState, layoutContext, moveItems, recolorItem, removeItems, replaceItem, setRoomFinish, withEmptied } from './state';
import { legacyKey, loadState, saveState, storageKey, type StorageLike } from './storage';

const layout: Layout = {
  version: 1, property: 'boite', zone: 'Test', defaultStyle: 'un',
  items: [
    { uid: 'canape', slot: 'sofa', label: 'Canapé', level: 0, at: [2, 1], rot: 0 },
    { uid: 'plante', slot: 'plant', label: 'Plante', level: 0, at: [3, 2], rot: 0 },
  ],
};
const styles: FurnitureStyle[] = [{ id: 'un', name: 'Un', tagline: '', swatch: [], slots: { sofa: 'sofa_a' } }];
const catalog = {
  version: 1,
  items: [fakeDef('sofa_a', { slot: 'sofa' }), fakeDef('sofa_b', { slot: 'sofa', variants: [{ id: 'rouge', name: 'Rouge', color: '#aa0000' }], defaultVariant: 'rouge' }), fakeDef('plante', { slot: 'plant' }), fakeDef('vide', { file: null })],
};
const ctx = layoutContext(layout, catalog, styles);
const rules: StateRules = { ctx, plan: boxPlan() };

function memory(content: Record<string, string> = {}): StorageLike & { content: Record<string, string> } {
  return { content, getItem: (k) => content[k] ?? null, setItem: (k, v) => { content[k] = v; } };
}

/** Un état qui utilise toutes les possibilités. */
function richState(): LayoutStateV2 {
  let s = initialState(ctx);
  s = replaceItem(ctx, s, 'canape', 'sofa_b');
  s = moveItems(ctx, s, { canape: { at: [1.234, 2.5], rot: -45 } });
  s = removeItems(ctx, s, ['plante']);
  s = addItem(ctx, s, { model: 'sofa_a', level: 0, at: [6, 1], rot: 90, z: 0.4, variant: 'fonce' }).state;
  s = setRoomFinish(s, 'a', { wall: { color: '#aabbcc' }, floor: { materialId: 'parquet-chene' } });
  return withEmptied(s, true);
}

describe('enregistrer et relire', () => {
  test('on relit exactement ce qu’on a enregistré, sous la clé v2 du bien', () => {
    const store = memory();
    expect(saveState(store, 'boite', richState())).toBeNull();
    expect(Object.keys(store.content)).toEqual(['visite3d:layout:v2:boite']);
    const { state, warning } = loadState(store, rules);
    expect(warning).toBeUndefined();
    expect(state).toEqual(richState());
    expect(JSON.stringify(state)).toBe(JSON.stringify(richState()));
  });

  test('rien d’enregistré : pas d’état, pas d’avertissement', () => {
    expect(loadState(memory(), rules)).toEqual({ state: null });
    expect(loadState(null, rules)).toEqual({ state: null });
  });

  test('un stockage plein ou interdit donne un message, jamais un silence', () => {
    const full: StorageLike = { getItem: () => null, setItem: () => { throw new DOMException('plein', 'QuotaExceededError'); } };
    const denied: StorageLike = { getItem: () => { throw new Error('refusé'); }, setItem: () => { throw new Error('refusé'); } };
    expect(saveState(full, 'boite', richState())).toMatch(/plein/i);
    expect(saveState(denied, 'boite', richState())).toMatch(/refuse/i);
    expect(saveState(null, 'boite', richState())).toMatch(/refuse/i);
    expect(loadState(denied, rules)).toMatchObject({ state: null, warning: expect.stringMatching(/refuse/i) });
  });
});

describe('reprise de l’ancienne sauvegarde (v1)', () => {
  const v1 = { version: 1, style: 'un', emptied: false, items: { canape: { model: 'sofa_b', at: [1, 1], rot: 90, variant: 'rouge' }, plante: { removed: true } } };

  test('les changements de la v1 sont repris, et la v1 reste intacte', () => {
    const store = memory({ [legacyKey('boite')]: JSON.stringify(v1) });
    expect(loadState(store, rules).state).toEqual({
      version: 2, style: 'un', emptied: false, added: [], finishes: {},
      overrides: { canape: { model: 'sofa_b', variant: 'rouge', at: [1, 1], rot: 90 }, plante: { removed: true } },
    });
    expect(store.content).toEqual({ [legacyKey('boite')]: JSON.stringify(v1) });
  });

  test('la v2 passe avant la v1', () => {
    const store = memory({ [legacyKey('boite')]: JSON.stringify(v1), [storageKey('boite')]: JSON.stringify(initialState(ctx)) });
    expect(loadState(store, rules).state).toEqual(initialState(ctx));
  });
});

describe('données abîmées', () => {
  const load = (value: unknown) => loadState(memory({ [storageKey('boite')]: typeof value === 'string' ? value : JSON.stringify(value) }), rules);

  test('un texte illisible ou d’une autre version est ignoré avec un avertissement', () => {
    for (const value of ['{pas du json', 'null', '[]', '42', { version: 3 }, { version: 2 }])
      expect(load(value), JSON.stringify(value)).toMatchObject({ state: null, warning: expect.any(String) });
  });

  test('les entrées fausses sont écartées une par une, le reste est gardé', () => {
    const { state, warning } = load({
      ...richState(),
      style: 'disparu',
      overrides: {
        canape: { model: 'n’existe plus', at: [1, 1], rot: 'nord' },
        inconnu: { removed: true },
        plante: { at: [1e9, 0], variant: 'fluo', removed: true },
      },
      added: [
        { uid: 'a1', model: 'sofa_a', level: 0, at: [1, 1], rot: 0 },
        { uid: 'a1', model: 'sofa_a', level: 0, at: [2, 1], rot: 0 },
        { uid: 'a2', model: 'vide', level: 0, at: [1, 1], rot: 0 },
        { uid: 'a3', model: 'sofa_a', level: 4, at: [1, 1], rot: 0 },
        { uid: 'a4', model: 'sofa_a', level: 0, at: [1, null], rot: 0 },
        { uid: 'a5', model: 'sofa_a', level: 0, at: [1, 1], rot: 0, z: 99, variant: 'fluo' },
        'bonjour',
      ],
      finishes: { a: { wall: { color: 'red' }, floor: { materialId: 'ok-1' } }, grenier: { floor: { materialId: 'ok' } } },
    });
    expect(state).toEqual({
      version: 2, style: 'un', emptied: true,
      overrides: { canape: { at: [1, 1] }, plante: { removed: true } },
      added: [{ uid: 'a1', model: 'sofa_a', level: 0, at: [1, 1], rot: 0 }, { uid: 'a5', model: 'sofa_a', level: 0, at: [1, 1], rot: 0 }],
      finishes: { a: { floor: { materialId: 'ok-1' } } },
    });
    expect(warning).toMatch(/ignoré/);
  });

  test('un ajout n’est mis de côté que dans une maison vide, et seulement si c’est écrit clairement', () => {
    const chest = { uid: 'a1', model: 'sofa_a', level: 0, at: [1, 1], rot: 0 };
    const read = (emptied: boolean, away: unknown) => load({ ...initialState(ctx), emptied, added: [{ ...chest, away }] });
    expect(read(true, true)).toEqual({ state: { ...initialState(ctx), emptied: true, added: [{ ...chest, away: true }] } });
    expect(read(false, true)).toEqual({ state: { ...initialState(ctx), added: [chest] } });
    for (const wrong of [false, 1, 'oui', {}])
      expect(read(true, wrong), String(wrong)).toMatchObject({ state: { added: [chest] }, warning: expect.stringMatching(/ignoré/) });
  });

  test('de même pour ce qui a été touché dans la maison vide ; seule, la marque ne dit rien', () => {
    const read = (emptied: boolean, recent: unknown, rot?: number) => load({ ...initialState(ctx), emptied, overrides: { canape: { rot, recent } } });
    expect(read(true, true, 45)).toEqual({ state: { ...initialState(ctx), emptied: true, overrides: { canape: { rot: 45, recent: true } } } });
    expect(read(false, true, 45)).toEqual({ state: { ...initialState(ctx), overrides: { canape: { rot: 45 } } } });
    expect(read(true, true)).toEqual({ state: { ...initialState(ctx), emptied: true } });
    for (const wrong of [false, 1, 'oui', {}])
      expect(read(true, wrong, 45), String(wrong)).toEqual({ state: { ...initialState(ctx), emptied: true, overrides: { canape: { rot: 45 } } }, warning: expect.stringMatching(/ignoré/) });
  });

  test('aucune clé piégée ne passe', () => {
    const { state } = load(`{"version":2,"style":"un","emptied":false,"overrides":{"__proto__":{"removed":true},"constructor":{"removed":true}},"added":[],"finishes":{"__proto__":{"floor":{"materialId":"x"}}}}`);
    expect(state).toEqual(initialState(ctx));
    expect(({} as Record<string, unknown>).removed).toBeUndefined();
  });
});

describe('readState strict (liens partagés)', () => {
  test('la moindre erreur fait tout refuser', () => {
    expect(readState(richState(), rules, 'strict')).toEqual({ state: richState(), dropped: 0 });
    expect(() => readState({ ...richState(), style: 'disparu' }, rules, 'strict')).toThrow();
    expect(() => readState({ ...richState(), overrides: { canape: { at: [1, 'x'] } } }, rules, 'strict')).toThrow();
  });

  test('un meuble que la maison n’a plus est ignoré : compté s’il avait été retouché, pas s’il avait été retiré', () => {
    const read = (overrides: unknown) => readState({ ...richState(), overrides }, rules, 'strict');
    expect(read({ inconnu: { removed: true } })).toEqual({ state: { ...richState(), overrides: {} }, dropped: 0 });
    expect(read({ inconnu: { at: [1, 1] }, autre: 'n’importe quoi' }).dropped).toBe(2);
  });

  test('avec la banque de matériaux, un id inconnu ou de la mauvaise famille est refusé', () => {
    const material = (id: string, target: 'wall' | 'floor') => ({ id, name: id, target, family: 'f', color: '#fff', roughness: 1, metalness: 0 });
    const strict = { ...rules, materials: [material('parquet-chene', 'floor'), material('platre', 'wall')] };
    expect(readState(richState(), strict, 'strict').dropped).toBe(0);
    const wrong = setRoomFinish(recolorItem(ctx, richState(), 'canape', 'rouge'), 'a', { floor: { materialId: 'platre' } });
    expect(() => readState(wrong, strict, 'strict')).toThrow();
  });

  test('sans plan, les positions restent bornées', () => {
    const loose = { ...rules, plan: null };
    expect(readState(richState(), loose, 'strict').dropped).toBe(0);
    expect(() => readState(moveItems(ctx, richState(), { canape: { at: [1e7, 0] } }), loose, 'strict')).toThrow();
  });
});
