import { Group } from 'three';
import { describe, expect, test } from 'vitest';
import { fakeDef, realCatalog, realLayout, realPlan } from '../layout/__fixtures__/realData';
import { boxPlan } from '../layout/__fixtures__/boxPlan';
import { MAX_ITEMS } from '../layout/sanitize';
import { storageKey } from '../layout/storage';
import type { Layout } from '../types';
import { fakeLoader } from './furniture/__fixtures__/fakeModels';
import { aim, fakeStorage, setup, type SetupOptions } from './furniture/__fixtures__/setup';
import type { FurnitureManager } from './FurnitureManager';

/** Petit logement : pièce « a » [0, 0]-[4, 3], pièce « b » [4.1, 0]-[7.1, 3]. Three.js : z = -y du plan. */
const catalog = {
  version: 1,
  items: [
    fakeDef('buffet', { name: 'Buffet', dimensions: [1.2, 0.8, 0.4] }),
    fakeDef('table', { name: 'Table', slot: 'dining_table', category: 'table', dimensions: [1.2, 0.75, 0.8] }),
    fakeDef('bloc', { name: 'Bloc', slot: 'plant', dimensions: [0.8, 1, 0.8] }),
    fakeDef('tapis', { name: 'Tapis', slot: 'rug', mount: 'rug', category: 'textile', dimensions: [1.6, 0.01, 1] }),
    fakeDef('vase', { name: 'Vase', slot: 'decor', mount: 'surface', category: 'decor', dimensions: [0.2, 0.3, 0.2] }),
    fakeDef('cadre', { name: 'Cadre', slot: 'wall_art', mount: 'wall', category: 'decor', mountHeight: 1.1, dimensions: [0.6, 0.8, 0.03] }),
    fakeDef('lustre', { name: 'Lustre', slot: 'lamp_ceiling', mount: 'ceiling', category: 'lighting', dimensions: [0.5, 0.6, 0.5] }),
  ],
};
const layout: Layout = {
  version: 1, property: 'boite', zone: 'Test', defaultStyle: '',
  items: [
    { uid: 'table', slot: 'dining_table', model: 'table', label: 'Table', level: 0, at: [1.5, 1.2], rot: 0 },
    { uid: 'vase', slot: 'decor', model: 'vase', label: 'Vase', level: 0, at: [1.6, 1.2], rot: 0 },
    { uid: 'bloc', slot: 'plant', model: 'bloc', label: 'Bloc', level: 0, at: [3.4, 1.2], rot: 0 },
    { uid: 'cadre', slot: 'wall_art', model: 'cadre', label: 'Cadre', level: 0, at: [3.2, 2.98], rot: 0 },
    { uid: 'lustre', slot: 'lamp_ceiling', model: 'lustre', label: 'Lustre', level: 0, at: [2, 1.5], rot: 0 },
    { uid: 'tapis', slot: 'rug', model: 'tapis', label: 'Tapis', level: 0, at: [2, 1.5], rot: 0 },
  ],
};

async function ready(options: SetupOptions = {}) {
  const context = setup({ layout, catalog, plan: boxPlan(), ...options });
  await context.manager.init();
  context.onChange.mockClear();
  context.decorate.mockClear();
  return context;
}

const EYE: [number, number, number] = [2, 1.6, -0.4];
const ABOVE: [number, number, number] = [2, 9, 1];
const place = (m: FurnitureManager, uid: string) => m.get(uid)!.node.position.toArray().map((v) => Math.round(v * 100) / 100 + 0);

