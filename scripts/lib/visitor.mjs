/**
 * Ce qu'a fait un visiteur neuf, et qui n'allait pas : ajouter un meuble vu d'en haut, vider puis remettre la maison, tirer une lampe
 * hors de sa console, chercher avec ses mots, repasser à pied, foncer dans des tabourets, envoyer la maison de nuit.
 * Les gestes passent par l'écran ; `__viewer` ne sert qu'à lire le résultat.
 */

const DESKTOP = [1440, 900];
/** Marche tout droit vers le jardin : relevé de la place toutes les 100 ms. Arrêté plus longtemps que ça, on se croit bloqué (ms). */
const [EVERY, STUCK] = [100, 500];
/** Mots d'un particulier, et ce qu'il doit trouver en premier. */
const WORDS = [['canapé bleu', /canapé/i], ['sofa', /canapé/i], ['fauteil', /fauteuil/i], ['tv', /tv|télé/i], ['frigo', /réfrigérateur|frigo/i], ['lampe de chevet', /lampe/i]];
/** Meubles d'entrée : jamais proposés d'abord au séjour ni dans une chambre. */
const HALLWAY = /porte-manteau|patère|parapluie|entrée/i;

const inside = ([x, y], polygon) => polygon.reduce((odd, [ax, ay], i) => {
  const [bx, by] = polygon[(i + 1) % polygon.length];
  return (ay > y) !== (by > y) && x < ((bx - ax) * (y - ay)) / (by - ay) + ax ? !odd : odd;
}, false);

/** Lectures et gestes communs, au-dessus des outils de smoke-interface.mjs. */
function kitOf(tools, plan) {
  const { openTab, pause, textOf } = tools;
  const placeOf = ({ level, at }) => plan.levels.find((l) => l.index === level)?.rooms.find((r) => inside(at, r.polygon))?.id
    ?? plan.yard.areas.find((a) => inside(at, a.polygon))?.name ?? 'jardin';
  /** Où est un meuble : sur le plan, au-dessus du sol de son étage, et son milieu à l'écran. */
  const itemOf = (page, uid) => page.evaluate((u) => {
    const v = __viewer, { node, def, item: { level, at } } = v.layout.get(u), p = node.getWorldPosition(node.position.clone());
    const z = p.y - v.house.floorY(level);
    p.y += def.dimensions[1] / 2;
    p.project(v.camera);
    const r = v.renderer.domElement.getBoundingClientRect();
    return { level, at, z: Math.round(z * 100) / 100, screen: [r.left + ((p.x + 1) / 2) * r.width, r.top + ((1 - p.y) / 2) * r.height] };
  }, uid);
  const selected = (page) => page.evaluate(() => __viewer.getSelectedUid());
  const search = async (page, words) => {
    await openTab(page, 'meubles');
    await page.fill('.catalogue input', words);
    await pause(page, 150);
  };
  return {
    ...tools, placeOf, itemOf, selected, search,
    /** Place exacte de chaque meuble que l'on voit. */
    places: (page) => page.evaluate(() => Object.fromEntries(__viewer.layout.items().filter(({ uid }) => !__viewer.layout.isHidden(uid))
      .map(({ uid, node: { position: p, rotation: r } }) => [uid, [p.x, p.y, p.z, r.y].map((v) => Math.round(v * 1000) / 1000).join()]))),
    tiles: (page) => page.evaluate(() => [...document.querySelectorAll('.catalogue .tuile b')].map((b) => b.textContent)),
    mode: (page, name) => page.locator('.quai').getByText(name, { exact: true }).click(),
    /** Cherche un meuble et clique sa vignette. Rend sa place, et ce que le site en dit. */
    add: async (page, name) => {
      await search(page, name);
      const before = await selected(page);
      await page.locator('.catalogue .tuile').filter({ hasText: name }).first().click();
      await pause(page, 1400);
      const [uid, said] = [await selected(page), await textOf(page, '.message')];
      if (!uid || uid === before) return { name, uid: null, said };
      const item = await itemOf(page, uid);
      const seen = await page.evaluate(([x, y]) => !!document.elementFromPoint(x, y)?.closest('.scene'), item.screen);
      return { name, uid, said, where: placeOf(item), at: item.at, seen };
    },
  };
}
/** Ce qui n'est pas à la même place dans les deux relevés. */
const apart = (one, other) => [...new Set([...Object.keys(one), ...Object.keys(other)])].filter((uid) => one[uid] !== other[uid]);

