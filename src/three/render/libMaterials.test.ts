import { afterEach, describe, expect, it, vi } from 'vitest';
import { DoubleSide, Texture, type MeshStandardMaterial } from 'three';
import { LibMaterials, parseLibName, type LibMaterialFile } from './libMaterials';

const FILE: LibMaterialFile = {
  textures: 'textures/lib/',
  materials: {
    oak: { color: '#c8a06f', roughness: 0.58, map: 'wood_color.webp', tileM: [1.1, 0.5] },
    glass: { color: '#dce9ea', roughness: 0.04, opacity: 0.2 },
    leaf: { color: '#4c7440', roughness: 0.62, doubleSide: true },
    bulb: { color: '#fff4e0', roughness: 0.4, emissive: '#ffd9a6', lamp: 3 },
    blown: { color: '#c5842f', roughness: 0.05, opacity: 0.4, emissive: '#ffb066', lamp: 0.16 },
    poster: { color: '#ffffff', roughness: 0.9, map: 'poster.webp', unit: true },
  },
};

const setup = () => {
  const patch = vi.fn();
  const loadTexture = vi.fn(async (_url: string) => new Texture());
  return { patch, loadTexture, lib: new LibMaterials(FILE, { base: '/site/', patch, loadTexture }) };
};

afterEach(() => { vi.restoreAllMocks(); });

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

  it('règle la répétition des textures en mètres, sauf pour une image entière', async () => {
    const { lib, loadTexture } = setup();
    const [oak, poster] = [lib.get('oak')!, lib.get('poster')!];
    await lib.ready();
    expect([oak.map!.repeat.x, oak.map!.repeat.y]).toEqual([1 / 1.1, 2]);
    expect(poster.map!.repeat.x).toBe(1);
    expect(loadTexture).toHaveBeenCalledWith('/site/textures/lib/wood_color.webp');
  });

  it('ne charge une image qu’une fois pour toutes les couleurs d’une matière', () => {
    const { lib, loadTexture } = setup();
    lib.get('oak');
    lib.get('oak', { color: '#000000' });
    expect(loadTexture).toHaveBeenCalledTimes(1);
  });

  it('garde sa couleur unie tant que l’image n’est pas là : une image vide serait noire', async () => {
    const { lib } = setup();
    const oak = lib.get('oak')!, before = oak.version;
    expect(oak.map).toBeNull();
    await lib.ready();
    expect(oak.map).toBeInstanceOf(Texture);
    expect(oak.version).toBeGreaterThan(before);   // three.js doit refaire son programme
    // L'image est là : une autre couleur de la même matière la porte tout de suite.
    expect(lib.get('oak', { color: '#000000' })!.map).toBe(oak.map);
  });

  it('une image introuvable laisse la couleur, sans rien bloquer', async () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    const loadTexture = async (url: string) => {
      if (url.includes('wood')) throw new Error('404');
      return new Texture();
    };
    const lib = new LibMaterials(FILE, { base: '/', loadTexture });
    const [oak, poster] = [lib.get('oak')!, lib.get('poster')!];
    await lib.ready();
    expect([oak.map, poster.map]).toEqual([null, expect.any(Texture)]);
    expect(warn).toHaveBeenCalledTimes(1);
  });

  it('prépare les images d’un meuble avant qu’il ne se montre, sans créer de matériau', async () => {
    const { lib, loadTexture, patch } = setup();
    await lib.ready(['oak', 'glass', 'unobtainium']);
    expect(loadTexture.mock.calls).toEqual([['/site/textures/lib/wood_color.webp']]);
    expect(patch).not.toHaveBeenCalled();
    expect(lib.get('oak')!.map).toBeInstanceOf(Texture);
  });

  it('libère aussi une image qui arrive après la fermeture', async () => {
    let arrive!: (t: Texture) => void;
    const late = new Texture(), freed = vi.fn();
    late.addEventListener('dispose', freed);
    const lib = new LibMaterials(FILE, { base: '/', loadTexture: () => new Promise((done) => { arrive = done; }) });
    const oak = lib.get('oak')!;
    lib.dispose();
    arrive(late);
    await new Promise((r) => setTimeout(r));
    expect(freed).toHaveBeenCalledTimes(1);
    expect(oak.map).toBeNull();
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

  it('allumé, un verre teinté luit de sa couleur au lieu de blanchir sous son ampoule', () => {
    const { lib } = setup();
    const green = lib.get('blown', { color: '#2f7a4a' })!;
    const day = green.color.clone();
    lib.setLamps(1);
    expect(green.color.g).toBeLessThan(day.g * 0.05);
    expect(green.emissive.getHexString()).toBe('2f7a4a');
    expect(green.emissiveIntensity).toBeGreaterThan(0.5);
    expect(lib.get('blown', { color: '#a03030' })!.color.r).toBeLessThan(0.02);
    lib.setLamps(0);
    expect(green.color.getHexString()).toBe('2f7a4a');
    expect(green.emissiveIntensity).toBe(0);
  });

  it('renvoie null pour une matière inconnue', () => {
    expect(setup().lib.get('unobtainium')).toBeNull();
  });
});
