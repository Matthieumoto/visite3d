import { SITE } from '../config';
import { isOffered } from '../layout/catalog';
import { href } from '../router';
import type { AppData } from '../types';
import { Icon } from '../ui/icons';
import { Compare } from '../ui/home/Compare';
import { Lineup } from '../ui/home/Lineup';
import { Making } from '../ui/home/Making';
import { Repaint } from '../ui/home/Repaint';
import { RoomTour } from '../ui/home/RoomTour';
import { Stage } from '../ui/home/Stage';
import '../styles/home.css';

/** L'accueil s'affiche tout de suite ; ce qui dépend des données arrive quand elles sont là. */
export function Home({ data }: { data: AppData | null }) {
  const property = data?.properties.properties.find((p) => p.id === SITE.featured) ?? null;
  const furniture = data?.furniture.items.filter(isOffered) ?? [];
  return (
    <div className="accueil">
      <title>{`${SITE.brand}, visitez une maison en 3D avant d’y aller`}</title>
      <main>
        <Stage data={data} property={property} />
        {data && property && (
          <>
            <RoomTour property={property} />
            <Compare />
            <Lineup items={furniture} count={furniture.length} />
            <Repaint ambiances={data.presets.ambiances} />
            <Making propertyId={property.id} />
          </>
        )}
        <section className="nous" id="nous">
          <h2>Un plan à plat ne montre ni les volumes, ni la lumière, ni ce qu’on pourrait en faire.</h2>
          <div>
            <p>
              On est deux étudiants en MMI à Troyes. On fait ces visites pour que les acheteurs comprennent une maison en
              quelques minutes, et pour que les agents immobiliers se démarquent.
            </p>
            {SITE.contactEmail && <a className="btn encre" href={`mailto:${SITE.contactEmail}`}>Nous écrire<Icon name="arrow" /></a>}
          </div>
        </section>
        {property && (
          <section className="nuitee">
            <img src={`${import.meta.env.BASE_URL}accueil/nuit.webp`} alt="La maison le soir, fenêtres allumées" loading="lazy" decoding="async" />
            <h2>La lumière est allumée.</h2>
            <a className="btn fort grand" href={href.visit(property.id, { piece: 'entree' })}><Icon name="door" />Entrer dans la maison</a>
          </section>
        )}
      </main>
      <footer className="pied">
        <span className="plaque">{SITE.brand}</span>
        <a href={href.listings}>Les maisons</a>
        <p>© {new Date().getFullYear()} {SITE.brand}. Maquettes 3D indicatives, non contractuelles.</p>
      </footer>
    </div>
  );
}
