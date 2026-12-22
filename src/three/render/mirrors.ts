/**
 * Miroirs : la pièce s'y reflète vraiment. À chaque image de la visite à pied, on redessine la scène vue par l'œil reflété,
 * pour le miroir le plus grand à l'écran (deux sur un ordinateur). Les autres gardent un reflet uni.
 *
 * Le reflet se dessine dans un coin de l'écran, avant l'image, puis se copie. Dans une texture à part, il faudrait à la carte
 * graphique un second programme par matière : deux fois plus à préparer, et une saccade au premier miroir croisé.
 */
import {
  FramebufferTexture, Frustum, LinearFilter, Matrix4, MeshStandardMaterial, Plane, PerspectiveCamera, ShaderMaterial, Sphere, Vector2, Vector3, Vector4,
  type Material, type Mesh, type Object3D, type Scene, type WebGLRenderer,
} from 'three';

/** Matière des glaces dans le catalogue. */
const MIRROR = 'lib_mirror';
/** Au-delà, le reflet serait trop petit pour valoir son calcul (m). */
const FAR = 8;
/** Décale la coupe devant la glace : sans lui, un liseré apparaît au ras du cadre. */
const CLIP_BIAS = 0.003;

export interface MirrorOptions {
  /** Combien de reflets à la fois. */
  count: number;
  /** Finesse du reflet, par rapport à l'écran. */
  scale: number;
  /** Éclairage de la matière au repos. */
  patch?: (material: MeshStandardMaterial) => void;
}

/** Centre de la glace et direction où elle regarde, dans le repère du meuble. */
export interface Facing {
  point: Vector3;
  normal: Vector3;
  radius: number;
}

interface Pane extends Facing {
  mesh: Mesh;
  node: Object3D;
  /** Matière du catalogue, rendue quand le miroir n'est plus suivi. */
  own: Material | Material[];
}

interface Slot {
  /** Copie de l'écran, à la taille du reflet. */
  image: FramebufferTexture | null;
  material: ShaderMaterial;
  eye: PerspectiveCamera;
}

const VERTEX = /* glsl */ `
uniform mat4 textureMatrix;
varying vec4 vAt;
void main() {
  vAt = textureMatrix * vec4( position, 1.0 );
  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}
`;

/** Une glace renvoie un peu moins de lumière qu'elle n'en reçoit, à peine verdie. La copie de l'écran a déjà ses couleurs finales. */
const FRAGMENT = /* glsl */ `
uniform sampler2D reflection;
varying vec4 vAt;
void main() {
  gl_FragColor = vec4( texture2DProj( reflection, vAt ).rgb * vec3( 0.97, 0.98, 0.977 ), 1.0 );
}
`;

/** Face avant d'une glace : le plan qui rassemble le plus de surface vers l'avant du meuble. null si elle n'est pas plate. */
export function facingOf(mesh: Mesh, node: Object3D): Facing | null {
  const toNode = node.matrixWorld.clone().invert().multiply(mesh.matrixWorld);
  const position = mesh.geometry.getAttribute('position'), index = mesh.geometry.getIndex();
  const faces = new Map<string, { area: number; point: Vector3; normal: Vector3 }>();
  const [a, b, c] = [new Vector3(), new Vector3(), new Vector3()];
  let front = 0;
  for (let i = 0; i + 2 < (index?.count ?? position.count); i += 3) {
    [a, b, c].forEach((v, k) => v.fromBufferAttribute(position, index ? index.getX(i + k) : i + k).applyMatrix4(toNode));
    const middle = a.clone().add(b).add(c).divideScalar(3);
    const normal = b.clone().sub(a).cross(c.clone().sub(a));
    const area = normal.length() / 2;
    if (area === 0) continue;
    normal.divideScalar(area * 2);
    if (normal.z <= 0) continue;
    front += area;
    const key = normal.toArray().map((v) => Math.round(v * 20)).join();
    const face = faces.get(key) ?? { area: 0, point: new Vector3(), normal: new Vector3() };
    face.area += area;
    face.point.addScaledVector(middle, area);
    face.normal.addScaledVector(normal, area);
    faces.set(key, face);
  }
  const best = [...faces.values()].sort((p, q) => q.area - p.area)[0];
  if (!best || best.area < front / 2) return null;
  mesh.geometry.computeBoundingSphere();
  return { point: best.point.divideScalar(best.area), normal: best.normal.normalize(), radius: mesh.geometry.boundingSphere!.radius * toNode.getMaxScaleOnAxis() };
}

