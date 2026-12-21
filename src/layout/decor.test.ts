/** Ambiances, couleurs libres et boiseries dans l'aménagement : tout reste modifiable après avoir choisi une ambiance. */
import { describe, expect, test } from 'vitest';
import type { Ambiance, FurnitureStyle, Layout, LayoutItem, LayoutStateV2, MaterialDef } from '../types';
import { boxPlan } from './__fixtures__/boxPlan';
import { fakeDef } from './__fixtures__/realData';
import { readState } from './sanitize';
import { decodeShare, encodeShare } from './share';
import {
  addItem, duplicateItem, finishesOf, houseFinishesOf, initialState, layoutContext, moveItems, recolorItem, refurnished, removeItems,
  replaceItem, resolveItems, setHouseFinish, setRoomFinish, setRoomFinishes, withAmbiance, withStyle,
} from './state';

/** Logement d'essai : pièce « a » [0, 0]-[4, 3] (chambre), pièce « b » [4.1, 0]-[7.1, 3] (salon). */
const plan = boxPlan();
plan.levels[0].rooms.find((r) => r.id === 'a')!.name = 'Chambre';
plan.levels[0].rooms.find((r) => r.id === 'b')!.name = 'Salon';

const item = (uid: string, slot: LayoutItem['slot'], at: [number, number], change: Partial<LayoutItem> = {}): LayoutItem =>
  ({ uid, slot, label: uid, level: 0, at, rot: 0, ...change });

const catalog = {
  version: 1,
  items: [
    fakeDef('lit', { slot: 'bed', tint: 'linen', variants: [{ id: 'lin', name: 'Lin', color: '#eeeeee' }, { id: 'brique', name: 'Brique', color: '#A5674F' }], defaultVariant: 'lin' }),
    fakeDef('commode', { slot: 'dresser', tint: 'oak' }),
    fakeDef('coussin', { slot: 'cushion', tint: 'linen', mount: 'surface' }),
    fakeDef('ancien', { slot: 'armchair' }),
    fakeDef('canape', { slot: 'sofa', tint: 'linen' }), fakeDef('canape_bas', { slot: 'sofa', tint: 'linen' }),
  ],
};
const layout: Layout = {
  version: 1, property: 'boite', zone: 'Test', defaultStyle: 'un',
  items: [
    item('lit', 'bed', [2, 1.5], { variant: 'brique' }),
    item('commode', 'dresser', [1, 2.7]),
    item('coussin_1', 'cushion', [2, 1.2]), item('coussin_2', 'cushion', [2.3, 1.2]), item('coussin_salon', 'cushion', [5, 1]),
    item('fauteuil', 'armchair', [3, 2]),
    item('canape', 'sofa', [5.5, 2]),
  ],
  finishes: { a: { wall: { color: '#ffffff' }, floor: { materialId: 'parquet' } } },
};
const styles: FurnitureStyle[] = [
  { id: 'un', name: 'Un', tagline: '', swatch: [], slots: { sofa: 'canape' } },
  { id: 'deux', name: 'Deux', tagline: '', swatch: [], slots: { sofa: 'canape_bas' } },
];
const ambiance = (id: string, change: Partial<Ambiance> = {}): Ambiance => ({
  id, name: id, tagline: '', swatch: [], style: 'deux', wood: '#aa8855',
  rooms: {
    autre: { wall: { materialId: 'uni', color: '#f0f0f0' } },
    chambre: { wall: { materialId: 'uni', color: '#c5d0bb' }, colors: { bed: '#8c9bab', cushion: ['#111111', '#222222'] } },
  },
  woodwork: { door: { materialId: 'bois', color: '#f4f1ea' }, stairs: { materialId: 'bois' } },
  colors: { sofa: '#445566', cushion: '#333333', armchair: '#777777' },
  light: { sun: 1, sunColor: '#ffffff', ambient: 1 }, ...change,
});
const ambiances = [ambiance('claire'), ambiance('sombre', { style: 'un', rooms: { chambre: { colors: { bed: '#101010' } } }, colors: { cushion: '#202020' }, woodwork: undefined })];
const ctx = layoutContext(layout, catalog, styles, { ambiances, plan });

