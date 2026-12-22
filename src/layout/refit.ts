/**
 * Un meuble vient de changer (remplacé, remis, nouveau style) : s'il gêne quelque chose que l'utilisateur a placé, on lui
 * trouve la place libre la plus proche. L'aménagement d'origine n'est jamais retouché de lui-même : chaque style y a ses
 * places, et essayer plusieurs ambiances à la suite ne déplace rien.
 */
import type { LayoutStateV2 } from '../types';
import { arrange, type Bodies } from './arrangement';
import { bodyAt, shapeOf, swapPose, type Body, type Pose } from './bodies';
import type { LevelSpace } from './level';
import { blockersOf, isFree, settle, type Scene } from './placement';
import { snapPose } from './snap';
import { isPlaced, moveItems, resolveItems, type LayoutContext, type Move, type ResolvedItem } from './state';
import { defaultZ, suggestPose } from './suggest';

/** Un meuble qui ne tient plus est décalé de ça au plus ; au-delà, on cherche une autre place dans la pièce (m). */
const NUDGE = 0.6;
/** Deux places plus proches que ça sont la même (m). */
const SAME = 1e-3;

type SpaceOf = (level: number) => LevelSpace | null;

function freePlace(scene: Scene, body: Body): Pose | null {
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

/** Place d'un objet dont le modèle change. null : il reste exactement où il est. */
function movedBy(was: ResolvedItem, now: ResolvedItem, scene: Scene): Move | null {
  const shape = shapeOf(now.uid, now.level, now.def), old = shapeOf(was.uid, was.level, was.def);
  if (shape.mount !== old.mount) {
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
    const scene = sceneAround(arrange(resolveItems(ctx, next), spaceOf), now.uid, now.level, spaceOf);
    const move = movedBy(old.get(now.uid)!, now, scene);
    if (move) next = moveItems(ctx, next, { [now.uid]: move });
  }
  return changed.length ? refit(ctx, next, changed.map((r) => r.uid), spaceOf) : after;
}
