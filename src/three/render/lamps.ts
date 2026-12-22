/**
 * Lampes posées (lampadaires, lampes de chevet, appliques) : la nuit, seules les plus proches du visiteur éclairent
 * vraiment. Leur nombre est fixe, sinon Three.js recompile tous les matériaux. Les plafonniers sont dans le volume.
 */
import { PointLight, type Object3D, type Vector3 } from 'three';

/** Lampes allumées en même temps, au plus. */
export const MAX_LAMPS = 5;

export interface Lamp {
  /** Dans le repère du parent. */
  position: Vector3;
  color: string;
  intensity: number;
  distance: number;
}

export class LampPool {
  private readonly lights: PointLight[];
  private lamps: readonly Lamp[] = [];
  private level = 0;

  constructor(parent: Object3D, size: number) {
    this.lights = Array.from({ length: size }, () => {
      const light = new PointLight('#ffffff', 0, 1, 2);
      light.visible = false;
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

  /** 0 = plein jour (lumières retirées du calcul), 1 = nuit. */
  setLevel(level: number) {
    this.level = level;
    for (const l of this.lights) l.visible = level > 0;
  }

  /** À appeler quand le visiteur ou une lampe a bougé. */
  update(viewer: Vector3) {
    if (this.level <= 0) return;
    const nearest = [...this.lamps].sort((a, b) => a.position.distanceToSquared(viewer) - b.position.distanceToSquared(viewer));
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
