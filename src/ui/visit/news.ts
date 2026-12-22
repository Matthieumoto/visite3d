/** Ce que le moteur de meubles signale, mis en une phrase à dire une seule fois. */
import type { FurnitureWarning } from '../../three/furniture/types';

export interface News {
  /** null : rien de nouveau à dire. */
  text: string | null;
  /** Ce qui est déjà dit et toujours vrai. Un problème réglé en sort : s'il revient, on le redira. */
  told: ReadonlySet<string>;
}

/** Phrases données en entier ; les suivantes sont seulement comptées. */
const SPELLED = 2;

/** L'enregistrement impossible n'en fait pas partie : tant qu'il dure, il reste affiché (LayoutNotice). */
export function newsOf(warnings: readonly FurnitureWarning[], told: ReadonlySet<string>): News {
  const passing = warnings.filter((w) => w.kind !== 'storage');
  const fresh = passing.filter((w) => !told.has(w.message));
  const models = fresh.filter((w) => w.kind === 'model').map((w) => w.message);
  const others = fresh.filter((w) => w.kind !== 'model').map((w) => w.message);
  const sentences = [
    ...(models.length > 1 ? [`${models.length} meubles n’ont pas pu être chargés. Vérifiez votre connexion, puis rechargez la page.`] : models),
    ...others.slice(0, SPELLED),
    ...(others.length > SPELLED ? [`Et ${others.length - SPELLED} autres.`] : []),
  ];
  return { text: sentences.join(' ') || null, told: new Set(passing.map((w) => w.message)) };
}
