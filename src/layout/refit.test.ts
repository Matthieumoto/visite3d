import { describe, expect, test } from 'vitest';
import type { FurnitureDef, Layout, LayoutStateV2, Point2 } from '../types';
import { boxPlan, placed } from './__fixtures__/boxPlan';
import { fakeDef, realCatalog, realLayout, realPlan, realPresets } from './__fixtures__/realData';
import { arrange, follow } from './arrangement';
import { levelSpace } from './level';
import { blockersOf, isFree, shutsDoor, touches } from './placement';
import { ROOTED, swapPose } from './bodies';
import { supportOf } from './support';
import { adaptModels, refilled, refit } from './refit';
import {
  addItem, initialState, isPlaced, isUsable, layoutContext, moveItems, recolorItem, replaceItem, resolveItems, restoreItem, removeItems, staysPut,
  withAmbiance, withEmptied, withStyle, type LayoutContext, type NewItem,
} from './state';

const layout: Layout = {
  version: 1, property: 'boite', zone: 'Test', defaultStyle: '',
  items: [
    { uid: 'canape', slot: 'sofa', model: 'canape', label: 'Canapé', level: 0, at: [2.6, 2.54], rot: 0 },
    // Rangée trop loin sous la table par le fichier d'origine : on n'y touche pas.
    { uid: 'table', slot: 'dining_table', model: 'table', label: 'Table', level: 0, at: [5.5, 1.5], rot: 0 },
    { uid: 'chaise', slot: 'chair', model: 'chaise', label: 'Chaise', level: 0, at: [5.5, 1.35], rot: 180 },
  ],
};
const catalog = {
  version: 1,
  items: [
    fakeDef('canape', { slot: 'sofa', dimensions: [2, 0.8, 0.9] }),
    fakeDef('canape_angle', { slot: 'sofa', dimensions: [2.6, 0.8, 1.5] }),
    fakeDef('table', { slot: 'dining_table', dimensions: [1.4, 0.75, 0.8] }),
    fakeDef('chaise', { slot: 'chair', dimensions: [0.45, 0.9, 0.5] }),
    fakeDef('coffre', { dimensions: [0.8, 0.5, 0.5] }),
    fakeDef('enorme', { slot: 'sofa', dimensions: [6, 0.8, 2.9] }),
    fakeDef('etagere_murale', { slot: 'shelf', mount: 'wall', mountHeight: 1.4, dimensions: [0.8, 0.3, 0.2] }),
    fakeDef('etagere_large', { slot: 'shelf', mount: 'wall', mountHeight: 1.4, dimensions: [1.2, 0.3, 0.2] }),
    fakeDef('etagere_profonde', { slot: 'shelf', mount: 'wall', mountHeight: 1.4, dimensions: [0.8, 0.3, 0.3] }),
    fakeDef('bibliotheque', { slot: 'shelf', dimensions: [0.8, 1.8, 0.35] }),
    fakeDef('vase', { slot: 'shelf', mount: 'surface', dimensions: [0.2, 0.3, 0.2] }),
    fakeDef('pont', { slot: 'bath_accessory', category: 'bathroom', mount: 'surface', dimensions: [0.75, 0.19, 0.21] }),
    fakeDef('bougies', { slot: 'bath_accessory', category: 'bathroom', mount: 'surface', dimensions: [0.3, 0.13, 0.15] }),
    fakeDef('baignoire', { slot: 'bathtub', dimensions: [1.7, 0.85, 0.86], surfaces: [0.75] }),
  ] satisfies FurnitureDef[],
};
const ctx = layoutContext(layout, catalog, []);
const space = levelSpace(boxPlan(), 0);
const spaceOf = () => space;
const start = initialState(ctx);

const bodyOf = (state: LayoutStateV2, uid: string) => arrange(resolveItems(ctx, state), spaceOf).get(uid)!;
const freeIn = (state: LayoutStateV2, uid: string) => {
  const all = [...arrange(resolveItems(ctx, state), spaceOf).values()];
  return isFree({ space, others: all.filter((b) => b.uid !== uid) }, all.find((b) => b.uid === uid)!);
};

