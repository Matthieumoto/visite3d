import { describe, expect, test } from 'vitest';
import type { PlanData } from '../types';
import { boxPlan, placed } from './__fixtures__/boxPlan';
import { bodyAt, shifted, type Body } from './bodies';
import { penetration } from './geometry';
import { levelSpace } from './level';
import { blockersOf, isFree, isLarge, march, pathClear, settle, shutsDoor, turned, warningsOf, type Scene } from './placement';

const space = levelSpace(boxPlan(), 0)!;
/** La porte « rue » de la maquette, deux fois plus large. */
const widePlan = (): PlanData => {
  const plan = boxPlan(), [level] = plan.levels;
  const walls = level!.walls.map((w) => (w.name === 'sud' ? { ...w, openings: w.openings.map((o) => ({ ...o, width: 1.6 })) } : w));
  return { ...plan, levels: [{ ...level!, walls }] };
};
const scene = (...others: Body[]): Scene => ({ space, others });
const kinds = (s: Scene, b: Body, from?: Body) => blockersOf(s, b, from).map((x) => x.kind);

describe('murs', () => {
  test('un meuble au sol ne traverse pas un mur, à 2 cm près', () => {
    expect(isFree(scene(), placed('m', [1, 0.8, 0.5], [2, 1.5]))).toBe(true);
    expect(kinds(scene(), placed('m', [1, 0.8, 0.5], [0.4, 1.5]))).toEqual(['wall']);
    expect(isFree(scene(), placed('m', [1, 0.8, 0.5], [0.485, 1.5]))).toBe(true);
  });

  test('un meuble ne tient pas dans l’embrasure d’une porte', () => {
    expect(kinds(scene(), placed('m', [0.3, 0.8, 0.3], [4.05, 1.5]))).toContain('wall');
  });

  test('un tapis est arrêté par les murs, un tableau et un objet posé jamais', () => {
    expect(isFree(scene(), placed('t', [1, 0.01, 1], [0.2, 1.5], { mount: 'rug', slot: 'rug' }))).toBe(false);
    expect(isFree(scene(), placed('c', [1, 0.6, 0.03], [2, 2.98], { mount: 'wall', slot: 'wall_art' }))).toBe(true);
    expect(isFree(scene(), placed('v', [0.2, 0.3, 0.2], [0.05, 1.5], { mount: 'surface', slot: 'decor' }))).toBe(true);
  });

  test('un meuble d’intérieur ne sort pas dans le jardin, un meuble de jardin oui, mais pas à perte de vue', () => {
    expect(kinds(scene(), placed('m', [1, 0.8, 0.5], [3, 6]))).toEqual(['outside']);
    const garden = { category: 'outdoor', slot: 'outdoor_table' } as const;
    expect(isFree(scene(), placed('g', [1, 0.8, 0.5], [3, 6], garden))).toBe(true);
    expect(isFree(scene(), placed('g', [1, 0.8, 0.5], [3, 40], garden))).toBe(false);
  });

  test('un vélo, une voiture ou un chien peuvent sortir : le catalogue le dit par ses mots', () => {
    const bike = (tags: string[], at: [number, number]) => placed('v', [1.7, 1, 0.6], at, { category: 'utility', slot: 'utility', tags });
    expect(isFree(scene(), bike(['vélo', 'extérieur'], [3, 6]))).toBe(true);
    expect(isFree(scene(), bike(['vélo', 'extérieur'], [2, 1.5]))).toBe(true);
    expect(isFree(scene(), bike(['vélo', 'extérieur'], [3, 40]))).toBe(false);
    expect(kinds(scene(), bike(['vélo', 'garage'], [3, 6]))).toEqual(['outside']);
  });

  test('ce qui pend au plafond reste dans la maison, même une plante', () => {
    const hanging = (at: [number, number], change = {}) => placed('lampe', [0.4, 0.5, 0.4], at, { mount: 'ceiling', slot: 'lamp_ceiling', ...change }, { z: 2 });
    expect(isFree(scene(), hanging([2, 1.5]))).toBe(true);
    expect(kinds(scene(), hanging([3, 6]))).toEqual(['outside']);
    expect(kinds(scene(), hanging([3, 6], { slot: 'plant', category: 'plant' }))).toEqual(['outside']);
    // Déjà dehors (ancienne sauvegarde) : on peut encore la bouger pour la rentrer.
    expect(isFree(scene(), hanging([3, 5]), hanging([3, 6]))).toBe(true);
  });
});

