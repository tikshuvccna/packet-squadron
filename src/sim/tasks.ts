/** The flight missions of the open world, as pure logic: ring courses (with a clock for stunts), battles, escorting
 *  a transport plane, dropping supply crates, photo flights and low flights under radar cover.
 *  Every one can be finished in easy mode by steering left and right toward the marker: nothing fails for good,
 *  a mistake only sends the player back a little. Shapes and words come from story.ts. */
import { Quaternion, Vector3 } from 'three';
import { alive, looksFriendly, segmentDistanceSq, spawnWave, type Combat } from './combat';
import { angles, forward, setAngles, type Assist, type Controls, type FlightState, type PlaneParams } from './flight';
import { createMission, wavesFor, type Ring } from './mission';
import type { Wave } from './regions';
import { medalFor, type Medal } from './rewards';
import { STORY, type P3, type TaskSpec } from './story';
import { CARRIER, deckAt, groundAt, heightAt, obstacleTop } from './terrain';

export type TaskType = 'course' | 'waves' | 'escort' | 'drop' | 'photo' | 'low' | 'carrier';

export interface TaskEvent {
  type: 'ring' | 'photo' | 'turn' | 'drop' | 'hit' | 'miss' | 'caught' | 'high' | 'wave' | 'wait' | 'hold' | 'go' | 'half' | 'done';
  text: string;
}

interface Base { id: string; time: number; done: boolean; events: TaskEvent[]; assist: Assist; halfSaid: boolean }
export interface CourseTask extends Base {
  type: 'course'; rings: Ring[]; labels: string[]; next: number; timed: boolean;
  clock: number | null;           // seconds since the first ring (stunt courses)
  par: number; medal: Medal | null;
}
export interface WavesTask extends Base { type: 'waves'; waves: Wave[]; wave: number }
export interface Cargo { pos: Vector3; quat: Quaternion; heading: number; speed: number }
export interface EscortTask extends Base {
  type: 'escort'; path: Vector3[]; leg: number; cargo: Cargo; shield: number; state: 'fly' | 'wait' | 'hold';
  waves: { at: number; title: string; units: Wave['units'] }[]; sent: number;
}
export interface Target { pos: Vector3; name: string; hit: boolean }
export interface DropTask extends Base {
  type: 'drop'; targets: Target[]; crate: { pos: Vector3; vel: Vector3 } | null; radius: number; crates: number;
}
export interface Shot { pos: Vector3; normal: Vector3; taken: boolean; inside: boolean }
export interface PhotoTask extends Base { type: 'photo'; subject: Vector3; shots: Shot[]; radius: number }
export interface LowTask extends Base { type: 'low'; path: Ring[]; next: number; ceiling: number; alarm: number; high: boolean }
/** approach: through the guiding rings down to the deck; deck: the wire stops the plane; ready: moved to the catapult,
 *  waiting for full power; launch: the catapult throws the plane off the bow; climb: away from the sea. */
export interface CarrierTask extends Base {
  type: 'carrier'; rings: Ring[]; next: number; phase: 'approach' | 'deck' | 'ready' | 'launch' | 'climb'; wait: number;
  tries: number;                  // go-arounds so far
}

export type Task = CourseTask | WavesTask | EscortTask | DropTask | PhotoTask | LowTask | CarrierTask;

/** The carrier's landing line, and where the wheels should touch (between the wires). */
export const LANE_X = CARRIER.x + CARRIER.lane, TOUCHDOWN_Z = CARRIER.z + 105;
const BOW_Z = CARRIER.z - CARRIER.hd, STERN_Z = CARRIER.z + CARRIER.hd;
const ARREST = 24, CATAPULT = 30;

export const surface = (x: number, z: number) => Math.max(heightAt(x, z), 0);

/** A story point: metres above the ground (or the sea), and always well above any building there. */
export function place([x, agl, z]: P3): Vector3 {
  return new Vector3(x, Math.max(surface(x, z) + agl, obstacleTop(x, z, 30) + 45), z);
}

