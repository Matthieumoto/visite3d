import { describe, expect, test } from 'vitest';
import { boxPlan, placed } from './__fixtures__/boxPlan';
import { realCatalog, realLayout, realPlan, realPresets } from './__fixtures__/realData';
import { arrange } from './arrangement';
import type { Body } from './bodies';
import { dragged, grabAt, type Ray } from './drag';
import { containsPoint, penetration, pointInPolygon } from './geometry';
import { levelSpace } from './level';
import { isFree, type Scene } from './placement';
import { initialState, layoutContext, resolveItems } from './state';

type P3 = [number, number, number];

const space = levelSpace(boxPlan(), 0);
const scene = (...others: Body[]): Scene => ({ space, others });

/** Rayon d'un œil vers un point : [x, y du plan, hauteur]. */
function look(from: P3, to: P3): Ray {
  const d = to.map((v, i) => v - from[i]) as P3;
  const length = Math.hypot(...d);
  return { o: from, d: d.map((v) => v / length) as P3 };
}

/** Un glisser complet : on saisit l'objet en `grip`, puis on vise chaque point tour à tour. */
function drag(where: Scene, body: Body, eye: P3, grip: P3, ...targets: P3[]) {
  const hold = grabAt(body, look(eye, grip));
  let current = body, reached = true;
  for (const target of targets) {
    const next = dragged(where, current, look(eye, target), hold);
    if (!next) return { body: current, reached: false, aimed: false };
    ({ body: current, reached } = next);
  }
  return { body: current, reached, aimed: true };
}

const WALKER: P3 = [3.4, 0.4, 1.6];
/** Vue de dessus, un peu en arrière, comme dans la vue maison. */
const ABOVE: P3 = [3, -4, 9];

describe('saisir un objet', () => {
  const bodies: Record<string, [Body, P3]> = {
    'un meuble au sol': [placed('m', [0.8, 0.9, 0.5], [2, 1.7]), [2.1, 1.45, 0.7]],
    'un tapis': [placed('t', [1.6, 0.01, 1], [2, 1.5], { mount: 'rug', slot: 'rug' }), [2.3, 1.2, 0.01]],
    'un cadre': [placed('c', [0.5, 0.7, 0.03], [0.02, 1.5], { mount: 'wall', slot: 'wall_art' }, { rot: 90, z: 1.1 }), [0.035, 1.6, 1.3]],
    'un plafonnier': [placed('p', [0.5, 0.6, 0.5], [2, 1.5], { mount: 'ceiling', slot: 'lamp_ceiling' }, { z: 1.9 }), [2.1, 1.25, 2.1]],
  };
  for (const [name, [body, grip]] of Object.entries(bodies)) {
    test(`${name} ne bouge pas tant que le pointeur ne bouge pas, de près comme de haut`, () => {
      for (const eye of [WALKER, ABOVE]) {
        const { body: after } = drag(scene(), body, eye, grip, grip);
        expect(Math.hypot(after.pose.x - body.pose.x, after.pose.y - body.pose.y), name).toBeLessThan(0.006);
        expect(after.pose.z).toBeCloseTo(body.pose.z, 6);
      }
    });
  }

  test('attrapé de peu à côté (le doigt a déjà glissé hors de l’objet), il ne saute pas', () => {
    const rug = placed('t', [1.6, 0.01, 1], [2, 1.5], { mount: 'rug', slot: 'rug' });
    const frame = placed('c', [0.5, 0.7, 0.03], [0.02, 1.5], { mount: 'wall', slot: 'wall_art' }, { rot: 90, z: 1.1 });
    for (const eye of [WALKER, ABOVE]) {
      expect(drag(scene(), rug, eye, [2.95, 1.2, 0], [2.95, 1.2, 0]).body).toBe(rug);
      const { x, y } = drag(scene(), rug, eye, [2.95, 1.2, 0], [2.75, 1.4, 0]).body.pose;
      expect([x, y]).toEqual([expect.closeTo(1.8, 2), expect.closeTo(1.7, 2)]);
    }
    expect(drag(scene(), frame, WALKER, [0.035, 1.9, 1.3], [0.035, 1.9, 1.3]).body).toBe(frame);
    expect(drag(scene(), frame, WALKER, [0.035, 1.9, 1.3], [0.035, 1.6, 1.3]).body.pose.y).toBeCloseTo(1.2, 2);
  });

  test('sans toucher l’objet, son centre vient sous le pointeur', () => {
    const chair = placed('c', [0.5, 0.9, 0.5], [1, 2.2], { slot: 'chair' });
    const { body } = drag(scene(), chair, WALKER, [3, 2, 0], [2.5, 1.5, 0]);
    expect([body.pose.x, body.pose.y]).toEqual([expect.closeTo(2.5, 3), expect.closeTo(1.5, 3)]);
  });
});

