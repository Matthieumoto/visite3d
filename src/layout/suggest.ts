/**
 * Où poser un meuble qu'on vient de choisir : dans la pièce visée, au plus près du point demandé, sans rien heurter.
 * On essaie d'abord les places évidentes (chaise à table), puis tous les endroits possibles, du plus proche au plus loin.
 * Un endroit gênant (au bord d'une porte, une fenêtre cachée) coûte des mètres : on ne le prend que faute de mieux.
 * Barrer une porte ne se propose jamais ; c'est permis là où le visiteur l'a montré.
 */
import type { PlanRoom, Point2 } from '../types';
import { anchorPoses } from './anchors';
import { bodyAt, bridges, canStraddle, carries, isDeck, isWallBacked, KITCHEN, straddles, topsOf, type Body, type Pose, type Shape } from './bodies';
import { boundsOf, extentAlong, mainAngle, normalizeDeg, penetration, pointInPolygon, type Bounds } from './geometry';
import { onFloor, type LevelSpace, type WallFace } from './level';
import { isFree, isLarge, isOutdoor, mustStayOut, pathClear, sameHeights, shutsDoor, warningsOf, type Scene } from './placement';
import { distanceToEdge, roomCenter } from './rooms';
import { against, ceilingZ, hangHeight, hangOn, onFace } from './snap';

/** Pas d'essai le long des murs, puis au sol (m). */
const WALL_STEP = 0.1;
const FLOOR_STEP = 0.15;
/** Pas d'essai quand il faut chercher dans tout le jardin (m). */
const GARDEN_STEP = 0.5;
/** Rayon de recherche autour du point quand aucune pièce ne le contient (m). */
const OPEN_REACH = 2.5;
/** Un meuble déjà là attire le nouveau s'il est à moins que ça du point (m). */
const ANCHOR_REACH = 2.5;
/** Deux plafonniers plus proches que ça font double emploi (m). */
const LAMP_SPACING = 1.2;
/** Air laissé entre deux cadres, et entre un fauteuil et sa copie (m). */
const HANG_SPACING = 0.08;
const ELBOW_ROOM = 0.05;
/** Hauteur sous plafond d'un bien sans plan (m). */
export const DEFAULT_CEILING = 2.5;

/** Prix d'un endroit gênant, en mètres. */
const COST = { door: 2, window: 2, wallItem: 1.5, front: 1, alone: 0.6, astray: 5, tight: 0.7, stuck: 1.5, turned: 0.3 };
/** Mètre de plus pour 10 cm d'empiètement devant une porte : le milieu du passage est la pire des places. */
const DOOR_DEPTH = 10;
/** Passage souhaité devant un meuble adossé, et autour d'une table (m). */
const FRONT = 0.5;
const AROUND_TABLE = 0.6;
const AROUND_RUG = 0.15;
/** Où poser un pont sur une baignoire : 0 au milieu, -1 au bout du dossier. La robinetterie est de l'autre côté. */
const BATH_PLACES = [-0.2, -0.3, -0.4, -0.5];

const MIDDLE = new Set(['dining_table', 'coffee_table', 'outdoor_table', 'rug']);
const SOFT = new Set(['cushion', 'throw']);
/** Assises : pour les coussins et les plaids, jamais proposées pour un vase. */
const SOFT_SUPPORTS = new Set(['sofa', 'bed', 'armchair', 'bench', 'chair', 'outdoor_seat']);

/** Ce que l'on sait de l'endroit demandé. */
export interface Aim {
  /** Le visiteur l'a montré lui-même : s'il gêne une porte, c'est son choix. */
  readonly aimed?: boolean;
  /** Au jardin, où l'on a le droit de poser : la terrasse, derrière la maison… Absent : partout où c'est libre. */
  readonly within?: (body: Body) => boolean;
  /** Au jardin, ce qu'on balaie. Absent : tout le terrain. */
  readonly area?: Bounds;
}

