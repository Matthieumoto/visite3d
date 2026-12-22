/** Les rayons d'une famille du catalogue : dans « Assises », les canapés, puis les fauteuils, les chaises… */
import type { FurnitureCategory, FurnitureDef, FurnitureSlot } from '../types';
import { normalizeText } from './rooms';

/** Un rayon accueille un meuble selon son emplacement, ses mots-clés (un seul suffit), ou les deux à la fois. */
interface Aisle {
  readonly name: string;
  readonly slots?: readonly FurnitureSlot[];
  readonly tags?: readonly string[];
}

export interface FilledAisle {
  readonly name: string;
  readonly defs: readonly FurnitureDef[];
}

/** Ce qui n'a trouvé sa place nulle part : jamais caché. */
export const OTHERS = 'Autres';

const GARDEN: readonly FurnitureSlot[] = ['outdoor_decor'];
const PETS: readonly string[] = ['animal', 'animaux', 'chien', 'chat', 'poules', 'ruche'];

/** Dans l'ordre où ils se montrent. Entre deux rayons à mots-clés, le premier qui convient l'emporte. */
const AISLES: Partial<Record<FurnitureCategory, readonly Aisle[]>> = {
  seating: [
    { name: 'Canapés', slots: ['sofa'] },
    { name: 'Fauteuils', slots: ['armchair'] },
    { name: 'Chaises', slots: ['chair', 'desk_chair'] },
    { name: 'Tabourets et poufs', slots: ['stool'] },
    { name: 'Bancs', slots: ['bench'] },
  ],
  table: [
    { name: 'Repas', slots: ['dining_table'] },
    { name: 'Tables basses', slots: ['coffee_table'] },
    { name: 'Appoint', slots: ['side_table', 'console'] },
    { name: 'Bureaux', slots: ['desk'] },
  ],
  bed: [
    { name: 'Lits doubles', tags: ['lit double'] },
    { name: 'Enfants', tags: ['enfant'] },
    { name: 'Lits simples', tags: ['lit simple'] },
  ],
  storage: [
    { name: 'Bibliothèques', slots: ['shelf'] },
    { name: 'Meubles télé', slots: ['media'] },
    { name: 'Buffets', slots: ['sideboard', 'console'] },
    { name: 'Armoires', slots: ['wardrobe'] },
    { name: 'Commodes', slots: ['dresser'] },
    { name: 'Chevets', slots: ['nightstand'] },
    { name: 'Entrée', slots: ['shelf', 'dresser'], tags: ['porte-manteau', 'chaussures'] },
    { name: 'Enfants', tags: ['enfant'] },
  ],
  kitchen: [
    { name: 'Meubles bas', slots: ['kitchen_base'] },
    { name: 'Meubles hauts', slots: ['kitchen_wall', 'kitchen_tall'] },
    { name: 'Îlots', slots: ['kitchen_base'], tags: ['îlot'] },
    { name: 'Électroménager', slots: ['appliance', 'kitchen_base', 'kitchen_wall', 'kitchen_tall'], tags: ['électroménager'] },
    { name: 'Crédences', slots: ['kitchen_wall'], tags: ['crédence'] },
    { name: 'Sur le plan de travail', slots: ['worktop_decor'] },
    { name: 'Accessoires', slots: ['decor'] },
  ],
  bathroom: [
    { name: 'Vasques', slots: ['washbasin'] },
    { name: 'Douches', slots: ['shower'] },
    { name: 'Baignoires', slots: ['bathtub'] },
    { name: 'WC', tags: ['wc'] },
    { name: 'Miroirs', slots: ['mirror'] },
    { name: 'Chauffage', slots: ['radiator'] },
    { name: 'Buanderie', tags: ['buanderie'] },
    { name: 'Rangements', slots: ['bath_accessory'], tags: ['rangement'] },
    { name: 'Linge et accessoires', slots: ['bath_accessory', 'rug'] },
  ],
  textile: [
    { name: 'Tapis', slots: ['rug'] },
    { name: 'Rideaux et stores', slots: ['curtain'] },
    { name: 'Coussins et plaids', slots: ['cushion', 'throw'] },
  ],
  lighting: [
    { name: 'Suspensions', slots: ['lamp_ceiling'] },
    { name: 'Lampadaires', slots: ['lamp_floor'] },
    { name: 'À poser', slots: ['lamp_table'] },
    { name: 'Appliques', slots: ['lamp_wall'] },
    { name: 'Guirlandes', slots: ['decor'] },
  ],
  decor: [
    { name: 'Tableaux et affiches', slots: ['wall_art'] },
    { name: 'Miroirs', slots: ['mirror'] },
    { name: 'Vases et bouquets', slots: ['decor'], tags: ['vase', 'bouquet'] },
    { name: 'Musique et écrans', slots: ['decor'], tags: ['musique', 'écran'] },
    { name: 'Au coin du feu', slots: ['decor'], tags: ['bûches', 'feu'] },
    { name: 'Petits objets', slots: ['decor'] },
  ],
  leisure: [
    { name: 'Enfants', tags: ['enfant', 'jouet'] },
    { name: 'Animaux', tags: PETS },
    { name: 'Musique', tags: ['musique'] },
    { name: 'Sport', tags: ['sport'] },
    { name: 'Création', tags: ['loisirs créatifs'] },
    { name: 'Jeux', slots: ['toy'] },
  ],
  utility: [
    { name: 'Atelier', tags: ['bricolage', 'atelier'] },
    { name: 'Buanderie', tags: ['buanderie'] },
    { name: 'Garage et cave', slots: ['utility', 'shelf'] },
    { name: 'Chauffage', slots: ['radiator'] },
  ],
  outdoor: [
    { name: 'Tables et assises', slots: ['outdoor_table', 'outdoor_seat'] },
    { name: 'Ombre et grillades', slots: GARDEN, tags: ['parasol', 'ombre', 'grillade', 'feu', 'cuisine d’été'] },
    { name: 'Piscines et spas', slots: GARDEN, tags: ['piscine', 'baignade'] },
    { name: 'Arbres', slots: ['tree'] },
    { name: 'Haies et fleurs', slots: ['hedge'] },
    { name: 'Clôtures', slots: GARDEN, tags: ['clôture', 'brise-vue'] },
    { name: 'Animaux', slots: GARDEN, tags: PETS },
    { name: 'Pots et potager', slots: GARDEN, tags: ['pot', 'jardinière', 'potager', 'treillage'] },
    { name: 'Jeux', slots: GARDEN, tags: ['jeux'] },
    { name: 'Sols', slots: GARDEN, tags: ['sol'] },
    { name: 'Lumières', slots: GARDEN, tags: ['lumière'] },
    { name: 'Abris et coffres', slots: GARDEN, tags: ['rangement'] },
    { name: 'Décor', slots: GARDEN },
  ],
};

function aisleFor(aisles: readonly Aisle[], def: FurnitureDef): Aisle | undefined {
  const words = new Set((def.tags ?? []).map(normalizeText));
  const fits = ({ slots, tags }: Aisle) => (!slots || (!!def.slot && slots.includes(def.slot))) && (!tags || tags.some((tag) => words.has(normalizeText(tag))));
  return aisles.find((a) => a.tags && fits(a)) ?? aisles.find((a) => !a.tags && fits(a));
}

/** Répartit des meubles d'une même famille. L'ordre reçu est gardé dans chaque rayon ; un rayon vide ne se montre pas. */
export function aislesOf(category: FurnitureCategory, defs: readonly FurnitureDef[]): FilledAisle[] {
  const aisles = AISLES[category] ?? [];
  const where = new Map(defs.map((def) => [def, aisleFor(aisles, def)]));
  return [...aisles, undefined]
    .map((aisle) => ({ name: aisle?.name ?? OTHERS, defs: defs.filter((d) => where.get(d) === aisle) }))
    .filter((a) => a.defs.length > 0);
}
