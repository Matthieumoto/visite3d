import { describe, expect, test } from 'vitest';
import { boxPlan } from '../../layout/__fixtures__/boxPlan';
import { fakeDef, realPlan } from '../../layout/__fixtures__/realData';
import type { PlanData, Point2 } from '../../types';
import { noRoomFor, sameSide, whereIs, wishFor } from './placing';

/** Séjour « a » [0, 0]-[4, 3], cuisine « b » [4.1, 0]-[7.1, 3] ; une chambre au-dessus. */
const plan = (): PlanData => {
  const base = boxPlan();
  const ground = { ...base.levels[0]!, rooms: base.levels[0]!.rooms.map((r) => (r.id === 'b' ? { ...r, name: 'Cuisine' } : r)) };
  const upstairs = { ...ground, index: 1, name: 'Étage', z: 2.7, rooms: [{ ...ground.rooms[0]!, id: 'ch1', name: 'Chambre 1' }] };
  return { ...base, levels: [ground, upstairs] };
};
const sofa = fakeDef('canape', { slot: 'sofa' });
const bed = fakeDef('lit', { slot: 'bed' });
/** De jardin : une chaise tient dans une pièce ; un trampoline est trop grand, un arbre se plante, un cabanon dépasse le plafond. */
const chair = fakeDef('chaise_jardin', { category: 'outdoor', slot: 'outdoor_seat', dimensions: [0.6, 0.9, 0.6] });
const trampoline = fakeDef('trampoline', { category: 'outdoor', slot: 'outdoor_decor', dimensions: [2.4, 2.3, 2.4] });
const tree = fakeDef('arbre', { category: 'outdoor', slot: 'tree', dimensions: [1.5, 2, 1.5] });
const shed = fakeDef('cabanon', { category: 'outdoor', slot: 'outdoor_decor', dimensions: [1.5, 2.8, 1.5] });
const rounded = (at: readonly number[] | undefined) => at?.map((v) => Math.round(v * 100) / 100);

describe('où poser un nouveau meuble', () => {
  test('pendant la visite : à un pas et demi devant soi, et on dit où l’on regarde', () => {
    const wish = wishFor(sofa, plan(), { walker: { level: 0, at: [1, 1], yaw: -Math.PI / 2 }, room: null, level: null });
    expect(wish.level).toBe(0);
    expect(rounded(wish.at)).toEqual([2.6, 1]);
    expect(wish.yaw).toBeCloseTo(-90);
  });

  test('jamais dans la pièce d’à côté : on se rapproche du visiteur', () => {
    const { at } = wishFor(sofa, plan(), { walker: { level: 0, at: [3.4, 1], yaw: -Math.PI / 2 }, room: null, level: null });
    expect(at![0]).toBeLessThan(4);
    expect(at![0]).toBeGreaterThan(3.4);
  });

  test('vue d’en haut : au milieu de la pièce que l’on regarde', () => {
    const wish = wishFor(bed, plan(), { walker: null, room: 'b', level: 1 });
    expect(wish.level).toBe(0);
    expect(rounded(wish.at)).toEqual([5.6, 1.5]);
  });

  test('sans pièce choisie : l’étage ouvert s’il convient, sinon celui où ce meuble a sa place', () => {
    expect(wishFor(bed, plan(), { walker: null, room: null, level: 0 })).toEqual({ level: 1 });
    expect(wishFor(bed, plan(), { walker: null, room: null, level: 1 })).toEqual({ level: 1 });
    expect(wishFor(bed, plan(), { walker: null, room: 'inconnue', level: null })).toEqual({ level: 1 });
  });

  test('vu d’en haut, un meuble de jardin va dehors, quels que soient la pièce et l’étage que l’on regarde', () => {
    for (const room of ['a', 'ch1', null]) for (const level of [0, 1, null])
      expect(wishFor(chair, plan(), { walker: null, room, level }), `${room}, étage ${level}`).toEqual({ level: 0 });
  });

  test('sauf si l’on regarde un balcon', () => {
    const { levels: [ground, upstairs], ...rest } = plan();
    const balcony: PlanData = { ...rest, levels: [ground!, { ...upstairs!, rooms: [{ ...upstairs!.rooms[0]!, id: 'balcon', name: 'Balcon' }] }] };
    expect(wishFor(chair, balcony, { walker: null, room: 'balcon', level: 1 })).toMatchObject({ level: 1, at: [2, 1.5] });
  });

  test('à pied dans une pièce, même à l’étage : ce qui n’y tient pas part au jardin, le reste se pose devant soi', () => {
    for (const level of [0, 1]) {
      const walker = { level, at: [1, 1] as Point2, yaw: -Math.PI / 2 };
      for (const def of [trampoline, tree, shed]) expect(wishFor(def, plan(), { walker, room: null, level: null }), `${def.id}, étage ${level}`).toEqual({ level: 0 });
      expect(wishFor(chair, plan(), { walker, room: null, level: null }), `étage ${level}`).toMatchObject({ level, yaw: -90 });
    }
  });

  test('à pied au jardin, tout se pose devant soi', () => {
    const wish = wishFor(trampoline, plan(), { walker: { level: 0, at: [2, 8], yaw: 0 }, room: null, level: null });
    expect(rounded(wish.at)).toEqual([2, 9.6]);
  });

  test('sans plan, ou si aucun étage ne convient, l’étage ouvert ou le premier', () => {
    expect(wishFor(bed, null, { walker: null, room: null, level: 1 })).toEqual({ level: 1 });
    expect(wishFor(fakeDef('baignoire', { slot: 'bathtub' }), plan(), { walker: null, room: null, level: null })).toEqual({ level: 0 });
  });
});

