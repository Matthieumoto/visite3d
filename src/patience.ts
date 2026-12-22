/** Attendre, mais pas indéfiniment. */

export const wait = (ms: number): Promise<void> => new Promise((done) => { setTimeout(done, ms); });

/** Rend la main dès que `work` est fini, ou au bout de `ms`. Le travail en retard continue. */
export const within = async (work: Promise<unknown>, ms: number): Promise<void> => {
  await Promise.race([work, wait(ms)]);
};
