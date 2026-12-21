/** Image qui en remplace une autre en fondu, une fois chargée : jamais de trou blanc entre les deux. */
import { useState } from 'react';

interface Props {
  src: string;
  alt: string;
  /** Image détourée : l'ancienne s'efface pendant que la nouvelle arrive. */
  cutout?: boolean;
  /** Première image de la page : à charger avant le reste. */
  first?: boolean;
}

export function Fade({ src, alt, cutout, first }: Props) {
  const [layers, setLayers] = useState([src]);
  const top = layers.length - 1;
  if (layers[top] !== src) setLayers([...layers.filter((l) => l !== src), src]);
  return (
    <div className={`fondu${cutout ? ' detoure' : ''}`}>
      {layers.map((l, i) => (
        <img
          key={l} src={l} alt={i === top ? alt : ''} decoding="async"
          loading={first ? 'eager' : 'lazy'} fetchPriority={first ? 'high' : undefined}
          className={i === 0 ? 'la' : undefined}
          onLoad={(e) => e.currentTarget.classList.add('la')}
          onTransitionEnd={() => { if (i === top && i > 0) setLayers([l]); }}
        />
      ))}
    </div>
  );
}
