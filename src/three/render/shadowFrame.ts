/**
 * Cadre des ombres portées : la plus petite boîte, vue du soleil, qui contient la maison et son terrain. Plus elle est
 * serrée, plus les ombres sont nettes.
 */
import { Matrix4, Vector3, type Box3 } from 'three';

/** Réglages d'une caméra d'ombre (m), tels que three.js les attend. */
export interface ShadowFrame {
  left: number;
  right: number;
  bottom: number;
  top: number;
  near: number;
  far: number;
}

const UP = new Vector3(0, 1, 0);

/** Cadre de `bounds` pour un soleil placé en `sun` et tourné vers `target`, avec `margin` mètres de marge autour. */
export function shadowFrame(bounds: Box3, sun: Vector3, target: Vector3, margin: number): ShadowFrame {
  const view = new Matrix4().lookAt(sun, target, UP).setPosition(sun).invert();
  const { min, max } = bounds.clone().applyMatrix4(view).expandByScalar(margin);
  return { left: min.x, right: max.x, bottom: min.y, top: max.y, near: -max.z, far: -min.z };
}
