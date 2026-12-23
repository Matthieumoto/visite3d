import { randomBytes } from 'node:crypto';
import { deflateRawSync, inflateRawSync } from 'node:zlib';
import { describe, expect, test } from 'vitest';
import type { LayoutStateV2, Point2 } from '../types';
import { realCatalog, realLayout, realMaterials, realPlan, realPresets } from './__fixtures__/realData';
import { decodeShare, encodeShare, MAX_ENCODED, type ShareContext } from './share';
import { addItem, initialState, isUsable, layoutContext, moveItems, recolorItem, removeItems, resolveItems, setRoomFinish, withEmptied, withStyle } from './state';

const catalog = realCatalog(), layout = realLayout(), plan = realPlan();
const styles = realPresets().furnitureStyles ?? [];
const context: ShareContext = { catalog, plan, layout, styles, materials: realMaterials().materials };
const ctx = layoutContext(layout, catalog, styles);
const usable = catalog.items.filter((d) => isUsable(d) && !d.hidden);
const chair = usable[0].id;
const [firstUid] = layout.items.map((i) => i.uid);
const start = initialState(ctx);

/** Ajoute `count` meubles variés, avec des places au millimètre. */
function furnished(count: number, from: LayoutStateV2 = start): LayoutStateV2 {
  let state = from;
  for (let i = 0; i < count; i++) {
    const def = usable[(i * 7) % usable.length];
    const at: Point2 = [-4.5 + ((i * 1.379) % 10), -3.5 + ((i * 0.873) % 7)];
    const variant = def.variants[i % (def.variants.length || 1)]?.id;
    state = addItem(ctx, state, { model: def.id, level: i % 2, at, rot: (i * 37.3) % 360, ...(i % 5 ? {} : { z: 0.451 }), ...(variant && i % 3 ? { variant } : {}) }).state;
  }
  return state;
}

function busy(): LayoutStateV2 {
  const [first, second, third] = layout.items;
  let s = furnished(12);
  s = moveItems(ctx, s, { [first.uid]: { at: [1.234, -2.345], rot: -37.5 }, [second.uid]: { at: [0, 0], z: 0 } });
  s = removeItems(ctx, s, [third.uid]);
  s = setRoomFinish(s, 'sejour', { wall: { color: '#A1b2c3' } });
  const floor = context.materials!.find((m) => m.target === 'floor')!;
  s = setRoomFinish(s, 'ch1', { floor: { materialId: floor.id }, wall: { materialId: context.materials!.find((m) => m.target === 'wall')!.id } });
  return withEmptied(withStyle(ctx, s, styles[1].id), true);
}

const pack = (value: unknown) => `1.${deflateRawSync(Buffer.from(typeof value === 'string' ? value : JSON.stringify(value))).toString('base64url')}`;
const unpack = (code: string) => JSON.parse(inflateRawSync(Buffer.from(code.slice(2), 'base64url')).toString('utf8')) as unknown[];

