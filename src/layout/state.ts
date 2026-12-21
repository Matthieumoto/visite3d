/**
 * Aménagement de l'utilisateur : ce qui change par rapport au fichier d'origine du bien.
 * Rien n'est modifié sur place : chaque opération rend un nouvel état (ou le même objet si rien ne change).
 */
import type {
  AddedItem, FurnitureCatalog, FurnitureDef, FurnitureSlot, FurnitureStyle, FurnitureVariant, ItemOverride, Layout, LayoutItem,
  LayoutStateV2, Point2, RoomFinish,
} from '../types';
import { normalizeDeg } from './geometry';

/** Ce qu'il faut savoir du bien et du catalogue pour lire un état. À construire une fois. */
export interface LayoutContext {
  readonly layout: Layout;
  readonly origin: ReadonlyMap<string, LayoutItem>;
  readonly defs: ReadonlyMap<string, FurnitureDef>;
  readonly styles: ReadonlyMap<string, FurnitureStyle>;
  /** Meuble par défaut de chaque emplacement, quand le style n'en propose pas. */
  readonly fallback: ReadonlyMap<FurnitureSlot, FurnitureDef>;
}

/** Objet à afficher : l'emplacement d'origine et les choix de l'utilisateur, fusionnés. */
export interface ResolvedItem {
  readonly uid: string;
  readonly origin: 'layout' | 'added';
  /** Emplacement du fichier d'origine, ou son équivalent pour un ajout. */
  readonly item: LayoutItem;
  readonly def: FurnitureDef;
  readonly level: number;
  readonly at: Point2;
  readonly rot: number;
  /** Hauteur demandée ; absente = selon la pose du meuble. */
  readonly z?: number;
  readonly variant: FurnitureVariant | null;
  readonly hidden: boolean;
}

export interface NewItem {
  model: string;
  level: number;
  at: Point2;
  rot: number;
  z?: number;
  variant?: string;
}

export interface Move {
  at?: Point2;
  rot?: number;
  z?: number;
}

type Edit = { [K in keyof ItemOverride]?: ItemOverride[K] | undefined };

const millimetres = (v: number) => Math.round(v * 1000) / 1000 || 0;
const point = ([x, y]: Point2): Point2 => [millimetres(x), millimetres(y)];

/** Un meuble s'affiche s'il a un modèle : fichier ou construction dans le code. */
export const isUsable = (def: FurnitureDef | undefined): def is FurnitureDef => !!def && (!!def.file || !!def.procedural);

export function layoutContext(layout: Layout, catalog: FurnitureCatalog, styles: readonly FurnitureStyle[]): LayoutContext {
  const fallback = new Map<FurnitureSlot, FurnitureDef>();
  for (const def of catalog.items) if (def.slot && isUsable(def) && !def.hidden && !fallback.has(def.slot)) fallback.set(def.slot, def);
  return {
    layout, fallback,
    origin: new Map(layout.items.map((i) => [i.uid, i])),
    defs: new Map(catalog.items.map((d) => [d.id, d])),
    styles: new Map(styles.map((s) => [s.id, s])),
  };
}

export function initialState(ctx: LayoutContext): LayoutStateV2 {
  const style = ctx.styles.has(ctx.layout.defaultStyle) ? ctx.layout.defaultStyle : [...ctx.styles.keys()][0] ?? '';
  return { version: 2, style, emptied: false, overrides: {}, added: [], finishes: {} };
}

// ------------------------------------------------------------------ lecture

function usable(ctx: LayoutContext, id: string | undefined): FurnitureDef | null {
  const def = id ? ctx.defs.get(id) : undefined;
  return isUsable(def) ? def : null;
}

/** Modèle d'un emplacement d'origine. Un modèle imposé introuvable donne null : on ne le remplace pas au hasard. */
function originModel(ctx: LayoutContext, state: LayoutStateV2, item: LayoutItem): FurnitureDef | null {
  const chosen = usable(ctx, state.overrides[item.uid]?.model);
  if (chosen) return chosen;
  if (item.model) return usable(ctx, item.model);
  return usable(ctx, ctx.styles.get(state.style)?.slots[item.slot]) ?? ctx.fallback.get(item.slot) ?? null;
}

const variantOf = (def: FurnitureDef, ...ids: (string | undefined)[]): FurnitureVariant | null => {
  for (const id of [...ids, def.defaultVariant]) {
    const found = id && def.variants.find((v) => v.id === id);
    if (found) return found;
  }
  return def.variants[0] ?? null;
};

function resolveOrigin(ctx: LayoutContext, state: LayoutStateV2, item: LayoutItem): ResolvedItem | null {
  const def = originModel(ctx, state, item);
  if (!def) return null;
  const o = state.overrides[item.uid] ?? {};
  return {
    uid: item.uid, origin: 'layout', item, def, level: item.level,
    at: o.at ?? item.at, rot: o.rot ?? item.rot, z: o.z ?? item.z,
    variant: variantOf(def, o.variant, o.model ? undefined : item.variant),
    hidden: !!o.removed || (state.emptied && !item.fixed),
  };
}

