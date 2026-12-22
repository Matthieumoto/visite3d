/** Fiche du meuble choisi : sa couleur, et les autres modèles qui tiennent à la même place. */
import type { FurnitureDef } from '../../types';
import { Icon } from '../icons';
import { FurnitureTile, sizeOf } from './Catalogue';
import { ColorPicker, type PickColor, type Strip } from './ColorPicker';
import { MovePad } from './MovePad';
import type { Direction } from './nudge';

interface Props {
  def: FurnitureDef;
  /** Teinte affichée ; null si le modèle ne se teinte pas. */
  color: string | null;
  strips: readonly Strip[];
  alternatives: readonly FurnitureDef[];
  /** Ce qui gêne à cet endroit : passage étroit, porte bloquée… */
  notes: readonly string[];
  onColor: PickColor;
  onPush: (direction: Direction) => void;
  onReplace: (def: FurnitureDef) => void;
  /** Absent si le meuble est comme au départ, ou ajouté par le visiteur. */
  onReset?: () => void;
  onBack: () => void;
}

export function Inspector({ def, color, strips, alternatives, notes, onColor, onPush, onReplace, onReset, onBack }: Props) {
  const own = def.variants.length > 1 ? [{ id: 'modele', name: 'Coloris du modèle', colors: def.variants.map((v) => ({ name: v.name, hex: v.color })) }] : [];
  return (
    <div className="fiche">
      <button className="retour" onClick={onBack}><Icon name="left" size={18} />Tous les meubles</button>
      <h3 className="nom" tabIndex={-1}>{def.name}</h3>
      <p className="discret">
        {sizeOf(def)} au sol, {Math.round(def.dimensions[1] * 100)} cm de haut
      </p>
      {notes.length > 0 && <ul className="remarques">{notes.map((n) => <li key={n}><Icon name="info" size={20} />{n}</li>)}</ul>}
      {def.affiliateUrl && (
        <p><a className="btn encre" href={def.affiliateUrl} target="_blank" rel="sponsored noopener noreferrer">Voir le produit</a> <small className="discret">Lien partenaire</small></p>
      )}

      <MovePad onPush={onPush} />
      {color && (
        <section>
          <h3>Couleur</h3>
          <ColorPicker strips={def.tint ? [...own, ...strips] : own} free={!!def.tint} value={color} onPick={onColor} />
        </section>
      )}
      {alternatives.length > 1 && (
        <section>
          <h3>Remplacer par</h3>
          <div className="tuiles">{alternatives.map((d) => <FurnitureTile key={d.id} def={d} selected={d.id === def.id} onPick={() => onReplace(d)} />)}</div>
        </section>
      )}
      {onReset && <div className="pied-volet"><button className="btn ligne" onClick={onReset}><Icon name="reset" size={20} />Comme au départ</button></div>}
    </div>
  );
}
