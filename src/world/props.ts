/** Air base, city, Masada ruins, vegetation, roads and mission rings. */
import {
  AdditiveBlending, BoxGeometry, BufferAttribute, BufferGeometry, Color, ConeGeometry, CylinderGeometry, DoubleSide,
  Group, IcosahedronGeometry, InstancedMesh, LOD, Matrix4, Mesh, MeshBasicMaterial, MeshStandardMaterial, Object3D,
  PlaneGeometry, Scene, TorusGeometry, Vector3,
} from 'three';
import type { Mission } from '../sim/mission';
import { BASE_H, CITY, coastX, heightAt, MASADA, noise, OBSTACLES, region } from '../sim/terrain';
import { dubaiCoast } from '../sim/bonusRegions';
import type { City, Landmark } from '../sim/regions';
import { loadModel } from './assets';
import { compact } from './compact';
import { facade, runwayTexture } from './textures';

const std = (color: string, roughness = 0.85, metalness = 0) =>
  new MeshStandardMaterial({ color, roughness, metalness });

function put(parent: Object3D, mesh: Mesh, x: number, y: number, z: number, shadow = true): Mesh {
  mesh.position.set(x, y, z);
  mesh.castShadow = shadow;
  mesh.receiveShadow = true;
  parent.add(mesh);
  return mesh;
}

/** Replace a placeholder group by a model when the model exists. */
function upgrade(scene: Scene, placeholder: Object3D, id: string, x: number, y: number, z: number, rotY = 0): void {
  void loadModel(id).then((loaded) => {
    if (!loaded) return;
    const model = compact(loaded);
    model.position.set(x, y, z);
    model.rotation.y = rotY;
    scene.add(model);
    scene.remove(placeholder);
  });
}

