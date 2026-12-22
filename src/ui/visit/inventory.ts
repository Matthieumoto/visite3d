/** Ce qu'il y a déjà dans chaque pièce : de quoi retrouver et choisir un objet sans le viser dans la maison. */
import { nearestRoom } from '../../layout/rooms';
import type { LayoutItem, PlanData, PlanRoom } from '../../types';

export type Listed = Pick<LayoutItem, 'uid' | 'label' | 'level' | 'at'>;

export interface RoomInventory {
  name: string;
  items: { uid: string; label: string }[];
}

/** Un cadre touche son mur, parfois d'un cheveu hors du contour de la pièce (m). */
const WALL = 0.2;
const OUTSIDE = 'Dehors';
/** « Chaise 2 » avant « Chaise 10 », « Écran » à E. */
const alphabetical = new Intl.Collator('fr', { numeric: true, sensitivity: 'base' });

/** Pièce où se trouve un objet ; null dehors. */
export function roomOf({ level, at }: Pick<Listed, 'level' | 'at'>, plan: PlanData | null): PlanRoom | null {
  return nearestRoom(plan, level, at, WALL);
}

/** Les objets de la pièce `room` ; sans pièce, ceux de toute la maison, dans l'ordre du plan, le jardin à la fin. */
export function inventoryOf(items: readonly Listed[], plan: PlanData | null, room: string | null): RoomInventory[] {
  const rooms = plan?.levels.flatMap((l) => l.rooms) ?? [];
  const byRoom = new Map<string | null, RoomInventory['items']>([...rooms.map((r) => r.id), null].map((id) => [id, []]));
  for (const item of items) byRoom.get(roomOf(item, plan)?.id ?? null)!.push({ uid: item.uid, label: item.label });
  return [...byRoom]
    .filter(([id, found]) => found.length > 0 && (room === null || id === room))
    .map(([id, found]) => ({ name: rooms.find((r) => r.id === id)?.name ?? OUTSIDE, items: found.sort((a, b) => alphabetical.compare(a.label, b.label)) }));
}
