/** Recherche dans le catalogue de meubles : texte sans accents, famille, pièce conseillée. */
import type { FurnitureCategory, FurnitureDef, FurnitureSlot, PlanRoom, RoomKind } from '../types';
import { signedArea } from './geometry';
import { kindIn, roomKindOf } from './rooms';
import { isUsable } from './state';
import { guessesOf, hintsOf, isShade, likeness, readingsOf, stemsOf, type Word } from './words';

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
  { id: 'plant', name: 'Plantes', words: 'végétal verte' },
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

/** Retient la réponse de chaque meuble : ses mots et ses pièces ne changent pas, inutile de les refaire à chaque lettre tapée. */
function perItem<T extends object>(compute: (def: FurnitureDef) => T): (def: FurnitureDef) => T {
  const answers = new WeakMap<FurnitureDef, T>();
  return (def) => {
    const known = answers.get(def);
    if (known) return known;
    const answer = compute(def);
    answers.set(def, answer);
    return answer;
  };
}

/** Familles qui ne vont que dans leur pièce : un tapis de bain ne se conseille pas au salon, même si un tapis y a sa place. */
const OWN_ROOMS: Partial<Record<FurnitureCategory, readonly RoomKind[]>> = { bathroom: ['salle-de-bains', 'wc'], kitchen: ['cuisine'] };

/** Pièces où ce meuble a sa place : selon son emplacement, sa famille et ses mots-clés. Un meuble d'extérieur ne se range qu'au jardin. */
export const recommendedRooms: (def: FurnitureDef) => readonly RoomKind[] = perItem((def) => {
  if (def.category === 'outdoor') return ['exterieur'];
  const tagged = new Set((def.tags ?? []).map(kindIn));
  const own = OWN_ROOMS[def.category];
  const suits = (room: RoomKind) => !!def.slot && ROOM_SLOTS[room].includes(def.slot) && (!own || own.includes(room));
  return (Object.keys(ROOM_SLOTS) as RoomKind[]).filter((room) => tagged.has(room) || suits(room));
});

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

/** Où chercher un mot : les mots de chaque endroit, réduits à leur forme simple. */
interface Fields {
  readonly name: readonly string[];
  /** Ce qu'il est : le nom de sa famille, et son premier mot-clé précis. */
  readonly kind: readonly string[];
  readonly tags: readonly string[];
  readonly colours: readonly string[];
  /** Mots voisins de la famille, et styles du meuble. */
  readonly around: readonly string[];
}

/** Points d'un mot selon l'endroit où on le trouve. Le début du nom dit ce qu'est le meuble : un « Canapé… » passe avant un « Bout de canapé ». */
const POINTS: Readonly<Record<keyof Fields | 'opening', number>> = { opening: 128, kind: 96, name: 64, tags: 32, colours: 8, around: 4 };

const fieldsOf = perItem((def): Fields => {
  const family = CATEGORIES.find((c) => c.id === def.category);
  const styles = def.styles.filter((style) => !kindIn(style));   // le style « jardin » n'est pas un meuble de jardin
  return {
    name: stemsOf(def.name), kind: stemsOf(`${family?.name ?? ''} ${natureOf(def) ?? ''}`), tags: stemsOf((def.tags ?? []).join(' ')),
    colours: stemsOf(def.variants.map((v) => v.name).join(' ')), around: stemsOf([family?.words ?? '', ...styles].join(' ')),
  };
});

const closest = (stems: readonly string[], word: Word): number => stems.reduce((best, stem) => Math.max(best, likeness(stem, word)), 0);

/** Ces mots répondent à celui-ci : ils le portent, ou nomment une de ses nuances. */
const matches = (stems: readonly string[], stem: string): boolean => stems.includes(stem) || isShade(stems, stem);

/** Le catalogue écrit ce mot : ce n'est pas une faute, « chaise » n'est pas « chat ». */
const isWritten = (items: readonly FurnitureDef[], stem: string): boolean =>
  items.some((def) => Object.values(fieldsOf(def)).some((stems: readonly string[]) => stems.includes(stem)));

/** Ce que vaut un meuble pour une recherche. */
interface Note {
  readonly points: number;
  /** Mots qui lui manquent. */
  readonly missing: number;
}
const NO_MATCH: Note = { points: 0, missing: Infinity };

