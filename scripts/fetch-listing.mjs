#!/usr/bin/env node
/**
 * Récupère une annonce immobilière (page web) -> données + photos, sans navigateur :
 *   npm run listing -- <url-de-l-annonce> [--add] [--no-photos]
 *
 * Sorties : blender/listings/<ref>/listing.json   (prix, surfaces, caractéristiques, pièces, liens photos)
 *           blender/listings/<ref>/photos/NN.jpg  (toutes les photos, pour reconnaître façade, toit, fenêtres)
 *           blender/listings/<ref>/rooms.json     (pièces au format `rooms` d'une fiche plan, avec expectedArea)
 *   --add   ajoute aussi le bien dans public/data/properties.json (status "soon") s'il n'y est pas.
 *
 * Lecture, dans l'ordre : JSON-LD schema.org (si la page en a), puis listes <dt>/<dd> (« Prix », « Surface »…),
 * tableau « Pièce | Niveau | Surface », liens d'images en haute définition (…_original.jpg, …/large/…).
 * Testé sur la structure des fiches c-claire.fr (Netty / Joya). Pour un autre site, ajuster `scripts/lib/listing.mjs`.
 */
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { listingRef, parseListing, slug } from './lib/listing.mjs';
import { fetchPhoto } from './lib/photo.mjs';

const args = process.argv.slice(2);
const url = args.find((a) => !a.startsWith('--'));
if (!url) {
  console.error('Usage : npm run listing -- <url-annonce> [--add] [--no-photos]');
  process.exit(2);
}
const root = resolve(import.meta.dirname, '..');
const UA = { 'User-Agent': 'Mozilla/5.0 (compatible; visite3d-listing/1.0)', Accept: 'text/html,application/xhtml+xml' };

async function main() {
  const r = await fetch(url, { headers: UA, redirect: 'follow' });
  if (!r.ok) throw new Error(`${r.status} en chargeant ${url}`);
  const html = await r.text();
  if (/verif|challenge|captcha/i.test(html) && html.length < 4000)
    throw new Error("La page renvoie une vérification anti-robot : réessayez plus tard, ou enregistrez la page (Fichier > Enregistrer) et passez le fichier .html à la place de l'URL.");
  return html;
}

const html = existsSync(url) ? readFileSync(url, 'utf8') : await main();
const data = parseListing(html, existsSync(url) ? (args.find((a) => a.startsWith('--url='))?.slice(6) ?? url) : url);
const ref = listingRef(data);
const dir = resolve(root, 'blender/listings', ref);
mkdirSync(resolve(dir, 'photos'), { recursive: true });

if (!args.includes('--no-photos')) {
  let i = 0;
  for (const p of data.photos) {
    i++;
    const dest = resolve(dir, 'photos', `${String(i).padStart(2, '0')}.jpg`);
    if (existsSync(dest)) continue;
    try {
      writeFileSync(dest, await fetchPhoto(p, { headers: UA }));
    } catch (e) { console.warn(`  photo ${i} : ${e.message}`); }
  }
}
writeFileSync(resolve(dir, 'listing.json'), JSON.stringify(data, null, 2) + '\n');
const used = {};
const rooms = data.rooms.filter((r) => r.area && !/terrain/i.test(r.name)).map((r) => {
  const base = slug(r.name).split('-')[0] || 'piece';
  used[base] = (used[base] ?? 0) + 1;
  return { id: used[base] > 1 ? `${base}-${used[base]}` : base, name: r.name, level: r.level, expectedArea: r.area, polygon: [] };
});
writeFileSync(resolve(dir, 'rooms.json'), JSON.stringify(rooms, null, 2) + '\n');

console.log(`\n${data.title}\n  Réf. ${data.reference ?? '?'} · ${data.city ?? ''} ${data.postalCode ?? ''} · ${data.price ?? '?'} € · ${data.livingArea ?? '?'} m² · terrain ${data.landArea ?? '?'} m² · ${data.levels ?? '?'} niveau(x)`);
console.log(`  ${data.rooms.length} ligne(s) dans le tableau des pièces (total ${rooms.reduce((s, r) => s + r.expectedArea, 0).toFixed(1)} m²) · ${data.photos.length} photo(s)`);
console.log(`  -> blender/listings/${ref}/ (listing.json, rooms.json, photos/)`);
if (data.rooms.length && data.levels > 1 && new Set(data.rooms.map((r) => r.level)).size === 1)
  console.log('  ⚠ Toutes les pièces sont annoncées au même niveau alors que le bien en a plusieurs : vérifier sur les photos / le plan.');

if (args.includes('--add')) {
  const file = resolve(root, 'public/data/properties.json');
  const props = JSON.parse(readFileSync(file, 'utf8'));
  if (!props.properties.some((p) => p.id === ref || slug(p.reference) === ref)) {
    props.properties.push({
      id: ref, status: 'soon', title: data.title, reference: data.reference ?? ref, city: data.city ?? '', postalCode: data.postalCode ?? '',
      sector: data.city ? `${data.city} (${(data.postalCode ?? '').slice(0, 2)})` : '', agentId: props.agents[0]?.id ?? '',
      price: data.price, currency: 'EUR', livingArea: data.livingArea ?? 0, landArea: data.landArea, rooms: data.rooms_count ?? 0,
      bedrooms: data.bedrooms ?? 0, bathrooms: data.rooms.filter((r) => /bain|eau/i.test(r.name)).length, builtYear: data.builtYear ?? undefined,
      energyClass: data.energyClass ?? undefined, sourceUrl: data.url ?? undefined, summary: (data.description ?? '').slice(0, 280), model: null, levels: [],
    });
    writeFileSync(file, JSON.stringify(props, null, 2) + '\n');
    console.log(`  + ajouté à public/data/properties.json (status "soon") : vérifier agentId et sector.`);
  }
}
