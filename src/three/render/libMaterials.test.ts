import { describe, expect, it, vi } from 'vitest';
import { DoubleSide, Texture, type MeshStandardMaterial } from 'three';
import { LibMaterials, parseLibName, type LibMaterialFile } from './libMaterials';

const FILE: LibMaterialFile = {
  textures: 'textures/lib/',
  materials: {
    oak: { color: '#c8a06f', roughness: 0.58, map: 'wood_color.webp', tileM: [1.1, 0.5] },
    glass: { color: '#dce9ea', roughness: 0.04, opacity: 0.2 },
    leaf: { color: '#4c7440', roughness: 0.62, doubleSide: true },
    bulb: { color: '#fff4e0', roughness: 0.4, emissive: '#ffd9a6', lamp: 3 },
    poster: { color: '#ffffff', roughness: 0.9, map: 'poster.webp', unit: true },
  },
};

const setup = () => {
  const patch = vi.fn();
  const loadTexture = vi.fn((_url: string) => new Texture());
  return { patch, loadTexture, lib: new LibMaterials(FILE, { base: '/site/', patch, loadTexture }) };
};

describe('parseLibName', () => {
  it('reconnaît les matières fixes et teintables', () => {
    expect(parseLibName('lib_oak')).toEqual({ name: 'oak', tint: false });
    expect(parseLibName('tint_linen')).toEqual({ name: 'linen', tint: true });
    expect(parseLibName('wall_default')).toBeNull();
  });
});

describe('LibMaterials', () => {
  it('partage le même matériau pour la même matière et la même couleur', () => {
    const { lib, patch } = setup();
    expect(lib.get('oak')).toBe(lib.get('oak'));
    expect(lib.get('oak', { color: '#112233' })).not.toBe(lib.get('oak'));
    expect(patch).toHaveBeenCalledTimes(2);
  });

  it('distingue les maillages avec et sans ombres de coin (couleur de sommet)', () => {
    const { lib } = setup();
    expect(lib.get('oak')!.vertexColors).toBe(true);
    expect(lib.get('oak', { vertexColors: false })!.vertexColors).toBe(false);
  });

  it('règle la répétition des textures en mètres, sauf pour une image entière', () => {
    const { lib, loadTexture } = setup();
    const oak = lib.get('oak')!.map!;
    expect([oak.repeat.x, oak.repeat.y]).toEqual([1 / 1.1, 2]);
    expect(lib.get('poster')!.map!.repeat.x).toBe(1);
    expect(loadTexture).toHaveBeenCalledWith('/site/textures/lib/wood_color.webp');
  });

  it('ne charge une image qu’une fois pour toutes les couleurs d’une matière', () => {
    const { lib, loadTexture } = setup();
    lib.get('oak');
    lib.get('oak', { color: '#000000' });
    expect(loadTexture).toHaveBeenCalledTimes(1);
  });

  it('rend le verre transparent et les feuilles visibles des deux côtés', () => {
    const { lib } = setup();
    expect(lib.get('glass')).toMatchObject({ transparent: true, opacity: 0.2, depthWrite: false });
    expect(lib.get('leaf')!.side).toBe(DoubleSide);
  });

  it('allume et éteint les ampoules', () => {
    const { lib } = setup();
    const bulb = lib.get('bulb') as MeshStandardMaterial;
    expect(bulb.emissiveIntensity).toBe(0);
    lib.setLamps(1);
    expect(bulb.emissiveIntensity).toBe(3);
    expect(lib.get('bulb', { color: '#ffffff' })!.emissiveIntensity).toBe(3);
  });

  it('renvoie null pour une matière inconnue', () => {
    expect(setup().lib.get('unobtainium')).toBeNull();
  });
});
