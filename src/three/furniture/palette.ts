/**
 * Quelle matière mettre sur chaque maillage d'un meuble : celle du site (partagée par toute la maison), celle du fichier,
 * ou une copie teintée. Une seule copie par matière et par couleur, quel que soit le nombre de meubles.
 */
import type { Material, MeshStandardMaterial } from 'three';
import { parseLibName } from '../render/libMaterials';

/** Matière commune du site, dans la couleur voulue. null si elle n'existe pas. À ne jamais modifier ni libérer. */
export type LibMaterial = (name: string, color?: string) => Material | null;

export interface Paint {
  readonly material: Material;
  /** Vrai si la matière est à nous ; faux si elle est partagée avec le reste de la maison. */
  readonly own: boolean;
}

/** Matière qui prend la couleur du coloris choisi. */
export const isTint = (material: Material): boolean => /^tint/i.test(material.name);

const colorOf = (material: Material): string => `#${(material as MeshStandardMaterial).color?.getHexString() ?? ''}`;

export class Palette {
  private readonly tinted = new Map<string, Material>();

  constructor(private readonly library?: LibMaterial) {}

  /** Matière à montrer à la place de `source` (celle du fichier) pour un coloris donné. `common` : chercher d'abord chez le site. */
  pick(source: Material, color?: string, common = true): Paint {
    const lib = common ? parseLibName(source.name) : null;
    const shared = lib && this.library?.(lib.name, lib.tint ? color : undefined);
    if (shared) return { material: shared, own: false };
    if (!color || !isTint(source) || colorOf(source) === color.toLowerCase()) return { material: source, own: true };
    const key = `${source.uuid}|${color.toLowerCase()}`;
    const known = this.tinted.get(key);
    if (known) return { material: known, own: true };
    const copy = source.clone();
    (copy as MeshStandardMaterial).color.set(color);
    this.tinted.set(key, copy);
    return { material: copy, own: true };
  }

  /** Copies teintées créées jusqu'ici. */
  get copies(): Material[] {
    return [...this.tinted.values()];
  }
}
