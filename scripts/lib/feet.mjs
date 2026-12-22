/**
 * Pieds d'un grand meuble de jardin : ce qui gêne vraiment au sol quand le haut déborde (parasol, arbre, pergola).
 * On regarde ce que le modèle occupe à hauteur du corps, et chaque morceau séparé donne une boîte.
 */

/** Côté d'une case (m). */
const CELL = 0.05;
/** Au-dessus, on passe dessous (m). */
const BODY = 1.5;
/** Un meuble plus bas que ça garde toute son emprise (m). */
const TALL = 1.9;
/** Deux morceaux plus proches que ça n'en font qu'un : personne ne passe entre (m). */
const GAP = 0.45;
/** Si les pieds couvrent au moins cette part de l'emprise, ils n'apportent rien. */
const MOST = 0.7;

const round = (v) => Math.round(v * 100) / 100 || 0;

const joined = (a, b) => ({ x0: Math.min(a.x0, b.x0), x1: Math.max(a.x1, b.x1), z0: Math.min(a.z0, b.z0), z1: Math.max(a.z1, b.z1) });
const areClose = (a, b) => a.x0 - b.x1 < GAP && b.x0 - a.x1 < GAP && a.z0 - b.z1 < GAP && b.z0 - a.z1 < GAP;

/** Ce que les triangles `xyz` occupent sous la hauteur du corps (trois points de trois nombres chacun, y vers le haut, sol à 0), case par case. */
function occupied(xyz) {
  const cells = new Map();
  for (let t = 0; t < xyz.length; t += 9) {
    const [ax, ay, az, bx, by, bz, cx, cy, cz] = xyz.slice(t, t + 9);
    if (Math.min(ay, by, cy) > BODY) continue;
    const longest = Math.max(Math.hypot(bx - ax, by - ay, bz - az), Math.hypot(cx - ax, cy - ay, cz - az), Math.hypot(cx - bx, cy - by, cz - bz));
    const n = Math.max(1, Math.ceil(longest / (CELL * 0.7)));
    for (let i = 0; i <= n; i++)
      for (let j = 0; j <= n - i; j++) {
        const u = i / n, v = j / n, w = 1 - u - v;
        if (ay * w + by * u + cy * v > BODY) continue;
        const x = ax * w + bx * u + cx * v, z = az * w + bz * u + cz * v;
        const point = { x0: x, x1: x, z0: z, z1: z }, key = `${Math.floor(x / CELL)} ${Math.floor(z / CELL)}`;
        cells.set(key, cells.has(key) ? joined(cells.get(key), point) : point);
      }
  }
  return [...cells.values()];
}

/** Ajoute une boîte à la liste ; elle se réunit à ses voisines, puis aux voisines de l'ensemble. */
function absorb(boxes, box) {
  const near = boxes.filter((b) => areClose(b, box));
  return near.length ? absorb(boxes.filter((b) => !near.includes(b)), near.reduce(joined, box)) : [...boxes, box];
}

/** [x, y, largeur, profondeur] de chaque pied, dans le repère du plan (avant = -Y) ; null si toute l'emprise compte. */
export function feetOf(xyz, [width, height, depth]) {
  if (height < TALL) return null;
  const boxes = occupied(xyz).reduce(absorb, []);
  const covered = boxes.reduce((sum, b) => sum + (b.x1 - b.x0) * (b.z1 - b.z0), 0);
  if (!boxes.length || covered > MOST * width * depth) return null;
  return boxes.map(({ x0, x1, z0, z1 }) => [round((x0 + x1) / 2), round(-(z0 + z1) / 2), round(x1 - x0), round(z1 - z0)]);
}
