#!/usr/bin/env node
/**
 * Robot de visite : dans la vraie page, meubles en place, il franchit chaque porte dans les deux sens et prend l'escalier.
 *   npm run build && npm run smoke:walk [-- vm3562]
 *
 * Portes : fermées au départ, elles doivent s'ouvrir toutes seules. On marche tout droit, un peu décalé et un peu de biais.
 * Escalier : on suit la foulée du plan, un peu décalé, en montant puis en descendant.
 * Sort en code 1 si un passage échoue.
 */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { PROFILES, houseReady, launch, openPage, serveSite } from './lib/browser.mjs';

const OUT = 'blender/exports/smoke';
const id = process.argv.slice(2).find((a) => !a.startsWith('--')) ?? 'vm3562';
const plan = JSON.parse(readFileSync(`public/data/plans/${id}.json`, 'utf8'));

const site = await serveSite(4181);
const browser = await launch(true);
const { page, messages } = await openPage(browser, PROFILES.desktop);
await page.goto(`${site.url}#/bien/${id}`);
await houseReady(page);

const result = await page.evaluate((levels) => {
  const v = window.__viewer;
  const FRAME = 1 / 60;
  /** Départs essayés, du plus loin au plus près : un placard n'a que 50 cm de fond. */
  const STARTS = [0.8, 0.65, 0.5, 0.4, 0.33];
  const BODY = 0.25, TURN = (150 * Math.PI) / 180;
  v.setMode('walk');
  v.setActive(false); // la page n'avance plus : c'est le robot qui compte les images
  const steps = (n) => { for (let i = 0; i < n; i++) v.update(FRAME); };
  /** Cap pour avancer selon (dx, dy) dans le plan. */
  const heading = (dx, dy) => Math.atan2(-dx, dy);

  function cross(level, door, side, aside, slant) {
    const normal = [-door.dir[1] * side, door.dir[0] * side];
    const at = (depth) => [door.at[0] + normal[0] * depth + door.dir[0] * aside, door.at[1] + normal[1] * depth + door.dir[1] * aside];
    const base = heading(-normal[0], -normal[1]) + (slant * Math.PI) / 180;
    const depth = () => (v.feet.x - door.at[0]) * normal[0] + (-v.feet.z - door.at[1]) * normal[1];
    v.setDoorsOpen(false);
    v.setMoveInput(0, 0);
    for (const start of STARTS) {
      const [x, y] = at(start);
      v.teleport(x, level.z + 0.02, -y, base);
      if (Math.hypot(v.feet.x - x, v.feet.z + y) < 0.06) break;
    }
    steps(45);
    v.setMoveInput(0, 1);
    const beyond = -(door.thickness / 2 + BODY - 0.01);
    let frames = 0;
    while (frames < 240 && depth() > beyond) { steps(1); frames++; }
    v.setMoveInput(0, 0);
    return { ok: depth() <= beyond, seconds: +(frames * FRAME).toFixed(2), left: +depth().toFixed(2) };
  }

  const inside = (polygon, [x, y]) => polygon.reduce((odd, [ax, ay], i) => {
    const [bx, by] = polygon[(i + 1) % polygon.length];
    return (ay > y) !== (by > y) && x < ((bx - ax) * (y - ay)) / (by - ay) + ax ? !odd : odd;
  }, false);
  /** Une porte entre une pièce et rien du tout : un placard. Plein de manteaux, on n'y entre pas ; on l'essaie donc vidé. */
  const isCloset = (level, wall, { at: [x, y], dir: [dx, dy] }) =>
    !wall.exterior && [0.4, -0.4].filter((d) => level.rooms.some((r) => inside(r.polygon, [x - dy * d, y + dx * d]))).length === 1;

  const doors = levels.flatMap((level) => level.walls.flatMap((wall) => wall.openings.filter((o) => o.type === 'door').map((door) => ({ wall, door }))).map(({ wall, door }) => {
    const closet = isCloset(level, wall, door);
    v.setFurnished(!closet);
    const tries = [1, -1].flatMap((side) => [-0.1, 0, 0.1].flatMap((aside) => [-10, 0, 10].map((slant) => ({ side, aside, slant, ...cross(level, door, side, aside, slant) }))));
    v.setFurnished(true);
    return { name: door.name, level: level.index, closet, tries };
  }));

  /** Suit une ligne brisée en visant un point un peu plus loin, comme on le fait à la souris. */
  function follow(line, floor, aside, ahead) {
    const lengths = line.map((p, i) => (i ? Math.hypot(p[0] - line[i - 1][0], p[1] - line[i - 1][1]) : 0));
    const total = lengths.reduce((a, b) => a + b, 0);
    const at = (s) => {
      let rest = Math.max(0, Math.min(total, s)), i = 1;
      while (i < line.length - 1 && rest > lengths[i]) rest -= lengths[i++];
      const d = [(line[i][0] - line[i - 1][0]) / lengths[i], (line[i][1] - line[i - 1][1]) / lengths[i]];
      return [line[i - 1][0] + d[0] * rest - d[1] * aside, line[i - 1][1] + d[1] * rest + d[0] * aside];
    };
    const [x, y] = at(0), [nx, ny] = at(0.3);
    v.teleport(x, floor + 0.02, -y, heading(nx - x, ny - y));
    let done = 0, frames = 0, jump = 0, last = v.feet.y;
    v.setMoveInput(0, 1);
    while (frames < 60 * 25 && done < total - 0.08) {
      for (let s = done; s <= done + 0.4; s += 0.02) {
        const p = at(s), q = at(done);
        const here = [v.feet.x, -v.feet.z];
        if (Math.hypot(p[0] - here[0], p[1] - here[1]) < Math.hypot(q[0] - here[0], q[1] - here[1])) done = Math.min(s, total);
      }
      const goal = at(done + ahead);
      const wanted = heading(goal[0] - v.feet.x, goal[1] + v.feet.z);
      const turn = Math.atan2(Math.sin(wanted - v.yaw), Math.cos(wanted - v.yaw));
      v.yaw += Math.max(-TURN * FRAME, Math.min(TURN * FRAME, turn));
      steps(1);
      jump = Math.max(jump, Math.abs(v.feet.y - last));
      last = v.feet.y;
      frames++;
    }
    v.setMoveInput(0, 0);
    return { ok: done >= total - 0.08, seconds: +(frames * FRAME).toFixed(1), part: +(done / total).toFixed(2), height: +v.feet.y.toFixed(2), jump: +jump.toFixed(3) };
  }

  const beyond = (a, b, d) => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]); return [a[0] - ((b[0] - a[0]) / l) * d, a[1] - ((b[1] - a[1]) / l) * d]; };
  const stairs = levels.flatMap((level, i) => level.stairs.filter((s) => s.walkline && levels[i + 1]).flatMap(({ name, walkline }) => {
    const up = [beyond(walkline[0], walkline[1], 0.5), ...walkline, beyond(walkline.at(-1), walkline.at(-2), 0.5)];
    return [-0.1, 0, 0.1].flatMap((aside) => [0.25, 0.4].flatMap((ahead) => [
      { name, way: 'monter', aside, ahead, goal: levels[i + 1].z, ...follow(up, level.z, aside, ahead) },
      { name, way: 'descendre', aside, ahead, goal: level.z, ...follow([...up].reverse(), levels[i + 1].z, aside, ahead) },
    ]));
  }));
  v.setActive(true);
  return { doors, stairs };
}, plan.levels);

