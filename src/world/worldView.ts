/** What the open world shows: mission beacons (columns of light, instanced: three draw calls for all of them), the
 *  routing gate, hidden knowledge cards, and the parts of the running mission (rings, photo frames, drop circles and
 *  the crate, the transport plane). Reads the world and the mission, never writes them. */
import {
  AdditiveBlending, BoxGeometry, Color, CylinderGeometry, Group, InstancedMesh, Mesh, MeshBasicMaterial,
  MeshStandardMaterial, Object3D, OctahedronGeometry, Scene, Sprite, SpriteMaterial, TorusGeometry, Vector3,
} from 'three';
import type { Mission } from '../sim/mission';
import { LANE_X, TOUCHDOWN_Z, type Task } from '../sim/tasks';
import { CARRIER } from '../sim/terrain';
import { BEACON_RADIUS, shown, type Beacon, type World } from '../sim/world';
import { loadModel } from './assets';
import { Rings } from './props';
import { cloudPuff } from './textures';

const COLOUR = { story: '#ffc83d', side: '#b778ff', gate: '#45d2ff', land: '#6ee7a0', done: '#9fb3c8' };
const MAX = 16;
const additive = (color: string, opacity: number) => new MeshBasicMaterial({ color, transparent: true, opacity, fog: false,
  blending: AdditiveBlending, depthWrite: false });

export class WorldView {
  private beams: InstancedMesh;
  private halos: InstancedMesh;
  private cores: InstancedMesh;
  private list: Beacon[] = [];
  private key = '';
  private dummy = new Object3D();
  private tint = new Color();
  private gate = new Group();
  private gateCore: Object3D | null = null;
  private cards: { root: Group; id: string }[] = [];
  private rings: Rings;
  private frames: Group[] = [];
  private circles: Group[] = [];
  private crate = new Group();
  private deck: Mesh | null = null;
  private cargo = new Group();
  private props: Object3D[] = [];
  private built: Task | null = null;
  private glow = cloudPuff();

  constructor(private scene: Scene) {
    const beam = new CylinderGeometry(9, 9, 1600, 10, 1, true);
    beam.translate(0, 600, 0);
    const halo = new TorusGeometry(BEACON_RADIUS * 0.8, 3, 6, 48);
    halo.rotateX(Math.PI / 2);
    // plain blending keeps the colour (added light turns white against the sky)
    this.beams = new InstancedMesh(beam, new MeshBasicMaterial({ color: '#ffffff', transparent: true, opacity: 0.55, fog: false,
      depthWrite: false }), MAX);
    this.halos = new InstancedMesh(halo, additive('#ffffff', 0.85), MAX);
    this.cores = new InstancedMesh(new OctahedronGeometry(16), additive('#ffffff', 0.9), MAX);
    for (const m of [this.beams, this.halos, this.cores]) {
      m.count = 0;
      m.frustumCulled = false;
      scene.add(m);
    }
    this.rings = new Rings(scene, { rings: [] } as unknown as Mission);
    scene.add(this.gate, this.crate, this.cargo);
    this.crate.visible = this.cargo.visible = false;
  }