interface Quest extends Aim {
  readonly scene: Scene;
  readonly shape: Shape;
  readonly point: Point2;
  readonly yaw: number;
  /** null : dehors, ou maison sans plan. */
  readonly room: PlanRoom | null;
  /** Objets de la même pièce. */
  readonly near: readonly Body[];
}

interface Candidate {
  readonly pose: Pose;
  readonly malus: number;
}

/** Prix d'une place, ou null si elle est interdite. */
type Judge = (body: Body) => number | null;

// ------------------------------------------------------------------ choix

/** La place la moins chère : distance au point + gênes. */
function choose({ shape, point }: Quest, candidates: readonly Candidate[], judge: Judge): Pose | null {
  const sorted = candidates
    .map((c) => ({ ...c, distance: Math.hypot(c.pose.x - point[0], c.pose.y - point[1]) }))
    .sort((a, b) => a.distance - b.distance);
  let best: Pose | null = null, cost = Infinity;
  for (const { pose, malus, distance } of sorted) {
    if (distance >= cost) break;
    if (distance + malus >= cost) continue;
    const extra = judge(bodyAt(shape, pose));
    if (extra === null || distance + malus + extra >= cost) continue;
    cost = distance + malus + extra;
    best = pose;
  }
  return best;
}

const overlaps = (a: Body, b: Body) => sameHeights(a, b) && (penetration(a.box, b.box)?.depth ?? 0) > 0.004;

/** Hauteur pleine d'un meuble : le robinet d'un évier ne cache pas la crédence. */
export const massive = (b: Body): Body => (KITCHEN.has(b.slot) && b.surfaces.length ? { ...b, z1: b.z0 + b.surfaces[b.surfaces.length - 1] } : b);

function floorJudge({ scene, shape, room, near, aimed, within }: Quest): Judge {
  const [w, h, d] = shape.size;
  const bare: Scene = { space: scene.space, others: [] };
  const margin = shape.mount === 'rug' ? AROUND_RUG : AROUND_TABLE;
  const roomy = (body: Body, m: number) =>
    isFree(bare, bodyAt({ ...shape, mount: 'floor', size: [w + 2 * m, 0.5, d + 2 * m] }, body.pose));
  return (body) => {
    if (room && !pointInPolygon([body.box.x, body.box.y], room.polygon)) return null;
    if (within && !within(body)) return null;
    if (!isFree(scene, body) || (!aimed && shutsDoor(scene.space, body, scene.others))) return null;
    let cost = Math.max(0, ...warningsOf(scene, body).map(({ depth }) => COST.door + depth * DOOR_DEPTH));
    if (shape.mount === 'floor' && near.some((o) => o.mount === 'wall' && overlaps(massive(body), o))) cost += COST.wallItem;
    if (MIDDLE.has(shape.slot ?? '')) return cost + (roomy(body, margin) ? 0 : roomy(body, margin / 2) ? COST.tight : COST.stuck);
    if (!isWallBacked(shape.slot)) return cost;
    const away = (d + FRONT) / 2;
    const front = bodyAt({ ...shape, size: [w * 0.9, Math.min(h, 1), FRONT] }, { ...body.pose, x: body.box.x + body.box.s * away, y: body.box.y - body.box.c * away });
    return cost + (isFree(scene, front) ? 0 : COST.front);
  };
}

// ------------------------------------------------------------------ endroits possibles

const facesOf = (space: LevelSpace, room: PlanRoom | null): WallFace[] => space.faces.filter((f) => f.room === (room?.id ?? null));

const bothKitchen = (a: Shape, b: Shape) => KITCHEN.has(a.slot) && KITCHEN.has(b.slot);

/** Un cadre laisse un peu d'air à ses voisins ; les meubles se touchent. */
const spacingOf = (shape: Shape) => (shape.mount === 'wall' && !KITCHEN.has(shape.slot) ? HANG_SPACING : 0);

