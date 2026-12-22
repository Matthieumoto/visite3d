/**
 * Géométrie des portes : lecture des battants dans la scène, et questions simples vues du dessus
 * (distance à l'ouverture, le joueur vient-il vers elle, le battant va-t-il le toucher).
 *
 * Angles : ceux de Three.js autour de Y. Un vantail d'angle `a` part de la charnière vers (cos a, -sin a) en (x, z).
 */
import { Box3, Matrix4, Quaternion, Vector3, type Mesh, type Object3D } from 'three';
import { leafOf } from './CollisionWorld';
import type { DoorPlayer, Obstacle } from './types';

export interface Point {
  x: number;
  z: number;
}

/** Un trait vu du dessus. */
export interface Segment {
  from: Point;
  to: Point;
}

/** Un battant : le nœud à tourner et ses mesures en position fermée, en coordonnées du monde. */
export interface Leaf {
  node: Object3D;
  /** Rotation du .glb : position ouverte. */
  rest: Quaternion;
  /** Rotation de fermé vers ouvert, en radians, signée. */
  openAngle: number;
  hinge: Point;
  /** Angle du vantail fermé. */
  closedYaw: number;
  length: number;
  /** Le battant fermé, vu comme un obstacle. */
  box: Obstacle;
}

/** La baie, d'un montant à l'autre. */
export interface Opening {
  from: Point;
  /** Direction du mur. */
  along: Point;
  width: number;
  /** Bas de la porte. */
  baseY: number;
}

const UP = new Vector3(0, 1, 0);
/** Une porte d'un autre étage ne concerne pas le joueur. */
const LEVEL_GAP = 0.6;
/** Jeu maximal entre les deux battants d'une double porte fermée. */
const PAIR_GAP = 0.3;
/** En dessous, le joueur est immobile. */
const MIN_SPEED = 0.1;
/** Part de la vitesse qui doit aller vers le mur : longer un mur n'ouvre pas ses portes. */
const MIN_TOWARD = 0.2;
/** On vise la porte même si on arrive un peu à côté de la baie. */
const AIM_MARGIN = 0.25;
/** Points de la baie à chercher des yeux, en part de sa largeur : un montant peut en cacher un, pas les trois. */
const VIEW_PARTS = [0.5, 0.2, 0.8];

/**
 * Rotation du .glb de chaque battant déjà vu. Sans cette mémoire, un second DoorSystem créé sur la même scène
 * prendrait la position fermée pour la position ouverte.
 */
const restPoses = new WeakMap<Object3D, Quaternion>();

function restPose(node: Object3D): Quaternion {
  const known = restPoses.get(node) ?? node.quaternion.clone();
  restPoses.set(node, known);
  return known;
}

const turned = new Quaternion();

/** Tourne le battant : part = 0 fermé, 1 ouvert. On compose avec le quaternion de repos, jamais avec `rotation.y`. */
export function poseLeaf({ node, rest, openAngle }: Leaf, part: number): void {
  node.quaternion.copy(rest).multiply(turned.setFromAxisAngle(UP, -openAngle * (1 - part)));
  // Si le viewer a figé les matrices, Three.js ne lit plus le quaternion tout seul.
  if (!node.matrixAutoUpdate) node.updateMatrix();
}

/** Boîte du vantail dans le repère du nœud. La poignée et le vitrage ne comptent pas dans l'épaisseur. */
function panelBox(node: Object3D): Box3 {
  const box = new Box3();
  const toNode = new Matrix4();
  const inverse = node.matrixWorld.clone().invert();
  const p = new Vector3();
  leafOf(node)?.traverse((o) => {
    const position = (o as Mesh).isMesh ? (o as Mesh).geometry.getAttribute('position') : null;
    if (!position) return;
    toNode.multiplyMatrices(inverse, o.matrixWorld);
    for (let i = 0; i < position.count; i++) box.expandByPoint(p.fromBufferAttribute(position, i).applyMatrix4(toNode));
  });
  return box.isEmpty() ? new Box3(new Vector3(), new Vector3()) : box;
}

