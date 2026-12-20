import type { AppData } from './types';

const BASE = import.meta.env.BASE_URL;

async function json<T>(file: string): Promise<T> {
  const res = await fetch(`${BASE}data/${file}`);
  if (!res.ok) throw new Error(`Impossible de charger ${file} (${res.status})`);
  return res.json() as Promise<T>;
}

/** Charge les 4 fichiers de public/data/. Modifiables sans recompiler. */
export async function loadData(): Promise<AppData> {
  const [materials, furniture, presets, properties] = await Promise.all([
    json<AppData['materials']>('materials.json'),
    json<AppData['furniture']>('furniture.json'),
    json<AppData['presets']>('presets.json'),
    json<AppData['properties']>('properties.json'),
  ]);
  return { materials, furniture, presets, properties };
}

export const formatPrice = (n: number | null) =>
  n === null ? 'Prix sur demande' : new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 }).format(n);

/** Aménagement d'origine d'un bien (public/data/layouts/<id>.json) ; null s'il n'y en a pas. */
export async function loadLayout(propertyId: string): Promise<import('./types').Layout | null> {
  const res = await fetch(`${BASE}data/layouts/${propertyId}.json`);
  if (!res.ok) return null;
  return res.json();
}
