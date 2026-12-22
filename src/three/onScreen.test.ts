import { Group, MathUtils, PerspectiveCamera, Vector3 } from 'three';
import { describe, expect, test, vi } from 'vitest';
import { fakeDef, realPlan } from '../layout/__fixtures__/realData';
import { pointInPolygon } from '../layout/geometry';
import type { Point2 } from '../types';
import type { PlacedItem } from './furniture/types';
import type { NavMode } from './HouseViewer';
import { isInSight, reveal, type Viewer } from './onScreen';

const SCREEN = { left: 0, top: 0, width: 1200, height: 800 };

/** Une caméra à l'endroit donné (repère de la scène), tournée vers `target` ; rien ne cache rien, sauf si `hit` le dit. */
function look(from: Vector3, target: Vector3, { mode = 'orbit', hit = null }: { mode?: NavMode; hit?: Point2 | null } = {}) {
  const camera = new PerspectiveCamera(42, SCREEN.width / SCREEN.height, 0.05, 400);
  camera.position.copy(from);
  camera.lookAt(target);
  const go = vi.fn<(position: Vector3, target: Vector3, animate: boolean) => void>(), lookAt = vi.fn(), teleport = vi.fn();
  const planPointAt = vi.fn((_x: number, _y: number) => hit && { level: 0, at: hit });
  const viewer = { camera, renderer: { domElement: { getBoundingClientRect: () => SCREEN } }, orbit: { go }, getMode: () => mode, lookAt, planPointAt, teleport, feet: new Vector3(1, 2.7, 1) } as unknown as Viewer;
  return { viewer, camera, go, lookAt, planPointAt, teleport };
}

/** Un objet posé en (x, y) du plan, tourné de `rot` degrés. `item` ne dit que sa place d'origine : il a bougé depuis. */
function item(x: number, y: number, { half = [1, 0.5], height = 0.8, rot = 0 }: { half?: [number, number]; height?: number; rot?: number } = {}): PlacedItem {
  const node = new Group();
  node.position.set(x, 0, -y);
  node.rotation.y = MathUtils.degToRad(rot);
  return { uid: 'objet', item: { uid: 'objet', slot: 'sofa', label: 'Objet', level: 0, at: [-50, 50], rot: 45 }, def: fakeDef('objet'), origin: 'added', node, half, height, variant: null, materials: [], tintMaterials: [] };
}
const above = new Vector3(0, 12, 12), middle = new Vector3(0, 0, 0);

describe('voit-on l’objet qu’on vient de poser ?', () => {
  test('dans l’image et sans rien devant : oui ; à côté ou derrière soi : non', () => {
    const { viewer } = look(above, middle);
    expect(isInSight(viewer, item(0, 0))).toBe(true);
    expect(isInSight(viewer, item(30, 0))).toBe(false);
    expect(isInSight(viewer, item(0, -40))).toBe(false);
  });

  test('sous le volet de droite, il ne se voit pas', () => {
    const { viewer, camera } = look(above, middle);
    expect(isInSight(viewer, item(6, 0))).toBe(true);
    camera.setViewOffset(1200, 800, 250, 0, 1200, 800);   // volet de 500 px : la vue se recentre à sa gauche
    expect(isInSight(viewer, item(6, 0))).toBe(false);
    expect(isInSight(viewer, item(0, 0))).toBe(true);
  });

  test('minuscule, il ne se remarque pas', () => {
    const { viewer } = look(new Vector3(0, 25, 25), middle);
    expect(isInSight(viewer, item(0, 0, { half: [0.15, 0.15], height: 0.4 }))).toBe(false);
    expect(isInSight(viewer, item(0, 0, { half: [1.1, 0.5] }))).toBe(true);
  });

  test('derrière un mur ou un toit : le regard s’arrête bien avant lui', () => {
    const terrace = item(0, 0);
    expect(isInSight(look(above, middle, { hit: [0, -5] }).viewer, terrace)).toBe(false);
    expect(isInSight(look(above, middle, { hit: [0, -0.6] }).viewer, terrace), 'son propre bord').toBe(true);
    expect(isInSight(look(above, middle, { hit: [0, 3] }).viewer, terrace), 'le sol derrière lui').toBe(true);
  });

  test('le mur auquel il est adossé le cache, même tout près', () => {
    const wall = look(above, middle, { hit: [0, -0.8] }).viewer;
    expect(isInSight(wall, item(0, 0, { rot: 180 }))).toBe(false);
    expect(isInSight(wall, item(0, 0, { rot: 90 })), 'tourné d’un quart, c’est lui qu’on touche là').toBe(true);
  });

  test('on vise l’objet là où il est à l’écran', () => {
    const { viewer, planPointAt } = look(above, new Vector3(0, 0.4, 0));
    isInSight(viewer, item(0, 0));
    const [x, y] = planPointAt.mock.calls[0]!;
    expect([Math.round(x), Math.round(y)]).toEqual([600, 400]);
  });
});