describe('meuble au sol', () => {
  const table = placed('table', [0.8, 0.75, 0.6], [1.5, 1.2], { slot: 'coffee_table' });

  test('vu de haut, le point saisi reste exactement sous le pointeur', () => {
    const { body, reached } = drag(scene(), table, ABOVE, [1.6, 1.1, 0.75], [2.7, 1.5, 0.75]);
    expect(reached).toBe(true);
    expect(body.pose.x).toBeCloseTo(1.5 + 1.1, 3);
    expect(body.pose.y).toBeCloseTo(1.2 + 0.4, 3);
  });

  test('à pied, viser plus haut éloigne le meuble, même saisi à hauteur des yeux', () => {
    const wardrobe = placed('armoire', [0.6, 2, 0.4], [2.6, 1.2], { slot: 'plant' });
    const near = drag(scene(), wardrobe, WALKER, [2.6, 1, 1.6], [2.6, 1, 1.58]).body.pose;
    const far = drag(scene(), wardrobe, WALKER, [2.6, 1, 1.6], [2.6, 1, 1.68]).body.pose;
    expect(far.y).toBeGreaterThan(near.y);
    expect(far.y - near.y).toBeLessThan(1);
  });

  test('visé sur un mur, un rangement s’y adosse et se tourne vers la pièce', () => {
    const sideboard = placed('buffet', [1, 0.8, 0.4], [2, 1.5]);
    const west = drag(scene(), sideboard, WALKER, [2, 1.3, 0.5], [0, 2, 1.4]).body;
    expect(west.pose).toMatchObject({ rot: 90 });
    expect(west.pose.x).toBeCloseTo(0.21, 3);
    const armchair = placed('fauteuil', [0.8, 0.9, 0.8], [2, 1.5], { slot: 'armchair' }, { rot: 30 });
    const kept = drag(scene(), armchair, WALKER, [2, 1.3, 0.5], [0, 1.8, 1.4]).body;
    expect(kept.pose.rot).toBe(30);
    expect(isFree(scene(), kept)).toBe(true);
  });

  test('s’arrête contre un autre meuble, sans jamais le traverser', () => {
    const block = placed('bloc', [1, 1, 1], [3, 1.5]);
    const { body, reached } = drag(scene(block), table, ABOVE, [1.5, 1.2, 0.75], [2.1, 1.4, 0.75], [2.9, 1.5, 0.75]);
    expect(reached).toBe(false);
    expect(penetration(body.box, block.box)?.depth ?? 0).toBeLessThanOrEqual(0.02);
  });

  test('vu de haut, il passe d’une pièce à l’autre par-dessus la cloison', () => {
    const { body, reached } = drag(scene(), table, ABOVE, [1.5, 1.2, 0.75], [5.5, 1.6, 0.75]);
    expect(reached).toBe(true);
    expect(body.pose.x).toBeCloseTo(5.5, 3);
  });

  test('à pied, il passe par la porte ouverte mais pas à travers le mur', () => {
    const stool = placed('tabouret', [0.4, 0.5, 0.4], [3, 1.5], { slot: 'stool' });
    const eye: P3 = [1, 1.5, 1.6];
    expect(drag(scene(), stool, eye, [3, 1.5, 0.5], [5.2, 1.5, 0.5]).body.pose.x).toBeCloseTo(5.2, 3);
    expect(drag(scene(), stool, eye, [3, 1.5, 0.5], [5.2, 2.7, 0.5]).body.pose.x).toBeLessThan(4);
  });

  test('visé au ciel : rien ne bouge', () => {
    const garden = placed('banc', [1.2, 0.8, 0.5], [2, 6], { slot: 'outdoor_seat', category: 'outdoor' });
    expect(drag(scene(), garden, [2, 9, 1.6], [2, 6.2, 0.7], [2, 15, 9])).toMatchObject({ aimed: false });
  });

  test('sans plan, il glisse aussi et s’arrête contre les autres', () => {
    const bare: Scene = { space: null, others: [placed('bloc', [1, 1, 1], [3, 1.5])] };
    const { body } = drag(bare, table, ABOVE, [1.5, 1.2, 0.75], [3, 1.5, 0.75]);
    expect(isFree(bare, body)).toBe(true);
    expect(drag({ space: null, others: [] }, table, ABOVE, [1.5, 1.2, 0.75], [30, 1.5, 0.75]).aimed).toBe(true);
  });
});

