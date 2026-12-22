#!/usr/bin/env node
/**
 * Ce que `smoke` ne regarde pas : petits écrans, clavier, lien reçu, pannes, réseau lent, gestes à deux doigts, carte graphique perdue.
 *   npm run build && npm run smoke:ui -- [vm3562] [--out dossier] [--gpu] [--only souris|tactile|accueil|clavier|liens|visiteur|pannes|lent|moteur]
 * Sort en code 1 si une vérification échoue. Les captures montrent chaque écran où quelque chose se recouvre.
 */
import { mkdirSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { houseReady, launch, openPage, serveSite } from './lib/browser.mjs';
import { visitor } from './lib/visitor.mjs';

const args = process.argv.slice(2);
const valueOf = (flag) => (args.includes(flag) ? args[args.indexOf(flag) + 1] : undefined);
const [out, only] = [valueOf('--out') ?? 'blender/exports/smoke-ui', valueOf('--only')];
const id = args.find((a) => !a.startsWith('--') && a !== out && a !== only) ?? 'vm3562';
mkdirSync(out, { recursive: true });

const MOUSE = [[1920, 1080], [1366, 650], [1024, 768], [961, 700], [900, 620], [821, 600], [640, 360]];
const TOUCH = [[1024, 768], [768, 1024], [390, 844], [360, 640], [320, 568], [844, 390], [667, 375], [568, 320]];
const HOME = [[1440, 900], [1280, 559], [768, 1024], [390, 844], [375, 553], [320, 568], [844, 390], [568, 320]];
/** Combien de pixels deux éléments peuvent se toucher sans que cela se voie. */
const TOUCHING = 2;
/** Écart de couleur toléré dans une zone de l'écran après la perte de la carte graphique (sur 255). Mesuré : 1 au plus ; 11 et plus si les reflets manquent. */
const SAME_IMAGE = 3;
/** Sur une machine chargée, une image met du temps à se finir : on la relit jusqu'à ce qu'elle ne change plus. */
const STEADY = { change: 0.1, tries: 40, every: 500 };
/** Un réseau de téléphone moyen (octets par seconde, ms). */
const SLOW = { downloadThroughput: 12e6 / 8, uploadThroughput: 2e6 / 8, latency: 60 };
/** Au jardin, un objet de cette taille se voit de loin (m) : il doit être là quand la maison se montre. */
const LARGE = 2;
const UNDO = process.platform === 'darwin' ? 'Meta+z' : 'Control+z';

const site = await serveSite(4179);
const browser = await launch(args.includes('--gpu'));
const results = [];
const check = (name, ok, info) => results.push({ name, ok: !!ok, info });
const visitUrl = `${site.url}#/bien/${id}`;
const profile = ([width, height], touch = false) => ({ viewport: { width, height }, deviceScaleFactor: 1, ...(touch && { isMobile: true, hasTouch: true }) });
const pause = (page, ms = 300) => page.waitForTimeout(ms);
const textOf = (page, selector) => page.evaluate((s) => document.querySelector(s)?.textContent ?? '', selector);
const focused = (page) => page.evaluate(() => (document.activeElement === document.body ? null : document.activeElement.matches('.volet h2') ? 'titre du volet' : document.activeElement.className || document.activeElement.textContent.trim()));

/** Le canapé de la maison, ses déplacements et l'état de l'aménagement, lus dans la page. */
const helpers = () => {
  const L = window.__viewer.layout;
  window.__ui = {
    // Retiré, il n'est pas chargé.
    sofa: L.items().find((p) => p.def.slot === 'sofa')?.uid,
    spot: (uid) => { const { x, z } = L.get(uid).node.position; return [x, z].map((v) => Math.round(v * 1000) / 1000); },
    screenOf: (uid) => {
      const v = window.__viewer, node = L.get(uid).node, p = node.getWorldPosition(node.position.clone());
      p.y += 0.4;
      p.project(v.camera);
      const r = v.renderer.domElement.getBoundingClientRect();
      return [r.left + ((p.x + 1) / 2) * r.width, r.top + ((1 - p.y) / 2) * r.height];
    },
    distance: () => window.__viewer.camera.position.distanceTo(window.__viewer.orbit.controls.target),
    /** Couleurs de la maison à l'écran, zone par zone : une seule moyenne cacherait un défaut. */
    image: () => {
      const v = window.__viewer, small = Object.assign(document.createElement('canvas'), { width: 160, height: 100 }), g = small.getContext('2d');
      const [cols, rows, side] = [8, 5, 20];
      v.mirrors.render(v.camera, v.getMode() === 'walk');
      v.renderer.render(v.scene, v.camera);
      g.drawImage(v.renderer.domElement, 0, 0, 160, 100);
      const d = g.getImageData(0, 0, 160, 100).data, zones = Array.from({ length: cols * rows * 3 }, () => 0);
      for (let i = 0; i < d.length / 4; i++) {
        const zone = Math.floor(i / 160 / side) * cols + Math.floor((i % 160) / side);
        for (let k = 0; k < 3; k++) zones[zone * 3 + k] += d[i * 4 + k] / side ** 2;
      }
      return zones;
    },
  };
};

/** Le plus grand écart entre deux images, toutes zones confondues. */
const apart = (one, other) => Math.max(...one.map((v, i) => Math.abs(v - other[i])));

/** L'image de la maison, une fois finie. */
async function steadyImage(page) {
  let last = await page.evaluate(() => __ui.image());
  for (let i = 0; i < STEADY.tries; i++) {
    await pause(page, STEADY.every);
    const now = await page.evaluate(() => __ui.image());
    if (apart(now, last) < STEADY.change) return now;
    last = now;
  }
  return last;
}

async function visit(options, url = visitUrl) {
  const opened = await openPage(browser, options);
  await opened.page.goto(url);
  await houseReady(opened.page);
  await opened.page.evaluate(helpers);
  await pause(opened.page, 600);
  return opened;
}
/** Même onglet, autre adresse : la page repart de zéro, la mémoire du navigateur reste. */
async function reopen(page, url) {
  await page.goto('about:blank');
  await page.goto(url);
  await houseReady(page);
  await page.evaluate(helpers);
  await pause(page, 700);
}
async function openTab(page, name) {
  const open = await page.evaluate(() => document.querySelector('.rail [aria-expanded="true"]')?.dataset.onglet ?? null);
  if (open !== name) await page.locator(`.rail [data-onglet="${name ?? open}"]`).click();
  await pause(page, 400);
}
async function pickSofa(page) {
  if (!(await page.evaluate(() => document.querySelector('.inventaire').open))) await page.locator('.inventaire summary').click();
  const label = await page.evaluate(() => __viewer.layout.get(__ui.sofa).item.label);
  await page.locator('.inventaire').getByRole('button', { name: label, exact: true }).first().click();
  await pause(page, 1000);
}

/** Ce qui se recouvre, sort de l'écran ou déborde de sa barre. */
const flaws = (touching) => {
  const names = ['.entete', '.gestes', '.bandeau', '.message', '.miniature', '.mini-plan', '.barre-meuble', '.quai', '.ouvrir-porte', '.manette', '.touches', '.outils'];
  const boxes = names.flatMap((name) => [...document.querySelectorAll(name)].map((el) => ({ name, el, r: el.getBoundingClientRect() }))).filter(({ r }) => r.width && r.height);
  const outside = boxes.filter(({ r }) => r.left < -1 || r.top < -1 || r.right > innerWidth + 1 || r.bottom > innerHeight + 1).map(({ name }) => `${name} sort de l’écran`);
  const crossed = boxes.flatMap((a, i) => boxes.slice(i + 1).filter((b) => Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left) > touching && Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top) > touching).map((b) => `${a.name} sur ${b.name}`));
  const spilled = boxes.filter(({ name }) => name !== '.outils').flatMap(({ name, el, r }) => [...el.querySelectorAll('button')].filter((b) => { const q = b.getBoundingClientRect(); return q.width && (q.right > r.right + 1 || q.left < r.left - 1); }).map(() => `un bouton dépasse de ${name}`));
  return [...outside, ...crossed, ...spilled, ...(document.documentElement.scrollWidth > innerWidth ? ['la page défile de côté'] : [])];
};

