import { resolve } from 'node:path';
import { describe, expect, test } from 'vitest';
import { checkGltfFiles, resolveInside } from './lib/paths.mjs';

const dir = resolve('/projet/_downloads/sofa_02');

describe('chemin gardé dans un dossier', () => {
  test.each(['textures/sofa_02_diff_1k.jpg', 'sofa_02.bin', '..sofa.bin', 'textures/../sofa_02.bin'])('accepte %s', (file) => {
    expect(resolveInside(dir, file)).toBe(resolve(dir, file));
  });

  test.each(['../../../outside.txt', '../sofa_02-bis/x.bin', '/etc/hosts', '..', '.', '', 'textures/../../x'])('refuse « %s »', (file) => {
    expect(() => resolveInside(dir, file)).toThrow('hors du dossier');
  });
});

describe('fichiers cités par un .gltf', () => {
  test('accepte les fichiers du dossier et les données intégrées', () => {
    expect(() => checkGltfFiles({ buffers: [{ uri: 'sofa_02.bin' }, {}], images: [{ uri: 'textures/a%20b.jpg' }, { uri: 'data:image/png;base64,AAAA' }] }, dir)).not.toThrow();
    expect(() => checkGltfFiles({}, dir)).not.toThrow();
  });

  test.each(['../../../secret.png', '%2e%2e/%2e%2e/secret.png', '/etc/hosts'])('refuse %s', (uri) => {
    expect(() => checkGltfFiles({ images: [{ uri }] }, dir)).toThrow('hors du dossier');
    expect(() => checkGltfFiles({ buffers: [{ uri }] }, dir)).toThrow('hors du dossier');
  });
});
