/**
 * Convention de nommage Blender -> Three.js (voir docs/CONVENTIONS.md).
 * Tout le viewer se base sur ces noms : ne pas les changer sans mettre la doc à jour.
 */
import type { Object3D } from 'three';

export type NodeKind =
  | 'level'
  | 'wall'
  | 'floor'
  | 'ceiling'
  | 'roof'
  | 'door'
  | 'window'
  | 'stairs'
  | 'railing'
  /** Meuble posé par le site (FurnitureManager), jamais dans le fichier de la maison. */
  | 'furniture'
  | 'terrain'
  | 'spawn'
  | 'other';

const PREFIXES: [RegExp, NodeKind][] = [
  [/^level_-?\d+$/i, 'level'],
  [/^wall_/i, 'wall'],
  [/^floor_/i, 'floor'],
  [/^ceiling_/i, 'ceiling'],
  [/^roof_/i, 'roof'],
  [/^door_/i, 'door'],
  [/^window_/i, 'window'],
  [/^stairs_/i, 'stairs'],
  [/^railing_/i, 'railing'],
  [/^furniture_/i, 'furniture'],
  [/^terrain_/i, 'terrain'],
  [/^spawn_/i, 'spawn'],
];

export function kindOf(name: string): NodeKind {
  for (const [re, kind] of PREFIXES) if (re.test(name)) return kind;
  return 'other';
}

export function levelIndexOf(name: string): number | null {
  const m = /^level_(-?\d+)$/i.exec(name);
  return m ? Number(m[1]) : null;
}

/** Type de l'objet le plus proche (en remontant la hiérarchie) qui porte un préfixe connu. */
export function resolveKind(obj: Object3D): NodeKind {
  let o: Object3D | null = obj;
  while (o) {
    const k = kindOf(o.name);
    if (k !== 'other' && k !== 'level') return k;
    o = o.parent;
  }
  return 'other';
}

/** Index de niveau d'un objet (ancêtre `level_N`), ou null. */
export function levelOf(obj: Object3D): number | null {
  let o: Object3D | null = obj;
  while (o) {
    const idx = levelIndexOf(o.name);
    if (idx !== null) return idx;
    o = o.parent;
  }
  return null;
}

/** Meuble auquel appartient un objet cliqué. */
export function furnitureRoot(obj: Object3D): Object3D | null {
  for (let o: Object3D | null = obj; o; o = o.parent) if (kindOf(o.name) === 'furniture') return o;
  return null;
}
