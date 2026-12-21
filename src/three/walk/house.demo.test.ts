/** Maison témoin (celle qu'on visite sans .glb) : portes sans `openDeg`, marches pleines, garde-corps vitrés. */
import { Box3, Object3D, Quaternion, Vector3 } from 'three';
import { describe, expect, test } from 'vitest';
import { buildDemoHouse } from '../demoHouse';
import { enter } from './__fixtures__/house';

const FRAME = 1 / 60;
const FORWARD = { forward: 1, strafe: 0 };

const root = buildDemoHouse();
const { doors, walk } = enter(root);

/** Marche tout droit et renvoie la plus grande variation de hauteur de caméra par image. */
function go(yaw: number, seconds: number): number {
  let jump = 0;
  for (let t = 0; t < seconds; t += FRAME) {
    const eye = walk.eyeY;
    walk.update(FRAME, FORWARD, yaw);
    doors.update(FRAME, walk.player);
    jump = Math.max(jump, Math.abs(walk.eyeY - eye));
  }
  return jump;
}

const nodeOf = (name: string) => root.getObjectByName(name) as Object3D;

describe('maison témoin', () => {
  test('ses 6 portes se ferment dans leur mur (moins de 1°)', () => {
    expect([...doors.ids].sort()).toEqual(['chambre_1', 'chambre_2', 'chambre_rdc', 'cuisine', 'entree', 'sdb']);
    for (const id of doors.ids) {
      // Le groupe du mur porte la porte : fermée, elle n'a plus de rotation propre.
      expect((nodeOf(`door_${id}`).quaternion.angleTo(new Quaternion()) * 180) / Math.PI, id).toBeLessThan(1);
    }
  });

  test('chaque porte se franchit dans les deux sens, départ fermée', () => {
    for (const { id, center } of doors.list()) {
      const normal = new Vector3(0, 0, 1).transformDirection((nodeOf(`door_${id}`).parent as Object3D).matrixWorld);
      for (const side of [1, -1]) {
        doors.update(0, null);
        doors.closeAll({ instant: true });
        walk.teleport(center.x + normal.x * side, center.y, center.z + normal.z * side);
        go(Math.atan2(normal.x * side, normal.z * side), 1.2);
        const beyond = ((walk.feet.x - center.x) * normal.x + (walk.feet.z - center.z) * normal.z) * -side;
        expect(beyond, `${id} côté ${side}`).toBeGreaterThan(0.35);
      }
    }
  });

  test("l'escalier plein se monte et se descend, caméra sans saccade", () => {
    const first = new Box3().setFromObject(nodeOf('stairs_main_00'));
    const middle = first.getCenter(new Vector3());
    walk.teleport(middle.x, first.max.y, middle.z);
    expect(go(0, 4)).toBeLessThanOrEqual(0.03);
    expect(walk.feet.y).toBeCloseTo(2.7, 3);
    expect(go(Math.PI, 5)).toBeLessThanOrEqual(0.03);
    // La première marche est collée au mur de façade : le corps s'arrête contre ce mur, au plus haut sur la 2e marche.
    expect(walk.feet.y).toBeLessThan(0.4);
  });

  test("on n'entre pas dans une marche pleine par le côté", () => {
    const step = new Box3().setFromObject(nodeOf('stairs_main_07'));
    walk.teleport(step.min.x - 0.8, 0, (step.min.z + step.max.z) / 2);
    go(-Math.PI / 2, 3);
    expect(walk.feet.x).toBeLessThan(step.min.x - 0.24);
    expect(walk.feet.y).toBeLessThan(0.01);
  });

  test('le garde-corps vitré de la trémie arrête le joueur', () => {
    const rail = new Box3().setFromObject(nodeOf('railing_stairwell'));
    walk.teleport(rail.min.x - 0.8, 2.7, (rail.min.z + rail.max.z) / 2);
    go(-Math.PI / 2, 3);
    expect(walk.feet.x).toBeLessThan(rail.min.x - 0.24);
    expect(walk.feet.y).toBeCloseTo(2.7, 3);
  });
});