describe('glisser avec le pointeur', () => {
  test('la table suit le pointeur, le vase suit la table, le tout en une étape', async () => {
    const { manager, onChange } = await ready();
    manager.beginGesture();
    expect(manager.dragTo('table', aim(ABOVE, [1.4, 0.75, -1.1]))).toBe(true);
    expect(place(manager, 'table')).toEqual([1.5, 0, -1.2]);
    for (let i = 1; i <= 20; i++) manager.dragTo('table', aim(ABOVE, [1.4 + i * 0.01, 0.75, -1.1 - i * 0.03]));
    expect(place(manager, 'table')).toEqual([1.7, 0, -1.8]);
    expect(place(manager, 'vase')).toEqual([1.8, 0.75, -1.8]);
    expect(onChange).not.toHaveBeenCalled();
    manager.endGesture();
    expect(onChange).toHaveBeenCalledTimes(1);
    manager.undo();
    expect([place(manager, 'table'), place(manager, 'vase'), manager.canUndo]).toEqual([[1.5, 0, -1.2], [1.6, 0.75, -1.2], false]);
  });

  test('un meuble s’arrête contre un autre, et le dit', async () => {
    const { manager } = await ready();
    manager.beginGesture();
    manager.dragTo('table', aim(ABOVE, [1.5, 0.75, -1.2]));
    expect(manager.dragTo('table', aim(ABOVE, [3.4, 0.75, -1.2]))).toBe(false);
    manager.endGesture();
    expect(manager.issues('table').filter((i) => i.blocking)).toEqual([]);
    expect(place(manager, 'bloc')).toEqual([3.4, 0, -1.2]);
  });

  test('un objet tiré vers une porte fermée reste de ce côté ; ouverte, il la passe', async () => {
    const shut = new Set(['cloison']);
    const { manager } = await ready({ host: { shutDoors: () => shut } });
    const beyond = aim([2.6, 1.6, -1.9], [5.5, 0, -1.6]);
    manager.dragTo('vase', beyond);
    // Au pied de la porte, côté pièce « a » : le vase fait 20 cm, la cloison commence à 4 m.
    expect(place(manager, 'vase')).toEqual([3.89, 0, -1.75]);
    shut.clear();
    manager.dragTo('vase', beyond);
    expect(place(manager, 'vase')).toEqual([5.5, 0, -1.6]);
  });

  test('chaque pose à sa façon : cadre au mur visé, lustre au plafond, vase sur le meuble visé', async () => {
    const { manager } = await ready();
    expect(manager.dragTo('cadre', aim(EYE, [0, 1.5, -1.5]))).toBe(true);
    expect([place(manager, 'cadre')[0], place(manager, 'cadre')[2], manager.get('cadre')!.node.rotation.y]).toEqual([0.02, -1.5, Math.PI / 2]);
    manager.dragTo('lustre', aim(EYE, [1, 2.474, -2.2]));
    expect(place(manager, 'lustre')).toEqual([1, 1.87, -2.2]);
    manager.dragTo('vase', aim(ABOVE, [1.2, 0.75, -1.1]));
    expect(place(manager, 'vase')).toEqual([1.2, 0.75, -1.1]);
    manager.dragTo('vase', aim(ABOVE, [2.6, 0, -2.4]));
    expect(place(manager, 'vase')).toEqual([2.6, 0, -2.4]);
    manager.dragTo('tapis', aim(ABOVE, [2, 0, -1.2]));
    expect(place(manager, 'tapis')[2]).toBeCloseTo(-1.2, 2);
  });

  test('hors d’un geste, chaque appel est une étape ; pointeur dans le vide ou objet masqué : false', async () => {
    const { manager, onChange } = await ready();
    expect(manager.dragTo('bloc', aim(ABOVE, [3.2, 0, -2]))).toBe(true);
    expect(place(manager, 'bloc')).toEqual([3.2, 0, -2]);
    expect([onChange.mock.calls.length, manager.canUndo]).toEqual([1, true]);
    expect(manager.dragTo('bloc', aim(EYE, [2, 20, -1]))).toBe(false);
    manager.remove('bloc');
    expect(manager.dragTo('bloc', aim(ABOVE, [1, 0, -2]))).toBe(false);
    expect(manager.dragTo('inconnu', aim(ABOVE, [1, 0, -2]))).toBe(false);
  });

  test('geste abandonné : tout revient, rien n’est enregistré', async () => {
    const storage = fakeStorage();
    const { manager } = await ready({ storage });
    manager.beginGesture();
    manager.dragTo('table', aim(ABOVE, [1.5, 0.75, -1.2]));
    manager.dragTo('table', aim(ABOVE, [1.8, 0.75, -2]));
    manager.cancelGesture();
    expect([place(manager, 'table'), place(manager, 'vase'), manager.canUndo, storage.data.has(storageKey('boite'))]).toEqual([[1.5, 0, -1.2], [1.6, 0.75, -1.2], false, false]);
  });

  test('la vue éclatée (étage soulevé) et une maison décalée ne trompent pas le pointeur', async () => {
    const { manager, groups } = await ready();
    const root = groups.get(0)!.parent as Group;
    root.position.set(10, 0, 0);
    groups.get(0)!.position.y = 3.4;
    manager.dragTo('bloc', aim([12, 12, 1], [13.2, 3.4, -2]));
    expect(place(manager, 'bloc')).toEqual([3.2, 0, -2]);
    expect(manager.obstacles().find((o) => Math.abs(o.x - 13.2) < 0.01)).toMatchObject({ minY: 3.4, maxY: 4.4 });
  });

  test('un ajout qui arrive pendant un geste attend sa fin et garde sa propre étape', async () => {
    const loader = fakeLoader({ hold: true });
    const context = setup({ layout, catalog, plan: boxPlan(), loader });
    const start = context.manager.init();
    loader.release();
    await start;
    const { manager } = context;
    const adding = manager.add('buffet', { level: 0, at: [5.5, 2.5] });
    manager.beginGesture();
    manager.dragTo('table', aim(ABOVE, [1.5, 0.75, -1.2]));
    manager.dragTo('table', aim(ABOVE, [1.7, 0.75, -1.8]));
    loader.release();
    await new Promise((go) => { setTimeout(go, 0); });
    expect(manager.items()).toHaveLength(6);
    manager.endGesture();
    const uid = (await adding)!;
    expect(manager.get(uid)).not.toBeNull();
    manager.undo();
    expect([manager.get(uid), place(manager, 'table')]).toEqual([null, [1.7, 0, -1.8]]);
  });
});

