import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { WalkKeys } from './WalkKeys';

class FakeElement extends EventTarget {
  constructor(readonly tagName = 'BODY', readonly isContentEditable = false) { super(); }
}

const actions = { active: vi.fn(() => true), leave: vi.fn(), door: vi.fn() };
let page: EventTarget, keys: WalkKeys, dialog: object | null;
const press = (type: 'keydown' | 'keyup', code: string, target: EventTarget = new FakeElement(), more = {}) => {
  const event = Object.assign(new Event(type, { cancelable: true }), { code, repeat: false, metaKey: false, ctrlKey: false, altKey: false, ...more });
  Object.defineProperty(event, 'target', { value: target });
  page.dispatchEvent(event);
  return event;
};

beforeEach(() => {
  page = new EventTarget();
  dialog = null;
  vi.stubGlobal('window', page);
  vi.stubGlobal('document', { querySelector: (selector: string) => (selector === 'dialog[open]' ? dialog : null) });
  vi.stubGlobal('HTMLElement', FakeElement);
  vi.clearAllMocks();
  actions.active.mockReturnValue(true);
  keys = new WalkKeys(actions);
});
afterEach(() => {
  keys.dispose();
  vi.unstubAllGlobals();
});

describe('se promener au clavier', () => {
  test('les flèches suffisent : avancer, reculer et tourner la tête', () => {
    press('keydown', 'ArrowUp');
    press('keydown', 'ArrowLeft');
    expect([keys.input.forward, keys.input.strafe, keys.turn]).toEqual([1, 0, 1]);
    press('keyup', 'ArrowUp');
    press('keyup', 'ArrowLeft');
    press('keydown', 'ArrowRight');
    expect([keys.input.forward, keys.input.strafe, keys.turn]).toEqual([0, 0, -1]);
  });

  test('ZQSD marche aussi de côté, sans tourner', () => {
    press('keydown', 'KeyW');
    press('keydown', 'KeyA');
    expect([keys.input.forward, keys.input.strafe, keys.turn]).toEqual([1, -1, 0]);
  });

  test('une touche tenue s’arrête quand la page perd le focus', () => {
    press('keydown', 'ArrowRight');
    page.dispatchEvent(new Event('blur'));
    expect(keys.turn).toBe(0);
  });

  test('Échap ressort, E ouvre une porte une seule fois par appui', () => {
    press('keydown', 'KeyE');
    press('keydown', 'KeyE', undefined, { repeat: true });
    press('keydown', 'Escape');
    expect([actions.door.mock.calls.length, actions.leave.mock.calls.length]).toEqual([1, 1]);
  });

  test('l’Échap qui arrête la marche est pris : il ne ferme pas en plus le volet', () => {
    expect(press('keydown', 'Escape').defaultPrevented).toBe(true);
    actions.active.mockReturnValue(false);
    expect(press('keydown', 'Escape').defaultPrevented).toBe(false);
  });

  test('une fenêtre ouverte garde son Échap : elle se ferme, et la marche continue', () => {
    dialog = {};
    expect(press('keydown', 'Escape').defaultPrevented).toBe(false);
    press('keydown', 'KeyW');
    expect([actions.leave.mock.calls.length, keys.input.forward]).toEqual([0, 0]);
  });

  test('en écrivant dans un champ, ou vu d’en haut, rien ne bouge', () => {
    press('keydown', 'KeyW', new FakeElement('INPUT'));
    actions.active.mockReturnValue(false);
    const arrow = press('keydown', 'ArrowUp');
    expect([keys.input.forward, arrow.defaultPrevented]).toEqual([0, false]);
  });
});
