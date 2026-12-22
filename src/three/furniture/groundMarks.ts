/** Ce que les meubles laissent au sol : ombre de contact, et tapis sur lesquels elle se pose. */
import { mountOf } from '../../layout/bodies';
import type { Rug, ShadowCaster } from '../render/contactShadows';
import type { PlacedItem } from './types';

/** Marque au sol d'un meuble sans ombre calculée : pleine pour un caisson, légère pour un meuble sur pieds. */
const LIGHT_BASE = new Set(['chair', 'stool', 'dining_table', 'coffee_table', 'side_table', 'desk', 'desk_chair', 'console', 'bench', 'outdoor_table', 'outdoor_seat', 'lamp_floor']);
const CONTACT = { light: 0.32, solid: 0.62 };
/** Au-delà (m), ce qu'on pose à plat n'est plus une surface où marcher : arches d'un tapis d'éveil, petit train, chaussures. */
const FLAT = 0.05;

function casterOf({ node, half, def }: PlacedItem): ShadowCaster {
  const { x, y, z } = node.position;
  return { id: def.id, x, y, z, rot: node.rotation.y, half, strength: LIGHT_BASE.has(def.slot ?? '') ? CONTACT.light : CONTACT.solid };
}

function rugOf({ node, half, height }: PlacedItem): Rug {
  const { x, y, z } = node.position;
  return { x, z, rot: node.rotation.y, half, top: y + height };
}

export const castersOf = (items: readonly PlacedItem[]): ShadowCaster[] => items.filter((p) => mountOf(p.def) === 'floor').map(casterOf);

/** Tapis et dalles qui passeraient par-dessus les ombres : elles se posent dessus. */
export const rugsOf = (items: readonly PlacedItem[]): Rug[] => items.filter((p) => mountOf(p.def) === 'rug' && p.height <= FLAT).map(rugOf);

/** Change dès qu'un meuble bouge, tourne ou change de modèle. */
export const groundKeyOf = ({ uid, def, node: { position: p, rotation } }: PlacedItem): string =>
  [uid, def.id, p.x.toFixed(3), p.y.toFixed(3), p.z.toFixed(3), rotation.y.toFixed(3)].join(':');
