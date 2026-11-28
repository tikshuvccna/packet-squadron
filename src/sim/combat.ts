/** Weapons, enemies and damage. Pure (no rendering): the view reads the state and the events of each step. */
import type { Loadout } from './planes';
import { Quaternion, Vector3 } from 'three';
import { forward, setAngles, type Assist, type FlightState } from './flight';
import { heightAt, onRunway } from './terrain';
import { arms, type Arms } from './upgrades';
import { disguisedIn, foeAddress, friendAddress, type Rule } from './iff';

export type EnemyKind = 'mosquito' | 'wasp' | 'hornet' | 'manta' | 'jellyfish' | 'boss' | 'turret' | 'sam' | 'gunboat'
  | 'carrier' | 'jammer' | 'radar' | 'factory' | 'fuel' | 'core' | 'relay';
export type ShotKind = 'bullet' | 'bolt' | 'missile' | 'enemy-missile' | 'bomb' | 'rocket' | 'flare';

interface Spec {
  hp: number; radius: number; speed: number; turn: number; air: boolean; range: number; reload: number; name: string;
  gun: 'bolt' | 'missile' | 'none';
  drift?: boolean;                      // flies slow circles and shoots in any direction
}

const spec = (name: string, hp: number, radius: number, speed: number, turn: number, air: boolean, range: number,
  reload: number, gun: Spec['gun'] = 'bolt', drift = false): Spec =>
  ({ name, hp, radius, speed, turn, air, range, reload, gun, drift });

export const ENEMIES: Record<EnemyKind, Spec> = {
  mosquito: spec('יתוש', 18, 5, 56, 0.4, true, 520, 1.7),
  wasp: spec('צרעה', 60, 7.5, 70, 0.33, true, 650, 1.1),
  hornet: spec('דבור', 85, 8, 78, 0.4, true, 700, 0.9),
  manta: spec('מנטה', 220, 13, 34, 0.18, true, 750, 0.8, 'bolt', true),
  jellyfish: spec('מדוזה משבשת', 160, 13, 12, 0.1, true, 600, 1.4, 'bolt', true),
  boss: spec('ספינת האם', 750, 60, 22, 0.08, true, 1200, 0.55, 'bolt', true),
  turret: spec('תותח נ״מ', 70, 8, 0, 1.4, false, 1000, 0.55),
  sam: spec('משגר טילים', 90, 9, 0, 0.8, false, 1900, 8, 'missile'),
  gunboat: spec('ספינת תותח', 110, 14, 0, 1, false, 900, 0.8),
  carrier: spec('נושאת רחפנים', 420, 55, 0, 0.5, false, 1500, 7, 'missile'),
  jammer: spec('מגדל שיבוש', 130, 16, 0, 0, false, 0, 1, 'none'),
  radar: spec('תחנת מכ״ם', 90, 10, 0, 0, false, 0, 1, 'none'),
  factory: spec('מפעל רחפנים', 260, 28, 0, 0, false, 0, 1, 'none'),
  fuel: spec('מאגר דלק', 60, 15, 0, 0, false, 0, 1, 'none'),
  core: spec('ליבת הנוזקה', 300, 14, 0, 0, false, 0, 1, 'none'),
  // the squadron's own unmanned relay drone: never a target (see sim/iff.ts)
  relay: spec('רחפן ממסר', 9999, 7, 60, 0.3, true, 0, 1, 'none', true),
};

export interface Enemy {
  id: number; kind: EnemyKind; pos: Vector3; vel: Vector3; quat: Quaternion; hp: number;
  heading: number; pitch: number; bank: number;
  dead: boolean; gone: boolean; since: number;      // since: seconds since death
  reload: number; mode: 'patrol' | 'attack' | 'break'; timer: number; side: number; home: Vector3;
  ip?: string;                // its address, when the battle identifies by address
  friend?: boolean;           // one of ours: a relay drone, never harmed
  disguised?: boolean;        // a swarm drone dressed as a relay, until it is hit
}

/** Identification by address in this battle (sim/iff.ts): the rule, and how the player is doing. */
export interface Iff { rule: Rule; foes: number; friends: number; wave: number; mistakes: number; found: number; warned: number;
  shielded: number }
export const createIff = (rule: Rule): Iff => ({ rule, foes: 0, friends: 0, wave: 0, mistakes: 0, found: 0, warned: 0, shielded: 0 });

/** A relay, or a drone that looks like one: the same on screen until the address is read. */
export const looksFriendly = (e: Enemy) => !!(e.friend || e.disguised);

export interface Shot {
  id: number; kind: ShotKind; pos: Vector3; prev: Vector3; vel: Vector3; life: number; damage: number;
  target: number | null;      // enemy id for the player's missile; for an enemy missile a flare's id, or -1: lost
  ground?: boolean;           // a missile sent at a ground target (the ground-missile upgrade)
  blast?: number;             // radius of the blast where it lands
}

export interface Pickup { id: number; kind: 'repair' | 'ammo'; pos: Vector3; life: number }

