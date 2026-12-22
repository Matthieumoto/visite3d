import { describe, expect, it } from 'vitest';
import { Box3, Group, Vector3 } from 'three';
import { canBeSeen, type Seen, type Sight } from './visibility';

const HOUSE = new Box3(new Vector3(-5, 0, -4), new Vector3(6, 7, 5));
const at = (x: number, z: number, size: number, level = 0): Seen => {
  const node = new Group();
  node.position.set(x, 0, z);
  return { item: { level }, node, half: [size / 2, size / 4], height: size / 3 };
};
const look = (over: Partial<Sight> = {}): Sight => ({ levels: null, closed: HOUSE, eye: new Vector3(0, 6, 24), finest: 30, ...over });

describe('canBeSeen', () => {
  it('à pied, cache les meubles d’un étage qu’on ne voit pas', () => {
    const sight = look({ levels: new Set([1]), closed: null });
    expect(canBeSeen(at(0, 0, 2, 0), sight)).toBe(false);
    expect(canBeSeen(at(0, 0, 2, 1), sight)).toBe(true);
  });

  it('maison fermée vue de loin : on garde le canapé, pas la tasse', () => {
    expect(canBeSeen(at(0, 0, 2.2), look())).toBe(true);
    expect(canBeSeen(at(0, 0, 0.12), look())).toBe(false);
  });

  it('de près, la même tasse se voit par la fenêtre', () => {
    expect(canBeSeen(at(0, 4, 0.12), look({ eye: new Vector3(0, 0.5, 6) }))).toBe(true);
  });

  it('maison ouverte : tout se voit, même de loin', () => {
    expect(canBeSeen(at(0, 0, 0.12), look({ closed: null }))).toBe(true);
  });

  it('au jardin, un petit pot reste visible', () => {
    expect(canBeSeen(at(0, -9, 0.2), look())).toBe(true);
  });

  it('un objet haut et mince compte pour sa hauteur', () => {
    const lamp: Seen = { ...at(0, 0, 0.3), height: 1.7 };
    expect(canBeSeen(lamp, look())).toBe(true);
  });
});