describe('aller-retour', () => {
  test('on retrouve exactement le même aménagement', async () => {
    for (const state of [start, busy(), furnished(40), furnished(150)]) {
      const code = await encodeShare(state);
      expect(code).toMatch(/^1\.[A-Za-z0-9_-]+$/);
      const result = await decodeShare(code, context);
      expect(result).toEqual({ ok: true, state });
      if (result.ok) expect(JSON.stringify(result.state)).toBe(JSON.stringify(state));
    }
  });

  test('un coloris choisi sur un meuble d’origine est gardé', async () => {
    const target = layout.items.find((i) => (ctx.defs.get(i.model ?? styles[0].slots[i.slot] ?? '')?.variants.length ?? 0) > 1);
    if (!target) return;
    const variants = ctx.defs.get(target.model ?? styles[0].slots[target.slot]!)!.variants;
    const state = recolorItem(ctx, withStyle(ctx, start, styles[0].id), target.uid, variants[1].id);
    expect(await decodeShare(await encodeShare(state), context)).toEqual({ ok: true, state });
  });

  test('un ajout mis de côté pendant que la maison est vide porte un 1 de plus ; les autres lignes ne changent pas', async () => {
    const before = withEmptied(addItem(ctx, start, { model: chair, level: 0, at: [1, 1], rot: 0 }).state, true);
    const state = addItem(ctx, before, { model: chair, level: 0, at: [-3, 1], rot: 90 }).state;
    const code = await encodeShare(state);
    expect(unpack(code)[3]).toEqual([[1, chair, 0, 1000, 1000, 0, null, null, 1], [2, chair, 0, -3000, 1000, 900]]);
    expect(await decodeShare(code, context)).toEqual({ ok: true, state });
  });

  test('un lien d’avant (huit valeurs au plus) se lit encore : ses ajouts restent visibles dans la maison vide', async () => {
    const dyed = usable.find((d) => d.variants.length)!, variant = dyed.variants[0].id;
    const old = pack([start.style, 1, [], [[1, dyed.id, 0, 1000, 1000, 0, 0, variant], [2, chair, 0, -3000, 1000, 900]], []]);
    const result = await decodeShare(old, context);
    expect(result).toMatchObject({ ok: true, state: { emptied: true, added: [{ uid: 'a1', variant }, { uid: 'a2' }] } });
    if (result.ok) expect(resolveItems(ctx, result.state).filter((r) => r.origin === 'added').map((r) => r.hidden)).toEqual([false, false]);
  });

  test('un équipement fixe déplacé dans la maison vide porte aussi un 1 de plus ; les autres lignes ne changent pas', async () => {
    const [before, since] = layout.items.filter((i) => i.fixed).map((i) => i.uid);
    const state = moveItems(ctx, withEmptied(moveItems(ctx, start, { [before]: { rot: 45 } }), true), { [since]: { rot: 45 } });
    const code = await encodeShare(state);
    expect(unpack(code)[2]).toEqual([[before, 0, null, null, null, null, 450], [since, 0, null, null, null, null, 450, null, 1]]);
    expect(await decodeShare(code, context)).toEqual({ ok: true, state });
  });

  test('les marques ne veulent rien dire dans une maison meublée : elles sont ignorées', async () => {
    const link = pack([start.style, 0, [[firstUid, 0, null, null, null, null, 450, null, 1]], [[1, chair, 0, 1000, 1000, 0, null, null, 1]], []]);
    const { state } = addItem(ctx, moveItems(ctx, start, { [firstUid]: { rot: 45 } }), { model: chair, level: 0, at: [1, 1], rot: 0 });
    expect(await decodeShare(link, context)).toEqual({ ok: true, state });
  });

  test('un lien de 40 meubles ajoutés reste court', async () => {
    const code = await encodeShare(furnished(40));
    console.info(`[mesure] lien de 40 meubles ajoutés : ${code.length} caractères`);
    expect(code.length).toBeLessThan(2000);
  });

  test('sans styles ni matériaux dans le contexte, les liens se lisent aussi', async () => {
    const state = busy();
    expect(await decodeShare(await encodeShare(state), { catalog, plan, layout })).toEqual({ ok: true, state });
  });
});

describe('ce qui ne tient pas dans un lien', () => {
  test('plus de 150 meubles ajoutés : refus lisible', async () => {
    await expect(encodeShare(furnished(151))).rejects.toThrow(/150/);
  });

  test('un aménagement trop gros est refusé', async () => {
    const noisy = { ...start, finishes: Object.fromEntries(Array.from({ length: 900 }, () => [randomBytes(12).toString('hex'), { floor: { materialId: 'x' } }])) };
    await expect(encodeShare(noisy)).rejects.toThrow(/trop/i);
  });
});

// ------------------------------------------------------------------ entrées hostiles

const good = () => [start.style, 0, [], [], []] as unknown[];
const withAdded = (...added: unknown[]) => pack([start.style, 0, [], added, []]);
/** Un meuble ajouté dans une maison vide, avec cette neuvième valeur. */
const withAside = (value: unknown) => pack([start.style, 1, [], [[1, chair, 0, 0, 0, 0, null, null, value]], []]);
const withOverride = (...entry: unknown[]) => pack([start.style, 0, [entry], [], []]);
/** Un meuble d'origine tourné dans une maison vide, avec cette neuvième valeur. */
const withTouched = (value: unknown) => pack([start.style, 1, [[firstUid, 0, null, null, null, null, 450, null, value]], [], []]);
const withFinish = (...entry: unknown[]) => pack([start.style, 0, [], [], [entry]]);
const MARK = 'zzcharge';

