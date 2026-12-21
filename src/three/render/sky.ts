/**
 * Le dehors vu depuis la maison : ciel, nuages, collines au loin et pré. Illustratif : ce n'est pas la vue réelle du bien.
 * Affiché seulement pendant la visite à pied ; vue d'en haut, la maison est une maquette sur le fond de la page.
 */
import { BackSide, CircleGeometry, Color, Group, Mesh, ShaderMaterial, SphereGeometry, Vector3 } from 'three';
import type { Daylight } from './daylight';

const RADIUS = 160;
/** Sous la pelouse de la parcelle (-0,15 m) : jamais de scintillement entre les deux. */
const MEADOW_Y = -0.24;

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

  // Nuages : une couche plate, étirée vers l'horizon.
  vec2 plane = d.xz / ( up + 0.14 );
  float puff = smoothstep( 0.52, 0.8, fbm( plane * 1.15 + 3.7 ) ) * smoothstep( 0.03, 0.2, up );
  vec3 lit = mix( horizon, vec3( 1.0 ), 0.35 + 0.5 * sunPower );
  col = mix( col, lit, puff * 0.75 );

  // Deux rangs de collines, puis la haie d'arbres la plus proche.
  float a = atan( d.z, d.x );
  float far = 0.045 + 0.035 * noise( vec2( a * 2.2 + 9.0, 1.0 ) );
  float near = 0.022 + 0.022 * noise( vec2( a * 6.0 + 2.0, 4.0 ) ) + 0.012 * noise( vec2( a * 60.0, 7.0 ) );
  col = mix( col, mix( land, horizon, 0.62 ), smoothstep( 0.004, -0.004, d.y - far ) );
  col = mix( col, mix( land * 0.8, horizon, 0.22 ), smoothstep( 0.003, -0.003, d.y - near ) );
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

const MEADOW_FRAGMENT = /* glsl */ `
uniform vec3 horizon, land;
varying vec3 vWorld;
${NOISE}
void main() {
  float d = length( vWorld.xz - cameraPosition.xz );
  float patches = fbm( vWorld.xz * 0.09 );
  float blades = noise( vWorld.xz * 9.0 ) * smoothstep( 30.0, 4.0, d );
  vec3 col = land * ( 0.62 + 0.5 * patches + 0.22 * blades );
  col = mix( col, mix( land * 0.8, horizon, 0.22 ), smoothstep( 25.0, 130.0, d ) );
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
  };
  private readonly dome: Mesh<SphereGeometry, ShaderMaterial>;
  private readonly meadow: Mesh<CircleGeometry, ShaderMaterial>;

  constructor() {
    const common = { uniforms: this.uniforms, depthWrite: false, toneMapped: false };
    this.dome = new Mesh(new SphereGeometry(RADIUS, 48, 24), new ShaderMaterial({ ...common, vertexShader: DOME_VERTEX, fragmentShader: DOME_FRAGMENT, side: BackSide }));
    this.meadow = new Mesh(new CircleGeometry(RADIUS * 0.98, 48).rotateX(-Math.PI / 2), new ShaderMaterial({ ...common, vertexShader: MEADOW_VERTEX, fragmentShader: MEADOW_FRAGMENT }));
    this.meadow.position.y = MEADOW_Y;
    this.dome.renderOrder = -3;
    this.meadow.renderOrder = -2;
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
