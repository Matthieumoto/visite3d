import { describe, expect, test } from 'vitest';
import type { FurnitureStyle, Layout, LayoutItem, LayoutStateV2 } from '../types';
import { fakeDef, realCatalog, realLayout, realPresets } from './__fixtures__/realData';
import {
  addItem, duplicateItem, finishesOf, initialState, layoutContext, missingItems, moveItems, recolorItem, refurnished, removeItems,
  replaceItem, resetItem, resolveItems, restoreItem, setRoomFinish, withEmptied, withStyle,
} from './state';

const item = (uid: string, change: Partial<LayoutItem> = {}): LayoutItem => ({ uid, slot: 'sofa', label: uid, level: 0, at: [1, 1], rot: 0, ...change });
const style = (id: string, slots: FurnitureStyle['slots']): FurnitureStyle => ({ id, name: id, tagline: '', swatch: [], slots });

const catalog = {
  version: 1,
  items: [
    fakeDef('sofa_a', { slot: 'sofa' }), fakeDef('sofa_b', { slot: 'sofa' }), fakeDef('sofa_c', { slot: 'sofa', variants: [], defaultVariant: '' }),
    fakeDef('tapis_a', { slot: 'rug', mount: 'rug' }), fakeDef('tapis_b', { slot: 'rug', mount: 'rug' }),
    fakeDef('evier', { slot: 'kitchen_base' }), fakeDef('vide', { slot: 'desk', file: null }), fakeDef('vieux', { slot: 'desk', hidden: true }),
    fakeDef('pommier', { slot: 'tree', category: 'outdoor' }),
  ],
};
const layout: Layout = {
  version: 1, property: 'test', zone: 'Test', defaultStyle: 'un',
  items: [
    item('canape'),
    item('canape_impose', { model: 'sofa_b', variant: 'fonce' }),
    item('tapis', { slot: 'rug' }),
    item('evier', { slot: 'kitchen_base', model: 'evier', fixed: true, z: 0.1 }),
  ],
  finishes: { sejour: { wall: { color: '#ffffff' }, floor: { materialId: 'parquet' } } },
};
const styles = [style('un', { sofa: 'sofa_a', rug: 'tapis_b' }), style('deux', { sofa: 'sofa_c' })];
const ctx = layoutContext(layout, catalog, styles);

/** Fige tout l'état : une modification sur place ferait échouer le test. */
function frozen<T>(value: T): T {
  if (value && typeof value === 'object') { Object.freeze(value); Object.values(value).forEach(frozen); }
  return value;
}
const start = frozen(initialState(ctx));
const modelOf = (s: LayoutStateV2, uid: string) => resolveItems(ctx, s).find((r) => r.uid === uid)?.def.id;
const find = (s: LayoutStateV2, uid: string) => resolveItems(ctx, s).find((r) => r.uid === uid)!;

describe('état de départ', () => {
  test('prend le style du bien, ou le premier style connu', () => {
    expect(start).toEqual({ version: 2, style: 'un', emptied: false, overrides: {}, added: [], finishes: {} });
    expect(initialState(layoutContext({ ...layout, defaultStyle: 'inconnu' }, catalog, styles)).style).toBe('un');
    expect(initialState(layoutContext({ ...layout, defaultStyle: 'inconnu' }, catalog, [])).style).toBe('');
  });

  test('le vrai aménagement donne un modèle à chaque emplacement, dans l’ordre du fichier', () => {
    const real = layoutContext(realLayout(), realCatalog(), realPresets().furnitureStyles ?? []);
    const resolved = resolveItems(real, initialState(real));
    const missing = missingItems(real, initialState(real));
    expect(resolved.length + missing.length).toBe(real.layout.items.length);
    expect(resolved.map((r) => r.uid)).toEqual(real.layout.items.map((i) => i.uid).filter((u) => !missing.some((m) => m.uid === u)));
  });
});

