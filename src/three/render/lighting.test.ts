import { MeshStandardMaterial, Scene, Vector3, type WebGLRenderer } from 'three';
import { describe, expect, test, vi } from 'vitest';
import type { LightVolume } from './lightVolume';
import { Lighting } from './lighting';

vi.mock('three', async (load) => ({
  ...(await load<typeof import('three')>()),
  PMREMGenerator: class { fromScene() { return { texture: null }; } dispose() {} },
}));

/** Maison de z < 5, jardin au-delà ; la nuit, la clarté dépend de la dernière teinte reçue. */
function night() {
  let glow = 0;
  const volume = {
    isOutside: (p: Vector3) => p.z > 5, brightness: () => glow, sameRoom: () => true,
    setLight: (_: unknown, lamps: { g: number }) => { glow = lamps.g; }, setLamps() {}, patch() {}, dispose() {},
  } as unknown as LightVolume;
  const renderer = { domElement: new EventTarget(), shadowMap: {}, toneMappingExposure: 1 } as unknown as WebGLRenderer;
  const lighting = new Lighting(renderer, new Scene(), { light: false });
  lighting.setVolume(volume);
  lighting.setLampMode('on');
  const pane = new MeshStandardMaterial({ name: 'glass' });
  lighting.patch(pane);
  return { lighting, renderer, pane };
}
const INSIDE = new Vector3(0, 1.6, 0), GARDEN = new Vector3(0, 1.6, 9);

describe('commencer la visite, le soir', () => {
  test.each([['jardin', INSIDE, GARDEN, 0.6], ['séjour', GARDEN, INSIDE, 0]])('arrivée au %s : vitres et exposition justes dès la première image', (_, above, eye, glow) => {
    const { lighting, renderer, pane } = night();
    lighting.update(0.016, above);
    lighting.setWalking(true, eye);
    const first = [pane.emissiveIntensity, renderer.toneMappingExposure];
    for (let i = 0; i < 600; i++) lighting.update(0.016, eye);
    expect(first[0]).toBeCloseTo(glow, 6);
    expect(first).toEqual([expect.closeTo(pane.emissiveIntensity, 3), expect.closeTo(renderer.toneMappingExposure, 3)]);
  });
});
