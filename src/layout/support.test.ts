import { describe, expect, test } from 'vitest';
import { placed } from './__fixtures__/boxPlan';
import { bodyAt } from './bodies';
import { carried, carriedPose, restHeight, supportOf } from './support';

const table = placed('table', [1.2, 0.75, 0.8], [2, 1.5], { slot: 'dining_table' });
const shelf = placed('etagere', [1, 1.8, 0.3], [0.5, 1.5], { slot: 'shelf', surfaces: [0.4, 1.1, 1.8] });
const vase = (x: number, y: number, z: number, uid = 'vase') => placed(uid, [0.2, 0.3, 0.2], [x, y], { mount: 'surface', slot: 'decor' }, { z });

describe('restHeight', () => {
  test('un objet posé prend la hauteur du plateau le plus proche de la hauteur voulue', () => {
    expect(restHeight([table, shelf], 2, 1.5, 0.9)).toBe(0.75);
    expect(restHeight([table, shelf], 0.5, 1.5, 1)).toBe(1.1);
    expect(restHeight([table, shelf], 0.5, 1.5, 0.5)).toBe(0.4);
  });

  test('sans hauteur donnée, il va à hauteur de main', () => {
    expect(restHeight([shelf], 0.5, 1.5, undefined)).toBe(1.1);
    expect(restHeight([], 0.5, 1.5, undefined)).toBe(0);
  });

  test('posé par terre sous une table, il reste par terre', () => {
    expect(restHeight([table], 2, 1.5, 0)).toBe(0);
  });

  test('sans meuble dessous, il garde sa hauteur (plan de travail de la maison)', () => {
    expect(restHeight([table], 5, 5, 0.9)).toBe(0.9);
  });

  test('si son meuble vient d’être masqué, il descend au sol au lieu de flotter', () => {
    expect(restHeight([], 2, 1.5, 0.75, [table])).toBe(0);
    expect(restHeight([], 5, 5, 0.75, [table])).toBe(0.75);
  });

  test('un support surélevé compte sa propre hauteur', () => {
    const wallShelf = placed('tablette', [1, 0.04, 0.25], [2, 1.5], { mount: 'wall', slot: 'shelf', surfaces: [0.04] }, { z: 1.4 });
    expect(restHeight([wallShelf], 2, 1.5, 1.3)).toBeCloseTo(1.44, 6);
  });
});

describe('objets portés', () => {
  test('supportOf trouve le meuble qui porte l’objet', () => {
    expect(supportOf([table, shelf], vase(2.2, 1.6, 0.75))?.uid).toBe('table');
    expect(supportOf([table, shelf], vase(2.2, 1.6, 0))).toBeNull();
    expect(supportOf([table, shelf], vase(4, 1.6, 0.75))).toBeNull();
  });

  test('carried liste ce qui est posé sur le meuble, pas ce qui est à côté ou dessous', () => {
    const all = [table, shelf, vase(2.2, 1.6, 0.75, 'dessus'), vase(2.2, 1.6, 0, 'dessous'), vase(3.5, 1.6, 0.75, 'loin')];
    expect(carried(all, table).map((b) => b.uid)).toEqual(['dessus']);
  });

  test('l’objet suit son meuble : même place relative, même rotation relative', () => {
    const item = vase(2.4, 1.5, 0.75);
    const next = bodyAt(table, { x: 3, y: 1, rot: 90, z: 0 });
    const pose = carriedPose(table, next, item);
    expect(pose.x).toBeCloseTo(3, 6);
    expect(pose.y).toBeCloseTo(1.4, 6);
    expect(pose.rot).toBe(90);
    expect(pose.z).toBe(0.75);
  });
});
