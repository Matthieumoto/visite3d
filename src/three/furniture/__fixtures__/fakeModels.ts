/** Modèles 3D de test : de simples boîtes, sans réseau ni WebGL (jamais importé par le site). */
import { BoxGeometry, Float32BufferAttribute, Group, Mesh, MeshStandardMaterial, type Material, type Object3D } from 'three';
import type { LoadModel } from '../models';

export interface FakeModel {
  /** Taille du fichier [x, y, z] (m). */
  size?: [number, number, number];
  /** Décalage de l'origine dans le fichier. */
  offset?: [number, number, number];
  /** Un maillage par matière. */
  materials?: string[];
  /** Ombres de coin dans les sommets, comme les meubles maison. */
  vertexColors?: boolean;
}

export function fakeModel({ size = [1, 1, 1], offset = [0, 0, 0], materials = ['bois'], vertexColors = true }: FakeModel = {}): Group {
  const root = new Group();
  root.name = 'Scene';
  for (const name of materials) {
    const geometry = new BoxGeometry(...size).translate(...offset);
    if (vertexColors) geometry.setAttribute('color', new Float32BufferAttribute(new Float32Array(geometry.getAttribute('position').count * 3).fill(0.9), 3));
    const mesh = new Mesh(geometry, new MeshStandardMaterial({ name, color: '#e7e7e7' }));
    mesh.name = 'door_interne';
    root.add(mesh);
  }
  return root;
}

export interface FakeLoader {
  load: LoadModel;
  /** Fichiers demandés, dans l'ordre. */
  asked: string[];
  /** Laisse finir les chargements retenus par `hold` : tous, ou seulement ces fichiers. */
  release(...files: string[]): void;
}

/** Chargeur de test. `broken` : fichiers introuvables. `hold` : retient chaque chargement jusqu'à `release()`. */
export function fakeLoader({ models = {}, broken = [], hold = false }: { models?: Record<string, FakeModel>; broken?: string[]; hold?: boolean } = {}): FakeLoader {
  const asked: string[] = [];
  const waiting = new Map<string, () => void>();
  return {
    asked,
    release: (...files) => {
      for (const [file, go] of [...waiting]) {
        if (files.length && !files.includes(file)) continue;
        waiting.delete(file);
        go();
      }
    },
    load: async (file) => {
      asked.push(file);
      if (hold) await new Promise<void>((go) => { waiting.set(file, go); });
      if (broken.includes(file)) throw new Error(`404 ${file}`);
      return fakeModel(models[file]);
    },
  };
}

/** Toutes les matières d'un objet, sans doublon. */
export function materialsOf(root: Object3D): Material[] {
  const found = new Set<Material>();
  root.traverse((o) => { if ((o as Mesh).isMesh) found.add((o as Mesh).material as Material); });
  return [...found];
}

/** Compte les libérations de mémoire (géométries, matières, images). */
export function countDisposals(targets: Iterable<{ addEventListener(type: 'dispose', listener: () => void): void }>): () => number {
  let freed = 0;
  for (const t of targets) t.addEventListener('dispose', () => { freed += 1; });
  return () => freed;
}
