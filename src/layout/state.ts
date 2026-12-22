/**
 * Aménagement de l'utilisateur : ce qui change par rapport au fichier d'origine du bien.
 * Rien n'est modifié sur place : chaque opération rend un nouvel état (ou le même objet si rien ne change).
 */
import type {
  AddedItem, Ambiance, FurnitureCatalog, FurnitureDef, FurnitureSlot, FurnitureStyle, FurnitureVariant, HouseFinishes, HouseTarget,
  ItemOverride, Layout, LayoutItem, LayoutStateV2, PlanData, Point2, RoomDecor, RoomFinish, SurfaceFinish,
} from '../types';
import { ambianceColor, decorOf } from './ambiance';
import { bodyAt, ROOTED, shapeOf, swapPose } from './bodies';
import { normalizeDeg } from './geometry';
import { nearestRoom, roomKindOf } from './rooms';
import { firstVariant, variantFor } from './variants';

/** Ce qu'il faut savoir du bien et du catalogue pour lire un état. À construire une fois. */
export interface LayoutContext {
  readonly layout: Layout;
  readonly origin: ReadonlyMap<string, LayoutItem>;
  readonly defs: ReadonlyMap<string, FurnitureDef>;
  readonly styles: ReadonlyMap<string, FurnitureStyle>;
  /** Meuble par défaut de chaque emplacement, quand le style n'en propose pas. */
  readonly fallback: ReadonlyMap<FurnitureSlot, FurnitureDef>;
  readonly plan: PlanData | null;
  readonly ambiances: ReadonlyMap<string, AmbianceDecor>;
  /** Pièce de chaque meuble d'origine, là où le fichier le place : le déplacer ne le repeint pas. */
  readonly homes: ReadonlyMap<string, Home>;
}

/** Une ambiance, et ce qu'elle donne à chaque pièce du bien. */
export interface AmbianceDecor {
  readonly ambiance: Ambiance;
  readonly rooms: Readonly<Record<string, RoomDecor>>;
}

/** Pièce d'un meuble, et son rang parmi ceux de sa sorte dans cette pièce. */
interface Home {
  readonly room: string | undefined;
  readonly rank: number;
}

