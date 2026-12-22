/**
 * Contourner un petit meuble. À hauteur d'yeux, un tabouret à un pas devant soi ne se voit pas : pris de face, il arrêtait
 * net. On incline la marche pour frôler son bord le plus proche, si l'on peut passer à côté jusqu'à le dépasser. Ce qui est
 * large, adossé ou rangé contre autre chose arrête comme avant : on s'en approche pour le regarder.
 *
 * Rien n'est retenu d'une image à l'autre, et l'on ne tremble pas pour autant : le trajet sondé est celui que l'on suit.
 * Un pas plus loin il en reste la fin, et le choix ne change pas.
 */
import type { Contact } from './bandCut';
import { PLAYER_RADIUS } from './constants';
import { boxGap, isAtBodyHeight, type DiscPosition, type DiscSolver, type FloorProbe } from './discSolver';
import type { Obstacle } from './types';

/** On commence à s'écarter à cette distance du meuble (m). */
const NOTICE = 0.7;
/** Plus large que ça vu de face, un meuble n'est plus petit : il arrête (m). */
const SMALL = 0.8;
/** Place à laisser au corps en passant : un centimètre de jeu (m). */
const CLEARANCE = PLAYER_RADIUS + 0.01;
/** À moins que ça, on touche ; et l'on peut frôler un meuble d'autant sans le heurter (m). */
const TOUCH = 0.001;
/** Écart entre deux sondes le long du détour (m). */
const PROBE = 0.2;
/** Une place est libre si rien n'en repousse le corps de plus que ça (m). */
const FREE = 0.005;
/** Dénivelé accepté (m) : le bord de la terrasse, pas une marche. On ne descend pas l'escalier pour éviter un tabouret. */
const LEVEL = 0.15;
/** On s'écarte à peine plus que de côté (rad) : assez pour longer un meuble pris un peu de biais, pas pour reculer. */
const WIDEST = (100 * Math.PI) / 180;

/** Vitesse voulue, à plat (m/s). */
export interface Motion {
  readonly x: number;
  readonly z: number;
}

export interface Surroundings {
  /** Un solveur rien que pour les sondes : celui de la marche garde en mémoire le décor autour du joueur. */
  readonly scout: DiscSolver;
  readonly floor: FloorProbe;
  /** Ce qui se contourne. */
  readonly furniture: readonly Obstacle[];
  /** Tout ce qui arrête : meubles et portes fermées. */
  readonly solids: readonly Obstacle[];
}

/** Point vu par celui qui marche : devant lui, et sur sa droite (m). */
interface Seen {
  readonly ahead: number;
  readonly side: number;
}

/** Le meuble qu'on va heurter, dans `distance` mètres. */
interface Bump {
  readonly corners: readonly Seen[];
  readonly distance: number;
}

/** Passer d'un côté : de combien tourner (rad), où l'on reprend tout droit, et où l'on dépasse l'arrière du meuble. */
interface Detour {
  readonly turn: number;
  readonly beside: Seen;
  readonly past: Seen;
}

const HERE: Seen = { ahead: 0, side: 0 };
const CORNERS = [[-1, -1], [-1, 1], [1, 1], [1, -1]] as const;
/** Tampon de `boxGap` : seule la distance sert ici. */
const contact: Contact = { depth: 0, nx: 0, nz: 0 };

/** Distance à faire tout droit pour toucher ce meuble (m) ; l'infini si l'on passe à côté, ou s'il est loin. */
function distanceTo(o: Obstacle, from: DiscPosition, to: Motion): number {
  for (let t = 0; t <= NOTICE;) {
    const gap = boxGap(o, from.x + to.x * t, from.z + to.z * t, contact) - PLAYER_RADIUS;
    if (gap <= TOUCH) return t;
    t += gap;
  }
  return Number.POSITIVE_INFINITY;
}

function cornersOf({ x, z, halfX, halfZ, rot }: Obstacle, from: DiscPosition, to: Motion): readonly Seen[] {
  const [cos, sin] = [Math.cos(rot), Math.sin(rot)];
  return CORNERS.map(([i, j]) => {
    const dx = x + i * halfX * cos + j * halfZ * sin - from.x;
    const dz = z - i * halfX * sin + j * halfZ * cos - from.z;
    return { ahead: dx * to.x + dz * to.z, side: dz * to.x - dx * to.z };
  });
}

