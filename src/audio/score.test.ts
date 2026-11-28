import { describe, expect, it } from 'vitest';
import { REGIONS } from '../sim/regions';
import { FLAVOURS, notesAt, pitch, stepsPerBar, TEMPO, themed, type Mood, type Note } from './score';

const moods = Object.keys(TEMPO) as Mood[];
const song = (mood: Mood, region: string, bars = 32): Note[] => {
  const f = FLAVOURS[region]!;
  return Array.from({ length: bars * stepsPerBar(mood, f) }, (_, i) => notesAt(mood, f, i)).flat();
};

describe('soundtrack', () => {
  it('every mood plays in every region, with sensible notes', () => {
    for (const region of Object.keys(FLAVOURS)) {
      for (const mood of moods) {
        const notes = song(mood, region);
        expect(notes.length, `${region} ${mood}`).toBeGreaterThan(60);
        for (const n of notes) {
          expect(n.length).toBeGreaterThan(0);
          expect(n.volume).toBeGreaterThan(0);
          expect(n.volume).toBeLessThanOrEqual(1);
          if (!['kick', 'snare', 'hat', 'drum'].includes(n.voice)) {
            expect(n.midi).toBeGreaterThanOrEqual(30);
            expect(n.midi).toBeLessThanOrEqual(96);
          }
        }
      }
    }
  });

  it('pitched notes stay in the key of the region (the boss adds one clashing note on purpose)', () => {
    for (const [region, f] of Object.entries(FLAVOURS)) {
      for (const mood of ['menu', 'flight', 'combat', 'calm'] as Mood[]) {
        for (const n of song(mood, region)) {
          if (['kick', 'snare', 'hat', 'drum'].includes(n.voice)) continue;
          expect(f.scale, `${region} ${mood} ${n.voice}`).toContain((((n.midi - f.root) % 12) + 12) % 12);
        }
      }
    }
  });

  it('the theme is heard in the menu, rarely in flight and never during a lesson', () => {
    const share = (mood: Mood) => Array.from({ length: 64 }, (_, b) => themed(mood, b)).filter(Boolean).length / 64;
    expect(share('menu')).toBe(0.5);
    expect(share('flight')).toBe(0.25);
    expect(share('calm')).toBe(0);
    expect(song('calm', 'israel').some((n) => n.voice === 'lead')).toBe(false);
  });

  it('battles are busier than cruising, and drums are kept out of lessons', () => {
    expect(song('combat', 'usa').length).toBeGreaterThan(song('flight', 'usa').length * 2);
    expect(song('boss', 'japan').some((n) => n.voice === 'drum')).toBe(true);
    expect(song('calm', 'japan').some((n) => ['kick', 'snare', 'hat', 'drum'].includes(n.voice))).toBe(false);
  });

  it('every region has its own flavour, the bonus regions too', () => {
    const ids = Object.keys(REGIONS);
    expect(ids).toEqual(expect.arrayContaining(['dubai', 'sydney', 'rome']));
    for (const id of ids) expect(FLAVOURS[id], id).toBeDefined();
    // no two regions sound the same: key, scale or lead differs
    const sound = ids.map((id) => { const f = FLAVOURS[id]!; return `${f.root} ${f.scale.join()} ${f.lead} ${f.steps}`; });
    expect(new Set(sound).size).toBe(ids.length);
    // the Roman flavour is a 6/8 lilt, the others are in four
    expect(stepsPerBar('flight', FLAVOURS['rome']!)).toBe(12);
    expect(stepsPerBar('combat', FLAVOURS['rome']!)).toBe(16);
  });

  it('scale steps climb octaves', () => {
    const f = FLAVOURS['usa']!;
    expect(pitch(f, 7)).toBe(f.root + 12);
    expect(pitch(f, -1)).toBe(f.root - 1);
  });
});
