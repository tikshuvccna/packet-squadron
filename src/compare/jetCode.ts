/** Comparison demo, version B: the same fighter written directly in Three.js, no Blender.
 *  Coordinates below are Three.js style: nose = -Z, up = +Y. Everything Blender gave for free
 *  (airfoils, lofting, creased normals, rounded boxes, mirroring) is done here by hand. */
import {
  BufferAttribute, BufferGeometry, Color, CylinderGeometry, DoubleSide, Group, LatheGeometry, Mesh, Object3D,
  MeshStandardMaterial, Quaternion, SphereGeometry, Vector2, Vector3,
} from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mergeGeometries, toCreasedNormals } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

const mat = (name: string, color: string, roughness: number, metalness: number, extra: object = {}) => {
  const m = new MeshStandardMaterial({ color: new Color(color), roughness, metalness, ...extra });
  m.name = name;
  return m;
};

class Part {
  private bins = new Map<MeshStandardMaterial, BufferGeometry[]>();

  add(g: BufferGeometry, m: MeshStandardMaterial): this {
    const flat = g.index ? g.toNonIndexed() : g;
    flat.deleteAttribute('uv');
    (this.bins.get(m) ?? this.bins.set(m, []).get(m)!).push(flat);
    return this;
  }

  /** One mesh per material, moved so that it rotates around `pivot`. */
  build(name: string, pivot = new Vector3()): Group {
    const group = new Group();
    group.name = name;
    group.position.copy(pivot);
    for (const [m, list] of this.bins) {
      const merged = mergeGeometries(list.map((g) => {
        g.deleteAttribute('normal');
        return g;
      }));
      merged.translate(-pivot.x, -pivot.y, -pivot.z);
      const mesh = new Mesh(toCreasedNormals(merged, (38 * Math.PI) / 180), m);
      mesh.castShadow = mesh.receiveShadow = true;
      group.add(mesh);
    }
    return group;
  }
}

/** Connect rings of points into a closed surface with end caps. */
function skin(rings: Vector3[][], caps = true): BufferGeometry {
  const out: number[] = [];
  const tri = (a: Vector3, b: Vector3, c: Vector3) => out.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z);
  const n = rings[0]!.length;
  // work out which winding faces outward from the signed volume
  let volume = 0;
  for (let i = 0; i < rings.length - 1; i++) {
    for (let k = 0; k < n; k++) {
      const a = rings[i]![k]!, b = rings[i]![(k + 1) % n]!, c = rings[i + 1]![(k + 1) % n]!, d = rings[i + 1]![k]!;
      volume += a.dot(b.clone().cross(c)) + a.dot(c.clone().cross(d));
      tri(a, b, c);
      tri(a, c, d);
    }
  }
  for (const [ring, flip] of [[rings[0]!, true], [rings[rings.length - 1]!, false]] as const) {
    const mid = ring.reduce((s, p) => s.add(p), new Vector3()).divideScalar(n);
    for (let k = 0; k < n; k++) {
      const a = ring[k]!, b = ring[(k + 1) % n]!;
      volume += mid.dot(flip ? b.clone().cross(a) : a.clone().cross(b));
      if (caps) tri(mid, flip ? b : a, flip ? a : b);
    }
  }
  if (volume < 0) {
    for (let i = 0; i < out.length; i += 9) {
      const b = out.slice(i + 3, i + 6);
      out.splice(i + 3, 3, ...out.slice(i + 6, i + 9));
      out.splice(i + 6, 3, ...b);
    }
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(out), 3));
  return g;
}

type Sec = [forward: number, halfWidth: number, halfHeight: number, y: number, square?: number];

function loft(sections: Sec[], segments = 40, caps = true): BufferGeometry {
  return skin(sections.map(([f, hw, hh, y, sq = 2]) => Array.from({ length: segments }, (_, k) => {
    const a = (k / segments) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), e = 2 / sq;
    return new Vector3(hw * Math.sign(c) * Math.abs(c) ** e, y + hh * Math.sign(s) * Math.abs(s) ** e, -f);
  })), caps);
}

function airfoil(chord: number, thickness: number, n = 10): [number, number][] {
  const top: [number, number][] = [], bottom: [number, number][] = [];
  for (let i = 0; i <= n; i++) {
    const x = 0.5 * (1 - Math.cos((Math.PI * i) / n));
    const t = 5 * thickness * (0.2969 * Math.sqrt(x) - 0.126 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4);
    top.push([-x * chord, t * chord]);
    bottom.push([-x * chord, -t * chord]);
  }
  return [...top, ...bottom.slice(1, -1).reverse()];
}

