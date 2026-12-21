/** Où proposer un nouveau meuble : devant le visiteur s'il se promène, sinon dans la pièce ou à l'étage qu'il regarde. */
import { MathUtils } from 'three';
import { recommendedRooms, roomKindOf } from '../../layout/catalog';
import { roomAt, roomCenter } from '../../layout/rooms';
import type { Wish } from '../../layout/spot';
import type { Place } from '../../three/HouseViewer';
import type { FurnitureDef, PlanData, Point2 } from '../../types';

/** Distance devant soi, puis de plus en plus près si un mur est entre les deux (m). */
const REACH = [1.6, 1.1, 0.7, 0.4];

export interface Outlook {
  /** Où se tient le visiteur, pendant la visite à pied. */
  walker: Place | null;
  /** Pièce que l'on regarde d'en haut. */
  room: string | null;
  /** Étage ouvert ; null si la maison est fermée. */
  level: number | null;
}

function ahead({ level, at, yaw }: Place, plan: PlanData | null): Point2 {
  const here = roomAt(plan, level, at);
  const points = REACH.map((d): Point2 => [at[0] - Math.sin(yaw) * d, at[1] + Math.cos(yaw) * d]);
  return points.find((p) => !here || roomAt(plan, level, p) === here) ?? at;
}

export function wishFor(def: FurnitureDef, plan: PlanData | null, { walker, room, level }: Outlook): Wish {
  if (walker) return { level: walker.level, at: ahead(walker, plan), yaw: MathUtils.radToDeg(walker.yaw) };

  const levels = plan?.levels ?? [];
  const floor = levels.find((l) => l.rooms.some((r) => r.id === room));
  if (floor) return { level: floor.index, at: roomCenter(floor.rooms.find((r) => r.id === room)!) };

  const wanted = recommendedRooms(def);
  const suits = levels.filter((l) => l.rooms.some((r) => wanted.includes(roomKindOf(r)!)));
  if (suits.some((l) => l.index === level)) return { level: level! };
  return { level: suits[0]?.index ?? level ?? levels[0]?.index ?? 0 };
}
