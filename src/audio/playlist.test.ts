import { existsSync, statSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import { Follower, LOUDNESS, opening, PLAYLISTS, SONGS, type Mood } from './playlist';

const moods = Object.keys(PLAYLISTS) as Mood[];

describe('the songs', () => {
  it('has every song of every moment in the game folder', () => {
    for (const song of SONGS) {
      const file = new URL(`../../public/assets/music/${song}.mp3`, import.meta.url);
      expect(existsSync(file), song).toBe(true);
      expect(statSync(file).size, song).toBeGreaterThan(300_000);
    }
  });
  it('gives every moment more than one song and keeps learning quietest', () => {
    for (const m of moods) expect(PLAYLISTS[m].length).toBeGreaterThan(1);
    for (const m of moods) expect(LOUDNESS.calm).toBeLessThanOrEqual(LOUDNESS[m]);
  });
  it('starts the flight with another song in neighbouring regions', () => {
    expect(opening('flight', 'israel')).not.toBe(opening('flight', 'egypt'));
    expect(opening('combat', 'egypt')).toBe(0);
  });
});

describe('following the moments', () => {
  it('turns to battle music quickly and waits before leaving it', () => {
    const f = new Follower();
    expect(f.see('flight', 0)).toBe(false);
    expect(f.see('flight', 1)).toBe(true);
    expect(f.see('combat', 2)).toBe(false);
    expect(f.see('combat', 2.5)).toBe(true);
    // a short gap between two waves changes nothing
    expect(f.see('flight', 10)).toBe(false);
    expect(f.see('flight', 13)).toBe(false);
    expect(f.see('combat', 14)).toBe(false);
    expect(f.mood).toBe('combat');
    expect(f.see('flight', 20)).toBe(false);
    expect(f.see('flight', 27)).toBe(true);
  });
});
