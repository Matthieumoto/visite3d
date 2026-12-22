/** Pousser un meuble d'un pas vers une direction de l'écran, en restant parallèle aux murs. */

export type Direction = 'up' | 'down' | 'left' | 'right';

/** Un pas, et un petit pas avec la touche Majuscule (m). */
export const STEP = { full: 0.1, fine: 0.01 };

const QUARTER = Math.PI / 2;
/** Quarts de tour à ajouter à « devant », dans le sens trigonométrique vu de dessus. */
const TURNS: Record<Direction, number> = { up: 0, left: 1, down: 2, right: 3 };
const ARROWS: Record<string, Direction> = { ArrowUp: 'up', ArrowDown: 'down', ArrowLeft: 'left', ArrowRight: 'right' };

export const arrowOf = (key: string): Direction | null => ARROWS[key] ?? null;

/** Pas [x, z] dans la scène. `azimuth` : direction d'où l'on regarde (rad), 0 = depuis la rue. */
export function stepToward(direction: Direction, azimuth: number, size: number): [number, number] {
  const angle = (Math.round(azimuth / QUARTER) + TURNS[direction]) * QUARTER;
  return [-Math.sin(angle) * size, -Math.cos(angle) * size];
}
