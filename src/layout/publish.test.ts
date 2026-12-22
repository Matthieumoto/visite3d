import { describe, expect, test } from 'vitest';
import type { Layout, LayoutStateV2 } from '../types';
import { realCatalog, realLayout, realPlan, realPresets } from './__fixtures__/realData';
import { emptyLayout, publishedLayout } from './publish';
import { addItem, finishesOf, initialState, layoutContext, moveItems, recolorItem, removeItems, resolveItems, setRoomFinish, withAmbiance, withStyle, type LayoutContext } from './state';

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

  test('l’équipement de la maison reste fixe, et chaque meuble a un nom unique et une raison', () => {
    const state = addItem(ctx, initialState(ctx), { model: 'arbre_erable', level: 0, at: [5, 12], rot: 0 }).state;
    const { layout } = reopened(ctx, state);
    expect(layout.items.filter((i) => i.fixed).map((i) => i.uid)).toEqual(ctx.layout.items.filter((i) => i.fixed).map((i) => i.uid));
    expect(new Set(layout.items.map((i) => i.uid)).size).toBe(layout.items.length);
    expect(layout.items.every((i) => i.why && i.label)).toBe(true);
    expect(layout.items.at(-1)!.uid).not.toMatch(/^a\d+$/);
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
