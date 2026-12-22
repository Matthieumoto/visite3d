import { describe, expect, it } from 'vitest';
import { Group, Object3D, PointLight, Vector3 } from 'three';
import { LampPool, type Lamp } from './lamps';

const lamp = (x: number, floor = new Group()): Lamp => {
  const node = new Object3D();
  node.position.set(x, 1, 0);
  floor.add(node);
  return { node, at: [0, 0, 0], color: '#ffcc88', intensity: 4, distance: 3 };
};
const lights = (g: Group) => g.children as PointLight[];

describe('LampPool', () => {
  it('allume les lampes les plus proches du visiteur, jamais plus que prévu', () => {
    const parent = new Group();
    const pool = new LampPool(parent, 2);
    pool.setLamps([lamp(0), lamp(5), lamp(9)]);
    pool.setLevel(1);
    pool.update(new Vector3(8, 1, 0));

    expect(lights(parent)).toHaveLength(2);
    expect(lights(parent).map((l) => l.position.x).sort()).toEqual([5, 9]);
    expect(lights(parent)[0].intensity).toBe(4);
  });

  it('dit où sont les lampes allumées, dans l’ordre des lumières de la scène', () => {
    const parent = new Group();
    const pool = new LampPool(parent, 2);
    pool.setLamps([lamp(0), lamp(5), lamp(9)]);
    pool.setLevel(1);
    pool.update(new Vector3(8, 1, 0));

    expect(pool.positions.map((p) => p.x)).toEqual(lights(parent).map((l) => l.position.x));
  });

  it('préfère celles de la pièce du visiteur à une plus proche derrière le mur, sans négliger une pièce voisine grande ouverte', () => {
    const parent = new Group();
    const pool = new LampPool(parent, 1);
    pool.setLamps([lamp(0), lamp(4), lamp(9)]);
    pool.setLevel(1);
    const inRoom = (at: Vector3) => at.x > 2;
    pool.update(new Vector3(1.5, 1, 0), inRoom);
    expect(lights(parent)[0].position.x).toBe(4);
    pool.setLamps([lamp(0), lamp(9)]);
    pool.update(new Vector3(1.5, 1, 0), inRoom);
    expect(lights(parent)[0].position.x).toBe(0);
  });

  it('passe d’une lampe à l’autre en fondu : aucune ne saute d’un endroit à l’autre allumée', () => {
    const parent = new Group();
    const pool = new LampPool(parent, 1);
    pool.setLamps([lamp(0), lamp(9)]);
    pool.setLevel(1);
    pool.update(new Vector3());
    const [light] = lights(parent), seen: [number, number][] = [];
    for (let i = 0; i < 60; i++) {
      pool.update(new Vector3(9, 1, 0), undefined, 1 / 60);
      seen.push([light.position.x, light.intensity]);
    }
    expect(seen[0]).toEqual([0, expect.closeTo(4, 0)]);
    expect(seen[59]).toEqual([9, 4]);
    const jump = seen.findIndex(([x]) => x === 9);
    expect(Math.max(seen[jump - 1][1], seen[jump][1])).toBeLessThan(0.5);
    expect(seen.every(([, power], i) => !i || Math.abs(power - seen[i - 1][1]) < 0.6)).toBe(true);
  });

  it('garde sans clignoter une lampe qui reste parmi les plus proches, même si son meuble est redessiné ailleurs', () => {
    const parent = new Group();
    const pool = new LampPool(parent, 2);
    const kept = lamp(5);
    pool.setLamps([lamp(0), kept, lamp(20)]);
    pool.setLevel(1);
    pool.update(new Vector3());
    const mine = lights(parent).find((l) => l.position.x === 5)!;
    kept.node.position.x = 7;
    pool.setLamps([lamp(1), { ...kept }, lamp(20)]);
    pool.update(new Vector3(6, 1, 0), undefined, 1 / 60);
    expect([mine.position.x, mine.intensity]).toEqual([7, 4]);
  });

  it('éteint tout de suite une lampe retirée', () => {
    const parent = new Group();
    const pool = new LampPool(parent, 1);
    pool.setLamps([lamp(0)]);
    pool.setLevel(1);
    pool.update(new Vector3());
    pool.setLamps([]);
    pool.update(new Vector3(), undefined, 0);
    expect(lights(parent)[0].intensity).toBe(0);
  });

  it('éteint tout le jour, sans changer le nombre de lumières', () => {
    const parent = new Group();
    const pool = new LampPool(parent, 2);
    pool.setLamps([lamp(0)]);
    pool.setLevel(1);
    pool.update(new Vector3());
    pool.setLevel(0);
    pool.update(new Vector3());
    expect(lights(parent).map((l) => [l.visible, l.intensity])).toEqual([[true, 0], [true, 0]]);
  });

  it('suit son étage quand il se soulève, et laisse sa place quand il est ôté', () => {
    const parent = new Group(), upstairs = new Group();
    const pool = new LampPool(parent, 1);
    pool.setLamps([lamp(0, upstairs), lamp(5)]);
    pool.setLevel(1);
    upstairs.position.y = 3.4;
    pool.update(new Vector3(0, 4, 0));
    expect(lights(parent)[0].position.toArray()).toEqual([0, 4.4, 0]);

    upstairs.visible = false;
    pool.update(new Vector3(0, 4, 0));
    expect(lights(parent)[0].position.toArray()).toEqual([5, 1, 0]);
  });

  it('éteint les lumières en trop quand il reste moins de lampes', () => {
    const parent = new Group();
    const pool = new LampPool(parent, 3);
    pool.setLamps([lamp(0), lamp(1), lamp(2)]);
    pool.setLevel(1);
    pool.update(new Vector3());
    pool.setLamps([lamp(1)]);
    pool.update(new Vector3());
    expect(lights(parent).filter((l) => l.intensity > 0)).toHaveLength(1);
  });
});
