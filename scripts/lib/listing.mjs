/**
 * Lecture d'une annonce immobilière. Tout ce qu'elle contient vient d'une page web, donc de n'importe qui : rien n'en sort
 * sans être ramené à du texte simple ou à un nombre.
 */

/** Au-delà, ce n'est plus une annonce. */
export const MAX_PHOTOS = 100;

/** Sans caractères de contrôle (ils changeraient l'affichage du terminal), espaces réduits. */
const clean = (s) => s.replace(/[\u0000-\u001f\u007f-\u009f\s]+/g, ' ').trim();
const decode = (s) => clean(s
  .replace(/<[^>]+>/g, ' ')
  .replace(/&nbsp;|&#160;/g, ' ').replace(/&amp;/g, '&').replace(/&#39;|&rsquo;|&apos;/g, "'").replace(/&quot;/g, '"')
  .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&eacute;/g, 'é').replace(/&egrave;/g, 'è').replace(/&agrave;/g, 'à')
  .replace(/&#(\d+);/g, (_, n) => String.fromCharCode(+n)));
const num = (s) => {
  if (s == null) return null;
  const m = String(s).replace(/\s|\u202f/g, '').match(/-?\d+(?:[.,]\d+)?/);
  return m ? parseFloat(m[0].replace(',', '.')) : null;
};
/** Texte réduit à `a-z`, `0-9` et `-` : sans danger comme nom de dossier ou identifiant. */
export const slug = (s) => String(s ?? '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

/** Nom du dossier d'une annonce : sa référence, sinon son titre. Ces textes viennent de la page, donc jamais utilisés tels quels. */
export function listingRef({ reference, title }) {
  const ref = slug(reference) || slug(title);
  if (!ref) throw new Error('Annonce sans référence ni titre utilisable : impossible de nommer son dossier.');
  return ref;
}

const isText = (v) => typeof v === 'string';

/** `source` : adresse de la page, ou chemin d'une page enregistrée (il ne sort jamais d'ici, seul son nom peut donner la référence). */
export function parseListing(html, source) {
  const out = { url: /^https?:/.test(source) ? source : null, fetchedAt: new Date().toISOString(), facts: {}, rooms: [], photos: [] };
  // 1) JSON-LD
  for (const m of html.matchAll(/<script[^>]+application\/ld\+json[^>]*>([\s\S]*?)<\/script>/gi)) {
    try {
      const j = JSON.parse(m[1]);
      for (const o of [].concat(j['@graph'] ?? j)) {
        if (isText(o.name) && !out.title) out.title = clean(o.name);
        if (isText(o.description) && !out.description) out.description = clean(o.description);
        const price = o.offers?.price ?? o.price;
        if (price && !out.price) out.price = num(price);
        if (o.floorSize?.value && !out.livingArea) out.livingArea = num(o.floorSize.value);
        if (o.numberOfRooms && !out.rooms_count) out.rooms_count = num(o.numberOfRooms);
        for (const img of [].concat(o.image ?? [])) out.photos.push(isText(img) ? img : img?.url);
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
  out.reference = F('référence', 'reference') ?? source.match(/([A-Z]{2}\d{3,})/i)?.[1]?.toUpperCase() ?? null;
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
  out.photos = [...new Set([...out.photos.filter(isText), ...(hd.length ? hd : candidates.filter((u) => !/logo|icon|avatar/i.test(u)))])].slice(0, MAX_PHOTOS);
  return out;
}
