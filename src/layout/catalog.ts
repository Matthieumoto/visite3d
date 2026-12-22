/** Recherche dans le catalogue de meubles : texte sans accents, famille, pièce conseillée. */
import type { FurnitureCategory, FurnitureDef, FurnitureSlot, PlanRoom, RoomKind } from '../types';
import { signedArea } from './geometry';
import { kindIn, normalizeText, roomKindOf } from './rooms';
import { isUsable } from './state';

export type { RoomKind } from '../types';
export { normalizeText, roomKindOf } from './rooms';

export interface CatalogFilter {
  query?: string;
  category?: FurnitureCategory | null;
  room?: RoomKind | null;
  /** Pièce que l'on regarde : à note égale, ce qui y a sa place passe devant. */
  near?: RoomKind | null;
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
  { id: 'leisure', name: 'Jeux et loisirs', words: 'jeu jouet enfant sport musique animal' },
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

/** Familles qui ne vont que dans leur pièce : un tapis de bain ne se conseille pas au salon, même si un tapis y a sa place. */
const OWN_ROOMS: Partial<Record<FurnitureCategory, readonly RoomKind[]>> = { bathroom: ['salle-de-bains', 'wc'], kitchen: ['cuisine'] };

/** Pièces où ce meuble a sa place : selon son emplacement, sa famille et ses mots-clés. Un meuble d'extérieur ne se range qu'au jardin. */
export function recommendedRooms(def: FurnitureDef): RoomKind[] {
  if (def.category === 'outdoor') return ['exterieur'];
  const tagged = new Set((def.tags ?? []).map(kindIn));
  const own = OWN_ROOMS[def.category];
  const suits = (room: RoomKind) => !!def.slot && ROOM_SLOTS[room].includes(def.slot) && (!own || own.includes(room));
  return (Object.keys(ROOM_SLOTS) as RoomKind[]).filter((room) => tagged.has(room) || suits(room));
}

/**
 * Pièces où proposer un meuble quand le visiteur n'en vise aucune, la plus grande en tête : les conseillées et elles seules,
 * même pleines (un évier ne va pas au garage). Toutes, si la maison n'a pas la pièce qu'il faudrait.
 */
export function roomsFor(def: FurnitureDef, rooms: readonly PlanRoom[]): PlanRoom[] {
  const advised = recommendedRooms(def);
  const suited = rooms.filter((room) => {
    const kind = roomKindOf(room);
    return kind !== null && advised.includes(kind);
  });
  const area = (room: PlanRoom) => Math.abs(signedArea(room.polygon));
  return [...(suited.length ? suited : rooms)].sort((a, b) => area(b) - area(a));
}

/** Emplacements où se côtoient des meubles sans rapport : un évier et un four, un vélo et un escabeau. */
const MIXED: ReadonlySet<FurnitureSlot | undefined> = new Set<FurnitureSlot | undefined>([
  undefined, 'kitchen_base', 'kitchen_wall', 'kitchen_tall', 'appliance', 'worktop_decor', 'utility', 'shelf', 'dresser', 'stool', 'side_table',
  'bath_accessory', 'decor', 'toy', 'hedge', 'outdoor_seat', 'outdoor_decor',
]);
/** Mots-clés qui disent où et pour qui, pas ce que c'est. */
const VAGUE: ReadonlySet<string> = new Set(['enfant', 'animal', 'potager', 'façade', 'mur']);

/** Ce qu'est un meuble, d'après son premier mot-clé précis : « évier », « four », « piscine »… */
export const natureOf = ({ tags = [] }: FurnitureDef): string | undefined => tags.find((tag) => !VAGUE.has(tag) && !kindIn(tag));

/** Une petite salle de bains n'a de place que pour l'une des deux. */
const BATHING: ReadonlySet<FurnitureSlot | undefined> = new Set<FurnitureSlot | undefined>(['shower', 'bathtub']);

/** L'un peut prendre la place de l'autre : un canapé pour un canapé, un évier pour un évier, une baignoire pour une douche. */
export const sameUse = (a: FurnitureDef, b: FurnitureDef): boolean =>
  (BATHING.has(a.slot) && BATHING.has(b.slot))
  || (a.slot === b.slot && (!MIXED.has(a.slot) || (natureOf(a) !== undefined && natureOf(a) === natureOf(b))));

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

/** Sa couleur se change : une matière à teindre, ou plusieurs coloris. */
export const canRecolour = ({ tint, variants }: FurnitureDef): boolean => !!tint || variants.length > 1;

/** Un meuble se propose s'il a un modèle et n'est pas caché. */
export const isOffered = (def: FurnitureDef): boolean => isUsable(def) && !def.hidden;

/** Meubles à proposer, les plus pertinents d'abord. À égalité : ceux dont la couleur se change, puis l'ordre du catalogue. */
export function searchCatalog(items: readonly FurnitureDef[], { query = '', category, room, near }: CatalogFilter = {}): FurnitureDef[] {
  const words = wordsOf(query).map(singular);
  return items
    .filter((d) => isOffered(d) && (!category || d.category === category) && (!room || recommendedRooms(d).includes(room)))
    .map((def) => ({ def, value: words.length ? score(def, words) : 1 }))
    .filter((r) => r.value > 0)
    .map((r) => ({ ...r, here: near && recommendedRooms(r.def).includes(near) ? 1 : 0 }))
    .sort((a, b) => b.value - a.value || b.here - a.here || Number(canRecolour(b.def)) - Number(canRecolour(a.def)))
    .map((r) => r.def);
}

/** Familles qui ont au moins un meuble à proposer. */
export function categoriesOf(items: readonly FurnitureDef[]): { id: FurnitureCategory; name: string }[] {
  const present = new Set(items.filter(isOffered).map((d) => d.category));
  return CATEGORIES.filter((c) => present.has(c.id)).map(({ id, name }) => ({ id, name }));
}
