import { MeshStandardMaterial, type Object3D } from 'three';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { fakeDef } from '../layout/__fixtures__/realData';
import { boxPlan } from '../layout/__fixtures__/boxPlan';
import { pointInPolygon } from '../layout/geometry';
import { storageKey } from '../layout/storage';
import type { Layout } from '../types';
import { fakeLoader, materialsOf } from './furniture/__fixtures__/fakeModels';
import { fakeStorage, setup, type SetupOptions } from './furniture/__fixtures__/setup';
import type { FurnitureManager } from './FurnitureManager';

/** Petit logement : pièce « a » [0, 0]-[4, 3], pièce « b » [4.1, 0]-[7.1, 3]. */
const catalog = {
  version: 1,
  items: [
    fakeDef('canape', { name: 'Canapé', slot: 'sofa', category: 'seating', dimensions: [2, 0.8, 0.9] }),
    fakeDef('canape_angle', { name: 'Canapé d’angle', slot: 'sofa', category: 'seating', dimensions: [2.4, 0.8, 1.5] }),
    fakeDef('canape_ancien', { slot: 'sofa', hidden: true }),
    fakeDef('table', { name: 'Table', slot: 'dining_table', category: 'table', dimensions: [1.4, 0.75, 0.8] }),
    fakeDef('chaise', { name: 'Chaise', slot: 'chair', category: 'seating', dimensions: [0.45, 0.9, 0.5] }),
    fakeDef('vase', { name: 'Vase', slot: 'worktop_decor', category: 'decor', mount: 'surface', dimensions: [0.2, 0.3, 0.2] }),
    fakeDef('cadre', { name: 'Cadre', slot: 'wall_art', category: 'decor', mount: 'wall', mountHeight: 1.2, dimensions: [0.6, 0.8, 0.03] }),
    fakeDef('evier', { name: 'Évier', slot: 'kitchen_base', category: 'kitchen', dimensions: [0.8, 0.9, 0.6] }),
    fakeDef('enorme', { name: 'Énorme', slot: 'wardrobe', dimensions: [9, 2, 9] }),
    fakeDef('absent', { name: 'Fauteuil perdu', slot: 'armchair', category: 'seating' }),
  ],
};
const layout: Layout = {
  version: 1, property: 'boite', zone: 'Test', defaultStyle: 'simple',
  finishes: { a: { floor: { materialId: 'parquet' } } },
  items: [
    { uid: 'canape', slot: 'sofa', label: 'Grand canapé', level: 0, at: [2.6, 2.54], rot: 0 },
    { uid: 'table', slot: 'dining_table', label: 'Table des repas', level: 0, at: [5.6, 1.5], rot: 0 },
    { uid: 'evier', slot: 'kitchen_base', label: 'Évier', level: 0, at: [6.6, 2.7], rot: 0, fixed: true },
  ],
};
const presets = {
  version: 1,
  furnitureStyles: [
    { id: 'simple', name: 'Simple', tagline: '', swatch: [], slots: { sofa: 'canape', dining_table: 'table' } },
    { id: 'large', name: 'Large', tagline: '', swatch: [], slots: { sofa: 'canape_angle' } },
  ],
} as const;

const box = (options: SetupOptions = {}) =>
  setup({ layout, catalog, plan: boxPlan(), presets: structuredClone(presets) as unknown as SetupOptions['presets'], loader: fakeLoader({ broken: ['absent.glb'] }), ...options });

/** Gestionnaire prêt : meubles posés, notifications remises à zéro. */
async function ready(options: SetupOptions = {}) {
  const context = box(options);
  await context.manager.init();
  context.onChange.mockClear();
  context.decorate.mockClear();
  return context;
}

const uids = (m: FurnitureManager) => m.items().map((p) => p.uid);
const at = (m: FurnitureManager, uid: string) => m.get(uid)!.node.position.toArray().map((v) => Math.round(v * 1000) / 1000 + 0);
const nodesIn = (root: Object3D) => root.children.flatMap((level) => level.children);

beforeEach(() => { vi.spyOn(console, 'warn').mockImplementation(() => {}); });
afterEach(() => { vi.restoreAllMocks(); });

