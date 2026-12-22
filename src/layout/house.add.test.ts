/**
 * Un visiteur ajoute un meuble dans la vraie maison, meublée comme on la livre : où va-t-il, et que lui dit-on s'il n'y a pas
 * la place ? Une place proposée est logique (la bonne pièce, la terrasse, derrière la maison) et ne barre jamais une porte.
 */
import { describe, expect, test } from 'vitest';
import type { FurnitureDef } from '../types';
import { realCatalog, realLayout, realPlan, realPresets } from './__fixtures__/realData';
import { arrange } from './arrangement';
import { bodyAt, shapeOf, type Body } from './bodies';
import { isOffered, natureOf, recommendedRooms, roomKindOf } from './catalog';
import { corners, pointInPolygon } from './geometry';
import { levelSpace, onFloor, type LevelSpace } from './level';
import { isFree, shutsDoor, type Scene } from './placement';
import { adaptModels } from './refit';
import { roomAt, roomCenter } from './rooms';
import { rivalFor, spotFor, type Spot, type Wish } from './spot';
import { initialState, layoutContext, replaceItem, resolveItems } from './state';

const plan = realPlan();
const presets = realPresets();
const ctx = layoutContext(realLayout(), realCatalog(), presets.furnitureStyles ?? [], { ambiances: presets.ambiances, plan });
const spaces = plan.levels.map((level) => levelSpace(plan, level.index)!);
const spaceOf = (level: number): LevelSpace | null => spaces[level] ?? null;
const offered = realCatalog().items.filter(isOffered);
const real = (id: string): FurnitureDef => offered.find((d) => d.id === id)!;

const items = resolveItems(ctx, initialState(ctx));
const defOf = (uid: string) => items.find((r) => r.uid === uid)?.def;
const furnished = [...arrange(items, spaceOf).values()];
const kept = [...arrange(resolveItems(ctx, { ...initialState(ctx), emptied: true }), spaceOf).values()];
const sceneOf = (bodies: readonly Body[], level = 0): Scene => ({ space: spaceOf(level), others: bodies.filter((b) => b.level === level) });
const house = sceneOf(furnished);

const bodyOf = (def: FurnitureDef, { level, at, rot, z = 0 }: Spot): Body => bodyAt(shapeOf('', level, def), { x: at[0], y: at[1], rot, z });
const roomOf = ({ level, at }: Spot) => roomAt(plan, level, at)?.id ?? null;
const area = (name: string) => plan.yard!.areas.find((a) => a.name === name)!.polygon;
const onTerrace = ({ at }: Spot) => pointInPolygon(at, area('terrasse'));
/** Au fond, le mur de la cuisine et du séjour. */
const BACK = 4.1;

