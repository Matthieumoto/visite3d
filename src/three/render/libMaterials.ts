/**
 * Matières communes à tous les meubles maison et aux détails de la maison (public/data/lib-materials.json, lu aussi par
 * Blender). Dans un .glb, « lib_chene » est une matière fixe et « tint_lin » une matière dont la couleur suit le coloris.
 * Un seul matériau par couple matière / couleur : 150 meubles se partagent une trentaine de matériaux.
 */
import { Color, DoubleSide, MeshStandardMaterial, RepeatWrapping, SRGBColorSpace, Vector2, type Texture } from 'three';
import { loadPicture } from './pictures';

export interface LibMaterialDef {
  color: string;
  roughness: number;
  metalness?: number;
  map?: string;
  normalMap?: string;
  normalScale?: number;
  /** Taille réelle (m) d'une répétition. */
  tileM?: [number, number];
  /** L'image couvre la pièce entière (tapis, affiche) : pas de répétition. */
  unit?: boolean;
  opacity?: number;
  doubleSide?: boolean;
  emissive?: string;
  /** Force de l'éclat quand les lampes sont allumées. */
  lamp?: number;
}

export interface LibMaterialFile {
  /** Dossier des images, relatif à la racine du site. */
  textures: string;
  materials: Record<string, LibMaterialDef>;
}

export interface LibMaterialOptions {
  /** Racine du site (import.meta.env.BASE_URL). */
  base: string;
  /** Appelé une fois sur chaque matériau créé (éclairage par le volume de lumière). */
  patch?: (material: MeshStandardMaterial) => void;
  anisotropy?: number;
  /** Remplaçable dans les tests. */
  loadTexture?: (url: string) => Promise<Texture>;
}

/** Une image, demandée une seule fois par échelle. */
interface Picture {
  /** null tant qu'elle n'est pas là, ou si elle est introuvable. */
  texture: Texture | null;
  readonly settled: Promise<void>;
}

type MapSlot = 'map' | 'normalMap';

interface Entry {
  readonly def: LibMaterialDef;
  readonly material: MeshStandardMaterial;
  /** Couleur de la matière, lampes éteintes. */
  readonly color: Color;
}

/** Part de sa couleur qu'un verre renvoie encore quand son ampoule est allumée : à 10 cm d'elle, il serait tout blanc. */
const LIT_GLASS = 0.02;
/** Il luit alors de sa propre couleur, plus sombre que l'éclat d'une ampoule : il lui en faut davantage. */
const GLASS_GLOW = 5;

const isGlass = (def: LibMaterialDef): boolean => def.opacity !== undefined && def.opacity < 1;

export function parseLibName(materialName: string): { name: string; tint: boolean } | null {
  const m = /^(lib|tint)_(\w+)$/.exec(materialName);
  return m ? { name: m[2], tint: m[1] === 'tint' } : null;
}

export class LibMaterials {
  private readonly materials = new Map<string, Entry>();
  private readonly pictures = new Map<string, Picture>();
  private readonly load: (url: string) => Promise<Texture>;
  private lamps = 0;
  private disposed = false;

  constructor(private readonly file: LibMaterialFile, private readonly options: LibMaterialOptions) {
    this.load = options.loadTexture ?? loadPicture;
  }

  /**
   * Matériau partagé : ne pas le modifier. `vertexColors` : le maillage porte des ombres de coin (tous les meubles maison).
   * null si la matière n'existe pas.
   */
  get(name: string, { color, vertexColors = true }: { color?: string; vertexColors?: boolean } = {}): MeshStandardMaterial | null {
    const def = this.file.materials[name];
    if (!def) return null;
    const key = `${name}|${color ?? ''}|${vertexColors}`;
    const known = this.materials.get(key);
    if (known) return known.material;
    const material = this.create(name, def, color ?? def.color, vertexColors);
    const entry: Entry = { def, material, color: material.color.clone() };
    this.materials.set(key, entry);
    this.shine(entry);
    this.options.patch?.(material);
    return material;
  }

