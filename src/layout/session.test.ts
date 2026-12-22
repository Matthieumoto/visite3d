import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import type { FurnitureStyle, Layout, LayoutStateV2 } from '../types';
import { boxPlan } from './__fixtures__/boxPlan';
import { fakeDef } from './__fixtures__/realData';
import { InvalidState, type StateRules } from './sanitize';
import { LayoutSession } from './session';
import { addItem, initialState, layoutContext, moveItems, removeItems } from './state';
import { storageKey, type StorageLike } from './storage';

const layout: Layout = {
  version: 1, property: 'boite', zone: 'Test', defaultStyle: 'un',
  items: [{ uid: 'canape', slot: 'sofa', label: 'Canapé', level: 0, at: [2, 1], rot: 0 }],
};
const styles: FurnitureStyle[] = [{ id: 'un', name: 'Un', tagline: '', swatch: [], slots: { sofa: 'sofa_a' } }];
const ctx = layoutContext(layout, { version: 1, items: [fakeDef('sofa_a', { slot: 'sofa' })] }, styles);
const rules: StateRules = { ctx, plan: boxPlan() };

interface FakeBrowser extends StorageLike {
  content: Record<string, string>;
  writes: number;
  broken: boolean;
}

/** Navigateur de test : compte les écritures, et peut tomber en panne. */
function browser(): FakeBrowser {
  const store: FakeBrowser = {
    content: {}, writes: 0, broken: false,
    getItem: (key) => store.content[key] ?? null,
    setItem: (key, value) => {
      if (store.broken) throw new DOMException('plein', 'QuotaExceededError');
      store.writes += 1;
      store.content[key] = value;
    },
  };
  return store;
}

const saved = (store: FakeBrowser) => JSON.parse(store.content[storageKey('boite')] ?? 'null') as LayoutStateV2 | null;
const moved = (state: LayoutStateV2, x: number) => moveItems(ctx, state, { canape: { at: [x, 1] } });
const placeOf = (session: LayoutSession) => session.state.overrides.canape?.at?.[0] ?? 2;

describe('modifier et enregistrer', () => {
  test('part de l’aménagement d’origine, puis enregistre chaque changement', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    expect(session.state).toEqual(initialState(ctx));
    expect(store.writes).toBe(0);
    expect(session.update(moved(session.state, 3))).toBe(true);
    expect(saved(store)).toEqual(session.state);
    expect(session.update(session.state)).toBe(false);
    expect(store.writes).toBe(1);
  });

  test('un état de même contenu n’est ni une étape, ni une écriture', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    expect(session.update(initialState(ctx))).toBe(false);
    session.update(moved(session.state, 3));
    expect(session.update(moved(session.state, 3))).toBe(false);
    session.undo();
    expect([session.canUndo, session.canRedo, store.writes]).toEqual([false, true, 2]);
  });

  test('retrouve l’aménagement à l’ouverture suivante', () => {
    const store = browser();
    const first = new LayoutSession(rules, store);
    first.update(moved(first.state, 3.5));
    const second = new LayoutSession(rules, store);
    expect(JSON.stringify(second.state)).toBe(JSON.stringify(first.state));
    expect([second.canUndo, second.notices]).toEqual([false, []]);
  });

  test('annuler et rétablir enregistrent aussi', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    session.update(moved(session.state, 3));
    expect(session.undo()).toBe(true);
    expect(placeOf(session)).toBe(2);
    expect(saved(store)).toEqual(session.state);
    expect([session.undo(), session.canUndo, session.canRedo]).toEqual([false, false, true]);
    expect(session.redo()).toBe(true);
    expect(saved(store)?.overrides.canape?.at).toEqual([3, 1]);
    expect(session.redo()).toBe(false);
  });

  test('un échec d’enregistrement donne un message, retiré dès que ça remarche', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    store.broken = true;
    session.update(moved(session.state, 3));
    expect(placeOf(session)).toBe(3);
    expect([session.unsaved, session.notices]).toEqual([expect.stringMatching(/pleine/), []]);
    store.broken = false;
    session.update(moved(session.state, 3.2));
    expect(session.unsaved).toBeNull();
  });

  test('une sauvegarde illisible est signalée, et on repart de l’origine', () => {
    const store = browser();
    store.content[storageKey('boite')] = '{pas du json';
    const session = new LayoutSession(rules, store);
    expect(session.state).toEqual(initialState(ctx));
    expect([session.unsaved, session.notices]).toEqual([null, [expect.stringMatching(/illisible/)]]);
    session.update(moved(session.state, 3));
    expect(session.notices).toEqual([]);
  });

  test('on sait si le visiteur a changé quelque chose, même après un rechargement ou un retour en arrière', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    expect(session.untouched).toBe(true);
    session.update(moved(session.state, 3));
    expect([session.untouched, new LayoutSession(rules, store).untouched]).toEqual([false, false]);
    session.undo();
    expect([session.untouched, new LayoutSession(rules, store).untouched]).toEqual([true, true]);
  });
});

