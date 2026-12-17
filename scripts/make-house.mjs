#!/usr/bin/env node
/**
 * Fiche plan (JSON) -> public/models/<id>.glb optimisé et validé, en une commande :
 *   npm run house -- blender/plans/ma-maison.json
 *
 * Blender : variable BLENDER (chemin de l'exécutable), sinon `blender` dans le PATH,
 * sinon le module Python `bpy` (pip install bpy, Python 3.13).
 */
import { spawnSync } from 'node:child_process';
import { mkdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const planPath = process.argv[2];
if (!planPath) {
  console.error('Usage : npm run house -- blender/plans/<maison>.json');
  process.exit(2);
}
const root = resolve(import.meta.dirname, '..');
const id = JSON.parse(readFileSync(planPath, 'utf8')).id;
if (!id) throw new Error('Le plan doit avoir un champ "id".');
mkdirSync(resolve(root, 'blender/exports'), { recursive: true });
const raw = resolve(root, `blender/exports/${id}.raw.glb`);
const out = resolve(root, `public/models/${id}.glb`);
const script = resolve(root, 'blender/plan_to_house.py');

const run = (cmd, args) => spawnSync(cmd, args, { stdio: 'inherit' });
const has = (cmd, args = ['--version']) => spawnSync(cmd, args, { stdio: 'ignore' }).status === 0;

let status;
const blender = process.env.BLENDER || 'blender';
if (has(blender)) {
  console.log(`> Blender : ${blender}`);
  status = run(blender, ['-b', '-P', script, '--', planPath, raw, '--no-draco']).status;
} else if (spawnSync('python3', ['-c', 'import bpy'], { stdio: 'ignore' }).status === 0) {
  console.log('> Module Python bpy');
  status = run('python3', ['-W', 'ignore', script, planPath, raw, '--no-draco']).status;
} else {
  console.error('Blender introuvable : installez Blender (https://www.blender.org), définissez BLENDER=/chemin/vers/blender ou `pip install bpy`.');
  process.exit(1);
}
if (status !== 0) process.exit(status ?? 1);

if (run('node', [resolve(root, 'scripts/optimize-glb.mjs'), raw, out]).status !== 0) process.exit(1);
process.exit(run('node', [resolve(root, 'scripts/validate-glb.mjs'), out]).status ?? 1);
