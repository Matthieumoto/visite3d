/** Clavier et joystick de la visite à pied : ZQSD (ou WASD), flèches, Maj pour courir. */
import type { WalkInput } from './walk';

const AHEAD = ['KeyW', 'ArrowUp'], BACK = ['KeyS', 'ArrowDown'], RIGHT = ['KeyD', 'ArrowRight'], LEFT = ['KeyA', 'ArrowLeft'], RUN = ['ShiftLeft', 'ShiftRight'];
/** Joystick poussé à fond : on court. */
const RUN_PUSH = 0.97;

export interface WalkKeyActions {
  active(): boolean;
  leave(): void;
  door(): void;
}

/** Vrai si l'on écrit dans un champ : les lettres ne doivent pas faire marcher. */
const isTyping = (target: EventTarget | null) => target instanceof HTMLElement && (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName));

export class WalkKeys {
  private readonly pressed = new Set<string>();
  private stick = { x: 0, y: 0 };

  constructor(private readonly actions: WalkKeyActions) {
    window.addEventListener('keydown', this.onDown);
    window.addEventListener('keyup', this.onUp);
    window.addEventListener('blur', this.reset);
  }

  /** `event.code` désigne la touche physique : WASD sur un clavier anglais, ZQSD sur un clavier français. */
  get input(): WalkInput {
    const on = (codes: readonly string[]) => (codes.some((c) => this.pressed.has(c)) ? 1 : 0);
    return {
      forward: on(AHEAD) - on(BACK) + this.stick.y,
      strafe: on(RIGHT) - on(LEFT) + this.stick.x,
      run: on(RUN) === 1 || Math.hypot(this.stick.x, this.stick.y) > RUN_PUSH,
    };
  }

  /** Joystick tactile, de -1 à 1. */
  setStick(x: number, y: number): void {
    this.stick = { x, y };
  }

  readonly reset = (): void => {
    this.pressed.clear();
    this.stick = { x: 0, y: 0 };
  };

  dispose(): void {
    window.removeEventListener('keydown', this.onDown);
    window.removeEventListener('keyup', this.onUp);
    window.removeEventListener('blur', this.reset);
  }

  private readonly onDown = (e: KeyboardEvent): void => {
    if (!this.actions.active() || isTyping(e.target) || e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.code === 'Escape') this.actions.leave();
    else if (e.code === 'KeyE' && !e.repeat) this.actions.door();
    else {
      if (e.code.startsWith('Arrow')) e.preventDefault();
      this.pressed.add(e.code);
    }
  };

  private readonly onUp = (e: KeyboardEvent): void => {
    this.pressed.delete(e.code);
  };
}
