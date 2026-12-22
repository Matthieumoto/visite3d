import { Box3, BufferGeometry, DataTexture, Material, Mesh, MeshStandardMaterial, Vector3, type Object3D } from 'three';
import { describe, expect, test, vi } from 'vitest';
import { fakeDef } from '../../layout/__fixtures__/realData';
import { countDisposals, fakeLoader, fakeModel, materialsOf } from './__fixtures__/fakeModels';
import { FurnitureModels, type LibMaterial } from './models';

const buffet = fakeDef('buffet', { dimensions: [1, 0.8, 0.5] });
const boxOf = (o: Object3D) => new Box3().setFromObject(o, true);
const rounded = (v: Vector3) => v.toArray().map((n) => Math.round(n * 1000) / 1000 + 0);
const meshes = (o: Object3D) => {
  const found: Mesh[] = [];
  o.traverse((c) => { if ((c as Mesh).isMesh) found.push(c as Mesh); });
  return found;
};

/** Prépare et crée un exemplaire. */
async function copyOf(models: FurnitureModels, def = buffet, color?: string) {
  expect(await models.prepare(def)).toBe(true);
  const copy = models.create(def)!;
  return { copy, ...models.paint(copy, color) };
}

describe('charger', () => {
  test('un fichier n’est chargé qu’une fois ; les exemplaires partagent formes et matières', async () => {
    const loader = fakeLoader();
    const models = new FurnitureModels(loader.load);
    expect(models.isReady(buffet)).toBe(false);
    expect(models.create(buffet)).toBeNull();
    const [one, two] = await Promise.all([copyOf(models), copyOf(models)]);
    expect(loader.asked).toEqual(['buffet.glb']);
    expect(models.isReady(buffet)).toBe(true);
    expect(one.copy.node).not.toBe(two.copy.node);
    expect(meshes(one.copy.node)[0].geometry).toBe(meshes(two.copy.node)[0].geometry);
    expect(meshes(one.copy.node)[0].material).toBe(meshes(two.copy.node)[0].material);
  });

  test('un modèle introuvable est signalé une fois et ne gêne pas les autres', async () => {
    const loader = fakeLoader({ broken: ['absent.glb'] });
    const onError = vi.fn();
    const models = new FurnitureModels(loader.load, { onError });
    const absent = fakeDef('absent');
    expect(await Promise.all([models.prepare(absent), models.prepare(buffet)])).toEqual([false, true]);
    expect(await models.prepare(absent)).toBe(false);
    expect([models.hasFailed(absent), models.hasFailed(buffet), models.create(absent)]).toEqual([true, false, null]);
    expect(onError).toHaveBeenCalledTimes(1);
    expect(models.failures.map((d) => d.id)).toEqual(['absent']);
    expect(loader.asked.filter((f) => f === 'absent.glb')).toHaveLength(1);
    await models.prepare(absent, true);
    models.retry();
    expect(models.failures).toEqual([]);
    await models.prepare(absent);
    expect(loader.asked.filter((f) => f === 'absent.glb')).toHaveLength(3);
  });

  test('un modèle qui finit par arriver n’est plus en échec', async () => {
    const broken = ['buffet.glb'];
    const models = new FurnitureModels(fakeLoader({ broken }).load);
    expect(await models.prepare(buffet)).toBe(false);
    broken.pop();
    expect(await models.prepare(buffet)).toBe(false);
    expect(await models.prepare(buffet, true)).toBe(true);
    expect([models.failures, models.hasFailed(buffet), models.isReady(buffet)]).toEqual([[], false, true]);
  });

  test('on sait quels modèles sont en route', async () => {
    const loader = fakeLoader({ hold: true });
    const models = new FurnitureModels(loader.load);
    expect(models.isLoading(buffet)).toBe(false);
    const pending = models.prepare(buffet);
    expect(models.isLoading(buffet)).toBe(true);
    loader.release();
    await pending;
    expect(models.isLoading(buffet)).toBe(false);
  });

  test('quelques fichiers à la fois, dans l’ordre demandé ; une nouvelle demande passe devant', async () => {
    const loader = fakeLoader({ hold: true });
    const models = new FurnitureModels(loader.load, { atOnce: 2 });
    const [a, b, c, d] = ['a', 'b', 'c', 'd'].map((id) => fakeDef(id));
    const all = models.prepareAll([a, b, c, d]);
    expect(loader.asked).toEqual(['a.glb', 'b.glb']);
    const urgent = models.prepare(d);
    loader.release('a.glb');
    await all[0];
    await Promise.resolve();
    expect(loader.asked).toEqual(['a.glb', 'b.glb', 'd.glb']);
    loader.release();
    await new Promise((r) => setTimeout(r));
    loader.release();
    expect(await Promise.all([...all, urgent])).toEqual([true, true, true, true, true]);
    expect(loader.asked).toEqual(['a.glb', 'b.glb', 'd.glb', 'c.glb']);
  });

  test('un meuble n’est prêt qu’avec les images de ses matières : il n’apparaît jamais noir', async () => {
    let arrive!: () => void;
    const dress = vi.fn(() => new Promise<void>((done) => { arrive = done; }));
    const loader = fakeLoader({ models: { 'buffet.glb': { materials: ['lib_oak', 'tint_linen', 'lib_oak', 'acier'] } } });
    const models = new FurnitureModels(loader.load, { dress });
    const pending = models.prepare(buffet);
    await new Promise((r) => setTimeout(r));
    expect(dress.mock.calls).toEqual([[['oak', 'linen']]]);
    expect([models.isReady(buffet), models.isLoading(buffet)]).toEqual([false, true]);
    arrive();
    expect([await pending, models.isReady(buffet)]).toEqual([true, true]);
  });

  test('fermé pendant que des fichiers attendent leur tour : personne ne reste en attente', async () => {
    const loader = fakeLoader({ hold: true });
    const models = new FurnitureModels(loader.load, { atOnce: 1 });
    const [a, b] = models.prepareAll([fakeDef('a'), fakeDef('b')]);
    models.dispose();
    expect(await b).toBe(false);
    loader.release();
    expect(await a).toBe(false);
    expect(loader.asked).toEqual(['a.glb']);
  });

  test('un fichier vide compte comme introuvable', async () => {
    const models = new FurnitureModels(async () => fakeModel({ materials: [] }), { onError: () => {} });
    expect(await models.prepare(buffet)).toBe(false);
  });
});

