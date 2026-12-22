#!/usr/bin/env node
/**
 * Meubles maison -> catalogue du site, en une commande :
 *   npm run furniture                     tous
 *   npm run furniture -- lit_double lampe_*   seulement ceux-là
 *   npm run furniture -- --sheet          planche des vignettes (blender/exports/furniture/planche.png)
 *
 * Étapes : Blender (blender/furniture/build.py) -> Draco (public/models/furniture/<id>.glb) -> vignette WebP
 *          -> fiche ajoutée ou mise à jour dans public/data/furniture.json (les autres fiches ne bougent pas).
 */
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, rmdirSync, statSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, draco, prune, weld } from '@gltf-transform/functions';
import draco3d from 'draco3dgltf';
import sharp from 'sharp';
import { armsOf, feetOf } from './lib/feet.mjs';
import { trianglesOf } from './lib/triangles.mjs';

const root = resolve(import.meta.dirname, '..');
const raw = resolve(root, 'blender/exports/furniture');
const out = resolve(root, 'public/models/furniture');
const catalogFile = resolve(root, 'public/data/furniture.json');
const MAX_KB = 220;
const THUMB_PX = 200;

const args = process.argv.slice(2);
const flags = args.filter((a) => a.startsWith('--'));
const patterns = args.filter((a) => !a.startsWith('--'));
const blender = process.env.BLENDER
  || ['/Applications/Blender.app/Contents/MacOS/Blender'].find((p) => existsSync(p))
  || 'blender';

const startedAt = Date.now();
const run = spawnSync(blender, ['-b', '--python-exit-code', '1', '-P', resolve(root, 'blender/furniture/build.py'), '--', ...patterns, ...flags], { encoding: 'utf8', maxBuffer: 1 << 28 });
const log = `${run.stdout ?? ''}\n${run.stderr ?? ''}`;
const useful = log.split('\n').filter((l) => /\[meubles\]|Error|Traceback|^\s+File "/.test(l));
if (useful.length) console.log(useful.join('\n'));
if (run.error) {
  console.error('Blender introuvable : installez-le ou définissez BLENDER=/chemin/vers/blender.');
  process.exit(1);
}

const built = [...log.matchAll(/\[meubles\] (\S+)\s+\d+ tri/g)].map((m) => m[1])
  .filter((id) => existsSync(resolve(raw, `${id}.json`)) && statSync(resolve(raw, `${id}.json`)).mtimeMs >= startedAt - 1000);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'draco3d.encoder': await draco3d.createEncoderModule(),
  'draco3d.decoder': await draco3d.createDecoderModule(),
});
/** Un parasol ou un arbre ne gêne que par son pied, un canapé d'angle laisse son creux libre ; null : tout le rectangle compte. */
const groundOf = (xyz, { category, dimensions }) => (category === 'outdoor' ? feetOf(xyz, dimensions) : null) ?? armsOf(xyz, dimensions);
let heavy = 0;
const entries = [];
for (const id of built) {
  const doc = await io.read(resolve(raw, `${id}.glb`));
  // Deux matières identiques mais de noms différents (laine, papier…) ont chacune leur image sur le site : ne pas les réunir.
  await doc.transform(dedup({ keepUniqueNames: true }), prune({ keepAttributes: true }), weld(), draco({ quantizePosition: 13, quantizeNormal: 9, quantizeColor: 9, quantizeTexcoord: 12 }));
  const file = resolve(out, `${id}.glb`);
  await io.write(file, doc);
  const png = resolve(raw, `${id}.png`);
  if (existsSync(png)) await sharp(png).resize(THUMB_PX).webp({ quality: 82 }).toFile(resolve(out, 'thumbs', `${id}.webp`));
  const kb = statSync(file).size / 1024;
  if (kb > MAX_KB) { heavy += 1; console.warn(`[meubles] ${id} : ${kb.toFixed(0)} Ko (max ${MAX_KB})`); }
  const entry = JSON.parse(readFileSync(resolve(raw, `${id}.json`), 'utf8'));
  const feet = entry.mount === 'floor' ? groundOf(trianglesOf(doc, entry), entry) : null;
  entries.push(feet ? { ...entry, feet } : entry);
}

/** Lecture, mise à jour et écriture du catalogue d'un seul tenant : deux fabrications peuvent tourner en même temps. */
async function updateCatalog() {
  const lock = `${catalogFile}.lock`;
  for (let tries = 0; ; tries++) {
    try { mkdirSync(lock); break; } catch (e) {
      if (tries > 100) throw new Error(`Catalogue verrouillé (${lock}) : supprimez ce dossier si aucune autre fabrication ne tourne.`, { cause: e });
      await new Promise((r) => setTimeout(r, 100));
    }
  }
  try {
    const current = JSON.parse(readFileSync(catalogFile, 'utf8'));
    const known = new Map(entries.map((e) => [e.id, e]));
    const items = current.items.map((i) => (known.has(i.id) ? { ...known.get(i.id), ...(i.affiliateUrl ? { affiliateUrl: i.affiliateUrl } : {}) } : i));
    const fresh = entries.filter((e) => !current.items.some((i) => i.id === e.id));
    const next = { ...current, items: [...items, ...fresh] };
    if (entries.length) writeFileSync(catalogFile, JSON.stringify(next, null, 2) + '\n');
    return next;
  } finally { rmdirSync(lock); }
}
const catalog = await updateCatalog();
console.log(`${built.length} meuble(s) à jour dans public/data/furniture.json${heavy ? `, ${heavy} trop lourd(s)` : ''}.`);

if (flags.includes('--sheet')) {
  const items = catalog.items.filter((i) => i.brand === 'Modèle maison' && existsSync(resolve(raw, `${i.id}.png`)));
  const cell = 240, cols = 6;
  const composites = await Promise.all(items.map(async (i, n) => ({
    input: await sharp(resolve(raw, `${i.id}.png`)).resize(cell - 20).toBuffer(),
    left: (n % cols) * cell + 10, top: Math.floor(n / cols) * (cell + 22) + 4,
  })));
  const labels = items.map((i, n) => `<text x="${(n % cols) * cell + 8}" y="${Math.floor(n / cols) * (cell + 22) + cell + 8}" font-size="13" font-family="Helvetica" fill="#333">${i.id} · ${i.triangles}</text>`).join('');
  const height = Math.ceil(items.length / cols) * (cell + 22);
  await sharp({ create: { width: cols * cell, height, channels: 3, background: '#e9e6e0' } })
    .composite([...composites, { input: Buffer.from(`<svg width="${cols * cell}" height="${height}">${labels}</svg>`), left: 0, top: 0 }])
    .png().toFile(resolve(raw, 'planche.png'));
  console.log(`Planche : blender/exports/furniture/planche.png (${items.length} meubles)`);
}
process.exit(run.status ?? 1);