/** Place `twin` là où l'œil se verrait dans la glace. Tout est dans le repère du monde. */
export function reflected(camera: PerspectiveCamera, point: Vector3, normal: Vector3, twin: PerspectiveCamera): PerspectiveCamera {
  const eye = new Vector3().setFromMatrixPosition(camera.matrixWorld);
  const mirrored = (p: Vector3) => p.sub(point).reflect(normal).add(point);
  const turn = new Matrix4().extractRotation(camera.matrixWorld);
  const ahead = mirrored(new Vector3(0, 0, -1).applyMatrix4(turn).add(eye));
  twin.position.copy(mirrored(eye));
  twin.up.set(0, 1, 0).applyMatrix4(turn).reflect(normal);
  twin.lookAt(ahead);
  twin.far = camera.far;
  twin.updateMatrixWorld(true);
  twin.projectionMatrix.copy(camera.projectionMatrix);
  // Un panneau ouvert décale la vue de côté : dans la glace, ce décalage s'inverse comme le reste.
  twin.projectionMatrix.elements[8] *= -1;
  return twin;
}

/** Coupe tout ce qui est derrière la glace : le mur qui la porte cacherait la pièce (E. Lengyel, « Oblique View Frustum »). */
function clipBehind(twin: PerspectiveCamera, point: Vector3, normal: Vector3): void {
  const plane = new Plane().setFromNormalAndCoplanarPoint(normal, point).applyMatrix4(twin.matrixWorldInverse);
  const clip = new Vector4(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant);
  const m = twin.projectionMatrix.elements;
  const corner = new Vector4((Math.sign(clip.x) + m[8]) / m[0], (Math.sign(clip.y) + m[9]) / m[5], -1, (1 + m[10]) / m[14]);
  clip.multiplyScalar(2 / clip.dot(corner));
  [m[2], m[6], m[10], m[14]] = [clip.x, clip.y, clip.z + 1 - CLIP_BIAS, clip.w];
}

function isShown(o: Object3D | null): boolean {
  for (let node = o; node; node = node.parent) if (!node.visible) return false;
  return true;
}

export class Mirrors {
  private readonly slots: Slot[];
  /** Reflet uni d'un miroir qu'on ne calcule pas. */
  private readonly still = new MeshStandardMaterial({ name: 'mirror_still', color: '#c9d2d4', roughness: 0.3 });
  private panes: Pane[] = [];

  constructor(private readonly renderer: WebGLRenderer, private readonly scene: Scene, private readonly options: MirrorOptions) {
    this.slots = Array.from({ length: options.count }, () => ({
      image: null, eye: new PerspectiveCamera(),
      material: new ShaderMaterial({
        name: 'mirror', vertexShader: VERTEX, fragmentShader: FRAGMENT, uniforms: { reflection: { value: null }, textureMatrix: { value: new Matrix4() } },
      }),
    }));
  }

  /** Suit les glaces de ces meubles. À rappeler dès qu'un meuble change. */
  collect(nodes: Iterable<Object3D>): void {
    this.release();
    this.options.patch?.(this.still);
    for (const node of nodes) {
      node.updateWorldMatrix(true, true);
      node.traverse((o) => {
        const mesh = o as Mesh;
        if (!mesh.isMesh || (mesh.material as Material).name !== MIRROR) return;
        const facing = facingOf(mesh, node);
        if (!facing) return;
        this.panes.push({ ...facing, mesh, node, own: mesh.material });
        mesh.material = this.still;
      });
    }
  }