describe('choix du modèle', () => {
  test('modèle imposé, sinon style, sinon premier meuble utilisable de l’emplacement', () => {
    expect(modelOf(start, 'canape')).toBe('sofa_a');
    expect(modelOf(start, 'canape_impose')).toBe('sofa_b');
    expect(modelOf({ ...start, style: 'deux' }, 'tapis')).toBe('tapis_a');
  });

  test('un modèle imposé absent du catalogue est ignoré et signalé, sans gêner les autres', () => {
    const broken = layoutContext({ ...layout, items: [item('x', { model: 'disparu' }), item('canape')] }, catalog, styles);
    const s = initialState(broken);
    expect(resolveItems(broken, s).map((r) => r.uid)).toEqual(['canape']);
    expect(missingItems(broken, s)).toEqual([{ uid: 'x', label: 'x' }]);
  });

  test('ni meuble factice, ni meuble caché ne sert de remplaçant', () => {
    const desk = layoutContext({ ...layout, items: [item('bureau', { slot: 'desk' })] }, catalog, styles);
    expect(missingItems(desk, initialState(desk)).map((m) => m.uid)).toEqual(['bureau']);
  });

  test('le coloris vient de l’utilisateur, sinon de l’aménagement, sinon du catalogue', () => {
    expect(find(start, 'canape').variant?.id).toBe('clair');
    expect(find(start, 'canape_impose').variant?.id).toBe('fonce');
    expect(find(recolorItem(ctx, start, 'canape_impose', 'clair'), 'canape_impose').variant?.id).toBe('clair');
    expect(find(replaceItem(ctx, start, 'canape', 'sofa_c'), 'canape').variant).toBeNull();
  });
});

describe('ajouter et dupliquer', () => {
  test('les ajouts viennent après les meubles d’origine, avec un uid unique', () => {
    const a = addItem(ctx, start, { model: 'sofa_b', level: 1, at: [1.23456, 2], rot: 400 });
    const b = addItem(ctx, frozen(a.state), { model: 'tapis_a', level: 0, at: [0, 0], rot: 0, z: 0.2, variant: 'fonce' });
    expect(a.uid).not.toBe(b.uid);
    expect(resolveItems(ctx, b.state).map((r) => r.uid)).toEqual([...layout.items.map((i) => i.uid), a.uid, b.uid]);
    expect(find(b.state, a.uid)).toMatchObject({ origin: 'added', level: 1, at: [1.235, 2], rot: 40, hidden: false });
    expect(find(b.state, a.uid).item).toMatchObject({ uid: a.uid, slot: 'sofa', label: 'sofa_b', level: 1 });
    expect(find(b.state, b.uid)).toMatchObject({ z: 0.2, variant: { id: 'fonce' } });
  });

  test('l’uid d’un ajout supprimé n’entre jamais en conflit avec un autre', () => {
    const a = addItem(ctx, start, { model: 'sofa_b', level: 0, at: [0, 0], rot: 0 });
    const b = addItem(ctx, a.state, { model: 'sofa_b', level: 0, at: [1, 0], rot: 0 });
    const c = addItem(ctx, removeItems(ctx, b.state, [a.uid]), { model: 'sofa_b', level: 0, at: [2, 0], rot: 0 });
    expect(new Set(c.state.added.map((x) => x.uid)).size).toBe(2);
  });

  test('dupliquer copie le modèle affiché, le coloris et la rotation', () => {
    const turned = moveItems(ctx, recolorItem(ctx, start, 'canape', 'fonce'), { canape: { at: [3, 3], rot: 90 } });
    const copy = duplicateItem(ctx, turned, 'canape', { at: [4, 3] })!;
    expect(find(copy.state, copy.uid)).toMatchObject({ def: { id: 'sofa_a' }, at: [4, 3], rot: 90, variant: { id: 'fonce' } });
    expect(duplicateItem(ctx, start, 'inconnu', { at: [0, 0] })).toBeNull();
  });
});

