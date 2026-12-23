import { describe, expect, test } from 'vitest';
import type { FurnitureDef, RoomKind } from '../types';
import { fakeDef, realCatalog, realPlan } from './__fixtures__/realData';
import { categoriesOf, CATEGORIES, isOffered, normalizeText, recommendedRooms, roomKindOf, roomsFor, searchCatalog, suggestionsFor } from './catalog';
import { signedArea } from './geometry';
import { kindIn } from './rooms';

const items = [
  fakeDef('canape', { name: 'Canapé trois places', category: 'seating', slot: 'sofa', tags: ['salon', 'convertible'] }),
  fakeDef('chaise', { name: 'Chaise paille', category: 'seating', slot: 'chair', tags: ['repas'] }),
  fakeDef('chevet', { name: 'Table de chevet', category: 'storage', slot: 'nightstand', tags: ['chambre'] }),
  fakeDef('table', { name: 'Table ronde', category: 'table', slot: 'dining_table', tags: ['repas', 'chêne'] }),
  fakeDef('lampadaire', { name: 'Trépied', category: 'lighting', slot: 'lamp_floor' }),
  fakeDef('rideau', { name: 'Rideau en lin', category: 'textile', slot: 'curtain' }),
  fakeDef('ancien', { name: 'Canapé démodé', category: 'seating', slot: 'sofa', hidden: true }),
  fakeDef('factice', { name: 'Canapé à modéliser', category: 'seating', slot: 'sofa', file: null }),
];
const ids = (...args: Parameters<typeof searchCatalog>) => searchCatalog(...args).map((d) => d.id);

describe('recherche', () => {
  test('sans filtre, tout le catalogue visible, dans l’ordre', () => {
    expect(ids(items)).toEqual(['canape', 'chaise', 'chevet', 'table', 'lampadaire', 'rideau']);
  });

  test('les meubles cachés ou sans modèle n’apparaissent jamais', () => {
    expect(ids(items, { query: 'canapé' })).toEqual(['canape']);
  });

  test('accents, majuscules et pluriels ne comptent pas', () => {
    expect(ids(items, { query: 'CANAPE' })).toEqual(['canape']);
    expect(ids(items, { query: 'chênes' })).toEqual(['table']);
    expect(ids(items, { query: 'rideaux' })).toEqual(['rideau']);
    expect(normalizeText('  Œuvre d’Été ')).toBe('oeuvre d ete');
  });

  test('cherche dans le nom, les mots-clés et la famille ; le nom passe devant', () => {
    expect(ids(items, { query: 'convertible' })).toEqual(['canape']);
    expect(ids(items, { query: 'luminaire' })).toEqual(['lampadaire']);
    expect(ids(items, { query: 'chambre' })).toEqual(['chevet']);
    expect(ids(items, { query: 'table' })).toEqual(['chevet', 'table']);
  });

  test('l’ordre des mots ne compte pas ; un mot que rien n’a n’écarte pas le meuble nommé, mais seul il ne trouve rien', () => {
    expect(ids(items, { query: 'ronde table' })).toEqual(['table']);
    expect(ids(items, { query: 'table volante' })).toEqual(['chevet', 'table']);
    expect(ids(items, { query: 'volante' })).toEqual([]);
  });

  test('un mot se cherche par son début, pas au milieu d’un autre', () => {
    expect(ids(items, { query: 'aise' })).toEqual([]);
    expect(ids(items, { query: 'chev' })).toEqual(['chevet']);
  });

  test('à note égale, un meuble dont la couleur se change passe devant', () => {
    const fixed = fakeDef('scan', { name: 'Canapé ancien', category: 'seating', slot: 'sofa', variants: [] });
    const tinted = fakeDef('teint', { name: 'Canapé en lin', category: 'seating', slot: 'sofa', variants: [], tint: 'tint_fabric' });
    expect(ids([fixed, items[0]!, tinted], { query: 'canapé' })).toEqual(['canape', 'teint', 'scan']);
  });

  test('à note égale, ce qui va dans la pièce regardée passe devant', () => {
    const rugs = [
      fakeDef('bain', { name: 'Tapis de bain', category: 'bathroom', slot: 'rug' }),
      fakeDef('salon', { name: 'Tapis berbère', category: 'textile', slot: 'rug' }),
      fakeDef('lampe', { name: 'Tapis lumineux', category: 'lighting', slot: 'lamp_floor' }),
    ];
    expect(ids(rugs, { query: 'tapis' })).toEqual(['bain', 'salon', 'lampe']);
    expect(ids(rugs, { query: 'tapis', near: 'sejour' })).toEqual(['salon', 'lampe', 'bain']);
    expect(ids(rugs, { query: 'tapis', near: 'salle-de-bains' })[0]).toBe('bain');
  });

  test('le début du nom dit ce qu’est le meuble : un canapé avant un bout de canapé, même dans une chambre', () => {
    const end = fakeDef('bout', { name: 'Bout de canapé', category: 'table', slot: 'side_table', tags: ['bout de canapé', 'chambre'] });
    expect(ids([end, items[0]!], { query: 'canapé' })).toEqual(['canape', 'bout']);
    expect(ids([end, items[0]!], { query: 'canapé', near: 'chambre' })).toEqual(['canape', 'bout']);
  });

  test('un nom de pièce montre ses meubles dans l’ordre où on la meuble', () => {
    const inRoom = (id: string, slot: FurnitureDef['slot']) => fakeDef(id, { name: id, slot, tags: ['salon'] });
    expect(ids([inRoom('babyfoot', 'toy'), inRoom('tapis', 'rug'), inRoom('canape', 'sofa'), inRoom('table', 'coffee_table')], { query: 'salon' }))
      .toEqual(['canape', 'table', 'babyfoot', 'tapis']);
  });

  test('une recherche vide ou faite de symboles rend tout', () => {
    expect(ids(items, { query: '  ' })).toHaveLength(6);
    expect(ids(items, { query: '!?' })).toHaveLength(6);
  });
});

