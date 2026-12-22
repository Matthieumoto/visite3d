/** Tous les meubles : recherche, familles et leurs rayons, conseils pour la pièce. Un clic pose le meuble, un glisser le pose où l'on veut. */
import { useMemo, useRef, useState, type PointerEvent, type ReactNode } from 'react';
import { aislesOf } from '../../layout/aisles';
import { askedAs, categoriesOf, isOffered, searchCatalog, type RoomKind } from '../../layout/catalog';
import type { FurnitureCategory, FurnitureDef } from '../../types';
import { Icon } from '../icons';
import { focusSoon } from './focus';
import { inText } from './wording';

const THUMBS = `${import.meta.env.BASE_URL}models/furniture/thumbs/`;
/** Déplacement (px) à partir duquel un appui devient un glisser. */
const DRAG_START = 8;
const SUGGESTED = 8;

export interface ScreenPoint {
  x: number;
  y: number;
}

export const sizeOf = ({ dimensions: [w, , d] }: FurnitureDef) => `${Math.round(w * 100)} × ${Math.round(d * 100)} cm`;

interface CardProps {
  def: FurnitureDef;
  selected?: boolean;
  /** `point` : endroit de l'écran où le meuble a été lâché. Absent = clic. */
  onPick: (def: FurnitureDef, point?: ScreenPoint) => void;
}

/** Vignette d'un meuble. À la souris, elle se glisse jusque dans la maison. */
export function FurnitureTile({ def, selected, onPick }: CardProps) {
  const start = useRef<ScreenPoint | null>(null);
  const dragged = useRef(false);
  const [ghost, setGhost] = useState<ScreenPoint | null>(null);
  const image = def.thumb ? `${THUMBS}${def.thumb}` : null;
  /** Coloris que la recherche a nommé : le seul qu'elle propose. L'image, elle, garde celui du catalogue. */
  const asked = def.variants.length === 1 ? def.variants[0]!.name : null;

  const stop = () => { start.current = null; setGhost(null); };
  const move = (e: PointerEvent) => {
    if (!start.current) return;
    dragged.current ||= Math.hypot(e.clientX - start.current.x, e.clientY - start.current.y) >= DRAG_START;
    if (dragged.current) setGhost({ x: e.clientX, y: e.clientY });
  };
  const drop = (e: PointerEvent) => {
    const inScene = document.elementFromPoint(e.clientX, e.clientY)?.closest('.scene');
    if (start.current && dragged.current && inScene) onPick(def, { x: e.clientX, y: e.clientY });
    stop();
  };
  return (
    <>
      <button
        className="tuile" aria-pressed={selected}
        onPointerDown={(e) => {
          dragged.current = false;
          if (e.pointerType !== 'mouse' || e.button !== 0) return;
          start.current = { x: e.clientX, y: e.clientY };
          e.currentTarget.setPointerCapture(e.pointerId);
        }}
        onPointerMove={move}
        onPointerUp={drop}
        onPointerCancel={stop}
        // Un glisser se termine aussi par un clic : on l'ignore. Au clavier, `detail` vaut 0.
        onClick={(e) => { if (e.detail === 0 || !dragged.current) onPick(def); }}
      >
        {image ? <img src={image} alt="" loading="lazy" width="120" height="120" draggable={false} /> : <i style={{ background: def.variants[0]?.color }} />}
        <b>{def.name}</b>
        {asked && <small>En {inText(asked)}</small>}
        <small>{sizeOf(def)}</small>
      </button>
      {ghost && image && <img className="fantome" src={image} alt="" style={{ left: ghost.x, top: ghost.y }} />}
    </>
  );
}

interface Props {
  items: readonly FurnitureDef[];
  /** Pièce que l'on regarde : ses meubles sont proposés d'abord. */
  room: { name: string; kind: RoomKind } | null;
  onAdd: CardProps['onPick'];
  /** Caché derrière la fiche d'un meuble : la recherche en cours est gardée. */
  hidden?: boolean;
  /** Sous la recherche : ce qu'il y a déjà. */
  present?: ReactNode;
  children?: ReactNode;
}

