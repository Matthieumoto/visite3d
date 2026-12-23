/** Le lien envoyé : la maison arrangée, et l'heure qu'il y fait. */
import { afterEach, beforeEach, expect, test, vi } from 'vitest';
import { realCatalog, realLayout, realPresets } from '../../layout/__fixtures__/realData';
import { initialState, layoutContext } from '../../layout/state';
import { parseRoute } from '../../router';
import { shareLink } from './shareLink';

const house = initialState(layoutContext(realLayout(), realCatalog(), realPresets().furnitureStyles ?? []));

/** Réglages lus par celui qui ouvre le lien. */
function received(link: string): Record<string, string> {
  const route = parseRoute(new URL(link).hash);
  return route.name === 'visit' ? Object.fromEntries(route.params) : {};
}

beforeEach(() => { vi.stubGlobal('window', { location: { origin: 'https://maison.test', pathname: '/visite/' } }); });
afterEach(() => { vi.unstubAllGlobals(); });

test('un soir à 22 h 30, le lien emporte l’heure avec la maison', async () => {
  const link = await shareLink('vm3562', house, '2-2230');
  expect(link.startsWith('https://maison.test/visite/#/bien/vm3562?')).toBe(true);
  expect(received(link)).toEqual({ a: expect.stringMatching(/^1\./), h: '2-2230' });
});

test('à l’heure d’usage, le lien n’en dit rien', async () => {
  expect(Object.keys(received(await shareLink('vm3562', house)))).toEqual(['a']);
});
