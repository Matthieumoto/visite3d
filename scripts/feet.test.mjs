import { describe, expect, test } from 'vitest';
import { feetOf } from './lib/feet.mjs';

/** Boîte en triangles (x, y vers le haut, z vers l'avant), centrée en (x, z), de la hauteur `y0` à `y1`. */
function box(x, z, w, d, y0, y1) {
  const c = [[x - w / 2, z - d / 2], [x + w / 2, z - d / 2], [x + w / 2, z + d / 2], [x - w / 2, z + d / 2]];
  const quad = (a, b, e, f) => [...a, ...b, ...e, ...a, ...e, ...f];
  const at = (i, y) => [c[i % 4][0], y, c[i % 4][1]];
  const sides = [0, 1, 2, 3].flatMap((i) => quad(at(i, y0), at(i + 1, y0), at(i + 1, y1), at(i, y1)));
  return [...sides, ...quad(at(0, y0), at(1, y0), at(2, y0), at(3, y0)), ...quad(at(0, y1), at(1, y1), at(2, y1), at(3, y1))];
}

describe('pieds d’un grand meuble de jardin', () => {
  test('un parasol n’a que son pied', () => {
    const feet = feetOf([...box(0, 0, 0.5, 0.5, 0, 0.1), ...box(0, 0, 0.05, 0.05, 0.1, 2.3), ...box(0, 0, 3, 3, 2.1, 2.4)], [3, 2.4, 3]);
    expect(feet).toHaveLength(1);
    const [[x, y, w, d]] = feet;
    expect([x, y]).toEqual([0, 0]);
    expect(w).toBeGreaterThanOrEqual(0.5);
    expect(w).toBeLessThan(0.62);
    expect(d).toBeCloseTo(w, 1);
  });

  test('le pied décalé vers l’avant est du côté -Y du plan', () => {
    const [[x, y]] = feetOf([...box(1, 1.2, 0.4, 0.4, 0, 2.2), ...box(0, 0, 3, 3, 2.1, 2.4)], [3, 2.4, 3]);
    expect(x).toBeCloseTo(1, 1);
    expect(y).toBeCloseTo(-1.2, 1);
  });

  test('une pergola a quatre poteaux', () => {
    const posts = [[-1.4, -1.4], [1.4, -1.4], [1.4, 1.4], [-1.4, 1.4]].flatMap(([x, z]) => box(x, z, 0.12, 0.12, 0, 2.3));
    const feet = feetOf([...posts, ...box(0, 0, 3, 3, 2.2, 2.4)], [3, 2.4, 3]);
    expect(feet).toHaveLength(4);
    for (const [x, y, w, d] of feet) {
      expect(Math.abs(x)).toBeCloseTo(1.4, 1);
      expect(Math.abs(y)).toBeCloseTo(1.4, 1);
      expect(Math.max(w, d)).toBeLessThan(0.25);
    }
  });

  test('deux morceaux trop proches pour passer entre n’en font qu’un', () => {
    expect(feetOf([...box(-0.3, 0, 0.1, 0.1, 0, 2), ...box(0.1, 0, 0.1, 0.1, 0, 2), ...box(0, 0, 2, 2, 2, 2.2)], [2, 2.2, 2])).toHaveLength(1);
  });

  test('un meuble plein garde toute son emprise', () => {
    expect(feetOf(box(0, 0, 2, 1.5, 0, 2.1), [2, 2.1, 1.5])).toBeNull();
  });

  test('un meuble bas aussi : on ne passe pas dessous', () => {
    expect(feetOf([...box(0, 0, 0.1, 0.1, 0, 0.7), ...box(0, 0, 1.2, 1.2, 0.68, 0.72)], [1.2, 0.72, 1.2])).toBeNull();
  });
});