const HOSTILE: Record<string, unknown> = {
  'pas un texte': 42,
  'null': null,
  'objet': { toString: () => '1.abc' },
  'vide': '',
  'sans version': 'abcdef',
  'autre version': '2.AAAA',
  'version seule': '1.',
  'hors alphabet': '1.<script>alert(1)</script>',
  'espaces': '1. AAAA',
  'longueur base64 impossible': '1.A',
  'octets au hasard': `1.${randomBytes(200).toString('base64url')}`,
  'trop long': `1.${'A'.repeat(MAX_ENCODED)}`,
  'flux coupé': pack(good()).slice(0, -6),
  'octets en trop après le flux': `1.${Buffer.concat([deflateRawSync(JSON.stringify(good())), Buffer.from([1, 2, 3, 4, 5])]).toString('base64url')}`,
  'bombe de décompression (5 Mo de zéros)': pack('0'.repeat(5_000_000)),
  'JSON juste au-dessus de 64 Ko': pack(`[${' '.repeat(65_536)}]`),
  'UTF-8 cassé': `1.${deflateRawSync(Buffer.from([0x22, 0xff, 0xfe, 0x22])).toString('base64url')}`,
  'pas du JSON': pack(`${MARK}{`),
  'imbrication profonde': pack('['.repeat(30_000) + ']'.repeat(30_000)),
  'JSON nul': pack('null'),
  'objet au lieu de la liste': pack({ version: 2, style: start.style, emptied: false, overrides: {}, added: [], finishes: {} }),
  'clé __proto__': pack(`["${start.style}",0,{"__proto__":{"removed":true}},[],[]]`),
  'uid __proto__': withOverride('__proto__', 1),
  'uid constructor': withOverride('constructor', 1),
  'pièce prototype': withFinish('prototype', null, '#ffffff', null),
  'liste trop longue': pack([...good(), 1]),
  'liste trop courte': pack(good().slice(0, 4)),
  'style inconnu': pack([MARK, 0, [], [], []]),
  'style qui est un objet': pack([{ a: 1 }, 0, [], [], []]),
  'vidé = 2': pack([start.style, 2, [], [], []]),
  'emplacement en double': pack([start.style, 0, [[firstUid, 1], [firstUid, 1]], [], []]),
  'modèle inconnu': withAdded([1, MARK, 0, 0, 0, 0]),
  'modèle __proto__': withAdded([1, '__proto__', 0, 0, 0, 0]),
  'coloris inconnu': withAdded([1, chair, 0, 0, 0, 0, null, MARK]),
  'niveau inconnu': withAdded([1, chair, 7, 0, 0, 0]),
  'niveau texte': withAdded([1, chair, '0', 0, 0, 0]),
  'numéro en double': withAdded([1, chair, 0, 0, 0, 0], [1, chair, 0, 0, 0, 0]),
  'numéro négatif': withAdded([-1, chair, 0, 0, 0, 0]),
  'numéro texte': withAdded(['1<b>', chair, 0, 0, 0, 0]),
  'position infinie': pack(`["${start.style}",0,[],[[1,"${chair}",0,1e999,0,0]],[]]`),
  'position trop loin': withAdded([1, chair, 0, 60_000, 0, 0]),
  'position à virgule': withAdded([1, chair, 0, 0.5, 0, 0]),
  'position texte': withAdded([1, chair, 0, '0', 0, 0]),
  'rotation énorme': withAdded([1, chair, 0, 0, 0, 1e9]),
  'hauteur sous le sol': withAdded([1, chair, 0, 0, 0, 0, -500]),
  'hauteur au-dessus du plafond': withAdded([1, chair, 0, 0, 0, 0, 9000]),
  'meuble incomplet': withAdded([1, chair]),
  'mis de côté = 2': withAside(2),
  'mis de côté = 0': withAside(0),
  'mis de côté = vrai': withAside(true),
  'mis de côté texte': withAside('x'),
  'meuble avec trop de champs': withAdded([1, chair, 0, 0, 0, 0, null, null, 1, MARK]),
  '151 meubles': withAdded(...Array.from({ length: 151 }, (_, i) => [i + 1, chair, 0, 0, 0, 0])),
  'couleur par son nom': withFinish('sejour', null, 'red', null),
  'couleur avec du code': withFinish('sejour', null, '#fff;background:url(//x)', null),
  'matériau hors dossier': withFinish('sejour', '../../secret', null, null),
  'matériau inconnu': withFinish('sejour', MARK, null, null),
  'pièce inconnue': withFinish(MARK, null, '#ffffff', null),
  'pièce en double': pack([start.style, 0, [], [], [['sejour', null, '#ffffff', null], ['sejour', null, '#000000', null]]]),
  'finition vide': withFinish('sejour'),
  'finition sans rien dedans': withFinish('sejour', null, null, null),
  'modification sans rien dedans': withOverride(firstUid, 0),
  'modification avec trop de champs': withOverride(firstUid, 0, null, null, null, null, 450, null, 1, MARK),
  'touché maison vide = 2': withTouched(2),
  'touché maison vide = 0': withTouched(0),
  'touché maison vide = vrai': withTouched(true),
  'touché maison vide texte': withTouched('x'),
};

