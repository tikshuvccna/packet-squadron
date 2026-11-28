/** All textures are painted in code on canvases. */
import { CanvasTexture, RepeatWrapping, SRGBColorSpace, Texture } from 'three';
import { fbm, noise } from '../sim/terrain';

function canvas(w: number, h: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return [c, c.getContext('2d')!];
}

function tex(c: HTMLCanvasElement, srgb = true): Texture {
  const t = new CanvasTexture(c);
  t.wrapS = t.wrapT = RepeatWrapping;
  if (srgb) t.colorSpace = SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

/** Tiling value noise (period = 1 over the canvas). */
function tiled(u: number, v: number, cells: number): number {
  const x = u * cells, y = v * cells;
  const a = noise(x, y), b = noise(x - cells, y), c = noise(x, y - cells), d = noise(x - cells, y - cells);
  return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v;
}

export function groundDetail(): Texture {
  const size = 512;
  const [c, g] = canvas(size, size);
  const img = g.createImageData(size, size);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const u = x / size, v = y / size;
      const n = tiled(u, v, 8) * 0.45 + tiled(u, v, 32) * 0.35 + tiled(u, v, 128) * 0.2;
      const l = Math.max(0, Math.min(255, 255 - (0.72 - n) * 150));
      img.data.set([l, l, l, 255], (y * size + x) * 4);
    }
  }
  g.putImageData(img, 0, 0);
  return tex(c);
}

export function waterNormals(): Texture {
  const size = 256;
  const [c, g] = canvas(size, size);
  const img = g.createImageData(size, size);
  const h = (x: number, y: number) => {
    const u = ((x + size) % size) / size, v = ((y + size) % size) / size;
    return tiled(u, v, 8) * 0.6 + tiled(u, v, 24) * 0.4;
  };
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const nx = (h(x - 1, y) - h(x + 1, y)) * 5, ny = (h(x, y - 1) - h(x, y + 1)) * 5;
      const len = Math.hypot(nx, ny, 1);
      img.data.set([128 + (nx / len) * 127, 128 + (ny / len) * 127, 128 + 127 / len, 255], (y * size + x) * 4);
    }
  }
  g.putImageData(img, 0, 0);
  return tex(c, false);
}

export function runwayTexture(): Texture {
  const [c, g] = canvas(256, 4096);
  g.fillStyle = '#3b3d40';
  g.fillRect(0, 0, 256, 4096);
  for (let i = 0; i < 9000; i++) {
    const l = 40 + fbm(i * 0.37, i * 0.11) * 40;
    g.fillStyle = `rgba(${l},${l},${l + 3},0.5)`;
    g.fillRect((i * 97.3) % 256, (i * 531.7) % 4096, 3, 14);
  }
  // rubber marks near both ends
  g.fillStyle = 'rgba(12,12,12,0.12)';
  for (const y0 of [380, 3300]) {
    for (let i = 0; i < 60; i++) g.fillRect(80 + ((i * 41) % 92), y0 + ((i * 67) % 420), 3, 44);
  }
  g.fillStyle = '#e8e6df';
  g.fillRect(10, 0, 5, 4096);
  g.fillRect(241, 0, 5, 4096);
  for (let y = 420; y < 3680; y += 150) g.fillRect(125, y, 6, 80);
  for (const y of [40, 3896]) for (let x = 28; x < 232; x += 26) if (x < 110 || x > 130) g.fillRect(x, y, 13, 160);
  for (const y of [620, 3340]) for (const x of [55, 163]) g.fillRect(x, y, 38, 130);
  g.font = 'bold 92px Arial';
  g.textAlign = 'center';
  g.fillText('36', 128, 3820);      // south threshold, read when taking off northwards
  g.save();
  g.translate(128, 276);
  g.rotate(Math.PI);
  g.fillText('18', 0, 0);
  g.restore();
  return tex(c);
}

export function cloudPuff(): Texture {
  const [c, g] = canvas(256, 256);
  for (let i = 0; i < 70; i++) {
    const a = i * 2.399, r = Math.sqrt(i / 70) * 78;
    const x = 128 + Math.cos(a) * r, y = 136 + Math.sin(a) * r * 0.55;
    const rad = 26 + noise(i * 3.1, 2) * 34;
    const grad = g.createRadialGradient(x, y - rad * 0.2, 0, x, y, rad);
    grad.addColorStop(0, 'rgba(255,255,255,0.34)');
    grad.addColorStop(1, 'rgba(235,242,250,0)');
    g.fillStyle = grad;
    g.fillRect(x - rad, y - rad, rad * 2, rad * 2);
  }
  return tex(c);
}

export function facade(): Texture {
  const [c, g] = canvas(128, 256);
  g.fillStyle = '#ece6da';
  g.fillRect(0, 0, 128, 256);
  for (let y = 8; y < 250; y += 16) {
    for (let x = 8; x < 120; x += 16) {
      g.fillStyle = noise(x, y) > 0.75 ? '#b9d4e6' : '#47617a';
      g.fillRect(x, y, 10, 9);
    }
  }
  return tex(c);
}