describe('poser l’aménagement', () => {
  test('chaque meuble est à sa place, nommé selon la convention, avec une seule notification', async () => {
    const { manager, root, onChange, decorate } = box();
    expect(manager.items()).toEqual([]);
    await manager.init();
    expect(uids(manager)).toEqual(['canape', 'table', 'evier']);
    expect(at(manager, 'canape')).toEqual([2.6, 0, -2.54]);
    const { node, half, height, item, variant, origin } = manager.get('canape')!;
    expect([node.name, node.userData, node.parent]).toEqual(['furniture_canape', { furnitureId: 'canape', uid: 'canape', dynamic: true }, root.children[0]]);
    expect([half, height, item.label, variant?.id, origin]).toEqual([[1, 0.45], 0.8, 'Grand canapé', 'clair', 'layout']);
    expect(onChange).toHaveBeenCalledTimes(1);
    expect(decorate).toHaveBeenCalledTimes(3);
  });

  test('vraies données : tout est posé, une notification, aucun avertissement', async () => {
    const { manager, onChange, layout: real } = setup();
    await manager.init();
    expect(uids(manager)).toEqual(real.items.map((i) => i.uid));
    expect(onChange).toHaveBeenCalledTimes(1);
    expect(manager.warnings()).toEqual([]);
    for (const p of manager.items()) expect(manager.collides(p, p.node.position.x, p.node.position.z, p.node.rotation.y), p.uid).toBe(false);
  });

  test('un modèle introuvable n’empêche pas les autres, et l’interface est prévenue', async () => {
    const { manager } = await ready({ layout: { ...layout, items: [...layout.items, { uid: 'fauteuil', slot: 'armchair', model: 'absent', label: 'Fauteuil', level: 0, at: [1, 1], rot: 0 }] } });
    expect(uids(manager)).toEqual(['canape', 'table', 'evier']);
    expect(manager.warnings()).toEqual([{ kind: 'model', message: expect.stringContaining('Fauteuil perdu') }]);
    // Il n'est pas là : il ne gêne personne.
    expect(manager.obstacles()).toHaveLength(3);
  });

  test('un emplacement sans aucun meuble possible, ou sur un étage inconnu, est signalé', async () => {
    const { manager } = await ready({ layout: { ...layout, items: [...layout.items,
      { uid: 'lit', slot: 'bed', label: 'Lit double', level: 0, at: [1, 1], rot: 0 },
      { uid: 'haut', slot: 'sofa', label: 'Canapé du haut', level: 7, at: [1, 1], rot: 0 },
    ] } });
    expect(uids(manager)).toHaveLength(3);
    expect(manager.warnings().map((w) => [w.kind, w.message])).toEqual([['data', expect.stringContaining('Lit double')], ['data', expect.stringContaining('Canapé du haut')]]);
  });

  test('fermé avant la fin du chargement : rien n’est posé ni notifié', async () => {
    const loader = fakeLoader({ hold: true });
    const { manager, root, onChange } = box({ loader });
    const starting = manager.init();
    manager.dispose();
    loader.release();
    await starting;
    expect(nodesIn(root)).toEqual([]);
    expect(onChange).not.toHaveBeenCalled();
  });
});

