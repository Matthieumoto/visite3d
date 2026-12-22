#!/usr/bin/env node
/**
 * Vérifie une fiche plan et dessine un aperçu 2D (SVG + PNG) par niveau, superposable à l'image du plan d'origine.
 *   npm run plan:check -- blender/plans/<id>.json            -> blender/exports/<id>.plan.svg / .plan.png
 *   npm run plan:check -- blender/plans/<id>.json --quiet    -> erreurs seulement (utilisé par `npm run house`)
 *
 * Calage sur l'image du plan (facultatif) dans la fiche :
 *   "underlay": { "image": "blender/plans/<id>/plan-rdc.png", "level": 0,
 *                 "pxPerMeter": 52.3, "originPx": [412, 655], "rotation": 0, "opacity": 0.5 }
 *   originPx = pixel de l'image où se trouve le point (0,0) du plan ; l'image a l'axe Y vers le bas (Y plan vers le haut).
 *   Astuce : mesurer en pixels une cote connue (ex. façade 10,50 m = 549 px -> pxPerMeter = 52.3).
 *   Plusieurs images : "underlay": [ {...level 0...}, {...level 1...} ].
 *
 * Contrôles : contour anti-horaire, ouvertures dans les murs et sans chevauchement, hauteurs cohérentes,
 * pièces dans le contour, surfaces calculées vs `expectedArea` (annonce). Les meubles de l'aménagement
 * (public/data/layouts/<id>.json) sont dessinés en vert ; leurs places sont vérifiées par `npm test`.
 */
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';

const args = process.argv.slice(2);
const planPath = args.find((a) => !a.startsWith('--'));
const quiet = args.includes('--quiet');
if (!planPath) {
  console.error('Usage : npm run plan:check -- blender/plans/<id>.json [--quiet]');
  process.exit(2);
}
const root = resolve(import.meta.dirname, '..');
const plan = JSON.parse(readFileSync(planPath, 'utf8'));
const readData = (file) => { const path = resolve(root, 'public/data', file); return existsSync(path) ? JSON.parse(readFileSync(path, 'utf8')) : null; };
const catalog = new Map((readData('furniture.json')?.items ?? []).map((i) => [i.id, i]));
/** Meubles posés au sol dans l'aménagement du site. */
const furniture = (readData(`layouts/${plan.id}.json`)?.items ?? []).filter((i) => (catalog.get(i.model)?.mount ?? 'floor') === 'floor' && catalog.has(i.model));
const errors = [];
const warnings = [];
const E = (m) => errors.push(m);
const W = (m) => warnings.push(m);

