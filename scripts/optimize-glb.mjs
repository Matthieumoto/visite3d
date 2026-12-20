#!/usr/bin/env node
/**
 * Compresse un .glb SANS toucher à la hiérarchie ni aux noms (le viewer en dépend : pas de flatten / join / prune) :
 *   - géométrie Draco ;
 *   - textures KTX2 (Basis) : couleur en ETC1S sRGB, normales en UASTC, autres cartes en ETC1S linéaire,
 *     redimensionnées à 2048 px au plus avant encodage.
 * Usage : npm run optimize:glb -- entree.glb [sortie.glb] [--max 2048] [--no-ktx2]
 * Pas de binaire système : encodeur Basis en WASM (ktx2-encoder, MIT) et Draco (draco3dgltf).
 */
import { statSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { draco, textureCompress } from '@gltf-transform/functions';
import draco3d from 'draco3dgltf';
import sharp from 'sharp';
import { ktx2 } from 'ktx2-encoder/gltf-transform';

const args = process.argv.slice(2);
const files = args.filter((a, i) => !a.startsWith('--') && args[i - 1] !== '--max');
const [input, output = input] = files;
const max = args.includes('--max') ? Number(args[args.indexOf('--max') + 1]) : 2048;
const useKtx2 = !args.includes('--no-ktx2');

export const imageDecoder = async (buffer) => {
  const { data, info } = await sharp(buffer).ensureAlpha().raw().toBuffer({ resolveWithObject: true });
  return { data: new Uint8Array(data), width: info.width, height: info.height };
};

/** Étapes KTX2 réutilisables (aussi par fetch-assets). */
export function ktx2Steps() {
  const common = { generateMipmap: true, imageDecoder, needSupercompression: true };
  return [
    ktx2({ ...common, slots: /baseColor|emissive/, isUASTC: false, qualityLevel: 160, isSetKTX2SRGBTransferFunc: true }),
    ktx2({ ...common, slots: /normal/, isUASTC: true, enableRDO: true, rdoQualityLevel: 2, isNormalMap: true, isSetKTX2SRGBTransferFunc: false }),
    ktx2({ ...common, isUASTC: false, qualityLevel: 160, isSetKTX2SRGBTransferFunc: false }),
  ];
}

export async function optimize(inPath, outPath, { maxSize = 2048, withKtx2 = true } = {}) {
  const io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ 'draco3d.encoder': await draco3d.createEncoderModule(), 'draco3d.decoder': await draco3d.createDecoderModule() });
  const doc = await io.read(inPath);
  const steps = [];
  if (doc.getRoot().listTextures().some((t) => t.getMimeType() !== 'image/ktx2')) {
    steps.push(textureCompress({ encoder: sharp, resize: [maxSize, maxSize] }));
    if (withKtx2) steps.push(...ktx2Steps());
  }
  steps.push(draco());
  await doc.transform(...steps);
  await io.write(outPath, doc);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  if (!input) {
    console.error('Usage : optimize-glb.mjs <entree.glb> [sortie.glb] [--max 2048] [--no-ktx2]');
    process.exit(2);
  }
  const before = statSync(input).size;
  await optimize(input, output, { maxSize: max, withKtx2: useKtx2 });
  console.log(`Optimisé : ${(before / 1024).toFixed(0)} Ko -> ${(statSync(output).size / 1024).toFixed(0)} Ko (${output})`);
}
