#!/usr/bin/env node
/**
 * Télécharge les meubles et textures CC0 listés dans assets/sources.json (Poly Haven) et les branche au projet :
 *   npm run assets                       # tout
 *   npm run assets -- --only furniture   # ou --only textures
 *   npm run assets -- --force            # retélécharge même si le fichier existe
 *
 * Meubles  -> public/models/furniture/<id>.glb (textures JPEG ≤ 1024 px, pas de Draco : Blender doit pouvoir les importer)
 *             + furniture.json : file, dimensions réelles, source/licence.
 *             `npm run house` les importe ensuite automatiquement à la place des meubles factices.
 * Textures -> public/textures/<dossier>/<materialId>/{color,normal,roughness,ao}.jpg
 *             + materials.json : matériau ajouté/mis à jour avec `maps` (taille réelle via l'API).
 *
 * À lancer sur un poste avec accès à api.polyhaven.com / dl.polyhaven.org (bloqués dans la sandbox de dev).
 * POLYHAVEN_API=http://… permet de pointer vers un miroir ou un serveur de test.
 */
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, getBounds, prune, textureCompress } from '@gltf-transform/functions';
import sharp from 'sharp';

const root = resolve(import.meta.dirname, '..');
const API = process.env.POLYHAVEN_API || 'https://api.polyhaven.com';
const args = process.argv.slice(2);
const only = args.includes('--only') ? args[args.indexOf('--only') + 1] : null;
const force = args.includes('--force');
const UA = { 'User-Agent': 'visite3d-asset-fetcher/1.0' };
const sources = JSON.parse(readFileSync(resolve(root, 'assets/sources.json'), 'utf8'));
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

// ------------------------------------------------------------------ meubles
async function fetchFurniture() {
  const catalog = readJson('public/data/furniture.json');
  const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
  mkdirSync(resolve(root, 'public/models/furniture'), { recursive: true });
  let ok = 0;
  for (const src of sources.furniture) {
    const item = catalog.items.find((i) => i.id === src.id);
    if (!item) { console.warn(`  ⚠ ${src.id} : absent de furniture.json, ignoré`); continue; }
    const out = resolve(root, `public/models/furniture/${src.id}.glb`);
    if (existsSync(out) && !force) { console.log(`  = ${src.id} (déjà là)`); ok++; continue; }
    try {
      const files = await getJson(`${API}/files/${src.polyhaven}`);
      const res = files.gltf?.[src.resolution ?? '1k']?.gltf ?? files.gltf?.['1k']?.gltf ?? Object.values(files.gltf ?? {})[0]?.gltf;
      if (!res) throw new Error('pas de version glTF');
      const dir = resolve(tmp, src.polyhaven);
      rmSync(dir, { recursive: true, force: true });
      const main = resolve(dir, `${src.polyhaven}.gltf`);
      await download(res.url, main);
      for (const [rel, f] of Object.entries(res.include ?? {})) await download(f.url, resolve(dir, rel));
      const doc = await io.read(main);
      await doc.transform(
        dedup(),
        prune(),
        textureCompress({ encoder: sharp, targetFormat: 'jpeg', resize: [src.textureSize ?? 1024, src.textureSize ?? 1024], quality: 82 }),
      );
      await io.write(out, doc);
      const b = getBounds(doc.getRoot().listScenes()[0]);
      const dims = [b.max[0] - b.min[0], b.max[1] - b.min[1], b.max[2] - b.min[2]].map((v) => Math.round(v * 100) / 100);
      Object.assign(item, {
        file: `${src.id}.glb`,
        dimensions: dims,
        source: { provider: 'Poly Haven', id: src.polyhaven, license: 'CC0', url: `https://polyhaven.com/a/${src.polyhaven}` },
      });
      if (src.fileRotation !== undefined) item.fileRotation = src.fileRotation;
      if (src.tintMaterials) item.tintMaterials = src.tintMaterials;
      console.log(`  ✔ ${src.id} ← ${src.polyhaven} (${dims.join(' × ')} m)`);
      ok++;
    } catch (e) {
      console.warn(`  ✖ ${src.id} ← ${src.polyhaven} : ${e.message}`);
    }
  }
  writeJson('public/data/furniture.json', catalog);
  console.log(`Meubles : ${ok}/${sources.furniture.length}`);
}

