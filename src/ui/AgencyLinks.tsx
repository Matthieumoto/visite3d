/** Pour l'agent immobilier : de quoi mettre la visite dans son annonce. */
import { useId, useState } from 'react';
import { embedCode, visitUrl } from './embed';
import { Icon } from './icons';

interface CopyProps {
  label: string;
  hint: string;
  value: string;
}

type Outcome = 'idle' | 'copied' | 'refused';
const SAID: Record<Outcome, string> = { idle: '', copied: 'Copié', refused: 'Copie refusée : le texte est sélectionné, copiez-le à la main.' };

function CopyField({ label, hint, value }: CopyProps) {
  const id = useId();
  const [outcome, setOutcome] = useState<Outcome>('idle');
  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      setOutcome('copied');
    } catch {
      (document.getElementById(id) as HTMLInputElement | null)?.select();
      setOutcome('refused');
    }
  }
  return (
    <div className="a-copier">
      <label htmlFor={id}>{label}</label>
      <p className="discret" id={`${id}-aide`}>{hint}</p>
      <div>
        <span className="champ"><input id={id} readOnly value={value} aria-describedby={`${id}-aide`} onFocus={(e) => e.target.select()} /></span>
        <button className="btn encre" onClick={() => void copy()} aria-label={`Copier : ${label}`}><Icon name={outcome === 'copied' ? 'check' : 'copy'} size={20} />Copier</button>
      </div>
      <p role="status">{SAID[outcome]}</p>
    </div>
  );
}

export function AgencyLinks({ id, name }: { id: string; name: string }) {
  return (
    <details className="agence">
      <summary>Mettre la visite dans une annonce</summary>
      <CopyField label="Le lien" hint="Pour la case « visite virtuelle » d’un logiciel ou d’un portail, un mail, un SMS." value={visitUrl(window.location, id)} />
      <CopyField label="Le code à coller" hint="Pour afficher la visite dans la page de votre site." value={embedCode(window.location, id, name)} />
    </details>
  );
}