  /**
   * Attend les images de ces matières ; sans rien préciser, toutes celles demandées jusqu'ici. Une image introuvable ne bloque
   * rien : la matière garde sa couleur unie.
   */
  async ready(names?: readonly string[]): Promise<void> {
    const asked = names?.flatMap((name) => this.picturesOf(this.file.materials[name])) ?? [...this.pictures.values()];
    await Promise.all(asked.map((p) => p.settled));
  }

  /** Éclat des ampoules et des abat-jour : 0 éteint, 1 allumé. */
  setLamps(level: number) {
    this.lamps = level;
    for (const entry of this.materials.values()) this.shine(entry);
  }

  dispose() {
    this.disposed = true;
    for (const { material } of this.materials.values()) material.dispose();
    for (const { texture } of this.pictures.values()) texture?.dispose();
    this.materials.clear();
    this.pictures.clear();
  }

  /** Règle l'éclat d'une matière de lampe. Un verre teinté laisse passer la lumière : allumé, il luit de sa couleur. */
  private shine({ def, material, color }: Entry): void {
    if (!def.lamp) return;
    const glass = isGlass(def);
    material.emissiveIntensity = def.lamp * this.lamps * (glass ? GLASS_GLOW : 1);
    if (glass) material.color.copy(color).multiplyScalar(1 - (1 - LIT_GLASS) * this.lamps);
  }

  private create(name: string, def: LibMaterialDef, color: string, vertexColors: boolean) {
    const material = new MeshStandardMaterial({ name: `lib_${name}`, color, roughness: def.roughness, metalness: def.metalness ?? 0, vertexColors });
    if (def.map) this.wear(material, 'map', this.picture(def, def.map, true));
    if (def.normalMap) {
      this.wear(material, 'normalMap', this.picture(def, def.normalMap, false));
      material.normalScale = new Vector2(def.normalScale ?? 1, def.normalScale ?? 1);
    }
    if (isGlass(def)) Object.assign(material, { transparent: true, opacity: def.opacity, depthWrite: false });
    if (def.doubleSide) material.side = DoubleSide;
    if (def.emissive) material.emissive = new Color(def.lamp && isGlass(def) ? color : def.emissive);
    return material;
  }

  /** Pose une image sur une matière quand elle est là. Avant, la matière garde sa couleur unie : une image vide serait noire. */
  private wear(material: MeshStandardMaterial, slot: MapSlot, picture: Picture): void {
    const put = () => {
      if (!picture.texture) return;
      material[slot] = picture.texture;
      material.needsUpdate = true;
    };
    if (picture.texture) put();
    else void picture.settled.then(put);
  }

  private picturesOf(def: LibMaterialDef | undefined): Picture[] {
    return [...(def?.map ? [this.picture(def, def.map, true)] : []), ...(def?.normalMap ? [this.picture(def, def.normalMap, false)] : [])];
  }

  private picture(def: LibMaterialDef, file: string, srgb: boolean): Picture {
    const [u, v] = def.unit || !def.tileM ? [1, 1] : def.tileM;
    const key = `${file}|${u}|${v}`;
    const known = this.pictures.get(key);
    if (known) return known;
    const settled = this.load(`${this.options.base}${this.file.textures}${file}`).then((t) => {
      if (this.disposed) return t.dispose();
      t.wrapS = t.wrapT = RepeatWrapping;
      t.repeat.set(1 / u, 1 / v);
      if (srgb) t.colorSpace = SRGBColorSpace;
      t.anisotropy = this.options.anisotropy ?? 4;
      picture.texture = t;
    }, (error: unknown) => console.warn(`Image ${file} indisponible, couleur unie à la place`, error));
    const picture: Picture = { texture: null, settled };
    this.pictures.set(key, picture);
    return picture;
  }
}
