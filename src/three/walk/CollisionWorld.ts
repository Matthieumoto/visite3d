/**
 * Ce qui ne bouge pas dans la maison (murs, vitrages, garde-corps, escaliers, sols, plafonds, terrain),
 * en triangles aux coordonnées du monde, rangés dans une grille vue du dessus. Demander « qu'y a-t-il autour
 * du joueur ? » ne coûte que quelques cases, au lieu d'un lancer de rayon sur toute la maison.
 *
 * Usage : addMesh() pour chaque mesh, puis build(). Les battants de porte et les meubles n'y vont pas.
 */
import { Vector3, type Mesh, type Object3D } from 'three';
import { kindOf, resolveKind, type NodeKind } from '../conventions';

const CELL_SIZE = 0.5;
/** Au-delà, on agrandit les cases (terrain immense). */
const MAX_CELLS = 1_000_000;
/** Triangle plus petit que ça : ignoré (m², double de l'aire). */
const MIN_AREA = 1e-9;

export interface WorldBounds {
  minX: number;
  maxX: number;
  minY: number;
  maxY: number;
  minZ: number;
  maxZ: number;
}

export interface AddOptions {
  /** Vrai sol (plancher, marche, terrain), sur lequel on marche en priorité. Oui par défaut. */
  floor?: boolean;
}

const EMPTY: WorldBounds = { minX: 0, maxX: 0, minY: 0, maxY: 0, minZ: 0, maxZ: 0 };

export class CollisionWorld {
  /** 9 nombres par triangle (x, y, z de chaque sommet), valables après build(). */
  vertices = new Float32Array(0);
  /** Composante verticale de la normale de chaque triangle : 1 = sol, -1 = plafond, 0 = mur. */
  normalsY = new Float32Array(0);
  /** 1 si le triangle vient d'un vrai sol. Le dessus d'une plinthe ou d'un appui ne porte le joueur qu'à défaut. */
  isFloor = new Uint8Array(0);
  bounds: WorldBounds = EMPTY;
  /** Augmente à chaque build() : permet de savoir qu'un calcul gardé en mémoire est périmé. */
  version = 0;

  /** Triangles ajoutés, dans l'ordre, et pour chacun 1 si c'est un sol (source de build()). */
  private soup: number[] = [];
  private soupIsFloor: number[] = [];
  private minY = new Float32Array(0);
  private maxY = new Float32Array(0);
  private cell: number;
  private nx = 0;
  private nz = 0;
  /** Case c : triangles items[starts[c]] à items[starts[c + 1] - 1]. */
  private starts = new Uint32Array(1);
  private items = new Uint32Array(0);
  /** Dernière recherche où le triangle a été rendu : évite les doublons entre cases. */
  private seen = new Uint32Array(0);
  private search = 0;

  constructor(private readonly cellSize = CELL_SIZE) {
    this.cell = cellSize;
  }

  get triangleCount(): number {
    return this.normalsY.length;
  }

  get cellCount(): number {
    return this.nx * this.nz;
  }

  /** Ajoute un mesh. Sa `matrixWorld` doit être à jour. */
  addMesh(mesh: Mesh, { floor = true }: AddOptions = {}): void {
    const position = mesh.geometry.getAttribute('position');
    if (!position) return;
    const index = mesh.geometry.getIndex();
    const p = new Vector3();
    const points: number[] = [];
    for (let i = 0; i < position.count; i++) {
      p.fromBufferAttribute(position, i).applyMatrix4(mesh.matrixWorld);
      points.push(p.x, p.y, p.z);
    }
    // Un parent en miroir retourne les faces : on remet le dessus vers le haut.
    const flip = mesh.matrixWorld.determinant() < 0;
    this.addTriangles(points, index ? index.array : null, { floor, flip });
  }

  /** Ajoute des triangles bruts en coordonnées du monde. `flip` inverse leur sens (dessus ↔ dessous). */
  addTriangles(positions: ArrayLike<number>, index: ArrayLike<number> | null = null, { floor = true, flip = false }: AddOptions & { flip?: boolean } = {}): void {
    const count = index ? index.length : positions.length / 3;
    for (let i = 0; i + 2 < count; i += 3) {
      this.soupIsFloor.push(floor ? 1 : 0);
      const corners = flip ? [i, i + 2, i + 1] : [i, i + 1, i + 2];
      for (const corner of corners) {
        const v = (index ? index[corner] : corner) * 3;
        this.soup.push(positions[v], positions[v + 1], positions[v + 2]);
      }
    }
  }

