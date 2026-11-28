/** Every right answer in every mini-game and lesson is checked against the address arithmetic. */
import { describe as suite, expect, it } from 'vitest';
import { CHAPTERS, GAMES, STEPS, unlocked, BONUS, BONUS_STARS, MAX_STARS, bonusNeed, stars } from '../campaign';
import { LESSONS } from '../lessons';
import { routeFor, type Level } from './gates';
import { createHunts, createRadio, createSky, createTower, frames, NEIGHBOURS, ping } from './games';
import { classify, describe as net, sameNetwork } from './net';

const levels: Level[] = [1, 2, 3];

suite('addresses by kind', () => {
  it('follows lesson 18', () => {
    expect(classify('150.10.1.1')).toEqual({ cls: 'B', kind: 'public' });
    expect(classify('172.20.1.1')!.kind).toBe('private');
    expect(classify('172.32.0.1')!.kind).toBe('public');
    expect(classify('127.0.0.1')!.kind).toBe('loopback');
    expect(classify('169.254.33.7')!.kind).toBe('apipa');
    expect(classify('224.0.0.5')!.kind).toBe('group');
    expect(classify('255.255.255.255')!.kind).toBe('broadcast');
  });
});

suite('lessons', () => {
  for (const lesson of Object.values(LESSONS)) {
    it(`${lesson.id}: every question has its answer, and the quiz can be passed`, () => {
      const questions = [...lesson.quiz, ...lesson.cards.filter((c) => c.type === 'check')];
      for (const q of questions) {
        expect(q.options[q.correct]).toBeDefined();
        expect(new Set(q.options).size).toBe(q.options.length);
        expect(q.explain.length).toBeGreaterThan(3);
      }
      expect(lesson.pass).toBeLessThanOrEqual(lesson.quiz.length);
      // the right answer is not always in the same place
      expect(new Set(lesson.quiz.map((q) => q.correct)).size).toBeGreaterThan(2);
    });
  }
});

suite('control tower', () => {
  for (const level of levels) {
    it(`level ${level}: every plane has a runway, and several runways are used`, () => {
      const g = createTower(level);
      for (const plane of g.planes) expect(g.runways[plane.answer]).toBeDefined();
      expect(new Set(g.planes.map((p) => p.answer)).size).toBeGreaterThanOrEqual(2);
    });
  }
});

suite('airspace', () => {
  for (const level of levels) {
    it(`level ${level}: the chosen tiles are right`, () => {
      for (const r of createSky(level)) {
        expect(new Set(r.tiles).size).toBe(r.tiles.length);
        expect(r.correct).toHaveLength(r.pick);
        const zone = r.prompt.match(/המטוס (\d[\d.]+)\?/);
        if (zone) {
          const prefix = Number(r.tiles[0]!.split('/')[1]);
          expect(r.tiles[r.correct[0]!]).toBe(`${net(zone[1]!, prefix)!.network}/${prefix}`);
        }
        if (r.pick === 2) {
          const [network, prefix] = r.code.split('/');
          const d = net(network!, Number(prefix))!;
          expect(r.correct.map((i) => r.tiles[i]).sort()).toEqual([d.network, d.broadcast].sort());
        }
      }
    });
  }
});

suite('radio call', () => {
  for (const level of levels) {
    it(`level ${level}: asks the target when local, the gateway when not, nobody when known`, () => {
      const seen = new Set<number>();
      for (const call of createRadio(level)) {
        const owner = NEIGHBOURS[call.frameTo]!;
        if (sameNetwork(call.destination, '192.168.1.10', 24)) expect(owner.ip).toBe(call.destination);
        else expect(owner.ip).toBe('192.168.1.1');
        expect(call.ask).toBe(seen.has(call.frameTo) ? -1 : call.frameTo);
        seen.add(call.frameTo);
      }
    });
  }
});

suite('radio call message', () => {
  for (const level of levels) {
    it(`level ${level}: one right message, with the MAC of the next stop and the IP of the destination`, () => {
      createRadio(level).forEach((call, i) => {
        const options = frames(call, i), right = options.filter((f) => f.ok);
        expect(right).toHaveLength(1);
        expect(right[0]).toMatchObject({ mac: NEIGHBOURS[call.frameTo]!.mac, ip: call.destination });
        expect(new Set(options.map((f) => `${f.mac} ${f.ip}`)).size).toBe(4);
        // the typical mistake is offered: writing the router's address as the destination
        if (!sameNetwork(call.destination, '192.168.1.10', 24)) {
          expect(options.some((f) => f.ip === '192.168.1.1' && !f.ok)).toBe(true);
        }
      });
    });
  }
});

