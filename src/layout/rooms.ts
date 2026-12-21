/** Pièces du plan : leur genre, dans laquelle tombe un point, laquelle est la plus proche, où est son milieu. */
import type { PlanData, PlanLevel, PlanRoom, Point2, RoomKind } from '../types';
import { boundsOf, closestOnSegment, pointInPolygon } from './geometry';

/** Pas de la grille qui cherche le milieu d'une pièce (m). */
const CENTER_STEP = 0.1;

/** Mots qui désignent une pièce, dans un nom de pièce ou un mot-clé de meuble (sans accents). */
const ROOM_WORDS: readonly [RoomKind, RegExp][] = [
  ['salle-de-bains', /\b(salle de bains?|salle d eau|sdb\d*|douche)\b/],
  ['wc', /\b(wc|toilettes?)\b/],
  ['cuisine', /\b(cuisine|kitchenette)\b/],
  ['sejour', /\b(sejour|salon|salle a manger|piece a vivre)\b/],
  ['chambre', /\b(chambre|ch\d+|dortoir)\b/],
  ['bureau', /\b(bureau|atelier)\b/],
  ['entree', /\b(entree|vestibule|palier|couloir|hall|degagement)\b/],
  ['garage', /\bgarage\b/],
  ['rangement', /\b(rangement|cellier|buanderie|placard|dressing|cave)\b/],
  ['exterieur', /\b(jardin|terrasse|balcon|exterieur)\b/],
];

/** Texte ramené à des mots simples : minuscules, sans accents ni ponctuation. */
export function normalizeText(text: string): string {
  return text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replaceAll('œ', 'oe').replaceAll('æ', 'ae')
    .replace(/[^a-z0-9]+/g, ' ').trim();
}

/** Genre de pièce nommé dans un texte. */
export const kindIn = (text: string): RoomKind | null => ROOM_WORDS.find(([, words]) => words.test(normalizeText(text)))?.[0] ?? null;

/** Genre d'une pièce du plan, d'après son nom puis son identifiant. */
export const roomKindOf = (room: Pick<PlanRoom, 'id' | 'name'>): RoomKind | null => kindIn(room.name) ?? kindIn(room.id);

export function planLevel(plan: PlanData | null | undefined, index: number): PlanLevel | null {
  return plan?.levels.find((l) => l.index === index) ?? null;
}

/** Pièces d'un niveau (liste vide si le niveau ou le plan n'existe pas). */
export function roomsOf(plan: PlanData | null | undefined, level: number): PlanRoom[] {
  return planLevel(plan, level)?.rooms ?? [];
}

/** Pièce qui contient un point du plan, ou null (dans un mur, dehors). */
export function roomAt(plan: PlanData | null | undefined, level: number, point: Point2): PlanRoom | null {
  return roomsOf(plan, level).find((r) => pointInPolygon(point, r.polygon)) ?? null;
}

/** Distance d'un point au contour d'une pièce. */
export function distanceToEdge(point: Point2, polygon: readonly Point2[]): number {
  let best = Infinity;
  for (let i = 0; i < polygon.length; i++) best = Math.min(best, closestOnSegment(point, polygon[i], polygon[(i + 1) % polygon.length]).distance);
  return best;
}

/** Pièce qui contient le point, sinon la plus proche à moins de `maxDistance`. */
export function nearestRoom(plan: PlanData | null | undefined, level: number, point: Point2, maxDistance = Infinity): PlanRoom | null {
  const inside = roomAt(plan, level, point);
  if (inside) return inside;
  let best: PlanRoom | null = null, distance = maxDistance;
  for (const room of roomsOf(plan, level)) {
    const d = distanceToEdge(point, room.polygon);
    if (d <= distance) { best = room; distance = d; }
  }
  return best;
}

/** Milieu utile d'une pièce : le point le plus loin des murs, et le plus central s'il y en a plusieurs. */
export function roomCenter(room: PlanRoom): Point2 {
  const b = boundsOf([room.polygon]);
  const middle: Point2 = [(b.minX + b.maxX) / 2, (b.minY + b.maxY) / 2];
  let best: Point2 = middle, score = -Infinity;
  const nx = Math.ceil((b.maxX - b.minX) / 2 / CENTER_STEP), ny = Math.ceil((b.maxY - b.minY) / 2 / CENTER_STEP);
  for (let i = -nx; i <= nx; i++) {
    for (let j = -ny; j <= ny; j++) {
      const p: Point2 = [middle[0] + i * CENTER_STEP, middle[1] + j * CENTER_STEP];
      if (!pointInPolygon(p, room.polygon)) continue;
      // À distance égale des murs, le point le plus central gagne.
      const value = distanceToEdge(p, room.polygon) - 0.01 * Math.hypot(p[0] - middle[0], p[1] - middle[1]);
      if (value > score) { score = value; best = p; }
    }
  }
  return best;
}
