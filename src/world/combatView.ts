/** Everything of the combat that is seen: enemies, shots, explosions, smoke and pickups. Reads Combat, never writes. */
import {
  AdditiveBlending, BoxGeometry, Color, Group, InstancedMesh, Mesh, MeshBasicMaterial, MeshStandardMaterial, NormalBlending,
  Object3D, Quaternion, Scene, SphereGeometry, Sprite, SpriteMaterial, Vector3,
} from 'three';
import { ENEMIES, looksFriendly, type Combat, type CombatEvent, type Enemy, type EnemyKind, type Shot } from '../sim/combat';
import { loadModel } from './assets';
import { cloudPuff } from './textures';

const MODEL: Record<EnemyKind, [string, number]> = {
  mosquito: ['drone_mosquito', 2.4], wasp: ['drone_wasp', 1.5], hornet: ['drone_hornet', 1.5], manta: ['drone_manta', 1.2],
  jellyfish: ['drone_jellyfish', 1.2], boss: ['boss_mothership', 1.6], turret: ['aa_turret', 1.7], sam: ['sam_truck', 1.4],
  gunboat: ['gunboat', 1.3], carrier: ['drone_ship', 1], jammer: ['jammer_tower', 1.2], radar: ['radar_station', 1.4],
  factory: ['drone_factory', 1], fuel: ['fuel_depot', 1.3], core: ['malware_core', 1.3],
  // the squadron's relay: the wasp's shape in the squadron's white and blue (made in load)
  relay: ['relay', 1.25],
};
const PROPS: Record<string, number> = {
  msl_air: 1.5, msl_ground: 1.5, bomb_standard: 1.6, pickup_repair: 2.2, pickup_ammo: 2.2, rocket: 2.2,
};

interface Puff { sprite: Sprite; vel: Vector3; age: number; life: number; size: number; grow: number; alpha: number }
interface Unit { root: Group; yaw: Object3D | null; pitch: Object3D | null; rest: Quaternion[]; wrecked: boolean; smoke: number;
  turning: Object3D[]; look: EnemyKind }

const AXIS_X = new Vector3(1, 0, 0), AXIS_Y = new Vector3(0, 1, 0), FRONT = new Vector3(0, 0, -1);
const MAX_PUFFS = 320, MAX_TRACERS = 200;

export class CombatView {
  private templates = new Map<string, Group>();
  private units = new Map<number, Unit>();
  private bodies = new Map<number, Object3D>();       // missiles, bombs, pickups
  private puffs: Puff[] = [];
  private texture = cloudPuff();
  private tracers: InstancedMesh;
  private bolts: InstancedMesh;
  private dummy = new Object3D();
  private trailClock = 0;
  shake = 0;

  constructor(private scene: Scene) {
    this.tracers = new InstancedMesh(new BoxGeometry(0.22, 0.22, 9), new MeshBasicMaterial({
      color: new Color('#ffe27a'), blending: AdditiveBlending, transparent: true, depthWrite: false }), MAX_TRACERS);
    this.bolts = new InstancedMesh(new SphereGeometry(0.9, 8, 6), new MeshBasicMaterial({
      color: new Color('#d27bff'), blending: AdditiveBlending, transparent: true, depthWrite: false }), MAX_TRACERS);
    for (const m of [this.tracers, this.bolts]) {
      m.frustumCulled = false;
      m.count = 0;
      scene.add(m);
    }
  }

  /** Load every model once; instances are clones. A missing model gets a plain shape. */
  async load(): Promise<void> {
    const ids = [...Object.values(MODEL).map((m) => m[0]).filter((id) => id !== 'relay'), ...Object.keys(PROPS)];
    await Promise.all(ids.map(async (id) => {
      if (this.templates.has(id)) return;
      const model = await loadModel(id);
      if (model) this.templates.set(id, model);
    }));
    const wasp = this.templates.get('drone_wasp');
    if (wasp) this.templates.set('relay', relayPaint(wasp.clone(true)));
  }

