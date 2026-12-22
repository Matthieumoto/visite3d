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

const root = resolve(import.meta.dirname, '..');
const COLS = 20;
const FLAT = 1e-4;

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await draco3d.createDecoderModule() });

/** Triangles du modèle dans le repère du site : tourné, centré, posé au sol et mis aux cotes du catalogue. */
async function trianglesOf({ file, fileRotation = 0, dimensions }) {
  const document = await io.read(resolve(root, 'public/models/furniture', file));
  const points = [];
  const turn = (fileRotation * Math.PI) / 180, cos = Math.cos(turn), sin = Math.sin(turn);
  for (const node of document.getRoot().listNodes()) {
    const m = node.getWorldMatrix();
    for (const primitive of node.getMesh()?.listPrimitives() ?? []) {
      const position = primitive.getAttribute('POSITION'), indices = primitive.getIndices();
      const count = indices ? indices.getCount() : position.getCount();
      const p = [0, 0, 0];
      for (let i = 0; i < count; i++) {
        position.getElement(indices ? indices.getScalar(i) : i, p);
        const [x, y, z] = [0, 1, 2].map((r) => m[r] * p[0] + m[4 + r] * p[1] + m[8 + r] * p[2] + m[12 + r]);
        points.push(x * cos + z * sin, y, z * cos - x * sin);
      }
    }
  }
  const low = [Infinity, Infinity, Infinity], high = [-Infinity, -Infinity, -Infinity];
  points.forEach((v, i) => { low[i % 3] = Math.min(low[i % 3], v); high[i % 3] = Math.max(high[i % 3], v); });
  const scale = dimensions.map((wanted, i) => (high[i] - low[i] > FLAT ? wanted / (high[i] - low[i]) : 1));
  const origin = [(low[0] + high[0]) / 2, low[1], (low[2] + high[2]) / 2];
  return Float32Array.from(points, (v, i) => (v - origin[i % 3]) * scale[i % 3]);
}

const { items } = JSON.parse(readFileSync(resolve(root, 'public/data/furniture.json'), 'utf8'));
const standing = items.filter((i) => i.file && !i.hidden && (i.mount ?? 'floor') === 'floor').sort((a, b) => a.id.localeCompare(b.id));
const rows = Math.ceil(standing.length / COLS), width = COLS * SHADE_PX;
const atlas = Buffer.alloc(width * rows * SHADE_PX);
for (const [n, item] of standing.entries()) {
  const { pixels } = shadeOf(await trianglesOf(item), item.dimensions);
  const left = (n % COLS) * SHADE_PX, top = Math.floor(n / COLS) * SHADE_PX;
  for (let y = 0; y < SHADE_PX; y++) atlas.set(pixels.subarray(y * SHADE_PX, (y + 1) * SHADE_PX), (top + y) * width + left);
}
const image = resolve(root, 'public/models/furniture/ombres.webp');
const { size } = await sharp(atlas, { raw: { width, height: rows * SHADE_PX, channels: 1 } }).webp({ quality: 82 }).toFile(image);
writeFileSync(resolve(root, 'public/data/shades.json'), `${JSON.stringify({ cols: COLS, rows, margin: MARGIN, ids: standing.map((i) => i.id) })}\n`);
console.log(`${standing.length} ombres, ${width} × ${rows * SHADE_PX} px, ${(size / 1024).toFixed(0)} Ko.`);
