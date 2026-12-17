/** Types partagés entre les fichiers JSON de public/data/ et le code. */

export type MaterialTarget = 'wall' | 'floor' | 'roof';

export type ProceduralKind =
  | 'plain'
  | 'roughcast'
  | 'parquet'
  | 'tiles'
  | 'granite'
  | 'roof-tiles'
  | 'metal'
  | 'concrete';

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

export interface FurnitureDef {
  id: string;
  name: string;
  category: 'seating' | 'table' | 'bed' | 'storage' | 'lighting' | 'plant' | 'decor';
  /** Nom du fichier .glb (public/models/furniture/) — null tant que le modèle est factice. */
  file: string | null;
  /** Dimensions en mètres [largeur, hauteur, profondeur]. */
  dimensions: [number, number, number];
  variants: FurnitureVariant[];
  defaultVariant: string;
  brand: string;
  price: number | null;
  currency: 'EUR';
  /** Lien d'affiliation (monétisation). Exemple factice pour le MVP. */
  affiliateUrl: string;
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
  wall: { materialId: string; color?: string };
  floor: { materialId: string };
  roof: { materialId: string };
  /** Variante de meuble imposée par id de meuble. */
  furnitureVariants: Record<string, string>;
  plants: boolean;
  lighting: { sun: number; sunColor: string; ambient: number; sky: string };
}

export interface PresetFile {
  version: number;
  defaultPresetId: string;
  presets: Preset[];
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
  presets: PresetFile;
  properties: PropertyFile;
}
