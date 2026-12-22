import { describe, expect, test } from 'vitest';
import type { MaterialDef, Property } from '../../types';
import { ALL_ROOMS, materialsFor, parsePlace, placeGroups, placeOf, roomsIn } from './places';

const room = (id: string, name: string) => ({ id, name, area: 10, volume: 25 });
const house = {
  levels: [
    { index: 0, name: 'Rez-de-chaussée', ceilingHeight: 2.5, area: 50, rooms: [room('sejour', 'Séjour'), room('garage', 'Garage')] },
    { index: 1, name: 'Étage', ceilingHeight: 2.4, area: 50, rooms: [room('ch1', 'Chambre 1')] },
  ],
} as Property;
const material = (id: string, target: MaterialDef['target']) => ({ id, name: id, target, family: 'x', color: '#ffffff', roughness: 1, metalness: 0 }) satisfies MaterialDef;
const bank = [material('w', 'wall'), material('f', 'floor'), material('fa', 'facade'), material('r', 'roof'), material('wo', 'woodwork')];

describe('placeGroups', () => {
  test('propose toutes les pièces, chaque étage, l’extérieur et les boiseries', () => {
    const groups = placeGroups(house);
    expect(groups.map((g) => g.name)).toEqual(['Toute la maison', 'Rez-de-chaussée', 'Étage', 'Dehors']);
    expect(groups[0]!.places.map((p) => p.name)).toEqual(['Toutes les pièces', 'Portes et plinthes', 'Escalier']);
    expect(groups[1]!.places.map((p) => p.id)).toEqual(['piece:sejour', 'piece:garage']);
    expect(groups[3]!.places.map((p) => p.id)).toContain('maison:facade');
  });

  test('chaque endroit proposé se relit', () => {
    for (const { places } of placeGroups(house)) for (const p of places) expect(parsePlace(p.id, house)).not.toBeNull();
  });
});

describe('parsePlace', () => {
  test('une pièce garde son étage', () => {
    expect(parsePlace('piece:ch1', house)).toEqual({ kind: 'room', id: 'ch1', level: 1 });
  });

  test('refuse une pièce ou une partie inconnue', () => {
    expect(parsePlace('piece:cave', house)).toBeNull();
    expect(parsePlace('maison:cheminee', house)).toBeNull();
    expect(parsePlace('', house)).toBeNull();
  });
});

describe('placeOf', () => {
  test('un mur ou un sol touché désigne sa pièce et sa face', () => {
    expect(placeOf({ target: 'wall', room: 'ch1', level: 1 })).toEqual({ place: 'piece:ch1', side: 'wall' });
    expect(placeOf({ target: 'floor', room: 'sejour', level: 0 })).toEqual({ place: 'piece:sejour', side: 'floor' });
  });

  test('sans pièce connue, c’est toutes les pièces', () => {
    expect(placeOf({ target: 'wall', room: null, level: 0 })).toEqual({ place: ALL_ROOMS, side: 'wall' });
  });

  test('la façade ou une porte désigne une partie de la maison', () => {
    expect(placeOf({ target: 'facade', room: null, level: 0 })).toEqual({ place: 'maison:facade', side: null });
    expect(placeOf({ target: 'door', room: null, level: 1 })).toEqual({ place: 'maison:door', side: null });
  });
});

describe('roomsIn', () => {
  test('« toutes les pièces » laisse le garage tranquille', () => {
    expect(roomsIn({ kind: 'all' }, house).map((r) => r.id)).toEqual(['sejour', 'ch1']);
    expect(roomsIn({ kind: 'room', id: 'garage', level: 0 }, house)).toEqual([{ id: 'garage', level: 0 }]);
  });
});

describe('materialsFor', () => {
  test('les boiseries partagent leurs matières, le reste a les siennes', () => {
    const ids = (place: string, side: 'wall' | 'floor') => materialsFor(parsePlace(place, house)!, side, bank).map((m) => m.id);
    expect(ids('piece:ch1', 'wall')).toEqual(['w']);
    expect(ids(ALL_ROOMS, 'floor')).toEqual(['f']);
    expect(ids('maison:facade', 'wall')).toEqual(['fa']);
    expect(ids('maison:shutter', 'wall')).toEqual(['wo']);
  });
});