describe('mettre en forme', () => {
  test('taille du catalogue, centré, posé au sol, quel que soit le fichier', async () => {
    const loader = fakeLoader({ models: { 'buffet.glb': { size: [102, 78, 51], offset: [30, -12, 7] } } });
    const { copy } = await copyOf(new FurnitureModels(loader.load));
    const box = boxOf(copy.node);
    expect(rounded(box.min)).toEqual([-0.5, 0, -0.25]);
    expect(rounded(box.max)).toEqual([0.5, 0.8, 0.25]);
  });

  test('un modèle tourné dans son fichier est remis de face avant d’être mesuré', async () => {
    const turned = fakeDef('tourne', { dimensions: [2, 0.8, 0.5], fileRotation: 90 });
    const loader = fakeLoader({ models: { 'tourne.glb': { size: [0.5, 0.8, 2] } } });
    const { copy } = await copyOf(new FurnitureModels(loader.load), turned);
    expect(rounded(boxOf(copy.node).getSize(new Vector3()))).toEqual([2, 0.8, 0.5]);
  });

  test('un objet tout plat garde son épaisseur nulle', async () => {
    const poster = fakeDef('affiche', { dimensions: [0.6, 0.8, 0.02], mount: 'wall' });
    const loader = fakeLoader({ models: { 'affiche.glb': { size: [0.3, 0.4, 0] } } });
    const { copy } = await copyOf(new FurnitureModels(loader.load), poster);
    expect(rounded(boxOf(copy.node).getSize(new Vector3()))).toEqual([0.6, 0.8, 0]);
  });

  test('les noms du fichier ne se confondent pas avec ceux de la maison, et l’objet porte ombre', async () => {
    const { copy } = await copyOf(new FurnitureModels(fakeLoader().load));
    copy.node.traverse((o) => expect(o.name).toBe(''));
    for (const m of meshes(copy.node)) expect([m.castShadow, m.receiveShadow]).toEqual([true, true]);
  });
});

