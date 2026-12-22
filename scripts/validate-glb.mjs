#!/usr/bin/env node
/**
 * Vérifie qu'un .glb respecte la convention de nommage du projet (docs/CONVENTIONS.md).
 * Usage : npm run validate:glb -- public/models/ma-maison.glb
 * Code de sortie 1 s'il y a au moins une erreur.
 */
import { existsSync, readFileSync, statSync } from 'node:fs';
import { basename, resolve } from 'node:path';

const file = process.argv[2];
if (!file) {
  console.error('Usage : validate-glb.mjs <fichier.glb>');
  process.exit(2);
}

const buf = readFileSync(file);
if (buf.readUInt32LE(0) !== 0x46546c67) {
  console.error('Ce fichier n’est pas un .glb valide.');
  process.exit(2);
}
const jsonLen = buf.readUInt32LE(12);
const gltf = JSON.parse(buf.subarray(20, 20 + jsonLen).toString('utf8'));
const readData = (name) => {
  const path = resolve(import.meta.dirname, '../public/data', name);
  return existsSync(path) ? JSON.parse(readFileSync(path, 'utf8')) : null;
};
const libMaterials = readData('lib-materials.json');
/** Pièces du plan publié, si cette maison en a un (`npm run plan:export`). */
const rooms = readData(`plans/${basename(file, '.glb')}.json`)?.levels.flatMap((l) => l.rooms.map((r) => r.id));

const nodes = gltf.nodes ?? [];
const parentOf = new Map();
nodes.forEach((n, i) => (n.children ?? []).forEach((c) => parentOf.set(c, i)));

const PREFIXES = ['wall_', 'floor_', 'ceiling_', 'roof_', 'door_', 'window_', 'stairs_', 'railing_', 'furniture_', 'terrain_', 'spawn_'];
const kindOf = (name = '') => (/^level_\d+$/i.test(name) ? 'level' : PREFIXES.find((p) => name.toLowerCase().startsWith(p))?.slice(0, -1) ?? 'other');
const resolveKind = (i) => {
  for (let c = i; c !== undefined; c = parentOf.get(c)) {
    const k = kindOf(nodes[c].name);
    if (k !== 'other' && k !== 'level') return k;
  }
  return 'other';
};
const levelOf = (i) => {
  for (let c = i; c !== undefined; c = parentOf.get(c)) {
    const m = /^level_(-?\d+)$/i.exec(nodes[c].name ?? '');
    if (m) return Number(m[1]);
  }
  return null;
};

const errors = [];
const warnings = [];
const counts = {};

const levels = nodes.map((n) => /^level_(-?\d+)$/i.exec(n.name ?? '')?.[1]).filter(Boolean).map(Number).sort((a, b) => a - b);
if (!levels.length) errors.push('Aucun nœud `level_N` : tout objet doit être rangé sous level_0, level_1…');
if (levels.length && !levels.includes(0)) errors.push('Aucun `level_0` : c’est le rez-de-chaussée, le sous-sol est `level_-1`.');
levels.forEach((l, i) => l !== levels[0] + i && errors.push(`Niveaux non contigus : attendu level_${levels[0] + i}, trouvé level_${l}`));

nodes.forEach((n, i) => {
  if (n.mesh === undefined) return;
  const k = resolveKind(i);
  counts[k] = (counts[k] ?? 0) + 1;
  if (k === 'other') warnings.push(`Mesh « ${n.name} » sans préfixe connu (ignoré par le viewer pour les matériaux/étages).`);
  if (k !== 'terrain' && levelOf(i) === null) warnings.push(`Mesh « ${n.name} » hors d’un level_N (ne sera pas masqué avec les étages).`);
  if (k === 'furniture') errors.push(`Meuble « ${n.name} » dans le fichier de la maison : posez-le dans public/data/layouts/<id>.json, il sera modifiable par le visiteur.`);
});

// Une porte sans vantail ne s'ouvre pas ; une fenêtre sans vitre laisse sortir le visiteur.
const childNames = (n) => (n.children ?? []).map((c) => nodes[c].name ?? '');
for (const n of nodes) {
  const parts = childNames(n);
  if (/^door_/i.test(n.name ?? '') && parts.length && !parts.some((p) => /_(leaf|panel)$/i.test(p))) errors.push(`Porte « ${n.name} » sans partie \`_leaf\` (battant) ni \`_panel\` (garage).`);
  if (/^window_/i.test(n.name ?? '') && parts.length && !parts.some((p) => /_glass$/i.test(p))) errors.push(`Fenêtre « ${n.name} » sans partie \`_glass\`.`);
}
for (const { name = '' } of gltf.materials ?? []) {
  const lib = /^lib_(\w+)/.exec(name)?.[1], room = /@(\w+)$/.exec(name)?.[1];
  if (lib && libMaterials && !(lib in (libMaterials.materials ?? libMaterials))) errors.push(`Matière « ${name} » absente de public/data/lib-materials.json.`);
  if (room && rooms && !rooms.includes(room)) warnings.push(`Matière « ${name} » : pièce « ${room} » inconnue du plan publié.`);
}

if (!nodes.some((n) => /^spawn_/i.test(n.name ?? ''))) warnings.push('Pas de `spawn_start` : le point de départ de la visite sera deviné.');
if (!counts.wall) errors.push('Aucun mur (wall_*).');
if (!counts.floor) errors.push('Aucun sol (floor_*).');
if (!counts.roof) warnings.push('Aucun toit (roof_*).');

let triangles = 0;
for (const mesh of gltf.meshes ?? [])
  for (const p of mesh.primitives ?? []) {
    const acc = gltf.accessors?.[p.indices ?? p.attributes.POSITION];
    if (acc) triangles += p.indices !== undefined ? acc.count / 3 : acc.count / 3;
  }
const sizeMB = statSync(file).size / 1024 / 1024;
if (sizeMB > 15) errors.push(`Fichier trop lourd (${sizeMB.toFixed(1)} Mo > 15 Mo) : compressez / réduisez les textures.`);
else if (sizeMB > 5) warnings.push(`Fichier lourd (${sizeMB.toFixed(1)} Mo) : visez < 5 Mo.`);
if (triangles > 300000) errors.push(`${Math.round(triangles)} triangles : trop pour le mobile (max 300 000).`);
else if (triangles > 150000) warnings.push(`${Math.round(triangles)} triangles : visez < 150 000.`);
if (!(gltf.extensionsUsed ?? []).includes('KHR_draco_mesh_compression') && !(gltf.extensionsUsed ?? []).includes('EXT_meshopt_compression'))
  warnings.push('Aucune compression de géométrie (Draco/Meshopt) : activez Draco à l’export.');

console.log(`\n${file}\n  ${sizeMB.toFixed(2)} Mo · ${Math.round(triangles)} triangles · ${levels.length} niveau(x) · ${(gltf.images ?? []).length} image(s)`);
console.log('  Objets par type :', Object.entries(counts).map(([k, v]) => `${k}=${v}`).join(', '));
warnings.forEach((w) => console.log('  ⚠ ', w));
errors.forEach((e) => console.log('  ✖ ', e));
console.log(errors.length ? `\n${errors.length} erreur(s).` : '\n✔ Conforme à la convention.');
process.exit(errors.length ? 1 : 0);