suite('radar detective', () => {
  for (const level of levels) {
    it(`level ${level}: the broken hop can always be found with the pings given`, () => {
      for (const h of createHunts(level)) {
        expect(h.broken).toBeGreaterThan(0);
        expect(h.broken).toBeLessThan(h.nodes.length);
        expect(h.silent).not.toBe(h.broken);
        // a good player: every ping splits what is still possible, as evenly as possible
        const search = (candidates: number[], pings: number): boolean => {
          if (candidates.length === 1) return true;
          if (!pings) return false;
          return h.nodes.map((_, node) => {
            const answer = ping(h, node);
            const same = candidates.filter((b) => ping({ ...h, broken: b }, node) === answer);
            return same.length < candidates.length ? same : null;
          }).some((same) => !!same && search(same, pings - 1));
        };
        const all = h.nodes.map((_, i) => i).filter((i) => i > 0 && i !== h.silent);
        expect(search(all, h.pings)).toBe(true);
      }
    });
  }
});

suite('sky junction', () => {
  it('picks the matching network, else the default, else drops', () => {
    const table = [{ network: '172.16.0.0', prefix: 16, port: 'G0/0' }];
    expect(routeFor('172.16.9.9', table, 'S0/0')).toBe('G0/0');
    expect(routeFor('8.8.8.8', table, 'S0/0')).toBe('S0/0');
    expect(routeFor('8.8.8.8', table, null)).toBe('לזרוק');
  });
});

suite('campaign', () => {
  it('has six chapters, each with its lesson, its own game and a battle', () => {
    expect(CHAPTERS).toHaveLength(6);
    for (const c of CHAPTERS) {
      expect(c.steps.filter((s) => s.lesson)).toHaveLength(1);
      expect(c.steps.filter((s) => s.game)).toHaveLength(1);
      expect(c.steps.some((s) => s.mission && !s.optional)).toBe(true);
    }
    expect(new Set(STEPS.map((s) => s.id)).size).toBe(STEPS.length);
    expect(new Set(STEPS.flatMap((s) => (s.game ? [s.game] : [])))).toEqual(new Set(Object.keys(GAMES)));
  });
  it('opens one step after another, skipping the optional ones', () => {
    const done: Record<string, number> = {};
    expect(unlocked(done, false, 0)).toBe(true);
    expect(unlocked(done, false, 1)).toBe(false);
    for (const s of STEPS) if (!s.optional) done[s.id] = 1;
    const story = STEPS.filter((s) => CHAPTERS.some((c) => c.id === s.chapter));
    expect(unlocked(done, false, story.length - 1)).toBe(true);
  });
  it('bonus regions hold side missions only, of the kinds the story has, and open by stars from the mini-games', () => {
    expect(BONUS.map((c) => c.id)).toEqual(['dubai', 'sydney', 'rome']);
    for (const c of BONUS) {
      expect(c.steps.every((s) => s.optional && !s.lesson && !s.game), c.id).toBe(true);
      expect(c.steps.length, c.id).toBeGreaterThanOrEqual(5);
      expect(new Set(c.steps.map((s) => s.task ?? s.mission)).size, c.id).toBeGreaterThanOrEqual(4);
    }
    const first = (id: string) => STEPS.findIndex((s) => s.chapter === id);
    // only stars open a bonus region: the whole story on easy is six stars, enough for Dubai only
    const story = Object.fromEntries(STEPS.filter((s) => !s.optional).map((s) => [s.id, 1]));
    expect(stars(story)).toBe(6);
    expect([first('dubai'), first('sydney'), first('rome')].map((i) => unlocked(story, false, i))).toEqual([true, false, false]);
    // early on: two games on medium and one on easy open Dubai, not yet Sydney
    const five = { 'israel-game': 2, 'egypt-game': 2, 'france-game': 1 };
    expect(stars(five)).toBe(5);
    expect(unlocked({ 'israel-game': 2, 'egypt-game': 2 }, false, first('dubai'))).toBe(false);
    expect(unlocked(five, false, first('dubai'))).toBe(true);
    expect(unlocked(five, false, first('sydney'))).toBe(false);
    expect(bonusNeed(five, 'sydney')).toContain('9');
    // all six on hard: every bonus region
    const all = Object.fromEntries(STEPS.filter((s) => s.game).map((s) => [s.id, 3]));
    expect(stars(all)).toBe(MAX_STARS);
    expect(BONUS.every((c) => unlocked(all, false, first(c.id)))).toBe(true);
    // a broken save cannot make stars out of nothing
    expect(stars({ 'israel-game': 99, 'egypt-game': -4 })).toBe(3);
    expect(BONUS_STARS.dubai < BONUS_STARS.sydney && BONUS_STARS.sydney < BONUS_STARS.rome).toBe(true);
    expect(BONUS_STARS.rome).toBeLessThanOrEqual(MAX_STARS);
  });
});
