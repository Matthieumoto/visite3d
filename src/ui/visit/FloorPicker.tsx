/** La maison en miniature : on touche l'étage jusqu'où l'ouvrir. Le toit la referme. */

interface Props {
  /** Niveaux du bas vers le haut. */
  levels: readonly { index: number; name: string }[];
  /** Dernier étage montré ; null = maison entière. */
  focus: number | null;
  onPick: (index: number | null) => void;
}

const SHORT: Record<string, string> = { 'Rez-de-chaussée': 'Rez-de-ch.' };

export function FloorPicker({ levels, focus, onPick }: Props) {
  return (
    <div className="miniature" role="radiogroup" aria-label="Ouvrir la maison à cet étage">
      <button role="radio" aria-checked={focus === null} aria-label="Maison entière" className={`toit${focus === null ? '' : ' ouvert'}`} onClick={() => onPick(null)}>
        <svg viewBox="0 0 132 38" aria-hidden="true"><path d="M4 35 66 4l62 31Z" /></svg>
        <span>Toit</span>
      </button>
      {[...levels].reverse().map(({ index, name }) => (
        <button key={index} role="radio" aria-checked={focus === index} aria-label={`Ouvrir : ${name}`} className={`etage${focus !== null && index > focus ? ' ouvert' : ''}`} onClick={() => onPick(index)}>
          {SHORT[name] ?? name}
        </button>
      ))}
    </div>
  );
}
