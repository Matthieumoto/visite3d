/**
 * Clavier et joystick de la visite à pied. Les flèches suffisent à tout voir : avancer, reculer, tourner la tête.
 * ZQSD (ou WASD) marche aussi de côté, Maj fait courir.
 */
import type { WalkInput } from './walk';

const AHEAD = ['KeyW', 'ArrowUp'], BACK = ['KeyS', 'ArrowDown'], RIGHT = ['KeyD'], LEFT = ['KeyA'], RUN = ['ShiftLeft', 'ShiftRight'];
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
    return {
      forward: this.held(AHEAD) - this.held(BACK) + this.stick.y,
      strafe: this.held(RIGHT) - this.held(LEFT) + this.stick.x,
      run: this.held(RUN) === 1 || Math.hypot(this.stick.x, this.stick.y) > RUN_PUSH,
    };
  }

  /** Tête qui tourne : 1 vers la gauche, -1 vers la droite, 0 si l'on regarde droit devant. */
  get turn(): number {
    return this.held(['ArrowLeft']) - this.held(['ArrowRight']);
  }

  private held(codes: readonly string[]): 0 | 1 {
    return codes.some((c) => this.pressed.has(c)) ? 1 : 0;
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
    if (e.code === 'Escape') {
      // Pris ici : les raccourcis de la page n'ont pas à fermer aussi le volet.
      e.preventDefault();
      this.actions.leave();
    } else if (e.code === 'KeyE' && !e.repeat) this.actions.door();
    else {
      if (e.code.startsWith('Arrow')) e.preventDefault();
      this.pressed.add(e.code);
    }
  };

  private readonly onUp = (e: KeyboardEvent): void => {
    this.pressed.delete(e.code);
  };
}