// ------------------------------------------------------------------ petits et grands écrans
async function screens(kind, sizes, touch) {
  const { context, page } = await visit(profile(sizes[0], touch));
  for (const size of sizes) {
    const name = `${kind} ${size.join('×')}`;
    const found = [];
    const look = async (state) => {
      const bad = await page.evaluate(flaws, TOUCHING);
      if (!bad.length) return;
      found.push(`${state} : ${bad.join(', ')}`);
      await page.screenshot({ path: join(out, `${kind}-${size.join('x')}-${found.length}.png`) });
    };
    const mode = async (m) => { await openTab(page, null); await page.evaluate((x) => __viewer.setMode(x), m); await pause(page, 500); };
    await page.setViewportSize({ width: size[0], height: size[1] });
    await pause(page, 500);
    await mode('orbit');
    await look('dehors');
    await openTab(page, 'meubles');
    await look('volet');
    await pickSofa(page);
    await look('fiche');
    await openTab(page, null);
    await look('meuble choisi');
    await page.locator('.barre-meuble button').last().click();
    // Une maison reçue, alors que la sienne est différente : la question reste affichée.
    await page.evaluate(() => __viewer.layout.importState({ ...__viewer.layout.state, emptied: true }, { persist: false }));
    await pause(page, 500);
    await look('maison reçue');
    await mode('walk');
    await look('maison reçue, à pied');
    await page.locator('.bandeau button').nth(1).click();
    await pause(page, 400);
    await look('message, à pied');
    await page.evaluate(() => { __viewer.selectUid(__ui.sofa); __viewer.events.onSelectFurniture(__ui.sofa); });
    await pause(page, 400);
    await look('meuble choisi, à pied');
    await page.locator('.barre-meuble button').last().click();
    await openTab(page, 'meubles');
    await look('volet, à pied');
    check(`${name} : rien ne se recouvre`, !found.length, found);
  }
  await context.close();
}

