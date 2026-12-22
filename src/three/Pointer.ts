/**
 * Souris et doigt sur la maison : un appui bref est un clic, un appui glissé tourne le regard (visite à pied) ou déplace
 * un meuble. Un seul pointeur à la fois ; l'orbite de la maquette reste gérée par OrbitControls.
 */
import { Vector2 } from 'three';

/** Au-delà de ce déplacement (px), ce n'est plus un clic. */
const CLICK_SLOP = { mouse: 5, touch: 12 };
/** Rotation du regard, en radians par pixel. */
const LOOK_SPEED = { mouse: 0.0042, touch: 0.0058 };

export interface PointerHost {
  /** Vrai pendant la visite à pied : glisser tourne le regard. */
  isWalking(): boolean;
  look(yaw: number, pitch: number): void;
  click(ndc: Vector2): void;
  /** Tente d'attraper un meuble sous le pointeur. Vrai si le glissé le concerne. */
  grab(ndc: Vector2): boolean;
  drag(ndc: Vector2): void;
  /** `cancelled` : le geste est interrompu, tout doit revenir comme avant. */
  release(cancelled: boolean): void;
}

interface Press {
  id: number;
  touch: boolean;
  startX: number;
  startY: number;
  x: number;
  y: number;
  moved: boolean;
  dragging: boolean;
}

export class Pointer {
  private press: Press | null = null;

  constructor(private readonly element: HTMLElement, private readonly host: PointerHost) {
    element.style.touchAction = 'none';
    element.addEventListener('pointerdown', this.onDown);
    element.addEventListener('pointermove', this.onMove);
    element.addEventListener('pointerup', this.onUp);
    element.addEventListener('pointercancel', this.onCancel);
    window.addEventListener('blur', this.cancel);
  }

  /** Position du pointeur en coordonnées d'écran normalisées (-1..1). */
  ndc({ clientX, clientY }: { clientX: number; clientY: number }): Vector2 {
    const r = this.element.getBoundingClientRect();
    return new Vector2(((clientX - r.left) / r.width) * 2 - 1, 1 - ((clientY - r.top) / r.height) * 2);
  }

  /** Abandonne le geste en cours. */
  readonly cancel = (): void => {
    const { press } = this;
    this.press = null;
    if (press?.dragging) this.host.release(true);
  };

  dispose(): void {
    this.cancel();
    this.element.removeEventListener('pointerdown', this.onDown);
    this.element.removeEventListener('pointermove', this.onMove);
    this.element.removeEventListener('pointerup', this.onUp);
    this.element.removeEventListener('pointercancel', this.onCancel);
    window.removeEventListener('blur', this.cancel);
  }

  private readonly onDown = (e: PointerEvent): void => {
    if (this.press) return this.pinch(this.press);
    if (e.button !== 0) return;
    // Avec une de ces touches, la souris fait glisser la vue (OrbitControls).
    const panning = e.shiftKey || e.ctrlKey || e.metaKey;
    const dragging = !panning && this.host.grab(this.ndc(e));
    this.press = { id: e.pointerId, touch: e.pointerType !== 'mouse', startX: e.clientX, startY: e.clientY, x: e.clientX, y: e.clientY, moved: false, dragging };
    if (dragging || this.host.isWalking()) this.element.setPointerCapture(e.pointerId);
  };

  /** Deuxième doigt : le visiteur veut zoomer. Un meuble tenu est rendu, sauf s'il a déjà commencé à glisser. */
  private pinch(press: Press): void {
    if (press.dragging && !press.moved) {
      press.dragging = false;
      this.host.release(true);
    }
    press.moved = true;
  }

  private readonly onMove = (e: PointerEvent): void => {
    const { press } = this;
    if (!press || press.id !== e.pointerId) return;
    // Écarts calculés ici : `movementX` n'est pas fiable sur iPhone.
    const [dx, dy] = [e.clientX - press.x, e.clientY - press.y];
    press.x = e.clientX;
    press.y = e.clientY;
    const slop = press.touch ? CLICK_SLOP.touch : CLICK_SLOP.mouse;
    if (Math.hypot(e.clientX - press.startX, e.clientY - press.startY) > slop) press.moved = true;
    if (press.dragging) {
      if (press.moved) this.host.drag(this.ndc(e));
    } else if (this.host.isWalking()) {
      const speed = press.touch ? LOOK_SPEED.touch : LOOK_SPEED.mouse;
      this.host.look(-dx * speed, -dy * speed);
    }
  };

  private readonly onUp = (e: PointerEvent): void => {
    const { press } = this;
    if (!press || press.id !== e.pointerId) return;
    this.press = null;
    if (press.dragging) this.host.release(false);
    if (!press.moved) this.host.click(this.ndc(e));
  };

  private readonly onCancel = (e: PointerEvent): void => {
    if (this.press?.id === e.pointerId) this.cancel();
  };
}
