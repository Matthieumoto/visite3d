const FIELD = /^(INPUT|TEXTAREA|SELECT)$/;

/** Le clavier sert déjà à autre chose : on écrit dans un champ, ou une fenêtre est ouverte. Les raccourcis se taisent. */
export function isKeyboardTaken(target: EventTarget | null): boolean {
  if (document.querySelector('dialog[open]')) return true;
  return target instanceof HTMLElement && (target.isContentEditable || FIELD.test(target.tagName));
}