describe('objet au mur', () => {
  const frame = placed('cadre', [0.6, 0.8, 0.03], [2, 2.98], { mount: 'wall', slot: 'wall_art' }, { rot: 0, z: 1.1 });
  const grip: P3 = [2, 2.965, 1.5];

  test('suit le pointeur le long du mur et en hauteur, puis change de mur', () => {
    const slid = drag(scene(), frame, WALKER, grip, [3.4, 3, 1.7]).body;
    expect(slid.pose.x).toBeCloseTo(3.4, 1);
    expect(slid.pose.z).toBeCloseTo(1.3, 1);
    const turned = drag(scene(), frame, WALKER, grip, [0, 1.8, 1.5]).body;
    expect(turned.pose).toMatchObject({ rot: 90 });
    expect(turned.pose.x).toBeLessThan(0.03);
    expect(turned.pose.y).toBeCloseTo(1.8, 1);
  });

  test('reste entre le sol et le plafond, et hors des fenêtres', () => {
    expect(drag(scene(), frame, WALKER, grip, [3.4, 3, 2.49]).body.pose.z).toBeCloseTo(1.7, 3);
    expect(drag(scene(), frame, WALKER, grip, [3, 2, 0]).body.pose.z).toBeGreaterThanOrEqual(0);
    const besideWindow = drag(scene(), frame, WALKER, grip, [1.9, 3, 1.5]).body;
    expect(Math.abs(besideWindow.pose.x - 2)).toBeGreaterThanOrEqual(0.699);
  });

  test('un élément haut de cuisine garde sa hauteur et se colle à son voisin', () => {
    const unit = (uid: string, x: number) => placed(uid, [0.6, 0.7, 0.35], [x, 2.821], { mount: 'wall', slot: 'kitchen_wall', mountHeight: 1.45 }, { z: 1.45 });
    const { body } = drag(scene(unit('un', 3)), unit('deux', 0.5), WALKER, [0.5, 2.65, 1.7], [3.62, 2.65, 2.2]);
    expect(body.pose).toMatchObject({ z: 1.45 });
    expect(body.pose.x).toBeCloseTo(3.6, 3);
  });

  test('il ne recouvre pas un autre cadre : il se range juste à côté', () => {
    const other = placed('autre', [0.8, 0.8, 0.03], [3.5, 2.98], { mount: 'wall', slot: 'wall_art' }, { rot: 0, z: 1.1 });
    const beside = drag(scene(other), frame, WALKER, grip, [3.3, 3, 1.5]).body;
    expect(beside.pose.x).toBeCloseTo(2.8, 2);
    // Plus haut que lui, la voie est libre.
    const low = placed('bas', [0.8, 0.5, 0.03], [3.2, 2.98], { mount: 'wall', slot: 'wall_art' }, { rot: 0, z: 0.3 });
    expect(drag(scene(low), frame, WALKER, grip, [3.2, 3, 1.5]).body.pose.x).toBeCloseTo(3.2, 1);
  });

  test('ni un objet profond accroché dans l’angle, sur l’autre mur', () => {
    const shelf = placed('etagere', [0.8, 0.9, 0.4], [0.204, 2.59], { mount: 'wall', slot: 'shelf' }, { rot: 90, z: 1 });
    const corner = drag(scene(shelf), frame, WALKER, grip, [0.3, 3, 1.5]).body;
    expect(corner.pose.x).toBeCloseTo(0.704, 2);
  });

  test('sans plan, il glisse dans le plan de son mur', () => {
    const { body } = drag({ space: null, others: [] }, frame, WALKER, grip, [2.8, 2.965, 1.5]);
    expect(body.pose.x).toBeCloseTo(2.8, 6);
    expect(body.pose.y).toBeCloseTo(2.98, 6);
  });
});

