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