describe('gestes', () => {
  test('un glisser : une seule écriture et une seule étape, à la fin', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    session.begin();
    for (let i = 1; i <= 50; i++) session.update(moved(session.state, 2 + i / 100));
    expect([store.writes, session.busy]).toEqual([0, true]);
    expect(session.end()).toBe(true);
    expect([store.writes, session.busy, placeOf(session)]).toEqual([1, false, 2.5]);
    session.undo();
    expect([placeOf(session), session.canUndo]).toEqual([2, false]);
  });

  test('un geste sans effet ne laisse ni étape ni écriture', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    session.begin();
    expect(session.end()).toBe(false);
    expect(session.end()).toBe(false);
    expect([store.writes, session.canUndo]).toEqual([0, false]);
  });

  test('un geste abandonné remet tout en place', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    session.begin();
    session.update(moved(session.state, 3));
    expect(session.cancel()).toBe(true);
    expect([placeOf(session), store.writes, session.canUndo, session.cancel()]).toEqual([2, 0, false, false]);
  });
});

describe('réglage continu (curseur de couleur)', () => {
  beforeEach(() => { vi.useFakeTimers(); });
  afterEach(() => { vi.useRealTimers(); });

  test('tout ce qu’on parcourt en glissant ne fait qu’une étape', () => {
    const session = new LayoutSession(rules, null);
    for (let i = 1; i <= 30; i++) {
      session.update(moved(session.state, 2 + i / 10), 'mur:sejour');
      vi.advanceTimersByTime(40);
    }
    expect(placeOf(session)).toBe(5);
    session.undo();
    expect([placeOf(session), session.canUndo]).toEqual([2, false]);
    session.redo();
    expect(placeOf(session)).toBe(5);
  });

  test('une pause, un autre réglage ou une autre action ouvrent une nouvelle étape', () => {
    const session = new LayoutSession(rules, null);
    session.update(moved(session.state, 3), 'mur:sejour');
    vi.advanceTimersByTime(5000);
    session.update(moved(session.state, 3.1), 'mur:sejour');   // reprise après une pause
    session.update(moved(session.state, 3.2), 'mur:cuisine');  // autre chose
    session.update(moved(session.state, 3.3));                 // action simple
    session.update(moved(session.state, 3.4), 'mur:cuisine');
    const seen = [];
    while (session.undo()) seen.push(placeOf(session));
    expect(seen).toEqual([3.3, 3.2, 3.1, 3, 2]);
  });

  test('annuler coupe le réglage : la suite est une nouvelle étape', () => {
    const session = new LayoutSession(rules, null);
    session.update(moved(session.state, 3), 'mur:sejour');
    session.undo();
    session.update(moved(session.state, 4), 'mur:sejour');
    session.undo();
    expect([placeOf(session), session.canUndo]).toEqual([2, false]);
  });
});