  /** Construit la grille. À rappeler après tout ajout. */
  build(): void {
    this.readTriangles();
    this.layOutGrid();
    this.version++;
  }

  clear(): void {
    this.soup = [];
    this.soupIsFloor = [];
    this.build();
  }

  /**
   * Écrit dans `out` les triangles dont la boîte touche le volume donné, chacun une fois. Renvoie leur nombre
   * (`out` n'est pas raccourci : ne lire que les `n` premiers).
   */
  collect(minX: number, maxX: number, minZ: number, maxZ: number, minY: number, maxY: number, out: number[]): number {
    const b = this.bounds;
    if (!this.cellCount || maxX < b.minX || minX > b.maxX || maxZ < b.minZ || minZ > b.maxZ) return 0;
    const [ix0, ix1] = [this.column(minX), this.column(maxX)];
    const [iz0, iz1] = [this.row(minZ), this.row(maxZ)];
    const search = ++this.search;
    let n = 0;
    for (let iz = iz0; iz <= iz1; iz++) {
      for (let c = iz * this.nx + ix0; c <= iz * this.nx + ix1; c++) {
        for (let k = this.starts[c]; k < this.starts[c + 1]; k++) {
          const t = this.items[k];
          if (this.seen[t] === search) continue;
          this.seen[t] = search;
          if (this.maxY[t] >= minY && this.minY[t] <= maxY && this.touches(t, minX, maxX, minZ, maxZ)) out[n++] = t;
        }
      }
    }
    return n;
  }

  private touches(t: number, minX: number, maxX: number, minZ: number, maxZ: number): boolean {
    const v = this.vertices;
    const i = t * 9;
    return Math.max(v[i], v[i + 3], v[i + 6]) >= minX && Math.min(v[i], v[i + 3], v[i + 6]) <= maxX
      && Math.max(v[i + 2], v[i + 5], v[i + 8]) >= minZ && Math.min(v[i + 2], v[i + 5], v[i + 8]) <= maxZ;
  }

  private column(x: number): number {
    return Math.min(this.nx - 1, Math.max(0, Math.floor((x - this.bounds.minX) / this.cell)));
  }

  private row(z: number): number {
    return Math.min(this.nz - 1, Math.max(0, Math.floor((z - this.bounds.minZ) / this.cell)));
  }

  /** Garde les triangles non plats, calcule normales et bornes. */
  private readTriangles(): void {
    const s = this.soup;
    const kept: number[] = [];
    const normals: number[] = [];
    const floors: number[] = [];
    for (let i = 0; i < s.length; i += 9) {
      const [ux, uy, uz] = [s[i + 3] - s[i], s[i + 4] - s[i + 1], s[i + 5] - s[i + 2]];
      const [vx, vy, vz] = [s[i + 6] - s[i], s[i + 7] - s[i + 1], s[i + 8] - s[i + 2]];
      const [nx, ny, nz] = [uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx];
      const length = Math.hypot(nx, ny, nz);
      // Un sommet illisible ou infini rendrait la grille entière inutilisable.
      if (!(length > MIN_AREA && length < Number.POSITIVE_INFINITY)) continue;
      normals.push(ny / length);
      floors.push(this.soupIsFloor[i / 9]);
      for (let k = 0; k < 9; k++) kept.push(s[i + k]);
    }
    this.vertices = new Float32Array(kept);
    this.normalsY = new Float32Array(normals);
    this.isFloor = new Uint8Array(floors);
    this.minY = new Float32Array(normals.length);
    this.maxY = new Float32Array(normals.length);
    this.seen = new Uint32Array(normals.length);
    this.search = 0;
    this.measure();
  }

  private measure(): void {
    const v = this.vertices;
    if (!v.length) {
      this.bounds = EMPTY;
      return;
    }
    const b = { minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity, minZ: Infinity, maxZ: -Infinity };
    for (let t = 0; t < this.triangleCount; t++) {
      const i = t * 9;
      this.minY[t] = Math.min(v[i + 1], v[i + 4], v[i + 7]);
      this.maxY[t] = Math.max(v[i + 1], v[i + 4], v[i + 7]);
      for (let k = i; k < i + 9; k += 3) {
        b.minX = Math.min(b.minX, v[k]);
        b.maxX = Math.max(b.maxX, v[k]);
        b.minZ = Math.min(b.minZ, v[k + 2]);
        b.maxZ = Math.max(b.maxZ, v[k + 2]);
      }
      b.minY = Math.min(b.minY, this.minY[t]);
      b.maxY = Math.max(b.maxY, this.maxY[t]);
    }
    this.bounds = b;
  }

