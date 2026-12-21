/** Choix d'une teinte : le nuancier d'abord, puis n'importe quelle couleur. */
import { useEffect, useRef, useState } from 'react';
import { inkOn, nearestName, parseHex } from '../color';
import { Icon } from '../icons';

export interface Tint {
  name: string;
  hex: string;
}

interface Props {
  /** Bandes du nuancier, une par famille de teintes. */
  strips: readonly { id: string; name: string; colors: readonly Tint[] }[];
  value: string;
  /** Appelé à chaque changement, y compris pendant que l'on fait glisser le curseur du sélecteur. */
  onPick: (hex: string) => void;
}

export function ColorPicker({ strips, value, onPick }: Props) {
  const all = strips.flatMap((s) => s.colors);
  const current = value.toLowerCase();
  return (
    <div className="nuancier">
      {strips.map((strip) => (
        <div key={strip.id} className="bande" role="group" aria-label={strip.name}>
          {strip.colors.map((c) => {
            const on = c.hex.toLowerCase() === current;
            return (
              <button key={c.hex} style={{ background: c.hex, color: inkOn(c.hex) }} aria-pressed={on} title={c.name} aria-label={c.name} onClick={() => onPick(c.hex)}>
                {on && <Icon name="check" size={18} />}
              </button>
            );
          })}
        </div>
      ))}
      <FreeColor value={current} name={nearestName(current, all)} onPick={onPick} />
    </div>
  );
}

function FreeColor({ value, name, onPick }: { value: string; name: string | null; onPick: (hex: string) => void }) {
  const [text, setText] = useState(value);
  const typing = useRef(false);
  useEffect(() => { if (!typing.current) setText(value); }, [value]);

  const read = (raw: string) => {
    setText(raw);
    const hex = parseHex(raw);
    if (hex) onPick(hex);
  };
  const wrong = text !== '' && !parseHex(text);
  return (
    <div className="couleur-libre">
      <label className="pastille" style={{ background: value }}>
        <span className="sr-only">Choisir une autre couleur</span>
        <input type="color" value={value} onChange={(e) => onPick(e.target.value)} />
      </label>
      <label className="champ">
        <span className="sr-only">Code de la couleur</span>
        <input
          value={text} spellCheck={false} maxLength={7} aria-invalid={wrong}
          onFocus={() => { typing.current = true; }}
          onBlur={() => { typing.current = false; setText(value); }}
          onChange={(e) => read(e.target.value)}
        />
      </label>
      <span className="discret">{wrong ? 'Code à 6 chiffres, ex. #a9b89e' : name ?? 'Couleur libre'}</span>
    </div>
  );
}
