import { describe, expect, test } from 'vitest';
import type { FurnitureDef, Layout, LayoutStateV2 } from '../types';
import { boxPlan } from './__fixtures__/boxPlan';
import { fakeDef, realCatalog, realLayout, realPlan, realPresets } from './__fixtures__/realData';
import { arrange, follow } from './arrangement';
import { levelSpace, onFloor } from './level';
import { addItem, initialState, layoutContext, moveItems, removeItems, replaceItem, resolveItems, withEmptied, type NewItem } from './state';
import { ceilingZ } from './snap';

const layout: Layout = {
  version: 1, property: 'boite', zone: 'Test', defaultStyle: '',
  items: [
    { uid: 'table', slot: 'dining_table', model: 'table', label: 'Table', level: 0, at: [2, 1.5], rot: 0 },
    { uid: 'vase', slot: 'decor', model: 'vase', label: 'Vase', level: 0, at: [2.5, 1.5], rot: 0 },
  ],
};
const catalog = {
  version: 1,
  items: [
    fakeDef('table', { slot: 'dining_table', dimensions: [1.6, 0.75, 0.8] }),
    fakeDef('table_basse', { slot: 'dining_table', dimensions: [0.6, 0.4, 0.6] }),
    fakeDef('pouf', { slot: 'armchair', dimensions: [0.6, 0.4, 0.6], surfaces: [] }),
    fakeDef('malle', { slot: 'decor', dimensions: [0.6, 0.4, 0.6] }),
    fakeDef('etagere', { slot: 'shelf', dimensions: [0.8, 1.8, 0.3], surfaces: [1.6, 0.4, 0.9] }),
    fakeDef('vase', { slot: 'decor', mount: 'surface', dimensions: [0.1, 0.3, 0.1] }),
    fakeDef('cadre', { slot: 'wall_art', mount: 'wall', dimensions: [0.6, 0.8, 0.03], mountHeight: 1.2 }),
    fakeDef('lustre', { slot: 'lamp_ceiling', mount: 'ceiling', dimensions: [0.5, 0.6, 0.5] }),
    fakeDef('tapis', { slot: 'rug', mount: 'rug', dimensions: [2, 0.01, 1.4] }),
    fakeDef('baignoire', { slot: 'bathtub', dimensions: [1.7, 1, 0.86], surfaces: [0.58] }),
    fakeDef('pont', { slot: 'bath_accessory', mount: 'surface', dimensions: [0.75, 0.19, 0.21] }),
  ] satisfies FurnitureDef[],
};
const ctx = layoutContext(layout, catalog, []);
const space = levelSpace(boxPlan(), 0);
const bodiesOf = (state: LayoutStateV2, withPlan = true) => arrange(resolveItems(ctx, state), () => (withPlan ? space : null));
const start = initialState(ctx);

/** L'aménagement d'origine et un objet ajouté. */
function plus(spec: Omit<NewItem, 'level' | 'rot'> & Partial<NewItem>) {
  return addItem(ctx, start, { level: 0, rot: 0, ...spec });
}

/** Une maison vidée avant que les ajouts ne soient mis de côté : ils sont restés sous les yeux. */
const emptiedBefore = (state: LayoutStateV2): LayoutStateV2 => ({ ...state, emptied: true });

