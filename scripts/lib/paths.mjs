/** Chemins venus d'ailleurs (API, fichier téléchargé) : ils ne doivent jamais faire sortir d'un dossier. */
import { isAbsolute, relative, resolve, sep } from 'node:path';

/** Chemin de `file` dans `dir` ; erreur s'il désigne `dir` lui-même ou en sort. */
export function resolveInside(dir, file) {
  const path = resolve(dir, file);
  const rel = relative(dir, path);
  if (!rel || rel === '..' || rel.startsWith(`..${sep}`) || isAbsolute(rel)) throw new Error(`Chemin hors du dossier prévu : ${file}`);
  return path;
}

/** Erreur si un .gltf téléchargé cite un fichier hors de `dir` : gltf-transform le lirait et le mettrait dans le .glb publié. */
export function checkGltfFiles({ buffers = [], images = [] }, dir) {
  for (const { uri } of [...buffers, ...images]) if (uri && !uri.startsWith('data:')) resolveInside(dir, decodeURIComponent(uri));
}
