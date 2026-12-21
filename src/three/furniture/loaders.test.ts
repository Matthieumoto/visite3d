import { Group, type WebGLRenderer } from 'three';
import { afterEach, describe, expect, test, vi } from 'vitest';
import { disposeSharedLoaders, furnitureLoader, sharedLoaders } from './loaders';

/** Le peu que KTX2Loader demande à la carte graphique : aucun format compressé disponible. */
const renderer = { extensions: { has: () => false }, capabilities: {} } as unknown as WebGLRenderer;

afterEach(() => disposeSharedLoaders());

describe('chargeurs partagés', () => {
  test('un seul jeu pour tout le viewer, refait après libération', () => {
    const first = sharedLoaders(renderer);
    expect(sharedLoaders(renderer)).toBe(first);
    disposeSharedLoaders();
    disposeSharedLoaders();
    expect(sharedLoaders(renderer)).not.toBe(first);
  });

  test('un meuble vient de models/furniture/, et on n’en garde que la scène', async () => {
    const scene = new Group();
    const load = vi.spyOn(sharedLoaders(renderer).gltf, 'loadAsync').mockResolvedValue({ scene } as never);
    expect(await furnitureLoader(renderer)('lit double.glb')).toBe(scene);
    expect(load.mock.calls[0][0]).toMatch(/models\/furniture\/lit%20double\.glb$/);
  });
});
