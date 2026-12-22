/** Lumière : un moment de la journée en un geste, puis l'heure et la saison exactes. Le soleil suit la vraie orientation. */
import type { LampMode } from '../../three/render/lighting';
import { Choice } from '../controls';
import { Icon, type IconName } from '../icons';
import { HOURS, SEASONS, momentOf, type DayPart, type Moment } from './moment';

/** L'accueil s'éclaire avec les mêmes saisons (`home/Stage.tsx`). */
export { SEASONS, dateOf } from './moment';

const PARTS: readonly { id: DayPart; label: string; icon: IconName }[] = [
  { id: 'matin', label: 'Matin', icon: 'sunrise' },
  { id: 'midi', label: 'Midi', icon: 'sun' },
  { id: 'fin', label: 'Fin de journée', icon: 'sunset' },
  { id: 'soir', label: 'Soir', icon: 'moon' },
];

const COMPASS = ['au nord', 'au nord-est', 'à l’est', 'au sud-est', 'au sud', 'au sud-ouest', 'à l’ouest', 'au nord-ouest'];
const clock = (hour: number) => `${Math.floor(hour)} h ${String(Math.round((hour % 1) * 60)).padStart(2, '0')}`;

interface Props {
  value: Moment;
  onChange: (m: Moment) => void;
  sun: { altitude: number; azimuth: number } | null;
  note?: string;
  lamps: LampMode;
  onLamps: (mode: LampMode) => void;
}

export function LightTab({ value, onChange, sun, note, lamps, onLamps }: Props) {
  const { hours } = SEASONS[value.season]!;
  /** Change de saison en gardant le même moment de la journée. */
  const setSeason = (season: number) => {
    const part = PARTS.find((p) => hours[p.id] === value.hour);
    onChange(part ? momentOf(season, part.id) : { season, hour: value.hour });
  };
  return (
    <div className="lumiere">
      <div className="moments" role="radiogroup" aria-label="Moment de la journée">
        {PARTS.map((p) => (
          <button key={p.id} role="radio" aria-checked={hours[p.id] === value.hour} className={p.id} onClick={() => onChange(momentOf(value.season, p.id))}>
            <Icon name={p.icon} size={26} />
            {p.label}
          </button>
        ))}
      </div>

      <label className="heure">
        <span>Heure <b>{clock(value.hour)}</b></span>
        <input type="range" min={HOURS.min} max={HOURS.max} step={HOURS.step} value={value.hour} onChange={(e) => onChange({ ...value, hour: Number(e.target.value) })} />
      </label>

      <h3>Saison</h3>
      <Choice label="Saison" value={String(value.season)} options={SEASONS.map((s, i) => ({ value: String(i), label: s.label }))} onChange={(v) => setSeason(Number(v))} />

      <h3>Lampes</h3>
      <Choice label="Lampes" value={lamps} options={[{ value: 'auto', label: 'Le soir' }, { value: 'on', label: 'Allumées' }, { value: 'off', label: 'Éteintes' }]} onChange={onLamps} />

      <p className="discret">
        {sun && (sun.altitude <= 0 ? 'Le soleil est couché.' : `Soleil ${COMPASS[Math.round(sun.azimuth / 45) % 8]}, à ${Math.round(sun.altitude)}° de hauteur.`)}
        {note ? ` ${note}` : ''}
      </p>
    </div>
  );
}