describe('retirer, remettre, vider', () => {
  test('retirer puis remettre : immédiat, une notification chacun', async () => {
    const { manager, onChange } = await ready();
    manager.remove('canape');
    expect([manager.isHidden('canape'), manager.get('canape')!.node.visible]).toEqual([true, false]);
    expect(manager.removedItems()).toEqual([{ uid: 'canape', label: 'Grand canapé', def: expect.objectContaining({ id: 'canape' }) }]);
    void manager.restore('canape');
    expect([manager.isHidden('canape'), manager.get('canape')!.node.visible, manager.removedItems()]).toEqual([false, true, []]);
    expect(onChange).toHaveBeenCalledTimes(2);
  });

  test('la liste des meubles en place suit les déplacements, les ajouts et les retraits', async () => {
    const { manager } = await ready();
    manager.moveTo('table', 1.2, -1.2);
    manager.remove('canape');
    const added = await manager.add('chaise', { level: 0, at: [5.6, 1.5], rot: 0 });
    expect(manager.presentItems()).toEqual([
      { uid: 'table', label: 'Table des repas', level: 0, at: [1.2, 1.2] },
      { uid: 'evier', label: 'Évier', level: 0, at: [6.6, 2.7] },
      { uid: added, label: 'Chaise', level: 0, at: [expect.closeTo(5.6, 1), expect.closeTo(1.5, 1)] },
    ]);
  });

  test('remis alors que sa place est prise : il se met à côté', async () => {
    const { manager } = await ready();
    manager.remove('canape');
    await manager.add('table', { level: 0, at: [2.6, 2.5], rot: 0 });
    await manager.restore('canape');
    expect(manager.issues('canape').filter((i) => i.blocking)).toEqual([]);
    expect(at(manager, 'canape')).not.toEqual([2.6, 0, -2.54]);
  });

  test('retirer une table retire aussi ce qui est posé dessus, en une étape', async () => {
    const { manager } = await ready();
    const vase = (await manager.add('vase', { level: 0, at: [5.6, 1.5] }))!;
    expect(at(manager, vase)[1]).toBe(0.75);
    manager.remove('table');
    expect([manager.get(vase), manager.isHidden('table')]).toEqual([null, true]);
    manager.undo();
    expect([manager.get(vase)?.def.id, manager.isHidden('table')]).toEqual(['vase', false]);
  });

  test('vider le logement ne laisse que les équipements fixes ; les ajouts reviennent avec les meubles', async () => {
    const { manager, onChange } = await ready();
    const chair = (await manager.add('chaise', { level: 0, at: [1, 1.5], rot: 0 }))!, home = manager.exportState();
    onChange.mockClear();
    void manager.setEmptied(true);
    expect(manager.items().filter((p) => p.node.visible).map((p) => p.uid)).toEqual(['evier']);
    expect([manager.emptied, manager.state.emptied, manager.isHidden(chair)]).toEqual([true, true, true]);
    void manager.setEmptied(false);
    expect(manager.items().every((p) => p.node.visible)).toBe(true);
    expect(manager.exportState()).toEqual(home);
    expect(onChange).toHaveBeenCalledTimes(2);
  });

  test('vider puis remettre : une étape chacun, annuler et rétablir rendent l’état exact', async () => {
    const { manager } = await ready();
    await manager.add('vase', { level: 0, at: [5.6, 1.5] });
    await manager.add('table', { level: 0, at: [1.2, 1.2], rot: 0 });
    const full = manager.exportState();
    void manager.setEmptied(true);
    const empty = manager.exportState();
    void manager.setEmptied(false);
    const steps = [() => manager.undo(), () => manager.undo(), () => manager.redo(), () => manager.redo()];
    expect(steps.map((step) => { step(); return manager.exportState(); })).toEqual([empty, full, empty, full]);
  });

  test('remettre les meubles : ils reviennent autour de ceux du visiteur, en une étape', async () => {
    const { manager, onChange } = await ready();
    void manager.setEmptied(true);
    const mine = (await manager.add('table', { level: 0, at: [5.7, 1.6], rot: 0 }))!;
    onChange.mockClear();
    void manager.setEmptied(false);
    expect([manager.isHidden('canape'), manager.isHidden('table'), at(manager, mine)]).toEqual([false, true, [5.7, 0, -1.6]]);
    expect(manager.removedItems().map((r) => r.uid)).toEqual(['table']);
    expect(onChange).toHaveBeenCalledTimes(1);
    manager.undo();
    expect([manager.emptied, manager.removedItems()]).toEqual([true, []]);
  });

  test('un meuble masqué n’est pas téléchargé avant d’être montré', async () => {
    const storage = fakeStorage();
    const first = await ready({ storage });
    void first.manager.setEmptied(true);
    const second = await ready({ storage });
    expect(second.loader.asked).toEqual(['evier.glb']);
    await second.manager.setEmptied(false);
    expect(uids(second.manager)).toEqual(['canape', 'table', 'evier']);
    expect(second.onChange).toHaveBeenCalledTimes(1);
  });

  test('l’interface garde la main sur la visibilité entre deux changements', async () => {
    const { manager } = await ready();
    manager.get('table')!.node.visible = false;
    manager.moveTo('table', 5.7, -1.5);
    expect(manager.get('table')!.node.visible).toBe(false);
  });
});

