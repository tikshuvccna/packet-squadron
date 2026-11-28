/** Chunked terrain with three levels of detail; near chunks are refined a little every frame. */
import { BufferAttribute, BufferGeometry, Color, Group, Mesh, MeshStandardMaterial, Vector3 } from 'three';
import { dubaiCoast } from '../sim/bonusRegions';
import { BASE_H, coastX, fbm, heightAt, noise, region, smooth } from '../sim/terrain';
import { groundDetail } from './textures';

const CHUNK = 2000;
const COUNT = 14;           // chunks per side: -14000 .. 14000
const SEGMENTS = [10, 32, 80], LIGHT_SEGMENTS = [8, 24, 64];

const C = {
  seabed: new Color('#6b6a4c'), sand: new Color('#d8c392'), salt: new Color('#eeeade'),
  greenA: new Color('#5d7a35'), greenB: new Color('#81933f'), field: new Color('#b6a458'), soil: new Color('#93714a'),
  snow: new Color('#eef2f8'), desertA: new Color('#c9a56d'), desertB: new Color('#b08653'), ochre: new Color('#a26a40'),
  rock: new Color('#8d7560'), rockPale: new Color('#c3a685'), moab: new Color('#8f5b45'), base: new Color('#a59a63'),
  dune: new Color('#e2c48f'), duneShade: new Color('#cfa66a'), park: new Color('#6f8a3c'), sandstone: new Color('#c49a66'),
  bush: new Color('#55693f'), straw: new Color('#b5a25c'),
};

/** Colour of the ground; also used by the round map. */
export function colorAt(x: number, z: number, h: number, slope: number, out: Color): Color {
  if (region.river) return abroad(x, z, h, slope, out);
  const inland = x - coastX(z);
  if (h < 0.3) return out.copy(h < -3 ? C.seabed : C.sand);
  const n = fbm(x / 340, z / 340, 3), fine = noise(x / 75, z / 75);
  // green west fading into desert
  const dry = smooth(-500, 1700, x + (n - 0.5) * 1200);
  out.copy(C.greenA).lerp(C.greenB, smooth(0.35, 0.65, n));
  if (dry < 1 && slope < 0.12 && h < 160) {
    // patchwork of fields on the coastal plain
    const cx = Math.floor((x + z * 0.18) / 190), cz = Math.floor(z / 150);
    const r = noise(cx * 7.7, cz * 3.3);
    if (r > 0.55) out.copy(r > 0.72 ? C.field : C.soil).lerp(C.greenB, 0.25);
  }
  const desert = new Color().copy(C.desertA).lerp(C.desertB, smooth(0.4, 0.65, n));
  desert.lerp(C.ochre, smooth(0.55, 0.8, fbm(x / 900 + 4, z / 900, 3)) * 0.7);
  out.lerp(desert, dry);
  if (x > 6600) out.lerp(C.moab, smooth(6600, 8200, x));
  // strata on cliffs
  const band = Math.sin(h / 7 + n * 5) * 0.5 + 0.5;
  const rock = new Color().copy(C.rock).lerp(C.rockPale, band * dry);
  out.lerp(rock, smooth(0.32, 0.75, slope));
  if (inland < 90) out.lerp(C.sand, 1 - smooth(25, 90, inland));
  if (x > 3800 && x < 6700 && h < 6) out.lerp(C.salt, (1 - smooth(1.5, 6, h)) * (0.55 + fine * 0.45));
  const base = Math.hypot(Math.max(0, Math.abs(x) - 420), Math.max(0, Math.abs(z) - 1250));
  if (base < 250 && Math.abs(h - BASE_H) < 3) out.lerp(C.base, 1 - smooth(60, 250, base));
  return out.multiplyScalar(0.9 + fine * 0.2);
}

