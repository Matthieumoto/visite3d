/** Dans quel ordre les meubles arrivent : d'abord ce que le visiteur a sous les yeux. */
import { pointInPolygon } from '../../layout/geometry';
import { nearestRoom, planLevel } from '../../layout/rooms';
import type { ResolvedItem } from '../../layout/state';
import type { FurnitureDef, PlanData } from '../../types';

/** D'où le visiteur regarde. `level` null : la maison fermée, vue de dehors. `room` null : tout l'étage. */
export interface Standpoint {
  readonly level: number | null;
  readonly room: string | null;
}

/** Où en est l'emménagement. */
export interface Arrival {
  /** Part des modèles attendus qui sont là (0 à 1). */
  readonly share: number;
  /** Il ne manque plus rien de ce que le visiteur a sous les yeux. */
  readonly inView: boolean;
}

export const OUTSIDE: Standpoint = { level: null, room: null };

/** De dehors, on voit la maison de loin : plus petit que ça, un objet du jardin ne manque pas au premier regard (m). */
const SEEN_FROM_AFAR = 2;
/** Un objet accroché est dans l'épaisseur du mur : il compte pour la pièce la plus proche (m). */
const IN_THE_WALL = 0.3;

const sizeOf = (def: FurnitureDef): number => Math.max(...def.dimensions);

/** 0 : sous les yeux du visiteur. Plus le rang est grand, plus l'objet peut attendre. */
function rankOf(plan: PlanData | null, { level, room }: Standpoint, { level: its, at, def }: ResolvedItem): number {
  const floor = planLevel(plan, its);
  const outdoors = !!floor && !pointInPolygon(at, floor.footprint);
  if (level === null && outdoors) return sizeOf(def) < SEEN_FROM_AFAR ? 1 : 0;
  if (level === null) return 2 + Math.abs(its);
  if (its !== level) return 2;
  if (room) return nearestRoom(plan, its, at, IN_THE_WALL)?.id === room ? 0 : 1;
  return outdoors ? 1 : 0;
}

/** Rang de chaque modèle : celui de son exemplaire le plus en vue. Un objet retiré n'est pas attendu. */
export function ranksOf(plan: PlanData | null, from: Standpoint, items: readonly ResolvedItem[]): Map<FurnitureDef, number> {
  const ranks = new Map<FurnitureDef, number>();
  for (const item of items) if (!item.hidden) ranks.set(item.def, Math.min(ranks.get(item.def) ?? Infinity, rankOf(plan, from, item)));
  return ranks;
}

/** Du plus en vue au moins en vue ; à rang égal, les plus grands d'abord. */
export function inOrder(defs: readonly FurnitureDef[], ranks: ReadonlyMap<FurnitureDef, number>): FurnitureDef[] {
  const rank = (d: FurnitureDef) => ranks.get(d) ?? Infinity;
  return [...defs].sort((a, b) => (rank(a) === rank(b) ? sizeOf(b) - sizeOf(a) : rank(a) - rank(b)));
}
