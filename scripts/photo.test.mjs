import { describe, expect, test } from 'vitest';
import { fetchPhoto, isPhoto } from './lib/photo.mjs';

const JPEG = Buffer.concat([Buffer.from([0xff, 0xd8, 0xff, 0xe0]), Buffer.alloc(100)]);
const PNG = Buffer.from('\x89PNG\r\n\x1a\n0000', 'latin1');
const WEBP = Buffer.from('RIFF0000WEBPVP8 ', 'latin1');

test('une photo se reconnaît à ses premiers octets', () => {
  expect([JPEG, PNG, WEBP].map(isPhoto)).toEqual([true, true, true]);
  expect(['', '<html>', 'RIFF0000WAVE', 'GIF89a'].map((text) => isPhoto(Buffer.from(text)))).toEqual([false, false, false, false]);
});

describe('téléchargement d’une photo', () => {
  /** Faux réseau : note les adresses demandées. */
  function network(routes) {
    const asked = [];
    const get = async (url, options) => {
      asked.push(String(url));
      expect(options.redirect).toBe('manual');
      return routes[String(url)]?.() ?? new Response('', { status: 404 });
    };
    return { asked, get };
  }
  const moved = (location) => () => new Response(null, { status: 302, headers: { location } });

  test('rend le contenu, redirection comprise', async () => {
    const { get } = network({ 'https://a.example/1.jpg': () => new Response(JPEG), 'https://a.example/vieux.jpg': moved('/1.jpg') });
    expect(await fetchPhoto('https://a.example/1.jpg', { get })).toEqual(JPEG);
    expect(await fetchPhoto('https://a.example/vieux.jpg', { get })).toEqual(JPEG);
  });

  test.each(['http://127.0.0.1:8080/x.jpg', 'http://169.254.169.254/a.png', 'http://[::1]/a.png', 'file:///etc/hosts', 'data:image/png;base64,AAAA'])('refuse %s sans rien demander', async (url) => {
    const { asked, get } = network({});
    await expect(fetchPhoto(url, { get })).rejects.toThrow('HTTPS obligatoire');
    expect(asked).toEqual([]);
  });

  test.each(['http://169.254.169.254/a.png', 'file:///etc/hosts'])('refuse une redirection vers %s', async (location) => {
    const { asked, get } = network({ 'https://a.example/1.jpg': moved(location) });
    await expect(fetchPhoto('https://a.example/1.jpg', { get })).rejects.toThrow('HTTPS obligatoire');
    expect(asked).toEqual(['https://a.example/1.jpg']);
  });

  test('ne tourne pas en rond', async () => {
    const { get } = network({ 'https://a.example/1.jpg': moved('/1.jpg') });
    await expect(fetchPhoto('https://a.example/1.jpg', { get })).rejects.toThrow('trop de redirections');
  });

  test.each([
    ['une page web annoncée comme une image', () => new Response('<html>secret</html>', { headers: { 'content-type': 'image/jpeg' } }), "n'est pas une image"],
    ['une photo absente', () => new Response('', { status: 404 }), 'réponse 404'],
    ['une photo trop lourde', () => new Response(Buffer.concat([JPEG, JPEG])), 'plus de 150 octets'],
  ])('refuse %s', async (_, answer, message) => {
    const { get } = network({ 'https://a.example/1.jpg': answer });
    await expect(fetchPhoto('https://a.example/1.jpg', { get, maxBytes: 150 })).rejects.toThrow(message);
  });
});
