/** Comment on fait : un même étage vu de dessus, dessiné à gauche, bâti au milieu, habité à droite. */
import { useEffect, useState } from 'react';
import { loadPlan } from '../../data';
import type { PlanLevel } from '../../types';
import { PlanDrawing, planBox } from './PlanDrawing';

const IMAGES = `${import.meta.env.BASE_URL}accueil/`;
/** Étage montré : les chambres. */
const LEVEL = 1;

export function Making({ propertyId }: { propertyId: string }) {
  const [level, setLevel] = useState<PlanLevel | null>(null);
  useEffect(() => {
    loadPlan(propertyId).then((p) => setLevel(p?.levels.find((l) => l.index === LEVEL) ?? null))
      .catch((e: unknown) => console.warn('Plan indisponible.', e));
  }, [propertyId]);
  if (!level) return null;
  const [, , width, height] = planBox(level);
  return (
    <section className="fabrique">
      <h2>Du plan papier à la chambre faite.</h2>
      <div className="etapes" style={{ aspectRatio: `${width} / ${height}` }}>
        <PlanDrawing level={level} label="L’étage, dessiné" />
        <img className="bati" src={`${IMAGES}dessus-vide.webp`} alt="Le même étage, monté en 3D et vide" loading="lazy" decoding="async" />
        <img className="habite" src={`${IMAGES}dessus-meuble.webp`} alt="Le même étage, meublé" loading="lazy" decoding="async" />
      </div>
      <ol>
        <li><strong>On redessine le plan.</strong> Chaque mur, chaque porte, chaque marche, avec ses cotes.</li>
        <li><strong>On monte la maison.</strong> Les volumes, les matières, et le soleil à sa vraie place, à l’heure que vous choisissez.</li>
        <li><strong>On la meuble.</strong> Pièce par pièce, comme si on y habitait.</li>
      </ol>
    </section>
  );
}