/** Un objet mural qui se place au-dessus d'un meuble : meuble haut, hotte et crédence sur la cuisine, miroir sur le lavabo, étagère sur les WC. */
const goesAbove = (hung: Shape, o: Shape): boolean =>
  hung.mount === 'wall' && o.mount === 'floor' && (bothKitchen(hung, o) || (hung.slot === 'mirror' && o.slot === 'washbasin') || canStraddle(hung, o));

/**
 * Abscisses à essayer le long d'une face : à hauteur du point, aux coins, contre les voisins, au bord des ouvertures.
 * `linked` : aligné sur ce qui est déjà là (éléments de cuisine bord à bord, miroir au-dessus du lavabo).
 */
function stations({ shape, point, near }: Quest, face: WallFace): { along: number; linked: boolean }[] {
  const half = shape.size[0] / 2;
  const last = face.length - half;
  if (last < half - 1e-6) return [];
  const { along } = onFace(face, point);
  const start = Math.max(half, Math.min(last, along));
  const steps: number[] = [half, last, ...face.openings.flatMap((o) => [o.from - half, o.to + half])];
  for (let t = start; t <= last; t += WALL_STEP) steps.push(t);
  for (let t = start - WALL_STEP; t >= half; t -= WALL_STEP) steps.push(t);
  const beside = near.flatMap((o) => {
    const at = onFace(face, [o.box.x, o.box.y]);
    if (Math.abs(at.away - extentAlong(o.box, face.normal[0], face.normal[1])) > WALL_STEP) return [];
    if (o.mount !== shape.mount) return goesAbove(shape, o) || goesAbove(o, shape) ? [{ along: at.along, linked: true }] : [];
    const reach = extentAlong(o.box, face.dir[0], face.dir[1]) + half + spacingOf(shape);
    return [at.along - reach, at.along + reach].map((along) => ({ along, linked: bothKitchen(shape, o) }));
  });
  return [...steps.map((along) => ({ along, linked: false })), ...beside].filter((s) => s.along >= half - 1e-6 && s.along <= last + 1e-6);
}

/** Dos au mur, tout autour de la pièce. Une cuisine s'aligne sur les éléments déjà posés. */
function alongWalls(quest: Quest, space: LevelSpace): Candidate[] {
  const { shape, room, near } = quest;
  const [w, h, d] = shape.size;
  const lined = near.some((o) => o.mount === 'floor' && bothKitchen(shape, o));
  return facesOf(space, room).flatMap((face) => stations(quest, face).map(({ along, linked }) => {
    const hidden = face.openings.some((o) => !o.passage && o.bottom < h - 0.05 && along + w / 2 > o.from && along - w / 2 < o.to);
    return { pose: against(face, along, d, 0), malus: (hidden ? COST.window : 0) + (lined && !linked ? COST.alone : 0) };
  }));
}

function onWalls(quest: Quest, space: LevelSpace): Candidate[] {
  const { shape, room, near } = quest;
  // Une étagère faite pour enjamber les WC n'a rien à faire ailleurs s'il y en a.
  const apart = near.some((o) => canStraddle(shape, o)) ? COST.astray : near.some((o) => goesAbove(shape, o)) ? COST.alone : 0;
  return facesOf(space, room).flatMap((face) => stations(quest, face).flatMap(({ along, linked }) => {
    const pose = hangOn(face, shape, along, space.height);
    return pose ? [{ pose, malus: linked ? 0 : apart }] : [];
  }));
}

/** Ce qu'on balaie : la pièce, ou les environs du point. */
function aroundPoint({ point: [px, py], room }: Quest): Bounds {
  return room ? boundsOf([room.polygon]) : { minX: px - OPEN_REACH, minY: py - OPEN_REACH, maxX: px + OPEN_REACH, maxY: py + OPEN_REACH };
}

