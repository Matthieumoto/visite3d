/** Sauvegarde de l'aménagement dans le navigateur. Toute donnée relue est contrôlée ; un échec donne toujours un message. */
import type { LayoutStateV2 } from '../types';
import { readState, type StateRules } from './sanitize';

export const storageKey = (property: string): string => `visite3d:layout:v2:${property}`;
/** Ancienne sauvegarde (v1) : lue si la v2 n'existe pas, jamais modifiée. */
export const legacyKey = (property: string): string => `visite3d:layout:${property}`;

/** La partie de `localStorage` dont on se sert. */
export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

export interface LoadResult {
  /** null : rien d'enregistré, ou rien de lisible. */
  readonly state: LayoutStateV2 | null;
  readonly warning?: string;
}

const REFUSED = 'Le navigateur refuse l’enregistrement (navigation privée ?) : l’aménagement sera perdu en fermant la page.';
const FULL = 'La mémoire du navigateur est pleine : l’aménagement n’est pas enregistré.';
const UNREADABLE = 'L’aménagement enregistré est illisible : on repart de celui d’origine.';

/** `localStorage`, ou null si le navigateur en interdit l'accès. */
export function browserStorage(): StorageLike | null {
  try {
    return globalThis.localStorage ?? null;
  } catch {
    return null; // le refus est signalé à la première sauvegarde (voir saveState)
  }
}

/** v1 : mêmes modifications, rangées dans `items`, sans ajouts ni finitions. */
function fromLegacy(raw: unknown): unknown {
  if (typeof raw !== 'object' || raw === null || (raw as { version?: unknown }).version !== 1) return null;
  const { style, emptied, items } = raw as Record<string, unknown>;
  return { version: 2, style, emptied: emptied === true, overrides: items, added: [], finishes: {} };
}

export function loadState(storage: StorageLike | null, rules: StateRules): LoadResult {
  if (!storage) return { state: null };
  const { property } = rules.ctx.layout;
  let current: string | null, legacy: string | null;
  try {
    current = storage.getItem(storageKey(property));
    legacy = current === null ? storage.getItem(legacyKey(property)) : null;
  } catch {
    return { state: null, warning: REFUSED };
  }
  const text = current ?? legacy;
  if (text === null) return { state: null };
  try {
    const raw: unknown = JSON.parse(text);
    const { state, dropped } = readState(current === null ? fromLegacy(raw) : raw, rules, 'lenient');
    if (!dropped) return { state };
    return { state, warning: `${dropped} élément${dropped > 1 ? 's' : ''} de l’aménagement enregistré n’existe${dropped > 1 ? 'nt' : ''} plus et ${dropped > 1 ? 'ont été ignorés' : 'a été ignoré'}.` };
  } catch {
    return { state: null, warning: UNREADABLE };
  }
}

/** Enregistre l'aménagement. Rend un message à afficher en cas d'échec, null si tout va bien. */
export function saveState(storage: StorageLike | null, property: string, state: LayoutStateV2): string | null {
  if (!storage) return REFUSED;
  try {
    storage.setItem(storageKey(property), JSON.stringify(state));
    return null;
  } catch (error) {
    return (error as { name?: string } | null)?.name === 'QuotaExceededError' ? FULL : REFUSED;
  }
}
