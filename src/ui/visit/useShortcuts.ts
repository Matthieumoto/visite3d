/** Raccourcis clavier de l'aménagement. Rien ne se passe pendant qu'on écrit dans un champ, ou qu'un dialogue est ouvert. */
import { useEffect, useRef } from 'react';
import { arrowOf, STEP, type Direction } from './nudge';

export interface Shortcuts {
  undo: () => void;
  redo: () => void;
  /** Absents quand aucun meuble n'est choisi. */
  remove?: () => void;
  duplicate?: () => void;
  rotate?: (degrees: number) => void;
  /** Flèches, avec un meuble choisi : le pousse de `size` mètres. */
  push?: (direction: Direction, size: number) => void;
  /** Flèches, sans meuble choisi : tourne autour de la maison. Absent pendant la visite à pied (WalkKeys). */
  look?: (direction: Direction) => void;
  zoom?: (factor: number) => void;
  /** Échap : ne plus choisir le meuble, ou fermer le volet. À pied, c'est la marche qui s'en occupe (WalkKeys). */
  close?: () => void;
}

/** Un quart de tour ; avec Majuscule, un cran de 15°. */
const TURN = { full: 90, fine: 15 };
/** Un appui sur + rapproche d'autant. */
const CLOSER = 0.85;
/** Là, les flèches servent à parcourir le volet ou un choix. */
const OWN_ARROWS = '.outils, [role="radiogroup"], a, details';

/** Le clavier sert à autre chose : un champ, un dialogue ouvert. */
const isTaken = (target: EventTarget | null) =>
  target instanceof HTMLElement && (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName) || !!target.closest('dialog'));

export function useShortcuts(shortcuts: Shortcuts): void {
  const latest = useRef(shortcuts);
  useEffect(() => { latest.current = shortcuts; });

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.defaultPrevented || isTaken(e.target)) return;
      const { undo, redo, remove, duplicate, rotate, push, look, zoom, close } = latest.current;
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
      const arrow = arrowOf(e.key);
      if (arrow) {
        if (e.altKey || (e.target instanceof Element && e.target.closest(OWN_ARROWS))) return;
        act(push ? () => push(arrow, e.shiftKey ? STEP.fine : STEP.full) : look && (() => look(arrow)));
      } else if (key === '+' || key === '=') act(zoom && (() => zoom(CLOSER)));
      else if (key === '-') act(zoom && (() => zoom(1 / CLOSER)));
      else if (key === 'escape') act(close);
      else if (key === 'delete' || key === 'backspace') act(remove);
      else if (key === 'r') act(rotate && (() => rotate(e.shiftKey ? TURN.fine : TURN.full)));
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);
}