describe('objets accrochés au même mur', () => {
  const frame = (uid: string, x: number, z = 1.1) => placed(uid, [0.6, 0.8, 0.03], [x, 2.98], { mount: 'wall', slot: 'wall_art' }, { z });

  test('deux cadres ne se recouvrent pas ; l’un au-dessus de l’autre, ils ne se gênent pas', () => {
    expect(blockersOf(scene(frame('un', 3)), frame('deux', 3.4))).toEqual([{ kind: 'furniture', name: 'un' }]);
    expect(isFree(scene(frame('un', 3)), frame('deux', 3.6))).toBe(true);
    expect(isFree(scene(frame('un', 3, 0.2)), frame('deux', 3, 1.2))).toBe(true);
  });

  test('des cadres minces non plus : l’épaisseur ne décide pas', () => {
    const thin = (uid: string, x: number) => placed(uid, [0.6, 0.8, 0.015], [x, 2.98], { mount: 'wall', slot: 'wall_art' }, { z: 1.1 });
    expect(kinds(scene(thin('un', 3)), thin('deux', 3.4))).toEqual(['furniture']);
    expect(isFree(scene(thin('un', 3)), thin('deux', 3.6))).toBe(true);
  });

  test('deux meubles hauts se serrent d’un centimètre, pas plus', () => {
    const cupboard = (uid: string, x: number) => placed(uid, [0.6, 0.7, 0.35], [x, 2.8], { mount: 'wall', slot: 'kitchen_wall' }, { z: 1.45 });
    expect(isFree(scene(cupboard('un', 3)), cupboard('deux', 3.59))).toBe(true);
    expect(kinds(scene(cupboard('un', 3)), cupboard('deux', 3.55))).toEqual(['furniture']);
  });

  test('dans un angle, le cadre d’un mur n’entre pas dans le meuble de l’autre', () => {
    const cupboard = placed('haut', [0.8, 0.7, 0.35], [0.18, 2.595], { mount: 'wall', slot: 'kitchen_wall' }, { rot: 90, z: 1.2 });
    const thin = placed('cadre', [0.6, 0.8, 0.015], [0.4, 2.98], { mount: 'wall', slot: 'wall_art' }, { z: 1.1 });
    expect(kinds(scene(cupboard), thin)).toEqual(['furniture']);
    expect(kinds(scene(thin), cupboard)).toEqual(['furniture']);
  });

  test('une crédence habille le mur : on accroche par-dessus, mais pas une autre crédence', () => {
    const tiles = (uid: string, x: number) => placed(uid, [1.2, 0.55, 0.018], [x, 2.98], { mount: 'wall', slot: 'kitchen_wall' }, { z: 0.9 });
    const shelf = placed('étagère', [0.9, 0.44, 0.22], [3, 2.88], { mount: 'wall', slot: 'kitchen_wall' }, { z: 1.2 });
    const rail = placed('torchons', [0.6, 0.4, 0.09], [3, 2.95], { mount: 'wall', slot: 'decor' }, { z: 1 });
    expect(isFree(scene(tiles('un', 3)), shelf)).toBe(true);
    expect(isFree(scene(shelf, rail), tiles('un', 3))).toBe(true);
    expect(kinds(scene(tiles('un', 3)), tiles('deux', 3.3))).toEqual(['furniture']);
  });

  test('un cadre n’est pas gêné par un meuble bas ni par un plafonnier', () => {
    const low = placed('buffet', [1.2, 0.9, 0.4], [3, 2.79]);
    const lamp = placed('lampe', [0.4, 0.5, 0.4], [3, 2.5], { mount: 'ceiling', slot: 'lamp_ceiling' }, { z: 2 });
    expect(isFree(scene(low, lamp), frame('un', 3))).toBe(true);
  });
});

