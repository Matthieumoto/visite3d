/**
 * Glisser un objet avec le pointeur. Le rayon du pointeur est donné dans le repère du niveau ; on en déduit l'endroit visé
 * (sol, mur, plafond ou dessus d'un meuble selon la pose), puis la place permise la plus proche.
 */
import { bodyAt, isWallBacked, type Body, type Pose } from './bodies';
import { containsPoint, extentAlong, pointInPolygon, toBox, type Bounds } from './geometry';
import type { LevelSpace, WallFace } from './level';
import { GARDEN_REACH, isFree, march, settle, type Scene } from './placement';
import { against, HANG_GAP, hangHeight, hangOn, onFace, snapPose } from './snap';
import { DEFAULT_CEILING } from './suggest';

type Point3 = readonly [number, number, number];

/** Rayon du pointeur : x et y du plan, hauteur au-dessus du sol du niveau. `d` est unitaire. */
export interface Ray {
  readonly o: Point3;
  readonly d: Point3;
}

/** Comment l'objet a été saisi : garde le point saisi sous le pointeur pendant tout le geste. */
export interface Grab {
  /** Du point visé au centre de l'objet (plan). */
  readonly dx: number;
  readonly dy: number;
  /** Hauteur du point saisi au-dessus du pied (ou son écart au mur) : on glisse dans le plan qui passe par lui. */
  readonly lift: number;
  /** Point saisi à hauteur des yeux : angle ajouté au regard pour viser le pied de l'objet (radians). */
  readonly tilt: number;
  /** Au mur : décalage le long du mur et en hauteur. */
  readonly along: number;
  readonly up: number;
}

export interface DragResult {
  readonly body: Body;
  /** L'objet est là où on le vise (aimantation comprise) ; false s'il a dû s'arrêter avant. */
  readonly reached: boolean;
}

/** Objet tenu par son milieu : il vient se centrer sous le pointeur. */
export const CENTRED: Grab = { dx: 0, dy: 0, lift: 0, tilt: 0, along: 0, up: 0 };
/** Le plan du point saisi ne sert que si l'œil en est assez loin (m) et le regard assez incliné : sinon il fuit à l'infini. */
const EYE_MARGIN = 0.5;
const FLAT = 0.1;
const MAX_PITCH = (89 * Math.PI) / 180;
/** Un objet peut être repoussé jusque-là pour éviter un obstacle (m). */
const PUSH_REACH = 1.5;
/** L'objet compte comme « à l'endroit visé » s'il en est à moins que ça (m). */
const REACHED = 0.06;
/** En dessous, l'objet n'a pas bougé (m) : le premier mouvement ne le fait pas sauter. */
const UNMOVED = 0.005;
/** Un cadre retrouve sa hauteur conseillée à moins que ça (m). */
const HEIGHT_MAGNET = 0.05;
/** Objets muraux dont la hauteur ne se règle pas à la main. */
const FIXED_HEIGHT = new Set(['kitchen_wall', 'curtain', 'radiator', 'washbasin', 'toilet']);
/** Un objet manqué de moins que ça est quand même saisi là où il est (m) : le doigt a glissé avant que le geste ne commence. */
const GRAZE = 0.5;
/** Emprise d'un bien sans plan, autour de l'objet (m). */
const OPEN_REACH = 30;

// ------------------------------------------------------------------ rayon

const along = ({ o, d }: Ray, t: number): Point3 => [o[0] + d[0] * t, o[1] + d[1] * t, o[2] + d[2] * t];
const pitchOf = (d: Point3) => Math.atan2(d[2], Math.hypot(d[0], d[1]));

/** Rayon relevé ou baissé, sans changer de cap. */
function tilted(ray: Ray, angle: number): Ray {
  if (!angle) return ray;
  const flat = Math.hypot(ray.d[0], ray.d[1]) || 1e-9;
  const pitch = Math.max(-MAX_PITCH, Math.min(MAX_PITCH, pitchOf(ray.d) + angle));
  const k = Math.cos(pitch) / flat;
  return { o: ray.o, d: [ray.d[0] * k, ray.d[1] * k, Math.sin(pitch)] };
}

/** Entrée du rayon dans la boîte de l'objet, ou null. */
function entry(ray: Ray, body: Body): Point3 | null {
  const { box } = body;
  const [u, v] = toBox(box, ray.o[0], ray.o[1]);
  const du = ray.d[0] * box.c + ray.d[1] * box.s, dv = ray.d[1] * box.c - ray.d[0] * box.s;
  let near = 0, far = Infinity;
  for (const [from, step, min, max] of [[u, du, -box.hw, box.hw], [v, dv, -box.hd, box.hd], [ray.o[2], ray.d[2], body.z0, body.z1]]) {
    if (Math.abs(step) < 1e-9) {
      if (from < min || from > max) return null;
      continue;
    }
    const a = (min - from) / step, b = (max - from) / step;
    near = Math.max(near, Math.min(a, b));
    far = Math.min(far, Math.max(a, b));
  }
  return near <= far ? along(ray, near) : null;
}

