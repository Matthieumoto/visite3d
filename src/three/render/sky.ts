/**
 * Le dehors vu depuis la maison : ciel, nuages, collines, champs et rue. Illustratif : ce n'est pas la vue réelle du bien.
 * Affiché seulement pendant la visite à pied ; vue d'en haut, la maison est une maquette sur le fond de la page.
 */
import { BackSide, CircleGeometry, Color, Group, Mesh, ShaderMaterial, SphereGeometry, Vector3 } from 'three';
import type { Daylight } from './daylight';

const RADIUS = 160;
/** Sous la pelouse de la parcelle (-0,15 m) : jamais de scintillement entre les deux. */
const MEADOW_Y = -0.24;
/** Hors de vue. */
const NO_STREET = 1e4;

const NOISE = /* glsl */ `
float hash( vec2 p ) { return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ); }
float noise( vec2 p ) {
  vec2 i = floor( p ), f = fract( p );
  f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( hash( i ), hash( i + vec2( 1, 0 ) ), f.x ), mix( hash( i + vec2( 0, 1 ) ), hash( i + vec2( 1, 1 ) ), f.x ), f.y );
}
float fbm( vec2 p ) {
  float v = 0.0, a = 0.5;
  for ( int i = 0; i < 5; i ++ ) { v += a * noise( p ); p = p * 2.03 + 17.0; a *= 0.5; }
  return v;
}
`;

const DOME_VERTEX = /* glsl */ `
varying vec3 vDir;
void main() {
  vDir = normalize( position );
  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}
`;

const DOME_FRAGMENT = /* glsl */ `
uniform vec3 zenith, horizon, land, sunColor, sunDir;
uniform float sunPower;
varying vec3 vDir;
${NOISE}
void main() {
  vec3 d = normalize( vDir );
  float up = max( d.y, 0.0 );
  vec3 col = mix( horizon, zenith, 1.0 - pow( 1.0 - up, 3.2 ) );
  float toSun = max( dot( d, sunDir ), 0.0 );
  col += sunColor * sunPower * ( 0.22 * pow( toSun, 8.0 ) + 0.5 * pow( toSun, 90.0 ) + 2.0 * smoothstep( 0.9994, 0.9998, toSun ) );

  // La nuit : des étoiles, serrées vers l'horizon comme les nuages, et des nuages à peine visibles.
  float day = clamp( dot( horizon, vec3( 0.53 ) ), 0.06, 1.0 );
  if ( day < 0.25 ) {
    vec2 q = d.xz / ( up + 0.35 ) * 42.0, cell = floor( q );
    vec2 at = 0.2 + 0.6 * vec2( hash( cell + 7.0 ), hash( cell + 13.0 ) );
    float star = step( 0.94, hash( cell ) ) * smoothstep( mix( 0.12, 0.045, up ), 0.01, length( fract( q ) - at ) );
    col += star * ( 0.25 + 0.75 * hash( cell + 21.0 ) ) * smoothstep( 0.25, 0.08, day ) * smoothstep( 0.04, 0.2, up );
  }

  // Nuages : une couche plate, étirée vers l'horizon.
  vec2 plane = d.xz / ( up + 0.14 );
  float puff = up > 0.03 ? smoothstep( 0.52, 0.8, fbm( plane * 1.15 + 3.7 ) ) * smoothstep( 0.03, 0.2, up ) : 0.0;
  vec3 lit = mix( horizon, vec3( 1.0 ), ( 0.35 + 0.5 * sunPower ) * day );
  col = mix( col, lit, puff * 0.75 );

  // Deux rangs de collines, puis la haie d'arbres la plus proche.
  float a = atan( d.z, d.x );
  float far = 0.045 + 0.035 * noise( vec2( a * 2.2 + 9.0, 1.0 ) );
  float near = 0.022 + 0.022 * noise( vec2( a * 6.0 + 2.0, 4.0 ) ) + 0.012 * noise( vec2( a * 60.0, 7.0 ) );
  col = mix( col, mix( land, horizon, 0.62 ), smoothstep( 0.004, -0.004, d.y - far ) );
  // Les arbres : des houppiers plus clairs en haut, le pied dans l'ombre.
  float crowns = d.y < near + 0.003 ? fbm( vec2( a * 70.0, d.y * 240.0 ) ) : 0.0;
  vec3 trees = land * vec3( 0.86, 0.95, 0.72 ) * ( 0.42 + 0.75 * crowns ) * ( 0.7 + 0.45 * clamp( d.y / near, 0.0, 1.0 ) );
  col = mix( col, mix( trees, horizon, 0.2 ), smoothstep( 0.003, -0.003, d.y - near ) );
  gl_FragColor = vec4( col, 1.0 );
  #include <colorspace_fragment>
}
`;

const MEADOW_VERTEX = /* glsl */ `
varying vec3 vWorld;
void main() {
  vWorld = ( modelMatrix * vec4( position, 1.0 ) ).xyz;
  gl_Position = projectionMatrix * viewMatrix * vec4( vWorld, 1.0 );
}
`;

