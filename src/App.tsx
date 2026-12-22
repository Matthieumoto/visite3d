import { lazy, Suspense, useEffect, useState } from 'react';
import { loadData } from './data';
import { Home } from './pages/Home';
import { Listings } from './pages/Listings';
import { href, useRoute } from './router';
import type { AppData } from './types';
import { ErrorBoundary } from './ui/ErrorBoundary';

/** La 3D pèse lourd : elle ne se charge qu'en ouvrant une maison. */
const Visit = lazy(() => import('./pages/Visit').then((m) => ({ default: m.Visit })));

const Waiting = () => <div className="attente" role="status"><div className="porte" /><p>On arrive…</p></div>;

function Trouble() {
  return (
    <div className="attente" role="alert">
      <h1>La porte est bloquée.</h1>
      <p>Une partie du site n’a pas pu être chargée. Vérifiez votre connexion, puis réessayez.</p>
      <button className="btn encre" onClick={() => window.location.reload()}>Réessayer</button>
      <a href={href.home}>Retour à l’accueil</a>
    </div>
  );
}

export function App() {
  const { route, nth } = useRoute();
  const [data, setData] = useState<AppData | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    loadData().then(setData).catch((e: unknown) => {
      console.error('Données indisponibles.', e);
      setFailed(true);
    });
  }, []);

  // L'accueil n'attend pas les données : son texte et ses images s'affichent tout de suite.
  if (route.name === 'home') return <Home data={data} />;
  if (failed) return <Trouble />;
  if (!data) return <Waiting />;
  if (route.name === 'listings') return <Listings data={data} />;

  const property = data.properties.properties.find((p) => p.id === route.id);
  if (!property?.model || property.status === 'soon') {
    return <Listings data={data} notice={property ? `La visite de « ${property.title} » arrive bientôt.` : 'Cette maison n’est pas, ou plus, sur le site.'} />;
  }
  return (
    <ErrorBoundary key={property.id} fallback={<Trouble />}>
      <Suspense fallback={<Waiting />}>
        <Visit key={`${property.id} ${route.params.has('a') ? nth : ''}`} data={data} property={property} params={route.params} />
      </Suspense>
    </ErrorBoundary>
  );
}
