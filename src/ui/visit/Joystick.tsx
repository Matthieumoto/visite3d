/** Manette tactile pour marcher : on pousse le rond dans la direction voulue. */
import { useEffect, useRef, type PointerEvent } from 'react';

/** Course du rond (px). */
const TRAVEL = 40;

interface Props {
  /** x = côté, y = avant ou arrière, de -1 à 1. */
  onMove: (x: number, y: number) => void;
}

export function Joystick({ onMove }: Props) {
  const knob = useRef<HTMLElement>(null);
  const center = useRef<{ x: number; y: number } | null>(null);
  // Si la manette disparaît pendant qu'on la tient (volet ouvert), on s'arrête de marcher.
  useEffect(() => () => onMove(0, 0), [onMove]);

  const follow = (e: PointerEvent) => {
    if (!center.current || !knob.current) return;
    const [dx, dy] = [e.clientX - center.current.x, e.clientY - center.current.y];
    const scale = Math.min(1, TRAVEL / (Math.hypot(dx, dy) || 1));
    knob.current.style.transform = `translate(${dx * scale}px, ${dy * scale}px)`;
    onMove((dx * scale) / TRAVEL, (-dy * scale) / TRAVEL);
  };
  const stop = () => {
    center.current = null;
    if (knob.current) knob.current.style.transform = '';
    onMove(0, 0);
  };
  return (
    <div
      className="manette"
      onPointerDown={(e) => {
        e.currentTarget.setPointerCapture(e.pointerId);
        const r = e.currentTarget.getBoundingClientRect();
        center.current = { x: r.left + r.width / 2, y: r.top + r.height / 2 };
        follow(e);
      }}
      onPointerMove={follow}
      onPointerUp={stop}
      onPointerCancel={stop}
    >
      <i ref={knob} />
    </div>
  );
}