/** Toute une surface, du plus près au plus loin du point, avec chaque orientation possible. */
function onGrid(quest: Quest, turns: readonly { rot: number; malus: number }[], z: number, b = aroundPoint(quest), step = FLOOR_STEP): Candidate[] {
  const [px, py] = quest.point;
  const range = (from: number, to: number) => {
    const first = Math.ceil(from / step), count = Math.floor(to / step) - first + 1;
    return Array.from({ length: Math.max(0, count) }, (_, i) => (first + i) * step);
  };
  const ys = range(b.minY - py, b.maxY - py);
  return range(b.minX - px, b.maxX - px).flatMap((dx) => ys.flatMap((dy) =>
    turns.map(({ rot, malus }) => ({ pose: { x: px + dx, y: py + dy, rot, z }, malus }))));
}

/** Orientations à essayer : grands côtés dans le sens de la pièce pour une table, face au visiteur sinon. */
function turnsOf({ shape, room, yaw }: Quest): { rot: number; malus: number }[] {
  const base = room ? mainAngle(room.polygon) : 0;
  if (MIDDLE.has(shape.slot ?? '')) {
    const rot = shape.size[0] >= shape.size[2] ? base : base + 90;
    return [{ rot: normalizeDeg(rot), malus: 0 }, { rot: normalizeDeg(rot + 90), malus: COST.turned }];
  }
  const facing = base + Math.round((yaw - base) / 90) * 90;
  return [0, 90, -90, 180].map((turn) => ({ rot: normalizeDeg(facing + turn), malus: turn ? COST.turned : 0 }));
}

// ------------------------------------------------------------------ par type de pose

/** Places évidentes près des meubles de la pièce, à portée du point visé. */
const evident = ({ near, shape, point }: Quest, z: number): Candidate[] =>
  anchorPoses(near, shape).filter((p) => Math.hypot(p.x - point[0], p.y - point[1]) < ANCHOR_REACH).map((p) => ({ pose: { ...p, z }, malus: 0 }));

function onFloorOrRug(quest: Quest): Pose | null {
  const { scene: { space }, shape } = quest;
  const obvious = choose(quest, evident(quest, 0), floorJudge({ ...quest, shape: { ...shape, slot: undefined } }));
  if (obvious) return obvious;
  const judge = floorJudge(quest);
  if (space?.faces.length && quest.room && isWallBacked(shape.slot)) return choose(quest, alongWalls(quest, space), judge);
  const turns = turnsOf(quest);
  if (quest.room || !space?.ground || !isOutdoor(shape)) return choose(quest, onGrid(quest, turns, 0), judge);
  const garden = quest.area ?? space.garden;
  // Une piscine se cherche à grands pas, sans essayer les demi-tours : même emprise, et chaque essai compte sur un téléphone.
  if (isLarge(shape) && !quest.aimed) return choose(quest, onGrid(quest, turns.slice(0, 2), 0, garden, GARDEN_STEP), judge);
  return choose(quest, onGrid(quest, turns, 0), judge) ?? choose(quest, onGrid(quest, turns, 0, garden, GARDEN_STEP), judge);
}

function onWall(quest: Quest): Pose | null {
  const { scene: { space }, shape, near } = quest;
  if (!space) return null;
  const [w, h, d] = shape.size;
  const margin = 2 * Math.max(0, spacingOf(shape) - 0.005);
  const crowded = (body: Body) => near.some((o) => o.mount === 'wall' && overlaps(bodyAt({ ...shape, size: [w + margin, h, d] }, body.pose), o));
  const covered = (body: Body) => near.some((o) => o.mount === 'floor' && !straddles(body, o) && overlaps(body, massive(o)));
  // `isFree` : un chauffe-eau accroché ne traverse pas le plafonnier d'un petit placard.
  return choose(quest, onWalls(quest, space), (body) => (crowded(body) || covered(body) || !isFree(quest.scene, body) ? null : 0));
}

