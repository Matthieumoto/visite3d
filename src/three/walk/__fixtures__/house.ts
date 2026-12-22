/**
 * La vraie maison (public/models/vm3562.glb) lue en Node, avec la même hiérarchie que GLTFLoader :
 * noms, matrices et `userData`. Aucun matériau : les tests ne dépendent que des noms d'objets du contrat.
 */
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';
import { NodeIO, type Node, type Primitive } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { BufferAttribute, BufferGeometry, Group, Matrix4, Mesh, Object3D, PropertyBinding, Raycaster, Vector3 } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { realCatalog, realLayout, realPresets } from '../../../layout/__fixtures__/realData';
import { arrange } from '../../../layout/arrangement';
import { levelSpace } from '../../../layout/level';
import { initialState, layoutContext, resolveItems } from '../../../layout/state';
import type { PlanData, PlanOpening, PlanRoom, Point2 } from '../../../types';
import { resolveKind } from '../../conventions';
import { collisionWorldFromScene } from '../CollisionWorld';
import { doorsFromScene } from '../doors';
import type { Obstacle } from '../types';
import { WalkController } from '../WalkController';

const PUBLIC = resolve(import.meta.dirname, '../../../../public');
export const HOUSE_ID = 'vm3562';

function geometryOf(primitive: Primitive): BufferGeometry {
  const geometry = new BufferGeometry();
  const position = primitive.getAttribute('POSITION');
  const points: number[] = [];
  for (let i = 0; i < (position?.getCount() ?? 0); i++) points.push(...(position?.getElement(i, []) ?? []));
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(points), 3));
  const index = primitive.getIndices()?.getArray();
  if (index) geometry.setIndex(new BufferAttribute(new Uint32Array(index), 1));
  return geometry;
}

function objectOf(node: Node): Object3D {
  const parts = node.getMesh()?.listPrimitives().map((p) => new Mesh(geometryOf(p))) ?? [];
  const object: Object3D = parts.length === 1 ? parts[0] : new Object3D();
  if (parts.length > 1) object.add(...parts);
  object.name = PropertyBinding.sanitizeNodeName(node.getName());
  object.position.fromArray(node.getTranslation());
  object.quaternion.fromArray(node.getRotation());
  object.scale.fromArray(node.getScale());
  object.userData = { ...node.getExtras() };
  for (const child of node.listChildren()) object.add(objectOf(child));
  return object;
}

async function readHouse() {
  const draco = createRequire(import.meta.url)('draco3dgltf') as { createDecoderModule(): Promise<unknown> };
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco.createDecoderModule() });
  return { io, doc: await io.read(resolve(PUBLIC, `models/${HOUSE_ID}.glb`)) };
}

/** La même maison, lue par GLTFLoader comme sur le site. Sans Draco ni textures : leur lecture demande un navigateur. */
export async function loadHouseLikeTheSite(): Promise<Group> {
  const { io, doc } = await readHouse();
  for (const texture of doc.getRoot().listTextures()) texture.dispose();
  for (const extension of doc.getRoot().listExtensionsUsed()) {
    if (extension.extensionName === 'KHR_draco_mesh_compression') extension.dispose();
  }
  const bytes = await io.writeBinary(doc);
  return (await new GLTFLoader().parseAsync(bytes.slice().buffer, '')).scene;
}

export async function loadHouse(): Promise<Group> {
  const { doc } = await readHouse();
  const root = new Group();
  for (const s of doc.getRoot().listScenes()) for (const node of s.listChildren()) root.add(objectOf(node));
  root.updateMatrixWorld(true);
  return root;
}

export const loadPlan = (): PlanData => JSON.parse(readFileSync(resolve(PUBLIC, `data/plans/${HOUSE_ID}.json`), 'utf8'));

/** Porte du plan en coordonnées Three.js : milieu, direction du mur, normale. */
export interface PlanDoor {
  name: string;
  x: number;
  y: number;
  z: number;
  dir: Vector3;
  normal: Vector3;
  width: number;
  thickness: number;
  exterior: boolean;
}

export function planDoors(plan: PlanData): PlanDoor[] {
  const doorOf = (o: PlanOpening, y: number, exterior: boolean): PlanDoor => ({
    name: o.name, x: o.at[0], y, z: -o.at[1], width: o.width, thickness: o.thickness, exterior,
    dir: new Vector3(o.dir[0], 0, -o.dir[1]),
    normal: new Vector3(o.dir[1], 0, o.dir[0]),
  });
  return plan.levels.flatMap((level) =>
    level.walls.flatMap((wall) =>
      wall.openings.filter((o) => o.type === 'door').map((o) => doorOf(o, level.z, wall.exterior === true))));
}

/** Plus bas, on marche dessus : même seuil que `FurnitureStage.obstacles` (m). */
const STEP_OVER = 0.15;

/** Les meubles livrés avec la maison, tels qu'on les contourne à pied. `keep` en écarte certains. */
export function realFurniture(keep: (uid: string) => boolean = () => true): Obstacle[] {
  const plan = loadPlan(), { ambiances, furnitureStyles } = realPresets();
  const ctx = layoutContext(realLayout(), realCatalog(), furnitureStyles ?? [], { ambiances, plan });
  const bodies = arrange(resolveItems(ctx, initialState(ctx)), (level) => levelSpace(plan, level));
  return [...bodies.values()].filter(({ uid, mount, size }) => mount === 'floor' && size[1] > STEP_OVER && keep(uid)).flatMap(({ level, pose, feet, size }) => {
    const minY = (plan.levels.find((l) => l.index === level)?.z ?? 0) + pose.z;
    return feet.map(({ x, y, hw, hd }) => ({ x, z: -y, halfX: hw, halfZ: hd, rot: (pose.rot * Math.PI) / 180, minY, maxY: minY + size[1] }));
  });
}