function resolveAdded(ctx: LayoutContext, a: AddedItem): ResolvedItem | null {
  const def = usable(ctx, a.model);
  if (!def) return null;
  const { uid, level, at, rot, z } = a;
  const item: LayoutItem = { uid, slot: def.slot ?? 'decor', model: def.id, label: def.name, level, at, rot };
  return { uid, origin: 'added', item, def, level, at, rot, z, variant: variantOf(def, a.variant), hidden: false };
}

/** Tous les objets de l'aménagement, masqués compris : l'origine d'abord, puis les ajouts. */
export function resolveItems(ctx: LayoutContext, state: LayoutStateV2): ResolvedItem[] {
  return [...ctx.layout.items.map((i) => resolveOrigin(ctx, state, i)), ...state.added.map((a) => resolveAdded(ctx, a))]
    .filter((r): r is ResolvedItem => r !== null);
}

/** Emplacements d'origine et ajouts sans modèle utilisable. */
export function missingItems(ctx: LayoutContext, state: LayoutStateV2): { uid: string; label: string }[] {
  return [
    ...ctx.layout.items.filter((i) => !originModel(ctx, state, i)).map((i) => ({ uid: i.uid, label: i.label })),
    ...state.added.filter((a) => !usable(ctx, a.model)).map((a) => ({ uid: a.uid, label: 'Meuble ajouté' })),
  ];
}

/** Peinture et sol de chaque pièce : l'origine, complétée par les choix de l'utilisateur. */
export function finishesOf(ctx: LayoutContext, state: LayoutStateV2): Record<string, RoomFinish> {
  const merged: Record<string, RoomFinish> = { ...ctx.layout.finishes };
  for (const [room, finish] of Object.entries(state.finishes)) merged[room] = { ...merged[room], ...finish };
  return merged;
}

// ------------------------------------------------------------------ écriture

const without = <T extends object>(record: T, key: PropertyKey): T =>
  Object.fromEntries(Object.entries(record).filter(([k]) => k !== key)) as T;

const compact = <T extends object>(value: T): T => Object.fromEntries(Object.entries(value).filter(([, v]) => v !== undefined)) as T;

// Écriture unique (mêmes clés, même ordre, rien de vide) : deux états égaux donnent le même JSON.
export const tidyOverride = ({ removed, model, variant, at, rot, z }: Edit) => compact({ removed, model, variant, at, rot, z }) as ItemOverride;
export const tidyAdded = ({ uid, model, level, at, rot, z, variant }: AddedItem & { z?: number | undefined; variant?: string | undefined }) =>
  compact({ uid, model, level, at, rot, z, variant }) as AddedItem;
export const tidyFinish = ({ wall, floor }: RoomFinish) => compact({ wall, floor }) as RoomFinish;

function editOverride(state: LayoutStateV2, uid: string, edit: Edit): LayoutStateV2 {
  const next = tidyOverride({ ...state.overrides[uid], ...edit });
  return { ...state, overrides: Object.keys(next).length ? { ...state.overrides, [uid]: next } : without(state.overrides, uid) };
}

function editAdded(state: LayoutStateV2, uid: string, edit: { [K in keyof AddedItem]?: AddedItem[K] | undefined }): LayoutStateV2 {
  return { ...state, added: state.added.map((a) => (a.uid === uid ? tidyAdded({ ...a, ...edit } as AddedItem) : a)) };
}

const isAdded = (state: LayoutStateV2, uid: string) => state.added.some((a) => a.uid === uid);

function freeUid(ctx: LayoutContext, state: LayoutStateV2): string {
  const used = new Set(state.added.map((a) => a.uid));
  let n = state.added.length + 1;
  while (used.has(`a${n}`) || ctx.origin.has(`a${n}`)) n += 1;
  return `a${n}`;
}

export function addItem(ctx: LayoutContext, state: LayoutStateV2, spec: NewItem): { state: LayoutStateV2; uid: string } {
  const uid = freeUid(ctx, state);
  const { model, level, at, rot, z, variant } = spec;
  const item = tidyAdded({ uid, model, level, at: point(at), rot: normalizeDeg(rot), z: z === undefined ? undefined : millimetres(z), variant });
  return { state: { ...state, added: [...state.added, item] }, uid };
}

/** Ajoute une copie du meuble affiché (même modèle, même coloris). null si l'uid est inconnu. */
export function duplicateItem(ctx: LayoutContext, state: LayoutStateV2, uid: string, place: Move & { at: Point2 }): { state: LayoutStateV2; uid: string } | null {
  const source = resolveItems(ctx, state).find((r) => r.uid === uid);
  if (!source) return null;
  return addItem(ctx, state, {
    model: source.def.id, level: source.level, at: place.at, rot: place.rot ?? source.rot, z: place.z ?? source.z, variant: source.variant?.id,
  });
}

