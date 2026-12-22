/** Petit message en haut de la vue : ce qui vient de se passer, et souvent de quoi le défaire. */
import { useCallback, useEffect, useState } from 'react';
import { Icon } from '../icons';
import { frenchSpaces } from '../typography';
import { queued, type Note, type Say } from './notes';

/** Assez long pour lire une phrase et viser le bouton (ms). */
const READING_TIME = 5200;

export function useNote(): [Note | null, Say] {
  const [notes, setNotes] = useState<readonly Note[]>([]);
  const say = useCallback<Say>((next) => setNotes((q) => queued(q, next)), []);
  const note = notes[0] ?? null;
  useEffect(() => {
    if (!note) return;
    const timer = window.setTimeout(() => setNotes((q) => (q[0] === note ? q.slice(1) : q)), READING_TIME);
    return () => window.clearTimeout(timer);
  }, [note]);
  return [note, say];
}

interface Props {
  note: Note | null;
  onClose: () => void;
}

export function Message({ note, onClose }: Props) {
  // La zone existe toujours : les lecteurs d'écran n'annoncent que ce qui change dans une zone déjà là.
  return (
    <div className="passage" role="status">
      {note && (
        <div className="message">
          <span>{frenchSpaces(note.text)}</span>
          <div className="reponses">
            {note.actions?.map((a) => <button key={a.label} onClick={() => { onClose(); a.run(); }}>{a.label}</button>)}
            <button className="fermer" onClick={onClose} aria-label="Fermer le message"><Icon name="close" size={18} /></button>
          </div>
        </div>
      )}
    </div>
  );
}
