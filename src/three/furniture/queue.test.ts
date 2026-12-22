import { describe, expect, test } from 'vitest';
import { LoadQueue } from './queue';

/** File de test : chaque fichier attend qu'on le laisse finir. */
function setup(width = 2, finished: (file: string, result: string) => void = () => {}) {
  const started: string[] = [], finish = new Map<string, () => void>();
  const queue = new LoadQueue<string>((file) => {
    started.push(file);
    return new Promise((done) => { finish.set(file, () => done(file.toUpperCase())); });
  }, finished, width);
  const end = async (file: string) => {
    finish.get(file)!();
    await new Promise((r) => setTimeout(r));
  };
  return { queue, started, end };
}

describe('LoadQueue', () => {
  test('quelques fichiers à la fois, dans l’ordre demandé', async () => {
    const { queue, started, end } = setup();
    queue.ask(['a', 'b', 'c', 'd']);
    expect(started).toEqual(['a', 'b']);
    await end('b');
    expect(started).toEqual(['a', 'b', 'c']);
    await end('a');
    await end('c');
    expect(started).toEqual(['a', 'b', 'c', 'd']);
  });

  test('la dernière demande passe devant : c’est elle que le visiteur attend', async () => {
    const { queue, started, end } = setup(1);
    queue.ask(['a', 'b', 'c']);
    queue.ask(['z']);
    await end('a');
    await end('z');
    expect(started).toEqual(['a', 'z', 'b']);
  });

  test('redemander un fichier le remonte, sans jamais le charger deux fois', async () => {
    const { queue, started, end } = setup(1);
    queue.ask(['a', 'b', 'c', 'd']);
    queue.ask(['d', 'a', 'c']);
    for (const file of ['a', 'd', 'c', 'b']) await end(file);
    expect(started).toEqual(['a', 'd', 'c', 'b']);
  });

  test('un fichier peut être redemandé dès qu’il est fini', async () => {
    const seen: string[] = [];
    const { queue, started, end } = setup(1, (file, result) => {
      seen.push(result);
      if (seen.length < 3) queue.ask([file]);
    });
    queue.ask(['a', 'b']);
    for (const file of ['a', 'a', 'a', 'b']) await end(file);
    expect([seen, started]).toEqual([['A', 'A', 'A', 'B'], ['a', 'a', 'a', 'b']]);
  });

  test('une file vidée ne lance plus rien, et dit ce qu’elle abandonne', async () => {
    const { queue, started, end } = setup(1);
    queue.ask(['a', 'b', 'c']);
    expect(queue.clear()).toEqual(['b', 'c']);
    await end('a');
    expect(started).toEqual(['a']);
  });
});