async function home() {
  for (const size of HOME) {
    const { context, page } = await openPage(browser, profile(size, size[0] < 1000));
    await page.goto(site.url);
    await page.locator('.ouverture .btn').waitFor();
    await pause(page, 900);
    const bad = await page.evaluate(() => {
      const parts = ['.entete-site .plaque', '.ouverture h1', '.ouverture p', '.ouverture .btn', '.ouverture .pots'].map((s) => [s, document.querySelector(s).getBoundingClientRect()]).filter(([, r]) => r.height);
      const cut = parts.filter(([, r]) => r.bottom > innerHeight || r.right > innerWidth + 200).map(([s]) => `${s} coupé`);
      const crossed = parts.slice(1).filter(([, r], i) => r.top < parts[i][1].bottom - 1).map(([s]) => `${s} remonte sur le précédent`);
      return [...cut, ...crossed, ...(document.documentElement.scrollWidth > innerWidth ? ['défile de côté'] : [])];
    });
    if (bad.length) await page.screenshot({ path: join(out, `accueil-${size.join('x')}.png`) });
    check(`accueil ${size.join('×')} : titre, bouton et teintes visibles d’entrée`, !bad.length, bad);
    if (size[0] >= 1000) await strip(page, size);
    await context.close();
  }
}
/** La bande des meubles suit la souris, sans rien surligner. */
async function strip(page, size) {
  const band = page.locator('.alignement .mur');
  await band.scrollIntoViewIfNeeded();
  await pause(page, 500);
  const { x, y, width, height } = await band.boundingBox();
  const at = [x + width * 0.7, Math.min(y + height / 2, size[1] - 40)];
  await page.mouse.move(...at);
  await page.mouse.down();
  await page.mouse.move(at[0] - 400, at[1], { steps: 12 });
  const held = await band.evaluate((el) => el.scrollLeft);
  await page.mouse.up();
  await pause(page, 900);
  const after = await band.evaluate((el) => [el.scrollLeft, String(getSelection()).length]);
  check(`accueil ${size.join('×')} : la bande des meubles se tire à la souris`, Math.abs(held - 400) < 2 && after[0] > held && !after[1], [held, ...after]);
}

