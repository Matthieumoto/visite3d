import { describe, expect, test } from 'vitest';
import type { LayoutStateV2 } from '../../types';
import { leftOut } from './leftOut';

const NAMES: Record<string, string> = { bouquet: 'Bouquet de pivoines', chien: 'Chien assis', chaise: 'Chaise en bois' };
const nameOf = (model: string) => NAMES[model];
const state = (removed: string[], ...models: string[]): LayoutStateV2 => ({
  version: 2, style: '', emptied: false, finishes: {},
  overrides: Object.fromEntries(removed.map((uid) => [uid, { removed: true as const }])),
  added: models.map((model, i) => ({ uid: `a${i + 1}`, model, level: 0, at: [0, 0], rot: 0 })),
});
/** L'aménagement où il ne reste que ces ajouts. */
const only = (from: LayoutStateV2, ...uids: string[]): LayoutStateV2 => ({ ...from, added: from.added.filter((a) => uids.includes(a.uid)) });

describe('ce qui n’a pas retrouvé sa place quand les meubles reviennent', () => {
  test('tout est revenu : rien à dire, même si un meuble était déjà retiré avant', () => {
    expect(leftOut(state(['table'], 'bouquet'), state(['table'], 'bouquet'), nameOf)).toBeNull();
  });

  test('un meuble d’origine se retrouve dans « Meubles retirés »', () => {
    expect(leftOut(state(['lit']), state(['lit', 'table']), nameOf)).toBe('Un meuble n’avait plus la place : il est dans « Meubles retirés ».');
    expect(leftOut(state([]), state(['lit', 'table']), nameOf)).toBe('2 meubles n’avaient plus la place : ils sont dans « Meubles retirés ».');
  });

  test('un ajout n’y est pas : on le nomme', () => {
    const before = state([], 'bouquet', 'chien', 'chaise', 'chaise');
    expect(leftOut(before, only(before, 'a1', 'a3', 'a4'), nameOf)).toBe('« Chien assis » n’avait plus la place et ne revient pas.');
    expect(leftOut(before, only(before, 'a3', 'a4'), nameOf)).toBe('« Bouquet de pivoines » et « Chien assis » n’avaient plus la place et ne reviennent pas.');
  });

  test('au-delà de deux, ou deux fois le même, on les compte', () => {
    const before = state([], 'bouquet', 'chien', 'chaise', 'chaise');
    expect(leftOut(before, only(before, 'a1', 'a2'), nameOf)).toBe('2 de vos ajouts n’avaient plus la place et ne reviennent pas.');
    expect(leftOut(before, only(before), nameOf)).toBe('4 de vos ajouts n’avaient plus la place et ne reviennent pas.');
  });

  test('les deux à la fois : chacun sa phrase', () => {
    const before = state([], 'chien');
    expect(leftOut(before, { ...state(['table']), added: [] }, nameOf))
      .toBe('Un meuble n’avait plus la place : il est dans « Meubles retirés ». « Chien assis » n’avait plus la place et ne revient pas.');
  });
});
