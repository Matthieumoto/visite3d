/**
 * Le joueur est un cylindre vertical : on le déplace par petits pas, on le repousse de tout ce qu'il touche
 * (contact le plus enfoncé d'abord), et il glisse le long des murs. Un pas ne dépasse jamais la moitié du rayon
 * des pieds : ni cloison ni rebord ne peut être sauté, même avec une image de 100 ms.
 */
import { BandCut, type Contact } from './bandCut';
import type { CollisionWorld } from './CollisionWorld';
import { BODY_HIGH, BODY_LOW, FOOT_RADIUS, HEADROOM, OBSTACLE_MIN_HEIGHT, PLAYER_RADIUS, STEP_UP } from './constants';
import type { Obstacle } from './types';

export interface DiscPosition {
  x: number;
  /** Hauteur des pieds. */
  y: number;
  z: number;
}

/** Hauteur du sol en (x, z) pour des pieds à `feetY`, null si c'est du vide. */
export type FloorProbe = (x: number, z: number, feetY: number) => number | null;

export interface MoveOptions {
  /** Meubles et portes fermées. Celui qui recouvre déjà le joueur est ignoré jusqu'à ce qu'il en sorte. */
  obstacles?: readonly Obstacle[];
  /** Sans sonde, la hauteur ne change pas et rien n'est considéré comme du vide. */
  floor?: FloorProbe;
}

const PUSH_ITERATIONS = 8;
/** Chevauchement encore accepté après la dernière repousse. Au-delà, c'est qu'un meuble a été posé sur le joueur. */
const TOLERANCE = 0.004;
const EXACT = 1e-6;
/** Marge autour du joueur où la coupe du décor reste valable : on ne la refait pas à chaque pas. */
const CUT_MARGIN = 0.3;
/** Une marche peut faire bouger un peu le joueur, ce qui peut changer de marche : on s'accorde quelques essais. */
const LANDING_TRIES = 3;
/** Déviations essayées quand la voie est fermée (vide, passage trop étroit), de la plus légère à la plus forte. */
const TURNS = [15, -15, 30, -30, 45, -45, 60, -60, 75, -75].map((degrees) => {
  const angle = (degrees * Math.PI) / 180;
  return { cos: Math.cos(angle), sin: Math.sin(angle) };
});

/**
 * Pas de rechange autour de (dx, dz). Murs et bords suivent presque toujours les axes : on essaie d'abord ces deux
 * glissades, exactes et sans zigzag. Chaque pas est la projection du mouvement voulu : on ne va jamais plus vite.
 */
function detours(dx: number, dz: number): [number, number][] {
  const turned = TURNS.map(({ cos, sin }): [number, number] => [(dx * cos - dz * sin) * cos, (dz * cos + dx * sin) * cos]);
  if (dx === 0 || dz === 0) return turned;
  const axes: [number, number][] = [[dx, 0], [0, dz]];
  return [...(Math.abs(dx) > Math.abs(dz) ? axes : axes.reverse()), ...turned];
}

/** Distance signée du point (x, z) à la boîte (négative dedans) et direction pour s'en éloigner. */
export function boxGap(o: Obstacle, x: number, z: number, out: Contact): number {
  const [cos, sin] = [Math.cos(o.rot), Math.sin(o.rot)];
  const [dx, dz] = [x - o.x, z - o.z];
  const lx = dx * cos - dz * sin;
  const lz = dx * sin + dz * cos;
  const ex = lx - Math.min(o.halfX, Math.max(-o.halfX, lx));
  const ez = lz - Math.min(o.halfZ, Math.max(-o.halfZ, lz));
  const gap = Math.hypot(ex, ez);
  let [nx, nz, distance] = [ex / gap, ez / gap, gap];
  if (gap < EXACT) {
    // Dedans : on sort par le côté le plus proche.
    const [sideX, sideZ] = [o.halfX - Math.abs(lx), o.halfZ - Math.abs(lz)];
    [nx, nz] = sideX < sideZ ? [lx < 0 ? -1 : 1, 0] : [0, lz < 0 ? -1 : 1];
    distance = -Math.min(sideX, sideZ);
  }
  out.nx = nx * cos + nz * sin;
  out.nz = -nx * sin + nz * cos;
  return distance;
}

/** L'obstacle est-il à hauteur du corps, pour des pieds à `feetY` ? */
export const isAtBodyHeight = (o: Obstacle, feetY: number): boolean => o.maxY > feetY + OBSTACLE_MIN_HEIGHT && o.minY < feetY + HEADROOM;

export class DiscSolver {
  private readonly maxStep: number;
  /** Le corps, et les pieds : un rebord de 25 à 40 cm est trop haut pour une marche mais passe sous le corps. */
  private readonly body = new BandCut();
  private readonly feet = new BandCut();
  private readonly near: number[] = [];
  private readonly hit: Contact = { depth: 0, nx: 0, nz: 0 };
  private readonly side: Contact = { depth: 0, nx: 0, nz: 0 };
  /** Où et sur quelle version du décor la coupe a été faite. */
  private cut = { x: 0, y: Number.NaN, z: 0, version: -1 };

