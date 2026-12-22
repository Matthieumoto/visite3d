#!/usr/bin/env node
/**
 * Fiche plan (JSON) -> maison prête à publier, en UNE commande :
 *   npm run house -- blender/plans/ma-maison.json [--no-preview] [--no-light] [--blend]
 *
 * Étapes : vérification de la fiche (plan-check) -> Blender (plan_to_house.py) -> Draco/WebP (gltf-transform)
 *          -> validation des noms -> vignette JPEG (public/models/thumbs/<id>.jpg)
 *          -> plan léger du site -> surfaces/volumes recopiés dans public/data/properties.json (bien dont model = "<id>.glb")
 *          -> lumière intérieure (scripts/bake-light.mjs, 1 à 3 min : --no-light pour les essais).
 *
 * Blender : variable BLENDER (chemin de l'exécutable), application macOS, `blender` dans le PATH,
 * sinon le module Python `bpy` (pip install bpy, Python 3.13 ; sans calcul de lumière).
 */
import { spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { NO_BLENDER, findBlender } from './lib/blender.mjs';

const args = process.argv.slice(2);
const planPath = args.find((a) => !a.startsWith('--'));
if (!planPath) {
  console.error('Usage : npm run house -- blender/plans/<maison>.json [--no-preview] [--blend]');
  process.exit(2);
}
const preview = !args.includes('--no-preview');
const root = resolve(import.meta.dirname, '..');
const plan = JSON.parse(readFileSync(planPath, 'utf8'));
const id = plan.id;
if (!id) throw new Error('Le plan doit avoir un champ "id".');
mkdirSync(resolve(root, 'blender/exports'), { recursive: true });
const raw = resolve(root, `blender/exports/${id}.raw.glb`);
const out = resolve(root, `public/models/${id}.glb`);
const script = resolve(root, 'blender/plan_to_house.py');

const run = (cmd, a) => spawnSync(cmd, a, { stdio: 'inherit' });

// 0. Vérification rapide de la fiche (erreurs bloquantes uniquement)
if (run('node', [resolve(root, 'scripts/plan-check.mjs'), planPath, '--quiet']).status !== 0) {
  console.error(`\nFiche plan invalide : corrigez les erreurs ci-dessus (aperçu : npm run plan:check -- ${planPath}).`);
  process.exit(1);
}

// 1. Blender
const flags = ['--no-draco', ...(preview ? ['--preview'] : []), ...(args.includes('--blend') ? ['--blend'] : [])];
let status;
const blender = findBlender();
if (blender) {
  console.log(`> Blender : ${blender}`);
  status = run(blender, ['-b', '-P', script, '--', planPath, raw, ...flags]).status;
} else if (spawnSync('python3', ['-c', 'import bpy'], { stdio: 'ignore' }).status === 0) {
  console.log('> Module Python bpy');
  status = run('python3', ['-W', 'ignore', script, planPath, raw, ...flags]).status;
} else {
  console.error(NO_BLENDER);
  process.exit(1);
}
if (status !== 0) process.exit(status ?? 1);

// 2. Compression + 3. validation
if (run('node', [resolve(root, 'scripts/optimize-glb.mjs'), raw, out]).status !== 0) process.exit(1);
if (run('node', [resolve(root, 'scripts/validate-glb.mjs'), out]).status !== 0) process.exit(1);

// 4. Vignette
const png = resolve(root, `blender/exports/${id}.png`);
if (preview && existsSync(png)) {
  const { default: sharp } = await import('sharp');
  mkdirSync(resolve(root, 'public/models/thumbs'), { recursive: true });
  await sharp(png).resize(800).jpeg({ quality: 78, mozjpeg: true }).toFile(resolve(root, `public/models/thumbs/${id}.jpg`));
  console.log(`Vignette : public/models/thumbs/${id}.jpg`);
}

// 5. Plan léger pour le site (pièces, murs, portes) -> public/data/plans/<id>.json
if (run('node', [resolve(root, 'scripts/export-plan.mjs'), planPath]).status !== 0) process.exit(1);

// 6. Surfaces / volumes -> properties.json
const levelsFile = resolve(root, `blender/exports/${id}.levels.json`);
const propsFile = resolve(root, 'public/data/properties.json');
if (existsSync(levelsFile)) {
  const props = JSON.parse(readFileSync(propsFile, 'utf8'));
  const p = props.properties.find((x) => x.model === `${id}.glb`);
  if (p) {
    p.levels = JSON.parse(readFileSync(levelsFile, 'utf8'));
    if (preview && (!p.thumbnail || p.thumbnail.startsWith('models/thumbs/'))) p.thumbnail = `models/thumbs/${id}.jpg`;     // une photo choisie à la main reste
    writeFileSync(propsFile, JSON.stringify(props, null, 2) + '\n');
    console.log(`properties.json : niveaux et pièces de « ${p.title} » mis à jour.`);
  } else {
    console.log(`(Aucun bien avec model = "${id}.glb" dans properties.json : ajoutez-le pour le publier.)`);
  }
}

// 7. Lumière intérieure
if (blender && !args.includes('--no-light') && run('node', [resolve(root, 'scripts/bake-light.mjs'), id]).status !== 0) process.exit(1);