  private make(id: string, scale: number, color = '#5a4a70'): Group {
    const root = new Group();
    const template = this.templates.get(id);
    root.add(template ? template.clone(true)
      : new Mesh(new BoxGeometry(3, 1.5, 4), new MeshStandardMaterial({ color })));
    root.scale.setScalar(scale);
    this.scene.add(root);
    return root;
  }

  private unit(e: Enemy): Unit {
    let u = this.units.get(e.id);
    const look: EnemyKind = looksFriendly(e) ? 'relay' : e.kind;
    if (u && u.look === look) return u;
    if (u) {
      // the disguise drops: the true shape appears in a flash
      this.scene.remove(u.root);
      for (let i = 0; i < 5; i++) this.puff(e.pos, i < 2 ? '#ffffff' : '#d27bff', 4, 14, 0.5, 1, 6, true);
    }
    const [id, scale] = MODEL[look];
    const root = this.make(id, scale);
    const yaw = root.getObjectByName('Yaw') ?? null, pitch = root.getObjectByName('Pitch') ?? null;
    u = { root, yaw, pitch, rest: [yaw?.quaternion.clone() ?? new Quaternion(), pitch?.quaternion.clone() ?? new Quaternion()],
      wrecked: false, smoke: 0,
      turning: ['Dish', 'Emitter', 'Core'].map((n) => root.getObjectByName(n)).filter((o): o is Object3D => !!o), look };
    this.units.set(e.id, u);
    return u;
  }

  /** Show only the destroyed version: hide the other meshes without hiding their children. */
  private wreck(u: Unit): void {
    u.wrecked = true;
    const wreck = u.root.getObjectByName('Wreck');
    const inside = new Set<Object3D>();
    wreck?.traverse((o) => inside.add(o));
    u.root.traverse((o) => {
      if (o instanceof Mesh && !inside.has(o)) o.layers.set(1);
    });
    if (wreck) wreck.visible = true;
  }

  private puff(at: Vector3, color: string, size: number, grow: number, life: number, alpha: number, spread = 0,
    glow = false): void {
    if (this.puffs.length >= MAX_PUFFS) this.drop(this.puffs.shift()!);
    const sprite = new Sprite(new SpriteMaterial({ map: this.texture, color, transparent: true, depthWrite: false,
      blending: glow ? AdditiveBlending : NormalBlending }));
    sprite.position.copy(at);
    this.scene.add(sprite);
    this.puffs.push({ sprite, age: 0, life, size, grow, alpha,
      vel: new Vector3((Math.random() - 0.5) * spread, Math.random() * spread * 0.6, (Math.random() - 0.5) * spread) });
  }

  private drop(p: Puff): void {
    this.scene.remove(p.sprite);
    p.sprite.material.dispose();
  }

  event(ev: CombatEvent, listener: Vector3): void {
    if (ev.type === 'explosion') {
      const s = Math.max(3, ev.size);
      for (let i = 0; i < 6; i++) this.puff(ev.pos, i < 2 ? '#fff1b8' : '#ff8a2a', s * 1.5, s * 3, 0.35 + i * 0.05, 1, s * 2, true);
      for (let i = 0; i < 9; i++) this.puff(ev.pos, '#4a4650', s * 1.2, s * 1.3, 1.6 + Math.random(), 0.75, s * 2.4);
      this.shake = Math.max(this.shake, Math.min(1, (s * 22) / Math.max(40, listener.distanceTo(ev.pos))));
    } else if (ev.type === 'hit') {
      this.puff(ev.pos, '#ffd27a', 2.5, 14, 0.18, 1, 4, true);
    } else if (ev.type === 'dust') {
      this.puff(ev.pos, '#b79c77', 2, 7, 0.8, 0.7, 5);
    } else if (ev.type === 'hurt') this.shake = Math.max(this.shake, 0.55);
  }