/** stations: [x, leading edge (forward), y, chord, thickness] */
function wing(stations: number[][], side: number): BufferGeometry {
  return skin(stations.map(([x, le, y, chord, th]) =>
    airfoil(chord!, th!).map(([along, up]) => new Vector3(side * x!, y! + up, -(le! + along)))));
}

/** vertical surface, stations bottom to top: [y, leading edge, chord, thickness] */
function fin(stations: number[][], x = 0, cant = 0): BufferGeometry {
  const y0 = stations[0]![0]!;
  return skin(stations.map(([y, le, chord, th]) => airfoil(chord!, th!).map(([along, across]) =>
    new Vector3(x + Math.sin(cant) * (y! - y0) + across, y0 + Math.cos(cant) * (y! - y0), -(le! + along)))));
}

const at = (g: BufferGeometry, x: number, y: number, z: number) => g.translate(x, y, z);
const box = (w: number, h: number, d: number, r = 0.02) =>
  new RoundedBoxGeometry(w, h, d, 2, Math.min(r, Math.min(w, h, d) * 0.45));

function beam(a: Vector3, b: Vector3, r: number, r2 = r, segments = 10): BufferGeometry {
  const d = b.clone().sub(a);
  const g = new CylinderGeometry(r2, r, d.length(), segments);
  g.applyQuaternion(new Quaternion().setFromUnitVectors(new Vector3(0, 1, 0), d.normalize()));
  return at(g, (a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2);
}

const V = (x: number, y: number, z: number) => new Vector3(x, y, z);

export function buildJetCode(): Group {
  const paint = mat('Paint', '#7f93a6', 0.42, 0.45), paint2 = mat('Paint2', '#1f4e86', 0.4, 0.4);
  const glass = mat('Glass', '#d8a54a', 0.04, 0.5, { transparent: true, opacity: 0.4, depthWrite: false });
  const metal = mat('Metal', '#9a9690', 0.3, 0.9), dark = mat('DarkMetal', '#25282d', 0.45, 0.7, { side: DoubleSide });
  const rubber = mat('Rubber', '#121212', 0.9, 0), suit = mat('Suit', '#4c5c3c', 0.85, 0);
  const white = mat('Helmet', '#e6e3da', 0.35, 0);
  const light = (c: string) => mat('Glow', c, 0.5, 0, { emissive: new Color(c), emissiveIntensity: 2 });
  const red = light('#ff3020'), green = light('#30ff60');

  const fuse: Sec[] = [[7.9, 0, 0, 0], [7.5, 0.12, 0.11, 0], [6.8, 0.27, 0.25, 0.01], [5.8, 0.43, 0.42, 0.04],
    [4.8, 0.54, 0.55, 0.08], [3.8, 0.62, 0.62, 0.1], [2.6, 0.72, 0.62, 0.1, 2.4], [1.2, 0.95, 0.62, 0.08, 2.8],
    [-0.4, 1.1, 0.62, 0.06, 3], [-2.2, 1.05, 0.62, 0.06, 2.8], [-4, 0.88, 0.6, 0.08, 2.4], [-5.4, 0.7, 0.57, 0.1, 2.2],
    [-6.4, 0.57, 0.53, 0.1, 2]];
  const section = (f: number): Sec => {
    for (let i = 0; i < fuse.length - 1; i++) {
      const a = fuse[i]!, b = fuse[i + 1]!;
      if (f <= a[0] && f >= b[0]) {
        const k = (a[0] - f) / (a[0] - b[0]);
        const l = (p: number, q: number) => p + (q - p) * k;
        return [f, l(a[1], b[1]), l(a[2], b[2]), l(a[3], b[3]), l(a[4] ?? 2, b[4] ?? 2)];
      }
    }
    return fuse[0]!;
  };

  const body = new Part();
  body.add(loft(fuse), paint);
  body.add(loft(fuse.slice(0, 3).map(([f, w, h, y]) => [f, w + 0.004, h + 0.004, y] as Sec), 40, false), paint2);
  for (const f of [5.6, 4.2, 0.2, -1.4, -3.2, -4.8]) {
    const ring = [f + 0.012, f - 0.012].map((q) => {
      const [, w, h, y, sq] = section(q);
      return [q, w + 0.003, h + 0.003, y, sq] as Sec;
    });
    body.add(loft(ring, 40, false), dark);
  }
  body.add(loft([[2.3, 0.05, 0.05, 0.62], [1.7, 0.36, 0.34, 0.58, 2.2], [0.2, 0.42, 0.34, 0.52, 2.4],
    [-2, 0.32, 0.28, 0.52, 2.4], [-4.2, 0.14, 0.18, 0.58]], 28), paint);
  body.add(loft([[3.6, 0.55, 0.32, -0.64, 3.2], [2.5, 0.64, 0.41, -0.6, 3.2], [1, 0.7, 0.43, -0.46, 3],
    [-0.8, 0.62, 0.36, -0.3, 2.6], [-2.6, 0.4, 0.2, -0.28, 2.2]], 32), paint);
  body.add(loft([[3.7, 0.575, 0.34, -0.64, 3.2], [3.56, 0.585, 0.35, -0.638, 3.2]], 32, false), metal);
  body.add(loft([[3.7, 0.575, 0.34, -0.64, 3.2], [3.7, 0.49, 0.265, -0.64, 3.2], [3.3, 0.4, 0.2, -0.62, 3]], 32, false), dark);
  body.add(loft([[3.32, 0.4, 0.2, -0.62, 3], [3.3, 0.4, 0.2, -0.62, 3]], 32), dark);
  body.add(at(box(0.9, 0.05, 0.5), 0, -0.29, -3.2), dark);
  for (const s of [1, -1]) {
    body.add(wing([[0.5, 4.7, 0.03, 4.3, 0.03], [0.85, 3.1, 0.02, 3.8, 0.035], [1.5, 1, 0, 2.8, 0.035]], s), paint);
    body.add(wing([[1, 1.2, -0.02, 4.7, 0.055], [2.2, -0.15, -0.035, 3.5, 0.055], [3.2, -1.2, -0.05, 2.65, 0.05],
      [5, -3.1, -0.08, 1.05, 0.05], [5.22, -3.38, -0.085, 0.78, 0.04]], s), paint);
    body.add(beam(V(s * 5.27, -0.085, 2.9), V(s * 5.27, -0.085, 4.8), 0.075, 0.075, 14), metal);
    body.add(beam(V(s * 5.27, -0.085, 2.9), V(s * 5.27, -0.085, 2.62), 0.075, 0.001, 14), paint2);
    body.add(at(new SphereGeometry(0.06, 10, 6), s * 5.33, -0.085, 3.55), s < 0 ? red : green);
    for (const [x, f] of [[2.2, -1.9], [3.6, -2.7]] as const) body.add(at(box(0.08, 0.24, 1.35, 0.03), s * x, -0.22, -f), metal);
    body.add(fin([[-1.08, -4.95, 0.65, 0.07], [-0.42, -4.35, 1.5, 0.06]], s * 0.76, -s * 0.34), paint2);
    body.add(at(box(0.07, 0.07, 0.5), s * 0.93, 0.1, -2), dark);
    for (let k = 0; k < 4; k++) body.add(at(box(0.04, 0.3, 0.07, 0.012), s * (0.905 - k * 0.025), 0.1, 3.55 + k * 0.2), dark);
    body.add(beam(V(s * 0.5, 0.13, -6.1), V(s * 0.66, 0.2, -4.7), 0.018), paint2);
  }
  body.add(fin([[0.52, -3.3, 3, 0.055], [0.95, -4, 2.45, 0.05], [1.4, -4.6, 1.85, 0.048], [2.75, -6.1, 0.75, 0.045],
    [2.9, -6.35, 0.52, 0.03]]), paint2);
  body.add(loft([[-3, 0.04, 0.04, 0.62], [-4.2, 0.2, 0.2, 0.62], [-6.3, 0.17, 0.16, 0.66], [-6.9, 0.03, 0.03, 0.66]], 16), paint);
  body.add(at(new SphereGeometry(0.05, 10, 6), 0, 2.93, 6.62), red);
  const lathe = (profile: [number, number][], m: MeshStandardMaterial, start: number) => {
    const g = new LatheGeometry(profile.map(([r, h]) => new Vector2(r, h)), 40);
    g.rotateX(Math.PI / 2);
    body.add(at(g, 0, 0.1, start), m);
  };
  lathe([[0.58, 0], [0.6, 0.08], [0.545, 0.2]], metal, 6.36);
  for (let k = 0; k < 16; k++) {
    const a = (k / 16) * Math.PI * 2;
    body.add(beam(V(0.525 * Math.cos(a), 0.1 + 0.49 * Math.sin(a), 6.52), V(0.42 * Math.cos(a), 0.1 + 0.4 * Math.sin(a), 7.42),
      0.088, 0.058, 6), k % 2 ? metal : dark);
  }
  lathe([[0.46, 0.1], [0.38, 0.95]], dark, 6.36);
  lathe([[0.001, 0], [0.36, 0.01]], dark, 6.8);
  body.add(beam(V(0, 0, -7.85), V(0, 0, -8.4), 0.022, 0.006, 8), metal);
  body.add(fin([[0.78, -0.4, 0.42, 0.08], [1.12, -0.62, 0.18, 0.06]]), dark);
  body.add(fin([[-0.98, 0.2, 0.18, 0.06], [-0.68, 0.34, 0.36, 0.08]]), dark);
  body.add(at(box(0.5, 0.62, 0.45, 0.07), 0, 0.72, -2.85), dark);
  body.add(at(box(0.46, 0.42, 0.34, 0.13), 0, 0.68, -3.12), suit);
  body.add(at(new SphereGeometry(0.185, 22, 14), 0, 1, -3.2), white);
  body.add(at(new SphereGeometry(0.14, 18, 10).scale(1.05, 0.72, 0.75), 0, 0.99, -3.29), dark);
  body.add(at(box(0.52, 0.16, 0.28, 0.05), 0, 0.68, -4.2), dark);
  const root = body.build('Body');

  const canopy = new Part();
  canopy.add(loft([[5.35, 0.02, 0.02, 0.56], [4.85, 0.28, 0.27, 0.6], [4, 0.45, 0.55, 0.64], [3.1, 0.47, 0.6, 0.65],
    [2.2, 0.4, 0.45, 0.66], [1.35, 0.03, 0.03, 0.68]], 32), glass);
  canopy.add(loft([[2.34, 0.425, 0.485, 0.66], [2.22, 0.41, 0.462, 0.66]], 32, false), dark);
  root.add(canopy.build('Canopy', V(0, 0.68, -1.35)));

  for (const [name, s] of [['R', 1], ['L', -1]] as const) {
    root.add(new Part().add(wing([[1.15, -3.54, -0.025, 0.72, 0.12], [3.12, -3.87, -0.05, 0.62, 0.1]], s), paint)
      .build(`Flap${name}`, V(s * 2.1, -0.04, 3.72)));
    root.add(new Part().add(wing([[3.18, -3.88, -0.05, 0.57, 0.1], [5, -4.18, -0.08, 0.48, 0.09]], s), paint2)
      .build(`Aileron${name}`, V(s * 4.1, -0.065, 4.03)));
    root.add(new Part()
      .add(wing([[0.78, -5, -0.03, 2.15, 0.05], [2.75, -6.45, -0.07, 1.05, 0.04], [2.95, -6.68, -0.075, 0.75, 0.03]], s), paint)
      .add(wing([[2.3, -6.12, -0.058, 1.31, 0.056], [2.76, -6.46, -0.07, 1.06, 0.046]], s), paint2)
      .build(`Elevator${name}`, V(s * 0.85, -0.03, 5.95)));
  }
  root.add(new Part().add(fin([[0.8, -6.33, 0.58, 0.1], [2.72, -6.84, 0.44, 0.08]]), paint).build('Rudder', V(0, 1.75, 6.63)));

  for (const [name, top, bottom, r] of [['GearF', V(0, -0.9, -2.6), V(0, -1.63, -2.75), 0.27],
    ['GearL', V(-0.75, -0.45, 1.5), V(-1.25, -1.54, 1.4), 0.36],
    ['GearR', V(0.75, -0.45, 1.5), V(1.25, -1.54, 1.4), 0.36]] as const) {
    const wheel = (radius: number, width: number, seg: number) =>
      at(new CylinderGeometry(radius, radius, width, seg).rotateZ(Math.PI / 2), bottom.x, bottom.y, bottom.z);
    const mid = (top.x + bottom.x) / 2;
    root.add(new Part()
      .add(beam(top, bottom, 0.075, 0.075, 12), metal)
      .add(beam(V(top.x, top.y, top.z + 0.55), V(mid, (top.y + bottom.y) / 2, bottom.z), 0.035), dark)
      .add(wheel(r, 0.2, 28), rubber).add(wheel(r * 0.5, 0.225, 20), white).add(wheel(r * 0.18, 0.25, 10), metal)
      .add(at(box(0.035, 0.6, 0.75, 0.012), mid + (bottom.x >= 0 ? 0.19 : -0.19), top.y - 0.38, top.z), paint)
      .build(name, top.clone()));
  }
  for (const [name, x, y, z] of [['Gun_1', -0.95, 0.1, -2.3], ['Hardpoint_1', -3.6, -0.35, 2.7],
    ['Hardpoint_2', -2.2, -0.35, 1.9], ['Hardpoint_3', 2.2, -0.35, 1.9], ['Hardpoint_4', 3.6, -0.35, 2.7],
    ['Trail_L', -5.3, -0.085, 4.6], ['Trail_R', 5.3, -0.085, 4.6], ['Cam_cockpit', 0, 1.05, -3.25],
    ['Exhaust_1', 0, 0.1, 7.4]] as const) {
    const point = new Object3D();
    point.name = name;
    point.position.set(x, y, z);
    root.add(point);
  }
  const plane = new Group();
  plane.add(root);
  return plane;
}