  constructor(private readonly world: CollisionWorld, private readonly radius: number = PLAYER_RADIUS) {
    this.maxStep = Math.min(radius, FOOT_RADIUS) / 2;
  }

  /** Place libre la plus proche en poussant hors de tout (meubles compris), ou null si le corps ne tient pas là. */
  resolve(x: number, y: number, z: number, obstacles: readonly Obstacle[] = []): { x: number; z: number } | null {
    for (let i = 0; i < PUSH_ITERATIONS; i++) {
      if (!this.findDeepest(x, y, z, obstacles)) return null;
      if (this.hit.depth <= EXACT) return { x, z };
      x += this.hit.nx * this.hit.depth;
      z += this.hit.nz * this.hit.depth;
    }
    return this.findDeepest(x, y, z, obstacles) && this.hit.depth <= TOLERANCE ? { x, z } : null;
  }

  /** Avance de (dx, dz) en glissant le long de ce qui bloque. Ne modifie pas `from`. */
  move(from: DiscPosition, dx: number, dz: number, { obstacles = [], floor }: MoveOptions = {}): DiscPosition {
    let at: DiscPosition = { x: from.x, y: from.y, z: from.z };
    const steps = Math.ceil(Math.hypot(dx, dz) / this.maxStep);
    if (!Number.isFinite(steps)) return at;
    for (let i = 0; i < steps; i++) {
      const next = this.step(at, dx / steps, dz / steps, this.solidsAt(at, obstacles), floor);
      const stuck = Math.abs(next.x - at.x) + Math.abs(next.z - at.z) < EXACT;
      at = next;
      if (stuck) break;
    }
    return at;
  }

  private step(from: DiscPosition, dx: number, dz: number, solids: readonly Obstacle[], floor?: FloorProbe): DiscPosition {
    const ahead = this.land(from, dx, dz, solids, floor);
    if (ahead) return ahead;
    for (const [sideX, sideZ] of detours(dx, dz)) {
      const at = this.land(from, sideX, sideZ, solids, floor);
      if (at) return at;
    }
    return from;
  }

  /** Essaie un pas : repoussé des murs, pieds posés. null si c'est du vide ou si le corps n'y tient pas. */
  private land(from: DiscPosition, dx: number, dz: number, solids: readonly Obstacle[], floor?: FloorProbe): DiscPosition | null {
    let at: DiscPosition = { x: from.x + dx, y: from.y, z: from.z + dz };
    for (let i = 0; i < LANDING_TRIES; i++) {
      const free = this.resolve(at.x, at.y, at.z, solids);
      if (!free) return null;
      const ground = floor ? floor(free.x, free.z, from.y) : from.y;
      if (ground === null) return null;
      const settled = Math.abs(ground - at.y) < EXACT;
      at = { x: free.x, y: ground, z: free.z };
      if (settled) return at;
    }
    return null;
  }

  /**
   * Obstacles proches et solides pour ce pas. Un meuble posé sur le joueur ne compte pas tant qu'il le touche, même d'un
   * centimètre : dos au mur ou dans une niche, le joueur ne pourrait pas s'en écarter.
   */
  private solidsAt(at: DiscPosition, obstacles: readonly Obstacle[]): readonly Obstacle[] {
    return obstacles.filter((o) => {
      const gap = boxGap(o, at.x, at.z, this.side);
      return this.radius - gap <= TOLERANCE && gap <= this.radius + CUT_MARGIN;
    });
  }

  /** Remplit `hit` avec le contact le plus enfoncé. Faux si le centre est sous une face couchée : pas de sortie simple. */
  private findDeepest(x: number, y: number, z: number, solids: readonly Obstacle[]): boolean {
    this.cutAround(x, y, z);
    if (this.body.covers(x, z) || this.feet.covers(x, z)) return false;
    this.hit.depth = 0;
    this.body.deepest(x, z, this.radius, this.hit);
    this.feet.deepest(x, z, FOOT_RADIUS, this.hit);
    for (const o of solids) {
      if (!isAtBodyHeight(o, y)) continue;
      const depth = this.radius - boxGap(o, x, z, this.side);
      if (depth > this.hit.depth) Object.assign(this.hit, { depth, nx: this.side.nx, nz: this.side.nz });
    }
    return true;
  }

  /** Coupe le décor autour de (x, z), sauf si la dernière coupe convient encore. */
  private cutAround(x: number, y: number, z: number): void {
    const c = this.cut;
    if (c.y === y && c.version === this.world.version && Math.abs(x - c.x) <= CUT_MARGIN && Math.abs(z - c.z) <= CUT_MARGIN) return;
    this.cut = { x, y, z, version: this.world.version };
    this.body.clear();
    this.feet.clear();
    const reach = this.radius + CUT_MARGIN;
    const count = this.world.collect(x - reach, x + reach, z - reach, z + reach, y + STEP_UP, y + BODY_HIGH, this.near);
    for (let k = 0; k < count; k++) {
      this.body.add(this.world, this.near[k], y + BODY_LOW, y + BODY_HIGH);
      this.feet.add(this.world, this.near[k], y + STEP_UP, y + BODY_LOW);
    }
  }
}
