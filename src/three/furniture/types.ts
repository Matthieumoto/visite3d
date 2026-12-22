/** Ce que le gestionnaire de meubles échange avec le viewer et l'interface. */
import type { Group, Material, MeshStandardMaterial, Object3D } from 'three';
import type { StorageLike } from '../../layout/storage';
import type { FurnitureDef, FurnitureVariant, LayoutItem } from '../../types';
import type { Arrival } from './arrival';
import type { LoadModel } from './models';

export type { Spot, Wish } from '../../layout/spot';
export type { Arrival, Standpoint } from './arrival';

/** Un meuble chargé et posé dans la scène. Le même objet sert tant que son modèle ne change pas. */
export interface PlacedItem {
  readonly uid: string;
  /** Emplacement du fichier d'origine, ou son équivalent pour un ajout. */
  readonly item: LayoutItem;
  readonly def: FurnitureDef;
  /** `added` : posé par l'utilisateur, il disparaît quand on le retire. */
  readonly origin: 'layout' | 'added';
  /** Pivot au pied de l'objet, au centre de l'emprise ; nommé `furniture_<id>` (convention). */
  readonly node: Group;
  /** Demi-emprise [x, z] avant rotation, et hauteur, en mètres. */
  half: [number, number];
  readonly height: number;
  /** Coloris affiché. */
  variant: FurnitureVariant | null;
  /** Matières propres aux meubles, partagées entre exemplaires : les lire, ne pas les modifier. Les matières du site n'y sont pas. */
  materials: MeshStandardMaterial[];
  tintMaterials: MeshStandardMaterial[];
}

export interface FurnitureHost {
  /** Groupe `level_N` de la maison. */
  levelGroup(index: number): Object3D | null;
  /** Hauteur du dessus du sol du niveau, dans le repère du groupe `level_N`. */
  floorLocalY(index: number): number;
  /** Quelque chose a changé. Une seule fois par action, jamais pendant un geste. */
  onChange(): void;
  /** Matière commune du site (« lib_ », « tint_ »). Partagée : elle n'est jamais modifiée ni libérée ici. */
  libMaterial?(name: string, color?: string): Material | null;
  /** Attend les images de ces matières communes : un meuble ne se montre qu'habillé. */
  dress?(names: readonly string[]): Promise<void>;
  /** Le chargement dure : où en est l'emménagement ; null quand tout est là. Jamais appelé sur un bon réseau. */
  onArrival?(arrival: Arrival | null): void;
  /** Appelé chaque fois qu'un meuble visible vient d'être posé, y compris pendant un glisser. */
  decorate?(placed: PlacedItem): void;
  /** Portes fermées : un objet tiré à la main ne passe pas au travers. */
  shutDoors?(): ReadonlySet<string> | undefined;
  /** Hauteur sous plafond (m). Absente : celle du plan. */
  ceilingHeight?(index: number): number;
}

/** Réglages des tests : chargement et stockage de remplacement. */
export interface FurnitureOptions {
  loadModel?: LoadModel;
  /** null = rien n'est enregistré. */
  storage?: StorageLike | null;
}

export interface FurnitureWarning {
  /** `model` : fichier 3D illisible. `data` : aménagement ou sauvegarde incomplets. `storage` : rien n'est enregistré en ce moment. */
  kind: 'model' | 'storage' | 'data';
  message: string;
}

export interface ObstacleOptions {
  /** Seulement ce qui reste quand les meubles sont cachés : équipements, placards, arbres et haies. */
  fixedOnly?: boolean;
}

/** Boîte orientée dans le monde (mètres, radians), pour la visite à pied (voir walk/types.ts). */
export interface FurnitureObstacle {
  x: number;
  z: number;
  halfX: number;
  halfZ: number;
  rot: number;
  minY: number;
  maxY: number;
}
