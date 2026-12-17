/**
 * Maison témoin procédurale.
 *
 * Elle reproduit EXACTEMENT la structure attendue d'un .glb exporté depuis Blender
 * (groupes `level_N`, préfixes wall_/floor_/roof_/furniture_…), ce qui permet de
 * développer le viewer avant d'avoir le premier vrai modèle.
 * Unités : mètres. Y vers le haut. Façade avant côté +Z.
 */
import {
  BoxGeometry,
  BufferGeometry,
  CylinderGeometry,
  ExtrudeGeometry,
  Group,
  IcosahedronGeometry,
  Mesh,
  MeshStandardMaterial,
  Object3D,
  Shape,
} from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';

// --- Dimensions générales -------------------------------------------------
const HALF_X = 5; // maison 10 m x 8 m
const HALF_Z = 4;
const EXT_T = 0.25; // épaisseur murs extérieurs
const INT_T = 0.1; // cloisons
const WALL_H = 2.5;
const SLAB_T = 0.2;
const LEVEL_H = WALL_H + SLAB_T; // 2.7 m de plancher à plancher
const ROOF_RISE = 2.4;
const STAIR = { x0: 3.8, x1: 4.75, zStart: 3.85, steps: 15, tread: 0.27 };
const STAIR_Z_END = STAIR.zStart - STAIR.steps * STAIR.tread; // -0.2

// --- Matériaux de base (ceux des murs/sols/toit sont remplacés par le viewer) ---
const mat = (name: string, color: string, roughness = 0.8, extra: Partial<MeshStandardMaterial> = {}) => {
  const m = new MeshStandardMaterial({ color, roughness, metalness: 0 });
  m.name = name;
  Object.assign(m, extra);
  return m;
};

const M = {
  wall: mat('wall_default', '#f2efe9', 0.9),
  floor: mat('floor_default', '#cfae82', 0.6),
  ceiling: mat('ceiling_default', '#fafafa', 0.95),
  roof: mat('roof_default', '#b5593a', 0.8),
  stairs: mat('stairs_wood', '#b99468', 0.6),
  door: mat('door_wood', '#e9e4da', 0.6),
  frame: mat('frame_alu', '#3a3d42', 0.5, { metalness: 0.4 }),
  glass: mat('glass', '#cfe4f2', 0.05, { transparent: true, opacity: 0.28, metalness: 0.1 }),
  terrain: mat('terrain_pad', '#e9ecef', 1),
  leg: mat('legs_dark', '#2b2d30', 0.6),
  pot: mat('pot_clay', '#d8d2c6', 0.9),
};

/** Boîte dont les UV sont exprimées en mètres (1 unité UV = 1 m), comme attendu depuis Blender. */
function boxGeo(w: number, h: number, d: number): BufferGeometry {
  const g = new BoxGeometry(w, h, d);
  const pos = g.attributes.position;
  const nor = g.attributes.normal;
  const uv = g.attributes.uv;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const nx = Math.abs(nor.getX(i)), ny = Math.abs(nor.getY(i));
    if (nx > 0.5) uv.setXY(i, z, y);
    else if (ny > 0.5) uv.setXY(i, x, z);
    else uv.setXY(i, x, y);
  }
  return g;
}

function box(
  parent: Object3D,
  name: string,
  material: MeshStandardMaterial,
  size: [number, number, number],
  center: [number, number, number],
): Mesh {
  const m = new Mesh(boxGeo(...size), material);
  m.name = name;
  m.position.set(...center);
  m.castShadow = true;
  m.receiveShadow = true;
  parent.add(m);
  return m;
}

/** Boîte définie par ses bornes min/max (plus lisible pour les dalles). */
function slab(parent: Object3D, name: string, material: MeshStandardMaterial, x: [number, number], y: [number, number], z: [number, number]) {
  return box(
    parent,
    name,
    material,
    [x[1] - x[0], y[1] - y[0], z[1] - z[0]],
    [(x[0] + x[1]) / 2, (y[0] + y[1]) / 2, (z[0] + z[1]) / 2],
  );
}