/** Note d'un meuble pour une recherche : il lui faut tous les mots, sauf ceux qui peuvent manquer. */
function score(def: FurnitureDef, words: readonly Word[]): Note {
  const fields = fieldsOf(def), looks = [fields.colours, fields.name, fields.tags];
  let total = 0, missing = 0;
  /** Mots du début du nom déjà reconnus, dans l'ordre ; -1 dès que la suite diffère. */
  let opened = 0;
  for (const word of words) {
    const at = (field: keyof Fields) => POINTS[field] * closest(fields[field], word);
    const opening: number = word.optional || opened < 0 ? 0 : closest(fields.name.slice(opened, opened + 1), word);
    if (!word.optional) opened = opening ? opened + 1 : -1;
    const { nuanced } = word;
    /** Pour « bleu foncé », ni un coloris « Brun foncé » ni une chaise « en bois foncé » ne valent rien. */
    const suited = !nuanced || looks.some((stems) => matches(stems, nuanced));
    const shade = looks.some((stems) => isShade(stems, word.stem)) ? POINTS.colours / 2 : 0;
    const colour = suited && !word.thing ? at('colours') : 0;
    const points = word.tone && !suited ? 0 : Math.max(POINTS.opening * opening, at('kind'), at('name'), at('tags'), colour, shade, at('around'));
    if (!points && !word.optional) {
      if (!word.spare) return NO_MATCH;
      missing++;
    }
    total += points;
  }
  return { points: total, missing };
}

/** Sa couleur se change : une matière à teindre, ou plusieurs coloris. */
export const canRecolour = ({ tint, variants }: FurnitureDef): boolean => !!tint || variants.length > 1;

/** Un meuble se propose s'il a un modèle et n'est pas caché. */
export const isOffered = (def: FurnitureDef): boolean => isUsable(def) && !def.hidden;

/** Rang d'un meuble dans une pièce : l'ordre de ses emplacements, puis ce qu'un mot-clé y met, enfin ce qui n'y va pas. */
function rankIn(room: RoomKind, def: FurnitureDef): number {
  const slots = ROOM_SLOTS[room];
  if (!recommendedRooms(def).includes(room)) return slots.length + 1;
  const at = def.slot ? slots.indexOf(def.slot) : -1;
  return at < 0 ? slots.length : at;
}

interface Found {
  readonly def: FurnitureDef;
  /** Sa note ; 0 si l'on n'a rien cherché. */
  readonly value: number;
}

/** Compare deux listes de rangs, le plus important en tête. */
const byRanks = (a: readonly number[], b: readonly number[]): number => a.reduce((gap, rank, i) => gap || rank - b[i]!, 0);

/**
 * Range les meubles : la note, puis ce qui va dans la pièce nommée ou regardée. Ensuite, si la recherche dit ce qu'ils sont, la famille la
 * plus fournie (« tapis » : ceux du salon avant celui du yoga), sinon l'ordre de la pièce, ou d'un séjour (« bleu » : les canapés d'abord).
 * Enfin ceux dont la couleur se change, et l'ordre du catalogue.
 */
function sorted(found: readonly Found[], room: RoomKind | null): FurnitureDef[] {
  const crowds = new Map<string, number>();
  const crowdOf = ({ def, value }: Found) => `${def.category} ${value}`;
  for (const r of found) crowds.set(crowdOf(r), (crowds.get(crowdOf(r)) ?? 0) + 1);
  const orderOf = (r: Found): number => {
    if (!r.value) return 0;
    return r.value >= POINTS.kind ? -crowds.get(crowdOf(r))! : rankIn(room ?? 'sejour', r.def);
  };
  return found
    .map((r) => ({ def: r.def, ranks: [-r.value, Number(!!room && !recommendedRooms(r.def).includes(room)), orderOf(r), Number(!canRecolour(r.def))] }))
    .sort((a, b) => byRanks(a.ranks, b.ranks))
    .map((r) => r.def);
}

/** Ceux qui répondent, à qui il manque le moins de mots : une « table basse turquoise » reste une table basse. */
function answering(defs: readonly FurnitureDef[], readings: readonly Word[][]): Found[] {
  const notes = defs.map((def) => readings.map((words) => score(def, words)));
  const least = Math.min(...notes.flat().map((note) => note.missing));
  return defs
    .map((def, i) => ({ def, value: Math.max(...notes[i]!.map((note) => (note.missing === least ? note.points : 0))) }))
    .filter((r) => r.value > 0);
}

