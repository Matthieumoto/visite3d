/** Types partagés entre les fichiers JSON de public/data/ et le code. */

/** wall = murs intérieurs, facade = faces extérieures des murs (matériau `facade*` dans le .glb). */
export type MaterialTarget = 'wall' | 'facade' | 'floor' | 'roof';

export type ProceduralKind =
  | 'plain'
  | 'roughcast'
  | 'parquet'
  | 'tiles'
  | 'granite'
  | 'roof-tiles'
  | 'metal'
  | 'concrete'
  | 'brick'
  | 'stone'
  | 'cladding';

export interface MaterialDef {
  id: string;
  name: string;
  target: MaterialTarget;
  /** Famille affichée dans l'UI (crépis, parquets, carrelages…). */
  family: string;
  color: string;
  roughness: number;
  metalness: number;
  /** Motif généré sans fichier (démo). Ignoré si `maps` est renseigné. */
  procedural?: ProceduralKind;
  /** Textures PBR réelles, chemins relatifs à public/textures/. */
  maps?: {
    map?: string;
    normalMap?: string;
    roughnessMap?: string;
    aoMap?: string;
  };
  /** Taille réelle (en mètres) couverte par une répétition de texture. */
  tileSizeM?: number;
  source?: AssetSource;
}

/** Provenance d'un asset tiers (affichée dans « Crédits »). */
export interface AssetSource {
  provider: string;
  id: string;
  /** Identifiant SPDX : CC0-1.0, CC-BY-4.0… */
  license: string;
  author: string;
  url: string;
}

export interface MaterialBank {
  version: number;
  materials: MaterialDef[];
  /** Palettes de couleurs unies proposées pour les murs. */
  wallPalettes: { id: string; name: string; colors: { name: string; hex: string }[] }[];
}

export interface FurnitureVariant {
  id: string;
  name: string;
  color: string;
}

/** Emplacement fonctionnel : deux meubles du même emplacement sont interchangeables (« Remplacer »). */
export type FurnitureSlot = 'sofa' | 'armchair' | 'coffee_table' | 'media' | 'dining_table' | 'chair' | 'plant' | 'bed';

/** Meuble généré dans le code (src/three/proceduralFurniture.ts), sans fichier ni licence tierce. */
export interface ProceduralFurniture {
  kind: 'sofa' | 'table' | 'media';
  width: number;
  depth: number;
  height: number;
  legs?: 'steel' | 'turned' | 'wood';
}

export interface FurnitureDef {
  id: string;
  name: string;
  category: 'seating' | 'table' | 'bed' | 'storage' | 'lighting' | 'plant' | 'decor';
  slot?: FurnitureSlot;
  /** Style principal (id d'un style de presets.json → furnitureStyles). */
  style?: string;
  procedural?: ProceduralFurniture;
  /** Vignette (public/models/furniture/thumbs/). */
  thumb?: string;
  triangles?: number;
  /** Rotation (degrés) à appliquer si le modèle ne regarde pas vers +Z (Three.js). */
  fileRotation?: number;
  source?: AssetSource;
  /** Produit réel servant de référence de cotes et de style (ex. IKEA). Ce n'est pas le modèle 3D. */
  refName?: string;
  refUrl?: string;
  /** Nom du fichier .glb (public/models/furniture/) — null tant que le modèle est factice. */
  file: string | null;
  /** Dimensions en mètres [largeur, hauteur, profondeur]. */
  dimensions: [number, number, number];
  variants: FurnitureVariant[];
  defaultVariant: string;
  brand: string;
  price: number | null;
  currency: 'EUR';
  /** Lien d'affiliation (monétisation). Absent = pas de lien « Voir le produit ». */
  affiliateUrl?: string;
  affiliateProgram?: string;
  styles: string[];
}

export interface FurnitureCatalog {
  version: number;
  items: FurnitureDef[];
}

