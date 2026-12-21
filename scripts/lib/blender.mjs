/** Trouve Blender : variable BLENDER, application macOS, sinon `blender` dans le PATH. null si rien ne répond. */
import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';

const MAC_APP = '/Applications/Blender.app/Contents/MacOS/Blender';

export function findBlender() {
  if (process.env.BLENDER) return process.env.BLENDER;
  if (existsSync(MAC_APP)) return MAC_APP;
  return spawnSync('blender', ['--version'], { stdio: 'ignore' }).status === 0 ? 'blender' : null;
}

export const NO_BLENDER = 'Blender introuvable : installez-le (https://www.blender.org) ou définissez BLENDER=/chemin/vers/blender.';
