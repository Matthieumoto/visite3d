/**
 * Prépare des matières une par une, pendant que le visiteur regarde la maison. Allumer les lampes change le calcul de toutes
 * les matières : d'un coup, au premier soir, la carte graphique mettrait plusieurs secondes à s'y mettre.
 */
import type { Material, Mesh, Object3D } from 'three';

/** Entre deux matières, sur un navigateur qui ne dit pas quand il est libre (ms). */
const PAUSE = 50;
/** Un navigateur occupé finit quand même par s'y mettre (ms). */
const PATIENCE = 250;

const whenFree = () => new Promise<void>((done) => {
  if (typeof requestIdleCallback === 'undefined') setTimeout(done, PAUSE);
  else requestIdleCallback(() => done(), { timeout: PATIENCE });
});

/** Ce qui décide du programme de la carte graphique : la matière, et les données de la forme. */
const programsOf = (mesh: Mesh): string[] => {
  const shape = `${Object.keys(mesh.geometry.attributes).sort().join()}:${'isInstancedMesh' in mesh}`;
  return ([mesh.material].flat() as Material[]).map((m) => `${m.uuid}:${shape}`);
};

/** `prepare` reçoit un objet par sorte de matière. `stopped` : la maison est fermée, il n'y a plus rien à faire. */
export async function prepareQuietly(scene: Object3D, prepare: (mesh: Mesh) => void, stopped: () => boolean): Promise<void> {
  const known = new Set<string>(), meshes: Mesh[] = [];
  scene.traverse((o) => {
    if (!(o as Mesh).isMesh) return;
    const fresh = programsOf(o as Mesh).filter((p) => !known.has(p));
    if (fresh.length) meshes.push(o as Mesh);
    fresh.forEach((p) => known.add(p));
  });
  for (const mesh of meshes) {
    await whenFree();
    if (stopped()) return;
    prepare(mesh);
  }
}
