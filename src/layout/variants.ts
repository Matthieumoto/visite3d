/** Coloris d'un meuble : un de ceux du catalogue, ou n'importe quelle couleur si le meuble a une partie recolorable. */
import type { FurnitureDef, FurnitureVariant } from '../types';

const FREE_COLOR = /^#[0-9a-f]{6}$/;

/** Coloris désigné par son id ou par une couleur (#rrggbb). null si le meuble ne peut pas le prendre. */
export function variantFor(def: Pick<FurnitureDef, 'variants' | 'tint'>, choice: string): FurnitureVariant | null {
  const known = def.variants.find((v) => v.id === choice);
  if (known) return known;
  const color = choice.toLowerCase();
  if (!def.tint || !FREE_COLOR.test(color)) return null;
  return def.variants.find((v) => v.color.toLowerCase() === color) ?? { id: color, name: 'Couleur libre', color };
}

/** Le premier choix possible, sinon le coloris par défaut du catalogue. */
export function firstVariant(def: FurnitureDef, ...choices: (string | undefined)[]): FurnitureVariant | null {
  for (const choice of [...choices, def.defaultVariant]) {
    const found = choice ? variantFor(def, choice) : null;
    if (found) return found;
  }
  return def.variants[0] ?? null;
}
