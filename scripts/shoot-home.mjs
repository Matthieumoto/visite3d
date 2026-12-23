#!/usr/bin/env node
/**
 * Photographie la vraie maison pour l'accueil (public/accueil/) et les vignettes d'ambiance (public/ambiances/).
 *   npm run build && npm run photos          tout
 *   npm run photos -- pieces nuit            seulement ces groupes : maison, dessus, pieces, sejour, ambiances, vignettes, nuit,
 *                                            meubles, partage
 *   npm run photos -- piece-ch1 ambiance-*   seulement ces images
 * À relancer quand la maison, son aménagement, une ambiance, une façade ou la liste des meubles alignés change.
 * `--cpu` : sans carte graphique (lent). `--out=dossier` : pour essayer sans toucher au site.
 */
import { spawnSync } from 'node:child_process';
import { mkdirSync, readFileSync, statSync } from 'node:fs';
import { relative, resolve } from 'node:path';
import sharp from 'sharp';
import { FACADES } from '../src/ui/home/facades.ts';
import { LINEUP } from '../src/ui/home/lineupItems.ts';
import { NO_BLENDER, findBlender } from './lib/blender.mjs';
import { houseReady, launch, openPage, serveSite } from './lib/browser.mjs';
import { TOP_VIEW, VIEWS } from './lib/views.mjs';

const root = resolve(import.meta.dirname, '..');
const HOUSE = 'vm3562';
const PORT = 4198;
const YEAR = 2026;
/** Pixels par mètre des meubles vus de face, et des étages vus de dessus. */
const SCALE = { front: 360, top: 130 };
/**
 * La maison entière est prise comme sur l'accueil : maison à droite du texte, dans un écran de cette taille. L'image
 * descend plus bas que l'écran (`below`, en hauteurs d'écran) : le téléphone montre le terrain jusqu'au bout.
 * `pixels` : hauteur enregistrée pour une hauteur d'écran.
 */
const HOUSE_SHOT = { screen: { width: 1900, height: 900 }, below: 0.3, textShare: 0.36, pixels: 1300 };
/** Image montrée quand on partage l'adresse du site (balise og:image d'index.html). */
const SHARE = { width: 1200, height: 630 };
/** Le temps que le toit et les étages se lèvent, et que l'œil s'habitue à la lumière (ms). */
const SETTLE = { lift: 1700, eye: 1100 };

const args = process.argv.slice(2);
const option = (name) => args.find((a) => a.startsWith(`--${name}=`))?.split('=')[1];
const wanted = args.filter((a) => !a.startsWith('--'));
const out = option('out') ? resolve(option('out')) : resolve(root, 'public');
const matches = (name) => wanted.some((w) => w === name || (w.endsWith('*') && name.startsWith(w.slice(0, -1))));
/** Images à prendre dans un groupe : toutes si on demande le groupe, ou rien en particulier. */
const pick = (group, shots) => (!wanted.length || wanted.includes(group) ? shots : shots.filter((s) => matches(s.name)));

async function save(png, name, { width, quality = 80, folder = 'accueil' } = {}) {
  const file = resolve(out, folder, `${name}.webp`);
  mkdirSync(resolve(file, '..'), { recursive: true });
  const image = sharp(png);
  await (width ? image.resize(width) : image).webp({ quality, alphaQuality: 90, effort: 6 }).toFile(file);
  console.log(`[photos] ${relative(root, file)}  ${Math.round(statSync(file).size / 1024)} Ko`);
}

// ------------------------------------------------------------------ la maison sur l'accueil

/** L'accueil, avec seulement la maison en 3D sur fond transparent. */
async function openHome(browser, url, { scale = 1, viewport = HOUSE_SHOT.screen } = {}) {
  const { page } = await openPage(browser, { viewport, deviceScaleFactor: scale });
  await page.goto(url);
  await page.waitForFunction(() => document.querySelector('.maison.en-vrai') && window.__viewer, null, { timeout: 60_000 });
  await page.addStyleTag({ content: `
    html, body, #root, .accueil, main, .scene-maison, .cadre { background: none !important; }
    main > :not(.scene-maison), .pied, .cadre > :not(.maison), .maison > .fondu { display: none !important; }
    .live { opacity: 1 !important; transition: none !important; }` });
  return page;
}