export type CombatEvent =
  | { type: 'gun' | 'missile' | 'bomb' | 'rocket' | 'flare' | 'decoyed' | 'enemy-fire' | 'incoming' | 'hurt' | 'rearm'
      | 'no-target' }
  | { type: 'hit' | 'dust'; pos: Vector3 }
  | { type: 'explosion'; pos: Vector3; size: number }
  | { type: 'kill'; kind: EnemyKind }
  | { type: 'pickup'; kind: 'repair' | 'ammo' }
  | { type: 'friendly' | 'shield' | 'unmasked'; ip: string; pos: Vector3 };

export interface Weapons { fire: boolean; missile: boolean; bomb: boolean; rocket?: boolean; flare?: boolean }

/** How forgiving the fight is: damage taken, enemy reload time, lock time, gun aim help, enemy spread. */
const LEVEL: Record<Assist, { hurt: number; reload: number; lock: number; aim: number; spread: number }> = {
  easy: { hurt: 0.22, reload: 2.4, lock: 0.35, aim: 0.22, spread: 0.075 },
  beginner: { hurt: 0.55, reload: 1.5, lock: 0.7, aim: 0.13, spread: 0.045 },
  pro: { hurt: 1, reload: 1, lock: 1.1, aim: 0.05, spread: 0.022 },
};

export const FULL: Loadout = { hp: 100, gun: 500, missiles: 8, bombs: 4 };

export interface Combat {
  enemies: Enemy[]; shots: Shot[]; pickups: Pickup[]; events: CombatEvent[];
  hp: number; gun: number; missiles: number; bombs: number; kills: number;
  gunWait: number; missileWait: number; bombWait: number;
  target: number | null; lock: number;        // lock progress 0..1
  incoming: boolean; seed: number; nextId: number;
  supply: number;             // easy mode: seconds until the next missile and bomb arrive
  maxMissiles: number;        // raised by the upgrade won in the lesson mini-game
  full: Loadout;              // what the chosen plane carries when fresh
  arms: Arms;                 // the workshop upgrades (sim/upgrades.ts)
  rockets: number; flares: number; rocketWait: number; flareWait: number; rocketSide: number;
  iff: Iff | null;            // friend or foe by address; null: no friends in this battle
}

/** full: the plane's load with the upgrades already in (tunedLoad); a: the other upgrade numbers. */
export function createCombat(extraMissiles = 0, full: Loadout = FULL, a: Arms = arms()): Combat {
  const c = {
    enemies: [], shots: [], pickups: [], events: [], hp: full.hp, gun: full.gun, missiles: full.missiles,
    bombs: full.bombs, kills: 0, gunWait: 0, missileWait: 0, bombWait: 0, target: null, lock: 0, incoming: false,
    seed: 1234567, nextId: 1, supply: 0, maxMissiles: full.missiles + extraMissiles + a.missiles, full, arms: a,
    rockets: a.rockets, flares: a.flares, rocketWait: 0, flareWait: 0, rocketSide: 1, iff: null,
  } as Combat;
  c.missiles = c.maxMissiles;
  return c;
}

/** After the plane is lost: a fresh plane, the enemies already beaten stay beaten. */
export function refit(c: Combat): void {
  Object.assign(c, { hp: c.full.hp, gun: c.full.gun, missiles: c.maxMissiles, bombs: c.full.bombs, shots: [], target: null,
    lock: 0, incoming: false, rockets: c.arms.rockets, flares: c.arms.flares });
  for (const e of c.enemies) {
    if (!e.dead && ENEMIES[e.kind].air) {
      e.pos.copy(e.home);
      e.mode = 'patrol';
    }
    e.reload = ENEMIES[e.kind].reload * 2;
  }
}

function random(c: Combat): number {
  c.seed = (Math.imul(c.seed, 1664525) + 1013904223) >>> 0;
  return c.seed / 4294967296;
}

export function spawn(c: Combat, kind: EnemyKind, x: number, y: number, z: number): Enemy {
  const air = ENEMIES[kind].air;
  const pos = new Vector3(x, air ? Math.max(y, heightAt(x, z) + 90) : Math.max(heightAt(x, z), 0), z);
  const e: Enemy = {
    id: c.nextId++, kind, pos, vel: new Vector3(), quat: new Quaternion(), hp: ENEMIES[kind].hp, heading: 0, pitch: 0,
    bank: 0, dead: false, gone: false, since: 0, reload: 1 + random(c), mode: 'patrol', timer: 0, side: 1,
    home: pos.clone(),
  };
  c.enemies.push(e);
  return e;
}

/** The enemies still in the fight (disguised ones too; never the squadron's own relays). */
export const alive = (c: Combat) => c.enemies.filter((e) => !e.dead && !e.friend);

const DISGUISABLE: EnemyKind[] = ['mosquito', 'wasp', 'hornet'];

/** A wave arrives. With identification on, every drone carries an address, some are dressed as relays, and the
 *  squadron's own relays fly near them. */
