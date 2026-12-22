/**
 * Lumière intérieure précalculée (blender/bake_light.py) : une grille de sondes qui donne, en tout point de la maison,
 * la clarté venant de chaque côté. Elle remplace l'éclairage uniforme de Three.js : clair près des fenêtres, doux au
 * fond des pièces, sombre dans les couloirs. Meubles compris, même déplacés, puisque c'est le point qui est éclairé.
 *
 * Deux jeux : « jour » (ciel) et « soir » (plafonniers). `setLight` les dose selon l'heure. Le plan de la maison dit
 * dans quelle pièce lire la lumière, et assombrit un peu les coins (roomMap.ts).
 */
import {
  ClampToEdgeWrapping, Color, Data3DTexture, DataTexture, FloatType, LinearFilter, MeshStandardMaterial, NearestFilter, RedFormat,
  RGBAFormat, ShaderChunk, UnsignedByteType, Vector2, Vector3, Vector4, type IUniform, type MagnificationTextureFilter, type Texture,
  type WebGLProgramParametersWithUniforms,
} from 'three';
import type { PlanData } from '../../types';
import { MAX_LAMPS } from './lamps';
import { isOutside, OUTSIDE, REACH, roomAt, roomMap, type RoomMap, type Zone } from './roomMap';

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
/** Part de lumière perdue tout au fond d'un coin. */
const CORNER = 0.28;
/** Bords de la grille où la lumière du volume laisse place au plein air (m). En hauteur, sous la marge de 5 cm du calcul. */
const FADE = new Vector3(0.35, 0.04, 0.35);
/** L'œil corrige en partie la couleur de la lumière : part de la teinte calculée que l'on garde, le jour et le soir. */
const TINT = { day: 0.5, night: 0.7 };
/** Dehors, les sols plus bas que ça reçoivent la lueur d'une porte ouverte (m). */
const DOORSTEP = 0.4;
/** Hauteur hors d'atteinte : la cage d'escalier n'a pas de plafond, ou pas de sol. */
const FAR = 1e3;
/** Séparations d'étages que lit le nuanceur : quatre étages au plus. */
const MAX_SPLITS = 3;
/** Rayon suivi d'une lampe à un point d'une autre pièce : nombre et longueurs des pas, distance qui veut dire « dans le mur » (m). */
const RAY = { steps: 24, min: 0.05, max: 0.3, wall: 0.01 };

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

/** Par zone, trois lignes : boîte de lecture (x, z), hauteurs et boîte de lecture (y), sol, plafond et pièce. */
export function zoneTable(zones: readonly Zone[], { size, step, origin }: Pick<LightFile, 'size' | 'step' | 'origin'>): Float32Array<ArrayBuffer> {
  /** Première et dernière sondes prises entre deux murs, en coordonnées de texture. */
  const probes = (axis: 0 | 1 | 2, from: number, to: number): [number, number] => {
    const toTexture = (k: number) => (Math.max(0, Math.min(size[axis] - 1, k)) + 0.5) / size[axis];
    const at = (v: number) => (v - origin[axis]) / step[axis];
    const first = Math.ceil(at(from) + 1e-3), last = Math.floor(at(to) - 1e-3);
    const middle = (at(from) + at(to)) / 2;
    return first > last ? [toTexture(middle), toTexture(middle)] : [toTexture(first), toTexture(last)];
  };
  const table = new Float32Array(zones.length * 12);
  zones.forEach(({ x0, y0, x1, y1, bottom, top, floor, ceiling, room }, i) => {
    const x = probes(0, x0, x1), z = probes(2, -y1, -y0), y = probes(1, bottom, top);
    table.set([x[0], z[0], x[1], z[1]], i * 4);
    table.set([bottom, top, floor === null ? 0 : y[0], ceiling === null ? 1 : y[1]], (zones.length + i) * 4);
    table.set([floor ?? -FAR, ceiling ?? FAR, room, 0], (zones.length * 2 + i) * 4);
  });
  return table;
}

function flat(data: Uint8Array<ArrayBuffer>, width: number, height: number, filter: MagnificationTextureFilter): DataTexture {
  const t = new DataTexture(data, width, height, RedFormat, UnsignedByteType);
  t.minFilter = t.magFilter = filter;
  t.unpackAlignment = 1;
  t.needsUpdate = true;
  return t;
}

