/**
 * Lien partageable : « 1.<base64url(deflate-raw(JSON compact))> ».
 *
 * JSON compact = [style, vidé 0|1, modifications, ajouts, finitions, ambiance, maison], sans aucun objet (donc aucune clé à piéger) :
 *   modification [uid, retiré 0|1, modèle, coloris, x, y, rotation, z, touché maison vide 1]
 *   ajout [n°, modèle, niveau, x, y, rotation, z, coloris, mis de côté 1]
 *   finition [pièce, matériau du mur, couleur du mur, matériau du sol, couleur du sol]    maison [partie, matériau, couleur]
 * Longueurs en millimètres, angles en dixièmes de degré, null = absent, nulls de fin supprimés.
 *
 * Un lien vient de n'importe qui : taille bornée avant ET pendant la décompression, puis contrôle strict (sanitize.ts).
 * `decodeShare` ne lève jamais d'exception et ses messages ne reprennent jamais le contenu du lien.
 */
import type { Ambiance, FurnitureCatalog, FurnitureStyle, Layout, LayoutStateV2, MaterialDef, PlanData } from '../types';
import { FORBIDDEN_KEYS, InvalidState, MAX_ITEMS, readState, type Reason } from './sanitize';
import { layoutContext } from './state';

const PREFIX = '1.';
/** Longueur maximale du lien (caractères) et du JSON décompressé (octets). */
export const MAX_ENCODED = 8 * 1024;
export const MAX_DECODED = 64 * 1024;

export interface ShareContext {
  catalog: FurnitureCatalog;
  plan: PlanData | null;
  layout: Layout;
  /** Styles et matériaux du site : donnés, leurs ids sont vérifiés aussi. Une ambiance n'est lue que si elle est donnée ici. */
  styles?: readonly FurnitureStyle[];
  ambiances?: readonly Ambiance[];
  materials?: readonly MaterialDef[];
}

/** `dropped` : retouches ignorées, parce qu'elles visaient des meubles que la maison n'a plus. Absent s'il n'y en a pas. */
export type ShareResult = { ok: true; state: LayoutStateV2; dropped?: number } | { ok: false; error: string };

const UNREADABLE = 'Ce lien de partage n’est pas lisible. Il est peut-être coupé.';
const TOO_BIG = 'Ce lien de partage est trop gros.';
const OLD_BROWSER = 'Ce navigateur est trop ancien pour les liens de partage.';
const MESSAGES: Record<Reason, string> = {
  format: UNREADABLE,
  style: 'Ce lien demande un style de mobilier inconnu.',
  ambiance: 'Ce lien demande une ambiance qui n’existe pas.',
  emplacement: 'Ce lien ne correspond pas à l’aménagement de cette maison.',
  meuble: 'Ce lien contient un meuble qui n’existe pas dans le catalogue.',
  coloris: 'Ce lien contient un coloris inconnu.',
  position: 'Ce lien place un meuble hors de la maison.',
  finition: 'Ce lien contient une peinture ou un sol inconnu.',
  nombre: `Ce lien contient trop de meubles (${MAX_ITEMS} au plus).`,
};

/** Refus dont le message peut être affiché tel quel. */
class ShareError extends Error {}

// ------------------------------------------------------------------ octets

function toBase64Url(bytes: Uint8Array): string {
  let binary = '';
  for (const b of bytes) binary += String.fromCharCode(b);
  return btoa(binary).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '');
}

function fromBase64Url(text: string): Uint8Array<ArrayBuffer> {
  if (!/^[A-Za-z0-9_-]+$/.test(text)) throw new ShareError(UNREADABLE);
  return Uint8Array.from(atob(text.replaceAll('-', '+').replaceAll('_', '/')), (c) => c.charCodeAt(0));
}