export function spawnWave(c: Combat, units: [EnemyKind, number, number, number][]): Enemy[] {
  const made = units.map(([kind, x, y, z]) => spawn(c, kind, x, y, z));
  const f = c.iff;
  if (!f || !made.length) return made;
  for (const e of made) e.ip = foeAddress(f.rule, f.foes++);
  const n = disguisedIn(f.rule, f.wave++);
  made.filter((e) => DISGUISABLE.includes(e.kind)).slice(0, n).forEach((e) => {
    e.disguised = true;
    e.reload = 99;
  });
  const air = made.filter((e) => ENEMIES[e.kind].air);
  const group = air.length ? air : made;
  const centre = group.reduce((sum, e) => sum.add(e.pos), new Vector3()).divideScalar(group.length);
  const relays = c.enemies.filter((e) => e.friend);
  relays.forEach((r, i) => {
    // relays far from the new fight come over to it
    if (r.home.distanceTo(centre) > 1500) r.home.set(centre.x + (i % 2 ? 260 : -260), Math.max(centre.y, r.home.y), centre.z + 180 * i);
  });
  for (let i = relays.length; i < f.rule.friends; i++) {
    const r = spawn(c, 'relay', centre.x + (i % 2 ? 300 : -300), centre.y + 30, centre.z + 200 * (i - 0.5));
    r.friend = true;
    r.ip = friendAddress(f.rule, f.friends++);
  }
  return made;
}

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
const _a = new Vector3(), _b = new Vector3(), _c = new Vector3();

/** Squared distance from point p to the segment a-b: fast shots must not tunnel through targets. */
export function segmentDistanceSq(a: Vector3, b: Vector3, p: Vector3): number {
  const ab = _a.subVectors(b, a), len = ab.lengthSq();
  const t = len > 0 ? clamp(_b.subVectors(p, a).dot(ab) / len, 0, 1) : 0;
  return _c.copy(a).addScaledVector(ab, t).distanceToSquared(p);
}

/** Where to aim so that something at `speed` meets a target that keeps its velocity. */
export function lead(from: Vector3, target: Vector3, vel: Vector3, speed: number): Vector3 {
  const t = from.distanceTo(target) / speed;
  return target.clone().addScaledVector(vel, t);
}

function add(c: Combat, kind: ShotKind, pos: Vector3, vel: Vector3, life: number, damage: number,
  target: number | null = null, more: Partial<Shot> = {}): Shot {
  const shot: Shot = { id: c.nextId++, kind, pos: pos.clone(), prev: pos.clone(), vel, life, damage, target, ...more };
  c.shots.push(shot);
  return shot;
}

/** Predicted impact point of a bomb released now (for the aiming mark). */
export function bombImpact(s: FlightState): Vector3 {
  const pos = s.pos.clone(), vel = s.vel.clone(), h = 0.1;
  pos.y -= 2;
  for (let i = 0; i < 250; i++) {
    vel.y -= 14 * h;
    vel.multiplyScalar(1 - 0.04 * h);
    pos.addScaledVector(vel, h);
    const g = Math.max(heightAt(pos.x, pos.z), 0);
    if (pos.y <= g) {
      pos.y = g;
      break;
    }
  }
  return pos;
}

function damageEnemy(c: Combat, e: Enemy, amount: number): void {
  if (e.dead || e.friend) return;
  if (e.disguised) {
    // the disguise drops: a swarm drone after all
    e.disguised = false;
    e.mode = 'attack';
    e.reload = 2;
    if (c.iff) c.iff.found++;
    c.events.push({ type: 'unmasked', ip: e.ip ?? '', pos: e.pos.clone() });
  }
  e.hp -= amount;
  if (e.hp > 0) return;
  e.dead = true;
  e.since = 0;
  c.kills++;
  c.events.push({ type: 'kill', kind: e.kind }, { type: 'explosion', pos: e.pos.clone(), size: ENEMIES[e.kind].radius });
  // fixed rhythm, no luck: every second drone drops something
  if (ENEMIES[e.kind].air && c.kills % 2 === 0) {
    c.pickups.push({ id: c.nextId++, kind: c.kills % 4 === 0 ? 'ammo' : 'repair', pos: e.pos.clone(), life: 40 });
  }
}

function hurt(c: Combat, amount: number, assist: Assist): void {
  c.hp = Math.max(0, c.hp - amount * LEVEL[assist].hurt);
  c.events.push({ type: 'hurt' });
}

/** Aim of the nose: the enemy closest to the centre of the sight. */
function pickTarget(c: Combat, s: FlightState, f: Vector3, easy: boolean): Enemy | null {
  let best: Enemy | null = null, score = Infinity;
  for (const e of c.enemies) {
    if (e.dead) continue;
    const to = _a.subVectors(e.pos, s.pos), d = to.length();
    if (d > c.arms.radar) continue;
    // in easy mode a ground target only has to be ahead: no need to dive the nose at it
    const angle = easy && !ENEMIES[e.kind].air
      ? _b.copy(f).setY(0).angleTo(_c.copy(to).setY(0)) : f.angleTo(to);
    if (angle > 0.42) continue;
    const value = angle + d / 12000 - (e.id === c.target ? 0.08 : 0);
    if (value < score) {
      score = value;
      best = e;
    }
  }
  return best;
}

