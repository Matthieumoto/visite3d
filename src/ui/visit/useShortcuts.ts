/** Raccourcis clavier de l'aménagement. Rien ne se passe pendant qu'on écrit dans un champ. */
import { useEffect, useRef } from 'react';

export interface Shortcuts {
  undo: () => void;
  redo: () => void;
  /** Absents quand aucun meuble n'est choisi. */
  remove?: () => void;
  duplicate?: () => void;
  rotate?: (degrees: number) => void;
  /** Échap : ne plus choisir le meuble. Pendant la visite à pied, c'est la marche qui s'en occupe (WalkKeys). */
  close?: () => void;
}

/** Un quart de tour ; avec Majuscule, un cran de 15°. */
const TURN = { full: 90, fine: 15 };

const isTyping = (target: EventTarget | null) =>
  target instanceof HTMLElement && (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName));

export function useShortcuts(shortcuts: Shortcuts): void {
  const latest = useRef(shortcuts);
  useEffect(() => { latest.current = shortcuts; });

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (isTyping(e.target)) return;
      const { undo, redo, remove, duplicate, rotate, close } = latest.current;
      const key = e.key.toLowerCase();
      const act = (run: (() => void) | undefined) => {
        if (!run) return;
        e.preventDefault();
        run();
      };
      if (e.metaKey || e.ctrlKey) {
        if (key === 'z') act(e.shiftKey ? redo : undo);
        else if (key === 'y') act(redo);
        else if (key === 'd') act(duplicate);
        return;
      }
      if (key === 'escape') act(close);
      else if (key === 'delete' || key === 'backspace') act(remove);
      else if (key === 'r') act(rotate && (() => rotate(e.shiftKey ? TURN.fine : TURN.full)));
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);
}