interface Opening {
  /** Distance du centre de l'ouverture depuis le point A du mur. */
  at: number;
  width: number;
  type: 'door' | 'window' | 'arch';
  sill?: number;
  height?: number;
  name?: string;
}

/**
 * Mur droit de A vers B, découpé autour de ses ouvertures.
 * Chaque tronçon devient un mesh `wall_<nom>_<n>` ; portes et fenêtres créent
 * des groupes `door_<nom>` / `window_<nom>`.
 */
function wall(
  parent: Object3D,
  name: string,
  a: [number, number],
  b: [number, number],
  baseY: number,
  thickness: number,
  openings: Opening[] = [],
) {
  const dx = b[0] - a[0], dz = b[1] - a[1];
  const len = Math.hypot(dx, dz);
  const g = new Group();
  g.name = `wall_${name}`;
  g.position.set(a[0], baseY, a[1]);
  g.rotation.y = -Math.atan2(dz, dx);
  parent.add(g);

  let n = 0;
  const piece = (x0: number, x1: number, y0: number, y1: number) => {
    if (x1 - x0 < 0.01 || y1 - y0 < 0.01) return;
    box(g, `wall_${name}_${n++}`, M.wall, [x1 - x0, y1 - y0, thickness], [(x0 + x1) / 2, (y0 + y1) / 2, 0]);
  };

  let cursor = 0;
  for (const o of [...openings].sort((p, q) => p.at - q.at)) {
    const sill = o.sill ?? (o.type === 'window' ? 0.9 : 0);
    const h = o.height ?? (o.type === 'window' ? 1.25 : 2.1);
    const x0 = o.at - o.width / 2, x1 = o.at + o.width / 2;
    piece(cursor, x0, 0, WALL_H);
    piece(x0, x1, 0, sill);
    piece(x0, x1, sill + h, WALL_H);
    cursor = x1;

    const id = o.name ?? `${name}_${Math.round(o.at * 10)}`;
    if (o.type === 'window') {
      const w = new Group();
      w.name = `window_${id}`;
      w.position.set(o.at, sill, 0);
      g.add(w);
      const f = 0.05;
      box(w, `window_${id}_frame_b`, M.frame, [o.width, f, thickness * 0.6], [0, f / 2, 0]);
      box(w, `window_${id}_frame_t`, M.frame, [o.width, f, thickness * 0.6], [0, h - f / 2, 0]);
      box(w, `window_${id}_frame_l`, M.frame, [f, h, thickness * 0.6], [-o.width / 2 + f / 2, h / 2, 0]);
      box(w, `window_${id}_frame_r`, M.frame, [f, h, thickness * 0.6], [o.width / 2 - f / 2, h / 2, 0]);
      const pane = box(w, `window_${id}_glass`, M.glass, [o.width - 2 * f, h - 2 * f, 0.02], [0, h / 2, 0]);
      pane.castShadow = false;
    } else if (o.type === 'door') {
      // Vantail ouvert (~75°) pour que la visite à pied passe partout.
      const d = new Group();
      d.name = `door_${id}`;
      d.position.set(x0 + 0.02, 0, 0);
      d.rotation.y = 1.3;
      g.add(d);
      box(d, `door_${id}_leaf`, M.door, [o.width - 0.04, h - 0.02, 0.04], [(o.width - 0.04) / 2, h / 2, 0]);
    }
  }
  piece(cursor, len, 0, WALL_H);
}

/** Boîte aux arêtes adoucies pour le mobilier (évite l'effet « tout cubique »). */
function rbox(
  parent: Object3D,
  name: string,
  material: MeshStandardMaterial,
  size: [number, number, number],
  center: [number, number, number],
  radius = 0.06,
): Mesh {
  const r = Math.min(radius, Math.min(...size) / 2 - 0.001);
  const m = new Mesh(new RoundedBoxGeometry(size[0], size[1], size[2], 4, r), material);
  m.name = name;
  m.position.set(...center);
  m.castShadow = true;
  m.receiveShadow = true;
  parent.add(m);
  return m;
}