// ------------------------------------------------------------------ clavier
async function keyboard() {
  const { context, page, messages } = await visit(profile([1440, 900]));
  await openTab(page, null);
  const camera = () => page.evaluate(() => ({ azimuth: __viewer.azimuth, distance: __ui.distance() }));
  await page.focus('.scene');
  const before = await camera();
  for (const key of ['ArrowLeft', 'ArrowLeft', '+', '+']) await page.keyboard.press(key);
  await pause(page, 500);
  const after = await camera();
  check('flèches et + : la maison tourne et se rapproche', Math.abs(after.azimuth - before.azimuth) > 0.2 && after.distance < before.distance * 0.9, { before, after });
  await page.focus('.rail [data-onglet="meubles"]');
  await page.keyboard.press('Enter');
  await pause(page);
  check('ouvrir un volet y amène le clavier', (await focused(page)) === 'titre du volet', await focused(page));
  await page.focus('.catalogue input');
  await page.keyboard.type('lampe');
  await page.keyboard.press('Escape');
  await pause(page);
  check('Échap efface la recherche, puis ferme le volet', (await page.inputValue('.catalogue input')) === '');
  await page.keyboard.press('Escape');
  await pause(page);
  check('le clavier revient à l’onglet', !(await page.$('.volet')) && (await focused(page)) === 'Meubles', await focused(page));
  await page.keyboard.press('Enter');
  await pause(page);
  const list = () => page.evaluate(() => ({ at: document.activeElement.getAttribute('aria-label') ?? document.activeElement.dataset.famille, tiles: document.querySelectorAll('.tuile').length, scrolled: document.querySelector('.catalogue').scrollTop }));
  await page.focus('[data-famille="outdoor"]');
  await page.keyboard.press('Enter');
  await pause(page);
  const all = await list();
  await page.locator('.rayons').getByRole('button', { name: 'Arbres' }).press('Enter');
  const trees = await list();
  await page.getByRole('button', { name: 'Toutes les familles' }).press('Enter');
  await pause(page);
  const back = await list();
  check('une famille s’ouvre en haut, un rayon la réduit, et le clavier suit', all.at === 'Toutes les familles' && !all.scrolled && trees.tiles > 1 && trees.tiles < all.tiles / 4 && back.at === 'outdoor', { all, trees, back });
  await page.keyboard.press('Enter');
  await page.focus('.catalogue input');
  await page.keyboard.type('banc');
  await page.getByRole('button', { name: 'Toutes les familles' }).press('Enter');
  await pause(page);
  check('sortir d’une famille pendant une recherche garde le clavier aux résultats', (await page.evaluate(() => document.activeElement.textContent)) === 'Résultats', await focused(page));
  await page.fill('.catalogue input', '');
  await pickSofa(page);
  check('choisir dans la liste ouvre la fiche', (await focused(page)) === 'nom', await focused(page));
  const spot = () => page.evaluate(() => __ui.spot(__ui.sofa).join());
  const steps = [];
  for (const label of ['Pousser vers la gauche', 'Pousser vers la droite', 'Pousser vers le fond', 'Ramener vers soi']) {
    const from = await page.evaluate(() => __ui.spot(__ui.sofa));
    await page.getByRole('button', { name: label }).click();
    await pause(page, 600);
    const to = await page.evaluate(() => __ui.spot(__ui.sofa));
    steps.push(Math.hypot(to[0] - from[0], to[1] - from[1]));
  }
  check('« Déplacer » pousse de 10 cm', steps.some((s) => Math.abs(s - 0.1) < 0.011), steps);
  await page.focus('.scene');
  const start = await spot();
  const free = steps[0] > 0.05 ? 'ArrowLeft' : steps[2] > 0.05 ? 'ArrowUp' : 'ArrowDown';
  for (let i = 0; i < 3; i++) await page.keyboard.press(free);
  await pause(page, 700);
  const moved = await spot();
  await page.keyboard.press(UNDO);
  await pause(page, 500);
  check('trois appuis, un seul « Annuler »', moved !== start && (await spot()) === start, { start, moved, end: await spot() });
  await page.focus('.barre-meuble [aria-label="Retirer"]');
  await page.keyboard.press('Enter');
  await pause(page, 500);
  check('après « Retirer », le clavier n’est pas perdu', (await focused(page)) !== null);
  await page.keyboard.press(UNDO);
  await page.evaluate(() => __viewer.setMode('walk'));
  await page.focus('.scene');
  await pause(page, 500);
  const straight = (await camera()).azimuth;
  await page.keyboard.down('ArrowLeft');
  await pause(page, 500);
  await page.keyboard.up('ArrowLeft');
  check('à pied, la flèche tourne la tête', (await camera()).azimuth - straight > 0.2);
  const open = () => page.evaluate(() => ({ mode: __viewer.getMode(), volet: !!document.querySelector('.volet'), dialogue: !!document.querySelector('dialog[open]') }));
  await openTab(page, 'bien');
  await page.focus('.scene');
  await page.keyboard.press('Escape');
  await pause(page);
  const stopped = await open();
  check('Échap arrête la marche sans fermer le volet', stopped.mode === 'orbit' && stopped.volet, stopped);
  await page.getByRole('button', { name: 'Crédits des modèles' }).click();
  await page.keyboard.press('Escape');
  await pause(page);
  const closed = await open();
  check('Échap ferme les crédits sans fermer le volet', !closed.dialogue && closed.volet, closed);
  await page.evaluate(() => __viewer.setMode('walk'));
  await page.getByRole('button', { name: 'Crédits des modèles' }).click();
  await page.keyboard.press('Escape');
  await pause(page);
  const walked = await open();
  check('à pied, Échap ferme les crédits et la marche continue', !walked.dialogue && walked.mode === 'walk', walked);
  await reopen(page, `${visitUrl}?piece=entree`);
  const hint = () => page.evaluate(() => [!!document.querySelector('.touches'), !!document.querySelector('.ouvrir-porte')]);
  const [arriving, atDoor] = await hint();
  check('en arrivant devant la porte, on dit comment marcher', arriving && atDoor, { arriving, atDoor });
  await page.focus('.scene');
  await page.keyboard.down('ArrowUp');
  await pause(page, 1800);
  await page.keyboard.up('ArrowUp');
  await pause(page, 400);
  check('après quelques pas, on ne le dit plus', !(await hint())[0]);
  check('clavier : aucune erreur en console', !messages.some((m) => !m.startsWith('warning')), messages);
  await context.close();
}

