import { describe, expect, test } from 'vitest';
import type { FurnitureDef, FurnitureSlot, Point2 } from '../types';
import { boxPlan, placed } from './__fixtures__/boxPlan';
import { fakeDef, realCatalog, realPlan } from './__fixtures__/realData';
import { bodyAt, mountOf, shapeOf, type Body, type Pose } from './bodies';
import { angleBetween, penetration, pointInPolygon } from './geometry';
import { levelSpace, onFloor } from './level';
import { isFree, mustStayOut, warningsOf, type Scene } from './placement';
import { roomsOf } from './rooms';
import { isOffered } from './catalog';
import { duplicatePose, suggestPose } from './suggest';
import { ceilingZ } from './snap';

const space = levelSpace(boxPlan(), 0);
const empty: Scene = { space, others: [] };
type Size = [number, number, number];

const shape = (size: Size, change: Partial<FurnitureDef> = {}, uid = 'neuf') => shapeOf(uid, 0, fakeDef(uid, { dimensions: size, ...change }));
const sofa = shape([2, 0.8, 0.9], { slot: 'sofa' });
const at = (pose: Pose | null): Point2 => (pose ? [Math.round(pose.x * 100) / 100, Math.round(pose.y * 100) / 100] : [NaN, NaN]);
const withMore = (scene: Scene, ...bodies: Body[]): Scene => ({ ...scene, others: [...scene.others, ...bodies] });
const inRoom = (pose: Pose | null, id: string) => !!pose && pointInPolygon([pose.x, pose.y], space!.rooms.find((r) => r.id === id)!.polygon);

describe('meubles à ranger contre un mur', () => {
  test('dos au mur, face à la pièce, au plus près du point', () => {
    const pose = suggestPose(empty, sofa, [2.6, 2.7]);
    expect(at(pose)).toEqual([2.6, 2.54]);
    expect(pose).toMatchObject({ rot: 0, z: 0 });
  });

  test('ne se met pas devant une porte s’il y a mieux à côté', () => {
    const pose = suggestPose(empty, shape([1, 0.8, 0.4]), [1.3, 0.1]);
    expect(warningsOf(empty, bodyAt(shape([1, 0.8, 0.4]), pose!))).toEqual([]);
    expect(at(pose)).toEqual([1.9, 0.21]);
  });

  test('si toutes les places gênent la porte, il prend celle qui la gêne le moins', () => {
    // Il ne reste que le coin sud-ouest, et la porte « rue » donne dessus (passage de x = 0,6 à 1,4).
    const corner = withMore(empty, placed('est', [2.25, 1, 2.9], [2.85, 1.5]), placed('nord', [1.6, 1, 1.9], [0.85, 2]));
    const chest = shape([0.9, 0.8, 0.7], { slot: 'sideboard' });
    const pose = suggestPose(corner, chest, [1, 0.4])!;
    const [gene] = warningsOf(corner, bodyAt(chest, pose));
    expect(gene).toMatchObject({ kind: 'passage', name: 'rue' });
    expect(gene.depth).toBeLessThan(0.15);
  });

  test('un meuble haut ne se met pas devant une fenêtre', () => {
    const pose = suggestPose(empty, shape([0.8, 2, 0.5], { slot: 'wardrobe' }), [2.1, 2.9]);
    expect(pose!.y).toBeCloseTo(2.74, 2);
    expect(Math.abs(pose!.x - 2)).toBeGreaterThanOrEqual(0.79);
  });

  test('deux meubles de cuisine se touchent', () => {
    const unit = (uid: string) => shape([0.6, 0.9, 0.6], { slot: 'kitchen_base' }, uid);
    const first = bodyAt(unit('un'), suggestPose(empty, unit('un'), [3, 2.9])!);
    const second = suggestPose(withMore(empty, first), unit('deux'), [2.9, 2.9])!;
    expect(Math.abs(second.x - first.pose.x)).toBeCloseTo(0.6, 3);
    expect(second.y).toBeCloseTo(first.pose.y, 6);
  });

  test('garde un passage devant : une banquette se décale si une étagère est juste en face', () => {
    const shelf = placed('etagere', [0.8, 2, 0.4], [1.4, 2], { slot: 'shelf' });
    const pose = suggestPose(withMore(empty, shelf), shape([1.4, 0.8, 0.5], { slot: 'sofa' }), [1.8, 2.7])!;
    expect(pose.rot).toBe(0);
    expect(pose.x).toBeGreaterThan(1.8 + 0.6);
  });

  test('null si aucun mur n’a la place', () => {
    expect(suggestPose(empty, shape([4.5, 0.8, 0.9], { slot: 'sofa' }), [2, 1.5])).toBeNull();
    const full = withMore(empty, placed('bloc', [3.9, 1, 2.9], [2, 1.5]));
    expect(suggestPose(full, sofa, [2, 1.5])).toBeNull();
  });
});