describe('objets pendus au plafond', () => {
  const lamp = (uid: string, x: number, y = 1.5) => placed(uid, [0.6, 0.5, 0.6], [x, y], { mount: 'ceiling', slot: 'lamp_ceiling' }, { z: 2 });

  test('deux suspensions ne se traversent pas, et on peut les séparer', () => {
    expect(isFree(scene(lamp('b', 2.5)), lamp('a', 1.9))).toBe(true);
    expect(blockersOf(scene(lamp('b', 2.5)), lamp('a', 2.2))).toMatchObject([{ kind: 'furniture', name: 'b', push: { nx: expect.closeTo(-1, 5) } }]);
    expect(isFree(scene(lamp('b', 2.5)), lamp('a', 2.1), lamp('a', 2.2))).toBe(true);
  });

  test('ni un placard accroché au mur', () => {
    const cupboard = placed('placard', [0.8, 0.7, 0.35], [2, 2.8], { mount: 'wall', slot: 'kitchen_wall' }, { z: 1.7 });
    expect(kinds(scene(cupboard), lamp('a', 2, 2.5))).toEqual(['furniture']);
    expect(kinds(scene(lamp('a', 2, 2.5)), cupboard)).toEqual(['furniture']);
    expect(isFree(scene(cupboard), lamp('a', 2, 2.2))).toBe(true);
  });
});

describe('meubles qui ne touchent le sol que par leurs pieds', () => {
  const outdoor = { category: 'outdoor', slot: 'outdoor_decor' } as const;
  const parasol = placed('parasol', [3, 2.5, 3], [3, 6], { ...outdoor, feet: [[0, 0, 0.5, 0.5]] });
  const bench = (x: number) => placed('banc', [1, 0.8, 0.5], [x, 6], { category: 'outdoor', slot: 'outdoor_seat' });

  test('un banc va sous la toile d’un parasol, pas dans son pied', () => {
    expect(isFree(scene(parasol), bench(4))).toBe(true);
    expect(kinds(scene(parasol), bench(3.3))).toEqual(['furniture']);
    expect(kinds(scene(bench(3.3)), parasol)).toEqual(['furniture']);
  });

  test('la toile, elle, ne traverse pas la façade', () => {
    expect(kinds(scene(), placed('parasol', [3, 2.5, 3], [3, 4], { ...outdoor, feet: [[0, 0, 0.5, 0.5]] }))).toContain('wall');
  });

  test('une pergola laisse passer entre ses poteaux', () => {
    const posts: [number, number, number, number][] = [[-1.4, 0, 0.1, 0.1], [1.4, 0, 0.1, 0.1]];
    const pergola = placed('pergola', [3, 2.4, 0.2], [1, -0.7], { ...outdoor, feet: posts });
    expect(isFree(scene(), pergola)).toBe(true);
    expect(kinds(scene(), placed('mur', [3, 2.4, 0.2], [1, -0.7], outdoor))).toEqual(['passage']);
  });
});

describe('parcelle', () => {
  test('un meuble de jardin va partout sur la parcelle, jamais au-delà', () => {
    const large = { space: levelSpace({ ...boxPlan(), yard: { rect: [-4, -4, 12, 30], ground: -0.15, areas: [] } }, 0)!, others: [] };
    const garden = { category: 'outdoor', slot: 'tree' } as const;
    expect(isFree(large, placed('arbre', [1, 4, 1], [3, 28], garden))).toBe(true);
    expect(isFree(large, placed('arbre', [1, 4, 1], [3, 31], garden))).toBe(false);
    expect(isFree(large, placed('arbre', [1, 4, 1], [-4.5, 2], garden))).toBe(false);
  });

  /** Sans parcelle connue, le jardin de la maquette va jusqu'à x = 12,3 et y = 8,2. */
  const pergola = (x: number, y = 6, rot = 0) => placed('pergola', [3.5, 2.4, 3], [x, y], { category: 'outdoor', slot: 'outdoor_decor' }, { rot });

  test('il y tient tout entier : son centre dedans ne suffit pas', () => {
    expect(isFree(scene(), pergola(10.5))).toBe(true);
    expect(kinds(scene(), pergola(11))).toEqual(['outside']);
    // De travers, ce sont ses coins qui dépassent.
    expect(kinds(scene(), pergola(10.5, 5.5, 45))).toEqual(['outside']);
  });

  test('une haie plantée sur la limite est à sa place, à 2 cm près', () => {
    const hedge = (x: number) => placed('haie', [4, 1.6, 0.7], [x, 5], { category: 'outdoor', slot: 'hedge' }, { rot: 90 });
    expect(isFree(scene(), hedge(12.3 - 0.35 + 0.015))).toBe(true);
    expect(kinds(scene(), hedge(12.3 - 0.35 + 0.03))).toEqual(['outside']);
  });

  test('tiré au-delà de la clôture, il la longe au lieu de rester coincé', () => {
    const end = march(scene(), pergola(9, 5), 12, 6.5);
    expect(end.box.x).toBeCloseTo(12.3 - 1.75, 1);
    expect(end.box.y).toBeCloseTo(6.5, 1);
    expect(isFree(scene(), end)).toBe(true);
  });

  test('un meuble d’intérieur sorti par erreur n’est pas repoussé vers la clôture : c’est dehors qui ne convient pas', () => {
    expect(blockersOf(scene(), placed('m', [1, 0.8, 0.5], [3, 6]))).toEqual([{ kind: 'outside', name: '' }]);
  });
});