const failures = [];
console.log(`Portes de ${id} (essais réussis / total)`);
for (const { name, tries, closet } of result.doors) {
  const missed = tries.filter((t) => !t.ok);
  if (missed.length) failures.push(name);
  console.log(`  ${missed.length ? '✘' : '✔'} ${name.padEnd(20)} ${tries.length - missed.length}/${tries.length}${closet ? ' (placard, vidé)' : ''}${missed.length ? `  ${JSON.stringify(missed.slice(0, 3))}` : ''}`);
}
console.log('Escalier');
for (const s of result.stairs) {
  const ok = s.ok && Math.abs(s.height - s.goal) < 0.05;
  if (!ok) failures.push(`${s.name} (${s.way})`);
  console.log(`  ${ok ? '✔' : '✘'} ${s.way.padEnd(10)} décalé de ${s.aside} m : ${s.seconds} s, plus grand saut ${Math.round(s.jump * 100)} cm${ok ? '' : `  ${JSON.stringify(s)}`}`);
}
const errors = messages.filter((m) => !m.startsWith('warning'));
if (errors.length) failures.push('console');
console.log(errors.length ? `Console : ${errors.join('\n')}` : 'Aucune erreur en console');

mkdirSync(OUT, { recursive: true });
writeFileSync(`${OUT}/marche-${id}.json`, JSON.stringify(result, null, 1));
await browser.close();
site.stop();
process.exit(failures.length ? 1 : 0);
