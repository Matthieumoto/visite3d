/** Une étagère sur pieds se met à cheval sur les WC, comme en vrai. */
import { describe, expect, test } from 'vitest';
import type { FurnitureSlot } from '../types';
import { boxPlan, placed } from './__fixtures__/boxPlan';
import { realCatalog } from './__fixtures__/realData';
import { canStraddle, shapeOf, type Body } from './bodies';
import { levelSpace } from './level';
import { issuesOf } from './messages';
import { touches, warningsOf, type Scene } from './placement';
import { suggestPose } from './suggest';

const space = levelSpace(boxPlan(), 0)!;
const scene = (...others: Body[]): Scene => ({ space, others });
const shelf = (slot: FurnitureSlot = 'bath_accessory') =>
  placed('etagere', [0.65, 1.73, 0.31], [6.94, 1.5], { slot, category: 'bathroom', mount: 'wall', mountHeight: 0 }, { rot: -90 });
const bowl = (height = 0.78, width = 0.38, aside = 0) =>
  placed('wc', [width, height, 0.68], [6.75, 1.5 + aside], { slot: 'toilet', category: 'bathroom' }, { rot: -90 });

describe('étagère à cheval sur les WC', () => {
  test('elle ne touche pas la cuvette, quel que soit celui qu’on pose en second', () => {
    expect(touches(shelf(), bowl())).toBe(false);
    expect(touches(bowl(), shelf())).toBe(false);
    expect(warningsOf(scene(shelf()), bowl())).toEqual([]);
  });

  test('un réservoir haut ou une cuvette plus large qu’elle la touchent, et un autre objet mural touche toujours', () => {
    expect(touches(shelf(), bowl(1.15))).toBe(true);
    expect(touches(shelf(), bowl(0.78, 0.7))).toBe(true);
    expect(touches(shelf('mirror'), bowl())).toBe(true);
    expect(warningsOf(scene(shelf()), bowl(1.15))).toMatchObject([{ kind: 'overlap', name: 'etagere' }]);
  });

  test('de travers, un montant tombe dans la cuvette : elle la touche, et on le dit quel que soit celui qu’on déplace', () => {
    const askew = bowl(0.78, 0.38, 0.2);
    expect([touches(shelf(), askew), touches(askew, shelf())]).toEqual([true, true]);
    expect(issuesOf(scene(shelf()), askew, String)).toEqual([{ blocking: false, message: 'Touche ce qui est accroché au-dessus : etagere.' }]);
    expect(issuesOf(scene(askew), shelf(), String)).toEqual([{ blocking: false, message: 'Touche : wc.' }]);
    const nearly = bowl(0.78, 0.38, 0.08);
    expect([touches(shelf(), nearly), ...issuesOf(scene(nearly), shelf(), String)]).toEqual([false]);
  });

  test('on la propose au-dessus des WC de la pièce, sinon contre un mur libre', () => {
    const aimed: [number, number] = [5, 0.6];
    const above = suggestPose(scene(bowl()), shelf(), aimed)!;
    expect([above.y, above.rot, above.z]).toEqual([1.5, -90, 0]);
    const high = suggestPose(scene(bowl(1.15)), shelf(), aimed)!;
    expect(high.y === 1.5 && high.rot === -90).toBe(false);
  });

  test('vrai catalogue : elle va avec les WC à réservoir bas, pas avec les autres', () => {
    const { items } = realCatalog();
    const real = items.find((d) => d.id === 'pont_wc');
    if (!real) return;
    const over = items.filter((d) => d.slot === 'toilet' && canStraddle(shapeOf('e', 0, real), shapeOf('w', 0, d))).map((d) => d.id);
    expect(over).toEqual(expect.arrayContaining(['wc_sol', 'wc_carre']));
    expect(over).not.toContain('wc_retro');
    expect(over).not.toContain('wc_suspendu');
  });
});
