import { useEffect, useState } from 'react';
import { loadData } from './data';
import { Home } from './pages/Home';
import { Listings } from './pages/Listings';
import { Visit } from './pages/Visit';
import { useRoute } from './router';
import type { AppData } from './types';

export function App() {
  const route = useRoute();
  const [data, setData] = useState<AppData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadData().then(setData).catch((e: Error) => setError(e.message));
  }, []);

  if (error) return <div className="center-screen">Erreur de chargement : {error}</div>;
  if (!data) return <div className="center-screen"><div className="spinner" aria-label="Chargement" /></div>;

  if (route.name === 'visit') {
    const property = data.properties.properties.find((p) => p.id === route.id);
    if (property && property.status !== 'soon') return <Visit key={property.id} data={data} property={property} />;
    return <Listings data={data} notice={property ? `La visite 3D de « ${property.title} » arrive bientôt.` : 'Ce bien est introuvable.'} />;
  }
  if (route.name === 'listings') return <Listings data={data} />;
  return <Home data={data} />;
}