describe('un meuble qui change ne reste pas dans un autre', () => {
  test('sa place a été prise entre-temps : il se met juste à côté', () => {
    const removed = removeItems(ctx, start, ['canape']);
    const { state } = addItem(ctx, removed, { model: 'coffre', level: 0, at: [1.8, 2.7], rot: 0 });
    const back = restoreItem(ctx, state, 'canape');
    expect(freeIn(back, 'canape')).toBe(false);
    const fixed = refit(ctx, back, ['canape'], spaceOf);
    expect(freeIn(fixed, 'canape')).toBe(true);
    expect(Math.hypot(bodyOf(fixed, 'canape').pose.x - 2.6, bodyOf(fixed, 'canape').pose.y - 2.54)).toBeLessThan(1.5);
  });

  test('remplacé par un plus grand : il recule jusqu’à tenir', () => {
    const state = replaceItem(ctx, moveItems(ctx, start, { canape: { at: [1.05, 2.54] } }), 'canape', 'canape_angle');
    expect(freeIn(state, 'canape')).toBe(false);
    expect(freeIn(refit(ctx, state, ['canape'], spaceOf), 'canape')).toBe(true);
  });

  test('rien ne convient : il reste où il est, l’utilisateur pourra le déplacer', () => {
    const state = replaceItem(ctx, start, 'canape', 'enorme');
    expect(refit(ctx, state, ['canape'], spaceOf)).toBe(state);
  });

  test('l’aménagement d’origine n’est pas retouché tant que l’utilisateur n’y a rien changé', () => {
    expect(freeIn(start, 'chaise')).toBe(false);
    expect(refit(ctx, start, ['chaise', 'table', 'canape', 'inconnu'], spaceOf)).toBe(start);
  });

  test('vrai aménagement : changer de style ne déplace rien', () => {
    const [real, plan] = [layoutContext(realLayout(), realCatalog(), realPresets().furnitureStyles ?? []), realPlan()];
    const spaces = new Map(plan.levels.map((l) => [l.index, levelSpace(plan, l.index)]));
    for (const style of real.styles.keys()) {
      const state = withStyle(real, initialState(real), style);
      expect(refit(real, state, [...real.origin.keys()], (level) => spaces.get(level) ?? null), style).toBe(state);
    }
  });
});

const plan = realPlan(), presets = realPresets();
const real = layoutContext(realLayout(), realCatalog(), presets.furnitureStyles ?? [], { ambiances: presets.ambiances ?? [], plan });
const spaces = new Map(plan.levels.map((l) => [l.index, levelSpace(plan, l.index)]));
const levels = (level: number) => spaces.get(level) ?? null;
const ids = [...real.ambiances.keys()];
const apply = (state: LayoutStateV2, id: string | null) => adaptModels(real, state, withAmbiance(real, state, id), levels);

describe('vrai aménagement : les ambiances se succèdent', () => {
  test('le résultat ne dépend pas de celles qu’on a essayées avant, et on revient au point de départ', () => {
    const tour = [...ids, ...[...ids].reverse()].reduce((state, id) => {
      const next = apply(state, id);
      expect(next, id).toEqual(withAmbiance(real, initialState(real), id));
      return next;
    }, initialState(real));
    expect(apply(tour, null)).toEqual(initialState(real));
  });

  test('un meuble recoloré par le visiteur ne fait pas bouger ses voisins', () => {
    const painted = ['ch1_chevet_o', 'ch1_chevet_e', 'ch1_lit'].reduce((s, uid) => recolorItem(real, s, uid, '#336699'), initialState(real));
    for (const id of ids) expect(apply(painted, id).overrides, id).toEqual({});
  });

  test('un lit déplacé à la main garde sa tête contre le mur, d’une ambiance à l’autre', () => {
    const bed = resolveItems(real, initialState(real)).find((r) => r.uid === 'ch1_lit')!;
    const moved = moveItems(real, initialState(real), { ch1_lit: { at: [bed.at[0] - 0.05, bed.at[1]] } });
    const head = (state: LayoutStateV2) => {
      const { pose, size } = arrange(resolveItems(real, state), levels).get('ch1_lit')!;
      expect(pose.rot).toBe(bed.rot);
      return pose.y + size[2] / 2;
    };
    const wall = head(moved);
    ids.reduce((state, id) => {
      const next = apply(state, id);
      expect(head(next), id).toBeCloseTo(wall, 2);
      return next;
    }, moved);
  });
});