// --- Mobilier factice -----------------------------------------------------
// Les matériaux nommés `tint_*` sont recolorés par la variante choisie (voir docs/CONVENTIONS.md).

function furniture(parent: Object3D, nodeName: string, furnitureId: string, pos: [number, number, number], rotY = 0) {
  const g = new Group();
  g.name = nodeName;
  g.userData.furnitureId = furnitureId;
  g.position.set(...pos);
  g.rotation.y = rotY;
  parent.add(g);
  return g;
}

const tint = (color: string, roughness = 0.9) => mat('tint_body', color, roughness);

function sofa(parent: Object3D, name: string, pos: [number, number, number], rotY: number) {
  const g = furniture(parent, name, 'sofa_01', pos, rotY);
  const t = tint('#44474c');
  rbox(g, 'base', t, [2.6, 0.34, 0.95], [0, 0.27, 0], 0.1);
  for (const x of [-0.72, 0.35]) rbox(g, 'cushion', t, [1.0, 0.14, 0.7], [x, 0.47, 0.08], 0.06);
  rbox(g, 'back', t, [2.6, 0.55, 0.24], [0, 0.6, -0.37], 0.11);
  rbox(g, 'arm_l', t, [0.22, 0.4, 0.95], [-1.2, 0.52, 0], 0.1);
  rbox(g, 'chaise', t, [0.95, 0.34, 0.75], [0.825, 0.27, 0.8], 0.1);
  rbox(g, 'chaise_cushion', t, [0.85, 0.14, 1.4], [0.825, 0.47, 0.42], 0.06);
  for (const x of [-1.2, 1.2]) for (const z of [-0.38, 0.38]) box(g, 'leg', M.leg, [0.05, 0.12, 0.05], [x, 0.06, z]);
  return g;
}

function roundTable(parent: Object3D, name: string, pos: [number, number, number]) {
  const g = furniture(parent, name, 'coffee_table_01', pos);
  const top = new Mesh(new CylinderGeometry(0.45, 0.45, 0.04, 40), tint('#c49a6c', 0.5));
  top.name = 'top';
  top.position.y = 0.36;
  const foot = new Mesh(new CylinderGeometry(0.06, 0.22, 0.34, 24), M.leg);
  foot.name = 'foot';
  foot.position.y = 0.17;
  for (const m of [top, foot]) { m.castShadow = m.receiveShadow = true; g.add(m); }
  return g;
}

function diningTable(parent: Object3D, name: string, pos: [number, number, number]) {
  const g = furniture(parent, name, 'dining_table_01', pos);
  rbox(g, 'top', tint('#b98e5f', 0.5), [1.8, 0.05, 0.9], [0, 0.725, 0], 0.02);
  for (const x of [-0.8, 0.8]) for (const z of [-0.36, 0.36]) box(g, 'leg', M.leg, [0.06, 0.7, 0.06], [x, 0.35, z]);
  return g;
}

function bed(parent: Object3D, name: string, pos: [number, number, number], rotY = 0) {
  const g = furniture(parent, name, 'bed_01', pos, rotY);
  const t = tint('#e5ddcd');
  rbox(g, 'frame', M.leg, [1.7, 0.22, 2.1], [0, 0.13, 0]);
  rbox(g, 'mattress', mat('mattress', '#f7f5f0', 0.95), [1.6, 0.2, 2.0], [0, 0.34, 0], 0.08);
  rbox(g, 'duvet', t, [1.66, 0.1, 1.35], [0, 0.46, 0.33], 0.045);
  rbox(g, 'headboard', t, [1.7, 0.95, 0.1], [0, 0.47, -1.06], 0.045);
  for (const x of [-0.4, 0.4]) rbox(g, 'pillow', mat('pillow', '#ffffff', 0.95), [0.62, 0.14, 0.4], [x, 0.5, -0.72], 0.065);
  return g;
}