// ------------------------------------------------------------------ géométrie
const signedArea = (p) => p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - b[0] * a[1]; }, 0) / 2;
const area = (p) => Math.abs(signedArea(p));
const dist = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1]);
function pointInPoly(pt, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i]; const [xj, yj] = poly[j];
    if ((yi > pt[1]) !== (yj > pt[1]) && pt[0] < ((xj - xi) * (pt[1] - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
/** Arc a->b de flèche signée s (positive = à gauche). Retourne des points intermédiaires + longueur. */
function arcPoints(a, b, s, step = 0.2) {
  const c = dist(a, b);
  const d = [(b[0] - a[0]) / c, (b[1] - a[1]) / c];
  const nl = [-d[1], d[0]];
  const r = (c * c / 4 + s * s) / (2 * Math.abs(s));
  const apex = [(a[0] + b[0]) / 2 + nl[0] * s, (a[1] + b[1]) / 2 + nl[1] * s];
  const ctr = [apex[0] - nl[0] * Math.sign(s) * r, apex[1] - nl[1] * Math.sign(s) * r];
  const tA = Math.atan2(a[1] - ctr[1], a[0] - ctr[0]);
  const tApex = Math.atan2(apex[1] - ctr[1], apex[0] - ctr[0]);
  const half = ((tApex - tA + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
  const dth = 2 * half;
  const len = Math.abs(dth) * r;
  const n = Math.max(8, Math.ceil(len / step));
  const pts = [];
  for (let i = 0; i <= n; i++) { const t = tA + dth * i / n; pts.push([ctr[0] + r * Math.cos(t), ctr[1] + r * Math.sin(t)]); }
  return { pts, len, pos: (sAt) => { const t = tA + dth * (sAt / len); return [ctr[0] + r * Math.cos(t), ctr[1] + r * Math.sin(t)]; }, ang: (sAt) => tA + dth * (sAt / len) + Math.sign(dth) * Math.PI / 2 };
}
function densify(fp, arcs = {}) {
  const out = [];
  fp.forEach((p, i) => {
    out.push(p);
    const bulge = +(arcs[i] ?? arcs[String(i)] ?? 0);
    if (Math.abs(bulge) > 1e-6) out.push(...arcPoints(p, fp[(i + 1) % fp.length], -bulge).pts.slice(1, -1));
  });
  return out;
}

// ------------------------------------------------------------------ contrôles
if (!plan.id || !/^[a-z0-9-]+$/.test(plan.id)) E('`id` manquant ou invalide (minuscules, chiffres, tirets : ce sera le nom du .glb).');
if (!Array.isArray(plan.levels) || !plan.levels.length) E('`levels` doit contenir au moins un niveau.');
const H = plan.wallHeight ?? 2.5;
const extT = plan.outerWall ?? 0.25;
const ground = plan.groundLevel ?? 0;
if (ground >= (plan.levels?.length ?? 0)) E('`groundLevel` doit désigner un niveau existant.');

const levelsOut = [];
(plan.levels ?? []).forEach((lv, li) => {
  const tag = `Niveau ${li} (${lv.name ?? '?'})`;
  const fpRaw = lv.footprint ?? plan.footprint;
  if (!fpRaw || fpRaw.length < 3) { E(`${tag} : contour (footprint) manquant.`); return; }
  if (signedArea(fpRaw) < 0) E(`${tag} : le contour est en sens HORAIRE ; il doit être anti-horaire (inversez l'ordre des points).`);
  const arcs = lv.edgeArcs ?? (lv.footprint ? {} : plan.edgeArcs ?? {});
  const fp = densify(fpRaw, arcs);
  const lh = lv.height ?? H;
  const segs = []; // pour le dessin : {pts, t, openings:[{p, ang, w, type, shape}]}

  const checkOpenings = (wallTag, len, openings = [], posFn, angFn, t, wallH) => {
    const spans = [];
    for (const o of openings) {
      const w = o.width;
      if (!(w > 0)) { E(`${wallTag} : ouverture « ${o.name ?? '?'} » sans largeur.`); continue; }
      if (!['window', 'door', 'garage'].includes(o.type)) E(`${wallTag} : type d'ouverture inconnu « ${o.type} » (window | door | garage).`);
      const a0 = o.at - w / 2; const a1 = o.at + w / 2;
      if (a0 < 0.05 || a1 > len - 0.05) E(`${wallTag} : « ${o.name ?? o.type} » (at=${o.at}, l=${w}) dépasse du mur (longueur ${len.toFixed(2)} m).`);
      const sill = o.sill ?? (o.type === 'window' ? (o.shape === 'round' ? 1.2 : 0.9) : 0);
      const h = o.shape === 'round' ? w : o.height ?? (o.type === 'window' ? 1.25 : o.type === 'garage' ? 2.0 : 2.1);
      if (sill + h > wallH - 0.05) W(`${wallTag} : « ${o.name ?? o.type} » trop haute (${(sill + h).toFixed(2)} m pour un mur de ${wallH} m) : elle sera rognée.`);
      for (const [b0, b1, n] of spans) if (a0 < b1 - 0.02 && a1 > b0 + 0.02) E(`${wallTag} : « ${o.name ?? o.type} » chevauche « ${n} ».`);
      spans.push([a0, a1, o.name ?? o.type]);
    }
    return openings.map((o) => ({ p: posFn(o.at), ang: angFn(o.at), w: o.width, type: o.type, shape: o.shape, t }));
  };

  const edges = lv.edges ?? {};
  for (const k of Object.keys(edges)) if (+k >= fpRaw.length) E(`${tag} : edges["${k}"] n'existe pas (le contour a ${fpRaw.length} arêtes, 0 à ${fpRaw.length - 1}).`);
  fpRaw.forEach((p, i) => {
    const q = fpRaw[(i + 1) % fpRaw.length];
    const bulge = +(arcs[i] ?? arcs[String(i)] ?? 0);
    const wallH = li < plan.levels.length - 1 ? lh + (plan.slab ?? 0.2) : lh;
    if (Math.abs(bulge) > 1e-6) {
      const arc = arcPoints(p, q, -bulge);
      segs.push({ pts: arc.pts, t: lv.outerWall ?? extT, ext: true, openings: checkOpenings(`${tag}, arête ${i} (courbe)`, arc.len, edges[i] ?? edges[String(i)], arc.pos, arc.ang, extT, wallH) });
    } else {
      const len = dist(p, q);
      const ang = Math.atan2(q[1] - p[1], q[0] - p[0]);
      const pos = (s) => [p[0] + Math.cos(ang) * s, p[1] + Math.sin(ang) * s];
      segs.push({ pts: [p, q], t: lv.outerWall ?? extT, ext: true, openings: checkOpenings(`${tag}, arête ${i}`, len, edges[i] ?? edges[String(i)], pos, () => ang, extT, wallH) });
    }
  });
  for (const w of lv.walls ?? []) {
    const wt = `${tag}, mur « ${w.name} »`;
    if (!w.name) E(`${tag} : un mur intérieur n'a pas de nom.`);
    if (!w.from || !w.to) { E(`${wt} : from/to manquants.`); continue; }
    const t = w.thickness ?? plan.innerWall ?? 0.1;
    if (w.arc) {
      const arc = arcPoints(w.from, w.to, w.arc);
      segs.push({ pts: arc.pts, t, openings: checkOpenings(wt, arc.len, w.openings, arc.pos, arc.ang, t, lh) });
    } else {
      const len = dist(w.from, w.to);
      const ang = Math.atan2(w.to[1] - w.from[1], w.to[0] - w.from[0]);
      const pos = (s) => [w.from[0] + Math.cos(ang) * s, w.from[1] + Math.sin(ang) * s];
      segs.push({ pts: [w.from, w.to], t, openings: checkOpenings(wt, len, w.openings, pos, () => ang, t, lh) });
      if (!pointInPoly(w.from, fp) && !pointInPoly(w.to, fp)) W(`${wt} : entièrement hors du contour ?`);
    }
  }
  const rooms = (lv.rooms ?? []).map((r) => {
    const a = area(r.polygon);
    const c = r.polygon.reduce((s, p) => [s[0] + p[0] / r.polygon.length, s[1] + p[1] / r.polygon.length], [0, 0]);
    const outside = r.polygon.filter((p) => !pointInPoly(p, fp) && !(plan.annexes ?? []).some((an) => p[0] >= an.rect[0] && p[0] <= an.rect[2] && p[1] >= an.rect[1] && p[1] <= an.rect[3]));
    if (outside.length) W(`${tag}, pièce « ${r.name} » : ${outside.length} sommet(s) hors du contour.`);
    return { ...r, area: a, center: c };
  });
  for (const s of lv.stairs ?? []) {
    if (s.type === 'winder') {
      const n = s.outer?.length;
      if (!n || n < 2 || s.inner?.length !== n || s.walkline?.length !== n) E(`${tag} : escalier balancé « ${s.name} » : outer, inner et walkline doivent avoir le même nombre de sommets.`);
    } else if (s.type !== 'spiral' && (!s.from || !s.to)) E(`${tag} : escalier « ${s.name} » sans from/to.`);
  }
  levelsOut.push({ li, lv, fp, segs, rooms, lh });
});
const roofs = Array.isArray(plan.roof) ? plan.roof : [plan.roof ?? { type: 'gable' }];
for (const r of roofs) if (!['gable', 'hip', 'shed', 'flat', 'none'].includes(r.type ?? 'gable')) E(`Toit : type inconnu « ${r.type} » (gable | hip | shed | flat | none).`);
for (const a of plan.annexes ?? []) if (!a.name || !a.rect || a.rect.length !== 4) E('Annexe : `name` et `rect` [x0,y0,x1,y1] obligatoires.');

// ------------------------------------------------------------------ rapport surfaces
let totalComputed = 0;
let totalExpected = 0;
const lines = [];
for (const L of levelsOut) {
  for (const r of L.rooms) {
    if (r.habitable === false) continue;
    totalComputed += r.area;
    if (r.expectedArea) {
      totalExpected += r.expectedArea;
      const delta = ((r.area - r.expectedArea) / r.expectedArea) * 100;
      lines.push(`  ${(L.lv.name ?? `Niveau ${L.li}`).padEnd(16)} ${r.name.padEnd(22)} ${r.area.toFixed(2).padStart(6)} m²  annonce ${r.expectedArea.toFixed(2).padStart(6)} m²  ${delta >= 0 ? '+' : ''}${delta.toFixed(0)} %`);
      if (Math.abs(delta) > 15) W(`Pièce « ${r.name} » : ${r.area.toFixed(1)} m² au lieu de ${r.expectedArea} m² (${delta.toFixed(0)} %) : recaler le polygone ou l'échelle.`);
    } else lines.push(`  ${(L.lv.name ?? `Niveau ${L.li}`).padEnd(16)} ${r.name.padEnd(22)} ${r.area.toFixed(2).padStart(6)} m²`);
  }
}

// ------------------------------------------------------------------ dessin SVG
const underlays = [].concat(plan.underlay ?? []);
const all = levelsOut.flatMap((L) => L.fp);
for (const a of plan.annexes ?? []) all.push([a.rect[0], a.rect[1]], [a.rect[2], a.rect[3]]);
const minX = Math.min(...all.map((p) => p[0])) - 1.5;
const maxX = Math.max(...all.map((p) => p[0])) + 1.5;
const minY = Math.min(...all.map((p) => p[1])) - 1.5;
const maxY = Math.max(...all.map((p) => p[1])) + 1.5;
const S = 50; // px par mètre
const PW = (maxX - minX) * S;
const PH = (maxY - minY) * S + 40;
const X = (x) => ((x - minX) * S).toFixed(1);
const Y = (y) => ((maxY - y) * S + 40).toFixed(1);
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

function imageData(path) {
  const abs = resolve(root, path);
  if (!existsSync(abs)) { W(`Image de calage introuvable : ${path}`); return null; }
  const ext = abs.split('.').pop().toLowerCase();
  return `data:image/${ext === 'jpg' ? 'jpeg' : ext};base64,${readFileSync(abs).toString('base64')}`;
}

const panels = levelsOut.map((L) => {
  const g = [];
  // grille 1 m
  for (let x = Math.ceil(minX); x <= maxX; x++) g.push(`<line x1="${X(x)}" y1="${Y(minY)}" x2="${X(x)}" y2="${Y(maxY)}" class="${x === 0 ? 'axis' : 'grid'}"/>`);
  for (let y = Math.ceil(minY); y <= maxY; y++) g.push(`<line x1="${X(minX)}" y1="${Y(y)}" x2="${X(maxX)}" y2="${Y(y)}" class="${y === 0 ? 'axis' : 'grid'}"/>`);
  const u = underlays.find((x) => (x.level ?? 0) === L.li);
  if (u) {
    const data = imageData(u.image);
    if (data && u.pxPerMeter && u.originPx) {
      const k = S / u.pxPerMeter;
      const tx = X(0) - u.originPx[0] * k;
      const ty = Y(0) - u.originPx[1] * k;
      g.push(`<image href="${data}" transform="translate(${tx} ${ty}) rotate(${u.rotation ?? 0} ${u.originPx[0] * k} ${u.originPx[1] * k}) scale(${k})" opacity="${u.opacity ?? 0.5}"/>`);
    } else if (data) W('underlay : pxPerMeter et originPx sont nécessaires pour caler l’image.');
  }
  for (const a of L.li === ground ? plan.annexes ?? [] : []) {
    const [x0, y0, x1, y1] = a.rect;
    g.push(`<rect x="${X(x0)}" y="${Y(y1)}" width="${(x1 - x0) * S}" height="${(y1 - y0) * S}" class="annex"/><text x="${X((x0 + x1) / 2)}" y="${Y((y0 + y1) / 2)}" class="room">${esc(a.name)}</text>`);
  }
  g.push(`<polygon points="${L.fp.map((p) => `${X(p[0])},${Y(p[1])}`).join(' ')}" class="fp"/>`);
  for (const r of L.rooms) {
    g.push(`<polygon points="${r.polygon.map((p) => `${X(p[0])},${Y(p[1])}`).join(' ')}" class="roomp"/>`);
    const exp = r.expectedArea ? ` / ${r.expectedArea}` : '';
    g.push(`<text x="${X(r.center[0])}" y="${Y(r.center[1])}" class="room">${esc(r.name)}</text><text x="${X(r.center[0])}" y="${+Y(r.center[1]) + 15}" class="area">${r.area.toFixed(1)}${exp} m²</text>`);
  }
  for (const s of L.segs) {
    g.push(`<polyline points="${s.pts.map((p) => `${X(p[0])},${Y(p[1])}`).join(' ')}" class="${s.ext ? 'wext' : 'wint'}" stroke-width="${Math.max(2, s.t * S * (s.ext ? 1 : 1))}"/>`);
    for (const o of s.openings) {
      const dx = Math.cos(o.ang) * o.w / 2; const dy = Math.sin(o.ang) * o.w / 2;
      g.push(`<line x1="${X(o.p[0] - dx)}" y1="${Y(o.p[1] - dy)}" x2="${X(o.p[0] + dx)}" y2="${Y(o.p[1] + dy)}" class="op-${o.type}" stroke-width="${Math.max(3, o.t * S + 2)}"/>`);
    }
  }
  if (L.li === 0 || L.lv.edges) L.segs.filter((s) => s.ext).forEach((s, i) => {
    const m = s.pts[Math.floor(s.pts.length / 2) - (s.pts.length === 2 ? 1 : 0)];
    const n = s.pts.length === 2 ? [(s.pts[0][0] + s.pts[1][0]) / 2, (s.pts[0][1] + s.pts[1][1]) / 2] : m;
    g.push(`<text x="${X(n[0])}" y="${Y(n[1])}" class="edge">${i}</text>`);
  });
  for (const s of L.lv.stairs ?? []) {
    if (s.type === 'spiral') g.push(`<circle cx="${X(s.center[0])}" cy="${Y(s.center[1])}" r="${(s.radius ?? 0.9) * S}" class="stairs"/>`);
    else if (s.type === 'winder') g.push(`<polygon points="${[...s.outer, ...[...s.inner].reverse()].map((p) => `${X(p[0])},${Y(p[1])}`).join(' ')}" class="stairs" stroke-width="2"/><polyline points="${s.walkline.map((p) => `${X(p[0])},${Y(p[1])}`).join(' ')}" fill="none" stroke="#b99468" stroke-dasharray="4 3"/>`);
    else g.push(`<line x1="${X(s.from[0])}" y1="${Y(s.from[1])}" x2="${X(s.to[0])}" y2="${Y(s.to[1])}" class="stairs" stroke-width="${(s.width ?? 0.95) * S}"/>`);
  }
  for (const { model, at, rot } of furniture.filter((f) => f.level === L.li - ground)) {
    const [w, , d] = catalog.get(model).dimensions;
    g.push(`<rect x="${(-w / 2) * S}" y="${(-d / 2) * S}" width="${w * S}" height="${d * S}" transform="translate(${X(at[0])} ${Y(at[1])}) rotate(${-rot})" class="furn"/>`);
  }
  if (L.li === ground && plan.spawn) g.push(`<circle cx="${X(plan.spawn.at[0])}" cy="${Y(plan.spawn.at[1])}" r="7" class="spawn"/>`);
  g.push(`<text x="10" y="26" class="title">${esc(plan.id)} — ${esc(L.lv.name ?? `Niveau ${L.li}`)} (h ${L.lh} m)</text>`);
  g.push(`<line x1="${PW - 70}" y1="24" x2="${PW - 20}" y2="24" class="scale"/><text x="${PW - 70}" y="18" class="fid">1 m</text>`);
  return g.join('\n');
});

const css = `.grid{stroke:#e6e8eb;stroke-width:1}.axis{stroke:#b9c3d0;stroke-width:1.5}.fp{fill:#f7f4ee;stroke:none}.annex{fill:#eef1f4;stroke:#9aa3ad;stroke-dasharray:6 4}
.roomp{fill:rgba(10,132,255,.06);stroke:rgba(10,132,255,.35);stroke-dasharray:4 3}.wext{fill:none;stroke:#2b2d30;stroke-linecap:square}.wint{fill:none;stroke:#6b6f76;stroke-linecap:square}
.op-window{stroke:#38a0ff}.op-door{stroke:#c58a4a}.op-garage{stroke:#b4553a}.stairs{fill:none;stroke:rgba(185,148,104,.55)}.furn{fill:#5e9e5a;fill-opacity:.28;stroke:#3f7a3c}.spawn{fill:#ff375f}
text{font-family:-apple-system,Segoe UI,Helvetica,Arial,sans-serif}.room{font-size:13px;font-weight:600;text-anchor:middle;fill:#1d1d1f}.area{font-size:11px;text-anchor:middle;fill:#555}
.fid{font-size:10px;fill:#555}.edge{font-size:12px;font-weight:700;fill:#ff375f;text-anchor:middle}.title{font-size:16px;font-weight:700}.scale{stroke:#000;stroke-width:3}`;
const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${PW * levelsOut.length}" height="${PH}" viewBox="0 0 ${PW * levelsOut.length} ${PH}"><style>${css}</style><rect width="100%" height="100%" fill="#fff"/>${panels
  .map((p, i) => `<g transform="translate(${i * PW} 0)">${p}<line x1="${PW}" y1="0" x2="${PW}" y2="${PH}" stroke="#ddd"/></g>`).join('')}</svg>`;

// ------------------------------------------------------------------ sorties
if (!quiet) {
  const outDir = resolve(root, 'blender/exports');
  mkdirSync(outDir, { recursive: true });
  const svgPath = resolve(outDir, `${plan.id}.plan.svg`);
  writeFileSync(svgPath, svg);
  try {
    const { default: sharp } = await import('sharp');
    await sharp(Buffer.from(svg)).png().toFile(resolve(outDir, `${plan.id}.plan.png`));
  } catch (e) {
    W(`PNG non généré (${e.message}) : ouvrez le SVG.`);
  }
  console.log(`\n${planPath}`);
  console.log('  Surfaces habitables (polygones `rooms`) :');
  lines.forEach((l) => console.log(l));
  console.log(`  Total : ${totalComputed.toFixed(1)} m²${totalExpected ? ` (annonce : ${totalExpected.toFixed(1)} m² pour les pièces renseignées)` : ''}`);
  console.log(`  Aperçu : blender/exports/${plan.id}.plan.svg (+ .png)  — numéros rouges = index des arêtes (clés de "edges")`);
}
warnings.forEach((w) => !quiet && console.log('  ⚠ ', w));
errors.forEach((e) => console.log('  ✖ ', e));
if (!quiet) console.log(errors.length ? `\n${errors.length} erreur(s).` : '\n✔ Fiche cohérente.');
process.exit(errors.length ? 1 : 0);
void dirname;
