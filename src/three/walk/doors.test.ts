import { Object3D, Quaternion, Vector3 } from 'three';
import { describe, expect, test, vi } from 'vitest';
import { box, door, scene, type DoorShape } from './__fixtures__/shapes';
import { collisionWorldFromScene } from './CollisionWorld';
import { RUN_SPEED, WALK_SPEED } from './constants';
import { doorsFromScene, type DoorSystem } from './doors';
import type { DoorPlayer } from './types';

const FRAME = 1 / 60;
const DEG = Math.PI / 180;

/** Porte de 80 cm le long de X, de x = 0 à 0,8, dans le plan z = 0. Avec +75° le battant part vers -Z. */
function single(over: Partial<DoorShape> = {}) {
  const node = door({ name: 'ch1', ...over });
  const doors = doorsFromScene(scene(node));
  return { node, doors };
}

/** Double porte de x = 0 à 1,6 : deux battants de 76 cm ouverts du même côté. */
function double() {
  const left = door({ name: 'sejour', width: 0.76 });
  const right = door({ name: 'sejour_2', at: [1.6, 0, 0], wallDeg: 180, openDeg: -75, width: 0.76 });
  return { left, right, doors: doorsFromScene(scene(left, right)) };
}

/** Angle (degrés) entre le vantail et l'axe X du monde, dans le plan. */
function leafAngle(node: Object3D): number {
  node.updateWorldMatrix(true, true);
  const dir = new Vector3(1, 0, 0).transformDirection(node.matrixWorld);
  return Math.atan2(-dir.z, dir.x) / DEG;
}

const at = (x: number, z: number, vx = 0, vz = 0, y = 0): DoorPlayer => ({ x, y, z, vx, vz });

function run(doors: DoorSystem, seconds: number, player: DoorPlayer | null = null) {
  for (let i = 0; i < Math.round(seconds / FRAME); i++) doors.update(FRAME, player);
}