/** Nom d'un meuble, et où il doit aller quand on l'ajoute sans choisir de pièce. */
const ADDED = [
  ['Table de jardin en teck', ['terrasse']], ['Barbecue boule à charbon', ['terrasse']], ['Pergola et sa vigne', ['jardin']],
  ['Trampoline avec filet', ['jardin']], ['Canapé 2 places cannelé', ['sejour']], ['Bouquet de pivoines', ['sejour', 'cuisine', 'ch1']],
];
/** Mur du jardin de la maison (m) : au-delà, on est derrière elle. */
const BEHIND = 4;

async function fromAbove(kit) {
  const { browserVisit, profile, places, add, check, pause, undoKey } = kit;
  const { page, messages } = await browserVisit(profile(DESKTOP));
  const start = await places(page);
  for (const [name, wanted] of ADDED) {
    const got = await add(page, name);
    check(`vu d’en haut, « ${name} » : ${wanted[0]}, et on le voit`, wanted.includes(got.where) && (got.where !== 'jardin' || got.at[1] > BEHIND) && got.seen, got);
    if (got.uid) await page.keyboard.press(undoKey);
    await pause(page, 400);
  }
  const sofas = () => page.evaluate(() => __viewer.layout.items().filter((p) => p.def.slot === 'sofa').map((p) => p.uid));
  const had = await sofas();
  const big = await add(page, 'Canapé capitonné velours');
  const swap = page.locator('.message button', { hasText: 'Remplacer' });
  const offered = !big.uid && (await swap.count()) === 1;
  if (offered) await swap.click();
  await pause(page, 1200);
  check('un canapé de trop : on propose de remplacer celui du séjour', offered && (await sofas()).length === had.length, { big, had, now: await sofas() });
  if (offered) await page.keyboard.press(undoKey);
  await pause(page, 500);
  const left = apart(start, await places(page));
  check('annuler chaque ajout rend la maison d’avant', !left.length, left);
  check('ajouts vus d’en haut : aucune erreur en console', !messages.some((m) => !m.startsWith('warning')), messages);
}

/** Au-delà, la maison n'est pas vraiment vide : ne restent que les équipements fixés, les arbres et les haies. */
const BARE = 80;

async function emptied(kit) {
  const { browserVisit, reopen, openTab, profile, visitUrl, places, add, search, check, pause, undoKey } = kit;
  const { page } = await browserVisit(profile(DESKTOP), `${visitUrl}?piece=sejour`);
  const bunch = await add(page, 'Bouquet de pivoines');
  await search(page, '');
  const before = await places(page);
  const press = async (name, wait) => { await page.getByRole('button', { name }).click(); await pause(page, wait); };
  await press('Partir d’une maison vide', 1200);
  const bare = Object.keys(await places(page));
  check('maison vide : les ajouts du visiteur sont rangés aussi', bunch.uid && !bare.includes(bunch.uid) && bare.length < BARE, [bunch, bare.length]);
  await press('Remettre les meubles', 2500);
  const lost = apart(before, await places(page));
  check('remettre les meubles : tout est revenu, à sa place', !lost.length, lost);
  await page.keyboard.press(undoKey);
  await pause(page, 900);
  check('et « Annuler » revide la maison', Object.keys(await places(page)).length === bare.length);
  await reopen(page, visitUrl);
  await openTab(page, 'meubles');
  await press('Remettre les meubles', 2500);
  const later = apart(before, await places(page));
  check('même après avoir rechargé la page', !later.length, later);
}