describe('plafond et dessus de meubles', () => {
  test('un plafonnier glisse au plafond et s’arrête aux murs', () => {
    const lamp = placed('lampe', [0.4, 0.5, 0.4], [2, 1.5], { mount: 'ceiling', slot: 'lamp_ceiling' }, { z: 2 });
    const moved = drag(scene(), lamp, WALKER, [2, 1.3, 2.2], [1.2, 2.2, 2.2]).body;
    expect(moved.pose.z).toBe(2);
    expect(moved.pose.x).toBeCloseTo(1.2, 3);
    const wall = drag(scene(), lamp, WALKER, [2, 1.3, 2.2], [0, 1.5, 1.5]).body;
    expect(isFree(scene(), wall)).toBe(true);
    expect(wall.pose.x).toBeLessThan(0.6);
  });

  test('un plafonnier ne se dépose pas dans le jardin, même vu de haut', () => {
    const lamp = placed('lampe', [0.4, 0.5, 0.4], [2, 1.5], { mount: 'ceiling', slot: 'lamp_ceiling' }, { z: 2 });
    const { pose } = drag(scene(), lamp, ABOVE, [2, 1.5, 2.2], [3, 6, 2.2]).body;
    expect(space!.rooms.some((r) => pointInPolygon([pose.x, pose.y], r.polygon))).toBe(true);
  });

  test('une suspension s’arrête contre sa voisine, puis passe de l’autre côté', () => {
    const lamp = (uid: string, x: number) => placed(uid, [0.6, 0.5, 0.6], [x, 1.5], { mount: 'ceiling', slot: 'lamp_ceiling' }, { z: 2 });
    const other = lamp('b', 2.2);
    const near = drag(scene(other), lamp('a', 1), ABOVE, [1, 1.5, 2.2], [2, 1.5, 2.2]).body;
    expect(isFree(scene(other), near)).toBe(true);
    expect(near.pose.x).toBeGreaterThan(1.4);
    const beyond = drag(scene(other), lamp('a', 1), ABOVE, [1, 1.5, 2.2], [2, 1.5, 2.2], [3.3, 1.5, 2.2]).body;
    expect(beyond.pose.x).toBeGreaterThan(2.8);
    expect(isFree(scene(other), beyond)).toBe(true);
  });

  test('un vase passe de la table au buffet, puis au sol', () => {
    const table = placed('table', [1, 0.75, 0.8], [1, 1.8], { slot: 'dining_table' });
    const sideboard = placed('buffet', [1.2, 0.9, 0.4], [3, 2.79]);
    const vase = placed('vase', [0.2, 0.3, 0.2], [1, 1.8], { mount: 'surface', slot: 'decor' }, { z: 0.75 });
    const where = scene(table, sideboard);
    const onSideboard = drag(where, vase, WALKER, [1, 1.7, 0.9], [3, 2.7, 1.05]).body;
    expect(onSideboard.pose.z).toBeCloseTo(0.9, 6);
    const edge = drag(where, vase, ABOVE, [1, 1.8, 1.05], [2.45, 2.8, 1.2]).body;
    expect(edge.pose.x).toBeCloseTo(2.5, 2);
    const onFloor = drag(where, vase, ABOVE, [1, 1.8, 1.05], [2.6, 1, 0.3]).body;
    expect(onFloor.pose).toMatchObject({ z: 0 });
    expect(onFloor.pose.x).toBeCloseTo(2.6, 2);
  });
});

