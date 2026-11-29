/** Plays the songs: two decks that fade from one to the other. Plain audio elements, so it also works in the single
 *  downloaded file. A moment's song carries on from where it stopped (the flight song returns after a battle). */
import { Follower, LOUDNESS, opening, PLAYLISTS, type Mood } from './playlist';

/** In the downloaded file the songs travel inside it (tools/make_download.py sets this). */
const address = (song: string) =>
  (window as { psMusic?: Record<string, string> }).psMusic?.[song] ?? `assets/music/${song}.mp3`;

/** A moment of silence, played once on each deck inside a tap, so phones allow it to play later. */
const SILENCE = 'data:audio/wav;base64,UklGRiYAAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YQIAAAAAAA==';

const STEP = 0.1, FADE = 1.6;   // seconds

interface Deck { audio: HTMLAudioElement; song: string; level: number }

export class Music {
  private decks: Deck[] = [0, 1].map(() => ({ audio: new Audio(), song: '', level: 0 }));
  private on = 0;                                     // the deck that is heard
  private follower = new Follower();
  private place = new Map<Mood, { index: number; time: number }>();
  private region = 'israel';
  private playing = false;
  private quiet = false;
  private unlocked = false;
  private clock = 0;

  constructor() {
    for (const [i, d] of this.decks.entries()) {
      d.audio.preload = 'auto';
      d.audio.addEventListener('ended', () => i === this.on && this.next());
    }
    setInterval(() => this.tick(), STEP * 1000);
  }

  /** The song now heard, for the checks. */
  get now(): { song: string; mood: Mood; volume: number; time: number; paused: boolean } {
    const d = this.decks[this.on]!;
    return { song: d.song, mood: this.follower.mood, volume: d.audio.volume, time: d.audio.currentTime, paused: d.audio.paused };
  }

  /** Must be called from a user gesture the first time. */
  start(): void {
    this.playing = true;
    if (!this.unlocked) {
      this.unlocked = true;
      const spare = this.decks[1 - this.on]!.audio;
      spare.src = SILENCE;
      void spare.play().catch(() => {});
      this.load(this.follower.mood);
    }
    const d = this.decks[this.on]!;
    if (d.audio.paused) void d.audio.play().catch(() => {});
  }

  stop(): void {
    this.playing = false;
    for (const d of this.decks) d.audio.pause();
  }

  mute(muted: boolean): void {
    this.quiet = muted;
    for (const d of this.decks) d.audio.muted = muted;
  }

  /** What the moment is; safe to call every frame. */
  set(mood: Mood, region: string): void {
    this.region = region;
    const from = this.follower.mood;
    if (!this.follower.see(mood, this.clock)) return;
    this.remember(from);
    if (this.unlocked) this.load(this.follower.mood);
  }

  private remember(mood: Mood): void {
    const d = this.decks[this.on]!, list = PLAYLISTS[mood], index = list.indexOf(d.song);
    if (index >= 0) this.place.set(mood, { index, time: d.audio.currentTime });
  }

  /** Bring in the song of this moment, from where it stopped last time. */
  private load(mood: Mood): void {
    const list = PLAYLISTS[mood], at = this.place.get(mood) ?? { index: opening(mood, this.region), time: 0 };
    const song = list[at.index]!;
    if (this.decks[this.on]!.song !== song) this.play(song, at.time);
  }

  private next(): void {
    const mood = this.follower.mood, list = PLAYLISTS[mood], d = this.decks[this.on]!;
    const index = (list.indexOf(d.song) + 1) % list.length;
    this.place.set(mood, { index, time: 0 });
    this.play(list[index]!, 0);
  }

  private play(song: string, time: number): void {
    this.on = 1 - this.on;
    const d = this.decks[this.on]!;
    d.song = song;
    d.level = 0;
    d.audio.volume = 0;
    d.audio.muted = this.quiet;
    d.audio.src = address(song);
    d.audio.currentTime = time;
    if (this.playing) void d.audio.play().catch(() => {});
  }

  private tick(): void {
    this.clock += STEP;
    if (!this.playing) return;
    const want = LOUDNESS[this.follower.mood];
    for (const [i, d] of this.decks.entries()) {
      const goal = i === this.on ? want : 0, change = STEP / FADE * 0.55;
      d.level += Math.max(-change, Math.min(change, goal - d.level));
      d.audio.volume = Math.max(0, Math.min(1, d.level));
      if (i !== this.on && d.level <= 0.001 && !d.audio.paused) d.audio.pause();
    }
  }
}
