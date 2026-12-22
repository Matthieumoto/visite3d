/**
 * Un meuble vient de changer (remplacé, remis, nouveau style) : s'il gêne quelque chose que l'utilisateur a placé, on lui
 * trouve la place libre la plus proche. L'aménagement d'origine n'est jamais retouché de lui-même : chaque style y a ses
 * places, et essayer plusieurs ambiances à la suite ne déplace rien.
 */
import type { LayoutStateV2 } from '../types';
import { arrange, follow, type Bodies } from './arrangement';
import { bodyAt, carries, shapeOf, swapPose, type Body, type Pose } from './bodies';
import type { LevelSpace } from './level';
import { blockersOf, isFree, settle, shutsDoor, touches, type Scene } from './placement';
import { nearestWallPose, snapPose } from './snap';
import { isPlaced, moveItems, removeItems, resolveItems, withEmptied, type LayoutContext, type Move, type ResolvedItem } from './state';
import { defaultZ, duplicatePose, massive, suggestPose } from './suggest';
import { supportOf } from './support';

/** Un meuble qui ne tient plus est décalé de ça au plus ; au-delà, on cherche une autre place dans la pièce (m). */
const NUDGE = 0.6;
/** Deux places plus proches que ça sont la même (m). */
const SAME = 1e-3;

type SpaceOf = (level: number) => LevelSpace | null;

function freePlace(scene: Scene, body: Body): Pose | null {
  if (body.mount === 'wall') return nearestWallPose(scene.space, body, [body.pose.x, body.pose.y], body.pose.z, scene.others);
  const snapped = bodyAt(body, snapPose(scene, body));
  if (isFree(scene, snapped)) return snapped.pose;
  return settle(scene, snapped, NUDGE)?.pose ?? suggestPose(scene, body, [body.pose.x, body.pose.y], body.pose.rot);
}

const sceneAround = (bodies: Bodies, uid: string, level: number, spaceOf: SpaceOf): Scene =>
  ({ space: spaceOf(level), others: [...bodies.values()].filter((b) => b.level === level && b.uid !== uid) });

const footprint = ({ size: [w, , d] }: Body): number => w * d;

/** Rend le même état si aucun des objets donnés n'a besoin de bouger. Les petits cèdent la place aux grands. */
export function refit(ctx: LayoutContext, state: LayoutStateV2, uids: readonly string[], spaceOf: SpaceOf): LayoutStateV2 {
  const bodies = arrange(resolveItems(ctx, state), spaceOf);
  const touched = (uid: string) => isPlaced(ctx, state, uid);
  const moving = uids.map((uid) => bodies.get(uid)).filter((b): b is Body => b !== undefined).sort((a, b) => footprint(a) - footprint(b));
  let next = state;
  for (const { uid } of moving) {
    const body = bodies.get(uid)!;
    const scene = sceneAround(bodies, uid, body.level, spaceOf);
    if (!blockersOf(scene, body).some((b) => touched(uid) || (b.kind === 'furniture' && touched(b.name)))) continue;
    const pose = freePlace(scene, body);
    if (!pose) continue;
    bodies.set(uid, bodyAt(body, pose));
    next = moveItems(ctx, next, { [uid]: { at: [pose.x, pose.y], rot: pose.rot } });
  }
  return next;
}

/** Place d'un objet dont le modèle change. `body` : là où il se trouve. null : il reste exactement où il est. */
function movedBy(was: ResolvedItem, now: ResolvedItem, scene: Scene, body: Body | undefined): Move | null {
  const shape = shapeOf(now.uid, now.level, now.def), old = shapeOf(was.uid, was.level, was.def);
  const support = body && supportOf(scene.others, body);
  if (shape.mount !== old.mount || (support && !carries(support, shape))) {
    const [x, y] = now.at;
    const { x: nx, y: ny, rot, z } = suggestPose(scene, shape, [x, y], now.rot) ?? { x, y, rot: now.rot, z: defaultZ(scene.space, shape) };
    return { at: [nx, ny], rot, z };
  }
  const { x, y } = swapPose(bodyAt(old, { x: was.at[0], y: was.at[1], rot: now.rot, z: 0 }), shape.size);
  return Math.hypot(x - now.at[0], y - now.at[1]) > SAME ? { at: [x, y] } : null;
}

/** Un meuble dont le modèle change, avant et après. */
interface Swap { was: ResolvedItem; now: ResolvedItem }

function swapsOf(ctx: LayoutContext, before: LayoutStateV2, after: LayoutStateV2): Swap[] {
  const old = new Map(resolveItems(ctx, before).map((r) => [r.uid, r]));
  return resolveItems(ctx, after).flatMap((now) => {
    const was = old.get(now.uid);
    return was && was.def !== now.def ? [{ was, now }] : [];
  });
}

