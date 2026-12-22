/** Pousser le meuble choisi par petits pas : plus précis que le doigt, et possible sans glisser. */
import { Icon, type IconName } from '../icons';
import { STEP, type Direction } from './nudge';

const PUSHES: readonly { to: Direction; icon: IconName; label: string }[] = [
  { to: 'left', icon: 'left', label: 'Pousser vers la gauche' },
  { to: 'up', icon: 'up', label: 'Pousser vers le fond' },
  { to: 'down', icon: 'down', label: 'Ramener vers soi' },
  { to: 'right', icon: 'right', label: 'Pousser vers la droite' },
];

export function MovePad({ onPush }: { onPush: (direction: Direction) => void }) {
  return (
    <div className="deplacer" role="group" aria-label="Déplacer">
      <div>
        <h3>Déplacer</h3>
        <small className="discret">{STEP.full * 100} cm par appui</small>
      </div>
      <div className="fleches">
        {PUSHES.map(({ to, icon, label }) => <button key={to} className="rond" onClick={() => onPush(to)} aria-label={label} title={label}><Icon name={icon} /></button>)}
      </div>
    </div>
  );
}