describe('d’en haut, sans pièce choisie', () => {
  test('un canapé sans place au séjour n’est pas caché au vestibule : refusé, avec le canapé à remplacer', () => {
    expect(spotFor(house, real('canape_3p_tissu'), { level: 0 })).toBeNull();
    const rival = rivalFor(house, real('canape_3p_tissu'), { level: 0 }, defOf)!;
    expect(defOf(rival)!.slot).toBe('sofa');
    expect(roomAt(plan, 0, items.find((r) => r.uid === rival)!.at)?.id).toBe('sejour');
  });

  test('un évier ne va jamais au garage : à la cuisine, ou à la place de celui qui y est', () => {
    expect(spotFor(house, real('evier_140'), { level: 0 })).toBeNull();
    expect(defOf(rivalFor(house, real('evier_140'), { level: 0 }, defOf)!)?.tags).toContain('évier');
    expect(roomOf(spotFor(house, real('lisse_evier_120'), { level: 0 })!), 'plus petit, il tient encore').toBe('cuisine');
  });

  test('une baignoire peut prendre la place de la douche', () => {
    for (const id of ['baignoire_ovale', 'baignoire_160_tablier', 'douche_walkin_120']) {
      expect(spotFor(sceneOf(kept, 1), real(id), { level: 1 }), id).toBeNull();
      expect(defOf(rivalFor(sceneOf(kept, 1), real(id), { level: 1 }, defOf)!)?.slot, id).toBe('shower');
    }
  });

  test('un vélo rentre au garage, et sort s’il n’y tient plus ; une deuxième voiture prendrait la place de la première', () => {
    expect(roomOf(spotFor(house, real('velo'), { level: 0 })!)).toBe('garage');
    const garage = bodyAt(shapeOf('cartons', 0, { ...real('cartons'), dimensions: [3.2, 1, 9.2] }), { x: 4.49, y: -0.7, rot: 0, z: 0 });
    const out = spotFor(sceneOf([...kept, garage]), real('velo'), { level: 0 })!;
    expect([roomOf(out), out.at[1] > BACK]).toEqual([null, true]);
    expect(spotFor(house, real('voiture'), { level: 0 })).toBeNull();
    expect(defOf(rivalFor(house, real('voiture'), { level: 0 }, defOf)!)?.id).toBe('voiture');
  });

  test('de quoi manger et se tenir dehors va sur la terrasse', () => {
    for (const id of ['table_jardin_180', 'barbecue', 'parasol', 'plancha_desserte', 'brasero', 'chaise_jardin', 'fauteuil_jardin']) {
      const spot = spotFor(house, real(id), { level: 0 })!;
      expect(onTerrace(spot), `${id} en ${spot.at.join(' ; ')}`).toBe(true);
      expect(bodyOf(real(id), spot).feet.flatMap(corners).every((p) => pointInPolygon(p, area('terrasse'))), `${id} : pieds sur la terrasse`).toBe(true);
    }
  });

  test('une pergola, un trampoline, une serre vont derrière la maison, tout entiers sur le terrain', () => {
    for (const id of ['pergola_300', 'trampoline_240', 'serre_jardin_200', 'abri_jardin_200', 'spa_190', 'balancoire']) {
      const spot = spotFor(house, real(id), { level: 0 })!;
      const edges = corners(bodyOf(real(id), spot).box);
      expect(edges.every(([x, y]) => x > -8.62 && x < 9.92 && y > BACK && y < 18.12), `${id} en ${spot.at.join(' ; ')}`).toBe(true);
    }
  });

  /** Maison vidée, mais plus un mètre de libre derrière. */
  const backFull = () => sceneOf([...kept, bodyAt(shapeOf('tas', 0, { ...real('piscine_bois_500'), feet: undefined, dimensions: [18.4, 1, 13.9] }), { x: 0.65, y: 11.1, rot: 0, z: 0 })]);

  test('plus de place derrière : une piscine est refusée, elle ne va ni devant la maison ni sur l’allée', () => {
    const full = backFull();
    for (const id of ['piscine_bois_500', 'piscine_ronde_360', 'trampoline_240', 'serre_jardin_200']) {
      expect(spotFor(sceneOf(kept), real(id), { level: 0 }), `${id}, jardin vide`).not.toBeNull();
      expect(spotFor(full, real(id), { level: 0 }), id).toBeNull();
      expect(rivalFor(full, real(id), { level: 0 }, defOf), id).toBeNull();
    }
  });

  test('un petit objet peut aller devant s’il n’y a plus que ça, jamais sur l’allée ni le chemin de l’entrée', () => {
    const full = backFull();
    const paths = ['allee_garage', 'allee_entree', 'marche_entree', 'marche_sejour_rue'].map(area);
    for (const id of ['pot_agrume', 'velo_enfant', 'bain_oiseaux']) {
      const spot = spotFor(full, real(id), { level: 0 })!;
      expect(spot.at[1], id).toBeLessThan(BACK);
      expect(corners(bodyOf(real(id), spot).box).some((p) => paths.some((path) => pointInPolygon(p, path))), `${id} en ${spot.at.join(' ; ')}`).toBe(false);
    }
  });
});

describe('à pied', () => {
  const doorsClear = (def: FurnitureDef, spot: Spot, scene: Scene) => !shutsDoor(scene.space, bodyOf(def, spot), scene.others);

  test('dans le séjour meublé, un petit canapé trouve sa place sans barrer la double porte', () => {
    const sofa = real('canape_2p_tissu');
    const spot = spotFor(house, sofa, { level: 0, at: [-2.4, -1.5], yaw: 0 })!;
    expect(roomOf(spot)).toBe('sejour');
    expect(doorsClear(sofa, spot, house)).toBe(true);
  });

  test('depuis une pièce, un trampoline part derrière la maison, une chaise de jardin reste près de soi', () => {
    const wish: Wish = { level: 0, at: [-2.4, -1.5], yaw: 0 };
    expect(spotFor(house, real('trampoline_240'), wish)!.at[1]).toBeGreaterThan(BACK);
    expect(spotFor(sceneOf(kept), real('trampoline_240'), wish)!.at[1], 'maison vidée').toBeGreaterThan(BACK);
    expect(roomOf(spotFor(sceneOf(kept), real('chaise_jardin'), wish)!)).toBe('sejour');
  });

  test('devant la maison, un pot se pose près de soi, une serre va derrière', () => {
    const street: Wish = { level: 0, at: [-3.4, -7.5], yaw: 0 };
    const pot = spotFor(house, real('pot_grand'), street)!;
    expect(Math.hypot(pot.at[0] + 3.4, pot.at[1] + 7.5)).toBeLessThan(2);
    expect(spotFor(house, real('serre_jardin_200'), street)!.at[1]).toBeGreaterThan(BACK);
  });

  test('sur l’allée du garage, une voiture se gare là', () => {
    const [x, y] = spotFor(house, real('voiture'), { level: 0, at: [4.5, -8.4], yaw: 0 })!.at;
    expect(Math.hypot(x - 4.5, y + 8.4)).toBeLessThan(0.6);
  });
});

