import { Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { STEPS } from '../campaign';
import { alive, bombImpact, createCombat, ENEMIES, stepCombat, type Combat } from './combat';
import { angles, EASY, spawnInAir, step, TRAINER, type Assist, type Controls } from './flight';
import { autopilot, autoWeapons, newPilot } from './autopilot';
import type { Mission } from './mission';
import { STORY } from './story';
import { battleParams } from './easy';
import { autoRoute, createTask, dropReady, LANE_X, needsCombat, place, stepTask, surface, taskAim, taskMarker, taskPilot, taskRestart, taskText,
  TOUCHDOWN_Z, type CarrierTask, type Task } from './tasks';
import { CARRIER, groundAt, HALF, heightAt, hitsObstacle, setRegion } from './terrain';

const H = 1 / 120;
const idle: Controls = { pitch: 0, roll: 0, yaw: 0, throttle: 0.5, brake: false, gearDown: false };
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));
const flights = STEPS.filter((s) => STORY[s.id]?.task);

/** Every point a mission asks the plane to fly through. */
function points(t: Task): Vector3[] {
  switch (t.type) {
    case 'course': return t.rings.map((r) => r.pos);
    case 'low': return t.path.map((r) => r.pos);
    case 'escort': return t.path;
    case 'photo': return t.shots.map((x) => x.pos);
    case 'drop': return t.targets.map((x) => x.pos.clone().setY(x.pos.y + 110));
    case 'waves': return [];
    case 'carrier': return t.rings.map((r) => r.pos);
  }
}

describe('the story', () => {
  it('has a beacon and words for every step of the campaign', () => {
    for (const s of STEPS) {
      const story = STORY[s.id];
      expect(story, s.id).toBeDefined();
      expect(story!.brief.length, s.id).toBeGreaterThan(0);
      expect(story!.win.length, s.id).toBeGreaterThan(0);
      for (const [, line] of [...story!.brief, ...story!.win]) expect(line.length, line).toBeLessThanOrEqual(80);
      expect(!!story!.task, s.id).toBe(!s.lesson && !s.game);
    }
  });
  for (const s of flights) {
    it(`${s.id}: every point is inside the map, clear of buildings and low enough for easy mode`, () => {
      setRegion(s.chapter);
      const t = createTask(s.id, 'easy');
      for (const p of [place(STORY[s.id]!.at), ...points(t)]) {
        expect(Math.max(Math.abs(p.x), Math.abs(p.z)), `${s.id} ${p.toArray()}`).toBeLessThan(HALF - 1500);
        expect(p.y, `${s.id} ${p.toArray()}`).toBeLessThan(EASY.ceiling - 40);
        expect(hitsObstacle(p.x, p.y, p.z, 20), `${s.id} ${p.toArray()}`).toBe(false);
      }
      setRegion('israel');
    });
  }
});

/** A player who never flew: steers left or right toward the marker and nothing else, presses the missile key when
 *  locked and the crate key when the prompt says so. Easy mode, like the game's default. */
