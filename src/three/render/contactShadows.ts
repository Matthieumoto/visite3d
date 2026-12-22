/**
 * Ombre douce sous les meubles : ce qui les « pose » sur le sol. Sa forme est précalculée pour chaque modèle (`npm run shades`) ;
 * un modèle qui n'en a pas reçoit un rectangle flou. Un seul dessin par étage, mis à jour à chaque déplacement.
 */
import {
  InstancedBufferAttribute, InstancedMesh, LinearFilter, Matrix4, NoColorSpace, PlaneGeometry, Quaternion, ShaderMaterial, TextureLoader,
  Vector2, Vector3, type Object3D, type Texture,
} from 'three';
import { obb, penetration } from '../../layout/geometry';

/** Image de toutes les ombres : une case par modèle, dans l'ordre de `ids`, ligne par ligne. */
export interface ShadeAtlas {
  readonly cols: number;
  readonly rows: number;
  /** L'ombre déborde du meuble de cette distance (m). */
  readonly margin: number;
  readonly ids: readonly string[];
}

/** Un objet au sol, dans le repère de l'étage : centre, rotation (rad), demi-emprise [x, z] avant rotation. */
interface Footprint {
  x: number;
  z: number;
  rot: number;
  half: [number, number];
}

export interface ShadowCaster extends Footprint {
  /** Modèle du catalogue. */
  id: string;
  y: number;
  /** Force du rectangle flou, de 0 à 1 : un meuble plein (commode) marque plus qu'une table sur pieds. */
  strength: number;
}

export interface Rug extends Footprint {
  /** Dessus du tapis, dans le repère de l'étage. */
  top: number;
}

/** Largeur du flou autour du rectangle (m). */
const SPREAD = 0.16;
const LIFT = 0.004;
const UNKNOWN = -1;

const VERTEX = /* glsl */ `
attribute vec3 box;
attribute float cell;
varying vec2 vUv;
varying vec2 vAt;
varying vec3 vBox;
varying float vCell;
void main() {
  vBox = box;
  vCell = cell;
  vUv = position.xz + 0.5;
  vAt = position.xz * ( box.xy + ${(SPREAD * 2).toFixed(2)} ) * 2.0;
  gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4( position, 1.0 );
}
`;

/**
 * Avec l'image : part de lumière cachée, passée à l'échelle de l'écran (le mélange se fait sur des couleurs déjà encodées).
 * Sans elle : produit de deux créneaux flous, l'ombre d'un rectangle sous un ciel uniforme.
 */
const FRAGMENT = /* glsl */ `
varying vec2 vUv;
varying vec2 vAt;
varying vec3 vBox;
varying float vCell;
uniform sampler2D atlas;
uniform vec2 grid;
void main() {
  float a;
  if ( vCell > -0.5 ) {
    float index = floor( vCell + 0.5 );
    vec2 corner = vec2( mod( index, grid.x ), floor( index / grid.x ) );
    a = 1.0 - pow( 1.0 - texture2D( atlas, ( corner + clamp( vUv, 0.01, 0.99 ) ) / grid ).g, 0.4545 );
  } else {
    vec2 half2 = max( vBox.xy - 0.03, vec2( 0.03 ) );
    vec2 edge = 0.5 * ( tanh( ( half2 + vAt ) * ${(1.1 / SPREAD).toFixed(2)} ) + tanh( ( half2 - vAt ) * ${(1.1 / SPREAD).toFixed(2)} ) );
    a = edge.x * edge.y * vBox.z;
  }
  if ( a < 0.004 ) discard;
  gl_FragColor = vec4( vec3( 0.045, 0.035, 0.03 ), a );
  #include <colorspace_fragment>
}
`;

const UP = new Vector3(0, 1, 0);
const boxOf = ({ x, z, rot, half }: Footprint, margin = 0) => obb(x, -z, half[0] + margin, half[1] + margin, (rot * 180) / Math.PI);

