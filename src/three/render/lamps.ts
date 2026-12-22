/**
 * Lampes posées (lampadaires, lampes de chevet, appliques) : la nuit, seules les plus proches du visiteur éclairent
 * vraiment. Leur nombre est fixe, sinon Three.js recompile tous les matériaux. Les plafonniers sont dans le volume.
 */
import { PointLight, Vector3, type Object3D } from 'three';

/** Lampes allumées en même temps, au plus. */
export const MAX_LAMPS = 5;

export interface Lamp {
  /** Meuble qui la porte : elle le suit, même quand son étage s'écarte ou se soulève. */
  node: Object3D;
  /** Place de l'ampoule dans le repère du meuble. */
  at: readonly [number, number, number];
  color: string;
  intensity: number;
  distance: number;
}

function placeOf({ node, at }: Lamp): Vector3 {
  node.updateWorldMatrix(true, false);
  return node.localToWorld(new Vector3(...at));
}

export class LampPool {
  private readonly lights: PointLight[];
  private lamps: readonly Lamp[] = [];
  private level = 0;

  constructor(parent: Object3D, size: number) {
    this.lights = Array.from({ length: size }, () => {
      const light = new PointLight('#ffffff', 0, 1, 2);
      parent.add(light);
      return light;
    });
  }

  /** Places des lumières, dans l'ordre de la scène. */
  get positions(): readonly Vector3[] {
    return this.lights.map((light) => light.position);
  }

  setLamps(lamps: readonly Lamp[]) {
    this.lamps = lamps;
  }

  /** 0 = plein jour, 1 = nuit. Éteintes, les lumières restent dans la scène : leur nombre décide des programmes de la carte graphique. */
  setLevel(level: number) {
    this.level = level;
    if (level <= 0) for (const l of this.lights) l.intensity = 0;
  }

  /** À appeler quand le visiteur ou une lampe a bougé. */
  update(viewer: Vector3) {
    if (this.level <= 0) return;
    // Un étage ôté laisse ses places aux autres.
    const nearest = this.lamps.filter(({ node }) => node.parent?.visible !== false)
      .map((lamp) => ({ ...lamp, position: placeOf(lamp) }))
      .sort((a, b) => a.position.distanceToSquared(viewer) - b.position.distanceToSquared(viewer));
    this.lights.forEach((light, i) => {
      const lamp = nearest[i];
      if (!lamp) {
        light.intensity = 0;
        return;
      }
      light.position.copy(lamp.position);
      light.color.set(lamp.color);
      light.intensity = lamp.intensity * this.level;
      light.distance = lamp.distance;
    });
  }

  dispose() {
    for (const l of this.lights) {
      l.removeFromParent();
      l.dispose();
    }
  }
}
