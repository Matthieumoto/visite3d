/**
 * File de chargement : quelques fichiers à la fois, les plus pressés d'abord. Tout demander d'un coup sur un réseau lent fait
 * tout arriver en même temps, à la fin : le visiteur attendrait les couverts du tiroir pour voir le jardin.
 */
export class LoadQueue<T> {
  private waiting: readonly string[] = [];
  private readonly running = new Set<string>();

  /** `load` ne doit jamais échouer. `finished` peut redemander le même fichier. `width` : combien de fichiers à la fois. */
  constructor(
    private readonly load: (file: string) => Promise<T>,
    private readonly finished: (file: string, result: T) => void,
    private readonly width: number,
  ) {}

  /** Demande des fichiers, du plus pressé au moins pressé. Ils passent devant ceux qui attendent déjà. */
  ask(files: readonly string[]): void {
    const asked = new Set(files.filter((f) => !this.running.has(f)));
    this.waiting = [...asked, ...this.waiting.filter((f) => !asked.has(f))];
    this.next();
  }

  /** Oublie ce qui n'a pas commencé, et le rend. */
  clear(): readonly string[] {
    const { waiting } = this;
    this.waiting = [];
    return waiting;
  }

  private next(): void {
    while (this.running.size < this.width && this.waiting.length) {
      const [file, ...rest] = this.waiting;
      this.waiting = rest;
      this.running.add(file);
      void this.load(file).then((result) => {
        this.running.delete(file);
        this.finished(file, result);
        this.next();
      });
    }
  }
}