/** Rings that face along the way they are flown. */
function ringsAlong(points: Vector3[], radius: number, labels: string[] = []): Ring[] {
  return points.map((pos, i) => {
    const prev = points[i - 1] ?? pos.clone().multiplyScalar(2).sub(points[i + 1] ?? pos.clone().add(new Vector3(0, 0, 1)));
    const next = points[i + 1] ?? pos.clone().multiplyScalar(2).sub(prev);
    const normal = next.clone().sub(prev).setY(0).normalize();
    return { pos, normal, radius, label: labels[i] ?? '' };
  });
}

const length = (points: Vector3[]) => points.reduce((sum, p, i) => sum + (i ? p.distanceTo(points[i - 1]!) : 0), 0);
const easyOr = (assist: Assist, easy: number, other: number) => (assist === 'easy' ? easy : other);

export const DROP_RADIUS: Record<Assist, number> = { easy: 80, beginner: 55, pro: 40 };
const RADAR: Record<Assist, number> = { easy: 1 / 7, beginner: 1 / 5, pro: 1 / 3.5 };
const JAM: Record<Assist, number> = { easy: 2, beginner: 3.5, pro: 5 };
export const CARGO_SPEED = 44;

export function createTask(id: string, assist: Assist): Task {
  const spec: TaskSpec | undefined = STORY[id]?.task;
  if (!spec) throw new Error(`no flight mission for ${id}`);
  const base: Base = { id, time: 0, done: false, events: [], assist, halfSaid: false };
  const ring = easyOr(assist, 55, 34);
  switch (spec.type) {
    case 'route':
    case 'course': {
      // the sightseeing route ends with the final approach to the runway: in the open world it ends before that
      const rings = spec.type === 'route' ? createMission('school', ring).rings.slice(0, -1)
        : ringsAlong(spec.rings.map(place), ring, spec.labels);
      const timed = spec.type === 'course' && !!spec.timed;
      return { ...base, type: 'course', rings, labels: rings.map((r) => r.label), next: 0, timed, clock: null,
        par: Math.round(length(rings.map((r) => r.pos)) / 68 + 3), medal: null };
    }
    case 'waves':
      return { ...base, type: 'waves', waves: spec.waves ?? wavesFor(spec.from ?? 'raid'), wave: 0 };
    case 'escort': {
      const path = spec.path.map(place);
      const quat = new Quaternion(), heading = headingTo(path[0]!, path[1]!);
      setAngles(quat, heading, 0, 0);
      return { ...base, type: 'escort', path, leg: 1, cargo: { pos: path[0]!.clone(), quat, heading, speed: CARGO_SPEED },
        shield: 100, state: 'fly', waves: spec.waves, sent: 0 };
    }
    case 'drop':
      return { ...base, type: 'drop', crate: null, radius: DROP_RADIUS[assist], crates: 0,
        targets: spec.targets.map(([x, z, name]) => ({ pos: new Vector3(x, surface(x, z), z), name, hit: false })) };
    case 'photo': {
      const [sx, sz, top] = spec.subject;
      const subject = new Vector3(sx, surface(sx, sz) + top * 0.6, sz);
      return { ...base, type: 'photo', subject, radius: easyOr(assist, 160, 110),
        shots: spec.shots.map(place).map((pos) => ({ pos, normal: subject.clone().sub(pos).setY(0).normalize(), taken: false,
          inside: false })) };
    }
    case 'low':
      return { ...base, type: 'low', path: ringsAlong(spec.path.map(place), easyOr(assist, 90, 70)), next: 0,
        ceiling: spec.ceiling, alarm: 0, high: false };
    case 'carrier': {
      // a glide of about four degrees down to the stern, from far behind it
      const labels = ['מצטרפים לקו', 'יורדים', 'גלגלים למטה', 'מעל הירכתיים'];
      const rings = ([[1700, 130], [1100, 88], [650, 55], [300, 28]] as const).map(([behind, up], i) => ({
        pos: new Vector3(LANE_X, CARRIER.top + up, STERN_Z + behind), normal: new Vector3(0, 0, -1), radius: easyOr(assist, 55, 40),
        label: labels[i]! }));
      return { ...base, type: 'carrier', rings, next: 0, phase: 'approach', wait: 0, tries: 0 };
    }
  }
}