describe('changer de meuble, de coloris, de style', () => {
  test('remplacer : l’ancien reste jusqu’à l’arrivée du nouveau, puis une notification', async () => {
    const loader = fakeLoader({ hold: true });
    const { manager, onChange, root } = box({ loader });
    const start = manager.init();
    loader.release();
    await start;
    onChange.mockClear();
    const done = manager.replace('canape', 'canape_angle');
    await Promise.resolve();
    expect([manager.get('canape')!.def.id, onChange.mock.calls.length]).toEqual(['canape', 0]);
    loader.release();
    expect(await done).toBe(true);
    expect([manager.get('canape')!.def.id, onChange.mock.calls.length, nodesIn(root).length]).toEqual(['canape_angle', 1, 3]);
    // Plus profond : le dos reste contre le mur.
    expect(at(manager, 'canape')[2]).toBeCloseTo(-(2.99 - 0.75), 3);
  });

  test('deux remplacements de suite : le dernier demandé gagne', async () => {
    const { manager } = await ready();
    const [first, second] = [manager.replace('canape', 'canape_angle'), manager.replace('canape', 'canape_ancien')];
    expect(await Promise.all([first, second])).toEqual([false, true]);
    expect(manager.get('canape')!.def.id).toBe('canape_ancien');
  });

  test('retiré pendant le chargement de son remplaçant : il reste retiré', async () => {
    const { manager } = await ready();
    const pending = manager.replace('canape', 'canape_angle');
    manager.remove('canape');
    expect(await pending).toBe(false);
    expect(manager.isHidden('canape')).toBe(true);
  });

  test('remplaçant introuvable : rien ne change, et on dit pourquoi', async () => {
    const { manager, onChange } = await ready();
    const before = manager.exportState();
    expect(await manager.replace('canape', 'absent')).toBe(false);
    expect([manager.get('canape')!.def.id, manager.refusal]).toEqual(['canape', expect.stringContaining('Fauteuil perdu')]);
    expect(manager.exportState()).toEqual(before);
    expect(manager.warnings()[0]).toMatchObject({ kind: 'model' });
    expect(onChange).toHaveBeenCalledTimes(1);
    expect(await manager.replace('inconnu', 'canape')).toBe(false);
    expect(await manager.replace('canape', 'inconnu')).toBe(false);
  });

  test('rechoisir le même modèle ne change rien ; pour un meuble retiré, cela le remet', async () => {
    const { manager, onChange } = await ready();
    manager.setVariant('canape', 'fonce');
    onChange.mockClear();
    expect([await manager.replace('canape', 'canape'), manager.refusal]).toEqual([true, null]);
    expect([manager.get('canape')!.variant?.id, onChange.mock.calls.length]).toEqual(['fonce', 0]);
    manager.remove('canape');
    expect(await manager.replace('canape', 'canape')).toBe(true);
    expect(manager.isHidden('canape')).toBe(false);
  });

  test('meubles interchangeables : même emplacement, sans les modèles cachés', async () => {
    const { manager } = await ready();
    expect(manager.alternatives('canape').map((d) => d.id)).toEqual(['canape', 'canape_angle']);
    await manager.replace('canape', 'canape_ancien');
    expect(manager.alternatives('canape').map((d) => d.id)).toEqual(['canape', 'canape_angle', 'canape_ancien']);
    expect(manager.alternatives('inconnu')).toEqual([]);
  });

  test('coloris : la matière change de référence, l’autre exemplaire garde la sienne', async () => {
    const loader = fakeLoader({ models: { 'chaise.glb': { materials: ['tint_bois', 'acier'] } } });
    const { manager, onChange } = await ready({ loader });
    const [one, two] = [(await manager.add('chaise', { level: 0, at: [1, 1.5] }))!, (await manager.add('chaise', { level: 0, at: [2, 1.2] }))!];
    onChange.mockClear();
    const before = manager.get(two)!.tintMaterials[0];
    manager.setVariant(one, 'fonce');
    expect(`#${manager.get(one)!.tintMaterials[0].color.getHexString()}`).toBe('#333333');
    expect([manager.get(one)!.variant?.id, manager.get(two)!.tintMaterials[0], onChange.mock.calls.length]).toEqual(['fonce', before, 1]);
    manager.setVariant(one, 'inconnu');
    expect([manager.get(one)!.variant?.id, onChange.mock.calls.length]).toEqual(['fonce', 1]);
  });

  test('matières du site : demandées par nom, teintées par le coloris, jamais modifiées ni libérées', async () => {
    const shared = new Map<string, MeshStandardMaterial>();
    const libMaterial = vi.fn((name: string, color?: string) => {
      const key = `${name}|${color ?? ''}`;
      if (!shared.has(key)) shared.set(key, new MeshStandardMaterial({ name: key }));
      return shared.get(key)!;
    });
    const loader = fakeLoader({ models: { 'canape.glb': { materials: ['lib_oak', 'tint_linen'] } } });
    const { manager } = await ready({ loader, host: { libMaterial } });
    expect(materialsOf(manager.get('canape')!.node).map((m) => m.name)).toEqual(['oak|', 'linen|#eeeeee']);
    manager.setVariant('canape', 'fonce');
    expect(materialsOf(manager.get('canape')!.node).map((m) => m.name)).toEqual(['oak|', 'linen|#333333']);
    const disposed = vi.fn();
    for (const m of shared.values()) m.addEventListener('dispose', disposed);
    manager.dispose();
    expect(disposed).not.toHaveBeenCalled();
  });

  test('changer de style : une notification, les emplacements que le style ignore ne bougent pas', async () => {
    const { manager, onChange } = await ready();
    const table = manager.get('table')!.node;
    await manager.setStyle('large');
    expect([manager.style, manager.get('canape')!.def.id, manager.get('table')!.node]).toEqual(['large', 'canape_angle', table]);
    expect(onChange).toHaveBeenCalledTimes(1);
    expect(manager.styles().map((s) => s.id)).toEqual(['simple', 'large']);
  });

  test('réinitialiser un meuble, puis remeubler', async () => {
    const { manager } = await ready();
    manager.moveTo('canape', 1.5, -1.5);
    await manager.reset('canape');
    expect(at(manager, 'canape')).toEqual([2.6, 0, -2.54]);
    await manager.add('chaise', { level: 0, at: [1, 1.5] });
    manager.remove('table');
    await manager.refurnish();
    expect(uids(manager)).toEqual(['canape', 'table', 'evier']);
    expect(manager.items().every((p) => p.node.visible)).toBe(true);
    await manager.refurnish('large');
    expect(manager.style).toBe('large');
    await manager.resetAll();
    expect(manager.style).toBe('simple');
  });
});