function tvUnit(parent: Object3D, name: string, pos: [number, number, number], rotY = 0) {
  const g = furniture(parent, name, 'tv_unit_01', pos, rotY);
  rbox(g, 'body', tint('#b98e5f', 0.5), [1.8, 0.4, 0.4], [0, 0.3, 0], 0.03);
  for (const x of [-0.8, 0.8]) box(g, 'leg', M.leg, [0.05, 0.1, 0.3], [x, 0.05, 0]);
  rbox(g, 'screen', mat('screen', '#0c0d0f', 0.2), [1.3, 0.75, 0.04], [0, 0.95, -0.1], 0.015);
  return g;
}

function plant(parent: Object3D, name: string, id: 'plant_01' | 'plant_02', pos: [number, number, number], height: number) {
  const g = furniture(parent, name, id, pos);
  const pot = new Mesh(new CylinderGeometry(0.2, 0.15, 0.32, 20), M.pot);
  pot.name = 'pot';
  pot.position.y = 0.16;
  const trunk = new Mesh(new CylinderGeometry(0.025, 0.03, height * 0.5, 8), mat('trunk', '#5b4634'));
  trunk.name = 'trunk';
  trunk.position.y = 0.32 + height * 0.25;
  g.add(pot, trunk);
  const leaves = tint('#4f7a46', 0.8);
  const blobs: [number, number, number, number][] = [
    [0, 0.72, 0, 0.3],
    [0.16, 0.55, 0.1, 0.22],
    [-0.15, 0.6, -0.08, 0.24],
    [0.02, 0.9, -0.05, 0.2],
  ];
  for (const [x, y, z, r] of blobs) {
    const b = new Mesh(new IcosahedronGeometry(r * (height / 1.2), 1), leaves);
    b.name = 'leaves';
    b.position.set(x, 0.32 + y * height * 0.75, z);
    g.add(b);
  }
  g.traverse((o) => { o.castShadow = true; o.receiveShadow = true; });
  return g;
}

// --- Assemblage -----------------------------------------------------------

function exteriorWalls(level: Group, tag: string, baseY: number, o: { front: Opening[]; back: Opening[]; left: Opening[]; right: Opening[] }) {
  const cz = HALF_Z - EXT_T / 2, cx = HALF_X - EXT_T / 2;
  const iz = HALF_Z - EXT_T; // face intérieure
  wall(level, `ext_front_${tag}`, [-HALF_X, cz], [HALF_X, cz], baseY, EXT_T, o.front);
  wall(level, `ext_back_${tag}`, [-HALF_X, -cz], [HALF_X, -cz], baseY, EXT_T, o.back);
  wall(level, `ext_left_${tag}`, [-cx, -iz], [-cx, iz], baseY, EXT_T, o.left);
  wall(level, `ext_right_${tag}`, [cx, -iz], [cx, iz], baseY, EXT_T, o.right);
}

/** Dalle percée de la trémie d'escalier (4 morceaux). */
function slabWithStairwell(parent: Object3D, prefix: string, material: MeshStandardMaterial, y: [number, number]) {
  slab(parent, `${prefix}_a`, material, [-HALF_X, STAIR.x0], y, [-HALF_Z, HALF_Z]);
  slab(parent, `${prefix}_b`, material, [STAIR.x0, HALF_X], y, [-HALF_Z, STAIR_Z_END]);
  slab(parent, `${prefix}_c`, material, [STAIR.x0, HALF_X], y, [STAIR.zStart + 0.05, HALF_Z]);
  slab(parent, `${prefix}_d`, material, [STAIR.x1, HALF_X], y, [STAIR_Z_END, STAIR.zStart + 0.05]);
}