describe('hauteur de chaque objet affiché', () => {
  test('au sol, au mur, au plafond ou sur le meuble du dessous', () => {
    const heightOf = (model: string, z?: number) => {
      const { state, uid } = plus({ model, at: [1, 2.5], ...(z === undefined ? {} : { z }) });
      return bodiesOf(state).get(uid)!.z0;
    };
    expect(heightOf('pouf')).toBe(0);
    expect(heightOf('cadre')).toBe(1.2);
    expect(heightOf('cadre', 1.5)).toBe(1.5);
    expect(heightOf('cadre', 2.4)).toBeCloseTo(1.7);
    expect(heightOf('lustre')).toBeCloseTo(ceilingZ(2.5, 0.6));
    expect(bodiesOf(start).get('vase')!.z0).toBe(0.75);
  });

  test('dehors, il se pose sur la terrasse ou la pelouse, et ce qu’il porte avec lui', () => {
    const outside = levelSpace({ ...boxPlan(), yard: { rect: [-4, -4, 12, 12], ground: -0.15, areas: [{ name: 't', polygon: [[0, 3.2], [4, 3.2], [4, 6], [0, 6]], top: -0.03 }] } }, 0);
    const heightAt = (model: string, at: [number, number]) => {
      const { state, uid } = plus({ model, at });
      return arrange(resolveItems(ctx, state), () => outside).get(uid)!.z0;
    };
    expect(heightAt('pouf', [2, 1.5])).toBe(0);
    expect(heightAt('pouf', [2, 5])).toBe(-0.03);
    expect(heightAt('pouf', [8, 8])).toBe(-0.15);
    expect(heightAt('tapis', [2, 5])).toBe(-0.03);
    expect(heightAt('vase', [8, 8])).toBe(-0.15);
    const { state } = plus({ model: 'table_basse', at: [8, 8] });
    const both = addItem(ctx, state, { model: 'vase', level: 0, at: [8, 8], rot: 0 });
    expect(arrange(resolveItems(ctx, both.state), () => outside).get(both.uid)!.z0).toBeCloseTo(0.25);
  });

  test('au-dessus d’une baignoire, sans hauteur écrite : un vase va par terre, un pont sur le bord', () => {
    const bath = plus({ model: 'baignoire', at: [5.5, 1.5] });
    const heightOf = (model: string) => {
      const { state, uid } = addItem(ctx, bath.state, { model, level: 0, at: [5.5, 1.5], rot: 0 });
      return bodiesOf(state).get(uid)!.z0;
    };
    expect([heightOf('vase'), heightOf('pont')]).toEqual([0, 0.58]);
  });

  test('un vase déjà enregistré sur le bord d’une baignoire y reste, la suit, et descend quand elle est masquée', () => {
    const tub = layoutContext({ ...layout, items: [{ uid: 'bain', slot: 'bathtub', model: 'baignoire', label: 'Baignoire', level: 0, at: [5.5, 1.5], rot: 0 }] }, catalog, []);
    const { state, uid } = addItem(tub, initialState(tub), { model: 'vase', level: 0, at: [5.5, 1.5], rot: 0, z: 0.58 });
    const seen = (s: LayoutStateV2) => arrange(resolveItems(tub, s), () => space);
    expect(seen(state).get(uid)!.z0).toBe(0.58);
    expect(follow(seen(state), seen(moveItems(tub, state, { bain: { at: [5.2, 1.5] } })))[uid]!.at![0]).toBeCloseTo(5.2);
    expect(seen(emptiedBefore(state)).get(uid)!.z0).toBe(0);
  });

  test('un objet au plafond y reste, même si une autre hauteur est écrite', () => {
    const { state, uid } = plus({ model: 'lustre', at: [1, 1], z: 0.4 });
    expect(bodiesOf(state).get(uid)!.z0).toBeCloseTo(ceilingZ(2.5, 0.6));
    expect(bodiesOf(state, false).get(uid)!.z0).toBeCloseTo(ceilingZ(2.5, 0.6));
  });

  test('sur une étagère, il va à la planche la plus proche de la hauteur voulue', () => {
    const shelf = plus({ model: 'etagere', at: [1, 2.5] });
    const heightFor = (z: number) => {
      const { state, uid } = addItem(ctx, shelf.state, { model: 'vase', level: 0, at: [1, 2.5], rot: 0, z });
      return bodiesOf(state).get(uid)!.z0;
    };
    expect([0.45, 0.8, 1.7].map(heightFor)).toEqual([0.4, 0.9, 1.6]);
  });

  test('un objet masqué n’existe plus pour les autres ; ce qui était posé dessus descend par terre', () => {
    const { state, uid } = plus({ model: 'vase', at: [1.8, 1.5], z: 0.75 });
    const empty = bodiesOf(emptiedBefore(state));
    expect([...empty.keys()]).toEqual([uid]);
    expect(empty.get(uid)!.z0).toBe(0);
    expect(bodiesOf(state).get(uid)!.z0).toBe(0.75);
    expect([...bodiesOf(withEmptied(state, true)).keys()]).toEqual([]);
  });

  test('deux tapis qui se recouvrent ne sont pas exactement à la même hauteur', () => {
    const one = plus({ model: 'tapis', at: [1.5, 1] });
    const two = addItem(ctx, one.state, { model: 'tapis', level: 0, at: [2.5, 1.5], rot: 0 });
    const far = addItem(ctx, two.state, { model: 'tapis', level: 0, at: [6, 1.5], rot: 0 });
    const heights = [one, two, far].map(({ uid }) => bodiesOf(far.state).get(uid)!.z0);
    expect(heights[0]).toBe(0);
    expect(heights[1]).toBeGreaterThan(0.002);
    expect(heights[1]).toBeLessThan(0.01);
    expect(heights[2]).toBe(0);
  });

  test('le vrai aménagement donne une place à chaque objet, dans la hauteur de l’étage', () => {
    const [real, plan] = [layoutContext(realLayout(), realCatalog(), realPresets().furnitureStyles ?? []), realPlan()];
    const items = resolveItems(real, initialState(real));
    const spaces = new Map(plan.levels.map((l) => [l.index, levelSpace(plan, l.index)]));
    const bodies = arrange(items, (level) => spaces.get(level) ?? null);
    expect(bodies.size).toBe(items.length);
    const indoors = [...bodies.values()].filter((b) => onFloor(spaces.get(b.level)!, b.box.x, b.box.y));
    for (const body of indoors) expect(body.z1, body.uid).toBeLessThanOrEqual(spaces.get(body.level)!.height + 0.01);
  });
});