describe('remettre les meubles dans une maison vidée', () => {
  const furnished: Layout = {
    ...layout,
    items: [
      { uid: 'canape', slot: 'sofa', model: 'canape', label: 'Canapé', level: 0, at: [2.6, 2.54], rot: 0 },
      { uid: 'table', slot: 'dining_table', model: 'table', label: 'Table', level: 0, at: [5.5, 1.5], rot: 0 },
      { uid: 'chaise', slot: 'chair', model: 'chaise', label: 'Chaise', level: 0, at: [5.5, 0.95], rot: 180 },
      { uid: 'vase', slot: 'shelf', model: 'vase', label: 'Vase', level: 0, at: [5.2, 1.5], rot: 0 },
      { uid: 'cadre', slot: 'shelf', model: 'etagere_murale', label: 'Étagère', level: 0, at: [3.4, 0.104], rot: 180 },
    ],
  };
  const home = layoutContext(furnished, catalog, []);
  const empty = withEmptied(initialState(home), true);
  const put = (...items: Omit<NewItem, 'level'>[]) => items.reduce((s, item) => addItem(home, s, { level: 0, ...item }).state, empty);
  const bodies = (state: LayoutStateV2) => arrange(resolveItems(home, state), spaceOf);
  const back = (state: LayoutStateV2) => refilled(home, state, spaceOf);
  const left = (state: LayoutStateV2) => Object.keys(state.overrides).filter((uid) => state.overrides[uid].removed);

  test('sans rien d’ajouté, chaque meuble revient exactement où il était', () => {
    expect(back(empty)).toEqual(initialState(home));
    const full = initialState(home);
    expect(back(full)).toBe(full);
  });

  test('un meuble du visiteur loin des autres ne change rien pour eux', () => {
    expect(back(put({ model: 'coffre', at: [0.6, 0.5], rot: 0 })).overrides).toEqual({});
  });

  test('un peu dessus : le meuble d’origine se décale, celui du visiteur ne bouge pas', () => {
    const state = put({ model: 'coffre', at: [1.4, 2.7], rot: 0 });
    const next = back(state);
    expect([next.emptied, next.added, left(next)]).toEqual([false, state.added, []]);
    const all = [...bodies(next).values()], sofa = bodies(next).get('canape')!;
    expect(isFree({ space, others: all.filter((b) => b !== sofa) }, sofa)).toBe(true);
    expect(Math.hypot(sofa.pose.x - 2.6, sofa.pose.y - 2.54)).toBeLessThanOrEqual(0.6);
  });

  test('en plein dedans : il reste retiré, les chaises et le vase viennent à la table du visiteur', () => {
    const next = back(put({ model: 'table', at: [5.6, 1.6], rot: 0 }));
    expect(left(next)).toEqual(['table']);
    expect(bodies(next).get('chaise')!.pose).toMatchObject({ x: 5.5, y: 0.95 });
    expect(bodies(next).get('vase')!.pose).toMatchObject({ x: 5.2, y: 1.5, z: 0.75 });
  });

  test('ce qui était posé reste retiré s’il n’y a plus de table, ou si le visiteur a déjà mis quelque chose là', () => {
    expect(left(back(put({ model: 'bibliotheque', at: [5.3, 1.5], rot: 90 })))).toEqual(['table', 'vase']);
    const laid = back(put({ model: 'table', at: [5.5, 1.5], rot: 0 }, { model: 'vase', at: [5.25, 1.5], rot: 0 }));
    expect(left(laid)).toEqual(['table', 'vase']);
  });

  test('la baignoire du visiteur a pris la place de la table : le vase ne finit pas sur son bord', () => {
    expect(left(back(put({ model: 'baignoire', at: [5.5, 1.5], rot: 0 })))).toEqual(['table', 'vase']);
  });

  test('ce qui est posé suit le meuble décalé', () => {
    const next = back(put({ model: 'coffre', at: [6.45, 1.5], rot: 0 }));
    expect(left(next)).toEqual([]);
    const { table, vase } = { table: bodies(next).get('table')!, vase: bodies(next).get('vase')! };
    expect(table.pose.x).toBeLessThan(5.4);
    expect([vase.pose.x - table.pose.x, vase.pose.z]).toEqual([expect.closeTo(-0.3, 3), 0.75]);
  });

  test('un vase au bord de sa table ne chasse pas la chaise qui passe dessous', () => {
    const next = back(put({ model: 'table', at: [5.5, 1.5], rot: 0 }, { model: 'vase', at: [5.5, 1.2], rot: 0, z: 0.75 }));
    expect(left(next)).toEqual(['table']);
    expect(bodies(next).get('chaise')!.pose).toMatchObject({ x: 5.5, y: 0.95 });
  });

  test('un vase posé par terre garde sa place : la table ne revient pas dessus', () => {
    expect(left(back(put({ model: 'vase', at: [5.5, 1.5], rot: 0, z: 0 })))).toContain('table');
  });

  test('un objet accroché laisse la place à celui du visiteur, au mur comme derrière une bibliothèque', () => {
    expect(left(back(put({ model: 'etagere_murale', at: [3.2, 0.104], rot: 180, z: 1.3 })))).toEqual(['cadre']);
    expect(left(back(put({ model: 'bibliotheque', at: [3.3, 0.185], rot: 180 })))).toEqual(['cadre']);
  });

  test('l’équipement fixe déplacé dans la maison vide garde sa place : la table et l’étagère accrochée s’écartent', () => {
    const equipped = layoutContext({ ...furnished, items: [...furnished.items,
      { uid: 'evier', slot: 'sideboard', model: 'coffre', label: 'Évier', level: 0, at: [0.6, 0.5], rot: 0, fixed: true },
      { uid: 'haut', slot: 'shelf', model: 'etagere_murale', label: 'Placard haut', level: 0, at: [1.2, 0.104], rot: 180, fixed: true },
    ] }, catalog, []);
    const moved = moveItems(equipped, withEmptied(initialState(equipped), true), { evier: { at: [6.45, 1.5] }, haut: { at: [3.2, 0.104] } });
    const next = refilled(equipped, moved, spaceOf), all = arrange(resolveItems(equipped, next), spaceOf);
    expect([next.overrides.evier, next.overrides.haut]).toEqual([{ at: [6.45, 1.5] }, { at: [3.2, 0.104] }]);
    expect(all.get('table')!.pose.x).toBeLessThan(5.4);
    expect(left(next)).toEqual(['cadre']);
  });

  describe('ce qu’il avait ajouté avant de la vider', () => {
    const laid = (...items: Omit<NewItem, 'level'>[]) => items.reduce((s, item) => addItem(home, s, { level: 0, ...item }).state, initialState(home));
    const onTable = { model: 'vase', at: [5.75, 1.5], rot: 0, z: 0.75 } satisfies Omit<NewItem, 'level'>;

    test('revient avec le reste, chaque objet exactement où il était', () => {
      const state = laid(onTable, { model: 'coffre', at: [0.6, 0.5], rot: 30 }, { model: 'etagere_murale', at: [1.2, 0.104], rot: 180, z: 1.6 });
      expect(back(withEmptied(state, true))).toEqual(state);
    });

    test('dans une sauvegarde d’avant, il est resté sous les yeux : un vase par terre remonte sur la table, il ne la chasse pas', () => {
      const old = { ...laid(onTable, { model: 'coffre', at: [0.6, 0.5], rot: 30 }), emptied: true };
      expect(bodies(old).get('a1')!.z0).toBe(0);
      expect(back(old)).toEqual({ ...old, emptied: false });
    });

    test('sa place est prise par ce qui a été posé dans la maison vide : il se met à côté, rien n’est perdu', () => {
      const before = laid({ model: 'coffre', at: [1, 0.6], rot: 0 }, onTable);
      const mine = [{ model: 'table', at: [1, 0.6], rot: 0 }, { model: 'table', at: [5.5, 1.5], rot: 0 }, onTable] satisfies Omit<NewItem, 'level'>[];
      const state = mine.reduce((s, item) => addItem(home, s, { level: 0, ...item }).state, withEmptied(before, true));
      const next = back(state), all = [...bodies(next).values()];
      expect(left(next)).toEqual(['table']);
      expect(next.added.slice(2)).toEqual(state.added.slice(2));
      const [chest, vase] = ['a1', 'a2'].map((uid) => all.find((b) => b.uid === uid)!);
      expect(isFree({ space, others: all }, chest)).toBe(true);
      expect(chest.pose.x).toBeLessThan(4);
      expect(vase.z0).toBe(0.75);
      expect(all.filter((b) => b !== vase && touches(b, vase))).toEqual([]);
    });

    test('il n’est perdu que s’il n’y a vraiment plus de place dans la pièce', () => {
      const { state } = addItem(home, withEmptied(laid({ model: 'coffre', at: [1, 0.6], rot: 0 }), true), { model: 'enorme', level: 0, at: [2, 1.5], rot: 0 });
      expect(back(state).added.map((a) => a.model)).toEqual(['enorme']);
    });
  });

  describe('vraie maison, un bouquet au bout de la table des repas', () => {
    const { state: flowers, uid } = addItem(real, initialState(real), { model: 'vase_fleurs', level: 0, at: [-3.2, -0.52], rot: 0, z: 0.75 });
    const seen = (state: LayoutStateV2) => arrange(resolveItems(real, state), levels);
    const refill = (state: LayoutStateV2) => refilled(real, state, levels);

    test('tout vider, puis tout retrouver', () => {
      expect(seen(withEmptied(flowers, true)).has(uid)).toBe(false);
      expect(refill(withEmptied(flowers, true))).toEqual(flowers);
    });

    test('une maison vidée avant que les ajouts ne soient mis de côté retrouve aussi sa table et ses fruits', () => {
      expect(refill({ ...flowers, emptied: true })).toEqual(flowers);
    });

    test('une table posée dans la maison vide à la place de l’ancienne reste ; l’ancienne part, le bouquet vient sur la nouvelle', () => {
      const mine = addItem(real, withEmptied(flowers, true), { model: 'table_metal_180', level: 0, at: [-3.4, -1.1], rot: 90 });
      const next = refill(mine.state);
      expect(left(next)).toEqual(['sejour_table']);
      expect(next.added).toEqual([...flowers.added, mine.state.added[1]]);
      expect(seen(next).get(uid)!.z0).toBe(0.75);
    });

    test('ce qu’il a planté reste ; au retour, ni la table à l’ombre de l’érable ni le rosier derrière la haie ne s’en vont', () => {
      const tree = addItem(real, flowers, { model: 'arbre_erable', level: 0, at: [-2, 7.8], rot: 0 });
      const hedge = addItem(real, tree.state, { model: 'haie_basse_100', level: 0, at: [-4, 4.3], rot: 0 });
      const full = seen(hedge.state), empty = withEmptied(hedge.state, true);
      expect(['terrasse_salade', 'terrasse_lampe'].filter((u) => touches(full.get(u)!, full.get(tree.uid)!))).toHaveLength(2);
      expect(touches(full.get('terrasse_rosier')!, full.get(hedge.uid)!)).toBe(true);
      expect([tree.uid, hedge.uid].filter((u) => seen(empty).has(u))).toHaveLength(2);
      expect(refill(empty)).toEqual(hedge.state);
    });

    /** Chaque équipement fixe, avec chaque modèle qui peut le remplacer. */
    const swaps = real.layout.items.filter((i) => i.fixed && !ROOTED.has(i.slot)).flatMap(({ uid, slot }) =>
      [...real.defs.values()].filter((d) => d.slot === slot && isUsable(d) && !d.hidden).map((d) => ({ uid, model: d.id })));
    const swapped = (house: LayoutContext, state: LayoutStateV2, { uid, model }: { uid: string; model: string }) =>
      adaptModels(house, state, replaceItem(house, state, uid, model), levels);

    test('équipement fixe remplacé avant de vider, même par trop grand pour sa place : ses voisins reviennent tous', () => {
      const cramped = seen(swapped(real, initialState(real), { uid: 'palier_placard', model: 'placard_coulissant_300' }));
      expect(touches(cramped.get('palier_placard')!, cramped.get('ch3_bibliotheque_1')!)).toBe(true);
      const changed = swaps.filter((swap) => {
        const state = swapped(real, initialState(real), swap);
        return JSON.stringify(refill(withEmptied(state, true))) !== JSON.stringify(state);
      });
      expect(changed).toEqual([]);
    });

    test('équipement fixe remplacé dans la maison vide : il se place selon ce qu’on voit, et y reste au retour des meubles', () => {
      const bare = layoutContext({ ...real.layout, items: real.layout.items.filter(staysPut) }, realCatalog(), [], { plan });
      const place = ({ overrides }: LayoutStateV2, uid: string) => JSON.stringify([overrides[uid]?.at, overrides[uid]?.rot, overrides[uid]?.z]);
      const moved = swaps.filter((swap) => {
        const here = swapped(real, withEmptied(initialState(real), true), swap), alone = swapped(bare, initialState(bare), swap);
        return place(here, swap.uid) !== place(alone, swap.uid) || place(refill(here), swap.uid) !== place(here, swap.uid);
      });
      expect(moved).toEqual([]);
    });

    test('ambiance changée pendant que la maison est vide : au retour, la même maison que si on ne l’avait pas vidée', () => {
      /** Ce que fait le site quand on choisit une ambiance : les meubles changent, puis ce qui est posé dessus les suit. */
      const redecorated = (state: LayoutStateV2, id: string) => {
        const next = apply(state, id);
        return moveItems(real, next, follow(seen(state), seen(next), undefined, (u) => isPlaced(real, next, u)));
      };
      // Un lit et un canapé poussés à la main : ils changent de modèle sans qu'on les voie.
      const pushed = moveItems(real, flowers, { ch1_lit: { at: [-3.4, 2.614] }, sejour_sofa: { at: [-2.08, 2] } });
      for (const id of ids) {
        const empty = redecorated(withEmptied(pushed, true), id), next = refill(empty);
        expect(Object.values(empty.overrides).filter((o) => o.recent), id).toEqual([]);
        expect(next, id).toEqual(redecorated(pushed, id));
        expect(supportOf([...seen(next).values()].filter((b) => b.level === 0), seen(next).get(uid)!)?.uid, id).toBe('sejour_table');
      }
    });
  });

  test('vrai aménagement : rien ne bouge sans ajout, dans aucun style ; meublée deux fois, rien ne se touche', () => {
    for (const style of real.styles.keys()) {
      const state = withStyle(real, initialState(real), style);
      expect(refilled(real, withEmptied(state, true), levels), style).toEqual(state);
    }
    // Le visiteur repose la moitié des meubles, un peu décalés, dans la maison vide.
    const vacated = withEmptied(initialState(real), true);
    const mine = resolveItems(real, initialState(real)).filter((r, i) => i % 2 === 0 && !r.item.fixed && r.def.mount === undefined)
      .reduce((s, r) => addItem(real, s, { model: r.def.id, level: r.level, at: [r.at[0] + 0.1, r.at[1]], rot: r.rot }).state, vacated);
    const next = refilled(real, mine, levels);
    const all = [...arrange(resolveItems(real, next), levels).values()];
    const added = new Set(next.added.map((a) => a.uid));
    const clashes = all.filter((b) => !added.has(b.uid) && b.mount === 'floor').flatMap((b) =>
      blockersOf({ space: null, others: all.filter((o) => o.level === b.level && added.has(o.uid)) }, b).map((x) => `${b.uid} : ${x.name}`));
    expect(clashes).toEqual([]);
    expect(next.added).toEqual(mine.added);
  });

  test('vrai aménagement : un meuble écarté par celui du visiteur ne va pas barrer une porte, plutôt rester retiré', () => {
    const taken: readonly (readonly [uid: string, model: string, level: number, at: Point2, rot: number])[] = [
      ['cuisine_ilot', 'table_basse_ronde', 0, [0.42, 1.71], 0], ['cuisine_tabouret_2', 'canape_2p_tissu', 0, [1.42, 1.71], 0],
      ['garage_poubelles', 'table_basse_ronde', 0, [3.21, 2.78], 0], ['garage_cartons', 'canape_2p_tissu', 0, [3.21, 0.28], 0],
      ['sejour_console', 'armoire_2_portes', 0, [-0.85, -0.85], 0], ['palier_sellette', 'canape_2p_tissu', 1, [-0.9, 0.28], 90],
    ];
    const shut = taken.filter(([uid, model, level, at, rot]) => {
      const mine = addItem(real, withEmptied(initialState(real), true), { model, level, at, rot }).state;
      const back = arrange(resolveItems(real, refilled(real, mine, levels)), levels), body = back.get(uid);
      return body && shutsDoor(levels(level), body, [...back.values()].filter((b) => b.level === level));
    });
    expect(shut.map(([uid]) => uid)).toEqual([]);
  });
});