describe('déplacer et tourner', () => {
  test('moveTo sans enregistrer puis saveMove : une seule étape', async () => {
    const { manager, onChange } = await ready();
    for (const x of [3.3, 3.2, 3.1]) expect(manager.moveTo('bloc', x, -2, false)).toBe(true);
    expect(onChange).not.toHaveBeenCalled();
    manager.saveMove('bloc');
    expect(onChange).toHaveBeenCalledTimes(1);
    manager.undo();
    expect(place(manager, 'bloc')).toEqual([3.4, 0, -1.2]);
    manager.saveMove('bloc');
    expect(manager.canRedo).toBe(true);
  });

  test('annuler sans attendre la fin de la série : tout le déplacement revient, et la fin attendue ne casse rien', async () => {
    const { manager } = await ready();
    for (const x of [3.3, 3.2, 3.1]) manager.moveTo('bloc', x, -2, false);
    expect(manager.undo()).toBe(true);
    expect(place(manager, 'bloc')).toEqual([3.4, 0, -1.2]);
    manager.saveMove('bloc');
    expect([manager.canRedo, manager.canUndo]).toEqual([true, false]);
    manager.redo();
    expect(place(manager, 'bloc')).toEqual([3.1, 0, -2]);
  });

  test('moveTo glisse le long des murs, ne traverse rien et dit s’il a bougé', async () => {
    const { manager } = await ready();
    expect(manager.moveTo('table', -5, -1.2)).toBe(true);
    expect(place(manager, 'table')[0]).toBeCloseTo(0.6, 1);
    expect(manager.moveTo('table', manager.get('table')!.node.position.x, manager.get('table')!.node.position.z)).toBe(false);
    expect(manager.moveTo('inconnu', 0, 0)).toBe(false);
    manager.moveTo('cadre', 0.3, -1.5);
    expect(place(manager, 'cadre')).toEqual([0.02, 1.1, -1.5]);
  });

  test('tourner : quart de tour exact, sinon crans de 15° ; refusé avec la raison s’il n’y a pas la place', async () => {
    const { manager } = await ready();
    const angle = () => Math.round((manager.get('table')!.node.rotation.y * 180) / Math.PI);
    expect([manager.rotate('table', 90), angle()]).toEqual([true, 90]);
    expect([manager.rotate('table', 20), angle()]).toEqual([true, 105]);
    expect([manager.turnTo('table', 41), angle()]).toEqual([true, 45]);
    expect([manager.rotate('cadre', 90), manager.refusal]).toEqual([false, expect.any(String)]);
    expect(manager.rotate('inconnu', 90)).toBe(false);
    const tight = await ready({ layout: { ...layout, items: [
      { uid: 'long', slot: 'sideboard', model: 'long', label: 'Long', level: 0, at: [2, 2.8], rot: 0 },
      { uid: 'bloc', slot: 'plant', model: 'bloc', label: 'Bloc vert', level: 0, at: [2, 1.8], rot: 0 },
    ] }, catalog: { version: 1, items: [...catalog.items, fakeDef('long', { dimensions: [2.9, 0.8, 0.4] })] } });
    expect([tight.manager.rotate('long', 90), tight.manager.refusal]).toEqual([false, expect.stringMatching(/Bloc vert|mur/)]);
  });

  test('un objet posé tourne avec son meuble', async () => {
    const { manager } = await ready();
    manager.rotate('table', 90);
    expect(place(manager, 'vase')).toEqual([1.5, 0.75, -1.3]);
  });

  test('vraies données : la table tourne d’un cran, le meuble TV ne peut pas, la table basse s’arrête au canapé', async () => {
    const { manager } = setup();
    await manager.init();
    const { node } = manager.get('sejour_table')!;
    const before = node.rotation.y;
    expect(manager.rotate('sejour_table', 15)).toBe(true);
    expect(node.rotation.y - before).toBeCloseTo(Math.PI / 12, 6);
    expect(manager.rotate('sejour_media', 90)).toBe(false);
    const coffee = manager.get('sejour_coffee')!;
    const x0 = coffee.node.position.x;
    expect(manager.moveTo('sejour_coffee', x0 - 5, coffee.node.position.z)).toBe(true);
    expect(coffee.node.position.x).toBeLessThan(x0);
    expect(coffee.node.position.x).toBeGreaterThan(-5);
    expect(manager.collides(coffee, coffee.node.position.x, coffee.node.position.z, coffee.node.rotation.y)).toBe(false);
    expect(manager.toLocal(0, 1, 2)).toEqual([1, -2]);
  });
});

