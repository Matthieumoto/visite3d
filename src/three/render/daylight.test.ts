import { describe, expect, it } from 'vitest';
import { daylightAt, solarPosition, sunVector } from './daylight';

const deg = (r: number) => (r * 180) / Math.PI;
const ROMILLY = { lat: 48.52, lon: 3.73 };

describe('solarPosition', () => {
  it('place le soleil au sud, haut, à midi solaire en juin', () => {
    const { alt, az } = solarPosition(new Date('2026-06-21T11:47:00Z'), ROMILLY.lat, ROMILLY.lon);
    expect(deg(alt)).toBeCloseTo(65, 0);
    expect(deg(az)).toBeGreaterThan(175);
    expect(deg(az)).toBeLessThan(185);
  });

  it('le met sous l’horizon la nuit', () => {
    expect(solarPosition(new Date('2026-12-21T23:00:00Z'), ROMILLY.lat, ROMILLY.lon).alt).toBeLessThan(0);
  });
});

describe('sunVector', () => {
  it('tourne la maison selon son nord : nord à gauche du plan, le soleil du matin vient du jardin (-z)', () => {
    const v = sunVector({ alt: 0, az: Math.PI / 2 }, 90);
    expect(v.x).toBeCloseTo(0, 5);
    expect(v.z).toBeCloseTo(-1, 5);
  });

  it('monte avec la hauteur du soleil', () => {
    expect(sunVector({ alt: Math.PI / 2, az: 0 }, 0).y).toBeCloseTo(1, 5);
  });
});

describe('daylightAt', () => {
  it('plein jour : lampes éteintes, soleil fort', () => {
    const d = daylightAt(40);
    expect(d.lamps).toBe(0);
    expect(d.sunPower).toBeGreaterThan(0.95);
    expect(d.sky.g).toBeCloseTo(1, 1);
  });

  it('nuit : lampes allumées, ciel presque éteint, pas de soleil', () => {
    const d = daylightAt(-20);
    expect(d.lamps).toBe(1);
    expect(d.sunPower).toBe(0);
    expect(d.sky.g).toBeLessThan(0.08);
  });

  it('soleil bas : plus chaud qu’à midi', () => {
    const warm = (alt: number) => daylightAt(alt).sunColor.r / daylightAt(alt).sunColor.b;
    expect(warm(5)).toBeGreaterThan(warm(45) * 1.4);
  });

  it('varie sans saut', () => {
    for (let alt = -18; alt < 60; alt += 0.5) {
      const [a, b] = [daylightAt(alt), daylightAt(alt + 0.5)];
      expect(Math.abs(a.sky.g - b.sky.g)).toBeLessThan(0.09);
      expect(Math.abs(a.lamps - b.lamps)).toBeLessThan(0.2);
    }
  });
});
