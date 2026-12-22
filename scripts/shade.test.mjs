import { describe, expect, test } from 'vitest';
import { MARGIN, SHADE_PX, shadeOf } from './lib/shade.mjs';

/** Boîte pleine en triangles (x, y vers le haut, z), centrée en `x`, `z`, posée à la hauteur `y0`. */
function box(x, z, w, d, y0, y1) {
  const c = [[x - w / 2, z - d / 2], [x + w / 2, z - d / 2], [x + w / 2, z + d / 2], [x - w / 2, z + d / 2]];
  const quad = (a, b, e, f) => [...a, ...b, ...e, ...a, ...e, ...f];
  const at = (i, y) => [c[i % 4][0], y, c[i % 4][1]];
  const sides = [0, 1, 2, 3].flatMap((i) => quad(at(i, y0), at(i + 1, y0), at(i + 1, y1), at(i, y1)));
  return [...sides, ...quad(at(0, y0), at(1, y0), at(2, y0), at(3, y0)), ...quad(at(0, y1), at(1, y1), at(2, y1), at(3, y1))];
}

/** Part de lumière cachée au point (x, z) du sol, de 0 à 1. */
const read = ({ pixels, size: [w, d] }, x, z) =>
  pixels[Math.floor((z / d + 0.5) * SHADE_PX) * SHADE_PX + Math.floor((x / w + 0.5) * SHADE_PX)] / 255;

describe('ombre de contact d’un meuble', () => {
  const wardrobe = shadeOf(box(0, 0, 1.2, 0.6, 0, 2), [1.2, 2, 0.6]);

  test('la zone calculée dépasse du meuble de la marge, de chaque côté', () => {
    expect(wardrobe.size).toEqual([1.2 + 2 * MARGIN, 0.6 + 2 * MARGIN]);
    expect(wardrobe.pixels).toHaveLength(SHADE_PX ** 2);
  });

  test('sous un meuble plein il fait noir, à son pied sombre, plus loin clair', () => {
    expect(read(wardrobe, 0, 0)).toBeGreaterThan(0.95);
    const foot = read(wardrobe, 0, 0.36), away = read(wardrobe, 0, 0.3 + MARGIN * 0.8);
    expect(foot).toBeGreaterThan(0.25);
    expect(foot).toBeLessThan(0.75);
    expect(away).toBeLessThan(foot * 0.6);
  });

  test('l’ombre s’éteint avant le bord : aucun rectangle visible au sol', () => {
    const { pixels } = wardrobe;
    const border = [...pixels.keys()].filter((i) => i < SHADE_PX || i >= SHADE_PX * (SHADE_PX - 1) || i % SHADE_PX === 0 || i % SHADE_PX === SHADE_PX - 1);
    expect(Math.max(...border.map((i) => pixels[i]))).toBe(0);
  });

  test('sous une table la lumière passe, au pied de ses pieds elle s’arrête', () => {
    const legs = [[-0.6, -0.3], [0.6, -0.3], [-0.6, 0.3], [0.6, 0.3]].flatMap(([x, z]) => box(x, z, 0.05, 0.05, 0, 0.72));
    const table = shadeOf([...legs, ...box(0, 0, 1.3, 0.7, 0.72, 0.75)], [1.3, 0.75, 0.7]);
    const middle = read(table, 0, 0);
    expect(middle).toBeGreaterThan(0.1);
    expect(middle).toBeLessThan(0.55);
    expect(read(table, 0.6, 0.3)).toBeGreaterThan(middle + 0.2);
  });
});
