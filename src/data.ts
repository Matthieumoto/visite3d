import type { AppData, Layout, PlanData } from './types';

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

/** Fichier propre à un bien ; null s'il n'existe pas (le serveur de développement répond alors par la page du site). */
async function optional<T>(file: string): Promise<T | null> {
  const res = await fetch(`${BASE}data/${file}`);
  // En panne n'est pas absent.
  if (res.status >= 500) throw new Error(`Impossible de charger ${file} (${res.status})`);
  if (!res.ok || /text\/html/.test(res.headers.get('content-type') ?? '')) return null;
  return res.json() as Promise<T>;
}

/** Aménagement d'origine d'un bien. */
export const loadLayout = (propertyId: string) => optional<Layout>(`layouts/${propertyId}.json`);

/** Plan d'un bien : murs, portes, pièces. */
export const loadPlan = (propertyId: string) => optional<PlanData>(`plans/${propertyId}.json`);
