/**
 * Les portes battantes de la maison.
 *
 *  - Fermée, une porte est solide. Quand le joueur marche vers elle, elle s'ouvre toute seule.
 *  - Dès qu'elle bouge, et tant qu'elle est ouverte, son battant ne bloque jamais personne.
 *  - Elle se referme 2,5 s après le départ du joueur, sauf si on l'a ouverte à la main.
 *  - Elle ne se referme jamais sur le joueur : elle attend qu'il ait dégagé.
 *
 * Créer le système sur une maison fraîchement chargée, étages à leur place (pas en vue éclatée).
 */
import { MathUtils, type Object3D } from 'three';
import { isSwingingDoor } from './CollisionWorld';
import { PLAYER_RADIUS } from './constants';
import { isAtBodyHeight } from './discSolver';
import {
  distanceTo, distanceToSegment, gazeGap, isHeadingTo, isInView, isPair, isSameLevel, openingOf, opensTowards, outlineOf, pointOf, poseLeaf, readLeaf,
  wouldHit, type Leaf, type Opening,
} from './doorGeometry';
import type { DoorPlayer, DoorState, Obstacle } from './types';

/** Durée d'une ouverture ou d'une fermeture. */
const DURATION = 0.45;
const DEFAULT_OPEN_DEG = 75;
/** Distance d'ouverture automatique en marchant. En courant, elle grandit pour que la porte soit ouverte à temps. */
const OPEN_DISTANCE = 0.9;
/** En plus, quand le battant vient vers le joueur : sinon il balaierait la caméra. */
const SWING_CLEARANCE = 0.5;
const CLOSE_DISTANCE = 1.5;
const CLOSE_DELAY = 2.5;
/** Espace gardé autour du corps quand une porte se referme. */
const CLOSING_CLEARANCE = 0.05;
/** `nearest` avec un regard : au-delà, la porte n'est plus à l'écran, même sur un écran large. */
const MAX_GAZE = MathUtils.degToRad(60);

export interface DoorOptions {
  /** État de départ. Par défaut, toutes les portes sont fermées. */
  initial?: 'closed' | 'open';
  /** Durée d'animation en secondes. 0 = immédiat (mouvement réduit). */
  duration?: number;
}

/** Description d'une porte, à lire seulement. */
export interface DoorInfo {
  id: string;
  state: DoorState;
  /** Ouverte à la main : elle ne se refermera pas toute seule. */
  manual: boolean;
  leaves: number;
  width: number;
  /** Milieu de la baie, au sol. */
  center: { x: number; y: number; z: number };
}

export type DoorListener = (id: string, state: DoorState) => void;

interface Door {
  readonly id: string;
  readonly leaves: readonly Leaf[];
  readonly opening: Opening;
  state: DoorState;
  /** 0 = fermée, 1 = ouverte. */
  progress: number;
  manual: boolean;
  /** Temps écoulé depuis que le joueur est loin. */
  away: number;
}

const NOBODY: readonly Obstacle[] = [];
const NONE: ReadonlySet<string> = new Set();
const smooth = (t: number): number => t * t * (3 - 2 * t);

export class DoorSystem {
  private readonly doors: ReadonlyMap<string, Door>;
  private readonly idOfNode: ReadonlyMap<Object3D, string>;
  private readonly listeners = new Set<DoorListener>();
  private readonly duration: number;
  private solid: readonly Obstacle[] = NOBODY;
  private closed: ReadonlySet<string> = NONE;
  private auto = true;
  /** Dernier joueur connu : une fermeture immédiate doit aussi l'épargner. */
  private player: DoorPlayer | null = null;

  /** `sets` : les battants de chaque ouverture. Utiliser plutôt `doorsFromScene`. */
  constructor(sets: ReadonlyMap<string, readonly Leaf[]>, { initial = 'closed', duration = DURATION }: DoorOptions = {}) {
    const isOpen = initial === 'open';
    this.duration = duration > 0 ? duration : 0;
    this.doors = new Map([...sets].map(([id, leaves]): [string, Door] => [id, {
      id, leaves, opening: openingOf(leaves), state: initial, progress: isOpen ? 1 : 0, manual: isOpen, away: 0,
    }]));
    this.idOfNode = new Map([...sets].flatMap(([id, leaves]) => leaves.map((leaf): [Object3D, string] => [leaf.node, id])));
    for (const door of this.doors.values()) this.pose(door);
    this.refreshBlockers();
  }

  /** Noms des portes, sans le préfixe `door_` : les mêmes que dans le plan. */
  get ids(): string[] {
    return [...this.doors.keys()];
  }

  get(id: string): DoorInfo | null {
    const door = this.doors.get(id);
    return door ? describe(door) : null;
  }

