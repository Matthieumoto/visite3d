import { describe, expect, test } from 'vitest';
import type { Ambiance } from '../types';
import { ambianceColor, ambianceFinishes } from './ambiance';

const ambiance: Ambiance = {
  id: 'test', name: 'Test', tagline: '', swatch: [], style: 's', light: { sun: 1, sunColor: '#ffffff', ambient: 1 },
  rooms: {
    chambre: [{ wall: { color: '#111111' } }, { wall: { color: '#222222' } }],
    cuisine: { wall: { color: '#333333' }, floor: { materialId: 'damier' } },
    autre: { wall: { color: '#eeeeee' }, floor: { materialId: 'chene' } },
  },
  colors: { sofa: '#abcdef', rug: ['#010101', '#020202'], bed: [] },
};
const rooms = [
  { id: 'ch1', kind: 'chambre' }, { id: 'cuisine', kind: 'cuisine' }, { id: 'ch2', kind: 'chambre' }, { id: 'ch3', kind: 'chambre' }, { id: 'x', kind: null },
] as const;

describe('ambianceFinishes', () => {
  test('les chambres prennent les teintes l’une après l’autre, en boucle', () => {
    const f = ambianceFinishes(ambiance, rooms);
    expect([f.ch1?.wall?.color, f.ch2?.wall?.color, f.ch3?.wall?.color]).toEqual(['#111111', '#222222', '#111111']);
  });

  test('ce qu’une pièce ne précise pas vient du réglage commun', () => {
    const f = ambianceFinishes(ambiance, rooms);
    expect(f.ch1?.floor?.materialId).toBe('chene');
    expect(f.cuisine).toEqual({ wall: { color: '#333333' }, floor: { materialId: 'damier' } });
    expect(f.x).toEqual(ambiance.rooms.autre);
  });

  test('une ambiance sans réglage commun laisse les autres pièces tranquilles', () => {
    const f = ambianceFinishes({ ...ambiance, rooms: { chambre: ambiance.rooms.chambre! } }, rooms);
    expect(Object.keys(f)).toEqual(['ch1', 'ch2', 'ch3']);
  });
});

describe('ambianceColor', () => {
  test('une teinte pour tous, ou chacun la sienne', () => {
    expect([0, 1, 2].map((i) => ambianceColor(ambiance, 'sofa', i))).toEqual(['#abcdef', '#abcdef', '#abcdef']);
    expect([0, 1, 2].map((i) => ambianceColor(ambiance, 'rug', i))).toEqual(['#010101', '#020202', '#010101']);
  });

  test('rien à dire : null', () => {
    expect(ambianceColor(ambiance, 'chair', 0)).toBeNull();
    expect(ambianceColor(ambiance, undefined, 0)).toBeNull();
    expect(ambianceColor(ambiance, 'bed', 0)).toBeNull();
  });
});