/** Jusqu'où va le meuble à gauche (-1) ou à droite (1). */
const edge = (corners: readonly Seen[], hand: number): number => Math.max(...corners.map((c) => c.side * hand));

/** Le meuble est-il vraiment en travers ? On peut aussi en toucher un que l'on longe, ou que l'on quitte. */
const isAcross = (corners: readonly Seen[]): boolean =>
  corners.reduce((sum, c) => sum + c.ahead, 0) > 0 && [-1, 1].every((hand) => edge(corners, hand) > TOUCH - PLAYER_RADIUS);

/** Le premier meuble que le corps heurterait tout droit. */
function firstBump(furniture: readonly Obstacle[], from: DiscPosition, to: Motion): Bump | null {
  let first: Bump | null = null;
  for (const o of furniture) {
    if (!isAtBodyHeight(o, from.y)) continue;
    const distance = distanceTo(o, from, to);
    if (distance >= (first?.distance ?? Number.POSITIVE_INFINITY)) continue;
    const corners = cornersOf(o, from, to);
    if (isAcross(corners)) first = { corners, distance };
  }
  return first;
}

/** En biais jusqu'au bord, en frôlant le coin qui dépasse le plus, puis dans le sens de la marche. */
function detour(corners: readonly Seen[], hand: number): Detour {
  // Tangente au cercle que le corps décrit autour de chaque coin : la plus ouverte les évite tous.
  const turns = corners.map(({ ahead, side }) => Math.atan2(side * hand, ahead) + Math.asin(Math.min(1, CLEARANCE / Math.hypot(ahead, side))));
  const turn = Math.min(WIDEST, Math.max(...turns));
  const side = edge(corners, hand) + CLEARANCE;
  // L'arrière du meuble de ce côté, et pas plus loin : un second tabouret derrière le premier se contourne à son tour.
  const flank = [...corners].sort((a, b) => (b.side - a.side) * hand).slice(0, 2);
  return {
    turn: turn * hand,
    beside: { ahead: side / Math.tan(turn), side: side * hand },
    past: { ahead: Math.max(...flank.map((c) => c.ahead)), side: side * hand },
  };
}

/** Vitesse à viser pour passer à côté du petit meuble qu'on va heurter. Sans petit meuble, ou sans place : `wish`. */
export function sidestep(wish: Motion, from: DiscPosition, { scout, floor, furniture, solids }: Surroundings): Motion {
  const speed = Math.hypot(wish.x, wish.z);
  if (speed === 0) return wish;
  const to = { x: wish.x / speed, z: wish.z / speed };
  const bump = firstBump(furniture, from, to);
  if (!bump || edge(bump.corners, -1) + edge(bump.corners, 1) > SMALL) return wish;

  const stands = (ahead: number, side: number): boolean => {
    const [x, z] = [from.x + to.x * ahead - to.z * side, from.z + to.z * ahead + to.x * side];
    const free = scout.resolve(x, from.y, z, solids);
    if (!free || Math.hypot(free.x - x, free.z - z) > FREE) return false;
    const ground = floor(x, z, from.y);
    return ground !== null && Math.abs(ground - from.y) <= LEVEL;
  };
  const isOpen = (a: Seen, b: Seen): boolean => {
    const [ahead, side] = [b.ahead - a.ahead, b.side - a.side];
    const probes = Math.ceil(Math.hypot(ahead, side) / PROBE);
    for (let i = 1; i <= probes; i++) if (!stands(a.ahead + (ahead * i) / probes, a.side + (side * i) / probes)) return false;
    return true;
  };
  // Si un mur ou un meuble large arrête avant, c'est lui que l'on touche : le petit meuble derrière ne compte pas.
  if (!isOpen(HERE, { ahead: bump.distance, side: 0 })) return wish;
  const [left, right] = [detour(bump.corners, -1), detour(bump.corners, 1)];
  const way = (-left.turn <= right.turn ? [left, right] : [right, left]).find(({ beside, past }) => isOpen(HERE, beside) && isOpen(beside, past));
  if (!way) return wish;
  const [cos, sin] = [Math.cos(way.turn), Math.sin(way.turn)];
  return { x: wish.x * cos - wish.z * sin, z: wish.z * cos + wish.x * sin };
}
