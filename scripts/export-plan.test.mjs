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

  test('donne la parcelle : pelouse, terrasse, allées et marche devant chaque porte extérieure', () => {
    const { yard } = exportPlan(plan);
    expect(yard.rect).toEqual(plan.site.rect);
    expect(yard.ground).toBe(-0.15);
    const named = Object.fromEntries(yard.areas.map((a) => [a.name, a]));
    expect(named.terrasse.top).toBe(-0.03);
    expect(named.allee_garage.slope).toHaveLength(4);
    expect(named.marche_entree.top).toBe(-0.025);
    // Dehors, juste devant la porte d'entrée (façade sud, à y = -4,15).
    const ys = named.marche_entree.polygon.map((p) => p[1]);
    expect(Math.max(...ys)).toBeCloseTo(-4.163);
    expect(Math.min(...ys)).toBeCloseTo(-5.113);
    // Les portes qui donnent sur la terrasse n'ont pas de marche.
    expect(named.marche_sejour_jardin).toBeUndefined();
  });

  test('une fiche sans parcelle n’en invente pas', () => {
    expect(exportPlan({ ...plan, site: undefined })).not.toHaveProperty('yard');
  });

  test('le plan publié est à jour avec la fiche', () => {
    const published = JSON.parse(readFileSync(resolve(import.meta.dirname, '../public/data/plans/vm3562.json'), 'utf8'));
    expect(published).toEqual(JSON.parse(JSON.stringify(exportPlan(plan))));
  });
});