export interface Preset {
  id: string;
  name: string;
  tagline: string;
  /** Couleur d'accent affichée sur la pastille. */
  swatch: string[];
  /** Les ambiances ne touchent QUE l'intérieur (murs, sols, meubles) : la façade et le toit restent ceux du bien. */
  wall: { materialId: string; color?: string };
  floor: { materialId: string };
  /** Ignoré par le viewer depuis la v2 (gardé pour compatibilité). */
  roof?: { materialId: string };
  /** Variante de meuble imposée par id de meuble. */
  furnitureVariants: Record<string, string>;
  plants: boolean;
  lighting: { sun: number; sunColor: string; ambient: number; sky: string };
}

/** Style de mobilier : pour chaque emplacement, le meuble à poser (« Remeubler » dans ce style). */
export interface FurnitureStyle {
  id: string;
  name: string;
  tagline: string;
  swatch: string[];
  slots: Partial<Record<FurnitureSlot, string>>;
}

export interface PresetFile {
  version: number;
  defaultPresetId: string;
  presets: Preset[];
  defaultFurnitureStyle?: string;
  furnitureStyles?: FurnitureStyle[];
}

/** Aménagement d'origine d'un bien (public/data/layouts/<id>.json), en coordonnées du plan (Blender, mètres). */
export interface LayoutItem {
  /** Identifiant stable de l'emplacement (sauvegarde des modifications). */
  uid: string;
  slot: FurnitureSlot;
  /** Libellé affiché (« Chaise 2 »). */
  label: string;
  level: number;
  /** [x, y] du plan : X droite, Y vers le fond. */
  at: [number, number];
  /** Rotation en degrés autour de Z (sens trigonométrique, comme dans Blender). 0 = face avant vers -Y. */
  rot: number;
  /** Pourquoi ce meuble est là (une ligne, pour la relecture humaine). */
  why?: string;
}

export interface Layout {
  version: number;
  property: string;
  zone: string;
  defaultStyle: string;
  items: LayoutItem[];
}

export interface RoomInfo {
  id: string;
  name: string;
  area: number;
  /** Volume en m³ (surface × hauteur sous plafond). */
  volume: number;
}

export interface LevelInfo {
  index: number;
  name: string;
  ceilingHeight: number;
  area: number;
  rooms: RoomInfo[];
}

export interface Agent {
  id: string;
  name: string;
  agency: string;
  network?: string;
  sector: string;
  phone?: string | null;
}

export interface Property {
  id: string;
  /** 'demo' = maison témoin procédurale ; 'ready' = vrai .glb ; 'soon' = à modéliser. */
  status: 'demo' | 'ready' | 'soon';
  title: string;
  reference: string;
  city: string;
  postalCode: string;
  sector: string;
  agentId: string;
  price: number | null;
  currency: 'EUR';
  livingArea: number;
  landArea: number | null;
  rooms: number;
  bedrooms: number;
  bathrooms: number;
  builtYear?: number;
  energyClass?: string;
  sourceUrl?: string;
  summary: string;
  /** Chemin du .glb relatif à public/models/ — null = maison témoin procédurale. */
  model: string | null;
  /** Aspect réel du bien (ids de public/data/materials.json), appliqué au chargement. */
  look?: {
    facade?: string; facadeColor?: string; roof?: string; wall?: string; wallColor?: string; floor?: string;
    /** Sol réel propre à un niveau, ex. { "1": "floor-laminate-light" } (stratifié à l'étage). */
    floorByLevel?: Record<string, string>;
  };
  /** Vignette (relative à public/) générée par `npm run house -- … --preview`. */
  thumbnail?: string;
  /** 'approx' = modèle reconstitué sans plan coté (à recaler). */
  modelConfidence?: 'approx' | 'plan';
  /** Lieu et orientation, pour le soleil réel : northDeg = angle du nord dans le repère du plan (depuis +Y, sens trigo). */
  site?: { lat: number; lon: number; northDeg: number; note?: string };
  levels: LevelInfo[];
}

export interface PropertyFile {
  version: number;
  agents: Agent[];
  properties: Property[];
}

export interface AppData {
  materials: MaterialBank;
  furniture: FurnitureCatalog;
  /** Aménagements par bien (chargés à la demande). */
  layouts?: Record<string, Layout | null>;
  presets: PresetFile;
  properties: PropertyFile;
}