test('grande pièce : ce qui prend 2 m au sol ; la toile d’un parasol et le feuillage d’un arbre ne comptent pas', () => {
  const large = (size: [number, number, number], feet?: [number, number, number, number][]) => isLarge(placed('x', size, [0, 6], { category: 'outdoor', feet }));
  expect([large([2, 2.2, 1.6]), large([1.9, 0.8, 1.2])]).toEqual([true, false]);
  expect(large([2.5, 2.55, 2.5], [[0, 0, 0.5, 0.5]]), 'parasol').toBe(false);
  expect(large([3.5, 2.5, 3.4], [[-1.3, -1.1, 0.2, 0.2], [1.1, 1.3, 0.2, 0.2]]), 'pergola : le vide entre ses poteaux compte').toBe(true);
});

describe('ce qui n’a pas sa place dans une pièce', () => {
  const upstairs: Scene = { space: { ...space, index: 1, ground: false }, others: [] };

  test('un arbre, même petit, et une haie se plantent au jardin', () => {
    for (const slot of ['tree', 'hedge'] as const) {
      const plant = (y: number) => placed('p', [1, 1.6, 0.5], [2, y], { category: 'outdoor', slot });
      expect(kinds(scene(), plant(1.5))).toEqual(['rooted']);
      expect(isFree(scene(), plant(6))).toBe(true);
      expect(kinds(upstairs, plant(1.5))).toEqual(['rooted']);
    }
  });

  test('un abri plus haut que le plafond reste dehors', () => {
    const shed = (y: number) => placed('abri', [1.5, 2.8, 1.5], [2, y], { category: 'outdoor', slot: 'outdoor_decor' });
    expect(kinds(scene(), shed(1.5))).toEqual(['tall']);
    expect(isFree(scene(), shed(6))).toBe(true);
  });

  test('un objet déjà mal placé peut encore bouger : il faut pouvoir l’en sortir', () => {
    const tree = (x: number) => placed('p', [1, 4, 1], [x, 1.5], { category: 'outdoor', slot: 'tree' });
    expect(isFree(scene(), tree(2.2), tree(2))).toBe(true);
  });
});