function airBase(scene: Scene): void {
  const runway = new MeshStandardMaterial({ map: runwayTexture(), roughness: 0.92, polygonOffset: true,
    polygonOffsetFactor: -4, polygonOffsetUnits: -4 });
  const strip = new Mesh(new PlaneGeometry(64, 1620), runway);
  strip.rotation.x = -Math.PI / 2;
  put(scene, strip, 0, BASE_H + 0.12, 0, false);
  const concrete = new MeshStandardMaterial({ color: '#8e8d86', roughness: 0.95, polygonOffset: true,
    polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  for (const [w, d, x, z] of [[130, 260, 150, 340], [90, 20, 65, 260], [90, 20, 65, 440], [60, 60, 190, 120]] as const) {
    const slab = new Mesh(new PlaneGeometry(w, d), concrete);
    slab.rotation.x = -Math.PI / 2;
    put(scene, slab, x, BASE_H + 0.07, z, false);
  }
  // edge lights
  const lamp = new BoxGeometry(0.7, 0.5, 0.7);
  const dummy = new Object3D();
  for (const [color, spots] of [
    ['#ffd37a', Array.from({ length: 66 }, (_, i) => [i % 2 ? 34 : -34, -800 + Math.floor(i / 2) * 50])],
    ['#55ff8a', Array.from({ length: 12 }, (_, i) => [-27.5 + i * 5, 814])],
    ['#ff5348', Array.from({ length: 12 }, (_, i) => [-27.5 + i * 5, -814])],
  ] as [string, number[][]][]) {
    const lights = new InstancedMesh(lamp, new MeshBasicMaterial({ color }), spots.length);
    spots.forEach(([x, z], i) => {
      dummy.position.set(x!, BASE_H + 0.35, z!);
      dummy.updateMatrix();
      lights.setMatrixAt(i, dummy.matrix);
    });
    scene.add(lights);
  }
  // control tower
  const tower = new Group();
  put(tower, new Mesh(new CylinderGeometry(3.2, 4.2, 24, 16), std('#d8d3c6')), 0, 12, 0);
  put(tower, new Mesh(new CylinderGeometry(7, 5, 5, 12), std('#35566b', 0.15, 0.5)), 0, 26.5, 0);
  put(tower, new Mesh(new CylinderGeometry(7.6, 7.6, 1, 12), std('#d8d3c6')), 0, 29.5, 0);
  put(tower, new Mesh(new CylinderGeometry(0.15, 0.15, 5, 6), std('#c0392b')), 0, 32.5, 0);
  tower.position.set(210, BASE_H, 120);
  scene.add(tower);
  upgrade(scene, tower, 'control_tower', 210, BASE_H, 120);
  for (const z of [330, 400]) {
    const hangar = new Group();
    const arch = new Mesh(new CylinderGeometry(19, 19, 38, 24, 1, true, 0, Math.PI), std('#9aa4a8', 0.45, 0.6));
    arch.material.side = DoubleSide;
    arch.rotation.z = Math.PI / 2;
    arch.scale.x = 0.72;
    put(hangar, arch, 0, 0, 0);
    const back = new Mesh(new CylinderGeometry(19, 19, 0.6, 24, 1, false, 0, Math.PI), std('#6f787c'));
    back.rotation.z = Math.PI / 2;
    back.scale.x = 0.72;
    put(hangar, back, 19, 0, 0);
    hangar.position.set(190, BASE_H, z);
    scene.add(hangar);
    upgrade(scene, hangar, 'hangar', 190, BASE_H, z, Math.PI / 2);
  }
  const pole = new Group();
  put(pole, new Mesh(new CylinderGeometry(0.15, 0.15, 7, 6), std('#dddddd')), 0, 3.5, 0);
  const sock = new Mesh(new ConeGeometry(0.7, 3.4, 10, 1, true), std('#ff7a29'));
  sock.material.side = DoubleSide;
  sock.rotation.z = Math.PI / 2;
  put(pole, sock, 1.8, 6.6, 0);
  pole.position.set(-55, BASE_H, 600);
  scene.add(pole);
  upgrade(scene, pole, 'windsock', -55, BASE_H, 600);
  // ground crew equipment around the apron (appears only when the models exist)
  const quarter = Math.PI / 2;
  for (const [id, x, z, turn] of [
    ['fuel_truck', 128, 292, 0.35], ['tow_tractor', 124, 372, -quarter], ['boarding_ladder', 146, 452, quarter],
    ['field_tent', 118, 462, -quarter], ['field_tent', 118, 480, -quarter], ['plane_fighter', 138, 436, quarter],
    ['plane_trainer', 138, 250, quarter],
  ] as [string, number, number, number][]) {
    // planes stand on their wheels: their origin is above the ground
    const lift = id === 'plane_fighter' ? 2.2 : id === 'plane_trainer' ? 1.85 : 0;
    place(scene, id, x, BASE_H + lift, z, turn);
  }
  for (let i = 0; i < 6; i++) place(scene, 'approach_light', 0, BASE_H, 850 + i * 55, 0);
}

function place(scene: Scene, id: string, x: number, y: number, z: number, turn: number): void {
  const spot = new Group();
  scene.add(spot);
  upgrade(scene, spot, id, x, y, z, turn);
}

function road(scene: Scene, points: [number, number][]): void {
  const pos: number[] = [], index: number[] = [];
  let n = 0;
  for (let s = 0; s < points.length - 1; s++) {
    const [ax, az] = points[s]!, [bx, bz] = points[s + 1]!;
    const len = Math.hypot(bx - ax, bz - az), steps = Math.ceil(len / 25);
    const px = -(bz - az) / len * 5, pz = (bx - ax) / len * 5;
    for (let i = 0; i <= steps; i++) {
      const x = ax + (bx - ax) * i / steps, z = az + (bz - az) * i / steps;
      for (const side of [1, -1]) {
        const rx = x + px * side, rz = z + pz * side;
        pos.push(rx, Math.max(heightAt(rx, rz), 1) + 1.1, rz);
      }
      if (i > 0) index.push(n - 2, n - 1, n, n - 1, n + 1, n);
      n += 2;
    }
  }
  const g = new BufferGeometry();
  g.setAttribute('position', new BufferAttribute(new Float32Array(pos), 3));
  g.setIndex(index);
  g.computeVertexNormals();
  const m = new MeshStandardMaterial({ color: '#55524d', roughness: 1, side: DoubleSide, polygonOffset: true,
    polygonOffsetFactor: -3, polygonOffsetUnits: -3 });
  scene.add(new Mesh(g, m));
}

function city(scene: Scene): void {
  const geo = new BoxGeometry(1, 1, 1);
  geo.translate(0, 0.5, 0);
  const walls = new MeshStandardMaterial({ map: facade(), roughness: 0.8 });
  const houses = new InstancedMesh(geo, walls, 700);
  const dummy = new Object3D(), tint = new Color();
  let n = 0;
  for (let i = 0; i < 1600 && n < 700; i++) {
    const r = Math.sqrt(noise(i * 1.31, 7)) * 1000 + 100, a = i * 2.39996;
    const x = CITY.x + Math.cos(a) * r * 0.8, z = CITY.z + Math.sin(a) * r * 1.4;
    if (x < coastX(z) + 90 || heightAt(x, z) < 1.5) continue;
    const near = Math.max(0, 1 - r / 800);
    const w = 14 + noise(i, 3) * 20, h = 8 + noise(i, 9) * 22 + near * near * 70 * noise(i, 4);
    dummy.position.set(x, heightAt(x, z) - 1, z);
    dummy.rotation.y = Math.round(noise(i, 11) * 3) * 0.2;
    dummy.scale.set(w, h, w * (0.7 + noise(i, 12) * 0.6));
    dummy.updateMatrix();
    houses.setMatrixAt(n, dummy.matrix);
    houses.setColorAt(n, tint.setHSL(0.05 + noise(i, 13) * 0.1, 0.42, 0.52 + noise(i, 14) * 0.34));
    n++;
  }
  houses.count = n;
  houses.receiveShadow = true;
  scene.add(houses);
  // the three towers (replaced by the tlv_towers model)
  const towers = new Group();
  const glass = new MeshStandardMaterial({ map: facade(), color: '#9fc4d8', roughness: 0.25, metalness: 0.45 });
  const base = heightAt(CITY.x, CITY.z);
  OBSTACLES.slice(-3).forEach((box, i) => {
    const height = box.top - base;
    const g = i === 2 ? new BoxGeometry(38, height, 38) : new CylinderGeometry(23, 23, height, i === 0 ? 28 : 3);
    put(towers, new Mesh(g, glass), box.x, base + height / 2, box.z, false);
  });
  scene.add(towers);
  upgrade(scene, towers, 'tlv_towers', CITY.x, base, CITY.z);
  for (let i = 0; i < 3; i++) {
    const z = CITY.z - 900 - i * 90, x = coastX(z) + 45;
    const placeholder = new Group();
    scene.add(placeholder);
    upgrade(scene, placeholder, 'port_crane', x, Math.max(1, heightAt(x, z)), z, Math.PI / 2);
    for (let k = 0; k < 2; k++) place(scene, 'container_stack', x + 55 + k * 22, Math.max(1, heightAt(x + 55 + k * 22, z)), z + 18, k * 0.15);
  }
}

function masada(scene: Scene): void {
  const ruins = new Group();
  const stone = std('#c9a77c', 1);
  const block = new BoxGeometry(1, 1, 1);
  const wall = (x: number, z: number, w: number, h: number, d: number, rot: number) => {
    const m = new Mesh(block, stone);
    m.scale.set(w, h, d);
    m.rotation.y = rot;
    put(ruins, m, x, h / 2 - 0.5, z, false);
  };
  for (let i = 0; i < 56; i++) {
    if (noise(i * 3.7, 1) < 0.16) continue;
    const a = (i / 56) * Math.PI * 2, x = Math.cos(a) * MASADA.a * 0.86, z = Math.sin(a) * MASADA.b * 0.86;
    const next = ((i + 1) / 56) * Math.PI * 2;
    const nx = Math.cos(next) * MASADA.a * 0.86, nz = Math.sin(next) * MASADA.b * 0.86;
    wall((x + nx) / 2, (z + nz) / 2, Math.hypot(nx - x, nz - z) * 0.9, 3 + noise(i, 5) * 3, 3,
      -Math.atan2(nz - z, nx - x));
  }
  for (let i = 0; i < 70; i++) {
    const x = (noise(i, 21) - 0.5) * 190, z = (noise(i, 22) - 0.5) * 420;
    const rot = noise(i, 23) > 0.5 ? 0 : Math.PI / 2;
    wall(x, z, 10 + noise(i, 24) * 18, 1.5 + noise(i, 25) * 3.5, 1.8, rot);
  }
  ruins.position.set(MASADA.x, MASADA.top, MASADA.z);
  scene.add(ruins);
  upgrade(scene, ruins, 'masada_ruins', MASADA.x, MASADA.top, MASADA.z);
}

/** How trees and stones are drawn: the world is cut into squares, so what is behind the viewer is not drawn, and a
 *  far square uses the simpler shape (or nothing). */
interface Shape { near: BufferGeometry; far?: BufferGeometry; switch: number; end: number }
const SQUARE = 2600;

function scatter(scene: Scene, count: number, shape: BufferGeometry | Shape, material: MeshStandardMaterial,
  place: (i: number, dummy: Object3D, tint: Color) => boolean): void {
  const dummy = new Object3D(), tint = new Color();
  const squares = new Map<string, { at: Matrix4[]; tint: Color[] }>();
  let n = 0;
  for (let i = 0; i < count * 5 && n < count; i++) {
    dummy.rotation.set(0, i * 1.7, 0);
    if (!place(i, dummy, tint)) continue;
    dummy.updateMatrix();
    const key = `${Math.floor(dummy.position.x / SQUARE)},${Math.floor(dummy.position.z / SQUARE)}`;
    let square = squares.get(key);
    if (!square) squares.set(key, (square = { at: [], tint: [] }));
    square.at.push(dummy.matrix.clone());
    square.tint.push(tint.clone());
    n++;
  }
  const detail: Shape = 'near' in shape ? shape : { near: shape, switch: 0, end: 1e9 };
  for (const [key, square] of squares) {
    const [i, j] = key.split(',').map(Number);
    const centre = new Vector3((i! + 0.5) * SQUARE, 0, (j! + 0.5) * SQUARE);
    const build = (geo: BufferGeometry) => {
      const mesh = new InstancedMesh(geo, material, square.at.length);
      square.at.forEach((m, k) => {
        // the squares stand at their own centre, so the places inside are measured from it
        const local = m.clone();
        local.elements[12]! -= centre.x;
        local.elements[14]! -= centre.z;
        mesh.setMatrixAt(k, local);
        mesh.setColorAt(k, square.tint[k]!);
      });
      mesh.castShadow = false;
      mesh.receiveShadow = true;
      mesh.computeBoundingSphere();
      return mesh;
    };
    const lod = new LOD();
    lod.position.copy(centre);
    lod.addLevel(build(detail.near), 0);
    if (detail.far) lod.addLevel(build(detail.far), detail.switch);
    lod.addLevel(new Object3D(), detail.end);
    scene.add(lod);
  }
}

/** A round tree crown: smooth close up on a strong computer, a rough ball otherwise. */
function crownShape(amount: number, wide: number, tall: number, lift: number): Shape {
  const ball = (detail: number) => {
    const g = new IcosahedronGeometry(1, detail);
    g.scale(wide, tall, wide);
    g.translate(0, lift, 0);
    return g;
  };
  const light = amount < 1;
  return light ? { near: ball(0), switch: 0, end: 5200 }
    : { near: ball(1), far: ball(0), switch: 2600, end: 11000 };
}

const nearBase = (x: number, z: number) => Math.abs(x) < 480 && Math.abs(z) < 1400;

function nature(scene: Scene, amount: number): void {
  const crown = crownShape(amount, 5, 4.4, 5.5);
  const pine = new ConeGeometry(3.4, 11, 7);
  pine.translate(0, 6.5, 0);
  for (const [geo, seed, color] of [[crown, 1, '#4f6d2c'], [pine, 2, '#2f5233']] as const) {
    scatter(scene, Math.floor(2600 * amount), geo, std('#ffffff', 1), (i, d, tint) => {
      // half in groves around the base, half across the western hills
      const grove = i % 3 === 0;
      const x = grove ? (noise(i * 1.13, seed) - 0.5) * 3400 : -4700 + noise(i * 0.731, seed * 3) * 5200;
      const z = grove ? (noise(seed * 5, i * 1.77) - 0.5) * 5200 : (noise(seed * 7, i * 0.917) - 0.5) * 19000;
      const x2 = x + (noise(i * 9.1, seed) - 0.5) * 160, z2 = z + (noise(i * 7.3, seed + 4) - 0.5) * 160;
      const h = heightAt(x2, z2);
      if (h < 3 || nearBase(x2, z2) || x2 > 700 || noise(x2 / 420, z2 / 420) < 0.45) return false;
      if (Math.abs(x2) < 120 && Math.abs(z2) < 3200) return false;
      d.position.set(x2, h - 0.8, z2);
      d.scale.setScalar(0.65 + noise(i, seed + 8) * 0.8);
      tint.set(color).multiplyScalar(0.85 + noise(i, 40) * 0.4);
      return true;
    });
  }
  const rock: Shape = { near: new IcosahedronGeometry(1, 0), switch: 0, end: amount < 1 ? 5200 : 11000 };
  scatter(scene, Math.floor(2200 * amount), rock, std('#ffffff', 1), (i, d, tint) => {
    const x = 500 + noise(i * 0.613, 91) * 6200, z = (noise(93, i * 0.829) - 0.5) * 18000;
    const h = heightAt(x, z);
    if (h < 2 || nearBase(x, z)) return false;
    const s = 2 + noise(i, 95) ** 3 * 14;
    d.position.set(x, h - s * 0.2, z);
    d.scale.set(s, s * (0.45 + noise(i, 96) * 0.6), s * (0.7 + noise(i, 97) * 0.6));
    tint.set('#a8835c').multiplyScalar(0.8 + noise(i, 98) * 0.45);
    return true;
  });
}

export class Rings {
  private items: { group: Group; glow: MeshBasicMaterial; beam: Mesh }[] = [];

  constructor(private scene: Scene, mission: Mission) {
    this.rebuild(mission);
  }

  rebuild(mission: Mission): void {
    const scene = this.scene;
    for (const item of this.items) scene.remove(item.group, item.beam);
    this.items = [];
    for (const ring of mission.rings) {
      const group = new Group();
      const glow = new MeshBasicMaterial({ color: '#35d7ff', transparent: true, fog: false });
      const shell = new Mesh(new TorusGeometry(ring.radius, 1.5, 10, 56), glow);
      const halo = new Mesh(new TorusGeometry(ring.radius, 4.5, 8, 56), new MeshBasicMaterial({
        color: '#1c8dff', transparent: true, opacity: 0.18, blending: AdditiveBlending, depthWrite: false }));
      group.add(shell, halo);
      group.position.copy(ring.pos);
      group.quaternion.setFromUnitVectors(new Vector3(0, 0, 1), ring.normal);
      const beam = new Mesh(new CylinderGeometry(1.4, 1.4, 1400, 8, 1, true), new MeshBasicMaterial({
        color: '#4fc8ff', transparent: true, opacity: 0.16, blending: AdditiveBlending, depthWrite: false }));
      beam.position.set(ring.pos.x, ring.pos.y + ring.radius + 700, ring.pos.z);
      scene.add(group, beam);
      this.items.push({ group, glow, beam });
    }
  }

  update(next: number, active: boolean, time: number): void {
    this.items.forEach((r, i) => {
      r.group.visible = active && i >= next && i < next + 3;
      r.beam.visible = active && i === next;
      r.glow.color.set(i === next ? '#ffd24a' : '#35d7ff');
      r.glow.opacity = i === next ? 0.8 + Math.sin(time * 5) * 0.2 : 0.4;
      r.group.scale.setScalar(i === next ? 1 + Math.sin(time * 3) * 0.025 : 1);
    });
  }
}

/** A landmark's own simple shape (its LOD1 part), placed as it is inside the model, or null when it has none. */
function farShape(loaded: Group): Group | null {
  const simple = loaded.getObjectByName('LOD1');
  if (!(simple instanceof Mesh)) return null;
  loaded.updateMatrixWorld(true);
  const copy = new Mesh(simple.geometry, simple.material);
  copy.applyMatrix4(simple.matrixWorld);
  const far = new Group();
  far.add(copy);
  return compact(far);
}

/** One famous place: one mesh per material; with `lod` the simple shape stands in from far away. */
function landmark(scene: Scene, l: Landmark, amount: number): void {
  void loadModel(l.model).then((loaded) => {
    if (!loaded) return;
    const far = l.lod ? farShape(loaded) : null;
    const near = compact(loaded);
    let model: Object3D = near;
    if (far) {
      const lod = new LOD();
      lod.addLevel(near, 0);
      lod.addLevel(far, (amount < 1 ? 1100 : 1700) * (l.scale ?? 1));
      model = lod;
    }
    model.position.set(l.x, l.y ?? heightAt(l.x, l.z) - 0.5, l.z);
    model.rotation.y = l.turn ?? 0;
    model.scale.setScalar(l.scale ?? 1);
    scene.add(model);
  });
}

/** Where the region's plain trees may grow, and their colour. */
function treeRule(x: number, z: number, h: number): boolean {
  const river = region.river!(x, z);
  switch (region.id) {
    case 'egypt': return river < 700 && h <= 280;
    // gardens and palms only in the city by the sea; none on the dunes
    case 'dubai': return dubaiCoast(x, z) < 1500 && x < 600 && noise(x / 300, z / 300) > 0.45;
    // the Blue Mountains are covered with forest
    case 'sydney': return noise(x / 380, z / 380) > (x < -4500 ? 0.3 : 0.5) && h <= 900;
    case 'usa': return noise(x / 380, z / 380) >= 0.5 && h <= 280 && x <= 1700;
    default: return noise(x / 380, z / 380) >= 0.5 && h <= 280;
  }
}
const TREE_TINT: Partial<Record<string, string>> = { egypt: '#58762c', dubai: '#5f7d30', sydney: '#55704a', rome: '#4b6a2a' };

/** A region abroad: its famous places, plain city blocks around them and some trees. */
function abroad(scene: Scene, amount: number): void {
  for (const l of region.landmarks) landmark(scene, l, amount);
  region.cities.forEach((city, i) => blocks(scene, city, i, amount));
  region.river ??= () => 1e9;
  const crown = crownShape(amount, 4.5, 4, 5);
  const count = region.id === 'egypt' ? 1500 : region.id === 'dubai' ? 900 : 3200;
  scatter(scene, Math.floor(count * amount), crown, std('#ffffff', 1), (i, d, tint) => {
    const x = (noise(i * 1.13, 51) - 0.5) * (region.id === 'sydney' ? 16000 : 10000), z = (noise(53, i * 0.87) - 0.5) * 13000;
    const h = heightAt(x, z);
    if (h < 3 || nearBase(x, z) || (Math.abs(x) < 130 && Math.abs(z) < 3200)) return false;
    if (!treeRule(x, z, h)) return false;
    if (region.boxes.some((b) => Math.abs(x - b.x) < b.hw + 25 && Math.abs(z - b.z) < b.hd + 25)) return false;
    d.position.set(x, h - 0.8, z);
    d.scale.setScalar(0.6 + noise(i, 58) * 0.7);
    tint.set(TREE_TINT[region.id] ?? '#436b2e').multiplyScalar(0.85 + noise(i, 59) * 0.4);
    return true;
  });
}

function blocks(scene: Scene, city: City, seed: number, amount: number): void {
  const geo = new BoxGeometry(1, 1, 1);
  geo.translate(0, 0.5, 0);
  const walls = new MeshStandardMaterial({ map: facade(), roughness: 0.85 });
  scatter(scene, Math.floor(city.count * Math.max(0.6, amount)), geo, walls, (i, d, tint) => {
    const x = city.x + (noise(i * 1.31, seed + 7) - 0.5) * 2 * city.rx, z = city.z + (noise(seed + 9, i * 1.17) - 0.5) * 2 * city.rz;
    const h = heightAt(x, z);
    if (h < 3 || nearBase(x, z) || region.river!(x, z) < 190) return false;
    // keep the famous places clear
    if (region.boxes.some((b) => Math.abs(x - b.x) < b.hw + 55 && Math.abs(z - b.z) < b.hd + 55)) return false;
    const w = 14 + noise(i, seed + 3) * 18;
    d.position.set(x, h - 1.5, z);
    d.rotation.y = Math.round(noise(i, 11) * 3) * 0.2;
    d.scale.set(w, city.height * (0.45 + noise(i, seed + 5) ** 2 * 1.3), w * (0.7 + noise(i, 12) * 0.6));
    tint.setHSL(city.hue + noise(i, 13) * 0.04, 0.32, city.light + (noise(i, 14) - 0.5) * 0.24);
    return true;
  });
}

export function buildProps(scene: Scene, amount: number): void {
  airBase(scene);
  if (region.id !== 'israel') {
    abroad(scene, amount);
    return;
  }
  city(scene);
  masada(scene);
  nature(scene, amount);
  road(scene, [[260, 330], [600, 380], [1300, 900], [2300, 1300], [2900, 1900], [3500, 2600], [4300, 3000]]);
  road(scene, [[190, 600], [-500, 700], [-1500, 200], [-2800, -400], [-4100, -1000], [CITY.x + 600, CITY.z + 200]]);
}

