/** Triangles d'un modèle de meuble, tels que le site le pose. */

const FLAT = 1e-4;

/** Trois points de trois nombres par triangle : modèle tourné, centré, posé au sol et mis aux cotes du catalogue (x droite, y haut, z avant). */
export function trianglesOf(document, { fileRotation = 0, dimensions }) {
  const points = [];
  const turn = (fileRotation * Math.PI) / 180, cos = Math.cos(turn), sin = Math.sin(turn);
  for (const node of document.getRoot().listNodes()) {
    const m = node.getWorldMatrix();
    for (const primitive of node.getMesh()?.listPrimitives() ?? []) {
      const position = primitive.getAttribute('POSITION'), indices = primitive.getIndices();
      const count = indices ? indices.getCount() : position.getCount();
      const p = [0, 0, 0];
      for (let i = 0; i < count; i++) {
        position.getElement(indices ? indices.getScalar(i) : i, p);
        const [x, y, z] = [0, 1, 2].map((r) => m[r] * p[0] + m[4 + r] * p[1] + m[8 + r] * p[2] + m[12 + r]);
        points.push(x * cos + z * sin, y, z * cos - x * sin);
      }
    }
  }
  const low = [Infinity, Infinity, Infinity], high = [-Infinity, -Infinity, -Infinity];
  points.forEach((v, i) => { low[i % 3] = Math.min(low[i % 3], v); high[i % 3] = Math.max(high[i % 3], v); });
  const scale = dimensions.map((wanted, i) => (high[i] - low[i] > FLAT ? wanted / (high[i] - low[i]) : 1));
  const origin = [(low[0] + high[0]) / 2, low[1], (low[2] + high[2]) / 2];
  return Float32Array.from(points, (v, i) => (v - origin[i % 3]) * scale[i % 3]);
}
