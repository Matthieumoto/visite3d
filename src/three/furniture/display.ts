/**
 * Affiche l'aménagement : choisit ce qui se voit, charge les modèles qui manquent, puis prévient l'interface une seule fois
 * par action, quel que soit le nombre de meubles touchés.
 */
import { arrange, type Bodies } from '../../layout/arrangement';
import type { Scene } from '../../layout/placement';
import type { ResolvedItem } from '../../layout/state';
import type { FurnitureDef, PlanData } from '../../types';
import type { FurnitureModels } from './models';
import { LevelSpaces } from './spaces';
import { FurnitureStage } from './stage';
import type { FurnitureHost } from './types';

/** Ce qu'on affiche : les objets, et la boîte de ceux qui sont visibles. */
export interface View {
  readonly items: readonly ResolvedItem[];
  readonly bodies: Bodies;
}

const EMPTY: View = { items: [], bodies: new Map() };

export class FurnitureDisplay {
  readonly stage: FurnitureStage;
  readonly spaces: LevelSpaces;
  /** Vrai pendant un geste : l'interface sera prévenue à la fin. */
  paused = false;
  private shown: View = EMPTY;
  /** Quelque chose a changé depuis la dernière notification. */
  private dirty = false;
  private closed = false;

  /** `current` : tous les objets de l'état courant, à redemander quand un modèle arrive. */
  constructor(
    private readonly host: FurnitureHost,
    private readonly models: FurnitureModels,
    plan: PlanData | null,
    private readonly current: () => readonly ResolvedItem[],
  ) {
    this.stage = new FurnitureStage(host, models);
    this.spaces = new LevelSpaces(host, plan);
  }

  get view(): View {
    return this.shown;
  }

  /** Objets à montrer : ceux dont l'étage existe et dont le modèle n'est pas introuvable. */
  viewOf(items: readonly ResolvedItem[]): View {
    const usable = items.filter((r) => !this.models.hasFailed(r.def) && this.host.levelGroup(r.level));
    return { items: usable, bodies: arrange(usable, this.spaces.of) };
  }

  /** Un étage et ce qui s'y trouve, pour les règles de pose. */
  sceneAt(level: number): Scene {
    return { space: this.spaces.of(level), others: [...this.shown.bodies.values()].filter((b) => b.level === level) };
  }

  readonly labelOf = (uid: string): string => this.shown.items.find((r) => r.uid === uid)?.item.label ?? 'un meuble';

  /** Note qu'il y a du nouveau pour l'interface. */
  touch(): void {
    this.dirty = true;
  }

  /** Affiche l'aménagement, charge ce qui manque, puis prévient une seule fois. */
  async show(view = this.viewOf(this.current())): Promise<void> {
    const missing = this.draw(view);
    // Un modèle déjà en route a été demandé par une autre action : c'est elle qui préviendra quand il arrivera.
    if (missing.every((d) => this.models.isLoading(d))) this.flush();
    if (!missing.length) return;
    await Promise.all(missing.map((d) => this.models.prepare(d)));
    if (this.closed) return;
    this.draw(this.viewOf(this.current()));
    this.flush();
  }

  /** Prévient l'interface s'il y a du nouveau. */
  flush(): void {
    if (!this.dirty || this.paused || this.closed) return;
    this.dirty = false;
    this.host.onChange();
  }

  dispose(): void {
    this.closed = true;
    this.shown = EMPTY;
    this.stage.clear();
  }

  private draw(view: View): FurnitureDef[] {
    this.shown = view;
    const { changed, missing } = this.stage.sync(view.items, view.bodies);
    this.dirty ||= changed;
    return missing;
  }
}