  private body(shot: Shot): Object3D {
    let o = this.bodies.get(shot.id);
    if (!o && shot.kind === 'flare') {
      // a flare is only light: a bright burning point
      const glow = new Sprite(new SpriteMaterial({ map: this.texture, color: '#ffd37a', transparent: true, depthWrite: false,
        blending: AdditiveBlending }));
      glow.scale.setScalar(7);
      o = new Group();
      o.add(glow);
      this.scene.add(o);
      this.bodies.set(shot.id, o);
    }
    if (!o) {
      const id = shot.kind === 'bomb' ? 'bomb_standard' : shot.kind === 'rocket' ? 'rocket'
        : shot.kind === 'missile' && !shot.ground ? 'msl_air' : 'msl_ground';
      o = this.make(id, PROPS[id]!, '#c9ced6');
      this.bodies.set(shot.id, o);
    }
    return o;
  }

  update(c: Combat, dt: number, time: number): void {
    const seen = new Set<number>();
    for (const e of c.enemies) {
      if (e.dead && ENEMIES[e.kind].air && e.gone) continue;
      const u = this.unit(e);
      seen.add(e.id);
      u.root.position.copy(e.pos);
      if (!e.dead) for (const part of u.turning) part.rotateY(dt * 1.3);
      if (ENEMIES[e.kind].air) u.root.quaternion.copy(e.quat);
      else if (!e.dead) {
        u.yaw?.quaternion.copy(u.rest[0]!).multiply(new Quaternion().setFromAxisAngle(AXIS_Y, e.heading));
        const lift = e.kind === 'sam' ? Math.max(0, e.pitch - 0.35) : e.pitch;
        u.pitch?.quaternion.copy(u.rest[1]!).multiply(new Quaternion().setFromAxisAngle(AXIS_X, lift));
      }
      if (e.dead) {
        if (!ENEMIES[e.kind].air && !u.wrecked) this.wreck(u);
        const burning = ENEMIES[e.kind].air || e.since < 60;
        if (burning && (u.smoke -= dt) <= 0) {
          u.smoke = ENEMIES[e.kind].air ? 0.04 : 0.35;
          this.puff(e.pos.clone().add(new Vector3(0, ENEMIES[e.kind].air ? 0 : 4, 0)), '#332f38',
            ENEMIES[e.kind].air ? 2.5 : 5, ENEMIES[e.kind].air ? 4 : 9, ENEMIES[e.kind].air ? 1.4 : 3.5, 0.65, 2);
        }
      }
    }
    for (const [id, u] of this.units) {
      if (!seen.has(id)) {
        this.scene.remove(u.root);
        this.units.delete(id);
      }
    }

    const present = new Set<number>();
    let tracer = 0, bolt = 0;
    this.trailClock -= dt;
    const trail = this.trailClock <= 0;
    if (trail) this.trailClock = 0.035;
    for (const shot of c.shots) {
      const dir = shot.vel.clone().normalize();
      if (shot.kind === 'bullet' && tracer < MAX_TRACERS) {
        this.dummy.position.copy(shot.pos);
        this.dummy.quaternion.setFromUnitVectors(FRONT, dir);
        this.dummy.scale.setScalar(1);
        this.dummy.updateMatrix();
        this.tracers.setMatrixAt(tracer++, this.dummy.matrix);
      } else if (shot.kind === 'bolt' && bolt < MAX_TRACERS) {
        this.dummy.position.copy(shot.pos);
        this.dummy.quaternion.setFromUnitVectors(FRONT, dir);
        this.dummy.scale.set(1, 1, 4);
        this.dummy.updateMatrix();
        this.bolts.setMatrixAt(bolt++, this.dummy.matrix);
      } else if (shot.kind !== 'bullet' && shot.kind !== 'bolt') {
        const o = this.body(shot);
        present.add(shot.id);
        o.position.copy(shot.pos);
        o.quaternion.setFromUnitVectors(FRONT, dir);
        const mine = shot.kind === 'missile' || shot.kind === 'rocket';
        if (trail && shot.kind === 'flare') this.puff(shot.pos, '#e8e2d8', 2.2, 6, 1.6, 0.5, 1);
        else if (trail && shot.kind !== 'bomb') {
          const tail = shot.pos.clone().addScaledVector(dir, -4);
          this.puff(tail, mine ? '#ffffff' : '#7b6a8c', shot.kind === 'rocket' ? 1 : 1.6, 5, shot.kind === 'rocket' ? 0.7 : 1.3,
            0.55, 1);
          this.puff(tail, mine ? '#ffb14a' : '#d27bff', 2.2, 1, 0.08, 1, 0, true);
        }
      }
    }
    this.tracers.count = tracer;
    this.bolts.count = bolt;
    this.tracers.instanceMatrix.needsUpdate = this.bolts.instanceMatrix.needsUpdate = true;

    for (const p of c.pickups) {
      let o = this.bodies.get(p.id);
      if (!o) {
        const id = p.kind === 'repair' ? 'pickup_repair' : 'pickup_ammo';
        o = this.make(id, PROPS[id]!, p.kind === 'repair' ? '#58d878' : '#ffcc44');
        const halo = new Sprite(new SpriteMaterial({ map: this.texture, color: p.kind === 'repair' ? '#5dff9a' : '#ffd24a',
          transparent: true, opacity: 0.55, depthWrite: false, blending: AdditiveBlending }));
        halo.scale.setScalar(9);
        o.add(halo);
        this.bodies.set(p.id, o);
      }
      present.add(p.id);
      o.position.copy(p.pos);
      o.rotation.y = time * 1.6;
    }
    for (const [id, o] of this.bodies) {
      if (!present.has(id)) {
        this.scene.remove(o);
        this.bodies.delete(id);
      }
    }

    for (const p of this.puffs) {
      p.age += dt;
      p.sprite.position.addScaledVector(p.vel, dt);
      p.vel.multiplyScalar(Math.max(0, 1 - dt * 1.8));
      p.sprite.scale.setScalar(p.size + p.grow * p.age);
      p.sprite.material.opacity = p.alpha * Math.max(0, 1 - p.age / p.life);
    }
    this.puffs = this.puffs.filter((p) => {
      if (p.age < p.life) return true;
      this.drop(p);
      return false;
    });
    this.shake = Math.max(0, this.shake - dt * 1.8);
  }

