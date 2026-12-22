/**
 * Lampes posées (lampadaires, lampes de chevet, appliques) : la nuit, seules les plus proches du visiteur éclairent
 * vraiment, celles de sa pièce d'abord. Leur nombre est fixe, sinon Three.js recompile tous les matériaux. Les plafonniers sont dans le volume.
 */
import { PointLight, Vector3, type Object3D } from 'three';

/** Lampes allumées en même temps, au plus. */
export const MAX_LAMPS = 5;
/** Une lampe d'une autre pièce éclaire derrière un mur : elle compte comme plus loin d'autant (m). */
const ELSEWHERE = 4;
/** Temps pour s'allumer ou s'éteindre quand on change de pièce (s). */
const FADE = 0.35;

export interface Lamp {
  /** Meuble qui la porte : elle le suit, même quand son étage s'écarte ou se soulève. */
  node: Object3D;
  /** Place de l'ampoule dans le repère du meuble. */
  at: readonly [number, number, number];
  color: string;
  intensity: number;
  distance: number;
}

/** Une lumière de la scène, et la lampe qu'elle montre. `glow` : de 0 éteinte à 1 allumée. */
interface Slot {
  readonly light: PointLight;
  lamp: Lamp | null;
  glow: number;
}

function placeOf({ node, at }: Lamp): Vector3 {
  node.updateWorldMatrix(true, false);
  return node.localToWorld(new Vector3(...at));
}

/** La même ampoule du même meuble, même si la liste a été refaite. */
const isSame = (a: Lamp, b: Lamp | null): boolean => a.node === b?.node && a.at === b.at;

export class LampPool {
  private readonly slots: readonly Slot[];
  private lamps: readonly Lamp[] = [];
  private level = 0;

  constructor(parent: Object3D, size: number) {
    this.slots = Array.from({ length: size }, () => {
      const light = new PointLight('#ffffff', 0, 1, 2);
      parent.add(light);
      return { light, lamp: null, glow: 0 };
    });
  }

  /** Places des lumières, dans l'ordre de la scène. */
  get positions(): readonly Vector3[] {
    return this.slots.map(({ light }) => light.position);
  }

  setLamps(lamps: readonly Lamp[]) {
    this.lamps = lamps;
  }

  /** 0 = plein jour, 1 = nuit. Éteintes, les lumières restent dans la scène : leur nombre décide des programmes de la carte graphique. */
  setLevel(level: number) {
    this.level = level;
    if (level > 0) return;
    for (const slot of this.slots) {
      slot.lamp = null;
      slot.light.intensity = 0;
    }
  }

  /**
   * À appeler à chaque image. `together` : ce point est-il dans la pièce du visiteur ? `dt` : temps écoulé (s) ; sans lui, tout
   * change d'un coup. Une lumière s'éteint à sa place avant de s'allumer ailleurs : sinon on la voit sauter en passant une porte.
   */
  update(viewer: Vector3, together: (at: Vector3) => boolean = () => true, dt = Infinity) {
    if (this.level <= 0) return;
    // Un étage ôté laisse ses places aux autres.
    const nearest = this.lamps.filter(({ node }) => node.parent?.visible !== false)
      .map((lamp) => {
        const position = placeOf(lamp);
        return { ...lamp, position, rank: position.distanceTo(viewer) + (together(position) ? 0 : ELSEWHERE) };
      })
      .sort((a, b) => a.rank - b.rank);
    const wanted = nearest.slice(0, this.slots.length), step = dt / FADE;
    for (const slot of this.slots) {
      const lamp = nearest.find((l) => isSame(l, slot.lamp));
      slot.glow = !lamp ? 0 : wanted.includes(lamp) ? Math.min(1, slot.glow + step) : Math.max(0, slot.glow - step);
      if (slot.glow <= 0) slot.lamp = null;
    }
    const waiting = wanted.filter((lamp) => !this.slots.some((slot) => isSame(lamp, slot.lamp)));
    this.slots.filter((slot) => !slot.lamp).forEach((slot, i) => {
      slot.lamp = waiting[i] ?? null;
      slot.glow = Math.min(1, step);
    });
    for (const { light, lamp, glow } of this.slots) {
      const shown = nearest.find((l) => isSame(l, lamp));
      light.intensity = shown ? shown.intensity * this.level * glow : 0;
      if (!shown) continue;
      light.position.copy(shown.position);
      light.color.set(shown.color);
      light.distance = shown.distance;
    }
  }

  dispose() {
    for (const { light } of this.slots) {
      light.removeFromParent();
      light.dispose();
    }
  }
}
