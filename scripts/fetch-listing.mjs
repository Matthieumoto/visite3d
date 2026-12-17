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
 * Testé sur la structure des fiches c-claire.fr (Netty / Joya). Pour un autre site, ajuster `parse()`.
 */
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';

const args = process.argv.slice(2);
const url = args.find((a) => !a.startsWith('--'));
if (!url) {
  console.error('Usage : npm run listing -- <url-annonce> [--add] [--no-photos]');
  process.exit(2);
}
const root = resolve(import.meta.dirname, '..');
const UA = { 'User-Agent': 'Mozilla/5.0 (compatible; visite3d-listing/1.0)', Accept: 'text/html,application/xhtml+xml' };

const decode = (s) => s
  .replace(/<[^>]+>/g, ' ')
  .replace(/&nbsp;|&#160;/g, ' ').replace(/&amp;/g, '&').replace(/&#39;|&rsquo;|&apos;/g, "'").replace(/&quot;/g, '"')
  .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&eacute;/g, 'é').replace(/&egrave;/g, 'è').replace(/&agrave;/g, 'à')
  .replace(/&#(\d+);/g, (_, n) => String.fromCharCode(+n))
  .replace(/\s+/g, ' ').trim();
const num = (s) => {
  if (s == null) return null;
  const m = String(s).replace(/\s|\u202f/g, '').match(/-?\d+(?:[.,]\d+)?/);
  return m ? parseFloat(m[0].replace(',', '.')) : null;
};
const slug = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

export function parse(html, pageUrl) {
  const out = { url: pageUrl, fetchedAt: new Date().toISOString(), facts: {}, rooms: [], photos: [] };
  // 1) JSON-LD
  for (const m of html.matchAll(/<script[^>]+application\/ld\+json[^>]*>([\s\S]*?)<\/script>/gi)) {
    try {
      const j = JSON.parse(m[1]);
      for (const o of [].concat(j['@graph'] ?? j)) {
        if (o.name && !out.title) out.title = o.name;
        if (o.description && !out.description) out.description = o.description;
        const price = o.offers?.price ?? o.price;
        if (price && !out.price) out.price = num(price);
        if (o.floorSize?.value && !out.livingArea) out.livingArea = num(o.floorSize.value);
        if (o.numberOfRooms && !out.rooms_count) out.rooms_count = num(o.numberOfRooms);
        for (const img of [].concat(o.image ?? [])) out.photos.push(typeof img === 'string' ? img : img.url);
      }
    } catch { /* JSON-LD invalide : ignoré */ }
  }
  // 2) titre / description
  out.title ??= decode(html.match(/<h1[^>]*>([\s\S]*?)<\/h1>/i)?.[1] ?? html.match(/<title>([\s\S]*?)<\/title>/i)?.[1] ?? '');
  const descBlock = html.match(/<h2[^>]*>\s*Description\s*<\/h2>([\s\S]*?)<\/(?:section|div)>/i)?.[1];
  if (descBlock && !out.description) out.description = decode(descBlock);
  // 3) caractéristiques <dt>/<dd>
  for (const m of html.matchAll(/<dt[^>]*>([\s\S]*?)<\/dt>\s*<dd[^>]*>([\s\S]*?)<\/dd>/gi)) {
    const k = decode(m[1]);
    const v = decode(m[2]);
    if (k && v && !(k in out.facts)) out.facts[k] = v;
  }
  const F = (...keys) => { for (const k of keys) for (const [fk, v] of Object.entries(out.facts)) if (fk.toLowerCase() === k) return v; return null; };
  out.price ??= num(F('prix'));
  out.livingArea ??= num(F('surface habitable', 'surface'));
  out.landArea = num(F('terrain'));
  out.rooms_count ??= num(F('pièces', 'pieces'));
  out.bedrooms = num(F('chambres'));
  out.levels = num(F('niveaux'));
  out.builtYear = num(F('année de construction'));
  out.energyClass = F('dpe', 'classe énergie')?.match(/\b[A-G]\b/)?.[0] ?? null;
  out.reference = F('référence', 'reference') ?? pageUrl.match(/([A-Z]{2}\d{3,})/i)?.[1]?.toUpperCase() ?? null;
  out.city = html.match(/([A-ZÉÈ][\w' -]+)\s*\((\d{5})\)/)?.[1]?.trim() ?? null;
  out.postalCode = html.match(/\((\d{5})\)/)?.[1] ?? null;
  // 4) tableau des pièces
  for (const t of html.matchAll(/<table[\s\S]*?<\/table>/gi)) {
    const rows = [...t[0].matchAll(/<tr[\s\S]*?<\/tr>/gi)].map((r) => [...r[0].matchAll(/<t[dh][^>]*>([\s\S]*?)<\/t[dh]>/gi)].map((c) => decode(c[1])));
    const head = rows[0]?.map((c) => c.toLowerCase()) ?? [];
    const iName = head.findIndex((c) => /pi[eè]ce/.test(c));
    const iSurf = head.findIndex((c) => /surface/.test(c));
    const iLevel = head.findIndex((c) => /niveau|étage/.test(c));
    if (iName < 0 || iSurf < 0) continue;
    for (const r of rows.slice(1)) {
      if (!r[iName]) continue;
      out.rooms.push({ name: r[iName], level: iLevel >= 0 ? r[iLevel] : null, area: num(r[iSurf]) });
    }
  }
  // 5) photos haute définition
  const imgRe = /https?:\/\/[^"'\s)]+?\.(?:jpe?g|webp|png)/gi;
  const candidates = [...html.matchAll(imgRe)].map((m) => m[0]);
  const hd = candidates.filter((u) => /original|large|full|hd|1920|2048/i.test(u) && !/logo|dpe|ges|icon|avatar|agent/i.test(u));
  out.photos = [...new Set([...out.photos, ...(hd.length ? hd : candidates.filter((u) => !/logo|icon|avatar/i.test(u)))])];
  return out;
}

async function main() {
  const r = await fetch(url, { headers: UA, redirect: 'follow' });
  if (!r.ok) throw new Error(`${r.status} en chargeant ${url}`);
  const html = await r.text();
  if (/verif|challenge|captcha/i.test(html) && html.length < 4000)
    throw new Error("La page renvoie une vérification anti-robot : réessayez plus tard, ou enregistrez la page (Fichier > Enregistrer) et passez le fichier .html à la place de l'URL.");
  return html;
}

const html = existsSync(url) ? readFileSync(url, 'utf8') : await main();
const data = parse(html, existsSync(url) ? (args.find((a) => a.startsWith('--url='))?.slice(6) ?? url) : url);
const ref = (data.reference ?? slug(data.title ?? 'annonce')).toLowerCase();
const dir = resolve(root, 'blender/listings', ref);
mkdirSync(resolve(dir, 'photos'), { recursive: true });

if (!args.includes('--no-photos')) {
  let i = 0;
  for (const p of data.photos) {
    i++;
    const dest = resolve(dir, 'photos', `${String(i).padStart(2, '0')}.jpg`);
    if (existsSync(dest)) continue;
    try {
      const res = await fetch(p, { headers: UA });
      if (res.ok) writeFileSync(dest, Buffer.from(await res.arrayBuffer()));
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
  if (!props.properties.some((p) => (p.reference ?? '').toLowerCase() === ref)) {
    props.properties.push({
      id: ref, status: 'soon', title: data.title, reference: data.reference ?? ref, city: data.city ?? '', postalCode: data.postalCode ?? '',
      sector: data.city ? `${data.city} (${(data.postalCode ?? '').slice(0, 2)})` : '', agentId: props.agents[0]?.id ?? '',
      price: data.price, currency: 'EUR', livingArea: data.livingArea ?? 0, landArea: data.landArea, rooms: data.rooms_count ?? 0,
      bedrooms: data.bedrooms ?? 0, bathrooms: data.rooms.filter((r) => /bain|eau/i.test(r.name)).length, builtYear: data.builtYear ?? undefined,
      energyClass: data.energyClass ?? undefined, sourceUrl: data.url, summary: (data.description ?? '').slice(0, 280), model: null, levels: [],
    });
    writeFileSync(file, JSON.stringify(props, null, 2) + '\n');
    console.log(`  + ajouté à public/data/properties.json (status "soon") : vérifier agentId et sector.`);
  }
}