/** Bout du vantail opposé à la charnière, dans le repère du nœud. */
function farEnd(box: Box3): Vector3 {
  const { min, max } = box;
  const [mid, size] = [box.getCenter(new Vector3()), box.getSize(new Vector3())];
  if (size.x >= size.z) return new Vector3(Math.abs(max.x) >= Math.abs(min.x) ? max.x : min.x, mid.y, mid.z);
  return new Vector3(mid.x, mid.y, Math.abs(max.z) >= Math.abs(min.z) ? max.z : min.z);
}

/** Lit un battant et le met en position fermée. */
export function readLeaf(node: Object3D, openAngle: number): Leaf {
  const rest = restPose(node);
  const draft = { node, rest, openAngle } as Leaf;
  poseLeaf(draft, 0);
  node.updateWorldMatrix(true, true);
  const box = panelBox(node);
  const world = node.matrixWorld;
  const hinge = new Vector3().setFromMatrixPosition(world);
  const end = farEnd(box).applyMatrix4(world);
  const center = box.getCenter(new Vector3()).applyMatrix4(world);
  const half = box.getSize(new Vector3()).multiply(new Vector3().setFromMatrixScale(world)).multiplyScalar(0.5);
  const axis = new Vector3(1, 0, 0).transformDirection(world);
  return {
    ...draft,
    hinge: { x: hinge.x, z: hinge.z },
    closedYaw: Math.atan2(hinge.z - end.z, end.x - hinge.x),
    length: Math.hypot(end.x - hinge.x, end.z - hinge.z),
    box: {
      x: center.x, z: center.z, halfX: half.x, halfZ: half.z, rot: Math.atan2(-axis.z, axis.x),
      minY: center.y - half.y, maxY: center.y + half.y,
    },
  };
}

const tipOf = ({ hinge, closedYaw, length }: Leaf, angle = 0): Point => ({
  x: hinge.x + Math.cos(closedYaw + angle) * length,
  z: hinge.z - Math.sin(closedYaw + angle) * length,
});

/** Deux battants d'une même double porte se rejoignent au milieu une fois fermés. */
export function isPair(a: Leaf, b: Leaf): boolean {
  const [p, q] = [tipOf(a), tipOf(b)];
  return Math.hypot(p.x - q.x, p.z - q.z) < PAIR_GAP && Math.abs(a.box.minY - b.box.minY) < LEVEL_GAP;
}

/** Baie d'une porte : de la charnière au bout du vantail, ou d'une charnière à l'autre pour une double porte. */
export function openingOf(leaves: readonly Leaf[]): Opening {
  const ends = leaves.flatMap((leaf) => [leaf.hinge, tipOf(leaf)]);
  let [from, to, width] = [ends[0], ends[0], 0];
  for (const a of ends) {
    for (const b of ends) {
      const length = Math.hypot(b.x - a.x, b.z - a.z);
      if (length > width) [from, to, width] = [a, b, length];
    }
  }
  const along = width > 0 ? { x: (to.x - from.x) / width, z: (to.z - from.z) / width } : { x: 1, z: 0 };
  return { from, along, width, baseY: Math.min(...leaves.map((leaf) => leaf.box.minY)) };
}

export const isSameLevel = (opening: Opening, feetY: number): boolean => Math.abs(feetY - opening.baseY) < LEVEL_GAP;

/** Point de la baie, à une part (0 à 1) de sa largeur. */
export const pointOf = ({ from, along, width }: Opening, part: number): Point => ({ x: from.x + along.x * width * part, z: from.z + along.z * width * part });

/** La porte vue du dessus : sa baie, et chaque battant là où il est (`part` = 0 fermé, 1 ouvert). */
export const outlineOf = (opening: Opening, leaves: readonly Leaf[], part: number): Segment[] =>
  [{ from: opening.from, to: pointOf(opening, 1) }, ...leaves.map((leaf) => ({ from: leaf.hinge, to: tipOf(leaf, leaf.openAngle * part) }))];

