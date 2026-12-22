import { Group } from 'three';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import type { Property } from '../../types';
import { disposeSharedLoaders, sharedLoaders } from '../furniture/loaders';
import { LightVolume } from '../render/lightVolume';
import { loadHouseFiles } from './files';

const property = { id: 'boite', model: 'boite.glb' } as Property;
const scene = new Group();

beforeEach(() => {
  const { gltf, draco } = sharedLoaders();
  vi.spyOn(draco, 'preload').mockReturnValue(draco);
  vi.spyOn(gltf, 'loadAsync').mockResolvedValue({ scene } as never);
  vi.spyOn(LightVolume, 'load').mockResolvedValue(null);
});
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  disposeSharedLoaders();
});

describe('fichiers d’une maison', () => {
  test('la maison, sa lumière et les matières, au bon endroit ; le décodeur est demandé tout de suite', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => ({ materials: [] }) })));
    const files = await loadHouseFiles('/visite3d/', property, null);
    expect(files).toEqual({ root: scene, volume: null, library: { materials: [] } });
    expect(sharedLoaders().gltf.loadAsync).toHaveBeenCalledWith('/visite3d/models/boite.glb');
    expect(LightVolume.load).toHaveBeenCalledWith('/visite3d/data/light/boite.bin', null);
    expect(fetch).toHaveBeenCalledWith('/visite3d/data/lib-materials.json');
    expect(sharedLoaders().draco.preload).toHaveBeenCalledOnce();
  });

  test.each([
    ['fichier absent', async () => ({ ok: false })],
    ['réseau coupé', async () => { throw new TypeError('réseau'); }],
  ])('sans les matières communes (%s), la maison s’ouvre quand même', async (_, answer) => {
    vi.stubGlobal('fetch', vi.fn(answer));
    expect(await loadHouseFiles('/', property, null)).toMatchObject({ root: scene, library: null });
  });

  test('sans la maison, l’erreur remonte', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ ok: false })));
    vi.mocked(sharedLoaders().gltf.loadAsync).mockRejectedValue(new Error('404'));
    await expect(loadHouseFiles('/', property, null)).rejects.toThrow('404');
  });
});
