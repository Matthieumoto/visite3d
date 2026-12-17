import { formatPrice } from '../data';
import { href } from '../router';
import type { AppData, Property } from '../types';
import { Nav } from '../ui/Nav';

function Card({ p }: { p: Property }) {
  const ready = p.status !== 'soon';
  return (
    <a className="card glass" href={href.visit(p.id)}>
      <div
        className={`thumb ${ready ? 'ready' : 'soon'}`}
        style={p.thumbnail ? { backgroundImage: `url(${import.meta.env.BASE_URL}${p.thumbnail})`, backgroundSize: 'cover', backgroundPosition: 'center' } : undefined}
      >
        <span className="chip">{ready ? 'Visite 3D' : 'Bientôt'}</span>
      </div>
      <div className="card-body">
        <h3>{p.title}</h3>
        <p className="muted">{p.city} · {p.livingArea} m² · {p.rooms} pièces</p>
        <p className="price">{formatPrice(p.price)}</p>
      </div>
    </a>
  );
}

export function Listings({ data, notice }: { data: AppData; notice?: string }) {
  const { agents, properties } = data.properties;
  return (
    <>
      <Nav active="listings" />
      <main className="page">
        <h1 className="h1">Les biens</h1>
        <p className="lead">Classés par agent immobilier : après une visite, retrouvez les autres biens du même agent et du même secteur.</p>
        {notice && <div className="notice glass" role="status">{notice}</div>}
        {agents.map((a) => {
          const list = properties.filter((p) => p.agentId === a.id);
          if (!list.length) return null;
          return (
            <section key={a.id} className="agent-block">
              <header>
                <h2>{a.name}</h2>
                <span className="muted">{a.agency} · {a.sector}</span>
              </header>
              <div className="grid">{list.map((p) => <Card key={p.id} p={p} />)}</div>
            </section>
          );
        })}
      </main>
    </>
  );
}
