/** Faire défiler une bande en la tirant à la souris, avec un peu d'élan au lâcher. Au doigt, le navigateur le fait déjà. */
import { useEffect, useRef, type PointerEvent } from 'react';

/** Part de la vitesse gardée chaque milliseconde, et vitesse où la bande s'arrête (px par ms). */
const GLIDE = { keep: 0.9965, stop: 0.02 };
/** Lâchée après une pause (ms), la bande reste où elle est. */
const PAUSE = 70;

interface Hold {
  /** Où la souris tenait la bande, et le défilement à ce moment-là : partir de là évite de perdre un bout de pixel à chaque pas. */
  readonly from: number;
  readonly scrolled: number;
  x: number;
  at: number;
  /** Vitesse de la bande (px par ms). */
  speed: number;
}
interface DragScroll {
  onPointerDown: (e: PointerEvent<HTMLElement>) => void;
  onPointerMove: (e: PointerEvent<HTMLElement>) => void;
  onPointerUp: (e: PointerEvent<HTMLElement>) => void;
  onPointerCancel: () => void;
}

export function useDragScroll(): DragScroll {
  const hold = useRef<Hold | null>(null);
  const frame = useRef(0);
  useEffect(() => () => cancelAnimationFrame(frame.current), []);

  function glide(band: HTMLElement, start: number) {
    let [speed, last] = [start, performance.now()];
    const next = (now: number) => {
      const dt = Math.max(0, now - last);
      last = now;
      speed *= GLIDE.keep ** dt;
      band.scrollLeft += speed * dt;
      if (Math.abs(speed) > GLIDE.stop) frame.current = requestAnimationFrame(next);
    };
    frame.current = requestAnimationFrame(next);
  }
  return {
    onPointerDown: (e) => {
      if (e.pointerType !== 'mouse' || e.button !== 0) return;
      cancelAnimationFrame(frame.current);
      e.currentTarget.setPointerCapture(e.pointerId);
      hold.current = { from: e.clientX, scrolled: e.currentTarget.scrollLeft, x: e.clientX, at: e.timeStamp, speed: 0 };
    },
    onPointerMove: (e) => {
      const last = hold.current;
      if (!last) return;
      const [moved, dt] = [last.x - e.clientX, Math.max(1, e.timeStamp - last.at)];
      e.currentTarget.scrollLeft = last.scrolled + last.from - e.clientX;
      hold.current = { ...last, x: e.clientX, at: e.timeStamp, speed: 0.6 * (moved / dt) + 0.4 * last.speed };
    },
    onPointerUp: (e) => {
      const last = hold.current;
      hold.current = null;
      const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (last && !still && e.timeStamp - last.at < PAUSE) glide(e.currentTarget, last.speed);
    },
    onPointerCancel: () => { hold.current = null; },
  };
}