describe('ajouter et dupliquer', () => {
  test('sans place exacte, le meuble se met contre un mur ; une étape, une notification', async () => {
    const { manager, onChange } = await ready();
    const uid = (await manager.add('canape', { level: 0, at: [5.5, 1.5] }))!;
    expect(uids(manager)).toEqual(['canape', 'table', 'evier', uid]);
    expect(manager.get(uid)).toMatchObject({ origin: 'added', item: { label: 'Canapé' } });
    expect(manager.issues(uid).filter((i) => i.blocking)).toEqual([]);
    expect([onChange.mock.calls.length, manager.canUndo]).toEqual([1, true]);
    manager.undo();
    expect([manager.get(uid), manager.canUndo, manager.canRedo]).toEqual([null, false, true]);
    manager.redo();
    expect(manager.get(uid)!.def.id).toBe('canape');
  });

  test('avec une place exacte et libre, il se pose là ; occupée, au plus près', async () => {
    const { manager } = await ready();
    const exact = (await manager.add('chaise', { level: 0, at: [1.5, 1.4], rot: 30, variant: 'fonce' }))!;
    expect(at(manager, exact)).toEqual([1.5, 0, -1.4]);
    expect([manager.get(exact)!.node.rotation.y, manager.get(exact)!.variant?.id]).toEqual([Math.PI / 6, 'fonce']);
    const pushed = (await manager.add('table', { level: 0, at: [2.6, 2.4], rot: 0 }))!;
    expect(manager.issues(pushed).filter((i) => i.blocking)).toEqual([]);
  });

  test('sans point visé, il va dans la pièce la plus adaptée', async () => {
    const { manager } = await ready();
    const uid = (await manager.add('canape_angle', { level: 0 }))!;
    expect(manager.get(uid)!.node.position.x).toBeLessThan(4);
  });

  test('refusé : pas de place, modèle inconnu, introuvable, valeurs absurdes', async () => {
    const { manager, onChange } = await ready();
    expect([await manager.add('enorme', { level: 0, at: [2, 1.5] }), manager.refusal]).toEqual([null, expect.stringMatching(/place/)]);
    expect([await manager.add('inconnu', { level: 0, at: [2, 1.5] }), manager.refusal]).toEqual([null, expect.any(String)]);
    expect([await manager.add('absent', { level: 0, at: [2, 1.5] }), manager.refusal]).toEqual([null, expect.stringContaining('Fauteuil perdu')]);
    expect(await manager.add('chaise', { level: 9, at: [2, 1.5] })).toBeNull();
    expect(await manager.add('chaise', { level: 0, at: [NaN, 1.5] })).toBeNull();
    expect(await manager.add('chaise', { level: 0, at: [2, 1.5], rot: Infinity })).toBeNull();
    expect(manager.canUndo).toBe(false);
    onChange.mockClear();
    expect([await manager.add('chaise', { level: 0, at: [2, 1.2] }), manager.refusal]).toEqual([expect.any(String), null]);
  });

  test('la hauteur demandée est bornée à la pièce', async () => {
    const { manager } = await ready();
    const uid = (await manager.add('cadre', { level: 0, at: [2.9, 2.985], rot: 0, z: 40 }))!;
    expect(at(manager, uid)[1]).toBeCloseTo(1.7, 6);
  });

  test('au-delà de la limite, on refuse au lieu d’écraser ; ce qui est mis de côté compte aussi', async () => {
    const { manager } = await ready();
    const many = Array.from({ length: 150 }, (_, i) => ({ uid: `a${i + 1}`, model: 'vase', level: 0, at: [1, 1] as [number, number], rot: 0 }));
    await manager.importState({ ...manager.exportState(), added: many }, { persist: false });
    expect([await manager.add('chaise', { level: 0, at: [2, 1.2] }), manager.refusal]).toEqual([null, expect.stringMatching(/150/)]);
    expect([await manager.duplicate('a1'), manager.refusal]).toEqual([null, expect.stringMatching(/150/)]);
    void manager.setEmptied(true);
    expect([await manager.add('chaise', { level: 0, at: [2, 1.2] }), manager.refusal]).toEqual([null, expect.stringMatching(/150/)]);
  });

  test('dupliquer : même modèle, même coloris, juste à côté', async () => {
    const { manager, onChange } = await ready();
    const chair = (await manager.add('chaise', { level: 0, at: [1.5, 1.4], rot: 0, variant: 'fonce' }))!;
    onChange.mockClear();
    const copy = (await manager.duplicate(chair))!;
    expect(manager.get(copy)).toMatchObject({ def: { id: 'chaise' }, variant: { id: 'fonce' } });
    const [a, b] = [at(manager, chair), at(manager, copy)];
    expect(Math.hypot(a[0] - b[0], a[2] - b[2])).toBeLessThan(0.7);
    expect(onChange).toHaveBeenCalledTimes(1);
    expect(await manager.duplicate('inconnu')).toBeNull();
    manager.remove('canape');
    expect(await manager.duplicate('canape')).toBeNull();
  });

  test('proposer une place sans rien poser', async () => {
    const { manager, onChange } = await ready();
    const spot = manager.suggest('cadre', { level: 0, at: [0.2, 1.5] })!;
    expect(spot).toMatchObject({ level: 0, rot: 90, z: 1.2 });
    expect(manager.suggest('chaise', { level: 0, at: [1.5, 1.4], yaw: 0 })).not.toHaveProperty('z');
    expect([manager.suggest('inconnu', { level: 0 }), manager.suggest('enorme', { level: 0 }), manager.suggest('chaise', { level: 9 })]).toEqual([null, null, null]);
    expect([onChange.mock.calls.length, manager.canUndo]).toEqual([0, false]);
    expect(await manager.add('cadre', spot)).toEqual(expect.any(String));
  });
});

