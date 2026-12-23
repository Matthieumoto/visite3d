/**
 * Les meubles d'un bien : l'aménagement d'origine (public/data/layouts/<bien>.json) et tout ce que le visiteur en fait.
 * Ajouter, déplacer, tourner, remplacer, recolorer, retirer, annuler, enregistrer, ouvrir un lien partagé.
 *
 * Les règles sont dans src/layout/ (sans three.js), l'affichage dans furniture/display.ts, les gestes dans furniture/handling.ts.
 * Ici on les relie : une action change l'état, l'état est affiché, puis l'interface est prévenue, une seule fois par action.
 *
 * Repère : l'aménagement est en coordonnées du plan (X droite, Y vers le fond, degrés). Three.js : x = x, z = -y.
 */
import { MathUtils, type Raycaster } from 'three';
import { follow } from '../layout/arrangement';
import { bodyAt, shapeOf, type Body } from '../layout/bodies';
import { normalizeDeg } from '../layout/geometry';
import { issuesOf, type PlacementIssue } from '../layout/messages';
import { blockersOf, type Scene } from '../layout/placement';
import { adaptModels, refilled, refit } from '../layout/refit';
import { MAX_ITEMS } from '../layout/sanitize';
import { LayoutSession } from '../layout/session';
import { rivalFor, spotFor } from '../layout/spot';
import { stanceFor } from '../layout/stance';
import {
  addItem, duplicateItem, finishesOf, houseFinishesOf, initialState, isPlaced, isUsable, layoutContext, moveItems, recolorItem, refurnished, removeItems,
  replaceItem, resetItem, resolveItems, restoreItem, setHouseFinish, setRoomFinishes, withAmbiance, withEmptied, withStyle,
  type LayoutContext,
} from '../layout/state';
import { browserStorage } from '../layout/storage';
import { duplicatePose } from '../layout/suggest';
import { carried } from '../layout/support';
import { variantFor } from '../layout/variants';
import type {
  Ambiance, AppData, FurnitureDef, FurnitureStyle, HouseFinishes, HouseTarget, Layout, LayoutStateV2, PlanData, Point2,
  RoomFinish, SurfaceFinish,
} from '../types';
import { FurnitureDisplay } from './furniture/display';
import { FurnitureHandling } from './furniture/handling';
import { loadFurniture } from './furniture/loaders';
import { FurnitureModels } from './furniture/models';
import type {
  FurnitureHost, FurnitureObstacle, FurnitureOptions, FurnitureWarning, ObstacleOptions, PlacedItem, Spot, Standpoint, Wish,
} from './furniture/types';
import { collectWarnings } from './furniture/warnings';

export { disposeSharedLoaders, sharedLoaders } from './furniture/loaders';
export type {
  Arrival, FurnitureHost, FurnitureObstacle, FurnitureOptions, FurnitureWarning, PlacedItem, Spot, Standpoint, Wish,
} from './furniture/types';

/** Refus faute de place : l'interface peut dire où, et proposer un remplacement (voir `rival`). */
export const NO_ROOM = 'Pas assez de place ici pour ce meuble.';
const UNKNOWN = 'Ce meuble n’est pas au catalogue.';
const GONE = 'Ce meuble n’est plus là.';
const TOO_MANY = `Pas plus de ${MAX_ITEMS} meubles ajoutés.`;

/** `live` : valeur de passage d'un curseur. L'affichage suit, mais tout le glissement ne fait qu'une étape à annuler. */
export interface Adjust {
  live?: boolean;
}

interface ChangeOptions {
  /** Objet tenu : ce qui est posé dessus le suit, pas lui. */
  held?: string;
  carry?: boolean;
  /** Réglage continu en cours (voir LayoutSession.update). */
  tuning?: string | false;
}

export class FurnitureManager {
  private readonly ctx: LayoutContext;
  private readonly session: LayoutSession;
  private readonly models: FurnitureModels;
  private readonly display: FurnitureDisplay;
  private readonly handling: FurnitureHandling;
  /** Dernier remplacement demandé pour chaque meuble. */
  private readonly requests = new Map<string, symbol>();
  private lastRefusal: string | null = null;
  /** Valeurs écartées du dernier aménagement ouvert. */
  private dropped = 0;
  private closed = false;

