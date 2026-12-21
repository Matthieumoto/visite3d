/** Petit message en haut de la vue : ce qui vient de se passer, et souvent de quoi le défaire. */
import { useCallback, useEffect, useState } from 'react';
import { Icon } from '../icons';

export interface Note {
  text: string;
  actions?: readonly { label: string; run: () => void }[];
  /** Reste affiché jusqu'à ce qu'on y réponde. */
  sticky?: boolean;
}

export type Say = (note: Note | string | null) => void;

/** Assez long pour lire une phrase et viser le bouton (ms). */
const READING_TIME = 5200;

export function useNote(): [Note | null, Say] {
  const [note, setNote] = useState<Note | null>(null);
  const say = useCallback<Say>((next) => setNote(typeof next === 'string' ? { text: next } : next), []);
  useEffect(() => {
    if (!note || note.sticky) return;
    const timer = window.setTimeout(() => setNote((n) => (n === note ? null : n)), READING_TIME);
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
    <div role="status">
      {note && (
        <div className="message">
          <span>{note.text}</span>
          {note.actions?.map((a) => <button key={a.label} onClick={() => { onClose(); a.run(); }}>{a.label}</button>)}
          {!note.sticky && <button className="fermer" onClick={onClose} aria-label="Fermer le message"><Icon name="close" size={18} /></button>}
        </div>
      )}
    </div>
  );
}
