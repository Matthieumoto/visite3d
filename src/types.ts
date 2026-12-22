/** Types partagés entre les fichiers JSON de public/data/ et le code. */

/** Grandes surfaces. wall = murs intérieurs, facade = faces extérieures des murs (matériau `facade*` dans le .glb). */
export type SurfaceTarget = 'wall' | 'facade' | 'floor' | 'roof';
/** Boiseries et fermetures, d'une seule teinte dans toute la maison. door = portes intérieures et plinthes. */
export type WoodworkTarget = 'door' | 'front_door' | 'garage_door' | 'shutter' | 'frame' | 'stairs';
export type MaterialTarget = SurfaceTarget | WoodworkTarget;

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
  /** `woodwork` : matière proposée pour toutes les boiseries. */
  target: SurfaceTarget | 'woodwork';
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
  /** Taille réelle (en mètres) couverte par une répétition de texture : côté, ou [largeur, hauteur]. */
  tileSizeM?: number | [number, number];
  /** La carte porte ses propres couleurs (carreaux de ciment, photo) : pas de teinte au choix. */
  fixedColor?: true;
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

/**
 * Emplacement fonctionnel : deux meubles du même emplacement sont interchangeables (« Remplacer »).
 * Les styles de mobilier (presets.json → furnitureStyles) n'en couvrent qu'une partie.
 */
export type FurnitureSlot =
  | 'sofa' | 'armchair' | 'coffee_table' | 'side_table' | 'media' | 'dining_table' | 'chair' | 'stool' | 'plant'
  | 'bed' | 'nightstand' | 'wardrobe' | 'dresser' | 'desk' | 'desk_chair' | 'shelf' | 'sideboard' | 'console' | 'bench'
  | 'kitchen_base' | 'kitchen_wall' | 'kitchen_tall' | 'appliance' | 'worktop_decor'
  | 'toilet' | 'washbasin' | 'shower' | 'bathtub' | 'bath_accessory'
  | 'rug' | 'curtain' | 'cushion' | 'throw'
  | 'lamp_floor' | 'lamp_table' | 'lamp_ceiling' | 'lamp_wall'
  | 'wall_art' | 'mirror' | 'decor' | 'toy' | 'utility' | 'radiator'
  | 'outdoor_table' | 'outdoor_seat' | 'tree' | 'hedge' | 'outdoor_decor';

/**
 * Comment un objet tient : posé au sol, à plat (tapis), au mur, au plafond, ou posé sur un autre meuble.
 * Seuls les objets `floor` gênent le passage et ne peuvent pas se chevaucher.
 */
export type Mount = 'floor' | 'rug' | 'wall' | 'ceiling' | 'surface';

/** Familles du catalogue (onglets du panneau « Meubles »). */
export type FurnitureCategory =
  | 'seating' | 'table' | 'bed' | 'storage' | 'kitchen' | 'bathroom' | 'textile' | 'lighting' | 'plant' | 'decor' | 'utility' | 'outdoor';

/** Lumière portée par un luminaire, dans le repère du meuble (mètres, Y vers le haut, avant = +Z). */
export interface FurnitureLight {
  at: [number, number, number];
  color: string;
  /** Intensité (candela) d'une PointLight Three.js. */
  intensity: number;
  /** Portée en mètres. */
  distance: number;
}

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
  category: FurnitureCategory;
  slot?: FurnitureSlot;
  /** Comment l'objet se pose (défaut : `floor`). */
  mount?: Mount;
  /** Hauteur du bas de l'objet au-dessus du sol, en mètres (`wall`, `surface` sans support). `ceiling` se cale au plafond. */
  mountHeight?: number;
  /** Hauteurs (m) des plateaux où l'on peut poser un objet `surface`. */
  surfaces?: number[];
  /** Ce qui gêne vraiment au sol, quand le haut déborde (parasol, arbre, pergola) : [x, y, largeur, profondeur] dans le repère du meuble. */
  feet?: [number, number, number, number][];
  /** Luminaire : lumière allumée le soir. */
  light?: FurnitureLight;
  /** Mots-clés de recherche en plus du nom (français, minuscules). */
  tags?: string[];
  /** Caché du catalogue (ancien meuble gardé pour compatibilité). */
  hidden?: boolean;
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
  /** Matière de la partie recolorable (clé de lib-materials.json). Absente = une seule couleur. */
  tint?: string;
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