/** Lit un flux jusqu'au bout, ou l'abandonne dès que `limit` octets sont dépassés. */
async function readAll(stream: ReadableStream<Uint8Array>, limit: number): Promise<Uint8Array<ArrayBuffer>> {
  const reader = stream.getReader();
  const chunks: Uint8Array[] = [];
  let size = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > limit) throw new ShareError(TOO_BIG);
      chunks.push(value);
    }
  } catch (error) {
    await reader.cancel().catch(() => undefined); // flux déjà en erreur : rien de plus à libérer
    throw error;
  }
  const all = new Uint8Array(size);
  let at = 0;
  for (const chunk of chunks) { all.set(chunk, at); at += chunk.byteLength; }
  return all;
}

const through = (bytes: Uint8Array<ArrayBuffer>, transform: CompressionStream | DecompressionStream) =>
  new Blob([bytes]).stream().pipeThrough(transform as ReadableWritablePair<Uint8Array, Uint8Array<ArrayBuffer>>);

// ------------------------------------------------------------------ écriture

const milli = (v: number | undefined) => (v === undefined ? null : Math.round(v * 1000));
const tenth = (v: number | undefined) => (v === undefined ? null : Math.round(v * 10));

function trimmed(row: unknown[]): unknown[] {
  let end = row.length;
  while (end && (row[end - 1] === null || row[end - 1] === undefined)) end -= 1;
  return row.slice(0, end).map((v) => v ?? null);
}

function pack(state: LayoutStateV2): unknown[] {
  const house = Object.entries(state.house ?? {}).map(([target, f]) => trimmed([target, f.materialId, f.color]));
  return trimmed([
    state.style,
    state.emptied ? 1 : 0,
    Object.entries(state.overrides).map(([uid, o]) =>
      trimmed([uid, o.removed ? 1 : 0, o.model, o.variant, milli(o.at?.[0]), milli(o.at?.[1]), tenth(o.rot), milli(o.z), o.recent ? 1 : null])),
    state.added.map((a) =>
      trimmed([Number(a.uid.slice(1)), a.model, a.level, milli(a.at[0]), milli(a.at[1]), tenth(a.rot), milli(a.z), a.variant, a.away ? 1 : null])),
    Object.entries(state.finishes).map(([room, f]) => trimmed([room, f.wall?.materialId, f.wall?.color, f.floor?.materialId, f.floor?.color])),
    state.ambiance,
    house.length ? house : null,
  ]);
}

/** Code à mettre dans un lien. Rejette avec un message lisible si l'aménagement ne tient pas dedans. */
export async function encodeShare(state: LayoutStateV2): Promise<string> {
  if (typeof CompressionStream === 'undefined') throw new ShareError(OLD_BROWSER);
  if (state.added.length > MAX_ITEMS) throw new ShareError(`Trop de meubles ajoutés pour un lien : ${MAX_ITEMS} au plus.`);
  const json = new TextEncoder().encode(JSON.stringify(pack(state)));
  if (json.byteLength > MAX_DECODED) throw new ShareError('Aménagement trop gros pour tenir dans un lien.');
  const code = PREFIX + toBase64Url(await readAll(through(json, new CompressionStream('deflate-raw')), MAX_DECODED));
  if (code.length > MAX_ENCODED) throw new ShareError('Aménagement trop gros pour tenir dans un lien.');
  return code;
}

// ------------------------------------------------------------------ lecture

const fail = (reason: Reason): never => { throw new InvalidState(reason); };

/** Ligne du JSON compact : une liste de `min` à `max` valeurs. */
function row(value: unknown, min: number, max: number): unknown[] {
  return Array.isArray(value) && value.length >= min && value.length <= max ? (value as unknown[]) : fail('format');
}

/** Entier du JSON compact, remis en mètres ou en degrés. Absent si null. */
function scaled(value: unknown, unit: number): number | undefined {
  if (value === null || value === undefined) return undefined;
  return Number.isSafeInteger(value) ? (value as number) / unit : fail('position');
}

const given = (value: unknown) => value ?? undefined;
const flag = (value: unknown): boolean => (value === 1 ? true : value === 0 ? false : fail('format'));
/** Marque qu'on n'écrit que si elle est vraie : 1, ou rien. */
const mark = (value: unknown): true | undefined => (given(value) === undefined ? undefined : value === 1 ? true : fail('format'));