  /** Range chaque triangle dans les cases que sa boîte touche : on compte, on réserve, on remplit. */
  private layOutGrid(): void {
    const b = this.bounds;
    const count = this.triangleCount;
    const size = (cell: number) => [Math.floor((b.maxX - b.minX) / cell) + 1, Math.floor((b.maxZ - b.minZ) / cell) + 1];
    this.cell = this.cellSize;
    while (count && size(this.cell)[0] * size(this.cell)[1] > MAX_CELLS) this.cell *= 2;
    [this.nx, this.nz] = count ? size(this.cell) : [0, 0];

    this.starts = new Uint32Array(this.cellCount + 1);
    for (let t = 0; t < count; t++) this.eachCell(t, (c) => { this.starts[c + 1]++; });
    for (let c = 0; c < this.cellCount; c++) this.starts[c + 1] += this.starts[c];
    const next = this.starts.slice();
    this.items = new Uint32Array(this.starts[this.cellCount]);
    for (let t = 0; t < count; t++) this.eachCell(t, (c) => { this.items[next[c]++] = t; });
  }

  private eachCell(t: number, visit: (cell: number) => void): void {
    const v = this.vertices;
    const i = t * 9;
    const [ix0, ix1] = [this.column(Math.min(v[i], v[i + 3], v[i + 6])), this.column(Math.max(v[i], v[i + 3], v[i + 6]))];
    const [iz0, iz1] = [this.row(Math.min(v[i + 2], v[i + 5], v[i + 8])), this.row(Math.max(v[i + 2], v[i + 5], v[i + 8]))];
    for (let iz = iz0; iz <= iz1; iz++) for (let ix = ix0; ix <= ix1; ix++) visit(iz * this.nx + ix);
  }
}

// ---------------------------------------------------------------- choix des objets d'après la convention de noms

const FLOOR_KINDS: ReadonlySet<NodeKind> = new Set<NodeKind>(['floor', 'stairs', 'terrain']);
const STATIC_KINDS: ReadonlySet<NodeKind> = new Set<NodeKind>([...FLOOR_KINDS, 'wall', 'window', 'railing', 'ceiling', 'door']);

/** Blender numérote un nom déjà pris (« door_wc.001 » pour le second WC) et GLTFLoader retire le point. */
const COPY_NUMBER = /\.?\d{3}$/;

/** Vantail d'une porte battante : son enfant `<nom>_leaf`. */
export function leafOf(door: Object3D): Object3D | undefined {
  if (kindOf(door.name) !== 'door') return undefined;
  const original = `${door.name.replace(COPY_NUMBER, '')}_leaf`;
  return door.children.find(({ name }) => name === `${door.name}_leaf` || name.replace(COPY_NUMBER, '') === original);
}

/** Porte battante : racine `door_*` qui a un vantail. C'est lui qui fait foi, pas le préfixe. */
export const isSwingingDoor = (o: Object3D): boolean => leafOf(o) !== undefined;

/** Vrai pour un mesh qui ne bouge jamais et peut arrêter ou porter le joueur (porte de garage comprise). */
export function isStaticCollider(o: Object3D): boolean {
  if (!(o as Mesh).isMesh || !STATIC_KINDS.has(resolveKind(o))) return false;
  for (let p: Object3D | null = o; p; p = p.parent) if (isSwingingDoor(p)) return false;
  return true;
}

/** Monde de collision d'une maison chargée. La visibilité est ignorée : les plafonds sont masqués en vue extérieure. */
export function collisionWorldFromScene(root: Object3D): CollisionWorld {
  root.updateWorldMatrix(true, true);
  const world = new CollisionWorld();
  root.traverse((o) => {
    if (isStaticCollider(o)) world.addMesh(o as Mesh, { floor: FLOOR_KINDS.has(resolveKind(o)) });
  });
  world.build();
  return world;
}
