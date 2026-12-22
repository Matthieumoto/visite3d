import { describe, expect, test } from 'vitest';
import { boxPlan, placed } from './__fixtures__/boxPlan';
import { fakeDef } from './__fixtures__/realData';
import { bodyAt, shapeOf, type Body } from './bodies';
import { levelSpace } from './level';
import { isFree, shutsDoor, type Scene } from './placement';
import { rivalFor, spotFor, type Spot } from './spot';
import type { FurnitureDef } from '../types';

const space = levelSpace(boxPlan(), 0);
const sceneOf = (...others: Body[]): Scene => ({ space, others });
const chair = fakeDef('chaise', { slot: 'chair', category: 'seating', dimensions: [0.45, 0.9, 0.5] });
const picture = fakeDef('cadre', { slot: 'wall_art', category: 'decor', mount: 'wall', mountHeight: 1.2, dimensions: [0.6, 0.8, 0.03] });
const vase = fakeDef('vase', { slot: 'worktop_decor', category: 'decor', mount: 'surface', dimensions: [0.2, 0.3, 0.2] });
const lamp = fakeDef('lustre', { slot: 'lamp_ceiling', category: 'lighting', mount: 'ceiling', dimensions: [0.4, 0.5, 0.4] });

const free = (scene: Scene, def: FurnitureDef, { at, rot, z = 0 }: Spot) => isFree(scene, bodyAt(shapeOf('', 0, def), { x: at[0], y: at[1], rot, z }));

describe('place demandée', () => {
  test('libre : prise telle quelle, sans aimantation', () => {
    expect(spotFor(sceneOf(), chair, { level: 0, at: [1.5, 1.4], rot: 390 })).toEqual({ level: 0, at: [1.5, 1.4], rot: 30 });
  });

  test('un peu gênée : on se décale à peine ; bien prise : ailleurs dans la pièce', () => {
    const scene = sceneOf(placed('coffre', [1, 0.6, 1], [2, 1.5]));
    const aside = spotFor(scene, chair, { level: 0, at: [2.6, 1.5], rot: 0 })!;
    expect([aside.rot, aside.at[1]]).toEqual([0, 1.5]);
    expect(aside.at[0]).toBeCloseTo(2.725, 2);
    const away = spotFor(sceneOf(placed('lit', [2, 0.6, 2], [2, 1.5])), chair, { level: 0, at: [2, 1.5], rot: 0 })!;
    expect(free(sceneOf(placed('lit', [2, 0.6, 2], [2, 1.5])), chair, away)).toBe(true);
  });

  test('au mur : la hauteur demandée, dans les limites de la pièce', () => {
    const at: [number, number] = [3.2, 2.98];
    expect(spotFor(sceneOf(), picture, { level: 0, at, rot: 0, z: 1.5 })).toEqual({ level: 0, at, rot: 0, z: 1.5 });
    expect(spotFor(sceneOf(), picture, { level: 0, at, rot: 0, z: 40 })!.z).toBeCloseTo(1.7, 6);
    expect(spotFor(sceneOf(), picture, { level: 0, at, rot: 0 })!.z).toBe(1.2);
  });

  test('sur un meuble : la hauteur de son plateau ; au plafond : calé dessous, sans hauteur à retenir', () => {
    const table = placed('table', [1.4, 0.75, 0.8], [2, 1.5], { slot: 'dining_table' });
    expect(spotFor(sceneOf(table), vase, { level: 0, at: [2, 1.5], rot: 0 })).toEqual({ level: 0, at: [2, 1.5], rot: 0, z: 0.75 });
    expect(spotFor(sceneOf(), vase, { level: 0, at: [2, 1.5], rot: 0 })).toEqual({ level: 0, at: [2, 1.5], rot: 0, z: 0 });
    expect(spotFor(sceneOf(), lamp, { level: 0, at: [2, 1.5], rot: 0 })).toEqual({ level: 0, at: [2, 1.5], rot: 0 });
  });

  test('au-dessus d’une baignoire : par terre, il flotterait au-dessus de l’eau', () => {
    const bath = placed('bain', [1.7, 1, 0.86], [2, 1.5], { slot: 'bathtub', category: 'bathroom', surfaces: [0.58] });
    expect(spotFor(sceneOf(bath), vase, { level: 0, at: [2, 1.5], rot: 0 })!.z).toBe(0);
    expect(spotFor(sceneOf(bath), vase, { level: 0, at: [2, 1.5], rot: 0, z: 0.58 })!.z).toBe(0.58);
  });

  test('loin de la maison : ramenée dans la pièce la plus proche', () => {
    for (const def of [picture, vase, lamp, chair]) {
      const spot = spotFor(sceneOf(), def, { level: 0, at: [900, 1.5], rot: 0 })!;
      expect(spot.at[0], def.id).toBeLessThan(7.2);
    }
  });
});

