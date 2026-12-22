/** Ce que l'on peut peindre : une pièce, toutes les pièces, ou une partie de la maison (façade, portes, volets…). */
import { roomKindOf } from '../../layout/rooms';
import type { Touched } from '../../three/HouseViewer';
import type { HouseTarget, MaterialDef, Property } from '../../types';

export type Side = 'wall' | 'floor';

export type Place =
  | { kind: 'all' }
  | { kind: 'room'; id: string; level: number }
  | { kind: 'house'; target: HouseTarget };

export interface PlaceGroup {
  name: string;
  places: readonly { id: string; name: string }[];
}

export interface RoomRef {
  id: string;
  level: number;
}

/** Identifiants des endroits dans la liste : `pieces`, `piece:<id>`, `maison:<partie>`. */
export const ALL_ROOMS = 'pieces';
const ROOM = 'piece:';
const HOUSE = 'maison:';

type Part = readonly [HouseTarget, string];
const INDOOR: readonly Part[] = [['door', 'Portes et plinthes'], ['stairs', 'Escalier']];
const OUTDOOR: readonly Part[] = [
  ['facade', 'Façade'], ['roof', 'Toit'], ['shutter', 'Volets'], ['front_door', 'Porte d’entrée'], ['garage_door', 'Porte de garage'], ['frame', 'Fenêtres'],
];
const PARTS = new Set<string>([...INDOOR, ...OUTDOOR].map(([target]) => target));
const part = ([target, name]: Part) => ({ id: HOUSE + target, name });

export function placeGroups({ levels }: Pick<Property, 'levels'>): PlaceGroup[] {
  return [
    { name: 'Toute la maison', places: [{ id: ALL_ROOMS, name: 'Toutes les pièces' }, ...INDOOR.map(part)] },
    ...levels.map((l) => ({ name: l.name, places: l.rooms.map((r) => ({ id: ROOM + r.id, name: r.name })) })),
    { name: 'Dehors', places: OUTDOOR.map(part) },
  ];
}

export function parsePlace(id: string, { levels }: Pick<Property, 'levels'>): Place | null {
  if (id === ALL_ROOMS) return { kind: 'all' };
  if (id.startsWith(HOUSE)) {
    const target = id.slice(HOUSE.length);
    return PARTS.has(target) ? { kind: 'house', target: target as HouseTarget } : null;
  }
  if (!id.startsWith(ROOM)) return null;
  const room = id.slice(ROOM.length);
  const level = levels.find((l) => l.rooms.some((r) => r.id === room));
  return level ? { kind: 'room', id: room, level: level.index } : null;
}

/** Endroit de la liste qui correspond à une surface touchée. `side` null : l'endroit n'a qu'une surface. */
export function placeOf({ target, room }: Touched): { place: string; side: Side | null } {
  if (target !== 'wall' && target !== 'floor') return { place: HOUSE + target, side: null };
  return { place: room ? ROOM + room : ALL_ROOMS, side: target };
}

export const roomPlace = (room: string): string => ROOM + room;

/** Pièces concernées. « Toutes les pièces » laisse le garage tel quel : on n'y met ni parquet ni peinture de salon. */
export function roomsIn(place: Place, { levels }: Pick<Property, 'levels'>): RoomRef[] {
  if (place.kind === 'room') return [{ id: place.id, level: place.level }];
  if (place.kind === 'house') return [];
  return levels.flatMap((l) => l.rooms.filter((r) => roomKindOf(r) !== 'garage').map((r) => ({ id: r.id, level: l.index })));
}

export function materialsFor(place: Place, side: Side, bank: readonly MaterialDef[]): MaterialDef[] {
  const target = place.kind !== 'house' ? side : place.target === 'facade' || place.target === 'roof' ? place.target : 'woodwork';
  return bank.filter((m) => m.target === target);
}
