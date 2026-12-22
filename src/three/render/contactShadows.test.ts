import { DataTexture, Group, Matrix4, Quaternion, Vector3, type InstancedMesh } from 'three';
import { describe, expect, test } from 'vitest';
import { ContactShadows, type ShadowCaster } from './contactShadows';

const ATLAS = { cols: 2, rows: 2, margin: 0.3, ids: ['armoire', 'chaise', 'table'] };
const chair: ShadowCaster = { id: 'chaise', x: 1, y: 0, z: -2, rot: Math.PI / 2, half: [0.25, 0.3], strength: 0.3 };

/** Ce que la carte graphique reçoit pour l'ombre n° `i` : sa place, sa taille, sa case dans l'image. */
function drawn(level: Group, i = 0) {
  const mesh = level.children[0] as InstancedMesh;
  const matrix = new Matrix4(), at = new Vector3(), turn = new Quaternion(), size = new Vector3();
  mesh.getMatrixAt(i, matrix);
  matrix.decompose(at, turn, size);
  const cell = mesh.geometry.getAttribute('cell');
  return { count: mesh.count, at, width: size.x, depth: size.z, cell: cell.getX(i) };
}

function shadows(withAtlas = true) {
  const contact = new ContactShadows();
  if (withAtlas) contact.setAtlas(ATLAS, new DataTexture(new Uint8Array(4), 1, 1));
  return { contact, level: new Group() };
}

describe('ombres de contact', () => {
  test('chaque meuble prend l’ombre calculée pour son modèle, à sa vraie taille', () => {
    const { contact, level } = shadows();
    contact.update(0, level, [chair, { ...chair, id: 'table' }]);
    expect(drawn(level)).toMatchObject({ count: 2, cell: 1 });
    expect(drawn(level).width).toBeCloseTo(0.5 + 2 * ATLAS.margin);
    expect(drawn(level).depth).toBeCloseTo(0.6 + 2 * ATLAS.margin);
    expect(drawn(level, 1).cell).toBe(2);
  });

  test('sans image, ou pour un modèle inconnu, un rectangle flou prend le relais', () => {
    const bare = shadows(false);
    bare.contact.update(0, bare.level, [chair]);
    expect(drawn(bare.level).cell).toBe(-1);
    const { contact, level } = shadows();
    contact.update(0, level, [{ ...chair, id: 'inconnu' }]);
    expect(drawn(level).cell).toBe(-1);
  });

  test('sur un tapis, l’ombre passe par-dessus ; à côté, elle reste au sol', () => {
    const { contact, level } = shadows();
    const rug = { x: 1, z: -2.6, rot: 0, half: [0.8, 0.5] as [number, number], top: 0.02 };
    contact.update(0, level, [chair, { ...chair, x: 4 }], [rug]);
    expect(drawn(level).at.y).toBeGreaterThan(rug.top);
    expect(drawn(level, 1).at.y).toBeLessThan(rug.top / 2);
  });

  test('l’ombre n’est ni cliquable, ni prise pour un objet de la maison', () => {
    const { contact, level } = shadows();
    contact.update(0, level, [chair]);
    const mesh = level.children[0] as InstancedMesh;
    const hits: never[] = [];
    mesh.raycast({} as never, hits);
    expect(hits).toHaveLength(0);
    expect(mesh.name).toBe('');
    contact.dispose();
    expect(level.children).toHaveLength(0);
  });
});