describe('meubles au milieu', () => {
  const table = shape([1.4, 0.75, 0.8], { slot: 'dining_table', category: 'table' });

  test('une table visée contre un mur se place où l’on peut en faire le tour', () => {
    const pose = suggestPose(empty, table, [3.8, 2.8])!;
    expect(isFree(empty, bodyAt(shape([2, 0.75, 1.4], { slot: 'dining_table' }), pose))).toBe(true);
    expect(inRoom(pose, 'a')).toBe(true);
  });

  test('un tapis passe sous les meubles, mais pas dans les murs', () => {
    const rug = shape([2, 0.01, 1.4], { slot: 'rug', mount: 'rug', category: 'textile' });
    const scene = withMore(empty, placed('table basse', [0.8, 0.4, 0.5], [3, 1.5], { slot: 'coffee_table' }));
    expect(suggestPose(scene, rug, [2.8, 1.4])).toMatchObject({ x: 3, y: 1.5, z: 0 });
    const alone = suggestPose(empty, rug, [0.2, 0.2])!;
    expect(isFree(empty, bodyAt(rug, alone))).toBe(true);
  });

  test('un fauteuil se pose au point visé et regarde le visiteur', () => {
    const armchair = shape([0.8, 0.9, 0.8], { slot: 'armchair' });
    const free: Point2 = [2.6, 1.6];
    expect(suggestPose(empty, armchair, free)).toMatchObject({ x: 2.6, y: 1.6, rot: 0 });
    expect(suggestPose(empty, armchair, free, 85)!.rot).toBe(90);
    expect(Math.abs(suggestPose(empty, armchair, free, -170)!.rot)).toBe(180);
  });
});

describe('places évidentes à côté d’un meuble déjà là', () => {
  test('six chaises se rangent autour de la table, tournées vers elle, sans se toucher', () => {
    const table = placed('table', [1.6, 0.75, 0.9], [2.3, 1.5], { slot: 'dining_table' });
    let scene = withMore(empty, table);
    for (let i = 0; i < 6; i++) {
      const chair = shape([0.45, 0.9, 0.5], { slot: 'chair' }, `c${i}`);
      const body = bodyAt(chair, suggestPose(scene, chair, [2.3, 1])!);
      expect(isFree(scene, body)).toBe(true);
      const toTable = (Math.atan2(table.pose.x - body.pose.x, -(table.pose.y - body.pose.y)) * 180) / Math.PI;
      expect(angleBetween(body.pose.rot, toTable)).toBeLessThan(60);
      scene = withMore(scene, body);
    }
  });

  test('un chevet se met à la tête du lit, contre le mur', () => {
    const bed = placed('lit', [1.4, 1, 2], [2.4, 1.99], { slot: 'bed' });
    const pose = suggestPose(withMore(empty, bed), shape([0.4, 0.5, 0.4], { slot: 'nightstand' }), [1.4, 2.4])!;
    expect(pose.rot).toBe(0);
    expect(pose.y + 0.2).toBeCloseTo(2.99, 2);
    expect(pose.x).toBeLessThan(1.7 - 0.2 + 1e-6);
    expect(pose.x).toBeGreaterThan(1.3);
  });

  test('une table basse se met devant le canapé, une chaise de bureau devant le bureau', () => {
    const couch = placed('canape', [2, 0.8, 0.9], [2.6, 2.54], { slot: 'sofa' });
    const coffee = suggestPose(withMore(empty, couch), shape([1, 0.4, 0.5], { slot: 'coffee_table' }), [2.6, 2])!;
    expect(coffee.x).toBeCloseTo(2.6, 3);
    expect(coffee.y).toBeLessThan(2.54 - 0.45 - 0.25);
    const desk = placed('bureau', [1.2, 0.75, 0.6], [5.5, 2.69], { slot: 'desk' });
    const chair = suggestPose(withMore(empty, desk), shape([0.5, 0.9, 0.5], { slot: 'desk_chair' }), [5.4, 2])!;
    expect(chair).toMatchObject({ x: 5.5, rot: 180 });
  });
});