describe('meubles entre eux', () => {
  const table = placed('table', [1.4, 0.75, 0.8], [2, 1.5], { slot: 'dining_table' });
  const sofa = placed('sofa', [2, 0.8, 0.9], [2, 1.5], { slot: 'sofa' });

  test('deux meubles au sol ne se chevauchent pas, à 2 cm près', () => {
    expect(kinds(scene(sofa), placed('m', [0.5, 0.8, 0.5], [2, 2.1]))).toEqual(['furniture']);
    expect(isFree(scene(sofa), placed('m', [0.5, 0.8, 0.5], [2, 2.185]))).toBe(true);
  });

  test('un meuble ne se gêne pas lui-même', () => {
    expect(isFree(scene(sofa), placed('sofa', [2, 0.8, 0.9], [2.1, 1.5], { slot: 'sofa' }))).toBe(true);
  });

  test('une chaise se glisse sous une table jusqu’à 0,35 m, pas plus ; un fauteuil non', () => {
    const chairAt = (y: number, slot: 'chair' | 'stool' | 'armchair' = 'chair') => placed('c', [0.45, 0.9, 0.5], [2, y], { slot });
    expect(isFree(scene(table), chairAt(1.1 - 0.25 + 0.34))).toBe(true);
    expect(isFree(scene(table), chairAt(1.1 - 0.25 + 0.37))).toBe(false);
    expect(isFree(scene(table), chairAt(1.1 - 0.25 + 0.34, 'stool'))).toBe(true);
    expect(isFree(scene(table), chairAt(1.1 - 0.25 + 0.34, 'armchair'))).toBe(false);
  });

  test('un tabouret s’avance sous le débord d’un îlot, de ce côté-là seulement', () => {
    const island = placed('ilot', [1.2, 0.91, 0.9], [2, 1.5], { slot: 'kitchen_base', legroom: 0.25 });
    const stoolAt = (x: number, y: number, slot: 'stool' | 'armchair' = 'stool') => placed('t', [0.36, 0.66, 0.36], [x, y], { slot });
    const behind = 1.5 + 0.45 + 0.18;
    expect(isFree(scene(island), stoolAt(2, behind - 0.25))).toBe(true);
    expect(isFree(scene(stoolAt(2, behind - 0.25)), island), 'quand c’est l’îlot qu’on déplace').toBe(true);
    expect(isFree(scene(island), stoolAt(2, behind - 0.3)), 'trop loin').toBe(false);
    expect(isFree(scene(island), stoolAt(2, 1.5 - 0.45 - 0.18 + 0.1)), 'côté tiroirs').toBe(false);
    expect(isFree(scene(island), stoolAt(2 + 0.6 + 0.18 - 0.1, 1.5)), 'au bout').toBe(false);
    expect(isFree(scene(island), stoolAt(2, behind - 0.2, 'armchair')), 'un fauteuil').toBe(false);
  });

  test('un tapis passe sous tout, un lustre et un tableau ne gênent rien au sol', () => {
    const rug = placed('r', [3, 0.01, 2], [2, 1.5], { mount: 'rug', slot: 'rug' });
    const lamp = placed('l', [0.6, 0.5, 0.6], [2, 1.5], { mount: 'ceiling', slot: 'lamp_ceiling' }, { z: 2 });
    const art = placed('w', [1, 0.7, 0.03], [2, 1.5], { mount: 'wall', slot: 'wall_art' }, { z: 0.3 });
    const vase = placed('v', [0.2, 0.3, 0.2], [2, 1.5], { mount: 'surface', slot: 'decor' });
    expect(isFree(scene(rug, lamp, art, vase), sofa)).toBe(true);
    expect(isFree(scene(sofa, lamp, art, vase), rug)).toBe(true);
    for (const b of [lamp, art, vase]) expect(isFree(scene(sofa, rug), b), b.uid).toBe(true);
  });

  test('un meuble haut perché ne gêne pas un meuble bas : on compare les hauteurs', () => {
    const cupboard = placed('haut', [1, 0.7, 0.35], [2, 1.5], { slot: 'kitchen_wall' }, { z: 1.4 });
    expect(isFree(scene(cupboard), placed('bas', [1, 0.9, 0.6], [2, 1.5]))).toBe(true);
    expect(isFree(scene(cupboard), placed('frigo', [0.6, 1.9, 0.6], [2, 1.5]))).toBe(false);
  });
});

describe('déjà en collision au départ', () => {
  test('on peut en sortir petit à petit, mais pas s’enfoncer davantage', () => {
    const sofa = placed('sofa', [2, 0.8, 0.9], [2, 1.5]);
    const stuck = placed('m', [0.5, 0.8, 0.5], [2.9, 1.5]);
    expect(isFree(scene(sofa), stuck)).toBe(false);
    expect(isFree(scene(sofa), shifted(stuck, 0.05, 0), stuck)).toBe(true);
    expect(isFree(scene(sofa), shifted(stuck, -0.05, 0), stuck)).toBe(false);
  });

  test('un meuble rangé dehors par erreur peut revenir', () => {
    const lost = placed('m', [0.5, 0.8, 0.5], [2, 6]);
    expect(isFree(scene(), shifted(lost, 0, -0.1), lost)).toBe(true);
    expect(isFree(scene(), shifted(lost, 0, -4), lost)).toBe(true);
  });
});