describe('matières', () => {
  const own = { 'buffet.glb': { materials: ['lib_oak', 'tint_lacquer', 'cuir'] } };

  /** Matières communes du site : une seule par nom et couleur. */
  function common() {
    const known = new Map<string, MeshStandardMaterial>();
    const library: LibMaterial = (name, color) => {
      if (name === 'inconnue') return null;
      const key = `${name}|${color ?? ''}`;
      if (!known.has(key)) known.set(key, new MeshStandardMaterial({ name: key, color: color ?? '#ffffff' }));
      return known.get(key)!;
    };
    return { known, library };
  }

  test('une partie en verre ne porte pas ombre, même si le fichier la dit opaque', async () => {
    const library: LibMaterial = (name) => new MeshStandardMaterial({ name, transparent: name === 'glass' });
    const models = new FurnitureModels(fakeLoader({ models: { 'buffet.glb': { materials: ['lib_oak', 'lib_glass'] } } }).load, { library });
    const { copy } = await copyOf(models, buffet);
    expect(meshes(copy.node).map((m) => m.castShadow)).toEqual([true, false]);
  });

  test('« lib_ » et « tint_ » prennent les matières communes du site, la teinte suit le coloris', async () => {
    const { library, known } = common();
    const models = new FurnitureModels(fakeLoader({ models: own }).load, { library });
    const { copy, materials, tintMaterials } = await copyOf(models, buffet, '#aa0000');
    expect(materialsOf(copy.node).map((m) => m.name)).toEqual(['oak|', 'lacquer|#aa0000', 'cuir']);
    // Les matières communes ne sont pas à nous : on ne les donne à personne pour les modifier.
    expect(materials.map((m) => m.name)).toEqual(['cuir']);
    expect(tintMaterials).toEqual([]);
    models.paint(copy, '#00aa00');
    expect(materialsOf(copy.node).map((m) => m.name)).toEqual(['oak|', 'lacquer|#00aa00', 'cuir']);
    expect(`#${known.get('lacquer|#aa0000')!.color.getHexString()}`).toBe('#aa0000');
  });

  test('un maillage sans ombres de coin reçoit des sommets blancs : sinon il serait noir', async () => {
    const { library } = common();
    const loader = fakeLoader({ models: { 'buffet.glb': { materials: ['lib_oak'], vertexColors: false } } });
    const { copy } = await copyOf(new FurnitureModels(loader.load, { library }));
    const color = meshes(copy.node)[0].geometry.getAttribute('color');
    expect([color.getX(0), color.getY(3), color.getZ(5)]).toEqual([1, 1, 1]);
  });

  test('sans matière commune, on teinte une copie, une seule par couleur', async () => {
    const models = new FurnitureModels(fakeLoader({ models: { 'buffet.glb': { materials: ['tint_inconnue', 'cuir'] } } }).load, { library: common().library });
    const [red, redAgain, blue] = [await copyOf(models, buffet, '#aa0000'), await copyOf(models, buffet, '#aa0000'), await copyOf(models, buffet, '#0000aa')];
    expect(red.tintMaterials[0]).toBe(redAgain.tintMaterials[0]);
    expect(red.tintMaterials[0]).not.toBe(blue.tintMaterials[0]);
    expect(`#${red.tintMaterials[0].color.getHexString()}`).toBe('#aa0000');
    expect(red.materials).toHaveLength(2);
    expect(red.materials[1]).toBe(blue.materials[1]);
  });

  test('la couleur d’origine du fichier ne crée pas de copie', async () => {
    const models = new FurnitureModels(fakeLoader({ models: { 'buffet.glb': { materials: ['tint_bois'] } } }).load);
    const [plain, same] = [await copyOf(models), await copyOf(models, buffet, '#E7E7E7')];
    expect(plain.tintMaterials[0]).toBe(same.tintMaterials[0]);
  });
});

describe('libérer la mémoire', () => {
  test('tout ce qui a été créé est libéré, pas les matières communes', async () => {
    const image = new DataTexture(new Uint8Array(4), 1, 1);
    const shared = new MeshStandardMaterial({ name: 'commune' });
    const models = new FurnitureModels(async () => {
      const model = fakeModel({ materials: ['lib_oak', 'tint_inconnue', 'cuir'] });
      (materialsOf(model)[2] as MeshStandardMaterial).map = image;
      return model;
    }, { library: (name) => (name === 'oak' ? shared : null) });
    const { copy } = await copyOf(models, fakeDef('tv', { slot: 'media', dimensions: [1.6, 0.5, 0.4] }), '#123456');
    const mine: (BufferGeometry | Material)[] = [...new Set(meshes(copy.node).map((m) => m.geometry)), ...materialsOf(copy.node).filter((m) => m !== shared)];
    const freed = countDisposals([...mine, image]);
    const keptShared = countDisposals([shared]);
    models.dispose();
    expect(freed()).toBe(mine.length + 1);
    expect(keptShared()).toBe(0);
  });

  test('un modèle qui arrive après la fermeture est libéré aussitôt', async () => {
    const loader = fakeLoader({ hold: true });
    const freed = vi.spyOn(BufferGeometry.prototype, 'dispose');
    const models = new FurnitureModels(loader.load);
    const pending = models.prepare(buffet);
    models.dispose();
    expect(freed).not.toHaveBeenCalled();
    loader.release();
    expect(await pending).toBe(false);
    expect(freed).toHaveBeenCalled();
    expect(models.create(buffet)).toBeNull();
    freed.mockRestore();
  });
});
