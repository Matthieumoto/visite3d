import { describe, expect, test } from 'vitest';
import type { FurnitureDef, PlanRoom, PlanWall, Point2 } from '../types';
import { boxPlan, placed } from './__fixtures__/boxPlan';
import { realCatalog, realLayout, realPlan, realPresets } from './__fixtures__/realData';
import { arrange } from './arrangement';
import { bodyAt, shapeOf, type Body } from './bodies';
import { boundsOf, pointInPolygon, toBox } from './geometry';
import { levelSpace } from './level';
import { isFree, pathClear, type Scene } from './placement';
import { roomAt } from './rooms';
import { spotFor } from './spot';
import { stanceFor, VISITOR } from './stance';
import { initialState, layoutContext, resolveItems } from './state';

const space = levelSpace(boxPlan(), 0);
const sceneOf = (...others: Body[]): Scene => ({ space, others });
/** Du visiteur au bord du meuble (m). */
const gap = ({ box }: Body, [x, y]: Point2): number => {
  const [u, v] = toBox(box, x, y);
  return Math.hypot(Math.max(0, Math.abs(u) - box.hw), Math.max(0, Math.abs(v) - box.hd));
};
const stands = (scene: Scene, [x, y]: Point2, level = 0): boolean => isFree(scene, bodyAt({ ...VISITOR, level }, { x, y, rot: 0, z: 0 }));
/** Dos au mur du fond de la pièce « a », face à la porte d'entrée. */
const sofa = placed('canape', [1.6, 0.8, 0.8], [2, 2.58], { slot: 'sofa', category: 'seating' });

describe('un meuble posé aux pieds du visiteur', () => {
  test('on recule : libre, dans la même pièce, devant lui et assez loin pour le voir en entier', () => {
    const scene = sceneOf(sofa), at = stanceFor(scene, sofa, [2, 1.95])!;
    expect(stands(scene, at)).toBe(true);
    expect(roomAt(boxPlan(), 0, at)?.id).toBe('a');
    expect(gap(sofa, at)).toBeGreaterThan(1.1);
    expect(at[1]).toBeLessThan(1.2);
  });

  test('assez loin, ou petit : on reste où l’on est', () => {
    expect(stanceFor(sceneOf(sofa), sofa, [2, 1.2])).toBeNull();
    const stool = placed('tabouret', [0.4, 0.45, 0.4], [2, 1.5], { slot: 'stool', category: 'seating' });
    expect(stanceFor(sceneOf(stool), stool, [2, 1])).toBeNull();
  });

  test('on ne va ni dans un autre meuble, ni derrière une armoire', () => {
    const table = placed('table', [2.4, 0.75, 1], [2.2, 0.9], { slot: 'dining_table', category: 'table' });
    expect(stands(sceneOf(sofa, table), stanceFor(sceneOf(sofa, table), sofa, [2, 1.95])!)).toBe(true);
    const wardrobe = (width: number) => placed('armoire', [width, 2.2, 0.4], [2, 1.3], { slot: 'wardrobe' });
    expect(Math.abs(stanceFor(sceneOf(sofa, wardrobe(1)), sofa, [2, 1.85])![0] - 2)).toBeGreaterThan(0.5);
    expect(stanceFor(sceneOf(sofa, wardrobe(3)), sofa, [2, 1.85])).toBeNull();
  });

  test('un pan de mur dans la pièce : on ne va pas derrière, même en face du meuble', () => {
    const [ground] = boxPlan().levels;
    const stub: PlanWall = { name: 'ecran', from: [2.3, 0], to: [2.3, 2], thickness: 0.1, openings: [] };
    const cut = levelSpace({ ...boxPlan(), levels: [{ ...ground!, walls: [...ground!.walls, stub] }] }, 0);
    const chest = placed('coffre', [1, 0.8, 0.4], [2, 1], { slot: 'sideboard' }, { rot: 90 });
    expect(stanceFor({ space: cut, others: [chest] }, chest, [1.4, 1])![0]).toBeLessThan(2.3);
  });

  test('pièce pleine : on reste, plutôt que de passer dans la pièce d’à côté', () => {
    const block = placed('bloc', [4, 1, 1.9], [2, 0.96]);
    expect(stanceFor(sceneOf(sofa, block), sofa, [2, 2.05])).toBeNull();
  });
});

describe('dans la vraie maison meublée', () => {
  const plan = realPlan(), presets = realPresets(), catalog = realCatalog();
  const ctx = layoutContext(realLayout(), catalog, presets.furnitureStyles ?? [], { ambiances: presets.ambiances, plan });
  const spaces = plan.levels.map((level) => levelSpace(plan, level.index)!);
  const bodies = [...arrange(resolveItems(ctx, initialState(ctx)), (level) => spaces[level] ?? null).values()];
  const models = ['canape_2p_tissu', 'armoire_2_portes', 'bibliotheque_haute_80', 'commode_3_tiroirs', 'lit_140_lattes']
    .map((id): FurnitureDef => catalog.items.find((d) => d.id === id)!);

  /** Des places réparties dans une pièce, même dans le renfoncement d'un L. */
  const spread = (room: PlanRoom): Point2[] => {
    const { minX, minY, maxX, maxY } = boundsOf([room.polygon]);
    return [0.15, 0.5, 0.85].flatMap((u) => [0.15, 0.5, 0.85].map((v): Point2 => [minX + u * (maxX - minX), minY + v * (maxY - minY)]))
      .filter((at) => pointInPolygon(at, room.polygon));
  };

  test('où qu’on ajoute un grand meuble devant soi, on finit debout dans la même pièce, plus loin de lui, sans mur entre les deux', () => {
    let moved = 0;
    for (const { index, rooms } of plan.levels) for (const room of rooms) for (const def of models) for (const here of spread(room)) {
      const name = `${room.id} ${def.id} depuis ${here}`;
      const scene: Scene = { space: spaces[index]!, others: bodies.filter((b) => b.level === index) };
      const spot = spotFor(scene, def, { level: index, at: here, yaw: 0 });
      if (!spot) continue;
      const body = bodyAt(shapeOf('neuf', index, def), { x: spot.at[0], y: spot.at[1], rot: spot.rot, z: 0 });
      const full: Scene = { ...scene, others: [...scene.others, body] }, at = stanceFor(full, body, here);
      if (!at) continue;
      moved += 1;
      expect(stands(full, at, index), name).toBe(true);
      expect(pointInPolygon(at, room.polygon), name).toBe(true);
      expect(gap(body, at), name).toBeGreaterThan(gap(body, here));
      expect(pathClear(scene.space, at, [body.box.x, body.box.y]), name).toBe(true);
    }
    expect(moved).toBeGreaterThan(0);
  });

  test('au jardin, au ras de la maison : on recule dehors, jamais à travers le mur', () => {
    const def = catalog.items.find((d) => d.id === 'table_jardin_180')!, trees = bodies.filter((b) => b.level === 0 && !roomAt(plan, 0, [b.box.x, b.box.y]) && b.z1 > 3);
    for (const x of [-3.5, -1.5, 1.5]) {
      const table = bodyAt(shapeOf('neuf', 0, def), { x, y: 5, rot: 0, z: 0 }), here: Point2 = [x, 4.3];
      const at = stanceFor({ space: spaces[0]!, others: [...trees, table] }, table, here)!;
      expect(at, `x = ${x}`).not.toBeNull();
      expect(roomAt(plan, 0, at), `x = ${x}`).toBeNull();
      expect(gap(table, at), `x = ${x}`).toBeGreaterThan(1);
    }
  });
});