describe('obstacles de la marche', () => {
  test('meubles au sol visibles et plus hauts que 15 cm, dans le repère du monde', async () => {
    const { manager } = await ready();
    expect(manager.obstacles()).toHaveLength(2);
    expect(manager.obstacles()[0]).toEqual({ x: 1.5, z: -1.2, halfX: 0.6, halfZ: 0.4, rot: 0, minY: 0, maxY: 0.75 });
    expect(manager.obstacles()).toBe(manager.obstacles());
    manager.rotate('table', 90);
    expect(manager.obstacles()[0].rot).toBeCloseTo(Math.PI / 2, 6);
    manager.remove('table');
    expect(manager.obstacles()).toHaveLength(1);
  });

  test('meubles cachés : seul ce qui reste à l’écran arrête le visiteur', async () => {
    const items = layout.items.map((item) => (item.uid === 'bloc' ? { ...item, fixed: true } : item));
    const { manager } = await ready({ layout: { ...layout, items } });
    expect(manager.obstacles()).toHaveLength(2);
    const left = manager.obstacles({ fixedOnly: true });
    expect(left.map(({ x, z }) => [x, z])).toEqual([[3.4, -1.2]]);
    expect(manager.obstacles({ fixedOnly: true })).toBe(left);
    expect(manager.obstacles()).toHaveLength(2);
  });

  test('la vue éclatée soulève aussi les obstacles, même si aucun meuble ne bouge', async () => {
    const { manager, groups } = await ready();
    const before = manager.obstacles();
    groups.get(0)!.position.y = 2;
    expect(manager.obstacles().map((o) => o.minY)).toEqual(before.map((o) => o.minY + 2));
    expect(manager.obstacles()).toBe(manager.obstacles());
    manager.dispose();
    expect(manager.obstacles()).toEqual([]);
  });

  test('l’étage est à la bonne hauteur', async () => {
    const { manager, plan } = setup();
    await manager.init();
    const upper = manager.obstacles().filter((o) => o.minY > 1);
    expect(upper.length).toBeGreaterThan(0);
    for (const o of upper) expect(o.minY).toBeCloseTo(plan!.levels[1].z, 6);
  });
});