// ------------------------------------------------------------------ textures
const MAPS = {
  map: ['Diffuse', 'diff', 'Color', 'col'],
  normalMap: ['nor_gl', 'Normal', 'nor'],
  roughnessMap: ['Rough', 'rough', 'Roughness'],
  aoMap: ['AO', 'ao'],
};
const FILE_NAMES = { map: 'color.jpg', normalMap: 'normal.jpg', roughnessMap: 'roughness.jpg', aoMap: 'ao.jpg' };

async function fetchTextures() {
  const bank = readJson('public/data/materials.json');
  let ok = 0;
  for (const src of sources.textures) {
    const folder = `${src.folder}/${src.materialId}`;
    const outDir = resolve(root, 'public/textures', folder);
    try {
      const maps = {};
      if (!existsSync(resolve(outDir, 'color.jpg')) || force) {
        const files = await getJson(`${API}/files/${src.polyhaven}`);
        for (const [slot, keys] of Object.entries(MAPS)) {
          const key = keys.find((k) => files[k]);
          const url = key && (files[key][src.resolution ?? '1k']?.jpg?.url ?? files[key]['1k']?.png?.url);
          if (!url) continue;
          const raw = resolve(tmp, 'tex', `${src.polyhaven}_${slot}`);
          await download(url, raw);
          mkdirSync(outDir, { recursive: true });
          await sharp(raw).resize(1024, 1024, { fit: 'inside' }).jpeg({ quality: slot === 'map' ? 82 : 78, mozjpeg: true }).toFile(resolve(outDir, FILE_NAMES[slot]));
        }
      }
      for (const slot of Object.keys(MAPS)) if (existsSync(resolve(outDir, FILE_NAMES[slot]))) maps[slot] = `${folder}/${FILE_NAMES[slot]}`;
      if (!maps.map) throw new Error('pas de texture couleur');
      let tile = src.tileSizeM;
      if (!tile) {
        try {
          const info = await getJson(`${API}/info/${src.polyhaven}`);
          if (info.dimensions?.[0]) tile = info.dimensions[0] / 1000;
        } catch { /* valeur par défaut */ }
      }
      const def = {
        id: src.materialId, name: src.name, target: src.target, family: src.family, color: src.color,
        roughness: src.roughness ?? 0.8, metalness: src.metalness ?? 0, tileSizeM: tile ?? 2, maps,
        source: { provider: 'Poly Haven', id: src.polyhaven, license: 'CC0', url: `https://polyhaven.com/a/${src.polyhaven}` },
      };
      const i = bank.materials.findIndex((m) => m.id === def.id);
      if (i >= 0) bank.materials[i] = { ...bank.materials[i], ...def };
      else {
        const last = bank.materials.map((m) => m.target).lastIndexOf(def.target);
        bank.materials.splice(last + 1, 0, def);
      }
      console.log(`  ✔ ${src.materialId} ← ${src.polyhaven} (${def.tileSizeM} m)`);
      ok++;
    } catch (e) {
      console.warn(`  ✖ ${src.materialId} ← ${src.polyhaven} : ${e.message}`);
    }
  }
  writeJson('public/data/materials.json', bank);
  console.log(`Textures : ${ok}/${sources.textures.length}`);
}

if (only !== 'textures') { console.log('Meubles (Poly Haven, CC0)…'); await fetchFurniture(); }
if (only !== 'furniture') { console.log('Textures (Poly Haven, CC0)…'); await fetchTextures(); }
console.log('\nEnsuite : npm run house -- blender/plans/<id>.json  (les meubles réels remplacent les factices)');
