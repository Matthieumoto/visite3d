import { describe, expect, test } from 'vitest';
import type { Point2 } from '../types';
import { realPlan } from './__fixtures__/realData';
import { containsPoint, pointInPolygon, segmentHitsObb } from './geometry';
import { faceRotation, levelSpace, onFloor, withShutDoors } from './level';

const plan = realPlan();
const ground = levelSpace(plan, 0)!;
const upper = levelSpace(plan, 1)!;
const solidsAt = (space: typeof ground, x: number, y: number) => space.solids.filter((s) => containsPoint(s.box, x, y)).map((s) => s.kind);

describe('levelSpace : ce qui est plein', () => {
  test('un niveau inconnu ou un plan absent donne null', () => {
    expect(levelSpace(plan, 5)).toBeNull();
    expect(levelSpace(null, 0)).toBeNull();
  });

  test('chaque mur est plein sur toute sa longueur, portes comprises', () => {
    expect(ground.solids.filter((s) => s.kind === 'wall')).toHaveLength(plan.levels[0].walls.length);
    expect(solidsAt(ground, -0.642, -2.07)).toEqual(['wall']);
  });

  test('l’escalier est plein en bas, la trémie et les garde-corps en haut', () => {
    expect(solidsAt(ground, 1.4, -0.3)).toContain('stairs');
    expect(solidsAt(upper, 1.4, -0.3)).toContain('stairwell');
    expect(solidsAt(upper, 1.4, -1.28)).toContain('railing');
    expect(solidsAt(ground, -3, 1)).toEqual([]);
  });

  test('les murs percés laissent passer un trajet par la porte, pas à travers le mur', () => {
    const crosses = (a: Point2, b: Point2) => ground.pierced.some((box) => segmentHitsObb(a, b, box));
    expect(crosses([-1.5, -2.07], [0.1, -2.07])).toBe(false);
    expect(crosses([-1.5, -0.8], [0.1, -0.8])).toBe(true);
  });
});

describe('portes fermées', () => {
  test('on ne vise plus à travers celles-là, et toujours à travers les autres', () => {
    const passable = (space: typeof ground, name: string) => new Set(space.faces.flatMap((f) => f.openings).filter((o) => o.name === name).map((o) => o.passage));
    const shut = withShutDoors(ground, new Set(['cuisine']));
    expect([passable(ground, 'cuisine'), passable(ground, 'sejour')]).toEqual([new Set([true]), new Set([true])]);
    expect([passable(shut, 'cuisine'), passable(shut, 'sejour')]).toEqual([new Set([false]), new Set([true])]);
    expect(shut.passages).toBe(ground.passages);
  });

  test('toutes ouvertes, l’étage est le même', () => {
    expect(withShutDoors(ground, new Set())).toBe(ground);
  });
});

describe('levelSpace : passages à laisser libres', () => {
  test('chaque porte a une zone de 0,7 m de chaque côté', () => {
    const zones = ground.passages.filter((p) => p.name === 'cuisine');
    expect(zones).toHaveLength(2);
    for (const z of zones) expect(2 * z.box.hd).toBeCloseTo(0.7, 6);
    expect(zones.some((z) => containsPoint(z.box, -0.1, 0.4))).toBe(true);
    expect(zones.some((z) => containsPoint(z.box, -0.1, -0.9))).toBe(true);
    expect(zones.some((z) => containsPoint(z.box, -0.1, 0.6))).toBe(false);
  });

  test('un placard : le devant de sa porte reste libre, son intérieur se remplit', () => {
    const vestibule = ground.passages.filter((p) => p.name === 'placard_vestibule');
    expect(vestibule).toHaveLength(1);
    expect(vestibule[0].box.x).toBeLessThan(1.8);
    expect(ground.passages.filter((p) => p.name === 'placard_escalier').map((p) => p.box.y > 0.6)).toEqual([true]);
  });

  test('une porte qui donne dehors garde ses deux côtés libres', () => {
    expect(ground.passages.filter((p) => p.name === 'entree')).toHaveLength(2);
    expect(ground.passages.filter((p) => p.name === 'cuisine_jardin')).toHaveLength(2);
  });

  test('une porte-fenêtre compte, une fenêtre à hauteur d’appui non', () => {
    expect(ground.passages.some((p) => p.name === 'sejour_jardin')).toBe(true);
    expect(upper.passages.some((p) => p.name === 'ch1_pignon')).toBe(false);
  });
});

describe('levelSpace : faces de murs', () => {
  const faces = ground.faces.filter((f) => f.room === 'sejour');

  test('le tour du séjour est couvert par de vrais murs', () => {
    const polygon = plan.levels[0].rooms.find((r) => r.id === 'sejour')!.polygon;
    const perimeter = polygon.reduce((s, p, i) => s + Math.hypot(p[0] - polygon[(i + 1) % polygon.length][0], p[1] - polygon[(i + 1) % polygon.length][1]), 0);
    expect(faces.reduce((s, f) => s + f.length, 0)).toBeCloseTo(perimeter, 1);
  });

  test('la normale regarde vers l’intérieur de la pièce', () => {
    for (const level of plan.levels) {
      const space = levelSpace(plan, level.index)!;
      for (const face of space.faces.filter((f) => f.room)) {
        const room = level.rooms.find((r) => r.id === face.room)!;
        const t = face.length / 2;
        const inside: Point2 = [face.a[0] + face.dir[0] * t + face.normal[0] * 0.05, face.a[1] + face.dir[1] * t + face.normal[1] * 0.05];
        expect(pointInPolygon(inside, room.polygon), `${face.room} ${face.a}`).toBe(true);
      }
    }
  });

  test('les ouvertures sont repérées le long de la face', () => {
    const names = faces.flatMap((f) => f.openings.map((o) => o.name));
    expect(names).toEqual(expect.arrayContaining(['sejour_rue', 'sejour_jardin', 'sejour']));
    const door = faces.flatMap((f) => f.openings).find((o) => o.name === 'sejour')!;
    expect(door.passage).toBe(true);
    expect(door.to - door.from).toBeCloseTo(1.6, 2);
  });

  test('la façade a aussi des faces, tournées vers dehors', () => {
    const outside = ground.faces.filter((f) => f.room === null);
    expect(outside.length).toBeGreaterThan(3);
    for (const f of outside) {
      const t = f.length / 2;
      expect(onFloor(ground, f.a[0] + f.dir[0] * t + f.normal[0] * 0.1, f.a[1] + f.dir[1] * t + f.normal[1] * 0.1)).toBe(false);
    }
  });

  test('faceRotation met le dos du meuble contre le mur', () => {
    const face = (normal: Point2) => ({ room: null, a: [0, 0] as Point2, dir: [1, 0] as Point2, normal, length: 1, openings: [] });
    expect(faceRotation(face([0, -1]))).toBe(0); // mur du jardin : le meuble regarde la rue
    expect(faceRotation(face([0, 1]))).toBe(180);
    expect(faceRotation(face([1, 0]))).toBe(90); // mur ouest, comme le meuble TV du séjour
    expect(faceRotation(face([-1, 0]))).toBe(-90);
  });
});

describe('onFloor', () => {
  test('dedans oui, dehors non', () => {
    expect(onFloor(ground, -3, 1)).toBe(true);
    expect(onFloor(ground, -3, 8)).toBe(false);
  });
});