/** Genre de pièce, lu dans son nom (src/layout/catalog.ts, `roomKindOf`). */
export type RoomKind =
  | 'sejour' | 'cuisine' | 'chambre' | 'salle-de-bains' | 'wc' | 'entree' | 'bureau' | 'garage' | 'rangement' | 'exterieur';

/** Une valeur pour tous, ou une liste : chaque pièce ou meuble de la même sorte prend la suivante, en boucle. */
export type Cycle<T> = T | T[];

/** Teinte (#rrggbb) des meubles et des tissus, par sorte. */
export type SlotColors = Partial<Record<FurnitureSlot, Cycle<string>>>;

/** Décor d'une pièce : murs, sol, et couleurs de ce qu'on y pose. */
export interface RoomDecor extends RoomFinish {
  colors?: SlotColors;
}

/**
 * Ambiance : une décoration complète, décrite par genre de pièce et par sorte de meuble. Elle vaut donc pour n'importe
 * quelle maison. La façade, le toit et les volets ne changent jamais : ce sont ceux du bien.
 */
export interface Ambiance {
  id: string;
  name: string;
  tagline: string;
  /** Teintes montrées sous l'image. */
  swatch: string[];
  /** Style de mobilier (id de furnitureStyles). */
  style: string;
  /** Teinte des bois (meubles). */
  wood: string;
  /** Décor de chaque genre de pièce. `autre` : le fond commun, sauf pour le garage. */
  rooms: Partial<Record<RoomKind | 'autre', Cycle<RoomDecor>>>;
  /** Portes intérieures et escalier. */
  woodwork?: Partial<Record<'door' | 'stairs', SurfaceFinish>>;
  /** Couleurs quand la pièce n'en dit rien. */
  colors: SlotColors;
  light: { sun: number; sunColor: string; ambient: number };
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
  ambiances: Ambiance[];
  defaultFurnitureStyle?: string;
  furnitureStyles?: FurnitureStyle[];
}

/** Aménagement d'origine d'un bien (public/data/layouts/<id>.json), en coordonnées du plan (Blender, mètres). */
export interface LayoutItem {
  /** Identifiant stable de l'emplacement (sauvegarde des modifications). */
  uid: string;
  slot: FurnitureSlot;
  /** Modèle imposé (id du catalogue). Absent = choisi par le style de mobilier selon `slot`. */
  model?: string;
  /** Coloris de départ (id de variante). Absent = coloris par défaut du modèle. */
  variant?: string;
  /** Libellé affiché (« Chaise 2 »). */
  label: string;
  level: number;
  /** [x, y] du plan : X droite, Y vers le fond. */
  at: [number, number];
  /** Rotation en degrés autour de Z (sens trigonométrique, comme dans Blender). 0 = face avant vers -Y. */
  rot: number;
  /** Hauteur du bas de l'objet au-dessus du sol du niveau (m). Absent = 0, `mountHeight` ou plafond selon la pose. */
  z?: number;
  /** Équipement fixe du bien (évier, WC, douche, placard, convecteur) : reste en place quand on vide le logement. */
  fixed?: boolean;
  /** Pourquoi ce meuble est là (une ligne, pour la relecture humaine). */
  why?: string;
}

export interface Layout {
  version: number;
  property: string;
  zone: string;
  defaultStyle: string;
  items: LayoutItem[];
  /** Peinture et sol d'origine par pièce (clé = id de pièce du plan). */
  finishes?: Record<string, RoomFinish>;
}

/** Finitions d'une pièce : ids de materials.json, couleur libre pour les murs peints. */
export interface RoomFinish {
  wall?: { materialId?: string; color?: string };
  floor?: SurfaceFinish;
}

/** Matière et teinte d'une partie de la maison. */
export interface SurfaceFinish {
  materialId: string;
  color?: string;
}