export function buildDemoHouse(): Group {
  const root = new Group();
  root.name = 'house_demo';
  const ix = HALF_X - EXT_T, iz = HALF_Z - EXT_T; // faces intérieures

  // Terrain (socle de maquette)
  const pad = new Mesh(new CylinderGeometry(15, 15, 0.1, 96), M.terrain);
  pad.name = 'terrain_pad';
  pad.position.y = -0.06;
  pad.receiveShadow = true;
  root.add(pad);

  // ---------------- Niveau 0 : rez-de-chaussée ----------------
  const l0 = new Group();
  l0.name = 'level_0';
  root.add(l0);

  slab(l0, 'floor_rdc', M.floor, [-HALF_X, HALF_X], [-SLAB_T, 0], [-HALF_Z, HALF_Z]);
  slab(l0, 'floor_porch', M.floor, [1.2, 3.0], [-SLAB_T, -0.02], [HALF_Z, HALF_Z + 1]);

  exteriorWalls(l0, 'l0', 0, {
    front: [
      { at: 2.5, width: 1.4, type: 'window', name: 'cuisine' },
      { at: 7.1, width: 1.0, type: 'door', name: 'entree', height: 2.15 },
    ],
    back: [
      { at: 2.5, width: 2.2, type: 'window', name: 'sejour_baie', sill: 0.05, height: 2.1 },
      { at: 7.75, width: 1.2, type: 'window', name: 'chambre_rdc' },
    ],
    left: [
      { at: 2.75, width: 1.6, type: 'window', name: 'sejour_ouest' },
      { at: 6.55, width: 1.0, type: 'window', name: 'cuisine_ouest' },
    ],
    right: [{ at: 1.25, width: 1.0, type: 'window', name: 'chambre_rdc_est' }],
  });

  // Cloisons
  wall(l0, 'int_sejour_entree', [0.5, -iz], [0.5, iz], 0, INT_T, [
    { at: 4.25, width: 1.3, type: 'arch' },
    { at: 6.55, width: 0.9, type: 'door', name: 'cuisine' },
  ]);
  wall(l0, 'int_sejour_cuisine', [-ix, 1.5], [0.45, 1.5], 0, INT_T, [{ at: 2.25, width: 2.4, type: 'arch' }]);
  wall(l0, 'int_chambre_rdc', [0.55, -0.5], [ix, -0.5], 0, INT_T, [{ at: 1.5, width: 0.9, type: 'door', name: 'chambre_rdc' }]);

  // Plafond du RDC (sous la dalle de l'étage)
  slabWithStairwell(l0, 'ceiling_l0', M.ceiling, [WALL_H, WALL_H + 0.02]);

  // Escalier droit, le long du mur est
  for (let i = 0; i < STAIR.steps; i++) {
    const h = ((i + 1) * LEVEL_H) / STAIR.steps;
    box(
      l0,
      `stairs_main_${String(i).padStart(2, '0')}`,
      M.stairs,
      [STAIR.x1 - STAIR.x0, h, STAIR.tread],
      [(STAIR.x0 + STAIR.x1) / 2, h / 2, STAIR.zStart - (i + 0.5) * STAIR.tread],
    );
  }

  // Mobilier RDC
  sofa(l0, 'furniture_sofa_01', [-3.2, 0, -2.0], Math.PI / 2);
  roundTable(l0, 'furniture_coffee_table_01', [-1.6, 0, -1.9]);
  tvUnit(l0, 'furniture_tv_unit_01', [0.2, 0, -2.0], -Math.PI / 2);
  diningTable(l0, 'furniture_dining_table_01', [-2.3, 0, 2.75]);
  bed(l0, 'furniture_bed_01', [2.75, 0, -2.6]);
  plant(l0, 'furniture_plant_01', 'plant_01', [-4.2, 0, -3.2], 1.4);
  plant(l0, 'furniture_plant_02', 'plant_02', [1.0, 0, 3.3], 0.9);

  // Point de départ de la visite à pied (regarde vers -Z)
  const spawn = new Object3D();
  spawn.name = 'spawn_start';
  spawn.position.set(2.1, 0, 2.9);
  l0.add(spawn);

  // ---------------- Niveau 1 : étage ----------------
  const l1 = new Group();
  l1.name = 'level_1';
  root.add(l1);
  const y1 = LEVEL_H;

  slabWithStairwell(l1, 'floor_etage', M.floor, [WALL_H + 0.02, y1]);

  exteriorWalls(l1, 'l1', y1, {
    front: [
      { at: 2.5, width: 1.4, type: 'window', name: 'chambre_2' },
      { at: 7.1, width: 1.2, type: 'window', name: 'palier' },
    ],
    back: [
      { at: 2.5, width: 1.4, type: 'window', name: 'chambre_1' },
      { at: 7.75, width: 0.8, type: 'window', name: 'sdb', sill: 1.2, height: 0.9 },
    ],
    left: [
      { at: 1.75, width: 1.2, type: 'window', name: 'chambre_1_ouest' },
      { at: 5.75, width: 1.2, type: 'window', name: 'chambre_2_ouest' },
    ],
    right: [],
  });

  wall(l1, 'int_palier', [0.5, -iz], [0.5, iz], y1, INT_T, [
    { at: 1.75, width: 0.9, type: 'door', name: 'chambre_1' },
    { at: 5.75, width: 0.9, type: 'door', name: 'chambre_2' },
  ]);
  wall(l1, 'int_chambres', [-ix, 0], [0.45, 0], y1, INT_T);
  wall(l1, 'int_sdb', [0.55, -1.5], [ix, -1.5], y1, INT_T, [{ at: 1.1, width: 0.9, type: 'door', name: 'sdb' }]);

  // Garde-corps vitré autour de la trémie
  const rail = box(l1, 'railing_stairwell', M.glass, [0.03, 1.0, STAIR.zStart - STAIR_Z_END - 0.9], [STAIR.x0, y1 + 0.5, (STAIR.zStart + STAIR_Z_END) / 2 + 0.45]);
  rail.castShadow = false;
  const rail2 = box(l1, 'railing_stairwell_front', M.glass, [STAIR.x1 - STAIR.x0, 1.0, 0.03], [(STAIR.x0 + STAIR.x1) / 2, y1 + 0.5, STAIR.zStart + 0.03]);
  rail2.castShadow = false;

  slab(l1, 'ceiling_l1', M.ceiling, [-ix, ix], [y1 + WALL_H - 0.02, y1 + WALL_H], [-iz, iz]);

  bed(l1, 'furniture_bed_01_b', [-2.5, y1, -2.6]);
  plant(l1, 'furniture_plant_02_b', 'plant_02', [1.1, y1, 3.2], 0.9);

  // Pignons (font partie des murs) + toiture à deux pans
  const top = y1 + WALL_H;
  const gable = new Shape();
  gable.moveTo(-HALF_Z, 0);
  gable.lineTo(HALF_Z, 0);
  gable.lineTo(0, ROOF_RISE);
  gable.closePath();
  for (const [name, x] of [['wall_gable_right', HALF_X], ['wall_gable_left', -HALF_X + EXT_T]] as const) {
    const m = new Mesh(new ExtrudeGeometry(gable, { depth: EXT_T, bevelEnabled: false }), M.wall);
    m.name = name;
    m.rotation.y = -Math.PI / 2;
    m.position.set(x, top, 0);
    m.castShadow = m.receiveShadow = true;
    l1.add(m);
  }

  const overhang = 0.5;
  const slope = ROOF_RISE / HALF_Z;
  const run = HALF_Z + overhang;
  const lenSlope = Math.hypot(run, run * slope);
  const angle = Math.atan(slope);
  for (const [name, sign] of [['roof_front', 1], ['roof_back', -1]] as const) {
    const m = box(l1, name, M.roof, [HALF_X * 2 + 1, 0.12, lenSlope], [0, top + ROOF_RISE - (run * slope) / 2 + 0.06, (sign * run) / 2]);
    m.rotation.x = sign * angle;
  }
  box(l1, 'roof_ridge', M.roof, [HALF_X * 2 + 1, 0.12, 0.3], [0, top + ROOF_RISE + 0.1, 0]);

  return root;
}
