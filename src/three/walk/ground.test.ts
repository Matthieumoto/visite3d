import { Mesh, PlaneGeometry } from 'three';
import { describe, expect, test } from 'vitest';
import { box, openStairs, slab, worldOf } from './__fixtures__/shapes';
import { groundAt, nearestFloor } from './ground';

const FLOOR = slab([-5, 5], [-5, 5]);

describe('groundAt', () => {
  test('donne la hauteur du sol sous les pieds', () => {
    expect(groundAt(worldOf(FLOOR), 0, 0, 0)).toBeCloseTo(0, 6);
  });

  test("rend null au-dessus du vide", () => {
    expect(groundAt(worldOf(FLOOR), 8, 0, 0)).toBeNull();
  });

  test.each([
    ['monte une marche de 24 cm', 0.24, 0.24],
    ['ne monte pas un rebord de 26 cm', 0.26, null],
  ])('%s', (_, height, expected) => {
    // Le bloc recouvre tout le pied : il n'y a pas d'autre sol à cet endroit.
    const world = worldOf(FLOOR, box([-1, 1], [0, height], [-1, 1]));
    const ground = groundAt(world, 0, 0, 0);
    if (expected === null) expect(ground).toBeNull();
    else expect(ground).toBeCloseTo(expected, 5);
  });

  test.each([
    ['descend une marche de 29 cm', 0.29, 0],
    ['est retenu au bord de 31 cm de vide', 0.31, null],
  ])('%s', (_, feet, expected) => {
    expect(groundAt(worldOf(FLOOR), 0, 0, feet)).toEqual(expected === null ? null : expect.closeTo(expected, 5));
  });

  test('enjambe une fente de 5 cm entre deux dalles', () => {
    const world = worldOf(slab([-3, 0], [-1, 1]), slab([0.05, 3], [-1, 1]));
    for (let x = -0.3; x <= 0.35; x += 0.01) expect(groundAt(world, x, 0, 0)).toBeCloseTo(0, 6);
  });

  test('prend la marche la plus haute touchée par le pied', () => {
    const world = worldOf(...openStairs());
    // Première marche : z de 0 à -0,28. À 10 cm devant, la pointe du pied est déjà dessus.
    expect(groundAt(world, 0, -0.18, 0.18)).toBeCloseTo(0.36, 5);
    expect(groundAt(world, 0, -0.1, 0.18)).toBeCloseTo(0.18, 5);
  });

  test("n'y a pas de sol sous une marche trop basse pour passer debout", () => {
    const world = worldOf(FLOOR, box([-1, 1], [1.2, 1.25], [-1, 1]));
    expect(groundAt(world, 0, 0, 0)).toBeNull();
  });

  test('ne monte pas à travers une marche depuis dessous', () => {
    // Marche à 20 cm (franchissable), mais une autre 60 cm plus haut : on est sous l'escalier.
    const world = worldOf(FLOOR, box([-1, 1], [0.155, 0.2], [-1, 1]), box([-1, 1], [0.8, 0.845], [-1, 1]));
    expect(groundAt(world, 0, 0, 0)).toBeNull();
  });

  test('ignore les faces trop raides et le dessous des dalles', () => {
    const steep = box([-0.5, 0.5], [-0.1, 0.1], [-3, 3]);
    steep.rotation.z = Math.PI / 3;
    steep.updateMatrixWorld(true);
    expect(groundAt(worldOf(steep), 0, 0, 0)).toBeNull();
    const ceilingOnly = new Mesh(slab([-1, 1], [-1, 1], 0.3).geometry);
    ceilingOnly.updateMatrixWorld(true);
    // Dalle de -0,1 à 0,1 : on demande le sol à partir de -0,2, le dessous (-0,1) ne doit pas compter.
    expect(groundAt(worldOf(ceilingOnly), 0, 0, -0.2)).toBeNull();
  });

  test('suit une pente douce', () => {
    const ramp = box([-2, 2], [-0.2, 0], [-4, 4]);
    ramp.rotation.x = Math.PI / 12;
    ramp.updateMatrixWorld(true);
    const world = worldOf(ramp);
    const low = groundAt(world, 0, 1, -0.27) as number;
    const high = groundAt(world, 0, -1, 0.27) as number;
    expect(high - low).toBeCloseTo(2 * Math.tan(Math.PI / 12), 1);
  });
});

describe('ce qui dépasse du sol sans être un sol', () => {
  /** Dalle, plus une forme de mur (plinthe, muret, appui) qui n'est pas un sol. */
  const withLedge = (height: number, z: [number, number]) => {
    const world = worldOf(FLOOR);
    world.addMesh(box([-5, 5], [0, height], z), { floor: false });
    world.build();
    return world;
  };

  test('une plinthe de 8 cm ne soulève pas le joueur, ni du bout du pied ni en plein dessus', () => {
    const world = withLedge(0.08, [-0.006, 0.006]);
    for (let z = -0.3; z <= 0.3; z += 0.01) expect(groundAt(world, 0, z, 0)).toBeCloseTo(0, 6);
    expect(nearestFloor(world, 0, 0, 0)).toBeCloseTo(0, 6);
  });

  test('un socle de 15 cm se monte quand on est vraiment dessus', () => {
    const world = withLedge(0.15, [-1, 0]);
    expect(groundAt(world, 0, 0.05, 0)).toBeCloseTo(0, 6);
    expect(groundAt(world, 0, -0.05, 0)).toBeCloseTo(0.15, 6);
  });

  test("sans vrai sol dessous, le bas d'une baie maçonnée porte le joueur", () => {
    const world = worldOf(slab([-3, 0], [-1, 1]), slab([0.3, 3], [-1, 1]));
    expect(groundAt(world, 0.15, 0, 0)).toBeNull();
    world.addMesh(box([0, 0.3], [-0.2, 0.01], [-1, 1]), { floor: false });
    world.build();
    expect(groundAt(world, 0.15, 0, 0)).toBeCloseTo(0.01, 6);
  });
});

describe('nearestFloor', () => {
  const house = worldOf(FLOOR, slab([-5, 5], [-5, 5], 2.7));

  test.each([[0.3, 0], [2.4, 2.7], [6, 2.7], [-4, 0]])('depuis y = %f, choisit le plancher à %f', (y, floor) => {
    expect(nearestFloor(house, 0, 0, y)).toBeCloseTo(floor, 5);
  });

  test('saute un plancher sans hauteur libre', () => {
    const low = worldOf(FLOOR, slab([-5, 5], [-5, 5], 1.4));
    expect(nearestFloor(low, 0, 0, 0)).toBeCloseTo(1.4, 5);
  });

  test('rend null hors de tout plancher', () => {
    expect(nearestFloor(house, 50, 0, 0)).toBeNull();
  });

  test("un étage fait d'un simple plan, sans plafond, ne condamne pas le rez-de-chaussée", () => {
    const upstairs = new Mesh(new PlaneGeometry(6, 6).rotateX(-Math.PI / 2).translate(0, 2.7, 0));
    expect(nearestFloor(worldOf(FLOOR, upstairs), 0, 0, 0)).toBeCloseTo(0, 5);
  });
});
