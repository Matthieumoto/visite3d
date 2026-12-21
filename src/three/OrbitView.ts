/** La maison vue d'en haut : cadrage selon la vue, transitions douces, rotation lente de vitrine. */
import { MathUtils, MOUSE, PerspectiveCamera, TOUCH, Vector3, type Box3 } from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

const FOV = 42;
const TWEEN_SECONDS = 0.9;
/** D'où l'on regarde la maison par défaut : trois quarts, côté rue. */
const VIEWPOINT = new Vector3(0.75, 0.62, 1).normalize();
const DISTANCE = { model: 1.8, plan: 1.7 };

export interface Framing {
  bounds: Box3;
  plan: boolean;
  /** Hauteur ajoutée par la vue éclatée (0 si assemblée). */
  extra: number;
  /** Part de l'écran que les panneaux laissent libre, en hauteurs d'écran : [largeur, hauteur]. */
  free: [number, number];
}

interface Tween {
  fromPos: Vector3;
  toPos: Vector3;
  fromTarget: Vector3;
  toTarget: Vector3;
  t: number;
}

const ease = (t: number) => 1 - (1 - t) ** 3;

export class OrbitView {
  readonly controls: OrbitControls;
  private tween: Tween | null = null;
  private saved: { position: Vector3; target: Vector3 } | null = null;
  /** La maison est cadrée en entier, et personne n'a encore bougé la vue : on peut la recadrer sans gêner. */
  framed = false;

  constructor(private readonly camera: PerspectiveCamera, element: HTMLElement, private readonly calm: () => boolean) {
    const c = new OrbitControls(camera, element);
    c.enableDamping = true;
    c.dampingFactor = 0.08;
    c.maxPolarAngle = Math.PI / 2 - 0.03;
    c.minDistance = 3;
    c.maxDistance = 60;
    c.screenSpacePanning = false;
    c.mouseButtons = { LEFT: MOUSE.ROTATE, MIDDLE: MOUSE.DOLLY, RIGHT: MOUSE.PAN };
    c.touches = { ONE: TOUCH.ROTATE, TWO: TOUCH.DOLLY_PAN };
    c.addEventListener('start', () => {
      this.tween = null;
      this.framed = false;
    });
    this.controls = c;
  }

  get fov(): number {
    return FOV;
  }

  set enabled(on: boolean) {
    this.controls.enabled = on;
  }

  setAutoRotate(on: boolean): void {
    this.controls.autoRotate = on && !this.calm();
    this.controls.autoRotateSpeed = 0.7;
  }

  /** Cadre la maison, d'un coup ou en douceur. */
  frame({ bounds, plan, extra, free: [width, height] }: Framing, animate: boolean): void {
    if (bounds.isEmpty()) return;
    const target = bounds.getCenter(new Vector3());
    const size = bounds.getSize(new Vector3());
    const radius = Math.max(size.x, size.z, size.y + extra) / 2;
    const fit = radius / Math.tan(MathUtils.degToRad(FOV / 2)) / Math.max(0.2, Math.min(height, width * 0.9));
    target.y = plan ? bounds.min.y : target.y + extra / 2;
    const position = plan
      ? target.clone().add(new Vector3(0, fit * DISTANCE.plan, 0.01))
      : target.clone().addScaledVector(VIEWPOINT, fit * DISTANCE.model);
    this.go(position, target, animate);
    this.framed = true;
  }

  /** Va regarder un point précis (une pièce, un meuble). */
  go(position: Vector3, target: Vector3, animate: boolean): void {
    this.framed = false;
    if (animate && !this.calm()) {
      this.tween = { fromPos: this.camera.position.clone(), toPos: position, fromTarget: this.controls.target.clone(), toTarget: target, t: 0 };
      return;
    }
    this.tween = null;
    this.camera.position.copy(position);
    this.controls.target.copy(target);
    this.controls.update();
  }

  /** Avant la visite à pied : retient le point de vue. */
  leave(): void {
    this.saved = { position: this.camera.position.clone(), target: this.controls.target.clone() };
    this.tween = null;
    this.enabled = false;
  }

  /** Retour de visite : reprend le point de vue retenu. */
  back(): void {
    this.enabled = true;
    if (!this.saved) return;
    this.camera.position.copy(this.saved.position);
    this.controls.target.copy(this.saved.target);
    this.controls.update();
  }

  update(dt: number): void {
    if (this.tween) {
      const tw = this.tween;
      tw.t = Math.min(1, tw.t + dt / TWEEN_SECONDS);
      const e = ease(tw.t);
      this.camera.position.lerpVectors(tw.fromPos, tw.toPos, e);
      this.controls.target.lerpVectors(tw.fromTarget, tw.toTarget, e);
      if (tw.t >= 1) this.tween = null;
    }
    this.controls.update();
  }

  dispose(): void {
    this.controls.dispose();
  }
}
