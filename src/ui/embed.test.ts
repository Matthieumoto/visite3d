/** Ce qu'un agent immobilier colle dans son annonce. */
import { describe, expect, test } from 'vitest';
import { parseRoute } from '../router';
import { embedCode, visitUrl } from './embed';

const site = { origin: 'https://visites.test', pathname: '/v/' };
const paramsOf = (url: string) => {
  const route = parseRoute(new URL(url).hash);
  return route.name === 'visit' ? { id: route.id, ...Object.fromEntries(route.params) } : null;
};

describe('visitUrl', () => {
  test('donne le lien court de la maison, là où le site est rangé', () => {
    expect(visitUrl(site, 'vm3562')).toBe('https://visites.test/v/#/bien/vm3562');
  });
});

describe('embedCode', () => {
  const src = (code: string) => /src="([^"]+)"/.exec(code)![1]!;

  test('le cadre ouvre la même maison, sans le reste du site', () => {
    expect(paramsOf(src(embedCode(site, 'vm3562', 'Myosotis')))).toEqual({ id: 'vm3562', integre: '1' });
  });

  test('le plein écran et la copie du lien marchent dans le cadre', () => {
    expect(embedCode(site, 'vm3562', 'Myosotis')).toContain('allow="fullscreen; clipboard-write"');
  });

  test('un titre avec des guillemets ne casse pas le code', () => {
    const code = embedCode(site, 'vm3562', 'Maison "Louna" <b>& co</b>');
    expect(code).toContain('title="Maison &quot;Louna&quot; &lt;b&gt;&amp; co&lt;/b&gt;, visite en 3D"');
  });
});
