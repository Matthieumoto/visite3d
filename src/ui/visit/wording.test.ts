import { describe, expect, test } from 'vitest';
import { realLayout, realPlan } from '../../layout/__fixtures__/realData';
import { inPlace, inText, named } from './wording';

describe('un lieu dans une phrase', () => {
  test('chaque pièce et chaque étage de la maison', () => {
    const places = realPlan().levels.flatMap((l) => [l.name, ...l.rooms.map((r) => r.name)]).map(inPlace);
    expect(places).toEqual([
      'au rez-de-chaussée', 'au séjour', 'dans la cuisine', 'dans le vestibule', 'aux WC', 'au garage',
      'à l’étage', 'dans la chambre 1', 'dans la chambre 2', 'dans la chambre 3', 'dans la chambre 4', 'dans la chambre 5',
      'dans la salle de bains', 'dans la salle de bains 2', 'sur le palier', 'dans le rangement',
    ]);
  });

  test('ailleurs aussi : dehors, et les pièces d’autres maisons', () => {
    expect(['Jardin', 'Terrasse', 'Balcon', 'Entrée', 'Bureau', 'Atelier', 'Toilettes', 'Suite parentale', 'Véranda', 'Sous-sol', '1er étage', 'Hall'].map(inPlace)).toEqual([
      'au jardin', 'sur la terrasse', 'sur le balcon', 'dans l’entrée', 'dans le bureau', 'dans l’atelier', 'aux toilettes', 'dans la suite parentale',
      'dans la véranda', 'au sous-sol', 'au 1er étage', 'dans le hall',
    ]);
  });

  test('entre parenthèses : sans majuscule, sauf les WC', () => {
    expect(['Séjour', 'WC', 'Chambre 2', 'Étage'].map(inText)).toEqual(['séjour', 'WC', 'chambre 2', 'étage']);
  });
});

describe('le nom court d’un meuble déjà là', () => {
  test('son premier mot, avec son article', () => {
    expect(['Canapé', 'Évier', 'Lit des parents', 'Voiture', 'Cabine de douche', 'Rideaux côté rue', 'WC', 'Étagère à cases', 'Bibliothèque à albums'].map(named)).toEqual([
      'le canapé', 'l’évier', 'le lit', 'la voiture', 'la cabine', 'les rideaux', 'les WC', 'l’étagère', 'la bibliothèque',
    ]);
  });

  test('un mot qu’on ne connaît pas, ou qui ne dit rien tout seul : son nom entier, entre guillemets', () => {
    expect(['Mur de six cadres', 'Grand tableau', 'Lits superposés', 'Zinzolin'].map(named)).toEqual(['« Mur de six cadres »', '« Grand tableau »', '« Lits superposés »', '« Zinzolin »']);
  });

  test('les meubles qu’on remplace le plus ont tous un nom court', () => {
    const slots = new Set(['sofa', 'armchair', 'bed', 'desk', 'dining_table', 'coffee_table', 'washbasin', 'toilet', 'shower', 'media', 'nightstand', 'chair']);
    const long = realLayout().items.filter((i) => slots.has(i.slot) && named(i.label).startsWith('«')).map((i) => i.label);
    expect(long.filter((label) => !/^(Petit|Grand|Lits)/.test(label))).toEqual([]);
  });
});