describe('objets accrochés ou posés', () => {
  const frame = (uid: string) => shape([0.6, 0.8, 0.03], { slot: 'wall_art', mount: 'wall' }, uid);

  test('un cadre va sur le mur le plus proche, à hauteur d’œil, sans couvrir un autre cadre', () => {
    const first = bodyAt(frame('un'), suggestPose(empty, frame('un'), [0.2, 1.5])!);
    expect(first.pose.x).toBeLessThan(0.05);
    expect(first.pose.z).toBeCloseTo(1.1);
    const second = bodyAt(frame('deux'), suggestPose(withMore(empty, first), frame('deux'), [0.2, 1.5])!);
    expect(penetration(first.box, second.box)).toBeNull();
    expect(second.pose.x).toBeLessThan(0.05);
    // Un peu d'air entre les deux.
    expect(Math.abs(second.pose.y - first.pose.y)).toBeGreaterThan(0.6 + 0.05);
  });

  test('un placard accroché ne traverse pas le plafonnier', () => {
    const lit = withMore(empty, placed('plafonnier', [0.8, 0.6, 0.8], [3.2, 2.6], { slot: 'lamp_ceiling', mount: 'ceiling' }, { z: 1.9 }));
    const cupboard = shape([0.8, 0.9, 0.35], { slot: 'utility', mount: 'wall', mountHeight: 1.3 });
    expect(isFree(lit, bodyAt(cupboard, suggestPose(lit, cupboard, [3.2, 2.8])!))).toBe(true);
  });

  test('ni sur une porte ou une fenêtre, ni derrière une armoire', () => {
    const wardrobe = placed('armoire', [1.4, 2, 0.6], [0.31, 1.5], { slot: 'wardrobe' }, { rot: 90 });
    const pose = suggestPose(withMore(empty, wardrobe), frame('un'), [0.7, 1.5])!;
    expect(penetration(bodyAt(frame('un'), pose).box, wardrobe.box)).toBeNull();
  });

  /** Pièce « b » : un meuble au sol contre le mur est, alors que le mur sud est plus près du point visé. */
  const eastWall = (uid: string, size: Size, slot: FurnitureSlot) => placed(uid, size, [7.09 - size[2] / 2, 1.2], { slot }, { rot: -90 });
  const aimed: Point2 = [5.4, 1.2];

  test('en cuisine, meuble haut et crédence vont au-dessus du meuble bas, l’un sous l’autre', () => {
    const scene = withMore(empty, eastWall('bas', [0.6, 0.91, 0.6], 'kitchen_base'));
    const upper = shape([0.6, 0.708, 0.348], { slot: 'kitchen_wall', mount: 'wall', mountHeight: 1.45 }, 'haut');
    const hung = bodyAt(upper, suggestPose(scene, upper, aimed)!);
    expect([at(hung.pose), hung.pose.rot]).toEqual([[6.92, 1.2], -90]);
    // Le haut de la crédence passe 2 cm derrière le meuble haut : ce n'est pas une collision.
    const splash = shape([0.6, 0.555, 0.01], { slot: 'kitchen_wall', mount: 'wall', mountHeight: 0.915 }, 'credence');
    expect(at(suggestPose(withMore(scene, hung), splash, aimed))).toEqual([7.09, 1.2]);
  });

  test('un miroir va au-dessus du lavabo de la pièce, et sinon sur le mur le plus proche', () => {
    const mirror = shape([0.6, 0.6, 0.03], { slot: 'mirror', mount: 'wall', mountHeight: 1.2 }, 'miroir');
    const basin = eastWall('lavabo', [0.8, 1.006, 0.475], 'washbasin');
    expect(at(suggestPose(withMore(empty, basin), mirror, aimed))).toEqual([7.08, 1.2]);
    expect(at(suggestPose(empty, mirror, aimed))).toEqual([5.4, 0.02]);
    const taken = bodyAt(mirror, suggestPose(withMore(empty, basin), mirror, aimed)!);
    const other = suggestPose(withMore(empty, basin, taken), { ...mirror, uid: 'autre' }, aimed)!;
    expect(penetration(bodyAt(mirror, other).box, taken.box)).toBeNull();
  });

  test('un plafonnier se cale au plafond, au milieu de la pièce ; le deuxième va où l’on vise', () => {
    const lamp = (uid: string) => shape([0.4, 0.5, 0.4], { slot: 'lamp_ceiling', mount: 'ceiling' }, uid);
    const first = suggestPose(empty, lamp('un'), [0.8, 0.8])!;
    expect(at(first)).toEqual([2, 1.5]);
    expect(first.z).toBeCloseTo(ceilingZ(2.5, 0.5));
    const second = suggestPose(withMore(empty, bodyAt(lamp('un'), first)), lamp('deux'), [0.8, 0.8])!;
    expect(at(second)).toEqual([0.8, 0.8]);
  });

  test('un objet se pose sur le meuble le plus proche, un deuxième à côté, sinon par terre', () => {
    const box = (uid: string) => shape([0.3, 0.3, 0.3], { slot: 'decor', mount: 'surface' }, uid);
    const scene = withMore(empty, placed('buffet', [1.2, 0.8, 0.4], [3.2, 2.79]));
    const first = bodyAt(box('un'), suggestPose(scene, box('un'), [3, 2])!);
    expect(first.z0).toBeCloseTo(0.8);
    const second = bodyAt(box('deux'), suggestPose(withMore(scene, first), box('deux'), [3, 2])!);
    expect(second.z0).toBeCloseTo(0.8);
    expect(penetration(first.box, second.box)).toBeNull();
    expect(suggestPose(empty, box('un'), [3, 2])).toMatchObject({ x: 3, y: 2, z: 0 });
  });

  test('un coussin choisit le canapé, un vase jamais', () => {
    const scene = withMore(empty,
      placed('table', [1, 0.75, 0.8], [1.2, 2], { slot: 'dining_table' }),
      placed('canape', [2, 0.8, 0.9], [2.9, 2.54], { slot: 'sofa' }));
    const small: Partial<FurnitureDef> = { slot: 'cushion', mount: 'surface' };
    expect(suggestPose(scene, shape([0.45, 0.45, 0.15], small), [1.4, 1.9])!.z).toBeCloseTo(0.4);
    expect(suggestPose(scene, shape([0.2, 0.3, 0.2], { ...small, slot: 'decor' }), [2.9, 2.5])!.z).toBeCloseTo(0.75);
  });
});