export class ContactShadows {
  private readonly material = new ShaderMaterial({
    vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true, depthWrite: false,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    uniforms: { atlas: { value: null }, grid: { value: new Vector2(1, 1) } },
  });
  private readonly meshes = new Map<number, InstancedMesh>();
  private cells: ReadonlyMap<string, number> = new Map();
  private margin = 0;

  /** Charge les ombres du catalogue. Sans elles, le site marche avec des rectangles flous. */
  async load(base: string): Promise<void> {
    try {
      const response = await fetch(`${base}data/shades.json`);
      if (!response.ok) return;
      const [atlas, texture] = await Promise.all([
        response.json() as Promise<ShadeAtlas>, new TextureLoader().loadAsync(`${base}models/furniture/ombres.webp`),
      ]);
      this.setAtlas(atlas, texture);
    } catch (error) {
      console.warn('Ombres des meubles : chargement impossible', error);
    }
  }

  setAtlas({ cols, rows, margin, ids }: ShadeAtlas, texture: Texture): void {
    texture.colorSpace = NoColorSpace;
    texture.flipY = texture.generateMipmaps = false;
    texture.minFilter = texture.magFilter = LinearFilter;
    texture.needsUpdate = true;
    this.atlas?.dispose();
    this.material.uniforms.atlas.value = texture;
    (this.material.uniforms.grid.value as Vector2).set(cols, rows);
    this.cells = new Map(ids.map((id, i) => [id, i]));
    this.margin = margin;
  }

  /** Redessine les ombres d'un étage. `parent` = groupe `level_N`. Celles des meubles posés sur un tapis passent par-dessus. */
  update(level: number, parent: Object3D, casters: readonly ShadowCaster[], rugs: readonly Rug[] = []): void {
    const mesh = this.meshFor(level, parent, casters.length);
    const box = mesh.geometry.getAttribute('box'), cell = mesh.geometry.getAttribute('cell');
    const matrix = new Matrix4(), turn = new Quaternion(), at = new Vector3(), size = new Vector3();
    casters.forEach((c, i) => {
      const [hx, hz] = c.half;
      const known = this.cells.get(c.id) ?? UNKNOWN;
      const margin = known === UNKNOWN ? SPREAD * 2 : this.margin;
      const under = rugs.filter((rug) => penetration(boxOf(c, margin), boxOf(rug))).map((rug) => rug.top);
      matrix.compose(
        at.set(c.x, Math.max(c.y, ...under) + LIFT, c.z), turn.setFromAxisAngle(UP, c.rot), size.set((hx + margin) * 2, 1, (hz + margin) * 2),
      );
      mesh.setMatrixAt(i, matrix);
      box.setXYZ(i, hx, hz, c.strength);
      cell.setX(i, known);
    });
    mesh.count = casters.length;
    mesh.instanceMatrix.needsUpdate = box.needsUpdate = cell.needsUpdate = true;
  }

  dispose(): void {
    for (const m of this.meshes.values()) this.drop(m);
    this.meshes.clear();
    this.atlas?.dispose();
    this.material.dispose();
  }

  private get atlas(): Texture | null {
    return this.material.uniforms.atlas.value as Texture | null;
  }

  private meshFor(level: number, parent: Object3D, count: number): InstancedMesh {
    const known = this.meshes.get(level);
    if (known && known.instanceMatrix.count >= count && known.parent === parent) return known;
    if (known) this.drop(known);
    const room = Math.max(32, Math.ceil(count * 1.5));
    const geometry = new PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
    geometry.setAttribute('box', new InstancedBufferAttribute(new Float32Array(room * 3), 3));
    geometry.setAttribute('cell', new InstancedBufferAttribute(new Float32Array(room), 1));
    const mesh = new InstancedMesh(geometry, this.material, room);
    mesh.name = '';
    mesh.userData = { dynamic: true };
    mesh.renderOrder = 1;
    mesh.frustumCulled = false;
    mesh.raycast = () => {};                      // jamais cliquable ni obstacle
    parent.add(mesh);
    this.meshes.set(level, mesh);
    return mesh;
  }

  private drop(mesh: InstancedMesh): void {
    mesh.removeFromParent();
    mesh.geometry.dispose();
    mesh.dispose();
  }
}