describe('modifier', () => {
  test('retirer masque un meuble d’origine, remettre le rend ; un ajout retiré disparaît', () => {
    const removed = removeItems(ctx, start, ['canape']);
    expect(find(removed, 'canape').hidden).toBe(true);
    expect(restoreItem(ctx, removed, 'canape')).toEqual(start);
    const added = addItem(ctx, start, { model: 'sofa_b', level: 0, at: [0, 0], rot: 0 });
    expect(removeItems(ctx, added.state, [added.uid]).added).toEqual([]);
  });

  test('un uid inconnu ne change rien', () => {
    expect(removeItems(ctx, start, ['zut'])).toBe(start);
    expect(moveItems(ctx, start, { zut: { at: [0, 0] } })).toBe(start);
    expect(recolorItem(ctx, start, 'zut', 'clair')).toBe(start);
    expect(replaceItem(ctx, start, 'zut', 'sofa_b')).toBe(start);
    expect(restoreItem(ctx, start, 'zut')).toBe(start);
  });

  test('remplacer oublie le coloris et remet le meuble s’il était retiré ; un modèle inutilisable est refusé', () => {
    const before = removeItems(ctx, recolorItem(ctx, start, 'canape', 'fonce'), ['canape']);
    expect(replaceItem(ctx, frozen(before), 'canape', 'sofa_b').overrides.canape).toEqual({ model: 'sofa_b' });
    expect(replaceItem(ctx, start, 'canape', 'vide')).toBe(start);
    const tinted = recolorItem(ctx, start, 'canape_impose', 'clair');
    expect(replaceItem(ctx, tinted, 'canape_impose', find(tinted, 'canape_impose').def.id)).toBe(tinted);
    const added = addItem(ctx, start, { model: 'sofa_a', level: 0, at: [0, 0], rot: 0, variant: 'fonce' });
    expect(replaceItem(ctx, frozen(added.state), added.uid, 'sofa_b').added[0]).toEqual({ uid: added.uid, model: 'sofa_b', level: 0, at: [0, 0], rot: 0 });
  });

  test('déplacer plusieurs objets d’un coup, au millimètre et au dixième de degré', () => {
    const added = addItem(ctx, start, { model: 'sofa_a', level: 0, at: [0, 0], rot: 0 });
    const s = moveItems(ctx, frozen(added.state), { canape: { at: [2.00049, 3], rot: 370.04 }, [added.uid]: { at: [5, 5], z: 0.4 } });
    expect(s.overrides.canape).toEqual({ at: [2, 3], rot: 10 });
    expect(s.added[0]).toMatchObject({ at: [5, 5], rot: 0, z: 0.4 });
  });

  test('un coloris inconnu est refusé', () => {
    expect(recolorItem(ctx, start, 'canape', 'fluo')).toBe(start);
  });

  test('réinitialiser un meuble efface ses modifications', () => {
    const s = moveItems(ctx, replaceItem(ctx, start, 'canape', 'sofa_b'), { canape: { at: [9, 9] } });
    expect(resetItem(ctx, s, 'canape')).toEqual(start);
    expect(resetItem(ctx, start, 'canape')).toBe(start);
  });
});

