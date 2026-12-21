import { describe, expect, test } from 'vitest';
import { inkOn, luminance, nearestName, parseHex } from './color';

describe('parseHex', () => {
  test('accepte les écritures courantes', () => {
    expect(parseHex('2a5da8')).toBe('#2a5da8');
    expect(parseHex(' #2A5DA8 ')).toBe('#2a5da8');
    expect(parseHex('#fa0')).toBe('#ffaa00');
  });

  test('refuse ce qui n’est pas une couleur', () => {
    for (const text of ['', '#', 'bleu', '#12345', '#1234567', 'url(x)', '#ggg']) expect(parseHex(text)).toBeNull();
  });
});

describe('lisibilité', () => {
  test('luminance du noir et du blanc', () => {
    expect(luminance('#000000')).toBe(0);
    expect(luminance('#ffffff')).toBeCloseTo(1, 5);
  });

  test('le texte garde un contraste d’au moins 4,5 sur les couleurs du site', () => {
    for (const hex of ['#8fb4e6', '#ffd23f', '#2f7a55', '#ffffff', '#16203a', '#e58f7b', '#2a5da8']) {
      const [a, b] = [luminance(hex) + 0.05, luminance(inkOn(hex)) + 0.05];
      expect(Math.max(a, b) / Math.min(a, b)).toBeGreaterThan(4.5);
    }
  });
});

describe('nearestName', () => {
  const colors = [{ name: 'Lin', hex: '#e6ddcd' }, { name: 'Sauge', hex: '#a9b89e' }];

  test('donne le nom d’une teinte identique ou presque', () => {
    expect(nearestName('#a9b89e', colors)).toBe('Sauge');
    expect(nearestName('#e8dfd0', colors)).toBe('Lin');
  });

  test('ne nomme pas une couleur trop éloignée', () => {
    expect(nearestName('#ff0000', colors)).toBeNull();
    expect(nearestName('#ff0000', [])).toBeNull();
  });
});
