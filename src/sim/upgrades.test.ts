import { Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { STEPS } from '../campaign';
import { createCombat, FULL, spawn, stepCombat, type Weapons } from './combat';
import { EASY, spawnInAir, step, TRAINER, type Controls } from './flight';
import { REGIONS, type RegionId } from './regions';
import { REWARD, stepReward } from './rewards';
import { REGION_STORY, STORY } from './story';
import { arms, buy, cleanLevels, level, MAX_LEVEL, nextPrice, spent, totalCost, tunedLoad, tunedParams, UPGRADES,
  type Levels } from './upgrades';

const H = 1 / 120;
const none: Weapons = { fire: false, missile: false, bomb: false };
const ALL: Levels = Object.fromEntries(UPGRADES.map((u) => [u.id, MAX_LEVEL]));

/** What the game pays for everything a player can do once (sim/rewards.ts and the campaign). */
export function earnings() {
  const regions = Object.keys(REGIONS) as RegionId[];
  const story = STEPS.filter((s) => !s.optional).reduce((sum, s) => sum + stepReward(s, 0, 1), 0);
  const games = STEPS.filter((s) => s.game).reduce((sum, s) => sum + stepReward(s, 1, 3), 0);
  const side = STEPS.filter((s) => s.optional).reduce((sum, s) => sum + stepReward(s, 0, 1), 0);
  const cards = regions.reduce((sum, r) => sum + REGION_STORY[r].cards.length, 0) * REWARD.card;
  const album = regions.reduce((sum, r) => sum + REGION_STORY[r].album.length, 0) * REWARD.album;
  const medals = STEPS.filter((s) => s.id.endsWith('-stunt')).length * REWARD.medal.gold;
  const battles = STEPS.filter((s) => ['waves', 'escort'].includes(STORY[s.id]?.task?.type ?? '')).length * REWARD.iff;
  return { story, games, side, cards, album, medals, battles, all: story + games + side + cards + album + medals + battles };
}

describe('upgrades', () => {
  it('cost money in three deterministic levels, and never go past the top', () => {
    let levels: Levels = {}, credits = 10000;
    for (let i = 0; i < 3; i++) {
      const r = buy(levels, credits, 'engine');
      expect(r.ok).toBe(true);
      if (r.ok) ({ levels, credits } = r);
    }
    expect(level(levels, 'engine')).toBe(3);
    expect(10000 - credits).toBe(120 + 220 + 340);
    expect(buy(levels, credits, 'engine')).toEqual({ ok: false, why: 'max', missing: 0 });
    expect(nextPrice(levels, 'engine')).toBeNull();
    expect(buy({}, 50, 'gun')).toEqual({ ok: false, why: 'credits', missing: 50 });
    expect(spent(levels)).toBe(680);
  });

  it('cleans what an old or broken save holds', () => {
    expect(cleanLevels(undefined)).toEqual({});
    expect(cleanLevels({ engine: 7, gun: -2, radar: '2', nothing: 3 })).toEqual({ engine: 3, radar: 2 });
  });

  it('every upgrade changes a number, and level 0 is the game as before', () => {
    const base = arms();
    expect(base.gunDamage).toBe(7);
    expect(base.easyFast).toBe(EASY.fast);
    expect(base.rockets).toBe(0);
    expect(base.flares).toBe(0);
    for (const u of UPGRADES) {
      const a = arms({ [u.id]: 1 }), b = arms({ [u.id]: 3 });
      const changed = (Object.keys(base) as (keyof typeof base)[]).filter((k) => a[k] !== base[k] && b[k] !== a[k]);
      expect(changed.length, u.id).toBeGreaterThan(0);
      for (const l of [0, 1, 2, 3]) expect(u.show(l).length, u.id).toBeGreaterThan(3);
    }
  });

  it('the engine makes even an easy-mode plane faster', () => {
    const fly = (levels: Levels) => {
      const p = tunedParams(TRAINER, arms(levels)), s = spawnInAir(0, 400, 0, 0, 60);
      const c: Controls = { pitch: 0, roll: 0, yaw: 0, throttle: 1, brake: false, gearDown: false };
      for (let i = 0; i < 120 * 8; i++) step(s, c, p, 'easy', H);
      return s.speed;
    };
    expect(fly({ engine: 3 })).toBeGreaterThan(fly({}) + 18);
  });

  it('agility turns an easy-mode plane faster', () => {
    const turn = (levels: Levels) => {
      const p = tunedParams(TRAINER, arms(levels)), s = spawnInAir(0, 400, 0, 0, 70);
      const c: Controls = { pitch: 0, roll: 1, yaw: 0, throttle: 0.6, brake: false, gearDown: false };
      const start = s.vel.clone().setY(0).normalize();
      for (let i = 0; i < 120 * 3; i++) step(s, c, p, 'easy', H);
      return start.angleTo(s.vel.clone().setY(0).normalize());
    };
    expect(turn({ agility: 3 })).toBeGreaterThan(turn({}) * 1.2);
  });

  it('armour, gun, missiles and bombs change what the plane carries', () => {
    const a = arms({ armour: 2, gun: 1, bombs: 3, airMissile: 2 });
    const load = tunedLoad(FULL, a);
    expect(load.hp).toBe(140);
    expect(load.gun).toBe(FULL.gun + 150);
    expect(load.bombs).toBe(FULL.bombs + 3);
    expect(createCombat(0, load, a).maxMissiles).toBe(FULL.missiles + 4);
  });

  it('a better gun downs a drone with fewer rounds', () => {
    const rounds = (levels: Levels) => {
      const a = arms(levels), c = createCombat(0, tunedLoad(FULL, a), a), s = spawnInAir(0, 600, 0, 0);
      const e = spawn(c, 'wasp', 0, 600, -350);
      e.reload = 99;
      for (let i = 0; i < 600 && !e.dead; i++) stepCombat(c, s, { ...none, fire: true }, 'beginner', H);
      expect(e.dead).toBe(true);
      return tunedLoad(FULL, a).gun - c.gun;
    };
    expect(rounds({ gun: 3 })).toBeLessThan(rounds({}) * 0.75);
  });

  it('rockets exist only with the pod, and hit a ground target ahead', () => {
    const plain = createCombat(), s = spawnInAir(0, 300, 0, 0);
    stepCombat(plain, s, { ...none, rocket: true }, 'beginner', H);
    expect(plain.shots.some((x) => x.kind === 'rocket')).toBe(false);
    const a = arms({ rockets: 3 }), c = createCombat(0, FULL, a);
    expect(c.rockets).toBe(16);
    const t = spawn(c, 'turret', 0, 0, -700);
    t.reload = 99;
    const low = spawnInAir(0, 0, 0, 0, 70);
    low.pos.y = t.pos.y + 140;
    // nose a little down, at the turret
    low.quat.setFromUnitVectors(new Vector3(0, 0, -1), t.pos.clone().sub(low.pos).normalize());
    for (let i = 0; i < 240 && !t.dead; i++) {
      stepCombat(c, low, { ...none, rocket: i % 60 === 0 }, 'beginner', H);
    }
    expect(c.rockets).toBeLessThan(16);
    expect(t.hp).toBeLessThan(70);
  });

  it('a ground missile hits harder with its upgrade', () => {
    const hit = (levels: Levels) => {
      const a = arms(levels), c = createCombat(0, FULL, a), s = spawnInAir(0, 500, 0, 0, 0);
      const e = spawn(c, 'carrier', 0, 0, -600);
      for (let i = 0; i < 120 * 6; i++) stepCombat(c, s, { ...none, missile: i === 0 }, 'easy', H);
      return 420 - Math.max(0, e.hp);
    };
    expect(hit({ groundMissile: 3 })).toBeGreaterThan(hit({}) * 1.6);
  });

  it('flares break the lock of a chasing missile', () => {
    const chase = (flare: boolean) => {
      const a = arms({ flares: 1 }), c = createCombat(0, FULL, a), s = spawnInAir(0, 500, 0, 0, 0);
      c.shots.push({ id: 999, kind: 'enemy-missile', pos: new Vector3(0, 500, 400), prev: new Vector3(0, 500, 400),
        vel: new Vector3(0, 0, -150), life: 11, damage: 30, target: null });
      for (let i = 0; i < 120 * 5; i++) stepCombat(c, s, { ...none, flare: flare && i === 30 }, 'pro', H);
      return c.hp;
    };
    expect(chase(false)).toBeLessThan(100);
    expect(chase(true)).toBe(100);
  });
});

describe('prices against what a playthrough earns', () => {
  const e = earnings(), cost = totalCost();

  it('the story alone buys a meaningful part of the workshop', () => {
    expect(e.story / cost).toBeGreaterThan(0.4);
    expect(e.story / cost).toBeLessThan(0.65);
  });

  it('side missions, cards, the album, medals and hard levels buy most or all of it', () => {
    expect(e.all / cost).toBeGreaterThan(0.9);
  });

  it('the first chapter alone already buys two or three first levels', () => {
    const israel = STEPS.filter((s) => s.chapter === 'israel' && !s.optional).reduce((sum, s) => sum + stepReward(s, 0, 1), 0);
    const cheapest = UPGRADES.map((u) => u.prices[0]).sort((a, b) => a - b);
    expect(israel).toBeGreaterThanOrEqual(cheapest[0]! + cheapest[1]! + cheapest[2]!);
  });

  it('buying everything costs exactly the sum of the price lists', () => {
    expect(spent(ALL)).toBe(cost);
  });
});