/**
 * Des meubles ont changé de modèle entre deux états. Un meuble placé par l'utilisateur garde son dos au mur ; un objet qui
 * tient autrement (étagère murale remplacée par une bibliothèque) cherche une nouvelle place ; puis on dégage ce qui gêne.
 * Maison vide : ce qu'on voit s'adapte à ce qu'on voit, sinon un lavabo changerait de mur à cause d'un meuble masqué.
 */
export function adaptModels(ctx: LayoutContext, before: LayoutStateV2, after: LayoutStateV2, spaceOf: SpaceOf): LayoutStateV2 {
  const swaps = swapsOf(ctx, before, after);
  if (!swaps.length) return after;
  if (!after.emptied) return adapted(ctx, after, swaps, spaceOf);
  const shown = adapted(ctx, after, swaps.filter(({ now }) => !now.hidden), spaceOf);
  return adaptAside(ctx, before, shown, swaps.filter(({ now }) => now.hidden), spaceOf);
}

/** Donne leur place à ces meubles remplacés, parmi tout ce que montre cet état. */
function adapted(ctx: LayoutContext, state: LayoutStateV2, swaps: readonly Swap[], spaceOf: SpaceOf): LayoutStateV2 {
  let next = state;
  for (const { was, now } of swaps) {
    if (!isPlaced(ctx, state, now.uid)) continue;   // sa place dans ce style est déjà la bonne
    const bodies = arrange(resolveItems(ctx, next), spaceOf);
    const move = movedBy(was, now, sceneAround(bodies, now.uid, now.level, spaceOf), bodies.get(now.uid));
    if (move) next = moveItems(ctx, next, { [now.uid]: move });
  }
  return refit(ctx, next, swaps.map(({ now }) => now.uid), spaceOf);
}

/**
 * Ce qui est mis de côté change de modèle comme s'il était encore là, et ce qu'il porte le suit. Sinon, un bouquet
 * reviendrait en l'air, à côté d'une table devenue plus petite.
 */
function adaptAside(ctx: LayoutContext, before: LayoutStateV2, after: LayoutStateV2, swaps: readonly Swap[], spaceOf: SpaceOf): LayoutStateV2 {
  /** La maison meublée, sans ce qui a été ajouté depuis ; les marques y restent, elles serviront au retour. */
  const house = (s: LayoutStateV2): LayoutStateV2 => ({ ...s, emptied: false, added: s.added.filter((a) => a.away) });
  const seen = (s: LayoutStateV2) => arrange(resolveItems(ctx, s), spaceOf);
  const was = house(before), now = adapted(ctx, house(after), swaps, spaceOf);
  const moves = follow(seen(was), seen(now), undefined, (uid) => isPlaced(ctx, was, uid) || isPlaced(ctx, now, uid));
  const { overrides, added } = moveItems(ctx, now, moves), aside = new Map(added.map((a) => [a.uid, a]));
  return { ...after, overrides, added: after.added.map((a) => aside.get(a.uid) ?? a) };
}

// ------------------------------------------------------------------ remeubler une maison vidée

/** Un objet posé change de meuble si le nouveau plateau n'est pas plus haut ou plus bas que ça ; sinon il reste retiré (m). */
const SAME_SHELF = 0.35;
/** Un objet plus bas que prévu de plus que ça est tombé de son meuble ; une dalle de terrasse n'en fait que 4 cm (m). */
const FALL = 0.1;

const others = (bodies: Bodies, { level, uid }: Body): Body[] => [...bodies.values()].filter((b) => b.level === level && b.uid !== uid);

/** Ce que l'objet occupe vraiment, morceau par morceau : à l'ombre d'un arbre, seul son tronc gêne. */
const parts = (body: Body): Body[] => body.feet.map((box) => ({ ...massive(body), box }));

const crosses = (a: Body, b: Body): boolean => parts(a).some((part) => parts(b).some((other) => touches(part, other)));

/** Ce que le visiteur a posé, déplacé ou remplacé depuis que la maison est vide. Le reste vivait déjà avec ses voisins. */
const recentIn = ({ overrides, added }: LayoutStateV2): ReadonlySet<string> =>
  new Set([...added.filter((a) => !a.away).map((a) => a.uid), ...Object.keys(overrides).filter((uid) => overrides[uid].recent)]);

/** Ce qui revient gêne-t-il ce que le visiteur a placé depuis ? `support` : le meuble qui le porte. */
type Hinders = (body: Body, support?: Body | null) => boolean;

