import { BoxGeometry, Group, InstancedMesh, Mesh, MeshBasicMaterial, PlaneGeometry, type Material } from 'three';
import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { prepareQuietly } from './prepareQuietly';

beforeEach(() => { vi.useFakeTimers(); });
afterEach(() => { vi.useRealTimers(); });

const [wood, glass] = [new MeshBasicMaterial(), new MeshBasicMaterial()];
const [box, plane] = [new BoxGeometry(), new PlaneGeometry()];
const bare = new BoxGeometry().deleteAttribute('uv');

async function prepared(scene: Group, stopped: () => boolean = () => false): Promise<Mesh[]> {
  const meshes: Mesh[] = [];
  const done = prepareQuietly(scene, (mesh) => meshes.push(mesh), stopped);
  expect(meshes).toEqual([]);
  await vi.runAllTimersAsync();
  await done;
  return meshes;
}

describe('préparer les matières sans se presser', () => {
  test('une seule fois par matière, même cachée ; les objets sans matière ne comptent pas', async () => {
    const [a, b, c] = [new Mesh(box, wood), new Mesh(plane, wood), new Mesh(box, glass)];
    c.visible = false;
    expect(await prepared(new Group().add(a, new Group().add(b, c)))).toEqual([a, c]);
  });

  test('la même matière compte deux fois si la forme n’a pas les mêmes données, ou est répétée', async () => {
    const [a, b, c] = [new Mesh(box, wood), new Mesh(bare, wood), new InstancedMesh(box, wood, 3)];
    expect(await prepared(new Group().add(a, b, c))).toEqual([a, b, c]);
  });

  test('plusieurs matières sur un objet : il suffit d’une nouvelle', async () => {
    const [a, b] = [new Mesh(box, wood), new Mesh(box, [wood, glass] as Material[])];
    expect(await prepared(new Group().add(a, b, new Mesh(box, glass)))).toEqual([a, b]);
  });

  test('s’arrête dès que la maison est fermée', async () => {
    let left = 1;
    expect(await prepared(new Group().add(new Mesh(box, wood), new Mesh(box, glass)), () => left-- <= 0)).toHaveLength(1);
  });
});
