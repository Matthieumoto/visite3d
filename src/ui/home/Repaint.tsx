/** Une chambre, toutes les ambiances : la page prend la couleur des murs. */
import { useState, type CSSProperties } from 'react';
import type { Ambiance } from '../../types';
import { inkOn } from '../color';
import { Fade } from './Fade';
import { Paint } from './Paint';

const IMAGES = `${import.meta.env.BASE_URL}accueil/`;

/** Couleur des murs de la chambre photographiée : la première chambre de la maison. */
export function wallOf({ rooms, swatch }: Ambiance): string {
  const finish = [rooms.chambre ?? rooms.autre ?? []].flat()[0];
  return finish?.wall?.color ?? swatch[0] ?? '#ffffff';
}

export function Repaint({ ambiances }: { ambiances: readonly Ambiance[] }) {
  const [current, setCurrent] = useState(ambiances[0]);
  if (!current) return null;
  const wall = wallOf(current);
  return (
    <section className="repeindre" style={{ '--sur': inkOn(wall) } as CSSProperties}>
      <Paint color={wall} />
      <div className="choix-ambiance">
        <h2>Chaque pièce a sa couleur.</h2>
        <p>Partez d’une ambiance toute faite, puis changez ce que vous voulez&nbsp;: un mur, un sol, une porte, un rideau.</p>
        <div role="radiogroup" aria-label="Ambiance de la chambre">
          {ambiances.map((a) => (
            <button key={a.id} role="radio" aria-checked={a.id === current.id} onClick={() => setCurrent(a)}>
              {a.name}
              <span aria-hidden>{a.swatch.map((c) => <i key={c} style={{ backgroundColor: c }} />)}</span>
            </button>
          ))}
        </div>
      </div>
      <Fade src={`${IMAGES}ambiance-${current.id}.webp`} alt={`La même chambre, ambiance ${current.name}`} />
    </section>
  );
}
