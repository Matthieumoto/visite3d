#!/usr/bin/env node
/**
 * Test de fumée du viewer, sans GPU (Chrome headless + SwiftShader) :
 *   npm run build && npm run smoke -- [vm3562] [--out dossier]
 *
 * Pour chaque profil (desktop 1440×900, mobile 375×812 DPR 3 + CPU ×4) :
 *  - charge #/bien/<id>, attend l'aménagement ;
 *  - vérifie que, dans chaque style, aucun meuble ne touche un mur ni un autre meuble ;
 *  - retirer / remettre, remplacer, glisser contre un mur (butée), pivoter,
 *    vider / remeubler, changer de style, recharger (état conservé) ;
 *  - mesure les images/s (SwiftShader = rendu CPU : chiffre plancher, pas celui d'un téléphone) ;
 *  - captures et erreurs de console.
 * Sort en code 1 si une vérification échoue.
 */
import { createRequire } from 'node:module';
import { spawn } from 'node:child_process';
import { mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const require = createRequire(import.meta.url);
let chromium;
try { ({ chromium } = require('playwright')); } catch { ({ chromium } = require('playwright-core')); }

const args = process.argv.slice(2);
const id = args.find((a) => !a.startsWith('--')) ?? 'vm3562';
const outIdx = args.indexOf('--out');
const out = outIdx >= 0 ? args[outIdx + 1] : 'blender/exports/smoke';
mkdirSync(out, { recursive: true });

const port = 4179;
const server = spawn('npx', ['vite', 'preview', '--port', String(port), '--strictPort'], { stdio: 'pipe', detached: true });
const stopServer = () => { try { process.kill(-server.pid); } catch { /* déjà arrêté */ } };
process.on('exit', stopServer);
await new Promise((res, rej) => {
  server.stdout.on('data', (b) => String(b).includes(String(port)) && res());
  server.on('exit', (c) => rej(new Error('vite preview arrêté : ' + c)));
  setTimeout(() => rej(new Error('vite preview : délai dépassé')), 20000);
});

const browser = await chromium.launch({
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
});
const report = { id, profiles: {} };
let failed = false;
const check = (r, name, ok, info) => {
  r.checks.push({ name, ok: !!ok, ...(info !== undefined ? { info } : {}) });
  if (!ok) failed = true;
};

const profiles = [
  { name: 'desktop', viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1, cpu: 1 },
  { name: 'mobile-375', viewport: { width: 375, height: 812 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true, cpu: 4 },
];

// Code exécuté dans la page : emprises des meubles (repère du plan) et collisions.
const pageHelpers = () => {
  const L = window.__viewer.layout;
  const rect = (p) => {
    const r = p.node.rotation.y, c = Math.abs(Math.cos(r)), s = Math.abs(Math.sin(r));
    const [hx, hz] = p.half;
    return { uid: p.uid, level: p.item.level ?? 0, x: p.node.position.x, z: p.node.position.z, ex: hx * c + hz * s, ez: hx * s + hz * c };
  };
  const visible = () => L.items().filter((p) => p.node.visible && !L.isHidden(p.uid));
  window.__smoke = {
    wallHits: () => visible().filter((p) => L.collides(p, p.node.position.x, p.node.position.z, p.node.rotation.y)).map((p) => p.uid),
    overlaps: () => {
      const rs = visible().map(rect), hits = [];
      for (let i = 0; i < rs.length; i++) for (let j = i + 1; j < rs.length; j++) {
        const a = rs[i], b = rs[j];
        if (a.level !== b.level) continue; // niveaux différents : pas de chevauchement possible
        const ox = Math.min(a.x + a.ex, b.x + b.ex) - Math.max(a.x - a.ex, b.x - b.ex);
        const oz = Math.min(a.z + a.ez, b.z + b.ez) - Math.max(a.z - a.ez, b.z - b.ez);
        if (ox > 0.02 && oz > 0.02) hits.push(`${a.uid}×${b.uid}`);
      }
      return hits;
    },
    // Vue de dessus du séjour (centre des meubles), toit et étage masqués.
    topView: () => {
      const v = window.__viewer;
      v.setMode('orbit'); v.setAutoRotate(false); v.setFocusLevel(0); v.setRoofVisible(false);
      const ps = L.items().map((p) => p.node.getWorldPosition(p.node.position.clone()));
      const c = ps.reduce((a, b) => a.add(b), ps[0].clone().multiplyScalar(0)).multiplyScalar(1 / ps.length);
      const portrait = innerHeight > innerWidth;
      // Décale la cible pour que la pièce ne passe pas sous le panneau de droite (desktop) ou le dock (mobile).
      if (!portrait) { c.x += 1.6; c.z -= 0.5; } else c.z += 0.4;
      v.tween = null; v.orbit.target.copy(c); v.orbit.maxDistance = 200;
      // Focale longue = vue quasi orthogonale (peu de parallaxe sur les meubles hauts).
      v.camera.fov = 18; v.camera.updateProjectionMatrix();
      v.camera.position.set(c.x, c.y + (portrait ? 52 : 30), c.z + 0.01);
      v.orbit.update();
    },
    // Vue à hauteur d'yeux, même point de vue que la photo p07 de l'annonce : angle rue / est, vers la baie jardin.
    // Points fixes du plan (indépendants de l'aménagement) pour comparer avant / après.
    eyeView: (from = [-1.35, -3.35], to = [-3.7, 3.7]) => {
      const v = window.__viewer;
      v.setMode('walk');
      const w = ([x, y]) => { const [lx, lz] = L.toLocal(0, x, y); return L.items()[0].node.parent.localToWorld(new (L.items()[0].node.position.constructor)(lx, 0, lz)); };
      const a = w(from), b = w(to);
      v.feet.x = a.x; v.feet.z = a.z;
      v.yaw = Math.atan2(-(b.x - a.x), -(b.z - a.z)); v.pitch = -0.1;
    },
    // Position écran (px CSS) du centre d'un meuble, pour cliquer dessus comme un utilisateur.
    screenOf: (uid) => {
      const v = window.__viewer, n = L.get(uid).node;
      const p = n.getWorldPosition(n.position.clone()); p.y += 0.4;
      p.project(v.camera);
      const r = v.renderer.domElement.getBoundingClientRect();
      return { x: r.left + (p.x + 1) / 2 * r.width, y: r.top + (1 - p.y) / 2 * r.height };
    },
    footprints: () => Object.fromEntries(visible().map((p) => [p.uid, `${p.def.id} ${(p.half[0] * 2).toFixed(2)}×${(p.half[1] * 2).toFixed(2)}`])),
  };
  return true;
};

for (const prof of profiles) {
  const r = { checks: [], console: [] };
  report.profiles[prof.name] = r;
  const ctx = await browser.newContext({
    viewport: prof.viewport, deviceScaleFactor: prof.deviceScaleFactor, isMobile: prof.isMobile, hasTouch: prof.hasTouch,
  });
  const page = await ctx.newPage();
  page.on('console', (m) => (m.type() === 'error' || m.type() === 'warning') && r.console.push(`${m.type()}: ${m.text()}`));
  page.on('pageerror', (e) => r.console.push('pageerror: ' + e.message));
  if (prof.cpu > 1) {
    const cdp = await ctx.newCDPSession(page);
    await cdp.send('Emulation.setCPUThrottlingRate', { rate: prof.cpu });
  }
  const url = `http://localhost:${port}/#/bien/${id}`;
  const ready = async () => {
    await page.waitForFunction(() => window.__viewer?.layout?.items?.().length > 0, null, { timeout: 120000 });
    await page.waitForTimeout(1500);
    await page.evaluate(pageHelpers);
  };
  await page.goto(url);
  await page.evaluate(() => localStorage.clear());
  await page.reload();
  await ready();
  await page.screenshot({ path: join(out, `${prof.name}-1-chargement.png`) });

  // 1. Chaque style tient dans les emplacements.
  const styles = await page.evaluate(() => window.__viewer.layout.styles().map((s) => s.id));
  for (const s of styles) {
    await page.evaluate((s) => window.__viewer.layout.setStyle(s), s);
    await page.waitForTimeout(800);
    const res = await page.evaluate(() => ({ walls: __smoke.wallHits(), overlaps: __smoke.overlaps(), fp: __smoke.footprints() }));
    check(r, `style ${s} : aucun meuble dans un mur`, !res.walls.length, res.walls);
    check(r, `style ${s} : aucun chevauchement`, !res.overlaps.length, res.overlaps);
    r[`emprises_${s}`] = res.fp;
    await page.evaluate(() => __smoke.topView());
    await page.waitForTimeout(1200);
    await page.screenshot({ path: join(out, `${prof.name}-style-${s}-dessus.png`) });
    await page.evaluate(() => __smoke.eyeView());
    await page.waitForTimeout(1500);
    await page.screenshot({ path: join(out, `${prof.name}-style-${s}-visite.png`) });
    await page.evaluate(() => __viewer.setMode('orbit'));
  }
  await page.evaluate(() => window.__viewer.layout.setStyle('scandinave'));
  await page.waitForTimeout(800);

  // 2. Retirer / remettre.
  const rm = await page.evaluate(() => { const L = __viewer.layout; L.remove('sejour_plant'); const a = L.isHidden('sejour_plant'); L.restore('sejour_plant'); return [a, L.isHidden('sejour_plant')]; });
  check(r, 'retirer puis remettre', rm[0] === true && rm[1] === false, rm);

  // 3. Remplacer par un autre modèle du même emplacement.
  const rep = await page.evaluate(async () => {
    const L = __viewer.layout, alt = L.alternatives('sejour_armchair').map((d) => d.id);
    const target = alt.find((a) => a !== L.get('sejour_armchair').def.id);
    await L.replace('sejour_armchair', target);
    return { target, now: L.get('sejour_armchair').def.id };
  });
  check(r, 'remplacer le fauteuil', rep.target && rep.now === rep.target, rep);

  // 4. Glisser la table basse loin vers l'ouest : elle doit s'arrêter avant le mur (butée).
  const drag = await page.evaluate(() => {
    const L = __viewer.layout, p = L.get('sejour_coffee'), x0 = p.node.position.x;
    const moved = L.moveTo('sejour_coffee', x0 - 5, p.node.position.z);
    return { moved, x0, x1: p.node.position.x, walls: __smoke.wallHits() };
  });
  check(r, 'glisser : butée avant le mur', drag.moved && drag.x1 < drag.x0 && drag.x1 > -5 && !drag.walls.includes('sejour_coffee'), drag);

  // 5. Pivoter (la table à manger a de la place autour d'elle).
  const rot = await page.evaluate(() => { const L = __viewer.layout; const a = L.get('sejour_table').node.rotation.y; const ok = L.rotate('sejour_table', 15); return { ok, d: L.get('sejour_table').node.rotation.y - a }; });
  check(r, 'pivoter de 15°', rot.ok && Math.abs(rot.d - Math.PI / 12) < 1e-3, rot);
  const rotWall = await page.evaluate(() => { const L = __viewer.layout; return L.rotate('sejour_media', 90); });
  check(r, 'pivoter le meuble TV de 90° contre le mur : refusé', rotWall === false);

  // 6. Recharger : l'état est conservé.
  const before = await page.evaluate(() => JSON.stringify(__viewer.layout.state));
  await page.reload();
  await ready();
  const after = await page.evaluate(() => JSON.stringify(__viewer.layout.state));
  check(r, 'recharger : modifications conservées', before === after);

  // 7. Vider / remeubler.
  const emp = await page.evaluate(async () => {
    await __viewer.setEmptied(true);
    const empty = __viewer.layout.items().every((p) => !p.node.visible || __viewer.layout.isHidden(p.uid));
    await __viewer.setEmptied(false);
    await __viewer.layout.refurnish();
    await new Promise((r) => setTimeout(r, 800));
    const full = __viewer.layout.items().filter((p) => p.node.visible && !__viewer.layout.isHidden(p.uid)).length;
    return { empty, full };
  });
  check(r, 'vider puis remeubler', emp.empty && emp.full >= 10, emp);
  await page.screenshot({ path: join(out, `${prof.name}-2-apres-actions.png`) });

  // Fiche meuble ouverte (lisibilité à 375 px).
  await page.evaluate(() => __smoke.topView());
  await page.waitForTimeout(1000);
  const pt = await page.evaluate(() => __smoke.screenOf('sejour_sofa'));
  if (prof.hasTouch) await page.touchscreen.tap(pt.x, pt.y); else await page.mouse.click(pt.x, pt.y);
  await page.waitForTimeout(1200);
  const sel = await page.evaluate(() => __viewer.getSelectedUid());
  check(r, 'toucher le canapé ouvre sa fiche', sel === 'sejour_sofa', { sel, pt });
  await page.screenshot({ path: join(out, `${prof.name}-4-fiche-meuble.png`) });
  await page.evaluate(() => __viewer.selectUid(null));

  // 8. Images/s sur 5 s en visite (vue à hauteur d'yeux).
  await page.evaluate(() => { __viewer.setMode?.('walk'); });
  await page.waitForTimeout(1500);
  const fps = await page.evaluate(() => new Promise((res) => {
    let n = 0; const t0 = performance.now();
    const f = () => { n++; if (performance.now() - t0 < 5000) requestAnimationFrame(f); else res(n / ((performance.now() - t0) / 1000)); };
    requestAnimationFrame(f);
  }));
  r.fps = Math.round(fps * 10) / 10;
  r.renderer = await page.evaluate(() => { const i = __viewer.renderer?.info; return i ? { calls: i.render.calls, triangles: i.render.triangles, textures: i.memory.textures, geometries: i.memory.geometries } : null; });
  await page.screenshot({ path: join(out, `${prof.name}-3-visite.png`) });

  check(r, 'aucune erreur en console', !r.console.some((l) => l.startsWith('error') || l.startsWith('pageerror')), r.console);
  await ctx.close();
}

await browser.close();
stopServer();
writeFileSync(join(out, 'rapport.json'), JSON.stringify(report, null, 2));
for (const [name, r] of Object.entries(report.profiles)) {
  console.log(`\n== ${name} (${r.fps} img/s, rendu ${JSON.stringify(r.renderer)})`);
  for (const c of r.checks) console.log(`  ${c.ok ? '✔' : '✘'} ${c.name}${c.ok || c.info === undefined ? '' : ' ' + JSON.stringify(c.info)}`);
}
console.log(`\nCaptures et rapport : ${out}/`);
process.exit(failed ? 1 : 0);
