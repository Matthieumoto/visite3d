/**
 * Coupe du décor à la hauteur du corps, vue du dessus. Une face verticale devient un trait ; une face couchée
 * (dessous de marche, appui de fenêtre) devient une surface où l'on ne peut pas se tenir.
 * C'est ce qui arrête le joueur sur un garde-corps : chaque balustre donne ses traits, aucun rayon ne passe entre deux.
 */
import type { CollisionWorld } from './CollisionWorld';

/** Contact le plus enfoncé trouvé : profondeur, et direction pour en sortir. */
export interface Contact {
  depth: number;
  nx: number;
  nz: number;
}

/** En dessous, la face est verticale : un seul trait suffit. */
const VERTICAL_NORMAL_Y = 1e-3;
/** Une face posée pile sur la limite de la bande ne compte pas. */
const SKIN = 1e-4;
const TOUCH = 1e-9;

// Un triangle coupé par deux plans horizontaux a 5 sommets au plus.
const first = new Float64Array(24);
const second = new Float64Array(24);
const third = new Float64Array(24);

/** Garde la partie du polygone où (y - plan) x sens >= 0. Renvoie le nombre de sommets écrits. */
function clip(from: Float64Array, count: number, to: Float64Array, plane: number, sense: number): number {
  let n = 0;
  for (let i = 0; i < count; i++) {
    const a = i * 3;
    const b = ((i + 1) % count) * 3;
    const da = (from[a + 1] - plane) * sense;
    const db = (from[b + 1] - plane) * sense;
    if (da >= 0) {
      to[n * 3] = from[a];
      to[n * 3 + 1] = from[a + 1];
      to[n * 3 + 2] = from[a + 2];
      n++;
    }
    if (da >= 0 === db >= 0) continue;
    const u = da / (da - db);
    for (let k = 0; k < 3; k++) to[n * 3 + k] = from[a + k] + (from[b + k] - from[a + k]) * u;
    n++;
  }
  return n;
}

export class BandCut {
  /** Traits, 4 nombres chacun : ax, az, bx, bz. */
  private readonly lines: number[] = [];
  private lineCount = 0;
  /** Faces couchées : premier trait et nombre de traits de chacune. */
  private readonly faces: number[] = [];
  private faceCount = 0;

  clear(): void {
    this.lineCount = 0;
    this.faceCount = 0;
  }

  /** Ajoute la partie du triangle `t` comprise entre les hauteurs `low` et `high`. */
  add(world: CollisionWorld, t: number, low: number, high: number): void {
    for (let k = 0; k < 9; k++) first[k] = world.vertices[t * 9 + k];
    const cut = clip(first, 3, second, low + SKIN, 1);
    const count = cut ? clip(second, cut, third, high - SKIN, -1) : 0;
    if (count < 2) return;
    if (Math.abs(world.normalsY[t]) < VERTICAL_NORMAL_Y) this.addVertical(count);
    else this.addFace(count);
  }

  /** Le point est-il sous ou dans une face couchée ? */
  covers(x: number, z: number): boolean {
    for (let f = 0; f < this.faceCount; f++) if (this.isInside(this.faces[f * 2], this.faces[f * 2 + 1], x, z)) return true;
    return false;
  }

  /** Met à jour `hit` si un trait est plus enfoncé dans le disque que le contact déjà trouvé. */
  deepest(x: number, z: number, radius: number, hit: Contact): void {
    const l = this.lines;
    for (let i = 0; i < this.lineCount * 4; i += 4) {
      const dx = l[i + 2] - l[i];
      const dz = l[i + 3] - l[i + 1];
      const length2 = dx * dx + dz * dz;
      const u = length2 > 0 ? Math.min(1, Math.max(0, ((x - l[i]) * dx + (z - l[i + 1]) * dz) / length2)) : 0;
      const ox = x - l[i] - dx * u;
      const oz = z - l[i + 1] - dz * u;
      const gap = Math.hypot(ox, oz);
      if (radius - gap <= hit.depth) continue;
      hit.depth = radius - gap;
      if (gap > TOUCH) {
        hit.nx = ox / gap;
        hit.nz = oz / gap;
      } else {
        // Pile sur le trait : on sort perpendiculairement, d'un côté ou de l'autre.
        const length = Math.sqrt(length2) || 1;
        hit.nx = length2 > 0 ? -dz / length : 1;
        hit.nz = length2 > 0 ? dx / length : 0;
      }
    }
  }

  private addLine(a: number, b: number): void {
    const i = this.lineCount++ * 4;
    this.lines[i] = third[a * 3];
    this.lines[i + 1] = third[a * 3 + 2];
    this.lines[i + 2] = third[b * 3];
    this.lines[i + 3] = third[b * 3 + 2];
  }

  /** Vus du dessus, les sommets sont alignés : on garde les deux plus éloignés. */
  private addVertical(count: number): void {
    let [from, to, longest] = [0, 0, -1];
    for (let a = 0; a < count; a++) {
      for (let b = a + 1; b < count; b++) {
        const length = Math.abs(third[a * 3] - third[b * 3]) + Math.abs(third[a * 3 + 2] - third[b * 3 + 2]);
        if (length > longest) [from, to, longest] = [a, b, length];
      }
    }
    this.addLine(from, to);
  }

  private addFace(count: number): void {
    this.faces[this.faceCount * 2] = this.lineCount;
    this.faces[this.faceCount * 2 + 1] = count;
    this.faceCount++;
    for (let i = 0; i < count; i++) this.addLine(i, (i + 1) % count);
  }

  /** Polygone convexe : le point est du même côté de tous ses bords. */
  private isInside(start: number, count: number, x: number, z: number): boolean {
    const l = this.lines;
    let [left, right] = [false, false];
    for (let i = start * 4; i < (start + count) * 4; i += 4) {
      const side = (l[i + 2] - l[i]) * (z - l[i + 1]) - (l[i + 3] - l[i + 1]) * (x - l[i]);
      if (side > 0) left = true;
      if (side < 0) right = true;
      if (left && right) return false;
    }
    return left || right;
  }
}
