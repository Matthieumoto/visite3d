/** Échantillons de matières, rangés par famille et teintés comme dans la maison. */
import type { CSSProperties } from 'react';
import type { MaterialDef } from '../../types';

const THUMBS = `${import.meta.env.BASE_URL}textures/thumbs/`;

/** Vignette de la matière (blender/surface_thumbs.py), multipliée par sa teinte. */
export function swatchStyle(m: MaterialDef, color = m.color): CSSProperties {
  const map = m.maps?.map ?? m.maps?.normalMap;
  if (!map?.endsWith('.webp')) return { backgroundColor: color };
  return {
    backgroundImage: `url("${THUMBS}${map.replaceAll('/', '-')}")`,
    backgroundColor: m.fixedColor ? '#ffffff' : color,
    backgroundBlendMode: 'multiply',
  };
}

interface Props {
  materials: readonly MaterialDef[];
  value: string | null;
  /** Teinte en cours : les matières teintables la montrent. */
  color?: string;
  onPick: (m: MaterialDef) => void;
}

export function MaterialGrid({ materials, value, color, onPick }: Props) {
  const families = [...new Set(materials.map((m) => m.family))];
  return (
    <div className="matieres">
      {families.map((family) => (
        <fieldset key={family}>
          <legend>{family}</legend>
          <div className="echantillons">
            {materials.filter((m) => m.family === family).map((m) => (
              <button key={m.id} className="echantillon" aria-pressed={m.id === value} onClick={() => onPick(m)}>
                <i style={swatchStyle(m, m.id === value ? color : undefined)} />
                <span>{m.name}</span>
              </button>
            ))}
          </div>
        </fieldset>
      ))}
    </div>
  );
}
