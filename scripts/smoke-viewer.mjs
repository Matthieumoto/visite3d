#!/usr/bin/env node
/**
 * Test de fumée du site dans Chrome, sans carte graphique (SwiftShader) :
 *   npm run build && npm run smoke -- [vm3562] [--out dossier] [--gpu]
 *
 * Pour chaque profil (ordinateur 1440×900, téléphone 375×812 avec un processeur 4 fois plus lent) :
 *  - accueil et liste des biens : ouverts sans erreur, rien ne dépasse de l'écran, le lien mène à la visite ;
 *  - dans chaque style et chaque ambiance, aucun meuble ne touche un mur ni un autre meuble ;
 *  - retirer, remettre, remplacer, glisser contre un mur (butée), pivoter, vider, remeubler, recharger ;
 *  - par l'interface : choisir un meuble et le teindre, en ajouter un, peindre un mur, poser une ambiance, annuler, partager ;
 *  - visite à pied : avancer, ouvrir une porte ;
 *  - images/s, captures et erreurs de console.
 * Sort en code 1 si une vérification échoue. `--gpu` : carte graphique du Mac, bien plus rapide.
 */
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { PROFILES, houseReady, launch, openPage, serveSite } from './lib/browser.mjs';

const args = process.argv.slice(2);
const outIdx = args.indexOf('--out');
const out = outIdx >= 0 ? args[outIdx + 1] : 'blender/exports/smoke';
const id = args.find((a, i) => !a.startsWith('--') && (outIdx < 0 || i !== outIdx + 1)) ?? 'vm3562';
mkdirSync(out, { recursive: true });

const site = await serveSite(4179);
const browser = await launch(args.includes('--gpu'));
const report = { id, profiles: {} };
let failed = false;

/** Fonctions ajoutées à la page : contrôles indépendants du moteur d'aménagement. */
const pageHelpers = () => {
  const L = window.__viewer.layout;
  const SEATS = ['chair', 'stool', 'desk_chair', 'bench'], TABLES = ['dining_table', 'desk', 'kitchen_base', 'console', 'dresser'];
  const visible = () => L.items().filter((p) => p.node.visible && !L.isHidden(p.uid) && (p.def.mount ?? 'floor') === 'floor');
  /** Ce que le meuble occupe au sol : son emprise, ou les pieds d'un parasol et d'un arbre, les bras d'un canapé d'angle (`feet`, y du plan = -z). */
  const footprint = (p) => {
    const c = Math.cos(p.node.rotation.y), s = Math.sin(p.node.rotation.y), { x, z } = p.node.position;
    const boxes = p.def.feet?.map(([u, v, w, d]) => [u, -v, w / 2, d / 2]) ?? [[0, 0, ...p.half]];
    return boxes.map(([u, v, hx, hz]) => ({
      axes: [[c, -s], [s, c]],
      points: [[hx, hz], [hx, -hz], [-hx, -hz], [-hx, hz]].map(([a, b]) => [x + (u + a) * c + (v + b) * s, z - (u + a) * s + (v + b) * c]),
    }));
  };
  /** Profondeur de recouvrement de deux meubles (m) ; 0 s'ils ne se touchent pas. */
  const depth = (a, b) => Math.max(...footprint(a).flatMap((A) => footprint(b).map((B) => overlap(A, B))));
  const overlap = (A, B) => {
    return Math.max(0, Math.min(...[...A.axes, ...B.axes].map(([ux, uz]) => {
      const span = (points) => { const t = points.map(([x, z]) => x * ux + z * uz); return [Math.min(...t), Math.max(...t)]; };
      const [a0, a1] = span(A.points), [b0, b1] = span(B.points);
      return Math.min(a1, b1) - Math.max(a0, b0);
    })));
  };
  const tucked = (a, b) => (SEATS.includes(a.def.slot) && TABLES.includes(b.def.slot)) || (SEATS.includes(b.def.slot) && TABLES.includes(a.def.slot));
  /** Un parasol passe par le trou au milieu d'une table de jardin. */
  const pierced = (a, b) => [a, b].some((p) => p.def.slot === 'outdoor_table') && [a, b].some((p) => p.def.slot === 'outdoor_decor' && p.def.feet?.length === 1)
    && Math.hypot(a.node.position.x - b.node.position.x, a.node.position.z - b.node.position.z) < 0.05;
  window.__smoke = {
    wallHits: () => visible().filter((p) => L.collides(p, p.node.position.x, p.node.position.z, p.node.rotation.y)).map((p) => p.uid),
    overlaps: () => {
      const all = visible(), hits = [];
      all.forEach((a, i) => all.slice(i + 1).forEach((b) => {
        if (a.item.level === b.item.level && !tucked(a, b) && !pierced(a, b) && depth(a, b) > 0.03) hits.push(`${a.uid}×${b.uid}`);
      }));
      return hits;
    },
    /** Position à l'écran du centre d'un meuble, pour cliquer dessus comme un visiteur. */
    screenOf: (uid) => {
      const v = window.__viewer, node = L.get(uid).node, p = node.getWorldPosition(node.position.clone());
      p.y += 0.4;
      p.project(v.camera);
      const r = v.renderer.domElement.getBoundingClientRect();
      return { x: r.left + ((p.x + 1) / 2) * r.width, y: r.top + ((1 - p.y) / 2) * r.height };
    },
  };
};

