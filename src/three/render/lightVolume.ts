/**
 * Lumière intérieure précalculée (blender/bake_light.py) : une grille de sondes qui donne, en tout point de la maison,
 * la clarté venant de chaque côté. Elle remplace l'éclairage uniforme de Three.js : clair près des fenêtres, doux au
 * fond des pièces, sombre dans les couloirs. Meubles compris, même déplacés, puisque c'est le point qui est éclairé.
 *
 * Deux jeux : « jour » (ciel) et « soir » (plafonniers). `setLight` les dose selon l'heure.
 */
import {
  ClampToEdgeWrapping, Color, Data3DTexture, LinearFilter, MeshStandardMaterial, RGBAFormat, UnsignedByteType, Vector3,
  type IUniform, type WebGLProgramParametersWithUniforms,
} from 'three';

export interface LightFile {
  /** Nombre de sondes [x, y, z] (Three.js, Y vers le haut). */
  size: [number, number, number];
  /** Pas de la grille (m). */
  step: [number, number, number];
  /** Centre de la première sonde (m). */
  origin: [number, number, number];
  sets: string[];
  /** Par jeu : clartés +X -X +Y -Y, RGBA entrelacé. */
  faces: Uint8Array<ArrayBuffer>[];
  /** Par jeu : clartés +Z -Z, puis rouge et bleu rapportés à la luminance (÷ 2). */
  sides: Uint8Array<ArrayBuffer>[];
}

const NEWLINE = 10;
/** Le point éclairé est lu un peu en avant de la surface, sinon un mur mince laisserait passer la lumière d'à côté. */
const SURFACE_OFFSET = 0.12;

// ------------------------------------------------------------------ fichier

/** Canaux séparés, valeurs 0..127 en écarts le long de x, y et z (modulo 256) -> octets 0..254 entrelacés. */
export function interleave(planar: Uint8Array, channels: number, nx: number, ny: number, nz: number): Uint8Array<ArrayBuffer> {
  const row = nx, slice = nx * ny, cells = slice * nz;
  const out = new Uint8Array(cells * channels);
  for (let c = 0; c < channels; c++) {
    const v = planar.slice(c * cells, (c + 1) * cells);
    for (let i = slice; i < cells; i++) v[i] += v[i - slice];
    for (let i = row; i < cells; i++) if (i % slice >= row) v[i] += v[i - row];
    for (let i = 1; i < cells; i++) if (i % row) v[i] += v[i - 1];
    for (let i = 0; i < cells; i++) out[i * channels + c] = v[i] * 2;
  }
  return out;
}

export function decodeLightFile(raw: Uint8Array): LightFile {
  const cut = raw.indexOf(NEWLINE);
  if (cut < 0) throw new Error('Volume de lumière : en-tête absent');
  const header = JSON.parse(new TextDecoder().decode(raw.subarray(0, cut))) as Omit<LightFile, 'faces' | 'sides'> & { version: number };
  if (header.version !== 1) throw new Error(`Volume de lumière : version ${header.version} inconnue`);
  const [nx, ny, nz] = header.size;
  const part = nx * ny * nz * 4;
  const body = raw.subarray(cut + 1);
  if (body.length !== part * 2 * header.sets.length) throw new Error('Volume de lumière : fichier tronqué');
  const read = (k: number) => interleave(body.subarray(k * part, (k + 1) * part), 4, nx, ny, nz);
  return {
    size: header.size, step: header.step, origin: header.origin, sets: header.sets,
    faces: header.sets.map((_, s) => read(s * 2)),
    sides: header.sets.map((_, s) => read(s * 2 + 1)),
  };
}

async function gunzip(data: ArrayBuffer): Promise<Uint8Array> {
  const stream = new Blob([data]).stream().pipeThrough(new DecompressionStream('gzip'));
  return new Uint8Array(await new Response(stream).arrayBuffer());
}

// ------------------------------------------------------------------ lecture côté processeur