function onCeiling(quest: Quest): Pose | null {
  const { scene, shape, room, near } = quest;
  const z = scene.space ? ceilingZ(scene.space.height, shape.size[1]) : shape.mountHeight ?? ceilingZ(DEFAULT_CEILING, shape.size[1]);
  const lamps = near.filter((o) => o.mount === 'ceiling');
  const judge: Judge = (body) => (isFree(scene, body) && !lamps.some((o) => penetration(body.box, o.box)) ? 0 : null);
  const alone = ({ pose }: Candidate) => !lamps.some((o) => Math.hypot(o.box.x - pose.x, o.box.y - pose.y) < LAMP_SPACING);
  const centre = room ? [roomCenter(room)].map(([x, y]): Candidate => ({ pose: { x, y, rot: 0, z }, malus: 0 })) : [];
  return choose(quest, evident(quest, z).filter(alone), judge)
    ?? choose(quest, centre.filter(alone), judge)
    ?? choose(quest, onGrid(quest, [{ rot: 0, malus: 0 }], z), judge);
}

/** Places libres sur le dessus (ou les tablettes) d'un meuble. */
function onTop(support: Body, shape: Shape): Candidate[] {
  const bridge = bridges(shape, support);
  const [w, h, d] = bridge ? [shape.size[2], shape.size[1], shape.size[0]] : shape.size;
  const spread = (free: number) => {
    const n = Math.ceil((2 * free) / WALL_STEP);
    return n ? Array.from({ length: n + 1 }, (_, i) => -free + (i * 2 * free) / n) : [0];
  };
  const alongs = (half: number) => (bridge ? BATH_PLACES.map((t) => t * half) : spread(Math.max(0, half - w / 2)));
  const rot = normalizeDeg(support.pose.rot + (bridge ? 90 : 0));
  return support.surfaces.flatMap((plate, i) => {
    const roof = support.surfaces[i + 1];
    if (roof !== undefined && roof - plate < h) return [];
    return topsOf(support).flatMap(({ x, y, c, s, hw, hd }) => alongs(hw).flatMap((u) => spread(Math.max(0, hd - d / 2)).map((v) => ({
      pose: { x: x + u * c - v * s, y: y + u * s + v * c, rot, z: support.z0 + plate },
      malus: Math.abs(support.z0 + plate - 0.9) * 0.3,
    }))));
  });
}

function onFurniture(quest: Quest): Pose | null {
  const { shape, near } = quest;
  const [w, , d] = shape.size;
  const wide = near.filter((o) => o.surfaces.length && o.mount !== 'surface' && !isDeck(o) && carries(o, shape) && o.size[0] > w - 0.05 && o.size[2] > d - 0.05);
  const soft = SOFT.has(shape.slot ?? '') ? wide.filter((o) => SOFT_SUPPORTS.has(o.slot ?? '')) : [];
  const carriers = soft.length ? soft : wide.filter((o) => !SOFT_SUPPORTS.has(o.slot ?? ''));
  const taken = near.filter((o) => o.mount === 'surface' || o.mount === 'wall');
  const clear: Judge = (body) => (taken.some((o) => overlaps(body, o)) ? null : 0);
  const onSupport = choose(quest, carriers.flatMap((o) => onTop(o, shape)), clear);
  if (onSupport) return onSupport;
  const onGround = floorJudge({ ...quest, shape: { ...shape, mount: 'floor' } });
  return choose(quest, onGrid(quest, turnsOf(quest), 0), (body) => (clear(body) === null ? null : onGround({ ...body, mount: 'floor' })));
}

// ------------------------------------------------------------------ entrée

const roomAround = (space: LevelSpace | null, point: Point2): PlanRoom | null => space?.rooms.find((r) => pointInPolygon(point, r.polygon)) ?? null;

/** Pièce visée : celle du point, sinon la plus proche. null pour un meuble de jardin montré dehors ou qui doit y rester, ou sans plan. */
export function targetRoom(space: LevelSpace | null, shape: Shape, point: Point2): PlanRoom | null {
  if (!space) return null;
  const garden = isOutdoor(shape) && space.ground;
  if (garden && mustStayOut(space, shape)) return null;
  const inside = roomAround(space, point);
  if (inside) return inside;
  if (garden && !onFloor(space, point[0], point[1])) return null;
  return [...space.rooms].sort((a, b) => distanceToEdge(point, a.polygon) - distanceToEdge(point, b.polygon))[0] ?? null;
}

