/** Advanced mode: the whole aircraft is in the player's hands, so a held arrow rolls it right round and a held
 *  "up" flies a loop. */
import { describe, expect, it } from 'vitest';
import { forward, spawnInAir, step, type Controls } from './flight';
import { PLANES } from './planes';
import { HALF, setRegion } from './terrain';
import { Vector3 } from 'three';

const H = 1 / 120;
const level: Controls = { pitch: 0, roll: 0, yaw: 0, throttle: 1, brake: false, gearDown: false };
const up = (q: Parameters<typeof forward>[0]) => new Vector3(0, 1, 0).applyQuaternion(q);

describe('advanced flying', () => {
  for (const plane of PLANES) {
    it(`${plane.id}: a held arrow rolls all the way round`, () => {
      setRegion('israel');
      const s = spawnInAir(0, 1200, 0, 0, 90);
      let upsideDown = false, back = 0;
      for (let t = 0; t < 8 && !back; t += H) {
        step(s, { ...level, roll: 1 }, { ...plane.params, gearHeight: 1.85 }, 'pro', H);
        if (up(s.quat).y < -0.8) upsideDown = true;
        else if (upsideDown && up(s.quat).y > 0.9) back = t;
      }
      expect(upsideDown).toBe(true);
      expect(back).toBeGreaterThan(0);
      expect(back).toBeLessThan(5);
      expect(s.crashed).toBeNull();
    });

    it(`${plane.id}: holding "up" at full throttle flies a loop and comes out of it`, () => {
      setRegion('israel');
      const s = spawnInAir(0, 900, 0, 0, 100);
      let inverted = false, done = 0, lowest = s.pos.y, highest = s.pos.y;
      for (let t = 0; t < 16 && !done; t += H) {
        step(s, { ...level, pitch: 1 }, { ...plane.params, gearHeight: 1.85 }, 'pro', H);
        lowest = Math.min(lowest, s.pos.y);
        highest = Math.max(highest, s.pos.y);
        if (up(s.quat).y < -0.8) inverted = true;
        else if (inverted && up(s.quat).y > 0.9 && forward(s.quat).y > -0.1) done = t;
      }
      expect(inverted).toBe(true);
      expect(done).toBeGreaterThan(0);
      expect(highest - 900).toBeGreaterThan(80);
      expect(lowest).toBeGreaterThan(700);
      expect(s.crashed).toBeNull();
    });
  }

  it('never lets the aircraft leave the map', () => {
    setRegion('israel');
    const s = spawnInAir(HALF - 1600, 1500, 0, -Math.PI / 2, 100);   // heading east, near the edge
    let furthest = 0, warned = false;
    for (let t = 0; t < 60; t += H) {
      step(s, { ...level, throttle: 0.7 }, { ...PLANES[0]!.params, gearHeight: 1.85 }, 'pro', H);
      furthest = Math.max(furthest, Math.abs(s.pos.x), Math.abs(s.pos.z));
      warned ||= s.warning === 'edge';
      if (s.crashed) break;
    }
    expect(warned).toBe(true);
    expect(furthest).toBeLessThan(HALF);
  });
});
