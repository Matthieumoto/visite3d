import { describe, expect, it } from 'vitest';
import { ShaderChunk, Vector3 } from 'three';
import { boxPlan } from '../../layout/__fixtures__/boxPlan';
import { LAMP_LOOP, LightVolume, decodeLightFile, interleave, sampleFaces, zoneTable, type LightFile } from './lightVolume';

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

describe('zoneTable', () => {
  // Sondes tous les 50 cm à partir de 0, sur 10 cases : centre de la case k en (k + 0,5) / 10.
  const grid = { size: [10, 10, 10] as [number, number, number], step: [0.5, 0.5, 0.5] as [number, number, number], origin: [0, 0, -4.5] as [number, number, number] };
  const room = { x0: 0.6, y0: 0.2, x1: 2.4, y1: 1.4, bottom: 0.4, top: 2.6, floor: 0.4, ceiling: 2.6, room: 3 };

  it('borne la lecture aux sondes qui sont dans la pièce (z = -y du plan)', () => {
    const t = zoneTable([room], grid);
    // x : sondes 1,0 à 2,0 ; z de -1,4 à -0,2 : sondes -1,0 et -0,5 (cases 7 et 8) ; hauteur : 0,5 à 2,5.
    expect([...t.slice(0, 4)].map((v) => +v.toFixed(2))).toEqual([0.25, 0.75, 0.45, 0.85]);
    expect([...t.slice(4, 8)].map((v) => +v.toFixed(2))).toEqual([0.4, 2.6, 0.15, 0.55]);
  });

  it('note la pièce de chaque zone', () => {
    expect(zoneTable([room], grid)[10]).toBe(3);
  });

  it('laisse la hauteur libre dans une cage d’escalier', () => {
    const t = zoneTable([{ ...room, ceiling: null }], grid);
    expect(t[7]).toBe(1);
    expect(t[9]).toBeGreaterThan(100);
  });

  it('une pièce plus étroite que le pas lit en son milieu', () => {
    const t = zoneTable([{ ...room, x0: 0.6, x1: 0.9 }], grid);
    expect(t[0]).toBeCloseTo(t[2], 6);
    expect(t[0]).toBeCloseTo((0.75 / 0.5 + 0.5) / 10, 6);
  });
});

describe('lampes et murs', () => {
  it('dit si deux points sont dans la même pièce, jamais dehors ni sur un seuil', () => {
    const volume = new LightVolume(decodeLightFile(makeFile([2, 2, 2], ['jour'], () => 10)), boxPlan());
    const at = (x: number, y: number) => new Vector3(x, 1.6, -y);
    expect(volume.sameRoom(at(1, 1), at(3.5, 2.8))).toBe(true);
    expect(volume.sameRoom(at(3.5, 2), at(5, 2))).toBe(false);
    expect(volume.sameRoom(at(3, 8), at(4, 9))).toBe(false);
    expect(volume.sameRoom(at(4.05, 1.5), at(4.05, 1.5))).toBe(false);
  });

  it('dit si un point est hors de la maison, dans les axes de la scène', () => {
    const volume = new LightVolume(decodeLightFile(makeFile([2, 2, 2], ['jour'], () => 10)), boxPlan());
    expect(volume.isOutside(new Vector3(2, 1.6, -1.5))).toBe(false);
    expect(volume.isOutside(new Vector3(2, 1.6, 1.5))).toBe(true);
  });

  it('trouve dans le nuanceur de Three.js les endroits où se greffer', () => {
    // Si une mise à jour de Three.js change ce morceau, les lampes éclaireraient de nouveau à travers les murs.
    expect(LAMP_LOOP).not.toBe(ShaderChunk.lights_fragment_begin);
    expect(LAMP_LOOP).toContain('int lvZone =');
    expect(LAMP_LOOP).toContain('lvSeen( lvLamps[ i ]');
    expect(LAMP_LOOP.match(/if \( directLight\.visible \) RE_Direct\(/g)).toHaveLength(1);
  });
});
