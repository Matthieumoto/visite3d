/** Comment se promener, affiché quelques secondes en entrant dans la maison. */
import { useEffect, useState } from 'react';

/** Le temps de lire et d'essayer (ms). */
const SHOWN = 8000;

export function WalkHint({ touch }: { touch: boolean }) {
  const [shown, setShown] = useState(true);
  useEffect(() => {
    const timer = window.setTimeout(() => setShown(false), SHOWN);
    return () => window.clearTimeout(timer);
  }, []);
  if (!shown) return null;
  return (
    <p className="touches">
      {touch
        ? 'Le rond fait marcher. Glissez pour regarder, touchez une porte pour l’ouvrir.'
        : 'Z Q S D ou les flèches pour marcher. Glissez pour regarder, cliquez une porte pour l’ouvrir.'}
    </p>
  );
}
