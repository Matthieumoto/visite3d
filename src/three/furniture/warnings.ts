/** Ce que le visiteur doit savoir sur ses meubles, en phrases à montrer telles quelles. */
import { missingItems, resolveItems, type LayoutContext } from '../../layout/state';
import type { FurnitureDef, LayoutStateV2 } from '../../types';
import type { FurnitureWarning } from './types';

export interface WarningSources {
  /** Meubles dont le fichier 3D est illisible. */
  readonly failures: readonly FurnitureDef[];
  /** Messages de la sauvegarde. */
  readonly notices: readonly string[];
  /** Valeurs écartées du dernier aménagement ouvert. */
  readonly dropped: number;
  hasLevel(index: number): boolean;
}

function droppedMessage(count: number): string {
  return count > 1
    ? `${count} éléments de cet aménagement n’existent plus et ont été ignorés.`
    : `${count} élément de cet aménagement n’existe plus et a été ignoré.`;
}

/** Recalculé à chaque appel : un problème réglé disparaît de la liste. */
export function collectWarnings(ctx: LayoutContext, state: LayoutStateV2, { failures, notices, dropped, hasLevel }: WarningSources): FurnitureWarning[] {
  const data = [
    ...missingItems(ctx, state).map(({ label }) => `Aucun modèle à montrer pour « ${label} ».`),
    ...resolveItems(ctx, state).filter((r) => !hasLevel(r.level)).map((r) => `« ${r.item.label} » est prévu à un étage qui n’existe pas.`),
    ...(dropped ? [droppedMessage(dropped)] : []),
  ];
  return [
    ...failures.map((d): FurnitureWarning => ({ kind: 'model', message: `« ${d.name} » n’a pas pu être chargé.` })),
    ...data.map((message): FurnitureWarning => ({ kind: 'data', message })),
    ...notices.map((message): FurnitureWarning => ({ kind: 'storage', message })),
  ];
}