describe('filtres', () => {
  test('par famille, et combiné à la recherche', () => {
    expect(ids(items, { category: 'seating' })).toEqual(['canape', 'chaise']);
    expect(ids(items, { category: 'seating', query: 'repas' })).toEqual(['chaise']);
  });

  test('par pièce conseillée', () => {
    expect(ids(items, { room: 'chambre' })).toEqual(expect.arrayContaining(['chevet', 'rideau', 'lampadaire']));
    expect(ids(items, { room: 'chambre' })).not.toContain('table');
    expect(ids(items, { room: 'wc' })).toEqual([]);
  });

  test('un mot-clé de pièce suffit à conseiller un meuble', () => {
    expect(recommendedRooms(fakeDef('x', { slot: 'decor', tags: ['salle de bains'] }))).toContain('salle-de-bains');
  });

  test('un meuble d’extérieur ne se conseille que dehors, même si un mot-clé nomme une pièce', () => {
    const bike = fakeDef('velo_enfant', { category: 'outdoor', slot: 'outdoor_decor', tags: ['jardin', 'garage', 'entrée'] });
    expect(recommendedRooms(bike)).toEqual(['exterieur']);
  });

  test('les jeux et le sport ont leur famille, trouvée par les mots qu’on tape', () => {
    const game = fakeDef('babyfoot', { name: 'Baby-foot', category: 'leisure', slot: 'toy' });
    expect(categoriesOf([game])).toEqual([{ id: 'leisure', name: 'Jeux et loisirs' }]);
    for (const query of ['jeux', 'sport', 'loisir', 'musique', 'enfant']) expect(ids([game], { query })).toEqual(['babyfoot']);
  });

  test('categoriesOf ne propose que les familles qui ont un meuble visible', () => {
    expect(categoriesOf(items).map((c) => c.id)).toEqual(['seating', 'table', 'storage', 'textile', 'lighting']);
    expect(categoriesOf([])).toEqual([]);
  });
});

