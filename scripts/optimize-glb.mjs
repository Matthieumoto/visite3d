#!/usr/bin/env node
/**
 * Compresse un .glb SANS toucher à la hiérarchie ni aux noms (le viewer en dépend : pas de flatten / join / prune) :
 *   - géométrie Draco ;
 *   - images WebP, lues par tous les navigateurs sans décodeur à charger : couleur à la taille demandée, relief aux trois quarts,
 *     autres cartes à la moitié.
 * Usage : npm run optimize:glb -- entree.glb [sortie.glb] [--max 2048]
 */
import { statSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { draco, textureCompress } from '@gltf-transform/functions';
import draco3d from 'draco3dgltf';
import sharp from 'sharp';

const args = process.argv.slice(2);
const files = args.filter((a, i) => !a.startsWith('--') && args[i - 1] !== '--max');
const [input, output = input] = files;
const max = args.includes('--max') ? Number(args[args.indexOf('--max') + 1]) : 2048;

/** Taille (part du maximum) et qualité des images, selon leur rôle. La première règle qui convient l'emporte. */
const IMAGES = [
  { slots: /baseColor|emissive/i, share: 1, quality: 76 },
  { slots: /normal/i, share: 0.75, quality: 80 },
  { slots: /^(?!.*(baseColor|emissive|normal)).*$/i, share: 0.5, quality: 80 },
];

export async function optimize(inPath, outPath, { maxSize = 2048 } = {}) {
  const io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ 'draco3d.encoder': await draco3d.createEncoderModule(), 'draco3d.decoder': await draco3d.createDecoderModule() });
  const doc = await io.read(inPath);
  const images = IMAGES.map(({ slots, share, quality }) =>
    textureCompress({ encoder: sharp, targetFormat: 'webp', slots, resize: [maxSize * share, maxSize * share], quality, effort: 6 }));
  await doc.transform(...images, draco());
  await io.write(outPath, doc);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  if (!input) {
    console.error('Usage : optimize-glb.mjs <entree.glb> [sortie.glb] [--max 2048]');
    process.exit(2);
  }
  const before = statSync(input).size;
  await optimize(input, output, { maxSize: max });
  console.log(`Optimisé : ${(before / 1024).toFixed(0)} Ko -> ${(statSync(output).size / 1024).toFixed(0)} Ko (${output})`);
}
