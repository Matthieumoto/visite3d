/**
 * Quels meubles dessiner. À pied, ceux de l'autre étage ne se voient que depuis l'escalier. Et par les fenêtres d'une
 * maison fermée, on ne distingue de loin que les grandes choses : dessiner les autres ne ferait que ralentir la vue.
 */
import type { Box3, Object3D, Vector3 } from 'three';

/** Ce qu'il faut savoir d'un meuble posé (voir PlacedItem). */
export interface Seen {
  item: { level: number };
  node: Object3D;
  /** Demi-emprise au sol [x, z] et hauteur, en mètres. */
  half: readonly [number, number];
  height: number;
}

export interface Sight {
  /** Étages dont les meubles peuvent se voir ; null : tous. */
  levels: ReadonlySet<number> | null;
  /** Emprise de la maison, si on la regarde de dehors et fermée ; null sinon. */
  closed: Box3 | null;
  eye: Vector3;
  /** Derrière une vitre, on ne dessine plus un objet dont la taille tient ce nombre de fois dans la distance. */
  finest: number;
}

export function canBeSeen({ item, node, half, height }: Seen, { levels, closed, eye, finest }: Sight): boolean {
  if (levels && !levels.has(item.level)) return false;
  const { x, y, z } = node.position;
  const inside = closed && x >= closed.min.x && x <= closed.max.x && z >= closed.min.z && z <= closed.max.z;
  if (!inside) return true;
  return Math.max(2 * half[0], 2 * half[1], height) * finest >= Math.hypot(eye.x - x, eye.y - y, eye.z - z);
}