describe('place proposée', () => {
  test('un point sans orientation : au plus près, tourné vers le visiteur', () => {
    const spot = spotFor(sceneOf(), chair, { level: 0, at: [5.6, 1.5], yaw: 90 })!;
    expect(spot).toEqual({ level: 0, at: [5.6, 1.5], rot: 90 });
  });

  test('sans point : la pièce conseillée ; pleine, il est refusé plutôt que caché ailleurs', () => {
    const bed = fakeDef('lit', { slot: 'bed', category: 'bed', dimensions: [1.4, 0.5, 2] });
    expect(spotFor(sceneOf(), bed, { level: 0 })!.at[0]).toBeGreaterThan(4.1);
    expect(spotFor(sceneOf(placed('bloc', [2.9, 2, 2.9], [5.6, 1.5])), bed, { level: 0 })).toBeNull();
  });

  test('devant une porte : jamais proposé, permis si le visiteur l’a montré', () => {
    const chest = fakeDef('coffre', { slot: 'decor', dimensions: [0.9, 0.5, 0.6] });
    const doorstep: [number, number] = [1, 0.35];
    const shuts = ({ at, rot }: Spot) => shutsDoor(space, bodyAt(shapeOf('', 0, chest), { x: at[0], y: at[1], rot, z: 0 }));
    expect(shuts(spotFor(sceneOf(), chest, { level: 0, at: doorstep })!)).toBe(false);
    // Tout le reste de la pièce est pris : il ne reste que le seuil.
    const crowded = sceneOf(placed('fond', [3.98, 1, 2.1], [2, 1.94]), placed('droite', [2.3, 1, 0.8], [2.84, 0.44]));
    expect(spotFor(crowded, chest, { level: 0, at: doorstep })).toBeNull();
    expect(shuts(spotFor(crowded, chest, { level: 0, at: doorstep, aimed: true })!)).toBe(true);
    expect(shuts(spotFor(crowded, chest, { level: 0, at: doorstep, rot: 0 })!), 'place exacte').toBe(true);
  });

  test('une hauteur demandée sans place : le mur le plus proche, à cette hauteur', () => {
    expect(spotFor(sceneOf(), picture, { level: 0, at: [0.2, 1.5], z: 0.7 })).toMatchObject({ rot: 90, z: 0.7 });
  });

  test('null si rien ne rentre, ou si une valeur n’est pas un nombre', () => {
    const huge = fakeDef('enorme', { dimensions: [9, 2, 9] });
    expect(spotFor(sceneOf(), huge, { level: 0 })).toBeNull();
    expect(spotFor(sceneOf(), huge, { level: 0, at: [2, 1.5], rot: 0 })).toBeNull();
    for (const wrong of [{ at: [NaN, 1] as [number, number] }, { at: [1, 1] as [number, number], rot: Infinity }, { at: [1, 1] as [number, number], rot: 0, z: NaN }, { yaw: NaN }])
      expect(spotFor(sceneOf(), chair, { level: 0, ...wrong })).toBeNull();
  });

  test('bien sans plan : autour du point, sinon au milieu', () => {
    const scene: Scene = { space: null, others: [] };
    expect(spotFor(scene, chair, { level: 0, at: [12, 4] })).toEqual({ level: 0, at: [12, 4], rot: 0 });
    expect(spotFor(scene, chair, { level: 0 })).toEqual({ level: 0, at: [0, 0], rot: 0 });
    expect(spotFor(scene, picture, { level: 0, at: [1, 1], rot: 90 })).toEqual({ level: 0, at: [1, 1], rot: 90, z: 1.2 });
  });
});

