import { describe, expect, it } from 'vitest';
import { newPilot } from './autopilot';
import { alive, createCombat, ENEMIES, spawn, stepCombat, type Weapons } from './combat';
import { battleParams, goal, takeover } from './easy';
import { angles, EASY, spawnInAir, spawnOnRunway, step, TRAINER, type Controls } from './flight';
import { createMission, updateMission, type MissionKind } from './mission';
import { REGIONS, type RegionId } from './regions';
import { heightAt, setRegion } from './terrain';

const H = 1 / 120;
const idle: Controls = { pitch: 0, roll: 0, yaw: 0, throttle: 0.5, brake: false, gearDown: false };
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

describe('easy flying', () => {
  it('flies level and straight when nothing is pressed', () => {
    const s = spawnInAir(0, 500, 0, 0);
    for (let i = 0; i < 120 * 20; i++) step(s, idle, TRAINER, 'easy', H);
    expect(s.pos.y).toBeCloseTo(500, 0);
    expect(s.pos.x).toBeCloseTo(0, 0);
    expect(angles(s.quat).bank).toBeCloseTo(0);
  });
  it('cannot be flown into the ground, even holding "down"', () => {
    const s = spawnInAir(-1500, 600, 0, Math.PI / 2);
    for (let i = 0; i < 120 * 60; i++) {
      step(s, { ...idle, pitch: -1 }, TRAINER, 'easy', H);
      expect(s.crashed).toBeNull();
      expect(s.pos.y).toBeGreaterThan(Math.max(heightAt(s.pos.x, s.pos.z), 0) + 20);
    }
  });
  it('cruises fast, and slows for a battle', () => {
    const after = (p: typeof TRAINER) => {
      const s = spawnInAir(0, 600, 0, 0);
      for (let i = 0; i < 120 * 10; i++) step(s, { ...idle, throttle: 0.65 }, p, 'easy', H);
      return s.speed * 3.6;
    };
    expect(after(TRAINER)).toBeGreaterThan(370);
    expect(after(battleParams(TRAINER))).toBeLessThan(320);
    expect(after(battleParams(TRAINER))).toBeGreaterThan(280);
  });
  it('turns gently and never banks past a calm angle', () => {
    const s = spawnInAir(0, 600, 0, 0);
    let most = 0;
    for (let i = 0; i < 120 * 4; i++) {
      step(s, { ...idle, roll: 1 }, TRAINER, 'easy', H);
      most = Math.max(most, Math.abs(angles(s.quat).bank));
    }
    expect(most).toBeLessThanOrEqual(EASY.bank + 0.001);
    expect(angles(s.quat).heading).toBeLessThan(-1.5);
  });
});

/** A player who has never flown: presses left or right toward the marker, never touches up or down or the throttle,
 *  and presses the missile and bomb keys when the prompt says so. */
function novice(kind: MissionKind, id: RegionId = 'israel') {
  setRegion(id);
  const m = createMission(kind, 55), p = TRAINER, pilot = newPilot(), s = spawnOnRunway(p);
  const c = kind === 'school' ? undefined : createCombat();
  let controlled = 0;
  for (let i = 0; i < 120 * 900 && m.stage !== 'done' && !s.crashed; i++) {
    const help = takeover(pilot, s, m, p, c);
    let controls = help?.controls ?? idle;
    const enemy = c ? alive(c).sort((a, b) => s.pos.distanceToSquared(a.pos) - s.pos.distanceToSquared(b.pos))[0] : undefined;
    const marker = m.stage === 'rings' ? m.rings[m.next]?.pos : enemy?.pos;
    if (!help && marker) {
      const err = wrap(Math.atan2(s.pos.x - marker.x, s.pos.z - marker.z) - angles(s.quat).heading);
      // too close to turn onto it: fly on a little, then come back
      const near = Math.hypot(marker.x - s.pos.x, marker.z - s.pos.z) < 320 && Math.abs(err) > 0.6;
      controls = { ...idle, roll: !near && Math.abs(err) > 0.18 ? -Math.sign(err) : 0 };
      controlled++;
    }
    step(s, controls, p, help ? 'beginner' : 'easy', H, help ? undefined : goal(m, c ?? null, s.pos));
    if (c) {
      const ground = enemy && !ENEMIES[enemy.kind].air;
      const w: Weapons = { fire: false, missile: c.lock >= 1 && !c.shots.some((x) => x.kind === 'missile'),
        bomb: !!ground && Math.hypot(enemy.pos.x - s.pos.x, enemy.pos.z - s.pos.z) < 220 };
      stepCombat(c, s, w, 'easy', H);
      c.events.length = 0;
    }
    updateMission(m, s, p, H, c);
  }
  setRegion('israel');
  return { m, s, c, controlled };
}

