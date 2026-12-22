/** Ce que le viewer échange avec l'interface. */
import type { MaterialTarget, Point2 } from '../types';
import type { Arrival } from './furniture/arrival';

export type NavMode = 'orbit' | 'walk';
export type ViewMode = 'model' | 'exploded' | 'plan';

/** Surface touchée : un mur ou un sol désigne sa pièce, une porte ou la façade se peint pour toute la maison. */
export interface Touched {
  target: MaterialTarget;
  room: string | null;
  level: number;
}

export interface ViewerEvents {
  onSelectFurniture?: (uid: string | null) => void;
  onSelectSurface?: (surface: Touched | null) => void;
  /** L'aménagement a changé (retrait, ajout, déplacement, couleur…). */
  onLayoutChange?: () => void;
  /** Le réseau est lent : où en est l'arrivée des meubles ; null quand tout est là. */
  onArrival?: (arrival: Arrival | null) => void;
  onModeChange?: (mode: NavMode) => void;
  /** Visite à pied : étage et pièce où l'on se trouve ; pas de pièce une fois dehors. */
  onRoomChange?: (level: number, room: string | null) => void;
  /** Porte à portée de main pendant la visite ; null s'il n'y en a pas. */
  onDoorNear?: (door: { open: boolean } | null) => void;
}

export interface ViewerOptions {
  /** Vitrine de l'accueil : on fait tourner la maison, on ne touche à rien, et la page défile par-dessus. */
  showcase?: boolean;
}

export interface UiInset {
  left?: number;
  right?: number;
  bottom?: number;
}

/** Où se tient le visiteur, dans le plan. */
export interface Place {
  level: number;
  at: Point2;
  /** Direction du regard (rad), 0 = vers le fond, sens trigonométrique. */
  yaw: number;
}
