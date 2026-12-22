#!/usr/bin/env node
/**
 * Lumière intérieure précalculée d'une maison (ciel par les fenêtres, plafonniers le soir) :
 *   npm run light -- <id> [--samples=768]        -> public/data/light/<id>.bin
 *
 * À relancer quand un mur, une fenêtre ou une porte change (`npm run house` le fait tout seul). Les meubles et les
 * couleurs n'en dépendent pas. Sans ce fichier, le site marche avec un éclairage uniforme.
 */
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { NO_BLENDER, findBlender } from './lib/blender.mjs';

const args = process.argv.slice(2);
const id = args.find((a) => !a.startsWith('--'));
if (!id || !/^[\w-]+$/.test(id)) {
  console.error('Usage : npm run light -- <id de la maison> [--samples=768]');
  process.exit(2);
}
const samples = args.find((a) => a.startsWith('--samples='))?.split('=')[1] ?? '768';
const root = resolve(import.meta.dirname, '..');
const plan = resolve(root, `public/data/plans/${id}.json`);
const raw = resolve(root, `blender/exports/${id}.raw.glb`);
for (const [file, how] of [[plan, 'npm run plan:export'], [raw, 'npm run house']])
  if (!existsSync(file)) {
    console.error(`Il manque ${file} : lancez d'abord « ${how} -- blender/plans/${id}.json ».`);
    process.exit(1);
  }
const blender = findBlender();
if (!blender) {
  console.error(NO_BLENDER);
  process.exit(1);
}

const out = resolve(root, `public/data/light/${id}.bin`);
console.log(`Calcul de la lumière de ${id} (1 à 3 minutes)…`);
const run = spawnSync(
  blender,
  ['-b', '--factory-startup', '--python-exit-code', '1', '-P', resolve(root, 'blender/bake_light.py'), '--', plan, raw, out, '--samples', samples],
  { encoding: 'utf8', maxBuffer: 1 << 28 },
);
if (run.status !== 0) {
  console.error(run.error?.message ?? `${run.stdout}\n${run.stderr}`);
  process.exit(run.status ?? 1);
}
console.log(run.stdout.split('\n').filter((l) => l.startsWith('[bake_light]')).join('\n'));
