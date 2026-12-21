/** Types partagés de la marche à pied. Repère Three.js : mètres, Y vers le haut, angles en radians autour de Y. */

/** Boîte orientée posée dans le monde : meuble, ou battant de porte fermé. */
export interface Obstacle {
  /** Centre. */
  x: number;
  z: number;
  /** Demi-tailles dans le repère de la boîte, avant rotation. */
  halfX: number;
  halfZ: number;
  /** Même sens que `rotation.y` de Three.js. */
  rot: number;
  minY: number;
  maxY: number;
}

/** Ce que veut le joueur : -1..1 sur chaque axe (clavier ou joystick). */
export interface WalkInput {
  forward: number;
  strafe: number;
  run?: boolean;
}

/** Le joueur vu par les portes. `WalkController.player` fournit cet objet tout prêt. */
export interface DoorPlayer {
  /** Pieds. */
  x: number;
  y: number;
  z: number;
  /**
   * Vitesse VOULUE (m/s), pas la vitesse réelle : un joueur arrêté par une porte fermée veut toujours avancer.
   * Absente ou nulle = immobile, la porte ne s'ouvre pas toute seule.
   */
  vx?: number;
  vz?: number;
  /** Regard (rotation.y de la caméra). Donné, `nearest` désigne la porte que le joueur regarde. */
  yaw?: number;
  /** Ce point est-il en vue, sans mur entre les deux ? Absent : on suppose que oui. */
  sees?: (x: number, z: number) => boolean;
}

export type DoorState = 'closed' | 'opening' | 'open' | 'closing';
