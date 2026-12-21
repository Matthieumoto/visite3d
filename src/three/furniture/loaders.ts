/** Chargeurs 3D (glTF, Draco, KTX2) : un seul jeu pour tout le viewer, car chacun ouvre ses propres processus. */
import type { WebGLRenderer } from 'three';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import type { LoadModel } from './models';

const FOLDER = `${import.meta.env.BASE_URL}models/furniture/`;

interface SharedLoaders {
  readonly gltf: GLTFLoader;
  readonly ktx2: KTX2Loader;
  readonly draco: DRACOLoader;
}

let shared: SharedLoaders | null = null;

export function sharedLoaders(renderer: WebGLRenderer): SharedLoaders {
  if (!shared) {
    const draco = new DRACOLoader();
    const ktx2 = new KTX2Loader().detectSupport(renderer);
    shared = { gltf: new GLTFLoader().setDRACOLoader(draco).setKTX2Loader(ktx2), ktx2, draco };
  }
  return shared;
}

export function disposeSharedLoaders(): void {
  shared?.draco.dispose();
  shared?.ktx2.dispose();
  shared = null;
}

/** Lit un meuble de public/models/furniture/. */
export const furnitureLoader = (renderer: WebGLRenderer): LoadModel => async (file) =>
  (await sharedLoaders(renderer).gltf.loadAsync(FOLDER + encodeURIComponent(file))).scene;