/** Clarté 0..1 au point `p` pour une surface tournée vers `dir` (axes seulement : on prend la composante dominante). */
export function sampleFaces(file: LightFile, set: number, p: Vector3, dir: Vector3): number {
  const [nx, ny, nz] = file.size;
  const g = [p.x, p.y, p.z].map((v, k) => Math.min(file.size[k] - 1, Math.max(0, (v - file.origin[k]) / file.step[k])));
  const low = g.map(Math.floor);
  const f = g.map((v, k) => v - low[k]);
  const ax = Math.abs(dir.x), ay = Math.abs(dir.y), az = Math.abs(dir.z);
  const [bytes, channel] = az > ax && az > ay
    ? [file.sides[set], dir.z > 0 ? 0 : 1] as const
    : [file.faces[set], ay > ax ? (dir.y > 0 ? 2 : 3) : dir.x > 0 ? 0 : 1] as const;
  let sum = 0;
  for (let corner = 0; corner < 8; corner++) {
    const o = [corner & 1, (corner >> 1) & 1, corner >> 2];
    const weight = o.reduce((w, on, k) => w * (on ? f[k] : 1 - f[k]), 1);
    if (weight === 0) continue;
    const x = Math.min(nx - 1, low[0] + o[0]), y = Math.min(ny - 1, low[1] + o[1]), z = Math.min(nz - 1, low[2] + o[2]);
    sum += weight * bytes[((z * ny + y) * nx + x) * 4 + channel];
  }
  return sum / 255;
}

// ------------------------------------------------------------------ côté carte graphique

/** Les jeux sont empilés le long de z dans une seule texture 3D. */
function stack(parts: Uint8Array[], [nx, ny, nz]: [number, number, number]) {
  const data = new Uint8Array(parts.reduce((n, p) => n + p.length, 0));
  parts.reduce((at, p) => { data.set(p, at); return at + p.length; }, 0);
  const t = new Data3DTexture(data, nx, ny, nz * parts.length);
  t.format = RGBAFormat;
  t.type = UnsignedByteType;
  t.minFilter = t.magFilter = LinearFilter;
  t.wrapS = t.wrapT = t.wrapR = ClampToEdgeWrapping;
  t.unpackAlignment = 1;
  t.needsUpdate = true;
  return t;
}

const PARS = /* glsl */ `
#include <common>
uniform mediump sampler3D lvFaces;
uniform mediump sampler3D lvSides;
uniform vec3 lvMin;
uniform vec3 lvSize;
uniform vec3 lvCells;
uniform vec3 lvDay;
uniform vec3 lvNight;
uniform float lvOpen;

vec3 lvRead( vec3 uvw, vec3 n, float set ) {
  uvw.z = ( clamp( uvw.z, 0.5 / lvCells.z, 1.0 - 0.5 / lvCells.z ) + set ) * 0.5;
  vec4 a = texture( lvFaces, uvw );
  vec4 b = texture( lvSides, uvw );
  vec3 w = n * n;
  float e = w.x * ( n.x > 0.0 ? a.x : a.y ) + w.y * ( n.y > 0.0 ? a.z : a.w ) + w.z * ( n.z > 0.0 ? b.x : b.y );
  vec2 t = b.zw * 2.0;
  return e * vec3( t.x, ( 1.0 - 0.2126 * t.x - 0.0722 * t.y ) / 0.7152, t.y );
}
`;

/** Remplace la lumière ambiante, l'hémisphère et la part diffuse de l'environnement ; les reflets suivent la clarté du lieu. */
const APPLY = /* glsl */ `
#include <lights_fragment_maps>
{
  vec3 lvN = transformNormalByInverseViewMatrix( geometryNormal, viewMatrix );
  vec3 lvG = transformNormalByInverseViewMatrix( nonPerturbedNormal, viewMatrix );
  vec3 lvP = ( ( vec4( geometryPosition, 1.0 ) - viewMatrix[ 3 ] ) * viewMatrix ).xyz + lvG * ${SURFACE_OFFSET};
  vec3 lvUvw = ( lvP - lvMin ) / lvSize;
  vec3 lvEdge = smoothstep( vec3( 0.0 ), vec3( 0.03 ), lvUvw ) * smoothstep( vec3( 0.0 ), vec3( 0.03 ), 1.0 - lvUvw );
  // En plein air : ciel au-dessus, sol clair en dessous. Sert dehors, et adoucit l'intérieur vu d'en haut (maquette).
  float lvSky = mix( 0.5, 0.9, lvN.y * 0.5 + 0.5 );
  vec3 lvDayE = lvRead( lvUvw, lvN, 0.0 );
  lvDayE = mix( vec3( lvSky ), mix( lvDayE, max( lvDayE, vec3( lvSky * 0.9 ) ), lvOpen ), lvEdge.x * lvEdge.y * lvEdge.z );
  vec3 lvE = lvDayE * lvDay;
  if ( lvNight.r > 0.0 ) lvE += lvRead( lvUvw, lvN, 1.0 ) * lvNight * ( lvEdge.x * lvEdge.y * lvEdge.z );
  #if defined( RE_IndirectDiffuse )
    irradiance = PI * lvE;
    iblIrradiance = vec3( 0.0 );
  #endif
  #if defined( RE_IndirectSpecular )
    radiance *= clamp( 1.6 * dot( lvE, vec3( 0.2126, 0.7152, 0.0722 ) ), 0.03, 1.0 );
  #endif
}
`;