const headingTo = (from: Vector3, to: Vector3) => Math.atan2(-(to.x - from.x), -(to.z - from.z));
const through = (prev: Vector3, now: Vector3, at: Vector3, radius: number) => segmentDistanceSq(prev, now, at) < radius * radius;

/** The combat a mission needs: battles and escorts. */
export const needsCombat = (t: Task) => t.type === 'waves' || t.type === 'escort';

/** How many parts of the mission are done, and of how many. */
export function count(t: Task): [number, number] {
  switch (t.type) {
    case 'course': return [t.next, t.rings.length];
    case 'waves': return [Math.max(0, t.wave - 1), t.waves.length];
    case 'escort': return [t.leg - 1, t.path.length - 1];
    case 'drop': return [t.targets.filter((x) => x.hit).length, t.targets.length];
    case 'photo': return [t.shots.filter((x) => x.taken).length, t.shots.length];
    case 'low': return [t.next, t.path.length];
    case 'carrier': return [t.phase === 'approach' ? t.next : t.phase === 'climb' ? t.rings.length + 2 : t.rings.length + 1,
      t.rings.length + 2];
  }
}

function say(t: Task, type: TaskEvent['type'], text: string): void {
  t.events.push({ type, text });
}

function finish(t: Task, text: string): void {
  t.done = true;
  say(t, 'done', text);
}

/** One step of the mission. prev: where the plane was before this step. drop: the crate key was pressed. */
export function stepTask(t: Task, s: FlightState, prev: Vector3, dt: number, drop: boolean, combat: Combat | null): void {
  if (t.done) return;
  t.time += dt;
  switch (t.type) {
    case 'course': course(t, s, prev, dt); break;
    case 'waves': waves(t, combat); break;
    case 'escort': escort(t, s, dt, combat); break;
    case 'drop': crates(t, s, dt, drop); break;
    case 'photo': photo(t, s); break;
    case 'low': low(t, s, prev, dt); break;
    case 'carrier': carrier(t, s, prev, dt); break;
  }
  const [n, of] = count(t);
  if (!t.done && !t.halfSaid && of > 2 && n * 2 >= of) {
    t.halfSaid = true;
    say(t, 'half', '');
  }
}

function course(t: CourseTask, s: FlightState, prev: Vector3, dt: number): void {
  if (t.clock !== null) t.clock += dt;
  const ring = t.rings[t.next];
  if (!ring || !through(prev, s.pos, ring.pos, ring.radius)) return;
  t.next++;
  if (t.timed && t.clock === null) t.clock = 0;
  if (t.next < t.rings.length) {
    say(t, 'ring', `${t.next} מתוך ${t.rings.length}`);
    return;
  }
  if (t.timed) t.medal = medalFor(t.clock!, t.par);
  finish(t, t.timed ? `זמן: ${clockText(t.clock!)}` : 'עברתם בכל הטבעות!');
}

export const clockText = (seconds: number) => `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, '0')}`;

function waves(t: WavesTask, combat: Combat | null): void {
  if (!combat || alive(combat).length > 0) return;
  const wave = t.waves[t.wave];
  if (!wave) {
    finish(t, 'השמיים נקיים!');
    return;
  }
  t.wave++;
  spawnWave(combat, wave.units);
  say(t, 'wave', wave.title);
}

