/** Annuler / rétablir. Un geste (glisser, tourner à la main) compte pour une seule étape, quel que soit le nombre de mouvements. */

/** Nombre d'étapes gardées. */
export const HISTORY_LIMIT = 50;

export interface History<T> {
  readonly past: readonly T[];
  readonly present: T;
  readonly future: readonly T[];
  /** Valeur au début du geste en cours. */
  readonly gesture: { readonly start: T } | null;
}

export const createHistory = <T>(present: T): History<T> => ({ past: [], present, future: [], gesture: null });

export const canUndo = <T>(h: History<T>): boolean => h.past.length > 0;
export const canRedo = <T>(h: History<T>): boolean => h.future.length > 0;

const push = <T>(past: readonly T[], value: T): T[] => [...past, value].slice(-HISTORY_LIMIT);

/** Enregistre un changement. Pendant un geste, il remplace seulement la valeur courante. */
export function record<T>(h: History<T>, next: T): History<T> {
  if (Object.is(next, h.present)) return h;
  if (h.gesture) return { ...h, present: next };
  return { past: push(h.past, h.present), present: next, future: [], gesture: null };
}

/** Corrige la dernière étape au lieu d'en ajouter une : un curseur qu'on fait glisser. */
export function amend<T>(h: History<T>, next: T): History<T> {
  return Object.is(next, h.present) ? h : { ...h, present: next, future: [] };
}

export function begin<T>(h: History<T>): History<T> {
  return h.gesture ? h : { ...h, gesture: { start: h.present } };
}

/** Termine le geste : une étape s'il a changé quelque chose, aucune sinon. */
export function end<T>(h: History<T>, same: (a: T, b: T) => boolean = Object.is): History<T> {
  if (!h.gesture) return h;
  const { start } = h.gesture;
  if (same(start, h.present)) return { ...h, present: start, gesture: null };
  return { past: push(h.past, start), present: h.present, future: [], gesture: null };
}

/** Abandonne le geste : tout redevient comme à son début. */
export function cancel<T>(h: History<T>): History<T> {
  return h.gesture ? { ...h, present: h.gesture.start, gesture: null } : h;
}

export function undo<T>(h: History<T>): History<T> {
  const closed = end(h);
  if (!closed.past.length) return closed;
  return { past: closed.past.slice(0, -1), present: closed.past[closed.past.length - 1], future: [closed.present, ...closed.future], gesture: null };
}

export function redo<T>(h: History<T>): History<T> {
  const closed = end(h);
  if (!closed.future.length) return closed;
  return { past: push(closed.past, closed.present), present: closed.future[0], future: closed.future.slice(1), gesture: null };
}
