import { SITE } from '../config';
import { href } from '../router';

export function Nav({ active, overlay }: { active?: 'home' | 'listings'; overlay?: boolean }) {
  return (
    <header className={`nav glass${overlay ? ' nav-overlay' : ''}`}>
      <a className="brand" href={href.home}>
        <span className="logo" aria-hidden />
        {SITE.brand}
      </a>
      <nav>
        <a className={active === 'home' ? 'on' : ''} href={href.home}>Accueil</a>
        <a className={active === 'listings' ? 'on' : ''} href={href.listings}>Biens</a>
      </nav>
    </header>
  );
}
