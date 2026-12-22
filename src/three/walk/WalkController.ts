/**
 * La marche à la première personne : inertie, collisions, marches d'escalier et hauteur de caméra.
 *
 * À chaque image, dans cet ordre :
 *   walk.update(dt, { forward, strafe, run }, camera.rotation.y);
 *   doors.update(dt, walk.player);
 *   camera.position.set(walk.feet.x, walk.eyeY, walk.feet.z);
 *
 * Le calcul avance par pas fixes de 1/60 s, puis on interpole : le résultat est le même à 30 ou à 144 images par seconde.
 */
import { MathUtils, Vector3 } from 'three';
import type { CollisionWorld } from './CollisionWorld';
import { EYE_HEIGHT, RUN_SPEED, WALK_SPEED } from './constants';
import { DiscSolver, type DiscPosition } from './discSolver';
import { groundAt, nearestFloor } from './ground';
import { sidestep } from './sidestep';
import { isInSight, isInsideWall } from './sight';
import type { DoorPlayer, Obstacle, WalkInput } from './types';

const STEP = 1 / 60;
/** Image la plus longue prise en compte : un onglet figé ne fait pas faire un bond. */
const MAX_FRAME = 0.1;
/** Temps pour atteindre 63 % de la vitesse voulue. */
const INERTIA = 0.08;

/** Raideur du ressort critique de la caméra (rad/s). */
const EYE_STIFFNESS = 16;
/** Vitesse verticale maximale de la caméra : moins de 3 cm par image à 60 images/s. */
const EYE_MAX_SPEED = 1.75;
/**
 * Quand la caméra n'arrive plus à suivre les pieds (course dans l'escalier, marches serrées du virage), le joueur
 * ralentit : à partir de `free` de retard, jusqu'à `slowest` de sa vitesse au bout de `range`.
 */
const LAG = { free: 0.2, range: 0.2, slowest: 0.3 };

/** `teleport` cherche une place libre jusqu'à cette distance, par anneaux. */
const SEARCH = { radius: 3, ring: 0.1, spacing: 0.15 };
/** Au-delà, ce n'est plus le même étage. */
const SAME_FLOOR = 0.5;

export interface WalkOptions {
  world: CollisionWorld;
  /** Meubles, relus à chaque pas : ils peuvent bouger pendant la visite. */
  obstacles?: () => readonly Obstacle[];
  /** Système de portes : seuls ses battants fermés arrêtent le joueur. */
  doors?: { blockers(): readonly Obstacle[] };
}

interface Body extends DiscPosition {
  /** Hauteur de caméra. */
  eye: number;
}

/** Ce qu'on exige d'une place où poser le joueur. */
interface SpotRules {
  /** Écart de hauteur accepté avec le point demandé. */
  rise?: number;
  /** Aucun mur entre le point demandé et la place (une porte fermée ne compte pas). */
  inSight?: boolean;
  /** Meubles et portes fermées à éviter. */
  obstacles?: readonly Obstacle[];
}

const finite = (n: number): number => (Number.isFinite(n) ? n : 0);

export class WalkController {
  /** Pieds. x et z sont interpolés entre deux pas ; y est la hauteur exacte du sol, sans lissage. */
  readonly feet = new Vector3();

  private readonly world: CollisionWorld;
  private readonly solver: DiscSolver;
  /** Regarde par où contourner un meuble, sans déranger `solver`. */
  private readonly scout: DiscSolver;
  private readonly furniture: () => readonly Obstacle[];
  private readonly doors: { blockers(): readonly Obstacle[] } | null;
  private readonly floor = (x: number, z: number, feetY: number) => groundAt(this.world, x, z, feetY);
  private readonly sees = (x: number, z: number) => isInSight(this.world, this.now.x, this.now.z, x, z, this.now.y);

  private before: Body = { x: 0, y: 0, z: 0, eye: EYE_HEIGHT };
  private now: Body = this.before;
  private velocity = { x: 0, z: 0 };
  private eyeSpeed = 0;
  /** Temps reçu mais pas encore calculé. */
  private pending = 0;
  private wish = { x: 0, z: 0, yaw: 0 };
  private onGround = false;
  private worldVersion: number;

  constructor({ world, obstacles = () => [], doors }: WalkOptions) {
    this.world = world;
    this.worldVersion = world.version;
    this.solver = new DiscSolver(world);
    this.scout = new DiscSolver(world);
    this.furniture = obstacles;
    this.doors = doors ?? null;
  }

