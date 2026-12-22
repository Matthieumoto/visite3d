/** Images des matières : demandées aussi vite qu'un meuble, et décodées avant qu'on en ait besoin. */
import { Texture } from 'three';

/**
 * Le navigateur fait passer les images d'une page après tout le reste : sur un réseau lent, des meubles déjà là attendraient
 * leur bois ou leur tissu jusqu'à la fin. Lève une erreur si l'image est introuvable.
 */
export async function loadPicture(url: string): Promise<Texture> {
  const image = new Image();
  image.fetchPriority = 'high';
  image.src = url;
  await image.decode();
  const texture = new Texture(image);
  texture.needsUpdate = true;
  return texture;
}
