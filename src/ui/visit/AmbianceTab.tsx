/** Ambiances : toute la maison change d'un coup, puis chaque couleur reste modifiable. */
import type { Ambiance, FurnitureStyle } from '../../types';

const IMAGES = `${import.meta.env.BASE_URL}ambiances/`;
/** Image de la maison telle qu'elle est. */
const ORIGINAL = 'origine';

interface Props {
  ambiances: readonly Ambiance[];
  /** Ambiance posée ; null = la maison telle qu'elle est. */
  current: string | null;
  onPick: (id: string | null) => void;
  styles: readonly FurnitureStyle[];
  style: string;
  onStyle: (id: string) => void;
}

interface TileProps {
  image: string;
  name: string;
  tagline: string;
  swatch?: readonly string[];
  chosen: boolean;
  onPick: () => void;
}

function Tile({ image, name, tagline, swatch = [], chosen, onPick }: TileProps) {
  return (
    <button className="ambiance" aria-pressed={chosen} onClick={onPick}>
      <img src={`${IMAGES}${image}.webp`} alt="" loading="lazy" width="640" height="400" />
      {swatch.length > 0 && <span className="teintes">{swatch.map((c) => <i key={c} style={{ background: c }} />)}</span>}
      <span><b>{name}</b><small>{tagline}</small></span>
    </button>
  );
}

export function AmbianceTab({ ambiances, current, onPick, styles, style, onStyle }: Props) {
  return (
    <div className="ambiances">
      <p className="discret">Murs, sols, meubles et tissus changent ensemble. Ensuite, touchez un mur ou un meuble&nbsp;: chaque couleur se règle encore.</p>
      <Tile image={ORIGINAL} name="La maison telle qu’elle est" tagline="Les murs et les sols de l’annonce" chosen={current === null} onPick={() => onPick(null)} />
      {ambiances.map((a) => <Tile key={a.id} image={a.id} name={a.name} tagline={a.tagline} swatch={a.swatch} chosen={a.id === current} onPick={() => onPick(a.id)} />)}

      <h3>Changer seulement les meubles</h3>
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