  /** Models that take a moment to arrive; the world works without them. */
  /** light: light graphics, where a plain ring stands in for the detailed gate. */
  async load(world: World, light = false): Promise<void> {
    const [gate, card, crate, cargo] = await Promise.all([light ? '' : 'router_gate', 'pickup_card', 'supply_crate', 'plane_cargo']
      .map((id) => (id ? loadModel(id) : Promise.resolve(null))));
    this.gate.position.copy(world.gate);
    // the ring faces the base
    this.gate.rotation.y = Math.atan2(-world.gate.x, -world.gate.z);
    this.gate.add(gate ?? new Mesh(new TorusGeometry(55, 6, 10, 48), new MeshStandardMaterial({ color: '#3b6d8c', metalness: 0.6 })));
    this.gateCore = gate?.getObjectByName('Core') ?? null;
    const shine = new Sprite(new SpriteMaterial({ map: this.glow, color: COLOUR.gate, transparent: true, opacity: 0.45,
      depthWrite: false, blending: AdditiveBlending, fog: false }));
    shine.scale.setScalar(150);
    this.gate.add(shine);
    for (const c of world.cards) {
      const root = new Group();
      const body = card ? card.clone(true) : new Mesh(new BoxGeometry(3, 0.6, 4), new MeshStandardMaterial({ color: '#ffd24a' }));
      body.scale.setScalar(6);
      body.rotation.x = Math.PI / 2;
      const halo = new Sprite(new SpriteMaterial({ map: this.glow, color: '#9fe8ff', transparent: true, opacity: 0.6, depthWrite: false,
        blending: AdditiveBlending, fog: false }));
      halo.scale.setScalar(46);
      root.add(body, halo);
      root.position.copy(c.pos);
      this.scene.add(root);
      this.cards.push({ root, id: c.id });
    }
    this.crate.add(crate ?? new Mesh(new BoxGeometry(6, 6, 6), new MeshStandardMaterial({ color: '#8a6a3a' })));
    this.crate.scale.setScalar(1.6);
    this.cargo.add(cargo ?? new Mesh(new BoxGeometry(40, 8, 34), new MeshStandardMaterial({ color: '#8a96a3' })));
    this.props = [1, 2, 3, 4].map((i) => this.cargo.getObjectByName(`Prop_${i}`)).filter((o): o is Object3D => !!o);
  }

  private beacons(world: World, picked: string | null): void {
    const list = shown(world);
    const key = list.map((b) => b.id + (b.id === picked ? '*' : '')).join();
    if (key === this.key) return;
    this.key = key;
    this.list = list.slice(0, MAX);
    this.list.forEach((b, i) => {
      const color = b.done ? COLOUR.done : COLOUR[b.kind];
      for (const m of [this.beams, this.halos, this.cores]) m.setColorAt(i, this.tint.set(color));
    });
    for (const m of [this.beams, this.halos, this.cores]) {
      m.count = this.list.length;
      if (m.instanceColor) m.instanceColor.needsUpdate = true;
    }
  }

  update(world: World, picked: string | null, task: Task | null, time: number, dt: number, active: boolean): void {
    this.beacons(world, task ? '' : picked);
    // while a mission runs the other beacons fade to thin lines, so its own marks stand out
    const quiet = !!task || !active;
    this.list.forEach((b, i) => {
      const chosen = b.id === picked && !task;
      const pulse = chosen ? 1 + Math.sin(time * 3) * 0.12 : 1;
      const d = this.dummy;
      d.position.copy(b.pos);
      d.rotation.set(0, 0, 0);
      d.scale.set(quiet ? 0.35 : chosen ? 1.6 : 1, 1, quiet ? 0.35 : chosen ? 1.6 : 1);
      d.updateMatrix();
      this.beams.setMatrixAt(i, d.matrix);
      d.scale.setScalar(quiet ? 0.001 : pulse);
      d.updateMatrix();
      this.halos.setMatrixAt(i, d.matrix);
      d.position.y += 26 + Math.sin(time * 1.5 + i) * 4;
      d.rotation.y = time * 1.2 + i;
      d.scale.setScalar(quiet ? 0.001 : b.kind === 'gate' ? 0.001 : 1);
      d.updateMatrix();
      this.cores.setMatrixAt(i, d.matrix);
    });
    for (const m of [this.beams, this.halos, this.cores]) m.instanceMatrix.needsUpdate = true;
    if (this.gateCore) this.gateCore.rotation.y += dt * 0.8;
    for (const c of this.cards) {
      const card = world.cards.find((x) => x.id === c.id)!;
      // the cards ask about a lesson, so they appear once it is learnt
      c.root.visible = !card.found && card.ready;
      c.root.rotation.y = time * 1.4;
      c.root.position.y = card.pos.y + Math.sin(time * 2 + c.root.position.x) * 3;
    }
    this.task(task, time, dt);
  }