describe('les objets posés suivent leur meuble', () => {
  const after = (state: LayoutStateV2, subject?: string) => {
    const moves = follow(bodiesOf(start), bodiesOf(state), subject);
    return { moves, bodies: bodiesOf(moveItems(ctx, state, moves)) };
  };

  test('meuble déplacé et tourné : l’objet garde sa place sur le plateau', () => {
    const { bodies } = after(moveItems(ctx, start, { table: { at: [1.2, 1], rot: 90 } }), 'table');
    expect(bodies.get('vase')!.pose).toEqual({ x: 1.2, y: 1.5, rot: 90, z: 0.75 });
  });

  test('meuble remplacé par un plus petit : l’objet est ramené dessus, à la bonne hauteur', () => {
    const { bodies } = after(replaceItem(ctx, start, 'table', 'table_basse'), 'table');
    const { x, z } = bodies.get('vase')!.pose;
    expect(x).toBeCloseTo(2.25);
    expect(z).toBe(0.4);
  });

  test('meuble remplacé par un autre sans plateau : l’objet finit par terre', () => {
    const { bodies } = after(replaceItem(ctx, start, 'table', 'malle'), 'table');
    expect(bodies.get('vase')!.z0).toBe(0);
  });

  test('l’objet qu’on déplace lui-même n’est pas rappelé sur son meuble', () => {
    expect(after(moveItems(ctx, start, { vase: { at: [1, 0.5], z: 0 } }), 'vase').moves).toEqual({});
  });

  test('personne n’a touché ni l’objet ni son meuble : le nouveau style les place, rien à suivre', () => {
    const wide = bodiesOf(moveItems(ctx, start, { table: { at: [1.2, 1] } }));
    expect(follow(bodiesOf(start), wide, undefined, () => false)).toEqual({});
    expect(Object.keys(follow(bodiesOf(start), wide, undefined, (uid) => uid === 'table'))).toContain('vase');
    expect(Object.keys(follow(bodiesOf(start), wide, undefined, (uid) => uid === 'vase'))).toEqual(['vase']);
  });

  test('rien à faire quand le meuble n’a pas bougé, est masqué, ou ne porte rien', () => {
    expect(after(start).moves).toEqual({});
    expect(after(removeItems(ctx, start, ['table']), 'table').moves).toEqual({});
    expect(after(withEmptied(start, true)).moves).toEqual({});
  });

  test('pendant un glisser, la place se calcule toujours depuis le début du geste', () => {
    let state = start;
    const origin = bodiesOf(start);
    for (let i = 1; i <= 200; i++) {
      state = moveItems(ctx, state, { table: { at: [2 + Math.sin(i) * 0.3337, 1.5 + Math.cos(i) * 0.2229] } });
      state = moveItems(ctx, state, follow(origin, bodiesOf(state), 'table'));
    }
    const [table, vase] = [bodiesOf(state).get('table')!, bodiesOf(state).get('vase')!];
    expect(vase.pose.x - table.pose.x).toBeCloseTo(0.5, 2);
    expect(vase.pose.y - table.pose.y).toBeCloseTo(0, 2);
  });
});
