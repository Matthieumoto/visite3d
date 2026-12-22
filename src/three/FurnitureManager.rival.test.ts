/** Plus de place libre dans la vraie maison meublée : le gestionnaire désigne le meuble à remplacer, et le nouveau prend sa place. */
import { describe, expect, test } from 'vitest';
import { roomAt } from '../layout/rooms';
import { setup } from './furniture/__fixtures__/setup';
import { NO_ROOM, type FurnitureManager } from './FurnitureManager';

async function house() {
  const made = setup();
  await made.manager.init();
  made.onChange.mockClear();
  return made;
}
const blocking = (manager: FurnitureManager, uid: string) => manager.issues(uid).filter((i) => i.blocking).map((i) => i.message);

describe('ajouter un meuble sans place libre', () => {
  test('un grand canapé : refusé, avec celui du séjour à remplacer, en une seule étape à annuler', async () => {
    const { manager, plan, onChange } = await house();
    const wish = { level: 0 }, old = manager.get('sejour_sofa')!.def.id;
    expect(await manager.add('canape_chesterfield', wish)).toBeNull();
    expect(manager.refusal).toBe(NO_ROOM);
    expect(manager.rival('canape_chesterfield', wish)).toBe('sejour_sofa');
    expect(onChange, 'demander ne change rien').not.toHaveBeenCalled();

    expect(await manager.replace('sejour_sofa', 'canape_chesterfield', 'bleu')).toBe(true);
    const { def, variant } = manager.get('sejour_sofa')!, { level, at } = manager.presentItems().find((i) => i.uid === 'sejour_sofa')!;
    expect([def.id, variant?.id]).toEqual(['canape_chesterfield', 'bleu']);
    expect(roomAt(plan, level, at)?.id).toBe('sejour');
    expect(blocking(manager, 'sejour_sofa')).toEqual([]);

    manager.undo();
    expect([manager.get('sejour_sofa')!.def.id, manager.canUndo]).toEqual([old, false]);
  });

  test('un deuxième évier : à la place du premier, mais pas d’un évier pareil', async () => {
    const { manager } = await house();
    expect(manager.get('cuisine_evier')!.def.id).toBe('evier_140');
    expect(await manager.add('evier_140', { level: 0 })).toBeNull();
    expect(manager.rival('evier_140', { level: 0 }), 'le remplacer par lui-même ne changerait rien').toBeNull();

    while (await manager.add('lisse_evier_120', { level: 0 }));   // jusqu'à ce que la cuisine soit pleine
    expect(manager.refusal).toBe(NO_ROOM);
    expect(manager.rival('lisse_evier_120', { level: 0 })).toBe('cuisine_evier');
    await manager.replace('cuisine_evier', 'lisse_evier_120');
    expect(manager.get('cuisine_evier')!.def.id).toBe('lisse_evier_120');
    expect(blocking(manager, 'cuisine_evier')).toEqual([]);
  });

  test('le canapé du séjour est déjà celui-là : rien à remplacer, sauf dans un autre coloris', async () => {
    const { manager } = await house();
    expect([manager.get('sejour_sofa')!.def.id, manager.get('sejour_sofa')!.variant?.id]).toEqual(['canape_3p_tissu', 'lin']);
    expect(await manager.add('canape_3p_tissu', { level: 0 })).toBeNull();
    expect(manager.rival('canape_3p_tissu', { level: 0 })).toBeNull();
    expect(manager.rival('canape_3p_tissu', { level: 0, variant: 'lin' })).toBeNull();
    expect(manager.rival('canape_3p_tissu', { level: 0, variant: 'sauge' })).toBe('sejour_sofa');
    await manager.replace('sejour_sofa', 'canape_3p_tissu', 'sauge');
    expect(manager.get('sejour_sofa')!.variant?.id).toBe('sauge');
  });

  test('rien à remplacer : une piscine, un modèle ou un étage inconnu', async () => {
    const { manager } = await house();
    expect(manager.rival('piscine_bois_500', { level: 0 })).toBeNull();
    expect(manager.rival('inconnu', { level: 0 })).toBeNull();
    expect(manager.rival('canape_3p_tissu', { level: 7 })).toBeNull();
  });
});

test('remplacer en demandant un coloris que le meuble n’a pas : son coloris habituel', async () => {
  const { manager } = await house();
  await manager.replace('sejour_sofa', 'canape_chesterfield', 'fuchsia');
  const { def, variant } = manager.get('sejour_sofa')!;
  expect(variant?.id).toBe(def.defaultVariant);
});
