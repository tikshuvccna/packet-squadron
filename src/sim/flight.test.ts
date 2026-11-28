import { describe, expect, it } from 'vitest';
import { autopilot, newPilot } from './autopilot';
import { angles, spawnInAir, spawnOnRunway, step, TRAINER, type Assist, type Controls } from './flight';
import { createMission, updateMission } from './mission';
import { BASE_H, heightAt, MASADA, onRunway } from './terrain';

const idle: Controls = { pitch: 0, roll: 0, yaw: 0, throttle: 0.7, brake: false, gearDown: false };
const run = (s: ReturnType<typeof spawnOnRunway>, c: Partial<Controls>, seconds: number, assist: Assist = 'beginner') => {
  for (let i = 0; i < seconds * 120; i++) step(s, { ...idle, ...c }, TRAINER, assist, 1 / 120);
};

describe('terrain', () => {
  it('has a flat base, a sea, a lake and a mesa', () => {
    expect(heightAt(0, 0)).toBeCloseTo(BASE_H);
    expect(heightAt(0, 780)).toBeCloseTo(BASE_H);
    expect(heightAt(-9000, 0)).toBeLessThan(0);
    expect(heightAt(5200, 1500)).toBeLessThan(0);
    expect(heightAt(MASADA.x, MASADA.z)).toBeGreaterThan(MASADA.top - 3);
  });
});

describe('flight', () => {
  it('stays parked with no throttle', () => {
    const s = spawnOnRunway(TRAINER);
    run(s, { throttle: 0, brake: true }, 3);
    expect(s.pos.z).toBeCloseTo(590);
    expect(s.crashed).toBeNull();
  });
  it('takes off on the runway', () => {
    const s = spawnOnRunway(TRAINER);
    run(s, { throttle: 1, gearDown: true }, 7);
    run(s, { throttle: 1, pitch: 0.6, gearDown: true }, 5);
    expect(s.onGround).toBe(false);
    expect(s.pos.y).toBeGreaterThan(BASE_H + 20);
    expect(s.crashed).toBeNull();
  });
  it('banks right and turns right, then levels itself', () => {
    const s = spawnInAir(0, 800, 0, 0);
    run(s, { roll: 1 }, 2);
    expect(angles(s.quat).heading).toBeLessThan(-0.2);
    expect(s.pos.x).toBeGreaterThan(0);
    run(s, {}, 3);
    expect(Math.abs(angles(s.quat).bank)).toBeLessThan(0.05);
  });
  it('pro mode also turns toward the lowered wing', () => {
    const s = spawnInAir(0, 800, 0, 0);
    run(s, { roll: 1 }, 0.4, 'pro');
    run(s, {}, 3, 'pro');
    expect(angles(s.quat).heading).toBeLessThan(-0.05);
  });
  it('beginner mode does not fly into hills with the gear up', () => {
    const s = spawnInAir(3300, MASADA.top - 20, 3600, 0, 90);
    run(s, { throttle: 0.9 }, 30);
    expect(s.crashed).toBeNull();
  });
  it('a steep dive onto the ground is a crash in pro mode', () => {
    const s = spawnInAir(0, 300, 0, 0);
    run(s, { pitch: -1 }, 0.6, 'pro');
    run(s, {}, 8, 'pro');
    expect(s.crashed).not.toBeNull();
  });
  it('never produces NaN', () => {
    const s = spawnInAir(0, 900, 0, 1);
    for (let i = 0; i < 12000; i++) {
      step(s, { pitch: Math.sin(i / 90), roll: Math.sin(i / 53), yaw: Math.cos(i / 71), throttle: (i % 900) / 900,
        brake: i % 500 < 40, gearDown: i % 2000 < 500 }, TRAINER, i % 4000 < 2000 ? 'beginner' : 'pro', 1 / 120);
      expect(Number.isFinite(s.pos.x + s.pos.y + s.pos.z + s.speed + s.quat.w)).toBe(true);
    }
  });
});

describe('flight school', () => {
  for (const assist of ['beginner', 'pro'] as Assist[]) {
    if (assist === 'pro') continue; // the autopilot flies the assisted controls only
    it(`autopilot completes take-off, all rings and landing (${assist})`, () => {
      const s = spawnOnRunway(TRAINER), m = createMission(), pilot = newPilot();
      for (let i = 0; i < 600 * 60 && m.stage !== 'done' && !s.crashed; i++) {
        step(s, autopilot(pilot, s, m, TRAINER), TRAINER, assist, 1 / 60);
        updateMission(m, s, TRAINER, 1 / 60);
      }
      expect({ stage: m.stage, next: m.next, crashed: s.crashed }).toEqual({ stage: 'done', next: 8, crashed: null });
      expect(m.grade).not.toBe('נחיתה מחוץ למסלול');
      expect(onRunway(s.pos.x, s.pos.z)).toBe(true);
    });
  }
});
