/** The visible aircraft: model loading, moving surfaces, wing-tip trails. */
import {
  Box3, BoxGeometry, BufferAttribute, BufferGeometry, CircleGeometry, Group, Line, LineBasicMaterial, Mesh,
  MeshBasicMaterial, MeshStandardMaterial, Object3D, Quaternion, Scene, Vector3, DoubleSide,
} from 'three';
import { angles, type Controls, type FlightState } from '../sim/flight';
import { loadModel } from './assets';

interface Part { node: Object3D; rest: Quaternion }
const X = new Vector3(1, 0, 0), Z = new Vector3(0, 0, 1);
const TRAIL = 90;

class Trail {
  readonly line: Line;
  private points: Vector3[] = [];
  private material = new LineBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0, depthWrite: false });

  constructor() {
    const g = new BufferGeometry();
    g.setAttribute('position', new BufferAttribute(new Float32Array(TRAIL * 3), 3));
    this.line = new Line(g, this.material);
    this.line.frustumCulled = false;
  }

  push(p: Vector3, strength: number): void {
    this.points.unshift(p);
    if (this.points.length > TRAIL) this.points.pop();
    const attr = this.line.geometry.getAttribute('position') as BufferAttribute;
    for (let i = 0; i < TRAIL; i++) {
      const q = this.points[Math.min(i, this.points.length - 1)]!;
      attr.setXYZ(i, q.x, q.y, q.z);
    }
    attr.needsUpdate = true;
    this.material.opacity += (strength - this.material.opacity) * 0.08;
  }

  clear(): void {
    this.points = [];
    this.material.opacity = 0;
  }
}

export class PlaneView {
  readonly root = new Group();
  readonly cockpit = new Vector3(0, 1.3, -1.1);
  gearHeight = 1.85;
  reach = 1;                  // how much farther back the camera sits for a big plane
  private parts = new Map<string, Part>();
  private tips: Object3D[] = [];
  private trails = [new Trail(), new Trail()];
  private disc: Mesh | null = null;
  private burner: Object3D | null = null;
  private spin = 0;
  private model: Object3D | null = null;
  /** A tail-wheel plane stands nose up: the angle, and the main wheels it turns about. */
  private tail = { angle: 0, pivot: new Vector3() };
  private surface = { roll: 0, pitch: 0, yaw: 0, flap: 0 };

  constructor(private scene: Scene) {
    scene.add(this.root, ...this.trails.map((t) => t.line));
  }

  /** A prize colour for the painted parts; null brings the original back. */
  paint(colour: number | null): void {
    this.colour = colour;
    this.root.traverse((o) => {
      if (!(o instanceof Mesh)) return;
      const m = o.material as MeshStandardMaterial;
      if (m.name !== 'Paint') return;
      m.userData['paint'] ??= { color: m.color.getHex(), metalness: m.metalness, roughness: m.roughness };
      const was = m.userData['paint'] as { color: number; metalness: number; roughness: number };
      m.color.setHex(colour ?? was.color);
      m.metalness = colour === null ? was.metalness : 0.7;
      m.roughness = colour === null ? was.roughness : 0.32;
    });
  }

  private colour: number | null = null;

  async load(id: string): Promise<void> {
    const model = (await loadModel(id)) ?? fallback();
    this.root.clear();
    this.parts.clear();
    this.tips = [];
    this.disc = null;
    this.root.add(model);
    this.model = model;
    this.root.position.set(0, 0, 0);
    this.root.quaternion.identity();
    this.root.updateMatrixWorld(true);
    const box = new Box3(), size = new Box3();
    model.traverse((o) => {
      if (o.name) this.parts.set(o.name, { node: o, rest: o.quaternion.clone() });
      if (o instanceof Mesh && shown(o)) box.union(size.setFromObject(o));
    });
    this.root.updateMatrixWorld(true);
    this.gearHeight = -box.applyMatrix4(this.root.matrixWorld.clone().invert()).min.y;
    this.reach = Math.max(1, (box.max.z - box.min.z) / 14);
    this.measureTail();
    for (const n of ['Trail_L', 'Trail_R']) {
      const o = this.parts.get(n)?.node;
      if (o) this.tips.push(o);
    }
    const cam = this.parts.get('Cam_cockpit')?.node;
    if (cam) this.root.worldToLocal(cam.getWorldPosition(this.cockpit));
    const prop = this.parts.get('Prop')?.node;
    if (prop) {
      this.disc = new Mesh(new CircleGeometry(1.2, 36), new MeshBasicMaterial({
        color: '#9aa3ad', transparent: true, opacity: 0, side: DoubleSide, depthWrite: false }));
      prop.add(this.disc);
    }
    this.burner = this.parts.get('Afterburner')?.node ?? null;
    if (this.colour !== null) this.paint(this.colour);
  }

