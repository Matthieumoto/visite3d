#!/usr/bin/env node
/**
 * Ombres de contact des meubles, toutes dans une seule image :
 *   npm run shades        -> public/models/furniture/ombres.webp + public/data/shades.json
 *
 * À relancer après avoir ajouté ou modifié un meuble (`npm run furniture`). Sans ces fichiers, les meubles n'ont pas d'ombre au sol.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import draco3d from 'draco3dgltf';
import sharp from 'sharp';
import { MARGIN, SHADE_PX, shadeOf } from './lib/shade.mjs';
import { trianglesOf } from './lib/triangles.mjs';

const root = resolve(import.meta.dirname, '..');
const COLS = 20;

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() });

const { items } = JSON.parse(readFileSync(resolve(root, 'public/data/furniture.json'), 'utf8'));
const standing = items.filter((i) => i.file && !i.hidden && (i.mount ?? 'floor') === 'floor').sort((a, b) => a.id.localeCompare(b.id));
const rows = Math.ceil(standing.length / COLS), width = COLS * SHADE_PX;
const atlas = Buffer.alloc(width * rows * SHADE_PX);
for (const [n, item] of standing.entries()) {
  const document = await io.read(resolve(root, 'public/models/furniture', item.file));
  const { pixels } = shadeOf(trianglesOf(document, item), item.dimensions);
  const left = (n % COLS) * SHADE_PX, top = Math.floor(n / COLS) * SHADE_PX;
  for (let y = 0; y < SHADE_PX; y++) atlas.set(pixels.subarray(y * SHADE_PX, (y + 1) * SHADE_PX), (top + y) * width + left);
}
const image = resolve(root, 'public/models/furniture/ombres.webp');
const { size } = await sharp(atlas, { raw: { width, height: rows * SHADE_PX, channels: 1 } }).webp({ quality: 82 }).toFile(image);
writeFileSync(resolve(root, 'public/data/shades.json'), `${JSON.stringify({ cols: COLS, rows, margin: MARGIN, ids: standing.map((i) => i.id) })}\n`);
console.log(`${standing.length} ombres, ${width} × ${rows * SHADE_PX} px, ${(size / 1024).toFixed(0)} Ko.`);