function frozen<T>(value: T): T {
  if (value && typeof value === 'object') { Object.freeze(value); Object.values(value).forEach(frozen); }
  return value;
}
const start = frozen(initialState(ctx));
const clear = frozen(withAmbiance(ctx, start, 'claire'));
const find = (s: LayoutStateV2, uid: string) => resolveItems(ctx, s).find((r) => r.uid === uid)!;
const color = (s: LayoutStateV2, uid: string) => find(s, uid).variant?.color;

describe('choisir une ambiance', () => {
  test('elle donne le style, les murs, les portes et la couleur de chaque meuble', () => {
    expect(clear).toMatchObject({ ambiance: 'claire', style: 'deux' });
    expect(find(clear, 'canape')).toMatchObject({ def: { id: 'canape_bas' }, variant: { color: '#445566' } });
    expect(color(clear, 'lit')).toBe('#8c9bab');
    expect(finishesOf(ctx, clear)).toEqual({
      a: { wall: { materialId: 'uni', color: '#c5d0bb' }, floor: { materialId: 'parquet' } },
      b: { wall: { materialId: 'uni', color: '#f0f0f0' } },
    });
    expect(houseFinishesOf(ctx, clear)).toEqual({ door: { materialId: 'bois', color: '#f4f1ea' }, stairs: { materialId: 'bois' } });
  });

  test('les bois prennent sa teinte ; un meuble sans partie recolorable garde la sienne', () => {
    expect(color(clear, 'commode')).toBe('#aa8855');
    expect(color(clear, 'fauteuil')).toBe('#eeeeee');
  });

  test('les coussins d’une même pièce alternent, et chaque pièce repart du début', () => {
    expect([color(clear, 'coussin_1'), color(clear, 'coussin_2'), color(clear, 'coussin_salon')]).toEqual(['#111111', '#222222', '#333333']);
  });

  test('sans ambiance, l’aménagement garde ses couleurs', () => {
    expect(start).not.toHaveProperty('ambiance');
    expect(color(start, 'lit')).toBe('#A5674F');
    expect(houseFinishesOf(ctx, start)).toEqual({});
  });

  test('une ambiance inconnue est refusée ; la même, rechoisie, efface les retouches', () => {
    expect(withAmbiance(ctx, start, 'baroque')).toBe(start);
    const touched = recolorItem(ctx, clear, 'lit', '#123456');
    expect(withAmbiance(ctx, touched, 'claire')).toEqual(clear);
  });

  test('déplacer un meuble dans une autre pièce ne le repeint pas', () => {
    expect(color(moveItems(ctx, clear, { coussin_1: { at: [6, 1] } }), 'coussin_1')).toBe('#111111');
  });
});