describe('sans plan', () => {
  test('les murs sont lus dans la maison ; la hauteur sous plafond vient du viewer', async () => {
    const context = setup({ layout, catalog, plan: null, host: { ceilingHeight: () => 3 } });
    await context.manager.init();
    expect(place(context.manager, 'lustre')).toEqual([2, 2.37, -1.5]);
    // Aucun mur dans cette maison vide : pas de sol non plus, mais rien ne casse.
    expect(context.manager.moveTo('bloc', 3, -2)).toBe(true);
  });
});


describe('maison pleine', () => {
  /** Le vrai logement, et tout ce qu'un visiteur a le droit d'y ajouter. */
  const crowd = realLayout().items.length + MAX_ITEMS;
  async function crowded() {
    const context = setup({ layout: realLayout(), catalog: realCatalog(), plan: realPlan() });
    const { manager } = context;
    await manager.init();
    const models = realCatalog().items.filter((d) => d.file && !d.hidden);
    const rooms = realPlan().levels.flatMap((l) => l.rooms.map((r) => ({ level: l.index, at: r.polygon[0] })));
    for (let i = 0; manager.items().length < crowd && i < 3000; i++) await manager.add(models[i % models.length].id, rooms[(i * 7) % rooms.length]);
    return context;
  }

  // Deux autres essais au plus : la mesure juge le code, pas un ordinateur occupé ailleurs. Les limites, elles, ne bougent pas.
  test('un déplacement complet prend moins de 2 ms', { retry: 2, timeout: 30_000 }, async () => {
    const { manager } = await crowded();
    expect(manager.items().length).toBe(crowd);
    const times: number[] = [];
    for (const uid of ['sejour_table', 'sejour_sofa', 'sejour_plant']) {
      const { x, z } = manager.get(uid)!.node.position;
      // Trois passages, le plus rapide compte : un ordinateur occupé ailleurs ne doit pas fausser la mesure.
      const best = Array<number>(200).fill(Infinity);
      for (let pass = 0; pass < 3; pass++) {
        manager.beginGesture();
        best.forEach((known, i) => {
          const ray = aim([x, 9, z + 3], [x + Math.sin(i / 15) * 1.5, 0.3, z + Math.cos(i / 11) * 1.5]);
          const start = performance.now();
          manager.dragTo(uid, ray);
          best[i] = Math.min(known, performance.now() - start);
        });
        manager.cancelGesture();
      }
      times.push(...best);
    }
    times.sort((a, b) => a - b);
    const [median, p99, max] = [times[times.length >> 1], times[Math.floor(times.length * 0.99)], times[times.length - 1]].map((t) => Number(t.toFixed(3)));
    console.info(`[mesure] dragTo complet, ${manager.items().length} objets : médiane ${median} ms, 99e centile ${p99} ms, maximum ${max} ms (${times.length} mouvements)`);
    expect(median).toBeLessThan(2);
    expect(p99).toBeLessThan(4);
  });
});