/** The nearest enemy anywhere in front of the plane. */
function ahead(c: Combat, s: FlightState, f: Vector3): Enemy | null {
  const flat = f.clone().setY(0);
  return alive(c).filter((e) => !e.disguised && s.pos.distanceTo(e.pos) < 2400 && flat.angleTo(_c.subVectors(e.pos, s.pos).setY(0)) < 1.1)
    .sort((a, b) => s.pos.distanceToSquared(a.pos) - s.pos.distanceToSquared(b.pos))[0] ?? null;
}

/** A shot at one of ours does not leave: the weapons wait a moment, and the address explains (once in a while). */
function blocked(c: Combat, e: Enemy): void {
  c.gunWait = c.missileWait = c.rocketWait = 1.2;
  if (!c.iff || c.iff.warned > 0) return;
  c.iff.warned = 2.5;
  c.iff.mistakes++;
  c.events.push({ type: 'friendly', ip: e.ip ?? '', pos: e.pos.clone() });
}

function fireWeapons(c: Combat, s: FlightState, w: Weapons, assist: Assist, dt: number): void {
  const f = forward(s.quat);
  if (c.iff) c.iff.warned -= dt;
  c.gunWait -= dt;
  c.missileWait -= dt;
  c.bombWait -= dt;
  c.rocketWait -= dt;
  c.flareWait -= dt;
  const t = pickTarget(c, s, f, assist === 'easy');
  if (t && t.id === c.target) c.lock = Math.min(1, c.lock + dt / (LEVEL[assist].lock * c.arms.lock));
  else c.lock = t ? 0 : Math.max(0, c.lock - dt * 2);
  c.target = t?.id ?? null;
  if (s.onGround) return;
  // easy mode fires the gun by itself once the sight is on a target, but never decides about a relay: that is the
  // player's to tell from the address
  const auto = assist === 'easy' && !!t && !looksFriendly(t) && s.pos.distanceTo(t.pos) < 750
    && f.angleTo(_a.subVectors(t.pos, s.pos)) < 0.14;
  // one of ours in the sight: the trigger is held back
  const friendAhead = !!t?.friend && s.pos.distanceTo(t.pos) < 1300 && f.angleTo(_a.subVectors(t.pos, s.pos)) < 0.2;
  if ((w.fire || auto) && friendAhead && c.gunWait <= 0) blocked(c, t!);
  else if ((w.fire || auto) && c.gun > 0 && c.gunWait <= 0) {
    c.gunWait = 0.075;
    c.gun--;
    const muzzle = s.pos.clone().addScaledVector(f, 7);
    const aim = f.clone();
    // aim assist: a gentle pull toward the lead point of a target that is already near the sight
    if (t && s.pos.distanceTo(t.pos) < 900) {
      const want = lead(muzzle, t.pos, t.vel, 900).sub(muzzle).normalize();
      const cone = LEVEL[assist].aim;
      if (aim.angleTo(want) < cone) aim.copy(want);
    }
    aim.x += (random(c) - 0.5) * 0.008;
    aim.y += (random(c) - 0.5) * 0.008;
    add(c, 'bullet', muzzle, aim.normalize().multiplyScalar(820 + s.speed), 1.5, c.arms.gunDamage);
    c.events.push({ type: 'gun' });
  }
  // easy mode: the missile always flies at a target, and is never thrown away when there is none ahead
  const helped = assist === 'easy' ? t ?? ahead(c, s, f) : null;
  const sent = helped ?? (c.lock >= 1 && t ? t : null);
  if (w.missile && sent?.friend && c.missileWait <= 0) {
    blocked(c, sent);
    w = { ...w, missile: false };
  }
  if (w.rocket && friendAhead && c.rocketWait <= 0) {
    blocked(c, t!);
    w = { ...w, rocket: false };
  }
  if (w.missile && assist === 'easy' && !helped && c.missileWait <= 0) {
    c.missileWait = 0.8;
    c.events.push({ type: 'no-target' });
  }
  if (w.missile && c.missiles > 0 && c.missileWait <= 0) {
    c.missileWait = 0.8;
    c.missiles--;
    const from = s.pos.clone().addScaledVector(f, 4);
    from.y -= 1.5;
    const aimed = helped ? helped.id : c.lock >= 1 ? c.target : null;
    const at = c.enemies.find((e) => e.id === aimed);
    // a missile sent at something on the ground is a ground missile: its own upgrade, more damage and a wider blast
    const ground = !!at && !ENEMIES[at.kind].air;
    add(c, 'missile', from, f.clone().multiplyScalar(s.speed + 40), 9, ground ? c.arms.groundDamage : 110, aimed,
      ground ? { ground, blast: c.arms.groundBlast } : {});
    c.events.push({ type: 'missile' });
  }
  if (w.rocket && c.rockets > 0 && c.rocketWait <= 0) fireRockets(c, s, f, t, assist);
  if (w.flare && c.flares > 0 && c.flareWait <= 0) dropFlares(c, s);
  if (w.bomb && c.bombs > 0 && c.bombWait <= 0) {
    c.bombWait = 0.6;
    c.bombs--;
    const from = s.pos.clone();
    from.y -= 2;
    add(c, 'bomb', from, s.vel.clone(), 25, c.arms.bombDamage, null, { blast: c.arms.bombBlast });
    c.events.push({ type: 'bomb' });
  }
}