/**
 * Au sol, les règles de pose : une chaise va sous une table, et ce qui est posé sur la table ne la regarde pas. Ailleurs, ce
 * qui revient ne doit rien traverser.
 */
const hindersOf = (own: readonly Body[]): Hinders => (body, support) => {
  if (body.mount === 'rug') return false;
  const near = own.filter((o) => o.level === body.level && o.mount !== 'rug' && o.uid !== support?.uid);
  if (body.mount !== 'floor') return near.some((o) => crosses(body, o));
  const inWay = ({ mount, z0 }: Body) => mount !== 'floor' && (mount !== 'surface' || z0 < FALL);
  return !isFree({ space: null, others: near }, body) || near.some((o) => inWay(o) && crosses(body, o));
};

/** Ce qui change de place, écrit au plus court : la hauteur seulement pour ce qui est accroché ou posé. */
const moveTo = ({ mount, pose: from }: Body, { x, y, rot, z }: Pose): Move =>
  ({ at: [x, y], ...(rot === from.rot ? {} : { rot }), ...(mount === 'wall' || mount === 'surface' ? { z } : {}) });

/**
 * Donne une autre place à ces objets dont la place est prise, l'un après l'autre. Un meuble d'origine se décale un peu, sans
 * barrer une porte, ou reste retiré : on peut le remettre. Un ajout retiré serait perdu : il cherche dans toute la pièce.
 */
function rehoused(ctx: LayoutContext, state: LayoutStateV2, bodies: Bodies, displaced: readonly Body[], hinders: Hinders, spaceOf: SpaceOf): LayoutStateV2 {
  const now = new Map(bodies), moves: Record<string, Move> = {}, gone: string[] = [];
  for (const body of displaced) {
    const scene: Scene = { space: spaceOf(body.level), others: others(now, body) };
    const aside = body.mount === 'floor' ? settle(scene, body, NUDGE) : null;
    const suits = aside && !hinders(aside) && !shutsDoor(scene.space, aside, scene.others);
    const pose = suits ? aside.pose : ctx.origin.has(body.uid) ? null : duplicatePose(scene, body);
    if (pose) {
      now.set(body.uid, bodyAt(body, pose));
      moves[body.uid] = moveTo(body, pose);
    } else {
      now.delete(body.uid);
      gone.push(body.uid);
    }
  }
  return moveItems(ctx, removeItems(ctx, state, gone), moves);
}

/**
 * Remet dans une maison vidée ce qui était mis de côté : meubles d'origine et ajouts du visiteur. Ce qu'il a posé ou touché
 * depuis garde sa place : ce qui revient s'écarte, ou reste retiré avec ce qu'il portait.
 */
export function refilled(ctx: LayoutContext, state: LayoutStateV2, spaceOf: SpaceOf): LayoutStateV2 {
  const full = withEmptied(state, false);
  if (full === state) return state;
  const seen = (s: LayoutStateV2): Bodies => arrange(resolveItems(ctx, s), spaceOf);
  const kept = seen(state), planned = seen(full), recent = recentIn(state);
  // Avant la marque `away`, les ajouts restaient : posé sur un meuble masqué, un vase est tombé par terre. Il revient avec son meuble.
  const fell = (b: Body) => b.mount === 'surface' && b.z0 - kept.get(b.uid)!.z0 > FALL;
  const back = new Set([...planned.values()].filter((b) => !kept.has(b.uid) || fell(b)).map((b) => b.uid));
  const own = [...kept.values()].filter((b) => recent.has(b.uid) && !back.has(b.uid));
  if (!own.length) return full;   // rien de nouveau : chacun revient exactement où il était
  const hinders = hindersOf(own);

  // Les meubles d'abord, du plus grand au plus petit : les petits s'arrangent autour. Ce qu'ils portent les suit.
  const pieces = [...planned.values()].filter((b) => back.has(b.uid) && b.mount !== 'surface' && hinders(b)).sort((a, b) => footprint(b) - footprint(a));
  const arranged = rehoused(ctx, full, planned, pieces, hinders, spaceOf);
  const next = moveItems(ctx, arranged, follow(planned, seen(arranged)));

  // Puis ce qui est posé dessus : sur son meuble, sur celui du visiteur s'il est à la même hauteur, ou ailleurs.
  const settled = seen(next);
  const homeless = [...settled.values()].filter((b) => b.mount === 'surface' && back.has(b.uid)).filter((b) => {
    const was = planned.get(b.uid)!, support = supportOf(others(settled, b), b);
    const fallen = supportOf(others(planned, was), was) !== null && (!support || Math.abs(b.z0 - was.z0) > SAME_SHELF);
    return fallen || hinders(b, support);
  });
  return rehoused(ctx, next, settled, homeless, hinders, spaceOf);
}
