/**
 * Outils communs aux tests et aux prises de vues : sert `dist/` et ouvre une page dans Chrome sans fenêtre.
 * Lancer `npm run build` avant.
 */
import { spawn } from 'node:child_process';
import { chromium } from 'playwright-core';

const START_TIMEOUT = 20_000;
const READY_TIMEOUT = 120_000;

/** Carte graphique du Mac quand on la demande ; sinon calcul par le processeur, qui marche partout. */
const FLAGS = {
  gpu: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'],
  cpu: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
};

export const PROFILES = {
  desktop: { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 },
  mobile: { viewport: { width: 375, height: 812 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true },
};

/** Sert le site construit. Rend son adresse, et de quoi l'arrêter. */
export async function serveSite(port) {
  const server = spawn('npx', ['vite', 'preview', '--port', String(port), '--strictPort'], { stdio: 'pipe', detached: true });
  const stop = () => {
    try { process.kill(-server.pid); } catch { /* déjà arrêté */ }
  };
  process.on('exit', stop);
  await new Promise((resolve, reject) => {
    const late = setTimeout(() => reject(new Error('vite preview : délai dépassé')), START_TIMEOUT);
    server.stdout.on('data', (text) => {
      if (!String(text).includes(String(port))) return;
      clearTimeout(late);
      resolve();
    });
    server.on('exit', (code) => reject(new Error(`vite preview arrêté : ${code}`)));
  });
  return { url: `http://localhost:${port}/`, stop };
}

export const launch = (gpu = false) => chromium.launch({ channel: 'chromium', args: gpu ? FLAGS.gpu : FLAGS.cpu });

/** Page neuve. `messages` se remplit des erreurs et avertissements de la console. */
export async function openPage(browser, profile, { cpu = 1 } = {}) {
  const context = await browser.newContext(profile);
  const page = await context.newPage();
  const messages = [];
  page.on('console', (m) => {
    if (m.type() === 'error' || m.type() === 'warning') messages.push(`${m.type()}: ${m.text()}`);
  });
  page.on('pageerror', (e) => messages.push(`pageerror: ${e.message}`));
  if (cpu > 1) await (await context.newCDPSession(page)).send('Emulation.setCPUThrottlingRate', { rate: cpu });
  return { context, page, messages };
}

/** Attend que la maison soit à l'écran avec tous ses meubles (sur une machine chargée, elle se montre avant les derniers). */
export async function houseReady(page) {
  await page.waitForFunction(
    () => document.querySelector('.chargement.fini') && window.__viewer?.layout?.complete, null, { timeout: READY_TIMEOUT },
  );
}