/** Egypt and London: sand or meadows, with green or sandy river banks. */
function abroad(x: number, z: number, h: number, slope: number, out: Color): Color {
  if (h < 0.3) return out.copy(h < -3 ? C.seabed : C.sand);
  const n = fbm(x / 360, z / 360, 3), fine = noise(x / 70, z / 70), river = region.river!(x, z);
  if (region.id === 'dubai') {
    // pale dunes, a greener city by the sea, dark rock in the eastern mountains
    out.copy(C.dune).lerp(C.duneShade, smooth(0.35, 0.7, n));
    const city = (1 - smooth(900, 1900, dubaiCoast(x, z))) * (1 - smooth(200, 900, x));
    const patch = noise(Math.floor(x / 140) * 3.1, Math.floor(z / 140) * 1.7);
    out.lerp(patch > 0.55 ? C.park : C.base, city * 0.55);
    out.lerp(C.moab, smooth(6400, 8600, x) * 0.8);
  } else if (region.id === 'egypt') {
    out.copy(C.desertA).lerp(C.desertB, smooth(0.4, 0.68, n));
    out.lerp(C.ochre, smooth(0.6, 0.85, fbm(x / 1100, z / 1100, 3)) * 0.5);
    const green = 1 - smooth(260, 620 + n * 260, river);
    out.lerp(new Color().copy(C.greenA).lerp(C.field, smooth(0.5, 0.75, fine)), green);
  } else {
    out.copy(C.greenA).lerp(C.greenB, smooth(0.35, 0.65, n));
    const patch = noise(Math.floor(x / 170) * 5.3, Math.floor(z / 170) * 2.9);
    if (patch > 0.62) out.lerp(patch > 0.8 ? C.field : C.soil, 0.45);
    if (river < 175) out.lerp(C.sand, 0.55);
    // dry summer grass in the Roman countryside; dark bush on the Australian plateau
    if (region.id === 'rome') out.lerp(C.straw, smooth(0.45, 0.7, fbm(x / 700 + 3, z / 700, 3)) * 0.6);
    if (region.id === 'sydney') out.lerp(C.bush, smooth(-3500, -6000, x) * 0.7);
    // the red desert and its layered cliffs, east of the American base
    if (region.id === 'usa') {
      const dry = smooth(1200, 2300, x + (n - 0.5) * 700);
      const band = Math.sin(h / 9 + n * 4) * 0.5 + 0.5;
      out.lerp(new Color().copy(C.ochre).lerp(C.rockPale, band), dry);
    }
  }
  out.lerp(region.id === 'usa' && x > 1800 ? C.ochre : region.id === 'sydney' ? C.sandstone : C.rock, smooth(0.35, 0.75, slope));
  // snow on the high mountains
  const line = region.id === 'france' ? 330 : region.id === 'japan' ? 520 : 1e9;
  out.lerp(C.snow, smooth(line, line + 130, h + (fine - 0.5) * 120));
  const base = Math.hypot(Math.max(0, Math.abs(x) - 420), Math.max(0, Math.abs(z) - 1250));
  if (base < 250 && Math.abs(h - BASE_H) < 3) out.lerp(C.base, 1 - smooth(60, 250, base));
  return out.multiplyScalar(0.9 + fine * 0.2);
}