/** Le haut de l'accueil tel qu'il est, sans ses boutons. */
async function shootShare(browser, url) {
  if (!pick('partage', [{ name: 'partage' }]).length) return;
  const { page } = await openPage(browser, { viewport: SHARE, deviceScaleFactor: 1 });
  await page.goto(url);
  await page.waitForFunction(() => document.querySelector('.maison.en-vrai') && window.__viewer, null, { timeout: 60_000 });
  await page.addStyleTag({ content: '.entete-site nav, .pots, .ouverture > :is(p, .btn) { display: none !important; }' });
  await page.waitForTimeout(SETTLE.lift);
  const file = resolve(out, 'accueil/partage.jpg');
  mkdirSync(resolve(file, '..'), { recursive: true });
  await sharp(await page.screenshot()).jpeg({ quality: 86, mozjpeg: true }).toFile(file);
  console.log(`[photos] ${relative(root, file)}  ${Math.round(statSync(file).size / 1024)} Ko`);
  await page.context().close();
}

async function shootHouse(browser, url) {
  const shots = pick('maison', FACADES.flatMap((facade) => [0, 1, 2].map((step) => ({ name: `maison-${facade.id}-${step}`, facade, step }))));
  if (!shots.length) return;
  const { pixels, screen: { width, height }, below, textShare } = HOUSE_SHOT;
  const left = Math.round(width * textShare), tall = Math.round(height * (1 + below));
  const page = await openHome(browser, url, { scale: pixels / height, viewport: { width, height: tall } });
  for (const { name, facade, step } of shots) {
    await page.evaluate(async ([f, n, free, settle]) => {
      const v = window.__viewer;
      v.setActive(true);
      const button = [...document.querySelectorAll('.pots button')].find((b) => b.querySelector(`.pot-${f}`));
      button.click();
      v.setAutoRotate(false);
      v.setRoofVisible(n === 0);
      v.setFocusLevel(n === 0 ? null : 2 - n);
      await new Promise((done) => { setTimeout(done, settle); });
      v.setActive(false);
      v.orbit.frame({ bounds: v.house.bounds, plan: false, extra: 0, free: [free, 1] }, false);
    }, [facade.id, step, (width - left) / height, SETTLE.lift]);
    await page.evaluate(([w, h, shift, total]) => {
      const v = window.__viewer, c = v.camera;
      c.aspect = w / h;
      c.setViewOffset(w, h, shift, 0, w, total);
      c.updateProjectionMatrix();
      c.updateMatrixWorld(true);
      v.renderer.render(v.scene, c);
    }, [width, height, -left / 2, tall]);
    await page.waitForTimeout(150);
    await save(await page.screenshot({ omitBackground: true, clip: { x: left, y: 0, width: width - left, height: tall } }), name);
  }
  await page.context().close();
}

/** Un étage vu bien droit de dessus : une caméra très loin et très serrée, pour que les murs ne fuient pas. */
async function shootTop(browser, url) {
  const shots = pick('dessus', [{ name: 'dessus-vide', furnished: false }, { name: 'dessus-meuble', furnished: true }]);
  if (!shots.length) return;
  const page = await openHome(browser, url);
  const plan = JSON.parse(readFileSync(resolve(root, `public/data/plans/${HOUSE}.json`), 'utf8'));
  const { footprint, z: floorZ } = plan.levels.find((l) => l.index === TOP_VIEW.level);
  const xs = footprint.map((p) => p[0]), ys = footprint.map((p) => p[1]);
  const box = [Math.min(...xs) - TOP_VIEW.margin, Math.max(...xs) + TOP_VIEW.margin, Math.min(...ys) - TOP_VIEW.margin, Math.max(...ys) + TOP_VIEW.margin];
  await page.setViewportSize({ width: Math.round((box[1] - box[0]) * SCALE.top), height: Math.round((box[3] - box[2]) * SCALE.top) });
  for (const { name, furnished } of shots) {
    await page.evaluate(async ([[x0, x1, y0, y1], level, on, z]) => {
      const v = window.__viewer;
      v.setActive(true);
      v.setAutoRotate(false);
      v.setUiInset({});
      v.setRoofVisible(false);
      v.setView('plan');
      v.setFocusLevel(level);
      v.setFurnished(on);
      await new Promise((done) => { setTimeout(done, 1800); });
      v.setActive(false);
      // Seul l'étage compte : ni terrain, ni meubles et jardin du rez-de-chaussée, ni leurs ombres au sol.
      v.house.root.traverse((o) => { if (o.name.startsWith('terrain_')) o.visible = false; });
      v.house.level(0).group.traverse((o) => { if (o.userData.dynamic) o.visible = false; });
      const FAR = 400, c = v.camera;
      c.clearViewOffset();
      c.near = FAR - 20;
      c.far = FAR + 20;
      c.fov = (Math.atan((y1 - y0) / 2 / FAR) * 360) / Math.PI;
      c.updateProjectionMatrix();
      c.up.set(0, 0, -1);
      c.position.set((x0 + x1) / 2, FAR + z, -(y0 + y1) / 2);
      c.lookAt((x0 + x1) / 2, 0, -(y0 + y1) / 2);
      c.updateMatrixWorld(true);
      v.renderer.render(v.scene, c);
    }, [box, TOP_VIEW.level, furnished, floorZ]);
    await page.waitForTimeout(200);
    await save(await page.screenshot({ omitBackground: true }), name);
  }
  await page.context().close();
}

