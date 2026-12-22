/** Les meubles du catalogue alignés contre un mur, tous à la même échelle : une porte et une toise donnent la mesure. */
import type { CSSProperties } from 'react';
import type { FurnitureDef } from '../../types';
import { LINEUP } from './lineupItems';
import { useDragScroll } from './useDragScroll';

const IMAGES = `${import.meta.env.BASE_URL}accueil/elevation/`;
const metres = new Intl.NumberFormat('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
/** En dessous, la cote ne tiendrait pas sous le meuble (m). */
const MEASURED = 0.75;

interface Standing {
  def: FurnitureDef;
  /** Bord gauche et bas, en mètres. */
  x: number;
  lift: number;
}

/** Pose les meubles de gauche à droite ; un meuble accroché au-dessus du précédent est centré sur lui. */
function standInLine(items: readonly FurnitureDef[]): { standing: Standing[]; length: number } {
  const standing: Standing[] = [];
  let edge = 0;
  for (const { id, gap = 0.18, lift = 0, over } of LINEUP) {
    const def = items.find((i) => i.id === id);
    if (!def) continue;
    const below = standing.filter((s) => s.lift === 0).at(-1);
    if (over && below) {
      standing.push({ def, lift, x: below.x + (below.def.dimensions[0] - def.dimensions[0]) / 2 });
      continue;
    }
    standing.push({ def, lift, x: edge + gap });
    edge += gap + def.dimensions[0];
  }
  return { standing, length: edge };
}

export function Lineup({ items, count }: { items: readonly FurnitureDef[]; count: number }) {
  const { standing, length } = standInLine(items);
  const drag = useDragScroll();
  if (!standing.length) return null;
  return (
    <section className="alignement">
      <h2>{count} meubles et objets, tous à la vraie taille.</h2>
      <p>Vous les posez, vous les tournez, vous changez leur couleur. Et vous voyez tout de suite si le canapé passe.</p>
      <div className="mur" tabIndex={0} role="group" aria-label="Quelques meubles du catalogue, à la même échelle" {...drag}>
        <div className="rang" style={{ '--longueur': length } as CSSProperties}>
          <div className="toise" aria-hidden>{[0.5, 1, 1.5, 2].map((h) => <i key={h} style={{ '--h': h } as CSSProperties}>{metres.format(h).replace(',00', '')} m</i>)}</div>
          {standing.map(({ def, x, lift }) => (
            <figure key={def.id} style={{ '--x': x, '--bas': lift, '--l': def.dimensions[0], '--h': def.dimensions[1] } as CSSProperties}>
              <img src={`${IMAGES}${def.id}.webp`} alt={def.name} loading="lazy" decoding="async" />
              {lift === 0 && def.dimensions[0] >= MEASURED && <figcaption aria-hidden>{metres.format(def.dimensions[0])} m</figcaption>}
            </figure>
          ))}
        </div>
      </div>
    </section>
  );
}