// ------------------------------------------------------------------ lien reçu
async function links() {
  const { context, page, messages } = await visit(profile([1440, 900]));
  await context.grantPermissions(['clipboard-read', 'clipboard-write'], { origin: new URL(site.url).origin });
  const sofa = await page.evaluate(() => { __viewer.layout.remove(__ui.sofa); return __ui.sofa; });
  await page.getByRole('button', { name: 'Partager' }).click();
  await pause(page, 600);
  const link = await page.evaluate(() => navigator.clipboard.readText());
  const gone = (uid) => page.evaluate((u) => __viewer.layout.isHidden(u), uid);
  await page.evaluate(() => localStorage.clear());
  await reopen(page, link);
  check('lien reçu, rien changé avant : la maison est adoptée', (await gone(sofa)) && !(await page.$('.bandeau')) && /envoyée/.test(await textOf(page, '.message')), await textOf(page, '.message'));
  const original = page.getByRole('button', { name: 'Voir celle d’origine' });
  const chair = await page.evaluate(() => { const uid = __viewer.layout.items().find((p) => p.def.slot === 'chair').uid; __viewer.layout.remove(uid); return uid; });
  await original.click();
  await pause(page, 400);
  check('« Voir celle d’origine », même après une retouche', !(await gone(sofa)) && !(await gone(chair)));
  await page.keyboard.press(UNDO);
  await page.keyboard.press(UNDO);
  await pause(page, 400);
  await reopen(page, visitUrl);
  check('et retrouvée en revenant', (await gone(sofa)) && !(await gone(chair)));
  await reopen(page, link);
  check('le lien de sa propre maison : rien à annuler', /envoyée/.test(await textOf(page, '.message')) && !(await original.count()), await textOf(page, '.message'));
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  await houseReady(page);
  const mine = await page.evaluate(() => { const uid = __viewer.layout.items().find((p) => p.def.slot === 'chair').uid; __viewer.layout.remove(uid); return uid; });
  await reopen(page, link);
  await pause(page, 6000);
  check('lien reçu avec des changements à soi : la question reste jusqu’à la réponse', /envoyée/.test(await textOf(page, '.bandeau')), await textOf(page, '.bandeau'));
  await page.getByRole('button', { name: 'Revenir à la mienne' }).click();
  await pause(page, 400);
  check('« Revenir à la mienne »', !(await gone(sofa)) && (await gone(mine)) && !(await page.$('.bandeau')));
  check('le lien quitte l’adresse une fois la réponse donnée', !page.url().includes('a='));
  await page.evaluate((hash) => { window.location.hash = hash; }, new URL(link).hash);
  await page.waitForSelector('.bandeau', { timeout: 60000 }).catch(() => {});
  check('le même lien se rouvre', await gone(sofa));
  await page.reload();
  await houseReady(page);
  await pause(page, 700);
  check('recharger avant d’avoir répondu rouvre la maison reçue', (await gone(sofa)) && !!(await page.$('.bandeau')));
  await reopen(page, link);
  await page.getByRole('button', { name: 'Garder celle-ci' }).click();
  await pause(page, 400);
  await reopen(page, visitUrl);
  check('« Garder celle-ci »', (await gone(sofa)) && !(await gone(mine)));
  await reopen(page, link.slice(0, -14));
  check('lien coupé : on le dit', /lisible/.test(await textOf(page, '.message')), await textOf(page, '.message'));
  check('liens : aucune erreur en console', !messages.some((m) => !m.startsWith('warning')), messages);
  await context.close();
}