  list(): DoorInfo[] {
    return [...this.doors.values()].map(describe);
  }

  // -------------------------------------------------------------- commandes (renvoient false si la porte n'existe pas)

  toggle(id: string): boolean {
    const state = this.doors.get(id)?.state;
    return state === 'open' || state === 'opening' ? this.close(id) : this.open(id);
  }

  /** Ouvre à la main : la porte reste ouverte jusqu'à ce qu'on la ferme. */
  open(id: string, { instant = false }: { instant?: boolean } = {}): boolean {
    const door = this.doors.get(id);
    if (!door) return false;
    door.manual = true;
    this.startOpening(door);
    if (instant) this.advance(door, 1);
    return true;
  }

  /** Ferme. Si le joueur est dans le passage, la porte attend qu'il en sorte, même avec `instant`. */
  close(id: string, { instant = false }: { instant?: boolean } = {}): boolean {
    const door = this.doors.get(id);
    if (!door) return false;
    this.startClosing(door);
    if (instant) this.advance(door, 1);
    return true;
  }

  openAll(options: { instant?: boolean } = {}): void {
    for (const id of this.doors.keys()) this.open(id, options);
  }

  closeAll({ except = [], instant = false }: { except?: string | readonly string[] | null; instant?: boolean } = {}): void {
    const kept = typeof except === 'string' ? [except] : except ?? [];
    for (const id of this.doors.keys()) if (!kept.includes(id)) this.close(id, { instant });
  }

  /** Active ou coupe l'ouverture et la fermeture automatiques. */
  setAuto(enabled: boolean): void {
    this.auto = enabled;
  }

  // -------------------------------------------------------------- chaque image

  /** À appeler à chaque image, joueur absent (null) hors de la visite à pied. Renvoie true si un battant a bougé. */
  update(dt: number, player: DoorPlayer | null): boolean {
    this.player = player;
    if (!(dt > 0)) return false;
    const part = this.duration > 0 ? dt / this.duration : 1;
    let moved = false;
    for (const door of this.doors.values()) {
      if (this.auto) this.react(door, dt);
      moved = this.advance(door, part) || moved;
    }
    return moved;
  }

  /** Battants fermés, à donner au solveur. Même tableau tant que rien ne change : ne pas le modifier. */
  blockers(): readonly Obstacle[] {
    return this.solid;
  }

  /** Noms des portes fermées. Même ensemble tant que rien ne change. */
  get shut(): ReadonlySet<string> {
    return this.closed;
  }

  // -------------------------------------------------------------- recherche

  /**
   * Porte la plus proche en vue du joueur, au même étage, à `maxDist` au plus. Avec `player.yaw`, celle qu'il regarde
   * (baie ou battant ouvert), sinon la plus proche de son regard.
   */
  nearest(player: DoorPlayer, maxDist: number): string | null {
    let best = { id: null as string | null, gaze: Number.POSITIVE_INFINITY, distance: Number.POSITIVE_INFINITY };
    for (const { id, opening, leaves, progress } of this.doors.values()) {
      if (!isSameLevel(opening, player.y)) continue;
      for (const side of outlineOf(opening, leaves, smooth(progress))) {
        const [gaze, distance] = [gazeGap(side, player), distanceToSegment(side, player.x, player.z)];
        if (distance > maxDist || gaze > MAX_GAZE) continue;
        const isBetter = gaze < best.gaze || (gaze === best.gaze && distance < best.distance);
        if (isBetter && isInView(opening, player)) best = { id, gaze, distance };
      }
    }
    return best.id;
  }

  /** Porte à laquelle appartient un objet cliqué : vantail, vitrage ou poignée. */
  byNode(object: Object3D | null): string | null {
    for (let o = object; o; o = o.parent) {
      const id = this.idOfNode.get(o);
      if (id !== undefined) return id;
    }
    return null;
  }

