import { describe, expect, it } from 'vitest';
import { BoxGeometry, Group, Mesh, MeshStandardMaterial, type Object3D } from 'three';
import { HouseModel, type HouseView } from './HouseModel';

const VIEW: HouseView = { walking: false, exploded: false, plan: false, focus: null, roof: true, hidden: new Set() };

const box = (name: string, y: number, size: [number, number, number] = [4, 0.2, 4]) => {
  const m = new Mesh(new BoxGeometry(...size), new MeshStandardMaterial());
  m.name = name;
  m.position.y = y;
  return m;
};

/** Deux étages de 2,7 m, un toit, des plafonds, une pelouse trois fois plus large. */
function house(): Group {
  const root = new Group();
  const levels = [0, 1].map((i) => {
    const g = new Group();
    g.name = `level_${i}`;
    g.position.y = i * 2.7;
    g.add(box('floor_dalle', -0.1), box('ceiling_plafond', 2.5), box('wall_nord', 1.25, [4, 2.5, 0.2]));
    root.add(g);
    return g;
  });
  const roof = new Group();
  roof.name = 'roof_pans';
  roof.position.y = 2.6;
  roof.add(box('roof_tuiles', 0));
  levels[1].add(roof);
  const spawn = new Group();
  spawn.name = 'spawn_start';
  spawn.position.set(1, 0, 1);
  spawn.rotation.y = Math.PI / 2;
  levels[0].add(spawn);
  root.add(box('terrain_pelouse', -0.25, [12, 0.2, 12]));
  return root;
}

const shown = (root: Object3D, name: string) => {
  let all = true;
  root.getObjectsByProperty('name', name).forEach((o) => { for (let p: Object3D | null = o; p; p = p.parent) all &&= p.visible; });
  return all;
};

describe('HouseModel', () => {
  it('distingue la maison de son terrain, qui reçoit aussi des ombres', () => {
    const { bounds, site } = new HouseModel(house());
    expect(bounds.max.x).toBeCloseTo(2);
    expect(site.max.x).toBeCloseTo(6);
    expect(site.max.y).toBeCloseTo(bounds.max.y);
  });

  it('lit les étages, la hauteur des sols et le point de départ', () => {
    const h = new HouseModel(house());
    expect(h.levels.map((l) => l.index)).toEqual([0, 1]);
    expect(h.floorY(0)).toBeCloseTo(0);
    expect(h.floorY(1)).toBeCloseTo(2.7);
    expect(h.spawn.toArray().map((v) => +v.toFixed(3))).toEqual([1, 0, 1]);
    expect(h.spawnYaw).toBeCloseTo(Math.PI / 2);
  });

  it('cadre la maison sans le terrain', () => {
    const h = new HouseModel(house());
    expect(h.bounds.max.x).toBeCloseTo(2);
    expect(h.bounds.min.y).toBeCloseTo(-0.2);
  });

  it('cache les plafonds vus d’en haut et les montre pendant la visite', () => {
    const root = house();
    const h = new HouseModel(root);
    h.show(VIEW);
    expect(shown(root, 'ceiling_plafond')).toBe(false);
    h.show({ ...VIEW, walking: true });
    expect(shown(root, 'ceiling_plafond')).toBe(true);
  });

  it('coupe au-dessus de l’étage choisi, toit compris', () => {
    const root = house();
    const h = new HouseModel(root);
    h.show({ ...VIEW, focus: 0 });
    expect(h.levels.map((l) => l.group.visible)).toEqual([true, false]);
    expect(shown(root, 'roof_pans')).toBe(false);
    h.show(VIEW);
    expect(shown(root, 'roof_pans')).toBe(true);
  });

  it('montre toute la maison pendant la visite, même après une coupe ou un étage masqué', () => {
    const h = new HouseModel(house());
    h.show({ ...VIEW, walking: true, focus: 0, roof: false, hidden: new Set([0]) });
    expect(h.levels.every((l) => l.group.visible)).toBe(true);
  });

  it('écarte les étages en vue éclatée, puis les remet exactement en place', () => {
    const h = new HouseModel(house());
    let moving = true;
    for (let i = 0; i < 600 && moving; i++) moving = h.animate(1 / 60, true, false);
    expect(moving).toBe(false);
    expect(h.levels[1].group.position.y).toBeGreaterThan(2.7 + 3);
    h.snap();
    expect(h.levels[1].group.position.y).toBe(2.7);
    expect(h.animate(1 / 60, false, false)).toBe(false);
  });

  it('soulève le toit comme un couvercle, puis le repose exactement à sa place', () => {
    const root = house();
    const h = new HouseModel(root);
    const roof = root.getObjectByName('roof_pans')!;
    h.show({ ...VIEW, roof: false }, true);
    expect(roof.visible).toBe(true);
    h.animate(0.3, false, false);
    expect(roof.position.y).toBeGreaterThan(2.6);
    let last = roof.position.y;
    for (let i = 0; i < 90; i++) {
      h.animate(1 / 60, false, false);
      expect(roof.position.y).toBeGreaterThanOrEqual(last - 1e-9);
      last = roof.position.y;
    }
    expect(roof.visible).toBe(false);
    h.show(VIEW, true);
    expect(roof.visible).toBe(true);
    for (let i = 0; i < 90; i++) h.animate(1 / 60, false, false);
    expect(roof.position.y).toBe(2.6);
    expect(h.animate(1 / 60, false, false)).toBe(false);
  });

  it('change d’avis en plein vol, et la visite à pied remet tout en place d’un coup', () => {
    const h = new HouseModel(house());
    h.show({ ...VIEW, focus: 0 }, true);
    h.animate(0.4, false, false);
    const flying = h.levels[1].group.position.y;
    expect(flying).toBeGreaterThan(2.7);
    h.show(VIEW, true);
    h.animate(0.1, false, false);
    expect(h.levels[1].group.position.y).toBeLessThan(flying);
    h.show({ ...VIEW, focus: 0 }, true);
    h.animate(0.4, false, false);
    h.show({ ...VIEW, walking: true });
    h.snap();
    expect([h.levels[1].group.position.y, h.levels[1].group.visible]).toEqual([2.7, true]);
  });

  it('dit à quel étage se trouve une hauteur', () => {
    const h = new HouseModel(house());
    expect(h.levelAt(0.1)).toBe(0);
    expect(h.levelAt(1.6)).toBe(0);
    expect(h.levelAt(2.6)).toBe(1);
  });
});