describe('easy help toward a goal that stays close behind', () => {
  it('turns back after a few seconds without steering, and not before', () => {
    const s = spawnInAir(0, 500, 0, 0);
    const behind = () => s.pos.clone().setZ(s.pos.z + 300);
    for (let i = 0; i < 120 * 5; i++) step(s, idle, TRAINER, 'easy', H, behind());
    expect(angles(s.quat).heading).toBeCloseTo(0, 1);
    for (let i = 0; i < 120 * 6; i++) step(s, idle, TRAINER, 'easy', H, behind());
    expect(Math.abs(angles(s.quat).heading)).toBeGreaterThan(0.8);
  });
});

describe('easy missiles', () => {
  it('are not wasted when there is nothing ahead, and fly to a target when there is', () => {
    const c = createCombat(), s = spawnInAir(0, 500, 0, 0);
    stepCombat(c, s, { fire: false, missile: true, bomb: false }, 'easy', H);
    expect(c.missiles).toBe(c.maxMissiles);
    const e = spawn(c, 'mosquito', 700, 520, -900);
    for (let i = 0; i < 120; i++) stepCombat(c, s, { fire: false, missile: false, bomb: false }, 'easy', H);
    stepCombat(c, s, { fire: false, missile: true, bomb: false }, 'easy', H);
    expect(c.missiles).toBe(c.maxMissiles - 1);
    for (let i = 0; i < 1100 && !e.dead; i++) stepCombat(c, s, { fire: false, missile: false, bomb: false }, 'easy', H);
    expect(e.dead).toBe(true);
  });
});

describe('a player who presses nothing at all', () => {
  it('is still brought to the rings, one after another', () => {
    const m = createMission('school', 55), p = TRAINER, pilot = newPilot(), s = spawnOnRunway(p);
    for (let i = 0; i < 120 * 600 && m.stage !== 'done' && !s.crashed; i++) {
      const help = takeover(pilot, s, m, p);
      step(s, help?.controls ?? idle, p, help ? 'beginner' : 'easy', H, help ? undefined : goal(m, null, s.pos));
      updateMission(m, s, p, H);
    }
    console.log('hands off', { stage: m.stage, rings: m.next, time: Math.round(m.time) });
    expect(s.crashed).toBeNull();
    expect(m.next).toBeGreaterThanOrEqual(6);
  });
});

describe('a player who never flew', () => {
  for (const id of Object.keys(REGIONS) as RegionId[]) {
    it(`finishes the ${id} flight pressing only left and right`, () => {
      const { m, s } = novice('school', id);
      expect({ crashed: s.crashed, stage: m.stage, rings: m.next }).toEqual({ crashed: null, stage: 'done', rings: 8 });
    });
  }
  const battles: [MissionKind, RegionId][] = [['strike', 'israel'], ['sea', 'israel'], ['raid', 'egypt'], ['raid', 'france'],
    ['raid', 'london'], ['raid', 'usa'], ['raid', 'japan']];
  for (const [kind, id] of battles) {
    it(`wins the ${id} ${kind} battle without losing the plane`, () => {
      const { m, s, c } = novice(kind, id);
      console.log('novice', id, kind, { stage: m.stage, wave: m.wave, time: Math.round(m.time), hp: Math.round(c!.hp),
        left: alive(c!).map((e) => `${e.kind}:${Math.round(e.hp)}`).join(' ') });
      expect(s.crashed).toBeNull();
      expect(m.stage).toBe('done');
    });
  }
});
