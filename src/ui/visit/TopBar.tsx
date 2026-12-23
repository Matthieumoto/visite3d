/** Haut de la visite : le nom de la maison, de quoi revenir en arrière, et le lien à envoyer. */
import { href } from '../../router';
import { Icon } from '../icons';

interface Props {
  name: string;
  price: string;
  /** Dans l'annonce d'une agence : adresse de la visite seule, à ouvrir en grand à la place du retour à l'accueil. */
  fullPage?: string;
  /** Absents : rien à annuler, ou rien à rétablir. */
  onUndo?: () => void;
  onRedo?: () => void;
  onShare: () => void;
}

export function TopBar({ name, price, fullPage, onUndo, onRedo, onShare }: Props) {
  return (
    <div className="haut">
      <header className="entete">
        {fullPage
          ? <a className="retour-accueil" href={fullPage} target="_blank" rel="noopener" aria-label="Ouvrir en grand (nouvel onglet)" title="Ouvrir en grand"><Icon name="expand" /></a>
          : <a className="retour-accueil" href={href.home} aria-label="Accueil"><Icon name="left" /></a>}
        <h1 className="plaque"><span>{name}</span></h1>
        <span className="prix">{price}</span>
      </header>
      <div className="gestes">
        <button className="rond" disabled={!onUndo} onClick={onUndo} aria-label="Annuler" title="Annuler"><Icon name="undo" /></button>
        <button className="rond" disabled={!onRedo} onClick={onRedo} aria-label="Rétablir" title="Rétablir"><Icon name="redo" /></button>
        <button className="partager" onClick={onShare} aria-label="Partager"><Icon name="share" size={20} /><span>Partager</span></button>
      </div>
    </div>
  );
}
