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

/** `nth` compte les navigations : rouvrir le même lien partagé est une nouvelle visite. */
export function useRoute(): { route: Route; nth: number } {
  const [current, setCurrent] = useState(() => ({ route: parseRoute(window.location.hash), nth: 0 }));
  useEffect(() => {
    const on = () => {
      setCurrent(({ nth }) => ({ route: parseRoute(window.location.hash), nth: nth + 1 }));
      window.scrollTo({ top: 0, behavior: 'instant' });
    };
    window.addEventListener('hashchange', on);
    return () => window.removeEventListener('hashchange', on);
  }, []);
  return current;
}

/**
 * Réglages d'un lien de visite : pièce de départ, étage ouvert, aménagement partagé, heure et lampes (`h`, voir `moment.ts`),
 * `integre` quand la visite s'affiche dans la page d'une agence…
 */
export type VisitParams = Partial<Record<'piece' | 'niveau' | 'toit' | 'meubles' | 'a' | 'h' | 'integre', string>>;

/** Affichée dans l'annonce d'une agence : rien n'y mène au reste du site, ni aux maisons des autres. */
export const isEmbedded = (route: Route): boolean => route.name === 'visit' && route.params.has('integre');

export const href = {
  home: '#/',
  listings: '#/biens',
  visit: (id: string, params: VisitParams = {}) => {
    // Un réglage absent s'écrirait « undefined ».
    const given = Object.entries(params).filter(([, value]) => value !== undefined);
    const query = new URLSearchParams(given).toString();
    return `#/bien/${encodeURIComponent(id)}${query && `?${query}`}`;
  },
  /** La même adresse de visite à une autre heure ; sans `h`, à l'heure d'usage. Ailleurs que dans une visite, rien ne change. */
  withHour: (hash: string, h: string | undefined): string => {
    const route = parseRoute(hash);
    return route.name === 'visit' ? href.visit(route.id, { ...Object.fromEntries(route.params), h }) : hash;
  },
};

/**
 * Clé de la page d'une visite. Un lien qui porte un aménagement ou une heure rouvre la maison, même s'il est déjà ouvert ;
 * les autres réglages s'appliquent sans la recharger.
 */
export const visitKey = (id: string, params: URLSearchParams, nth: number): string => `${id} ${params.has('a') || params.has('h') ? nth : ''}`;
