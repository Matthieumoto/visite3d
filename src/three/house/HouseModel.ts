/**
 * La maison chargée, lue d'après la convention de nommage (docs/CONVENTIONS.md) : étages, toit, plafonds, terrain,
 * point de départ. Dit aussi ce qu'on montre selon la vue, et écarte les étages en vue éclatée.
 */
import { Box3, Euler, Quaternion, Vector3, type Mesh, type Object3D } from 'three';
import { kindOf, levelIndexOf, resolveKind, type NodeKind } from '../conventions';

/** Écart entre deux étages en vue éclatée (m). */
export const EXPLODE_GAP = 3.4;
const ROOF_LIFT = 1.6;
/** Vitesse de la vue éclatée (1/s) et distance où l'on considère que c'est fini. */
const EXPLODE_RATE = 7;
const SETTLED = 1e-3;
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
}

export class HouseModel {
  readonly levels: LevelEntry[] = [];
  /** Emprise de la maison, sans le terrain. */
  readonly bounds = new Box3();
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
      if (index !== null) this.levels.push({ index, group: o, baseY: o.position.y, offset: 0 });
      if (isTop(o, 'roof')) this.roofs.push({ node: o, baseY: o.position.y });
      if (isTop(o, 'ceiling')) this.ceilings.push(o);
      if (isTop(o, 'terrain')) this.terrain.push(o);
      if (!start && kindOf(o.name) === 'spawn') start = o;
      if ((o as Mesh).isMesh && resolveKind(o) !== 'terrain') this.bounds.expandByObject(o, true);
    });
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

  /** Montre ou cache étages, toit, plafonds et terrain. */
  show({ walking, plan, focus: wanted, roof, hidden }: HouseView): void {
    const focus = walking ? null : wanted;
    for (const l of this.levels) l.group.visible = walking || ((focus === null || l.index <= focus) && !hidden.has(l.index));
    // Vus d'en haut, les plafonds cacheraient les pièces.
    for (const c of this.ceilings) c.visible = walking;
    const topShown = this.levels[this.levels.length - 1]?.group.visible ?? true;
    for (const r of this.roofs) r.node.visible = walking || (roof && !plan && focus === null && topShown);
    const underground = focus !== null && this.isBelowGround(focus);
    for (const t of this.terrain) t.visible = !underground;
  }

  /** Écarte ou rassemble les étages en douceur. Renvoie vrai tant que ça bouge. */
  animate(dt: number, exploded: boolean, instant: boolean): boolean {
    const step = instant ? 1 : 1 - Math.exp(-dt * EXPLODE_RATE);
    let moving = false;
    const towards = (from: number, to: number) => {
      if (Math.abs(to - from) < SETTLED) return to;
      moving = true;
      return from + (to - from) * step;
    };
    this.levels.forEach((l, i) => {
      l.offset = towards(l.offset, exploded ? i * EXPLODE_GAP : 0);
      l.group.position.y = l.baseY + l.offset;
    });
    this.roofLift = towards(this.roofLift, exploded ? ROOF_LIFT : 0);
    for (const r of this.roofs) r.node.position.y = r.baseY + this.roofLift;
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
