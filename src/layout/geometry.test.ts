import { describe, expect, test } from 'vitest';
import type { Point2 } from '../types';
import {
  boundsOf, containsPoint, corners, coverPolygon, extentAlong, moved, normalizeDeg, obb, penetration, pointInPolygon,
  segmentHitsObb, signedArea,
} from './geometry';

const SQUARE: Point2[] = [[0, 0], [2, 0], [2, 2], [0, 2]];
/** Pièce en L. */
const L_SHAPE: Point2[] = [[0, 0], [4, 0], [4, 2], [2, 2], [2, 5], [0, 5]];

describe('penetration (boîtes orientées)', () => {
  test('rend null quand les boîtes ne se touchent pas ou se touchent juste', () => {
    expect(penetration(obb(0, 0, 0.5, 0.5), obb(2, 0, 0.5, 0.5))).toBeNull();
    expect(penetration(obb(0, 0, 0.5, 0.5), obb(1, 0, 0.5, 0.5))).toBeNull();
  });

  test('donne la plus petite poussée, dirigée de l’obstacle vers l’objet', () => {
    const push = penetration(obb(0.9, 0.1, 0.5, 0.5), obb(0, 0, 0.5, 0.5))!;
    expect(push.depth).toBeCloseTo(0.1, 6);
    expect(push.nx).toBeCloseTo(1, 6);
    expect(push.ny).toBeCloseTo(0, 6);
  });

  test('tient compte de la rotation : un carré tourné de 45° passe là où ses côtés droits ne passent pas', () => {
    const obstacle = obb(0, 0, 1, 1);
    expect(penetration(obb(1.55, 1.55, 0.6, 0.6), obstacle)).not.toBeNull();
    expect(penetration(obb(1.55, 1.55, 0.6, 0.6, 45), obstacle)).toBeNull();
  });

  test('la poussée sépare vraiment les boîtes, quels que soient les angles', () => {
    for (let i = 0; i < 200; i++) {
      const a = obb(Math.sin(i) * 0.6, Math.cos(i * 1.7) * 0.6, 0.2 + (i % 5) * 0.2, 0.3, i * 13);
      const b = obb(0, 0, 0.8, 0.4, i * 29);
      const push = penetration(a, b);
      if (!push) continue;
      expect(Math.hypot(push.nx, push.ny)).toBeCloseTo(1, 6);
      const out = moved(a, push.nx * (push.depth + 1e-6), push.ny * (push.depth + 1e-6));
      expect(penetration(out, b)?.depth ?? 0).toBeLessThan(1e-5);
    }
  });
});

describe('boîtes', () => {
  test('les coins tournent dans le sens trigonométrique', () => {
    const [first] = corners(obb(0, 0, 2, 1, 90));
    // Coin (-2, -1) tourné de 90° : (1, -2).
    expect(first[0]).toBeCloseTo(1, 6);
    expect(first[1]).toBeCloseTo(-2, 6);
  });

  test('containsPoint accepte une marge', () => {
    const box = obb(1, 1, 0.5, 0.25, 90);
    expect(containsPoint(box, 1, 1.45)).toBe(true);
    expect(containsPoint(box, 1.3, 1)).toBe(false);
    expect(containsPoint(box, 1.3, 1, 0.1)).toBe(true);
  });

  test('extentAlong donne la demi-largeur vue depuis une direction', () => {
    expect(extentAlong(obb(0, 0, 1, 0.5), 1, 0)).toBeCloseTo(1, 6);
    expect(extentAlong(obb(0, 0, 1, 0.5, 90), 1, 0)).toBeCloseTo(0.5, 6);
    expect(extentAlong(obb(0, 0, 1, 1, 45), 1, 0)).toBeCloseTo(Math.SQRT2, 6);
  });
});

describe('segments', () => {
  test('un segment qui traverse la boîte la coupe, un segment qui passe à côté non', () => {
    const wall = obb(0, 0, 2, 0.1);
    expect(segmentHitsObb([0, -1], [0, 1], wall)).toBe(true);
    expect(segmentHitsObb([2.5, -1], [2.5, 1], wall)).toBe(false);
    expect(segmentHitsObb([0, 0.5], [0, 1], wall)).toBe(false);
  });

  test('un segment entièrement dans la boîte compte comme une coupe', () => {
    expect(segmentHitsObb([-0.5, 0], [0.5, 0], obb(0, 0, 2, 0.1))).toBe(true);
  });
});

describe('polygones', () => {
  test('pointInPolygon gère les pièces en L', () => {
    expect(pointInPolygon([1, 4], L_SHAPE)).toBe(true);
    expect(pointInPolygon([3, 4], L_SHAPE)).toBe(false);
  });

  test('signedArea est positive dans le sens trigonométrique', () => {
    expect(signedArea(SQUARE)).toBeCloseTo(4, 6);
    expect(signedArea([...SQUARE].reverse())).toBeCloseTo(-4, 6);
  });

  test('boundsOf encadre plusieurs polygones', () => {
    expect(boundsOf([SQUARE, L_SHAPE])).toEqual({ minX: 0, minY: 0, maxX: 4, maxY: 5 });
  });

  test('un rectangle, même tourné, donne une seule boîte de même surface', () => {
    const turned: Point2[] = SQUARE.map(([x, y]) => [x * Math.cos(0.5) - y * Math.sin(0.5), x * Math.sin(0.5) + y * Math.cos(0.5)]);
    for (const poly of [SQUARE, turned, [...turned].reverse()]) {
      const boxes = coverPolygon(poly);
      expect(boxes).toHaveLength(1);
      expect(4 * boxes[0].hw * boxes[0].hd).toBeCloseTo(4, 5);
      expect(containsPoint(boxes[0], (poly[0][0] + poly[2][0]) / 2, (poly[0][1] + poly[2][1]) / 2)).toBe(true);
    }
  });

  test('une forme en L est découpée en boîtes sans déborder', () => {
    const boxes = coverPolygon(L_SHAPE);
    expect(boxes.reduce((s, b) => s + 4 * b.hw * b.hd, 0)).toBeCloseTo(14, 5);
    expect(boxes.some((b) => containsPoint(b, 3, 4))).toBe(false);
    expect(boxes.some((b) => containsPoint(b, 1, 4))).toBe(true);
    expect(boxes.some((b) => containsPoint(b, 3, 1))).toBe(true);
  });

  test('un polygone vide ou plat ne donne aucune boîte', () => {
    expect(coverPolygon([])).toEqual([]);
    expect(coverPolygon([[0, 0], [1, 0]])).toEqual([]);
  });
});

describe('normalizeDeg', () => {
  test('ramène entre -180 (exclu) et 180, au dixième, sans -0', () => {
    expect(normalizeDeg(270)).toBe(-90);
    expect(normalizeDeg(-180)).toBe(180);
    expect(normalizeDeg(540)).toBe(180);
    expect(normalizeDeg(12.3456)).toBe(12.3);
    expect(Object.is(normalizeDeg(-360), 0)).toBe(true);
  });
});
