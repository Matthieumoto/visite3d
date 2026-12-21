import { useEffect, useState } from 'react';

/**
 * Mini routeur par hash (#/, #/biens, #/bien/<id>?piece=sejour).
 * Le hash évite toute configuration serveur (sous-dossier, Apache, Nginx…).
 */
export type Route = { name: 'home' } | { name: 'listings' } | { name: 'visit'; id: string; params: URLSearchParams };

/** Un lien abîmé (« %E0 ») ne doit pas casser la page. */
function decode(text: string): string {
  try {
    return decodeURIComponent(text);
  } catch {
    return text;
  }
}

export function parseRoute(hash: string): Route {
  const [path = '', query = ''] = hash.replace(/^#/, '').split('?');
  const visit = /^\/bien\/([^/]+)/.exec(path);
  if (visit) return { name: 'visit', id: decode(visit[1]!), params: new URLSearchParams(query) };
  if (path.startsWith('/biens')) return { name: 'listings' };
  return { name: 'home' };
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => parseRoute(window.location.hash));
  useEffect(() => {
    const on = () => {
      setRoute(parseRoute(window.location.hash));
      window.scrollTo({ top: 0, behavior: 'instant' });
    };
    window.addEventListener('hashchange', on);
    return () => window.removeEventListener('hashchange', on);
  }, []);
  return route;
}

/** Réglages d'un lien de visite : pièce de départ, étage ouvert, aménagement partagé… */
export type VisitParams = Partial<Record<'piece' | 'niveau' | 'toit' | 'meubles' | 'a', string>>;

export const href = {
  home: '#/',
  listings: '#/biens',
  visit: (id: string, params: VisitParams = {}) => {
    const query = new URLSearchParams(params).toString();
    return `#/bien/${encodeURIComponent(id)}${query && `?${query}`}`;
  },
};