describe('où est un objet, dans la vraie maison', () => {
  const house = realPlan();

  test('dans sa pièce, même accroché au ras du mur', () => {
    expect(whereIs(house, { level: 0, at: [-2.4, -1.5] })).toEqual({ name: 'Séjour', room: 'sejour', outside: false, behind: false });
    expect(whereIs(house, { level: 1, at: [-3, 0] }).name).toMatch(/^Chambre/);
  });

  test('dehors : sur la terrasse ou au jardin, derrière la maison ou devant', () => {
    expect(whereIs(house, { level: 0, at: [-1.85, 5.8] })).toEqual({ name: 'Terrasse', room: null, outside: true, behind: true });
    expect(whereIs(house, { level: 0, at: [2.4, 12.1] })).toEqual({ name: 'Jardin', room: null, outside: true, behind: true });
    expect(whereIs(house, { level: 0, at: [-3.4, -8] })).toEqual({ name: 'Jardin', room: null, outside: true, behind: false });
  });

  test('sous le toit mais dans aucune pièce, il n’est pas au jardin', () => {
    const inClosets = house.levels.flatMap((l) => l.walls.map((w) => whereIs(house, { level: l.index, at: [(w.from[0] + w.to[0]) / 2, (w.from[1] + w.to[1]) / 2] })));
    expect(inClosets.filter((w) => w.outside)).toEqual([]);
    expect(whereIs(null, { level: 0, at: [0, 0] })).toEqual({ name: null, room: null, outside: false, behind: false });
  });
});

test('se tourner vers un objet n’a de sens que du même côté des murs', () => {
  const house = realPlan();
  const from = (at: Point2, to: Point2) => sameSide(whereIs(house, { level: 0, at }), whereIs(house, { level: 0, at: to }));
  expect(from([-2.4, -1.5], [-3, 2]), 'dans la même pièce').toBe(true);
  expect(from([-1.85, 5.8], [2.4, 12.1]), 'de la terrasse au jardin').toBe(true);
  expect(from([-2.4, -1.5], [0.5, 2]), 'du séjour à la cuisine').toBe(false);
  expect(from([-2.4, -1.5], [-1.85, 5.8]), 'du séjour à la terrasse').toBe(false);
  expect(from([-3.4, -8], [2.4, 12.1]), 'de la rue au fond du jardin, la maison est entre les deux').toBe(false);
});

describe('un meuble sans place : dire où on l’a cherchée, et quoi faire', () => {
  const house = realPlan();
  const sofa3 = { ...sofa, name: 'Canapé 3 places' };

  test('à la souris, le glisser depuis le catalogue', () => {
    const said = (def: typeof sofa, wish: Parameters<typeof noRoomFor>[2]) => noRoomFor(def, house, wish, { touch: false });
    const how = 'Glissez le meuble depuis le catalogue pour choisir l’endroit.';
    expect(said(trampoline, { level: 0 })).toBe(`Pas assez de place libre au jardin. ${how}`);
    expect(said(sofa, { level: 0 })).toBe(`Pas assez de place libre au séjour. ${how}`);
    expect(said(bed, { level: 1 }), 'cinq chambres').toBe(`Pas assez de place libre à l’étage. ${how}`);
    expect(said(sofa, { level: 0, at: [2, 2.5], yaw: 0 }), 'devant soi').toBe(`Pas assez de place libre dans la cuisine. ${how}`);
    expect(said(chair, { level: 0, at: [-1.85, 5.8], yaw: 0 }), 'depuis la terrasse, tout le terrain y passe').toBe(`Pas assez de place libre au jardin. ${how}`);
  });

  test('au doigt, rien ne se glisse : faire de la place', () => {
    expect(noRoomFor(sofa, house, { level: 0 }, { touch: true })).toBe('Pas assez de place libre au séjour. Retirez un meuble, ou choisissez plus petit.');
  });

  test('lâché là où il ne tient pas', () => {
    expect(noRoomFor(sofa, house, { level: 0, at: [2, 2.5], aimed: true }, { touch: false })).toBe('Pas assez de place ici. Lâchez le meuble ailleurs, ou choisissez plus petit.');
  });

  test('s’il peut en remplacer un : la pièce de celui-là', () => {
    expect(noRoomFor(sofa3, house, { level: 0 }, { touch: false, rival: { level: 0, at: [-2.4, -1.5] } })).toBe('Pas de place libre pour « Canapé 3 places » au séjour.');
  });

  test('sans plan, on ne nomme rien', () => {
    expect(noRoomFor(sofa, null, { level: 0 }, { touch: true })).toBe('Pas assez de place libre. Retirez un meuble, ou choisissez plus petit.');
    expect(noRoomFor(sofa3, null, { level: 0 }, { touch: true, rival: { level: 0, at: [0, 0] } })).toBe('Pas de place libre pour « Canapé 3 places ».');
  });
});
