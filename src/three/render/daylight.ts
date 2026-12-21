/**
 * Le jour et la nuit : position du soleil, couleur du ciel, force de la lumière et heure des lampes.
 * Fonctions pures ; l'application à la scène est dans lighting.ts.
 */
import { Color, MathUtils, Vector3 } from 'three';

export interface SunSite { lat: number; lon: number; northDeg: number }

/** Position du soleil (approximation NOAA, ± 1°) : altitude et azimut (depuis le nord, sens horaire), en radians. */
export function solarPosition(date: Date, lat: number, lon: number) {
  const rad = Math.PI / 180;
  const start = Date.UTC(date.getUTCFullYear(), 0, 0);
  const day = Math.floor((date.getTime() - start) / 86400000);
  const utcMin = date.getUTCHours() * 60 + date.getUTCMinutes();
  const decl = 23.44 * rad * Math.sin((2 * Math.PI * (284 + day)) / 365);
  const B = (2 * Math.PI * (day - 81)) / 364;
  const eot = 9.87 * Math.sin(2 * B) - 7.53 * Math.cos(B) - 1.5 * Math.sin(B);
  const H = ((utcMin + 4 * lon + eot) / 4 - 180) * rad;
  const phi = lat * rad;
  const alt = Math.asin(Math.sin(phi) * Math.sin(decl) + Math.cos(phi) * Math.cos(decl) * Math.cos(H));
  const az = Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(phi) - Math.tan(decl) * Math.cos(phi)) + Math.PI;
  return { alt, az };
}

/** Direction du soleil dans la scène. `northDeg` = angle du nord dans le plan, compté depuis +Y vers la gauche. */
export function sunVector({ alt, az }: { alt: number; az: number }, northDeg: number): Vector3 {
  const n = MathUtils.degToRad(northDeg);
  const flat = Math.cos(alt);
  const [north, east] = [flat * Math.cos(az), flat * Math.sin(az)];
  const px = north * -Math.sin(n) + east * Math.cos(n);
  const py = north * Math.cos(n) + east * Math.sin(n);
  return new Vector3(px, Math.sin(alt), -py);
}

export interface Daylight {
  /** Lumière du ciel : multiplie le jeu « jour » du volume de lumière. */
  sky: Color;
  sunColor: Color;
  /** 0..1, à multiplier par la force du soleil de l'ambiance. */
  sunPower: number;
  /** 0 = lampes éteintes, 1 = allumées. */
  lamps: number;
  zenith: Color;
  horizon: Color;
  /** Teinte du paysage lointain. */
  land: Color;
}

interface Key {
  alt: number;
  /** Rouge, vert, bleu : au-delà de 1 permis (lumière, pas couleur d'affichage). */
  sky: [number, number, number];
  sun: string;
  sunPower: number;
  zenith: string;
  horizon: string;
  land: string;
}

/** De la nuit au plein midi. Couleurs réglées à l'œil sur la maison, pas issues d'un modèle d'atmosphère. */
const KEYS: Key[] = [
  { alt: -14, sky: [0.03, 0.045, 0.09], sun: '#000000', sunPower: 0, zenith: '#070c1b', horizon: '#151d33', land: '#0a0f14' },
  { alt: -6, sky: [0.1, 0.13, 0.24], sun: '#000000', sunPower: 0, zenith: '#1a2a4f', horizon: '#6c6480', land: '#161c22' },
  { alt: -1, sky: [0.36, 0.36, 0.46], sun: '#ff8a4a', sunPower: 0, zenith: '#4a6797', horizon: '#f0b78c', land: '#3a4040' },
  { alt: 4, sky: [0.68, 0.64, 0.66], sun: '#ffa766', sunPower: 0.5, zenith: '#5f8ec4', horizon: '#ffd9ae', land: '#6d7560' },
  { alt: 12, sky: [0.9, 0.89, 0.91], sun: '#ffd2a0', sunPower: 0.85, zenith: '#5a93d3', horizon: '#dfe6e6', land: '#7f8f70' },
  { alt: 30, sky: [0.98, 1, 1.04], sun: '#fff0db', sunPower: 1, zenith: '#4f8fd8', horizon: '#d3e4f0', land: '#839878' },
  { alt: 65, sky: [1, 1.01, 1.04], sun: '#fff8ec', sunPower: 1, zenith: '#3f82d2', horizon: '#cfe2f1', land: '#839a78' },
];

const LAMPS_ON = 0;   // hauteur du soleil (degrés) où toutes les lampes sont allumées
const LAMPS_OFF = 6;

const mixColor = (a: string, b: string, t: number) => new Color(a).lerp(new Color(b), t);

/** État du ciel pour une hauteur de soleil, en degrés. */
export function daylightAt(altitude: number): Daylight {
  const last = KEYS.length - 1;
  const i = MathUtils.clamp(KEYS.findIndex((k) => k.alt >= altitude) - 1, 0, last - 1);
  const [a, b] = altitude >= KEYS[last].alt ? [KEYS[last - 1], KEYS[last]] : [KEYS[i], KEYS[i + 1]];
  const t = MathUtils.clamp((altitude - a.alt) / (b.alt - a.alt), 0, 1);
  const channel = (k: 0 | 1 | 2) => MathUtils.lerp(a.sky[k], b.sky[k], t);
  return {
    sky: new Color(channel(0), channel(1), channel(2)),
    sunColor: mixColor(a.sun, b.sun, t),
    sunPower: MathUtils.lerp(a.sunPower, b.sunPower, t),
    lamps: 1 - MathUtils.smoothstep(altitude, LAMPS_ON, LAMPS_OFF),
    zenith: mixColor(a.zenith, b.zenith, t),
    horizon: mixColor(a.horizon, b.horizon, t),
    land: mixColor(a.land, b.land, t),
  };
}
