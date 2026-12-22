/**
 * La maison chargée, lue d'après la convention de nommage (docs/CONVENTIONS.md) : étages, toit, plafonds, terrain,
 * point de départ. Dit aussi ce qu'on montre selon la vue, écarte les étages en vue éclatée et soulève le toit ou un
 * étage comme un couvercle.
 */
import { Box3, Euler, Quaternion, Vector3, type Mesh, type Object3D } from 'three';
import { kindOf, levelIndexOf, resolveKind, type NodeKind } from '../conventions';

/** Écart entre deux étages en vue éclatée (m). */
export const EXPLODE_GAP = 3.4;
const ROOF_LIFT = 1.6;
/** Vitesse de la vue éclatée (1/s) et distance où l'on considère que c'est fini. */
const EXPLODE_RATE = 7;
const SETTLED = 1e-3;
/** Un étage ou un toit qu'on ôte monte jusque-là (m), en ce temps (s), puis disparaît. */
const LID_HEIGHT = 13;
const LID_SECONDS = 0.9;
/** Un pied posé jusqu'à cette hauteur sous un plancher appartient déjà à cet étage (dernière marche). */
const LEVEL_TOLERANCE = 0.4;
const UNDERGROUND = -0.3;

export interface LevelEntry {
  index: number;
  group: Object3D;
  /** Hauteur d'origine du groupe. */
  baseY: number;
  /** Décalage courant (vue éclatée). */
  offset: number;
  lid: Lid;
}

/** Couvercle : 0 = posé, 1 = ôté. */
interface Lid {
  wanted: boolean;
  t: number;
}

/** Ce que l'on regarde : décide de ce qui est visible. */
export interface HouseView {
  walking: boolean;
  exploded: boolean;
  plan: boolean;
  /** Étage « coupé » : on masque tout ce qui est au-dessus. null = maison entière. */
  focus: number | null;
  roof: boolean;
  hidden: ReadonlySet<number>;
}

interface Raised {
  node: Object3D;
  baseY: number;
  lid: Lid;
}

const laid = (): Lid => ({ wanted: true, t: 0 });
/** Départ et arrivée en douceur. */
const lidHeight = ({ t }: Lid) => LID_HEIGHT * t * t * (3 - 2 * t);

export class HouseModel {
  readonly levels: LevelEntry[] = [];
  /** Emprise de la maison, sans le terrain. */
  readonly bounds = new Box3();
  /** Emprise de la maison et de son terrain. */
  readonly site = new Box3();
  readonly spawn = new Vector3();
  readonly spawnYaw: number = 0;

  private readonly roofs: Raised[] = [];
  private readonly ceilings: Object3D[] = [];
  private readonly terrain: Object3D[] = [];
  private readonly floors = new Map<number, number>();
  private roofLift = 0;

  constructor(readonly root: Object3D) {
    let start: Object3D | null = null;
    root.updateMatrixWorld(true);
    root.traverse((o) => {
      const index = levelIndexOf(o.name);
      if (index !== null) this.levels.push({ index, group: o, baseY: o.position.y, offset: 0, lid: laid() });
      if (isTop(o, 'roof')) this.roofs.push({ node: o, baseY: o.position.y, lid: laid() });
      if (isTop(o, 'ceiling')) this.ceilings.push(o);
      if (isTop(o, 'terrain')) this.terrain.push(o);
      if (!start && kindOf(o.name) === 'spawn') start = o;
      if ((o as Mesh).isMesh) (resolveKind(o) === 'terrain' ? this.site : this.bounds).expandByObject(o, true);
    });
    this.site.union(this.bounds);
    this.levels.sort((a, b) => a.index - b.index);
    for (const { index, group } of this.levels) this.floors.set(index, floorTop(group));

    if (start) {
      (start as Object3D).getWorldPosition(this.spawn);
      this.spawnYaw = new Euler().setFromQuaternion((start as Object3D).getWorldQuaternion(new Quaternion()), 'YXZ').y;
    } else if (!this.bounds.isEmpty()) {
      this.bounds.getCenter(this.spawn).setY(this.floorY(this.levels[0]?.index ?? 0));
    }
  }

