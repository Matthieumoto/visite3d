/** Plan d'architecte d'un étage : murs, fenêtres, battants des portes et marches, tels qu'ils sont dans le fichier du plan. */
import { roomCenter } from '../../layout/rooms';
import type { PlanLevel, PlanOpening, PlanRoom, Point2 } from '../../types';
import { labelSpot } from './planLabels';

/** Marge autour des murs (m). Les vues de dessus de l'accueil sont prises avec la même : tout se superpose. */
export const PLAN_MARGIN = 0.4;

export const pathOf = (points: readonly Point2[]) => `M${points.map(([x, y]) => `${x} ${-y}`).join('L')}Z`;

/** Cadre du dessin : [x, y, largeur, hauteur], axe vertical de l'écran vers le bas. */
export function planBox({ footprint }: Pick<PlanLevel, 'footprint'>): [number, number, number, number] {
  const xs = footprint.map((p) => p[0]), ys = footprint.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  return [x0 - PLAN_MARGIN, -y1 - PLAN_MARGIN, x1 - x0 + 2 * PLAN_MARGIN, y1 - y0 + 2 * PLAN_MARGIN];
}

/** Battant ouvert et trace de sa course. La charnière est au début de l'ouverture (`dir`), comme dans la maison. */
function swing(hinge: Point2, [dx, dy]: Point2, width: number, degrees: number) {
  const a = (degrees * Math.PI) / 180;
  const open: Point2 = [hinge[0] + width * (dx * Math.cos(a) - dy * Math.sin(a)), hinge[1] + width * (dx * Math.sin(a) + dy * Math.cos(a))];
  const closed: Point2 = [hinge[0] + width * dx, hinge[1] + width * dy];
  return `M${closed[0]} ${-closed[1]}A${width} ${width} 0 0 ${degrees > 0 ? 0 : 1} ${open[0]} ${-open[1]}L${hinge[0]} ${-hinge[1]}`;
}

function Opening({ o }: { o: PlanOpening }) {
  const { at: [x, y], dir: [dx, dy], width: w, thickness: t } = o;
  const [ax, ay, bx, by] = [x - (dx * w) / 2, y - (dy * w) / 2, x + (dx * w) / 2, y + (dy * w) / 2];
  const gap = <line className="jour" x1={ax} y1={-ay} x2={bx} y2={-by} strokeWidth={t + 0.03} />;
  if (o.type === 'window' || o.type === 'garage') {
    const lines = o.type === 'window' ? [-0.5, 0, 0.5] : [0];
    return <>{gap}{lines.map((k) => <line key={k} className="vitre" x1={ax - dy * t * k} y1={-(ay + dx * t * k)} x2={bx - dy * t * k} y2={-(by + dx * t * k)} />)}</>;
  }
  if (o.type !== 'door') return gap;
  const open = o.open ?? 75;
  const leaves = o.leaves === 2 ? [swing([ax, ay], [dx, dy], w / 2, open), swing([bx, by], [-dx, -dy], w / 2, -open)] : [swing([ax, ay], [dx, dy], w, open)];
  return <>{gap}{leaves.map((d) => <path key={d} className="battant" d={d} />)}</>;
}

/** Quinze marches : des traits en travers de la ligne de foulée. */
function Steps({ outer, walkline }: PlanLevel['stairs'][number]) {
  const lengths = walkline.slice(1).map((p, i) => Math.hypot(p[0] - walkline[i]![0], p[1] - walkline[i]![1]));
  const total = lengths.reduce((a, b) => a + b, 0);
  const width = Math.min(...[0, 1].map((k) => Math.max(...outer.map((p) => p[k]!)) - Math.min(...outer.map((p) => p[k]!)))) * 0.24;
  const marks = Array.from({ length: 14 }, (_, i) => {
    let d = ((i + 1) / 15) * total, s = 0;
    while (s < lengths.length - 1 && d > lengths[s]!) d -= lengths[s++]!;
    const [a, b] = [walkline[s]!, walkline[s + 1]!];
    const [ux, uy] = [(b[0] - a[0]) / lengths[s]!, (b[1] - a[1]) / lengths[s]!];
    const [x, y] = [a[0] + ux * d, a[1] + uy * d];
    return `M${x - uy * width} ${-(y + ux * width)}L${x + uy * width} ${-(y - ux * width)}`;
  });
  return <path className="marches" d={marks.join('')} />;
}

interface Props {
  level: PlanLevel;
  label: string;
  /** Pièce mise en couleur. */
  current?: string | null;
  onRoom?: (room: PlanRoom) => void;
  /** Écrit le nom des pièces. */
  names?: boolean;
}

/** Noms raccourcis, pour tenir dans les petites pièces. */
const shortName = (name: string) => name.replace('Salle de bains', 'Bains').replace('Rangement', 'Rgt');
/** Hauteurs de lettres à essayer (m du plan), de la plus grande à la plus petite, et largeur moyenne d'une lettre pour un corps de 1. */
const LETTERS = { sizes: [0.44, 0.38, 0.32], width: 0.55 };

function RoomName({ room, level }: { room: PlanRoom; level: PlanLevel }) {
  const name = shortName(room.name);
  const spots = LETTERS.sizes.flatMap((size) => {
    const at = labelSpot(room, level, [name.length * LETTERS.width * size, size * 0.8]);
    return at ? [{ size, at }] : [];
  });
  const { size, at: [x, y] } = spots[0] ?? { size: LETTERS.sizes[0]!, at: roomCenter(room) };
  return <text x={x} y={-y} fontSize={size}>{name}</text>;
}

export function PlanDrawing({ level, label, current, onRoom, names }: Props) {
  return (
    <svg className="dessin" viewBox={planBox(level).join(' ')} role="group" aria-label={label}>
      <path className="sol" d={pathOf(level.footprint)} />
      {level.rooms.map((room) => {
        const shape = <path className={`piece${room.id === current ? ' ici' : ''}`} d={pathOf(room.polygon)} />;
        if (!onRoom) return <g key={room.id}>{shape}</g>;
        return (
          <a key={room.id} href="#piece" role="button" aria-label={room.name} aria-pressed={room.id === current}
            onClick={(e) => { e.preventDefault(); onRoom(room); }}
            onKeyDown={(e) => { if (e.key === ' ') { e.preventDefault(); onRoom(room); } }}>
            {shape}
          </a>
        );
      })}
      <g className="traits">
        {level.walls.map((w) => <line key={w.name} className="mur" x1={w.from[0]} y1={-w.from[1]} x2={w.to[0]} y2={-w.to[1]} strokeWidth={w.thickness} />)}
        {level.walls.flatMap((w) => w.openings.map((o) => <Opening key={o.name} o={o} />))}
        {level.stairs.map((s) => <Steps key={s.name} {...s} />)}
      </g>
      {names && level.rooms.map((room) => <RoomName key={room.id} room={room} level={level} />)}
    </svg>
  );
}