describe('peinture et sols', () => {
  test('l’origine, complétée par les choix ; null rend l’origine', async () => {
    const { manager, onChange } = await ready();
    manager.setFinish('a', { wall: { color: '#aabbcc' } });
    expect(manager.finishes()).toEqual({ a: { floor: { materialId: 'parquet' }, wall: { color: '#aabbcc' } } });
    manager.setFinish('a', null);
    expect(manager.finishes()).toEqual({ a: { floor: { materialId: 'parquet' } } });
    expect(onChange).toHaveBeenCalledTimes(2);
    manager.undo();
    expect(manager.finishes().a.wall).toEqual({ color: '#aabbcc' });
  });

  test('pièce inconnue ou finition identique : ni étape, ni notification', async () => {
    const { manager, onChange } = await ready();
    manager.setFinish('cave', { wall: { color: '#aabbcc' } });
    manager.setFinish('a', null);
    expect([manager.finishes(), manager.canUndo, onChange.mock.calls.length]).toEqual([{ a: { floor: { materialId: 'parquet' } } }, false, 0]);
  });
});

describe('ambiance et boiseries', () => {
  const colored = { ...catalog, items: catalog.items.map((d) => (d.id === 'canape_angle' ? { ...d, tint: 'linen' } : d)) };
  const withAmbiances = {
    ...structuredClone(presets),
    ambiances: [{
      id: 'claire', name: 'Claire', tagline: '', swatch: [], style: 'large', wood: '#aa8855', light: { sun: 1, sunColor: '#ffffff', ambient: 1 },
      rooms: { autre: { wall: { materialId: 'uni', color: '#c5d0bb' } } }, woodwork: { door: { materialId: 'bois', color: '#f4f1ea' } }, colors: { sofa: '#445566' },
    }],
  } as unknown as SetupOptions['presets'];

  test('vraie maison : essayer toutes les ambiances à la suite ne déplace rien, et on retrouve la maison de départ', async () => {
    const { manager } = setup();
    await manager.init();
    const places = () => Object.fromEntries(manager.items().map((p) => [p.uid, at(manager, p.uid)]));
    const first = places();
    for (const { id } of manager.ambiances()) {
      await manager.setAmbiance(id);
      expect(manager.exportState().overrides, id).toEqual({});
    }
    await manager.setAmbiance(null);
    expect(places()).toEqual(first);
  });

  test('une ambiance change tout en une seule étape et une seule notification', async () => {
    const { manager, onChange } = await ready({ catalog: colored, presets: withAmbiances });
    expect([manager.ambiance, manager.ambiances().map((a) => a.id)]).toEqual([null, ['claire']]);
    await manager.setAmbiance('claire');
    expect(onChange).toHaveBeenCalledTimes(1);
    expect(manager.ambiance).toBe('claire');
    expect(manager.get('canape')).toMatchObject({ def: { id: 'canape_angle' }, variant: { color: '#445566' } });
    expect(manager.finishes().a).toEqual({ wall: { materialId: 'uni', color: '#c5d0bb' }, floor: { materialId: 'parquet' } });
    expect(manager.houseFinishes()).toEqual({ door: { materialId: 'bois', color: '#f4f1ea' } });
    manager.undo();
    await vi.waitFor(() => expect(manager.get('canape')?.def.id).toBe('canape'));
    expect([manager.ambiance, manager.houseFinishes()]).toEqual([null, {}]);
  });

  test('après une ambiance, chaque couleur se change encore', async () => {
    const { manager } = await ready({ catalog: colored, presets: withAmbiances });
    await manager.setAmbiance('claire');
    manager.setVariant('canape', '#C0FFEE');
    manager.setHouseFinish('door', { materialId: 'bois', color: '#101010' });
    manager.setFinishes(['a', 'b', 'grenier'], { wall: { materialId: 'uni', color: '#222222' } });
    expect(manager.get('canape')!.variant).toEqual({ id: '#c0ffee', name: 'Couleur libre', color: '#c0ffee' });
    expect(manager.houseFinishes().door!.color).toBe('#101010');
    expect(Object.entries(manager.finishes()).map(([room, f]) => [room, f.wall!.color])).toEqual([['a', '#222222'], ['b', '#222222']]);
    manager.undo();
    expect(manager.finishes().b.wall!.color).toBe('#c5d0bb');
    manager.setHouseFinish('door', null);
    expect(manager.houseFinishes().door!.color).toBe('#f4f1ea');
  });

  test('un curseur de couleur qu’on fait glisser : l’affichage suit, une seule étape à annuler', async () => {
    const { manager, onChange } = await ready({ catalog: colored });
    await manager.replace('canape', 'canape_angle');
    onChange.mockClear();
    for (const hex of ['#111111', '#222222', '#333333']) manager.setVariant('canape', hex, { live: true });
    for (const hex of ['#444444', '#555555']) manager.setFinishes(['a', 'b'], { wall: { materialId: 'uni', color: hex } }, { live: true });
    for (const hex of ['#666666', '#777777']) manager.setHouseFinish('door', { materialId: 'bois', color: hex }, { live: true });
    expect(onChange).toHaveBeenCalledTimes(7);
    expect([manager.get('canape')!.variant!.color, manager.finishes().b.wall!.color, manager.houseFinishes().door!.color]).toEqual(['#333333', '#555555', '#777777']);
    manager.undo();
    expect(manager.houseFinishes()).toEqual({});
    manager.undo();
    expect(manager.finishes().b).toBeUndefined();
    manager.undo();
    expect(manager.get('canape')).toMatchObject({ def: { id: 'canape_angle' } });
    expect(manager.get('canape')!.variant?.color).not.toBe('#111111');
  });

  test('un meuble ajouté prend une couleur libre, ou celle de l’ambiance', async () => {
    const { manager } = await ready({ catalog: colored, presets: withAmbiances });
    const free = await manager.add('canape_angle', { level: 0, at: [2, 1], variant: '#123456' });
    expect(manager.get(free!)!.variant!.color).toBe('#123456');
    await manager.setAmbiance('claire');
    expect(manager.get(free!)!.variant!.color).toBe('#445566');
  });

  test('une ambiance inconnue ne change rien', async () => {
    const { manager, onChange } = await ready({ presets: withAmbiances });
    await manager.setAmbiance('baroque');
    expect([onChange.mock.calls.length, manager.ambiance, manager.canUndo]).toEqual([0, null, false]);
  });
});