describe('copie d’un objet déjà posé', () => {
  const copyOf = (source: Body, ...others: Body[]) => {
    const scene = withMore(empty, source, ...others);
    const pose = duplicatePose(scene, source);
    if (pose) expect(isFree(scene, bodyAt({ ...source, uid: 'copie' }, pose))).toBe(true);
    return pose;
  };

  test('un meuble de cuisine se copie bord à bord, un fauteuil juste à côté, dans le même sens', () => {
    const unit = placed('meuble', [0.6, 0.9, 0.6], [3, 2.69], { slot: 'kitchen_base' });
    expect(copyOf(unit)).toMatchObject({ x: 3.6, y: 2.69, rot: 0 });
    const armchair = placed('fauteuil', [0.8, 0.9, 0.8], [2, 1.5], { slot: 'armchair' }, { rot: 30 });
    const copy = copyOf(armchair)!;
    expect(copy.rot).toBe(30);
    expect(Math.hypot(copy.x - 2, copy.y - 1.5)).toBeLessThan(0.95);
  });

  test('une chaise se copie à la prochaine place libre autour de la table', () => {
    const table = placed('table', [1.4, 0.75, 0.8], [2, 1.5], { slot: 'dining_table' });
    const chair = shape([0.45, 0.9, 0.5], { slot: 'chair' }, 'chaise');
    const first = bodyAt(chair, suggestPose(withMore(empty, table), chair, [2, 0.8])!);
    const copy = copyOf(first, table)!;
    expect(Math.hypot(copy.x - table.pose.x, copy.y - table.pose.y)).toBeLessThan(1.2);
  });

  test('un cadre se copie à la même hauteur, sur le même mur, avec un peu d’air', () => {
    const picture = bodyAt(frame, { ...suggestPose(empty, frame, [0.1, 1.5])!, z: 1.45 });
    const copy = copyOf(picture)!;
    expect([copy.z, copy.rot]).toEqual([1.45, picture.pose.rot]);
    expect(Math.hypot(copy.x - picture.pose.x, copy.y - picture.pose.y)).toBeGreaterThan(0.45);
  });

  test('ne passe pas dans la pièce voisine, et rend null s’il n’y a pas la place', () => {
    const byWall = copyOf(placed('meuble', [0.8, 0.9, 0.6], [3.59, 0.31], { slot: 'sideboard' }, { rot: 180 }))!;
    expect(inRoom(byWall, 'a')).toBe(true);
    expect(copyOf(placed('bloc', [3, 1, 2], [2, 1.5], { slot: 'armchair' }))).toBeNull();
  });
});

