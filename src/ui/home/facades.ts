/**
 * Façades de l'accueil et couleur de la page derrière elles. Aussi lu par scripts/shoot-home.mjs, qui photographie la
 * maison dans chaque couleur (public/accueil/maison-<id>-<étape>.webp) : à relancer si l'on change cette liste.
 */
export interface Facade {
  id: string;
  name: string;
  materialId: string;
  color?: string;
  /** Couleur de la page. */
  ground: string;
  /** Il fait nuit, les lampes sont allumées. */
  night?: boolean;
}

export const FACADES: readonly Facade[] = [
  { id: 'origine', name: 'Crépi beige', materialId: 'facade-roughcast-beige', color: '#e4dccb', ground: '#8fb4e6' },
  { id: 'rose', name: 'Rose ancien', materialId: 'facade-roughcast-white', color: '#d79c8c', ground: '#f7e2b0' },
  { id: 'sauge', name: 'Vert sauge', materialId: 'facade-roughcast-white', color: '#9db08c', ground: '#f4c8b7' },
  { id: 'brique', name: 'Brique', materialId: 'facade-brick', ground: '#a8d5c2' },
  { id: 'bleu', name: 'Bleu de lin', materialId: 'facade-roughcast-white', color: '#5f86b5', ground: '#ffd23f' },
  { id: 'nuit', name: 'De nuit', materialId: 'facade-roughcast-beige', color: '#e4dccb', ground: '#16203a', night: true },
];
