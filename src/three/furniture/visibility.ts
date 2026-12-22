/**
 * Quels meubles dessiner. À pied, ceux de l'autre étage ne se voient que depuis l'escalier. Et par les fenêtres d'une
 * maison fermée, on ne distingue de loin que les grandes choses : dessiner les autres ne ferait que ralentir la vue.
 */
import type { Box3, Object3D, Vector3 } from 'three';
import { pointInPolygon } from '../../layout/geometry';
import type { PlanData } from '../../types';

/** Ce qu'il faut savoir d'un meuble posé (voir PlacedItem). */
export interface Seen {
  item: { level: number };
  node: Object3D;
  /** Demi-emprise au sol [x, z] et hauteur, en mètres. */
  half: readonly [number, number];
  height: number;
}

/** Dit si un endroit (x, z de la scène) est entre les murs d'un étage. */
export type Indoors = (level: number, x: number, z: number) => boolean;

export interface Sight {
  /** Étages dont les meubles peuvent se voir ; null : tous. */
  levels: ReadonlySet<number> | null;
  /** Donné seulement si on regarde la maison de dehors et fermée. */
  indoors: Indoors | null;
  eye: Vector3;
  /** Derrière une vitre, on ne dessine plus un objet dont la taille tient ce nombre de fois dans la distance. */
  finest: number;
}

/** Les murs du plan ; sans plan, le rectangle de la maison. */
export function indoorsOf(plan: PlanData | null, { min, max }: Box3): Indoors {
  const walls = new Map(plan?.levels.map((l) => [l.index, l.footprint]));
  return (level, x, z) => {
    const footprint = walls.get(level);
    return footprint ? pointInPolygon([x, -z], footprint) : x >= min.x && x <= max.x && z >= min.z && z <= max.z;
  };
}

export function canBeSeen({ item, node, half, height }: Seen, { levels, indoors, eye, finest }: Sight): boolean {
  if (levels && !levels.has(item.level)) return false;
  const { x, y, z } = node.position;
  if (!indoors?.(item.level, x, z)) return true;
  return Math.max(2 * half[0], 2 * half[1], height) * finest >= Math.hypot(eye.x - x, eye.y - y, eye.z - z);
}
