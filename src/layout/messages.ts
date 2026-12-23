/** Ce qui ne va pas à une place donnée, en phrases à montrer telles quelles. */
import type { Body } from './bodies';
import { blockersOf, warningsOf, type Blocker, type PlacementWarning, type Scene } from './placement';

export interface PlacementIssue {
  /** Vrai : la place est interdite. Faux : simple gêne, le meuble peut rester. */
  readonly blocking: boolean;
  readonly message: string;
}

/** Nom affiché d'un meuble. */
export type LabelOf = (uid: string) => string;

function blockerMessage({ kind, name, push }: Blocker, labelOf: LabelOf): string {
  switch (kind) {
    case 'furniture': return `Touche : ${labelOf(name)}.`;
    case 'wall': return 'Touche un mur ou l’escalier.';
    case 'passage': return 'Boucherait une porte.';
    case 'outside': return push ? 'Sort du terrain.' : 'Sort de la maison.';
    case 'rooted': return 'Se plante au jardin.';
    case 'tall': return 'Trop haut pour la pièce.';
  }
}

function warningMessage({ kind, name }: PlacementWarning, labelOf: LabelOf): string {
  switch (kind) {
    case 'passage': return 'Gêne le passage d’une porte.';
    case 'overlap': return `Touche ce qui est accroché au-dessus : ${labelOf(name)}.`;
    case 'beside': return `Touche : ${labelOf(name)}.`;
  }
}

/** Tout ce qui gêne un objet là où il est, le plus grave d'abord, sans répétition. */
export function issuesOf(scene: Scene, body: Body, labelOf: LabelOf): PlacementIssue[] {
  const blockers = blockersOf(scene, body);
  const shut = blockers.some((b) => b.kind === 'passage');
  const hard = new Set(blockers.map((b) => blockerMessage(b, labelOf)));
  const soft = new Set(warningsOf(scene, body).filter((w) => !shut || w.kind !== 'passage').map((w) => warningMessage(w, labelOf)));
  return [...[...hard].map((message) => ({ blocking: true, message })), ...[...soft].map((message) => ({ blocking: false, message }))];
}

/** Pourquoi cette place est refusée, ou null si elle convient. */
export const refusalOf = (scene: Scene, body: Body, labelOf: LabelOf): string | null =>
  issuesOf(scene, body, labelOf).find((i) => i.blocking)?.message ?? null;