  /** Hauteur de la caméra, lissée dans les escaliers. */
  get eyeY(): number {
    return MathUtils.lerp(this.before.eye, this.now.eye, this.pending / STEP);
  }

  /** Faux si aucun sol n'a été trouvé sous le joueur (maison sans plancher à cet endroit). */
  get grounded(): boolean {
    return this.onGround;
  }

  /** Le joueur vu par les portes : position, vitesse VOULUE, regard, et ce que les murs lui laissent voir. */
  get player(): DoorPlayer {
    return { x: this.now.x, y: this.now.y, z: this.now.z, vx: this.wish.x, vz: this.wish.z, yaw: this.wish.yaw, sees: this.sees };
  }

  /** Avance de `dt` secondes. `yaw` = rotation.y de la caméra (0 regarde vers -Z). */
  update(dt: number, input: WalkInput, yaw: number): void {
    // La maison a changé : le joueur est peut-être dans un mur.
    if (this.world.version !== this.worldVersion) this.teleport(this.now.x, this.now.y, this.now.z);
    this.setWish(input, yaw);
    if (!(dt > 0)) return;
    this.pending += Math.min(dt, MAX_FRAME);
    // La marge évite qu'un arrondi fasse sauter un pas quand dt vaut pile 1/60.
    while (this.pending >= STEP - 1e-9) {
      this.step();
      this.pending = Math.max(0, this.pending - STEP);
    }
    this.show();
  }

  /** Pose le joueur sur le plancher le plus proche de `y`, hors des murs et des meubles, à l'arrêt. */
  teleport(x: number, y: number, z: number): void {
    // Une seule position illisible suffirait à perdre le joueur pour de bon.
    if (![x, y, z].every(Number.isFinite)) return;
    const spot = this.findSpot(x, y, z);
    const at = spot ?? { x, y, z };
    this.onGround = spot !== null;
    this.now = { ...at, eye: at.y + EYE_HEIGHT };
    this.before = this.now;
    this.velocity = { x: 0, z: 0 };
    this.wish = { ...this.wish, x: 0, z: 0 };
    this.eyeSpeed = 0;
    this.pending = 0;
    this.worldVersion = this.world.version;
    this.show();
  }

  private show(): void {
    const [{ before, now }, part] = [this, this.pending / STEP];
    // La hauteur saute d'une marche à l'autre avec la position dont on est le plus près.
    this.feet.set(MathUtils.lerp(before.x, now.x, part), part < 0.5 ? before.y : now.y, MathUtils.lerp(before.z, now.z, part));
  }

  private setWish({ forward, strafe, run }: WalkInput, yaw: number): void {
    const [ahead, side] = [finite(forward), finite(strafe)];
    // En diagonale on ne va pas plus vite ; un joystick à moitié poussé va moitié moins vite.
    const speed = (run ? RUN_SPEED : WALK_SPEED) / Math.max(1, Math.hypot(ahead, side));
    const [sin, cos] = [Math.sin(yaw), Math.cos(yaw)];
    this.wish = { x: (cos * side - sin * ahead) * speed, z: (-cos * ahead - sin * side) * speed, yaw };
  }

  private step(): void {
    const from = this.now;
    const gain = 1 - Math.exp(-STEP / INERTIA);
    const slow = this.stairPace();
    const furniture = this.furniture();
    const obstacles = this.obstacles(furniture);
    // `wish` ne change pas : les portes y lisent où l'on veut aller, pas le détour.
    const aim = this.onGround ? sidestep(this.wish, from, { scout: this.scout, floor: this.floor, furniture, solids: obstacles }) : this.wish;
    const vx = this.velocity.x + (aim.x * slow - this.velocity.x) * gain;
    const vz = this.velocity.z + (aim.z * slow - this.velocity.z) * gain;
    const at = this.onGround
      ? this.solver.move(from, vx * STEP, vz * STEP, { obstacles, floor: this.floor })
      : this.touchDown(this.solver.move(from, vx * STEP, vz * STEP, { obstacles }));
    this.velocity = this.realVelocity(from, at, Math.hypot(vx, vz));
    this.before = from;
    this.now = { ...at, eye: this.nextEye(at.y + EYE_HEIGHT) };
  }