/** Tout ce qu'il faut pour marcher dans la maison, portes fermées. */
export function enter(root: Object3D, obstacles?: () => readonly Obstacle[]) {
  const doors = doorsFromScene(root);
  const walk = new WalkController({ world: collisionWorldFromScene(root), doors, obstacles });
  return { doors, walk };
}

type Segment = [number, number, number, number];

/**
 * Mesure indépendante du solveur : coupe les murs à quatre hauteurs du corps et cherche le trait le plus proche.
 * Les coupes sont gardées par hauteur de pieds (il n'y en a que quelques-unes : planchers et marches).
 */
export function wallGauge(root: Object3D, kinds: readonly string[] = ['wall', 'window', 'railing']) {
  const triangles: Vector3[][] = [];
  root.traverse((o) => {
    if (!(o instanceof Mesh) || !kinds.includes(resolveKind(o))) return;
    const position = o.geometry.attributes.position;
    const index = o.geometry.index;
    const matrix: Matrix4 = o.matrixWorld;
    const at = (i: number) => new Vector3().fromBufferAttribute(position, index ? index.getX(i) : i).applyMatrix4(matrix);
    for (let i = 0; i < (index ? index.count : position.count); i += 3) triangles.push([at(i), at(i + 1), at(i + 2)]);
  });
  const cuts = new Map<string, Segment[]>();

  const cutAt = (y: number): Segment[] =>
    triangles.flatMap((t) => {
      const points: number[] = [];
      for (let i = 0; i < 3; i++) {
        const [a, b] = [t[i], t[(i + 1) % 3]];
        if (a.y > y === b.y > y) continue;
        const u = (y - a.y) / (b.y - a.y);
        points.push(a.x + (b.x - a.x) * u, a.z + (b.z - a.z) * u);
      }
      return points.length === 4 ? [points as Segment] : [];
    });

  return (x: number, feetY: number, z: number): number => {
    const key = feetY.toFixed(3);
    if (!cuts.has(key)) cuts.set(key, [0.45, 0.93, 1.3, 1.62].flatMap((h) => cutAt(feetY + h)));
    let best = Number.POSITIVE_INFINITY;
    for (const [ax, az, bx, bz] of cuts.get(key)!) {
      const dx = bx - ax, dz = bz - az;
      const length2 = dx * dx + dz * dz;
      const u = length2 > 0 ? Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / length2)) : 0;
      const gap = Math.hypot(x - ax - dx * u, z - az - dz * u);
      if (gap < best) best = gap;
    }
    return best;
  };
}

/**
 * Autre mesure indépendante : une porte se voit-elle depuis (x, z) ? De vrais rayons (Raycaster) partent du buste vers
 * 27 points répartis dans la baie, sur toute l'épaisseur du mur ; un seul qui n'est arrêté ni par un mur ni par une vitre suffit.
 */
export function doorSight(root: Object3D) {
  const solids: Object3D[] = [];
  root.traverse((o) => { if (o instanceof Mesh && ['wall', 'window'].includes(resolveKind(o))) solids.push(o); });
  const ray = new Raycaster();
  const [eye, aim] = [new Vector3(), new Vector3()];
  return (door: PlanDoor, x: number, feetY: number, z: number): boolean => {
    eye.set(x, feetY + 1.2, z);
    for (let across = -4; across <= 4; across++) for (const depth of [0, -0.5, 0.5]) {
      aim.set(door.x, eye.y, door.z).addScaledVector(door.dir, (across / 4) * (door.width / 2 - 0.02)).addScaledVector(door.normal, depth * door.thickness);
      ray.far = Math.max(0, eye.distanceTo(aim) - 0.01);
      ray.set(eye, aim.sub(eye).normalize());
      if (!ray.intersectObjects(solids, false).length) return true;
    }
    return false;
  };
}

/** Le point du plan (x, y) est-il dans ce polygone ? */
export const inside = (x: number, y: number, polygon: readonly Point2[]): boolean =>
  polygon.reduce((odd, [ax, ay], i) => {
    const [bx, by] = polygon[(i + 1) % polygon.length];
    return ay > y !== by > y && x < ax + ((y - ay) / (by - ay)) * (bx - ax) ? !odd : odd;
  }, false);

/** Milieu du rectangle qui entoure une pièce. */
export const middleOf = ({ polygon }: PlanRoom): Point2 => {
  const [xs, ys] = [polygon.map((p) => p[0]), polygon.map((p) => p[1])];
  return [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...ys) + Math.max(...ys)) / 2];
};

/** Affiche une mesure quand on lance `WALK_REPORT=1 npx vitest run src/three/walk` (silencieux sinon). */
export function report(label: string, value: string | number): void {
  if (process.env.WALK_REPORT) console.info(`[marche] ${label} : ${value}`);
}

/** Hasard reproductible (mulberry32). */
export function seeded(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