export class LightVolume {
  private readonly uniforms: Record<string, IUniform>;
  private readonly patched = new WeakSet<MeshStandardMaterial>();

  constructor(readonly file: LightFile) {
    const { size, step, origin } = file;
    const min = new Vector3(...origin).sub(new Vector3(...step).multiplyScalar(0.5));
    const extent = new Vector3(size[0] * step[0], size[1] * step[1], size[2] * step[2]);
    // Un fichier sans jeu « soir » : on répète le jour, jamais lu tant que `lvNight` est nul.
    const two = (parts: Uint8Array[]) => (parts.length > 1 ? parts.slice(0, 2) : [parts[0], parts[0]]);
    this.uniforms = {
      lvFaces: { value: stack(two(file.faces), size) },
      lvSides: { value: stack(two(file.sides), size) },
      lvMin: { value: min },
      lvSize: { value: extent },
      lvCells: { value: new Vector3(...size) },
      lvDay: { value: new Color(1, 1, 1) },
      lvNight: { value: new Color(0, 0, 0) },
      lvOpen: { value: 0 },
    };
  }

  /** Charge le volume d'une maison ; null s'il n'existe pas ou si le navigateur ne sait pas le lire (éclairage simple). */
  static async load(url: string): Promise<LightVolume | null> {
    if (typeof DecompressionStream === 'undefined') return null;
    try {
      const res = await fetch(url);
      if (!res.ok || /text\/html/.test(res.headers.get('content-type') ?? '')) return null;
      return new LightVolume(decodeLightFile(await gunzip(await res.arrayBuffer())));
    } catch (e) {
      console.warn('Volume de lumière illisible : éclairage simplifié.', e);
      return null;
    }
  }

  /** Éclaire ce matériau par le volume. À appeler avant son premier affichage. */
  patch<T extends MeshStandardMaterial>(material: T): T {
    if (this.patched.has(material)) return material;
    this.patched.add(material);
    material.onBeforeCompile = (shader: WebGLProgramParametersWithUniforms) => {
      Object.assign(shader.uniforms, this.uniforms);
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', PARS)
        .replace('#include <lights_fragment_maps>', APPLY);
    };
    material.customProgramCacheKey = () => 'light-volume';
    material.needsUpdate = true;
    return material;
  }

  /** Dosage : couleur et force du ciel, des plafonniers, et ouverture (0 = dans la maison, 1 = maquette vue d'en haut). */
  setLight(day: Color, night: Color, open: number) {
    (this.uniforms.lvDay.value as Color).copy(day);
    (this.uniforms.lvNight.value as Color).copy(night);
    this.uniforms.lvOpen.value = open;
  }

  /** Clarté moyenne au point `p` (sert à adapter l'exposition au passage des portes). */
  brightness(p: Vector3): number {
    const day = this.uniforms.lvDay.value as Color, night = this.uniforms.lvNight.value as Color;
    const mean = (set: number) => (sampleFaces(this.file, set, p, UP) + sampleFaces(this.file, set, p, EAST) + sampleFaces(this.file, set, p, WEST)) / 3;
    return mean(0) * day.g + (this.file.sets.length > 1 ? mean(1) * night.g : 0);
  }

  dispose() {
    (this.uniforms.lvFaces.value as Data3DTexture).dispose();
    (this.uniforms.lvSides.value as Data3DTexture).dispose();
  }
}

const UP = new Vector3(0, 1, 0), EAST = new Vector3(1, 0, 0), WEST = new Vector3(-1, 0, 0);
