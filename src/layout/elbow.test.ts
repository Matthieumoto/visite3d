/** Meubles en L : on se sert du creux, et rien ne flotte au-dessus. */
import { describe, expect, test } from 'vitest';
import { placed } from './__fixtures__/boxPlan';
import { anchorPoses } from './anchors';
import { arrange, follow } from './arrangement';
import { bodyAt, shapeOf, type Body } from './bodies';
import { fakeDef } from './__fixtures__/realData';
import { dragged, CENTRED, type Ray } from './drag';
import { isFree } from './placement';
import type { ResolvedItem } from './state';
import { suggestPose } from './suggest';
import { restHeight } from './support';

/** 2,4 × 1,6 m : dossier au fond (+Y), méridienne devant à droite ; le creux est devant à gauche, 1,5 × 0,7 m. */
const ARMS: [number, number, number, number][] = [[0, 0.35, 2.4, 0.9], [0.75, -0.45, 0.9, 0.7]];
const NOOK: [number, number] = [-0.45, -0.45];
const sofa = (rot = 0): Body => placed('canape', [2.4, 0.8, 1.6], [0, 0], { slot: 'sofa', category: 'seating', feet: ARMS }, { rot });
const desk = placed('bureau', [2.4, 0.75, 1.6], [0, 0], { slot: 'desk', category: 'table', surfaces: [0.74], feet: ARMS });
const small = (slot: 'coffee_table' | 'desk_chair', size: [number, number, number] = [0.6, 0.4, 0.5]) => placed('petit', size, NOOK, { slot });
const scene = (...others: Body[]) => ({ space: null, others });

describe('meuble en L', () => {
  test('une table basse entre dans le creux, pas dans la méridienne', () => {
    expect(isFree(scene(sofa()), small('coffee_table'))).toBe(true);
    expect(isFree(scene(sofa()), bodyAt(small('coffee_table'), { x: 0.75, y: -0.45, rot: 0, z: 0 }))).toBe(false);
  });

  test('le creux tourne avec le meuble', () => {
    const at = { x: 0.45, y: -0.45, rot: 90, z: 0 };         // le creux de gauche devant passe à droite devant
    expect(isFree(scene(sofa(90)), bodyAt(small('coffee_table', [0.5, 0.4, 0.5]), at))).toBe(true);
    expect(isFree(scene(sofa()), bodyAt(small('coffee_table', [0.5, 0.4, 0.5]), at))).toBe(false);
  });

  test('la table basse est proposée devant l’assise, au milieu du creux', () => {
    const [pose] = anchorPoses([sofa()], small('coffee_table'));
    expect(pose.x).toBeCloseTo(-0.45);
    expect(pose.y).toBeCloseTo(-0.1 - 0.4 - 0.25);
  });

  test('la chaise de bureau se glisse dans le creux', () => {
    const chair = small('desk_chair', [0.6, 1, 0.6]);
    const [pose] = anchorPoses([desk], chair);
    expect(pose.x).toBeCloseTo(-0.45);
    expect(pose.y).toBeCloseTo(-0.1 - 0.3 + 0.2);
    expect(isFree(scene(desk), bodyAt(chair, pose))).toBe(true);
  });

  test('au-dessus du creux il n’y a pas de plateau', () => {
    expect(restHeight([desk], ...NOOK, undefined)).toBe(0);
    expect(restHeight([desk], 0.75, -0.45, undefined)).toBeCloseTo(0.74);
  });

  test('un vase qu’on glisse au-dessus du creux tombe par terre, sur le retour il reste sur le plateau', () => {
    const vase = placed('vase', [0.1, 0.3, 0.1], [0, 0.4], { slot: 'decor', mount: 'surface' }, { z: 0.74 });
    const from = (x: number, y: number): Ray => ({ o: [x, y, 2], d: [0, 0, -1] });
    expect(dragged(scene(desk), vase, from(...NOOK), CENTRED)?.body.z0).toBe(0);
    expect(dragged(scene(desk), vase, from(0.75, -0.45), CENTRED)?.body.z0).toBeCloseTo(0.74);
  });

  test('un objet proposé sur le bureau tient sur un des bras', () => {
    const lamp = shapeOf('lampe', 0, fakeDef('lampe', { mount: 'surface', slot: 'lamp_table', dimensions: [0.2, 0.4, 0.2] }));
    const pose = suggestPose(scene(desk), lamp, NOOK)!;
    expect(pose.z).toBeCloseTo(0.74);
    expect(pose.x > 0.3 + 0.1 - 1e-6 || pose.y > -0.1 + 0.1 - 1e-6).toBe(true);
  });

  test('bureau droit remplacé par un bureau d’angle : la lampe passe sur le bras le plus proche', () => {
    const item = (uid: string, change: Partial<ResolvedItem['def']>, at: [number, number], z?: number): ResolvedItem => {
      const def = fakeDef(uid, change);
      return { uid, origin: 'added', item: { uid, label: uid, level: 0, at, rot: 0, why: '' } as ResolvedItem['item'], def, level: 0, at, rot: 0, z, variant: def.variants[0], hidden: false };
    };
    const lamp = item('lampe', { mount: 'surface', slot: 'lamp_table', dimensions: [0.2, 0.4, 0.2] }, [-0.8, -0.2], 0.74);
    const straight = item('bureau', { slot: 'desk', dimensions: [2.4, 0.75, 0.9], surfaces: [0.74] }, [0, 0]);
    const corner = item('bureau', { slot: 'desk', dimensions: [2.4, 0.75, 1.6], surfaces: [0.74], feet: ARMS }, [0, 0]);
    const moves = follow(arrange([straight, lamp], () => null), arrange([corner, lamp], () => null));
    expect(moves.lampe?.z).toBeCloseTo(0.74);
    expect(moves.lampe?.at?.[1]).toBeCloseTo(0);              // ramenée tout au bord du bras du fond
  });
});
