import { useEffect, useState } from 'react';

/**
 * Mini routeur par hash (#/, #/biens, #/bien/<id>).
 * Le hash évite toute configuration serveur (sous-dossier, Apache, Nginx…).
 */
export type Route = { name: 'home' } | { name: 'listings' } | { name: 'visit'; id: string };

function parse(hash: string): Route {
  const path = hash.replace(/^#/, '').split('?')[0];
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

/** Paramètres après « ? » dans le hash (ex. #/bien/vm3562?niveau=0). */
export function hashParams(): URLSearchParams {
  const q = window.location.hash.split('?')[1] ?? '';
  return new URLSearchParams(q);
}

export const href = {
  home: '#/',
  listings: '#/biens',
  visit: (id: string) => `#/bien/${encodeURIComponent(id)}`,
};
