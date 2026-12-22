import { Group } from 'three';
import { afterEach, describe, expect, test, vi } from 'vitest';
import { disposeSharedLoaders, loadFurniture, sharedLoaders } from './loaders';

afterEach(() => disposeSharedLoaders());

describe('chargeurs partagés', () => {
  test('un seul jeu pour tout le viewer, refait après libération', () => {
    const first = sharedLoaders();
    expect(sharedLoaders()).toBe(first);
    disposeSharedLoaders();
    disposeSharedLoaders();
    expect(sharedLoaders()).not.toBe(first);
  });

  test('un meuble vient de models/furniture/, et on n’en garde que la scène', async () => {
    const scene = new Group();
    const load = vi.spyOn(sharedLoaders().gltf, 'loadAsync').mockResolvedValue({ scene } as never);
    expect(await loadFurniture('lit double.glb')).toBe(scene);
    expect(load.mock.calls[0][0]).toMatch(/models\/furniture\/lit%20double\.glb$/);
  });
});