describe('retoucher après une ambiance', () => {
  test('le choix du visiteur passe avant l’ambiance : meuble, mur, porte', () => {
    let s = recolorItem(ctx, clear, 'lit', '#123456');
    s = setRoomFinish(s, 'a', { wall: { materialId: 'uni', color: '#654321' } });
    s = setHouseFinish(s, 'door', { materialId: 'bois', color: '#000000' });
    expect(color(s, 'lit')).toBe('#123456');
    expect(finishesOf(ctx, s).a.wall?.color).toBe('#654321');
    expect(houseFinishesOf(ctx, s)).toEqual({ door: { materialId: 'bois', color: '#000000' }, stairs: { materialId: 'bois' } });
    expect(houseFinishesOf(ctx, setHouseFinish(s, 'door', null))).toEqual(houseFinishesOf(ctx, clear));
    expect(setHouseFinish(clear, 'door', null)).toBe(clear);
  });

  test('une autre ambiance efface les couleurs, garde places, retraits, ajouts et façade', () => {
    let s = recolorItem(ctx, moveItems(ctx, removeItems(ctx, clear, ['commode']), { lit: { at: [1, 1], rot: 90 } }), 'lit', '#123456');
    s = setRoomFinish(s, 'b', { floor: { materialId: 'beton' } });
    s = setHouseFinish(setHouseFinish(s, 'door', { materialId: 'bois', color: '#000000' }), 'facade', { materialId: 'enduit', color: '#ffeedd' });
    const added = addItem(ctx, s, { model: 'coussin', level: 0, at: [5, 2], rot: 0 });
    const next = withAmbiance(ctx, frozen(added.state), 'sombre');
    expect(next).toMatchObject({ ambiance: 'sombre', style: 'un', finishes: {}, house: { facade: { materialId: 'enduit', color: '#ffeedd' } } });
    expect(find(next, 'lit')).toMatchObject({ at: [1, 1], rot: 90, variant: { color: '#101010' } });
    expect(find(next, 'commode').hidden).toBe(true);
    expect(color(next, added.uid)).toBe('#202020');
    expect(Object.keys(next.house!)).toEqual(['facade']);
  });

  test('revenir à la maison telle qu’elle est', () => {
    const s = withAmbiance(ctx, recolorItem(ctx, clear, 'lit', '#123456'), null);
    expect(s).toEqual(start);
    expect(JSON.stringify(s)).toBe(JSON.stringify(start));
  });

  test('changer seulement de style, ou remeubler, garde l’ambiance et les peintures', () => {
    const painted = setHouseFinish(setRoomFinish(clear, 'a', { wall: { color: '#654321' } }), 'roof', { materialId: 'ardoise' });
    expect(withStyle(ctx, painted, 'un')).toMatchObject({ ambiance: 'claire', style: 'un', finishes: painted.finishes });
    expect(refurnished(ctx, removeItems(ctx, painted, ['lit']), 'un')).toEqual({ ...painted, style: 'un' });
  });

  test('peindre plusieurs pièces d’un coup', () => {
    const s = setRoomFinishes(start, ['a', 'b'], { wall: { materialId: 'uni', color: '#abcdef' } });
    expect(Object.values(s.finishes)).toEqual([{ wall: { materialId: 'uni', color: '#abcdef' } }, { wall: { materialId: 'uni', color: '#abcdef' } }]);
    expect(setRoomFinishes(s, ['a', 'b'], null)).toEqual(start);
    expect(setRoomFinishes(start, [], null)).toBe(start);
  });
});

describe('couleur libre d’un meuble', () => {
  test('acceptée si le meuble a une partie recolorable, en minuscules', () => {
    expect(find(recolorItem(ctx, start, 'canape', '#A1B2C3'), 'canape').variant).toEqual({ id: '#a1b2c3', name: 'Couleur libre', color: '#a1b2c3' });
    expect(recolorItem(ctx, start, 'fauteuil', '#a1b2c3')).toBe(start);
    for (const bad of ['#fff', 'red', '#12345g', '']) expect(recolorItem(ctx, start, 'canape', bad), bad).toBe(start);
  });

  test('la couleur d’un coloris du catalogue porte son nom', () => {
    expect(find(recolorItem(ctx, start, 'lit', '#a5674f'), 'lit').variant).toMatchObject({ id: 'brique', name: 'Brique' });
  });

  test('remplacer un meuble : le nouveau prend la couleur de l’ambiance', () => {
    const s = replaceItem(ctx, recolorItem(ctx, clear, 'canape', '#123456'), 'canape', 'canape');
    expect(find(s, 'canape')).toMatchObject({ def: { id: 'canape' }, variant: { color: '#445566' } });
  });
});

describe('meubles ajoutés', () => {
  test('ils prennent la couleur de la pièce où on les pose, sauf si on en demande une', () => {
    const one = addItem(ctx, clear, { model: 'coussin', level: 0, at: [2, 2], rot: 0 });
    expect(color(one.state, one.uid)).toBe('#111111');
    const two = addItem(ctx, one.state, { model: 'coussin', level: 0, at: [2.5, 2], rot: 0 });
    expect(color(two.state, two.uid)).toBe('#222222');
    const chosen = addItem(ctx, clear, { model: 'coussin', level: 0, at: [2, 2], rot: 0, variant: 'fonce' });
    expect(color(chosen.state, chosen.uid)).toBe('#333333');
    expect(addItem(ctx, start, { model: 'coussin', level: 0, at: [2, 2], rot: 0 }).state.added[0]).not.toHaveProperty('variant');
  });

  test('leur copie garde leur couleur ; un autre modèle prend celle de la pièce', () => {
    const { state, uid } = addItem(ctx, clear, { model: 'canape', level: 0, at: [5, 1], rot: 0 });
    const free = recolorItem(ctx, state, uid, '#0a0b0c');
    const copy = duplicateItem(ctx, free, uid, { at: [6, 1] })!;
    expect(color(copy.state, copy.uid)).toBe('#0a0b0c');
    expect(color(replaceItem(ctx, free, uid, 'canape_bas'), uid)).toBe('#445566');
  });
});

