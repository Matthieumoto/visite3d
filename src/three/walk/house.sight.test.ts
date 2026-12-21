/** Vraie maison : la touche E désigne la porte qu'on regarde, jamais une porte cachée derrière un mur. */
import { Vector3 } from 'three';
import { describe, expect, test } from 'vitest';
import { doorSight, enter, inside, loadHouse, loadPlan, planDoors, report, seeded, wallGauge } from './__fixtures__/house';
import { PLAYER_RADIUS } from './constants';

/** Portée de la touche E sur le site. */
const REACH = 2.4;

const root = await loadHouse();
const plan = loadPlan();
const targets = planDoors(plan);
const gauge = wallGauge(root);
const canSee = doorSight(root);
const { doors, walk } = enter(root);

/** Vrai si l'on peut aller tout droit de `from` à `to` sans toucher un mur. */
function isClear(from: Vector3, to: Vector3): boolean {
  for (let part = 0; part <= 1; part += 0.05) {
    const p = from.clone().lerp(to, part);
    if (gauge(p.x, from.y, p.z) < PLAYER_RADIUS - 0.01) return false;
  }
  return true;
}

describe('touche E dans la vraie maison', () => {
  test('face à une porte, de 60 cm à 2 m, c’est elle qui répond', () => {
    const wrong: string[] = [];
    let tried = 0;
    for (const d of targets) for (const side of [1, -1]) for (const back of [0.6, 0.9, 1.2, 1.6, 2]) for (const offset of [-0.3, 0, 0.3]) {
      const center = new Vector3(d.x, d.y, d.z);
      const from = center.clone().addScaledVector(d.normal, side * back).addScaledVector(d.dir, offset);
      const doorstep = center.clone().addScaledVector(d.normal, side * (d.thickness / 2 + PLAYER_RADIUS + 0.01));
      if (!isClear(from, doorstep)) continue;
      walk.teleport(from.x, d.y, from.z);
      tried++;
      const answer = doors.nearest({ ...walk.player, yaw: Math.atan2(walk.feet.x - d.x, walk.feet.z - d.z) }, REACH);
      if (answer !== d.name) wrong.push(`${d.name} à ${back} m, décalage ${offset} : ${answer}`);
    }
    report('touche E face à une porte', `${wrong.length} erreur(s) sur ${tried}`);
    expect(wrong).toEqual([]);
    expect(tried).toBeGreaterThan(300);
  }, 30_000);

  test.each(['fermées', 'ouvertes'])('n’importe où, regard au hasard : jamais une porte cachée (portes %s)', (state) => {
    if (state === 'ouvertes') doors.openAll({ instant: true });
    const random = seeded(77);
    const hidden: string[] = [];
    let answers = 0;
    for (let n = 0; n < 1500; n++) {
      const level = plan.levels[n % plan.levels.length];
      const room = level.rooms[Math.floor(random() * level.rooms.length)];
      const [xs, ys] = [room.polygon.map((p) => p[0]), room.polygon.map((p) => p[1])];
      const x = Math.min(...xs) + random() * (Math.max(...xs) - Math.min(...xs));
      const y = Math.min(...ys) + random() * (Math.max(...ys) - Math.min(...ys));
      const yaw = random() * Math.PI * 2;
      if (!inside(x, y, room.polygon)) continue;
      walk.teleport(x, level.z, -y);
      const id = doors.nearest({ ...walk.player, yaw }, REACH);
      if (!id) continue;
      answers++;
      const door = targets.find((d) => d.name === id)!;
      if (!canSee(door, walk.feet.x, walk.feet.y, walk.feet.z)) hidden.push(`${room.id} → ${id}`);
    }
    report(`touche E au hasard, portes ${state}`, `${hidden.length} porte(s) cachée(s) sur ${answers} réponses`);
    expect(hidden).toEqual([]);
    expect(answers).toBeGreaterThan(300);
  });
});