/** Two unguided rockets, left and right of the nose. A target near the sight pulls them a little toward it (more in
 *  easy mode, where a ground target only has to be ahead). */
function fireRockets(c: Combat, s: FlightState, f: Vector3, t: Enemy | null, assist: Assist): void {
  c.rocketWait = 0.45;
  const speed = 430 + s.speed;
  let aim = f.clone();
  if (t && s.pos.distanceTo(t.pos) < 1400) {
    const want = lead(s.pos, t.pos, t.vel, speed).sub(s.pos).normalize();
    const cone = assist === 'easy' ? 0.5 : LEVEL[assist].aim * 1.6;
    if (aim.angleTo(want) < cone) aim = want;
  }
  const right = new Vector3(1, 0, 0).applyQuaternion(s.quat);
  for (let i = 0; i < 2 && c.rockets > 0; i++) {
    c.rockets--;
    c.rocketSide = -c.rocketSide;
    const from = s.pos.clone().addScaledVector(right, 2.2 * c.rocketSide).addScaledVector(f, 3);
    from.y -= 1;
    add(c, 'rocket', from, aim.clone().multiplyScalar(speed), 4, c.arms.rocketDamage, null, { blast: c.arms.rocketBlast });
  }
  c.events.push({ type: 'rocket' });
}

/** Flares: every enemy missile now chasing the plane turns to the flares instead, and is lost when they burn out. */
function dropFlares(c: Combat, s: FlightState): void {
  c.flares--;
  c.flareWait = 1.2;
  const back = forward(s.quat).multiplyScalar(-1);
  const right = new Vector3(1, 0, 0).applyQuaternion(s.quat);
  let first: Shot | null = null;
  for (const side of [-1, 1]) {
    const vel = s.vel.clone().multiplyScalar(0.45).addScaledVector(back, 25).addScaledVector(right, side * 18);
    vel.y -= 6;
    const shot = add(c, 'flare', s.pos.clone().addScaledVector(back, 4), vel, 3.2, 0);
    first ??= shot;
  }
  let fooled = 0;
  for (const m of c.shots) {
    if (m.kind === 'enemy-missile' && m.target === null) {
      m.target = first!.id;
      fooled++;
    }
  }
  c.events.push({ type: 'flare' });
  if (fooled) c.events.push({ type: 'decoyed' });
}

/** Turn a velocity toward a point with a limited turn rate. */
function homing(vel: Vector3, from: Vector3, to: Vector3, turn: number, dt: number): void {
  const speed = vel.length();
  const want = _b.subVectors(to, from).normalize(), dir = _c.copy(vel).normalize();
  const angle = dir.angleTo(want);
  if (angle > 1e-4) dir.lerp(want, Math.min(1, (turn * dt) / angle)).normalize();
  vel.copy(dir).multiplyScalar(speed);
}

function blast(c: Combat, at: Vector3, radius: number, damage: number): void {
  for (const e of c.enemies) {
    if (e.friend) continue;
    const d = e.pos.distanceTo(at) - ENEMIES[e.kind].radius;
    if (d < radius) damageEnemy(c, e, damage * (1 - Math.max(0, d) / radius));
  }
  c.events.push({ type: 'explosion', pos: at.clone(), size: radius * 0.35 });
}