// ------------------------------------------------------------------ dans la maison

async function openVisit(browser, url, { width, height, scale = 1 }) {
  const { page } = await openPage(browser, { viewport: { width, height }, deviceScaleFactor: scale });
  await page.goto(`${url}#/bien/${HOUSE}`);
  await houseReady(page);
  await page.addStyleTag({ content: '.visite > :not(.scene) { visibility: hidden !important; }' });
  await page.evaluate(() => window.__viewer.setUiInset({}));
  return page;
}

/**
 * Photo d'intérieur : l'appareil reste droit, donc les murs aussi, et l'objectif descend un peu pour montrer le sol.
 * `at` et `to` sont sur le plan ; `h` est la hauteur de l'appareil, `drop` le décalage de l'objectif (part de la hauteur).
 */
async function frameInside(page, { level, at, to, h = 1.4, fov = 56, drop = 0.1, hour = 19, season = 5, lamps = 'auto', doors = false }) {
  await page.evaluate(([lv, p, q, when, month, mode, open, year]) => {
    const v = window.__viewer;
    v.setActive(true);
    v.setMode('walk');
    v.setDoorsOpen(open);
    v.setSun(new Date(year, month, 21, Math.floor(when), Math.round((when % 1) * 60)), v.property.site);
    v.setLampMode(mode);
    v.teleport(p[0], lv === 1 ? 2.72 : 0.02, -p[1], Math.atan2(-(q[0] - p[0]), q[1] - p[1]), 0);
  }, [level, at, to, hour, season, lamps, doors, YEAR]);
  await page.waitForTimeout(SETTLE.eye);
  await page.evaluate(([lv, p, q, height, angle, shift]) => {
    const v = window.__viewer, c = v.camera;
    v.setActive(false);
    const w = innerWidth, tall = innerHeight, y = v.house.floorY(lv) + height;
    c.fov = angle;
    c.setViewOffset(w, tall, 0, tall * shift, w, tall);
    c.updateProjectionMatrix();
    c.position.set(p[0], y, -p[1]);
    c.lookAt(q[0], y, -q[1]);
    v.mirrors.render(c, true);
    v.renderer.render(v.scene, c);
  }, [level, at, to, h, fov, drop]);
  await page.waitForTimeout(150);
}