describe('doorsFromScene', () => {
  test.each([0, 30, 90, 165, 180, -90, -120])('fermée, le battant est dans le plan du mur (mur à %i°)', (wallDeg) => {
    for (const openDeg of [75, -75, 85, -85, 100]) {
      const { node } = single({ wallDeg, openDeg });
      const gap = Math.abs(((leafAngle(node) - wallDeg + 540) % 360) - 180);
      expect(gap).toBeLessThan(0.01);
    }
  });

  test('ouverte, elle retrouve exactement la position du .glb', () => {
    const node = door({ name: 'ch1', wallDeg: 90, openDeg: -85 });
    const rest = node.quaternion.clone();
    const doors = doorsFromScene(scene(node));
    doors.open('ch1');
    run(doors, 1);
    expect(node.quaternion.angleTo(rest)).toBeLessThan(1e-6);
  });

  test('sans openDeg, on suppose 75°', () => {
    const node = door({ name: 'ancienne' });
    node.userData = {};
    doorsFromScene(scene(node));
    expect(leafAngle(node)).toBeCloseTo(0, 5);
  });

  test('un openDeg illisible revient aussi à 75°', () => {
    const node = door({ name: 'abimee' });
    node.userData.openDeg = 'grand ouvert';
    doorsFromScene(scene(node));
    expect(leafAngle(node)).toBeCloseTo(0, 5);
  });

  test('le battant bouge même si le viewer a figé les matrices (matrixAutoUpdate coupé)', () => {
    const node = door({ name: 'ch1' });
    const house = scene(node);
    node.matrixAutoUpdate = false;
    const doors = doorsFromScene(house);
    expect(leafAngle(node)).toBeCloseTo(0, 5);
    doors.open('ch1', { instant: true });
    expect(leafAngle(node)).toBeCloseTo(75, 4);
  });

  test("c'est l'enfant _leaf qui fait la porte battante, pas le préfixe", () => {
    const garage = new Object3D();
    garage.name = 'door_garage_garage';
    garage.add(box([0, 2], [0, 2], [0, 0.1], 'door_garage_garage_panel'));
    const doors = doorsFromScene(scene(garage, door({ name: 'garage_cuisine' })));
    expect(doors.ids).toEqual(['garage_cuisine']);
  });

  test('« nom » et « nom_2 » forment une seule ouverture, « sdb » et « sdb2 » deux portes', () => {
    expect(double().doors.ids).toEqual(['sejour']);
    const two = doorsFromScene(scene(door({ name: 'sdb' }), door({ name: 'sdb2', at: [4, 0, 0] })));
    expect(two.ids).toEqual(['sdb', 'sdb2']);
  });

  /** Blender numérote les noms en double (« door_wc.001 ») et GLTFLoader retire le point. */
  const numbered = (node: Object3D, suffix = '001') => {
    for (const o of [node, ...node.children]) o.name += suffix;
    return node;
  };

  test('deux étages peuvent avoir chacun leur porte « wc »', () => {
    const house = scene(door({ name: 'wc', parts: ['handle'] }), numbered(door({ name: 'wc', at: [0, 2.7, 0], parts: ['handle'] })));
    const doors = doorsFromScene(house);
    expect(doors.ids).toEqual(['wc', 'wc001']);
    expect(doors.blockers()).toHaveLength(2);
    // Le second battant n'est pas pris pour un mur.
    expect(collisionWorldFromScene(house).triangleCount).toBe(0);
  });

  test('… et chacun leur double porte', () => {
    const pair = () => [door({ name: 'sejour', width: 0.76 }), door({ name: 'sejour_2', at: [1.6, 0, 0], wallDeg: 180, openDeg: -75, width: 0.76 })];
    const upstairs = pair().map((node) => numbered(node));
    for (const node of upstairs) node.position.y = 2.7;
    const doors = doorsFromScene(scene(...pair(), ...upstairs));
    expect(doors.list().map((d) => [d.id, d.leaves])).toEqual([['sejour', 2], ['sejour001', 2]]);
  });

  test('une chambre 101 est une porte comme une autre', () => {
    expect(doorsFromScene(scene(door({ name: 'ch101' }))).ids).toEqual(['ch101']);
  });

  test('deux portes exactement du même nom marchent toutes les deux', () => {
    const [a, b] = [door({ name: 'ch1' }), door({ name: 'ch1', at: [4, 0, 0] })];
    const doors = doorsFromScene(scene(a, b));
    expect(doors.ids).toHaveLength(2);
    expect(doors.blockers()).toHaveLength(2);
    const second = doors.byNode(b) as string;
    expect(second).not.toBe(doors.byNode(a));
    doors.open(second, { instant: true });
    expect([leafAngle(a) + 0, leafAngle(b)]).toEqual([expect.closeTo(0, 4), expect.closeTo(75, 4)]);
  });

  test('deux portes éloignées dont le nom finit par _2 restent deux portes', () => {
    const doors = doorsFromScene(scene(door({ name: 'chambre' }), door({ name: 'chambre_2', at: [4, 0, 0] })));
    expect(doors.ids).toEqual(['chambre', 'chambre_2']);
    doors.open('chambre_2', { instant: true });
    expect(doors.get('chambre')?.state).toBe('closed');
  });

  test("« nom_2 » avant « nom » dans le fichier donne la même ouverture", () => {
    const right = door({ name: 'sejour_2', at: [1.6, 0, 0], wallDeg: 180, openDeg: -75, width: 0.76 });
    const doors = doorsFromScene(scene(right, door({ name: 'sejour', width: 0.76 })));
    expect(doors.ids).toEqual(['sejour']);
    expect(doors.get('sejour')?.leaves).toBe(2);
  });

  test("tient compte de la position et de l'orientation du niveau", () => {
    const node = door({ name: 'ch1', at: [1, 0, 2] });
    const level = scene(node);
    level.position.set(10, 2.7, 0);
    level.rotation.y = Math.PI / 2;
    const [box0] = doorsFromScene(level).blockers();
    // Charnière à (10 + 2, -1) puis vantail le long de -Z.
    expect(box0).toMatchObject({ x: expect.closeTo(12, 5), z: expect.closeTo(-1.4, 5), minY: expect.closeTo(2.7, 5) });
    expect(Math.abs(Math.sin(box0.rot))).toBeCloseTo(1, 5);
  });

  test('un second système sur la même maison retrouve les mêmes positions', () => {
    const node = door({ name: 'ch1', wallDeg: 90 });
    const house = scene(node);
    doorsFromScene(house);
    // Le premier a fermé la porte : le second ne doit pas prendre cette position pour la position ouverte.
    const doors = doorsFromScene(house);
    expect(leafAngle(node)).toBeCloseTo(90, 4);
    doors.open('ch1', { instant: true });
    expect(leafAngle(node)).toBeCloseTo(165, 4);
  });

  test('on peut démarrer portes ouvertes', () => {
    const node = door({ name: 'ch1' });
    const doors = doorsFromScene(scene(node), { initial: 'open' });
    expect(doors.get('ch1')?.state).toBe('open');
    expect(leafAngle(node)).toBeCloseTo(75, 4);
  });
});

