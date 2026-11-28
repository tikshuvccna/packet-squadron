import { describe, expect, it } from 'vitest';
import { STEPS } from '../campaign';
import { autopilot, newPilot } from './autopilot';
import { createCombat } from './combat';
import { goal, takeover } from './easy';
import { spawnOnRunway, step, TRAINER } from './flight';
import { createMission, updateMission } from './mission';
import { PLANES, planeOpen } from './planes';
import { setRegion } from './terrain';

const H = 1 / 120;

describe('planes', () => {
  it('start with the trainer only, and teacher mode opens all', () => {
    expect(PLANES.filter((p) => planeOpen(p, {}, false)).map((p) => p.id)).toEqual(['plane_trainer']);
    expect(PLANES.every((p) => planeOpen(p, {}, true))).toBe(true);
  });
  it('can all be won by playing everything on hard', () => {
    const done = Object.fromEntries(STEPS.map((s) => [s.id, s.game ? 3 : 1]));
    expect(PLANES.every((p) => planeOpen(p, done, false))).toBe(true);
  });
  it('never carry less than the trainer, so every battle stays winnable', () => {
    const base = PLANES[0]!.load;
    for (const p of PLANES) {
      for (const key of ['hp', 'gun', 'missiles', 'bombs'] as const) expect(p.load[key]).toBeGreaterThanOrEqual(base[key]);
    }
    const c = createCombat(1, PLANES[3]!.load);
    expect([c.hp, c.gun, c.missiles, c.bombs]).toEqual([150, 600, 10, 10]);
  });
  for (const plane of PLANES) {
    const params = { ...plane.params, gearHeight: TRAINER.gearHeight };
    it(`${plane.id}: the autopilot takes off, flies the tour and lands`, () => {
      setRegion('israel');
      const m = createMission('school'), pilot = newPilot(), s = spawnOnRunway(params);
      for (let i = 0; i < 120 * 600 && m.stage !== 'done' && !s.crashed; i++) {
        step(s, autopilot(pilot, s, m, params), params, 'beginner', H);
        updateMission(m, s, params, H);
      }
      expect({ crashed: s.crashed, stage: m.stage }).toEqual({ crashed: null, stage: 'done' });
    });
    it(`${plane.id}: in easy mode it takes off by itself and is brought to the rings`, () => {
      setRegion('israel');
      const m = createMission('school', 55), pilot = newPilot(), s = spawnOnRunway(params);
      for (let i = 0; i < 120 * 600 && m.next < 6 && !s.crashed; i++) {
        const help = takeover(pilot, s, m, params);
        step(s, help?.controls ?? { pitch: 0, roll: 0, yaw: 0, throttle: 0.5, brake: false, gearDown: false }, params,
          help ? 'beginner' : 'easy', H, help ? undefined : goal(m, null, s.pos));
        updateMission(m, s, params, H);
      }
      expect({ crashed: s.crashed, rings: m.next >= 6 }).toEqual({ crashed: null, rings: true });
    });
  }
});
