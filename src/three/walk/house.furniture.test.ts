/** Vraie maison, meubles posés n'importe où par le visiteur : on n'est jamais coincé, ni envoyé dans une autre pièce. */
import { describe, expect, test } from 'vitest';
import { enter, inside, loadHouse, loadPlan, middleOf, planDoors, realFurniture, report } from './__fixtures__/house';
import { PLAYER_RADIUS } from './constants';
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

describe('un tabouret sur le chemin, dans la maison meublée', () => {
  /** Tabouret haut de l'îlot, au point (x, y) du plan. */
  const stoolAt = (x: number, y: number, floor: number): Obstacle => ({ x, z: -y, halfX: 0.185, halfZ: 0.185, rot: 0, minY: floor, maxY: floor + 0.66 });
  // Ceux de la maison peuvent changer de place : on pose les nôtres.
  const others = realFurniture((uid) => !uid.startsWith('cuisine_tabouret'));

  /** Marche tout droit depuis le point (x, y) du plan, portes automatiques ; rend chaque image, en coordonnées du plan. */
  function stroll(stools: Obstacle[], [x, y, floor]: [number, number, number], yaw: number, seconds: number) {
    const visit = enter(root, () => [...others, ...stools]);
    visit.walk.teleport(x, floor, -y);
    const path: { x: number; y: number; height: number }[] = [];
    for (let t = 0; t < seconds; t += FRAME) {
      visit.walk.update(FRAME, { forward: 1, strafe: 0 }, yaw);
      visit.doors.update(FRAME, visit.walk.player);
      path.push({ x: visit.walk.feet.x, y: -visit.walk.feet.z, height: visit.walk.feet.y });
    }
    return path;
  }

  /** Plus long arrêt (s) : le temps passé dans un cercle de 5 cm. */
  function longestStop(path: { x: number; y: number }[]): number {
    let anchor = 0, longest = 0;
    path.forEach((p, i) => {
      if (Math.hypot(p.x - path[anchor].x, p.y - path[anchor].y) > 0.05) anchor = i;
      longest = Math.max(longest, i - anchor);
    });
    return longest * FRAME;
  }

  // Vu trois fois : on avance du vestibule vers le jardin et l'on s'arrête net, sans voir pourquoi.
  test.each([-6, -3, 0, 3, 6])('deux tabourets au bout de l’îlot : du vestibule au jardin, à %d° de l’axe, on les dépasse sans s’arrêter', (degrees) => {
    const stools = [stoolAt(0.13, 1.68, 0), stoolAt(0.13, 2.1, 0)];
    const path = stroll(stools, [0.13, -3.15, 0], (degrees * Math.PI) / 180, 6);
    const past = path.findIndex((p) => p.y > 2.1 + 0.185 + PLAYER_RADIUS);
    report(`deux tabourets, à ${degrees}° de l’axe`, `dépassés en ${(past * FRAME).toFixed(2)} s, plus long arrêt ${longestStop(path.slice(0, past)).toFixed(2)} s, écart au plus ${Math.max(...path.slice(0, past).map((p) => Math.abs(p.x - 0.13))).toFixed(2)} m`);
    expect(past).toBeGreaterThan(0);
    expect(longestStop(path.slice(0, past))).toBeLessThan(0.3);
  });

  // Le plus court serait par l'est : le garde-corps, puis les marches.
  test('en haut de l’escalier, un tabouret au bord : on passe côté palier, sans descendre une marche', () => {
    const path = stroll([stoolAt(0.15, -0.15, 2.7)], [0.17, -1.1, 2.7], 0, 1.2);
    expect(Math.min(...path.map((p) => p.height))).toBeGreaterThan(2.69);
    expect(path[path.length - 1].y).toBeGreaterThan(0.2);
    expect(Math.min(...path.map((p) => p.x))).toBeLessThan(-0.2);
  });

  test('entre le garde-corps et le mur, un tabouret bouche le passage : on s’arrête, on ne passe pas au-dessus du vide', () => {
    const path = stroll([stoolAt(1.4, -1.66, 2.7)], [0.2, -1.7, 2.7], -Math.PI / 2, 3);
    const late = path.slice(-60);
    expect(Math.min(...path.map((p) => p.height))).toBeGreaterThan(2.69);
    expect(late[59].x).toBeCloseTo(1.4 - 0.185 - PLAYER_RADIUS, 1);
    expect(Math.hypot(late[59].x - late[0].x, late[59].y - late[0].y)).toBeLessThan(0.01);
  });
});
