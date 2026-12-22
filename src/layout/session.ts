/**
 * L'aménagement en cours : son histoire (annuler, rétablir, gestes) et sa sauvegarde automatique.
 * Ouvert depuis un lien, il reste « à l'essai » : rien n'est enregistré tant que le visiteur ne le garde pas.
 */
import type { LayoutStateV2 } from '../types';
import { amend, begin, cancel, canRedo, canUndo, createHistory, end, record, redo, undo, type History } from './history';
import { readState, type StateRules } from './sanitize';
import { initialState } from './state';
import { loadState, saveState, type StorageLike } from './storage';

/** Une étape de l'histoire. */
interface Snapshot {
  readonly state: LayoutStateV2;
  /** Vient d'un lien partagé et n'est pas encore gardé. */
  readonly draft: boolean;
}

/** Deux valeurs d'un même réglage plus proches que ça (ms) ne font qu'une étape : c'est le même geste sur le curseur. */
const TUNING_PAUSE = 900;

/** Un aménagement relu d'un lien ne range pas ses clés comme celui qu'on a construit : on les trie pour comparer. */
const sorted = (_key: string, value: unknown): unknown => (typeof value === 'object' && value !== null && !Array.isArray(value)
  ? Object.fromEntries(Object.entries(value).sort(([a], [b]) => (a < b ? -1 : 1))) : value);
const sameState = (a: LayoutStateV2, b: LayoutStateV2) => a === b || JSON.stringify(a, sorted) === JSON.stringify(b, sorted);
const sameSnapshot = (a: Snapshot, b: Snapshot) => a.draft === b.draft && sameState(a.state, b.state);

export class LayoutSession {
  private history: History<Snapshot>;
  private loadNotice: string | null;
  private saveNotice: string | null = null;
  /** Ce que le visiteur avait avant d'ouvrir un aménagement partagé. */
  private own: LayoutStateV2 | null = null;
  /** Réglage continu en cours : ce qu'on règle, et quand il a bougé pour la dernière fois. */
  private tuning: { readonly key: string; readonly at: number } | null = null;

  constructor(private readonly rules: StateRules, private readonly storage: StorageLike | null) {
    const { state, warning } = loadState(storage, rules);
    this.history = createHistory({ state: state ?? initialState(rules.ctx), draft: false });
    this.loadNotice = warning ?? null;
  }

  get state(): LayoutStateV2 {
    return this.history.present.state;
  }

  /** Aménagement partagé, pas encore gardé : la sauvegarde automatique est en pause. */
  get draft(): boolean {
    return this.history.present.draft;
  }

  /** Un geste est en cours. */
  get busy(): boolean {
    return this.history.gesture !== null;
  }

  get canUndo(): boolean {
    return canUndo(this.history);
  }

  get canRedo(): boolean {
    return canRedo(this.history);
  }

  /** Le visiteur n'a rien changé, ou tout remis : c'est l'aménagement d'origine. */
  get untouched(): boolean {
    return sameState(this.state, initialState(this.rules.ctx));
  }

  /** Ce qu'a donné la lecture de la sauvegarde : abîmée, incomplète… Vide si tout va bien, et dès que le visiteur change quelque chose. */
  get notices(): string[] {
    return this.loadNotice ? [this.loadNotice] : [];
  }

  /** Pourquoi les changements ne sont pas enregistrés ; null si tout va bien. */
  get unsaved(): string | null {
    return this.saveNotice;
  }

  /**
   * Enregistre un changement. Rend false s'il n'y en a pas. `tuning` nomme un réglage continu (curseur de couleur) : ses valeurs
   * successives ne font qu'une étape à annuler.
   */
  update(state: LayoutStateV2, tuning?: string): boolean {
    // Pendant un geste on ne compare que les références : la vraie comparaison se fait à la fin.
    if (this.busy ? state === this.state : sameState(state, this.state)) return false;
    const now = Date.now();
    const goesOn = tuning !== undefined && !this.busy && this.tuning?.key === tuning && now - this.tuning.at < TUNING_PAUSE;
    const next = { ...this.history.present, state };
    this.become(goesOn ? amend(this.history, next) : record(this.history, next));
    this.tuning = tuning === undefined ? null : { key: tuning, at: now };
    return true;
  }

  /**
   * Ouvre un autre aménagement (lien partagé, fichier), relu et contrôlé. Rend le nombre de valeurs écartées.
   * Celui qu'on a déjà ne s'ouvre pas une deuxième fois. Lève `InvalidState` si ce n'est pas un aménagement.
   */
  open(raw: LayoutStateV2, persist: boolean): number {
    const { state, dropped } = readState(raw, this.rules, 'lenient');
    if (!this.draft && sameState(state, this.state)) return dropped;
    if (!this.draft) this.own = this.state;
    // Un lien enregistré d'office n'efface pas ce que le visiteur n'a pas encore lu.
    const unread = this.loadNotice;
    this.become(record(this.history, { state, draft: !persist }));
    this.loadNotice = unread;
    return dropped;
  }

  /** Garde l'aménagement affiché et l'enregistre, avec les étapes qui y ont mené. Ce n'est pas une étape à annuler. */
  keep(): void {
    const kept = ({ state }: Snapshot): Snapshot => ({ state, draft: false });
    const { past, present, future } = this.history;
    this.history = { ...this.history, past: past.map(kept), present: kept(present), future: future.map(kept) };
    this.save();
  }

  /** Quitte l'aménagement partagé : celui du visiteur revient d'un coup, quoi qu'il ait changé depuis. Faux s'il est déjà chez lui. */
  leave(): boolean {
    if (!this.draft || !this.own) return false;
    let next = undo(this.history);
    while (next.present.draft && canUndo(next)) next = undo(next);
    // Trop d'étapes pour l'histoire : on repart de ce qui avait été mis de côté.
    return this.become(next.present.draft ? record(end(this.history), { state: this.own, draft: false }) : next);
  }

  begin(): void {
    this.tuning = null;
    this.history = begin(this.history);
  }

  /** Termine le geste. Rend false s'il n'a rien changé. */
  end(): boolean {
    const start = this.history.gesture?.start;
    if (!start) return false;
    const closed = end(this.history, sameSnapshot);
    const changed = closed.present !== start;
    this.history = closed;
    if (changed) this.save();
    return changed;
  }

  /** Abandonne le geste : tout redevient comme à son début. Rend false s'il n'y avait rien à défaire. */
  cancel(): boolean {
    return this.become(cancel(this.history));
  }

  undo(): boolean {
    return this.become(undo(this.history));
  }

  redo(): boolean {
    return this.become(redo(this.history));
  }

  private become(next: History<Snapshot>): boolean {
    this.tuning = null;
    const changed = next.present !== this.history.present;
    const abandoned = this.busy && next.present === this.history.gesture?.start;
    this.history = next;
    if (changed && !this.busy && !abandoned) this.save();
    return changed;
  }

  private save(): void {
    if (this.draft) return;
    this.saveNotice = saveState(this.storage, this.rules.ctx.layout.property, this.state);
    if (!this.saveNotice) this.loadNotice = null;
  }
}