/** Distance du rayon au plan horizontal de hauteur `z`, ou Infinity s'il ne le coupe pas. */
function toHeight({ o, d }: Ray, z: number): number {
  const t = Math.abs(d[2]) < 1e-6 ? -1 : (z - o[2]) / d[2];
  return t > 0 ? t : Infinity;
}

/** Point visé tout près de l'objet : devant le mur pour un objet mural, à hauteur du pied pour les autres. */
function graze(ray: Ray, body: Body): Point3 | null {
  const { box } = body;
  const hanging = body.mount === 'wall';
  const facing = ray.d[0] * box.s - ray.d[1] * box.c;
  const toFront = Math.abs(facing) < 1e-6 ? -1 : (box.hd - (ray.o[0] - box.x) * box.s + (ray.o[1] - box.y) * box.c) / facing;
  const t = hanging ? toFront : toHeight(ray, body.mount === 'ceiling' ? body.z1 : body.z0);
  if (t <= 0 || t === Infinity) return null;
  const point = along(ray, t);
  const [u, v] = toBox(box, point[0], point[1]);
  const rise = Math.max(body.z0 - point[2], point[2] - body.z1, 0);
  return Math.hypot(Math.max(Math.abs(u) - box.hw, 0), Math.max(Math.abs(v) - box.hd, 0), hanging ? rise : 0) < GRAZE ? point : null;
}

/** Note comment l'objet est saisi. À appeler au premier mouvement d'un geste. */
export function grabAt(body: Body, ray: Ray): Grab {
  const hit = entry(ray, body) ?? graze(ray, body);
  if (!hit) return CENTRED;
  const [x, y, z] = hit;
  if (body.mount === 'wall') {
    const [u, v] = toBox(body.box, x, y);
    return { ...CENTRED, along: u, up: z - body.z0, lift: body.box.hd - v };
  }
  const foot = body.mount === 'ceiling' ? body.z1 : body.z0;
  const held = { ...CENTRED, dx: body.box.x - x, dy: body.box.y - y };
  const inclined = Math.abs(ray.d[2]) > FLAT && (ray.d[2] < 0 || body.mount === 'ceiling');
  if (inclined && Math.abs(ray.o[2] - z) >= EYE_MARGIN) return { ...held, lift: z - foot };
  return { ...held, tilt: pitchOf([x - ray.o[0], y - ray.o[1], foot - ray.o[2]]) - pitchOf(ray.d) };
}

// ------------------------------------------------------------------ murs visés

interface WallHit {
  readonly face: WallFace;
  readonly t: number;
  readonly along: number;
  readonly height: number;
}

/** Point du mur visé, si on le voit de face. `away` : on vise le plan parallèle, à cette distance devant le mur. */
function hitFace(ray: Ray, face: WallFace, away: number): WallHit | null {
  const [nx, ny] = face.normal;
  const facing = ray.d[0] * nx + ray.d[1] * ny;
  if (facing > -1e-4) return null;
  const t = ((face.a[0] - ray.o[0]) * nx + (face.a[1] - ray.o[1]) * ny + away) / facing;
  if (t <= 0) return null;
  const [x, y, height] = along(ray, t);
  const at = onFace(face, [x, y]).along;
  return at >= 0 && at <= face.length ? { face, t, along: at, height } : null;
}

const throughDoor = ({ face, along: at, height }: WallHit) =>
  face.openings.some((o) => o.passage && at > o.from && at < o.to && height > o.bottom && height < o.top);

interface HitOptions {
  away?: number;
  /** Accepte un point au-dessous du sol ou au-dessus du plafond (il sera ramené au mur). */
  beyond?: boolean;
}

function nearestHit(ray: Ray, faces: readonly WallFace[], levelHeight: number, { away = 0, beyond = false }: HitOptions = {}): WallHit | null {
  let best: WallHit | null = null;
  for (const face of faces) {
    const hit = hitFace(ray, face, away);
    if (!hit || (best && hit.t >= best.t)) continue;
    if (beyond || (hit.height >= 0 && hit.height <= levelHeight && !throughDoor(hit))) best = hit;
  }
  return best;
}

const roomIdAt = (space: LevelSpace, x: number, y: number) => space.rooms.find((r) => pointInPolygon([x, y], r.polygon))?.id ?? null;

