/** Comment se promener : affiché en entrant dans la maison, jusqu'aux premiers pas. */
import { useEffect } from 'react';
import type { Walker } from './MiniMap';

/** Distance parcourue qui prouve qu'on a compris (m), et temps au bout duquel on n'insiste plus (ms). */
const LEARNT = 1.2;
const SHOWN = 30_000;
/** On regarde où en est le visiteur à ce rythme (ms). Un plus grand pas n'en est pas un : il s'est fait déposer ailleurs (m). */
const EVERY = 300;
const STRIDE = 1.2;

interface Props {
  touch: boolean;
  /** Où l'on est. Doit rester la même fonction d'un affichage à l'autre. */
  walker: () => Walker;
  /** Plus besoin de l'afficher. Même remarque. */
  onDone: () => void;
}

export function WalkHint({ touch, walker, onDone }: Props) {
  useEffect(() => {
    let walked = 0, [x, y] = walker().at;
    const end = window.setTimeout(onDone, SHOWN);
    const watch = window.setInterval(() => {
      const [nx, ny] = walker().at, step = Math.hypot(nx - x, ny - y);
      [x, y] = [nx, ny];
      if (step < STRIDE) walked += step;
      if (walked > LEARNT) onDone();
    }, EVERY);
    return () => {
      window.clearTimeout(end);
      window.clearInterval(watch);
    };
  }, [walker, onDone]);
  return (
    <p className="touches">
      {touch
        ? 'Le rond fait marcher. Glissez pour regarder, touchez une porte pour l’ouvrir.'
        : 'Z Q S D ou les flèches pour marcher. Glissez pour regarder, cliquez une porte pour l’ouvrir.'}
    </p>
  );
}