async function words(kit) {
  const { browserVisit, profile, visitUrl, search, tiles, check, pause } = kit;
  const { page } = await browserVisit(profile(DESKTOP), `${visitUrl}?piece=sejour`);
  for (const [word, wanted] of WORDS) {
    await search(page, word);
    const found = await tiles(page);
    check(`recherche « ${word} »`, wanted.test(found[0] ?? ''), found.slice(0, 4));
  }
  await search(page, '');
  const living = await tiles(page);
  check('pour le séjour : un canapé d’abord, rien d’une entrée', /canapé/i.test(living[0] ?? '') && !living.some((n) => HALLWAY.test(n)), living);
  await page.evaluate(() => __viewer.goTo('ch1'));
  await pause(page, 900);
  const bedroom = await tiles(page);
  check('pour une chambre : un lit d’abord, rien d’une entrée', /lit/i.test(bedroom[0] ?? '') && !bedroom.some((n) => HALLWAY.test(n)), bedroom);
}

/** Gestes de la souris (px) sur la lampe de la console, et hauteur où elle est encore posée dessus (m). */
const PULLS = [[0, 90], [-60, 120], [90, 40], [0, -90]];
const ON_TOP = 0.5;

/** La lampe tirée hors de sa console reste dessus, ou tombe là où on peut la reprendre. */
async function dragLamp(kit) {
  const { browserVisit, openTab, profile, visitUrl, itemOf, selected, check, pause, undoKey } = kit;
  const { page } = await browserVisit(profile(DESKTOP), `${visitUrl}?piece=sejour`);
  await openTab(page, null);
  const uid = 'sejour_console_lampe';
  for (const [dx, dy] of PULLS) {
    await page.evaluate((u) => { __viewer.goTo('sejour'); __viewer.lookAt(u); }, uid);
    await pause(page, 700);
    const from = await itemOf(page, uid);
    await page.mouse.move(...from.screen);
    await page.mouse.down();
    await page.mouse.move(from.screen[0] + dx, from.screen[1] + dy, { steps: 12 });
    await page.mouse.up();
    await pause(page, 600);
    const to = await itemOf(page, uid);
    await page.evaluate(() => { __viewer.selectUid(null); __viewer.events.onSelectFurniture(null); });
    await page.mouse.click(...to.screen);
    await pause(page, 400);
    const caught = await selected(page);
    check(`lampe tirée de ${dx}, ${dy} px : sur la console, ou là où on peut la reprendre`, to.z > ON_TOP || caught === uid, { from, to, caught });
    if (await page.evaluate(() => __viewer.layout.canUndo)) await page.keyboard.press(undoKey);
    await pause(page, 300);
  }
}

async function backOnFoot(kit) {
  const { browserVisit, profile, visitUrl, mode, check, pause } = kit;
  const { page } = await browserVisit(profile(DESKTOP), `${visitUrl}?piece=ch1`);
  const spot = () => page.evaluate(() => { const { level, at, yaw } = __viewer.place; return { level, at, yaw }; });
  const hold = async (key, ms) => { await page.keyboard.down(key); await pause(page, ms); await page.keyboard.up(key); };
  await page.focus('.scene');
  await hold('ArrowUp', 700);
  await hold('ArrowLeft', 300);
  await pause(page, 400);
  const left = await spot();
  const near = (a, b) => a.level === b.level && Math.hypot(a.at[0] - b.at[0], a.at[1] - b.at[1]) < 0.05 && Math.abs(a.yaw - b.yaw) < 0.02;
  const back = async (name) => {
    await pause(page, 1200);
    await mode(page, 'À pied');
    await pause(page, 900);
    check(name, near(left, await spot()), [left, await spot()]);
  };
  await mode(page, 'D’en haut');
  await back('« D’en haut » puis « À pied » : on revient où l’on était');
  await page.focus('.scene');
  await page.keyboard.press('Escape');
  await back('pareil en quittant la marche avec Échap');
}

/** Tout droit de la porte d'entrée au jardin : la cuisine commence ici, et la porte du jardin est là (m, sur le plan). */
const [KITCHEN, GARDEN_DOOR] = [0.8, 3];

