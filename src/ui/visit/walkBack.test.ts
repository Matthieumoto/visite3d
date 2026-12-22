/** « À pied » reprend la marche là où le visiteur l'a laissée. */
import { Vector3 } from 'three';
import { describe, expect, test } from 'vitest';
import type { NavMode } from '../../three/HouseViewer';
import { walkBack, type Walkable } from './walkBack';

const ENTRANCE = { x: 0.13, y: 0, z: 3.3, yaw: 0 };

/** Comme `HouseViewer` : passer à pied ramène toujours à l'entrée, et `feet` reste le même objet du début à la fin. */
function visit() {
  const feet = new Vector3();
  const went: string[] = [];
  let mode: NavMode = 'orbit', yaw = 0;
  const put = (x: number, y: number, z: number, to = yaw) => {
    feet.set(x, y, z);
    yaw = to;
  };
  const viewer: Walkable = {
    feet,
    get place(): Walkable['place'] { return { level: feet.y > 1.35 ? 1 : 0, at: [feet.x, -feet.z], yaw }; },
    getMode: () => mode,
    setMode: (next) => {
      if (next === mode) return;
      mode = next;
      if (next === 'walk') put(ENTRANCE.x, ENTRANCE.y, ENTRANCE.z, ENTRANCE.yaw);
    },
    goTo: (room) => { went.push(room); },
    teleport: (x, y, z, to) => {
      went.push('place');
      put(x, y, z, to);
    },
  };
  return { viewer, put, went };
}

const spotOf = ({ feet, place }: Walkable) => ({ x: feet.x, y: feet.y, z: feet.z, yaw: place.yaw });

describe('passer à pied', () => {
  test('la première fois, on part de l’entrée : rien ne ramène ailleurs', () => {
    const { viewer, went } = visit();
    walkBack(viewer, { room: null, hasWalked: false });
    expect(viewer.getMode()).toBe('walk');
    expect(spotOf(viewer)).toEqual(ENTRANCE);
    expect(went).toEqual([]);
  });

  // On quitte ici comme le fait Échap : par le viewer, sans passer par le bouton.
  test('après un tour vu d’en haut, on retrouve sa place, son étage et son regard', () => {
    const { viewer, put } = visit();
    walkBack(viewer, { room: null, hasWalked: false });
    put(-2.4, 2.7, -1.1, 1.2);
    viewer.setMode('orbit');
    walkBack(viewer, { room: null, hasWalked: true });
    expect(viewer.getMode()).toBe('walk');
    expect(spotOf(viewer)).toEqual({ x: -2.4, y: 2.7, z: -1.1, yaw: 1.2 });
    expect(viewer.place.level).toBe(1);
  });

  test.each([false, true])('une pièce choisie d’en haut passe avant (déjà marché : %s)', (hasWalked) => {
    const { viewer, went } = visit();
    walkBack(viewer, { room: 'cuisine', hasWalked });
    expect(viewer.getMode()).toBe('walk');
    expect(went).toEqual(['cuisine']);
  });

  test('déjà à pied, on ne bouge pas', () => {
    const { viewer, put, went } = visit();
    viewer.setMode('walk');
    put(1, 0, -2, 0.5);
    walkBack(viewer, { room: 'cuisine', hasWalked: true });
    expect(spotOf(viewer)).toEqual({ x: 1, y: 0, z: -2, yaw: 0.5 });
    expect(went).toEqual([]);
  });
});
