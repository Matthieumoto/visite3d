/**
 * Un meuble vient de changer (remplacé, remis, nouveau style) : s'il gêne quelque chose que l'utilisateur a placé, on lui
 * trouve la place libre la plus proche. L'aménagement d'origine n'est jamais retouché de lui-même : chaque style y a ses
 * places, et essayer plusieurs ambiances à la suite ne déplace rien.
 */
import type { LayoutStateV2 } from '../types';
import { arrange, follow, type Bodies } from './arrangement';
import { bodyAt, carries, shapeOf, swapPose, type Body, type Pose } from './bodies';
import type { LevelSpace } from './level';
import { blockersOf, isFree, settle, touches, type Scene } from './placement';
import { nearestWallPose, snapPose } from './snap';
import { isPlaced, moveItems, removeItems, resolveItems, withEmptied, type LayoutContext, type Move, type ResolvedItem } from './state';
import { defaultZ, massive, suggestPose } from './suggest';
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

/**
 * Des meubles ont changé de modèle entre deux états. Un meuble placé par l'utilisateur garde son dos au mur ; un objet qui
 * tient autrement (étagère murale remplacée par une bibliothèque) cherche une nouvelle place ; puis on dégage ce qui gêne.
 */
export function adaptModels(ctx: LayoutContext, before: LayoutStateV2, after: LayoutStateV2, spaceOf: SpaceOf): LayoutStateV2 {
  const old = new Map(resolveItems(ctx, before).map((r) => [r.uid, r]));
  const changed = resolveItems(ctx, after).filter((r) => old.has(r.uid) && old.get(r.uid)!.def !== r.def);
  let next = after;
  for (const now of changed) {
    if (!isPlaced(ctx, after, now.uid)) continue;   // sa place dans ce style est déjà la bonne
    const bodies = arrange(resolveItems(ctx, next), spaceOf);
    const move = movedBy(old.get(now.uid)!, now, sceneAround(bodies, now.uid, now.level, spaceOf), bodies.get(now.uid));
    if (move) next = moveItems(ctx, next, { [now.uid]: move });
  }
  return changed.length ? refit(ctx, next, changed.map((r) => r.uid), spaceOf) : after;
}

// ------------------------------------------------------------------ remeubler une maison vidée

/** Un objet posé change de meuble si le nouveau plateau n'est pas plus haut ou plus bas que ça ; sinon il reste retiré (m). */
const SAME_SHELF = 0.35;

const others = (bodies: Bodies, { level, uid }: Body): Body[] => [...bodies.values()].filter((b) => b.level === level && b.uid !== uid);

/** Cet objet gêne-t-il ceux du visiteur ? Au sol, les règles de pose (une chaise va sous une table) ; ailleurs, il ne doit rien traverser. */
function clashes(body: Body, own: readonly Body[], support: Body | null = null): boolean {
  const near = own.filter((o) => o.level === body.level && o.mount !== 'rug' && o.uid !== support?.uid);
  if (body.mount === 'rug') return false;
  if (body.mount === 'floor' && !isFree({ space: null, others: near }, body)) return true;
  return near.some((o) => (o.mount !== 'floor' || body.mount !== 'floor') && touches(massive(body), massive(o)));
}

/**
 * Remet les meubles d'origine dans une maison vidée. Ceux que le visiteur y a posés gardent leur place : un meuble d'origine
 * qui les gêne se décale un peu ; s'il n'y tient plus, il reste retiré, comme ce qu'il portait.
 */
export function refilled(ctx: LayoutContext, state: LayoutStateV2, spaceOf: SpaceOf): LayoutStateV2 {
  const full = withEmptied(state, false);
  if (full === state) return state;
  const kept = arrange(resolveItems(ctx, state), spaceOf);
  const own = [...kept.values()].filter((b) => isPlaced(ctx, state, b.uid));
  if (!own.length) return full;

  // Les meubles d'abord, du plus grand au plus petit : les petits s'arrangent autour.
  const planned = arrange(resolveItems(ctx, full), spaceOf), now = new Map(planned);
  const isBack = ({ uid }: Body) => !kept.has(uid);
  const pieces = [...planned.values()].filter((b) => isBack(b) && b.mount !== 'surface').sort((a, b) => footprint(b) - footprint(a));
  const moves: Record<string, Move> = {}, gone: string[] = [];
  for (const body of pieces) {
    if (!clashes(body, own)) continue;
    const aside = body.mount === 'floor' ? settle({ space: spaceOf(body.level), others: others(now, body) }, body, NUDGE) : null;
    if (aside && !clashes(aside, own)) {
      now.set(body.uid, aside);
      moves[body.uid] = { at: [aside.pose.x, aside.pose.y] };
    } else {
      now.delete(body.uid);
      gone.push(body.uid);
    }
  }
  let next = moveItems(ctx, removeItems(ctx, full, gone), moves);
  next = moveItems(ctx, next, follow(planned, arrange(resolveItems(ctx, next), spaceOf)));

  // Puis ce qui est posé dessus : sur son meuble, sur celui du visiteur s'il est à la même hauteur, ou nulle part.
  const settled = arrange(resolveItems(ctx, next), spaceOf);
  const homeless = [...settled.values()].filter((b) => b.mount === 'surface' && isBack(b)).filter((b) => {
    const was = planned.get(b.uid)!, support = supportOf(others(settled, b), b);
    const fallen = supportOf(others(planned, was), was) !== null && (!support || Math.abs(b.z0 - was.z0) > SAME_SHELF);
    return fallen || clashes(b, own, support);
  });
  return removeItems(ctx, next, homeless.map((b) => b.uid));
}
