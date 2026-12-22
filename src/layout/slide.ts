/** Amener un objet à un endroit précis du plan (flèches du clavier, saisie), sans rien lui faire traverser. */
import { bodyAt, type Body } from './bodies';
import { groundAt } from './level';
import { isFree, march, pathClear, type Scene } from './placement';
import { nearestWallPose } from './snap';
import { holders, restHeight, supportOf } from './support';

/** Tout droit si le chemin est libre ; sinon le plus près possible, en longeant ce qu'on touche. */
function reachable(scene: Scene, body: Body, x: number, y: number): Body {
  const target = bodyAt(body, { ...body.pose, x, y });
  const direct = isFree(scene, target, body) && pathClear(scene.space, [body.pose.x, body.pose.y], [x, y]);
  return direct ? target : march(scene, body, x, y);
}

/** Un objet posé garde sa tablette, change de meuble, ou descend par terre s'il n'y a plus rien dessous. */
function reseated({ space, others }: Scene, body: Body, x: number, y: number): Body {
  const { pose } = reachable({ space, others: [] }, { ...body, mount: 'rug' }, x, y);
  const ground = groundAt(space, pose.x, pose.y), under = holders(others, body);
  const seated = bodyAt(body, { ...pose, z: restHeight(under, pose.x, pose.y, body.pose.z, [], ground) });
  return supportOf(under, seated) ? seated : bodyAt(body, { ...pose, z: ground });
}

/** null si l'objet ne peut pas y aller du tout (cadre dans une maison dont on ne connaît pas les murs). */
export function slideTo(scene: Scene, body: Body, x: number, y: number): Body | null {
  if (body.mount === 'surface') return reseated(scene, body, x, y);
  if (body.mount !== 'wall') return reachable(scene, body, x, y);
  const pose = nearestWallPose(scene.space, body, [x, y], body.pose.z, scene.others);
  return pose && bodyAt(body, pose);
}