/** Murs qui arrêtent le regard : ceux de la pièce de l'objet, et ceux de la pièce où l'on se tient. */
function stoppingFaces(space: LevelSpace, body: Body, { o }: Ray): WallFace[] {
  const rooms = new Set([roomIdAt(space, body.box.x, body.box.y)]);
  if (o[2] > 0 && o[2] < space.height) rooms.add(roomIdAt(space, o[0], o[1]));
  return space.faces.filter((f) => rooms.has(f.room));
}

// ------------------------------------------------------------------ par type de pose

function reachOf(space: LevelSpace | null, body: Body): Bounds {
  const { x, y } = body.box;
  const b = space?.bounds ?? { minX: x, minY: y, maxX: x, maxY: y };
  const margin = space ? GARDEN_REACH : OPEN_REACH;
  return { minX: b.minX - margin, minY: b.minY - margin, maxX: b.maxX + margin, maxY: b.maxY + margin };
}

const clamped = (v: number, min: number, max: number) => Math.max(min, Math.min(max, v));

interface Aim {
  readonly x: number;
  readonly y: number;
  /** Mur visé avant d'atteindre le sol. */
  readonly wall: WallHit | null;
}

/** Endroit visé dans le plan horizontal de hauteur `z`, arrêté par le premier mur vu de face. */
function aimAt(space: LevelSpace | null, body: Body, ray: Ray, grab: Grab, z: number): Aim | null {
  const wall = space && nearestHit(ray, stoppingFaces(space, body, ray), space.height);
  const t = Math.min(toHeight(ray, z), wall?.t ?? Infinity);
  if (t === Infinity) return null;
  const [x, y] = along(ray, t);
  const b = reachOf(space, body);
  return { x: clamped(x + grab.dx, b.minX, b.maxX), y: clamped(y + grab.dy, b.minY, b.maxY), wall: wall && wall.t <= t ? wall : null };
}

/** Pose contre le mur visé : un rangement s'y adosse, un autre meuble garde son orientation. */
function atWall(body: Body, { x, y, wall }: Aim): Pose {
  if (!wall) return { ...body.pose, x, y };
  const { face } = wall;
  const at = onFace(face, [x, y]).along;
  const turn = body.mount === 'floor' && isWallBacked(body.slot);
  const half = turn ? body.box.hw : extentAlong(body.box, face.dir[0], face.dir[1]);
  const place = clamped(at, Math.min(half, face.length / 2), Math.max(face.length - half, face.length / 2));
  if (turn) return against(face, place, body.size[2], body.pose.z);
  return { ...against(face, place, 2 * extentAlong(body.box, face.normal[0], face.normal[1]), body.pose.z), rot: body.pose.rot };
}

const far = (a: Pose, b: Pose) => Math.hypot(a.x - b.x, a.y - b.y);

/** Place permise la plus proche de celle qu'on veut : aimantée, exacte, à côté, ou le plus loin possible en chemin. */
function reach(scene: Scene, body: Body, wanted: Pose): DragResult {
  if (far(wanted, body.pose) < UNMOVED && wanted.rot === body.pose.rot) return { body, reached: true };
  const target = bodyAt(body, wanted);
  const snapped = bodyAt(body, snapPose(scene, target));
  if (isFree(scene, snapped, body)) return { body: snapped, reached: true };
  if (isFree(scene, target, body)) return { body: target, reached: true };
  const aside = settle(scene, snapped, PUSH_REACH, body);
  const next = aside ?? march(scene, body, wanted.x, wanted.y);
  return { body: next, reached: far(next.pose, wanted) < REACHED };
}

function onGround(scene: Scene, body: Body, ray: Ray, grab: Grab): DragResult | null {
  const aim = aimAt(scene.space, body, ray, grab, grab.lift);
  return aim && reach(scene, body, atWall(body, aim));
}

function onCeiling(scene: Scene, body: Body, ray: Ray, grab: Grab): DragResult | null {
  const aim = aimAt(scene.space, body, ray, grab, body.z1 + grab.lift);
  return aim && reach(scene, body, atWall(body, aim));
}

/** Mur sur lequel l'objet est déjà, prolongé : seul mur connu d'un bien sans plan. */
function ownFace({ box }: Body): WallFace {
  const behind = box.hd + HANG_GAP;
  return {
    room: null, dir: [box.c, box.s], normal: [box.s, -box.c], length: 2 * OPEN_REACH, openings: [],
    a: [box.x - box.s * behind - box.c * OPEN_REACH, box.y + box.c * behind - box.s * OPEN_REACH],
  };
}

