/** Réglages de la marche à pied, au même endroit pour tout le dossier (mètres, secondes, mètres par seconde). */

/** Rayon du joueur : distance minimale entre l'axe du corps et un mur. */
export const PLAYER_RADIUS = 0.25;
/** Le corps cogne entre ces deux hauteurs au-dessus des pieds. Dessous : les marches. Dessus : les linteaux. */
export const BODY_LOW = 0.4;
export const BODY_HIGH = 1.7;

/** Demi-largeur du pied : assez pour enjamber la fente de 5 cm en haut de l'escalier. */
export const FOOT_RADIUS = 0.12;
/** Marche franchissable vers le haut. */
export const STEP_UP = 0.25;
/** Descente franchissable. Au-delà c'est du vide : on est retenu au bord. */
export const STEP_DOWN = 0.3;
/** Hauteur libre nécessaire au-dessus des pieds. */
export const HEADROOM = 1.7;
/** Une face compte comme sol si sa normale est assez verticale (0,7 ≈ pente de 45°). */
export const MIN_GROUND_NORMAL_Y = 0.7;

export const EYE_HEIGHT = 1.62;
export const WALK_SPEED = 1.9;
export const RUN_SPEED = 3.4;

/** Un meuble plus bas que ça (tapis, paillasson) ne gêne pas. */
export const OBSTACLE_MIN_HEIGHT = 0.1;
