/**
 * Meubles générés dans le code, pour les emplacements où aucun modèle CC0 crédible n'existe
 * (canapé scandinave, tables à manger, banc TV industriel). Aucune licence tierce. Origine au sol, au centre ; face avant vers +Z.
 * Les matériaux `tint_*` sont recolorés par les variantes du catalogue.
 */
import { BoxGeometry, CylinderGeometry, Group, Mesh, MeshStandardMaterial, type BufferGeometry } from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import type { ProceduralFurniture } from '../types';

const oak = () => new MeshStandardMaterial({ name: 'oak', color: '#b48a5e', roughness: 0.55 });
const steel = () => new MeshStandardMaterial({ name: 'steel', color: '#1f1f21', roughness: 0.45, metalness: 0.7 });

function add(group: Group, geo: BufferGeometry, mat: MeshStandardMaterial, x: number, y: number, z: number) {
  const m = new Mesh(geo, mat);
  m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true;
  group.add(m);
  return m;
}

function sofa(p: ProceduralFurniture, color: string): Group {
  const g = new Group();
  const fabric = new MeshStandardMaterial({ name: 'tint_fabric', color, roughness: 0.95 });
  const legs = oak();
  const { width: W, depth: D, height: H } = p;
  const legH = 0.12, arm = 0.16, baseH = 0.2, seatH = 0.17, backT = 0.2;
  const inner = W - 2 * arm;
  // Socle, accoudoirs, dossier
  add(g, new RoundedBoxGeometry(W, baseH, D, 2, 0.03), fabric, 0, legH + baseH / 2, 0);
  for (const s of [-1, 1]) add(g, new RoundedBoxGeometry(arm, 0.62 - legH, D, 3, 0.05), fabric, s * (W - arm) / 2, legH + (0.62 - legH) / 2, 0);
  add(g, new RoundedBoxGeometry(inner, H - legH - baseH, backT, 3, 0.06), fabric, 0, legH + baseH + (H - legH - baseH) / 2, -D / 2 + backT / 2);
  // 3 coussins d'assise + 3 de dossier
  const cw = inner / 3;
  for (let i = 0; i < 3; i++) {
    const x = -inner / 2 + cw * (i + 0.5);
    add(g, new RoundedBoxGeometry(cw - 0.01, seatH, D - backT - 0.02, 3, 0.06), fabric, x, legH + baseH + seatH / 2, backT / 2);
    const back = add(g, new RoundedBoxGeometry(cw - 0.02, 0.42, 0.16, 3, 0.07), fabric, x, legH + baseH + seatH + 0.2, -D / 2 + backT + 0.07);
    back.rotation.x = -0.12;
  }
  const legGeo = new CylinderGeometry(0.022, 0.016, legH, 12);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) add(g, legGeo, legs, sx * (W / 2 - 0.08), legH / 2, sz * (D / 2 - 0.08));
  return g;
}

function table(p: ProceduralFurniture, color: string): Group {
  const g = new Group();
  const top = new MeshStandardMaterial({ name: 'tint_wood', color, roughness: 0.5 });
  const { width: W, depth: D, height: H } = p;
  const topT = p.legs === 'steel' ? 0.04 : 0.035;
  add(g, new RoundedBoxGeometry(W, topT, D, 2, 0.008), top, 0, H - topT / 2, 0);
  const legH = H - topT;
  if (p.legs === 'steel') {
    // Piètement acier en U de chaque côté + traverse
    const m = steel(), t = 0.04;
    for (const sx of [-1, 1]) {
      const x = sx * (W / 2 - 0.12);
      for (const sz of [-1, 1]) add(g, new BoxGeometry(t, legH, t), m, x, legH / 2, sz * (D / 2 - 0.06));
      add(g, new BoxGeometry(t, t, D - 0.12), m, x, legH - t / 2, 0);
      add(g, new BoxGeometry(t, t, D - 0.12), m, x, 0.08, 0);
    }
    add(g, new BoxGeometry(W - 0.24, t, t), m, 0, 0.08, 0);
  } else {
    // Pieds tournés (fûts superposés) + ceinture
    const wood = new MeshStandardMaterial({ name: 'tint_wood_legs', color, roughness: 0.5 });
    const apronH = 0.09;
    for (const sz of [-1, 1]) add(g, new BoxGeometry(W - 0.16, apronH, 0.025), wood, 0, legH - apronH / 2, sz * (D / 2 - 0.06));
    for (const sx of [-1, 1]) add(g, new BoxGeometry(0.025, apronH, D - 0.16), wood, sx * (W / 2 - 0.06), legH - apronH / 2, 0);
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) {
      const x = sx * (W / 2 - 0.06), z = sz * (D / 2 - 0.06);
      add(g, new BoxGeometry(0.06, apronH + 0.02, 0.06), wood, x, legH - apronH / 2, z);
      add(g, new CylinderGeometry(0.03, 0.022, legH - apronH - 0.12, 14), wood, x, 0.12 + (legH - apronH - 0.12) / 2, z);
      add(g, new CylinderGeometry(0.038, 0.038, 0.05, 14), wood, x, 0.12, z);
      add(g, new CylinderGeometry(0.02, 0.026, 0.095, 14), wood, x, 0.0475, z);
    }
  }
  return g;
}

/** Banc TV bas : plateau et étagère en bois, cadre en acier (style atelier). */
function media(p: ProceduralFurniture, color: string): Group {
  const g = new Group();
  const wood = new MeshStandardMaterial({ name: 'tint_wood', color, roughness: 0.6 });
  const m = steel();
  const { width: W, depth: D, height: H } = p;
  const t = 0.03, boardT = 0.035;
  add(g, new BoxGeometry(W, boardT, D), wood, 0, H - boardT / 2, 0);
  add(g, new BoxGeometry(W - 2 * t, boardT, D - 2 * t), wood, 0, 0.14, 0);
  for (const sx of [-1, 1]) for (const sz of [-1, 1]) add(g, new BoxGeometry(t, H - boardT, t), m, sx * (W / 2 - t / 2), (H - boardT) / 2, sz * (D / 2 - t / 2));
  for (const sz of [-1, 1]) add(g, new BoxGeometry(W - 2 * t, t, t), m, 0, H - boardT - t / 2, sz * (D / 2 - t / 2));
  for (const sx of [-1, 1]) add(g, new BoxGeometry(t, t, D - 2 * t), m, sx * (W / 2 - t / 2), H - boardT - t / 2, 0);
  return g;
}

export function buildProceduralFurniture(p: ProceduralFurniture, color: string): Group {
  return p.kind === 'sofa' ? sofa(p, color) : p.kind === 'media' ? media(p, color) : table(p, color);
}