  /** A stray round on a relay's shield: a blue ripple, nothing else. */
  shield(at: Vector3): void {
    for (let i = 0; i < 3; i++) this.puff(at, '#7fe6ff', 3 + i * 2, 18, 0.35, 0.9, 2, true);
  }

  clear(): void {
    for (const u of this.units.values()) this.scene.remove(u.root);
    for (const o of this.bodies.values()) this.scene.remove(o);
    this.puffs.forEach((p) => this.drop(p));
    this.units.clear();
    this.bodies.clear();
    this.puffs = [];
    this.tracers.count = this.bolts.count = 0;
    this.shake = 0;
  }
}

/** The relay's colours: white body, squadron blue, cyan lights. Its own materials, so the wasps keep theirs. */
function relayPaint(model: Group): Group {
  const done = new Map<unknown, MeshStandardMaterial>();
  model.traverse((o) => {
    if (!(o instanceof Mesh)) return;
    const m = o.material as MeshStandardMaterial;
    let copy = done.get(m);
    if (!copy) {
      copy = m.clone();
      if (m.name === 'Paint') copy.color.set('#eef3f8');
      if (m.name === 'Paint2') copy.color.set('#2b78c8');
      if (m.name.startsWith('GlowPurple')) {
        copy.color.set('#45d2ff');
        copy.emissive?.set('#45d2ff');
      }
      done.set(m, copy);
    }
    o.material = copy;
  });
  return model;
}
