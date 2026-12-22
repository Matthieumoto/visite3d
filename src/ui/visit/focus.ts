/** Où va le clavier quand un volet s'ouvre ou se ferme, ou quand le bouton qu'on vient d'actionner disparaît. */

const reach = (selector: string): void => document.querySelector<HTMLElement>(selector)?.focus({ preventScroll: true });

/** Donne le clavier à cet élément une fois l'affichage à jour. */
export function focusSoon(selector: string): void {
  requestAnimationFrame(() => reach(selector));
}

/** L'élément actionné a disparu : le clavier va au volet ouvert, sinon à la maison, plutôt qu'en haut de la page. */
export function catchFocus(): void {
  requestAnimationFrame(() => {
    if (document.activeElement === document.body) reach(document.querySelector('.volet') ? '.volet h2' : '.scene');
  });
}