  constructor(
    private readonly data: AppData,
    readonly layout: Layout,
    private readonly host: FurnitureHost,
    private readonly plan: PlanData | null = null,
    { loadModel = loadFurniture, storage = browserStorage() }: FurnitureOptions = {},
  ) {
    this.ctx = layoutContext(layout, data.furniture, this.styles(), { ambiances: this.ambiances(), plan });
    this.session = new LayoutSession({ ctx: this.ctx, plan, materials: data.materials.materials }, storage);
    this.models = new FurnitureModels(loadModel, {
      library: host.libMaterial && ((name, color) => host.libMaterial?.(name, color) ?? null),
      dress: host.dress && ((names) => host.dress!(names)),
      onError: (def, error) => console.warn(`Meuble ${def.id} : chargement impossible`, error),
    });
    this.display = new FurnitureDisplay(host, this.models, plan, () => resolveItems(this.ctx, this.session.state));
    this.handling = new FurnitureHandling(this.display, this.session, {
      move: (uid, move) => void this.change(moveItems(this.ctx, this.session.state, { [uid]: move }), { held: uid }),
      refuse: (reason) => this.refuse(reason),
    });
  }

  /** Pose tout l'aménagement. À appeler une fois la maison chargée (et de nouveau si elle change). */
  async init(): Promise<void> {
    this.display.spaces.clear();
    this.models.retry();
    this.display.touch();
    await this.display.show();
  }

  /** Tous les meubles demandés sont là (ou introuvables). */
  get complete(): boolean {
    return this.display.complete;
  }

  /** D'où le visiteur regarde : pendant que les meubles arrivent, ceux qu'il a sous les yeux passent devant. */
  favour(from: Standpoint): void {
    this.display.favour(from);
  }

  dispose(): void {
    this.closed = true;
    this.display.dispose();
    this.handling.dispose();
    this.models.dispose();
  }

  // ---------------------------------------------------------------- lecture

  /** Meubles chargés, masqués compris : l'origine d'abord, puis les ajouts. */
  items(): PlacedItem[] {
    return this.display.stage.items;
  }

  get(uid: string): PlacedItem | null {
    return this.display.stage.get(uid);
  }

  /** Retiré, ou masqué parce que le logement est vidé. */
  isHidden(uid: string): boolean {
    return !this.display.view.bodies.has(uid);
  }

  /** Meubles en place, à l'endroit où ils sont maintenant. */
  presentItems(): { uid: string; label: string; level: number; at: Point2 }[] {
    const { items, bodies } = this.display.view;
    return items.filter((r) => bodies.has(r.uid)).map(({ uid, item, level, at }) => ({ uid, label: item.label, level, at }));
  }

  /** Meubles d'origine retirés par le visiteur, à proposer dans « Remettre ». */
  removedItems(): { uid: string; label: string; def: FurnitureDef }[] {
    const { overrides } = this.session.state;
    return this.display.view.items.filter((r) => overrides[r.uid]?.removed).map(({ uid, item, def }) => ({ uid, label: item.label, def }));
  }

  styles(): FurnitureStyle[] {
    return this.data.presets.furnitureStyles ?? [];
  }

  get style(): string {
    return this.session.state.style;
  }

  ambiances(): Ambiance[] {
    return this.data.presets.ambiances ?? [];
  }

  /** Ambiance choisie, même retouchée depuis. null : la maison telle qu'elle est. */
  get ambiance(): string | null {
    return this.session.state.ambiance ?? null;
  }

  get emptied(): boolean {
    return this.session.state.emptied;
  }

  /** Meubles interchangeables avec celui-ci, tous styles confondus. */
  alternatives(uid: string): FurnitureDef[] {
    const current = this.display.view.items.find((r) => r.uid === uid);
    if (!current) return [];
    return this.data.furniture.items.filter((d) => d.slot === current.item.slot && isUsable(d) && (!d.hidden || d === current.def));
  }

  /** Ce qui ne va pas à la place actuelle d'un meuble : `blocking` = interdit, sinon simple gêne. */
  issues(uid: string): PlacementIssue[] {
    const body = this.bodyOf(uid);
    return body ? issuesOf(this.display.sceneAt(body.level), body, this.display.labelOf) : [];
  }

  /** Où reculer pour bien voir un grand meuble posé aux pieds du visiteur (`from`, sur le plan) ; null s'il est bien où il est. */
  stance(uid: string, from: Point2): Point2 | null {
    const body = this.bodyOf(uid);
    return body ? stanceFor(this.display.sceneSeen(body.level), body, from) : null;
  }