function onWall(scene: Scene, body: Body, ray: Ray, grab: Grab): DragResult | null {
  const { space } = scene;
  const height = space?.height ?? DEFAULT_CEILING;
  const outside = space && (roomIdAt(space, body.box.x, body.box.y) === null || (ray.o[2] < height && roomIdAt(space, ray.o[0], ray.o[1]) === null));
  const faces = space?.faces.length ? space.faces.filter((f) => outside || f.room !== null) : [ownFace(body)];
  const away = grab.lift + HANG_GAP;
  const hit = nearestHit(ray, faces, height, { away }) ?? nearestHit(ray, faces, height, { away, beyond: true });
  if (!hit) return null;
  const { face } = hit;
  // Sens de la largeur de l'objet une fois accroché à cette face.
  const sense = -face.normal[1] * face.dir[0] + face.normal[0] * face.dir[1];
  const wantedAlong = hit.along - grab.along * sense;
  const free = hangHeight(body, height, hit.height - grab.up);
  const magnet = body.mountHeight !== undefined && Math.abs(free - body.mountHeight) < HEIGHT_MAGNET ? body.mountHeight : free;
  const pose = hangOn(face, body, wantedAlong, height, FIXED_HEIGHT.has(body.slot ?? '') ? body.pose.z : magnet);
  if (!pose) return { body, reached: false };
  const placed = bodyAt(body, pose);
  const next = bodyAt(body, snapPose(scene, placed));
  const unmoved = far(next.pose, body.pose) < UNMOVED && Math.abs(next.pose.z - body.pose.z) < UNMOVED;
  return { body: unmoved ? body : next, reached: Math.abs(onFace(face, [next.pose.x, next.pose.y]).along - wantedAlong) < REACHED };
}

/** Dessus de meuble visé : le premier plateau que le rayon traverse, vu de dessus. */
function aimedPlate(others: readonly Body[], body: Body, ray: Ray, grab: Grab): { t: number; pose: Pose } | null {
  let best: { t: number; pose: Pose } | null = null;
  if (ray.d[2] >= 0) return null;
  for (const o of others) {
    if (o.mount === 'surface') continue;
    for (const plate of o.surfaces) {
      const z = o.z0 + plate;
      const t = toHeight(ray, z + grab.lift);
      if (t >= (best?.t ?? Infinity)) continue;
      const [px, py] = along(ray, t);
      const x = px + grab.dx, y = py + grab.dy;
      if (!containsPoint(o.box, x, y, 0.03)) continue;
      // L'objet entier tient sur le plateau, s'il n'est pas plus grand que lui.
      const [u, v] = toBox(o.box, x, y);
      const roomU = Math.max(0, o.box.hw - extentAlong(body.box, o.box.c, o.box.s)), roomV = Math.max(0, o.box.hd - extentAlong(body.box, -o.box.s, o.box.c));
      const cu = clamped(u, -roomU, roomU), cv = clamped(v, -roomV, roomV);
      best = { t, pose: { ...body.pose, x: o.box.x + cu * o.box.c - cv * o.box.s, y: o.box.y + cu * o.box.s + cv * o.box.c, z } };
    }
  }
  return best;
}

function onSurface(scene: Scene, body: Body, ray: Ray, grab: Grab): DragResult | null {
  const plate = aimedPlate(scene.others, body, ray, grab);
  const wall = scene.space && nearestHit(ray, stoppingFaces(scene.space, body, ray), scene.space.height);
  if (plate && plate.t <= (wall?.t ?? Infinity)) {
    const same = far(plate.pose, body.pose) < UNMOVED && plate.pose.z === body.pose.z;
    return { body: same ? body : bodyAt(body, plate.pose), reached: true };
  }
  const aim = aimAt(scene.space, body, ray, grab, grab.lift);
  if (!aim) return null;
  // Par terre, il suit la règle des tapis : il passe sous les meubles, pas dans les murs.
  const flat: Body = { ...body, mount: 'rug' };
  const found = reach({ space: scene.space, others: [] }, flat, { ...atWall(flat, aim), z: 0 });
  return { body: bodyAt(body, { ...found.body.pose, z: 0 }), reached: found.reached };
}

/** Nouvelle place de l'objet pour ce rayon, ou null si le rayon ne vise rien (ciel). */
export function dragged(scene: Scene, body: Body, ray: Ray, grab: Grab): DragResult | null {
  const aimed = tilted(ray, grab.tilt);
  switch (body.mount) {
    case 'wall': return onWall(scene, body, aimed, grab);
    case 'ceiling': return onCeiling(scene, body, aimed, grab);
    case 'surface': return onSurface(scene, body, aimed, grab);
    default: return onGround(scene, body, aimed, grab);
  }
}
