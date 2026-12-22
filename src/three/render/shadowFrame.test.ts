import { describe, expect, it } from 'vitest';
import { Box3, OrthographicCamera, Vector3 } from 'three';
import { shadowFrame } from './shadowFrame';

/** Maison et jardin de 18,5 × 29 m, hauts de 8 m. */
const SITE = new Box3(new Vector3(-8.6, -0.2, -18.1), new Vector3(9.9, 7.8, 11));
const CENTER = SITE.getCenter(new Vector3());
const sunAt = (altitude: number, azimuth: number) => {
  const a = (altitude * Math.PI) / 180, z = (azimuth * Math.PI) / 180;
  return CENTER.clone().add(new Vector3(Math.cos(a) * Math.cos(z), Math.sin(a), Math.cos(a) * Math.sin(z)).multiplyScalar(30));
};
const corners = [SITE.min, SITE.max].flatMap(({ x }) => [SITE.min, SITE.max].flatMap(({ y }) => [SITE.min, SITE.max].map(({ z }) => new Vector3(x, y, z))));

/** Coins du terrain dans l'image du soleil : de -1 à 1 sur chaque axe quand ils sont dans le cadre. */
function project(sun: Vector3, margin: number): Vector3[] {
  const cam = new OrthographicCamera();
  Object.assign(cam, shadowFrame(SITE, sun, CENTER, margin));
  cam.position.copy(sun);
  cam.lookAt(CENTER);
  cam.updateProjectionMatrix();
  cam.updateMatrixWorld(true);
  return corners.map((c) => c.clone().project(cam));
}

describe('shadowFrame', () => {
  it.each([[8, 270], [25, 95], [40, 200], [65, 0], [90, 0]])('contient tout le terrain, soleil à %i° de haut et %i° de tour', (altitude, azimuth) => {
    for (const p of project(sunAt(altitude, azimuth), 0.5)) {
      for (const v of [p.x, p.y, p.z]) expect(Math.abs(v)).toBeLessThanOrEqual(1);
    }
  });

  it('ne laisse pas de vide autour, sans marge', () => {
    const seen = project(sunAt(25, 95), 0);
    for (const axis of ['x', 'y', 'z'] as const) {
      expect(Math.max(...seen.map((p) => p[axis]))).toBeCloseTo(1, 4);
      expect(Math.min(...seen.map((p) => p[axis]))).toBeCloseTo(-1, 4);
    }
  });

  it('s’aplatit quand le soleil est bas : les ombres du soir gagnent en finesse', () => {
    const height = (altitude: number) => { const f = shadowFrame(SITE, sunAt(altitude, 90), CENTER, 0); return f.top - f.bottom; };
    expect(height(20)).toBeLessThan(height(60) * 0.7);
  });
});