  /** Raison du dernier refus, à montrer telle quelle ; null si la dernière action a réussi. */
  get refusal(): string | null {
    return this.lastRefusal;
  }

  /** Ce que le visiteur doit savoir : modèles illisibles, objets ignorés, sauvegarde impossible. À relire à chaque onChange. */
  warnings(): FurnitureWarning[] {
    const { state, notices, unsaved } = this.session;
    const { failures } = this.models;
    return collectWarnings(this.ctx, state, { failures, notices, unsaved, dropped: this.dropped, hasLevel: (i) => !!this.host.levelGroup(i) });
  }

  /** Meubles au sol à contourner pendant la marche, dans le monde. Même tableau tant que rien ne bouge : ne pas le modifier. */
  obstacles(options?: ObstacleOptions): FurnitureObstacle[] {
    return this.display.stage.obstacles(this.display.view.bodies, options);
  }

  /** Tout ce que le visiteur a changé. À lire seulement ; `exportState` en donne une copie. */
  get state(): Readonly<LayoutStateV2> {
    return this.session.state;
  }

  /** Le visiteur n'a rien changé : ouvrir l'aménagement d'un autre ne lui fait rien perdre. */
  get untouched(): boolean {
    return this.session.untouched;
  }

  // ---------------------------------------------------------------- composer

  /** Où ce meuble irait, sans rien poser. null s'il n'y a pas la place. `yaw` : direction du regard, en degrés. */
  suggest(modelId: string, wish: Wish): Spot | null {
    const asked = this.asked(modelId, wish);
    return asked && spotFor(asked.scene, asked.def, asked.wish);
  }

  /**
   * Quand `suggest` ne trouve pas de place : l'objet déjà là que ce modèle pourrait remplacer, dans la pièce visée. null s'il n'y
   * en a pas, ou s'ils sont pareils. `variant` : coloris voulu.
   */
  rival(modelId: string, { variant, ...wish }: Wish & { variant?: string }): string | null {
    const asked = this.asked(modelId, wish);
    if (!asked) return null;
    const others = this.display.view.items.filter((r) => r.def.id !== modelId || (variant !== undefined && r.variant?.id !== variant));
    return rivalFor(asked.scene, asked.def, asked.wish, (uid) => others.find((r) => r.uid === uid)?.def);
  }

  /**
   * Ajoute un meuble et rend son uid, ou null (voir `refusal`). Avec `at` et `rot`, il se pose là si c'est libre, sinon au plus
   * près ; sans `rot`, à la meilleure place près de `at` ; sans `at`, dans la pièce la plus adaptée.
   */
  async add(modelId: string, wish: Wish & { variant?: string }): Promise<string | null> {
    const def = await this.loaded(modelId);
    if (!def) return null;
    if (this.session.state.added.length >= MAX_ITEMS) return this.refuse(TOO_MANY);
    const spot = this.suggest(modelId, wish);
    if (!spot) return this.refuse(NO_ROOM);
    const variant = wish.variant === undefined ? undefined : variantFor(def, wish.variant)?.id;
    return this.insert(addItem(this.ctx, this.session.state, { ...spot, model: def.id, variant }));
  }

  /** Copie un meuble juste à côté : même modèle, même coloris. Rend l'uid de la copie, ou null (voir `refusal`). */
  async duplicate(uid: string): Promise<string | null> {
    await this.handling.idle();
    const body = this.bodyOf(uid);
    if (!body) return this.refuse(GONE);
    if (this.session.state.added.length >= MAX_ITEMS) return this.refuse(TOO_MANY);
    const pose = duplicatePose(this.display.sceneAt(body.level), body);
    if (!pose) return this.refuse(NO_ROOM);
    const height = body.mount === 'wall' || body.mount === 'surface' ? { z: Math.max(0, pose.z) } : {};
    const copy = duplicateItem(this.ctx, this.session.state, uid, { at: [pose.x, pose.y], rot: pose.rot, ...height });
    return copy && this.insert(copy);
  }

  /** Retire un meuble et ce qui est posé dessus. Un meuble d'origine peut être remis ; un ajout disparaît. */
  remove(uid: string): void {
    const body = this.bodyOf(uid);
    const riders = body ? carried(this.display.sceneAt(body.level).others, body).map((b) => b.uid) : [];
    this.requests.delete(uid);
    void this.change(removeItems(this.ctx, this.session.state, [uid, ...riders]));
  }