function moveShots(c: Combat, s: FlightState, assist: Assist, dt: number): void {
  c.incoming = false;
  if (c.iff) c.iff.shielded -= dt;
  const keep: Shot[] = [];
  for (const shot of c.shots) {
    shot.life -= dt;
    shot.prev.copy(shot.pos);
    if (shot.kind === 'missile') {
      const target = c.enemies.find((e) => e.id === shot.target && !e.dead);
      const speed = Math.min(360, shot.vel.length() + 240 * dt);
      shot.vel.setLength(speed);
      if (target) homing(shot.vel, shot.pos, lead(shot.pos, target.pos, target.vel, speed), c.arms.missileTurn, dt);
    } else if (shot.kind === 'enemy-missile') {
      const speed = Math.min(175, shot.vel.length() + 80 * dt);
      shot.vel.setLength(speed);
      if (shot.target === null) {
        // slower to turn than a plane: a hard turn shakes it off
        homing(shot.vel, shot.pos, s.pos, shot.life > 2.5 ? (assist === 'easy' ? 0.4 : 0.75) : 0.1, dt);
        c.incoming = true;
      } else {
        // fooled by a flare: it chases the flare, then flies on blind
        const flare = c.shots.find((x) => x.id === shot.target && x.kind === 'flare');
        if (flare) homing(shot.vel, shot.pos, flare.pos, 1.6, dt);
        else shot.target = -1;
        if (flare && shot.pos.distanceTo(flare.pos) < 9) {
          c.events.push({ type: 'explosion', pos: shot.pos.clone(), size: 3 });
          continue;
        }
      }
    } else if (shot.kind === 'flare') {
      shot.vel.y -= 9 * dt;
      shot.vel.multiplyScalar(1 - 0.6 * dt);
    } else if (shot.kind === 'rocket') {
      shot.vel.y -= 4 * dt;
    } else if (shot.kind === 'bomb') {
      shot.vel.y -= 14 * dt;
      shot.vel.multiplyScalar(1 - 0.04 * dt);
    } else if (shot.kind === 'bullet') shot.vel.y -= 5 * dt;
    shot.pos.addScaledVector(shot.vel, dt);

    const ground = Math.max(heightAt(shot.pos.x, shot.pos.z), 0);
    const onSurface = shot.pos.y <= ground;
    if (shot.kind === 'bolt' || shot.kind === 'enemy-missile') {
      const radius = shot.kind === 'bolt' ? 4.5 : 11;
      // a missile fooled by a flare no longer looks for the plane
      const blind = shot.kind === 'enemy-missile' && shot.target !== null;
      if (!s.crashed && !blind && segmentDistanceSq(shot.prev, shot.pos, s.pos) < radius * radius) {
        hurt(c, shot.damage, assist);
        c.events.push({ type: shot.kind === 'bolt' ? 'hit' : 'explosion', pos: s.pos.clone(), size: 4 });
        continue;
      }
    } else if (shot.kind === 'bullet' || shot.kind === 'missile' || shot.kind === 'rocket') {
      const fuse = shot.kind === 'missile' ? 6 : shot.kind === 'rocket' ? 3 : 0.8;
      const hit = c.enemies.find((e) => !e.dead
        && segmentDistanceSq(shot.prev, shot.pos, e.pos) < (ENEMIES[e.kind].radius + fuse) ** 2);
      if (hit?.friend) {
        // a stray round meets a relay's shield: nothing happens to it
        if (c.iff && c.iff.shielded <= 0) {
          c.iff.shielded = 3;
          c.events.push({ type: 'shield', ip: hit.ip ?? '', pos: shot.pos.clone() });
        }
        continue;
      }
      if (hit) {
        if (shot.kind === 'missile') {
          damageEnemy(c, hit, shot.damage);
          if (shot.blast) blast(c, shot.pos, shot.blast, shot.damage * 0.4);
          c.events.push({ type: 'explosion', pos: shot.pos.clone(), size: 7 });
        } else if (shot.kind === 'rocket') {
          damageEnemy(c, hit, shot.damage);
          blast(c, shot.pos, shot.blast ?? 12, shot.damage * 0.5);
        } else {
          damageEnemy(c, hit, shot.damage);
          c.events.push({ type: 'hit', pos: shot.pos.clone() });
        }
        continue;
      }
    }
    if (onSurface) {
      shot.pos.y = ground;
      if (shot.kind === 'bomb') blast(c, shot.pos, shot.blast ?? 55, shot.damage);
      else if (shot.kind === 'missile') blast(c, shot.pos, shot.blast ?? 22, shot.damage * 0.8);
      else if (shot.kind === 'rocket') blast(c, shot.pos, shot.blast ?? 12, shot.damage);
      else if (shot.kind === 'flare') { /* burns out on the ground */ }
      else if (shot.kind === 'enemy-missile') c.events.push({ type: 'explosion', pos: shot.pos.clone(), size: 4 });
      else c.events.push({ type: 'dust', pos: shot.pos.clone() });
      continue;
    }
    if (shot.life > 0) keep.push(shot);
    else if (shot.kind === 'missile' || shot.kind === 'enemy-missile') {
      c.events.push({ type: 'explosion', pos: shot.pos.clone(), size: 3 });
    }
  }
  c.shots = keep;
}

/** The big slow ones circle their post and shoot at whoever comes near. */
function drift(c: Combat, e: Enemy, s: FlightState, assist: Assist, dt: number): void {
  const spec = ENEMIES[e.kind];
  e.timer += dt;
  const radius = spec.radius * 6, a = e.timer * (spec.speed / radius) + e.id;
  const next = _c.set(e.home.x + Math.cos(a) * radius, e.home.y + Math.sin(e.timer * 0.4) * 12, e.home.z + Math.sin(a) * radius);
  e.vel.subVectors(next, e.pos).divideScalar(Math.max(dt, 1e-3));
  if (e.vel.length() > spec.speed) e.vel.setLength(spec.speed);
  e.pos.addScaledVector(e.vel, dt);
  if (Math.hypot(e.vel.x, e.vel.z) > 1) e.heading = Math.atan2(-e.vel.x, -e.vel.z);
  setAngles(e.quat, e.heading, 0, 0);
  e.reload -= dt;
  if (!s.onGround && !s.crashed && e.pos.distanceTo(s.pos) < spec.range && e.reload <= 0) {
    e.reload = spec.reload * LEVEL[assist].reload;
    bolt(c, e.pos, s, assist, e.kind === 'boss' ? 8 : 5);
  }
  if (!s.crashed && e.pos.distanceTo(s.pos) < spec.radius * 0.7) hurt(c, 60 * dt, assist);
}

