/**
 * Un objet qu'on vient de poser se voit-il d'ici ? Sinon, on l'amène sous les yeux : à pied on tourne la tête, d'en haut on va
 * se placer devant lui. Vu de l'autre côté, le mur où il s'adosse le cacherait ; et une terrasse, le toit.
 */
import { MathUtils, Vector3 } from 'three';
import type { Point2 } from '../types';
import type { PlacedItem } from './furniture/types';
import type { HouseViewer } from './HouseViewer';

export type Viewer = Pick<HouseViewer, 'camera' | 'renderer' | 'orbit' | 'getMode' | 'lookAt' | 'planPointAt' | 'teleport' | 'feet'>;

/** Dehors, ce n'est plus un mur mais la maison entière qui cache : `behind`, côté jardin. */
export interface Setting {
  outside: boolean;
  behind: boolean;
}

/** Plus près du bord que ça, un objet est à moitié coupé (l'écran va de -1 à 1). */
const EDGE = 0.05;
/** Plus petit que ça, il ne se remarque pas (part de la hauteur de l'écran). */
const TINY = 0.04;
/** Ce qu'on touche si près de lui, c'est encore lui (m). */
const SKIN = 0.1;
/** D'où l'on regarde un objet tourné vers la rue : presque au-dessus, un peu de biais, comme une pièce. */
const IN_FRONT = new Vector3(0.28, 1, 0.52).normalize();
const UP = new Vector3(0, 1, 0);
/** Ce qu'on montre autour de lui (m), et la place laissée au bord. */
const AROUND = 2.2, MARGIN = 1.35;

const slopeOf = ({ camera }: Viewer): number => Math.tan(MathUtils.degToRad(camera.fov / 2));
const centreOf = ({ node, height }: PlacedItem): Vector3 => node.getWorldPosition(new Vector3()).add(new Vector3(0, height / 2, 0));

/** Le regard qui va vers lui s'arrête-t-il avant, sur un mur, un toit, un arbre ? Mesuré vu de dessus. */
function isHidden(viewer: Viewer, { half, node }: PlacedItem, centre: Vector3, x: number, y: number): boolean {
  const { left, top, width, height } = viewer.renderer.domElement.getBoundingClientRect(), eye = viewer.camera.position;
  const hit = viewer.planPointAt(left + ((x + 1) / 2) * width, top + ((1 - y) / 2) * height);
  if (!hit) return false;
  const [dx, dy] = [hit.at[0] - centre.x, hit.at[1] + centre.z], turn = node.rotation.y, c = Math.cos(turn), s = Math.sin(turn);
  if (Math.abs(dx * c + dy * s) <= half[0] + SKIN && Math.abs(dy * c - dx * s) <= half[1] + SKIN) return false;
  return Math.hypot(hit.at[0] - eye.x, hit.at[1] + eye.z) < Math.hypot(centre.x - eye.x, centre.z - eye.z);
}

export function isInSight(viewer: Viewer, placed: PlacedItem): boolean {
  const { camera } = viewer, { view } = camera;
  camera.updateMatrixWorld();
  placed.node.updateWorldMatrix(true, true);   // à peine posé, il n'a pas encore été dessiné
  const centre = centreOf(placed), size = Math.max(2 * placed.half[0], 2 * placed.half[1], placed.height);
  if (size < TINY * 2 * slopeOf(viewer) * centre.distanceTo(camera.position)) return false;
  // Les volets décalent la vue de la moitié de leur taille (voir HouseViewer.recenter).
  const right = view?.enabled ? (4 * view.offsetX) / view.fullWidth : 0, bottom = view?.enabled ? (4 * view.offsetY) / view.fullHeight : 0;
  const { x, y, z } = centre.clone().project(camera);
  const framed = z < 1 && x > EDGE - 1 && x < 1 - right - EDGE && y > bottom + EDGE - 1 && y < 1 - EDGE;
  return framed && !isHidden(viewer, placed, centre, x, y);
}

/** Va se placer devant un objet tourné vers `facing` (rad, 0 = la rue), assez loin pour voir ce qui l'entoure. */
function standBefore(viewer: Viewer, placed: PlacedItem, facing: number): void {
  const { aspect, view } = viewer.camera, centre = centreOf(placed);
  const free = Math.min(1, view?.enabled ? (view.fullWidth - 2 * view.offsetX) / view.fullHeight : aspect);
  const distance = (MARGIN * (Math.hypot(...placed.half) + AROUND)) / free / slopeOf(viewer);
  const from = IN_FRONT.clone().applyAxisAngle(UP, facing);
  viewer.orbit.go(centre.clone().addScaledVector(from, distance), centre, true);
}

/** Montre un objet s'il ne se voit pas. `stance` : où reculer quand il est aux pieds du visiteur. Vrai si la vue a dû bouger. */
export function reveal(viewer: Viewer, placed: PlacedItem, { outside, behind }: Setting, stance: Point2 | null = null): boolean {
  if (stance) viewer.teleport(stance[0], viewer.feet.y, -stance[1]);
  else if (isInSight(viewer, placed)) return false;
  if (viewer.getMode() === 'walk') viewer.lookAt(placed.uid);
  else standBefore(viewer, placed, outside ? (behind ? Math.PI : 0) : placed.node.rotation.y);
  return true;
}
