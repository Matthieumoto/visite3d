import { describe, expect, test } from 'vitest';
import type { FurnitureDef, Point2 } from '../types';
import { boxPlan, placed } from './__fixtures__/boxPlan';
import { realPlan } from './__fixtures__/realData';
import { bodyAt, type Body } from './bodies';
import { levelSpace } from './level';
import { isFree } from './placement';
import { ceilingZ, nearestWallPose, snapAngle, snapPose, WALL_GAP } from './snap';

const space = levelSpace(boxPlan(), 0)!;
const snap = (body: Body, ...others: Body[]) => snapPose({ space, others }, body);

describe('dos au mur', () => {
  const cabinet = (at: Point2, rot: number) => placed('m', [1, 0.8, 0.5], at, {}, { rot });

  test('à moins de 0,25 m, le dos se colle au mur et la rotation s’aligne', () => {
    const pose = snap(cabinet([2.8, 2.55], 6));
    expect(pose.rot).toBe(0);
    expect(pose.x).toBeCloseTo(2.8, 6);
    expect(3 - (pose.y + 0.25)).toBeCloseTo(WALL_GAP, 6);
    expect(isFree({ space, others: [] }, bodyAt(cabinet([0, 0], 0), pose))).toBe(true);
  });

  test('au-delà de 0,25 m, rien ne bouge', () => {
    const body = cabinet([2.8, 2.45], 6);
    expect(snap(body)).toEqual(body.pose);
  });

  test('chaque mur a sa rotation', () => {
    expect(snap(cabinet([0.4, 1.5], 80)).rot).toBe(90);
    expect(snap(cabinet([3.6, 0.6], -100)).rot).toBe(-90);
    expect(snap(cabinet([3, 0.4], 170)).rot).toBe(180);
  });

  test('un meuble qui montre son côté ou sa face au mur n’est pas retourné', () => {
    for (const rot of [90, 180]) {
      const body = cabinet([2.8, 2.6], rot);
      expect(snap(body)).toEqual(body.pose);
    }
  });

  test('un meuble un peu enfoncé dans le mur est ramené au contact', () => {
    expect(snap(cabinet([2.8, 2.9], 0)).y).toBeCloseTo(3 - 0.25 - WALL_GAP, 6);
  });

  test('un tapis garde sa place', () => {
    const rug = placed('t', [1, 0.01, 0.5], [2.8, 2.6], { mount: 'rug', slot: 'rug' });
    expect(snap(rug)).toEqual(rug.pose);
  });

  test('dans la vraie maison, le meuble TV du séjour se colle au pignon ouest', () => {
    const real = levelSpace(realPlan(), 0)!;
    const media = placed('tv', [1.6, 0.5, 0.42], [-4.4, 2.05], { slot: 'media' }, { rot: 90 });
    const pose = snapPose({ space: real, others: [] }, media);
    expect(pose.x - 0.21).toBeCloseTo(-4.75 + WALL_GAP, 6);
    expect(pose.y).toBeCloseTo(2.05, 6);
  });
});

describe('meubles de cuisine bord à bord', () => {
  const base = (uid: string, at: Point2, change: Partial<FurnitureDef> = {}) =>
    placed(uid, [0.6, 0.9, 0.6], at, { slot: 'kitchen_base', category: 'kitchen', ...change });
  const first = base('un', [2, 2.69]);

  test('à moins de 6 cm, le bord et le dos s’alignent', () => {
    const pose = snap(base('deux', [2.65, 2.66]), first);
    expect(pose.x).toBeCloseTo(2.6, 6);
    expect(pose.y).toBeCloseTo(2.69, 6);
  });

  test('un léger recouvrement est aussi corrigé', () => {
    expect(snap(base('deux', [1.44, 2.69]), first).x).toBeCloseTo(1.4, 6);
  });

  test('à 6 cm ou plus, ou à côté d’un autre genre de meuble, rien ne bouge', () => {
    expect(snap(base('deux', [2.67, 2.69]), first).x).toBeCloseTo(2.67, 6);
    expect(snap(base('deux', [2.65, 2.69], { slot: 'sideboard' }), first).x).toBeCloseTo(2.65, 6);
  });

  test('un meuble de retour se colle devant le premier, à angle droit', () => {
    const corner = placed('retour', [0.6, 0.9, 0.6], [2, 2.05], { slot: 'kitchen_base' }, { rot: 90 });
    expect(snapPose({ space: null, others: [first] }, corner).y).toBeCloseTo(2.09, 6);
  });
});