describe('solidité', () => {
  test('fermée, le vantail est un obstacle ; dès qu’il bouge il ne bloque plus', () => {
    const { doors } = single();
    expect(doors.blockers()).toHaveLength(1);
    expect(doors.blockers()[0]).toMatchObject({ halfX: expect.closeTo(0.4, 5), halfZ: expect.closeTo(0.02, 5), minY: expect.closeTo(0, 5), maxY: expect.closeTo(2.1, 5) });
    doors.open('ch1');
    expect(doors.blockers()).toHaveLength(0);
    run(doors, 1);
    expect(doors.blockers()).toHaveLength(0);
    doors.close('ch1');
    doors.update(FRAME, null);
    expect(doors.get('ch1')?.state).toBe('closing');
    expect(doors.blockers()).toHaveLength(0);
    run(doors, 1);
    expect(doors.blockers()).toHaveLength(1);
  });

  test('on sait lesquelles sont fermées, sous leur nom dans le plan ; le même ensemble tant que rien ne change', () => {
    const { doors } = single();
    const { shut } = doors;
    doors.update(FRAME, null);
    expect([[...shut], doors.shut === shut]).toEqual([['ch1'], true]);
    doors.open('ch1');
    expect(doors.shut.size).toBe(0);
    doors.close('ch1');
    run(doors, 1);
    expect([...doors.shut]).toEqual(['ch1']);
  });

  test("l'épaisseur du vantail ne compte pas la poignée", () => {
    const { doors } = single({ parts: ['glass', 'handle'] });
    expect(doors.blockers()[0].halfZ).toBeCloseTo(0.02, 5);
  });

  test('une double porte a deux battants solides', () => {
    expect(double().doors.blockers()).toHaveLength(2);
  });
});