  level(index: number): LevelEntry | null {
    return this.levels.find((l) => l.index === index) ?? null;
  }

  /** Hauteur du dessus du sol d'un étage, dans la maison assemblée. */
  floorY(index: number): number {
    return this.floors.get(index) ?? 0;
  }

  /** Étage où se trouve quelqu'un dont les pieds sont à la hauteur `y`. */
  levelAt(y: number): number {
    const under = this.levels.filter((l) => this.floorY(l.index) <= y + LEVEL_TOLERANCE);
    return (under[under.length - 1] ?? this.levels[0])?.index ?? 0;
  }

  /** Vrai pour un sous-sol. */
  isBelowGround(index: number): boolean {
    return this.floorY(index) < UNDERGROUND;
  }

  /** Montre ou cache étages, toit, plafonds et terrain. `smooth` : ce qu'on ôte s'envole au lieu de disparaître (`animate`). */
  show({ walking, plan, focus: wanted, roof, hidden }: HouseView, smooth = false): void {
    const focus = walking ? null : wanted;
    const lay = (node: Object3D, lid: Lid, shown: boolean) => {
      lid.wanted = shown;
      if (!smooth) lid.t = shown ? 0 : 1;
      node.visible = lid.t < 1 || shown;
    };
    for (const l of this.levels) lay(l.group, l.lid, walking || ((focus === null || l.index <= focus) && !hidden.has(l.index)));
    // Vus d'en haut, les plafonds cacheraient les pièces.
    for (const c of this.ceilings) c.visible = walking;
    const topShown = this.levels[this.levels.length - 1]?.lid.wanted ?? true;
    for (const r of this.roofs) lay(r.node, r.lid, walking || (roof && !plan && focus === null && topShown));
    const underground = focus !== null && this.isBelowGround(focus);
    for (const t of this.terrain) t.visible = !underground;
  }

  /** Écarte ou rassemble les étages, soulève ou repose les couvercles. Renvoie vrai tant que ça bouge. */
  animate(dt: number, exploded: boolean, instant: boolean): boolean {
    const step = instant ? 1 : 1 - Math.exp(-dt * EXPLODE_RATE);
    let moving = false;
    const towards = (from: number, to: number) => {
      if (Math.abs(to - from) < SETTLED) return to;
      moving = true;
      return from + (to - from) * step;
    };
    const slide = (node: Object3D, lid: Lid) => {
      const goal = lid.wanted ? 0 : 1;
      if (lid.t === goal) return;
      const by = instant ? 1 : dt / LID_SECONDS;
      lid.t = Math.min(1, Math.max(0, lid.t + (lid.wanted ? -by : by)));
      node.visible = lid.wanted || lid.t < 1;
      moving = true;
    };
    this.levels.forEach((l, i) => {
      slide(l.group, l.lid);
      l.offset = towards(l.offset, exploded ? i * EXPLODE_GAP : 0);
      l.group.position.y = l.baseY + l.offset + lidHeight(l.lid);
    });
    this.roofLift = towards(this.roofLift, exploded ? ROOF_LIFT : 0);
    for (const r of this.roofs) {
      slide(r.node, r.lid);
      r.node.position.y = r.baseY + this.roofLift + lidHeight(r.lid);
    }
    return moving;
  }

  /** Remet tout de suite les étages à leur place. */
  snap(): void {
    this.animate(0, false, true);
    this.animate(0, false, true);
    this.root.updateMatrixWorld(true);
  }

  /** Hauteur supplémentaire occupée par la vue éclatée. */
  get explodedExtra(): number {
    return (this.levels.length - 1) * EXPLODE_GAP + 2;
  }
}

/** Nœud le plus haut portant ce préfixe : c'est lui qu'on cache ou qu'on soulève. */
function isTop(o: Object3D, kind: NodeKind): boolean {
  return kindOf(o.name) === kind && (!o.parent || resolveKind(o.parent) !== kind);
}

function floorTop(group: Object3D): number {
  const box = new Box3();
  group.traverse((o) => { if ((o as Mesh).isMesh && resolveKind(o) === 'floor') box.expandByObject(o, true); });
  return box.isEmpty() ? group.getWorldPosition(new Vector3()).y : box.max.y;
}