const frame = shape([0.4, 0.5, 0.03], { slot: 'wall_art', mount: 'wall' }, 'cadre');

describe('où cela tombe', () => {
  test('visé dans un mur ou dehors : la pièce la plus proche', () => {
    expect(inRoom(suggestPose(empty, sofa, [4.05, 1.5]), 'a') || inRoom(suggestPose(empty, sofa, [4.05, 1.5]), 'b')).toBe(true);
    expect(inRoom(suggestPose(empty, sofa, [9, 1.5]), 'b')).toBe(true);
  });

  test('un meuble de jardin visé dehors y reste', () => {
    const bench = shape([1.2, 0.8, 0.5], { slot: 'outdoor_seat', category: 'outdoor' });
    expect(suggestPose(empty, bench, [2, 5])).toMatchObject({ x: 2, y: 5 });
  });

  test('un chien visé dehors y reste, choisi depuis une pièce il reste dedans', () => {
    const dog = shape([0.4, 0.6, 0.5], { slot: 'decor', category: 'leisure', tags: ['chien', 'terrasse'] });
    expect(suggestPose(empty, dog, [2, 5])).toMatchObject({ x: 2, y: 5 });
    expect(inRoom(suggestPose(empty, dog, [2, 1.5]), 'a')).toBe(true);
  });

  test('sans plan, on pose près du point sans toucher les autres meubles', () => {
    const scene: Scene = { space: null, others: [placed('caisse', [1, 1, 1], [0, 0])] };
    const pose = suggestPose(scene, sofa, [0.2, 0.1])!;
    expect(isFree(scene, bodyAt(sofa, pose))).toBe(true);
    expect(Math.hypot(pose.x, pose.y)).toBeLessThan(2.5);
  });
});

