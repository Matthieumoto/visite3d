/** Ce que les meubles laissent au sol : ombre de contact, et tapis sur lesquels elle se pose. */
import type { Rug, ShadowCaster } from '../render/contactShadows';
import type { PlacedItem } from './types';

/** Marque au sol d'un meuble sans ombre calculée : pleine pour un caisson, légère pour un meuble sur pieds. */
const LIGHT_BASE = new Set(['chair', 'stool', 'dining_table', 'coffee_table', 'side_table', 'desk', 'desk_chair', 'console', 'bench', 'outdoor_table', 'outdoor_seat', 'lamp_floor']);
const CONTACT = { light: 0.32, solid: 0.62 };

export function casterOf({ node, half, def }: PlacedItem): ShadowCaster {
  const { x, y, z } = node.position;
  return { id: def.id, x, y, z, rot: node.rotation.y, half, strength: LIGHT_BASE.has(def.slot ?? '') ? CONTACT.light : CONTACT.solid };
}

export function rugOf({ node, half, height }: PlacedItem): Rug {
  const { x, y, z } = node.position;
  return { x, z, rot: node.rotation.y, half, top: y + height };
}

/** Change dès qu'un meuble bouge, tourne ou change de modèle. */
export const groundKeyOf = ({ uid, def, node: { position: p, rotation } }: PlacedItem): string =>
  [uid, def.id, p.x.toFixed(3), p.y.toFixed(3), p.z.toFixed(3), rotation.y.toFixed(3)].join(':');
