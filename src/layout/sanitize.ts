/**
 * Contrôle d'un aménagement venu d'ailleurs : navigateur (`lenient` : on écarte ce qui est faux, on garde le reste)
 * ou lien partagé (`strict` : la moindre erreur fait tout refuser). Rien n'est repris sans avoir été vérifié.
 *
 * L'aménagement d'origine de la maison peut avoir été republié depuis (`npm run layout`) : ce qui visait un meuble disparu
 * est ignoré, et un ajout devenu meuble d'origine n'est pas posé deux fois.
 */
import type {
  AddedItem, FurnitureDef, HouseFinishes, HouseTarget, ItemOverride, LayoutItem, LayoutStateV2, MaterialDef, PlanData, Point2, RoomFinish,
  SurfaceFinish,
} from '../types';
import { angleBetween, normalizeDeg, type Bounds } from './geometry';
import { initialState, isUsable, staysPut, tidyAdded, tidyFinish, tidyOverride, tidyState, type LayoutContext } from './state';
import { variantFor } from './variants';
import { gardenOf } from './yard';

/** Objets ajoutés acceptés dans un lien partagé. */
export const MAX_ITEMS = 150;
/** Objets ajoutés relus dans le navigateur. */
const MAX_STORED = 500;
/** Deux places aussi proches (m, degrés) sont la même : un lien arrondit au millimètre et au dixième de degré. */
const SAME_PLACE = 0.0015;
const SAME_ANGLE = 0.06;
/** Bornes quand le bien n'a pas de plan (m). */
const FAR = 1000;
const TALL_ROOM = 10;

export type Reason = 'format' | 'style' | 'ambiance' | 'emplacement' | 'meuble' | 'coloris' | 'position' | 'finition' | 'nombre';

/** Donnée refusée. Le message ne contient jamais ce qui a été lu. */
export class InvalidState extends Error {
  constructor(readonly reason: Reason) {
    super(`Aménagement non valide (${reason})`);
    this.name = 'InvalidState';
  }
}

export interface StateRules {
  readonly ctx: LayoutContext;
  readonly plan: PlanData | null;
  /** Banque de matériaux : si elle est donnée, les finitions doivent en venir. */
  readonly materials?: readonly MaterialDef[];
}

const fail = (reason: Reason): never => { throw new InvalidState(reason); };

/** Clés qui touchent au fonctionnement des objets JavaScript : jamais acceptées. */
export const FORBIDDEN_KEYS: ReadonlySet<string> = new Set(['__proto__', 'constructor', 'prototype']);
const ADDED_UID = /^a[1-9]\d{0,5}$/;
const SAFE_ID = /^[a-z0-9][a-z0-9_-]{0,63}$/i;
const COLOR = /^#[0-9a-f]{6}$/i;
/** Parties de la maison qui se peignent, et la famille de matières où elles se servent. */
const HOUSE: Readonly<Record<HouseTarget, MaterialDef['target']>> = {
  facade: 'facade', roof: 'roof', door: 'woodwork', front_door: 'woodwork', garage_door: 'woodwork', shutter: 'woodwork', frame: 'woodwork', stairs: 'woodwork',
};

// ------------------------------------------------------------------ contrôles élémentaires

function record(value: unknown, reason: Reason = 'format'): Record<string, unknown> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return fail(reason);
  return value as Record<string, unknown>;
}

const list = (value: unknown): unknown[] => (Array.isArray(value) ? value : fail('format'));

function number(value: unknown, min: number, max: number): number {
  if (typeof value !== 'number' || !Number.isFinite(value) || value < min || value > max) return fail('position');
  return Math.round(value * 1000) / 1000 || 0;
}

const matching = (value: unknown, pattern: RegExp, reason: Reason): string =>
  typeof value === 'string' && pattern.test(value) ? value : fail(reason);

const angle = (value: unknown): number => normalizeDeg(number(value, -360, 360));
/** Marque d'une maison vide (`away`, `recent`) : écrite seulement si elle est vraie. */
const yes = (value: unknown): true => (value === true ? true : fail('format'));

function position(value: unknown, box: Bounds): Point2 {
  const [x, y, ...rest] = Array.isArray(value) ? (value as unknown[]) : [];
  if (rest.length) return fail('position');
  return [number(x, box.minX, box.maxX), number(y, box.minY, box.maxY)];
}

/** Emprise du bien, jardin compris. */
const reachOf = (plan: PlanData | null): Bounds => (plan?.levels.length ? gardenOf(plan) : { minX: -FAR, minY: -FAR, maxX: FAR, maxY: FAR });

