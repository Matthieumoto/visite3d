import { describe, expect, test } from 'vitest';
import { href, isEmbedded, parseRoute, visitKey } from './router';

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

  // `URLSearchParams` écrirait « h=undefined ».
  test('un réglage absent ne s’écrit pas', () => {
    expect(href.visit('vm3562', { a: '1.aB-_9', h: undefined })).toBe('#/bien/vm3562?a=1.aB-_9');
    expect(href.visit('vm3562', { h: undefined })).toBe('#/bien/vm3562');
  });
});

describe('régler l’heure', () => {
  test('l’adresse garde la maison reçue et le reste', () => {
    expect(href.withHour('#/bien/vm3562?piece=ch1&a=1.aB-_9', '2-2230')).toBe('#/bien/vm3562?piece=ch1&a=1.aB-_9&h=2-2230');
    expect(href.withHour('#/bien/vm3562?fps', '2-2230')).toBe('#/bien/vm3562?fps=&h=2-2230');
    expect(href.withHour('#/bien/vm3562', '2-2230')).toBe('#/bien/vm3562?h=2-2230');
  });

  test('la nouvelle heure remplace l’ancienne', () => {
    expect(href.withHour('#/bien/vm3562?h=2-2230&a=1.aB-_9', '1-0900-on')).toBe('#/bien/vm3562?h=1-0900-on&a=1.aB-_9');
  });

  test('revenue à l’heure d’usage, l’adresse n’en dit plus rien', () => {
    expect(href.withHour('#/bien/vm3562?a=1.aB-_9&h=2-2230', undefined)).toBe('#/bien/vm3562?a=1.aB-_9');
    expect(href.withHour('#/bien/vm3562?h=2-2230', undefined)).toBe('#/bien/vm3562');
  });

  // Le visiteur a pu quitter la maison pendant qu'on attendait l'arrêt du curseur.
  test('écrite trop tard, elle ne ramène pas dans la maison qu’on vient de quitter', () => {
    expect(href.withHour('#/biens', '2-2230')).toBe('#/biens');
    expect(href.withHour('', '2-2230')).toBe('');
  });
});

describe('rouvrir la maison', () => {
  /** Clé de la page pour cette adresse, à la nième navigation. */
  const keyOf = (hash: string, nth: number) => {
    const route = parseRoute(hash);
    return route.name === 'visit' && visitKey(route.id, route.params, nth);
  };

  test('un lien qui ne change que l’heure la rouvre à cette heure', () => {
    expect(keyOf('#/bien/vm3562?h=2-2230', 1)).not.toBe(keyOf('#/bien/vm3562', 0));
    expect(keyOf('#/bien/vm3562?h=1-0900', 2)).not.toBe(keyOf('#/bien/vm3562?h=2-2230', 1));
  });

  test('le même lien partagé, ouvert deux fois, aussi', () => {
    expect(keyOf('#/bien/vm3562?a=1.aB', 2)).not.toBe(keyOf('#/bien/vm3562?a=1.aB', 1));
  });

  test('changer de pièce ou d’étage ne la recharge pas', () => {
    expect(keyOf('#/bien/vm3562?piece=ch1', 2)).toBe(keyOf('#/bien/vm3562?niveau=1', 1));
  });
});

describe('visite intégrée dans une annonce', () => {
  test('régler l’heure ne la fait pas sortir de son cadre', () => {
    expect(href.withHour('#/bien/vm3562?integre=1', '2-2230')).toBe('#/bien/vm3562?integre=1&h=2-2230');
  });

  test('seule l’adresse d’une visite peut être intégrée', () => {
    expect(isEmbedded(parseRoute('#/bien/vm3562?integre=1'))).toBe(true);
    expect(isEmbedded(parseRoute('#/bien/vm3562'))).toBe(false);
    expect(isEmbedded(parseRoute('#/biens?integre=1'))).toBe(false);
  });
});
