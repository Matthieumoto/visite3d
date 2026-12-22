/**
 * Un aménagement composé sur le site devient l'aménagement d'origine d'une maison (public/data/layouts/<id>.json).
 * Utilisé par `npm run layout -- "<lien de partage>"`.
 */
import type { Layout, LayoutItem, LayoutStateV2 } from '../types';
import { finishesOf, resolveItems, type LayoutContext, type ResolvedItem } from './state';

/** Maison pas encore meublée : le visiteur part de pièces vides. */
export const emptyLayout = (property: string): Layout =>
  ({ version: 1, property, zone: 'Toute la maison', defaultStyle: '', items: [] });

const BY_VISITOR = 'Posé depuis le site.';

/** Nom lisible pour un meuble ajouté : `sofa_1`, `sofa_2`… sans reprendre un nom existant. */
function freeName(slot: string, used: ReadonlySet<string>): string {
  let n = 1;
  while (used.has(`${slot}_${n}`)) n += 1;
  return `${slot}_${n}`;
}

/** `picked` : modèle imposé ou choisi à la main. Les autres meubles continuent de suivre le style de la maison. */
function toItem({ uid, origin, item, def, level, at, rot, z, variant }: ResolvedItem, picked: boolean, used: ReadonlySet<string>): LayoutItem {
  return {
    uid: origin === 'added' ? freeName(item.slot, used) : uid,
    slot: item.slot, label: item.label,
    ...(picked ? { model: def.id } : {}), ...(variant ? { variant: variant.id } : {}),
    level, at: [at[0], at[1]], rot, ...(z === undefined ? {} : { z }),
    ...(item.fixed ? { fixed: true } : {}),
    why: item.why ?? BY_VISITOR,
  };
}

/** Ce que le visiteur voit, meuble par meuble : modèles, places, couleurs, peintures et sols. */
export function publishedLayout(ctx: LayoutContext, state: LayoutStateV2): Layout {
  const used = new Set(ctx.layout.items.map((i) => i.uid));
  const items = resolveItems(ctx, state).filter((r) => !r.hidden).map((resolved) => {
    const item = toItem(resolved, !!(resolved.item.model ?? state.overrides[resolved.uid]?.model), used);
    used.add(item.uid);
    return item;
  });
  return { ...ctx.layout, defaultStyle: state.style, items, finishes: finishesOf(ctx, state) };
}
