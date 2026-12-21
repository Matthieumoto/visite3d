/** Lecture d'une ambiance : ce qu'elle donne à chaque pièce et à chaque meuble. */
import type { Ambiance, Cycle, FurnitureSlot, RoomFinish, RoomKind } from '../types';

export interface DecorRoom {
  readonly id: string;
  readonly kind: RoomKind | null;
}

const pick = <T>(value: Cycle<T>, rank: number): T | undefined => (Array.isArray(value) ? value[rank % value.length] : value);

/** Murs et sol de chaque pièce. Cinq chambres et trois teintes : la quatrième chambre reprend la première. */
export function ambianceFinishes(ambiance: Ambiance, rooms: readonly DecorRoom[]): Record<string, RoomFinish> {
  const seen = new Map<string, number>();
  const finishes: Record<string, RoomFinish> = {};
  for (const { id, kind } of rooms) {
    const key = kind && ambiance.rooms[kind] ? kind : 'autre';
    const rank = seen.get(key) ?? 0;
    seen.set(key, rank + 1);
    // Le réglage commun complète celui du genre de pièce (un mur sans sol, par exemple).
    const finish = { ...pick(ambiance.rooms.autre ?? {}, 0), ...pick(ambiance.rooms[key] ?? {}, rank) };
    if (finish.wall || finish.floor) finishes[id] = finish;
  }
  return finishes;
}

/** Teinte du meuble numéro `rank` de cet emplacement ; null si l'ambiance n'en dit rien. */
export function ambianceColor(ambiance: Ambiance, slot: FurnitureSlot | undefined, rank: number): string | null {
  const colors = slot && ambiance.colors[slot];
  return (colors && pick(colors, rank)) || null;
}
