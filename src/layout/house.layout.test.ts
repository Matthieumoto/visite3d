/**
 * L'aménagement livré avec la vraie maison, dans tous les styles et toutes les ambiances : rien ne se touche, rien devant
 * une porte, tout est accroché ou posé quelque part, et on peut aller à pied jusqu'à chaque meuble.
 */
import { describe, expect, test } from 'vitest';
import type { FurnitureSlot, LayoutStateV2, Point2 } from '../types';
import { realCatalog, realLayout, realPlan, realPresets } from './__fixtures__/realData';
import { reachable } from './__fixtures__/reach';
import { arrange } from './arrangement';
import { SEATS, TABLES, type Body } from './bodies';
import { angleBetween, obb, penetration, pointInPolygon } from './geometry';
import { faceRotation, levelSpace, type LevelSpace } from './level';
import { issuesOf } from './messages';
import { sameHeights, TOLERANCE } from './placement';
import { roomAt } from './rooms';
import { freeAlong, onFace } from './snap';
import { initialState, layoutContext, missingItems, resolveItems } from './state';
import { supportOf } from './support';

const plan = realPlan();
const layout = realLayout();
const presets = realPresets();
const styles = presets.furnitureStyles ?? [];
const ctx = layoutContext(layout, realCatalog(), styles, { ambiances: presets.ambiances, plan });
const spaces = plan.levels.map((level) => levelSpace(plan, level.index)!);
const spaceOf = (level: number): LevelSpace | null => spaces[level] ?? null;

/** Pieds du visiteur en arrivant à chaque étage : la porte d'entrée, puis le haut de l'escalier. */
const ARRIVALS: readonly Point2[] = [[0.13, -3.3], [0.05, 0.1]];
/** Rayon du visiteur, et la moitié d'un passage confortable (m). */
const PLAYER = 0.25;
const COMFORT = 0.3;
/** On doit pouvoir s'approcher à cette distance d'un meuble pour s'en servir (m). */
const ARM = 0.45;
/** On ne s'en approche pas à pied : la chaise se tire depuis la table, le chevet s'atteint du lit, la brosse depuis la cuvette. */
const BEHIND: ReadonlySet<FurnitureSlot | undefined> = new Set<FurnitureSlot | undefined>(['chair', 'nightstand', 'lamp_floor', 'plant', 'bath_accessory']);
/** Un siège est à une table s'il est à moins de ça (m). */
const SEAT_GAP = 0.1;
/** Jeu maximal entre le dos d'un objet mural et son mur (m). */
const WALL_CONTACT = 0.03;

interface Look {
  name: string;
  state: LayoutStateV2;
}

const looks: Look[] = [
  ...styles.map((s) => ({ name: `style ${s.id}`, state: { ...initialState(ctx), style: s.id } })),
  ...presets.ambiances.map((a) => ({ name: `ambiance ${a.id}`, state: { ...initialState(ctx), style: a.style, ambiance: a.id } })),
];

const bodiesOf = ({ state }: Look) => [...arrange(resolveItems(ctx, state), spaceOf).values()];
const others = (all: readonly Body[], body: Body) => all.filter((o) => o.level === body.level && o.uid !== body.uid);

/** Mur auquel l'objet est accroché, et place le long de ce mur. */
function wallBehind(body: Body): { ok: boolean } | null {
  const space = spaceOf(body.level)!;
  for (const face of space.faces) {
    if (angleBetween(body.pose.rot, faceRotation(face)) > 1) continue;
    const { along, away } = onFace(face, [body.pose.x, body.pose.y]);
    if (Math.abs(away - body.size[2] / 2) > WALL_CONTACT || along < 0 || along > face.length) continue;
    const free = freeAlong(face, body, along, body.z0);
    return { ok: free !== null && Math.abs(free - along) < 0.02 };
  }
  return null;
}

describe('fichier d’aménagement', () => {
  test('chaque meuble a un identifiant unique, un nom et une raison', () => {
    expect(new Set(layout.items.map((i) => i.uid)).size).toBe(layout.items.length);
    expect(layout.items.filter((i) => !i.why?.trim() || !i.label.trim()).map((i) => i.uid)).toEqual([]);
  });

  test('chaque pièce du plan est meublée', () => {
    const furnished = new Set(layout.items.map((i) => roomAt(plan, i.level, i.at)?.id));
    expect(plan.levels.flatMap((l) => l.rooms.map((r) => r.id)).filter((id) => !furnished.has(id))).toEqual([]);
  });

  test('un modèle imposé existe au catalogue', () => {
    expect(layout.items.filter((i) => i.model && !ctx.defs.has(i.model)).map((i) => `${i.uid} : ${i.model}`)).toEqual([]);
  });
});

