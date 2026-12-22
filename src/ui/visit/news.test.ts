import { describe, expect, test } from 'vitest';
import type { FurnitureWarning } from '../../three/furniture/types';
import { newsOf } from './news';

const model = (name: string): FurnitureWarning => ({ kind: 'model', message: `« ${name} » n’a pas pu être chargé.` });
const data = (label: string): FurnitureWarning => ({ kind: 'data', message: `Aucun modèle à montrer pour « ${label} ».` });

describe('ce qu’on annonce au visiteur', () => {
  test('rien à dire : aucun message', () => {
    expect(newsOf([], new Set())).toEqual({ text: null, told: new Set() });
  });

  test('un seul problème est dit tel quel, et une seule fois', () => {
    const first = newsOf([model('Lit')], new Set());
    expect(first.text).toBe('« Lit » n’a pas pu être chargé.');
    expect(newsOf([model('Lit')], first.told).text).toBeNull();
    expect(newsOf([model('Lit'), data('Vase')], first.told).text).toBe('Aucun modèle à montrer pour « Vase ».');
  });

  test('beaucoup de meubles manquants : un seul message, et de quoi y remédier', () => {
    const { text, told } = newsOf([model('Lit'), model('Table'), model('Lampe')], new Set());
    expect(text).toBe('3 meubles n’ont pas pu être chargés. Vérifiez votre connexion, puis rechargez la page.');
    expect(told.size).toBe(3);
  });

  test('plusieurs phrases à la fois : elles se suivent, sans devenir une liste sans fin', () => {
    expect(newsOf([data('Vase'), model('Lampe')], new Set()).text).toBe('« Lampe » n’a pas pu être chargé. Aucun modèle à montrer pour « Vase ».');
    expect(newsOf([data('Vase'), data('Bol'), data('Pot'), data('Lit')], new Set()).text).toBe('Aucun modèle à montrer pour « Vase ». Aucun modèle à montrer pour « Bol ». Et 2 autres.');
  });

  test('l’enregistrement impossible n’est pas une annonce : il reste affiché ailleurs', () => {
    expect(newsOf([{ kind: 'storage', message: 'La mémoire est pleine.' }], new Set()).text).toBeNull();
  });

  test('un problème réglé qui revient se redit', () => {
    const { told } = newsOf([model('Lit')], new Set());
    const calm = newsOf([], told);
    expect(newsOf([model('Lit')], calm.told).text).toBe('« Lit » n’a pas pu être chargé.');
  });
});