  private clearTask(): void {
    this.rings.rebuild({ rings: [] } as unknown as Mission);
    for (const g of [...this.frames, ...this.circles]) this.scene.remove(g);
    this.frames = [];
    this.circles = [];
    this.crate.visible = this.cargo.visible = false;
    if (this.deck) this.scene.remove(this.deck);
    this.deck = null;
    this.built = null;
  }

  private build(t: Task): void {
    this.clearTask();
    this.built = t;
    if (t.type === 'course') this.rings.rebuild({ rings: t.rings } as unknown as Mission);
    if (t.type === 'low') this.rings.rebuild({ rings: t.path } as unknown as Mission);
    if (t.type === 'carrier') {
      this.rings.rebuild({ rings: t.rings } as unknown as Mission);
      // a green strip on the deck where the wheels should touch, between the wires
      const strip = new Mesh(new BoxGeometry(12, 0.3, 70), additive('#5dff9a', 0.55));
      strip.position.set(LANE_X, CARRIER.top + 0.4, TOUCHDOWN_Z);
      this.scene.add(strip);
      this.deck = strip;
    }
    if (t.type === 'photo') {
      const bar = additive('#ffffff', 0.85), side = t.radius * 0.75;
      for (const shot of t.shots) {
        const g = new Group();
        for (const [w, h, x, y] of [[side * 2, 3, 0, side], [side * 2, 3, 0, -side], [3, side * 2, side, 0], [3, side * 2, -side, 0]]) {
          const m = new Mesh(new BoxGeometry(w!, h!, 1), bar);
          m.position.set(x!, y!, 0);
          g.add(m);
        }
        g.position.copy(shot.pos);
        g.lookAt(shot.pos.clone().add(shot.normal));
        this.scene.add(g);
        this.frames.push(g);
      }
    }
    if (t.type === 'drop') {
      for (const target of t.targets) {
        const g = new Group();
        const ring = new Mesh(new TorusGeometry(t.radius, 2.5, 6, 48), additive('#5dff9a', 0.9));
        ring.rotation.x = Math.PI / 2;
        ring.position.y = 3;
        const beam = new Mesh(new CylinderGeometry(5, 5, 500, 8, 1, true), additive('#5dff9a', 0.25));
        beam.position.y = 250;
        g.add(ring, beam);
        g.position.copy(target.pos);
        this.scene.add(g);
        this.circles.push(g);
      }
    }
  }

  private task(t: Task | null, time: number, dt: number): void {
    if (t !== this.built) {
      if (t) this.build(t);
      else this.clearTask();
    }
    if (!t) return;
    if (t.type === 'course') this.rings.update(t.next, !t.done, time);
    if (t.type === 'low') this.rings.update(t.next, !t.done, time);
    if (t.type === 'carrier') {
      this.rings.update(t.next, t.phase === 'approach', time);
      this.deck!.visible = t.phase === 'approach' || t.phase === 'deck';
      (this.deck!.material as MeshBasicMaterial).opacity = 0.4 + Math.sin(time * 4) * 0.2;
    }
    if (t.type === 'photo') {
      t.shots.forEach((shot, i) => {
        const g = this.frames[i]!;
        g.visible = !shot.taken;
        g.scale.setScalar(1 + Math.sin(time * 3 + i) * 0.04);
      });
    }
    if (t.type === 'drop') {
      t.targets.forEach((target, i) => (this.circles[i]!.visible = !target.hit));
      this.crate.visible = !!t.crate;
      if (t.crate) {
        this.crate.position.copy(t.crate.pos);
        this.crate.rotation.y += dt * 0.6;
      }
    }
    if (t.type === 'escort') {
      this.cargo.visible = !t.done;
      this.cargo.position.copy(t.cargo.pos);
      this.cargo.quaternion.copy(t.cargo.quat);
      for (const p of this.props) p.rotateZ(dt * 40);
    }
  }

  /** Where the label of the transport plane goes. */
  cargoAt(t: Task | null): Vector3 | null {
    return t?.type === 'escort' && !t.done ? t.cargo.pos.clone().add(new Vector3(0, 22, 0)) : null;
  }
}
