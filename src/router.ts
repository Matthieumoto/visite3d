import { useEffect, useState } from 'react';

/**
 * Mini routeur par hash (#/, #/biens, #/bien/<id>).
 * Le hash évite toute configuration serveur (sous-dossier, Apache, Nginx…).
 */
export type Route = { name: 'home' } | { name: 'listings' } | { name: 'visit'; id: string };

function parse(hash: string): Route {
  const path = hash.replace(/^#/, '');
  const visit = /^\/bien\/([^/]+)/.exec(path);
  if (visit) return { name: 'visit', id: decodeURIComponent(visit[1]) };
  if (path.startsWith('/biens')) return { name: 'listings' };
  return { name: 'home' };
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => parse(window.location.hash));
  useEffect(() => {
    const on = () => {
      setRoute(parse(window.location.hash));
      window.scrollTo(0, 0);
    };
    window.addEventListener('hashchange', on);
    return () => window.removeEventListener('hashchange', on);
  }, []);
  return route;
}

export const href = {
  home: '#/',
  listings: '#/biens',
  visit: (id: string) => `#/bien/${encodeURIComponent(id)}`,
};