describe('objets accrochés au mur', () => {
  const art = (change: Partial<FurnitureDef> = {}, size: [number, number, number] = [0.8, 0.6, 0.04]) =>
    placed('art', size, [0, 0], { mount: 'wall', slot: 'wall_art', mountHeight: 1.2, ...change });
  const hang = (point: Point2, body = art(), z?: number) => nearestWallPose(space, body, point, z);

  test('va sur le mur le plus proche, regarde la pièce, à la hauteur du catalogue', () => {
    const pose = hang([0.3, 1.8])!;
    expect(pose.rot).toBe(90);
    expect(pose.x).toBeGreaterThan(0.02);
    expect(pose.x).toBeLessThan(0.03);
    expect(pose.y).toBeCloseTo(1.8, 6);
    expect(pose.z).toBe(1.2);
  });

  test('reste dans la pièce visée : le même mur a deux côtés', () => {
    expect(hang([3.9, 0.5])!.rot).toBe(-90);
    expect(hang([4.2, 0.5])!.rot).toBe(90);
  });

  test('évite les portes et les fenêtres, mais passe au-dessus', () => {
    expect(hang([1, 0.1])!.x).toBeCloseTo(1.8, 6);
    expect(hang([1, 0.1], art({}, [0.8, 0.3, 0.04]), 2.15)!.x).toBeCloseTo(1, 6);
    expect(hang([2.1, 2.9])!.x).toBeCloseTo(2.8, 6);
  });

  test('un rideau se centre sur la fenêtre', () => {
    const curtain = art({ slot: 'curtain', mountHeight: 0.05 }, [1.4, 2.3, 0.1]);
    expect(hang([2.3, 2.9], curtain)!.x).toBeCloseTo(2, 6);
  });

  test('ne dépasse pas le bout du mur, ni le plafond', () => {
    const pose = hang([0.05, 2.99], art(), 2.4)!;
    expect(pose.x).toBeGreaterThanOrEqual(0.02);
    expect(pose.z + 0.6).toBeLessThanOrEqual(2.5 + 1e-9);
    expect(isFinite(pose.y)).toBe(true);
  });

  test('rend null si aucun mur n’est assez long, ou sans plan', () => {
    expect(hang([2, 2], art({}, [8, 0.6, 0.04]))).toBeNull();
    expect(nearestWallPose(null, art(), [1, 1])).toBeNull();
  });

  test('se met à côté de ce qui est déjà accroché, mais par-dessus une crédence', () => {
    const tiles = placed('crédence', [1.2, 0.55, 0.018], [3.2, 2.987], { mount: 'wall', slot: 'kitchen_wall' }, { z: 0.9 });
    const other = placed('voisin', [0.6, 0.6, 0.04], [3.2, 2.976], { mount: 'wall', slot: 'wall_art' }, { z: 1.2 });
    const near = (hung: Body) => nearestWallPose(space, art({}, [0.4, 0.6, 0.04]), [3.2, 2.9], 1.2, [hung])!.x;
    expect(near(tiles)).toBeCloseTo(3.2, 6);
    expect(Math.abs(near(other) - 3.2)).toBeCloseTo(0.5, 6);
  });

  test('un placard profond s’écarte d’une suspension toute proche du mur, un cadre passe derrière', () => {
    const lamp = placed('suspension', [0.4, 1, 0.4], [3.2, 2.72], { mount: 'ceiling', slot: 'lamp_ceiling' }, { z: 1.5 });
    const x = (depth: number) => nearestWallPose(space, art({ slot: 'shelf' }, [0.6, 0.6, depth]), [3.2, 2.9], 1.4, [lamp])!.x;
    expect(Math.abs(x(0.35) - 3.2)).toBeCloseTo(0.5, 6);
    expect(x(0.04)).toBeCloseTo(3.2, 6);
  });

  test('dehors, une applique va sur la façade', () => {
    const pose = nearestWallPose(space, art({ slot: 'lamp_wall', category: 'outdoor' }, [0.2, 0.3, 0.1]), [-1, 1])!;
    expect(pose.x).toBeLessThan(-0.2);
    expect(pose.rot).toBe(-90);
  });
});

describe('plafond et angles', () => {
  test('le haut d’un lustre touche le plafond que l’on voit, 2 cm sous la hauteur du niveau', () => {
    const underside = 2.5 - 0.02, floor = 0.006;
    expect(floor + ceilingZ(2.5, 0.4) + 0.4).toBeCloseTo(underside, 6);
    expect(ceilingZ(2.5, 3)).toBe(0);
  });

  test('la rotation à la main avance de 15° en 15°', () => {
    expect(snapAngle(17)).toBe(15);
    expect(snapAngle(-52.6)).toBe(-60);
    expect(snapAngle(359)).toBe(0);
  });
});
