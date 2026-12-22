import { describe, expect, it } from 'vitest';
import { Group, PointLight, Vector3 } from 'three';
import { LampPool, type Lamp } from './lamps';

const lamp = (x: number): Lamp => ({ position: new Vector3(x, 1, 0), color: '#ffcc88', intensity: 4, distance: 3 });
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

  it('éteint tout le jour et retire les lumières du calcul', () => {
    const parent = new Group();
    const pool = new LampPool(parent, 2);
    pool.setLamps([lamp(0)]);
    pool.setLevel(0);
    pool.update(new Vector3());
    expect(lights(parent).every((l) => !l.visible)).toBe(true);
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