/** Drones near the transport plane jam it; with no shield left it stops and waits until the sky around it is clear. */
function escort(t: EscortTask, s: FlightState, dt: number, combat: Combat | null): void {
  const cargo = t.cargo;
  const near = (radius: number) => (combat ? alive(combat).filter((e) => e.pos.distanceTo(cargo.pos) < radius) : []);
  while (combat && t.sent < t.waves.length && t.leg > t.waves[t.sent]!.at) {
    const wave = t.waves[t.sent++]!;
    spawnWave(combat, wave.units);
    say(t, 'wave', wave.title);
  }
  t.shield = Math.max(0, t.shield - near(550).length * JAM[t.assist] * dt);
  const far = s.pos.distanceTo(cargo.pos) > 1500;
  const state: EscortTask['state'] = far ? 'wait' : t.shield <= 0 || (t.state === 'hold' && near(1200).length) ? 'hold' : 'fly';
  if (t.state === 'hold' && state === 'fly') {
    t.shield = Math.max(t.shield, 40);
    say(t, 'go', 'השמיים נקיים. התובלה ממשיכה');
  }
  if (state === 'hold' && t.state !== 'hold') say(t, 'hold', 'התובלה עוצרת! נטרלו את הרחפנים סביבה');
  if (state === 'wait' && t.state !== 'wait') say(t, 'wait', 'התובלה מחכה לכם');
  t.state = state;
  if (state !== 'fly') return;
  const goal = t.path[t.leg]!;
  const to = goal.clone().sub(cargo.pos), d = to.length(), stepLength = cargo.speed * dt;
  if (d <= stepLength + 1) {
    cargo.pos.copy(goal);
    t.leg++;
    if (t.leg >= t.path.length) {
      finish(t, 'התובלה הגיעה!');
      return;
    }
    say(t, 'ring', `${t.leg - 1} מתוך ${t.path.length - 1}`);
  } else cargo.pos.addScaledVector(to, stepLength / d);
  const want = headingTo(cargo.pos, t.path[t.leg] ?? goal);
  const turn = Math.atan2(Math.sin(want - cargo.heading), Math.cos(want - cargo.heading));
  cargo.heading += Math.max(-0.3 * dt, Math.min(0.3 * dt, turn));
  setAngles(cargo.quat, cargo.heading, 0, Math.max(-0.35, Math.min(0.35, -turn * 0.8)));
}

/** The crate falls like a bomb (the same formula as the bomb sight, so the mark tells where it lands). */
function crates(t: DropTask, s: FlightState, dt: number, drop: boolean): void {
  if (drop && !t.crate && !s.onGround) {
    const pos = s.pos.clone();
    pos.y -= 2;
    t.crate = { pos, vel: s.vel.clone() };
    t.crates++;
    say(t, 'drop', 'ארגז בדרך למטה');
  }
  const c = t.crate;
  if (!c) return;
  c.vel.y -= 14 * dt;
  c.vel.multiplyScalar(1 - 0.04 * dt);
  c.pos.addScaledVector(c.vel, dt);
  const g = surface(c.pos.x, c.pos.z);
  if (c.pos.y > g) return;
  c.pos.y = g;
  t.crate = null;
  const flat = (p: Vector3) => Math.hypot(p.x - c.pos.x, p.z - c.pos.z);
  const open = t.targets.filter((x) => !x.hit).sort((a, b) => flat(a.pos) - flat(b.pos));
  const nearest = open[0];
  if (nearest && flat(nearest.pos) <= t.radius) {
    nearest.hit = true;
    if (t.targets.every((x) => x.hit)) finish(t, 'כל הארגזים הגיעו!');
    else say(t, 'hit', `בול! ${nearest.name} קיבלה ציוד`);
  } else if (nearest) say(t, 'miss', `החטאה של ${Math.round(flat(nearest.pos))} מ׳. עוד ארגז מוכן`);
}

function photo(t: PhotoTask, s: FlightState): void {
  for (const shot of t.shots) {
    if (shot.taken) continue;
    const inside = s.pos.distanceTo(shot.pos) < t.radius;
    // in easy mode every pass counts; otherwise the place must be somewhere in front while inside the frame
    const facing = t.assist === 'easy' || forward(s.quat).angleTo(t.subject.clone().sub(s.pos)) < 1.3;
    if (inside && facing) {
      shot.taken = true;
      const n = t.shots.filter((x) => x.taken).length;
      if (n === t.shots.length) finish(t, 'כל הצילומים מוכנים!');
      else say(t, 'photo', `צילום ${n} מתוך ${t.shots.length}`);
    } else if (!inside && shot.inside) say(t, 'turn', 'הפנו את האף אל האתר וטוסו שוב במסגרת');
    shot.inside = inside;
  }
}