// ------------------------------------------------------------------ contrôles liés au bien

function model(value: unknown, ctx: LayoutContext): FurnitureDef {
  const def = typeof value === 'string' ? ctx.defs.get(value) : undefined;
  return isUsable(def) ? def : fail('meuble');
}

/** Coloris du catalogue, ou couleur libre pour un meuble qui se teinte. */
function variant(value: unknown, defs: Iterable<FurnitureDef>): string {
  if (typeof value !== 'string') return fail('coloris');
  for (const def of defs) {
    const found = variantFor(def, value);
    if (found) return found.id;
  }
  return fail('coloris');
}

/** Modèles possibles d'un emplacement : celui qui est imposé, sinon tous ceux du même genre. */
const possibleDefs = (ctx: LayoutContext, item: LayoutItem) =>
  [...ctx.defs.values()].filter((d) => (item.model ? d.id === item.model : d.slot === item.slot));

function level(value: unknown, { plan, ctx }: StateRules): number {
  const known = plan ? plan.levels.some((l) => l.index === value) : ctx.layout.items.some((i) => i.level === value);
  return known ? (value as number) : fail('position');
}

const roomHeight = (plan: PlanData | null, index: number) => plan?.levels.find((l) => l.index === index)?.height ?? TALL_ROOM;

function material(value: unknown, target: MaterialDef['target'], { materials }: StateRules): string {
  const id = matching(value, SAFE_ID, 'finition');
  return !materials || materials.some((m) => m.id === id && m.target === target) ? id : fail('finition');
}

function surface(value: unknown, target: MaterialDef['target'], rules: StateRules): SurfaceFinish {
  const { materialId, color } = record(value, 'finition');
  return { materialId: material(materialId, target, rules), ...(color === undefined ? {} : { color: matching(color, COLOR, 'finition') }) };
}

/** `attempt` applique le mode : en strict l'erreur remonte, en souple la valeur est écartée et comptée. */
type Attempt = <T>(check: () => T) => T | undefined;

/** `emptied` : la maison est vide. Meublée, les marques n'y veulent rien dire. */
function readOverride(value: unknown, item: LayoutItem, rules: StateRules, box: Bounds, attempt: Attempt, emptied: boolean): ItemOverride {
  const o = record(value);
  const read = <T>(key: string, check: (v: unknown) => T) => (o[key] === undefined ? undefined : attempt(() => check(o[key])));
  const def = read('model', (v) => model(v, rules.ctx)), recent = read('recent', yes);
  return tidyOverride({
    removed: read('removed', (v) => (v === true || v === false ? v : fail('format'))) || undefined,
    model: def?.id,
    variant: read('variant', (v) => variant(v, def ? [def] : possibleDefs(rules.ctx, item))),
    at: read('at', (v) => position(v, box)),
    rot: read('rot', angle),
    z: read('z', (v) => number(v, 0, roomHeight(rules.plan, item.level))),
    recent: emptied ? recent : undefined,
  });
}

function readAdded(value: unknown, taken: ReadonlySet<string>, rules: StateRules, box: Bounds, attempt: Attempt, emptied: boolean): AddedItem {
  const a = record(value);
  const uid = matching(a.uid, ADDED_UID, 'emplacement');
  if (taken.has(uid) || rules.ctx.origin.has(uid)) return fail('emplacement');
  const def = model(a.model, rules.ctx);
  const index = level(a.level, rules);
  const away = a.away === undefined ? undefined : attempt(() => yes(a.away));
  return tidyAdded({
    uid, model: def.id, level: index, at: position(a.at, box), rot: angle(a.rot), away: emptied ? away : undefined,
    z: a.z === undefined ? undefined : attempt(() => number(a.z, 0, roomHeight(rules.plan, index))),
    variant: a.variant === undefined ? undefined : attempt(() => variant(a.variant, [def])),
  });
}

/** Cet ajout est-il déjà dans l'aménagement d'origine, affiché au même endroit ? `emptied` : seul compte ce qui reste dans une maison vide. */
function isPublished({ layout }: LayoutContext, { model: id, level: floor, at: [x, y], rot, z }: AddedItem, overrides: LayoutStateV2['overrides'], emptied: boolean): boolean {
  return layout.items.some((i) => {
    const { removed, model: other, at, rot: turn, z: height } = overrides[i.uid] ?? {};
    const moved = [removed, other, at, turn, height].some((v) => v !== undefined);
    return i.model === id && i.level === floor && !moved && (!emptied || staysPut(i))
      && Math.hypot(i.at[0] - x, i.at[1] - y) < SAME_PLACE && angleBetween(i.rot, rot) < SAME_ANGLE
      && (i.z === undefined ? z === undefined : z !== undefined && Math.abs(i.z - z) < SAME_PLACE);
  });
}

