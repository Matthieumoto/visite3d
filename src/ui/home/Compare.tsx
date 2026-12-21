/** La même pièce, vide puis meublée : on tire la limite entre les deux. */
import { useState, type CSSProperties, type PointerEvent } from 'react';
import { Icon } from '../icons';

const IMAGES = `${import.meta.env.BASE_URL}accueil/`;

export function Compare() {
  const [cut, setCut] = useState(56);
  const follow = (e: PointerEvent<HTMLElement>) => {
    const { left, width } = e.currentTarget.getBoundingClientRect();
    setCut(Math.min(100, Math.max(0, ((e.clientX - left) / width) * 100)));
  };
  return (
    <section
      className="compare" style={{ '--coupe': `${cut}%` } as CSSProperties}
      onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); follow(e); }}
      onPointerMove={(e) => { if (e.currentTarget.hasPointerCapture(e.pointerId)) follow(e); }}
    >
      <img src={`${IMAGES}sejour-meuble.webp`} alt="Le séjour meublé : canapé, tapis, table basse, plantes et lampes" loading="lazy" decoding="async" draggable={false} />
      <img className="vide" src={`${IMAGES}sejour-vide.webp`} alt="Le même séjour, vide" loading="lazy" decoding="async" draggable={false} />
      <h2><span>Vide, on hésite.</span> <span>Meublée, on s’y voit.</span></h2>
      <input type="range" min={0} max={100} value={Math.round(cut)} onChange={(e) => setCut(Number(e.target.value))} aria-label="Limite entre la pièce vide et la pièce meublée" />
      <div className="limite" aria-hidden><i><Icon name="swap" size={26} /></i></div>
    </section>
  );
}
