/** Lecture d'une ambiance : ce qu'elle donne à chaque pièce et à chaque meuble. */
import type { Ambiance, Cycle, FurnitureDef, FurnitureSlot, RoomDecor, RoomKind } from '../types';

export interface DecorRoom {
  readonly id: string;
  readonly kind: RoomKind | null;
}

/** Matières qui prennent la teinte de bois de l'ambiance. */
const WOODS: ReadonlySet<string> = new Set(['oak', 'walnut', 'pine']);
/** Dehors et au garage, le bois garde sa teinte : une ambiance ne décore que l'intérieur. */
const RAW_WOOD: ReadonlySet<FurnitureSlot> = new Set<FurnitureSlot>(['outdoor_table', 'outdoor_seat', 'outdoor_decor', 'tree', 'hedge', 'utility']);

const pick = <T>(value: Cycle<T>, rank: number): T | undefined => (Array.isArray(value) ? value[rank % value.length] : value);

/**
 * Décor de chaque pièce. Cinq chambres et trois décors : la quatrième chambre reprend le premier.
 * Ce qu'une pièce ne précise pas vient du fond commun (`autre`) ; le garage n'y a droit que si l'ambiance le nomme.
 */
export function decorOf(ambiance: Ambiance, rooms: readonly DecorRoom[]): Record<string, RoomDecor> {
  const { autre = {}, ...kinds } = ambiance.rooms;
  const common = pick(autre, 0) ?? {};
  const seen = new Map<string, number>();
  const decor: Record<string, RoomDecor> = {};
  for (const { id, kind } of rooms) {
    const own = kind ? kinds[kind] : undefined;
    if (kind === 'garage' && !own) continue;
    const rank = seen.get(kind ?? '') ?? 0;
    seen.set(kind ?? '', rank + 1);
    decor[id] = { ...common, ...(own && pick(own, rank)) };
  }
  return decor;
}

/** Teinte du meuble numéro `rank` de sa sorte dans sa pièce ; null si l'ambiance n'en dit rien. */
export function ambianceColor(ambiance: Ambiance, room: RoomDecor | undefined, def: Pick<FurnitureDef, 'slot' | 'tint'>, rank: number): string | null {
  const { slot, tint } = def;
  if (!tint) return null;
  if (WOODS.has(tint)) return slot && RAW_WOOD.has(slot) ? null : ambiance.wood;
  const colors = slot && (room?.colors?.[slot] ?? ambiance.colors[slot]);
  return (colors && pick(colors, rank)) || null;
}
