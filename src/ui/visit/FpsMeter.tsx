/** Images par seconde (moyenne sur 1 s), avec `?fps` dans l'adresse : pour mesurer sur un vrai téléphone. */
import { useEffect, useState } from 'react';

export function FpsMeter() {
  const [fps, setFps] = useState(0);
  useEffect(() => {
    let raf = 0, frames = 0, since = performance.now();
    const tick = (now: number) => {
      frames++;
      if (now - since >= 1000) {
        setFps(Math.round((frames * 1000) / (now - since)));
        frames = 0;
        since = now;
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);
  return <div className="mesure" aria-hidden>{fps} img/s</div>;
}
