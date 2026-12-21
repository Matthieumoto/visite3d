/**
 * Le sol sous les pieds. Quatre règles :
 *  - on monte une marche de 25 cm au plus et on en descend une de 30 cm au plus ; au-delà c'est du vide ;
 *  - seules les faces tournées vers le haut et assez plates comptent (ni dessous de marche, ni toit pentu) ;
 *  - il faut 1,70 m de libre au-dessus : on ne peut ni se glisser sous l'escalier, ni remonter à travers ;
 *  - un vrai sol passe avant le dessus d'une plinthe ou d'un appui, qui ne porte le joueur qu'à défaut.
 */
import type { CollisionWorld } from './CollisionWorld';
import { FOOT_RADIUS, HEADROOM, MIN_GROUND_NORMAL_Y, STEP_DOWN, STEP_UP } from './constants';

const EPSILON = 1e-4;
/** Ce qui dépasse du sol de moins de 10 cm (revêtement, plinthe, seuil) n'empêche pas de s'y tenir. */
const COVERING = 0.1;
/** En dessous, la face est un mur : elle ne peut pas être au-dessus de la tête. */
const MIN_OVERHEAD_NORMAL_Y = 0.02;

// Tampons réutilisés : ces fonctions tournent plusieurs fois par image.
const near: number[] = [];
/** Hauteurs touchées par le pied : vrais sols, puis autres dessus de murs. */
const floors: number[] = [];
const ledges: number[] = [];
/** Hauteurs de tout ce qui passe à la verticale du joueur. */
const overheads: number[] = [];
const hit = { gap: 0, y: 0 };

/** Point d'un triangle le plus proche de (x, z) vu du dessus : distance et hauteur, dans `hit`. */
function nearestOnTriangle(v: Float32Array, i: number, x: number, z: number): void {
  const [ax, ay, az, bx, by, bz, cx, cy, cz] = [v[i], v[i + 1], v[i + 2], v[i + 3], v[i + 4], v[i + 5], v[i + 6], v[i + 7], v[i + 8]];
  const wa = (bx - x) * (cz - z) - (cx - x) * (bz - z);
  const wb = (cx - x) * (az - z) - (ax - x) * (cz - z);
  const wc = (ax - x) * (bz - z) - (bx - x) * (az - z);
  const area = wa + wb + wc;
  if (area !== 0 && wa / area >= 0 && wb / area >= 0 && wc / area >= 0) {
    hit.gap = 0;
    hit.y = (wa * ay + wb * by + wc * cy) / area;
    return;
  }
  hit.gap = Number.POSITIVE_INFINITY;
  nearestOnEdge(ax, ay, az, bx, by, bz, x, z);
  nearestOnEdge(bx, by, bz, cx, cy, cz, x, z);
  nearestOnEdge(cx, cy, cz, ax, ay, az, x, z);
}

function nearestOnEdge(ax: number, ay: number, az: number, bx: number, by: number, bz: number, x: number, z: number): void {
  const [dx, dz] = [bx - ax, bz - az];
  const length2 = dx * dx + dz * dz;
  const u = length2 > 0 ? Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / length2)) : 0;
  const gap = Math.hypot(x - ax - dx * u, z - az - dz * u);
  if (gap >= hit.gap) return;
  hit.gap = gap;
  hit.y = ay + (by - ay) * u;
}

/** Relève les sols touchés par le pied et tout ce qui passe au-dessus du point (x, z). */
function scan(world: CollisionWorld, x: number, z: number, minY: number, maxY: number): void {
  floors.length = ledges.length = overheads.length = 0;
  const count = world.collect(x - FOOT_RADIUS, x + FOOT_RADIUS, z - FOOT_RADIUS, z + FOOT_RADIUS, minY, maxY, near);
  for (let k = 0; k < count; k++) {
    const t = near[k];
    const slope = world.normalsY[t];
    if (Math.abs(slope) < MIN_OVERHEAD_NORMAL_Y) continue;
    nearestOnTriangle(world.vertices, t * 9, x, z);
    if (hit.gap === 0) overheads.push(hit.y);
    if (slope >= MIN_GROUND_NORMAL_Y && hit.gap <= FOOT_RADIUS) (world.isFloor[t] ? floors : ledges).push(hit.y);
  }
}

const isStandable = (floor: number): boolean => {
  for (const y of overheads) if (y > floor + COVERING && y < floor + HEADROOM - EPSILON) return false;
  return true;
};

/** Hauteur où l'on tient debout et dont la note est la plus petite. Une note null écarte la hauteur. */
function best(heights: readonly number[], score: (y: number) => number | null): number | null {
  let chosen: number | null = null;
  let lowest = Number.POSITIVE_INFINITY;
  for (const y of heights) {
    const value = score(y);
    if (value === null || value >= lowest || !isStandable(y)) continue;
    [chosen, lowest] = [y, value];
  }
  return chosen;
}

/**
 * Hauteur du sol en (x, z) pour un joueur dont les pieds sont à `feetY`, ou null s'il n'y en a pas à portée.
 * Le pied a une largeur : on prend la marche la plus haute qu'il touche, et on enjambe une fente de quelques cm.
 */
export function groundAt(world: CollisionWorld, x: number, z: number, feetY: number): number | null {
  scan(world, x, z, feetY - STEP_DOWN - EPSILON, feetY + STEP_UP + HEADROOM);
  const highestInReach = (y: number) => (y < feetY - STEP_DOWN - EPSILON || y > feetY + STEP_UP + EPSILON ? null : -y);
  return best(floors, highestInReach) ?? best(ledges, highestInReach);
}

/** Plancher où l'on tient debout en (x, z), le plus proche de la hauteur `y`. null s'il n'y en a aucun. */
export function nearestFloor(world: CollisionWorld, x: number, z: number, y: number): number | null {
  scan(world, x, z, Number.NEGATIVE_INFINITY, Number.POSITIVE_INFINITY);
  const closest = (floor: number) => Math.abs(floor - y);
  return best(floors, closest) ?? best(ledges, closest);
}