describe('un modèle en remplace un autre', () => {
  /** L'état avant et après « Remplacer », places adaptées. */
  const swap = (state: LayoutStateV2, uid: string, model: string) => adaptModels(ctx, state, replaceItem(ctx, state, uid, model), spaceOf);
  const hung = addItem(ctx, start, { model: 'etagere_murale', level: 0, at: [1.5, 2.895], rot: 0, z: 1.6 });

  test('un canapé plus profond garde son dos contre le mur', () => {
    const after = bodyOf(swap(start, 'canape', 'canape_angle'), 'canape');
    expect(after.pose.y + after.size[2] / 2).toBeCloseTo(2.54 + 0.45, 3);
  });

  test('une étagère murale plus large ne recouvre pas sa voisine', () => {
    const pair = addItem(ctx, hung.state, { model: 'etagere_murale', level: 0, at: [2.35, 2.895], rot: 0, z: 1.6 });
    const wide = swap(pair.state, pair.uid, 'etagere_large');
    expect(freeIn(wide, pair.uid)).toBe(true);
    expect(bodyOf(wide, hung.uid).pose.x).toBe(1.5);
  });

  test('une étagère murale plus profonde garde son dos au mur et sa hauteur', () => {
    const after = bodyOf(swap(hung.state, hung.uid, 'etagere_profonde'), hung.uid);
    expect(after.pose.y).toBeCloseTo(2.845, 3);
    expect(after.pose.z).toBe(1.6);
  });

  test('un objet qui tient autrement est reposé : du mur au sol, puis du sol au mur', () => {
    const onFloor = swap(hung.state, hung.uid, 'bibliotheque');
    expect(bodyOf(onFloor, hung.uid).pose.z).toBe(0);
    expect(freeIn(onFloor, hung.uid)).toBe(true);
    const back = bodyOf(swap(onFloor, hung.uid, 'etagere_murale'), hung.uid);
    expect(back.pose.z).toBeCloseTo(1.4, 3);
    expect(back.pose.y).toBeGreaterThan(2.88);
  });

  describe('sur une baignoire', () => {
    const tub = addItem(ctx, start, { model: 'baignoire', level: 0, at: [1.6, 1.2], rot: 0 });
    const on = (model: string, z?: number) => addItem(ctx, tub.state, { model, level: 0, at: [1.4, 1.2], rot: 90, z });

    test('le pont remplacé par des bougies : elles quittent le bord, une place libre à côté', () => {
      const tray = on('pont', 0.75), next = swap(tray.state, tray.uid, 'bougies');
      expect(bodyOf(next, tray.uid).pose.z).toBe(0);
      expect(next.added[1].z).toBe(0);
      expect(freeIn(next, tray.uid)).toBe(true);
    });

    test('des bougies enregistrées sur le bord y restent si on ne change qu’autre chose ; un pont à leur place aussi', () => {
      const old = on('bougies', 0.75);
      expect(bodyOf(swap(old.state, 'canape', 'canape_angle'), old.uid).pose).toMatchObject({ x: 1.4, y: 1.2, z: 0.75 });
      expect(bodyOf(swap(old.state, old.uid, 'pont'), old.uid).pose).toMatchObject({ x: 1.4, y: 1.2, z: 0.75 });
    });

    test('posé sur une table ou par terre, l’objet remplacé ne bouge pas', () => {
      for (const [at, z] of [[[5.2, 1.5], 0.75], [[3.4, 0.5], 0]] as const) {
        const { state, uid } = addItem(ctx, tub.state, { model: 'pont', level: 0, at: [...at], rot: 0, z });
        expect(bodyOf(swap(state, uid, 'bougies'), uid).pose).toMatchObject({ x: at[0], y: at[1], z });
      }
    });
  });

  test('sans aucune place, l’objet reste là, à la bonne hauteur', () => {
    const tiny = levelSpace({ ...boxPlan(), levels: [{ ...boxPlan().levels[0], rooms: [] }] }, 0)!;
    const nowhere = () => ({ ...tiny, floors: [], ground: false });
    const next = adaptModels(ctx, hung.state, replaceItem(ctx, hung.state, hung.uid, 'bibliotheque'), nowhere);
    expect(next.added[0]).toMatchObject({ at: [1.5, 2.895], z: 0 });
  });

  test('changer de style ne déplace que les meubles placés par l’utilisateur', () => {
    const styled = layoutContext({ ...layout, items: layout.items.map(({ model: _, ...i }) => i) }, catalog, [
      { id: 'petit', name: 'Petit', tagline: '', swatch: [], slots: { sofa: 'canape' } },
      { id: 'grand', name: 'Grand', tagline: '', swatch: [], slots: { sofa: 'canape_angle' } },
    ]);
    const small = withStyle(styled, initialState(styled), 'petit');
    const untouched = withStyle(styled, small, 'grand');
    expect(adaptModels(styled, small, untouched, spaceOf)).toBe(untouched);
    const placedByHand = moveItems(styled, small, { canape: { at: [2.2, 2.54] } });
    const grown = adaptModels(styled, placedByHand, withStyle(styled, placedByHand, 'grand'), spaceOf);
    expect(grown.overrides.canape.at).toEqual([2.2, 2.24]);
  });

  test('rien n’a changé de modèle : le même état, maison vide ou non', () => {
    for (const before of [start, withEmptied(start, true)]) {
      const state = moveItems(ctx, before, { canape: { at: [2, 1] } });
      expect(adaptModels(ctx, before, state, spaceOf)).toBe(state);
    }
  });
});

describe('place d’un meuble remplacé', () => {
  test('un meuble adossé garde son dos au même endroit, un autre garde son centre', () => {
    const sofa = placed('canape', [2, 0.8, 0.9], [2, 2.54], { slot: 'sofa' });
    expect(swapPose(sofa, [2.4, 0.8, 1.1]).y).toBeCloseTo(2.44, 6);
    const turned = placed('canape', [2, 0.8, 0.9], [0.46, 1.5], { slot: 'sofa' }, { rot: 90 });
    expect(swapPose(turned, [2, 0.8, 0.7]).x).toBeCloseTo(0.36, 6);
    const table = placed('table', [1.4, 0.75, 0.8], [2, 1.5], { slot: 'dining_table' });
    expect(swapPose(table, [2, 0.75, 1])).toEqual(table.pose);
    const picture = placed('cadre', [0.6, 0.8, 0.03], [2, 2.98], { mount: 'wall', slot: 'wall_art' }, { z: 1.1 });
    expect(swapPose(picture, [0.6, 0.8, 0.13]).y).toBeCloseTo(2.93, 6);
  });
});
