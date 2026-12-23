import { describe, expect, test } from 'vitest';
import type { Layout, LayoutStateV2 } from '../types';
import { realCatalog, realLayout, realPlan, realPresets } from './__fixtures__/realData';
import { emptyLayout, publishedLayout } from './publish';
import { readState } from './sanitize';
import { decodeShare, encodeShare } from './share';
import { addItem, finishesOf, initialState, layoutContext, moveItems, recolorItem, removeItems, replaceItem, resolveItems, setRoomFinish, withAmbiance, withEmptied, withStyle, type LayoutContext } from './state';

const catalog = realCatalog(), plan = realPlan(), { furnitureStyles: styles = [], ambiances = [] } = realPresets();
const contextOf = (layout: Layout) => layoutContext(layout, catalog, styles, { ambiances, plan });

/** Ce que le visiteur voit : modèle, place et couleur de chaque meuble visible. */
const seen = (ctx: LayoutContext, state: LayoutStateV2) =>
  resolveItems(ctx, state).filter((r) => !r.hidden).map(({ def, level, at, rot, z, variant }) => ({ model: def.id, level, at, rot, z, color: variant?.color }));

function reopened(ctx: LayoutContext, state: LayoutStateV2) {
  const layout = publishedLayout(ctx, state);
  const next = contextOf(JSON.parse(JSON.stringify(layout)) as Layout);
  return { layout, ctx: next, state: initialState(next) };
}

describe('un aménagement composé sur le site devient celui de la maison', () => {
  const ctx = contextOf(realLayout());

  test('sans rien changer, on retrouve le même', () => {
    const start = initialState(ctx);
    const next = reopened(ctx, start);
    expect(seen(next.ctx, next.state)).toEqual(seen(ctx, start));
    expect(next.layout.items.map((i) => i.uid)).toEqual(ctx.layout.items.map((i) => i.uid));
  });

  test('ambiance, ajouts, retraits, places et couleurs sont gardés', () => {
    const [first, second, third] = ctx.layout.items;
    let state = withAmbiance(ctx, withStyle(ctx, initialState(ctx), styles[2]!.id), ambiances[3]!.id);
    state = moveItems(ctx, state, { [first!.uid]: { at: [-3.2, 1.4], rot: 45 } });
    state = removeItems(ctx, state, [second!.uid]);
    state = recolorItem(ctx, state, third!.uid, '#336699');
    state = setRoomFinish(state, 'ch1', { wall: { color: '#c0ffee' } });
    state = addItem(ctx, state, { model: 'arbre_erable', level: 0, at: [5, 12], rot: 20 }).state;
    const next = reopened(ctx, state);
    expect(seen(next.ctx, next.state)).toEqual(seen(ctx, state));
    expect(finishesOf(next.ctx, next.state)).toEqual(finishesOf(ctx, state));
  });

  test('les meubles qui suivent le style le suivent encore ; un modèle choisi à la main reste', () => {
    const followers = ctx.layout.items.filter((i) => !i.model);
    const picked = followers[0]!, other = catalog.items.find((d) => d.slot === picked.slot && d.id !== resolveItems(ctx, initialState(ctx)).find((r) => r.uid === picked.uid)!.def.id)!;
    const next = reopened(ctx, replaceItem(ctx, initialState(ctx), picked.uid, other.id));
    expect(next.layout.items.filter((i) => !i.model).map((i) => i.uid)).toEqual(followers.slice(1).map((i) => i.uid));
    const models = (c: LayoutContext, state: LayoutStateV2) => resolveItems(c, state).filter((r) => r.uid !== picked.uid).map((r) => r.def.id);
    for (const { id } of styles) expect(models(next.ctx, withStyle(next.ctx, next.state, id))).toEqual(models(ctx, withStyle(ctx, initialState(ctx), id)));
  });

  test('l’équipement de la maison reste fixe, et chaque meuble a un nom unique et une raison', () => {
    const state = addItem(ctx, initialState(ctx), { model: 'arbre_erable', level: 0, at: [5, 12], rot: 0 }).state;
    const { layout } = reopened(ctx, state);
    expect(layout.items.filter((i) => i.fixed).map((i) => i.uid)).toEqual(ctx.layout.items.filter((i) => i.fixed).map((i) => i.uid));
    expect(new Set(layout.items.map((i) => i.uid)).size).toBe(layout.items.length);
    expect(layout.items.every((i) => i.why && i.label)).toBe(true);
    expect(layout.items.at(-1)!.uid).not.toMatch(/^a\d+$/);
  });
});

