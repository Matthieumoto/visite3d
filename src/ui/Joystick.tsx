import { useRef } from 'react';

/** Joystick tactile pour la visite à pied sur mobile. */
export function Joystick({ onMove }: { onMove: (x: number, y: number) => void }) {
  const knob = useRef<HTMLDivElement>(null);
  const origin = useRef<{ x: number; y: number } | null>(null);
  const R = 44;

  const update = (e: React.PointerEvent) => {
    if (!origin.current || !knob.current) return;
    let dx = e.clientX - origin.current.x;
    let dy = e.clientY - origin.current.y;
    const d = Math.hypot(dx, dy);
    if (d > R) { dx = (dx / d) * R; dy = (dy / d) * R; }
    knob.current.style.transform = `translate(${dx}px, ${dy}px)`;
    onMove(dx / R, -dy / R);
  };

  return (
    <div
      className="joystick glass"
      onPointerDown={(e) => {
        e.currentTarget.setPointerCapture(e.pointerId);
        const r = e.currentTarget.getBoundingClientRect();
        origin.current = { x: r.left + r.width / 2, y: r.top + r.height / 2 };
        update(e);
      }}
      onPointerMove={update}
      onPointerUp={() => {
        origin.current = null;
        if (knob.current) knob.current.style.transform = '';
        onMove(0, 0);
      }}
    >
      <div ref={knob} className="knob" />
    </div>
  );
}
