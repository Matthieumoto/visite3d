/** Toutes les maisons, rangées par agent immobilier. */
import { SITE } from '../config';
import { formatPrice } from '../data';
import { href } from '../router';
import type { AppData, Property } from '../types';
import { AgencyLinks } from '../ui/AgencyLinks';
import { Nav } from '../ui/Nav';
import { Icon } from '../ui/icons';
import '../styles/listings.css';

function House({ property: p }: { property: Property }) {
  const open = p.status !== 'soon' && !!p.model;
  return (
    <article className="annonce">
      {p.thumbnail && <img src={`${import.meta.env.BASE_URL}${p.thumbnail}`} alt="" width="1200" height="1000" loading="lazy" decoding="async" />}
      <div>
        <h3>{p.title}</h3>
        <p>{p.city}, {p.livingArea} m², {p.bedrooms} chambres{p.landArea ? `, terrain de ${p.landArea} m²` : ''}</p>
        <strong>{formatPrice(p.price)}</strong>
        {open ? <a className="btn fort" href={href.visit(p.id)}>Visiter en 3D<Icon name="arrow" /></a> : <span className="bientot">Bientôt en 3D</span>}
        {open && <AgencyLinks id={p.id} name={p.title} />}
      </div>
    </article>
  );
}

export function Listings({ data, notice }: { data: AppData; notice?: string }) {
  const { agents, properties } = data.properties;
  return (
    <div className="annonces">
      <title>{`Les maisons à visiter | ${SITE.brand}`}</title>
      <Nav active="listings" />
      <main>
        <h1>Les maisons à visiter</h1>
        {notice && <p className="avis" role="status">{notice}</p>}
        {agents.map((agent) => {
          const houses = properties.filter((p) => p.agentId === agent.id);
          if (!houses.length) return null;
          return (
            <section key={agent.id} aria-labelledby={agent.id}>
              <header>
                <h2 id={agent.id}>{agent.name}</h2>
                <p>{agent.agency}</p>
              </header>
              {houses.map((p) => <House key={p.id} property={p} />)}
            </section>
          );
        })}
      </main>
    </div>
  );
}