async function lowStools(kit) {
  const { browserVisit, openTab, profile, mode, check, pause } = kit;
  const { page } = await browserVisit(profile(DESKTOP));
  const put = await page.evaluate(async () => {
    const L = __viewer.layout;
    for (const uid of ['cuisine_tabouret_1', 'cuisine_tabouret_2']) L.remove(uid);
    const uids = [await L.add('tabouret_haut', { level: 0, at: [0.13, 1.68], rot: 0 }), await L.add('tabouret_haut', { level: 0, at: [0.13, 2.1], rot: 0 })];
    return uids.map((uid) => L.get(uid)?.item.at);
  });
  await openTab(page, null);
  await mode(page, 'À pied');
  await pause(page, 600);
  await page.focus('.scene');
  const track = [];
  await page.keyboard.down('ArrowUp');
  for (let t = 0; t < 9000 && (track.at(-1)?.[1] ?? 0) < GARDEN_DOOR; t += EVERY) {
    track.push(await page.evaluate(() => [...__viewer.place.at, performance.now()]));
    await pause(page, EVERY);
  }
  await page.keyboard.up('ArrowUp');
  let [still, longest] = [0, 0];
  for (let i = 1; i < track.length; i++) {
    const [[x0, y0, t0], [x, y, t]] = [track[i - 1], track[i]];
    still = Math.hypot(x - x0, y - y0) > 0.01 ? 0 : still + t - t0;
    // Devant la porte fermée, on attend qu'elle s'ouvre : seule la cuisine compte.
    if (y > KITCHEN) longest = Math.max(longest, still);
  }
  check('deux tabourets sur le chemin du jardin : on les contourne', track.at(-1)[1] >= GARDEN_DOOR && longest < STUCK, { put, end: track.at(-1), longest });
}

async function nightLink(kit) {
  const { browserVisit, reopen, openTab, profile, visitUrl, origin, check, pause } = kit;
  const { context, page } = await browserVisit(profile(DESKTOP));
  await context.grantPermissions(['clipboard-read', 'clipboard-write'], { origin });
  /** Moment coché, ciel et heure, comme on les lit à l'écran. */
  const evening = async () => {
    await openTab(page, 'lumiere');
    return page.evaluate(() => ['.moments [aria-checked="true"]', '.heure b'].map((s) => document.querySelector(s)?.textContent ?? '').concat(document.querySelector('.visite').dataset.ciel).join(' | '));
  };
  const usual = await evening();
  await page.getByRole('radio', { name: 'Soir', exact: true }).click();
  await pause(page, 700);
  const chosen = await evening();
  await page.getByRole('button', { name: 'Partager' }).click();
  await pause(page, 600);
  const link = await page.evaluate(() => navigator.clipboard.readText());
  await reopen(page, page.url());
  check('recharger la page garde l’heure choisie', chosen !== usual && (await evening()) === chosen, [usual, chosen, await evening()]);
  await page.evaluate(() => localStorage.clear());
  await reopen(page, link);
  check('celui qui reçoit le lien voit la maison à la même heure', (await evening()) === chosen, [chosen, await evening()]);
  await reopen(page, visitUrl);
  check('sans heure dans l’adresse : l’heure habituelle', (await evening()) === usual, [usual, await evening()]);
}

/** `tools` : de quoi ouvrir une visite et noter une vérification ; `plan` : le plan léger de la maison. */
export async function visitor(tools, plan) {
  for (const scenario of [fromAbove, emptied, words, dragLamp, backOnFoot, lowStools, nightLink]) {
    const opened = [];
    const browserVisit = async (...args) => {
      const visit = await tools.browserVisit(...args);
      opened.push(visit.context);
      return visit;
    };
    try {
      await scenario(kitOf({ ...tools, browserVisit }, plan));
    } catch (error) {
      tools.check(`visiteur, ${scenario.name} : interrompu`, false, String(error.message).split('\n')[0]);
    } finally {
      for (const context of opened) await context.close();
    }
  }
}
