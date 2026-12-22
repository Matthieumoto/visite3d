/** Chargeurs 3D (glTF, Draco) : un seul jeu pour tout le viewer, car chacun ouvre ses propres processus. */
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { LoadModel } from './models';

const FOLDER = `${import.meta.env.BASE_URL}models/furniture/`;

interface SharedLoaders {
  readonly gltf: GLTFLoader;
  readonly draco: DRACOLoader;
}

let shared: SharedLoaders | null = null;

export function sharedLoaders(): SharedLoaders {
  if (!shared) {
    const draco = new DRACOLoader();
    shared = { gltf: new GLTFLoader().setDRACOLoader(draco), draco };
  }
  return shared;
}

export function disposeSharedLoaders(): void {
  shared?.draco.dispose();
  shared = null;
}

/** Lit un meuble de public/models/furniture/. */
export const loadFurniture: LoadModel = async (file) => (await sharedLoaders().gltf.loadAsync(FOLDER + encodeURIComponent(file))).scene;
