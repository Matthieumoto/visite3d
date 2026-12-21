/** Fond peint : quand la couleur change, un rouleau la passe bande par bande par-dessus l'ancienne. */
import { useEffect, useRef, useState, type CSSProperties } from 'react';

const LANES = 7;

export function Paint({ color }: { color: string }) {
  const [base, setBase] = useState(color);
  const wall = useRef<HTMLDivElement>(null);

  // La dernière bande posée devient le fond. Sans animation (réglage du système), le navigateur l'annonce tout de suite.
  useEffect(() => {
    if (color === base) return;
    const last = wall.current?.lastElementChild;
    if (!last) return;
    const done = () => setBase(color);
    last.addEventListener('animationend', done);
    return () => last.removeEventListener('animationend', done);
  }, [color, base]);

  return (
    <div className="peinture" ref={wall} style={{ backgroundColor: base }} aria-hidden>
      {color !== base && Array.from({ length: LANES }, (_, i) => (
        <i key={`${color}${i}`} style={{ '--bande': i, backgroundColor: color } as CSSProperties} />
      ))}
    </div>
  );
}