export function Catalogue({ items, room, onAdd, hidden, present, children }: Props) {
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState<FurnitureCategory | null>(null);
  const panel = useRef<HTMLDivElement>(null);
  /** Rayon choisi dans la famille ; null pour tous. */
  const [aisle, setAisle] = useState<string | null>(null);
  const families = useMemo(() => categoriesOf(items).map((c) => ({ ...c, count: items.filter((d) => isOffered(d) && d.category === c.id).length })), [items]);
  const found = useMemo(() => searchCatalog(items, { query, category, near: room?.kind }).map((d) => askedAs(d, query)), [items, query, category, room]);
  const suggested = useMemo(() => (room ? pickVaried(searchCatalog(items, { room: room.kind }), SUGGESTED) : []), [items, room]);
  const typed = query.trim() !== '';
  const searching = typed || category !== null;
  const aisles = category && !typed ? aislesOf(category, found) : [];
  const chosen = aisles.find((a) => a.name === aisle);
  /** Le bouton actionné disparaît : le clavier va à la flèche de retour, puis revient à la famille d'où l'on sort, ou au titre des résultats. */
  const open = (next: FurnitureCategory | null) => {
    setCategory(next);
    setAisle(null);
    panel.current?.scrollTo({ top: 0 });
    const home = typed ? '.titre-liste h3' : `.familles [data-famille="${category}"]`;
    focusSoon(next ? '.titre-liste .rond' : home, { follow: true });
  };
  const grid = (defs: readonly FurnitureDef[]) => <div className="tuiles">{defs.map((d) => <FurnitureTile key={d.id} def={d} onPick={onAdd} />)}</div>;

  return (
    <div className="catalogue" hidden={hidden} ref={panel}>
      <label className="champ">
        <Icon name="search" size={20} />
        <span className="sr-only">Chercher un meuble</span>
        <input
          type="search" value={query} maxLength={80} placeholder="Canapé, lampe, tapis…" onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => {
            if (e.key !== 'Escape' || !query) return;
            e.stopPropagation();   // efface la recherche sans fermer le volet
            setQuery('');
          }}
        />
      </label>

      {!searching && (
        <>
          {present}
          <div className="familles">
            {families.map((f) => (
              <button key={f.id} data-famille={f.id} onClick={() => open(f.id)}>
                <Icon name={f.id} size={26} />
                {f.name}
                <small>{f.count}</small>
              </button>
            ))}
          </div>
          {room && suggested.length > 0 && <><h3>Pour cette pièce : {room.name.toLowerCase()}</h3>{grid(suggested)}</>}
          {children}
        </>
      )}

      {searching && (
        <>
          <div className="titre-liste">
            {category && <button className="rond" onClick={() => open(null)} aria-label="Toutes les familles"><Icon name="left" /></button>}
            <h3 tabIndex={-1}>{category ? families.find((f) => f.id === category)?.name : 'Résultats'}</h3>
            <small className="discret">{(chosen?.defs ?? found).length}</small>
          </div>
          {aisles.length > 1 && (
            <div className="rayons" role="group" aria-label="Rayons">
              {[null, ...aisles.map((a) => a.name)].map((name) => (
                <button key={name} aria-pressed={name === (chosen?.name ?? null)} onClick={() => setAisle(name)}>{name ?? 'Tout'}</button>
              ))}
            </div>
          )}
          {aisles.length > 1 && !chosen
            ? aisles.map((a) => <section key={a.name}><h4>{a.name}</h4>{grid(a.defs)}</section>)
            : grid(chosen?.defs ?? found)}
          {!found.length && <p className="discret">Rien pour « {query} ». Essayez un mot plus court, ou choisissez une famille.</p>}
        </>
      )}
    </div>
  );
}

/** Quelques meubles d'emplacements différents, plutôt que huit canapés. */
export function pickVaried(defs: readonly FurnitureDef[], count: number): FurnitureDef[] {
  const queues = new Map<string, FurnitureDef[]>();
  for (const d of defs) queues.set(d.slot ?? d.id, [...(queues.get(d.slot ?? d.id) ?? []), d]);
  const picked: FurnitureDef[] = [];
  for (let round = 0; picked.length < Math.min(count, defs.length); round++)
    for (const queue of queues.values()) if (queue[round] && picked.length < count) picked.push(queue[round]!);
  return picked;
}
