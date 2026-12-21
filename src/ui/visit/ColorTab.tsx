/** Couleurs et matières : une pièce, toute la maison ou l'extérieur. */
import type { MaterialDef } from '../../types';
import { Choice } from '../controls';
import { Icon } from '../icons';
import { ColorPicker, type Tint } from './ColorPicker';
import { MaterialGrid, swatchStyle } from './MaterialGrid';

export interface SurfaceValue {
  materialId: string | null;
  color: string;
}

export interface PlaceGroup {
  name: string;
  places: readonly { id: string; name: string }[];
}

interface Props {
  groups: readonly PlaceGroup[];
  place: string;
  onPlace: (id: string) => void;
  /** Murs ou sol d'une pièce ; null pour une partie extérieure, qui n'a qu'une surface. */
  side: 'wall' | 'floor' | null;
  onSide: (side: 'wall' | 'floor') => void;
  /** Vide quand on ne choisit qu'une couleur (volets, porte d'entrée). */
  materials: readonly MaterialDef[];
  value: SurfaceValue;
  strips: readonly { id: string; name: string; colors: readonly Tint[] }[];
  onChange: (value: SurfaceValue) => void;
  /** Applique le choix à toutes les pièces ; absent quand cela n'a pas de sens. */
  onEverywhere?: () => void;
  /** Rend l'aspect de départ ; absent si rien n'a changé. */
  onReset?: () => void;
}

export function ColorTab({ groups, place, onPlace, side, onSide, materials, value, strips, onChange, onEverywhere, onReset }: Props) {
  const material = materials.find((m) => m.id === value.materialId) ?? null;
  const tintable = !material?.fixedColor;
  return (
    <div className="couleurs">
      <div className="cible">
        <i style={material ? swatchStyle(material, value.color) : { backgroundColor: value.color }} />
        <label>
          <span className="sr-only">Que voulez-vous peindre ?</span>
          <select className="liste" value={place} onChange={(e) => onPlace(e.target.value)}>
            {groups.map((g) => (
              <optgroup key={g.name} label={g.name}>
                {g.places.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </optgroup>
            ))}
          </select>
        </label>
      </div>
      {side && <Choice label="Surface" value={side} options={[{ value: 'wall', label: 'Murs' }, { value: 'floor', label: 'Sol' }]} onChange={onSide} />}

      {tintable && (
        <section>
          <h3>Teinte</h3>
          <ColorPicker strips={strips} value={value.color} onPick={(color) => onChange({ ...value, color })} />
        </section>
      )}
      {materials.length > 0 && (
        <section>
          <h3>Matière</h3>
          {!tintable && <p className="discret">« {material?.name} » a ses propres couleurs. Choisissez une autre matière pour la teinter.</p>}
          <MaterialGrid materials={materials} value={value.materialId} color={value.color} onPick={(m) => onChange({ materialId: m.id, color: m.color })} />
        </section>
      )}
      <div className="pied-volet">
        {onEverywhere && <button className="btn ligne" onClick={onEverywhere}>Appliquer à toutes les pièces</button>}
        {onReset && <button className="btn ligne" onClick={onReset}><Icon name="reset" size={20} />Comme au départ</button>}
      </div>
    </div>
  );
}