function low(t: LowTask, s: FlightState, prev: Vector3, dt: number): void {
  const gate = t.path[t.next];
  if (gate && through(prev, s.pos, gate.pos, gate.radius)) {
    t.next++;
    if (t.next >= t.path.length) {
      finish(t, 'עברתם מתחת למכ״ם!');
      return;
    }
    say(t, 'ring', `${t.next} מתוך ${t.path.length}`);
  }
  // the radar listens from the first checkpoint on
  if (t.next < 1) return;
  const high = s.pos.y - surface(s.pos.x, s.pos.z) > t.ceiling;
  if (high && !t.high) say(t, 'high', `גבוה מדי! רדו מתחת ל-${t.ceiling} מ׳`);
  t.high = high;
  t.alarm = high ? t.alarm + dt * RADAR[t.assist] : Math.max(0, t.alarm - dt * 0.25);
  if (t.alarm >= 1) {
    t.alarm = 0;
    t.next = Math.max(1, t.next - 1);
    say(t, 'caught', 'המכ״ם גילה אתכם! חוזרים לנקודה הקודמת');
  }
}

function goAround(t: CarrierTask, text: string): void {
  t.phase = 'approach';
  t.next = 0;
  t.wait = 0;
  t.tries++;
  say(t, 'miss', text);
}

/** The carrier: rings flown along their direction, a touchdown anywhere on the deck caught by the wire, then the
 *  catapult. A miss never fails: the approach simply starts again. */
function carrier(t: CarrierTask, s: FlightState, prev: Vector3, dt: number): void {
  t.wait += dt;
  const set = (phase: CarrierTask['phase']) => {
    t.phase = phase;
    t.wait = 0;
  };
  const onDeck = s.onGround && !!deckAt(s.pos.x, s.pos.z);
  switch (t.phase) {
    case 'approach': {
      const ring = t.rings[t.next];
      // a ring counts only when flown the way it faces (toward the bow)
      if (ring && s.vel.dot(ring.normal) > 0 && through(prev, s.pos, ring.pos, ring.radius)) {
        t.next++;
        say(t, 'ring', t.next < t.rings.length ? `${t.next} מתוך ${t.rings.length}` : 'עכשיו נוחתים על הסיפון');
      }
      if (onDeck) {
        set('deck');
        say(t, 'hit', 'נגיעה! הכבל תופס את המטוס');
        return;
      }
      if (t.next < t.rings.length || s.onGround) return;
      if (s.pos.z < BOW_Z - 40) goAround(t, 'עברתם מעל הסיפון. מסתובבים ומנסים שוב');
      else if (s.pos.z < STERN_Z + 120 && Math.abs(s.pos.x - LANE_X) > CARRIER.hw - 6) goAround(t, 'רחוק מהקו. מסתובבים ומנסים שוב');
      return;
    }
    case 'deck':
      if (!s.onGround) {
        // bounced off: still on the way, the bow decides
        if (s.pos.z < BOW_Z - 40) goAround(t, 'המטוס קפץ מהסיפון. מסתובבים ומנסים שוב');
        return;
      }
      s.speed = Math.max(0, s.speed - ARREST * dt);
      if (s.speed < 0.5) {
        set('ready');
        say(t, 'go', 'עצרתם על הסיפון! עוברים למעוט');
      }
      return;
    case 'ready': {
      // held by the catapult until full power
      s.speed = 0;
      s.vel.set(0, 0, 0);
      if (t.wait < 1.5) return;
      const lift = s.pos.y - groundAt(s.pos.x, s.pos.z);
      s.pos.set(CARRIER.x + CARRIER.catapult.x, CARRIER.top + lift, CARRIER.z + CARRIER.catapult.z);
      setAngles(s.quat, 0, 0, 0);
      if (s.throttle > 0.85) {
        set('launch');
        say(t, 'go', 'שיגור!');
      }
      return;
    }
    case 'launch': {
      if (!s.onGround) {
        set('climb');
        return;
      }
      const a = angles(s.quat);
      s.speed += CATAPULT * dt;
      setAngles(s.quat, 0, a.pitch, 0);
      // off the bow at flying speed: the plane flies
      if (s.pos.z < BOW_Z + 4) {
        s.onGround = false;
        s.pos.y += 0.5;
        setAngles(s.quat, 0, Math.max(a.pitch, 0.1), 0);
        set('climb');
      }
      return;
    }
    case 'climb':
      if (s.pos.y - Math.max(0, heightAt(s.pos.x, s.pos.z)) > 110 || t.wait > 12) finish(t, 'נחיתה ושיגור מנושאת המטוסים!');
  }
}