describe('ouverture automatique', () => {
  test.each([
    ['à 1 m : pas encore', at(0.4, 1, 0, -WALK_SPEED), 'closed'],
    ['à 0,85 m : elle s’ouvre', at(0.4, 0.85, 0, -WALK_SPEED), 'opening'],
    ['de travers mais vers elle', at(-0.3, 0.6, 1.3, -1.3), 'opening'],
    ['en courant, plus tôt', at(0.4, 1.4, 0, -RUN_SPEED), 'opening'],
    ['immobile devant', at(0.4, 0.5), 'closed'],
    ["en s'éloignant", at(0.4, 0.5, 0, WALK_SPEED), 'closed'],
    ['en longeant le mur', at(-0.5, 0.3, WALK_SPEED, 0), 'closed'],
    ['vers le mur à côté', at(2, 0.4, 0, -WALK_SPEED), 'closed'],
    ["d'un autre étage", at(0.4, 0.5, 0, -WALK_SPEED, 2.7), 'closed'],
    ['collé à elle', at(0.4, 0.27, 0, -WALK_SPEED), 'opening'],
  ] as const)('%s', (_, player, expected) => {
    const { doors } = single();
    doors.update(FRAME, player);
    expect(doors.get('ch1')?.state).toBe(expected);
  });

  test("s'ouvre plus tôt du côté où le battant vient vers le joueur", () => {
    const { doors } = single();
    doors.update(FRAME, at(0.4, -1.5, 0, WALK_SPEED));
    expect(doors.get('ch1')?.state).toBe('closed');
    doors.update(FRAME, at(0.4, -1.3, 0, WALK_SPEED));
    expect(doors.get('ch1')?.state).toBe('opening');
  });

  test('les deux battants bougent ensemble', () => {
    const { doors, left, right } = double();
    doors.update(FRAME, at(1.4, 0.8, 0, -WALK_SPEED));
    run(doors, 0.2, at(1.4, 0.8));
    const [a, b] = [leafAngle(left), 180 - Math.abs(leafAngle(right))];
    expect(a).toBeGreaterThan(5);
    expect(a).toBeCloseTo(b, 4);
  });

  test("s'ouvre en 0,45 s environ, sans à-coup", () => {
    const { doors, node } = single();
    doors.open('ch1');
    const angles = [leafAngle(node)];
    while (doors.get('ch1')?.state === 'opening' && angles.length < 200) {
      doors.update(FRAME, null);
      angles.push(leafAngle(node));
    }
    expect((angles.length - 1) * FRAME).toBeCloseTo(0.45, 1);
    const jumps = angles.slice(1).map((a, i) => a - angles[i]);
    expect(Math.min(...jumps)).toBeGreaterThanOrEqual(0);
    expect(Math.max(...jumps)).toBeLessThan(6);
    // Départ et arrivée en douceur.
    expect(jumps[0]).toBeLessThan(1.5);
    expect(jumps[jumps.length - 1]).toBeLessThan(1.5);
  });

  test("ne s'ouvre pas à travers un mur : il faut voir au moins un bout de la baie", () => {
    const { doors } = single();
    const behindWall: DoorPlayer = { ...at(0.4, 0.6, 0, -WALK_SPEED), sees: () => false };
    run(doors, 0.5, behindWall);
    expect(doors.get('ch1')?.state).toBe('closed');
    doors.update(FRAME, { ...behindWall, sees: (x) => x > 0.6 });
    expect(doors.get('ch1')?.state).toBe('opening');
  });

  test('avec setAuto(false), elle reste fermée et solide', () => {
    const { doors } = single();
    doors.setAuto(false);
    run(doors, 1, at(0.4, 0.4, 0, -WALK_SPEED));
    expect(doors.get('ch1')?.state).toBe('closed');
    expect(doors.blockers()).toHaveLength(1);
    doors.toggle('ch1');
    run(doors, 6, at(0.4, 5));
    expect(doors.get('ch1')?.state).toBe('open');
  });
});

describe('fermeture automatique', () => {
  const opened = () => {
    const set = single();
    set.doors.update(FRAME, at(0.4, 0.8, 0, -WALK_SPEED));
    run(set.doors, 0.6, at(0.4, -0.5, 0, -WALK_SPEED));
    expect(set.doors.get('ch1')?.state).toBe('open');
    return set;
  };

  test("se referme 2,5 s après que le joueur s'est éloigné de plus de 1,5 m", () => {
    const { doors, node } = opened();
    run(doors, 5, at(0.4, -1.4));
    expect(doors.get('ch1')?.state).toBe('open');
    run(doors, 2.4, at(0.4, -1.7));
    expect(doors.get('ch1')?.state).toBe('open');
    run(doors, 0.2, at(0.4, -1.7));
    expect(doors.get('ch1')?.state).toBe('closing');
    run(doors, 0.5, at(0.4, -1.7));
    expect(doors.get('ch1')?.state).toBe('closed');
    expect(leafAngle(node)).toBeCloseTo(0, 5);
  });

  test('le délai repart de zéro si le joueur revient', () => {
    const { doors } = opened();
    run(doors, 2, at(0.4, -2));
    run(doors, 0.1, at(0.4, -1));
    run(doors, 2, at(0.4, -2));
    expect(doors.get('ch1')?.state).toBe('open');
  });

  test('se referme aussi quand on quitte la visite à pied (joueur absent)', () => {
    const { doors } = opened();
    run(doors, 3.2, null);
    expect(doors.get('ch1')?.state).toBe('closed');
  });

  test('ouverte à la main, elle reste ouverte', () => {
    const { doors } = single();
    doors.open('ch1');
    run(doors, 20, at(0.4, 5));
    expect(doors.get('ch1')?.state).toBe('open');
  });

  test('refermée à la main puis poussée, elle s’ouvre et se refermera toute seule', () => {
    const { doors } = single();
    doors.toggle('ch1');
    run(doors, 1);
    doors.toggle('ch1');
    run(doors, 1);
    expect(doors.get('ch1')?.state).toBe('closed');
    run(doors, 1, at(0.4, 0.5, 0, -WALK_SPEED));
    run(doors, 4, at(0.4, -4));
    expect(doors.get('ch1')?.state).toBe('closed');
  });
});