export function distanceToSegment({ from, to }: Segment, x: number, z: number): number {
  const [dx, dz] = [to.x - from.x, to.z - from.z];
  const length2 = dx * dx + dz * dz;
  const u = length2 > 0 ? Math.min(1, Math.max(0, ((x - from.x) * dx + (z - from.z) * dz) / length2)) : 0;
  return Math.hypot(x - from.x - dx * u, z - from.z - dz * u);
}

/** Distance vue du dessus entre un point et la baie. */
export const distanceTo = (opening: Opening, x: number, z: number): number =>
  distanceToSegment({ from: opening.from, to: pointOf(opening, 1) }, x, z);

/** Vrai si le joueur voit au moins un bout de la baie. */
export const isInView = (opening: Opening, { sees }: DoorPlayer): boolean =>
  !sees || VIEW_PARTS.some((part) => {
    const { x, z } = pointOf(opening, part);
    return sees(x, z);
  });

/** Ramène un angle entre -π et π. */
const wrap = (angle: number): number => angle - Math.PI * 2 * Math.round(angle / (Math.PI * 2));

/** Écart entre le regard et un trait, en radians : 0 si le regard passe dedans, ou si le joueur ne le donne pas. */
export function gazeGap({ from, to }: Segment, { x, z, yaw }: DoorPlayer): number {
  if (yaw === undefined || !Number.isFinite(yaw)) return 0;
  const [a, b] = [from, to].map((p) => wrap(Math.atan2(x - p.x, z - p.z) - yaw));
  // Un bout de chaque côté du regard, et devant soi : le regard passe entre les deux.
  return a * b <= 0 && Math.abs(a - b) < Math.PI ? 0 : Math.min(Math.abs(a), Math.abs(b));
}

/** Vrai si le joueur veut aller vers la baie : sa vitesse voulue coupe le mur dans l'ouverture. */
export function isHeadingTo({ from, along, width }: Opening, player: DoorPlayer): boolean {
  const { x, z, vx = 0, vz = 0 } = player;
  const speed = Math.hypot(vx, vz);
  if (speed < MIN_SPEED) return false;
  const [px, pz] = [x - from.x, z - from.z];
  const off = pz * along.x - px * along.z;
  const toward = -(vz * along.x - vx * along.z) * Math.sign(off);
  if (toward < speed * MIN_TOWARD) return false;
  const delay = Math.abs(off) / toward;
  const hit = (px + vx * delay) * along.x + (pz + vz * delay) * along.z;
  return hit > -AIM_MARGIN && hit < width + AIM_MARGIN;
}

/** Vrai si le battant s'ouvre du côté où se trouve le point. */
export function opensTowards(leaf: Leaf, { from, along }: Opening, x: number, z: number): boolean {
  const side = (p: Point) => (p.z - from.z) * along.x - (p.x - from.x) * along.z;
  return side(tipOf(leaf, leaf.openAngle)) * side({ x, z }) > 0;
}

/**
 * Le battant toucherait-il un disque en se refermant ? On regarde tout le secteur qu'il lui reste à balayer,
 * de sa position actuelle (`angle`, 0 = fermé) jusqu'à la fermeture : une image très longue ne change rien.
 */
export function wouldHit(leaf: Leaf, angle: number, x: number, z: number, radius: number): boolean {
  const [dx, dz] = [x - leaf.hinge.x, z - leaf.hinge.z];
  // Angle du point dans le sens de l'ouverture.
  const around = wrap((Math.atan2(-dz, dx) - leaf.closedYaw) * Math.sign(angle || leaf.openAngle));
  if (around >= 0 && around <= Math.abs(angle)) return Math.hypot(dx, dz) < leaf.length + radius;
  return [0, angle].some((edge) => distanceToSegment({ from: leaf.hinge, to: tipOf(leaf, edge) }, x, z) < radius);
}
