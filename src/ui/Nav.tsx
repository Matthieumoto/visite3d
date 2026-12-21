import { SITE } from '../config';
import { href } from '../router';

export function Nav({ active }: { active: 'home' | 'listings' }) {
  return (
    <header className="entete-site">
      <a className="plaque" href={href.home} aria-label={`${SITE.brand}, accueil`} aria-current={active === 'home' ? 'page' : undefined}>{SITE.brand}</a>
      <nav aria-label="Site">
        <a href={href.listings} aria-current={active === 'listings' ? 'page' : undefined}>Les maisons</a>
        {/* L'adresse sert déjà à la navigation (#/…) : on descend dans la page sans y toucher. */}
        {active === 'home' && <button onClick={() => document.getElementById('nous')?.scrollIntoView()}>Qui on est</button>}
      </nav>
    </header>
  );
}