/** Sans plan : lecture libre partout, aucun coin assombri. */
const NO_ROOMS: RoomMap = {
  width: 1, height: 1, levels: 1, min: [0, 0], size: [1, 1], splits: [], zone: new Uint8Array([0]), wall: new Uint8Array([255]),
  zones: [{ x0: 0, y0: 0, x1: 0, y1: 0, bottom: 1, top: 0, floor: null, ceiling: null, room: 0 }],
};

const PARS = /* glsl */ `
#include <common>
uniform mediump sampler3D lvFaces;
uniform mediump sampler3D lvSides;
uniform vec3 lvMin;
uniform vec3 lvSize;
uniform vec3 lvCells;
uniform vec3 lvFade;
uniform sampler2D lvRooms;
uniform sampler2D lvWalls;
uniform highp sampler2D lvZones;
uniform vec4 lvPlan;
uniform vec3 lvSplit;
uniform vec2 lvStack;
uniform vec3 lvDay;
uniform vec3 lvNight;
uniform float lvOpen;

// Case du plan sous un point : les étages sont empilés dans l'image.
vec2 lvCell( vec3 p ) {
  float level = dot( step( lvSplit, vec3( p.y ) ), vec3( 1.0 ) );
  vec2 uv = ( vec2( p.x, - p.z ) - lvPlan.xy ) / lvPlan.zw;
  return vec2( uv.x, ( level + clamp( uv.y, lvStack.y, 1.0 - lvStack.y ) ) / lvStack.x );
}

#if NUM_POINT_LIGHTS > 0
uniform vec4 lvLamps[ NUM_POINT_LIGHTS ];

// Une lampe éclaire sa pièce. Ailleurs, sa lumière ne passe que par une porte ou une fenêtre : on suit le rayon sur le plan.
float lvSeen( vec4 lamp, vec3 p, vec4 ends, float glow ) {
  if ( lamp.w > 0.5 ) {
    if ( ends.z == lamp.w ) return 1.0;
    if ( glow < 0.01 ) return 0.0;
  } else {
    glow = 1.0;
  }
  bool isOpen = ends.x < -${FAR / 2}.0 || ends.y > ${FAR / 2}.0;
  if ( ! isOpen && step( lvSplit, vec3( p.y ) ) != step( lvSplit, vec3( lamp.y ) ) ) return 0.0;
  vec2 way = p.xz - lamp.xz;
  float whole = length( way ), gone = 0.0;
  for ( int k = 0; k < ${RAY.steps}; k ++ ) {
    vec2 at = lamp.xz + way * ( gone / whole );
    float clear = texture( lvWalls, lvCell( vec3( at.x, p.y, at.y ) ) ).r * ${REACH};
    if ( clear < ${RAY.wall} ) return 0.0;
    gone += clamp( clear, ${RAY.min}, ${RAY.max} );
    if ( gone >= whole ) break;
  }
  return glow;
}
#endif

float lvCorner( float away ) {
  float near = 1.0 - clamp( away, 0.0, 1.0 );
  return 1.0 - ${CORNER} * near * near;
}

vec3 lvRead( vec3 uvw, vec3 n, float set, float tint ) {
  uvw.z = ( clamp( uvw.z, 0.5 / lvCells.z, 1.0 - 0.5 / lvCells.z ) + set ) * 0.5;
  vec4 a = texture( lvFaces, uvw );
  vec4 b = texture( lvSides, uvw );
  vec3 w = n * n;
  float e = w.x * ( n.x > 0.0 ? a.x : a.y ) + w.y * ( n.y > 0.0 ? a.z : a.w ) + w.z * ( n.z > 0.0 ? b.x : b.y );
  vec2 t = mix( vec2( 1.0 ), b.zw * 2.0, tint );
  return e * vec3( t.x, ( 1.0 - 0.2126 * t.x - 0.0722 * t.y ) / 0.7152, t.y );
}
`;

/** Où est ce point : position, normales, zone du plan. */
const PLACE = /* glsl */ `
vec3 lvN = transformNormalByInverseViewMatrix( geometryNormal, viewMatrix );
vec3 lvG = transformNormalByInverseViewMatrix( nonPerturbedNormal, viewMatrix );
vec3 lvAt = ( ( vec4( geometryPosition, 1.0 ) - viewMatrix[ 3 ] ) * viewMatrix ).xyz;
vec3 lvP = lvAt + lvG * ${SURFACE_OFFSET};
int lvZone = int( texture( lvRooms, lvCell( lvP ) ).r * 255.0 + 0.5 );
vec4 lvEnds = texelFetch( lvZones, ivec2( lvZone, 2 ), 0 );
// Une façade ou un auvent n'est pas éclairé par les pièces qui sont derrière ; le pas de porte, lui, garde leur lueur.
float lvGlow = lvZone == ${OUTSIDE} ? lvG.y * lvG.y * step( lvP.y, ${DOORSTEP} ) : 1.0;
`;