describe('vider, remeubler, changer de style', () => {
  const visible = (s: LayoutStateV2) => resolveItems(ctx, s).filter((r) => !r.hidden).map((r) => r.uid);

  test('vider met de côté les meubles d’origine et les ajouts ; les équipements fixes et les arbres restent', () => {
    const sofa = addItem(ctx, start, { model: 'sofa_a', level: 0, at: [0, 0], rot: 0, z: 0.4 });
    const tree = addItem(ctx, sofa.state, { model: 'pommier', level: 0, at: [9, 9], rot: 0 });
    const emptied = withEmptied(frozen(tree.state), true);
    expect(visible(emptied)).toEqual(['evier', tree.uid]);
    expect(withEmptied(emptied, true)).toBe(emptied);
    // Aller-retour : le même aménagement, écrit pareil.
    expect(JSON.stringify(withEmptied(frozen(emptied), false))).toBe(JSON.stringify(tree.state));
  });

  test('ce qu’on ajoute dans la maison vide reste sous les yeux, jusqu’à ce qu’on la vide de nouveau', () => {
    const before = addItem(ctx, start, { model: 'sofa_a', level: 0, at: [0, 0], rot: 0 });
    const mine = addItem(ctx, withEmptied(before.state, true), { model: 'sofa_b', level: 0, at: [3, 3], rot: 0 });
    expect(visible(mine.state)).toEqual(['evier', mine.uid]);
    expect(visible(withEmptied(withEmptied(mine.state, false), true))).toEqual(['evier']);
  });

  test('ce qu’on déplace ou remplace dans la maison vide est noté, pour passer avant les meubles qui reviendront', () => {
    const tree = addItem(ctx, moveItems(ctx, start, { evier: { rot: 90 } }), { model: 'pommier', level: 0, at: [9, 9], rot: 0 });
    const emptied = frozen(withEmptied(tree.state, true));
    expect(emptied.overrides).toEqual({ evier: { rot: 90 } });
    const moved = moveItems(ctx, emptied, { evier: { at: [2, 2] }, [tree.uid]: { at: [8, 8] } });
    expect(moved.overrides).toEqual({ evier: { at: [2, 2], rot: 90, recent: true } });
    expect(moved.added).toEqual([{ ...tree.state.added[0], at: [8, 8] }]);
    expect(replaceItem(ctx, emptied, 'evier', 'sofa_a').overrides.evier).toEqual({ model: 'sofa_a', rot: 90, recent: true });
    expect(replaceItem(ctx, emptied, tree.uid, 'sofa_a').added[0]).not.toHaveProperty('away');
    // Au retour des meubles, la note s'efface : il ne reste que le choix du visiteur.
    expect(withEmptied(frozen(moved), false)).toEqual(moveItems(ctx, tree.state, { evier: { at: [2, 2] }, [tree.uid]: { at: [8, 8] } }));
  });

  test('une couleur choisie dans la maison vide n’est pas notée : elle ne gêne personne', () => {
    expect(recolorItem(ctx, withEmptied(start, true), 'evier', 'fonce').overrides).toEqual({ evier: { variant: 'fonce' } });
  });

  test('une sauvegarde d’avant, sans la marque, montre ses ajouts comme avant', () => {
    const { state, uid } = addItem(ctx, start, { model: 'sofa_a', level: 0, at: [0, 0], rot: 0 });
    expect(visible({ ...state, emptied: true })).toEqual(['evier', uid]);
  });

  test('changer de style ne touche que les emplacements sans modèle imposé dont le style a un meuble', () => {
    const custom = moveItems(ctx, replaceItem(ctx, recolorItem(ctx, start, 'canape_impose', 'clair'), 'canape', 'sofa_b'), { canape: { at: [7, 7] } });
    const s = withStyle(ctx, frozen(custom), 'deux');
    expect(s.style).toBe('deux');
    expect(modelOf(s, 'canape')).toBe('sofa_c');
    expect(find(s, 'canape').at).toEqual([7, 7]);
    expect(find(s, 'canape_impose')).toMatchObject({ def: { id: 'sofa_b' }, variant: { id: 'clair' } });
    // Le style « deux » n'a pas de tapis : celui qu'on voyait reste.
    expect(modelOf(s, 'tapis')).toBe('tapis_b');
    expect(modelOf(withStyle(ctx, s, 'un'), 'tapis')).toBe('tapis_b');
  });

  test('le même modèle dans le nouveau style garde la couleur choisie, un autre modèle la perd', () => {
    const more = layoutContext(layout, catalog, [...styles, style('trois', { sofa: 'sofa_a' })]);
    const dark = recolorItem(more, start, 'canape', 'fonce');
    expect(resolveItems(more, withStyle(more, frozen(dark), 'trois'))[0]).toMatchObject({ def: { id: 'sofa_a' }, variant: { id: 'fonce' } });
    expect(withStyle(more, dark, 'deux').overrides.canape).toBeUndefined();
  });

  test('un retrait et un ajout survivent au changement de style ; un style inconnu est refusé', () => {
    const added = addItem(ctx, removeItems(ctx, start, ['canape']), { model: 'sofa_b', level: 0, at: [0, 0], rot: 0 });
    const s = withStyle(ctx, added.state, 'deux');
    expect(find(s, 'canape').hidden).toBe(true);
    expect(modelOf(s, added.uid)).toBe('sofa_b');
    expect(withStyle(ctx, start, 'baroque')).toBe(start);
  });

  test('remeubler revient à l’aménagement d’origine mais garde peinture et sols', () => {
    const painted = setRoomFinish(start, 'sejour', { wall: { color: '#123456' } });
    const added = addItem(ctx, removeItems(ctx, painted, ['canape']), { model: 'sofa_b', level: 0, at: [0, 0], rot: 0 });
    expect(refurnished(ctx, withEmptied(added.state, true), 'deux')).toEqual({ ...painted, style: 'deux' });
  });
});

