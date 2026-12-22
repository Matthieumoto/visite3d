import { BoxGeometry, Group, Mesh, MeshStandardMaterial, PerspectiveCamera, Scene, Vector3, Vector4, type ShaderMaterial, type WebGLRenderer } from 'three';
import { describe, expect, test, vi } from 'vitest';
import { Mirrors, facingOf, reflected } from './mirrors';

const glass = new MeshStandardMaterial({ name: 'lib_mirror' });
const oak = new MeshStandardMaterial({ name: 'lib_oak' });

/** Miroir mural de 60 × 90 cm, face avant vers +Z, dans un cadre. */
function mirror(x: number, z: number, turn = 0, tilt = 0): Group {
  const node = new Group();
  const pane = new Mesh(new BoxGeometry(0.6, 0.9, 0.004), glass), frame = new Mesh(new BoxGeometry(0.66, 0.96, 0.02), oak);
  pane.position.set(0, 1.4, 0.012);
  frame.position.set(0, 1.4, 0);
  pane.rotation.x = tilt;
  node.add(pane, frame);
  node.position.set(x, 0, z);
  node.rotation.y = turn;
  node.updateMatrixWorld(true);
  return node;
}

function eye(x: number, z: number, toX: number, toZ: number): PerspectiveCamera {
  const camera = new PerspectiveCamera(66, 1.5, 0.05, 100);
  camera.position.set(x, 1.6, z);
  camera.lookAt(toX, 1.6, toZ);
  camera.updateMatrixWorld(true);
  return camera;
}

/** Écran de 900 × 600 px, sur un appareil qui en met deux par point. */
function setup(count = 1) {
  const render = vi.fn(), copy = vi.fn(), screen = { width: 900, height: 600 };
  let corner = new Vector4(0, 0, 450, 300);
  const renderer = {
    render, copyFramebufferToTexture: copy, getPixelRatio: () => 2, setScissor: vi.fn(), setScissorTest: vi.fn(),
    getDrawingBufferSize: (v: { set(x: number, y: number): unknown }) => v.set(screen.width, screen.height),
    getViewport: (v: Vector4) => v.copy(corner), setViewport: (v: Vector4) => { corner = v.clone(); },
  } as unknown as WebGLRenderer;
  return { render, copy, screen, corner: () => corner.toArray(), mirrors: new Mirrors(renderer, new Scene(), { count, scale: 0.5 }) };
}

const paneOf = (node: Group) => node.children[0] as Mesh;
const isAlive = (node: Group) => paneOf(node).material !== glass && (paneOf(node).material as MeshStandardMaterial).type === 'ShaderMaterial';

describe('plan d’un miroir', () => {
  test('la face avant, même si la vitre a un dos', () => {
    const node = mirror(2, 0, Math.PI / 2);
    const { point, normal } = facingOf(paneOf(node), node)!;
    expect(normal.toArray().map((v) => Math.round(v * 1000) / 1000)).toEqual([0, 0, 1]);
    expect(point.y).toBeCloseTo(1.4);
    expect(point.z).toBeCloseTo(0.014);
  });

  test('un miroir appuyé au mur regarde un peu vers le haut', () => {
    const node = mirror(0, 0, 0, -0.1);
    const { normal } = facingOf(paneOf(node), node)!;
    expect(normal.y).toBeCloseTo(Math.sin(0.1), 3);
    expect(normal.z).toBeCloseTo(Math.cos(0.1), 3);
  });
});

describe('œil reflété', () => {
  test('ce qu’on voit dans le miroir suit la loi du reflet', () => {
    const camera = eye(1, 3, 0, 0), point = new Vector3(0, 1.4, 0), normal = new Vector3(0, 0, 1);
    const twin = reflected(camera, point, normal, new PerspectiveCamera());
    expect(twin.position.toArray().map((v) => Math.round(v * 1e6) / 1e6)).toEqual([1, 1.6, -3]);
    // Un point de la glace est vu dans la même direction, au signe près, par l'œil et par son reflet.
    const spot = new Vector3(0.2, 1.3, 0);
    const seen = spot.clone().sub(camera.position).reflect(normal).normalize();
    expect(seen.distanceTo(spot.clone().sub(twin.position).normalize())).toBeLessThan(1e-6);
    // Les deux images se superposent, retournées de gauche à droite.
    const a = spot.clone().project(camera), b = spot.clone().applyMatrix4(twin.matrixWorldInverse).applyMatrix4(camera.projectionMatrix);
    expect([b.x, b.y]).toEqual([expect.closeTo(-a.x, 5), expect.closeTo(a.y, 5)]);
  });

  test('une vue décalée par un panneau ouvert garde des images superposées', () => {
    const camera = eye(1, 3, 0, 0), point = new Vector3(0, 1.4, 0), normal = new Vector3(0, 0, 1);
    camera.setViewOffset(900, 600, -180, 40, 900, 600);
    const twin = reflected(camera, point, normal, new PerspectiveCamera());
    const spot = new Vector3(0.2, 1.3, 0);
    const a = spot.clone().project(camera), b = spot.clone().applyMatrix4(twin.matrixWorldInverse).applyMatrix4(twin.projectionMatrix);
    expect([b.x, b.y]).toEqual([expect.closeTo(-a.x, 5), expect.closeTo(a.y, 5)]);
  });
});