describe('entrées hostiles', () => {
  test.each(Object.entries(HOSTILE))('%s : refusé avec un message, sans exception', async (_name, code) => {
    const result = await decodeShare(code as string, context);
    expect(result.ok).toBe(false);
    if (result.ok) return;
    expect(result.error.length).toBeGreaterThan(10);
    expect(result.error).not.toContain(MARK);
    expect(result.error).not.toMatch(/[<>{}[\]]/);
  });

  test('un meuble qui n’est plus dans la maison est ignoré : le reste du lien s’ouvre, et on sait combien manquent', async () => {
    const link = pack([start.style, 0, [[MARK, 1], [`${MARK}2`, 0, null, null, 1000, 1000], [firstUid, 1]], [[1, chair, 0, 0, 0, 0]], []]);
    const result = await decodeShare(link, context);
    // Le premier était retiré : rien ne manque. Le deuxième avait été déplacé.
    expect(result).toMatchObject({ ok: true, dropped: 1, state: { overrides: { [firstUid]: { removed: true } } } });
    expect(JSON.stringify(result)).not.toContain(MARK);
    expect(await decodeShare(withOverride('toString', 1), context)).toEqual({ ok: true, state: start });
  });

  test('le témoin passe : les refus ne viennent pas d’un format mal recopié dans ce test', async () => {
    expect(await decodeShare(pack(good()), context)).toEqual({ ok: true, state: start });
    expect(unpack(await encodeShare(start))).toEqual(good());
    expect((await decodeShare(withAdded([1, chair, 0, 0, 0, 0]), context)).ok).toBe(true);
    for (const value of [1, null]) for (const link of [withAside(value), withTouched(value)]) expect((await decodeShare(link, context)).ok).toBe(true);
    expect((await decodeShare(withOverride(firstUid, 1), context)).ok).toBe(true);
    expect((await decodeShare(withFinish('sejour', null, '#ffffff', null), context)).ok).toBe(true);
  });

  test('mille liens abîmés au hasard : jamais d’exception, jamais d’état non contrôlé', async () => {
    const code = await encodeShare(busy());
    let refused = 0;
    for (let i = 0; i < 1000; i++) {
      const at = 2 + ((i * 7919) % (code.length - 2));
      const letter = 'ABCDEFGHabcdefgh0123456789-_'[(i * 31) % 28];
      const result = await decodeShare(code.slice(0, at) + letter + code.slice(at + 1), context);
      if (!result.ok) refused += 1;
      else expect((await decodeShare(await encodeShare(result.state), context)).ok).toBe(true);
    }
    expect(refused).toBeGreaterThan(900);
  });

  test('la lecture s’arrête dès 64 Ko : une bombe coûte peu', async () => {
    const before = performance.now();
    for (let i = 0; i < 20; i++) await decodeShare(HOSTILE['bombe de décompression (5 Mo de zéros)'] as string, context);
    expect((performance.now() - before) / 20).toBeLessThan(50);
  });
});