describe('après la publication, ce qui datait d’avant s’ouvre encore', () => {
  const ctx = contextOf(realLayout());
  const [first, second] = ctx.layout.items;
  const composed = () => {
    const start = removeItems(ctx, moveItems(ctx, initialState(ctx), { [first!.uid]: { at: [-3.2, 1.4], rot: 45 } }), [second!.uid]);
    const tree = addItem(ctx, start, { model: 'arbre_erable', level: 0, at: [5, 12], rot: 20.04 }).state;
    return addItem(ctx, tree, { model: 'arbre_erable', level: 0, at: [-4, 13], rot: 0 }).state;
  };
  /** Le lien, puis la sauvegarde du navigateur, relus avec le nouveau fichier de la maison. */
  async function readBack(state: LayoutStateV2) {
    const next = reopened(ctx, state);
    const link = await decodeShare(await encodeShare(state), { catalog, plan, layout: next.layout, styles, ambiances });
    return { next, link, stored: readState(state, { ctx: next.ctx, plan }, 'lenient') };
  }

  test('même maison, sans doublon ni message', async () => {
    const { next, link, stored } = await readBack(composed());
    expect(link).toEqual({ ok: true, state: stored.state });
    expect(stored.dropped).toBe(0);
    expect(seen(next.ctx, stored.state)).toEqual(seen(next.ctx, next.state));
  });

  test('composée dans une maison vide : elle ne revient pas vide', async () => {
    const { next, stored } = await readBack(withEmptied(composed(), true));
    const models = (state: LayoutStateV2) => seen(next.ctx, state).map((s) => `${s.model} ${s.at}`).sort();
    expect(models(stored.state)).toEqual(models(next.state));
  });

  test('meublée après avoir été vidée : chaque chose y est une fois, l’arbre planté comme la table', async () => {
    const tree = addItem(ctx, withEmptied(composed(), true), { model: 'arbre_erable', level: 0, at: [-5, 15], rot: 0 }).state;
    const { next, stored } = await readBack(addItem(ctx, tree, { model: 'table_jardin_180', level: 0, at: [0, 6.3], rot: 0 }).state);
    const models = (state: LayoutStateV2) => seen(next.ctx, state).map((s) => `${s.model} ${s.at}`).sort();
    expect(models(stored.state)).toEqual(models(next.state));
  });

  test('publié maison meublée, puis relu depuis une maison vidée : ce qui était mis de côté ne revient pas en double', () => {
    const { state } = addItem(ctx, composed(), { model: 'vase_fleurs', level: 0, at: [-3.2, -0.52], rot: 0, z: 0.75 });
    const next = reopened(ctx, state);
    const stored = readState(withEmptied(state, true), { ctx: next.ctx, plan }, 'lenient');
    expect(stored).toMatchObject({ dropped: 0, state: { emptied: true, added: [] } });
    expect(seen(next.ctx, withEmptied(stored.state, false))).toEqual(seen(next.ctx, next.state));
  });

  test('un meuble publié puis déplacé n’efface pas celui qu’on remet à sa place', () => {
    const next = reopened(ctx, composed());
    const tree = next.layout.items.at(-1)!;
    const elsewhere = moveItems(next.ctx, next.state, { [tree.uid]: { at: [6, 14] } });
    const { state } = addItem(next.ctx, elsewhere, { model: tree.model!, level: 0, at: tree.at, rot: tree.rot });
    expect(readState(state, { ctx: next.ctx, plan }, 'lenient')).toEqual({ state, dropped: 0 });
  });
});

test('une maison sans aménagement se meuble en partant de rien', () => {
  const ctx = contextOf(emptyLayout('maison-neuve'));
  const start = initialState(ctx);
  expect(resolveItems(ctx, start)).toEqual([]);
  const { state } = addItem(ctx, start, { model: 'arbre_erable', level: 0, at: [5, 12], rot: 0 });
  const next = reopened(ctx, state);
  expect(next.layout.property).toBe('maison-neuve');
  expect(seen(next.ctx, next.state)).toEqual(seen(ctx, state));
});