/** Where the plane goes on: a point before the ring along its axis, so the ring is crossed straight. */
const lineUp = (ring: Ring, from: Vector3) =>
  ring.pos.clone().addScaledVector(ring.normal, -Math.min(350, Math.max(0, (from.distanceTo(ring.pos) - 150) * 0.35)));

/** The carrier's approach and launch flown by the game (easy mode, and the test pilot when `player` is null). The
 *  player's left and right still move the plane sideways, so a landing can be missed, which only means going round
 *  again. In easy mode the player brings the plane to the first ring. */
export function taskPilot(t: Task, s: FlightState, p: PlaneParams, player: Controls | null): Controls | null {
  if (t.type !== 'carrier' || t.done) return null;
  if (player && (t.assist !== 'easy' || (t.phase === 'approach' && t.next < 1))) return null;
  const c: Controls = { pitch: 0, roll: 0, yaw: 0, throttle: 1, brake: false, gearDown: true };
  if (s.onGround) {
    if (t.phase === 'deck' || (t.phase === 'ready' && t.wait < 1.5)) return { ...c, throttle: 0, brake: true };
    c.pitch = t.phase === 'launch' && s.speed > p.rotate * 1.1 ? 0.8 : 0;
    return c;
  }
  const a = angles(s.quat);
  let target: Vector3, speed = p.stall * 1.3 + 2;
  if (t.phase === 'launch' || t.phase === 'climb') {
    c.gearDown = false;
    target = s.pos.clone().addScaledVector(forward(s.quat).setY(0).normalize(), 600).setY(s.pos.y + 90);
    speed = p.stall * 2;
  } else if (t.next < t.rings.length) {
    target = lineUp(t.rings[t.next]!, s.pos);
    c.gearDown = t.next >= 1;
    if (t.next === 0) speed += 12;
  } else {
    // down the glide line to the wires, aiming a little below the deck past the touchdown point so the wheels touch
    const aimZ = s.pos.z - 220;
    target = new Vector3(LANE_X, CARRIER.top + p.gearHeight + (aimZ - TOUCHDOWN_Z) * 0.075, aimZ);
  }
  const dx = target.x - s.pos.x, dz = target.z - s.pos.z;
  const turn = Math.atan2(-dx, -dz) - a.heading;
  const err = Math.atan2(Math.sin(turn), Math.cos(turn));
  c.roll = Math.max(-1, Math.min(1, -err * 2.2 + (player?.roll ?? 0) * 0.9));
  const want = Math.atan2(target.y - s.pos.y, Math.max(120, Math.hypot(dx, dz)));
  c.pitch = Math.max(-1, Math.min(1, want / (want > 0 ? 0.6 : 0.55)));
  c.throttle = Math.max(0, Math.min(1, 0.45 + (speed - s.speed) * 0.06));
  return c;
}

/** After a crash during the carrier mission the plane comes back in the air behind the first ring. */
export function taskRestart(t: Task): [Vector3, Vector3] | null {
  if (t.type !== 'carrier') return null;
  const ring = t.rings[0]!;
  return [ring.pos.clone().add(new Vector3(0, 40, 900)), ring.pos.clone()];
}

