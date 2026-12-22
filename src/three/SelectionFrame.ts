/** Repère du meuble choisi : empreinte au sol et arêtes de sa boîte. Rouge quand la place ne convient pas. */
import { BoxGeometry, EdgesGeometry, Group, LineBasicMaterial, LineSegments, Mesh, MeshBasicMaterial, PlaneGeometry, type Object3D } from 'three';

const COLOR = { ok: '#2f6df6', blocked: '#d23b2f' };
const MARGIN = 0.03;
const LIFT = 0.012;

export interface FramedItem {
  node: Object3D;
  /** Demi-emprise [x, z] et hauteur, dans le repère du meuble. */
  half: [number, number];
  height: number;
}

export class SelectionFrame {
  private readonly group = new Group();
  private readonly plate = new Mesh(new PlaneGeometry(1, 1).rotateX(-Math.PI / 2), new MeshBasicMaterial({ transparent: true, opacity: 0.2, depthWrite: false }));
  private readonly edges = new LineSegments(new EdgesGeometry(new BoxGeometry(1, 1, 1).translate(0, 0.5, 0)), new LineBasicMaterial({ transparent: true, opacity: 0.9 }));

  constructor() {
    this.group.userData = { dynamic: true };
    this.group.add(this.plate, this.edges);
    this.plate.position.y = LIFT;
    this.plate.renderOrder = 2;
    this.edges.renderOrder = 3;
    for (const o of [this.plate, this.edges]) o.raycast = () => {};   // jamais cliquable
    this.setBlocked(false);
  }

  show(item: FramedItem | null): void {
    this.group.removeFromParent();
    if (!item) return;
    const [w, d] = [item.half[0] * 2 + MARGIN, item.half[1] * 2 + MARGIN];
    this.plate.scale.set(w, 1, d);
    this.edges.scale.set(w, Math.max(item.height, 0.02) + MARGIN / 2, d);
    item.node.add(this.group);
  }

  setBlocked(blocked: boolean): void {
    const color = blocked ? COLOR.blocked : COLOR.ok;
    this.plate.material.color.set(color);
    this.edges.material.color.set(color);
  }

  dispose(): void {
    this.group.removeFromParent();
    this.plate.geometry.dispose();
    this.plate.material.dispose();
    this.edges.geometry.dispose();
    this.edges.material.dispose();
  }
}
