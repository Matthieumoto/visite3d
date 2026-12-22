import { afterEach, describe, expect, test, vi } from 'vitest';
import { loadPicture } from './pictures';

/** Une image de navigateur, qui se décode ou non. */
function fakeImage(decode: () => Promise<void>) {
  const made: { src: string; fetchPriority: string }[] = [];
  vi.stubGlobal('Image', class {
    src = '';
    fetchPriority = 'auto';
    decode = decode;
    constructor() { made.push(this); }
  });
  return made;
}

afterEach(() => vi.unstubAllGlobals());

describe('images des matières', () => {
  test('demandées sans attendre leur tour, et prêtes à servir', async () => {
    const made = fakeImage(() => Promise.resolve());
    const texture = await loadPicture('textures/lib/wood_color.webp');
    expect(made).toMatchObject([{ src: 'textures/lib/wood_color.webp', fetchPriority: 'high' }]);
    expect(texture.image).toBe(made[0]);
    expect(texture.version).toBe(1);
  });

  test('une image introuvable se signale', async () => {
    fakeImage(() => Promise.reject(new Error('introuvable')));
    await expect(loadPicture('textures/absente.webp')).rejects.toThrow('introuvable');
  });
});
