/**
 * Murs et sol d'un bien sans plan, lus dans les maillages de la maison : on coupe murs, vitres, garde-corps, escaliers et
 * portes à deux hauteurs, et chaque trait devient un obstacle. Les pièces restent inconnues : rien n'est aimanté.
 */
import { Matrix4, Vector3, type Mesh, type Object3D } from 'three';
import { boundsOf, obbAlong } from '../../layout/geometry';
import type { LevelSpace, Solid } from '../../layout/level';
import { widened } from '../../layout/yard';
import type { Point2 } from '../../types';
import { resolveKind, type NodeKind } from '../conventions';

/** Hauteurs des coupes au-dessus du sol (m) : pied des meubles et plateau des tables. */
const CUTS = [0.12, 0.7];
/** Épaisseur donnée à un trait (m). */
const THICKNESS = 0.02;
/** Deux traits sur la même droite et plus proches que ça n'en font qu'un (m). */
const JOIN = 0.02;
const OBSTACLES = new Set<NodeKind>(['wall', 'window', 'railing', 'stairs', 'door']);
/** Un sol plus près que ça du niveau zéro est de plain-pied avec le jardin (m). */
const GROUND = 0.5;
/** Sol supposé quand la maison n'en montre aucun : on peut poser partout, sauf dans les murs (m). */
const EVERYWHERE: Point2[] = [[-50, -50], [50, -50], [50, 50], [-50, 50]];

/** Sommet dans le repère du plan : x, y, et hauteur au-dessus du sol. */
type Vertex = readonly [number, number, number];

interface Line {
  readonly name: string;
  readonly door: boolean;
  readonly dir: Point2;
  /** Distance signée de la droite à l'origine. */
  readonly offset: number;
  readonly spans: [number, number][];
}

function* trianglesOf(mesh: Mesh, toPlan: (v: Vector3) => Vertex): Generator<[Vertex, Vertex, Vertex]> {
  const position = mesh.geometry.getAttribute('position');
  const index = mesh.geometry.getIndex();
  const vertex = (i: number) => toPlan(new Vector3().fromBufferAttribute(position, index ? index.getX(i) : i));
  const count = index?.count ?? position.count;
  for (let i = 0; i + 2 < count; i += 3) yield [vertex(i), vertex(i + 1), vertex(i + 2)];
}

/** Trait laissé par un triangle dans le plan horizontal de hauteur `z`, ou null. */
function slice(triangle: readonly Vertex[], z: number): [Point2, Point2] | null {
  const points: Point2[] = [];
  triangle.forEach((a, i) => {
    const b = triangle[(i + 1) % 3];
    if (a[2] > z === b[2] > z) return;
    const t = (z - a[2]) / (b[2] - a[2]);
    points.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t]);
  });
  return points.length === 2 && Math.hypot(points[1][0] - points[0][0], points[1][1] - points[0][1]) > 1e-3 ? [points[0], points[1]] : null;
}

/** Range un trait avec ceux de la même droite : les deux triangles d'une face et les deux coupes ne comptent qu'une fois. */
function collect(lines: Map<string, Line>, [a, b]: [Point2, Point2], name: string, door: boolean): void {
  const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
  const sign = b[0] - a[0] > 1e-6 || (Math.abs(b[0] - a[0]) <= 1e-6 && b[1] > a[1]) ? 1 : -1;
  const dir: Point2 = [(sign * (b[0] - a[0])) / length, (sign * (b[1] - a[1])) / length];
  const offset = a[1] * dir[0] - a[0] * dir[1];
  const key = `${door}|${Math.round(Math.atan2(dir[1], dir[0]) * 200)}|${Math.round(offset * 100)}`;
  const line = lines.get(key) ?? { name, door, dir, offset, spans: [] };
  lines.set(key, line);
  const along = [a, b].map((p) => p[0] * line.dir[0] + p[1] * line.dir[1]).sort((p, q) => p - q);
  line.spans.push([along[0], along[1]]);
}

function solidsOf({ name, dir, offset, spans }: Line): Solid[] {
  const merged: [number, number][] = [];
  for (const [from, to] of [...spans].sort((p, q) => p[0] - q[0])) {
    const last = merged[merged.length - 1];
    if (last && from <= last[1] + JOIN) last[1] = Math.max(last[1], to);
    else merged.push([from, to]);
  }
  const at = (t: number): Point2 => [dir[0] * t - dir[1] * offset, dir[1] * t + dir[0] * offset];
  return merged.map(([from, to]) => ({ name, kind: 'wall', box: obbAlong(at(from), at(to), THICKNESS) }));
}

/** `floorY` = hauteur du sol dans le repère du groupe d'étage ; `height` = hauteur sous plafond. */
export function spaceFromMeshes(index: number, level: Object3D, floorY: number, height: number): LevelSpace {
  level.updateWorldMatrix(true, true);
  const toLevel = level.matrixWorld.clone().invert();
  const lines = new Map<string, Line>();
  const floors: Point2[][] = [];
  level.traverse((o) => {
    const mesh = o as Mesh;
    if (!mesh.isMesh || mesh.userData.dynamic) return;
    const kind = resolveKind(mesh);
    if (kind !== 'floor' && !OBSTACLES.has(kind)) return;
    const matrix = new Matrix4().multiplyMatrices(toLevel, mesh.matrixWorld);
    const toPlan = (v: Vector3): Vertex => {
      v.applyMatrix4(matrix);
      return [v.x + level.position.x, -(v.z + level.position.z), v.y - floorY];
    };
    for (const triangle of trianglesOf(mesh, toPlan)) {
      if (kind === 'floor') {
        const [[ax, ay], [bx, by], [cx, cy]] = triangle;
        if (Math.abs((bx - ax) * (cy - ay) - (cx - ax) * (by - ay)) > 1e-4) floors.push([[ax, ay], [bx, by], [cx, cy]]);
        continue;
      }
      for (const cut of CUTS) {
        const line = slice(triangle, cut);
        if (line) collect(lines, line, mesh.name, kind === 'door');
      }
    }
  });
  const all = [...lines.values()];
  const ground = floors.length ? floors : [EVERYWHERE];
  return {
    index, height, floors: ground,
    ground: Math.abs(level.getWorldPosition(new Vector3()).y + floorY) < GROUND,
    bounds: boundsOf(ground),
    garden: widened(boundsOf(ground)),
    solids: all.flatMap(solidsOf),
    pierced: all.filter((l) => !l.door).flatMap(solidsOf).map((s) => s.box),
    passages: [], faces: [], rooms: [],
  };
}
