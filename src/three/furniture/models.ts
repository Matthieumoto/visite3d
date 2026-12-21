/**
 * Modèles 3D des meubles : chaque fichier est chargé une seule fois, mis à la taille du catalogue, puis copié à volonté.
 * Les exemplaires partagent leurs formes et leurs matières.
 */
import {
  Box3, Float32BufferAttribute, Group, MathUtils, Texture, Vector3,
  type BufferGeometry, type Material, type Mesh, type MeshStandardMaterial, type Object3D,
} from 'three';
import type { FurnitureDef } from '../../types';
import { buildProceduralFurniture } from '../proceduralFurniture';
import { parseLibName } from '../render/libMaterials';
import { isTint, Palette, type LibMaterial } from './palette';
import { buildTv, carriesTv } from './tv';

export type { LibMaterial } from './palette';

/** Charge un fichier de public/models/furniture/. Remplaçable dans les tests. */
export type LoadModel = (file: string) => Promise<Object3D>;

export interface ModelOptions {
  library?: LibMaterial;
  /** Appelé une fois par modèle impossible à charger. */
  onError?: (def: FurnitureDef, error: unknown) => void;
}

/** Un exemplaire : son objet 3D (origine au sol, au centre, face avant vers +Z) et la matière d'origine de chaque maillage. */
export interface ModelCopy {
  readonly node: Group;
  readonly parts: readonly { readonly mesh: Mesh; readonly source: Material }[];
  /** Vrai : ses matières « lib_ » et « tint_ » viennent du site. Faux pour un meuble construit dans le code. */
  readonly common: boolean;
}

/** Matières d'un exemplaire qui n'appartiennent qu'aux meubles (les matières communes du site n'y sont pas). */
export interface Dressing {
  readonly materials: MeshStandardMaterial[];
  readonly tintMaterials: MeshStandardMaterial[];
}

const DEFAULT_COLOR = '#c9c7c2';
/** En dessous, une dimension du fichier est nulle : on ne peut pas la mettre à l'échelle (m). */
const FLAT = 1e-4;

const isMesh = (o: Object3D): o is Mesh => (o as Mesh).isMesh === true;

function meshesOf(root: Object3D): Mesh[] {
  const found: Mesh[] = [];
  root.traverse((o) => { if (isMesh(o)) found.push(o); });
  return found;
}

/** Les matières communes lisent des ombres de coin dans les sommets : sans elles, le maillage serait noir. */
function whiten(geometry: BufferGeometry): void {
  if (geometry.getAttribute('color')) return;
  geometry.setAttribute('color', new Float32BufferAttribute(new Float32Array(geometry.getAttribute('position').count * 3).fill(1), 3));
}

/** Met un modèle aux dimensions du catalogue : face avant vers +Z, centré, posé au sol. */
function fitted(model: Object3D, def: FurnitureDef): Group {
  if (def.fileRotation) model.rotation.y = MathUtils.degToRad(def.fileRotation);
  const fit = new Group();
  fit.add(model);
  fit.updateMatrixWorld(true);
  const box = new Box3().setFromObject(model, true);
  const size = box.getSize(new Vector3()), center = box.getCenter(new Vector3());
  model.position.sub(new Vector3(center.x, box.min.y, center.z));
  const [x, y, z] = def.dimensions.map((wanted, i) => (size.getComponent(i) > FLAT ? wanted / size.getComponent(i) : 1));
  fit.scale.set(x, y, z);
  return fit;
}

/** Modèle prêt à être copié. Les noms du fichier (« door », « drawer »…) sont effacés : ils imiteraient ceux de la maison. */
function prototypeOf(model: Object3D, def: FurnitureDef, common: boolean): Group {
  const root = new Group();
  root.add(fitted(model, def));
  if (carriesTv(def)) root.add(buildTv(def.dimensions[1]));
  root.traverse((o) => { o.name = ''; });
  for (const mesh of meshesOf(root)) {
    mesh.castShadow = mesh.receiveShadow = true;
    if (common && parseLibName((mesh.material as Material).name)) whiten(mesh.geometry);
  }
  return root;
}

/** Libère formes, matières et images, une fois chacune. */
function release(roots: readonly Object3D[], extra: readonly Material[] = []): void {
  const meshes = roots.flatMap(meshesOf);
  const materials = new Set([...meshes.flatMap((m) => m.material), ...extra]);
  const images = [...materials].flatMap((m) => Object.values(m).filter((v): v is Texture => v instanceof Texture));
  for (const item of new Set([...meshes.map((m) => m.geometry), ...materials, ...images])) item.dispose();
}

