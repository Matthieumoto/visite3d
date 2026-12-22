/**
 * Réunit tout ce qui ne bouge pas (murs, sols, vitres, toit, terrain…) par étage, par type et par matière : la carte
 * graphique dessine une soixantaine d'objets au lieu de trois cents. Portes et meubles restent séparés.
 *
 * À lancer après la lecture des collisions et des portes, avant HouseModel. Le nom de matière porte la pièce
 * (`wall_default@sejour`) : on la garde dans `userData.room`.
 */
import { BufferGeometry, Float32BufferAttribute, Matrix3, Matrix4, Mesh, Vector3, type Material, type Object3D } from 'three';
import { kindOf, levelIndexOf, resolveKind, type NodeKind } from '../conventions';
import { blocksSun } from '../render/blocksSun';

const STATIC = new Set<NodeKind>(['wall', 'floor', 'ceiling', 'roof', 'window', 'stairs', 'railing', 'terrain']);

interface Batch {
  kind: NodeKind;
  material: Material;
  meshes: Mesh[];
}

/** Pièce portée par un nom de matière (`wall_default@sejour` -> `sejour`). */
export const roomOfMaterial = (name: string): string | undefined => /@(\w+)$/.exec(name)?.[1];

export function mergeStatic(root: Object3D): void {
  root.updateMatrixWorld(true);
  const parents: Object3D[] = [];
  root.traverse((o) => { if (levelIndexOf(o.name) !== null) parents.push(o); });
  // Les étages d'abord ; la racine ramasse ensuite ce qui n'est dans aucun étage (terrain).
  for (const parent of [...parents, root]) mergeInto(parent);
}

function mergeInto(parent: Object3D): void {
  const batches = new Map<string, Batch>();
  parent.traverse((o) => {
    const mesh = o as Mesh;
    if (!mesh.isMesh || mesh.userData.merged || Array.isArray(mesh.material)) return;
    const kind = resolveKind(mesh);
    if (!STATIC.has(kind)) return;
    const key = `${kind}|${mesh.material.name || mesh.material.uuid}`;
    const batch = batches.get(key) ?? { kind, material: mesh.material, meshes: [] };
    batches.set(key, { ...batch, meshes: [...batch.meshes, mesh] });
  });

  const toParent = parent.matrixWorld.clone().invert();
  let serial = 0;
  for (const { kind, material, meshes } of batches.values()) {
    const merged = new Mesh(mergeGeometry(meshes, toParent), material);
    merged.name = `${kind}_reuni_${serial++}`;
    merged.castShadow = blocksSun(material);
    merged.receiveShadow = true;
    merged.userData = { merged: true, room: roomOfMaterial(material.name) };
    for (const mesh of meshes) detach(mesh, parent);
    parent.add(merged);
  }
}

function mergeGeometry(meshes: readonly Mesh[], toParent: Matrix4): BufferGeometry {
  const position: number[] = [], normal: number[] = [], uv: number[] = [], index: number[] = [];
  const v = new Vector3(), matrix = new Matrix4(), normals = new Matrix3();
  for (const mesh of meshes) {
    const { geometry } = mesh;
    const p = geometry.getAttribute('position'), t = geometry.getAttribute('uv');
    if (!geometry.getAttribute('normal')) geometry.computeVertexNormals();
    const n = geometry.getAttribute('normal');
    const first = position.length / 3;
    matrix.multiplyMatrices(toParent, mesh.matrixWorld);
    normals.getNormalMatrix(matrix);
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i).applyMatrix4(matrix);
      position.push(v.x, v.y, v.z);
      v.fromBufferAttribute(n, i).applyMatrix3(normals).normalize();
      normal.push(v.x, v.y, v.z);
      uv.push(t ? t.getX(i) : 0, t ? t.getY(i) : 0);
    }
    const source = geometry.getIndex();
    const corners = source ? source.count : p.count;
    // Un parent en miroir retourne les faces : on inverse leur sens.
    const [second, third] = matrix.determinant() < 0 ? [2, 1] : [1, 2];
    for (let i = 0; i + 2 < corners; i += 3)
      for (const k of [i, i + second, i + third]) index.push(first + (source ? source.getX(k) : k));
  }
  const merged = new BufferGeometry();
  merged.setAttribute('position', new Float32BufferAttribute(position, 3));
  merged.setAttribute('normal', new Float32BufferAttribute(normal, 3));
  merged.setAttribute('uv', new Float32BufferAttribute(uv, 2));
  merged.setIndex(index);
  return merged;
}

/** Retire un maillage, puis les groupes qu'il laisse vides. Ses enfants (une poignée, un meuble) remontent d'un cran. */
function detach(mesh: Mesh, stop: Object3D): void {
  let node: Object3D = mesh;
  for (const child of [...mesh.children]) mesh.parent?.attach(child);
  mesh.geometry.dispose();
  while (node.parent && node !== stop) {
    const up: Object3D = node.parent;
    up.remove(node);
    if (up.children.length || up === stop || kindOf(up.name) === 'level') return;
    node = up;
  }
}