/** A relay (or a drone dressed as one) circles its post quietly and shoots at nobody. */
function relay(e: Enemy, dt: number): void {
  e.timer += dt;
  const a = e.timer * (55 / 220) + e.id * 1.3;
  const next = _c.set(e.home.x + Math.cos(a) * 220, e.home.y + Math.sin(e.timer * 0.3) * 15, e.home.z + Math.sin(a) * 220);
  e.vel.subVectors(next, e.pos).divideScalar(Math.max(dt, 1e-3));
  if (e.vel.length() > 70) e.vel.setLength(70);
  e.pos.addScaledVector(e.vel, dt);
  e.pos.y = Math.max(e.pos.y, Math.max(heightAt(e.pos.x, e.pos.z), 0) + 60);
  if (Math.hypot(e.vel.x, e.vel.z) > 1) e.heading = Math.atan2(-e.vel.x, -e.vel.z);
  e.bank += (Math.max(-0.5, Math.min(0.5, -0.4)) - e.bank) * Math.min(1, dt * 2);
  setAngles(e.quat, e.heading, 0, e.bank);
}

function flyDrone(c: Combat, e: Enemy, s: FlightState, assist: Assist, dt: number): void {
  const spec = ENEMIES[e.kind];
  const to = _a.subVectors(s.pos, e.pos);
  const d = to.length();
  const hunting = !s.onGround && !s.crashed;
  e.timer -= dt;
  if (e.mode === 'patrol' && hunting && d < 2200) e.mode = 'attack';
  if (e.mode === 'attack' && d < 170) {
    e.mode = 'break';
    e.timer = 6 + random(c) * 3;
    e.side = random(c) < 0.5 ? -1 : 1;
  }
  if (e.mode === 'break' && e.timer <= 0) e.mode = 'attack';
  if (!hunting) e.mode = 'patrol';

  let aim: Vector3;
  if (e.mode === 'attack') aim = lead(e.pos, s.pos, s.vel, 330);
  else if (e.mode === 'break') {
    const away = e.pos.clone().sub(s.pos).setY(0).normalize();
    // fly off in a gentle curve, back toward the patrol height: this is the player's chance to get on its tail
    aim = e.pos.clone().add(new Vector3(away.x - away.z * e.side * 0.35, 0, away.z + away.x * e.side * 0.35)
      .multiplyScalar(400));
    aim.y = e.home.y;
  } else {
    const a = (e.id * 1.7 + e.timer * -0.25) % (Math.PI * 2);
    aim = e.home.clone().add(new Vector3(Math.cos(a) * 320, 0, Math.sin(a) * 320));
  }
  const dir = aim.sub(e.pos);
  let wantedHeading = Math.atan2(-dir.x, -dir.z);
  let wantedPitch = clamp(Math.atan2(dir.y, Math.hypot(dir.x, dir.z)), -0.45, 0.5);
  // keep off the ground
  const ahead = _b.set(-Math.sin(e.heading), 0, -Math.cos(e.heading)).multiplyScalar(spec.speed * 2.5).add(e.pos);
  const floor = Math.max(heightAt(ahead.x, ahead.z), heightAt(e.pos.x, e.pos.z), 0) + 55;
  if (e.pos.y > e.home.y + 260) wantedPitch = Math.min(wantedPitch, -0.12);
  if (e.pos.y < floor) wantedPitch = 0.55;
  const err = wrap(wantedHeading - e.heading);
  e.heading = wrap(e.heading + clamp(err, -spec.turn * dt, spec.turn * dt));
  e.pitch += clamp(wantedPitch - e.pitch, -spec.turn * dt, spec.turn * dt);
  e.bank += (clamp(err * 1.4, -1.1, 1.1) - e.bank) * Math.min(1, dt * 3);
  setAngles(e.quat, e.heading, e.pitch, e.bank);
  const speed = spec.speed * (e.mode === 'attack' && d > 800 ? 1.35 : 1);
  forward(e.quat, e.vel).multiplyScalar(speed);
  e.pos.addScaledVector(e.vel, dt);
  e.pos.y = Math.max(e.pos.y, Math.max(heightAt(e.pos.x, e.pos.z), 0) + 15);

  e.reload -= dt;
  if (hunting && e.mode === 'attack' && d < spec.range && e.reload <= 0) {
    const f = forward(e.quat, _c);
    if (f.angleTo(to) < 0.3) {
      e.reload = spec.reload * LEVEL[assist].reload;
      bolt(c, e.pos, s, assist, e.kind === 'mosquito' ? 4 : 7);
    }
  }
  if (hunting && d < spec.radius + 4) {
    hurt(c, 28, assist);
    damageEnemy(c, e, 999);
  }
}