describe('enregistrer et relire', () => {
  test('tout revient au rechargement, avec un état identique', async () => {
    const { manager, reopen } = await ready();
    manager.moveTo('table', 5.4, -1.4);
    manager.setVariant('canape', 'fonce');
    const added = (await manager.add('chaise', { level: 0, at: [1.5, 1.4], rot: 45 }))!;
    const again = reopen();
    await again.init();
    expect(JSON.stringify(again.state)).toBe(JSON.stringify(manager.state));
    expect([at(again, 'table'), at(again, added), again.get('canape')!.variant?.id]).toEqual([at(manager, 'table'), at(manager, added), 'fonce']);
  });

  test('l’état dit ce que le visiteur a changé : retraits, coloris, ajouts', async () => {
    const { manager } = await ready();
    manager.remove('table');
    manager.setVariant('canape', 'fonce');
    const added = (await manager.add('chaise', { level: 0, at: [1.5, 1.4], variant: 'fonce' }))!;
    const { overrides, added: [chair] } = manager.state;
    expect([overrides.table.removed, overrides.canape.variant, chair.uid, chair.variant]).toEqual([true, 'fonce', added, 'fonce']);
  });

  test('stockage plein : on prévient, et le message part quand la place revient', async () => {
    const storage = fakeStorage(true);
    const { manager } = await ready({ storage });
    manager.remove('table');
    expect(manager.warnings()).toEqual([{ kind: 'storage', message: expect.stringMatching(/pleine/) }]);
    storage.full = false;
    void manager.restore('table');
    expect(manager.warnings()).toEqual([]);
  });

  test('sans stockage du tout, l’aménagement marche quand même', async () => {
    const { manager } = await ready({ storage: null });
    manager.remove('table');
    expect([manager.isHidden('table'), manager.warnings()[0].kind]).toEqual([true, 'storage']);
  });

  test('un lien ouvert reste à l’essai tant qu’on ne le garde pas', async () => {
    const storage = fakeStorage();
    const { manager, onChange } = await ready({ storage });
    const shared = { ...manager.exportState(), overrides: { table: { removed: true as const } }, added: [{ uid: 'a1', model: 'chaise', level: 0, at: [1.5, 1.4] as [number, number], rot: 0 }] };
    await manager.importState(shared, { persist: false });
    expect([uids(manager), manager.isHidden('table'), manager.isDraft, storage.data.size]).toEqual([['canape', 'table', 'evier', 'a1'], true, true, 0]);
    manager.moveTo('a1', 1.7, -1.3);
    expect(storage.data.size).toBe(0);
    onChange.mockClear();
    manager.persist();
    expect([manager.isDraft, onChange.mock.calls.length, JSON.parse(storage.data.get(storageKey('boite'))!).added[0].at]).toEqual([false, 1, [1.7, 1.3]]);
  });

  test('revenir au sien d’un coup, après avoir retouché l’aménagement reçu', async () => {
    const { manager, onChange } = await ready();
    expect(manager.untouched).toBe(true);
    manager.remove('table');
    expect(manager.untouched).toBe(false);
    await manager.importState({ ...manager.exportState(), overrides: { evier: { removed: true } } }, { persist: false });
    manager.moveTo('canape', 3.4, -1.2);
    onChange.mockClear();
    expect(manager.leave()).toBe(true);
    expect([manager.isDraft, manager.isHidden('table'), manager.isHidden('evier'), onChange.mock.calls.length]).toEqual([false, true, false, 1]);
    expect(manager.leave()).toBe(false);
  });

  test('ouvrir un lien s’annule ; ce qui n’existe plus est laissé de côté et signalé', async () => {
    const { manager } = await ready();
    await manager.importState({ ...manager.exportState(), added: [{ uid: 'a1', model: 'disparu', level: 0, at: [1, 1], rot: 0 }] }, { persist: true });
    expect(manager.warnings()).toEqual([{ kind: 'data', message: expect.stringMatching(/^1 /) }]);
    manager.undo();
    expect([manager.isDraft, manager.canUndo]).toEqual([false, false]);
    await expect(manager.importState(null as never, { persist: true })).rejects.toThrow();
  });

  test('l’état exporté est une copie : le modifier ne change rien', async () => {
    const { manager } = await ready();
    manager.exportState().overrides.canape = { removed: true };
    expect(manager.isHidden('canape')).toBe(false);
  });
});

