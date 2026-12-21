/** Téléviseur posé sur un meuble TV bas : aucun modèle libre de droits crédible n'existe, on le construit. */
import { BoxGeometry, Group, Mesh, MeshStandardMaterial } from 'three';
import type { FurnitureDef } from '../../types';

/** Écran de 55 pouces (m). */
const WIDTH = 1.23, HEIGHT = 0.71, THICKNESS = 0.03;
/** Hauteur du pied (m). */
const LIFT = 0.07;
/** Hauteur totale au-dessus du meuble (m). */
export const TV_HEIGHT = LIFT + HEIGHT;
/** Un meuble plus étroit ou plus haut que ça ne porte pas de téléviseur (m). */
const MIN_WIDTH = 1.3, MAX_HEIGHT = 1;

export const carriesTv = ({ slot, dimensions: [width, height] }: FurnitureDef): boolean =>
  slot === 'media' && width >= MIN_WIDTH && height <= MAX_HEIGHT;

/** Téléviseur sur pied central, posé à la hauteur `top`, face avant vers +Z. */
export function buildTv(top: number): Group {
  const tv = new Group();
  const frame = new MeshStandardMaterial({ name: 'tv_frame', color: '#141416', roughness: 0.35, metalness: 0.3 });
  const screen = new MeshStandardMaterial({ name: 'tv_screen', color: '#0b0d12', roughness: 0.12, metalness: 0.1 });
  const part = (geometry: BoxGeometry, material: MeshStandardMaterial, y: number, z: number) => {
    const mesh = new Mesh(geometry, material);
    mesh.position.set(0, top + y, z);
    tv.add(mesh);
  };
  part(new BoxGeometry(0.32, 0.012, 0.2), frame, 0.006, 0);
  part(new BoxGeometry(0.06, LIFT, 0.025), frame, LIFT / 2, -0.02);
  part(new BoxGeometry(WIDTH, HEIGHT, THICKNESS), frame, LIFT + HEIGHT / 2, 0);
  part(new BoxGeometry(WIDTH - 0.02, HEIGHT - 0.02, 0.002), screen, LIFT + HEIGHT / 2, THICKNESS / 2 + 0.001);
  return tv;
}