  /** Calcule les reflets, juste avant de dessiner la scène. `on` : visite à pied. */
  render(camera: PerspectiveCamera, on: boolean): void {
    if (on) camera.updateMatrixWorld();
    const chosen = on ? this.largest(camera) : [];
    // Un miroir vu dans un autre garde son reflet uni : son image, calculée pour l'œil du visiteur, y serait fausse.
    for (const pane of this.panes) pane.mesh.material = this.still;
    if (!chosen.length) return;
    const size = this.renderer.getDrawingBufferSize(new Vector2()).multiplyScalar(this.options.scale).ceil();
    this.inCorner(size, () => chosen.forEach((pane, i) => this.reflect(pane, this.slots[i]!, camera, size)));
    chosen.forEach((pane, i) => { pane.mesh.material = this.slots[i]!.material; });
  }

  dispose(): void {
    this.release();
    this.still.dispose();
    for (const { image, material } of this.slots) {
      image?.dispose();
      material.dispose();
    }
  }

  private release(): void {
    for (const { mesh, own } of this.panes) if (mesh.material === this.still || this.slots.some((s) => s.material === mesh.material)) mesh.material = own;
    this.panes = [];
  }

  /** Glaces tournées vers l'œil et dans le champ, de la plus grande à l'écran à la plus petite. */
  private largest(camera: PerspectiveCamera): Pane[] {
    const eye = new Vector3().setFromMatrixPosition(camera.matrixWorld);
    const view = new Frustum().setFromProjectionMatrix(new Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const scored = this.panes.flatMap((pane) => {
      const { point, normal } = placed(pane);
      const toEye = eye.clone().sub(point), distance = toEye.length();
      const facing = toEye.dot(normal) / distance;
      if (facing <= 0.02 || distance > FAR || !view.intersectsSphere(new Sphere(point, pane.radius)) || !isShown(pane.mesh)) return [];
      return [{ pane, size: (pane.radius / distance) ** 2 * facing }];
    });
    return scored.sort((a, b) => b.size - a.size).slice(0, this.slots.length).map(({ pane }) => pane);
  }

  /** Limite ce que dessine `draw` à un coin de l'écran. */
  private inCorner({ x, y }: Vector2, draw: () => void): void {
    const { renderer } = this;
    const whole = renderer.getViewport(new Vector4()), corner = new Vector4(0, 0, x, y).divideScalar(renderer.getPixelRatio());
    renderer.setViewport(corner);
    renderer.setScissor(corner);
    renderer.setScissorTest(true);
    try {
      draw();
    } finally {
      renderer.setScissorTest(false);
      renderer.setViewport(whole);
    }
  }

  private imageOf(slot: Slot, { x, y }: Vector2): FramebufferTexture {
    const { image } = slot;
    if (image && image.image.width === x && image.image.height === y) return image;
    image?.dispose();
    const fresh = slot.image = new FramebufferTexture(x, y);
    fresh.minFilter = fresh.magFilter = LinearFilter;
    slot.material.uniforms.reflection.value = fresh;
    return fresh;
  }

  private reflect(pane: Pane, slot: Slot, camera: PerspectiveCamera, size: Vector2): void {
    const { material, eye } = slot;
    const { mesh } = pane;
    const { point, normal } = placed(pane);
    reflected(camera, point, normal, eye);
    const matrix = material.uniforms.textureMatrix.value as Matrix4;
    matrix.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(eye.projectionMatrix).multiply(eye.matrixWorldInverse).multiply(mesh.matrixWorld);
    clipBehind(eye, point, normal);
    eye.projectionMatrixInverse.copy(eye.projectionMatrix).invert();

    mesh.visible = false;
    this.renderer.render(this.scene, eye);
    this.renderer.copyFramebufferToTexture(this.imageOf(slot, size));
    mesh.visible = true;
  }
}

/** Glace dans le repère du monde. */
function placed({ node, point, normal }: Pane): { point: Vector3; normal: Vector3 } {
  node.updateWorldMatrix(true, false);
  return { point: point.clone().applyMatrix4(node.matrixWorld), normal: normal.clone().transformDirection(node.matrixWorld) };
}