/** Meubles à proposer, les plus pertinents d'abord. Une faute de frappe n'est pardonnée que si rien n'est écrit comme ça. */
export function searchCatalog(items: readonly FurnitureDef[], { query = '', category, room, near = null }: CatalogFilter = {}): FurnitureDef[] {
  const offered = items.filter((d) => isOffered(d) && (!category || d.category === category) && (!room || recommendedRooms(d).includes(room)));
  const readings = readingsOf(query).filter((words) => words.length > 0);
  if (!readings.length) return sorted(offered.map((def) => ({ def, value: 0 })), near);
  const exact = answering(offered, readings);
  const found = exact.length ? exact : answering(offered, guessesOf(query, (stem) => isWritten(items, stem)));
  return sorted(found, kindIn(query) ?? near);
}

/** Points d'un mot dans un nom de coloris : « Gris perle » est plus gris qu'« Anthracite », qui l'est plus que « Bleu gris ». */
function shadePoints(stems: readonly string[], { stem, nuanced }: Word): number {
  if (nuanced && !matches(stems, nuanced)) return 0;
  if (stems[0] === stem) return 4;
  if (isShade(stems, stem)) return 3;
  return stems.includes(stem) ? 2 : 0;
}

/** Coloris nommé dans une recherche : le « Bleu nuit » d'un canapé pour « canapé bleu ». Les mots qui parlent du meuble lui-même ne comptent pas. */
export function variantAsked(def: FurnitureDef, query: string): string | undefined {
  const { name, tags, around, colours } = fieldsOf(def);
  const known = new Set([...name, ...tags, ...around]);
  const hints = hintsOf(query).filter(({ stem }) => !known.has(stem) && matches(colours, stem));
  if (!hints.length) return undefined;   // le plus souvent : à chaque lettre tapée, sur tout le catalogue
  const usual = def.variants.filter((v) => v.id === def.defaultVariant);
  let best: string | undefined, most = 0;
  for (const variant of [...usual, ...def.variants]) {
    const stems = stemsOf(variant.name);
    const value = hints.reduce((sum, word) => sum + shadePoints(stems, word), 0);
    if (value > most) { best = variant.id; most = value; }
  }
  return best;
}

/** Un meuble tel que la recherche le propose : dans le seul coloris qu'elle nomme, s'il l'a. C'est ainsi qu'il s'affiche et qu'il se pose. */
export function askedAs(def: FurnitureDef, query: string): FurnitureDef {
  const asked = variantAsked(def, query);
  return asked === undefined ? def : { ...def, defaultVariant: asked, variants: def.variants.filter((v) => v.id === asked) };
}

// ------------------------------------------------------------------ conseils

/** Un meuble pour une autre pièce que celle-ci : une console d'entrée, au séjour. */
const ELSEWHERE = 3;

/** Place d'un meuble parmi ceux de son type : étiqueté pour la pièce, pour aucune, pour un enfant, puis pour une autre pièce. */
function affinity({ tags = [] }: FurnitureDef, room: RoomKind): number {
  const named = tags.flatMap((tag) => kindIn(tag) ?? []);
  if (named.length && !named.includes(room)) return ELSEWHERE;
  if (tags.includes('enfant')) return 2;
  return named.length ? 0 : 1;
}

/**
 * De quoi meubler une pièce : un meuble de chaque type à tour de rôle, dans l'ordre où on la meuble (au séjour : le canapé, le fauteuil,
 * la table basse…). Passé le premier tour, ce qui irait mieux ailleurs attend la fin ; ce qui n'est là que par un mot-clé aussi.
 */
export function suggestionsFor(items: readonly FurnitureDef[], room: RoomKind, count: number): FurnitureDef[] {
  const slots: readonly (FurnitureSlot | undefined)[] = ROOM_SLOTS[room];
  const suited = items
    .filter((d) => isOffered(d) && recommendedRooms(d).includes(room))
    .map((def) => ({ def, fit: affinity(def, room), at: slots.indexOf(def.slot) }))
    .sort((a, b) => a.fit - b.fit);
  return suited
    .map(({ def, fit, at }, i) => {
      const turn = suited.slice(0, i).filter((r) => r.at === at).length;
      return { def, ranks: [Number(at < 0), Number(turn > 0 && fit === ELSEWHERE), turn, at] };
    })
    .sort((a, b) => byRanks(a.ranks, b.ranks))
    .slice(0, count)
    .map((r) => r.def);
}

/** Familles qui ont au moins un meuble à proposer. */
export function categoriesOf(items: readonly FurnitureDef[]): { id: FurnitureCategory; name: string }[] {
  const present = new Set(items.filter(isOffered).map((d) => d.category));
  return CATEGORIES.filter((c) => present.has(c.id)).map(({ id, name }) => ({ id, name }));
}
