#!/usr/bin/env node
/**
 * Lien de partage -> aménagement d'origine de la maison (public/data/layouts/<id>.json).
 *   npm run layout -- "https://…/#/bien/<id>?a=1.xxxx"
 *
 * On meuble une maison sur le site (catalogue, couleurs, ambiance), on clique sur « Partager », on colle le lien ici.
 * L'ancien fichier est remplacé : relire `git diff`, puis `npm test` vérifie les places (portes, passages, murs).
 */
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { createServer } from 'vite';

const root = resolve(import.meta.dirname, '..');
const link = process.argv.slice(2).find((a) => !a.startsWith('--'));
const match = /#\/bien\/([\w-]+)\?(.*)$/.exec(link ?? '');
const code = match && new URLSearchParams(match[2]).get('a');
if (!match || !code) {
  console.error('Usage : npm run layout -- "<lien de partage>"   (le lien contient « ?a=… » ; gardez les guillemets)');
  process.exit(2);
}
const id = match[1];

const dataFile = (name) => resolve(root, 'public/data', name);
const read = (name) => (existsSync(dataFile(name)) ? JSON.parse(readFileSync(dataFile(name), 'utf8')) : null);
const [catalog, presets, bank, plan] = ['furniture.json', 'presets.json', 'materials.json', `plans/${id}.json`].map(read);
if (!plan) {
  console.error(`Maison « ${id} » inconnue : public/data/plans/${id}.json n'existe pas (npm run house).`);
  process.exit(1);
}

const vite = await createServer({ root, server: { middlewareMode: true }, appType: 'custom', logLevel: 'error' });
try {
  const [{ decodeShare }, { emptyLayout, publishedLayout }, { layoutContext }] = await Promise.all(
    ['share', 'publish', 'state'].map((name) => vite.ssrLoadModule(`/src/layout/${name}.ts`)));
  const layout = read(`layouts/${id}.json`) ?? emptyLayout(id);
  const { furnitureStyles: styles = [], ambiances } = presets;
  const result = await decodeShare(code, { catalog, plan, layout, styles, ambiances, materials: bank.materials });
  if (!result.ok) throw new Error(result.error);

  const next = publishedLayout(layoutContext(layout, catalog, styles, { ambiances, plan }), result.state);
  const file = dataFile(`layouts/${id}.json`);
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, `${JSON.stringify(next, null, 2)}\n`);
  console.log(`${file.slice(root.length + 1)} : ${next.items.length} meubles (avant : ${layout.items.length}).`);
  if (result.dropped) console.log(`Ce lien date d'avant le dernier aménagement : ${result.dropped} retouche(s) ignorée(s), sur des meubles qui n'y sont plus.`);
  if (result.state.house) console.log(`Façade, portes, volets : à reporter dans \`look\` (public/data/properties.json) : ${JSON.stringify(result.state.house)}`);
  console.log('Vérifiez les places : npm test. Rechargez la page du site avant de continuer à meubler.');
} catch (error) {
  console.error(`Aménagement non enregistré : ${error.message}`);
  process.exitCode = 1;
} finally {
  await vite.close();
}
