import { Mesh, PlaneGeometry } from 'three';
import { describe, expect, test } from 'vitest';
import { balusters, box, slab, worldOf } from './__fixtures__/shapes';
import { isInSight, isInsideWall } from './sight';

const FLOOR = slab([-5, 5], [-5, 5]);

describe('isInSight', () => {
  test('rien entre les deux : en vue', () => {
    expect(isInSight(worldOf(FLOOR), 0, 0, 3, 2, 0)).toBe(true);
  });

  test('un mur cache, dans les deux sens et de biais', () => {
    const world = worldOf(FLOOR, box([1, 1.1], [0, 2.5], [-3, 3]));
    expect(isInSight(world, 0, 0, 2, 0, 0)).toBe(false);
    expect(isInSight(world, 2, 0, 0, 0, 0)).toBe(false);
    expect(isInSight(world, 0, -2, 2, 2, 0)).toBe(false);
  });

  test("un mur derrière le point visé, ou à côté, ne cache rien", () => {
    const world = worldOf(FLOOR, box([1, 1.1], [0, 2.5], [-3, 3]));
    expect(isInSight(world, 0, 0, 0.9, 0, 0)).toBe(true);
    expect(isInSight(world, 0, 0, 0, 3, 0)).toBe(true);
  });

  test("on voit par-dessus un garde-corps et sous un linteau, pas à travers une vitre", () => {
    expect(isInSight(worldOf(FLOOR, ...balusters(1, [-1, 1])), 0, 0, 2, 0, 0)).toBe(true);
    expect(isInSight(worldOf(FLOOR, box([1, 1.1], [2.1, 2.5], [-3, 3])), 0, 0, 2, 0, 0)).toBe(true);
    expect(isInSight(worldOf(FLOOR, box([1, 1.01], [0.9, 2.1], [-3, 3])), 0, 0, 2, 0, 0)).toBe(false);
  });

  test("à chaque étage, seuls ses murs comptent", () => {
    const world = worldOf(FLOOR, box([1, 1.1], [0, 2.5], [-3, 3]), slab([-5, 5], [-5, 5], 2.7));
    expect(isInSight(world, 0, 0, 2, 0, 2.7)).toBe(true);
  });

  test("depuis l'intérieur d'un mur, on voit dehors d'un côté comme de l'autre", () => {
    const world = worldOf(FLOOR, box([1, 1.8], [0, 2.5], [-3, 3]));
    expect(isInSight(world, 1.3, 0, 0, 0, 0)).toBe(true);
    expect(isInSight(world, 1.3, 0, 3, 0, 0)).toBe(true);
    // … mais pas jusque derrière le mur suivant.
    const two = worldOf(FLOOR, box([1, 1.8], [0, 2.5], [-3, 3]), box([2.5, 2.6], [0, 2.5], [-3, 3]));
    expect(isInSight(two, 1.3, 0, 3, 0, 0)).toBe(false);
  });

  test('un point est toujours en vue de lui-même', () => {
    expect(isInSight(worldOf(FLOOR), 1, 1, 1, 1, 0)).toBe(true);
  });
});

describe('isInsideWall', () => {
  test("vrai dans l'épaisseur d'un mur, quelle que soit sa direction", () => {
    expect(isInsideWall(worldOf(FLOOR, box([-0.4, 0.4], [0, 2.5], [-3, 3])), 0.1, 0, 0)).toBe(true);
    expect(isInsideWall(worldOf(FLOOR, box([-3, 3], [0, 2.5], [-0.4, 0.4])), 0, 0.1, 0)).toBe(true);
    const slanted = box([-3, 3], [0, 2.5], [-0.4, 0.4]);
    slanted.rotation.y = Math.PI / 4;
    slanted.updateMatrixWorld(true);
    expect(isInsideWall(worldOf(FLOOR, slanted), 1, -1, 0)).toBe(true);
  });

  test("faux dans une pièce, même étroite, contre un mur, ou dehors", () => {
    const corridor = worldOf(FLOOR, box([-0.7, -0.5], [0, 2.5], [-3, 3]), box([0.5, 0.7], [0, 2.5], [-3, 3]));
    expect(isInsideWall(corridor, 0, 0, 0)).toBe(false);
    expect(isInsideWall(corridor, 0.45, 0, 0)).toBe(false);
    expect(isInsideWall(corridor, 1.5, 0, 0)).toBe(false);
    expect(isInsideWall(worldOf(FLOOR), 0, 0, 0)).toBe(false);
  });

  test("faux derrière une cloison d'une seule face, vue de dos", () => {
    // Une face seule n'a pas d'épaisseur : il en faut une de chaque côté.
    const facingAway = new Mesh(new PlaneGeometry(6, 2.5).rotateY(Math.PI / 2).translate(1, 1.25, 0));
    expect(isInsideWall(worldOf(FLOOR, facingAway), 0, 0, 0)).toBe(false);
  });
});