function novice(id: string, assist: Assist = 'easy') {
  const s0 = STEPS.find((s) => s.id === id)!;
  setRegion(s0.chapter);
  const t = createTask(id, assist);
  const at = place(STORY[id]!.at), first = taskAim(t, at, null) ?? at;
  const s = spawnInAir(at.x, at.y, at.z, Math.atan2(-(first.x - at.x), -(first.z - at.z)), 60);
  const c: Combat | null = needsCombat(t) ? createCombat() : null;
  const prev = new Vector3();
  let i = 0;
  for (; i < 120 * 1200 && !t.done && !s.crashed; i++) {
    const marker = taskMarker(t, s.pos, c);
    let controls = idle;
    if (marker) {
      const err = wrap(Math.atan2(s.pos.x - marker.x, s.pos.z - marker.z) - angles(s.quat).heading);
      const near = Math.hypot(marker.x - s.pos.x, marker.z - s.pos.z) < 320 && Math.abs(err) > 0.6;
      controls = { ...idle, roll: !near && Math.abs(err) > 0.18 ? -Math.sign(err) : 0 };
    }
    prev.copy(s.pos);
    // the carrier's landing flies itself in easy mode, with the player's left and right on top
    const flown = taskPilot(t, s, TRAINER, controls);
    step(s, flown ?? controls, c && alive(c).length ? battleParams(TRAINER) : TRAINER, flown ? 'beginner' : assist, H, flown ? undefined : taskAim(t, s.pos, c));
    let drop = false;
    if (c) {
      const enemy = alive(c).sort((a, b) => s.pos.distanceToSquared(a.pos) - s.pos.distanceToSquared(b.pos))[0];
      const ground = enemy && !ENEMIES[enemy.kind].air;
      stepCombat(c, s, { fire: false, missile: c.lock >= 1 && !c.shots.some((x) => x.kind === 'missile'),
        bomb: !!ground && Math.hypot(enemy.pos.x - s.pos.x, enemy.pos.z - s.pos.z) < 220 }, assist, H);
      c.events.length = 0;
    } else if (i % 12 === 0) drop = dropReady(t, bombImpact(s));
    stepTask(t, s, prev, H, drop, c);
    t.events.length = 0;
  }
  setRegion('israel');
  return { t, s, c, seconds: Math.round(i / 120) };
}

describe('a player who never flew', () => {
  for (const s of flights) {
    it(`finishes ${s.id} in easy mode, steering only left and right`, () => {
      const { t, s: plane, seconds } = novice(s.id);
      console.log('novice', s.id, t.type, { seconds, text: taskText(t, false, null).slice(0, 40) });
      expect(plane.crashed).toBeNull();
      expect(t.done).toBe(true);
    });
  }
});

describe('the test pilot', () => {
  /** The ?auto pilot of the open world, as main.ts builds it: rings toward the aim, or the battle. */
  for (const id of ['egypt-escort', 'france-drop', 'london-photo', 'usa-low', 'israel-stunt', 'israel-carrier', 'rome-aqueduct',
    'sydney-escort', 'dubai-raid']) {
    it(`flies ${id} in normal handling`, () => {
      const s0 = STEPS.find((s) => s.id === id)!;
      setRegion(s0.chapter);
      const t = createTask(id, 'beginner'), at = place(STORY[id]!.at);
      const first = taskAim(t, at, null) ?? at;
      const s = spawnInAir(at.x, at.y, at.z, Math.atan2(-(first.x - at.x), -(first.z - at.z)), 70);
      const c = needsCombat(t) ? createCombat() : null, pilot = newPilot(), prev = new Vector3();
      for (let i = 0; i < 120 * 1200 && !t.done && !s.crashed; i++) {
        const { ring, foes } = autoRoute(t, s.pos, c);
        const m = { stage: foes ? 'combat' : 'rings', next: 0, rings: [ring] } as unknown as Mission;
        prev.copy(s.pos);
        step(s, taskPilot(t, s, TRAINER, null) ?? autopilot(pilot, s, m, TRAINER, foes ?? undefined), TRAINER, 'beginner', H);
        if (c) {
          stepCombat(c, s, autoWeapons(s, foes ?? c), 'beginner', H);
          c.events.length = 0;
        }
        stepTask(t, s, prev, H, i % 12 === 0 && dropReady(t, bombImpact(s)), c);
        t.events.length = 0;
      }
      setRegion('israel');
      expect({ crashed: s.crashed, done: t.done }).toEqual({ crashed: null, done: true });
    });
  }
});

