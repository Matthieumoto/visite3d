/** Vraie maison, meubles posés n'importe où par le visiteur : on n'est jamais coincé, ni envoyé dans une autre pièce. */
import { describe, expect, test } from 'vitest';
import { enter, inside, loadHouse, loadPlan, middleOf, planDoors, report } from './__fixtures__/house';
import type { Obstacle } from './types';

const FRAME = 1 / 60;
const root = await loadHouse();
const plan = loadPlan();
const rooms = plan.levels.flatMap((level) => level.rooms.map((room) => ({ ...room, z: level.z, at: middleOf(room) })));

let furniture: readonly Obstacle[] = [];
const { doors, walk } = enter(root, () => furniture);
doors.setAuto(false);

/** Marche `seconds` au cap donné depuis la place actuelle, et renvoie la distance parcourue. */
function go(yaw: number, seconds: number): number {
  const { x, z } = walk.feet.clone();
  for (let t = 0; t < seconds; t += FRAME) walk.update(FRAME, { forward: 1, strafe: 0 }, yaw);
  return Math.hypot(walk.feet.x - x, walk.feet.z - z);
}

describe('meubles dans la vraie maison', () => {
  test('dos au mur, un meuble posé contre soi ne coince jamais', () => {
    const stuck: string[] = [];
    let tried = 0;
    for (const room of rooms) for (const toWall of [0, 1, 2, 3].map((k) => (k * Math.PI) / 2)) for (const gap of [0.1, 0.2, 0.225, 0.24]) {
      furniture = [];
      walk.teleport(room.at[0], room.z, -room.at[1]);
      go(toWall, 4);
      const spot = walk.feet.clone();
      // Sans meuble, de quel côté peut-on longer le mur ?
      const ways = [toWall + Math.PI / 2, toWall - Math.PI / 2].filter((yaw) => {
        walk.teleport(spot.x, spot.y, spot.z);
        return go(yaw, 1) > 0.6;
      });
      if (!ways.length) continue;
      tried++;
      // Une armoire de 1,2 m de large, posée devant soi quand on tourne le dos au mur.
      const [away, depth] = [toWall + Math.PI, 0.3];
      furniture = [{
        x: spot.x - Math.sin(away) * (gap + depth), z: spot.z - Math.cos(away) * (gap + depth),
        halfX: 0.6, halfZ: depth, rot: away, minY: spot.y, maxY: spot.y + 2,
      }];
      const best = Math.max(...ways.map((yaw) => {
        const kept = furniture;
        furniture = [];
        walk.teleport(spot.x, spot.y, spot.z);
        furniture = kept;
        return go(yaw, 1);
      }));
      if (best < 0.6) stuck.push(`${room.id}, meuble à ${gap} m : ${best.toFixed(2)} m`);
    }
    report('meuble posé contre un joueur dos au mur', `coincé ${stuck.length} fois sur ${tried}`);
    expect(stuck).toEqual([]);
    expect(tried).toBeGreaterThan(100);
  }, 60_000);

  test('téléporté dans une pièce pleine : dans la pièce ou devant sa porte, jamais derrière un mur', () => {
    const roomAt = (x: number, y: number, z: number) => rooms.find((r) => Math.abs(r.z - z) < 0.3 && inside(x, y, r.polygon))?.id;
    // Pièces reliées par une porte : celles qui contiennent un point de part et d'autre de la baie.
    const links = planDoors(plan).map((d) => [1, -1].map((side) => {
      const depth = side * (d.thickness / 2 + 0.3);
      return roomAt(d.x + d.normal.x * depth, -(d.z + d.normal.z * depth), d.y);
    }));
    const landings = rooms.flatMap((room) => [[0.8, 1], [0.5, 0.5]].map(([halfX, halfZ]) => {
      furniture = [{ x: room.at[0], z: -room.at[1], halfX, halfZ, rot: 0, minY: room.z, maxY: room.z + 0.6 }];
      walk.teleport(room.at[0], room.z, -room.at[1]);
      const to = roomAt(walk.feet.x, -walk.feet.z, walk.feet.y);
      const isBeside = to === room.id || links.some((pair) => pair.includes(room.id) && pair.includes(to));
      return { from: room.id, to, isBeside };
    }));
    const lost = landings.filter((l) => !l.isBeside).map((l) => `${l.from} → ${l.to}`);
    report('téléportation dans une pièce pleine', `${landings.filter((l) => l.from === l.to).length} dans la pièce, ${landings.filter((l) => l.isBeside && l.from !== l.to).length} devant sa porte, ${lost.length} ailleurs`);
    expect(lost).toEqual([]);
  });
});
