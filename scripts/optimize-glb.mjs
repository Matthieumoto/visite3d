#!/usr/bin/env node
/**
 * Compresse un .glb (Draco + textures WebP) SANS toucher à la hiérarchie ni aux noms
 * (le viewer en dépend : pas de flatten / join / prune).
 * Usage : npm run optimize:glb -- entree.glb [sortie.glb]   (sans sortie : remplace l'entrée)
 */
import { spawnSync } from 'node:child_process';
import { renameSync, statSync } from 'node:fs';

const [input, output = input] = process.argv.slice(2);
if (!input) {
  console.error('Usage : optimize-glb.mjs <entree.glb> [sortie.glb]');
  process.exit(2);
}
const tmp = `${output}.tmp.glb`;
const r = spawnSync(
  'npx',
  ['gltf-transform', 'optimize', input, tmp, '--compress', 'draco', '--texture-compress', 'webp', '--texture-size', '2048',
    '--flatten', 'false', '--join', 'false', '--instance', 'false', '--palette', 'false', '--prune', 'false', '--simplify', 'false'],
  { stdio: 'inherit' },
);
if (r.status !== 0) process.exit(r.status ?? 1);
renameSync(tmp, output);
console.log(`Optimisé : ${(statSync(input).size / 1024).toFixed(0)} Ko -> ${(statSync(output).size / 1024).toFixed(0)} Ko (${output})`);
