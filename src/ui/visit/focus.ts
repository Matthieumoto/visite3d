/** Où va le clavier quand un volet s'ouvre ou se ferme, ou quand le bouton qu'on vient d'actionner disparaît. */

const reach = (selector: string, preventScroll = true): void => document.querySelector<HTMLElement>(selector)?.focus({ preventScroll });

/** Donne le clavier à cet élément une fois l'affichage à jour. `follow` : fait défiler jusqu'à lui s'il est hors de vue. */
export function focusSoon(selector: string, { follow = false }: { follow?: boolean } = {}): void {
  requestAnimationFrame(() => reach(selector, !follow));
}

/** L'élément actionné a disparu : le clavier va au volet ouvert, sinon à la maison, plutôt qu'en haut de la page. */
export function catchFocus(): void {
  requestAnimationFrame(() => {
    if (document.activeElement === document.body) reach(document.querySelector('.volet') ? '.volet h2' : '.scene');
  });
}