describe('miroirs de la maison', () => {
  test('seul le plus grand à l’écran est calculé ; les autres se contentent d’un reflet uni', () => {
    const { mirrors, render } = setup();
    const near = mirror(0, 0), far = mirror(1.5, -3);
    mirrors.collect([near, far]);
    mirrors.render(eye(0.3, 2, 0, 0), true);
    expect(render).toHaveBeenCalledTimes(1);
    expect([isAlive(near), isAlive(far)]).toEqual([true, false]);
    mirrors.render(eye(1.5, -1.8, 1.5, -3), true);
    expect([isAlive(near), isAlive(far)]).toEqual([false, true]);
  });

  test('rien à calculer de dos, hors champ, caché, ou en vue d’en haut', () => {
    const { mirrors, render } = setup();
    const node = mirror(0, 0);
    mirrors.collect([node]);
    mirrors.render(eye(0, -2, 0, 0), true);
    mirrors.render(eye(0, 2, 0, 5), true);
    mirrors.render(eye(0, 2, 0, 0), false);
    node.visible = false;
    mirrors.render(eye(0, 2, 0, 0), true);
    expect(render).not.toHaveBeenCalled();
    expect(isAlive(node)).toBe(false);
  });

  test('le miroir ne se dessine pas dans son propre reflet, puis il réapparaît', () => {
    const { mirrors, render } = setup();
    const node = mirror(0, 0);
    let during: boolean | null = null;
    render.mockImplementation(() => { during = paneOf(node).visible; });
    mirrors.collect([node]);
    mirrors.render(eye(0, 2, 0, 0), true);
    expect([during, paneOf(node).visible]).toEqual([false, true]);
  });

  test('un miroir vu dans un autre garde son reflet uni', () => {
    const { mirrors, render } = setup(2);
    const front = mirror(0, 0), side = mirror(-1.2, 1.2, Math.PI / 2);
    const seen: boolean[] = [];
    render.mockImplementation(() => { seen.push(isAlive(front), isAlive(side)); });
    mirrors.collect([front, side]);
    const camera = eye(0.6, 2.6, -0.5, 0.6);
    mirrors.render(camera, true);
    mirrors.render(camera, true);
    expect(seen).toEqual(Array(8).fill(false));
    expect([isAlive(front), isAlive(side)]).toEqual([true, true]);
  });

  test('le reflet se dessine dans un coin de l’écran, puis se copie ; l’écran retrouve sa taille', () => {
    const { mirrors, render, copy, screen, corner } = setup();
    const node = mirror(0, 0), drawn: number[][] = [];
    render.mockImplementation(() => { drawn.push(corner()); });
    mirrors.collect([node]);
    mirrors.render(eye(0, 2, 0, 0), true);
    expect([drawn, corner()]).toEqual([[[0, 0, 225, 150]], [0, 0, 450, 300]]);
    const image = copy.mock.calls[0][0];
    expect([image.image.width, image.image.height]).toEqual([450, 300]);
    expect((paneOf(node).material as ShaderMaterial).uniforms.reflection.value).toBe(image);

    mirrors.render(eye(0, 2, 0, 0), true);
    expect(copy.mock.calls[1][0]).toBe(image);
    Object.assign(screen, { width: 600, height: 900 });
    mirrors.render(eye(0, 2, 0, 0), true);
    expect(copy.mock.calls[2][0].image).toMatchObject({ width: 300, height: 450 });
  });

  test('un meuble repeint ou retiré rend sa matière', () => {
    const { mirrors } = setup();
    const node = mirror(0, 0);
    mirrors.collect([node]);
    mirrors.render(eye(0, 2, 0, 0), true);
    mirrors.collect([]);
    expect(paneOf(node).material).toBe(glass);
    mirrors.collect([node]);
    mirrors.dispose();
    expect(paneOf(node).material).toBe(glass);
  });
});