describe('portes', () => {
  const low = (x: number, y: number) => placed('bas', [0.6, 0.5, 0.4], [x, y]);
  const tall = (x: number, y: number) => placed('armoire', [0.6, 1.9, 0.4], [x, y], { slot: 'wardrobe' });

  test('un meuble haut est refusé devant une porte, un meuble bas est accepté avec un avertissement', () => {
    expect(kinds(scene(), tall(1, 0.5))).toEqual(['passage']);
    expect(isFree(scene(), low(1, 0.5))).toBe(true);
    expect(warningsOf(scene(), low(1, 0.5))).toEqual([{ kind: 'passage', name: 'rue', depth: expect.closeTo(0.4, 1) }]);
  });

  test('à plus de 0,7 m de la porte, plus rien à redire', () => {
    expect(isFree(scene(), tall(1, 0.95))).toBe(true);
    expect(warningsOf(scene(), low(1, 0.95))).toEqual([]);
  });

  test('un tapis devant une porte ne pose pas de problème', () => {
    expect(warningsOf(scene(), placed('t', [0.6, 0.01, 0.4], [1, 0.4], { mount: 'rug', slot: 'rug' }))).toEqual([]);
  });

  test('un meuble de cuisine sous un placard accroché trop bas est signalé, pas refusé', () => {
    const cupboard = placed('placard', [1, 0.7, 0.35], [3, 2.8], { mount: 'wall', slot: 'kitchen_wall' }, { z: 1.4 });
    expect(isFree(scene(cupboard), placed('frigo', [0.6, 1.9, 0.6], [3, 2.69]))).toBe(true);
    expect(warningsOf(scene(cupboard), placed('frigo', [0.6, 1.9, 0.6], [3, 2.69]))).toEqual([{ kind: 'overlap', name: 'placard', depth: expect.any(Number) }]);
    expect(warningsOf(scene(cupboard), placed('bas', [0.6, 0.9, 0.6], [3, 2.69]))).toEqual([]);
  });

  test('une armoire dans une suspension se signale, une table dessous non', () => {
    const lamp = placed('suspension', [0.5, 0.9, 0.5], [2.5, 1.6], { mount: 'ceiling', slot: 'lamp_ceiling' }, { z: 1.6 });
    expect(warningsOf(scene(lamp), placed('armoire', [1, 2, 0.6], [2.5, 1.5]))).toEqual([{ kind: 'overlap', name: 'suspension', depth: expect.any(Number) }]);
    expect(warningsOf(scene(lamp), placed('table', [1.6, 0.75, 0.9], [2.5, 1.5]))).toEqual([]);
  });
});

describe('porte barrée', () => {
  /** Devant la porte « rue », large de 0,8 m : son passage va de x = 0,6 à 1,4 et de y = 0 à 0,7. */
  const box = (x: number, y: number, size: [number, number, number] = [0.6, 0.5, 0.4]) => placed('bas', size, [x, y]);

  test('un meuble, même bas, en plein devant : oui ; à côté, ou au bord du passage : non', () => {
    expect(shutsDoor(space, box(1, 0.3))).toBe(true);
    expect(shutsDoor(space, box(2.2, 0.3))).toBe(false);
    // 15 cm dans le passage, qui en fait 70 : on entre encore.
    expect(shutsDoor(space, box(1, 0.75))).toBe(false);
  });

  test('il reste de quoi passer d’un côté : non ; un peu de chaque côté ne suffit pas', () => {
    const wide = levelSpace(widePlan(), 0)!;                          // la même porte, large de 1,6 m
    expect(shutsDoor(wide, box(0.5, 0.3, [0.6, 0.5, 0.4]))).toBe(false);
    expect(shutsDoor(wide, box(1, 0.3, [0.6, 0.5, 0.4]))).toBe(true);
  });

  test('un meuble mince collé contre l’ouverture la barre aussi', () => {
    expect(shutsDoor(space, box(1, 0.1, [0.7, 0.7, 0.17]))).toBe(true);
  });

  test('deux meubles ne la barrent pas à eux deux', () => {
    const wide = levelSpace(widePlan(), 0)!;
    const left = placed('gauche', [0.7, 0.5, 0.4], [0.5, 0.3]), right = placed('droite', [0.7, 0.5, 0.4], [1.5, 0.3]);
    expect([shutsDoor(wide, left), shutsDoor(wide, right)]).toEqual([false, false]);
    expect(shutsDoor(wide, right, [left])).toBe(true);
  });

  test('on passe entre les pieds d’une pergola, et sur un tapis', () => {
    const posts: [number, number, number, number][] = [[-1.4, 0, 0.1, 0.1], [1.4, 0, 0.1, 0.1]];
    expect(shutsDoor(space, placed('pergola', [3, 2.4, 0.2], [1, -0.7], { category: 'outdoor', slot: 'outdoor_decor', feet: posts }))).toBe(false);
    expect(shutsDoor(space, placed('t', [0.6, 0.01, 0.4], [1, 0.3], { mount: 'rug', slot: 'rug' }))).toBe(false);
  });

  test('sans plan, il n’y a pas de porte à barrer', () => {
    expect(shutsDoor(null, box(1, 0.3))).toBe(false);
  });
});