describe('jardin', () => {
  test('un arbre choisi depuis une chambre de l’étage se plante au jardin ; il ne rentre dans aucune pièce', async () => {
    const { manager, plan } = setup();
    await manager.init();
    const uid = (await manager.add('arbre_olivier', { level: 1, at: [2, 1] }))!;
    const { item } = manager.get(uid)!;
    expect(item.level).toBe(0);
    expect(pointInPolygon(item.at, plan!.levels[0].footprint)).toBe(false);
    expect(manager.issues(uid)).toEqual([]);
  });
});

describe('fermer', () => {
  test('tout est retiré de la scène ; les demandes tardives ne font rien', async () => {
    const { manager, root, onChange } = await ready();
    const late = manager.add('chaise', { level: 0, at: [1.5, 1.4] });
    manager.dispose();
    expect(await late).toBeNull();
    expect([nodesIn(root), manager.items(), onChange.mock.calls.length]).toEqual([[], [], 0]);
  });

  test('page quittée en plein déplacement : la dernière place est gardée', async () => {
    const { manager, onChange, reopen } = await ready();
    manager.moveTo('table', 5.4, -1.4, false);
    manager.dispose();
    expect(onChange).not.toHaveBeenCalled();
    const again = reopen();
    await again.init();
    expect(at(again, 'table')).toEqual([5.4, 0, -1.4]);
  });
});