/** De quoi colorer les pièces ; sans plan, une ambiance ne donne que ses couleurs générales. */
export interface Decoration {
  ambiances?: readonly Ambiance[];
  plan?: PlanData | null;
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

/** Un meuble s'affiche s'il a un modèle. */
export const isUsable = (def: FurnitureDef | undefined): def is FurnitureDef => !!def?.file;

/** Un meuble accroché ou poussé contre un mur tombe parfois juste hors de sa pièce (m). */
const WALL_REACH = 0.6;
const roomNear = (plan: PlanData | null, level: number, at: Point2) => nearestRoom(plan, level, at, WALL_REACH)?.id;

function homesOf(items: readonly LayoutItem[], plan: PlanData | null): Map<string, Home> {
  const seen = new Map<string, number>();
  return new Map(items.map(({ uid, slot, level, at }) => {
    const room = roomNear(plan, level, at), key = `${room}/${slot}`;
    const rank = seen.get(key) ?? 0;
    seen.set(key, rank + 1);
    return [uid, { room, rank }];
  }));
}

export function layoutContext(
  layout: Layout, catalog: FurnitureCatalog, styles: readonly FurnitureStyle[], { ambiances = [], plan = null }: Decoration = {},
): LayoutContext {
  const fallback = new Map<FurnitureSlot, FurnitureDef>();
  for (const def of catalog.items) if (def.slot && isUsable(def) && !def.hidden && !fallback.has(def.slot)) fallback.set(def.slot, def);
  const rooms = (plan?.levels ?? []).flatMap((l) => l.rooms.map((r) => ({ id: r.id, kind: roomKindOf(r) })));
  return {
    layout, fallback, plan,
    ambiances: new Map(ambiances.map((a) => [a.id, { ambiance: a, rooms: decorOf(a, rooms) }])),
    homes: homesOf(layout.items, plan),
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
  return fileModel(ctx, state.style, item);
}

/** Modèle que le fichier donne à un emplacement dans ce style, avant tout choix de l'utilisateur. */
function fileModel(ctx: LayoutContext, style: string, item: LayoutItem): FurnitureDef | null {
  if (item.model) return usable(ctx, item.model);
  return usable(ctx, ctx.styles.get(style)?.slots[item.slot]) ?? ctx.fallback.get(item.slot) ?? null;
}

/** Le fichier place le meuble du style de départ : un modèle plus profond ou plus mince garde son dos contre le même mur. */
function filePlace(ctx: LayoutContext, item: LayoutItem, def: FurnitureDef): Point2 {
  const first = fileModel(ctx, ctx.layout.defaultStyle, item);
  if (!first || first === def) return item.at;
  const [x, y] = item.at;
  const pose = swapPose(bodyAt(shapeOf(item.uid, item.level, first), { x, y, rot: item.rot, z: 0 }), def.dimensions);
  return point([pose.x, pose.y]);
}

const decorIn = (ctx: LayoutContext, state: LayoutStateV2): AmbianceDecor | undefined =>
  state.ambiance === undefined ? undefined : ctx.ambiances.get(state.ambiance);

/** Couleur que l'ambiance en cours donne à un meuble. */
function shadeOf(ctx: LayoutContext, state: LayoutStateV2, def: FurnitureDef, home: Home | undefined): string | undefined {
  const decor = decorIn(ctx, state);
  if (!decor) return undefined;
  return ambianceColor(decor.ambiance, home?.room === undefined ? undefined : decor.rooms[home.room], def, home?.rank ?? 0) ?? undefined;
}

function resolveOrigin(ctx: LayoutContext, state: LayoutStateV2, item: LayoutItem): ResolvedItem | null {
  const def = originModel(ctx, state, item);
  if (!def) return null;
  const o = state.overrides[item.uid] ?? {};
  return {
    uid: item.uid, origin: 'layout', item, def, level: item.level,
    at: o.at ?? filePlace(ctx, item, def), rot: o.rot ?? item.rot, z: o.z ?? item.z,
    variant: firstVariant(def, o.variant, shadeOf(ctx, state, def, ctx.homes.get(item.uid)), o.model ? undefined : item.variant),
    hidden: !!o.removed || (state.emptied && !staysPut(item)),
  };
}

/** Reste en place quand on vide la maison : l'équipement fixé, et ce qui est planté en pleine terre. */
export const staysPut = ({ fixed, slot }: LayoutItem): boolean => !!fixed || ROOTED.has(slot);

function resolveAdded(ctx: LayoutContext, state: LayoutStateV2, a: AddedItem): ResolvedItem | null {
  const def = usable(ctx, a.model);
  if (!def) return null;
  const { uid, level, at, rot, z } = a;
  const item: LayoutItem = { uid, slot: def.slot ?? 'decor', model: def.id, label: def.name, level, at, rot };
  return { uid, origin: 'added', item, def, level, at, rot, z, variant: firstVariant(def, a.variant), hidden: state.emptied && !!a.away && !staysPut(item) };
}

/** Tous les objets de l'aménagement, masqués compris : l'origine d'abord, puis les ajouts. */
export function resolveItems(ctx: LayoutContext, state: LayoutStateV2): ResolvedItem[] {
  return [...ctx.layout.items.map((i) => resolveOrigin(ctx, state, i)), ...state.added.map((a) => resolveAdded(ctx, state, a))]
    .filter((r): r is ResolvedItem => r !== null);
}

/** Emplacements d'origine et ajouts sans modèle utilisable. */
export function missingItems(ctx: LayoutContext, state: LayoutStateV2): { uid: string; label: string }[] {
  return [
    ...ctx.layout.items.filter((i) => !originModel(ctx, state, i)).map((i) => ({ uid: i.uid, label: i.label })),
    ...state.added.filter((a) => !usable(ctx, a.model)).map((a) => ({ uid: a.uid, label: 'Meuble ajouté' })),
  ];
}

/** Peinture et sol de chaque pièce : l'origine, puis l'ambiance, puis les choix de l'utilisateur. */
export function finishesOf(ctx: LayoutContext, state: LayoutStateV2): Record<string, RoomFinish> {
  const merged: Record<string, RoomFinish> = { ...ctx.layout.finishes };
  for (const layer of [decorIn(ctx, state)?.rooms ?? {}, state.finishes])
    for (const [room, finish] of Object.entries(layer)) merged[room] = { ...merged[room], ...tidyFinish(finish) };
  return merged;
}

/** Portes, escalier, façade… : l'ambiance, puis les choix de l'utilisateur. Le reste garde l'aspect du bien. */
export function houseFinishesOf(ctx: LayoutContext, state: LayoutStateV2): HouseFinishes {
  return { ...decorIn(ctx, state)?.ambiance.woodwork, ...state.house };
}

/** L'utilisateur a choisi le modèle ou la place de cet objet. Une couleur ne compte pas : elle ne gêne personne. */
export function isPlaced(ctx: LayoutContext, state: LayoutStateV2, uid: string): boolean {
  const { at, rot, z, model } = state.overrides[uid] ?? {};
  return !ctx.origin.has(uid) || [at, rot, z, model].some((v) => v !== undefined);
}

// ------------------------------------------------------------------ écriture

const without = <T extends object>(record: T, key: PropertyKey): T =>
  Object.fromEntries(Object.entries(record).filter(([k]) => k !== key)) as T;

const compact = <T extends object>(value: T): T => Object.fromEntries(Object.entries(value).filter(([, v]) => v !== undefined)) as T;

// Écriture unique (mêmes clés, même ordre, rien de vide) : deux états égaux donnent le même JSON.
export const tidyOverride = ({ removed, model, variant, at, rot, z, recent }: Edit) => {
  const edit = compact({ removed, model, variant, at, rot, z });
  return (recent && Object.keys(edit).length ? { ...edit, recent } : edit) as ItemOverride;   // la marque seule ne dit rien
};
export const tidyAdded = ({ uid, model, level, at, rot, z, variant, away }: AddedItem & { z?: number | undefined; variant?: string | undefined }) =>
  compact({ uid, model, level, at, rot, z, variant, away }) as AddedItem;
export const tidyFinish = ({ wall, floor }: RoomFinish) => compact({ wall, floor }) as RoomFinish;
export const tidyState = ({ style, ambiance, emptied, overrides, added, finishes, house }: { [K in keyof LayoutStateV2]: LayoutStateV2[K] | undefined }) =>
  compact({ version: 2, style, ambiance, emptied, overrides, added, finishes, house: house && Object.keys(house).length ? house : undefined }) as LayoutStateV2;

function editOverride(state: LayoutStateV2, uid: string, edit: Edit): LayoutStateV2 {
  const next = tidyOverride({ ...state.overrides[uid], ...edit });
  return { ...state, overrides: Object.keys(next).length ? { ...state.overrides, [uid]: next } : without(state.overrides, uid) };
}

function editAdded(state: LayoutStateV2, uid: string, edit: { [K in keyof AddedItem]?: AddedItem[K] | undefined }): LayoutStateV2 {
  return { ...state, added: state.added.map((a) => (a.uid === uid ? tidyAdded({ ...a, ...edit } as AddedItem) : a)) };
}

/** Ce qu'on touche dans une maison vide compte comme posé depuis : au retour des meubles, ce sont eux qui s'écartent. */
const since = ({ emptied }: LayoutStateV2) => (emptied ? { recent: true, away: undefined } as const : {});

const isAdded = (state: LayoutStateV2, uid: string) => state.added.some((a) => a.uid === uid);

function freeUid(ctx: LayoutContext, state: LayoutStateV2): string {
  const used = new Set(state.added.map((a) => a.uid));
  let n = state.added.length + 1;
  while (used.has(`a${n}`) || ctx.origin.has(`a${n}`)) n += 1;
  return `a${n}`;
}

/** Couleur que prend un meuble posé à cet endroit : celle de l'ambiance dans cette pièce. Elle est gardée avec lui. */
function shadeAt(ctx: LayoutContext, state: LayoutStateV2, model: string, level: number, at: Point2): string | undefined {
  const def = ctx.defs.get(model);
  if (!def || !decorIn(ctx, state)) return undefined;
  const room = roomNear(ctx.plan, level, at);
  const alike = resolveItems(ctx, state).filter((r) => !r.hidden && r.def.slot === def.slot && r.level === level && roomNear(ctx.plan, level, r.at) === room);
  return shadeOf(ctx, state, def, { room, rank: alike.length });
}

/** Ajoute un meuble. Sans coloris demandé, il prend la couleur de l'ambiance. */
export function addItem(ctx: LayoutContext, state: LayoutStateV2, spec: NewItem): { state: LayoutStateV2; uid: string } {
  const uid = freeUid(ctx, state);
  const { model, level, at, rot, z, variant = shadeAt(ctx, state, model, level, at) } = spec;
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

/** Donne un autre modèle à un meuble, dans la couleur de l'ambiance ou son coloris par défaut, et le remet s'il était retiré. */
export function replaceItem(ctx: LayoutContext, state: LayoutStateV2, uid: string, model: string): LayoutStateV2 {
  const shown = resolveItems(ctx, state).find((r) => r.uid === uid);
  if (!usable(ctx, model) || (shown?.def.id === model && !state.overrides[uid]?.removed)) return state;
  if (shown?.origin === 'added') {
    const others = { ...state, added: state.added.filter((a) => a.uid !== uid) };
    return editAdded(state, uid, { model, variant: shadeAt(ctx, others, model, shown.level, shown.at), ...since(state) });
  }
  return ctx.origin.has(uid) ? editOverride(state, uid, { model, variant: undefined, removed: undefined, ...since(state) }) : state;
}

/** Déplace ou tourne un ou plusieurs objets en une fois. */
export function moveItems(ctx: LayoutContext, state: LayoutStateV2, moves: Readonly<Record<string, Move>>): LayoutStateV2 {
  return Object.entries(moves).reduce((s, [uid, { at, rot, z }]) => {
    const place = compact({ at: at && point(at), rot: rot === undefined ? undefined : normalizeDeg(rot), z: z === undefined ? undefined : millimetres(z) });
    const edit = { ...place, ...since(s) };
    if (isAdded(s, uid)) return editAdded(s, uid, edit);
    return ctx.origin.has(uid) ? editOverride(s, uid, edit) : s;
  }, state);
}

/** Coloris du catalogue, ou couleur libre (#rrggbb) si le meuble a une partie recolorable. Sans effet sinon. */
export function recolorItem(ctx: LayoutContext, state: LayoutStateV2, uid: string, color: string): LayoutStateV2 {
  const target = resolveItems(ctx, state).find((r) => r.uid === uid);
  const variant = target && variantFor(target.def, color)?.id;
  if (!variant) return state;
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

/** La même peinture ou le même sol dans plusieurs pièces. */
export function setRoomFinishes(state: LayoutStateV2, rooms: readonly string[], finish: RoomFinish | null): LayoutStateV2 {
  return rooms.reduce((s, room) => setRoomFinish(s, room, finish), state);
}

/** Façade, toit, portes, volets… null rend l'aspect d'origine. */
export function setHouseFinish(state: LayoutStateV2, target: HouseTarget, finish: SurfaceFinish | null): LayoutStateV2 {
  if (finish) return tidyState({ ...state, ambiance: state.ambiance, house: { ...state.house, [target]: finish } });
  return state.house?.[target] ? tidyState({ ...state, ambiance: state.ambiance, house: without(state.house, target) }) : state;
}

/**
 * Vide le logement (les équipements fixes et les arbres restent), ou remontre ce qui était là. Ce que le visiteur avait ajouté
 * est mis de côté avec le reste ; ce qu'il ajoute ensuite, dans la maison vide, ne porte pas la marque et reste visible.
 * Les marques ne servent que tant qu'elle est vide.
 */
export function withEmptied(state: LayoutStateV2, emptied: boolean): LayoutStateV2 {
  if (state.emptied === emptied) return state;
  const overrides = Object.entries(state.overrides).map(([uid, o]) => [uid, tidyOverride({ ...o, recent: undefined })] as const);
  return { ...state, emptied, overrides: Object.fromEntries(overrides), added: state.added.map((a) => tidyAdded({ ...a, away: emptied || undefined })) };
}

/**
 * Change de style : seuls les emplacements sans modèle imposé, et dont le style propose un meuble, changent.
 * Les autres gardent ce qu'on voit ; places, retraits et ajouts sont conservés, et la couleur d'un modèle qui reste le même.
 */
export function withStyle(ctx: LayoutContext, state: LayoutStateV2, styleId: string): LayoutStateV2 {
  const style = ctx.styles.get(styleId);
  if (!style) return state;
  const next: LayoutStateV2 = { ...state, style: styleId };
  return ctx.layout.items.filter((i) => !i.model).reduce((s, item) => {
    const shown = originModel(ctx, state, item), offered = usable(ctx, style.slots[item.slot]);
    if (offered && !s.overrides[item.uid]) return s;
    if (offered) return editOverride(s, item.uid, { model: undefined, ...(offered === shown ? {} : { variant: undefined }) });
    return shown && shown !== originModel(ctx, s, item) ? editOverride(s, item.uid, { model: shown.id }) : s;
  }, next);
}

/** « Remeubler » : l'aménagement d'origine dans un style donné. Ambiance, peintures, sols et façade choisis sont gardés. */
export function refurnished(ctx: LayoutContext, state: LayoutStateV2, styleId: string): LayoutStateV2 {
  const start = initialState(ctx);
  return tidyState({ ...start, style: ctx.styles.has(styleId) ? styleId : start.style, ambiance: state.ambiance, finishes: state.finishes, house: state.house });
}

/** Ce qu'une ambiance décore dans la maison. La façade, le toit et les volets restent au choix du visiteur. */
const INDOOR: readonly HouseTarget[] = ['door', 'stairs'];

/**
 * Applique une ambiance d'un coup : style de mobilier, peintures, sols, portes et couleurs. Les couleurs choisies avant
 * s'effacent ; places, retraits, ajouts et façade restent. null : la maison telle qu'elle est.
 */
export function withAmbiance(ctx: LayoutContext, state: LayoutStateV2, id: string | null): LayoutStateV2 {
  const decor = id === null ? null : ctx.ambiances.get(id);
  if (decor === undefined) return state;
  const styled = withStyle(ctx, state, decor?.ambiance.style ?? initialState(ctx).style);
  const overrides = Object.entries(styled.overrides).map(([uid, o]) => [uid, tidyOverride({ ...o, variant: undefined })] as const);
  const bare = tidyState({
    ...styled, ambiance: id ?? undefined, finishes: {}, added: [],
    overrides: Object.fromEntries(overrides.filter(([, o]) => Object.keys(o).length)),
    house: INDOOR.reduce<HouseFinishes>((house, target) => without(house, target), state.house ?? {}),
  });
  // Mis de côté, un ajout prend la couleur qu'il aurait parmi les meubles : c'est avec eux qu'il reviendra.
  const around = (s: LayoutStateV2, { away }: AddedItem) => (away ? { ...s, emptied: false } : s);
  return state.added.reduce((s, a) => ({ ...s, added: [...s.added, tidyAdded({ ...a, variant: shadeAt(ctx, around(s, a), a.model, a.level, a.at) })] }), bare);
}