  /** Prévient à chaque changement d'état. Renvoie la fonction qui arrête l'écoute. */
  onChange(listener: DoorListener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  // -------------------------------------------------------------- mouvement

  /** Ouverture à l'approche, fermeture après le départ. */
  private react(door: Door, dt: number): void {
    const { player } = this;
    const { opening, state } = door;
    const here = player && isSameLevel(opening, player.y) ? player : null;
    const distance = here ? distanceTo(opening, here.x, here.z) : Number.POSITIVE_INFINITY;
    if (state === 'closed' || state === 'closing') {
      if (here && distance < this.reach(door, here) && isHeadingTo(opening, here) && isInView(opening, here)) {
        door.manual = false;
        this.startOpening(door);
      }
      return;
    }
    door.away = distance > CLOSE_DISTANCE ? door.away + dt : 0;
    if (state === 'open' && !door.manual && door.away >= CLOSE_DELAY) this.startClosing(door);
  }

  /** Distance d'ouverture : la porte doit être ouverte quand le joueur y arrive. */
  private reach({ leaves, opening }: Door, { x, z, vx = 0, vz = 0 }: DoorPlayer): number {
    const swings = leaves.some((leaf) => opensTowards(leaf, opening, x, z));
    return Math.max(OPEN_DISTANCE, Math.hypot(vx, vz) * this.duration) + (swings ? SWING_CLEARANCE : 0);
  }

  private startOpening(door: Door): void {
    if (door.state === 'open' || door.state === 'opening') return;
    door.away = 0;
    this.setState(door, 'opening');
  }

  private startClosing(door: Door): void {
    door.manual = false;
    if (door.state !== 'closed' && door.state !== 'closing') this.setState(door, 'closing');
  }

  /** Fait avancer le battant d'une part de sa course. Renvoie false s'il est arrêté ou s'il attend le joueur. */
  private advance(door: Door, part: number): boolean {
    const { state } = door;
    if (state === 'open' || state === 'closed' || (state === 'closing' && this.isPlayerInTheWay(door))) return false;
    door.progress = MathUtils.clamp(door.progress + (state === 'opening' ? part : -part), 0, 1);
    this.pose(door);
    if (state === 'opening' && door.progress === 1) this.setState(door, 'open');
    if (state === 'closing' && door.progress === 0) this.setState(door, 'closed');
    return true;
  }

  /** Le corps compte sur toute sa hauteur : devant une porte de cave, les pieds peuvent être cinq marches plus bas. */
  private isPlayerInTheWay({ leaves, progress }: Door): boolean {
    const { player } = this;
    return player !== null && leaves.some((leaf) => isAtBodyHeight(leaf.box, player.y)
      && wouldHit(leaf, leaf.openAngle * smooth(progress), player.x, player.z, PLAYER_RADIUS + CLOSING_CLEARANCE));
  }

  private pose({ leaves, progress }: Door): void {
    for (const leaf of leaves) poseLeaf(leaf, smooth(progress));
  }

  private setState(door: Door, state: DoorState): void {
    const wasSolid = door.state === 'closed';
    door.state = state;
    if (wasSolid || state === 'closed') this.refreshBlockers();
    for (const listener of this.listeners) listener(door.id, state);
  }

  private refreshBlockers(): void {
    const closed = [...this.doors.values()].filter((door) => door.state === 'closed');
    this.solid = closed.flatMap((door) => door.leaves.map((leaf) => leaf.box));
    this.closed = new Set(closed.map((door) => door.id));
  }
}

function describe({ id, state, manual, leaves, opening }: Door): DoorInfo {
  const { x, z } = pointOf(opening, 0.5);
  return { id, state, manual, leaves: leaves.length, width: opening.width, center: { x, y: opening.baseY, z } };
}

/** Nom d'une double porte d'après l'un de ses battants : « sejour_2 » → « sejour » (« sejour_2001 » → « sejour001 »). */
const mainName = (name: string): string => name.replace(/_2(\d{3})?$/, '$1');

/**
 * Trouve les portes battantes d'une maison et les met en position de départ.
 * `door_<nom>` et `door_<nom>_2` forment une seule ouverture si leurs battants se rejoignent (sinon ce sont deux
 * portes qui se ressemblent de nom). Une porte de garage, sans `_leaf`, n'est pas une porte battante.
 */
export function doorsFromScene(root: Object3D, options: DoorOptions = {}): DoorSystem {
  root.updateWorldMatrix(true, true);
  const openings: { name: string; leaves: Leaf[] }[] = [];
  root.traverse((o) => {
    if (!isSwingingDoor(o)) return;
    const degrees = Number(o.userData.openDeg ?? DEFAULT_OPEN_DEG);
    const leaf = readLeaf(o, MathUtils.degToRad(Number.isFinite(degrees) ? degrees : DEFAULT_OPEN_DEG));
    const name = o.name.slice('door_'.length);
    const pair = openings.findIndex((d) => mainName(d.name) === mainName(name) && isPair(d.leaves[0], leaf));
    if (pair < 0) openings.push({ name, leaves: [leaf] });
    else openings[pair] = { name: mainName(name), leaves: [...openings[pair].leaves, leaf] };
  });
  const sets = new Map<string, Leaf[]>();
  for (const { name, leaves } of openings) {
    // Deux portes du même nom restent deux portes : la seconde change d'identifiant.
    let id = name;
    while (sets.has(id)) id += '_bis';
    sets.set(id, leaves);
  }
  return new DoorSystem(sets, options);
}
