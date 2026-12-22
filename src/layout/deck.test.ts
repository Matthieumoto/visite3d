/** Sols à poser (terrasse en bois, dalles) : ce qu'on met dessus monte avec, et les modules se collent bord à bord. */
import { describe, expect, test } from 'vitest';
import { placed } from './__fixtures__/boxPlan';
import { fakeDef } from './__fixtures__/realData';
import { arrange } from './arrangement';
import { bodyAt, shapeOf } from './bodies';
import type { ResolvedItem } from './state';
import { snapPose } from './snap';
import { suggestPose } from './suggest';

const DECK = { slot: 'outdoor_decor', category: 'outdoor', mount: 'rug', dimensions: [2, 0.04, 2], surfaces: [0.04] } as const;
const TOP = 0.04;

function item(uid: string, change: Partial<ResolvedItem['def']>, at: [number, number], hidden = false): ResolvedItem {
  const def = fakeDef(uid, change);
  return { uid, origin: 'added', item: { uid, label: uid, level: 0, at, rot: 0, why: '' } as ResolvedItem['item'], def, level: 0, at, rot: 0, z: undefined, variant: def.variants[0], hidden };
}
const heights = (...items: ResolvedItem[]) => {
  const bodies = arrange(items, () => null);
  return Object.fromEntries([...bodies].map(([uid, b]) => [uid, Number(b.z0.toFixed(4))]));
};
const deck = (uid: string, at: [number, number], hidden = false) => item(uid, { ...DECK, dimensions: [2, 0.04, 2], surfaces: [0.04] }, at, hidden);

describe('sol à poser', () => {
  test('un meuble posé dessus monte d’autant, dans n’importe quel ordre', () => {
    const table = item('table', { slot: 'outdoor_table' }, [0.3, 0.3]);
    expect(heights(deck('bois', [0, 0]), table).table).toBe(TOP);
    expect(heights(table, deck('bois', [0, 0])).table).toBe(TOP);
    expect(heights(deck('bois', [5, 0]), table).table).toBe(0);
    expect(heights(deck('bois', [0, 0], true), table).table).toBe(0);
  });

  test('un tapis aussi ; un simple tapis ne soulève rien', () => {
    const rug = item('tapis', { slot: 'rug', mount: 'rug', dimensions: [1, 0.01, 1] }, [0, 0]);
    const chair = item('chaise', { slot: 'chair', dimensions: [0.4, 0.8, 0.4] }, [0, 0]);
    expect(heights(deck('bois', [0, 0]), rug).tapis).toBeGreaterThanOrEqual(TOP);
    expect(heights(rug, chair).chaise).toBe(0);
  });

  test('deux modules bord à bord restent au même niveau', () => {
    expect(heights(deck('a', [0, 0]), deck('b', [1.998, 0]))).toEqual({ a: 0, b: 0 });
  });

  test('un module lâché près d’un autre se colle à lui et s’aligne', () => {
    const near = placed('b', [2, 0.04, 2], [2.12, 0.1], DECK as never);
    const { x, y } = snapPose({ space: null, others: [placed('a', [2, 0.04, 2], [0, 0], DECK as never)] }, near);
    expect([x, y].map((v) => Number(v.toFixed(3)))).toEqual([2, 0]);
  });

  test('un tapis ne se colle pas aux modules, et un module lâché loin reste où il est', () => {
    const others = [placed('a', [2, 0.04, 2], [0, 0], DECK as never)];
    const rug = placed('tapis', [1, 0.01, 1], [1.55, 0], { slot: 'rug', mount: 'rug' });
    expect(snapPose({ space: null, others }, rug)).toEqual(rug.pose);
    const far = placed('b', [2, 0.04, 2], [2.4, 0], DECK as never);
    expect(snapPose({ space: null, others }, far)).toEqual(far.pose);
  });

  test('un vase demandé près de la table va sur la table, pas sur les lames', () => {
    const vase = shapeOf('vase', 0, fakeDef('vase', { mount: 'surface', slot: 'decor', dimensions: [0.1, 0.2, 0.1] }));
    const others = [placed('bois', [2, 0.04, 2], [0, 0], DECK as never), placed('table', [0.8, 0.7, 0.8], [1.2, 0], { slot: 'outdoor_table', surfaces: [0.7] }, { z: TOP })];
    expect(suggestPose({ space: null, others }, vase, [0, 0])?.z).toBeCloseTo(0.74);
    expect(bodyAt(vase, { x: 0, y: 0, rot: 0, z: 0 }).z1).toBeCloseTo(0.2);
  });
});
