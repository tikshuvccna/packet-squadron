/** Synthesised engine, wind and effects, over the soundtrack of music.ts. */
import { Music } from './music';
import type { Mood } from './score';

const MUSIC_KEY = 'ps-music';
const musicWanted = () => {
  try {
    return localStorage.getItem(MUSIC_KEY) !== 'off';
  } catch {
    return true;
  }
};

export class Sound {
  private ctx: AudioContext | null = null;
  private music: Music | null = null;
  private playing: [Mood, string] = ['menu', 'israel'];
  musicOn = musicWanted();
  private master!: GainNode;
  private engine: { a: OscillatorNode; b: OscillatorNode; filter: BiquadFilterNode; gain: GainNode } | null = null;
  private wind!: { filter: BiquadFilterNode; gain: GainNode };
  private noise!: AudioBuffer;
  muted = false;

  /** Must be called from a user gesture. */
  start(): void {
    if (this.ctx) {
      void this.ctx.resume();
      return;
    }
    const ctx = (this.ctx = new AudioContext());
    this.master = ctx.createGain();
    this.master.gain.value = this.muted ? 0 : 0.8;
    this.master.connect(ctx.destination);
    const filter = ctx.createBiquadFilter();
    filter.type = 'lowpass';
    const gain = ctx.createGain();
    gain.gain.value = 0;
    const a = ctx.createOscillator(), b = ctx.createOscillator();
    a.type = 'sawtooth';
    b.type = 'triangle';
    a.connect(filter);
    b.connect(filter);
    filter.connect(gain).connect(this.master);
    a.start();
    b.start();
    this.engine = { a, b, filter, gain };
    this.noise = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    const data = this.noise.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    const src = ctx.createBufferSource();
    src.buffer = this.noise;
    src.loop = true;
    const wf = ctx.createBiquadFilter();
    wf.type = 'bandpass';
    wf.Q.value = 0.6;
    const wg = ctx.createGain();
    wg.gain.value = 0;
    src.connect(wf).connect(wg).connect(this.master);
    src.start();
    this.wind = { filter: wf, gain: wg };
    this.music = new Music(ctx, this.master);
    this.music.set(...this.playing);
    if (this.musicOn) this.music.start();
  }

  /** What the soundtrack should play; safe to call every frame. */
  score(mood: Mood, region: string): void {
    if (mood === this.playing[0] && region === this.playing[1]) return;
    this.playing = [mood, region];
    this.music?.set(mood, region);
  }

  setMusic(on: boolean): void {
    this.musicOn = on;
    try {
      localStorage.setItem(MUSIC_KEY, on ? 'on' : 'off');
    } catch { /* private window */ }
    this.music?.volume(on ? 1 : 0);
    if (on) this.music?.start();
    else this.music?.stop();
  }

  toggle(): void {
    this.muted = !this.muted;
    if (this.ctx) this.master.gain.value = this.muted ? 0 : 0.8;
  }

  suspend(): void {
    void this.ctx?.suspend();
  }

  fly(throttle: number, speed: number, running: boolean): void {
    if (!this.ctx || !this.engine) return;
    const t = this.ctx.currentTime, e = this.engine;
    const f = 48 + throttle * 62 + speed * 0.18;
    e.a.frequency.setTargetAtTime(f, t, 0.08);
    e.b.frequency.setTargetAtTime(f * 2.01, t, 0.08);
    e.filter.frequency.setTargetAtTime(240 + throttle * 900, t, 0.1);
    e.gain.gain.setTargetAtTime(running ? 0.05 + throttle * 0.09 : 0, t, 0.15);
    this.wind.filter.frequency.setTargetAtTime(300 + speed * 9, t, 0.2);
    this.wind.gain.gain.setTargetAtTime(running ? Math.min(0.2, (speed / 150) ** 2 * 0.25) : 0, t, 0.2);
  }

  private tone(freq: number, at: number, length: number, volume: number, type: OscillatorType = 'sine'): void {
    const ctx = this.ctx!;
    const o = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime + at;
    o.type = type;
    o.frequency.value = freq;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(volume, t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t + length);
    o.connect(g).connect(this.master);
    o.start(t);
    o.stop(t + length + 0.05);
  }

  private burst(freq: number, length: number, volume: number): void {
    const ctx = this.ctx!;
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(), t = ctx.currentTime;
    s.buffer = this.noise;
    f.type = 'lowpass';
    f.frequency.value = freq;
    g.gain.setValueAtTime(volume, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + length);
    s.connect(f).connect(g).connect(this.master);
    s.start(t);
    s.stop(t + length);
  }

  private last: Record<string, number> = {};

  sfx(name: 'ring' | 'success' | 'touchdown' | 'crash' | 'warn' | 'click' | 'gun' | 'missile' | 'bomb' | 'hit' | 'boom'
    | 'enemy' | 'hurt' | 'pickup' | 'lock', loud = 1): void {
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    // the same sound many times in one instant only gets louder and uglier
    if (now - (this.last[name] ?? -1) < 0.05) return;
    this.last[name] = now;
    if (name === 'gun') {
      this.burst(2400, 0.07, 0.22);
      this.tone(150, 0, 0.06, 0.08, 'square');
    }
    if (name === 'missile') this.burst(1400, 0.9, 0.4);
    if (name === 'bomb') this.tone(420, 0, 0.25, 0.12, 'triangle');
    if (name === 'hit') this.tone(1900, 0, 0.05, 0.1, 'square');
    if (name === 'boom') {
      this.burst(320, 1.2, 0.75 * loud);
      this.tone(60, 0, 0.5, 0.3 * loud + 0.001);
    }
    if (name === 'enemy') this.tone(240, 0, 0.12, 0.05, 'sawtooth');
    if (name === 'hurt') {
      this.burst(1100, 0.25, 0.45);
      this.tone(90, 0, 0.2, 0.25);
    }
    if (name === 'pickup') [784, 1175].forEach((f, k) => this.tone(f, k * 0.09, 0.25, 0.18, 'triangle'));
    if (name === 'lock') [0, 0.09].forEach((at) => this.tone(1250, at, 0.07, 0.1, 'square'));
    if (name === 'ring') [660, 880, 1320].forEach((f, i) => this.tone(f, i * 0.07, 0.35, 0.16));
    if (name === 'success') [523, 659, 784, 1047].forEach((f, i) => this.tone(f, i * 0.13, 0.55, 0.18, 'triangle'));
    if (name === 'touchdown') this.burst(900, 0.5, 0.35);
    if (name === 'crash') this.burst(500, 1.6, 0.8);
    if (name === 'warn') this.tone(740, 0, 0.18, 0.1, 'square');
    if (name === 'click') this.tone(520, 0, 0.08, 0.12);
  }
}