/** Tiré vers soi, un objet passe devant la façade de son meuble : le sol visé est alors derrière elle, hors de vue. */
describe('objet tiré au-delà du bord de son meuble', () => {
  const desk = placed('console', [1.2, 0.8, 0.35], [2, 2.81], { slot: 'console' });
  const lamp = placed('lampe', [0.3, 0.4, 0.3], [2, 2.81], { mount: 'surface', slot: 'lamp_table' }, { z: 0.8 });
  const eye: P3 = [2, 0.4, 1.6], grip: P3 = [2, 2.66, 1];
  const pull = (...targets: P3[]) => drag(scene(desk), lamp, eye, grip, ...targets);

  test('le sol visé est caché par la console : il s’arrête au bord, et on voit que ça bloque', () => {
    for (const height of [1.2, 0.7, 0.4]) {
      const { body, reached } = pull([2, height > 1 ? 3 : 2.63, height]);
      expect([body.pose.z, reached], `visé à ${height} m`).toEqual([0.8, false]);
      expect(containsPoint(desk.box, body.pose.x, body.pose.y)).toBe(true);
    }
  });

  test('visé plus loin sur le côté : il va jusqu’au bout du plateau', () => {
    const { pose } = pull([2.6, 3, 1.1]).body;
    expect([pose.x, pose.z]).toEqual([expect.closeTo(2.45, 6), 0.8]);
  });

  test('à peine à côté du plateau, il se range au bord ; plus loin, il tombe à côté, bien en vue', () => {
    const vase = placed('vase', [0.1, 0.2, 0.1], [2.4, 2.8], { mount: 'surface', slot: 'decor' }, { z: 0.8 });
    const aside = (x: number) => drag(scene(desk), vase, ABOVE, [2.4, 2.8, 1], [x, 2.8, 1]);
    expect(aside(2.65)).toMatchObject({ reached: true, body: { pose: { x: expect.closeTo(2.55, 6), z: 0.8 } } });
    expect(aside(2.85).body.pose.z).toBe(0);
  });

  test('visé par terre devant la console, il y tombe', () => {
    const { body, reached } = pull([2, 1.5, 0]);
    expect([body.pose.z, reached]).toEqual([0, true]);
    expect(body.pose.y).toBeLessThan(2);
  });

  test('visé au-dessus de l’horizon : il ne bouge pas, même vers un mur dégagé', () => {
    for (const target of [[2, 3, 1.9], [0, 1.5, 1.9]] as P3[]) expect(pull(target)).toMatchObject({ body: lamp, reached: false });
  });

  test('tombé devant, puis ramené vers le haut : il attend devant la façade, et remonte sur le plateau', () => {
    const down: P3 = [2, 2.2, 0], front: P3 = [2, 2.63, 0.4];
    const waiting = pull(down, front);
    expect([waiting.body.pose.z, waiting.reached]).toEqual([0, false]);
    expect(waiting.body.pose.y).toBeLessThan(2.63);
    expect(pull(down, front, [2, 2.7, 1]).body.pose.z).toBe(0.8);
  });

  test('vu de haut, il ne tombe pas sous la table qu’on lui fait quitter', () => {
    const table = placed('table', [1.4, 0.75, 0.8], [2, 1.8], { slot: 'dining_table' });
    const vase = placed('vase', [0.2, 0.3, 0.2], [2, 1.6], { mount: 'surface', slot: 'decor' }, { z: 0.75 });
    const under = drag(scene(table), vase, ABOVE, [2, 1.6, 1.05], [2, 1.42, 0.3]);
    expect([under.body.pose.z, under.body.pose.y, under.reached]).toEqual([0.75, expect.closeTo(1.5, 6), false]);
    expect(drag(scene(table), vase, ABOVE, [2, 1.6, 1.05], [2, 0.8, 0.3]).body.pose.z).toBe(0);
  });

  test('une suspension cache le sol visé : il attend au bord ; un tapis ou un jouet ne cachent rien', () => {
    const table = placed('table', [1, 0.75, 0.8], [1, 1.8], { slot: 'dining_table' });
    const vase = placed('vase', [0.2, 0.3, 0.2], [1, 1.8], { mount: 'surface', slot: 'decor' }, { z: 0.75 });
    const rug = placed('tapis', [2, 0.01, 1.6], [2.4, 2], { mount: 'rug', slot: 'rug' });
    const toy = placed('jouet', [0.3, 0.3, 0.3], [2, 2.2], { mount: 'surface', slot: 'decor' });
    const hanging = placed('suspension', [0.6, 0.6, 0.6], [2.2, 1.32], { mount: 'ceiling', slot: 'lamp_ceiling' }, { z: 1.9 });
    const land = (...others: Body[]) => drag(scene(table, vase, ...others), vase, ABOVE, [1, 1.8, 1.05], [2, 2.4, 0.3]);
    expect(land(rug, toy)).toMatchObject({ reached: true, body: { pose: { x: expect.closeTo(2, 1), z: 0 } } });
    expect(land(hanging)).toMatchObject({ reached: false, body: { pose: { z: 0.75 } } });
  });

  test('le nez dans une étagère murale, on peut encore poser par terre', () => {
    const shelf = placed('etagere', [0.8, 0.6, 0.4], [2, 0.3], { mount: 'wall', slot: 'shelf' }, { rot: 180, z: 1.4 });
    expect(drag(scene(desk, shelf), lamp, eye, grip, [2, 1.5, 0]).body.pose.z).toBe(0);
  });

  test('une bougie déjà sur le bord d’une baignoire ne glisse pas au-dessus de l’eau', () => {
    const bath = placed('bain', [1.7, 1, 0.86], [2, 1.5], { slot: 'bathtub', category: 'bathroom', surfaces: [0.58] });
    const candle = placed('bougie', [0.1, 0.1, 0.1], [1.2, 1.5], { mount: 'surface', slot: 'decor' }, { z: 0.58 });
    expect(drag(scene(bath), candle, ABOVE, [1.2, 1.5, 0.63], [2, 1.5, 0.63])).toMatchObject({ body: candle, reached: false });
    expect(drag(scene(bath), candle, ABOVE, [1.2, 1.5, 0.63], [2, 0.5, 0]).body.pose.z).toBe(0);
  });

  test('sur une tablette plus haute que les yeux, il suit le pointeur le long de la tablette', () => {
    const shelf = placed('tablette', [1.2, 0.04, 0.3], [2, 2.84], { mount: 'wall', slot: 'shelf', surfaces: [0.04] }, { z: 1.8 });
    const book = placed('livre', [0.1, 0.2, 0.1], [2, 2.84], { mount: 'surface', slot: 'decor' }, { z: 1.84 });
    const { body, reached } = drag(scene(shelf), book, eye, [2, 2.79, 1.94], [2.3, 2.79, 1.94]);
    expect([body.pose.z, reached]).toEqual([1.84, true]);
    expect(body.pose.x).toBeCloseTo(2.3, 1);
  });

  test('un jouet déjà par terre passe toujours sous une table', () => {
    const toy = placed('ours', [0.3, 0.3, 0.3], [2, 0.8], { mount: 'surface', slot: 'decor' });
    const { body } = drag(scene(desk), toy, eye, [2, 0.7, 0.1], [2, 2.9, 0.1]);
    expect([body.pose.z, containsPoint(desk.box, body.pose.x, body.pose.y)]).toEqual([0, true]);
  });
});