/** Hauteurs et couleurs de la rue par rapport à l'herbe. Les `if` évitent aux téléphones de calculer ce qui ne se voit pas. */
const MEADOW_FRAGMENT = /* glsl */ `
uniform vec3 horizon, land;
uniform float street;
varying vec3 vWorld;
${NOISE}
/** 1 entre a et b, avec un bord net à toute distance. */
float band( float x, float a, float b ) {
  float w = max( fwidth( x ), 0.004 );
  return smoothstep( a - w, a + w, x ) * smoothstep( b + w, b - w, x );
}
void main() {
  vec2 p = vWorld.xz;
  float d = length( p - cameraPosition.xz ), s = p.y - street;
  float path = band( s, 0.3, 1.75 ), road = band( s, 1.9, 7.42 );
  float kerb = max( band( s, 1.75, 1.9 ), band( s, 7.42, 7.57 ) );
  float joint = band( abs( fract( p.x / 1.5 ) - 0.5 ), -1.0, 0.008 );
  float dash = band( s, 4.6, 4.72 ) * band( mod( p.x, 13.0 ), 0.0, 3.0 );

  // L'herbe d'en face, puis des parcelles : blé mûr, prairie, labour.
  vec3 col = land * vec3( 0.88, 0.98, 0.56 );
  float away = smoothstep( 26.0, 34.0, d );
  if ( max( path, road ) < 0.999 ) {
    float grain = d < 30.0 ? noise( p * 9.0 ) * smoothstep( 30.0, 4.0, d ) : 0.0;
    float crop = hash( floor( mat2( 0.94, 0.34, -0.34, 0.94 ) * p / vec2( 58.0, 34.0 ) ) + 3.0 );
    vec3 grown = crop < 0.42 ? vec3( 1.5, 1.2, 0.62 ) : crop < 0.8 ? vec3( 0.82, 0.98, 0.5 ) : vec3( 1.06, 0.86, 0.62 );
    float tufts = fbm( p * mix( 0.09, 0.2, step( 30.0, d ) ) );
    col = mix( col * ( 0.5 + 0.55 * tufts + 0.25 * grain ), land * grown * ( 0.72 + 0.3 * tufts ), away );
  }

  // La rue passe devant la parcelle : trottoir, bordure, chaussée, bordure.
  if ( s > 0.0 && s < 8.0 ) {
    float stone = dot( land, vec3( 0.25, 0.55, 0.2 ) ), sharp = smoothstep( 14.0, 3.0, d );
    vec3 slabs = vec3( 1.62, 1.55, 1.42 ) * stone * ( 0.9 + 0.2 * noise( p * 23.0 ) * sharp + 0.08 * noise( p * 1.3 ) );
    vec3 tar = vec3( 0.77, 0.76, 0.76 ) * stone * ( 0.84 + 0.22 * fbm( vec2( p.x * 0.25, p.y * 1.4 ) ) + 0.18 * noise( p * 31.0 ) * sharp );
    col = mix( col, slabs * ( 1.0 - 0.3 * joint * smoothstep( 22.0, 6.0, d ) ), path );
    col = mix( col, mix( tar, vec3( 2.5 ) * stone, 0.8 * dash ), road );
    col = mix( col, vec3( 1.95, 1.9, 1.8 ) * stone, kerb );
  }

  col = mix( col, mix( land * 0.8, horizon, 0.3 ), 0.72 * smoothstep( 30.0, 150.0, d ) );
  gl_FragColor = vec4( col, 1.0 );
  #include <colorspace_fragment>
}
`;

export class Sky {
  readonly group = new Group();
  private readonly uniforms = {
    zenith: { value: new Color() },
    horizon: { value: new Color() },
    land: { value: new Color() },
    sunColor: { value: new Color() },
    sunDir: { value: new Vector3(0, 1, 0) },
    sunPower: { value: 1 },
    street: { value: NO_STREET },
  };
  private readonly dome: Mesh<SphereGeometry, ShaderMaterial>;
  private readonly meadow: Mesh<CircleGeometry, ShaderMaterial>;

  constructor() {
    const common = { uniforms: this.uniforms, depthWrite: false, toneMapped: false };
    this.dome = new Mesh(new SphereGeometry(RADIUS, 48, 24), new ShaderMaterial({ ...common, vertexShader: DOME_VERTEX, fragmentShader: DOME_FRAGMENT, side: BackSide }));
    this.meadow = new Mesh(new CircleGeometry(RADIUS * 0.98, 48).rotateX(-Math.PI / 2), new ShaderMaterial({ ...common, vertexShader: MEADOW_VERTEX, fragmentShader: MEADOW_FRAGMENT }));
    this.meadow.position.y = MEADOW_Y;
    // Après la maison : ce qu'un mur cache n'est pas calculé. Avant les vitres, qui sont transparentes.
    this.dome.renderOrder = 10;
    this.meadow.renderOrder = 11;
    for (const mesh of [this.dome, this.meadow]) {
      mesh.frustumCulled = false;
      mesh.raycast = () => {};                    // jamais cliquable
    }
    this.group.add(this.dome, this.meadow);
    this.group.visible = false;
  }

  set(day: Daylight, sunDir: Vector3) {
    const u = this.uniforms;
    u.zenith.value.copy(day.zenith);
    u.horizon.value.copy(day.horizon);
    u.land.value.copy(day.land);
    u.sunColor.value.copy(day.sunColor);
    u.sunDir.value.copy(sunDir).normalize();
    u.sunPower.value = day.sunPower;
  }

  /** La rue longe la parcelle de ce côté (z de la scène). */
  setStreet(z: number) {
    this.uniforms.street.value = z;
  }

  /** Le ciel suit le visiteur : on n'en atteint jamais le bord. */
  follow(p: Vector3) {
    this.dome.position.set(p.x, 0, p.z);
    this.meadow.position.set(p.x, MEADOW_Y, p.z);
  }

  dispose() {
    for (const mesh of [this.dome, this.meadow]) {
      mesh.geometry.dispose();
      mesh.material.dispose();
    }
  }
}
