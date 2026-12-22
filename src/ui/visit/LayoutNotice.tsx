/**
 * Ce qu'il faut savoir de la maison affichée. Ce qui manque se dit une fois, en passant. Ce qui demande une décision reste
 * à l'écran : une maison reçue qui n'est pas encore la sienne, ou un aménagement qui ne s'enregistre pas.
 */
import { useEffect, useRef, useState } from 'react';
import type { FurnitureManager } from '../../three/FurnitureManager';
import { Icon } from '../icons';
import { frenchSpaces } from '../typography';
import { catchFocus } from './focus';
import { newsOf } from './news';
import type { Say } from './notes';

interface Props {
  layout: FurnitureManager;
  /** Change avec l'aménagement : ses avertissements sont alors relus. */
  revision: number;
  onShare: () => void;
  /** La maison reçue n'est plus en attente : gardée, rendue, ou annulée. */
  onSettled: () => void;
  say: Say;
}

export function LayoutNotice({ layout, revision, onShare, onSettled, say }: Props) {
  const told = useRef<ReadonlySet<string>>(new Set());
  const [dismissed, setDismissed] = useState<string | null>(null);

  useEffect(() => {
    const news = newsOf(layout.warnings(), told.current);
    told.current = news.told;
    if (news.text) say({ text: news.text, later: true });
  }, [layout, revision, say]);

  const waiting = useRef(false);
  const { isDraft } = layout;
  useEffect(() => {
    if (waiting.current && !isDraft) onSettled();
    waiting.current = isDraft;
  }, [isDraft, onSettled]);

  const unsaved = layout.untouched ? undefined : layout.warnings().find((w) => w.kind === 'storage')?.message;
  const answer = (act: () => void, text: string) => () => {
    act();
    say(text);
    catchFocus();
  };
  return (
    <div className="etat" role="status">
      {isDraft && (
        <div className="bandeau">
          <span>Voici la maison qu’on vous a envoyée. La vôtre n’a pas bougé.</span>
          <button className="principal" onClick={answer(() => layout.persist(), 'C’est noté : cette maison est maintenant la vôtre.')}>Garder celle-ci</button>
          <button onClick={answer(() => layout.leave(), 'Voilà la vôtre, comme vous l’aviez laissée.')}>Revenir à la mienne</button>
        </div>
      )}
      {!isDraft && unsaved && unsaved !== dismissed && (
        <div className="bandeau">
          <span>{frenchSpaces(unsaved)} Le lien de partage, lui, garde tout.</span>
          <button className="principal" onClick={onShare}>Obtenir le lien</button>
          <button className="fermer" onClick={() => { setDismissed(unsaved); catchFocus(); }} aria-label="Fermer cet avertissement"><Icon name="close" size={18} /></button>
        </div>
      )}
    </div>
  );
}
