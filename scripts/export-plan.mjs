#!/usr/bin/env node
/**
 * Fiche plan (blender/plans/<id>.json) -> plan léger pour le site (public/data/plans/<id>.json).
 *   npm run plan:export -- blender/plans/vm3562.json
 *
 * Le site s'en sert pour savoir dans quelle pièce on est (peinture et sols par pièce, étiquettes),
 * coller les meubles aux murs, et tester les portes. Repère du plan : X droite, Y vers le fond, mètres.
 */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';

const root = resolve(import.meta.dirname, '..');
const round = (v) => Math.round(v * 1000) / 1000;
const pt = (p) => [round(p[0]), round(p[1])];

function signedArea(poly) {
  return poly.reduce((s, [x, y], i) => {
    const [nx, ny] = poly[(i + 1) % poly.length];
    return s + (x * ny - nx * y) / 2;
  }, 0);
}

function openingsOf(origin, dir, thickness, openings = []) {
  return openings
    .filter((o) => ['door', 'window', 'garage', 'arch', 'opening'].includes(o.type))
    .map((o) => {
      const isDoor = o.type === 'door';
      return {
        name: o.name ?? `${o.type}_${round(o.at)}`,
        type: o.type === 'opening' || (isDoor && o.leaf === false) ? 'arch' : o.type,
        at: pt([origin[0] + dir[0] * o.at, origin[1] + dir[1] * o.at]),
        dir: pt(dir),
        width: o.width,
        sill: o.sill ?? (o.type === 'window' ? 0.9 : 0),
        height: o.height ?? (o.type === 'window' ? 1.25 : o.type === 'garage' ? 2 : 2.1),
        thickness,
        ...(isDoor ? { open: o.open ?? 75, leaves: o.leaves ?? 1 } : {}),
        ...(o.glazed ? { glazed: true } : {}),
      };
    });
}

function wallOf(name, from, to, thickness, exterior, openings) {
  const length = Math.hypot(to[0] - from[0], to[1] - from[1]);
  const dir = [(to[0] - from[0]) / length, (to[1] - from[1]) / length];
  return { name, from: pt(from), to: pt(to), thickness, ...(exterior ? { exterior: true } : {}), openings: openingsOf(from, dir, thickness, openings) };
}

/** Murs extérieurs : la fiche donne le contour EXTÉRIEUR, on renvoie l'axe du mur. */
function exteriorWalls(footprint, thickness, edges = {}) {
  const poly = signedArea(footprint) < 0 ? [...footprint].reverse() : footprint;
  return poly.map((p, i) => {
    const q = poly[(i + 1) % poly.length];
    const L = Math.hypot(q[0] - p[0], q[1] - p[1]);
    const d = [(q[0] - p[0]) / L, (q[1] - p[1]) / L];
    const off = [-d[1] * (thickness / 2), d[0] * (thickness / 2)];
    return wallOf(`ext_${i}`, [p[0] + off[0], p[1] + off[1]], [q[0] + off[0], q[1] + off[1]], thickness, true, edges[String(i)]);
  });
}

/** Pelouse, et marche posée devant chaque porte extérieure : mêmes cotes que blender/house_outside.py. */
const LAWN = -0.15;
const STEP = { depth: 0.95, side: 0.25, gap: 0.013, top: -0.025 };
/** Une fenêtre qui descend plus bas que ça est une porte-fenêtre (m). */
const PASSAGE_SILL = 0.1;

/** Marches devant les portes du rez-de-chaussée, vues de dessus. */
function stepsOf(footprint, thickness, edges = {}) {
  return exteriorWalls(footprint, thickness, edges).flatMap((wall, i) => {
    const skipped = new Set((edges[String(i)] ?? []).filter((o) => o.step === false).map((o) => o.name));
    return wall.openings
      .filter((o) => !skipped.has(o.name) && o.type !== 'garage' && (o.type !== 'window' || o.sill < PASSAGE_SILL))
      .map(({ name, at, dir: [dx, dy], width }) => {
        // Le contour tourne dans le sens trigonométrique : dehors est à droite du mur.
        const half = width / 2 + STEP.side;
        const corner = (along, away) => pt([at[0] + dx * along + dy * away, at[1] + dy * along - dx * away]);
        const near = thickness / 2 + STEP.gap, far = near + STEP.depth;
        return { name: `marche_${name}`, polygon: [corner(-half, near), corner(-half, far), corner(half, far), corner(half, near)], top: STEP.top };
      });
  });
}

function yardOf({ site, levels, footprint, outerWall = 0.25 }) {
  if (!site) return {};
  const ground = levels[0];
  const areas = (site.areas ?? []).map(({ name, polygon, top = LAWN + 0.03, slope }) => ({ name, polygon: polygon.map(pt), top, ...(slope ? { slope } : {}) }));
  return { yard: { rect: site.rect, ground: LAWN, areas: [...stepsOf(ground.footprint ?? footprint, ground.outerWall ?? outerWall, ground.edges), ...areas] } };
}

export function exportPlan(plan) {
  const slab = plan.slab ?? 0.2;
  const height = plan.wallHeight ?? 2.5;
  const inner = plan.innerWall ?? 0.1;
  let z = 0;
  const levels = plan.levels.map((lv, index) => {
    const h = lv.height ?? height;
    const outer = lv.outerWall ?? plan.outerWall ?? 0.25;
    const footprint = lv.footprint ?? plan.footprint;
    const level = {
      index,
      name: lv.name ?? `Niveau ${index}`,
      z: round(z),
      height: h,
      footprint: footprint.map(pt),
      walls: [
        ...exteriorWalls(footprint, outer, lv.edges),
        ...(lv.walls ?? []).map((w) => wallOf(w.name, w.from, w.to, w.thickness ?? inner, false, w.openings)),
      ],
      rooms: (lv.rooms ?? []).map((r) => ({
        id: r.id, name: r.name, ...(r.habitable === false ? { habitable: false } : {}), polygon: r.polygon.map(pt),
      })),
      railings: (lv.railings ?? []).filter((r) => r.from).map((r) => ({ name: r.name, from: pt(r.from), to: pt(r.to) })),
      stairs: (lv.stairs ?? []).filter((s) => s.outer).map((s) => ({ name: s.name, outer: s.outer.map(pt), walkline: s.walkline.map(pt) })),
      stairwells: (lv.stairwell ?? []).map((hole) => hole.map(pt)),
    };
    z += h + slab;
    return level;
  });
  return { version: 1, id: plan.id, spawn: plan.spawn ?? { at: [0, 0], yaw: 0 }, levels, ...yardOf(plan) };
}

if (import.meta.main) {
  const planPath = process.argv[2];
  if (!planPath) {
    console.error('Usage : npm run plan:export -- blender/plans/<maison>.json');
    process.exit(2);
  }
  const plan = JSON.parse(readFileSync(planPath, 'utf8'));
  const out = resolve(root, `public/data/plans/${plan.id}.json`);
  mkdirSync(dirname(out), { recursive: true });
  writeFileSync(out, JSON.stringify(exportPlan(plan), null, 1) + '\n');
  console.log(`Plan du site : public/data/plans/${plan.id}.json`);
}
