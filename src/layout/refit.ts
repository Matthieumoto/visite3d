/**
 * Un meuble vient de changer (remplacé, remis, nouveau style) : s'il gêne quelque chose que l'utilisateur a touché, on lui
 * trouve la place libre la plus proche. L'aménagement d'origine n'est jamais retouché de lui-même.
 */
import type { LayoutStateV2 } from '../types';
import { arrange, type Bodies } from './arrangement';
import { bodyAt, isWallBacked, shapeOf, type Body, type Pose, type Shape } from './bodies';
import type { LevelSpace } from './level';
import { blockersOf, isFree, settle, type Scene } from './placement';
import { snapPose } from './snap';
import { moveItems, resolveItems, type LayoutContext, type Move, type ResolvedItem } from './state';
import { defaultZ, suggestPose } from './suggest';

/** Un meuble qui ne tient plus est décalé de ça au plus ; au-delà, on cherche une autre place dans la pièce (m). */
const NUDGE = 0.6;

type SpaceOf = (level: number) => LevelSpace | null;

/** Place d'un meuble remplacé par un autre de taille `size` : adossé ou accroché, son dos reste où il était ; sinon, son centre. */
export function swapPose(before: Body, size: Shape['size']): Pose {
  if (before.mount !== 'wall' && (before.mount !== 'floor' || !isWallBacked(before.slot))) return before.pose;
  const forward = (size[2] - before.size[2]) / 2;
  return { ...before.pose, x: before.pose.x + before.box.s * forward, y: before.pose.y - before.box.c * forward };
}

function freePlace(scene: Scene, body: Body): Pose | null {
  const snapped = bodyAt(body, snapPose(scene, body));
  if (isFree(scene, snapped)) return snapped.pose;
  return settle(scene, snapped, NUDGE)?.pose ?? suggestPose(scene, body, [body.pose.x, body.pose.y], body.pose.rot);
}

const sceneAround = (bodies: Bodies, uid: string, level: number, spaceOf: SpaceOf): Scene =>
  ({ space: spaceOf(level), others: [...bodies.values()].filter((b) => b.level === level && b.uid !== uid) });

/** Rend le même état si aucun des objets donnés n'a besoin de bouger. */
export function refit(ctx: LayoutContext, state: LayoutStateV2, uids: readonly string[], spaceOf: SpaceOf): LayoutStateV2 {
  const bodies = arrange(resolveItems(ctx, state), spaceOf);
  const touched = (uid: string) => !ctx.origin.has(uid) || !!state.overrides[uid];
  let next = state;
  for (const uid of uids) {
    const body = bodies.get(uid);
    if (!body) continue;
    const scene = sceneAround(bodies, uid, body.level, spaceOf);
    if (!blockersOf(scene, body).some((b) => touched(uid) || (b.kind === 'furniture' && touched(b.name)))) continue;
    const pose = freePlace(scene, body);
    if (!pose) continue;
    bodies.set(uid, bodyAt(body, pose));
    next = moveItems(ctx, next, { [uid]: { at: [pose.x, pose.y], rot: pose.rot } });
  }
  return next;
}

/** Place d'un objet dont le modèle change. null : il reste exactement où il est. */
function movedBy(was: ResolvedItem, now: ResolvedItem, scene: Scene, byHand: boolean): Move | null {
  const shape = shapeOf(now.uid, now.level, now.def), old = shapeOf(was.uid, was.level, was.def);
  const [x, y] = now.at;
  if (shape.mount !== old.mount) {
    const { x: nx, y: ny, rot, z } = suggestPose(scene, shape, [x, y], now.rot) ?? { x, y, rot: now.rot, z: defaultZ(scene.space, shape) };
    return { at: [nx, ny], rot, z };
  }
  const { x: nx, y: ny } = swapPose(bodyAt(old, { x, y, rot: now.rot, z: 0 }), shape.size);
  return byHand && (nx !== x || ny !== y) ? { at: [nx, ny] } : null;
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
    const mine = after.overrides[now.uid];
    const scene = sceneAround(arrange(resolveItems(ctx, next), spaceOf), now.uid, now.level, spaceOf);
    const move = movedBy(old.get(now.uid)!, now, scene, !ctx.origin.has(now.uid) || !!mine?.at || !!mine?.model);
    if (move) next = moveItems(ctx, next, { [now.uid]: move });
  }
  return changed.length ? refit(ctx, next, changed.map((r) => r.uid), spaceOf) : after;
}