/** Façade, toit, volets, portes… : tout ce qui ne dépend pas d'une pièce. */
export type HouseTarget = Exclude<MaterialTarget, 'wall' | 'floor'>;
export type HouseFinishes = Partial<Record<HouseTarget, SurfaceFinish>>;

/** Modification d'un meuble d'origine (clé = uid de l'emplacement). */
export interface ItemOverride {
  removed?: true;
  model?: string;
  /** Coloris du catalogue (son id) ou couleur libre (#rrggbb). */
  variant?: string;
  at?: [number, number];
  rot?: number;
  z?: number;
}

/** Meuble ajouté par l'utilisateur depuis le catalogue. */
export interface AddedItem {
  uid: string;
  model: string;
  level: number;
  at: [number, number];
  rot: number;
  z?: number;
  variant?: string;
}

/** Aménagement de l'utilisateur : ce qui change par rapport au fichier d'origine. Sauvegardé, partagé, annulable. */
export interface LayoutStateV2 {
  version: 2;
  style: string;
  /** Ambiance choisie. Absente : la maison telle qu'elle est. */
  ambiance?: string;
  /** Logement vidé : les meubles d'origine sont masqués (les ajouts restent). */
  emptied: boolean;
  overrides: Record<string, ItemOverride>;
  added: AddedItem[];
  finishes: Record<string, RoomFinish>;
  /** Façade, toit, portes, volets… choisis par le visiteur. */
  house?: HouseFinishes;
}

/* ---------------------------------------------------------------- plan du bien (public/data/plans/<id>.json) */

/** Point du plan [x, y] : X droite, Y vers le fond, mètres. Three.js : x = x, z = -y. */
export type Point2 = [number, number];

/** Ouverture dans un mur. `at` = milieu sur l'axe du mur, `dir` = direction unitaire du mur. */
export interface PlanOpening {
  name: string;
  type: 'door' | 'window' | 'garage' | 'arch';
  at: Point2;
  dir: Point2;
  width: number;
  /** Bas de l'ouverture au-dessus du sol (m). */
  sill: number;
  height: number;
  /** Épaisseur du mur traversé (m). */
  thickness: number;
  /** Angle d'ouverture du battant (degrés, sens trigo, signe = côté). Portes seulement. */
  open?: number;
  /** 2 = porte double. */
  leaves?: number;
  glazed?: boolean;
}

/** Mur droit, donné par son axe. */
export interface PlanWall {
  name: string;
  from: Point2;
  to: Point2;
  thickness: number;
  exterior?: boolean;
  openings: PlanOpening[];
}

export interface PlanRoom {
  id: string;
  name: string;
  habitable?: boolean;
  /** Contour intérieur (nu des murs). */
  polygon: Point2[];
}

export interface PlanLevel {
  index: number;
  name: string;
  /** Altitude du sol fini (m). */
  z: number;
  /** Hauteur sous plafond (m). */
  height: number;
  footprint: Point2[];
  walls: PlanWall[];
  rooms: PlanRoom[];
  railings: { name: string; from: Point2; to: Point2 }[];
  stairs: { name: string; outer: Point2[]; walkline: Point2[] }[];
  /** Trémies : trous dans le plancher de ce niveau. */
  stairwells: Point2[][];
}

/** Terrasse ou allée. */
export interface YardArea {
  name: string;
  polygon: Point2[];
  /** Hauteur du dessus. */
  top: number;
  /** Pente le long de Y : [y0, hauteur en y0, y1, hauteur en y1]. */
  slope?: [number, number, number, number];
}

/** Terrain autour de la maison. Hauteurs par rapport au sol du rez-de-chaussée (m). */
export interface PlanYard {
  /** Parcelle : [x0, y0, x1, y1]. */
  rect: [number, number, number, number];
  /** Hauteur de la pelouse. */
  ground: number;
  areas: YardArea[];
}

export interface PlanData {
  version: number;
  id: string;
  /** Point de départ de la visite ; yaw 0 = regard vers le fond (+Y). */
  spawn: { at: Point2; yaw: number };
  levels: PlanLevel[];
  yard?: PlanYard;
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
    /** Boiseries et fermetures réelles (portes, volets, porte de garage…). */
    woodwork?: Partial<Record<WoodworkTarget, SurfaceFinish>>;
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