/** The carrier mission flown by the game's pilot, with `steer` as the player's left/right at each moment. */
function carrierFlight(assist: Assist, steer: (t: CarrierTask, s: ReturnType<typeof spawnInAir>) => number, seconds = 600) {
  setRegion('israel');
  const t = createTask('israel-carrier', assist) as CarrierTask;
  const start = place(STORY['israel-carrier']!.at);
  const s = spawnInAir(start.x, start.y, start.z, 0, 60), prev = new Vector3();
  const events: string[] = [];
  let lowest = Infinity, touch: { speed: number; sink: number; z: number } | null = null, stopped = Infinity, fastest = 0;
  for (let i = 0; i < 120 * seconds && !t.done && !s.crashed; i++) {
    const player = { ...idle, roll: steer(t, s) };
    const flown = taskPilot(t, s, TRAINER, assist === 'easy' ? player : null);
    prev.copy(s.pos);
    // before the first ring an easy player is helped toward it, like in the game
    step(s, flown ?? player, TRAINER, flown ? 'beginner' : assist, H, flown ? undefined : taskAim(t, s.pos, null));
    if (s.landed && !touch) touch = { speed: s.speed, sink: s.landed.sink, z: s.pos.z };
    stepTask(t, s, prev, H, false, null);
    if (t.phase === 'ready' && stopped === Infinity) stopped = s.pos.z;
    if (t.phase === 'launch' || t.phase === 'climb') fastest = Math.max(fastest, s.speed);
    if (t.phase === 'deck') lowest = Math.min(lowest, s.pos.y);
    events.push(...t.events.map((e) => e.type));
    t.events.length = 0;
  }
  setRegion('israel');
  return { t, s, events, touch, stopped, fastest, lowest };
}

describe('the carrier', () => {
  it('has a solid, flat deck off the Haifa port, at sea', () => {
    setRegion('israel');
    expect(groundAt(CARRIER.x, CARRIER.z)).toBe(CARRIER.top);
    expect(groundAt(LANE_X, TOUCHDOWN_Z)).toBe(CARRIER.top);
    expect(groundAt(CARRIER.x + CARRIER.hw + 30, CARRIER.z)).toBeLessThan(-5);
    // the island is solid, the landing line is clear of it
    expect(hitsObstacle(CARRIER.x + 28, CARRIER.top + 15, CARRIER.z, 2)).toBe(true);
    expect(hitsObstacle(LANE_X, CARRIER.top + 3, TOUCHDOWN_Z, 3)).toBe(false);
    // only Israel has the carrier
    setRegion('egypt');
    expect(groundAt(CARRIER.x, CARRIER.z)).toBe(heightAt(CARRIER.x, CARRIER.z));
    setRegion('israel');
  });
  it('easy mode lands it, the wire stops the plane on the deck, and the catapult throws it off the bow', () => {
    const r = carrierFlight('easy', () => 0);
    console.log('carrier easy', { touch: r.touch, stopped: r.stopped, fastest: Math.round(r.fastest), tries: r.t.tries });
    expect(r.s.crashed).toBeNull();
    expect(r.t.done).toBe(true);
    expect(r.t.tries).toBe(0);
    expect(r.touch!.sink).toBeLessThan(6);
    // touched down on the deck and stopped well before the bow
    expect(Math.abs(r.touch!.z - TOUCHDOWN_Z)).toBeLessThan(110);
    expect(r.stopped).toBeGreaterThan(CARRIER.z - CARRIER.hd + 60);
    // the catapult gives flying speed in less than a hundred metres
    expect(r.fastest).toBeGreaterThan(TRAINER.stall * 1.6);
    expect(r.events).toEqual(expect.arrayContaining(['hit', 'go']));
  });
  it('a player who steers away misses the deck: nothing is lost, the approach starts again, then it lands', () => {
    const r = carrierFlight('easy', (t) => (t.tries === 0 && t.phase === 'approach' && t.next >= 3 ? 1 : 0), 900);
    console.log('carrier miss', { tries: r.t.tries, done: r.t.done });
    expect(r.s.crashed).toBeNull();
    expect(r.t.tries).toBeGreaterThanOrEqual(1);
    expect(r.events).toContain('miss');
    expect(r.t.done).toBe(true);
  });
  it('normal handling is the player\'s own: the game does not fly it', () => {
    setRegion('israel');
    const t = createTask('israel-carrier', 'beginner');
    t.type === 'carrier' && (t.next = 2);
    expect(taskPilot(t, spawnInAir(LANE_X, 80, TOUCHDOWN_Z + 1500, 0), TRAINER, idle)).toBeNull();
    // the test pilot (no player) does fly it
    expect(taskPilot(t, spawnInAir(LANE_X, 80, TOUCHDOWN_Z + 1500, 0), TRAINER, null)).not.toBeNull();
    // in easy mode the player brings the plane to the first ring
    const easy = createTask('israel-carrier', 'easy');
    expect(taskPilot(easy, spawnInAir(LANE_X, 200, TOUCHDOWN_Z + 4000, 0), TRAINER, idle)).toBeNull();
  });
  it('a pass over the deck without touching it goes round again, and a crash restarts the approach in the air', () => {
    setRegion('israel');
    const t = createTask('israel-carrier', 'beginner') as CarrierTask;
    t.next = t.rings.length;
    const s = spawnInAir(LANE_X, CARRIER.top + 60, CARRIER.z - CARRIER.hd - 30, 0, 60);
    for (let i = 0; i < 120 * 3; i++) {
      const prev = s.pos.clone();
      step(s, idle, TRAINER, 'beginner', H);
      stepTask(t, s, prev, H, false, null);
    }
    expect(t.tries).toBe(1);
    expect(t.next).toBe(0);
    expect(t.events.some((e) => e.type === 'miss')).toBe(true);
    const [at, toward] = taskRestart(t)!;
    expect(at.z).toBeGreaterThan(toward.z);
    expect(at.y).toBeGreaterThan(CARRIER.top + 100);
    expect(taskText(t, false, null)).toContain('טבעת 1');
    setRegion('israel');
  });
});