function bolt(c: Combat, from: Vector3, s: FlightState, assist: Assist, damage: number): void {
  const speed = 330;
  const dir = lead(from, s.pos, s.vel, speed).sub(from).normalize();
  const spread = LEVEL[assist].spread;
  dir.x += (random(c) - 0.5) * spread;
  dir.y += (random(c) - 0.5) * spread;
  dir.z += (random(c) - 0.5) * spread;
  add(c, 'bolt', from.clone().addScaledVector(dir, 8), dir.normalize().multiplyScalar(speed), 3.5, damage);
  c.events.push({ type: 'enemy-fire' });
}

function runGun(c: Combat, e: Enemy, s: FlightState, assist: Assist, dt: number): void {
  const spec = ENEMIES[e.kind];
  const muzzle = e.pos.clone();
  muzzle.y += 4;
  const to = s.pos.clone().sub(muzzle), d = to.length();
  e.reload -= dt;
  if (spec.gun === 'none' || d > spec.range * 1.15 || s.crashed) return;
  const want = Math.atan2(-to.x, -to.z), elevation = clamp(Math.atan2(to.y, Math.hypot(to.x, to.z)), 0, 1.35);
  e.heading = wrap(e.heading + clamp(wrap(want - e.heading), -spec.turn * dt, spec.turn * dt));
  e.pitch += clamp(elevation - e.pitch, -spec.turn * dt, spec.turn * dt);
  const low = s.pos.y - Math.max(0, heightAt(s.pos.x, s.pos.z)) < 25;
  if (s.onGround || low || d > spec.range || e.reload > 0 || Math.abs(wrap(want - e.heading)) > 0.25) return;
  e.reload = spec.reload * LEVEL[assist].reload;
  if (spec.gun === 'missile') {
    const dir = to.clone().normalize().add(new Vector3(0, 0.5, 0)).normalize();
    add(c, 'enemy-missile', muzzle, dir.multiplyScalar(70), 11, 30);
    c.events.push({ type: 'incoming' });
  } else bolt(c, muzzle, s, assist, 5);
}

export function stepCombat(c: Combat, s: FlightState, w: Weapons, assist: Assist, dt: number): void {
  // easy mode never leaves a beginner without weapons
  if (assist === 'easy' && (c.supply += dt) >= 12) {
    c.supply = 0;
    c.missiles = Math.min(c.maxMissiles, c.missiles + 1);
    c.bombs = Math.min(c.full.bombs, c.bombs + 1);
    c.rockets = Math.min(c.arms.rockets, c.rockets + 2);
  }
  fireWeapons(c, s, w, assist, dt);
  for (const e of c.enemies) {
    if (e.dead) {
      e.since += dt;
      if (ENEMIES[e.kind].air && !e.gone) {
        // the wreck falls and breaks on the ground
        e.vel.y -= 22 * dt;
        e.pos.addScaledVector(e.vel, dt);
        e.bank += dt * 4;
        setAngles(e.quat, e.heading, Math.max(-1.2, e.pitch - e.since), e.bank);
        const g = Math.max(heightAt(e.pos.x, e.pos.z), 0);
        if (e.pos.y <= g || e.since > 9) {
          e.gone = true;
          c.events.push({ type: 'explosion', pos: e.pos.clone().setY(Math.max(e.pos.y, g)), size: 4 });
        }
      }
    } else if (looksFriendly(e)) relay(e, dt);
    else if (ENEMIES[e.kind].drift) drift(c, e, s, assist, dt);
    else if (ENEMIES[e.kind].air) flyDrone(c, e, s, assist, dt);
    else runGun(c, e, s, assist, dt);
  }
  moveShots(c, s, assist, dt);
  c.pickups = c.pickups.filter((p) => {
    p.life -= dt;
    p.pos.y = Math.max(p.pos.y - 6 * dt, Math.max(heightAt(p.pos.x, p.pos.z), 0) + 40);
    if (s.pos.distanceTo(p.pos) < 32) {
      if (p.kind === 'repair') c.hp = Math.min(c.full.hp, c.hp + 35);
      else {
        c.gun = c.full.gun;
        c.missiles = Math.min(c.maxMissiles, c.missiles + 3);
        c.bombs = Math.min(c.full.bombs, c.bombs + 2);
        c.rockets = Math.min(c.arms.rockets, c.rockets + 4);
        c.flares = Math.min(c.arms.flares, c.flares + 1);
      }
      c.events.push({ type: 'pickup', kind: p.kind });
      return false;
    }
    return p.life > 0;
  });
  // stopped on the runway: the ground crew rearms and repairs
  if (s.onGround && s.speed < 2 && onRunway(s.pos.x, s.pos.z)
    && (c.hp < c.full.hp || c.gun < c.full.gun || c.missiles < c.maxMissiles || c.bombs < c.full.bombs
      || c.rockets < c.arms.rockets || c.flares < c.arms.flares)) {
    Object.assign(c, { hp: c.full.hp, gun: c.full.gun, missiles: c.maxMissiles, bombs: c.full.bombs, rockets: c.arms.rockets,
      flares: c.arms.flares });
    c.events.push({ type: 'rearm' });
  }
  if (c.hp <= 0 && !s.crashed) s.crashed = 'shot';
}
