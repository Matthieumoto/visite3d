/** Formes simples pour les tests de la marche : petites maisons en boîtes, portes au format du .glb. */
import { BoxGeometry, Mesh, Object3D, Quaternion, Vector3 } from 'three';
import { CollisionWorld } from '../CollisionWorld';

type Range = [number, number];

/** Boîte donnée par ses bornes, matrice monde à jour. */
export function box(x: Range, y: Range, z: Range, name = 'wall_test'): Mesh {
  const mesh = new Mesh(new BoxGeometry(x[1] - x[0], y[1] - y[0], z[1] - z[0]));
  mesh.name = name;
  mesh.position.set((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2);
  mesh.updateMatrixWorld(true);
  return mesh;
}

/** Dalle de 20 cm dont le dessus est à la hauteur `y`. */
export const slab = (x: Range, z: Range, y = 0): Mesh => box(x, [y - 0.2, y], z, 'floor_test');

export function worldOf(...meshes: Mesh[]): CollisionWorld {
  const world = new CollisionWorld();
  for (const mesh of meshes) world.addMesh(mesh);
  world.build();
  return world;
}

/** Balustres seuls (2,5 cm, tous les 12 cm), sans main courante : le cas que l'ancien rayon central laissait passer. */
export function balusters(x: number, z: Range, y: Range = [0, 0.95]): Mesh[] {
  const count = Math.round((z[1] - z[0]) / 0.12);
  return Array.from({ length: count + 1 }, (_, i) => {
    const at = z[0] + ((z[1] - z[0]) * i) / count;
    return box([x - 0.0125, x + 0.0125], y, [at - 0.0125, at + 0.0125], 'railing_test');
  });
}

/** Volée droite de marches fines (4,5 cm) qui monte vers -Z à partir de z = 0, puis palier. */
export function openStairs(steps = 15, rise = 0.18, tread = 0.28, width = 1): Mesh[] {
  const half = width / 2;
  const treads = Array.from({ length: steps - 1 }, (_, i) =>
    box([-half, half], [rise * (i + 1) - 0.045, rise * (i + 1)], [-(i + 1) * tread, -i * tread], 'stairs_test'));
  const top = steps * rise;
  return [...treads, slab([-3, 3], [-(steps - 1) * tread - 4, -(steps - 1) * tread], top)];
}

export interface DoorShape {
  name: string;
  /** Charnière. */
  at?: [number, number, number];
  /** Direction du vantail fermé (degrés autour de Y). */
  wallDeg?: number;
  openDeg?: number;
  width?: number;
  height?: number;
  /** Pièces du vantail en plus du panneau. */
  parts?: ('glass' | 'handle')[];
}

/** Porte au format du .glb : racine à la charnière en position ouverte, vantail le long de +X. */
export function door({ name, at = [0, 0, 0], wallDeg = 0, openDeg = 75, width = 0.8, height = 2.1, parts = [] }: DoorShape): Object3D {
  const root = new Object3D();
  root.name = `door_${name}`;
  root.position.set(...at);
  // Comme GLTFLoader : la rotation arrive par un quaternion, l'Euler est recalculé derrière.
  root.quaternion.copy(new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), ((wallDeg + openDeg) * Math.PI) / 180));
  root.userData = { openDeg };
  for (const part of ['leaf', ...parts]) {
    const thickness = part === 'handle' ? 0.12 : 0.04;
    const mesh = new Mesh(new BoxGeometry(part === 'leaf' ? width : 0.1, height, thickness));
    mesh.name = `door_${name}_${part}`;
    mesh.position.set(width / 2, height / 2, 0);
    root.add(mesh);
  }
  return root;
}

export function scene(...children: Object3D[]): Object3D {
  const root = new Object3D();
  root.name = 'level_0';
  root.add(...children);
  root.updateMatrixWorld(true);
  return root;
}