// ------------------------------------------------------------------ pannes
async function failures() {
  const { context, page } = await openPage(browser, profile([1024, 768]));
  await page.addInitScript(() => { Storage.prototype.setItem = () => { throw new DOMException('refusé', 'SecurityError'); }; });
  await page.route(/furniture\/(canape|tapis)[^/]*\.glb/, (route) => route.abort());
  await page.goto(visitUrl);
  await houseReady(page);
  await pause(page, 900);
  check('meubles introuvables : on le dit', /pu être chargé/.test(await textOf(page, '.message')), await textOf(page, '.message'));
  check('rien changé : pas d’alerte d’enregistrement', !(await page.$('.bandeau')));
  await page.evaluate(() => { const L = __viewer.layout; L.remove(L.items().find((p) => p.def.slot === 'chair').uid); });
  await pause(page, 500);
  check('enregistrement refusé : on le dit, et le lien est proposé', /enregistre/.test(await textOf(page, '.bandeau')), await textOf(page, '.bandeau'));
  await context.close();
}

// ------------------------------------------------------------------ réseau lent
async function slowly() {
  const { context, page, messages } = await openPage(browser, profile([1280, 800]));
  const cdp = await context.newCDPSession(page);
  await cdp.send('Network.enable');
  await cdp.send('Network.emulateNetworkConditions', { offline: false, ...SLOW });
  await page.goto(visitUrl);
  await page.waitForSelector('.chargement.fini', { state: 'attached', timeout: 60000 });
  const seen = () => page.evaluate((large) => ({
    all: __viewer.layout.items().length,
    garden: __viewer.layout.items().filter((p) => p.def.category === 'outdoor' && Math.max(...p.def.dimensions) >= large).length,
    moving: !!document.querySelector('.emmenage [role=progressbar]'),
  }), LARGE);
  const first = await seen();
  await houseReady(page);
  await pause(page);
  const last = await seen();
  check('réseau lent : la maison se montre avant la fin, et on le dit', first.all < last.all && first.moving && !last.moving, [first.all, last.all, first.moving, last.moving]);
  check('réseau lent : les arbres et les haies sont déjà là', first.garden === last.garden, [first.garden, last.garden]);
  // Une matière montrée avant son image serait noire : three.js s'en plaint.
  check('réseau lent : rien à dire en console', !messages.length, messages.slice(0, 3));
  await context.close();
}

