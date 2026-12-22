import { describe, expect, test } from 'vitest';
import type { FurnitureDef } from '../types';
import { fakeDef, realCatalog, realPlan } from './__fixtures__/realData';
import { categoriesOf, CATEGORIES, normalizeText, recommendedRooms, roomKindOf, roomsFor, searchCatalog } from './catalog';
import { signedArea } from './geometry';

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

  test('tous les mots doivent être trouvés, dans n’importe quel ordre', () => {
    expect(ids(items, { query: 'ronde table' })).toEqual(['table']);
    expect(ids(items, { query: 'table volante' })).toEqual([]);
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
