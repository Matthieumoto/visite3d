/** Reprendre la marche là où on l'a laissée : `HouseViewer`, lui, repart toujours de l'entrée. */
import type { HouseViewer } from '../../three/HouseViewer';

/** Ce qu'il faut du viewer. */
export type Walkable = Pick<HouseViewer, 'feet' | 'place' | 'getMode' | 'setMode' | 'goTo' | 'teleport'>;

export interface Whereabouts {
  /** Pièce choisie vue d'en haut : elle passe avant. */
  readonly room: string | null;
  /** Le visiteur a déjà marché dans cette maison. */
  readonly hasWalked: boolean;
}

/**
 * Passe à pied. La place et le regard se lisent au retour, pas au départ : vus d'en haut ils ne bougent pas, et la touche
 * Échap quitte la marche sans passer par le bouton.
 */
export function walkBack(viewer: Walkable, { room, hasWalked }: Whereabouts): void {
  if (viewer.getMode() === 'walk') return;
  // Copie : `feet` est l'objet du marcheur, que `setMode` ramène à l'entrée.
  const { x, y, z } = viewer.feet;
  const { yaw, pitch } = viewer.place;
  viewer.setMode('walk');
  if (room) viewer.goTo(room);
  else if (hasWalked) viewer.teleport(x, y, z, yaw, pitch);
}
