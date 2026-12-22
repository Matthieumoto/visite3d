import { describe, expect, it } from 'vitest';
import { EXPOSURE, exposureFor, followExposure } from './exposure';

describe('exposureFor', () => {
  it('éclaircit une pièce sombre et retient une pièce très claire, sans excès', () => {
    expect(exposureFor(0.15)).toBeGreaterThan(exposureFor(0.5));
    expect(exposureFor(0.5)).toBeGreaterThan(exposureFor(0.9));
    expect(exposureFor(0.0001)).toBe(EXPOSURE.max);
    expect(exposureFor(50)).toBe(EXPOSURE.min);
  });

  it('garde une différence entre pièces : un couloir reste plus sombre qu’un séjour', () => {
    const seen = (brightness: number) => brightness * exposureFor(brightness);
    expect(seen(0.5)).toBeGreaterThan(seen(0.2) * 1.5);
  });
});

describe('followExposure', () => {
  it('rejoint la valeur visée en douceur, au même rythme à 30 et à 120 images par seconde', () => {
    const run = (fps: number) => {
      let e = 1;
      for (let i = 0; i < fps; i++) e = followExposure(e, 2, 1 / fps);
      return e;
    };
    expect(run(30)).toBeCloseTo(run(120), 2);
    expect(run(60)).toBeGreaterThan(1.6);
    expect(run(60)).toBeLessThan(2);
  });
});
