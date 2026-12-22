import type { MaterialTarget, Property, SurfaceFinish } from '../../types';

/** Aspect réel du bien, pour toute la maison. */
export function lookOf(property: Property | null): Partial<Record<MaterialTarget, SurfaceFinish>> {
  const { facade, facadeColor, roof, wall, wallColor, floor, woodwork } = property?.look ?? {};
  return {
    ...(facade && { facade: { materialId: facade, color: facadeColor } }),
    ...(roof && { roof: { materialId: roof } }),
    ...(wall && { wall: { materialId: wall, color: wallColor } }),
    ...(floor && { floor: { materialId: floor } }),
    ...woodwork,
  };
}