const inside = { outside: false, behind: false }, terrace = { outside: true, behind: true };

describe('l’amener sous les yeux', () => {
  test('déjà visible : la vue ne bouge pas', () => {
    const { viewer, go, lookAt } = look(above, middle);
    expect(reveal(viewer, item(0, 0), inside)).toBe(false);
    expect([go, lookAt].map((f) => f.mock.calls.length)).toEqual([0, 0]);
  });

  test('à pied, on tourne la tête, sans bouger', () => {
    const { viewer, go, lookAt } = look(above, middle, { mode: 'walk' });
    expect(reveal(viewer, item(40, 0), terrace)).toBe(true);
    expect(lookAt).toHaveBeenCalledWith('objet');
    expect(go).not.toHaveBeenCalled();
  });

  test('posé à ses pieds, même à moitié visible : on recule au même étage, puis on le regarde', () => {
    const { viewer, lookAt, teleport } = look(above, middle, { mode: 'walk' });
    expect(isInSight(viewer, item(0, 0))).toBe(true);
    expect(reveal(viewer, item(0, 0), inside, [3, 2])).toBe(true);
    expect(teleport).toHaveBeenCalledWith(3, 2.7, -2);
    expect(lookAt).toHaveBeenCalledWith('objet');
  });

  /** Ce que la vue est allée regarder, et d'où : le regard va de `eye` à `target`. */
  function moved({ viewer, go }: ReturnType<typeof look>, placed: PlacedItem, where: Parameters<typeof reveal>[2]) {
    expect(reveal(viewer, placed, where)).toBe(true);
    const [eye, target] = go.mock.calls[0]!;
    return { eye, target, away: eye.distanceTo(target) };
  }
  const far = () => look(new Vector3(20, 18, 28), middle, { hit: [0, -20] });

  test('d’en haut, on se place devant lui : adossé à un mur, il serait caché vu de l’autre côté', () => {
    for (const [rot, front] of [[0, [0, -1]], [90, [1, 0]], [180, [0, 1]], [-90, [-1, 0]]] as [number, Point2][]) {
      const { eye, target, away } = moved(far(), item(2, 1, { rot }), inside);
      const [dx, dy] = [eye.x - target.x, target.z - eye.z];
      expect(dx * front[0] + dy * front[1], `tourné de ${rot}°`).toBeGreaterThan(0.8 * Math.hypot(dx, dy));
      expect(target.x).toBeCloseTo(2);
      expect(target.z).toBeCloseTo(-1);
      expect(eye.y).toBeGreaterThan(Math.hypot(dx, dy));
      expect(away).toBeGreaterThan(6);
      expect(away).toBeLessThan(20);
    }
  });

  test('derrière la maison fermée : on le regarde du jardin, rien ne passe devant, où qu’il soit tourné', () => {
    const plan = realPlan(), [ground, upstairs] = plan.levels;
    const eaves = upstairs!.z + upstairs!.height;
    for (const at of [[-1.85, 5.8], [1, 4.8], [2.4, 12.1]] as Point2[]) for (const rot of [0, 90, 180]) {
      const { eye, target } = moved(far(), item(...at, { rot }), terrace);
      const line = Array.from({ length: 200 }, (_, i) => eye.clone().lerp(target, i / 200));
      expect(line.some((p) => p.y < eaves && pointInPolygon([p.x, -p.z], ground!.footprint)), `caché en ${at.join(' ; ')}`).toBe(false);
    }
  });

  test('devant la maison : de la rue, même s’il tourne le dos', () => {
    const { eye } = moved(far(), item(-4, -9, { rot: 180 }), { outside: true, behind: false });
    expect(-eye.z).toBeLessThan(-9);
  });

  test('sur un écran étroit, on se met plus loin', () => {
    const narrow = far();
    narrow.camera.aspect = 0.5;
    narrow.camera.updateProjectionMatrix();
    expect(moved(narrow, item(0, 6), terrace).away).toBeGreaterThan(1.5 * moved(far(), item(0, 6), terrace).away);
  });
});
