/** Exposition de la « caméra » : comme l'œil, elle s'adapte un peu quand on passe d'un couloir à une pièce claire. */
import { MathUtils } from 'three';

export const EXPOSURE = {
  /** Vue d'en haut, maison en maquette. */
  orbit: 1,
  /** Dans une pièce de clarté moyenne. */
  indoor: 1.25,
  reference: 0.45,
  /** 0 = aucune adaptation, 1 = toutes les pièces paraissent aussi claires. */
  strength: 0.35,
  min: 0.95,
  max: 1.9,
};
/** Vitesse d'adaptation (1/s). */
const RATE = 1.6;

export function exposureFor(brightness: number): number {
  const wanted = EXPOSURE.indoor * (EXPOSURE.reference / Math.max(brightness, 1e-6)) ** EXPOSURE.strength;
  return MathUtils.clamp(wanted, EXPOSURE.min, EXPOSURE.max);
}

export const followExposure = (current: number, wanted: number, dt: number): number => MathUtils.damp(current, wanted, RATE, dt);