/** Retire des objets : un meuble d'origine est masqué (on peut le remettre), un ajout est supprimé. */
export function removeItems(ctx: LayoutContext, state: LayoutStateV2, uids: readonly string[]): LayoutStateV2 {
  const gone = new Set(uids);
  const added = state.added.filter((a) => !gone.has(a.uid));
  const base = added.length === state.added.length ? state : { ...state, added };
  return uids.filter((u) => ctx.origin.has(u) && !state.overrides[u]?.removed).reduce((s, u) => editOverride(s, u, { removed: true }), base);
}

export function restoreItem(ctx: LayoutContext, state: LayoutStateV2, uid: string): LayoutStateV2 {
  return ctx.origin.has(uid) && state.overrides[uid]?.removed ? editOverride(state, uid, { removed: undefined }) : state;
}

/** Donne un autre modèle à un meuble, dans son coloris par défaut, et le remet s'il était retiré. Sans effet s'il l'a déjà. */
export function replaceItem(ctx: LayoutContext, state: LayoutStateV2, uid: string, model: string): LayoutStateV2 {
  const shown = resolveItems(ctx, state).find((r) => r.uid === uid);
  if (!usable(ctx, model) || (shown?.def.id === model && !state.overrides[uid]?.removed)) return state;
  if (isAdded(state, uid)) return editAdded(state, uid, { model, variant: undefined });
  return ctx.origin.has(uid) ? editOverride(state, uid, { model, variant: undefined, removed: undefined }) : state;
}

/** Déplace ou tourne un ou plusieurs objets en une fois. */
export function moveItems(ctx: LayoutContext, state: LayoutStateV2, moves: Readonly<Record<string, Move>>): LayoutStateV2 {
  return Object.entries(moves).reduce((s, [uid, { at, rot, z }]) => {
    const edit = compact({ at: at && point(at), rot: rot === undefined ? undefined : normalizeDeg(rot), z: z === undefined ? undefined : millimetres(z) });
    if (isAdded(s, uid)) return editAdded(s, uid, edit);
    return ctx.origin.has(uid) ? editOverride(s, uid, edit) : s;
  }, state);
}

export function recolorItem(ctx: LayoutContext, state: LayoutStateV2, uid: string, variant: string): LayoutStateV2 {
  const target = resolveItems(ctx, state).find((r) => r.uid === uid);
  if (!target?.def.variants.some((v) => v.id === variant)) return state;
  return target.origin === 'added' ? editAdded(state, uid, { variant }) : editOverride(state, uid, { variant });
}

/** Remet un meuble comme dans l'aménagement d'origine. Sans effet sur un ajout. */
export function resetItem(ctx: LayoutContext, state: LayoutStateV2, uid: string): LayoutStateV2 {
  return ctx.origin.has(uid) && state.overrides[uid] ? { ...state, overrides: without(state.overrides, uid) } : state;
}

/** Peinture ou sol d'une pièce. Les deux se règlent séparément ; null rend la finition d'origine. */
export function setRoomFinish(state: LayoutStateV2, room: string, finish: RoomFinish | null): LayoutStateV2 {
  const next = finish ? tidyFinish({ ...state.finishes[room], ...finish }) : {};
  if (Object.keys(next).length) return { ...state, finishes: { ...state.finishes, [room]: next } };
  return state.finishes[room] ? { ...state, finishes: without(state.finishes, room) } : state;
}

/** Vide le logement (les équipements fixes et les ajouts restent), ou remontre ce qui était là. */
export function withEmptied(state: LayoutStateV2, emptied: boolean): LayoutStateV2 {
  return state.emptied === emptied ? state : { ...state, emptied };
}

/**
 * Change de style : seuls les emplacements sans modèle imposé, et dont le style propose un meuble, changent.
 * Les autres gardent ce qu'on voit ; places, retraits et ajouts sont conservés.
 */
export function withStyle(ctx: LayoutContext, state: LayoutStateV2, styleId: string): LayoutStateV2 {
  const style = ctx.styles.get(styleId);
  if (!style) return state;
  const next: LayoutStateV2 = { ...state, style: styleId };
  return ctx.layout.items.filter((i) => !i.model).reduce((s, item) => {
    if (usable(ctx, style.slots[item.slot])) return s.overrides[item.uid] ? editOverride(s, item.uid, { model: undefined, variant: undefined }) : s;
    const shown = originModel(ctx, state, item);
    return shown && shown !== originModel(ctx, s, item) ? editOverride(s, item.uid, { model: shown.id }) : s;
  }, next);
}

/** « Remeubler » : l'aménagement d'origine dans un style donné. Peinture et sols choisis sont gardés. */
export function refurnished(ctx: LayoutContext, state: LayoutStateV2, styleId: string): LayoutStateV2 {
  const start = initialState(ctx);
  return { ...start, style: ctx.styles.has(styleId) ? styleId : start.style, finishes: state.finishes };
}