describe('« Pour cette pièce »', () => {
  const real = realCatalog().items;
  const slotsFor = (room: RoomKind) => suggestionsFor(real, room, 8).map((d) => d.slot);

  test('au séjour : un meuble de chaque type, le canapé d’abord', () => {
    expect(slotsFor('sejour')).toEqual(['sofa', 'armchair', 'coffee_table', 'side_table', 'media', 'dining_table', 'chair', 'shelf']);
  });

  test('dans une chambre : le lit d’abord, puis le chevet et l’armoire', () => {
    expect(slotsFor('chambre')).toEqual(['bed', 'nightstand', 'wardrobe', 'dresser', 'desk', 'desk_chair', 'shelf', 'armchair']);
  });

  test('les meubles d’entrée restent dans l’entrée', () => {
    for (const room of ['sejour', 'chambre', 'bureau', 'cuisine', 'salle-de-bains', 'garage', 'rangement'] as const) {
      const shown = suggestionsFor(real, room, 8);
      expect(shown.filter((d) => d.tags?.includes('entrée') && !d.tags.some((tag) => kindIn(tag) === room)).map((d) => d.id), room).toEqual([]);
      expect(shown.map((d) => d.id), room).not.toEqual(expect.arrayContaining([expect.stringMatching(/porte_manteau|parapluies/)]));
    }
    expect(suggestionsFor(real, 'entree', 8).map((d) => d.id)).toEqual(expect.arrayContaining([expect.stringMatching(/^console/), expect.stringMatching(/^banc/), expect.stringMatching(/^porte_manteau/)]));
  });

  test('chaque genre de pièce a huit idées différentes, qui y ont toutes leur place', () => {
    for (const room of ['sejour', 'cuisine', 'chambre', 'salle-de-bains', 'wc', 'entree', 'bureau', 'garage', 'rangement', 'exterieur'] as const) {
      const shown = suggestionsFor(real, room, 8);
      expect(new Set(shown).size, room).toBe(8);
      expect(shown.every((d) => isOffered(d) && recommendedRooms(d).includes(room)), room).toBe(true);
    }
  });

  test('dans une chambre ou un bureau, le meuble d’un adulte passe avant celui d’un enfant', () => {
    for (const room of ['chambre', 'bureau'] as const) {
      const shown = suggestionsFor(real, room, 8);
      expect(shown.map((d) => d.slot), room).toContain('desk');
      expect(shown.filter((d) => d.tags?.includes('enfant')).map((d) => d.id), room).toEqual([]);
    }
  });

  test('dans un type : ce qui est étiqueté pour la pièce, puis sans pièce, puis pour un enfant, enfin pour une autre pièce', () => {
    const shelf = (id: string, ...tags: string[]) => fakeDef(id, { slot: 'shelf', tags });
    const shelves = [shelf('manteaux', 'entrée'), shelf('albums', 'salon', 'enfant'), shelf('cases'), shelf('livres', 'livres', 'salon')];
    expect(suggestionsFor(shelves, 'sejour', 8).map((d) => d.id)).toEqual(['livres', 'cases', 'albums', 'manteaux']);
    expect(suggestionsFor(shelves, 'sejour', 2).map((d) => d.id)).toEqual(['livres', 'cases']);
    expect(suggestionsFor([], 'sejour', 8)).toEqual([]);
  });

  test('à tour de rôle entre les types ; ce qui n’est là que par un mot-clé vient en dernier', () => {
    const made = [
      fakeDef('bureau', { slot: 'desk', tags: ['salon'] }), fakeDef('manteaux', { slot: 'shelf', tags: ['entrée'] }), fakeDef('cases', { slot: 'shelf' }),
      fakeDef('fauteuil', { slot: 'armchair' }), fakeDef('canape', { slot: 'sofa' }), fakeDef('canape_2', { slot: 'sofa' }), fakeDef('cache', { slot: 'sofa', hidden: true }),
    ];
    expect(suggestionsFor(made, 'sejour', 8).map((d) => d.id)).toEqual(['canape', 'fauteuil', 'cases', 'canape_2', 'manteaux', 'bureau']);
  });

  test('chaque type a son tour : à la salle de bains, le WC n’attend pas la fin', () => {
    expect(slotsFor('salle-de-bains')).toEqual(['washbasin', 'shower', 'bathtub', 'bath_accessory', 'toilet', 'mirror', 'radiator', 'lamp_wall']);
  });
});

describe('pièces', () => {
  test('chaque pièce du vrai plan est reconnue', () => {
    const kinds = Object.fromEntries(realPlan().levels.flatMap((l) => l.rooms).map((r) => [r.id, roomKindOf(r)]));
    expect(kinds).toMatchObject({
      sejour: 'sejour', cuisine: 'cuisine', entree: 'entree', wc: 'wc', garage: 'garage', ch1: 'chambre', ch5: 'chambre',
      sdb: 'salle-de-bains', sdb2: 'salle-de-bains', palier: 'entree', rangement_etage: 'rangement',
    });
    expect(roomKindOf({ id: 'z', name: 'Observatoire' })).toBeNull();
  });
});

describe('vrai catalogue', () => {
  test('chaque meuble visible a une famille affichable et une pièce conseillée', () => {
    const real = searchCatalog(realCatalog().items);
    expect(real.length).toBeGreaterThan(0);
    for (const def of real) {
      expect(CATEGORIES.some((c) => c.id === def.category), def.id).toBe(true);
      expect(recommendedRooms(def), def.id).not.toEqual([]);
    }
  });
});

describe('choisir une pièce à la place du visiteur', () => {
  const rooms = realPlan().levels[0].rooms;

  const real = (id: string) => realCatalog().items.find((d) => d.id === id)!;
  const idsOf = (def: FurnitureDef, among = rooms) => roomsFor(def, among).map((r) => r.id);

  test('les pièces conseillées et elles seules : ni canapé au vestibule, ni évier au garage', () => {
    expect(idsOf(fakeDef('canape', { slot: 'sofa' }))).toEqual(['sejour']);
    expect(idsOf(real('evier_140'))).toEqual(['cuisine']);
  });

  test('la plus grande d’abord', () => {
    const upstairs = realPlan().levels[1].rooms, area = (id: string) => Math.abs(signedArea(upstairs.find((r) => r.id === id)!.polygon));
    const areas = idsOf(fakeDef('lit', { slot: 'bed' }), upstairs).map(area);
    expect(areas).toHaveLength(5);
    expect(areas).toEqual([...areas].sort((a, b) => b - a));
  });

  test('la maison n’a pas la pièce qu’il faudrait : toutes conviennent', () => {
    expect(idsOf(fakeDef('baignoire', { slot: 'bathtub' }))).toHaveLength(rooms.length);
  });

  test('un meuble sans emplacement va dans la plus grande pièce', () => {
    const area = (r: (typeof rooms)[number]) => Math.abs(signedArea(r.polygon));
    const [first] = roomsFor(fakeDef('mystere', { slot: undefined }), rooms);
    expect(area(first)).toBe(Math.max(...rooms.map(area)));
  });
});
