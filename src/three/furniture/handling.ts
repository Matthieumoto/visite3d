/**
 * Manipuler les meubles à la main : glisser avec le pointeur, déplacer, tourner.
 * Tout ce qui se passe dans un geste ne fait qu'une étape à annuler et une notification.
 */
import type { Raycaster } from 'three';
import type { Bodies } from '../../layout/arrangement';
import { bodyAt, type Body } from '../../layout/bodies';
import { CENTRED, dragged, grabAt, type Grab, type Ray } from '../../layout/drag';
import { normalizeDeg } from '../../layout/geometry';
import { refusalOf } from '../../layout/messages';
import { turned } from '../../layout/placement';
import type { LayoutSession } from '../../layout/session';
import { slideTo } from '../../layout/slide';
import { snapAngle } from '../../layout/snap';
import type { Move } from '../../layout/state';
import type { FurnitureDisplay } from './display';

const NO_TURN = 'Pas assez de place pour tourner ce meuble.';
const ON_WALL = 'Un objet accroché suit son mur : déplacez-le plutôt.';
/** Les places sont enregistrées au millimètre : un écart plus petit n'est pas un déplacement (m). */
const STILL = 5e-4;

interface Gesture {
  /** Ce qu'on voyait à son début. */
  readonly start: Bodies;
  /** Ouvert par `moveTo(…, false)` : `saveMove` le ferme. */
  readonly implicit: boolean;
  held: { readonly uid: string; readonly grab: Grab } | null;
}

export interface HandlingOptions {
  /** Enregistre et affiche la nouvelle place de l'objet tenu. */
  move(uid: string, move: Move): void;
  /** Note pourquoi l'action n'a pas pu se faire. */
  refuse(reason: string): void;
}

export class FurnitureHandling {
  private gesture: Gesture | null = null;
  /** Chargements qui attendent la fin du geste. */
  private waiting: (() => void)[] = [];
  private closed = false;

  constructor(private readonly display: FurnitureDisplay, private readonly session: LayoutSession, private readonly options: HandlingOptions) {}

  // ---------------------------------------------------------------- gestes

  /** Ce qu'on voyait au début du geste : ce qui est posé sur un meuble le suit à partir de là. */
  get start(): Bodies | null {
    return this.gesture?.start ?? null;
  }

  begin(implicit = false): void {
    this.end();   // un geste oublié (doigt perdu) est gardé, pas mélangé au suivant
    this.session.begin();
    this.gesture = { start: this.display.view.bodies, implicit, held: null };
    this.display.paused = true;
  }

  end(): void {
    if (!this.gesture) return;
    this.session.end();
    this.settle();
  }

  cancel(): void {
    if (!this.gesture) return;
    if (this.session.cancel()) void this.display.show();
    this.settle();
  }

  /** Il n'y a plus de geste : on prévient l'interface, et ce qui attendait peut se poser. */
  settle(): void {
    this.gesture = null;
    this.display.paused = false;
    this.display.flush();
    const ready = this.waiting;
    this.waiting = [];
    for (const go of ready) go();
  }

  /** Attend la fin du geste en cours : un meuble qui arrive pendant un glisser ne doit pas entrer dans la même étape. */
  async idle(): Promise<void> {
    while (this.gesture && !this.closed) await new Promise<void>((go) => { this.waiting.push(go); });
  }

  /** Page quittée : un déplacement en cours est gardé. */
  dispose(): void {
    this.closed = true;
    this.session.end();
    this.settle();
  }

  // ---------------------------------------------------------------- déplacer

  dragTo(uid: string, raycaster: Raycaster): boolean {
    const body = this.bodyOf(uid);
    const ray = body && this.display.stage.rayIn(body.level, raycaster);
    const result = ray && dragged(this.display.sceneSeen(body.level), body, ray, this.grabOf(body, ray));
    if (!result) return false;
    this.place(body, result.body);
    return result.reached;
  }

  moveTo(uid: string, x: number, z: number, save: boolean): boolean {
    const body = this.bodyOf(uid);
    if (!body || !Number.isFinite(x) || !Number.isFinite(z)) return false;
    if (!save && !this.gesture) this.begin(true);
    const next = slideTo(this.display.sceneAt(body.level), body, ...this.display.stage.toPlan(body.level, x, z));
    const moved = !!next && this.place(body, next);
    if (save) this.saveMove();
    return moved;
  }

  saveMove(): void {
    if (this.gesture?.implicit) this.end();
  }

  /** `rot` en degrés ; `snap` : au cran de 15° le plus proche. */
  turnTo(uid: string, rot: number, snap: boolean): boolean {
    const body = this.bodyOf(uid);
    if (!body || !Number.isFinite(rot)) return false;
    if (body.mount === 'wall') return this.refuse(ON_WALL);
    const angle = snap ? snapAngle(rot) : normalizeDeg(rot);
    const scene = this.display.sceneAt(body.level);
    const next = turned(scene, body, angle);
    if (next) return this.place(body, next);
    return this.refuse(refusalOf(scene, bodyAt(body, { ...body.pose, rot: angle }), this.display.labelOf) ?? NO_TURN);
  }

  // ---------------------------------------------------------------- interne

  private bodyOf(uid: string): Body | undefined {
    return this.display.view.bodies.get(uid);
  }

  private refuse(reason: string): false {
    this.options.refuse(reason);
    return false;
  }

  /** Comment l'objet est tenu : noté au premier mouvement du geste. Hors d'un geste, il se centre sous le pointeur. */
  private grabOf(body: Body, ray: Ray): Grab {
    if (!this.gesture) return CENTRED;
    if (this.gesture.held?.uid !== body.uid) this.gesture.held = { uid: body.uid, grab: grabAt(body, ray) };
    return this.gesture.held.grab;
  }

  /** Donne sa nouvelle place à un objet. Rend false s'il n'a pas bougé. */
  private place({ uid, mount, pose: was }: Body, { pose }: Body): boolean {
    const turns = pose.rot !== was.rot;
    const rises = (mount === 'wall' || mount === 'surface') && Math.abs(pose.z - was.z) > STILL;
    if (!turns && !rises && Math.hypot(pose.x - was.x, pose.y - was.y) <= STILL) return false;
    this.options.move(uid, { at: [pose.x, pose.y], ...(turns ? { rot: pose.rot } : {}), ...(rises ? { z: Math.max(0, pose.z) } : {}) });
    return true;
  }
}
