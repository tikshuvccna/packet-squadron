import { describe, expect, it } from 'vitest';
import { STEPS } from '../campaign';
import {
  addFriend, CALL_SIGNS, CATEGORIES, COURSES, decode, encode, improvement, LIMITS, recordsOf, removeFriend, table, WHY,
  type Friend, type Records,
} from './pilotCode';

const empty = { done: {}, cards: [], album: [], best: {}, medals: {}, iff: [] };
const busy = {
  done: { 'israel-school': 1, 'israel-photo': 1, 'israel-lesson': 1, 'israel-game': 3, 'egypt-game': 2, 'dubai-tour': 1 },
  cards: ['israel-1', 'israel-2', 'israel-1'], album: ['masada', 'tlv'], best: { 'israel-stunt': 83.4, 'egypt-stunt': 61 },
  medals: { 'israel-stunt': 'gold', 'egypt-stunt': 'bronze' } as const, iff: ['israel-raid'],
};
const ME = { sign: 3, number: 17 }, FRIEND = { sign: 0, number: 5 };

describe('pilot codes', () => {
  it('carry the records of a save, and read back exactly', () => {
    const r = recordsOf(busy);
    expect(r).toMatchObject({ story: 5, stars: 5, cards: 2, album: 2, iff: 1, bonus: 1, chapters: 0 });
    expect(r.medals.slice(0, 2)).toEqual([3, 1]);
    expect(r.times.slice(0, 2)).toEqual([84, 62]);
    const code = encode(ME, r);
    expect(code).toMatch(/^[0-9A-Z]{5}(-[0-9A-Z]{5}){4}$/);
    const d = decode(code);
    expect(d).toEqual({ ok: true, pilot: ME, records: r, code });
    // a fresh pilot too
    const fresh = decode(encode(FRIEND, recordsOf(empty)));
    expect(fresh.ok && fresh.records.story).toBe(0);
  });

  it('do not care about case, spaces, dashes or the letters O and I', () => {
    const code = encode(ME, recordsOf(busy));
    const sloppy = ` ${code.toLowerCase().replace(/-/g, ' ').replace(/0/g, 'o').replace(/1/g, 'i')} `;
    expect(decode(sloppy).ok).toBe(true);
  });

  it('refuse a mistyped or edited code with a kind word, never with an error', () => {
    const code = encode(ME, recordsOf(busy)).replace(/-/g, '');
    expect(decode('')).toEqual({ ok: false, why: WHY.empty });
    expect(decode(code.slice(0, 20))).toEqual({ ok: false, why: WHY.length });
    expect(decode(`${code.slice(0, 24)}#`)).toEqual({ ok: false, why: WHY.letters });
    const ALPHA = '0123456789ABCDEFGHJKMNPQRSTVWXYZ';
    let caught = 0, tried = 0;
    // every single changed letter, and every swap of two neighbours that differ, is caught
    for (let i = 0; i < code.length; i++) {
      for (const ch of ALPHA) {
        if (ch === code[i]) continue;
        tried++;
        if (!decode(code.slice(0, i) + ch + code.slice(i + 1)).ok) caught++;
      }
      if (i + 1 < code.length && code[i] !== code[i + 1]) {
        tried++;
        if (!decode(code.slice(0, i) + code[i + 1] + code[i] + code.slice(i + 2)).ok) caught++;
      }
    }
    expect(caught).toBe(tried);
    // a forged code with a valid check but impossible numbers is refused too
    const r: Records = { ...recordsOf(busy), stars: 18, story: LIMITS.story };
    expect(decode(encode(ME, r)).ok).toBe(true);
    expect(decode(encode(ME, { ...r, cards: LIMITS.cards + 1 })).ok).toBe(false);
    expect(decode(encode({ sign: CALL_SIGNS.length, number: 4 }, r)).ok).toBe(false);
    expect(decode(encode({ sign: 1, number: 0 }, r)).ok).toBe(false);
    expect(decode(encode(ME, { ...r, medals: [3, 0, 0, 0, 0, 0], times: [0, 0, 0, 0, 0, 0] })).ok).toBe(false);
  });

  it('hold no personal data: a call sign from the list and a number', () => {
    expect(CALL_SIGNS.length).toBeGreaterThanOrEqual(20);
    expect(CALL_SIGNS.length).toBeLessThanOrEqual(32);
    expect(new Set(CALL_SIGNS).size).toBe(CALL_SIGNS.length);
    expect(COURSES.every((id) => STEPS.some((s) => s.id === id))).toBe(true);
  });
});

describe('the classmates table', () => {
  const friendCode = (done: Record<string, number>, pilot = FRIEND) => encode(pilot, recordsOf({ ...empty, done }));

  it('adds friends, refuses my own code and repeats, and updates a newer code with what improved', () => {
    let list: Friend[] = [];
    let r = addFriend(list, friendCode({ 'israel-game': 1 }), ME);
    expect(r.ok).toBe(true);
    list = r.friends;
    expect(addFriend(list, encode(ME, recordsOf(busy)), ME)).toMatchObject({ ok: false });
    expect(addFriend(list, friendCode({ 'israel-game': 1 }), ME)).toMatchObject({ ok: false });
    expect(addFriend(list, 'not a code', ME)).toMatchObject({ ok: false, message: WHY.length });
    r = addFriend(list, friendCode({ 'israel-game': 3 }), ME);
    expect(r.ok).toBe(true);
    expect(r.message).toContain('כוכבי אימון');
    expect(r.friends).toHaveLength(1);
    expect(r.friends[0]!.before!.stars).toBe(1);
    expect(removeFriend(r.friends, FRIEND)).toEqual([]);
  });

  it('shows each category apart, without places: the best value is marked, and so is improvement', () => {
    const friends: Friend[] = [
      { pilot: FRIEND, records: recordsOf({ ...empty, done: { 'israel-game': 3, 'egypt-game': 3 } }) },
      { pilot: { sign: 5, number: 2 }, records: recordsOf({ ...empty, cards: ['a', 'b', 'c', 'd'] }),
        before: recordsOf({ ...empty, cards: ['a'] }) },
    ];
    const me = { pilot: ME, records: recordsOf(busy), before: recordsOf(empty) };
    const stars = table(CATEGORIES.find((c) => c.id === 'stars')!, me, friends);
    expect(stars.map((x) => x.value)).toEqual([6, 5, 0]);
    expect(stars[0]!.best).toBe(true);
    expect(stars[1]!.me && stars[1]!.better).toBe(true);
    const cards = table(CATEGORIES.find((c) => c.id === 'cards')!, me, friends);
    expect(cards[0]).toMatchObject({ value: 4, best: true, better: true });
    // a course nobody flew shows only those who flew it; faster is better
    const masada = table(CATEGORIES.find((c) => c.id === 'time0')!, me, friends);
    expect(masada).toHaveLength(1);
    expect(masada[0]!.text).toBe('1:24');
    // everyone is in front somewhere: each pilot leads a category
    expect(new Set(CATEGORIES.map((c) => table(c, me, friends)[0]?.name)).size).toBeGreaterThanOrEqual(3);
    expect(improvement(recordsOf(empty), recordsOf(busy))).toEqual(expect.arrayContaining(['הסיפור', 'כוכבי אימון', 'אלבום']));
  });
});