/** Never dive at a target on the ground: look at it from above. */
const above = (p: Vector3) => p.clone().setY(Math.max(p.y, surface(p.x, p.z) + 200));

function nearestEnemy(combat: Combat | null, from: Vector3, within = Infinity) {
  if (!combat) return undefined;
  // a drone dressed as a relay is not given away: when only such ones are left, the nearest relay-looking one is shown,
  // ours or not
  let list = alive(combat).filter((e) => !e.disguised && e.pos.distanceTo(from) < within);
  if (!list.length && alive(combat).length) list = combat.enemies.filter((e) => !e.dead && looksFriendly(e) && e.pos.distanceTo(from) < within);
  return list.find((e) => e.id === combat.target) ?? list.sort((a, b) => from.distanceToSquared(a.pos) - from.distanceToSquared(b.pos))[0];
}

/** Where the nose drifts in easy mode while the player does not steer. */
export function taskAim(t: Task, from: Vector3, combat: Combat | null): Vector3 | undefined {
  switch (t.type) {
    case 'course': return t.rings[t.next]?.pos;
    case 'low': return t.path[t.next]?.pos;
    case 'waves': {
      const e = nearestEnemy(combat, from);
      return e ? above(e.pos) : undefined;
    }
    case 'escort': {
      const e = nearestEnemy(combat, t.cargo.pos, 1500);
      if (e) return above(e.pos);
      // a little behind and above the transport
      return t.cargo.pos.clone().addScaledVector(forward(t.cargo.quat), -140).add(new Vector3(0, 35, 0));
    }
    case 'drop': {
      const next = t.targets.find((x) => !x.hit);
      return next ? next.pos.clone().setY(next.pos.y + 110) : undefined;
    }
    case 'photo': {
      const open = t.shots.filter((x) => !x.taken).sort((a, b) => from.distanceToSquared(a.pos) - from.distanceToSquared(b.pos));
      return open[0]?.pos;
    }
    case 'carrier':
      if (t.phase !== 'approach') return undefined;
      return t.next < t.rings.length ? lineUp(t.rings[t.next]!, from) : new Vector3(LANE_X, CARRIER.top + 2, TOUCHDOWN_Z);
  }
}

/** What the marker on the screen points at. */
export function taskMarker(t: Task, from: Vector3, combat: Combat | null): Vector3 | null {
  if (t.done) return null;
  if (t.type === 'waves') return nearestEnemy(combat, from)?.pos ?? null;
  if (t.type === 'escort') return nearestEnemy(combat, t.cargo.pos, 1500)?.pos ?? t.cargo.pos;
  if (t.type === 'drop') return t.targets.find((x) => !x.hit)?.pos ?? null;
  if (t.type === 'carrier') return t.phase !== 'approach' ? null : t.rings[t.next]?.pos ?? new Vector3(LANE_X, CARRIER.top + 2, TOUCHDOWN_Z);
  return taskAim(t, from, combat) ?? null;
}

