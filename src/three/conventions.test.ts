import { Object3D } from 'three';
import { describe, expect, test } from 'vitest';
import { furnitureRoot, kindOf, levelIndexOf, levelOf, resolveKind } from './conventions';

/** Chaîne de nœuds emboîtés, du plus haut au plus bas ; rend le dernier. */
function nested(...names: string[]): Object3D {
  return names.reduce<Object3D | null>((parent, name) => {
    const node = Object.assign(new Object3D(), { name });
    parent?.add(node);
    return node;
  }, null)!;
}

describe('noms de la maison', () => {
  test('un niveau peut être enterré', () => {
    expect([levelIndexOf('level_0'), levelIndexOf('level_2'), levelIndexOf('level_-1'), levelIndexOf('level_a')]).toEqual([0, 2, -1, null]);
    expect(kindOf('level_-1')).toBe('level');
    expect(levelOf(nested('level_-1', 'wall_cave'))).toBe(-1);
  });

  test('une partie prend la nature de l’objet auquel elle appartient', () => {
    expect(resolveKind(nested('level_0', 'door_ch1', 'poignee'))).toBe('door');
    expect(resolveKind(nested('level_0', 'poignee'))).toBe('other');
  });

  test('un clic sur un morceau de meuble trouve le meuble', () => {
    const leg = nested('level_0', 'furniture_table_160', 'pied');
    expect(furnitureRoot(leg)?.name).toBe('furniture_table_160');
    expect(furnitureRoot(nested('level_0', 'wall_a'))).toBeNull();
  });
});