  /** Remet un meuble d'origine retiré. Si sa place est prise, il se met à côté. */
  restore(uid: string): Promise<void> {
    return this.bringBack(uid, restoreItem(this.ctx, this.session.state, uid));
  }

  /** Remet un meuble comme dans l'aménagement d'origine : modèle, coloris et place. */
  reset(uid: string): Promise<void> {
    return this.bringBack(uid, resetItem(this.ctx, this.session.state, uid));
  }

  /**
   * Remplace un meuble par un autre. L'ancien reste affiché pendant le chargement. Rend false si ça n'a pas pu se faire.
   * `variant` : coloris voulu ; sinon celui de l'ambiance ou du catalogue.
   */
  async replace(uid: string, modelId: string, variant?: string): Promise<boolean> {
    const request = Symbol(uid);
    this.requests.set(uid, request);
    const def = await this.loaded(modelId);
    if (this.requests.get(uid) !== request) return false;   // demande plus récente, ou meuble retiré entre-temps
    this.requests.delete(uid);
    if (!def) return false;
    const { state } = this.session;
    if (!this.display.view.items.some((r) => r.uid === uid)) {
      this.refuse(GONE);
      return false;
    }
    const swapped = replaceItem(this.ctx, state, uid, def.id);
    const next = variant === undefined ? swapped : recolorItem(this.ctx, swapped, uid, variant);
    await this.change(adaptModels(this.ctx, state, next, this.display.spaces.of));
    return true;
  }

  /** Change la couleur : un coloris du catalogue, ou une couleur libre (#rrggbb) si le meuble a une partie recolorable. */
  setVariant(uid: string, variant: string, { live }: Adjust = {}): void {
    void this.change(recolorItem(this.ctx, this.session.state, uid, variant), { tuning: live && `couleur:${uid}` });
  }

  /** Change de style : chaque emplacement prend le meuble du style ; places, retraits et ajouts sont conservés. */
  async setStyle(styleId: string): Promise<void> {
    this.startOver();
    const { state } = this.session;
    await this.change(adaptModels(this.ctx, state, withStyle(this.ctx, state, styleId), this.display.spaces.of));
  }

  /** Applique une ambiance, en une étape : mobilier, peintures, sols, portes, couleurs. null : la maison telle qu'elle est. */
  async setAmbiance(id: string | null): Promise<void> {
    const { state } = this.session;
    const next = withAmbiance(this.ctx, state, id);
    if (next === state) return;
    this.startOver();
    await this.change(adaptModels(this.ctx, state, next, this.display.spaces.of));
  }

  /**
   * Vide le logement (les équipements fixes et les arbres restent), ou y remet ce qui y était, ajouts compris, autour de ce que
   * le visiteur a posé depuis : les meubles d'origine qui n'y tiennent plus restent dans `removedItems`.
   */
  setEmptied(on: boolean): Promise<void> {
    const { state } = this.session;
    return this.change(on ? withEmptied(state, true) : refilled(this.ctx, state, this.display.spaces.of), { carry: false });
  }

  /** « Remeubler » : l'aménagement d'origine dans un style. Peinture et sols choisis sont gardés. */
  refurnish(styleId = this.style): Promise<void> {
    this.startOver();
    return this.change(refurnished(this.ctx, this.session.state, styleId), { carry: false });
  }

  /** Tout remettre comme au premier jour, peinture et sols compris. */
  resetAll(): Promise<void> {
    this.startOver();
    return this.change(initialState(this.ctx), { carry: false });
  }

  /** Peinture et sol d'une pièce, réglables séparément. null rend la finition d'origine. */
  setFinish(roomId: string, finish: RoomFinish | null): void {
    this.setFinishes([roomId], finish);
  }

  /** La même finition dans plusieurs pièces, en une étape. */
  setFinishes(roomIds: readonly string[], finish: RoomFinish | null, { live }: Adjust = {}): void {
    const { plan } = this;
    const known = plan ? roomIds.filter((id) => plan.levels.some((l) => l.rooms.some((r) => r.id === id))) : roomIds;
    void this.change(setRoomFinishes(this.session.state, known, finish), { tuning: live && `pieces:${Object.keys(finish ?? {}).join()}:${known.join()}` });
  }

