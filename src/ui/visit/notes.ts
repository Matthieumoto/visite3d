/** File des messages de passage : le premier est affiché, les suivants attendent leur tour. */

export interface Note {
  text: string;
  actions?: readonly { label: string; run: () => void }[];
  /** Peut attendre que le message affiché ait été lu. Sinon, il prend sa place. */
  later?: boolean;
}

/** null : ferme le message affiché. */
export type Say = (note: Note | string | null) => void;

export function queued(notes: readonly Note[], next: Note | string | null): readonly Note[] {
  if (next === null) return notes.slice(1);
  const note = typeof next === 'string' ? { text: next } : next;
  return note.later ? [...notes, note] : [note, ...notes.slice(1)];
}