describe('mission rules', () => {
  it('a low flight sends the plane back one checkpoint when the radar sees it', () => {
    setRegion('israel');
    const t = createTask('israel-low', 'easy');
    if (t.type !== 'low') throw new Error('low');
    t.next = 3;
    const s = spawnInAir(t.path[3]!.pos.x, surface(t.path[3]!.pos.x, t.path[3]!.pos.z) + 400, t.path[3]!.pos.z, 0);
    for (let i = 0; i < 120 * 8; i++) stepTask(t, s, s.pos.clone(), H, false, null);
    expect(t.next).toBe(2);
    expect(t.events.some((e) => e.type === 'caught')).toBe(true);
  });
  it('a missed crate can always be tried again', () => {
    setRegion('france');
    const t = createTask('france-drop', 'easy');
    const s = spawnInAir(0, 400, 0, 0);
    stepTask(t, s, s.pos.clone(), H, true, null);
    for (let i = 0; i < 120 * 20; i++) stepTask(t, s, s.pos.clone(), H, false, null);
    expect(t.events.map((e) => e.type)).toEqual(['drop', 'miss']);
    stepTask(t, s, s.pos.clone(), H, true, null);
    expect(t.type === 'drop' && t.crates).toBe(2);
    setRegion('israel');
  });
  it('the transport waits for a player who flew away, and stops when jammed until the sky is clear', () => {
    setRegion('egypt');
    const t = createTask('egypt-escort', 'easy');
    if (t.type !== 'escort') throw new Error('escort');
    const c = createCombat(), far = spawnInAir(9000, 400, 9000, 0);
    const before = t.cargo.pos.clone();
    for (let i = 0; i < 120 * 5; i++) stepTask(t, far, far.pos.clone(), H, false, c);
    expect(t.cargo.pos.distanceTo(before)).toBeLessThan(1);
    expect(t.state).toBe('wait');
    setRegion('israel');
  });
});