describe('settle (repousser hors des obstacles)', () => {
  test('ressort d’un mur du bon côté, au contact', () => {
    const out = settle(scene(), placed('m', [1, 0.8, 0.5], [0.2, 0.1]), 1)!;
    expect(out.box.x).toBeCloseTo(0.5, 2);
    expect(out.box.y).toBeCloseTo(0.25, 2);
    expect(isFree(scene(), out)).toBe(true);
  });

  test('range une chaise sous la table plutôt que de la rejeter', () => {
    const table = placed('table', [1.4, 0.75, 0.8], [2, 1.5], { slot: 'dining_table' });
    const chair = settle(scene(table), placed('c', [0.45, 0.9, 0.5], [2, 1.3], { slot: 'chair' }), 1)!;
    expect(penetration(chair.box, table.box)!.depth).toBeCloseTo(0.35, 2);
  });

  test('rend null si rien ne tient à portée, ou s’il faut changer de pièce', () => {
    expect(settle(scene(), placed('grand', [4.4, 0.8, 0.5], [2, 1.5]), 2)).toBeNull();
    const wardrobe = placed('bloc', [2.6, 0.8, 2.9], [2.6, 1.5]);
    const pushed = settle(scene(wardrobe), placed('m', [0.6, 0.8, 0.6], [3.6, 1.2]), 3);
    expect(pushed === null || pushed.box.x < 4).toBe(true);
  });
});

describe('march (glisser le long des obstacles)', () => {
  test('va au but si la voie est libre', () => {
    const end = march(scene(), placed('m', [0.6, 0.8, 0.4], [1, 1.5]), 2.5, 2);
    expect(end.box.x).toBeCloseTo(2.5, 2);
    expect(end.box.y).toBeCloseTo(2, 2);
  });

  test('s’arrête contre le mur et glisse le long', () => {
    const end = march(scene(), placed('m', [0.6, 0.8, 0.4], [1.5, 1.5]), -3, 2.5);
    expect(end.box.x).toBeCloseTo(0.3, 1);
    expect(end.box.y).toBeGreaterThan(2);
    expect(isFree(scene(), end)).toBe(true);
  });

  test('ne traverse jamais une cloison, même pour un petit objet', () => {
    const end = march(scene(), placed('pot', [0.1, 0.2, 0.1], [3.5, 0.5]), 6, 0.5);
    expect(end.box.x).toBeLessThan(4);
  });
});

describe('pathClear', () => {
  test('on passe par une porte, pas à travers une cloison', () => {
    expect(pathClear(space, [3, 1.5], [5, 1.5])).toBe(true);
    expect(pathClear(space, [3, 0.5], [5, 0.5])).toBe(false);
    expect(pathClear(null, [3, 0.5], [5, 0.5])).toBe(true);
  });
});

describe('turned (pivoter)', () => {
  test('pivote sur place quand il y a la place', () => {
    const b = turned(scene(), placed('m', [1, 0.8, 0.5], [2, 1.5]), 90)!;
    expect(b.pose).toMatchObject({ x: 2, y: 1.5, rot: 90 });
  });

  test('se décale un peu si besoin, refuse si c’est trop', () => {
    const near = turned(scene(), placed('m', [1, 0.8, 0.5], [2, 0.3]), 90)!;
    expect(near.box.y).toBeCloseTo(0.5, 2);
    expect(turned(scene(), placed('long', [2.6, 0.8, 0.5], [2, 0.25]), 90)).toBeNull();
  });
});

describe('sans plan', () => {
  test('seuls les meubles se gênent entre eux', () => {
    const sofa = placed('sofa', [2, 0.8, 0.9], [2, 1.5]);
    const bare: Scene = { space: null, others: [sofa] };
    expect(isFree(bare, placed('m', [1, 0.8, 0.5], [50, 50]))).toBe(true);
    expect(isFree(bare, placed('m', [1, 0.8, 0.5], [2, 1.5]))).toBe(false);
    expect(warningsOf(bare, bodyAt(sofa, sofa.pose))).toEqual([]);
  });
});
