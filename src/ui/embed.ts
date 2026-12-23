/** Ce qu'une agence colle dans son annonce : le lien de la visite, ou le code qui l'affiche dans sa page. */
import { href } from '../router';

/** Où le site est rangé : `window.location` convient. Le lien suit le site s'il change d'adresse. */
export type SiteAddress = Pick<Location, 'origin' | 'pathname'>;

const ESCAPES: Readonly<Record<string, string>> = { '&': '&amp;', '"': '&quot;', '<': '&lt;', '>': '&gt;' };
const attribute = (text: string): string => text.replace(/[&"<>]/g, (c) => ESCAPES[c]!);

export const visitUrl = ({ origin, pathname }: SiteAddress, id: string): string => `${origin}${pathname}${href.visit(id)}`;

export function embedCode({ origin, pathname }: SiteAddress, id: string, name: string): string {
  const src = `${origin}${pathname}${href.visit(id, { integre: '1' })}`;
  return `<iframe src="${attribute(src)}" title="${attribute(name)}, visite en 3D" style="width:100%;height:min(80vh,680px);border:0;border-radius:12px" loading="lazy" allow="fullscreen; clipboard-write" allowfullscreen></iframe>`;
}
