import { Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { autopilot, autoWeapons, newPilot } from './autopilot';
import { createCombat, FULL, segmentDistanceSq, spawn, stepCombat, type Weapons } from './combat';
import { spawnInAir, spawnOnRunway, step, TRAINER } from './flight';
import { createMission, updateMission } from './mission';

const H = 1 / 120;
const none: Weapons = { fire: false, missile: false, bomb: false };

describe('combat', () => {
  it('does not let a fast shot tunnel through a target', () => {
    const a = new Vector3(0, 0, 0), b = new Vector3(0, 0, -20);
    expect(segmentDistanceSq(a, b, new Vector3(1, 0, -10))).toBeCloseTo(1);
    expect(segmentDistanceSq(a, b, new Vector3(0, 0, -30))).toBeCloseTo(100);
  });

  it('shoots down a drone ahead with the gun', () => {
    const c = createCombat(), s = spawnInAir(0, 600, 0, 0);
    const e = spawn(c, 'mosquito', 0, 600, -350);
    e.reload = 99;
    for (let i = 0; i < 360 && !e.dead; i++) stepCombat(c, s, { ...none, fire: true }, 'beginner', H);
    expect(e.dead).toBe(true);
    expect(c.gun).toBeLessThan(FULL.gun);
  });

  it('locks a target and lands a homing missile', () => {
    const c = createCombat(), s = spawnInAir(0, 600, 0, 0);
    const e = spawn(c, 'wasp', 90, 620, -900);
    e.reload = 99;
    for (let i = 0; i < 150; i++) stepCombat(c, s, none, 'beginner', H);
    expect(c.lock).toBe(1);
    stepCombat(c, s, { ...none, missile: true }, 'beginner', H);
    for (let i = 0; i < 960 && !e.dead; i++) stepCombat(c, s, none, 'beginner', H);
    expect(e.dead).toBe(true);
    expect(c.missiles).toBe(FULL.missiles - 1);
  });

  it('hurts a plane that sits in front of a turret, until it is lost', () => {
    const c = createCombat(), s = spawnInAir(2250, 400, 400, 0, 0);
    const e = spawn(c, 'turret', 2250, 0, 120);
    s.pos.y = e.pos.y + 200;
    for (let i = 0; i < 120 * 120 && !s.crashed; i++) stepCombat(c, s, none, 'pro', H);
    expect(s.crashed).toBe('shot');
    expect(c.hp).toBe(0);
  });

  it('rearms a plane that stops on the runway', () => {
    const c = createCombat(), s = spawnOnRunway(TRAINER);
    c.hp = 20;
    c.missiles = 0;
    stepCombat(c, s, none, 'beginner', H);
    expect(c.hp).toBe(FULL.hp);
    expect(c.missiles).toBe(FULL.missiles);
  });

  it('lets the autopilot win the whole sortie and land', () => {
    const c = createCombat(), m = createMission('strike'), p = TRAINER;
    let s = spawnOnRunway(p), pilot = newPilot();
    for (let i = 0; i < 120 * 900 && m.stage !== 'done'; i++) {
      const controls = autopilot(pilot, s, m, p, c);
      step(s, controls, p, 'beginner', H);
      stepCombat(c, s, autoWeapons(s, c), 'beginner', H);
      updateMission(m, s, p, H, c);
      c.events.length = 0;
      if (s.crashed) {
        m.crashes++;
        m.stage = 'throttle';
        s = spawnOnRunway(p);
        pilot = newPilot();
        c.hp = FULL.hp;
        c.shots = [];
      }
    }
    console.log('sortie', { stage: m.stage, time: Math.round(m.time), losses: m.crashes, kills: c.kills, hp: Math.round(c.hp) });
    expect(m.stage).toBe('done');
    expect(c.kills).toBe(createMission('strike').waves.reduce((n, w) => n + w.units.length, 0));
    expect(m.crashes).toBeLessThanOrEqual(1);
  });
});