/** Les objets d'une pièce ; `room` null : ceux qui sont dehors, ou tous sans plan. */
export function bodiesIn({ space, others }: Scene, room: PlanRoom | null): readonly Body[] {
  if (room) return others.filter((o) => pointInPolygon([o.box.x, o.box.y], room.polygon));
  return space ? others.filter((o) => !onFloor(space, o.box.x, o.box.y)) : others;
}

function questFor(scene: Scene, shape: Shape, point: Point2, yaw: number, aim: Aim = {}): Quest {
  const room = targetRoom(scene.space, shape, point), near = bodiesIn(scene, room);
  // Au jardin, ce qui est dans la maison ne gêne rien : autant de vérifications en moins.
  return { scene: room ? scene : { ...scene, others: near }, shape, point, yaw, room, near, ...aim };
}

/**
 * Meilleure place pour un nouveau meuble, ou null si rien ne rentre dans la pièce visée.
 * `yaw` = direction du regard en degrés (0 = vers le fond, +Y) : un fauteuil se tourne vers le visiteur.
 */
export function suggestPose(scene: Scene, shape: Shape, point: Point2, yaw = 0, aim: Aim = {}): Pose | null {
  const quest = questFor(scene, shape, point, yaw, aim);
  switch (shape.mount) {
    case 'wall': return onWall(quest);
    case 'ceiling': return onCeiling(quest);
    case 'surface': return onFurniture(quest);
    default: return onFloorOrRug(quest);
  }
}

/** Places collées à l'objet, dans la même pièce et dans le même sens : des deux côtés, puis devant et derrière. */
function besidePoses({ space }: Scene, { pose, box, size: [w, , d], slot }: Body): Pose[] {
  const wallBacked = isWallBacked(slot);
  const gap = wallBacked ? 0 : ELBOW_ROOM;
  const sides: Point2[] = [[w + gap, 0], [-w - gap, 0], ...(wallBacked ? [] : [[0, -d - gap], [0, d + gap]] as Point2[])];
  const home = roomAround(space, [pose.x, pose.y]);
  return sides
    .map(([u, v]) => ({ ...pose, x: pose.x + u * box.c - v * box.s, y: pose.y + u * box.s + v * box.c }))
    .filter((p) => roomAround(space, [p.x, p.y]) === home && pathClear(space, [pose.x, pose.y], [p.x, p.y]));
}

/** Où poser la copie d'un objet : à une place évidente (chaise à table), juste à côté, sinon au plus près. null si rien ne rentre. */
export function duplicatePose(scene: Scene, source: Body): Pose | null {
  const { pose, mount } = source;
  const copy: Shape = { ...source, uid: '', ...(mount === 'wall' ? { mountHeight: pose.z } : {}) };
  if (mount === 'floor' || mount === 'rug') {
    const quest = questFor(scene, copy, [pose.x, pose.y], pose.rot);
    const free = (p: Pose) => isFree(scene, bodyAt(copy, p)) && !warningsOf(scene, bodyAt(copy, p)).length;
    const place = choose(quest, evident(quest, 0), (body) => (free(body.pose) ? 0 : null)) ?? besidePoses(scene, source).find(free);
    if (place) return place;
  }
  return suggestPose(scene, copy, [pose.x, pose.y], pose.rot);
}

/** Hauteur de pose par défaut d'un objet, quand sa place est imposée. */
export function defaultZ(space: LevelSpace | null, shape: Shape): number {
  const height = space?.height ?? DEFAULT_CEILING;
  if (shape.mount === 'ceiling') return ceilingZ(height, shape.size[1]);
  return shape.mount === 'wall' ? hangHeight(shape, height) : 0;
}