export class FurnitureModels {
  private readonly files = new Map<string, Promise<boolean>>();
  private readonly scenes = new Map<string, Object3D>();
  /** Modèles introuvables, par fichier. */
  private readonly failed = new Map<string, FurnitureDef>();
  private readonly prototypes = new Map<string, Group>();
  private readonly palette: Palette;
  private disposed = false;

  constructor(private readonly load: LoadModel, private readonly options: ModelOptions = {}) {
    this.palette = new Palette(options.library);
  }

  /** Le modèle peut-il être copié tout de suite ? */
  isReady(def: FurnitureDef): boolean {
    return !!def.procedural || (!!def.file && this.scenes.has(def.file));
  }

  isLoading(def: FurnitureDef): boolean {
    return !!def.file && this.files.has(def.file) && !this.scenes.has(def.file) && !this.failed.has(def.file);
  }

  hasFailed(def: FurnitureDef): boolean {
    return !def.procedural && (!def.file || this.failed.has(def.file));
  }

  /** Meubles dont le modèle n'a pas pu être chargé. */
  get failures(): FurnitureDef[] {
    return [...this.failed.values()];
  }

  /** Charge le modèle si besoin (`again` : même s'il a déjà échoué). Rend false s'il est introuvable ; ne lève jamais d'erreur. */
  prepare(def: FurnitureDef, again = false): Promise<boolean> {
    if (def.procedural || !def.file) return Promise.resolve(!!def.procedural);
    if (again && this.failed.delete(def.file)) this.files.delete(def.file);
    const known = this.files.get(def.file);
    if (known) return known;
    const loading = this.fetch(def, def.file);
    this.files.set(def.file, loading);
    return loading;
  }

  /** Oublie les échecs : le prochain `prepare` réessaiera. */
  retry(): void {
    for (const file of this.failed.keys()) this.files.delete(file);
    this.failed.clear();
  }

  /** Nouvel exemplaire, ou null si le modèle n'est pas chargé. */
  create(def: FurnitureDef): ModelCopy | null {
    const prototype = this.disposed ? null : this.prototypeFor(def);
    if (!prototype) return null;
    const node = prototype.clone(true);
    return { node, common: !def.procedural, parts: meshesOf(node).map((mesh) => ({ mesh, source: mesh.material as Material })) };
  }

  /** Habille un exemplaire dans la couleur donnée. Les matières changent de référence, elles ne sont jamais modifiées. */
  paint(copy: ModelCopy, color?: string): Dressing {
    const materials = new Set<Material>(), tints = new Set<Material>();
    for (const { mesh, source } of copy.parts) {
      const { material, own } = this.palette.pick(source, color, copy.common);
      mesh.material = material;
      if (!own) continue;
      materials.add(material);
      if (isTint(source)) tints.add(material);
    }
    return { materials: [...materials] as MeshStandardMaterial[], tintMaterials: [...tints] as MeshStandardMaterial[] };
  }

  dispose(): void {
    this.disposed = true;
    release([...this.scenes.values(), ...this.prototypes.values()], this.palette.copies);
    this.scenes.clear();
    this.prototypes.clear();
  }

  private async fetch(def: FurnitureDef, file: string): Promise<boolean> {
    try {
      const scene = await this.load(file);
      if (this.disposed) {
        release([scene]);
        return false;
      }
      if (new Box3().setFromObject(scene).isEmpty()) throw new Error(`${file} ne contient aucune forme`);
      this.scenes.set(file, scene);
      return true;
    } catch (error) {
      if (this.disposed) return false;
      this.failed.set(file, def);
      this.options.onError?.(def, error);
      return false;
    }
  }

  private prototypeFor(def: FurnitureDef): Group | null {
    const known = this.prototypes.get(def.id);
    if (known) return known;
    const scene = def.file ? this.scenes.get(def.file) : undefined;
    const model = def.procedural ? buildProceduralFurniture(def.procedural, def.variants[0]?.color ?? DEFAULT_COLOR) : scene?.clone(true);
    if (!model) return null;
    const prototype = prototypeOf(model, def, !!this.options.library && !def.procedural);
    this.prototypes.set(def.id, prototype);
    return prototype;
  }
}
