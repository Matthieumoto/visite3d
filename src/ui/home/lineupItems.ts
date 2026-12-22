/**
 * Meubles alignés sur l'accueil, de gauche à droite. Aussi lu par scripts/shoot-home.mjs, qui photographie chacun de face
 * (public/accueil/elevation/<id>.webp) : à relancer si l'on change cette liste. Un meuble absent du catalogue est sauté.
 */
export interface LineupItem {
  id: string;
  /** Espace avant le meuble (m). */
  gap?: number;
  /** Hauteur du bas (m) : accroché au mur ou posé sur le précédent. */
  lift?: number;
  /** Centré au-dessus du meuble précédent, sans prendre de place au sol. */
  over?: boolean;
}

export const LINEUP: readonly LineupItem[] = [
  { id: 'porte_manteau_pied' },
  { id: 'banc_entree', gap: 0.12 },
  { id: 'lampadaire_trepied', gap: 0.3 },
  { id: 'canape_3p_tissu', gap: 0.06 },
  { id: 'lit_double_tete_lin', gap: 0.3 },
  { id: 'vasque_80', gap: 0.3 },
  { id: 'miroir_rond_60', lift: 1.2, over: true },
  { id: 'panier_linge', gap: 0.12 },
  { id: 'baignoire_170', gap: 0.2 },
  { id: 'frigo_60', gap: 0.35 },
  { id: 'bas_80_portes', gap: 0 },
  { id: 'haut_80', lift: 1.4, over: true },
  { id: 'tabouret_haut', gap: 0.2 },
  { id: 'velo', gap: 0.35 },
  { id: 'voiture', gap: 0.3 },
];
