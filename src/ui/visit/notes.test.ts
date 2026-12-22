import { describe, expect, test } from 'vitest';
import { queued, type Note } from './notes';

const says = (notes: readonly Note[]) => notes.map((n) => n.text);
const later = (text: string): Note => ({ text, later: true });

describe('messages de passage', () => {
  test('un nouveau message prend la place de celui qui est affiché', () => {
    expect(says(queued(queued([], 'Posé.'), 'Retiré.'))).toEqual(['Retiré.']);
  });

  test('une nouvelle qui peut attendre passe après, sans rien effacer', () => {
    const notes = queued(queued([], 'Voici la maison reçue.'), later('Un modèle manque.'));
    expect(says(notes)).toEqual(['Voici la maison reçue.', 'Un modèle manque.']);
    expect(says(queued(notes, null))).toEqual(['Un modèle manque.']);
  });

  test('elle attend encore si l’on agit entre-temps', () => {
    const notes = queued(queued(['Posé.'].map((text) => ({ text })), later('Un modèle manque.')), 'Retiré.');
    expect(says(notes)).toEqual(['Retiré.', 'Un modèle manque.']);
  });

  test('seule, elle s’affiche tout de suite ; fermer une file vide ne fait rien', () => {
    expect(says(queued([], later('Un modèle manque.')))).toEqual(['Un modèle manque.']);
    expect(queued([], null)).toEqual([]);
  });
});