describe('jamais sur le joueur', () => {
  test.each([
    ['dans la baie', 0.4, 0],
    ['collé au vantail, côté mur', 0.4, 0.2],
    ['dans le balayage', 0.5, -0.4],
    ['contre la charnière', 0.05, -0.2],
  ])('elle attend : joueur %s', (_, x, z) => {
    const { doors, node } = single();
    doors.open('ch1', { instant: true });
    doors.close('ch1');
    run(doors, 4, at(x, z));
    expect(leafAngle(node)).toBeCloseTo(75, 4);
    expect(doors.get('ch1')?.state).toBe('closing');
    expect(doors.blockers()).toHaveLength(0);
    run(doors, 0.6, at(0.4, 3));
    expect(doors.get('ch1')?.state).toBe('closed');
  });

  test('elle attend aussi un joueur arrêté sur des marches, plus bas que la porte', () => {
    // Porte de cave : pieds 90 cm sous le seuil, mais la tête est encore dans le balayage du battant.
    const { doors, node } = single();
    doors.open('ch1', { instant: true });
    doors.close('ch1');
    run(doors, 2, at(0.5, -0.4, 0, 0, -0.9));
    expect(leafAngle(node)).toBeCloseTo(75, 4);
    // Encore plus bas, la tête passe dessous : elle peut se fermer.
    run(doors, 0.6, at(0.5, -0.4, 0, 0, -1.8));
    expect(doors.get('ch1')?.state).toBe('closed');
  });

  test('elle ne gêne personne à un autre étage', () => {
    const { doors } = single();
    doors.open('ch1', { instant: true });
    doors.close('ch1');
    run(doors, 0.6, at(0.4, 0, 0, 0, 2.7));
    expect(doors.get('ch1')?.state).toBe('closed');
  });

  test("s'arrête en route si le joueur entre, puis finit", () => {
    const { doors, node } = single();
    doors.open('ch1', { instant: true });
    doors.close('ch1');
    run(doors, 0.2, null);
    const held = leafAngle(node);
    run(doors, 1, at(0.4, -0.1));
    expect(leafAngle(node)).toBeCloseTo(held, 5);
    run(doors, 0.6, null);
    expect(doors.get('ch1')?.state).toBe('closed');
  });

  test('se rouvre si le joueur marche vers elle pendant qu’elle se ferme', () => {
    const { doors } = single();
    doors.open('ch1', { instant: true });
    doors.close('ch1');
    run(doors, 0.2, null);
    doors.update(FRAME, at(0.4, 0.7, 0, -WALK_SPEED));
    expect(doors.get('ch1')?.state).toBe('opening');
  });

  test('même une fermeture immédiate attend que le joueur sorte de la baie', () => {
    const { doors } = single();
    doors.open('ch1', { instant: true });
    doors.update(FRAME, at(0.4, 0));
    doors.closeAll({ instant: true });
    expect(doors.blockers()).toHaveLength(0);
    run(doors, 0.6, at(0.4, 3));
    expect(doors.blockers()).toHaveLength(1);
  });
});