// ------------------------------------------------------------------ moteur
async function engine() {
  const desktop = await visit(profile([1440, 900]));
  const { page } = desktop;
  const programs = () => page.evaluate(() => __viewer.renderer.info.programs.length);
  const ready = await programs();
  await page.evaluate(() => __viewer.setLampMode('on'));
  await pause(page, 800);
  check('allumer les lampes ne prépare rien de plus', (await programs()) === ready, [ready, await programs()]);

  const chosen = () => page.evaluate(() => [!!document.querySelector('.barre-meuble'), __viewer.getSelectedUid()]);
  const closes = async (name, uid, hide) => {
    await page.evaluate((u) => { __viewer.selectUid(u); __viewer.events.onSelectFurniture(u); }, uid);
    await pause(page);
    const before = await chosen();
    await page.evaluate(hide);
    await pause(page, 900);
    check(name, before[0] && before[1] && !(await chosen())[0] && !(await chosen())[1], { before, after: await chosen() });
  };
  await closes('meubles cachés : la barre du meuble se ferme', await page.evaluate(() => { __viewer.setFocusLevel(0); return __ui.sofa; }), () => __viewer.setFurnished(false));
  await page.evaluate(() => { __viewer.setFurnished(true); __viewer.setFocusLevel(1); });
  await pause(page, 900);
  await closes('étage retiré : la barre de son meuble se ferme', await page.evaluate(() => __viewer.layout.items().find((p) => p.def.slot === 'bed' && p.item.level === 1).uid), () => __viewer.setFocusLevel(0));

  // Étage soulevé, un meuble bouge au rez-de-chaussée, puis on monte à pied.
  const strays = await page.evaluate(async () => {
    const v = __viewer, { x, z } = v.layout.get(__ui.sofa).node.position;
    v.layout.moveTo(__ui.sofa, x + 0.02, z);
    v.setMode('walk');
    v.goTo(v.plan.levels.find((l) => l.index === 1).rooms[0].id);
    await new Promise((go) => { setTimeout(go, 600); });
    const bulbs = v.layout.items().filter((p) => p.def.light).map((p) => p.node.localToWorld(v.camera.position.clone().set(...p.def.light.at)));
    v.layout.undo();
    return v.lighting.lamps.slots.map(({ light }) => light).filter((l) => l.intensity > 0).map((l) => Math.min(...bulbs.map((b) => b.distanceTo(l.position)))).map((d) => Math.round(d * 1000) / 1000);
  });
  check('à l’étage, chaque lampe éclaire d’où elle est', strays.length > 0 && strays.every((d) => d < 0.001), strays);

  const mirrored = await page.evaluate(async () => {
    const v = __viewer, { node } = v.mirrors.panes[0], { item } = v.layout.items().find((p) => p.node === node), before = v.renderer.info.programs.length;
    const front = v.mirrors.panes[0].normal.clone().transformDirection(node.matrixWorld), at = node.getWorldPosition(front.clone());
    v.teleport(at.x + front.x * 1.3, v.house.floorY(item.level), at.z + front.z * 1.3);
    v.lookAt(item.uid);
    const reflects = () => v.mirrors.panes.some((p) => p.mesh.material.type === 'ShaderMaterial');
    for (let i = 0; i < 40 && !reflects(); i++) await new Promise((go) => { setTimeout(go, 500); });
    return { reflected: reflects(), more: v.renderer.info.programs.length - before };
  });
  // Un seul de plus : celui de la glace.
  check('devant un miroir : la pièce s’y reflète, sans rien préparer d’autre', mirrored.reflected && mirrored.more <= 1, mirrored);
  const seen = await steadyImage(page);
  await page.evaluate(async () => {
    const { renderer } = __viewer, lost = renderer.getContext().getExtension('WEBGL_lose_context');
    const back = new Promise((go) => { renderer.domElement.addEventListener('webglcontextrestored', go, { once: true }); });
    lost.loseContext();
    await new Promise((go) => { setTimeout(go, 400); });
    lost.restoreContext();
    await back;
  });
  const change = apart(seen, await steadyImage(page));
  check('carte graphique perdue puis rendue, devant un miroir : même image', change < SAME_IMAGE, change);
  await desktop.context.close();

  const phone = await visit(profile([390, 844], true));
  const cdp = await phone.context.newCDPSession(phone.page);
  await phone.page.evaluate(() => { __viewer.lookAt(__ui.sofa); __viewer.selectUid(__ui.sofa); });
  await pause(phone.page, 1500);
  const where = () => phone.page.evaluate(() => ({ spot: __ui.spot(__ui.sofa).join(), distance: __ui.distance() }));
  const from = await where();
  const [x, y] = await phone.page.evaluate(() => __ui.screenOf(__ui.sofa));
  const touch = (type, points) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: points.map(([px, py], finger) => ({ x: px, y: py, id: finger })) });
  await touch('touchStart', [[x, y]]);
  await touch('touchStart', [[x, y], [x + 40, y + 40]]);
  for (let i = 1; i <= 10; i++) { await touch('touchMove', [[x - i * 6, y - i * 6], [x + 40 + i * 6, y + 40 + i * 6]]); await pause(phone.page, 30); }
  await touch('touchEnd', []);
  await pause(phone.page, 600);
  const to = await where();
  check('pincer sur un meuble approche la maison sans le déplacer', to.spot === from.spot && to.distance < from.distance * 0.9, { from, to });
  await phone.context.close();
}

/** Les gestes d'un visiteur neuf, un par un. */
const newcomer = () => visitor(
  { browserVisit: visit, reopen, openTab, pause, check, profile, visitUrl, origin: new URL(site.url).origin, textOf, undoKey: UNDO },
  JSON.parse(readFileSync(`public/data/plans/${id}.json`, 'utf8')),
);

const parts = { souris: () => screens('souris', MOUSE, false), tactile: () => screens('tactile', TOUCH, true), accueil: home, clavier: keyboard, liens: links, visiteur: newcomer, pannes: failures, lent: slowly, moteur: engine };
for (const [name, run] of Object.entries(parts).filter(([part]) => !only || part === only)) {
  try {
    await run();
  } catch (error) {
    check(`${name} : interrompu`, false, String(error.message).split('\n')[0]);
  }
}
await browser.close();
site.stop();
for (const { name, ok, info } of results) console.log(`${ok ? '✔' : '✘'} ${name}${ok || info === undefined ? '' : ` ${JSON.stringify(info)}`}`);
const failed = results.filter((r) => !r.ok).length;
console.log(failed ? `\n${failed} échec(s). Captures : ${out}/` : `\n${results.length} vérifications, aucun échec.`);
process.exit(failed ? 1 : 0);