describe('finitions par pièce', () => {
  test('mur et sol se règlent séparément, et complètent l’origine', () => {
    const s = setRoomFinish(setRoomFinish(start, 'sejour', { wall: { color: '#112233' } }), 'ch1', { floor: { materialId: 'moquette' } });
    expect(finishesOf(ctx, frozen(s))).toEqual({
      sejour: { wall: { color: '#112233' }, floor: { materialId: 'parquet' } },
      ch1: { floor: { materialId: 'moquette' } },
    });
  });

  test('null efface le choix de l’utilisateur et rend la finition d’origine', () => {
    const s = setRoomFinish(start, 'sejour', { floor: { materialId: 'beton' } });
    expect(setRoomFinish(frozen(s), 'sejour', null)).toEqual(start);
    expect(finishesOf(ctx, start).sejour).toEqual(layout.finishes!.sejour);
    expect(setRoomFinish(start, 'cave', null)).toBe(start);
  });
});

describe('un style aux meubles plus grands', () => {
  const sized = layoutContext(
    {
      ...layout, defaultStyle: 'petit',
      items: [
        item('canape', { at: [2, 1.54] }), item('tourne', { at: [0.46, 3], rot: 90 }), item('impose', { model: 'petit_canape', at: [5, 1.54] }),
        item('table', { slot: 'dining_table', at: [3, 3] }),
      ],
    },
    {
      version: 1,
      items: [
        fakeDef('petit_canape', { slot: 'sofa', dimensions: [2, 0.8, 0.9] }), fakeDef('grand_canape', { slot: 'sofa', dimensions: [2.2, 0.8, 1.1] }),
        fakeDef('petite_table', { slot: 'dining_table', dimensions: [1.4, 0.75, 0.8] }), fakeDef('grande_table', { slot: 'dining_table', dimensions: [1.8, 0.75, 1] }),
      ],
    },
    [style('petit', { sofa: 'petit_canape', dining_table: 'petite_table' }), style('grand', { sofa: 'grand_canape', dining_table: 'grande_table' })],
  );
  const small = frozen(initialState(sized)), big = frozen(withStyle(sized, small, 'grand'));
  const placeOf = (s: LayoutStateV2, uid: string) => resolveItems(sized, s).find((r) => r.uid === uid)!.at;

  test('dans le style de départ, chaque meuble est exactement où le fichier le place', () => {
    expect(['canape', 'tourne', 'impose', 'table'].map((uid) => placeOf(small, uid))).toEqual([[2, 1.54], [0.46, 3], [5, 1.54], [3, 3]]);
  });

  test('un meuble adossé garde son dos au mur, une table garde son centre', () => {
    expect(placeOf(big, 'canape')).toEqual([2, 1.44]);
    expect(placeOf(big, 'tourne')).toEqual([0.56, 3]);
    expect(placeOf(big, 'table')).toEqual([3, 3]);
  });

  test('un modèle imposé ne bouge pas, un meuble placé à la main non plus', () => {
    expect(placeOf(big, 'impose')).toEqual([5, 1.54]);
    expect(placeOf(moveItems(sized, big, { canape: { at: [1.2, 1.3] } }), 'canape')).toEqual([1.2, 1.3]);
  });
});
