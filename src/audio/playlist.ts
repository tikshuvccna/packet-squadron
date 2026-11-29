/** Which song belongs to which moment, and when to change. Pure. The songs were made in Google Flow Music and
 *  prepared by tools/prepare_music.py (which lists each one's origin). */
export type Mood = 'menu' | 'flight' | 'combat' | 'boss' | 'calm';

export const PLAYLISTS: Record<Mood, string[]> = {
  menu: ['menu-1', 'menu-2'],
  calm: ['study-1', 'study-2'],
  flight: ['sky-1', 'sky-2', 'menu-1', 'sky-3'],
  combat: ['battle-1', 'battle-2'],
  boss: ['battle-2', 'battle-1'],
};

export const SONGS: string[] = [...new Set(Object.values(PLAYLISTS).flat())];

/** How loud each moment is (0..1). Learning is the quietest. */
export const LOUDNESS: Record<Mood, number> = { menu: 0.55, flight: 0.45, combat: 0.45, boss: 0.5, calm: 0.25 };

/** Seconds a new moment has to last before the music follows it, so the song does not jump between waves. */
export function patience(from: Mood, to: Mood): number {
  if ((from === 'combat' || from === 'boss') && to === 'flight') return 6;
  return to === 'combat' || to === 'boss' ? 0.2 : 0.5;
}

/** The first song of a list in a region: each region starts its flight with another one. */
export function opening(mood: Mood, region: string): number {
  if (mood !== 'flight') return 0;
  const regions = ['israel', 'egypt', 'france', 'london', 'usa', 'japan', 'dubai', 'sydney', 'rome'];
  return Math.max(0, regions.indexOf(region)) % PLAYLISTS.flight.length;
}

/** Follows the moments of the game and says which one the music should be in. */
export class Follower {
  mood: Mood = 'menu';
  private wanted: Mood = 'menu';
  private since = 0;

  /** True when the music should change now. */
  see(mood: Mood, now: number): boolean {
    if (mood !== this.wanted) {
      this.wanted = mood;
      this.since = now;
    }
    if (this.wanted === this.mood || now - this.since < patience(this.mood, this.wanted)) return false;
    this.mood = this.wanted;
    return true;
  }
}