test('lâché à la souris, il va là où on le montre : même sur l’allée du garage', () => {
  const [x, y] = spotFor(house, real('trampoline_240'), { level: 0, at: [4.5, -8.6], aimed: true })!.at;
  expect(Math.hypot(x - 4.5, y + 8.6)).toBeLessThan(1);
});

describe('tout le catalogue', () => {
  /** Un modèle par emplacement et par façon de tenir : le plus grand, celui qui a le plus de mal à se placer. */
  const models = [...offered.reduce((kinds, def) => {
    const key = `${def.slot}:${def.mount ?? 'floor'}`, best = kinds.get(key);
    const floor = ({ dimensions: [w, , d] }: FurnitureDef) => w * d;
    return !best || floor(def) > floor(best) ? kinds.set(key, def) : kinds;
  }, new Map<string, FurnitureDef>()).values()];

  test('aucune place proposée ne barre une porte, depuis le milieu de chaque pièce', () => {
    for (const { index, rooms } of plan.levels) for (const scene of [sceneOf(furnished, index), sceneOf(kept, index)]) for (const room of rooms) for (const def of models) {
      const spot = spotFor(scene, def, { level: index, at: roomCenter(room) });
      if (!spot) continue;
      const body = bodyOf(def, spot);
      expect(shutsDoor(scene.space, body, scene.others), `${def.id} dans ${room.id}`).toBe(false);
      expect(isFree(scene, body), `${def.id} dans ${room.id}`).toBe(true);
    }
  }, 60_000);

  /** Une maison vidée garde ses douches et ses lavabos : à côté, une baignoire ne tient plus, ou barre la porte. */
  const TOO_BIG: readonly string[] = ['douche_walkin_120', 'baignoire_pattes', 'baignoire_ovale', 'baignoire_160_tablier'];

  test('maison vidée : chaque meuble a une place dans une pièce conseillée, ou dehors', () => {
    const homeless = offered.filter((def) => {
      const advised = recommendedRooms(def);
      return !plan.levels.some(({ index }) => {
        const spot = spotFor(sceneOf(kept, index), def, { level: index });
        if (!spot) return false;
        const room = roomAt(plan, index, spot.at), kind = room && roomKindOf(room);
        return kind ? advised.includes(kind) : !onFloor(spaceOf(index)!, ...spot.at) || def.mount === 'wall';
      });
    });
    expect(homeless.map((d) => d.id)).toEqual(TOO_BIG);
  }, 30_000);

  test('le meuble proposé à remplacer cède vraiment sa place : le nouveau y tient, dans la même pièce, sans barrer de porte', () => {
    const kinds = new Map(offered.map((def) => [`${def.slot}:${natureOf(def)}`, def]));   // un modèle par genre de meuble
    const state = initialState(ctx), tried: string[] = [];
    for (const def of kinds.values()) for (const { index, rooms } of plan.levels) for (const room of rooms) {
      const scene = sceneOf(furnished, index), wish: Wish = { level: index, at: roomCenter(room) };
      const rival = spotFor(scene, def, wish) ? null : rivalFor(scene, def, wish, defOf);
      if (!rival) continue;
      const after = arrange(resolveItems(ctx, adaptModels(ctx, state, replaceItem(ctx, state, rival, def.id), spaceOf)), spaceOf);
      const now = after.get(rival)!, around: Scene = { space: spaceOf(index), others: [...after.values()].filter((b) => b.level === index && b !== now) };
      const what = `${def.id} à la place de ${rival}`;
      expect(isFree(around, now), what).toBe(true);
      expect(shutsDoor(around.space, now, around.others), what).toBe(false);
      expect(roomAt(plan, index, [now.box.x, now.box.y])?.id, what).toBe(room.id);
      tried.push(what);
    }
    expect(tried.length).toBeGreaterThan(20);
  }, 60_000);
});
