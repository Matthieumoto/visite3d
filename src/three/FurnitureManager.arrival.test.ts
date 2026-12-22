/** L'arrivée des meubles sur un réseau lent : dans quel ordre, par paquets, et ce que l'interface en sait. */
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { boxPlan } from '../layout/__fixtures__/boxPlan';
import { fakeDef } from '../layout/__fixtures__/realData';
import { nearestRoom } from '../layout/rooms';
import type { Layout } from '../types';
import { fakeLoader } from './furniture/__fixtures__/fakeModels';
import { aim, setup } from './furniture/__fixtures__/setup';

/** Plus long que l'intervalle entre deux paquets (ms). */
const LONG = 500;
const catalog = {
  version: 1,
  items: [
    fakeDef('lit', { dimensions: [1.6, 0.8, 2], category: 'bed', slot: 'bed' }), fakeDef('table', { dimensions: [1.2, 0.75, 0.8] }),
    fakeDef('commode', { dimensions: [0.8, 0.8, 0.4] }), fakeDef('chene', { dimensions: [4, 6, 4], category: 'outdoor', slot: 'tree' }),
    fakeDef('perdu', { dimensions: [0.3, 0.3, 0.3] }),
  ],
};
const layout: Layout = {
  version: 1, property: 'boite', zone: 'Test', defaultStyle: 'simple',
  items: [
    { uid: 'commode', slot: 'dresser', model: 'commode', label: 'Commode', level: 0, at: [6.6, 0.4], rot: 180 },
    { uid: 'table', slot: 'sideboard', model: 'table', label: 'Table', level: 0, at: [2, 1.5], rot: 0 },
    { uid: 'lit', slot: 'bed', model: 'lit', label: 'Lit', level: 0, at: [5.6, 1.9], rot: 0 },
    { uid: 'chene', slot: 'tree', model: 'chene', label: 'Chêne', level: 0, at: [2, -6], rot: 0 },
  ],
};

/** Une maison dont chaque fichier attend qu'on le laisse arriver. */
function slow(change: Partial<Layout> = {}, broken: string[] = []) {
  const onArrival = vi.fn();
  const loader = fakeLoader({ hold: true, broken });
  const context = setup({ layout: { ...layout, ...change }, catalog, plan: boxPlan(), loader, host: { onArrival } });
  /** Laisse arriver ces fichiers, `later` ms après les précédents. */
  const arrive = async (later: number, ...ids: string[]) => {
    vi.advanceTimersByTime(later);
    loader.release(...ids.map((id) => `${id}.glb`));
    for (let i = 0; i < 20; i++) await Promise.resolve();
  };
  return { ...context, onArrival, arrive, here: () => context.manager.items().map((p) => p.uid).sort() };
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ['performance'] });
  vi.spyOn(console, 'warn').mockImplementation(() => {});
});
afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

describe('arrivée des meubles', () => {
  test('devant la maison fermée, le jardin arrive d’abord, puis les grands meubles', () => {
    const { manager, loader } = slow();
    void manager.init();
    expect(loader.asked).toEqual(['chene.glb', 'lit.glb', 'table.glb', 'commode.glb']);
  });

  test('vraies données : rien de la maison ne passe devant le jardin, et la pièce où l’on entre passe devant tout', async () => {
    const loader = fakeLoader({ hold: true });
    const { manager, layout: real, plan } = setup({ loader });
    const inHouse = (file: string) => real.items.some((i) => manager.layout === real && i.level === 1 && `${i.model}.glb` === file);
    void manager.init();
    const first = [...loader.asked];
    expect(first.length).toBeLessThan(30);
    expect(first.filter(inHouse)).toEqual([]);
    manager.favour({ level: 1, room: 'ch2' });
    loader.release();
    await new Promise((r) => setTimeout(r));
    const inRoom = new Set(real.items.filter((i) => i.level === 1 && nearestRoom(plan, 1, i.at, 0.3)?.id === 'ch2').map((i) => `${i.model}.glb`));
    const next = loader.asked.slice(first.length);
    expect(next.slice(0, 5).every((file) => inRoom.has(file))).toBe(true);
  });

  test('ce qui est arrivé se montre par paquets, et l’interface sait où on en est', async () => {
    const { manager, arrive, here, onChange, onArrival } = slow();
    const all = manager.init();
    await arrive(0, 'lit');
    expect([here(), onChange.mock.calls.length, onArrival.mock.calls]).toEqual([[], 0, []]);
    await arrive(LONG, 'table');
    expect([here(), onChange.mock.calls.length]).toEqual([['lit', 'table'], 1]);
    expect(onArrival.mock.calls).toEqual([[{ share: 0.5, inView: false }]]);
    await arrive(LONG, 'chene');
    expect([here(), onArrival.mock.lastCall]).toEqual([['chene', 'lit', 'table'], [{ share: 0.75, inView: true }]]);
    await arrive(10, 'commode');
    await all;
    expect([here(), onChange.mock.calls.length, onArrival.mock.lastCall]).toEqual([['chene', 'commode', 'lit', 'table'], 3, [null]]);
  });

  test('un modèle introuvable n’empêche pas de finir', async () => {
    const items = [...layout.items, { uid: 'perdu', slot: 'sideboard', model: 'perdu', label: 'Perdu', level: 0, at: [1, 1] as [number, number], rot: 0 }] as Layout['items'];
    const { manager, arrive, here, onArrival } = slow({ items }, ['perdu.glb']);
    const all = manager.init();
    await arrive(LONG, 'perdu');
    expect(onArrival.mock.lastCall).toEqual([{ share: expect.closeTo(0.2, 5), inView: false }]);
    await arrive(0, 'chene', 'lit', 'table', 'commode');
    await all;
    expect([here().length, onArrival.mock.lastCall]).toEqual([4, [null]]);
  });

  test('sur un bon réseau, tout se montre d’un coup : une notification, et rien à dire', async () => {
    const { manager, arrive, onChange, onArrival } = slow();
    const all = manager.init();
    await arrive(LONG / 2, 'chene', 'lit', 'table', 'commode');
    await all;
    expect([onChange.mock.calls.length, onArrival.mock.calls]).toEqual([1, []]);
  });

  test('un paquet qui arrive pendant un glisser se montre, sans déranger le geste', async () => {
    const { manager, arrive, here, onChange } = slow();
    const all = manager.init();
    await arrive(LONG, 'table');
    onChange.mockClear();
    manager.beginGesture();
    manager.dragTo('table', aim([2, 6, 0], [2, 0.75, -1.5]));
    manager.dragTo('table', aim([2, 6, 0], [1.2, 0.75, -1.5]));
    const held = manager.get('table')!.node.position.x;
    expect(held).toBeLessThan(1.5);
    await arrive(LONG, 'lit');
    expect([here(), manager.get('table')!.node.position.x, onChange.mock.calls.length]).toEqual([['lit', 'table'], held, 0]);
    manager.endGesture();
    expect(onChange).toHaveBeenCalledTimes(1);
    await arrive(LONG, 'chene', 'commode');
    await all;
    manager.undo();
    expect([here().length, manager.get('table')!.node.position.x]).toEqual([4, 2]);
  });

  test('un lien reçu s’ouvre avant l’arrivée des meubles : seuls les siens se chargent', async () => {
    const { manager, loader } = slow();
    const mine = manager.state;
    void manager.importState({ ...mine, overrides: { chene: { removed: true }, lit: { removed: true } } }, { persist: true });
    expect(manager.state).not.toBe(mine);
    expect(loader.asked).toEqual(['table.glb', 'commode.glb']);
  });
});
