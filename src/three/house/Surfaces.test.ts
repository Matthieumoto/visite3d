import { describe, expect, it, vi } from 'vitest';
import { BoxGeometry, Group, Mesh, MeshStandardMaterial, Texture } from 'three';
import type { MaterialDef } from '../../types';
import { Surfaces, parseSurface } from './Surfaces';

const def = (id: string, target: MaterialDef['target'], extra: Partial<MaterialDef> = {}): MaterialDef =>
  ({ id, name: id, target, family: '', color: '#808080', roughness: 0.5, metalness: 0, ...extra });

const BANK = [
  def('wall-plain-white', 'wall'),
  def('wall-plaster', 'wall', { maps: { normalMap: 'w/n.webp' } }),
  def('floor-oak', 'floor', { color: '#cfae82', maps: { map: 'f/c.webp', normalMap: 'f/n.webp' }, tileSizeM: [2, 4] }),
  def('floor-tiles', 'floor'),
  def('facade-beige', 'facade'),
  def('wood-painted', 'woodwork'),
  def('wood-oak-honey', 'woodwork'),
];

function setup() {
  const root = new Group();
  const meshes: Record<string, Mesh> = {};
  for (const level of [0, 1]) {
    const g = new Group();
    g.name = `level_${level}`;
    root.add(g);
    for (const [kind, material] of [['wall', `wall_default@r${level}`], ['wall', 'wall_default'], ['wall', 'facade_default'], ['floor', `floor_default@r${level}`], ['wall', 'lib_steel'], ['wall', 'plinth_wood'], ['ceiling', 'ceiling_default']]) {
      const m = new Mesh(new BoxGeometry(), new MeshStandardMaterial({ name: material }));
      m.name = `${kind}_x`;
      g.add(m);
      meshes[`${level}:${material}`] = m;
    }
  }
  const steel = new MeshStandardMaterial({ name: 'lib_steel' });
  const patch = vi.fn();
  const loadTexture = vi.fn(async (_path: string) => new Texture());
  const surfaces = new Surfaces(BANK, { lib: { get: (name: string) => (name === 'steel' ? steel : null) }, patch, loadTexture });
  surfaces.attach(root);
  const of = (key: string) => meshes[key].material as MeshStandardMaterial;
  return { surfaces, of, mesh: (key: string) => meshes[key], steel, patch, loadTexture, flush: () => new Promise((r) => setTimeout(r)) };
}

describe('parseSurface', () => {
  it('lit la surface et la pièce dans le nom de la matière', () => {
    expect(parseSurface('wall_default@sejour')).toEqual({ target: 'wall', room: 'sejour' });
    expect(parseSurface('facade_default')).toEqual({ target: 'facade', room: null });
    expect(parseSurface('plinth_wood')).toEqual({ target: 'door', room: null });
    expect(parseSurface('shutter_wood')).toEqual({ target: 'shutter', room: null });
    expect(parseSurface('lib_oak')).toBeNull();
  });
});

