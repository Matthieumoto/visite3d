import { describe, expect, it } from 'vitest';
import { Group } from 'three';
import { castersOf, rugsOf } from './groundMarks';
import type { FurnitureDef, Mount } from '../../types';
import type { PlacedItem } from './types';

const placed = (id: string, mount: Mount, height: number, y = 0): PlacedItem => {
  const node = new Group();
  node.position.set(1, y, 2);
  const def = { id, name: id, slot: 'decor', mount, dimensions: [1, height, 1] } as unknown as FurnitureDef;
  return { uid: id, item: { level: 0 }, def, origin: 'layout', node, half: [0.5, 0.5], height, variant: null, materials: [], tintMaterials: [] } as unknown as PlacedItem;
};

describe('marques au sol', () => {
  it('l’ombre d’un meuble posé sur un tapis passe par-dessus le tapis', () => {
    expect(rugsOf([placed('tapis', 'rug', 0.017)])).toEqual([{ x: 1, z: 2, rot: 0, half: [0.5, 0.5], top: 0.017 }]);
  });

  it('un tapis d’éveil à arches, un train ou des chaussures ne soulèvent pas les ombres voisines', () => {
    expect(rugsOf([placed('tapis_eveil', 'rug', 0.519), placed('train_bois', 'rug', 0.09), placed('chaussures', 'rug', 0.185)])).toEqual([]);
  });

  it('seuls les meubles posés au sol ont une ombre de contact', () => {
    const items = [placed('canape', 'floor', 0.8), placed('tapis', 'rug', 0.017), placed('cadre', 'wall', 0.7), placed('vase', 'surface', 0.3)];
    expect(castersOf(items).map((c) => c.id)).toEqual(['canape']);
    expect(rugsOf(items)).toHaveLength(1);
  });
});
