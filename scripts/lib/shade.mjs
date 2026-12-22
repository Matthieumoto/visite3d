/**
 * Ombre de contact d'un meuble : la part de lumière du plafond et des murs qu'il cache au sol, dessous et à son pied.
 * Le modèle est découpé en petits cubes, puis chaque point du sol regarde dans 128 directions.
 */

/** Côté de l'image d'une ombre (px). */
export const SHADE_PX = 48;
/** L'ombre déborde du meuble de cette distance, et s'éteint avant le bord (m). */
export const MARGIN = 0.3;
/** Côté d'un cube (m). */
const CELL = 0.025;
/** Plus haut que ça, un meuble ne cache presque plus rien au sol (m). */
const TOP = 1.3;
const RINGS = 8, SPOKES = 16;
const GOLDEN = 0.618034;

const smooth = (t) => {
  const u = Math.min(1, Math.max(0, t));
  return u * u * (3 - 2 * u);
};

/** Cubes occupés par les triangles `xyz` (trois points de trois nombres chacun, y vers le haut, sol à 0). */
function voxels(xyz, width, depth) {
  const nx = Math.ceil(width / CELL), nz = Math.ceil(depth / CELL), ny = Math.ceil(TOP / CELL);
  const full = new Uint8Array(nx * ny * nz);
  const mark = (x, y, z) => {
    const i = Math.floor((x + width / 2) / CELL), j = Math.max(0, Math.floor(y / CELL)), k = Math.floor((z + depth / 2) / CELL);
    if (i >= 0 && i < nx && j < ny && k >= 0 && k < nz) full[(j * nz + k) * nx + i] = 1;
  };
  for (let t = 0; t < xyz.length; t += 9) {
    const [ax, ay, az, bx, by, bz, cx, cy, cz] = xyz.slice(t, t + 9);
    if (Math.min(ay, by, cy) > TOP) continue;
    const longest = Math.max(Math.hypot(bx - ax, by - ay, bz - az), Math.hypot(cx - ax, cy - ay, cz - az), Math.hypot(cx - bx, cy - by, cz - bz));
    const n = Math.max(1, Math.ceil(longest / (CELL * 0.7)));
    for (let i = 0; i <= n; i++)
      for (let j = 0; j <= n - i; j++) {
        const u = i / n, v = j / n, w = 1 - u - v;
        mark(ax * w + bx * u + cx * v, ay * w + by * u + cy * v, az * w + bz * u + cz * v);
      }
  }
  return { hit: (x, y, z) => full[(Math.floor(y / CELL) * nz + Math.floor((z + depth / 2) / CELL)) * nx + Math.floor((x + width / 2) / CELL)] === 1 };
}

/** Directions vers le haut, plus serrées près de la verticale : chacune apporte autant de lumière. */
const RAYS = Array.from({ length: RINGS * SPOKES }, (_, n) => {
  const r = Math.sqrt((Math.floor(n / SPOKES) + 0.5) / RINGS);
  return { r, up: Math.sqrt(1 - r * r), angle: ((n % SPOKES) / SPOKES) * Math.PI * 2 + (Math.floor(n / SPOKES) * GOLDEN * Math.PI * 2) / SPOKES };
});

/** Part de lumière cachée au point (x, z) du sol. `turn` varie d'un point à l'autre pour casser les rayures. */
function hidden({ hit }, x, z, width, depth, turn) {
  const step = CELL * 0.9;
  let blocked = 0;
  for (const { r, up, angle } of RAYS) {
    const dx = Math.cos(angle + turn) * r * step, dz = Math.sin(angle + turn) * r * step, dy = up * step;
    for (let px = x, py = CELL / 2, pz = z; py < TOP && Math.abs(px) < width / 2 && Math.abs(pz) < depth / 2; px += dx, py += dy, pz += dz)
      if (hit(px, py, pz)) { blocked++; break; }
  }
  return blocked / RAYS.length;
}

/** Moyenne 3 × 3 : enlève le grain laissé par les rayons. */
function soften(values, n) {
  const weight = [1, 2, 1];
  return values.map((_, i) => {
    const col = i % n, row = Math.floor(i / n);
    let sum = 0, total = 0;
    for (let a = -1; a <= 1; a++)
      for (let b = -1; b <= 1; b++) {
        const c = col + a, r = row + b;
        if (c < 0 || c >= n || r < 0 || r >= n) continue;
        const w = weight[a + 1] * weight[b + 1];
        sum += w * values[r * n + c];
        total += w;
      }
    return sum / total;
  });
}

/**
 * @param {ArrayLike<number> & { slice: Function }} xyz triangles du meuble, centré sur l'origine, posé au sol, y vers le haut (m)
 * @param {[number, number, number]} dimensions largeur, hauteur, profondeur (m)
 * @returns {{ pixels: Uint8Array, size: [number, number] }} image carrée (0 = plein jour, 255 = noir) et taille réelle couverte (m)
 */
export function shadeOf(xyz, [w, , d]) {
  const width = w + 2 * MARGIN, depth = d + 2 * MARGIN, n = SHADE_PX;
  const cubes = voxels(xyz, width, depth);
  const at = (i, side) => ((i + 0.5) / n - 0.5) * side;
  const raw = Array.from({ length: n * n }, (_, i) =>
    hidden(cubes, at(i % n, width), at(Math.floor(i / n), depth), width, depth, ((i * GOLDEN) % 1) * ((Math.PI * 2) / SPOKES)));
  const fade = (i, side) => smooth((side / 2 - Math.abs(at(i, side)) - side / n) / (MARGIN * 0.75));
  const pixels = Uint8Array.from(soften(raw, n), (v, i) => Math.round(255 * v * fade(i % n, width) * fade(Math.floor(i / n), depth)));
  return { pixels, size: [width, depth] };
}