describe('Surfaces', () => {
  it('peint tous les murs, mais ni la façade ni les plinthes', () => {
    const { surfaces, of } = setup();
    surfaces.set('wall', { materialId: 'wall-plain-white', color: '#ff0000' });
    expect(of('0:wall_default@r0').color.getHexString()).toBe('ff0000');
    expect(of('1:wall_default')).toBe(of('0:wall_default@r0'));
    expect(of('0:facade_default').color.getHexString()).not.toBe('ff0000');
    expect(of('0:plinth_wood').name).toBe('door');
  });

  it('peint les boiseries sans toucher aux murs, et dit à quelle surface appartient un maillage', () => {
    const { surfaces, of, mesh } = setup();
    surfaces.set('door', { materialId: 'wood-painted', color: '#123456' });
    expect(of('1:plinth_wood').color.getHexString()).toBe('123456');
    expect(of('1:wall_default').color.getHexString()).not.toBe('123456');
    expect(surfaces.at(mesh('1:plinth_wood'))).toEqual({ target: 'door', room: null, level: 1 });
    expect(surfaces.at(mesh('0:wall_default@r0'))).toEqual({ target: 'wall', room: 'r0', level: 0 });
    expect(surfaces.at(mesh('0:lib_steel'))).toBeNull();
  });

  it('habille toute la maison, et rend son aspect de départ à ce qui n’est plus choisi', () => {
    const { surfaces, of } = setup();
    const before = of('0:plinth_wood').color.getHexString();
    surfaces.setHouse({ door: { materialId: 'wood-painted', color: '#123456' }, facade: { materialId: 'facade-beige', color: '#654321' } });
    expect([of('0:plinth_wood').color.getHexString(), of('0:facade_default').color.getHexString()]).toEqual(['123456', '654321']);
    surfaces.setHouse({ facade: { materialId: 'facade-beige', color: '#654321' } });
    expect([of('0:plinth_wood').color.getHexString(), of('0:facade_default').color.getHexString()]).toEqual([before, '654321']);
  });

  it('donne la priorité à la pièce, puis à l’étage, puis au choix général', () => {
    const { surfaces, of } = setup();
    surfaces.set('floor', { materialId: 'floor-tiles', color: '#111111' });
    surfaces.setLevelFloor(1, 'floor-oak');
    expect(of('0:floor_default@r0').name).toBe('floor');
    expect(of('1:floor_default@r1').name).toBe('floor#1');
    surfaces.setRooms({ r1: { floor: { materialId: 'floor-tiles', color: '#abcdef' } } });
    expect(of('1:floor_default@r1').color.getHexString()).toBe('abcdef');
    expect(of('1:floor_default@r1').name).toBe('floor@r1');
    surfaces.setRooms({});
    expect(of('1:floor_default@r1').name).toBe('floor#1');
    surfaces.setLevelFloor(1, null);
    expect(of('1:floor_default@r1')).toBe(of('0:floor_default@r0'));
  });

  it('peint une seule pièce avec une couleur libre, sans matière précisée', () => {
    const { surfaces, of } = setup();
    surfaces.set('wall', { materialId: 'wall-plain-white', color: '#ffffff' });
    surfaces.setRooms({ r0: { wall: { color: '#00ff00' } } });
    expect(of('0:wall_default@r0').color.getHexString()).toBe('00ff00');
    expect(of('1:wall_default@r1').color.getHexString()).toBe('ffffff');
    expect(surfaces.choiceFor('wall', 'r0', 0)).toEqual({ materialId: 'wall-plain-white', color: '#00ff00' });
  });

  it('pose la texture à l’échelle réelle, un carreau entier au ras du sol', async () => {
    const { surfaces, of, flush } = setup();
    surfaces.set('floor', { materialId: 'floor-oak' });
    await flush();
    const { map } = of('0:floor_default@r0');
    expect(map!.repeat.toArray()).toEqual([0.5, 0.25]);
    // glTF compte v vers le bas : v = 1 - z. Au ras du sol (z = 0) on lit le bas de l'image.
    const v = (z: number) => (((1 - z) * map!.repeat.y + map!.offset.y) % 1 + 1) % 1;
    expect(v(0.0001)).toBeCloseTo(1, 3);
    expect(v(1)).toBeCloseTo(0.75);
    expect(map!.flipY).toBe(false);
  });

  it('teinte une texture : même parquet, autre couleur, sans rien recharger', async () => {
    const { surfaces, of, flush, loadTexture } = setup();
    surfaces.set('floor', { materialId: 'floor-oak' });
    await flush();
    expect(of('0:floor_default@r0').color.getHexString()).toBe('cfae82');
    const loaded = loadTexture.mock.calls.length;
    surfaces.set('floor', { materialId: 'floor-oak', color: '#6b4a30' });
    expect(of('0:floor_default@r0').color.getHexString()).toBe('6b4a30');
    surfaces.set('floor', { materialId: 'floor-oak' });
    expect(of('0:floor_default@r0').color.getHexString()).toBe('cfae82');
    expect(loadTexture.mock.calls.length).toBe(loaded);
  });

  it('garde sa couleur à une matière dont les fichiers manquent', async () => {
    const { surfaces, of, flush, loadTexture } = setup();
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => undefined);
    loadTexture.mockRejectedValue(new Error('404'));
    surfaces.set('floor', { materialId: 'floor-oak' });
    await flush();
    expect(of('0:floor_default@r0').map).toBeNull();
    expect(of('0:floor_default@r0').color.getHexString()).toBe('cfae82');
    expect(warn).toHaveBeenCalledOnce();
    warn.mockRestore();
  });

  it('dit quand toutes les images demandées sont posées, même si l’une manque', async () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => undefined);
    const { surfaces, of, loadTexture } = setup();
    loadTexture.mockImplementation(async (path) => {
      await new Promise((r) => setTimeout(r, 5));
      if (path.startsWith('w/')) throw new Error('404');
      return new Texture();
    });
    surfaces.set('floor', { materialId: 'floor-oak' });
    surfaces.set('wall', { materialId: 'wall-plaster' });
    await surfaces.ready();
    expect([of('0:floor_default@r0').map, of('0:wall_default').normalMap]).toEqual([expect.any(Texture), null]);
    expect(warn).toHaveBeenCalledOnce();
    warn.mockRestore();
  });

  it('ignore une texture arrivée après un autre choix', async () => {
    const { surfaces, of, flush } = setup();
    surfaces.set('floor', { materialId: 'floor-oak' });
    surfaces.set('floor', { materialId: 'floor-tiles', color: '#123456' });
    await flush();
    const m = of('0:floor_default@r0');
    expect(m.map).toBeNull();
    expect(m.color.getHexString()).toBe('123456');
  });

  it('remplace les matières communes et passe tout par l’éclairage', () => {
    const { of, steel, patch } = setup();
    expect(of('0:lib_steel')).toBe(steel);
    const lit = patch.mock.calls.map(([m]) => (m as MeshStandardMaterial).name);
    expect(lit).toContain('ceiling_default');
    expect(lit).toContain('door');
    expect(lit).toContain('wall');
  });
});