describe('enregistrer et partager', () => {
  const surface = (id: string, target: MaterialDef['target']): MaterialDef => ({ id, name: id, target, family: 'f', color: '#ffffff', roughness: 1, metalness: 0 });
  const materials = [surface('uni', 'wall'), surface('parquet', 'floor'), surface('bois', 'woodwork'), surface('enduit', 'facade'), surface('ardoise', 'roof')];
  const rules = { ctx, plan, materials };
  let full = recolorItem(ctx, clear, 'lit', '#123456');
  full = setRoomFinish(full, 'b', { wall: { color: '#0f0f0f' }, floor: { materialId: 'parquet', color: '#d9b98a' } });
  full = setHouseFinish(setHouseFinish(full, 'shutter', { materialId: 'bois', color: '#2f4439' }), 'roof', { materialId: 'ardoise' });
  full = addItem(ctx, full, { model: 'coussin', level: 0, at: [2, 2], rot: 0, variant: '#abcdef' }).state;

  test('tout revient à l’identique, par le navigateur comme par un lien', async () => {
    expect(readState(JSON.parse(JSON.stringify(full)), rules, 'strict')).toEqual({ state: full, dropped: 0 });
    const read = await decodeShare(await encodeShare(full), { catalog, plan, layout, styles, ambiances, materials });
    expect(read).toEqual({ ok: true, state: full });
    if (read.ok) expect(JSON.stringify(read.state)).toBe(JSON.stringify(full));
  });

  test.each<[string, Partial<Record<keyof LayoutStateV2, unknown>>]>([
    ['ambiance inconnue', { ambiance: 'baroque' }],
    ['ambiance qui n’est pas un texte', { ambiance: { id: 'claire' } }],
    ['ambiance __proto__', { ambiance: '__proto__' }],
    ['partie inconnue', { house: { cheminee: { materialId: 'bois' } } }],
    ['murs dans la maison', { house: { wall: { materialId: 'uni' } } }],
    ['matière d’une autre partie', { house: { facade: { materialId: 'bois' } } }],
    ['couleur piégée', { house: { door: { materialId: 'bois', color: 'red;background:url(//x)' } } }],
    ['sans matière', { house: { door: { color: '#ffffff' } } }],
    ['maison qui est une liste', { house: [] }],
    ['couleur libre sur un meuble qui ne se teinte pas', { overrides: { fauteuil: { variant: '#a1b2c3' } } }],
    ['couleur mal formée', { overrides: { lit: { variant: '#12' } } }],
    ['teinte de sol fausse', { finishes: { b: { floor: { materialId: 'parquet', color: 'chêne' } } } }],
  ])('%s : refusée dans un lien, écartée dans le navigateur', (_name, change) => {
    const raw = JSON.parse(JSON.stringify({ ...full, ...change })) as unknown;
    expect(() => readState(raw, rules, 'strict')).toThrow();
    const { state, dropped } = readState(raw, rules, 'lenient');
    expect(dropped).toBeGreaterThan(0);
    expect(readState(state, rules, 'strict')).toEqual({ state, dropped: 0 });
  });

  test('une clé __proto__ dans la maison ne passe pas', () => {
    const raw = JSON.parse(`{"version":2,"style":"un","emptied":false,"overrides":{},"added":[],"finishes":{},"house":{"__proto__":{"materialId":"bois"}}}`) as unknown;
    expect(() => readState(raw, rules, 'strict')).toThrow();
    expect(readState(raw, rules, 'lenient').state).toEqual(start);
  });
});
