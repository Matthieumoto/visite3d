/** Outils de la visite : colonne à droite sur ordinateur, barre et volet en bas sur téléphone. */
import type { ReactNode, Ref } from 'react';
import { Icon, type IconName } from '../icons';

export type Tab = 'meubles' | 'couleurs' | 'ambiances' | 'lumiere' | 'bien';

const TABS: readonly { id: Tab; label: string; icon: IconName }[] = [
  { id: 'meubles', label: 'Meubles', icon: 'sofa' },
  { id: 'couleurs', label: 'Couleurs', icon: 'roller' },
  { id: 'ambiances', label: 'Ambiances', icon: 'swatches' },
  { id: 'lumiere', label: 'Lumière', icon: 'sun' },
  { id: 'bien', label: 'Le bien', icon: 'home' },
];

interface Props {
  tab: Tab | null;
  onTab: (tab: Tab | null) => void;
  /** Échap dans le volet : revient d'un cran, ou le ferme. */
  onEscape: () => void;
  children: ReactNode;
  /** Mesuré par la page, pour centrer la maison dans la place qui reste. */
  ref?: Ref<HTMLElement>;
}

export function Rail({ tab, onTab, onEscape, children, ref }: Props) {
  const title = TABS.find((t) => t.id === tab)?.label;
  return (
    <aside className="outils" aria-label="Aménager la maison" ref={ref}>
      {tab && (
        <section
          className="volet" aria-label={title}
          onKeyDown={(e) => {
            // Un dialogue ouvert depuis le volet se ferme tout seul.
            if (e.key !== 'Escape' || (e.target as Element).closest('dialog')) return;
            e.stopPropagation();
            onEscape();
          }}
        >
          <header>
            <h2 tabIndex={-1}>{title}</h2>
            <button className="rond" onClick={() => onTab(null)} aria-label="Fermer le volet"><Icon name="close" /></button>
          </header>
          {children}
        </section>
      )}
      <nav className="rail" aria-label="Outils">
        {TABS.map((t) => (
          <button key={t.id} data-onglet={t.id} aria-expanded={t.id === tab} onClick={() => onTab(t.id === tab ? null : t.id)}>
            <Icon name={t.icon} size={24} />
            {t.label}
          </button>
        ))}
      </nav>
    </aside>
  );
}
