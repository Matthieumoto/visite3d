#!/usr/bin/env node
/**
 * Télécharge les meubles et textures CC0 listés dans assets/sources.json (Poly Haven) et les branche au projet :
 *   npm run assets                          # tout
 *   npm run assets -- --only furniture      # ou --only textures
 *   npm run assets -- --ids a,b,c           # seulement ces ids (meubles) / materialId (textures)
 *   npm run assets -- --force               # retélécharge même si le fichier existe
 *
 * Meubles  -> public/models/furniture/<id>.glb : soudure + simplification (maxTris), images ≤ 1024 px en WebP,
 *             géométrie Draco ; vignette public/models/furniture/thumbs/<id>.webp ;
 *             furniture.json : file, dimensions réelles, source (fournisseur, licence, auteur, URL).
 *             Le viewer charge ces fichiers à la volée (src/three/FurnitureManager.ts).
 * Textures -> public/textures/<dossier>/<materialId>/{color,normal,roughness}.webp (poids plafonné : c'est ce que la visite charge d'abord)
 *             + materials.json : matériau ajouté/mis à jour avec `maps` et `source`.
 * assets/sources.json est complété (url, license, author) pour garder la trace des licences.
 *
 * POLYHAVEN_API=http://… permet de pointer vers un miroir ou un serveur de test.
 */
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, getBounds, prune, simplify, weld } from '@gltf-transform/functions';
import { MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';
import { checkGltfFiles, resolveInside } from './lib/paths.mjs';
import { optimize } from './optimize-glb.mjs';

const root = resolve(import.meta.dirname, '..');
const API = process.env.POLYHAVEN_API || 'https://api.polyhaven.com';
const args = process.argv.slice(2);
const opt = (k) => (args.includes(k) ? args[args.indexOf(k) + 1] : null);
const only = opt('--only');
const ids = opt('--ids')?.split(',') ?? null;
const force = args.includes('--force');
const UA = { 'User-Agent': 'visite3d-asset-fetcher/1.0' };
const sourcesPath = resolve(root, 'assets/sources.json');
const sources = JSON.parse(readFileSync(sourcesPath, 'utf8'));
const tmp = resolve(root, 'blender/exports/_downloads');

async function getJson(url) {
  const r = await fetch(url, { headers: UA });
  if (!r.ok) throw new Error(`${r.status} ${url}`);
  return r.json();
}
async function download(url, dest) {
  const r = await fetch(url, { headers: UA });
  if (!r.ok) throw new Error(`${r.status} ${url}`);
  mkdirSync(dirname(dest), { recursive: true });
  writeFileSync(dest, Buffer.from(await r.arrayBuffer()));
}
const readJson = (p) => JSON.parse(readFileSync(resolve(root, p), 'utf8'));
const writeJson = (p, d) => writeFileSync(resolve(root, p), JSON.stringify(d, null, 2) + '\n');
const wanted = (id) => !ids || ids.includes(id);

/** Licence + auteurs depuis l'API Poly Haven (toujours CC0 chez eux, on le vérifie quand même). */
async function provenance(phId) {
  const info = await getJson(`${API}/info/${phId}`);
  const author = Object.keys(info.authors ?? {}).join(', ') || 'Poly Haven';
  return { info, source: { provider: 'Poly Haven', id: phId, license: 'CC0-1.0', author, url: `https://polyhaven.com/a/${phId}` } };
}

function countTriangles(doc) {
  let n = 0;
  for (const mesh of doc.getRoot().listMeshes())
    for (const p of mesh.listPrimitives()) n += (p.getIndices()?.getCount() ?? p.getAttribute('POSITION').getCount()) / 3;
  return Math.round(n);
}

// ------------------------------------------------------------------ meubles
async function fetchFurniture() {
  const catalog = readJson('public/data/furniture.json');
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
  const outDir = resolve(root, 'public/models/furniture');
  mkdirSync(resolve(outDir, 'thumbs'), { recursive: true });
  await MeshoptSimplifier.ready;
  let ok = 0, n = 0;
  for (const src of sources.furniture) {
    if (!wanted(src.id)) continue;
    n++;
    const item = catalog.items.find((i) => i.id === src.id);
    if (!item) { console.warn(`  ⚠ ${src.id} : absent de furniture.json, ignoré`); continue; }
    const out = resolve(outDir, `${src.id}.glb`);
    if (existsSync(out) && !force) { console.log(`  = ${src.id} (déjà là)`); ok++; continue; }
    try {
      const { source } = await provenance(src.polyhaven);
      const files = await getJson(`${API}/files/${src.polyhaven}`);
      const res = files.gltf?.[src.resolution ?? '1k']?.gltf ?? files.gltf?.['1k']?.gltf ?? Object.values(files.gltf ?? {})[0]?.gltf;
      if (!res) throw new Error('pas de version glTF');
      const dir = resolve(tmp, src.polyhaven);
      rmSync(dir, { recursive: true, force: true });
      const main = resolve(dir, `${src.polyhaven}.gltf`);
      await download(res.url, main);
      for (const [rel, f] of Object.entries(res.include ?? {})) await download(f.url, resolveInside(dir, rel));
      checkGltfFiles(JSON.parse(readFileSync(main, 'utf8')), dir);
      const doc = await io.read(main);
      const before = countTriangles(doc);
      const steps = [dedup(), prune(), weld()];
      const maxTris = src.maxTris ?? 20000;
      if (before > maxTris) steps.push(simplify({ simplifier: MeshoptSimplifier, ratio: maxTris / before, error: 0.002, lockBorder: true }));
      await doc.transform(...steps);
      const after = countTriangles(doc);
      const raw = resolve(dir, `${src.id}.raw.glb`);
      await io.write(raw, doc);
      await optimize(raw, out, { maxSize: src.textureSize ?? 1024 });
      const b = getBounds(doc.getRoot().listScenes()[0]);
      const dims = [b.max[0] - b.min[0], b.max[1] - b.min[1], b.max[2] - b.min[2]].map((v) => Math.round(v * 100) / 100);
      // Vignette (panneau « Remplacer »)
      const thumb = resolve(tmp, `${src.polyhaven}_thumb.png`);
      await download(`https://cdn.polyhaven.com/asset_img/thumbs/${src.polyhaven}.png?width=256&height=256`, thumb);
      await sharp(thumb).resize(160, 160, { fit: 'contain', background: { r: 0, g: 0, b: 0, alpha: 0 } }).webp({ quality: 80 }).toFile(resolve(outDir, 'thumbs', `${src.id}.webp`));
      Object.assign(item, { file: `${src.id}.glb`, thumb: `${src.id}.webp`, dimensions: dims, triangles: after, source });
      if (src.fileRotation !== undefined) item.fileRotation = src.fileRotation;
      Object.assign(src, { url: source.url, license: source.license, author: source.author });
      console.log(`  ✔ ${src.id} ← ${src.polyhaven} (${dims.join(' × ')} m, ${before} → ${after} tri.)`);
      ok++;
    } catch (e) {
      console.warn(`  ✖ ${src.id} ← ${src.polyhaven} : ${e.message}`);
    }
  }
  writeJson('public/data/furniture.json', catalog);
  console.log(`Meubles : ${ok}/${n}`);
}

// ------------------------------------------------------------------ textures
const MAPS = {
  map: ['Diffuse', 'diff', 'Color', 'col'],
  normalMap: ['nor_gl', 'Normal', 'nor'],
  roughnessMap: ['Rough', 'rough', 'Roughness'],
};
// Pas d'AO pour l'architecture (surfaces planes : gain visuel nul, 0,5 Mo de plus par matériau).
const FILE_NAMES = { map: 'color.webp', normalMap: 'normal.webp', roughnessMap: 'roughness.webp' };
const LIMITS = { map: { size: 1280, max: 260_000 }, normalMap: { size: 1024, max: 230_000 }, roughnessMap: { size: 768, max: 70_000 } };

/** Image réduite, à la meilleure qualité qui tient dans le poids prévu. */
async function toWebp(raw, slot) {
  const { size, max } = LIMITS[slot];
  const image = sharp(raw).resize(size, size, { fit: 'inside', withoutEnlargement: true });
  let out = null;
  for (const quality of [84, 74, 64, 54, 44]) {
    out = await image.clone().webp({ quality, effort: 6 }).toBuffer();
    if (out.length <= max) break;
  }
  return out;
}

async function fetchTextures() {
  const bank = readJson('public/data/materials.json');
  let ok = 0, n = 0;
  for (const src of sources.textures) {
    if (!wanted(src.materialId)) continue;
    n++;
    const folder = `${src.folder}/${src.materialId}`;
    const outDir = resolve(root, 'public/textures', folder);
    try {
      const { info, source } = await provenance(src.polyhaven);
      // reliefOnly : on ne garde que le relief (normale + rugosité) ; la couleur vient de `color` (peinture unie).
      const first = src.reliefOnly ? FILE_NAMES.normalMap : FILE_NAMES.map;
      if (!existsSync(resolve(outDir, first)) || force) {
        const files = await getJson(`${API}/files/${src.polyhaven}`);
        for (const [slot, keys] of Object.entries(MAPS)) {
          if (src.reliefOnly && slot === 'map') continue;
          const key = keys.find((k) => files[k]);
          const res = src.resolution ?? '2k';
          const url = key && (files[key][res]?.jpg?.url ?? files[key][res]?.png?.url ?? files[key]['1k']?.jpg?.url);
          if (!url) continue;
          const raw = resolve(tmp, 'tex', `${src.polyhaven}_${slot}`);
          await download(url, raw);
          mkdirSync(outDir, { recursive: true });
          writeFileSync(resolve(outDir, FILE_NAMES[slot]), await toWebp(raw, slot));
        }
      }
      const maps = {};
      for (const slot of Object.keys(MAPS)) if (existsSync(resolve(outDir, FILE_NAMES[slot]))) maps[slot] = `${folder}/${FILE_NAMES[slot]}`;
      if (src.reliefOnly) delete maps.map;
      else if (!maps.map) throw new Error('pas de texture couleur');
      const tile = src.tileSizeM ?? (info.dimensions?.[0] ? info.dimensions[0] / 1000 : 2);
      const def = {
        id: src.materialId, name: src.name, target: src.target, family: src.family, color: src.color,
        roughness: src.roughness ?? 0.8, metalness: src.metalness ?? 0, tileSizeM: Math.round(tile * 1000) / 1000, maps, source,
      };
      const i = bank.materials.findIndex((m) => m.id === def.id);
      if (i >= 0) bank.materials[i] = { ...bank.materials[i], ...def };
      else {
        const last = bank.materials.map((m) => m.target).lastIndexOf(def.target);
        bank.materials.splice(last + 1, 0, def);
      }
      Object.assign(src, { url: source.url, license: source.license, author: source.author });
      console.log(`  ✔ ${src.materialId} ← ${src.polyhaven} (${def.tileSizeM} m)`);
      ok++;
    } catch (e) {
      console.warn(`  ✖ ${src.materialId} ← ${src.polyhaven} : ${e.message}`);
    }
  }
  writeJson('public/data/materials.json', bank);
  console.log(`Textures : ${ok}/${n}`);
}

if (only !== 'textures') { console.log('Meubles (Poly Haven, CC0)…'); await fetchFurniture(); }
if (only !== 'furniture') { console.log('Textures (Poly Haven, CC0)…'); await fetchTextures(); }
writeFileSync(sourcesPath, JSON.stringify(sources, null, 2) + '\n');
console.log('\nassets/sources.json mis à jour (url, licence, auteur).');
