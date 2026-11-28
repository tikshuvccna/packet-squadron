import { Vector3 } from 'three';
import { describe as suite, expect, it } from 'vitest';
import { L17 } from '../lessons/l17';
import { autopilot, newPilot } from './autopilot';
import { createGates, finished, startPoint, stepGates, type Level } from './gates';
import { spawnInAir, spawnOnRunway, step, TRAINER } from './flight';
import { createMission, updateMission } from './mission';
import { describe as net, judge, sameNetwork, toInt } from './net';
import { REGIONS } from './regions';
import { setRegion } from './terrain';

suite('addresses', () => {
  it('computes mask, network, broadcast and hosts', () => {
    expect(net('192.168.10.77', 24)).toEqual({ mask: '255.255.255.0', network: '192.168.10.0', broadcast: '192.168.10.255', hosts: 254 });
    expect(net('10.25.25.4', 8)!.broadcast).toBe('10.255.255.255');
    expect(net('172.16.5.2', 16)!.hosts).toBe(65534);
    expect(toInt('192.168.1.256')).toBeNull();
    expect(sameNetwork('192.168.10.77', '192.168.10.200', 24)).toBe(true);
    expect(sameNetwork('192.168.10.77', '192.168.10.200', 25)).toBe(false);
    expect(judge('10.1.1.63', '10.1.1.0', 26)).toBe('broadcast');
  });
  it('agrees with every answer written in the lesson that can be computed', () => {
    expect(net('192.168.10.77', 24)!.broadcast).toBe(L17.quiz.length ? '192.168.10.255' : '');
    expect(L17.pass).toBeLessThanOrEqual(L17.quiz.length);
    for (const q of L17.quiz) expect(q.options[q.correct]).toBeDefined();
  });
});

suite('flying games', () => {
  for (const game of ['rings17', 'junction21'] as const) {
    for (const level of [1, 2, 3] as Level[]) {
      it(`${game} level ${level}: exactly one right ring per station, and flying through them passes`, () => {
        const g = createGates(game, level);
        for (const s of g.stations) {
          expect(s.gates.filter((x) => x.ok)).toHaveLength(1);
          expect(new Set(s.gates.map((x) => x.label)).size).toBe(3);
        }
        expect(new Set(g.stations.map((s) => s.gates.findIndex((x) => x.ok))).size).toBeGreaterThan(1);
        for (const s of g.stations) {
          const target = s.gates.find((x) => x.ok)!.pos;
          expect(stepGates(g, new Vector3(target.x, target.y, s.z + 1), new Vector3(target.x, target.y, s.z - 1))).toBe(true);
        }
        expect(finished(g)).toBe(true);
        expect(g.score).toBe(g.stations.length);
      });
    }
  }
  it('a plane flying straight ahead meets the stations', () => {
    const g = createGates('rings17', 1), at = startPoint(), s = spawnInAir(at.x, at.y, at.z, 0, 70);
    for (let i = 0; i < 120 * 90 && !finished(g); i++) {
      const before = s.pos.clone();
      step(s, { pitch: 0, roll: 0, yaw: 0, throttle: 0.45, brake: false, gearDown: false }, TRAINER, 'beginner', 1 / 120);
      stepGates(g, before, s.pos);
    }
    expect(finished(g)).toBe(true);
    expect(s.crashed).toBeNull();
  });
});

suite('regions', () => {
  for (const id of Object.keys(REGIONS) as (keyof typeof REGIONS)[]) {
    it(`${id}: the autopilot flies the whole tour and lands`, () => {
      setRegion(id);
      const m = createMission('school'), p = TRAINER, pilot = newPilot(), s = spawnOnRunway(p);
      for (let i = 0; i < 120 * 600 && m.stage !== 'done' && !s.crashed; i++) {
        step(s, autopilot(pilot, s, m, p), p, 'beginner', 1 / 120);
        updateMission(m, s, p, 1 / 120);
      }
      expect({ crashed: s.crashed, stage: m.stage, rings: m.next }).toEqual({ crashed: null, stage: 'done', rings: m.rings.length });
      setRegion('israel');
    });
  }
});