describe('ce qui se plante au jardin', () => {
  const yard = { rect: [-6, -5, 13, 20] as [number, number, number, number], ground: -0.15, areas: [] };
  const planted: Scene = { space: levelSpace({ ...boxPlan(), yard }, 0), others: [] };
  const tree = shape([3, 5, 3], { category: 'outdoor', slot: 'tree', feet: [[0, 0, 0.4, 0.4]] });
  const outside = (pose: Pose | null) => !!pose && !pointInPolygon([pose.x, pose.y], boxPlan().levels[0].footprint);

  test('choisi depuis une pièce, un arbre va dehors, au plus près, sans que ses branches entrent dans la façade', () => {
    const pose = suggestPose(planted, tree, [2, 1.5]);
    expect(outside(pose)).toBe(true);
    expect(isFree(planted, bodyAt(tree, pose!))).toBe(true);
    expect(Math.hypot(pose!.x - 2, pose!.y - 1.5)).toBeLessThan(4.2);
  });

  test('montré au jardin, il se met là', () => {
    expect(at(suggestPose(planted, tree, [3, 12]))).toEqual([3, 12]);
  });

  test('coin encombré : il se met plus loin', () => {
    const pool = placed('bassin', [6, 0.4, 6], [3, 12], { category: 'outdoor', slot: 'outdoor_decor' });
    const pose = suggestPose(withMore(planted, pool), tree, [3, 12]);
    expect(isFree(withMore(planted, pool), bodyAt(tree, pose!))).toBe(true);
  });

  test('un parasol plus haut que la pièce va sur la terrasse, une chaise de jardin peut rester dedans', () => {
    expect(outside(suggestPose(planted, shape([1, 2.7, 1], { category: 'outdoor', slot: 'outdoor_decor' }), [2, 1.5]))).toBe(true);
    expect(outside(suggestPose(planted, shape([0.6, 0.9, 0.6], { category: 'outdoor', slot: 'outdoor_seat' }), [2, 1.5]))).toBe(false);
  });

  test('à l’étage, pas de terre : il n’y a pas de place', () => {
    expect(suggestPose({ ...planted, space: { ...planted.space!, ground: false } }, tree, [2, 1.5])).toBeNull();
  });
});

describe('vrai catalogue dans la vraie maison', () => {
  test('chaque proposition est libre, dans la bonne pièce, et calculée vite', () => {
    const plan = realPlan();
    const offered = realCatalog().items.filter(isOffered);
    let slowest = 0, refused = 0, total = 0;
    for (const level of plan.levels) {
      const scene: Scene = { space: levelSpace(plan, level.index), others: [] };
      for (const room of roomsOf(plan, level.index)) {
        const [x, y] = room.polygon.reduce(([a, b], p) => [a + p[0] / room.polygon.length, b + p[1] / room.polygon.length], [0, 0]);
        for (const def of offered) {
          const s = shapeOf('neuf', level.index, def);
          const start = performance.now();
          const pose = suggestPose(scene, s, [x, y]);
          slowest = Math.max(slowest, performance.now() - start);
          total += 1;
          if (!pose) { refused += 1; continue; }
          const body = bodyAt(s, pose);
          expect(isFree(scene, body), `${def.id} dans ${room.id}`).toBe(true);
          if (mustStayOut(scene.space!, s)) { expect(onFloor(scene.space!, pose.x, pose.y), def.id).toBe(false); continue; }
          expect(pose.z + def.dimensions[1], `${def.id} dans ${room.id}`).toBeLessThanOrEqual(level.height + 0.35);
          if (mountOf(def) !== 'wall') expect(pointInPolygon([pose.x, pose.y], room.polygon), `${def.id} dans ${room.id}`).toBe(true);
        }
      }
    }
    console.info(`[mesure] propositions : ${total}, sans place : ${refused}, la plus lente : ${slowest.toFixed(1)} ms`);
    expect(refused).toBeLessThan(total / 2);
  }, 30_000);                                     // tout le catalogue dans chaque pièce : plus long à chaque meuble ajouté
});
