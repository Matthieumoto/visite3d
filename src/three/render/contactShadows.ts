/**
 * Ombre douce sous les meubles : ce qui les « pose » sur le sol. Un rectangle flou par meuble, tout l'étage en un seul
 * dessin. Mise à jour à chaque déplacement, sans calcul d'ombre.
 */
import { InstancedBufferAttribute, InstancedMesh, Matrix4, PlaneGeometry, Quaternion, ShaderMaterial, Vector3, type Object3D } from 'three';

export interface ShadowCaster {
  /** Centre au sol, dans le repère de l'étage. */
  x: number;
  y: number;
  z: number;
  rot: number;
  /** Demi-emprise [x, z] avant rotation. */
  half: [number, number];
  /** 0..1 : un meuble plein (commode) marque plus qu'une table sur pieds. */
  strength: number;
}

/** Largeur du flou autour du meuble (m). */
const SPREAD = 0.16;
const LIFT = 0.004;

const VERTEX = /* glsl */ `
attribute vec3 box;
varying vec2 vAt;
varying vec3 vBox;
void main() {
  vBox = box;
  vAt = position.xz * ( box.xy + ${(SPREAD * 2).toFixed(2)} ) * 2.0;
  gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4( position, 1.0 );
}
`;

/** Produit de deux créneaux flous : l'ombre d'un rectangle sous un ciel uniforme. */
const FRAGMENT = /* glsl */ `
varying vec2 vAt;
varying vec3 vBox;
uniform float opacity;
void main() {
  vec2 half2 = max( vBox.xy - 0.03, vec2( 0.03 ) );
  vec2 edge = 0.5 * ( tanh( ( half2 + vAt ) * ${(1.1 / SPREAD).toFixed(2)} ) + tanh( ( half2 - vAt ) * ${(1.1 / SPREAD).toFixed(2)} ) );
  float a = edge.x * edge.y * vBox.z * opacity;
  if ( a < 0.004 ) discard;
  gl_FragColor = vec4( vec3( 0.045, 0.035, 0.03 ), a );
  #include <colorspace_fragment>
}
`;

const UP = new Vector3(0, 1, 0);

export class ContactShadows {
  private readonly material = new ShaderMaterial({
    vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true, depthWrite: false,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, uniforms: { opacity: { value: 1 } },
  });
  private readonly meshes = new Map<number, InstancedMesh>();

  /** Redessine les ombres d'un étage. `parent` = groupe `level_N`. */
  update(level: number, parent: Object3D, casters: readonly ShadowCaster[]) {
    const mesh = this.meshFor(level, parent, casters.length);
    const box = mesh.geometry.getAttribute('box') as InstancedBufferAttribute;
    const matrix = new Matrix4(), turn = new Quaternion(), at = new Vector3(), size = new Vector3();
    casters.forEach((c, i) => {
      const [hx, hz] = c.half;
      matrix.compose(at.set(c.x, c.y + LIFT, c.z), turn.setFromAxisAngle(UP, c.rot), size.set((hx + SPREAD * 2) * 2, 1, (hz + SPREAD * 2) * 2));
      mesh.setMatrixAt(i, matrix);
      box.setXYZ(i, hx, hz, c.strength);
    });
    mesh.count = casters.length;
    mesh.instanceMatrix.needsUpdate = true;
    box.needsUpdate = true;
  }

  setOpacity(value: number) {
    this.material.uniforms.opacity.value = value;
  }

  dispose() {
    for (const m of this.meshes.values()) this.drop(m);
    this.meshes.clear();
    this.material.dispose();
  }

  private meshFor(level: number, parent: Object3D, count: number): InstancedMesh {
    const known = this.meshes.get(level);
    if (known && known.instanceMatrix.count >= count && known.parent === parent) return known;
    if (known) this.drop(known);
    const room = Math.max(32, Math.ceil(count * 1.5));
    const geometry = new PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
    geometry.setAttribute('box', new InstancedBufferAttribute(new Float32Array(room * 3), 3));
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

  private drop(mesh: InstancedMesh) {
    mesh.removeFromParent();
    mesh.geometry.dispose();
    mesh.dispose();
  }
}