async function shootInside(browser, url) {
  const rooms = pick('pieces', Object.entries(VIEWS.rooms).map(([id, view]) => ({ name: `piece-${id}`, ...view })));
  const living = pick('sejour', [{ name: 'sejour-vide', empty: true, ...VIEWS.living }, { name: 'sejour-meuble', ...VIEWS.living }]);
  const presets = JSON.parse(readFileSync(resolve(root, 'public/data/presets.json'), 'utf8')).ambiances.map((a) => a.id);
  const bedroom = pick('ambiances', presets.map((id) => ({ name: `ambiance-${id}`, ambiance: id, ...VIEWS.bedroom })));
  const tiles = pick('vignettes', [null, ...presets].map((id) => ({ name: `vignette-${id ?? 'origine'}`, file: id ?? 'origine', folder: 'ambiances', ambiance: id, ...VIEWS.tile })));

  for (const { shots, size } of [{ shots: rooms, size: VIEWS.size.room }, { shots: living, size: VIEWS.size.living }, { shots: bedroom, size: VIEWS.size.bedroom }, { shots: tiles, size: VIEWS.size.tile }]) {
    if (!shots.length) continue;
    const page = await openVisit(browser, url, size);
    for (const { name, file = name, folder, ambiance = null, empty = false, wide, ...view } of shots) {
      await page.evaluate(async ([id, bare]) => {
        const v = window.__viewer;
        v.setFurnished(!bare);
        if (v.layout.ambiance !== id) await v.layout.setAmbiance(id);
      }, [ambiance, empty]);
      if (ambiance !== null) await page.waitForLoadState('networkidle');
      await frameInside(page, view);
      await save(await page.screenshot(), file, { folder, width: wide ? undefined : size.save, quality: 78 });
    }
    await page.context().close();
  }
}

/** La maison vue de la rue, à la tombée du jour. */
async function shootNight(browser, url) {
  const shots = pick('nuit', [{ name: 'nuit', ...VIEWS.night }]);
  if (!shots.length) return;
  const page = await openVisit(browser, url, VIEWS.size.night);
  for (const { name, eye, to, fov, drop, hour, season } of shots) {
    await page.evaluate(async ([p, q, angle, shift, when, month, year]) => {
      const v = window.__viewer, c = v.camera;
      v.setMode('walk');   // à pied, on voit le ciel et le paysage
      v.setSun(new Date(year, month, 21, Math.floor(when), Math.round((when % 1) * 60)), v.property.site);
      await new Promise((done) => { setTimeout(done, 1500); });
      v.setActive(false);
      v.lighting.setWalking(false, c.position);   // fenêtres allumées comme vues de dehors…
      v.lighting.sky.group.visible = true;   // … devant le ciel du soir
      c.fov = angle;
      c.setViewOffset(innerWidth, innerHeight, innerWidth * shift[0], innerHeight * shift[1], innerWidth, innerHeight);
      c.updateProjectionMatrix();
      c.position.set(p[0], p[2], -p[1]);
      c.lookAt(q[0], q[2], -q[1]);
      v.renderer.render(v.scene, c);
    }, [eye, to, fov, drop, hour, season, YEAR]);
    await page.waitForTimeout(200);
    await save(await page.screenshot(), name, { quality: 82 });
  }
  await page.context().close();
}

// ------------------------------------------------------------------ les meubles, de face

/** Rendus par Blender, sans perspective : posés côte à côte sur l'accueil, ils sont tous à la même échelle. */
async function shootFronts() {
  const shots = pick('meubles', LINEUP.map(({ id }) => ({ name: id })));
  if (!shots.length) return;
  const blender = findBlender();
  if (!blender) throw new Error(NO_BLENDER);
  const raw = resolve(root, 'blender/exports/elevation');
  const run = spawnSync(blender, ['-b', '--python-exit-code', '1', '-P', resolve(root, 'blender/furniture/elevation.py'), '--',
    `--out=${raw}`, `--scale=${SCALE.front}`, ...shots.map((s) => s.name)], { encoding: 'utf8', maxBuffer: 1 << 28 });
  if (run.status) throw new Error(`Blender : ${`${run.stdout}\n${run.stderr}`.split('\n').filter((l) => /Error|error|\[meubles\]/.test(l)).slice(-6).join('\n')}`);
  for (const { name } of shots) await save(resolve(raw, `${name}.png`), name, { folder: 'accueil/elevation', quality: 84 });
}

const needsBrowser = !wanted.length || wanted.some((w) => w !== 'meubles');
await shootFronts();
if (needsBrowser) {
  const site = await serveSite(PORT);
  const browser = await launch(!args.includes('--cpu'));
  try {
    await shootHouse(browser, site.url);
    await shootTop(browser, site.url);
    await shootInside(browser, site.url);
    await shootNight(browser, site.url);
    await shootShare(browser, site.url);
  } finally {
    await browser.close();
    site.stop();
  }
}
process.exit(0);
