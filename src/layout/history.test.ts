import { describe, expect, test } from 'vitest';
import { amend, begin, cancel, canRedo, canUndo, createHistory, end, HISTORY_LIMIT, record, redo, undo } from './history';

describe('annuler et rétablir', () => {
  test('chaque changement est une étape, dans les deux sens', () => {
    const h = record(record(createHistory('a'), 'b'), 'c');
    expect(undo(h).present).toBe('b');
    expect(undo(undo(h)).present).toBe('a');
    expect(redo(undo(h)).present).toBe('c');
    expect([canUndo(h), canRedo(h), canUndo(createHistory('a')), canRedo(undo(h))]).toEqual([true, false, false, true]);
  });

  test('sans étape, annuler et rétablir ne font rien', () => {
    const h = createHistory('a');
    expect(undo(h)).toBe(h);
    expect(redo(h)).toBe(h);
    expect(record(h, 'a')).toBe(h);
  });

  test('un nouveau changement après une annulation efface ce qui était à rétablir', () => {
    const h = record(undo(record(createHistory('a'), 'b')), 'c');
    expect(canRedo(h)).toBe(false);
    expect(undo(h).present).toBe('a');
  });

  test('garde 50 étapes au plus : les plus anciennes sont oubliées', () => {
    let h = createHistory(0);
    for (let i = 1; i <= HISTORY_LIMIT + 20; i++) h = record(h, i);
    let steps = 0;
    while (canUndo(h)) { h = undo(h); steps += 1; }
    expect(HISTORY_LIMIT).toBe(50);
    expect(steps).toBe(50);
    expect(h.present).toBe(20);
  });
});

describe('corriger la dernière étape', () => {
  test('la valeur change sans étape de plus, et rien ne reste à rétablir', () => {
    const h = amend(record(createHistory('a'), 'b'), 'c');
    expect(h.present).toBe('c');
    expect(undo(h).present).toBe('a');
    expect(canRedo(amend(undo(record(record(createHistory('a'), 'b'), 'c')), 'd'))).toBe(false);
    expect(amend(h, 'c')).toBe(h);
  });
});

describe('gestes (glisser)', () => {
  test('un glisser de cent mouvements est une seule étape', () => {
    let h = begin(createHistory(0));
    for (let i = 1; i <= 100; i++) h = record(h, i);
    h = end(h);
    expect(h.present).toBe(100);
    expect(undo(h).present).toBe(0);
    expect(redo(undo(h)).present).toBe(100);
  });

  test('un geste sans effet ne crée pas d’étape, même s’il est passé par ailleurs', () => {
    const start = record(createHistory({ v: 0 }), { v: 1 });
    const same = (a: { v: number }, b: { v: number }) => a.v === b.v;
    const back = end(record(record(begin(start), { v: 5 }), { v: 1 }), same);
    expect(undo(back).present).toEqual({ v: 0 });
    expect(end(begin(start))).toEqual(start);
  });

  test('commencer deux fois ou finir sans commencer ne casse rien', () => {
    const h = end(record(begin(record(begin(createHistory(0)), 1)), 2));
    expect(undo(h).present).toBe(0);
    expect(end(h)).toBe(h);
  });

  test('annuler en plein geste revient à son début', () => {
    const h = undo(record(begin(record(createHistory(0), 1)), 2));
    expect(h.present).toBe(1);
    expect(undo(h).present).toBe(0);
    expect(redo(h).present).toBe(2);
  });

  test('abandonner un geste remet tout comme avant, sans laisser d’étape', () => {
    const start = undo(record(record(createHistory(0), 1), 2));
    const h = cancel(record(record(begin(start), 7), 8));
    expect(h).toEqual(start);
    expect(cancel(h)).toBe(h);
  });
});
