/**
 * Textures procédurales (canvas) utilisées tant qu'on n'a pas de vraies textures PBR.
 * Elles sont quasi-blanches : la couleur du matériau les teinte.
 */
import { CanvasTexture, RepeatWrapping, SRGBColorSpace } from 'three';
import type { ProceduralKind } from '../types';

function rng(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const grey = (v: number) => {
  const c = Math.max(0, Math.min(255, Math.round(v * 255)));
  return `rgb(${c},${c},${c})`;
};

function speckle(ctx: CanvasRenderingContext2D, size: number, count: number, r: () => number, dark = 0.18) {
  for (let i = 0; i < count; i++) {
    const v = r() > 0.5 ? 1 - r() * dark : 1 - r() * dark * 0.4;
    ctx.fillStyle = grey(v);
    const s = 0.6 + r() * 1.6;
    ctx.fillRect(r() * size, r() * size, s, s);
  }
}

function draw(kind: ProceduralKind, ctx: CanvasRenderingContext2D, S: number) {
  const r = rng(kind.length * 977 + 13);
  ctx.fillStyle = '#fff';
  ctx.fillRect(0, 0, S, S);

  switch (kind) {
    case 'roughcast':
      speckle(ctx, S, 9000, r, 0.22);
      break;
    case 'granite':
      speckle(ctx, S, 16000, r, 0.45);
      break;
    case 'concrete': {
      for (let i = 0; i < 120; i++) {
        const g = ctx.createRadialGradient(r() * S, r() * S, 0, r() * S, r() * S, 40 + r() * 80);
        g.addColorStop(0, `rgba(0,0,0,${0.03 + r() * 0.05})`);
        g.addColorStop(1, 'rgba(0,0,0,0)');
        ctx.fillStyle = g;
        ctx.fillRect(0, 0, S, S);
      }
      speckle(ctx, S, 2500, r, 0.2);
      break;
    }
    case 'parquet': {
      const planks = 6;
      const w = S / planks;
      for (let p = 0; p < planks; p++) {
        const split = 0.3 + r() * 0.4;
        const segs: [number, number][] = [
          [0, split * S],
          [split * S, S],
        ];
        for (const [y0, y1] of segs) {
          ctx.fillStyle = grey(0.86 + r() * 0.14);
          ctx.fillRect(p * w, y0, w, y1 - y0);
          // veinage
          ctx.strokeStyle = 'rgba(0,0,0,0.06)';
          for (let k = 0; k < 5; k++) {
            ctx.beginPath();
            const x = p * w + r() * w;
            ctx.moveTo(x, y0);
            ctx.lineTo(x + (r() - 0.5) * 6, y1);
            ctx.stroke();
          }
          ctx.fillStyle = 'rgba(0,0,0,0.35)';
          ctx.fillRect(p * w, y0, w, 1.5);
        }
        ctx.fillStyle = 'rgba(0,0,0,0.35)';
        ctx.fillRect(p * w, 0, 1.5, S);
      }
      break;
    }
    case 'tiles': {
      const n = 2;
      const t = S / n;
      for (let i = 0; i < n; i++)
        for (let j = 0; j < n; j++) {
          ctx.fillStyle = grey(0.93 + r() * 0.07);
          ctx.fillRect(i * t, j * t, t, t);
        }
      ctx.fillStyle = 'rgba(0,0,0,0.45)';
      for (let i = 0; i < n; i++) {
        ctx.fillRect(i * t - 1.5, 0, 3, S);
        ctx.fillRect(0, i * t - 1.5, S, 3);
      }
      speckle(ctx, S, 1500, r, 0.1);
      break;
    }
    case 'roof-tiles': {
      const rows = 10;
      const cols = 5;
      const h = S / rows;
      const w = S / cols;
      for (let y = 0; y < rows; y++)
        for (let x = -1; x < cols; x++) {
          const ox = (y % 2) * (w / 2);
          ctx.fillStyle = grey(0.82 + r() * 0.18);
          ctx.fillRect(x * w + ox, y * h, w, h);
          const g = ctx.createLinearGradient(0, y * h, 0, (y + 1) * h);
          g.addColorStop(0, 'rgba(255,255,255,0.12)');
          g.addColorStop(0.75, 'rgba(0,0,0,0)');
          g.addColorStop(1, 'rgba(0,0,0,0.45)');
          ctx.fillStyle = g;
          ctx.fillRect(x * w + ox, y * h, w, h);
          ctx.fillStyle = 'rgba(0,0,0,0.3)';
          ctx.fillRect(x * w + ox, y * h, 1.5, h);
        }
      break;
    }
    case 'metal': {
      const seams = 4;
      for (let i = 0; i < seams; i++) {
        const x = (i * S) / seams;
        const g = ctx.createLinearGradient(x, 0, x + S / seams, 0);
        g.addColorStop(0, 'rgba(0,0,0,0.35)');
        g.addColorStop(0.03, 'rgba(255,255,255,0.2)');
        g.addColorStop(0.08, 'rgba(0,0,0,0)');
        g.addColorStop(1, 'rgba(0,0,0,0.05)');
        ctx.fillStyle = g;
        ctx.fillRect(x, 0, S / seams, S);
      }
      break;
    }
    case 'brick': {
      const rows = 8;
      const h = S / rows;
      const w = S / 4;
      for (let y = 0; y < rows; y++)
        for (let x = -1; x < 4; x++) {
          const ox = (y % 2) * (w / 2);
          ctx.fillStyle = grey(0.78 + r() * 0.22);
          ctx.fillRect(x * w + ox + 2, y * h + 2, w - 4, h - 4);
        }
      speckle(ctx, S, 2500, r, 0.15);
      break;
    }
    case 'stone': {
      // moellons irréguliers à joints clairs
      let y = 0;
      while (y < S) {
        const h = S / 7 + r() * S / 10;
        let x = -r() * 60;
        while (x < S) {
          const w = S / 5 + r() * S / 4;
          ctx.fillStyle = grey(0.7 + r() * 0.3);
          ctx.beginPath();
          ctx.roundRect(x + 3, y + 3, w - 6, h - 6, 10);
          ctx.fill();
          x += w;
        }
        y += h;
      }
      speckle(ctx, S, 5000, r, 0.2);
      break;
    }
    case 'cladding': {
      const n = 8;
      for (let i = 0; i < n; i++) {
        const x = (i * S) / n;
        ctx.fillStyle = grey(0.86 + r() * 0.14);
        ctx.fillRect(x, 0, S / n, S);
        ctx.fillStyle = 'rgba(0,0,0,0.4)';
        ctx.fillRect(x, 0, 2, S);
        for (let k = 0; k < 30; k++) {
          ctx.fillStyle = `rgba(0,0,0,${0.03 + r() * 0.05})`;
          ctx.fillRect(x + r() * (S / n), 0, 1, S);
        }
      }
      break;
    }
    case 'plain':
    default:
      break;
  }
}

const cache = new Map<string, CanvasTexture>();

/** Retourne une texture procédurale (mise en cache), ou null pour une couleur unie. */
export function proceduralTexture(kind: ProceduralKind | undefined): CanvasTexture | null {
  if (!kind || kind === 'plain') return null;
  const hit = cache.get(kind);
  if (hit) return hit;
  const S = 512;
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = S;
  draw(kind, canvas.getContext('2d')!, S);
  const tex = new CanvasTexture(canvas);
  tex.wrapS = tex.wrapT = RepeatWrapping;
  tex.colorSpace = SRGBColorSpace;
  tex.anisotropy = 8;
  cache.set(kind, tex);
  return tex;
}
