/**
 * Affiche l'aménagement : choisit ce qui se voit, charge les modèles qui manquent, puis prévient l'interface une seule fois
 * par action, quel que soit le nombre de meubles touchés.
 */
import { arrange, type Bodies } from '../../layout/arrangement';
import { withShutDoors } from '../../layout/level';
import type { Scene } from '../../layout/placement';
import type { ResolvedItem } from '../../layout/state';
import type { FurnitureDef, PlanData } from '../../types';
import { inOrder, OUTSIDE, ranksOf, type Standpoint } from './arrival';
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
/** Quand le chargement dure, les meubles arrivés se montrent à cet intervalle (ms) : un par un, tout serait à refaire à chaque fois. */
const PACKET = 400;

export class FurnitureDisplay {
  readonly stage: FurnitureStage;
  readonly spaces: LevelSpaces;
  /** Vrai pendant un geste : l'interface sera prévenue à la fin. */
  paused = false;
  private shown: View = EMPTY;
  /** Quelque chose a changé depuis la dernière notification. */
  private dirty = false;
  private closed = false;
  private standpoint = OUTSIDE;
  /** Modèles demandés depuis la dernière fois qu'il ne manquait rien, et leur rang d'arrivée. */
  private readonly awaited = new Set<FurnitureDef>();
  private ranks: ReadonlyMap<FurnitureDef, number> = new Map();
  /** Dernier paquet montré, et l'interface sait-elle que ça dure ? */
  private packetAt = 0;
  private announced = false;

  /** `current` : tous les objets de l'état courant, à redemander quand un modèle arrive. */
  constructor(
    private readonly host: FurnitureHost,
    private readonly models: FurnitureModels,
    private readonly plan: PlanData | null,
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

  get complete(): boolean {
    return !this.awaited.size;
  }

  /** Un étage et ce qui s'y trouve, pour les règles de pose. */
  sceneAt(level: number): Scene {
    return { space: this.spaces.of(level), others: [...this.shown.bodies.values()].filter((b) => b.level === level) };
  }

  /** Le même étage tel qu'on le voit : on ne tire rien à travers une porte fermée. */
  sceneSeen(level: number): Scene {
    const { space, others } = this.sceneAt(level), shut = this.host.shutDoors?.();
    return { space: space && shut ? withShutDoors(space, shut) : space, others };
  }

  readonly labelOf = (uid: string): string => this.shown.items.find((r) => r.uid === uid)?.item.label ?? 'un meuble';

  /** Note qu'il y a du nouveau pour l'interface. */
  touch(): void {
    this.dirty = true;
  }

  /** Affiche l'aménagement, charge ce qui manque, puis prévient une seule fois ; si le chargement dure, à chaque paquet. */
  async show(view = this.viewOf(this.current())): Promise<void> {
    const missing = this.draw(view);
    // Un modèle déjà en route a été demandé par une autre action : c'est elle qui préviendra quand il arrivera.
    if (missing.every((d) => this.models.isLoading(d))) this.flush();
    if (!missing.length) return;
    if (!this.awaited.size) this.packetAt = performance.now();
    for (const def of missing) this.awaited.add(def);
    await Promise.all(this.call(missing).map((coming) => coming.then(() => this.arrived())));
    if (this.closed) return;
    this.draw(this.viewOf(this.current()));
    this.flush();
    if (!this.late.length) this.settle();
  }

  /** Le visiteur regarde ailleurs : ce qui s'y trouve arrive d'abord. */
  favour(from: Standpoint): void {
    this.standpoint = from;
    if (this.late.length) this.call(this.late);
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

  /** Modèles attendus qui ne sont pas encore là. */
  private get late(): FurnitureDef[] {
    return [...this.awaited].filter((d) => this.models.isLoading(d));
  }

  /** Demande des modèles, ceux que le visiteur a sous les yeux d'abord. */
  private call(defs: readonly FurnitureDef[]): Promise<boolean>[] {
    this.ranks = ranksOf(this.plan, this.standpoint, this.shown.items);
    return this.models.prepareAll(inOrder(defs, this.ranks));
  }

  /** Un modèle de plus : de temps en temps, on montre ceux qui sont là. Les derniers, c'est `show` qui les montre. */
  private arrived(): void {
    const { late } = this, now = performance.now();
    if (this.closed || !late.length || now - this.packetAt < PACKET) return;
    this.packetAt = now;
    this.draw(this.viewOf(this.current()));
    this.flush();
    this.announced = true;
    this.host.onArrival?.({ share: 1 - late.length / this.awaited.size, inView: !late.some((d) => this.ranks.get(d) === 0) });
  }

  /** Tout est là. */
  private settle(): void {
    this.awaited.clear();
    if (this.announced) this.host.onArrival?.(null);
    this.announced = false;
  }

  private draw(view: View): FurnitureDef[] {
    this.shown = view;
    const { changed, missing } = this.stage.sync(view.items, view.bodies);
    this.dirty ||= changed;
    return missing;
  }
}