describe.each(looks)('$name', (look) => {
  const all = bodiesOf(look);
  const byUid = new Map(all.map((b) => [b.uid, b]));
  const label = (uid: string) => uid;

  test('tous les meubles ont un modèle', () => {
    expect(missingItems(ctx, look.state)).toEqual([]);
  });

  test('aucun meuble ne touche un mur ou un autre, ni ne gêne une porte', () => {
    const flaws = all.flatMap((b) => issuesOf({ space: spaceOf(b.level), others: others(all, b) }, b, label).map((i) => `${b.uid} : ${i.message}`));
    expect(flaws).toEqual([]);
  });

  test('ce qui est au mur tient à un mur, hors des portes et des fenêtres', () => {
    const flaws = all.filter((b) => b.mount === 'wall').flatMap((b) => {
      const wall = wallBehind(b);
      return !wall ? [`${b.uid} : pas de mur derrière`] : wall.ok ? [] : [`${b.uid} : sur une ouverture ou au-delà du mur`];
    });
    expect(flaws).toEqual([]);
  });

  test('les objets accrochés ne se chevauchent pas, et rien de haut n’est devant', () => {
    const hung = all.filter((b) => b.mount === 'wall' || b.mount === 'ceiling');
    const flaws = hung.flatMap((b) =>
      others(all, b)
        .filter((o) => o.mount !== 'rug' && o.mount !== 'surface' && sameHeights(b, o) && (penetration(b.box, o.box)?.depth ?? 0) > TOLERANCE + 1e-6)
        .map((o) => `${b.uid} ↔ ${o.uid}`));
    expect(flaws).toEqual([]);
  });

  test('un objet à poser repose sur un meuble', () => {
    const flaws = all.filter((b) => b.mount === 'surface' && b.z0 > 0 && !supportOf(others(all, b), b)).map((b) => b.uid);
    const fallen = all.filter((b) => b.mount === 'surface' && b.z0 === 0 && ctx.origin.get(b.uid)?.z !== 0).map((b) => `${b.uid} : tombé par terre`);
    expect([...flaws, ...fallen]).toEqual([]);
  });

  test('un plafonnier est dans une pièce', () => {
    expect(all.filter((b) => b.mount === 'ceiling' && !roomAt(plan, b.level, [b.pose.x, b.pose.y])).map((b) => b.uid)).toEqual([]);
  });

  test.each(spaces.map((space) => [plan.levels[space.index].name, space] as const))('%s : on va partout à pied', (_, space) => {
    const here = all.filter((b) => b.level === space.index);
    const wide = reachable(space, here, ARRIVALS[space.index], COMFORT);
    const cutOff = space.rooms.filter((r) => !wide.some((p) => pointInPolygon(p, r.polygon))).map((r) => r.id);
    expect(cutOff).toEqual([]);
    const steps = reachable(space, here, ARRIVALS[space.index], PLAYER);
    const near = (b: Body) => steps.some(([x, y]) => penetration(b.box, { x, y, hw: ARM, hd: ARM, c: 1, s: 0, r: ARM * Math.SQRT2 }));
    // Un bureau s'utilise assis : l'atteindre, c'est atteindre son siège.
    const seated = ({ slot, pose, size: [w, , d] }: Body) => TABLES.has(slot)
      && here.some((s) => SEATS.has(s.slot) && near(s) && penetration(s.box, obb(pose.x, pose.y, w / 2 + SEAT_GAP, d / 2 + SEAT_GAP, pose.rot)));
    expect(here.filter((b) => b.mount === 'floor' && !BEHIND.has(b.slot) && !near(b) && !seated(b)).map((b) => `${b.uid} : hors d’atteinte`)).toEqual([]);
  });

  test('les places validées du séjour n’ont pas bougé', () => {
    const table = byUid.get('sejour_table')!, sofa = byUid.get('sejour_sofa')!;
    expect([table.pose.x, table.pose.y, sofa.pose.y]).toEqual([-3.4, -1.1, 1.95]);
    // Un canapé plus profond avance dans la pièce : c'est son dos qui ne bouge pas.
    expect(sofa.pose.x + sofa.size[2] / 2).toBeCloseTo(-1.63);
  });
});
