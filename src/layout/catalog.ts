/** Recherche dans le catalogue de meubles : texte sans accents, famille, pièce conseillée. */
import type { FurnitureCategory, FurnitureDef, FurnitureSlot, PlanRoom, RoomKind } from '../types';
import { signedArea } from './geometry';
import { isUsable } from './state';

export type { RoomKind } from '../types';

export interface CatalogFilter {
  query?: string;
  category?: FurnitureCategory | null;
  room?: RoomKind | null;
}

/** Familles dans l'ordre des onglets, avec les mots qu'on tape pour les trouver. */
export const CATEGORIES: readonly { id: FurnitureCategory; name: string; words: string }[] = [
  { id: 'seating', name: 'Assises', words: 'siège' },
  { id: 'table', name: 'Tables', words: 'table' },
  { id: 'bed', name: 'Lits', words: 'lit couchage' },
  { id: 'storage', name: 'Rangements', words: 'rangement meuble' },
  { id: 'kitchen', name: 'Cuisine', words: 'électroménager' },
  { id: 'bathroom', name: 'Salle de bains', words: 'sanitaire' },
  { id: 'textile', name: 'Textiles', words: 'tissu linge' },
  { id: 'lighting', name: 'Luminaires', words: 'lampe lumière éclairage' },
  { id: 'plant', name: 'Plantes', words: 'végétal' },
  { id: 'decor', name: 'Décoration', words: 'déco objet' },
  { id: 'utility', name: 'Équipement', words: 'technique' },
  { id: 'outdoor', name: 'Extérieur', words: 'jardin terrasse' },
];

const LIGHTS: FurnitureSlot[] = ['lamp_floor', 'lamp_table', 'lamp_ceiling', 'lamp_wall'];
const COMMON: FurnitureSlot[] = ['plant', 'rug', 'curtain', 'wall_art', 'mirror', 'decor', 'radiator', ...LIGHTS];

/** Emplacements conseillés dans chaque genre de pièce. */
const ROOM_SLOTS: Record<RoomKind, readonly FurnitureSlot[]> = {
  sejour: ['sofa', 'armchair', 'coffee_table', 'side_table', 'media', 'dining_table', 'chair', 'shelf', 'sideboard', 'console', 'bench', 'cushion', 'throw', 'toy', ...COMMON],
  cuisine: ['kitchen_base', 'kitchen_wall', 'kitchen_tall', 'appliance', 'worktop_decor', 'dining_table', 'chair', 'stool', 'plant', 'curtain', 'decor', 'radiator', 'lamp_ceiling'],
  chambre: ['bed', 'nightstand', 'wardrobe', 'dresser', 'desk', 'desk_chair', 'shelf', 'armchair', 'bench', 'cushion', 'throw', 'toy', ...COMMON],
  'salle-de-bains': ['washbasin', 'shower', 'bathtub', 'bath_accessory', 'toilet', 'mirror', 'radiator', 'lamp_wall', 'lamp_ceiling'],
  wc: ['toilet', 'washbasin', 'bath_accessory'],
  entree: ['console', 'bench', 'shelf', ...COMMON],
  bureau: ['desk', 'desk_chair', 'shelf', 'armchair', 'sideboard', ...COMMON],
  garage: ['utility', 'shelf', 'appliance'],
  rangement: ['utility', 'shelf', 'wardrobe'],
  exterieur: ['outdoor_table', 'outdoor_seat', 'outdoor_decor', 'tree', 'hedge', 'plant'],
};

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

const kindIn = (text: string): RoomKind | null => ROOM_WORDS.find(([, words]) => words.test(normalizeText(text)))?.[0] ?? null;

/** Genre d'une pièce du plan, d'après son nom puis son identifiant. */
export const roomKindOf = (room: Pick<PlanRoom, 'id' | 'name'>): RoomKind | null => kindIn(room.name) ?? kindIn(room.id);

/** Pièces où ce meuble a sa place : selon son emplacement et ses mots-clés. */
export function recommendedRooms(def: FurnitureDef): RoomKind[] {
  const tagged = new Set((def.tags ?? []).map(kindIn));
  return (Object.keys(ROOM_SLOTS) as RoomKind[]).filter((k) => tagged.has(k) || (def.slot && ROOM_SLOTS[k].includes(def.slot)));
}

/** Pièces où proposer un meuble quand le visiteur n'en vise aucune : les conseillées d'abord, la plus grande en tête. */
export function roomsFor(def: FurnitureDef, rooms: readonly PlanRoom[]): PlanRoom[] {
  const advised = recommendedRooms(def);
  const rank = (room: PlanRoom) => {
    const kind = roomKindOf(room);
    return kind && advised.includes(kind) ? 0 : 1;
  };
  const area = (room: PlanRoom) => Math.abs(signedArea(room.polygon));
  return [...rooms].sort((a, b) => rank(a) - rank(b) || area(b) - area(a));
}

// ------------------------------------------------------------------ recherche

/** Mot sans sa marque du pluriel (« chaises », « rideaux »). */
const singular = (word: string) => (word.length > 3 ? word.replace(/[sx]$/, '') : word);
const wordsOf = (text: string) => normalizeText(text).split(' ').filter(Boolean);

/** Note d'un meuble pour une recherche : 0 si un mot manque ; le nom compte plus que les mots-clés, eux-mêmes plus que la famille. */
function score(def: FurnitureDef, query: readonly string[]): number {
  const category = CATEGORIES.find((c) => c.id === def.category);
  const fields = [wordsOf(def.name), wordsOf((def.tags ?? []).join(' ')), wordsOf(`${category?.name ?? ''} ${category?.words ?? ''}`)];
  let total = 0;
  for (const word of query) {
    const field = fields.findIndex((words) => words.some((w) => w.startsWith(word)));
    if (field < 0) return 0;
    total += 4 ** (fields.length - field);
  }
  return total;
}

/** Un meuble se propose s'il a un modèle et n'est pas caché. */
export const isOffered = (def: FurnitureDef): boolean => isUsable(def) && !def.hidden;

/** Meubles à proposer, les plus pertinents d'abord (l'ordre du catalogue départage). */
export function searchCatalog(items: readonly FurnitureDef[], { query = '', category, room }: CatalogFilter = {}): FurnitureDef[] {
  const words = wordsOf(query).map(singular);
  return items
    .filter((d) => isOffered(d) && (!category || d.category === category) && (!room || recommendedRooms(d).includes(room)))
    .map((def) => ({ def, value: words.length ? score(def, words) : 1 }))
    .filter((r) => r.value > 0)
    .sort((a, b) => b.value - a.value)
    .map((r) => r.def);
}

/** Familles qui ont au moins un meuble à proposer. */
export function categoriesOf(items: readonly FurnitureDef[]): { id: FurnitureCategory; name: string }[] {
  const present = new Set(items.filter(isOffered).map((d) => d.category));
  return CATEGORIES.filter((c) => present.has(c.id)).map(({ id, name }) => ({ id, name }));
}