  /** Vitesse réellement obtenue : contre un mur on ne garde que la glissade. Une repousse n'accélère jamais. */
  private realVelocity(from: DiscPosition, to: DiscPosition, limit: number): { x: number; z: number } {
    const [x, z] = [(to.x - from.x) / STEP, (to.z - from.z) / STEP];
    const speed = Math.hypot(x, z);
    const scale = speed > limit ? limit / speed : 1;
    return { x: x * scale, z: z * scale };
  }

  /** Sans sol, on se déplace à plat ; dès qu'un plancher passe sous les pieds, on s'y pose. */
  private touchDown(at: DiscPosition): DiscPosition {
    const ground = this.floor(at.x, at.z, at.y);
    this.onGround = ground !== null;
    return ground === null ? at : { ...at, y: ground };
  }

  private stairPace(): number {
    const lag = Math.abs(this.now.eye - EYE_HEIGHT - this.now.y);
    return MathUtils.clamp(1 - ((lag - LAG.free) / LAG.range) * (1 - LAG.slowest), LAG.slowest, 1);
  }

  /** Ressort critique, solution exacte sur un pas, à vitesse bornée. */
  private nextEye(target: number): number {
    const gap = this.now.eye - target;
    const drive = this.eyeSpeed + EYE_STIFFNESS * gap;
    const decay = Math.exp(-EYE_STIFFNESS * STEP);
    const next = target + (gap + drive * STEP) * decay;
    const speed = (next - this.now.eye) / STEP;
    if (Math.abs(speed) > EYE_MAX_SPEED) {
      this.eyeSpeed = Math.sign(speed) * EYE_MAX_SPEED;
      return this.now.eye + this.eyeSpeed * STEP;
    }
    this.eyeSpeed = (this.eyeSpeed - EYE_STIFFNESS * drive * STEP) * decay;
    return next;
  }

  private obstacles(furniture = this.furniture()): readonly Obstacle[] {
    const closed = this.doors?.blockers() ?? [];
    return furniture.length ? [...furniture, ...closed] : closed;
  }

  /**
   * Place libre la plus proche, en vue du point demandé : dans sa pièce, ou devant sa porte si la pièce est pleine, mais
   * pas derrière une cloison. À défaut dans un meuble, dont on peut toujours sortir. Puis au même étage, puis n'importe où.
   */
  private findSpot(x: number, y: number, z: number): DiscPosition | null {
    return this.search(x, y, z, { rise: SAME_FLOOR, inSight: true, obstacles: this.obstacles() })
      ?? this.search(x, y, z, { rise: SAME_FLOOR, inSight: true })
      ?? this.search(x, y, z, { rise: SAME_FLOOR })
      ?? this.search(x, y, z, {});
  }

  private search(x: number, y: number, z: number, { rise = Number.POSITIVE_INFINITY, inSight = false, obstacles = [] }: SpotRules): DiscPosition | null {
    for (let radius = 0; radius <= SEARCH.radius; radius += SEARCH.ring) {
      const count = Math.max(1, Math.ceil((2 * Math.PI * radius) / SEARCH.spacing));
      for (let i = 0; i < count; i++) {
        const angle = (i / count) * 2 * Math.PI;
        const at = this.stand(x + Math.cos(angle) * radius, y, z + Math.sin(angle) * radius, obstacles);
        if (!at || Math.abs(at.y - y) > rise) continue;
        if (inSight && !isInSight(this.world, x, z, at.x, at.z, at.y)) continue;
        // Au milieu d'un mur de pierre, plus épais que le joueur, rien ne le touche : il y resterait enfermé.
        if (!isInsideWall(this.world, at.x, at.z, at.y)) return at;
      }
    }
    return null;
  }

  /** Se tenir debout en (x, z) : plancher le plus proche de `y`, puis hors des murs. */
  private stand(x: number, y: number, z: number, obstacles: readonly Obstacle[]): DiscPosition | null {
    const floor = nearestFloor(this.world, x, z, y);
    const free = floor === null ? null : this.solver.resolve(x, floor, z, obstacles);
    if (floor === null || !free) return null;
    const ground = groundAt(this.world, free.x, free.z, floor);
    // Repoussé jusqu'à une autre marche : le corps doit tenir là aussi.
    if (ground === null || (ground !== floor && !this.solver.resolve(free.x, ground, free.z, obstacles))) return null;
    return { x: free.x, y: ground, z: free.z };
  }
}
