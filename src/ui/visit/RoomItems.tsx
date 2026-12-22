/** Les objets déjà dans la pièce, ou dans toute la maison : de quoi en choisir un sans le viser, au clavier par exemple. */
import { useState } from 'react';
import type { FurnitureManager } from '../../three/FurnitureManager';
import type { PlanData, RoomInfo } from '../../types';
import { inventoryOf } from './inventory';

interface Props {
  layout: FurnitureManager;
  plan: PlanData | null;
  /** Pièce que l'on regarde ; null : toute la maison. */
  room: RoomInfo | null;
  onPick: (uid: string) => void;
}

export function RoomItems({ layout, plan, room, onPick }: Props) {
  const [open, setOpen] = useState(false);
  const rooms = inventoryOf(layout.presentItems(), plan, room?.id ?? null);
  const count = rooms.reduce((sum, r) => sum + r.items.length, 0);
  if (!count) return null;
  return (
    <details className="inventaire" onToggle={(e) => setOpen(e.currentTarget.open)}>
      <summary>{room?.name ?? 'Toute la maison'} : {count} {count > 1 ? 'objets' : 'objet'}</summary>
      {open && rooms.map(({ name, items }) => (
        <section key={name} aria-label={name}>
          {!room && <h4>{name}</h4>}
          <ul>{items.map(({ uid, label }) => <li key={uid}><button onClick={() => onPick(uid)}>{label}</button></li>)}</ul>
        </section>
      ))}
    </details>
  );
}
