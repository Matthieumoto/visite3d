/** Ambiances : toute la maison change d'un coup, puis chaque couleur reste modifiable. */
import type { FurnitureStyle, Preset } from '../../types';
import { Icon } from '../icons';

const IMAGES = `${import.meta.env.BASE_URL}ambiances/`;

interface Props {
  presets: readonly Preset[];
  /** Ambiance posée ; null = couleurs actuelles de la maison. */
  current: string | null;
  onPick: (id: string | null) => void;
  styles: readonly FurnitureStyle[];
  style: string;
  onStyle: (id: string) => void;
}

export function AmbianceTab({ presets, current, onPick, styles, style, onStyle }: Props) {
  return (
    <div className="ambiances">
      <p className="discret">Une ambiance change les murs, les sols, les meubles et les tissus. Ensuite, touchez un mur ou un meuble pour changer sa couleur.</p>
      <button className="ambiance origine" aria-pressed={current === null} onClick={() => onPick(null)}>
        <Icon name="home" />
        <span><b>Comme aujourd’hui</b><small>Les murs et les sols de l’annonce</small></span>
      </button>
      {presets.map((p) => (
        <button key={p.id} className="ambiance" aria-pressed={p.id === current} onClick={() => onPick(p.id)}>
          <img src={`${IMAGES}${p.id}.webp`} alt="" loading="lazy" width="640" height="400" />
          <span className="teintes">{p.swatch.map((c) => <i key={c} style={{ background: c }} />)}</span>
          <span><b>{p.name}</b><small>{p.tagline}</small></span>
        </button>
      ))}

      <h3>Style des meubles seulement</h3>
      <div className="styles">
        {styles.map((s) => (
          <button key={s.id} aria-pressed={s.id === style} onClick={() => onStyle(s.id)}>
            <span className="teintes">{s.swatch.map((c) => <i key={c} style={{ background: c }} />)}</span>
            <b>{s.name}</b>
          </button>
        ))}
      </div>
    </div>
  );
}