describe('ouvrir un aménagement partagé', () => {
  const shared = () => addItem(ctx, initialState(ctx), { model: 'sofa_a', level: 0, at: [6, 1], rot: 90 }).state;

  test('à l’essai, il n’écrase pas celui du visiteur, même modifié', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    session.update(moved(session.state, 3));
    session.open(shared(), false);
    session.update(removeItems(ctx, session.state, ['canape']));
    expect([session.draft, store.writes]).toEqual([true, 1]);
    expect(saved(store)?.added).toEqual([]);
    session.keep();
    expect(session.draft).toBe(false);
    expect(saved(store)).toEqual(session.state);
    expect(saved(store)?.added).toHaveLength(1);
  });

  test('annuler l’ouverture rend au visiteur son aménagement, de nouveau enregistré', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    session.update(moved(session.state, 3));
    session.open(shared(), false);
    session.undo();
    expect([session.draft, placeOf(session)]).toEqual([false, 3]);
    session.update(moved(session.state, 3.4));
    expect(saved(store)?.overrides.canape?.at).toEqual([3.4, 1]);
  });

  test('revenir au sien se fait d’un coup, même après des retouches ; « Rétablir » y retourne', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    session.update(moved(session.state, 3));
    session.open(shared(), false);
    session.update(removeItems(ctx, session.state, ['canape']));
    session.update(moved(session.state, 3.5));
    expect(session.leave()).toBe(true);
    expect([session.draft, placeOf(session), session.state.added.length]).toEqual([false, 3, 0]);
    expect(saved(store)).toEqual(session.state);
    expect([session.leave(), session.canRedo]).toEqual([false, true]);
  });

  test('revenir au sien marche aussi après plus de retouches que l’histoire n’en garde, et d’un lien à l’autre', () => {
    const session = new LayoutSession(rules, null);
    session.update(moved(session.state, 3));
    session.open(shared(), false);
    session.open(moved(shared(), 5), false);
    for (let i = 0; i < 80; i++) session.update(moved(session.state, 4 + i / 100));
    session.begin();
    session.update(moved(session.state, 1));
    expect(session.leave()).toBe(true);
    expect([session.draft, session.busy, placeOf(session), session.state.added.length]).toEqual([false, false, 3, 0]);
  });

  test('gardé puis annulé, l’aménagement reçu reste enregistré ; tout annuler rend le sien', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    session.update(moved(session.state, 3));
    session.open(shared(), false);
    session.update(moved(session.state, 3.5));
    session.keep();
    session.undo();
    expect([session.draft, session.state.added.length]).toEqual([false, 1]);
    expect(saved(store)).toEqual(session.state);
    session.undo();
    expect([placeOf(session), saved(store)?.added.length]).toEqual([3, 0]);
  });

  test('son propre lien, rouvert chez soi, ne demande rien et ne fait pas d’étape', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    session.update({ ...shared(), finishes: { a: { wall: { color: '#aabbcc', materialId: 'mat' } } } });
    const { style, added, overrides } = session.state;
    const same = { finishes: { a: { wall: { materialId: 'mat', color: '#aabbcc' } } }, added, overrides, emptied: false, style, version: 2 } as LayoutStateV2;
    session.open(same, false);
    expect([session.draft, store.writes]).toEqual([false, 1]);
    session.undo();
    expect(session.canUndo).toBe(false);
  });

  test('ouvert pour être gardé, il est enregistré tout de suite', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    session.open(shared(), true);
    expect([session.draft, saved(store)?.added.length]).toEqual([false, 1]);
  });

  test('un lien qui prend la place d’une sauvegarde illisible n’efface pas l’avertissement : il part au premier geste', () => {
    const store = browser();
    store.content[storageKey('boite')] = '{pas du json';
    const session = new LayoutSession(rules, store);
    session.open(shared(), session.untouched);
    expect([session.draft, session.notices]).toEqual([false, [expect.stringMatching(/illisible/)]]);
    session.update(moved(session.state, 3));
    expect(session.notices).toEqual([]);
  });

  test('ce qui n’est pas valide est écarté et compté ; un contenu sans queue ni tête est refusé', () => {
    const session = new LayoutSession(rules, browser());
    const odd = { ...shared(), added: [...shared().added, { uid: 'a2', model: 'inconnu', level: 0, at: [1, 1], rot: 0 }] } as LayoutStateV2;
    expect(session.open(odd, false)).toBe(1);
    expect(session.state.added).toHaveLength(1);
    expect(() => session.open('bonjour' as unknown as LayoutStateV2, false)).toThrow(InvalidState);
    expect(session.state.added).toHaveLength(1);
  });

  test('garder un aménagement déjà à soi l’enregistre simplement', () => {
    const store = browser();
    const session = new LayoutSession(rules, store);
    session.keep();
    expect(saved(store)).toEqual(initialState(ctx));
    expect(session.canUndo).toBe(false);
  });
});