  private measureTail(): void {
    const wheels = ['GearF', 'GearL', 'GearR'].map((n) => {
      const node = this.parts.get(n)?.node;
      if (!node) return null;
      const box = new Box3().setFromObject(node);
      return { y: box.min.y, z: (box.min.z + box.max.z) / 2 };
    }).filter((w) => !!w).sort((a, b) => a.y - b.y);
    const main = wheels[0], high = wheels[2];
    const tail = !!main && !!high && high.y - main.y > 0.25 && high.z - main.z > 2;
    this.tail.angle = tail ? Math.atan((high.y - main.y) / (high.z - main.z)) : 0;
    this.tail.pivot.set(0, main?.y ?? 0, main?.z ?? 0);
  }

  private turn(name: string, angle: number, axis = X): void {
    const part = this.parts.get(name);
    if (part) part.node.quaternion.copy(part.rest).multiply(new Quaternion().setFromAxisAngle(axis, angle));
  }

  update(s: FlightState, c: Controls, dt: number): void {
    this.root.position.copy(s.pos);
    this.root.quaternion.copy(s.quat);
    if (this.model && this.tail.angle) {
      // the tail lifts as the speed builds
      const lean = this.tail.angle * (s.onGround ? Math.max(0, 1 - s.speed / 30) : 0);
      const q = this.model.quaternion.setFromAxisAngle(X, lean);
      this.model.position.copy(this.tail.pivot).sub(this.tail.pivot.clone().applyQuaternion(q));
    }
    const k = 1 - Math.exp(-dt * 10), u = this.surface;
    u.roll += (c.roll - u.roll) * k;
    u.pitch += (c.pitch - u.pitch) * k;
    u.yaw += (c.yaw - u.yaw) * k;
    u.flap += ((s.gear > 0.5 && s.speed < 80 ? 1 : 0) - u.flap) * (1 - Math.exp(-dt * 2));
    this.turn('AileronL', u.roll * 0.35);
    this.turn('AileronR', -u.roll * 0.35);
    this.turn('ElevatorL', -u.pitch * 0.4);
    this.turn('ElevatorR', -u.pitch * 0.4);
    for (const n of ['Rudder', 'RudderL', 'RudderR']) this.turn(n, u.yaw * 0.4);
    this.turn('FlapL', u.flap * 0.55);
    this.turn('FlapR', u.flap * 0.55);
    for (const n of ['GearF', 'GearL', 'GearR']) {
      this.turn(n, -(1 - s.gear) * 1.45);
      const g = this.parts.get(n)?.node;
      if (g) g.visible = s.gear > 0.04;
    }
    this.spin += dt * (8 + s.throttle * 55);
    this.turn('Prop', this.spin, Z);
    if (this.disc) (this.disc.material as MeshBasicMaterial).opacity = Math.min(0.22, s.throttle * 0.4);
    if (this.burner) {
      this.burner.visible = s.throttle > 0.92;
      this.burner.scale.setScalar(0.9 + Math.random() * 0.2);
    }
    if (this.tips.length === 2) {
      this.root.updateMatrixWorld(true);
      const strength = !s.onGround && s.speed > 55 && (Math.abs(angles(s.quat).bank) > 0.5 || u.pitch > 0.5)
        ? 0.55 : 0;
      this.tips.forEach((t, i) => this.trails[i]!.push(t.getWorldPosition(new Vector3()), strength));
    }
  }

  reset(): void {
    this.trails.forEach((t) => t.clear());
    this.surface = { roll: 0, pitch: 0, yaw: 0, flap: 0 };
  }

  remove(): void {
    this.scene.remove(this.root);
  }
}

function shown(o: Object3D): boolean {
  for (let p: Object3D | null = o; p; p = p.parent) if (!p.visible) return false;
  return true;
}

/** Only used when no model file can be loaded at all. */
function fallback(): Group {
  const g = new Group();
  const m = new MeshStandardMaterial({ color: '#d9dde2', roughness: 0.4, metalness: 0.3 });
  for (const [w, h, d, z] of [[1.2, 1.2, 10, 0], [10.5, 0.15, 1.7, -0.2], [4, 0.1, 1, 4.6]] as const) {
    const mesh = new Mesh(new BoxGeometry(w, h, d), m);
    mesh.position.z = z;
    mesh.castShadow = true;
    g.add(mesh);
  }
  const wheel = new Mesh(new BoxGeometry(3, 1.2, 0.4), m);
  wheel.position.y = -1.2;
  g.add(wheel);
  return g;
}
