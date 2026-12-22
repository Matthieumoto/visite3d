import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { Pointer, type PointerHost } from './Pointer';

/** Juste ce que `Pointer` lit du canvas : 100 × 100 px. */
class FakeCanvas extends EventTarget {
  readonly style = {} as CSSStyleDeclaration;
  readonly setPointerCapture = vi.fn();
  getBoundingClientRect() {
    return { left: 0, top: 0, width: 100, height: 100 } as DOMRect;
  }
}

interface Finger { id?: number; x?: number; y?: number; type?: string; shift?: boolean }

let canvas: FakeCanvas, pointer: Pointer;
const host = { isWalking: vi.fn(() => false), look: vi.fn(), click: vi.fn(), grab: vi.fn(() => true), drag: vi.fn(), release: vi.fn() } satisfies PointerHost;
const send = (type: string, { id = 1, x = 50, y = 50, type: pointerType = 'touch', shift = false }: Finger = {}) =>
  canvas.dispatchEvent(Object.assign(new Event(type), { pointerId: id, pointerType, clientX: x, clientY: y, button: 0, shiftKey: shift, ctrlKey: false, metaKey: false }));

beforeEach(() => {
  vi.stubGlobal('window', new EventTarget());
  vi.clearAllMocks();
  host.grab.mockReturnValue(true);
  host.isWalking.mockReturnValue(false);
  canvas = new FakeCanvas();
  pointer = new Pointer(canvas as unknown as HTMLElement, host);
});
afterEach(() => {
  pointer.dispose();
  vi.unstubAllGlobals();
});

describe('un doigt sur le meuble choisi', () => {
  test('glisser le déplace, lâcher le pose', () => {
    send('pointerdown');
    send('pointermove', { x: 80 });
    send('pointerup', { x: 80 });
    expect(host.drag).toHaveBeenCalledTimes(1);
    expect(host.release.mock.calls).toEqual([[false]]);
    expect(host.click).not.toHaveBeenCalled();
  });

  test('un appui bref reste un clic', () => {
    send('pointerdown');
    send('pointermove', { x: 53 });
    send('pointerup', { x: 53 });
    expect(host.drag).not.toHaveBeenCalled();
    expect(host.click).toHaveBeenCalledTimes(1);
  });

  test('un deuxième doigt avant tout glissé : c’est un zoom, le meuble est rendu et ne bouge pas', () => {
    send('pointerdown');
    send('pointerdown', { id: 2, x: 20 });
    expect(host.release.mock.calls).toEqual([[true]]);
    send('pointermove', { x: 90 });
    send('pointerup', { x: 90 });
    send('pointerup', { id: 2 });
    expect(host.drag).not.toHaveBeenCalled();
    expect(host.click).not.toHaveBeenCalled();
    expect(host.release).toHaveBeenCalledTimes(1);
  });

  test('un deuxième doigt pendant le glissé ne l’interrompt pas', () => {
    send('pointerdown');
    send('pointermove', { x: 80 });
    send('pointerdown', { id: 2, x: 20 });
    send('pointermove', { x: 90 });
    send('pointerup', { x: 90 });
    expect(host.drag).toHaveBeenCalledTimes(2);
    expect(host.release.mock.calls).toEqual([[false]]);
  });
});

test('Majuscule enfoncée, la souris fait glisser la vue, pas le meuble', () => {
  send('pointerdown', { type: 'mouse', shift: true });
  expect(host.grab).not.toHaveBeenCalled();
});

test('à pied, le doigt tourne le regard ; un deuxième doigt empêche seulement le clic', () => {
  host.grab.mockReturnValue(false);
  host.isWalking.mockReturnValue(true);
  send('pointerdown');
  send('pointermove', { x: 52 });
  send('pointerdown', { id: 2 });
  send('pointerup', { x: 52 });
  expect(host.look).toHaveBeenCalledTimes(1);
  expect(host.click).not.toHaveBeenCalled();
});

test('fenêtre quittée en plein geste : tout revient comme avant', () => {
  send('pointerdown');
  send('pointermove', { x: 80 });
  window.dispatchEvent(new Event('blur'));
  expect(host.release.mock.calls).toEqual([[true]]);
});
