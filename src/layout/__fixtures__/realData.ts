/** Vraies données du site pour les tests (jamais importé par le site). Le contenu grossit : ne pas figer de nombres. */
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import type { FurnitureCatalog, FurnitureDef, Layout, MaterialBank, PlanData, PresetFile } from '../../types';

const DATA = fileURLToPath(new URL('../../../public/data/', import.meta.url));
const read = <T>(file: string): T => JSON.parse(readFileSync(DATA + file, 'utf8')) as T;

export const realPlan = () => read<PlanData>('plans/vm3562.json');
export const realLayout = () => read<Layout>('layouts/vm3562.json');
export const realCatalog = () => read<FurnitureCatalog>('furniture.json');
export const realPresets = () => read<PresetFile>('presets.json');
export const realMaterials = () => read<MaterialBank>('materials.json');

/** Meuble inventé pour un test, sans dépendre du catalogue réel. */
export function fakeDef(id: string, change: Partial<FurnitureDef> = {}): FurnitureDef {
  return {
    id, name: id, category: 'storage', slot: 'sideboard', mount: 'floor', file: `${id}.glb`, dimensions: [1, 0.8, 0.5],
    variants: [{ id: 'clair', name: 'Clair', color: '#eeeeee' }, { id: 'fonce', name: 'Foncé', color: '#333333' }],
    defaultVariant: 'clair', brand: 'Test', price: null, currency: 'EUR', styles: [], ...change,
  };
}
