import { useEffect, useRef } from 'react';
import { SITE } from '../config';
import { HouseViewer } from '../three/HouseViewer';
import { href } from '../router';
import type { AppData } from '../types';
import { Nav } from '../ui/Nav';

const STEPS = [
  { n: '01', t: 'On modélise', d: 'À partir des plans de l’annonce, chaque bien est reconstruit en 3D, à l’échelle réelle.' },
  { n: '02', t: 'Vous visitez', d: 'Faites le tour de la maquette, éclatez les étages ou marchez pièce par pièce.' },
  { n: '03', t: 'Vous vous projetez', d: 'Vide ou meublée, moderne ou chaleureuse : changez murs, sols et ambiance en un clic.' },
];

export function Home({ data }: { data: AppData }) {
  const mount = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!mount.current) return;
    const v = new HouseViewer(mount.current);
    v.load(null, data).then(() => {
      const p = data.presets.presets.find((x) => x.id === 'sobre') ?? data.presets.presets[0];
      v.applyPreset(p);
      v.setAutoRotate(true);
    });
    return () => v.dispose();
  }, [data]);

  const first = data.properties.properties.find((p) => p.status === 'ready' && p.model);

  return (
    <>
      <Nav active="home" overlay />
      <main>
        <section className="hero">
          <div className="hero-text">
            <p className="eyebrow">Visite 3D immobilière</p>
            <h1>Entrez dans la maison<br />avant de la visiter.</h1>
            <p className="lead">La visite 3D qui aide à se projeter. Volumes réels, mobilier, ambiances : l’acheteur se projette, l’agent gagne du temps.</p>
            <div className="cta">
              {first && <a className="btn primary" href={href.visit(first.id)}>Essayer la visite 3D</a>}
              <a className="btn" href={href.listings}>Voir les biens</a>
            </div>
          </div>
          <div ref={mount} className="hero-canvas" aria-hidden />
        </section>

        <section className="band">
          <h2>Comment ça marche</h2>
          <div className="steps">
            {STEPS.map((s) => (
              <article key={s.n} className="glass step">
                <span>{s.n}</span>
                <h3>{s.t}</h3>
                <p>{s.d}</p>
              </article>
            ))}
          </div>
        </section>

        <section className="band about">
          <div className="glass about-card">
            <h2>Qui sommes-nous ?</h2>
            <p>
              Nous sommes deux étudiants en MMI à Troyes. Nous construisons des visites 3D pour que les acheteurs
              comprennent un bien en quelques minutes, et pour que les agents immobiliers se démarquent. {/* TODO : texte à personnaliser */}
            </p>
            <p className="muted">Pourquoi ? Parce qu’un plan à plat ne montre ni les volumes, ni la lumière, ni ce que l’on pourrait en faire.</p>
          </div>
        </section>

        <footer className="footer">© {new Date().getFullYear()} {SITE.brand} · Maquettes 3D indicatives, non contractuelles.</footer>
      </main>
    </>
  );
}
