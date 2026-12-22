/** Les fichiers d'une maison : sa forme, sa lumière intérieure, les matières communes du site. */
import type { Object3D } from 'three';
import type { PlanData, Property } from '../../types';
import { sharedLoaders } from '../furniture/loaders';
import type { LibMaterialFile } from '../render/libMaterials';
import { LightVolume } from '../render/lightVolume';

export interface HouseFiles {
  readonly root: Object3D;
  readonly volume: LightVolume | null;
  readonly library: LibMaterialFile | null;
}

/** public/models/<modèle>, public/data/light/<bien>.bin et public/data/lib-materials.json. Seul le modèle est indispensable. */
export async function loadHouseFiles(base: string, { id, model }: Property, plan: PlanData | null): Promise<HouseFiles> {
  const { gltf: loader, draco } = sharedLoaders();
  // Le décodeur sert dès l'arrivée de la maison : demandé en même temps qu'elle, il ne la retarde pas.
  draco.preload();
  const [gltf, volume, library] = await Promise.all([
    loader.loadAsync(`${base}models/${model}`),
    LightVolume.load(`${base}data/light/${id}.bin`, plan),
    fetch(`${base}data/lib-materials.json`).then((r) => (r.ok ? (r.json() as Promise<LibMaterialFile>) : null)).catch(() => null),
  ]);
  return { root: gltf.scene, volume, library };
}
