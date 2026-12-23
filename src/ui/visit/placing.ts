/**
 * Où proposer un nouveau meuble : devant le visiteur s'il se promène, sinon dans la pièce ou à l'étage qu'il regarde ; au
 * jardin s'il est fait pour ça. Et ce qu'on en dit : où il est allé, ou pourquoi il n'a pas de place.
 */
import { MathUtils } from 'three';
import { shapeOf } from '../../layout/bodies';
import { recommendedRooms, roomKindOf, roomsFor } from '../../layout/catalog';
import { boundsOf, pointInPolygon } from '../../layout/geometry';
import { terraceOf } from '../../layout/outside';
import { isLarge, mustStayOut } from '../../layout/placement';
import { planLevel, roomAt, roomCenter } from '../../layout/rooms';
import type { Wish } from '../../layout/spot';
import type { Place } from '../../three/HouseViewer';
import type { FurnitureDef, PlanData, PlanLevel, Point2 } from '../../types';
import { roomOf, type Listed } from './inventory';
import { inPlace } from './wording';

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

/** L'étage de plain-pied avec le jardin. */
const groundOf = (levels: readonly PlanLevel[]): PlanLevel | undefined => [...levels].sort((a, b) => Math.abs(a.z) - Math.abs(b.z))[0];

/** N'a rien à faire dans une pièce : planté en terre, plus haut que le plafond, ou large comme une piscine. */
function outgrows(def: FurnitureDef, { index, height }: PlanLevel): boolean {
  const shape = shapeOf('', index, def);
  return isLarge(shape) || mustStayOut({ height }, shape);
}

export function wishFor(def: FurnitureDef, plan: PlanData | null, { walker, room, level }: Outlook): Wish {
  const levels = plan?.levels ?? [];
  /** Donné seulement pour un meuble d'extérieur. */
  const garden = def.category === 'outdoor' ? groundOf(levels) : undefined;
  if (walker) {
    const floor = planLevel(plan, walker.level);
    const indoors = floor !== garden || roomAt(plan, walker.level, walker.at) !== null;
    if (garden && floor && indoors && outgrows(def, floor)) return { level: garden.index };
    return { level: walker.level, at: ahead(walker, plan), yaw: MathUtils.radToDeg(walker.yaw) };
  }

  const floor = levels.find((l) => l.rooms.some((r) => r.id === room));
  const viewed = floor?.rooms.find((r) => r.id === room);
  if (floor && viewed && (!garden || roomKindOf(viewed) === 'exterieur')) return { level: floor.index, at: roomCenter(viewed) };
  if (garden) return { level: garden.index };

  const wanted = recommendedRooms(def);
  const suits = levels.filter((l) => l.rooms.some((r) => wanted.includes(roomKindOf(r)!)));
  if (suits.some((l) => l.index === level)) return { level: level! };
  return { level: suits[0]?.index ?? level ?? levels[0]?.index ?? 0 };
}

// ------------------------------------------------------------------ ce qu'on en dit

export interface Whereabouts {
  /** Pièce, terrasse ou jardin ; null au fond d'un placard, ou sans plan. */
  name: string | null;
  room: string | null;
  outside: boolean;
  /** Dehors, côté jardin : de la rue, la maison le cache. */
  behind: boolean;
}

/** Où se trouve un objet déjà posé. */
export function whereIs(plan: PlanData | null, spot: Pick<Listed, 'level' | 'at'>): Whereabouts {
  const room = roomOf(spot, plan), floor = planLevel(plan, spot.level)?.footprint;
  if (room || !floor || pointInPolygon(spot.at, floor)) return { name: room?.name ?? null, room: room?.id ?? null, outside: false, behind: false };
  const terrace = terraceOf(plan?.yard);
  const name = terrace && pointInPolygon(spot.at, terrace.polygon) ? 'Terrasse' : 'Jardin';
  return { name, room: null, outside: true, behind: spot.at[1] > boundsOf([floor]).maxY };
}

/** Du même côté des murs : se tourner suffit pour voir l'autre. */
export const sameSide = (a: Whereabouts, b: Whereabouts): boolean => a.room === b.room && a.outside === b.outside && a.behind === b.behind;

/** Le lieu où l'on a cherché une place : la pièce visée, le jardin, ou tout l'étage s'il y avait le choix. */
function searched(def: FurnitureDef, plan: PlanData | null, { level, at }: Wish): string | null {
  const aimed = at && whereIs(plan, { level, at });
  if (def.category === 'outdoor' && plan && (!aimed || aimed.outside)) return 'Jardin';
  if (aimed) return aimed.name;
  const floor = planLevel(plan, level);
  const rooms = floor ? roomsFor(def, floor.rooms) : [];
  return (rooms.length === 1 ? rooms[0]!.name : floor?.name) ?? null;
}

/** Pourquoi ce meuble n'a pas de place, et quoi faire. `rival` : celui qu'il pourrait remplacer. `touch` : au doigt, rien ne se glisse depuis le catalogue. */
export function noRoomFor(def: FurnitureDef, plan: PlanData | null, wish: Wish, { touch, rival }: { touch: boolean; rival?: Pick<Listed, 'level' | 'at'> }): string {
  if (!rival && wish.aimed) return 'Pas assez de place ici. Lâchez le meuble ailleurs, ou choisissez plus petit.';
  const place = rival ? whereIs(plan, rival).name : searched(def, plan, wish);
  const where = place ? ` ${inPlace(place)}` : '';
  if (rival) return `Pas de place libre pour « ${def.name} »${where}.`;
  return `Pas assez de place libre${where}. ${touch ? 'Retirez un meuble, ou choisissez plus petit.' : 'Glissez le meuble depuis le catalogue pour choisir l’endroit.'}`;
}