/** The line under the title while the mission runs. */
export function taskText(t: Task, touch: boolean, combat: Combat | null): string {
  const [n, of] = count(t);
  switch (t.type) {
    case 'course': {
      const label = t.labels[t.next];
      const clock = t.timed ? ` · ${clockText(t.clock ?? 0)}` : '';
      return `טבעת ${Math.min(n + 1, of)} מתוך ${of}${label ? `: ${label}` : ''}${clock}`;
    }
    case 'waves': {
      const wave = t.waves[t.wave - 1];
      if (combat && alive(combat).length && alive(combat).every((e) => e.disguised)) {
        return `נשארו מתחזים בין הממסרים (${alive(combat).length}). קראו את הכתובת לפני שיורים`;
      }
      return wave && combat ? `${wave.title} (נשארו ${alive(combat).length}). ${wave.hint}` : 'מטרות בדרך…';
    }
    case 'escort': {
      const shield = `מגן התובלה ${Math.round(t.shield)}%`;
      if (t.state === 'wait') return `${shield} · התובלה מחכה: חזרו אליה`;
      if (t.state === 'hold') return `${shield} · נטרלו את הרחפנים סביב התובלה`;
      return `${shield} · הישארו לידה`;
    }
    case 'drop': {
      const next = t.targets.find((x) => !x.hit);
      const key = touch ? 'לחצו "ארגז"' : 'לחצו B';
      return `ארגז ${Math.min(n + 1, of)} מתוך ${of}: ${next?.name ?? ''}. ${key} כשה-✕ על העיגול הירוק`;
    }
    case 'photo': return `צילום ${Math.min(n + 1, of)} מתוך ${of}: טוסו דרך המסגרת הלבנה`;
    case 'low': {
      const radar = t.next >= 1 ? ` · גילוי ${Math.round(t.alarm * 100)}%` : '';
      return `נקודה ${Math.min(n + 1, of)} מתוך ${of} · מתחת ל-${t.ceiling} מ׳${radar}`;
    }
    case 'carrier': {
      const easy = t.assist === 'easy';
      switch (t.phase) {
        case 'approach':
          if (t.next < t.rings.length) {
            const how = easy ? (t.next >= 1 ? ' · הנחיתה אוטומטית' : '') : touch ? ' · "גלגלים" ולאט' : ' · גלגלים (G) ולאט';
            return `טבעת ${t.next + 1} מתוך ${t.rings.length}: ${t.rings[t.next]!.label}${how}`;
          }
          return easy ? 'נוחתים על הסיפון…' : 'נחתו על הסימון הירוק בסיפון';
        case 'deck': return 'הכבל עוצר את המטוס';
        case 'ready':
          if (t.wait < 1.5 || easy) return 'עוברים למעוט. תיכף שיגור';
          return touch ? 'הרימו את המצערת עד הסוף לשיגור' : 'מצערת מלאה (W) לשיגור';
        case 'launch': return easy ? 'שיגור!' : touch ? 'שיגור! דחפו את הג׳ויסטיק למעלה' : 'שיגור! משכו למעלה (חץ למעלה)';
        case 'climb': return 'עולים לגובה';
      }
    }
  }
}

/** For the test pilot (?auto): the next point as a ring to cross along its axis, and the enemies worth chasing. */
export function autoRoute(t: Task, from: Vector3, combat: Combat | null): { ring: Ring; foes: Combat | null } {
  const aim = taskAim(t, from, combat) ?? from.clone().add(new Vector3(0, 0, -500));
  let ring: Ring = { pos: aim, normal: aim.clone().sub(from).setY(0).normalize(), radius: 30, label: '' };
  if (t.type === 'course' && t.rings[t.next]) ring = t.rings[t.next]!;
  if (t.type === 'low' && t.path[t.next]) ring = t.path[t.next]!;
  if (t.type === 'photo') {
    const shot = t.shots.find((x) => x.pos.equals(aim));
    if (shot) ring = { pos: shot.pos, normal: shot.normal, radius: 30, label: '' };
  }
  let foes = combat && alive(combat).length ? combat : null;
  if (foes && t.type === 'escort') {
    const enemies = foes.enemies.filter((e) => !e.dead && e.pos.distanceTo(t.cargo.pos) < 1500);
    foes = enemies.length ? { ...foes, enemies } : null;
  }
  return { ring, foes };
}

/** A plane lost during the mission: a stunt starts again, the rest keeps what was done. */
export function taskCrashed(t: Task): void {
  if (t.type === 'carrier') {
    t.phase = 'approach';
    t.next = 0;
    t.wait = 0;
  }
  if (t.type === 'course' && t.timed) {
    t.next = 0;
    t.clock = null;
  }
  if (t.type === 'low') t.alarm = 0;
  if (t.type === 'drop') t.crate = null;
}

/** For the test pilot and the easy prompt: would a crate let go now land on the next target? */
export function dropReady(t: Task, impact: Vector3): boolean {
  if (t.type !== 'drop' || t.crate) return false;
  const next = t.targets.find((x) => !x.hit);
  return !!next && Math.hypot(impact.x - next.pos.x, impact.z - next.pos.z) < t.radius * 0.8;
}
