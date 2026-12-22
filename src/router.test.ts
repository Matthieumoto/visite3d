import { describe, expect, test } from 'vitest';
import { href, parseRoute } from './router';

describe('parseRoute', () => {
  test('reconnaît l’accueil, la liste et une visite', () => {
    expect(parseRoute('')).toEqual({ name: 'home' });
    expect(parseRoute('#/')).toEqual({ name: 'home' });
    expect(parseRoute('#/biens')).toEqual({ name: 'listings' });
    expect(parseRoute('#/bien/vm3562')).toMatchObject({ name: 'visit', id: 'vm3562' });
  });

  test('lit les réglages après le point d’interrogation', () => {
    const route = parseRoute('#/bien/vm3562?piece=ch1&niveau=1');
    expect(route.name === 'visit' && route.params.get('piece')).toBe('ch1');
    expect(route.name === 'visit' && route.params.get('niveau')).toBe('1');
  });

  test('un identifiant mal codé n’arrête pas la page', () => {
    expect(parseRoute('#/bien/%E0%A4%A')).toMatchObject({ name: 'visit', id: '%E0%A4%A' });
  });
});

describe('href.visit', () => {
  test('sans réglage, le lien reste court', () => {
    expect(href.visit('vm3562')).toBe('#/bien/vm3562');
  });

  test('ce qu’on écrit se relit à l’identique', () => {
    const link = href.visit('maison é/1', { piece: 'sdb2', a: '1.aB-_9' });
    const route = parseRoute(link);
    expect(route).toMatchObject({ name: 'visit', id: 'maison é/1' });
    expect(route.name === 'visit' && Object.fromEntries(route.params)).toEqual({ piece: 'sdb2', a: '1.aB-_9' });
  });
});
