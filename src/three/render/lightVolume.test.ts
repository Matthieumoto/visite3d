import { describe, expect, it } from 'vitest';
import { Vector3 } from 'three';
import { decodeLightFile, interleave, sampleFaces, type LightFile } from './lightVolume';

type Value = (set: number, channel: number, x: number, y: number, z: number) => number;

/** Fabrique un fichier (déjà décompressé) comme blender/bake_light.py : ligne JSON, puis canaux (0..127) en écarts sur x, y, z. */
function makeFile(size: [number, number, number], sets: string[], value: Value) {
  const [nx, ny, nz] = size;
  const header = JSON.stringify({ version: 1, size, step: [0.5, 0.5, 0.5], origin: [0, 0, 0], sets });
  const bytes: number[] = [...new TextEncoder().encode(`${header}\n`)];
  sets.forEach((_, s) => {
    for (let c = 0; c < 8; c++) {
      const at = (x: number, y: number, z: number) => (x < 0 || y < 0 || z < 0 ? 0 : value(s, c, x, y, z));
      const dx = (x: number, y: number, z: number) => at(x, y, z) - at(x - 1, y, z);
      const dxy = (x: number, y: number, z: number) => dx(x, y, z) - dx(x, y - 1, z);
      for (let z = 0; z < nz; z++)
        for (let y = 0; y < ny; y++)
          for (let x = 0; x < nx; x++) bytes.push(((dxy(x, y, z) - dxy(x, y, z - 1)) % 256 + 256) % 256);
    }
  });
  return new Uint8Array(bytes);
}

describe('decodeLightFile', () => {
  it('retrouve chaque canal de chaque jeu', () => {
    const value = (s: number, c: number, x: number, y: number, z: number) => (s * 97 + c * 31 + x * 57 + y * 73 + z * 45) % 128;
    const file = decodeLightFile(makeFile([3, 2, 2], ['jour', 'soir'], value));

    expect(file.sets).toEqual(['jour', 'soir']);
    expect(file.size).toEqual([3, 2, 2]);
    const at = (x: number, y: number, z: number) => (z * 2 + y) * 3 + x;
    expect(file.faces[0][at(2, 1, 1) * 4 + 3]).toBe(value(0, 3, 2, 1, 1) * 2);
    expect(file.sides[1][at(1, 0, 1) * 4 + 2]).toBe(value(1, 6, 1, 0, 1) * 2);
  });

  it('refuse un fichier tronqué ou d’une autre version', () => {
    const good = makeFile([3, 2, 2], ['jour'], () => 10);
    expect(() => decodeLightFile(good.slice(0, good.length - 1))).toThrow(/tronqué/);
    const other = new TextEncoder().encode(`${JSON.stringify({ version: 9, size: [1, 1, 1], step: [1, 1, 1], origin: [0, 0, 0], sets: [] })}\n`);
    expect(() => decodeLightFile(other)).toThrow(/version/);
  });

  it('refuse un en-tête illisible', () => {
    expect(() => decodeLightFile(new Uint8Array([1, 2, 3]))).toThrow();
  });
});

describe('interleave', () => {
  it('annule les écarts, modulo 256, et double les valeurs', () => {
    const planar = new Uint8Array([100, 246, /* canal 2 */ 1, 9]);
    expect([...interleave(planar, 2, 2, 1, 1)]).toEqual([200, 2, 180, 20]);
  });
});

describe('sampleFaces', () => {
  const file: LightFile = decodeLightFile(makeFile([2, 1, 1], ['jour'], (_, c, x) => (c === 2 ? (x === 0 ? 0 : 127) : 64)));

  it('interpole entre deux sondes', () => {
    expect(sampleFaces(file, 0, new Vector3(0.25, 0, 0), new Vector3(0, 1, 0))).toBeCloseTo(0.5, 2);
    expect(sampleFaces(file, 0, new Vector3(0.5, 0, 0), new Vector3(0, 1, 0))).toBeCloseTo(1, 2);
  });

  it('reste au bord de la grille quand on en sort', () => {
    expect(sampleFaces(file, 0, new Vector3(9, 9, 9), new Vector3(0, 1, 0))).toBeCloseTo(1, 2);
  });

  it('choisit la face selon la direction', () => {
    expect(sampleFaces(file, 0, new Vector3(0, 0, 0), new Vector3(1, 0, 0))).toBeCloseTo(128 / 255, 2);
  });
});
