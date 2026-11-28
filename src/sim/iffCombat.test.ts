import { Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { alive, createCombat, createIff, looksFriendly, spawnWave, stepCombat, type Combat, type Weapons } from './combat';
import { spawnInAir } from './flight';
import { isFriend, RULES } from './iff';
import { createTask, stepTask } from './tasks';

const H = 1 / 120;
const none: Weapons = { fire: false, missile: false, bomb: false };

function battle(): Combat {
  const c = createCombat();
  c.iff = createIff(RULES.israel);
  return c;
}

describe('friend or foe in combat', () => {
  it('a wave brings addresses, one disguised drone and two relays of ours', () => {
    const c = battle();
    spawnWave(c, [['mosquito', 0, 600, -900], ['mosquito', 100, 600, -1000], ['wasp', -100, 620, -1100]]);
    const relays = c.enemies.filter((e) => e.friend), disguised = c.enemies.filter((e) => e.disguised);
    expect(relays).toHaveLength(2);
    expect(disguised).toHaveLength(1);
    for (const r of relays) expect(isFriend(RULES.israel, r.ip!)).toBe(true);
    for (const e of alive(c)) expect(isFriend(RULES.israel, e.ip!)).toBe(false);
    // the relays are not enemies: the wave counts three
    expect(alive(c)).toHaveLength(3);
    // a second wave keeps two relays, not four
    spawnWave(c, [['mosquito', 0, 600, -900]]);
    expect(c.enemies.filter((e) => e.friend)).toHaveLength(2);
  });

  it('a shot at one of ours does not leave, costs a moment, and is explained once', () => {
    const c = battle(), s = spawnInAir(0, 600, 0, 0, 0);
    spawnWave(c, [['mosquito', 3000, 600, 3000]]);
    const relay = c.enemies.find((e) => e.friend)!;
    relay.home.set(0, 600, -400);
    relay.pos.set(0, 600, -400);
    const events: string[] = [];
    for (let i = 0; i < 120; i++) {
      relay.pos.set(0, 600, -400);
      stepCombat(c, s, { ...none, fire: true, missile: i === 5 }, 'beginner', H);
      events.push(...c.events.map((e) => e.type));
      c.events.length = 0;
    }
    expect(c.shots.filter((x) => x.kind === 'bullet' || x.kind === 'missile')).toHaveLength(0);
    expect(c.missiles).toBe(c.maxMissiles);
    expect(events.filter((e) => e === 'friendly')).toHaveLength(1);
    expect(c.iff!.mistakes).toBe(1);
    expect(relay.dead).toBe(false);
  });

  it('easy mode never fires by itself at a relay-looking drone, but does at a plain one', () => {
    const shots = (dressed: boolean) => {
      const c = battle(), s = spawnInAir(0, 600, 0, 0, 0);
      c.iff!.rule = { ...RULES.israel, disguise: [dressed ? 1 : 0], friends: 0 };
      const [e] = spawnWave(c, [['mosquito', 0, 600, -400]]);
      e!.reload = 99;
      for (let i = 0; i < 60; i++) {
        e!.pos.set(0, 600, -400);
        stepCombat(c, s, none, 'easy', H);
      }
      return c.shots.filter((x) => x.kind === 'bullet').length;
    };
    expect(shots(true)).toBe(0);
    expect(shots(false)).toBeGreaterThan(0);
  });

  it('hitting a disguised drone drops the disguise and counts as found', () => {
    const c = battle(), s = spawnInAir(0, 600, 0, 0, 0);
    c.iff!.rule = { ...RULES.israel, friends: 0 };
    const [e] = spawnWave(c, [['wasp', 0, 600, -350]]);
    expect(looksFriendly(e!)).toBe(true);
    for (let i = 0; i < 400 && !e!.dead; i++) {
      e!.pos.set(0, 600, -350);
      stepCombat(c, s, { ...none, fire: true }, 'beginner', H);
    }
    expect(e!.disguised).toBe(false);
    expect(c.iff!.found).toBe(1);
    expect(c.iff!.mistakes).toBe(0);
  });

  it('a battle ends when the disguised drones are found too; our relays never hold it up', () => {
    const c = battle(), s = spawnInAir(0, 600, 0, 0, 0);
    const t = createTask('israel-raid', 'easy');
    stepTask(t, s, s.pos.clone(), H, false, c);
    expect(c.enemies.some((e) => e.friend)).toBe(true);
    // everything that is not one of ours, gone
    for (let round = 0; round < 10 && !t.done; round++) {
      for (const e of alive(c)) {
        e.dead = true;
        e.disguised = false;
      }
      stepTask(t, s, s.pos.clone(), H, false, c);
    }
    expect(t.done).toBe(true);
    expect(c.enemies.filter((e) => e.friend && e.dead)).toHaveLength(0);
  });

  it('a stray round on a relay leaves it whole', () => {
    const c = battle(), s = spawnInAir(0, 600, 0, 0, 0);
    spawnWave(c, [['mosquito', 3000, 600, 3000]]);
    const relay = c.enemies.find((e) => e.friend)!;
    relay.pos.set(0, 600, -200);
    c.shots.push({ id: 9999, kind: 'bullet', pos: new Vector3(0, 600, -150),
      prev: new Vector3(0, 600, -150), vel: new Vector3(0, 0, -800),
      life: 1, damage: 50, target: null });
    for (let i = 0; i < 30; i++) {
      relay.pos.set(0, 600, -200);
      stepCombat(c, s, none, 'pro', H);
    }
    expect(relay.dead).toBe(false);
    expect(relay.hp).toBe(9999);
  });
});
