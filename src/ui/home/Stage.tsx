/**
 * Haut de l'accueil : la vraie maison devant un mur peint. En descendant la page, le toit s'envole, puis l'étage, puis la
 * porte s'ouvre. Les pastilles repeignent la façade et la page d'un même coup de rouleau.
 */
import { useEffect, useRef, useState, type CSSProperties, type RefObject } from 'react';
import { href } from '../../router';
import type { AppData, Property } from '../../types';
import { inkOn } from '../color';
import { Icon } from '../icons';
import { Nav } from '../Nav';
import { SEASONS, dateOf } from '../visit/LightTab';
import { Fade } from './Fade';
import { Paint } from './Paint';
import { FACADES } from './facades';
import { useLiveHouse } from './useLiveHouse';

const IMAGES = `${import.meta.env.BASE_URL}accueil/`;
/** Étapes du défilement : la maison entière, l'étage, le rez-de-chaussée, l'intérieur. */
const STEPS = 4;
const INSIDE = STEPS - 1;
/** Place laissée au texte, à gauche (part de la largeur) : la maison se centre dans le reste. Voir `.maison` dans home.css. */
const TEXT_SHARE = 0.36;
const AFTERNOON = dateOf({ season: 2, hour: 17.5 }, 2026);
const EVENING = dateOf({ season: 1, hour: SEASONS[1]!.hours.soir }, 2026);

function useStep(section: RefObject<HTMLElement | null>): number {
  const [step, setStep] = useState(0);
  useEffect(() => {
    const read = () => {
      const box = section.current?.getBoundingClientRect();
      if (!box) return;
      const travel = box.height - window.innerHeight;
      setStep(Math.min(INSIDE, Math.max(0, Math.round((-box.top / travel) * INSIDE))));
    };
    read();
    window.addEventListener('scroll', read, { passive: true });
    window.addEventListener('resize', read);
    return () => {
      window.removeEventListener('scroll', read);
      window.removeEventListener('resize', read);
    };
  }, [section]);
  return step;
}

export function Stage({ data, property }: { data: AppData | null; property: Property | null }) {
  const section = useRef<HTMLElement>(null);
  const mount = useRef<HTMLDivElement>(null);
  const step = useStep(section);
  const [facade, setFacade] = useState(FACADES[0]!);
  const viewer = useLiveHouse(mount, data, property);
  const visit = property ? href.visit(property.id, { piece: 'entree' }) : href.listings;

  useEffect(() => {
    if (!viewer) return;
    const fit = () => viewer.setUiInset({ left: window.innerWidth * TEXT_SHARE });
    fit();
    window.addEventListener('resize', fit);
    return () => window.removeEventListener('resize', fit);
  }, [viewer]);

  useEffect(() => {
    if (!viewer) return;
    viewer.setRoofVisible(step === 0);
    viewer.setFocusLevel(step === 0 ? null : step === 1 ? 1 : 0);
    viewer.setAutoRotate(step === 0);
  }, [viewer, step]);

  useEffect(() => {
    if (!viewer || !property) return;
    viewer.setMaterial('facade', facade.materialId, facade.color);
    if (property.site) viewer.setSun(facade.night ? EVENING : AFTERNOON, property.site);
  }, [viewer, property, facade]);

  return (
    <section className="scene-maison" ref={section} data-etape={step} style={{ '--sur': step === INSIDE ? '#ffffff' : inkOn(facade.ground) } as CSSProperties}>
      <div className="cadre">
        <Paint color={facade.ground} />
        <div className={`maison${viewer ? ' en-vrai' : ''}`} aria-hidden>
          <Fade src={`${IMAGES}maison-${facade.id}-${Math.min(step, 2)}.webp`} alt="" cutout first />
          <div className="live" ref={mount} />
        </div>
        <div className="seuil" aria-hidden><img src={`${IMAGES}piece-sejour.webp`} alt="" loading="lazy" decoding="async" /></div>
        <Nav active="home" />

        <div className="ouverture" inert={step !== 0}>
          <h1><span>Visitez-la</span> avant d’y aller.</h1>
          <p>
            On transforme le plan d’une maison à vendre en visite 3D.{' '}
            <span>Vous passez les portes, vous posez vos meubles, vous repeignez les murs. Dans le navigateur, sans rien installer.</span>
          </p>
          <a className="btn fort grand" href={visit}><Icon name="door" />Entrer dans la maison</a>
          <fieldset className="pots">
            <legend>Repeindre la façade</legend>
            <div>
              {FACADES.map((f) => (
                <button key={f.id} aria-pressed={f.id === facade.id} onClick={() => setFacade(f)}>
                  <i className={`pot-${f.id}`} style={{ backgroundColor: f.night ? f.ground : f.color }} />
                  {f.name}
                </button>
              ))}
            </div>
          </fieldset>
        </div>

        <div className="legende" data-pour="1">
          <h2>On soulève le toit.</h2>
          <p>Cinq chambres, deux salles d’eau et leur palier&nbsp;: l’étage entier se comprend d’un coup d’œil, meubles compris.</p>
        </div>
        <div className="legende" data-pour="2">
          <h2>On descend d’un étage.</h2>
          <p>Le séjour traverse la maison, la cuisine ouvre sur le jardin, le garage est juste derrière la porte.</p>
        </div>
        <div className="legende" data-pour="3" inert={step !== INSIDE}>
          <h2>Et on pousse la porte.</h2>
          <a className="btn fort" href={visit}>S’y promener<Icon name="arrow" /></a>
        </div>
      </div>
    </section>
  );
}
