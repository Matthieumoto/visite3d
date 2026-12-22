import { afterEach, describe, expect, test, vi } from 'vitest';
import { loadLayout } from './data';

const answer = (status: number, body: string, type: string) => vi.stubGlobal('fetch', vi.fn(async () => new Response(body, { status, headers: { 'content-type': type } })));
afterEach(() => { vi.unstubAllGlobals(); });

describe('aménagement d’un bien', () => {
  test('un bien qui n’en a pas : rien, que le serveur réponde 404 ou la page du site', async () => {
    answer(404, 'absent', 'text/plain');
    expect(await loadLayout('neuf')).toBeNull();
    answer(200, '<!doctype html>', 'text/html');
    expect(await loadLayout('neuf')).toBeNull();
  });

  test('un serveur en panne n’est pas un bien sans meubles : la sauvegarde du visiteur serait prise pour périmée', async () => {
    answer(503, 'occupé', 'text/plain');
    await expect(loadLayout('vm3562')).rejects.toThrow(/503/);
  });
});
