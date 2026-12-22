/** Plan de l'étage pendant la visite : où l'on est, où l'on regarde. Toucher une pièce y emmène. */
import { useEffect, useRef } from 'react';
import { inkOn } from '../color';
import { roomCenter } from '../../layout/rooms';
import type { PlanLevel, PlanRoom, Point2 } from '../../types';

export interface Walker {
  /** Position dans le plan (mètres) et direction du regard (radians, 0 = vers le fond, sens trigo). */
  at: Point2;
  yaw: number;
}

interface Props {
  level: PlanLevel;
  /** Lu à chaque image : la position change sans repasser par React. */
  walker: () => Walker;
  /** Couleur des murs de chaque pièce, telle qu'on la voit. */
  colorOf: (room: string) => string | null;
  onGo: (room: PlanRoom) => void;
  /** Pièce où l'on est ; null dehors. */
  here: string | null;
}

const MARGIN = 0.35;
const path = (points: readonly Point2[]) => `M${points.map(([x, y]) => `${x} ${-y}`).join('L')}Z`;

export function MiniMap({ level, walker, colorOf, onGo, here }: Props) {
  const me = useRef<SVGGElement>(null);
  useEffect(() => {
    let raf = 0;
    const follow = () => {
      const { at: [x, y], yaw } = walker();
      me.current?.setAttribute('transform', `translate(${x} ${-y}) rotate(${(-yaw * 180) / Math.PI})`);
      raf = requestAnimationFrame(follow);
    };
    follow();
    return () => cancelAnimationFrame(raf);
  }, [walker]);

  const xs = level.footprint.map((p) => p[0]), ys = level.footprint.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs) - MARGIN, Math.max(...xs) + MARGIN, Math.min(...ys) - MARGIN, Math.max(...ys) + MARGIN];
  return (
    <figure className="mini-plan">
      <figcaption>{level.rooms.find((r) => r.id === here)?.name ?? 'Dehors'}</figcaption>
      <svg viewBox={`${x0} ${-y1} ${x1 - x0} ${y1 - y0}`} role="group" aria-label={`Plan : ${level.name}`}>
        <path className="murs" d={path(level.footprint)} />
        {level.rooms.map((room) => {
          const color = colorOf(room.id) ?? '#eef3fb';
          const [x, y] = roomCenter(room);
          return (
            <a key={room.id} href="#piece" role="button" aria-label={`Aller : ${room.name}`} aria-current={room.id === here || undefined} onClick={(e) => { e.preventDefault(); onGo(room); }}>
              <title>{room.name}</title>
              <path className="piece" d={path(room.polygon)} fill={color} />
              <text x={x} y={-y} fill={inkOn(color)}>{room.name.replace('Chambre', 'Ch.').replace('Salle de bains', 'Bains').replace('Rangement', 'Rgt')}</text>
            </a>
          );
        })}
        <g ref={me} className="moi">
          <path d="M0 0 -1.05 -1.7A2 2 0 0 1 1.05 -1.7Z" />
          <circle r="0.3" />
        </g>
      </svg>
    </figure>
  );
}
