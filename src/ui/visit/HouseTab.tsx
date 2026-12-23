/** Le bien : ce que dit l'annonce, les pièces (on peut y aller), les crédits. */
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { formatPrice } from '../../data';
import { href } from '../../router';
import type { AppData, AssetSource, Property } from '../../types';
import { Icon } from '../icons';
import { frenchSpaces } from '../typography';

interface Props {
  data: AppData;
  property: Property;
  onRoom: (room: string) => void;
  /** Dans l'annonce d'une agence, on ne propose pas d'autres maisons. */
  embedded: boolean;
  /** Placé en tête : les vues de la maison, sur téléphone. */
  children?: ReactNode;
}

const number = (v: number) => v.toLocaleString('fr-FR', { maximumFractionDigits: 1 });

export function HouseTab({ data, property, onRoom, embedded, children }: Props) {
  const [credits, setCredits] = useState(false);
  const agent = data.properties.agents.find((a) => a.id === property.agentId);
  const others = embedded ? [] : data.properties.properties.filter((p) => p.id !== property.id && (p.agentId === property.agentId || p.sector === property.sector));
  const facts: [string, string][] = [
    ['Prix', formatPrice(property.price)],
    ['Surface habitable', `${property.livingArea} m²`],
    ...(property.landArea ? [['Terrain', `${property.landArea} m²`] as [string, string]] : []),
    ['Chambres', String(property.bedrooms)],
    ['Salles de bains', String(property.bathrooms)],
    ...(property.builtYear ? [['Construite en', String(property.builtYear)] as [string, string]] : []),
  ];
  return (
    <div className="bien">
      {children}
      <p>{frenchSpaces(property.summary)}</p>
      <dl className="faits">{facts.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
      {agent && <p className="discret">{agent.name}, {agent.agency}</p>}
      {property.sourceUrl && <p><a href={property.sourceUrl} target="_blank" rel="noopener noreferrer">Voir l’annonce</a></p>}

      {property.levels.map((l) => (
        <section key={l.index}>
          <h3>{l.name}</h3>
          <ul className="pieces">
            {l.rooms.map((r) => (
              <li key={r.id}>
                <button onClick={() => onRoom(r.id)}>
                  <span>{r.name}</span>
                  <small>{number(r.area)} m²</small>
                  <Icon name="walk" size={20} />
                </button>
              </li>
            ))}
          </ul>
        </section>
      ))}
      <p className="discret">Surfaces mesurées sur la maquette, à titre indicatif.{property.modelConfidence === 'approx' ? ' Maquette faite sans plan coté.' : ''}</p>

      {others.length > 0 && (
        <section>
          <h3>À visiter aussi</h3>
          <ul className="pieces">
            {others.map((p) => <li key={p.id}><a href={href.visit(p.id)}><span>{p.title}</span><small>{p.status === 'soon' ? 'Bientôt' : formatPrice(p.price)}</small></a></li>)}
          </ul>
        </section>
      )}
      <div className="pied-volet"><button className="btn ligne" onClick={() => setCredits(true)}>Crédits des modèles et des images</button></div>
      {credits && <Credits data={data} onClose={() => setCredits(false)} />}
    </div>
  );
}

/** Auteurs des modèles et des images venus d'ailleurs : obligatoire pour les licences CC-BY. */
function Credits({ data, onClose }: { data: AppData; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => { dialog.current?.showModal(); }, []);
  const byUrl = new Map<string, { what: string; source: AssetSource }>();
  for (const { name, source } of [...data.furniture.items, ...data.materials.materials]) if (source && !byUrl.has(source.url)) byUrl.set(source.url, { what: name, source });
  return (
    <dialog ref={dialog} className="dialogue" onClose={onClose} aria-labelledby="credits">
      <h2 id="credits">Crédits</h2>
      <p className="discret">Les autres meubles, les matières et la maison sont faits par nous. Les noms de produits cités servent seulement de référence pour les dimensions.</p>
      <ul>
        {[...byUrl.values()].map(({ what, source }) => (
          <li key={source.url}>
            <b>{what}</b>
            <span><a href={source.url} target="_blank" rel="noopener noreferrer">{source.provider}</a>, {source.author}, {source.license === 'CC0-1.0' ? 'CC0 (domaine public)' : source.license}</span>
          </li>
        ))}
        <li><b>National Park</b><span>Caractère du site, The National Park Project Authors, licence SIL OFL 1.1</span></li>
      </ul>
      <form method="dialog"><button className="btn encre">Fermer</button></form>
    </dialog>
  );
}
