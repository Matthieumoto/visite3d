import { afterEach, beforeEach, describe, expect, test, vi } from 'vitest';
import { within } from './patience';

beforeEach(() => { vi.useFakeTimers(); });
afterEach(() => { vi.useRealTimers(); });

/** `true` si la promesse est déjà tenue. */
const isDone = async (promise: Promise<unknown>): Promise<boolean> => {
  let done = false;
  void promise.then(() => { done = true; });
  await vi.advanceTimersByTimeAsync(0);
  return done;
};

describe('patience', () => {
  test('rend la main dès que le travail est fini', async () => {
    expect(await isDone(within(Promise.resolve(), 1000))).toBe(true);
  });

  test('n’attend pas un travail sans fin', async () => {
    const waiting = within(new Promise(() => {}), 1000);
    expect(await isDone(waiting)).toBe(false);
    await vi.advanceTimersByTimeAsync(1000);
    expect(await isDone(waiting)).toBe(true);
  });

  test('laisse passer l’erreur du travail', async () => {
    await expect(within(Promise.reject(new Error('panne')), 1000)).rejects.toThrow('panne');
  });
});