  /** Finition de chaque pièce : l'origine, puis l'ambiance, puis les choix du visiteur. */
  finishes(): Record<string, RoomFinish> {
    return finishesOf(this.ctx, this.session.state);
  }

  /** Façade, toit, portes, volets… null rend l'aspect d'origine. */
  setHouseFinish(target: HouseTarget, finish: SurfaceFinish | null, { live }: Adjust = {}): void {
    void this.change(setHouseFinish(this.session.state, target, finish), { tuning: live && `maison:${target}` });
  }

  /** Ce que l'ambiance et le visiteur ont changé sur la maison ; le reste garde l'aspect du bien. */
  houseFinishes(): HouseFinishes {
    return houseFinishesOf(this.ctx, this.session.state);
  }

  // ---------------------------------------------------------------- déplacer

  /**
   * Amène l'objet là où vise le pointeur : au sol, sur un mur, au plafond ou sur un meuble selon sa pose, sans rien traverser.
   * Rend false s'il n'a pas pu y aller. À appeler entre `beginGesture` et `endGesture`, dès l'appui, pour garder le point saisi.
   */
  dragTo(uid: string, raycaster: Raycaster): boolean {
    return this.handling.dragTo(uid, raycaster);
  }

  /**
   * Déplace vers (x, z), dans le repère du niveau, en longeant les obstacles. Rend false s'il n'a pas bougé.
   * `save` faux : le déplacement continue, `saveMove` le terminera.
   */
  moveTo(uid: string, x: number, z: number, save = true): boolean {
    return this.handling.moveTo(uid, x, z, save);
  }

  /** Termine un déplacement fait avec `moveTo(…, false)`. */
  saveMove(_uid: string): void {
    this.handling.saveMove();
  }

  /** Tourne de `deg` degrés (sens trigonométrique vu de dessus) : quart de tour exact, sinon par crans de 15°. Faux si refusé. */
  rotate(uid: string, deg: number): boolean {
    const rot = this.bodyOf(uid)?.pose.rot ?? 0;
    return this.turnTo(uid, rot + deg, deg % 90 !== 0);
  }

  /** Oriente un meuble vers `rot` degrés, au cran de 15° le plus proche (`snap` faux : angle libre). Faux si refusé. */
  turnTo(uid: string, rot: number, snap = true): boolean {
    return this.handling.turnTo(uid, rot, snap);
  }

  /**
   * L'emprise au sol coupe-t-elle un mur, ou sort-elle de la maison ? (x, z) dans le repère du niveau, `rot` en radians.
   * Les autres meubles ne comptent pas : voir `issues`.
   */
  collides({ uid, item, def }: PlacedItem, x: number, z: number, rot: number): boolean {
    const [px, py] = this.toPlan(item.level, x, z);
    const body = bodyAt(shapeOf(uid, item.level, def), { x: px, y: py, rot: normalizeDeg(MathUtils.radToDeg(rot)), z: 0 });
    return blockersOf({ space: this.display.spaces.of(item.level), others: [] }, body).some((b) => b.kind !== 'passage');
  }

  /** Plan -> repère du groupe d'étage [x, z]. */
  toLocal(level: number, x: number, y: number): [number, number] {
    return this.display.stage.toLocal(level, x, y);
  }

  toPlan(level: number, x: number, z: number): Point2 {
    return this.display.stage.toPlan(level, x, z);
  }

  // ---------------------------------------------------------------- gestes, annuler, rétablir

  /** Tout ce qui suit, jusqu'à `endGesture`, ne fera qu'une étape à annuler et une notification. */
  beginGesture(): void {
    this.handling.begin();
  }

  endGesture(): void {
    this.handling.end();
  }

  /** Abandonne le geste : tout revient comme à son début. */
  cancelGesture(): void {
    this.handling.cancel();
  }

  get canUndo(): boolean {
    return this.session.canUndo;
  }

  get canRedo(): boolean {
    return this.session.canRedo;
  }

  undo(): boolean {
    return this.travel(() => this.session.undo());
  }

  redo(): boolean {
    return this.travel(() => this.session.redo());
  }

  // ---------------------------------------------------------------- partager

  /** Copie de l'aménagement, à passer à `encodeShare` (src/layout/share.ts). */
  exportState(): LayoutStateV2 {
    return structuredClone(this.session.state);
  }

