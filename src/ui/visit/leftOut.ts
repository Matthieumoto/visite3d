/** « Remettre les meubles » : ce qui n'a pas retrouvé sa place, dit en une ou deux phrases. */
import type { LayoutStateV2 } from '../../types';

/** Ajouts nommés un par un ; au-delà, ils sont seulement comptés. */
const NAMED = 2;

const removedCount = ({ overrides }: LayoutStateV2): number => Object.values(overrides).filter((o) => o.removed).length;

function furnitureLeft(count: number): string | null {
  if (count < 1) return null;
  if (count === 1) return 'Un meuble n’avait plus la place : il est dans « Meubles retirés ».';
  return `${count} meubles n’avaient plus la place : ils sont dans « Meubles retirés ».`;
}

function additionsLost(names: readonly string[]): string | null {
  if (!names.length) return null;
  if (names.length === 1) return `« ${names[0]} » n’avait plus la place et ne revient pas.`;
  const each = names.length <= NAMED && new Set(names).size === names.length;
  return `${each ? names.map((n) => `« ${n} »`).join(' et ') : `${names.length} de vos ajouts`} n’avaient plus la place et ne reviennent pas.`;
}

/**
 * Un meuble d'origine qui n'a plus la place se remet depuis « Meubles retirés ». Un ajout n'y est pas : il est perdu, sauf à
 * annuler, donc on dit lequel. null : tout est revenu.
 */
export function leftOut(before: LayoutStateV2, after: LayoutStateV2, nameOf: (model: string) => string | undefined): string | null {
  const still = new Set(after.added.map((a) => a.uid));
  const lost = before.added.filter((a) => !still.has(a.uid)).map((a) => nameOf(a.model) ?? 'Meuble ajouté');
  return [furnitureLeft(removedCount(after) - removedCount(before)), additionsLost(lost)].filter(Boolean).join(' ') || null;
}
