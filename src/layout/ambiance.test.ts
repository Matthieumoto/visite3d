import { describe, expect, test } from 'vitest';
import type { Ambiance } from '../types';
import { realMaterials, realPlan, realPresets } from './__fixtures__/realData';
import { ambianceColor, decorOf } from './ambiance';
import { roomKindOf } from './catalog';

const ambiance: Ambiance = {
  id: 'test', name: 'Test', tagline: '', swatch: [], style: 's', wood: '#885533', light: { sun: 1, sunColor: '#ffffff', ambient: 1 },
  rooms: {
    chambre: [{ wall: { color: '#111111' }, colors: { bed: '#b00001' } }, { wall: { color: '#222222' } }],
    cuisine: { wall: { color: '#333333' }, floor: { materialId: 'damier' } },
    autre: { wall: { color: '#eeeeee' }, floor: { materialId: 'chene' } },
  },
  colors: { sofa: '#abcdef', rug: ['#010101', '#020202'], bed: '#b00000', chair: [] },
};
const rooms = [
  { id: 'ch1', kind: 'chambre' }, { id: 'cuisine', kind: 'cuisine' }, { id: 'ch2', kind: 'chambre' }, { id: 'ch3', kind: 'chambre' },
  { id: 'garage', kind: 'garage' }, { id: 'x', kind: null },
] as const;
const cloth = (slot: 'sofa' | 'rug' | 'bed' | 'chair' | 'stool') => ({ slot, tint: 'linen' });

describe('décor des pièces', () => {
  test('les chambres prennent les décors l’un après l’autre, en boucle', () => {
    const d = decorOf(ambiance, rooms);
    expect([d.ch1?.wall?.color, d.ch2?.wall?.color, d.ch3?.wall?.color]).toEqual(['#111111', '#222222', '#111111']);
  });

  test('ce qu’une pièce ne précise pas vient du fond commun', () => {
    const d = decorOf(ambiance, rooms);
    expect(d.ch1?.floor?.materialId).toBe('chene');
    expect(d.cuisine).toEqual({ wall: { color: '#333333' }, floor: { materialId: 'damier' } });
    expect(d.x).toEqual(ambiance.rooms.autre);
  });

  test('le garage garde ses murs et son sol, sauf si l’ambiance le nomme', () => {
    expect(decorOf(ambiance, rooms).garage).toBeUndefined();
    const named = { ...ambiance, rooms: { ...ambiance.rooms, garage: { wall: { color: '#999999' } } } };
    expect(decorOf(named, rooms).garage?.wall?.color).toBe('#999999');
  });
});

describe('teinte des meubles', () => {
  test('une teinte pour tous, ou chacun la sienne', () => {
    expect([0, 1, 2].map((i) => ambianceColor(ambiance, undefined, cloth('sofa'), i))).toEqual(['#abcdef', '#abcdef', '#abcdef']);
    expect([0, 1, 2].map((i) => ambianceColor(ambiance, undefined, cloth('rug'), i))).toEqual(['#010101', '#020202', '#010101']);
  });

  test('le décor de la pièce passe avant la couleur générale', () => {
    const d = decorOf(ambiance, rooms);
    expect(ambianceColor(ambiance, d.ch1, cloth('bed'), 0)).toBe('#b00001');
    expect(ambianceColor(ambiance, d.ch2, cloth('bed'), 0)).toBe('#b00000');
  });

  test('tous les bois prennent la même teinte', () => {
    expect(ambianceColor(ambiance, undefined, { slot: 'bed', tint: 'oak' }, 0)).toBe('#885533');
  });

  test('rien à dire, ou rien à teindre : null', () => {
    expect(ambianceColor(ambiance, undefined, cloth('stool'), 0)).toBeNull();
    expect(ambianceColor(ambiance, undefined, cloth('chair'), 0)).toBeNull();
    expect(ambianceColor(ambiance, undefined, { slot: 'sofa' }, 0)).toBeNull();
    expect(ambianceColor(ambiance, undefined, { tint: 'linen' }, 0)).toBeNull();
  });
});

describe('ambiances livrées', () => {
  const { ambiances, furnitureStyles = [] } = realPresets();
  const bank = new Map(realMaterials().materials.map((m) => [m.id, m]));
  const plan = realPlan();
  const planRooms = plan.levels.flatMap((l) => l.rooms).map((r) => ({ id: r.id, kind: roomKindOf(r) }));

  test('identifiants uniques et style de meubles connu', () => {
    expect(new Set(ambiances.map((a) => a.id)).size).toBe(ambiances.length);
    for (const a of ambiances) expect(furnitureStyles.map((s) => s.id), a.id).toContain(a.style);
  });

  test.each(ambiances.map((a) => [a.id, a] as const))('%s : chaque matière existe, va au bon endroit et prend sa couleur', (_, a) => {
    const surfaces = Object.values(a.rooms).flat().flatMap((r) => [r.wall && { ...r.wall, target: 'wall' }, r.floor && { ...r.floor, target: 'floor' }]);
    const woodwork = Object.values(a.woodwork ?? {}).map((w) => ({ ...w, target: 'woodwork' }));
    for (const s of [...surfaces, ...woodwork]) {
      if (!s?.materialId) continue;
      const def = bank.get(s.materialId);
      expect(def?.target, s.materialId).toBe(s.target);
      if (s.color) expect(def?.fixedColor, `${s.materialId} ne se teinte pas`).toBeFalsy();
    }
  });

  test.each(ambiances.map((a) => [a.id, a] as const))('%s : les cinq chambres ont chacune leur couleur', (_, a) => {
    const decor = decorOf(a, planRooms);
    const walls = planRooms.filter((r) => r.kind === 'chambre').map((r) => decor[r.id]?.wall?.color);
    expect(new Set(walls).size).toBe(5);
  });
});