  /** L'aménagement affiché vient d'un lien et n'est pas encore gardé : rien n'est enregistré jusqu'à `persist()`. */
  get isDraft(): boolean {
    return this.session.draft;
  }

  /**
   * Ouvre un aménagement (lien décodé par `decodeShare`) : l'état change tout de suite, la promesse attend les meubles.
   * Lève `InvalidState` si ce n'en est pas un. Peut s'annuler. Remplace `init` si le lien est là avant les meubles.
   */
  async importState(state: LayoutStateV2, { persist }: { persist: boolean }): Promise<void> {
    this.endGesture();
    const dropped = this.session.open(state, persist);
    this.startOver();
    this.dropped = dropped;
    this.display.touch();
    await this.display.show();
  }

  /** Garde l'aménagement affiché : il est enregistré maintenant, puis à chaque changement. */
  persist(): void {
    this.endGesture();
    this.session.keep();
    this.display.touch();
    this.display.flush();
  }

  /** Quitte l'aménagement reçu : celui du visiteur revient d'un coup, retouches comprises. Faux s'il était déjà chez lui. */
  leave(): boolean {
    return this.travel(() => this.session.leave());
  }

  // ---------------------------------------------------------------- interne : état

  private bodyOf(uid: string): Body | undefined {
    return this.display.view.bodies.get(uid);
  }

  /** Un modèle, et là où l'on voudrait le poser. null : inconnu du catalogue, ou étage absent de la maison. */
  private asked(modelId: string, wish: Wish): { def: FurnitureDef; scene: Scene; wish: Wish } | null {
    const def = this.ctx.defs.get(modelId);
    if (!isUsable(def) || !this.host.levelGroup(wish.level)) return null;
    const level = this.display.spaces.levelFor(def, wish.level);
    return { def, scene: this.display.sceneAt(level), wish: { ...wish, level } };
  }

  private refuse(reason: string): null {
    this.lastRefusal = reason;
    return null;
  }

  /** Oublie ce qui dépendait de l'aménagement précédent, et redonne leur chance aux modèles introuvables. */
  private startOver(): void {
    this.requests.clear();
    this.dropped = 0;
    this.models.retry();
  }

  /** Enregistre un nouvel état et l'affiche. Ce qui est posé sur un meuble le suit, sauf `held`, l'objet qu'on tient. */
  private change(next: LayoutStateV2, { held, carry = true, tuning }: ChangeOptions = {}): Promise<void> {
    if (next === this.session.state) return Promise.resolve();
    const viewOf = (state: LayoutStateV2) => this.display.viewOf(resolveItems(this.ctx, state));
    let state = next, view = viewOf(state);
    const placed = (uid: string) => isPlaced(this.ctx, next, uid) || isPlaced(this.ctx, this.session.state, uid);
    const moves = carry ? follow(this.handling.start ?? this.display.view.bodies, view.bodies, held, placed) : {};
    if (Object.keys(moves).length) {
      state = moveItems(this.ctx, state, moves);
      view = viewOf(state);
    }
    if (!this.session.update(state, tuning || undefined)) return Promise.resolve();
    this.lastRefusal = null;
    this.display.touch();
    return this.display.show(view);
  }

  private insert({ state, uid }: { state: LayoutStateV2; uid: string }): string {
    void this.change(state);
    return uid;
  }

  private async bringBack(uid: string, next: LayoutStateV2): Promise<void> {
    this.requests.delete(uid);
    if (next !== this.session.state) await this.change(refit(this.ctx, next, [uid], this.display.spaces.of));
  }

  private travel(step: () => boolean): boolean {
    this.requests.clear();
    this.dropped = 0;
    const changed = step();
    if (changed) {
      this.lastRefusal = null;
      this.display.touch();
      void this.display.show();
    }
    this.handling.settle();
    return changed;
  }

  /** Charge un modèle du catalogue, puis attend qu'on puisse s'en servir. null (voir `refusal`) s'il est introuvable. */
  private async loaded(modelId: string): Promise<FurnitureDef | null> {
    const def = this.ctx.defs.get(modelId);
    if (!isUsable(def)) return this.refuse(UNKNOWN);
    const found = await this.models.prepare(def, true);
    await this.handling.idle();
    if (this.closed) return null;
    if (found) return def;
    this.display.touch();   // un avertissement de plus à montrer
    this.display.flush();
    return this.refuse(`« ${def.name} » n’a pas pu être chargé.`);
  }
}
