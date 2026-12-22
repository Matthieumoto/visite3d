import type { Material } from 'three';

/** Une matière opaque porte ombre ; une vitre laisse passer le soleil. */
export const blocksSun = (material: Material | Material[]): boolean => [material].flat().some((m) => !m.transparent);