/** Ce qui dépasse de l'écran, et les boutons trop petits pour le doigt (sauf sur les plans : la liste des pièces les double). */
const layoutFlaws = () => {
  const wide = document.documentElement.scrollWidth > innerWidth + 1 ? [`page large de ${document.documentElement.scrollWidth} px`] : [];
  const small = [...document.querySelectorAll('button, a[href]')].filter((el) => {
    const { width, height } = el.getBoundingClientRect();
    return el.checkVisibility() && width > 0 && !el.closest('p, svg') && Math.min(width, height) < 24;
  }).map((el) => `petit : ${el.getAttribute('aria-label') ?? el.textContent.trim().slice(0, 30)}`);
  return [...wide, ...small];
};

const framesPerSecond = () => new Promise((resolve) => {
  let n = 0;
  const start = performance.now();
  const next = () => {
    n++;
    const spent = performance.now() - start;
    if (spent < 5000) requestAnimationFrame(next);
    else resolve(Math.round((n / spent) * 10000) / 10);
  };
  requestAnimationFrame(next);
});

async function testProfile(name, profile, cpu) {
  const r = { checks: [], console: [] };
  report.profiles[name] = r;
  const check = (title, ok, info) => {
    r.checks.push({ name: title, ok: !!ok, ...(info !== undefined && { info }) });
    if (!ok) failed = true;
  };
  const { context, page, messages } = await openPage(browser, profile, { cpu });
  r.console = messages;
  await context.grantPermissions(['clipboard-read', 'clipboard-write'], { origin: new URL(site.url).origin });
  const shot = (title) => page.screenshot({ path: join(out, `${name}-${title}.png`) });
  const button = (label) => page.getByRole('button', { name: label, exact: true }).first();
  const inPage = (run, arg) => page.evaluate(run, arg);
  const tap = ({ x, y }) => (profile.hasTouch ? page.touchscreen.tap(x, y) : page.mouse.click(x, y));
  const ready = async () => {
    await houseReady(page);
    await inPage(pageHelpers);
  };
  const openTab = async (label) => {
    if ((await button(label).getAttribute('aria-expanded')) !== 'true') await button(label).click();
  };

  // 1. Accueil et liste des biens.
  await page.goto(site.url);
  await page.getByRole('heading', { level: 1 }).waitFor();
  await page.waitForTimeout(1500);
  check('accueil : rien ne dépasse', !(await inPage(layoutFlaws)).length, await inPage(layoutFlaws));
  await shot('0-accueil');
  await page.goto(`${site.url}#/biens`);
  await page.getByRole('heading', { level: 1 }).waitFor();
  check('liste des biens : rien ne dépasse', !(await inPage(layoutFlaws)).length, await inPage(layoutFlaws));
  await page.goto(site.url);
  await page.locator(`a[href*="#/bien/${id}"]`).first().click();
  await ready();
  check('de l’accueil à la visite', page.url().includes(`#/bien/${id}`));
  await page.waitForTimeout(700);
  await shot('1-arrivee');
  check('visite : rien ne dépasse', !(await inPage(layoutFlaws)).length, await inPage(layoutFlaws));

  // 2. Chaque style et chaque ambiance tiennent dans la maison.
  const { styles, ambiances } = await inPage(() => ({ styles: __viewer.layout.styles().map((s) => s.id), ambiances: __viewer.layout.ambiances().map((a) => a.id) }));
  // Le contrôle lui-même : un canapé poussé dans le meuble TV doit se voir.
  const caught = await inPage(() => {
    const L = __viewer.layout, sofa = L.get('sejour_sofa')?.node, media = L.get('sejour_media')?.node;
    if (!sofa || !media) return null;
    const home = sofa.position.clone();
    sofa.position.copy(media.position);
    const hits = __smoke.overlaps();
    sofa.position.copy(home);
    return hits.some((h) => h.includes('sejour_sofa') && h.includes('sejour_media'));
  });
  if (caught !== null) check('le contrôle des chevauchements voit un canapé dans le meuble TV', caught);
  const fits = async (title) => {
    const res = await inPage(() => ({ walls: __smoke.wallHits(), overlaps: __smoke.overlaps() }));
    check(`${title} : aucun meuble dans un mur`, !res.walls.length, res.walls);
    check(`${title} : aucun chevauchement`, !res.overlaps.length, res.overlaps);
  };
  for (const s of styles) {
    await inPage((style) => __viewer.layout.setStyle(style), s);
    await fits(`style ${s}`);
  }
  for (const a of ambiances) {
    await inPage((ambiance) => __viewer.layout.setAmbiance(ambiance), a);
    check(`ambiance ${a} : posée`, (await inPage(() => __viewer.layout.ambiance)) === a);
    await fits(`ambiance ${a}`);
  }
  await inPage(() => __viewer.layout.resetAll());

  // 3. Le moteur d'aménagement, sans l'interface.
  const removed = await inPage(async () => {
    const L = __viewer.layout;
    L.remove('sejour_plant');
    const hidden = L.isHidden('sejour_plant');
    await L.restore('sejour_plant');
    return [hidden, L.isHidden('sejour_plant')];
  });
  check('retirer puis remettre', removed[0] === true && removed[1] === false, removed);
  const swapped = await inPage(async () => {
    const L = __viewer.layout, now = L.get('sejour_armchair').def.id;
    const target = L.alternatives('sejour_armchair').map((d) => d.id).find((other) => other !== now);
    await L.replace('sejour_armchair', target);
    return { target, now: L.get('sejour_armchair').def.id };
  });
  check('remplacer le fauteuil', swapped.target && swapped.now === swapped.target, swapped);
  const slid = await inPage(() => {
    const L = __viewer.layout, p = L.get('sejour_coffee'), x0 = p.node.position.x;
    const moved = L.moveTo('sejour_coffee', x0 - 5, p.node.position.z);
    return { moved, x0, x1: p.node.position.x, walls: __smoke.wallHits() };
  });
  check('glisser : butée avant le mur', slid.moved && slid.x1 < slid.x0 && slid.x1 > -5 && !slid.walls.includes('sejour_coffee'), slid);
  const turned = await inPage(() => {
    const L = __viewer.layout, before = L.get('sejour_table').node.rotation.y, ok = L.rotate('sejour_table', 15);
    return { ok, by: L.get('sejour_table').node.rotation.y - before };
  });
  check('pivoter de 15°', turned.ok && Math.abs(turned.by - Math.PI / 12) < 1e-3, turned);
  check('pivoter le meuble TV de 90° contre le mur : refusé', (await inPage(() => __viewer.layout.rotate('sejour_media', 90))) === false);
  const stateOf = () => inPage(() => JSON.stringify(__viewer.layout.state));
  const before = await stateOf();
  await page.reload();
  await ready();
  check('recharger : modifications conservées', before === (await stateOf()));
  const emptied = await inPage(async () => {
    const L = __viewer.layout, shown = () => L.items().filter((p) => !L.isHidden(p.uid) && !p.item.fixed).length;
    await L.setEmptied(true);
    const empty = shown();
    await L.setEmptied(false);
    await L.refurnish();
    return { empty, full: shown() };
  });
  check('vider puis remeubler', emptied.empty === 0 && emptied.full >= 10, emptied);
  await inPage(() => __viewer.layout.resetAll());

  // 4. L'interface, comme un visiteur.
  await page.getByRole('radio', { name: 'D’en haut', exact: true }).click();
  await inPage(() => { __viewer.goTo('sejour'); });
  await page.waitForTimeout(1500);
  const sofa = await inPage(() => __smoke.screenOf('sejour_sofa'));
  await tap(sofa);
  await page.getByRole('toolbar').waitFor({ timeout: 20000 }).catch(() => {});
  check('toucher le canapé le choisit', (await inPage(() => __viewer.getSelectedUid())) === 'sejour_sofa', sofa);
  await button('Couleur et modèle').click();
  const shade = () => inPage(() => __viewer.layout.get('sejour_sofa').variant?.color);
  const shadeBefore = await shade();
  await page.locator('.fiche .bande button[aria-pressed="false"]').last().click();
  const shadeAfter = await shade();
  check('teindre le canapé', shadeAfter && shadeAfter !== shadeBefore, { shadeBefore, shadeAfter });
  await shot('2-fiche-meuble');
  await button('Annuler').click();
  check('annuler la teinte', (await shade()) === shadeBefore);
  await page.getByRole('button', { name: 'Tous les meubles' }).click();
  await page.locator('.catalogue input').first().fill('tapis');
  await page.locator('.catalogue .tuile').first().click();
  await page.waitForFunction(() => __viewer.layout.state.added.length === 1, null, { timeout: 30000 }).catch(() => {});
  check('ajouter un tapis depuis le catalogue', (await inPage(() => __viewer.layout.state.added.length)) === 1);
  await shot('3-tapis');
  await openTab('Couleurs');
  await page.locator('.volet .bande button[aria-pressed="false"]').nth(9).click();
  const painted = await inPage(() => ({ rooms: Object.keys(__viewer.layout.state.finishes), house: __viewer.layout.state.house }));
  check('peindre depuis le nuancier', painted.rooms.length > 0 || !!painted.house, painted);
  await shot('4-couleurs');
  await openTab('Ambiances');
  const tile = page.locator('.ambiance').nth(2);
  await tile.click();
  await page.waitForFunction(() => __viewer.layout.ambiance !== null, null, { timeout: 60000 }).catch(() => {});
  const mood = await inPage(() => __viewer.layout.ambiance);
  check('poser une ambiance', mood !== null, mood);
  await shot('5-ambiance');
  await openTab('Couleurs');
  await page.locator('.volet .bande button[aria-pressed="false"]').nth(4).click();
  check('changer une couleur garde l’ambiance', (await inPage(() => __viewer.layout.ambiance)) === mood && (await inPage(() => Object.keys(__viewer.layout.state.finishes).length > 0)));
  await openTab('Lumière');
  await page.getByRole('radio', { name: 'Soir', exact: true }).click();
  await page.waitForTimeout(800);
  await shot('6-soir');
  await button('Partager').click();
  await page.waitForTimeout(600);
  const link = await inPage(() => navigator.clipboard.readText());
  const friend = await openPage(browser, profile, { cpu });
  await friend.page.goto(link);
  await houseReady(friend.page);
  await friend.page.waitForTimeout(500);
  check('le lien rouvre le même aménagement', (await friend.page.evaluate(() => JSON.stringify(__viewer.layout.state))) === (await stateOf()), `${link.length} caractères`);
  await friend.context.close();

  // 5. À pied. Sur téléphone, le volet ouvert cache ce bouton : on le referme d'abord.
  await button('Fermer le volet').click();
  await page.getByRole('radio', { name: 'À pied', exact: true }).click();
  await page.waitForTimeout(1000);
  const feet = () => inPage(() => ({ x: __viewer.feet.x, z: __viewer.feet.z }));
  const start = await feet();
  if (profile.hasTouch) {
    const stick = await page.locator('.manette').boundingBox();
    await page.mouse.move(stick.x + stick.width / 2, stick.y + stick.height / 2);
    await page.mouse.down();
    await page.mouse.move(stick.x + stick.width / 2, stick.y + 4, { steps: 4 });
  } else await page.keyboard.down('ArrowUp');
  const walked = await page.waitForFunction((from) => Math.hypot(__viewer.feet.x - from.x, __viewer.feet.z - from.z) > 0.8, start, { timeout: 30000 }).then(() => true, () => false);
  if (profile.hasTouch) await page.mouse.up();
  else await page.keyboard.up('ArrowUp');
  check('avancer', walked, { start, end: await feet() });
  await shot('7-visite');
  const door = page.locator('.ouvrir-porte');
  await inPage(() => { const s = __viewer.feet; __viewer.teleport(0.13, s.y, 3.0, Math.PI); });
  await door.waitFor({ timeout: 10000 }).catch(() => {});
  const wasOpen = await door.getAttribute('aria-label').catch(() => null);
  await door.click().catch(() => {});
  await page.waitForTimeout(1500);
  check('ouvrir ou fermer une porte', wasOpen && (await door.getAttribute('aria-label')) !== wasOpen, wasOpen);

  r.fps = await inPage(framesPerSecond);
  r.renderer = await inPage(() => ({ ...__viewer.renderer.info.render, ...__viewer.renderer.info.memory }));
  check('aucune erreur en console', !messages.some((m) => !m.startsWith('warning')), messages);
  await context.close();
}

try {
  await testProfile('ordinateur', PROFILES.desktop, 1);
  await testProfile('telephone', PROFILES.mobile, 4);
} catch (error) {
  failed = true;
  console.error(error);
}
await browser.close();
site.stop();
writeFileSync(join(out, 'rapport.json'), JSON.stringify(report, null, 2));
for (const [name, r] of Object.entries(report.profiles)) {
  console.log(`\n== ${name} (${r.fps} img/s, rendu ${JSON.stringify(r.renderer)})`);
  for (const c of r.checks) console.log(`  ${c.ok ? '✔' : '✘'} ${c.name}${c.ok || c.info === undefined ? '' : ` ${JSON.stringify(c.info)}`}`);
}
console.log(`\nCaptures et rapport : ${out}/`);
process.exit(failed ? 1 : 0);
