/** « Choisissez une pièce » : le plan à gauche, ce qu'on voit en y entrant à droite. */
import { useEffect, useState } from 'react';
import { loadPlan } from '../../data';
import { href } from '../../router';
import type { PlanData, Property } from '../../types';
import { Choice } from '../controls';
import { Icon } from '../icons';
import { Fade } from './Fade';
import { PlanDrawing } from './PlanDrawing';

const IMAGES = `${import.meta.env.BASE_URL}accueil/`;
const START = 'sejour';
const area = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 1 });

export function RoomTour({ property }: { property: Property }) {
  const [plan, setPlan] = useState<PlanData | null>(null);
  const [room, setRoom] = useState(START);

  useEffect(() => {
    loadPlan(property.id).then(setPlan).catch((e: unknown) => console.warn('Plan indisponible.', e));
  }, [property.id]);

  const levels = property.levels ?? [];
  const current = levels.flatMap((l) => l.rooms).find((r) => r.id === room);
  const level = plan?.levels.find((l) => l.rooms.some((r) => r.id === room));
  return (
    <section className="visite-plan">
      <div className="plans">
        <h2>Choisissez une pièce, vous y êtes.</h2>
        {plan && level && (
          <>
            <Choice
              label="Étage" value={String(level.index)}
              options={plan.levels.map((l) => ({ value: String(l.index), label: l.name }))}
              onChange={(v) => setRoom(plan.levels.find((l) => String(l.index) === v)!.rooms[0]!.id)}
            />
            <PlanDrawing level={level} label={`Plan : ${level.name}`} current={room} onRoom={(r) => setRoom(r.id)} names />
          </>
        )}
      </div>
      <figure className="vue">
        <Fade src={`${IMAGES}piece-${room}.webp`} alt={current ? `${current.name}, vue depuis l’entrée de la pièce` : ''} />
        {current && (
          <figcaption aria-live="polite">
            <strong>{current.name}</strong> {area.format(current.area)} m²
            <a className="btn encre" href={href.visit(property.id, { piece: room })}>Y entrer<Icon name="arrow" /></a>
          </figcaption>
        )}
      </figure>
    </section>
  );
}
