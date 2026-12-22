/**
 * D'où sont prises les photos de la maison vm3562 (scripts/shoot-home.mjs). Points en mètres sur le plan : x vers la
 * droite, y vers le jardin. `at` : l'appareil. `to` : ce qu'il vise. `h` : sa hauteur. `hour` : heure d'été, pour choisir
 * le soleil (la rue est à l'ouest : soleil du soir ; le jardin est à l'est : soleil du matin).
 */

/** Étage montré vu de dessus, et marge autour (la même que le dessin du plan : PLAN_MARGIN dans PlanDrawing.tsx). */
export const TOP_VIEW = { level: 1, margin: 0.4 };

export const VIEWS = {
  /** Taille de l'écran pendant la photo ; `save` : largeur enregistrée. */
  size: {
    room: { width: 1600, height: 1000, save: 1400 },
    living: { width: 2200, height: 1375, save: 2000 },
    bedroom: { width: 1600, height: 1200, save: 1400 },
    tile: { width: 1280, height: 800, save: 640 },
    night: { width: 2200, height: 1375 },
  },
  rooms: {
    sejour: { level: 0, at: [-1.75, -3.4], to: [-3.35, 2.4], wide: true },
    cuisine: { level: 0, at: [2.15, 0.95], to: [-1.0, 3.1], hour: 9 },
    entree: { level: 0, at: [-0.25, -3.35], to: [0.75, 0], fov: 62 },
    wc: { level: 0, at: [0.9, -2.98], to: [2.4, -3.36], fov: 70, h: 1.25 },
    garage: { level: 0, at: [4.1, 2.9], to: [4.55, -4.5], fov: 60 },
    ch1: { level: 1, at: [-2.75, 0.2], to: [-3.95, 3.3], fov: 60 },
    ch2: { level: 1, at: [-1.05, 0.95], to: [1.7, 3.3], hour: 8.5 },
    ch3: { level: 1, at: [4.3, 1.25], to: [4.75, 3.4], hour: 8.5, fov: 78 },
    ch4: { level: 1, at: [-2.05, -3.1], to: [-3.75, -1.3], fov: 72 },
    ch5: { level: 1, at: [4.1, -2.1], to: [5.1, -5.1], fov: 60 },
    sdb: { level: 1, at: [0.75, -2.36], to: [0.3, -3.75], fov: 82, drop: 0.14 },
    sdb2: { level: 1, at: [4.5, -1.5], to: [5.3, 0], fov: 66 },
    palier: { level: 1, at: [-1.6, 0.3], to: [2.6, -1.35], fov: 60 },
    rangement_etage: { level: 1, at: [2.05, -2.4], to: [2.1, -3.75], fov: 70 },
  },
  /** Le séjour vide puis meublé, même cadrage. */
  living: { level: 0, at: [-3.0, 3.6], to: [-2.85, -3], fov: 60 },
  /** La chambre des parents dans chaque ambiance. */
  bedroom: { level: 1, at: [-2.75, 0.2], to: [-3.9, 3.3], fov: 62 },
  /** Vignettes de l'éditeur : le salon. */
  tile: { level: 0, at: [-1.95, -0.9], to: [-3.9, 2.6], fov: 58 },
  /** Vue de la rue à la tombée du jour, maison à droite : le texte est à gauche. */
  night: { eye: [-7, -15, 1.9], to: [1.4, -3, 1.9], fov: 46, drop: [-0.17, -0.16], hour: 20.1, season: 8 },
};
