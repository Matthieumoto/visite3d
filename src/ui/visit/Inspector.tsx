/** Fiche du meuble choisi : sa couleur, et les autres modèles qui tiennent à la même place. */
import type { FurnitureDef } from '../../types';
import { Icon } from '../icons';
import { FurnitureTile, sizeOf } from './Catalogue';
import { ColorPicker, type Tint } from './ColorPicker';

interface Props {
  def: FurnitureDef;
  /** Teinte affichée ; null si le modèle ne se teinte pas. */
  color: string | null;
  strips: readonly { id: string; name: string; colors: readonly Tint[] }[];
  alternatives: readonly FurnitureDef[];
  onColor: (hex: string) => void;
  onReplace: (def: FurnitureDef) => void;
  /** Absent si le meuble est comme au départ, ou ajouté par le visiteur. */
  onReset?: () => void;
  onBack: () => void;
}

export function Inspector({ def, color, strips, alternatives, onColor, onReplace, onReset, onBack }: Props) {
  const own = def.variants.length > 1 ? [{ id: 'modele', name: 'Coloris du modèle', colors: def.variants.map((v) => ({ name: v.name, hex: v.color })) }] : [];
  return (
    <div className="fiche">
      <button className="retour" onClick={onBack}><Icon name="left" size={18} />Tous les meubles</button>
      <h3 className="nom">{def.name}</h3>
      <p className="discret">
        {sizeOf(def)} au sol, {Math.round(def.dimensions[1] * 100)} cm de haut
        {def.refUrl && <> · cotes d’après <a href={def.refUrl} target="_blank" rel="noopener noreferrer">{def.refName}</a></>}
      </p>
      {def.affiliateUrl && (
        <p><a className="btn encre" href={def.affiliateUrl} target="_blank" rel="sponsored noopener noreferrer">Voir le produit</a> <small className="discret">Lien partenaire</small></p>
      )}

      {color && (
        <section>
          <h3>Couleur</h3>
          <ColorPicker strips={[...own, ...strips]} value={color} onPick={onColor} />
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