function buildGeometry(x0: number, z0: number, seg: number): BufferGeometry {
  const d = CHUNK / seg, n = seg + 1, w = n + 2;
  const H = new Float32Array(w * w);
  for (let j = 0; j < w; j++) for (let i = 0; i < w; i++) H[j * w + i] = heightAt(x0 + (i - 1) * d, z0 + (j - 1) * d);
  const verts = n * n + n * 4;
  const pos = new Float32Array(verts * 3), nor = new Float32Array(verts * 3), col = new Float32Array(verts * 3),
    uv = new Float32Array(verts * 2);
  const index: number[] = [];
  const v = new Vector3(), c = new Color();
  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      const k = (j + 1) * w + i + 1, id = j * n + i;
      const x = x0 + i * d, z = z0 + j * d, h = H[k]!;
      v.set((H[k - 1]! - H[k + 1]!) / (2 * d), 1, (H[k - w]! - H[k + w]!) / (2 * d));
      const slope = Math.hypot(v.x, v.z);
      v.normalize();
      pos.set([x, h, z], id * 3);
      nor.set([v.x, v.y, v.z], id * 3);
      colorAt(x, z, h, slope, c);
      col.set([c.r, c.g, c.b], id * 3);
      uv.set([x / 140, z / 140], id * 2);
      if (i < seg && j < seg) index.push(id, id + n, id + 1, id + 1, id + n, id + n + 1);
    }
  }
  // skirts hide the gaps between detail levels
  let next = n * n;
  const edges = [
    Array.from({ length: n }, (_, i) => i), Array.from({ length: n }, (_, i) => seg * n + (seg - i)),
    Array.from({ length: n }, (_, j) => (seg - j) * n), Array.from({ length: n }, (_, j) => j * n + seg),
  ];
  for (const edge of edges) {
    const start = next;
    for (const id of edge) {
      pos.set([pos[id * 3]!, pos[id * 3 + 1]! - 45, pos[id * 3 + 2]!], next * 3);
      nor.set(nor.subarray(id * 3, id * 3 + 3), next * 3);
      col.set(col.subarray(id * 3, id * 3 + 3), next * 3);
      uv.set(uv.subarray(id * 2, id * 2 + 2), next * 2);
      next++;
    }
    for (let i = 0; i < seg; i++) {
      index.push(edge[i]!, edge[i + 1]!, start + i, edge[i + 1]!, start + i + 1, start + i);
    }
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(pos, 3));
  g.setAttribute('normal', new BufferAttribute(nor, 3));
  g.setAttribute('color', new BufferAttribute(col, 3));
  g.setAttribute('uv', new BufferAttribute(uv, 2));
  g.setIndex(index);
  g.computeBoundingSphere();
  return g;
}

interface Chunk { mesh: Mesh; x0: number; z0: number; lod: number; cache: (BufferGeometry | undefined)[] }

export class Terrain {
  readonly group = new Group();
  private chunks: Chunk[] = [];

  constructor(private detail = true) {
    const material = new MeshStandardMaterial({ vertexColors: true, map: groundDetail(), roughness: 0.96 });
    material.envMapIntensity = 0.35;
    for (let j = 0; j < COUNT; j++) {
      for (let i = 0; i < COUNT; i++) {
        const x0 = (i - COUNT / 2) * CHUNK, z0 = (j - COUNT / 2) * CHUNK;
        const g = buildGeometry(x0, z0, (detail ? SEGMENTS : LIGHT_SEGMENTS)[0]!);
        const mesh = new Mesh(g, material);
        mesh.receiveShadow = true;
        this.group.add(mesh);
        this.chunks.push({ mesh, x0, z0, lod: 0, cache: [g] });
      }
    }
  }

  /** Switch detail levels around the viewer. `budget` limits how many new geometries are built per call. */
  update(x: number, z: number, budget = 1): void {
    const wanted = this.chunks.map((c) => {
      const dist = Math.hypot(Math.max(c.x0 - x, 0, x - c.x0 - CHUNK), Math.max(c.z0 - z, 0, z - c.z0 - CHUNK));
      const lod = dist < (this.detail ? 2200 : 900) ? 2 : dist < (this.detail ? 6500 : 3500) ? 1 : 0;
      return { c, dist, lod };
    }).filter((w) => w.lod !== w.c.lod).sort((a, b) => a.dist - b.dist);
    for (const { c, lod } of wanted) {
      let g = c.cache[lod];
      if (!g) {
        if (budget <= 0) continue;
        budget--;
        g = buildGeometry(c.x0, c.z0, (this.detail ? SEGMENTS : LIGHT_SEGMENTS)[lod]!);
        c.cache[lod] = g;
      }
      c.mesh.geometry = g;
      c.lod = lod;
    }
  }
}
