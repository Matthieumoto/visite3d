/**
 * Place vraiment prise au sol par un meuble qui ne remplit pas son rectangle : les pieds d'un grand meuble de jardin dont le
 * haut déborde (parasol, arbre, pergola), les deux bras d'un meuble en L. On regarde ce que le modèle occupe à hauteur du corps.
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
/** Côté minimal du creux d'un meuble en L : plus petit, rien ne s'y range (m). */
const NOOK = 0.4;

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

/** Le plus grand rectangle vide dans un coin de l'emprise. `sx`, `sz` : de quel côté est ce coin. */
function nookAt(cells, [width, , depth], sx, sz) {
  const gaps = cells
    .map((b) => [width / 2 - (sx > 0 ? b.x1 : -b.x0), depth / 2 - (sz > 0 ? b.z1 : -b.z0)])
    .sort((a, b) => a[0] - b[0]);
  let best = { sx, sz, w: 0, d: 0 }, free = depth;
  for (const [w, d] of gaps) {
    if (w * free > best.w * best.d) best = { sx, sz, w, d: free };
    free = Math.min(free, d);
  }
  return best;
}

/** Les deux bras d'un meuble en L (canapé, bureau, banquette d'angle), au même format : toute la largeur d'abord, puis le retour. null s'il est droit. */
export function armsOf(xyz, [width, height, depth]) {
  if (height >= TALL) return null;
  const cells = occupied(xyz);
  const { sx, sz, w, d } = [[1, 1], [1, -1], [-1, 1], [-1, -1]].map(([x, z]) => nookAt(cells, [width, height, depth], x, z))
    .reduce((a, b) => (b.w * b.d > a.w * a.d ? b : a));
  if (w < NOOK || d < NOOK) return null;
  return [
    [0, (sz * d) / 2, width, depth - d],
    [(-sx * w) / 2, (-sz * (depth - d)) / 2, width - w, d],
  ].map((box) => box.map(round));
}