describe('meuble à remplacer quand il n’y a plus de place', () => {
  const sofa = (id: string, width: number, depth = 0.9) => fakeDef(id, { slot: 'sofa', category: 'seating', dimensions: [width, 0.8, depth] });
  const kitchen = (id: string, tags: string[], width = 1.2) => fakeDef(id, { slot: 'kitchen_base', category: 'kitchen', tags, dimensions: [width, 0.9, 0.6] });
  /** Des meubles déjà là, avec leur modèle, dos au mur du nord. */
  const room = (...there: [FurnitureDef, x: number][]) => {
    const others = there.map(([def, x]) => placed(def.id, def.dimensions, [x, 3 - def.dimensions[2] / 2], def));
    return { scene: sceneOf(...others, placed('tas', [3.98, 1, 1.2], [2, 1.44])), defOf: (uid: string) => there.find(([def]) => def.id === uid)?.[0] };
  };
  const ask = (def: FurnitureDef, { scene, defOf }: ReturnType<typeof room>) => rivalFor(scene, def, { level: 0, at: [2, 1.5] }, defOf);

  test('celui qui sert à la même chose, si le nouveau tient une fois l’ancien parti', () => {
    const living = room([sofa('ancien', 2.2), 1.2], [fakeDef('buffet', { dimensions: [1, 0.8, 0.5] }), 3]);
    expect(ask(sofa('nouveau', 2.4), living)).toBe('ancien');
    expect(ask(sofa('trop grand', 3.2), living)).toBeNull();
    expect(ask(fakeDef('lit', { slot: 'bed', category: 'bed', dimensions: [1.4, 0.5, 2] }), living)).toBeNull();
  });

  test('un évier remplace un évier, pas le meuble bas d’à côté', () => {
    const cooking = room([kitchen('tiroirs', ['cuisine', 'meuble bas']), 1.9], [kitchen('evier', ['cuisine', 'évier']), 3.2]);
    expect(ask(kitchen('grand évier', ['cuisine', 'évier']), cooking)).toBe('evier');
    expect(ask(kitchen('four', ['cuisine', 'four']), cooking)).toBeNull();
  });

  test('ce que l’ancien portait part avec lui', () => {
    const old = fakeDef('table', { slot: 'dining_table', category: 'table', dimensions: [1.4, 0.75, 0.8], surfaces: [0.75] });
    const wide = fakeDef('billard', { slot: 'dining_table', category: 'table', dimensions: [1.6, 0.8, 0.9] });
    const { scene, defOf } = room([old, 1.2]);
    const loaded: Scene = { space, others: [...scene.others, placed('pile', [0.3, 0.3, 0.3], [1.2, 2.6], { mount: 'surface' }, { z: 0.75 })] };
    expect(rivalFor(loaded, wide, { level: 0, at: [2, 1.5] }, defOf)).toBe('table');
  });

  test('dans la pièce visée, pas dans une autre ; l’objet sans modèle connu ne compte pas', () => {
    const living = room([sofa('ancien', 2.2), 1.2]);
    expect(rivalFor(living.scene, sofa('nouveau', 2.4), { level: 0, at: [5.6, 1.5] }, living.defOf)).toBeNull();
    expect(rivalFor(living.scene, sofa('nouveau', 2.4), { level: 0, at: [2, 1.5] }, () => undefined)).toBeNull();
  });
});