describe('vraie maison : la lampe de la console du séjour, tirée vers soi', () => {
  const plan = realPlan(), space = levelSpace(plan, 0)!;
  const ctx = layoutContext(realLayout(), realCatalog(), realPresets().furnitureStyles ?? [], { plan });
  const others = [...arrange(resolveItems(ctx, initialState(ctx)), (level) => levelSpace(plan, level)).values()].filter((b) => b.level === 0);
  const desk = others.find((b) => b.uid === 'sejour_console')!, lamp = others.find((b) => b.uid === 'sejour_console_lampe')!;
  const room = plan.levels[0].rooms.find((r) => r.id === 'sejour')!.polygon;
  const grip: P3 = [lamp.box.x - lamp.box.hd, lamp.box.y, lamp.z0 + 0.25];

  /** Tous les demi-mètres, les endroits du séjour où l'on tient debout. */
  const eyes = Array.from({ length: 9 * 16 }, (_, i): P3 => [-4.75 + (i % 9) / 2, -3.75 + Math.floor(i / 9) / 2, 1.6])
    .filter(([x, y]) => pointInPolygon([x, y], room) && isFree({ space, others }, placed('visiteur', [0.5, 1.7, 0.5], [x, y], { slot: 'plant' })));

  test('d’où que l’on soit, elle reste sur la console ou tombe dans le séjour, jamais derrière ni dessous', () => {
    expect(eyes.length).toBeGreaterThan(10);
    const ends = eyes.map((eye) => {
      const hold = grabAt(lamp, look(eye, grip));
      let current = lamp;
      for (let step = 1; step <= 40; step++) {
        const target = grip.map((v, i) => v + (([eye[0], eye[1], 0][i] - v) * step) / 41) as P3;
        current = dragged({ space, others }, current, look(eye, target), hold)?.body ?? current;
        const { x, y, z } = current.pose;
        const fine = z > 0.1 || (pointInPolygon([x, y], room) && !containsPoint(desk.box, x, y));
        expect(fine, `depuis ${eye[0]} ; ${eye[1]} : posée en ${x} ; ${y} ; ${z}`).toBe(true);
      }
      return current.pose.z;
    });
    expect(ends.filter((z) => z === 0).length).toBeGreaterThan(eyes.length / 2);
  });
});
