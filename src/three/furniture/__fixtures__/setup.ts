/** Un gestionnaire de meubles complet, sans WebGL, réseau ni navigateur (jamais importé par le site). */
import { Group, Raycaster, Vector3, type WebGLRenderer } from 'three';
import { vi } from 'vitest';
import { realCatalog, realLayout, realMaterials, realPlan, realPresets } from '../../../layout/__fixtures__/realData';
import type { StorageLike } from '../../../layout/storage';
import type { AppData, FurnitureCatalog, Layout, PlanData, PresetFile } from '../../../types';
import { FurnitureManager, type FurnitureHost } from '../../FurnitureManager';
import { fakeLoader, type FakeLoader } from './fakeModels';

/** localStorage de test. `full` : chaque écriture échoue. */
export function fakeStorage(full = false): StorageLike & { data: Map<string, string>; full: boolean } {
  const data = new Map<string, string>();
  const store = {
    data, full,
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => {
      if (store.full) throw new DOMException('plein', 'QuotaExceededError');
      data.set(key, value);
    },
    removeItem: (key: string) => { data.delete(key); },
  };
  return store;
}

export interface SetupOptions {
  layout?: Layout;
  plan?: PlanData | null;
  catalog?: FurnitureCatalog;
  presets?: PresetFile;
  loader?: FakeLoader;
  storage?: StorageLike | null;
  host?: Partial<FurnitureHost>;
}

/** Une maison vide (un groupe par étage) et son gestionnaire. Par défaut : les vraies données du bien vm3562. */
export function setup(options: SetupOptions = {}) {
  const { layout = realLayout(), catalog = realCatalog(), presets = realPresets(), loader = fakeLoader(), storage = fakeStorage() } = options;
  const plan = options.plan === undefined ? realPlan() : options.plan;
  const root = new Group();
  const groups = new Map<number, Group>();
  for (const { index } of plan?.levels ?? [{ index: 0 }]) {
    const group = new Group();
    group.name = `level_${index}`;
    root.add(group);
    groups.set(index, group);
  }
  const onChange = vi.fn(), decorate = vi.fn();
  const host: FurnitureHost = {
    levelGroup: (i) => groups.get(i) ?? null,
    floorLocalY: (i) => plan?.levels.find((l) => l.index === i)?.z ?? 0,
    onChange, decorate, ...options.host,
  };
  const data: AppData = { materials: realMaterials(), furniture: catalog, presets, properties: { version: 1, agents: [], properties: [] } };
  const manager = new FurnitureManager({} as WebGLRenderer, data, layout, host, plan, { loadModel: loader.load, storage });
  /** Un autre visiteur (ou la même page rechargée) avec le même stockage. */
  const reopen = () => new FurnitureManager({} as WebGLRenderer, data, layout, { ...host, onChange: () => {} }, plan, { loadModel: fakeLoader().load, storage });
  return { manager, root, groups, onChange, decorate, loader, storage, data, layout, plan, reopen };
}

/** Rayon d'un œil vers un point, en coordonnées du monde. */
export function aim(from: [number, number, number], to: [number, number, number]): Raycaster {
  const origin = new Vector3(...from);
  return new Raycaster(origin, new Vector3(...to).sub(origin).normalize());
}
