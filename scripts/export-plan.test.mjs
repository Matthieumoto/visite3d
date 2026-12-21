import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, test } from 'vitest';
import { exportPlan } from './export-plan.mjs';

const plan = JSON.parse(readFileSync(resolve(import.meta.dirname, '../blender/plans/vm3562.json'), 'utf8'));

describe('exportPlan', () => {
  test('place chaque ouverture sur son mur, en coordonnées du plan', () => {
    const { levels } = exportPlan(plan);
    const doors = levels.flatMap((l) => l.walls.flatMap((w) => w.openings)).filter((o) => o.type === 'door');
    const byName = Object.fromEntries(doors.map((d) => [d.name, d]));
    expect(doors).toHaveLength(17);
    expect(byName.sejour).toMatchObject({ at: [-0.642, -2.07], width: 1.6, leaves: 2, glazed: true });
    expect(byName.entree.at[0]).toBeCloseTo(0.13);
  });

  test("donne l'axe des murs extérieurs, décalé de la moitié de l'épaisseur vers l'intérieur", () => {
    const { levels } = exportPlan(plan);
    const street = levels[0].walls.find((w) => w.name === 'ext_0');
    expect(street.exterior).toBe(true);
    expect(street.from[1]).toBeCloseTo(-4.15 + 0.2);
  });

  test("empile les niveaux : hauteur sous plafond + dalle", () => {
    const { levels } = exportPlan(plan);
    expect(levels.map((l) => l.z)).toEqual([0, 2.7]);
  });

  test('le plan publié est à jour avec la fiche', () => {
    const published = JSON.parse(readFileSync(resolve(import.meta.dirname, '../public/data/plans/vm3562.json'), 'utf8'));
    expect(published).toEqual(JSON.parse(JSON.stringify(exportPlan(plan))));
  });
});