/** Objet à partir de lignes [clé, valeur] : clés uniques, jamais une clé spéciale de JavaScript. */
function keyed(rows: [unknown, unknown][]): Record<string, unknown> {
  const keys = new Set(rows.map(([k]) => k));
  if (keys.size !== rows.length) return fail('format');
  for (const k of keys) if (typeof k !== 'string' || FORBIDDEN_KEYS.has(k)) return fail('format');
  return Object.fromEntries(rows as [string, unknown][]);
}

const spot = (x: unknown, y: unknown) => (x === null || x === undefined ? undefined : [scaled(x, 1000), scaled(y, 1000)]);

/** Matière et teinte. Absente si rien n'est écrit ; une teinte sans matière est refusée plus loin. */
const finishOf = (materialId: unknown, color: unknown) =>
  (given(materialId) === undefined && given(color) === undefined ? undefined : { materialId: given(materialId), color: given(color) });

/** Remet le JSON compact sous la forme d'un état, sans rien valider du contenu : `readState` s'en charge. */
function unpack(data: unknown): unknown {
  const [style, emptied, overrides, added, finishes, ambiance, house] = row(data, 5, 7);
  if (Array.isArray(added) && added.length > MAX_ITEMS) return fail('nombre');
  return {
    version: 2,
    style,
    ambiance: given(ambiance),
    emptied: flag(emptied),
    overrides: keyed(row(overrides, 0, Infinity).map((entry) => {
      const [uid, removed, model, variant, x, y, rot, z, recent] = row(entry, 2, 9);
      const edit = {
        removed: flag(removed) || undefined, model: given(model), variant: given(variant), at: spot(x, y), rot: scaled(rot, 10), z: scaled(z, 1000),
        recent: mark(recent),
      };
      return Object.values(edit).some((v) => v !== undefined) ? [uid, edit] : fail('format');
    })),
    added: row(added, 0, MAX_ITEMS).map((entry) => {
      const [n, model, level, x, y, rot, z, variant, away] = row(entry, 6, 9);
      if (!Number.isSafeInteger(n)) return fail('format');
      return { uid: `a${n as number}`, model, level, at: spot(x, y), rot: scaled(rot, 10), z: scaled(z, 1000), variant: given(variant), away: mark(away) };
    }),
    finishes: keyed(row(finishes, 0, Infinity).map((entry) => {
      const [room, material, color, floorMaterial, floorColor] = row(entry, 2, 5);
      const wall = finishOf(material, color), floor = finishOf(floorMaterial, floorColor);
      return wall || floor ? [room, { wall, floor }] : fail('format');
    })),
    house: given(house) === undefined ? undefined : keyed(row(house, 1, Infinity).map((entry) => {
      const [target, material, color] = row(entry, 2, 3);
      return [target, finishOf(material, color)];
    })),
  };
}

/** Lit un code de partage. Rend l'état contrôlé, ou un message à afficher. Ne lève jamais d'exception. */
export async function decodeShare(code: string, context: ShareContext): Promise<ShareResult> {
  try {
    if (typeof code !== 'string') throw new ShareError(UNREADABLE);
    if (code.length > MAX_ENCODED) throw new ShareError(TOO_BIG);
    if (!code.startsWith(PREFIX)) throw new ShareError('Ce lien vient d’une autre version du site.');
    if (typeof DecompressionStream === 'undefined') throw new ShareError(OLD_BROWSER);
    const bytes = await readAll(through(fromBase64Url(code.slice(PREFIX.length)), new DecompressionStream('deflate-raw')), MAX_DECODED);
    const data: unknown = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes));
    const { plan, materials, ambiances } = context;
    const rules = { ctx: layoutContext(context.layout, context.catalog, context.styles ?? [], { ambiances, plan }), plan, ...(materials ? { materials } : {}) };
    const { state, dropped } = readState(unpack(data), rules, 'strict');
    return { ok: true, state, ...(dropped ? { dropped } : {}) };
  } catch (error) {
    if (error instanceof ShareError) return { ok: false, error: error.message };
    return { ok: false, error: error instanceof InvalidState ? MESSAGES[error.reason] : UNREADABLE };
  }
}