describe('commandes', () => {
  const three = () => {
    const nodes = [0, 3, 6].map((x, i) => door({ name: `p${i}`, at: [x, 0, 0], parts: ['glass', 'handle'] }));
    return { nodes, doors: doorsFromScene(scene(...nodes, box([9, 10], [0, 1], [0, 1]))) };
  };
  const states = (doors: DoorSystem) => doors.list().map((d) => d.state);

  test('openAll et closeAll, avec exception : états et battants sont d’accord', () => {
    const { doors, nodes } = three();
    const angles = () => nodes.map((node) => Math.round(leafAngle(node)) + 0);
    doors.openAll();
    run(doors, 1);
    expect(states(doors)).toEqual(['open', 'open', 'open']);
    expect(angles()).toEqual([75, 75, 75]);
    doors.closeAll({ except: 'p1' });
    run(doors, 1);
    expect(states(doors)).toEqual(['closed', 'open', 'closed']);
    expect(angles()).toEqual([0, 75, 0]);
    doors.openAll({ instant: true });
    expect(angles()).toEqual([75, 75, 75]);
    doors.closeAll({ except: ['p0', 'p2'], instant: true });
    expect(states(doors)).toEqual(['open', 'closed', 'open']);
    expect(angles()).toEqual([75, 0, 75]);
  });

  test.each(['closed', 'open'] as const)('un ordre immédiat répété ne déplace pas le battant (départ : %s)', (initial) => {
    const node = door({ name: 'ch1' });
    const doors = doorsFromScene(scene(node), { initial });
    for (let i = 0; i < 3; i++) {
      doors.open('ch1', { instant: true });
      expect([doors.get('ch1')?.state, Math.round(leafAngle(node))]).toEqual(['open', 75]);
    }
    for (let i = 0; i < 3; i++) {
      doors.close('ch1', { instant: true });
      expect([doors.get('ch1')?.state, Math.round(leafAngle(node)) + 0]).toEqual(['closed', 0]);
    }
  });

  test('un identifiant inconnu ne fait rien', () => {
    const { doors } = three();
    expect([doors.open('x'), doors.close('x'), doors.toggle('x')]).toEqual([false, false, false]);
    expect(doors.get('x')).toBeNull();
    expect(states(doors)).toEqual(['closed', 'closed', 'closed']);
  });

  test('toggle inverse même en cours de mouvement', () => {
    const { doors } = three();
    doors.toggle('p0');
    run(doors, 0.1);
    expect(doors.get('p0')?.state).toBe('opening');
    doors.toggle('p0');
    expect(doors.get('p0')?.state).toBe('closing');
    run(doors, 1);
    expect(doors.get('p0')?.state).toBe('closed');
  });

  test('byNode retrouve la porte depuis le vantail, le vitrage ou la poignée', () => {
    const { doors, nodes } = three();
    for (const part of nodes[2].children) expect(doors.byNode(part)).toBe('p2');
    expect(doors.byNode(nodes[1])).toBe('p1');
    expect(doors.byNode(nodes[0].parent)).toBeNull();
    expect(doors.byNode(null)).toBeNull();
  });

  test('nearest donne la porte la plus proche, au même étage et à portée', () => {
    const { doors } = three();
    expect(doors.nearest(at(3.2, 1), 2)).toBe('p1');
    expect(doors.nearest(at(3.2, 3), 2)).toBeNull();
    expect(doors.nearest(at(3.2, 1, 0, 0, 2.7), 2)).toBeNull();
  });

  test('nearest avec un regard ne propose que devant soi', () => {
    const { doors } = three();
    // Entre p0 et p1, un peu plus près de p0, mais on regarde vers +X (yaw = -90°).
    expect(doors.nearest({ x: 1.8, y: 0, z: 0.1 }, 2.2)).toBe('p0');
    expect(doors.nearest({ x: 1.8, y: 0, z: 0.1, yaw: -Math.PI / 2 }, 2.2)).toBe('p1');
  });

  describe('nearest avec un regard désigne la porte visée', () => {
    /** Angle d'un couloir : `face` dans le mur z = 0 (x de 0 à 0,8), `cote` dans le mur x = 1,2 (z de 0,2 à 1). */
    const corner = () => doorsFromScene(scene(door({ name: 'face' }), door({ name: 'cote', at: [1.2, 0, 1], wallDeg: 90 })));
    const looking = (x: number, z: number, toX: number, toZ: number, more: Partial<DoorPlayer> = {}): DoorPlayer =>
      ({ x, y: 0, z, yaw: Math.atan2(x - toX, z - toZ), ...more });

    test('même si une autre est plus près', () => {
      expect(corner().nearest(looking(0.2, 0.7, 1.2, 0.6), 2.2)).toBe('cote');
      expect(corner().nearest(looking(0.9, 1.3, 0.4, 0), 2.2)).toBe('face');
    });

    test('la plus proche si deux sont dans le même axe', () => {
      const doors = doorsFromScene(scene(door({ name: 'loin' }), door({ name: 'pres', at: [0, 0, 1] })));
      expect(doors.nearest(looking(0.4, 1.8, 0.4, 0), 2.2)).toBe('pres');
      expect(doors.nearest(looking(0.4, 1.8, 0.4, 0, { sees: (_, z) => z < 0.5 }), 2.2)).toBe('loin');
    });

    test('un peu à côté, on prend la plus proche du regard ; dans le dos ou hors de l’écran, rien', () => {
      expect(corner().nearest(looking(0.2, 0.7, 1.2, 1.3), 2.2)).toBe('cote');
      expect(corner().nearest(looking(0.2, 0.7, -1, 0.7), 2.2)).toBeNull();
      expect(corner().nearest(looking(0.2, 0.7, 0.2, 2), 2.2)).toBeNull();
    });

    test('le battant ouvert compte aussi : on le regarde pour refermer la porte', () => {
      // Battant de `face` ouvert vers le joueur ; derrière lui, la baie de `cote`.
      const doors = doorsFromScene(scene(door({ name: 'face', at: [0.8, 0, 0], wallDeg: 180, openDeg: 75 }), door({ name: 'cote', at: [1.2, 0, 1], wallDeg: 90 })));
      const player = looking(0, 0.6, 1.2, 0.5);
      expect(doors.nearest(player, 2.2)).toBe('cote');
      doors.open('face', { instant: true });
      expect(doors.nearest(player, 2.2)).toBe('face');
    });
  });

  test('nearest ne propose pas une porte cachée derrière un mur', () => {
    const { doors } = three();
    expect(doors.nearest({ ...at(3.2, 1), sees: () => false }, 2)).toBeNull();
    // Le bout de baie visible suffit.
    expect(doors.nearest({ ...at(3.2, 1), sees: (x) => x < 3.3 }, 2)).toBe('p1');
  });

  test('onChange annonce chaque changement, puis se tait une fois désabonné', () => {
    const { doors } = three();
    const seen = vi.fn();
    const stop = doors.onChange(seen);
    doors.open('p0');
    run(doors, 1);
    doors.close('p0');
    run(doors, 1);
    expect(seen.mock.calls).toEqual([['p0', 'opening'], ['p0', 'open'], ['p0', 'closing'], ['p0', 'closed']]);
    stop();
    doors.open('p0');
    expect(seen).toHaveBeenCalledTimes(4);
  });

  test("update dit si quelque chose a bougé (utile pour rafraîchir les ombres)", () => {
    const { doors } = three();
    expect(doors.update(FRAME, null)).toBe(false);
    doors.open('p0');
    expect(doors.update(FRAME, null)).toBe(true);
    run(doors, 1);
    expect(doors.update(FRAME, null)).toBe(false);
  });

  test('sans animation (mouvement réduit), le battant change d’un coup', () => {
    const node = door({ name: 'ch1' });
    const doors = doorsFromScene(scene(node), { duration: 0 });
    doors.open('ch1');
    doors.update(FRAME, null);
    expect(doors.get('ch1')?.state).toBe('open');
    expect(leafAngle(node)).toBeCloseTo(75, 4);
  });

  test.each([Number.NaN, -1])('une durée illisible (%f) revient à « sans animation » : la porte s’ouvre toujours à l’approche', (duration) => {
    const doors = doorsFromScene(scene(door({ name: 'ch1' })), { duration });
    doors.update(FRAME, at(0.4, 0.8, 0, -WALK_SPEED));
    expect(doors.get('ch1')?.state).toBe('open');
  });

  test('une image très longue ou nulle ne casse rien', () => {
    const { doors } = three();
    doors.open('p0');
    doors.update(Number.NaN, null);
    doors.update(0, null);
    expect(doors.get('p0')?.state).toBe('opening');
    doors.update(5, null);
    expect(doors.get('p0')?.state).toBe('open');
  });

  test('get décrit la porte : centre, largeur, nombre de battants', () => {
    const { doors } = double();
    expect(doors.get('sejour')).toMatchObject({ id: 'sejour', leaves: 2, manual: false, width: expect.closeTo(1.6, 5), center: { x: expect.closeTo(0.8, 5), y: expect.closeTo(0, 5), z: expect.closeTo(0, 5) } });
  });
});

test('la rotation passe par le quaternion, sans lire rotation.y', () => {
  // Cas mesuré sur vm3562 : lacet de repos à 165°, l'Euler XYZ relu donne 15° et la porte partait à 150° de travers.
  const node = door({ name: 'sejour', wallDeg: 90, openDeg: 75 });
  expect(Math.abs(node.rotation.y / DEG)).toBeCloseTo(15, 3);
  doorsFromScene(scene(node));
  expect(node.quaternion.angleTo(new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), 90 * DEG))).toBeLessThan(1e-6);
});