const wasRemoved = (value: unknown): boolean => typeof value === 'object' && value !== null && (value as { removed?: unknown }).removed === true;

function readFinish(value: unknown, rules: StateRules, attempt: Attempt): RoomFinish {
  const f = record(value);
  const wall = f.wall === undefined ? undefined : attempt(() => {
    const w = record(f.wall);
    const read = {
      ...(w.materialId === undefined ? {} : { materialId: material(w.materialId, 'wall', rules) }),
      ...(w.color === undefined ? {} : { color: matching(w.color, COLOR, 'finition') }),
    };
    return Object.keys(read).length ? read : fail('finition');
  });
  const floor = f.floor === undefined ? undefined : attempt(() => surface(f.floor, 'floor', rules));
  return tidyFinish({ wall, floor });
}

function readHouse(value: unknown, rules: StateRules, attempt: Attempt): HouseFinishes {
  const read: HouseFinishes = {};
  for (const [target, finish] of Object.entries(record(value, 'finition'))) {
    const found = attempt(() => (Object.hasOwn(HOUSE, target) ? surface(finish, HOUSE[target as HouseTarget], rules) : fail('finition')));
    if (found) read[target as HouseTarget] = found;
  }
  return read;
}

/**
 * Relit un aménagement. Lève `InvalidState` si la structure est fausse, ou à la première erreur en mode strict.
 * `dropped` = nombre de valeurs écartées : en mode strict, seulement ce qui visait un meuble que la maison n'a plus.
 */
export function readState(raw: unknown, rules: StateRules, mode: 'strict' | 'lenient'): { state: LayoutStateV2; dropped: number } {
  const { ctx, plan } = rules;
  const source = record(raw), { emptied } = source;
  if (source.version !== 2 || typeof emptied !== 'boolean') return fail('format');
  let dropped = 0;
  const attempt: Attempt = (check) => {
    try {
      return check();
    } catch (error) {
      if (mode === 'strict' || !(error instanceof InvalidState)) throw error;
      dropped += 1;
      return undefined;
    }
  };
  const box = reachOf(plan);
  const known = (id: unknown) => (ctx.styles.size ? ctx.styles.has(id as string) : id === '' || (typeof id === 'string' && SAFE_ID.test(id)));
  const style = attempt(() => (known(source.style) ? (source.style as string) : fail('style'))) ?? initialState(ctx).style;

  const ambiance = source.ambiance === undefined ? undefined
    : attempt(() => (typeof source.ambiance === 'string' && ctx.ambiances.has(source.ambiance) ? source.ambiance : fail('ambiance')));

  const overrides: Record<string, ItemOverride> = {};
  for (const [uid, value] of Object.entries(record(source.overrides))) {
    const item = ctx.origin.get(uid);
    if (!item) {
      if (!wasRemoved(value)) dropped += 1;   // un meuble qu'on avait retiré n'est plus là : c'est ce qu'on voulait
      continue;
    }
    const read = attempt(() => readOverride(value, item, rules, box, attempt, emptied));
    if (read && Object.keys(read).length) overrides[uid] = read;
  }

  const listed = list(source.added);
  if (listed.length > (mode === 'strict' ? MAX_ITEMS : MAX_STORED)) return fail('nombre');
  const added: AddedItem[] = [], taken = new Set<string>();
  for (const value of listed) {
    const read = attempt(() => readAdded(value, taken, rules, box, attempt, emptied));
    if (!read) continue;
    taken.add(read.uid);
    // Mis de côté, il l'est avec son double d'origine : l'un des deux suffit, au retour aussi.
    if (!isPublished(ctx, read, overrides, emptied && !read.away)) added.push(read);
  }

  const finishes: Record<string, RoomFinish> = {};
  const rooms = plan && new Set(plan.levels.flatMap((l) => l.rooms.map((r) => r.id)));
  const isRoom = (id: string) => (rooms ? rooms.has(id) : SAFE_ID.test(id) && !FORBIDDEN_KEYS.has(id));
  for (const [room, value] of Object.entries(record(source.finishes))) {
    const read = attempt(() => (isRoom(room) ? readFinish(value, rules, attempt) : fail('finition')));
    if (read && Object.keys(read).length) finishes[room] = read;
  }
  const house = source.house === undefined ? undefined : attempt(() => readHouse(source.house, rules, attempt));
  return { state: tidyState({ version: 2, style, ambiance, emptied, overrides, added, finishes, house }), dropped };
}