/**
 * Boucle des lumières de Three.js, où une lampe posée n'éclaire plus à travers les murs. Une lampe éteinte ou trop loin ne coûte
 * rien : on peut donc les garder toutes, jour et nuit, sans jamais changer de programme.
 */
export const LAMP_LOOP = ShaderChunk.lights_fragment_begin
  .replace('IncidentLight directLight;', (found) => `${found}\n${PLACE}`)
  .replace(/(getPointLightInfo\( pointLight[^;]*;)([^]*?)(RE_Direct\([^;]*;)/, (_, info: string, shadow: string, direct: string) => `${info}
		if ( directLight.visible ) directLight.color *= lvSeen( lvLamps[ i ], lvP, lvEnds, lvGlow );${shadow}if ( directLight.visible ) ${direct}`);

/** Remplace la lumière ambiante, l'hémisphère et la part diffuse de l'environnement ; les reflets suivent la clarté du lieu. */
const APPLY = /* glsl */ `
#include <lights_fragment_maps>
{
  vec3 lvUvw = ( lvP - lvMin ) / lvSize;
  vec3 lvBorder = smoothstep( vec3( 0.0 ), lvFade, lvUvw ) * smoothstep( vec3( 0.0 ), lvFade, 1.0 - lvUvw );
  float lvIn = lvBorder.x * lvBorder.y * lvBorder.z;
  // Dans une pièce, on ne lit que les sondes de cette pièce, et les coins s'assombrissent.
  float lvAo = 1.0;
  vec4 lvRise = texelFetch( lvZones, ivec2( lvZone, 1 ), 0 );
  if ( lvP.y > lvRise.x && lvP.y < lvRise.y ) {
    vec4 lvBox = texelFetch( lvZones, ivec2( lvZone, 0 ), 0 );
    lvUvw = clamp( lvUvw, vec3( lvBox.x, lvRise.z, lvBox.y ), vec3( lvBox.z, lvRise.w, lvBox.w ) );
    lvIn = 1.0;
    float lvAside = texture( lvWalls, lvCell( vec3( lvAt.x + lvG.x * ${REACH}, lvP.y, lvAt.z + lvG.z * ${REACH} ) ) ).r;
    float lvAbove = min( lvAt.y - lvEnds.x, lvEnds.y - lvAt.y ) / ${REACH} + lvG.y * lvG.y;
    lvAo = lvCorner( lvAside ) * lvCorner( lvAbove );
  } else {
    lvIn *= lvGlow;
  }
  // En plein air : ciel au-dessus, sol clair en dessous. Sert dehors, et adoucit l'intérieur vu d'en haut (maquette).
  float lvSky = mix( 0.5, 0.9, lvN.y * 0.5 + 0.5 );
  vec3 lvDayE = lvRead( lvUvw, lvN, 0.0, ${TINT.day.toFixed(2)} );
  lvDayE = mix( vec3( lvSky ), mix( lvDayE, max( lvDayE, vec3( lvSky * 0.9 ) ), lvOpen ), lvIn );
  vec3 lvE = lvDayE * lvDay;
  if ( lvNight.r > 0.0 ) lvE += lvRead( lvUvw, lvN, 1.0, ${TINT.night.toFixed(2)} ) * lvNight * lvIn;
  lvE *= lvAo;
  #if defined( RE_IndirectDiffuse )
    irradiance = PI * lvE;
    iblIrradiance = vec3( 0.0 );
  #endif
  #if defined( RE_IndirectSpecular )
    // Un reflet n'est jamais plus clair que la pièce qu'il reflète : sinon le sol brille au pied d'un mur sans fenêtre.
    float lvLight = dot( lvE, vec3( 0.2126, 0.7152, 0.0722 ) );
    radiance = min( radiance * clamp( 1.6 * lvLight, 0.03, 1.0 ), vec3( max( 1.1 * lvLight, 0.02 ) ) );
  #endif
}
`;

export class LightVolume {
  private readonly uniforms: Record<string, IUniform>;
  private readonly rooms: RoomMap;
  private readonly patched = new WeakSet<MeshStandardMaterial>();

  constructor(readonly file: LightFile, plan: PlanData | null = null) {
    const { size, step, origin } = file;
    const min = new Vector3(...origin).sub(new Vector3(...step).multiplyScalar(0.5));
    const extent = new Vector3(size[0] * step[0], size[1] * step[1], size[2] * step[2]);
    // Un fichier sans jeu « soir » : on répète le jour, jamais lu tant que `lvNight` est nul.
    const two = (parts: Uint8Array[]) => (parts.length > 1 ? parts.slice(0, 2) : [parts[0], parts[0]]);
    const rooms = this.rooms = plan ? roomMap(plan) : NO_ROOMS;
    const zones = new DataTexture(zoneTable(rooms.zones, file), rooms.zones.length, 3, RGBAFormat, FloatType);
    zones.needsUpdate = true;
    const splits = Array.from({ length: MAX_SPLITS }, (_, i) => rooms.splits[i] ?? FAR);
    this.uniforms = {
      lvFaces: { value: stack(two(file.faces), size) },
      lvSides: { value: stack(two(file.sides), size) },
      lvMin: { value: min },
      lvSize: { value: extent },
      lvCells: { value: new Vector3(...size) },
      lvFade: { value: FADE.clone().divide(extent) },
      lvRooms: { value: flat(rooms.zone, rooms.width, rooms.height * rooms.levels, NearestFilter) },
      lvWalls: { value: flat(rooms.wall, rooms.width, rooms.height * rooms.levels, LinearFilter) },
      lvZones: { value: zones },
      lvPlan: { value: new Vector4(...rooms.min, ...rooms.size) },
      lvSplit: { value: new Vector3(...splits) },
      lvStack: { value: new Vector2(rooms.levels, 0.5 / rooms.height) },
      lvDay: { value: new Color(1, 1, 1) },
      lvNight: { value: new Color(0, 0, 0) },
      lvOpen: { value: 0 },
      lvLamps: { value: Array.from({ length: MAX_LAMPS }, () => new Vector4()) },
    };
  }

  /** Charge le volume d'une maison ; null s'il n'existe pas ou si le navigateur ne sait pas le lire (éclairage simple). */
  static async load(url: string, plan: PlanData | null): Promise<LightVolume | null> {
    if (typeof DecompressionStream === 'undefined') return null;
    try {
      const res = await fetch(url);
      if (!res.ok || /text\/html/.test(res.headers.get('content-type') ?? '')) return null;
      return new LightVolume(decodeLightFile(await gunzip(await res.arrayBuffer())), plan);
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
        .replace('#include <lights_fragment_begin>', LAMP_LOOP)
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

  /** Lampes posées, dans l'ordre des lumières de la scène : chacune reste dans sa pièce. */
  setLamps(positions: readonly Vector3[]) {
    const lamps = this.uniforms.lvLamps.value as Vector4[];
    positions.slice(0, lamps.length).forEach(({ x, y, z }, i) => lamps[i].set(x, y, z, roomAt(this.rooms, x, -z, y)));
  }

  /** Les deux points sont-ils dans la même pièce ? Faux dehors et sur le seuil d'une porte. */
  sameRoom(a: Vector3, b: Vector3): boolean {
    const room = roomAt(this.rooms, a.x, -a.z, a.y);
    return room > 0 && room === roomAt(this.rooms, b.x, -b.z, b.y);
  }

  isOutside(p: Vector3): boolean {
    return isOutside(this.rooms, p.x, -p.z, p.y);
  }

  /** Clarté moyenne au point `p` (sert à adapter l'exposition au passage des portes). */
  brightness(p: Vector3): number {
    const day = this.uniforms.lvDay.value as Color, night = this.uniforms.lvNight.value as Color;
    const mean = (set: number) => (sampleFaces(this.file, set, p, UP) + sampleFaces(this.file, set, p, EAST) + sampleFaces(this.file, set, p, WEST)) / 3;
    return mean(0) * day.g + (this.file.sets.length > 1 ? mean(1) * night.g : 0);
  }

  dispose() {
    for (const name of ['lvFaces', 'lvSides', 'lvRooms', 'lvWalls', 'lvZones']) (this.uniforms[name].value as Texture).dispose();
  }
}

const UP = new Vector3(0, 1, 0), EAST = new Vector3(1, 0, 0), WEST = new Vector3(-1, 0, 0);
