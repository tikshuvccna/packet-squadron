/** The sound of the game: the songs of music.ts, a soft engine and wind, and rounded effects (mallets, bells and
 *  filtered noise, no raw beeps). Repeated sounds change their pitch a little each time. */
import { Music } from './music';
import type { Mood } from './playlist';

const MUSIC_KEY = 'ps-music';
const musicWanted = () => {
  try {
    return localStorage.getItem(MUSIC_KEY) !== 'off';
  } catch {
    return true;
  }
};

const LEVEL = 0.8;
/** A pitch a little above or below, so the same sound never repeats exactly. */
const about = (x: number, spread = 0.05) => x * (1 + (Math.random() - 0.5) * 2 * spread);

export class Sound {
  private ctx: AudioContext | null = null;
  readonly music = new Music();
  musicOn = musicWanted();
  private master!: GainNode;
  private room!: GainNode;
  private fx!: GainNode;      // the effects, so they carry over the music
  private engine: { a: OscillatorNode; b: OscillatorNode; filter: BiquadFilterNode; gain: GainNode } | null = null;
  private air!: { filter: BiquadFilterNode; gain: GainNode };
  private noise!: AudioBuffer;
  muted = false;

  /** Must be called from a user gesture. */
  start(): void {
    if (this.musicOn) this.music.start();
    if (this.ctx) {
      void this.ctx.resume();
      return;
    }
    const ctx = (this.ctx = new AudioContext());
    this.master = ctx.createGain();
    this.master.gain.value = this.muted ? 0 : LEVEL;
    const soften = ctx.createDynamicsCompressor();
    soften.threshold.value = -16;
    soften.ratio.value = 3;
    this.master.connect(soften).connect(ctx.destination);
    this.fx = ctx.createGain();
    this.fx.gain.value = 1.35;
    this.fx.connect(this.master);
    // a small room around the chimes
    const hall = ctx.createConvolver();
    const tail = ctx.createBuffer(2, Math.floor(ctx.sampleRate * 1.3), ctx.sampleRate);
    for (let c = 0; c < 2; c++) {
      const d = tail.getChannelData(c);
      for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length) ** 3;
    }
    hall.buffer = tail;
    this.room = ctx.createGain();
    this.room.gain.value = 0.35;
    this.room.connect(hall).connect(this.master);
    // soft noise (most of its strength low down) for the wind, the engine's breath and the effects
    this.noise = ctx.createBuffer(1, ctx.sampleRate * 3, ctx.sampleRate);
    const data = this.noise.getChannelData(0);
    let low = 0;
    for (let i = 0; i < data.length; i++) {
      const white = Math.random() * 2 - 1;
      low = low * 0.86 + white * 0.14;
      data[i] = low * 2.2 + white * 0.18;
    }
    // the engine: two round tones an octave apart, gently pulsing, well under the music
    const filter = ctx.createBiquadFilter();
    filter.type = 'lowpass';
    filter.Q.value = 0.4;
    const gain = ctx.createGain();
    gain.gain.value = 0;
    const a = ctx.createOscillator(), b = ctx.createOscillator();
    a.type = 'triangle';
    b.type = 'sine';
    const pulse = ctx.createGain();
    pulse.gain.value = 1;
    const swell = ctx.createOscillator(), depth = ctx.createGain();
    swell.frequency.value = 0.23;
    depth.gain.value = 0.18;
    swell.connect(depth).connect(pulse.gain);
    a.connect(filter);
    b.connect(filter);
    filter.connect(pulse).connect(gain).connect(this.master);
    a.start();
    b.start();
    swell.start();
    this.engine = { a, b, filter, gain };
    const src = ctx.createBufferSource();
    src.buffer = this.noise;
    src.loop = true;
    const wf = ctx.createBiquadFilter();
    wf.type = 'lowpass';
    wf.Q.value = 0.3;
    const wg = ctx.createGain();
    wg.gain.value = 0;
    src.connect(wf).connect(wg).connect(this.master);
    src.start();
    this.air = { filter: wf, gain: wg };
  }

  /** What the soundtrack should play; safe to call every frame. */
  score(mood: Mood, region: string): void {
    this.music.set(mood, region);
  }

  setMusic(on: boolean): void {
    this.musicOn = on;
    try {
      localStorage.setItem(MUSIC_KEY, on ? 'on' : 'off');
    } catch { /* private window */ }
    if (on) this.music.start();
    else this.music.stop();
  }

  toggle(): void {
    this.muted = !this.muted;
    this.music.mute(this.muted);
    if (this.ctx) this.master.gain.value = this.muted ? 0 : LEVEL;
  }

  suspend(): void {
    this.music.stop();
    void this.ctx?.suspend();
  }

  /** Go on after a pause, only if sound had already begun. */
  wake(): void {
    if (this.ctx) this.start();
  }

  fly(throttle: number, speed: number, running: boolean): void {
    if (!this.ctx || !this.engine) return;
    const t = this.ctx.currentTime, e = this.engine;
    const f = 55 + throttle * 34 + speed * 0.09;
    e.a.frequency.setTargetAtTime(f, t, 0.25);
    e.b.frequency.setTargetAtTime(f * 2.005, t, 0.25);
    e.filter.frequency.setTargetAtTime(170 + throttle * 260, t, 0.3);
    e.gain.gain.setTargetAtTime(running ? 0.012 + throttle * 0.014 : 0, t, 0.3);
    this.air.filter.frequency.setTargetAtTime(220 + speed * 4.5, t, 0.4);
    this.air.gain.gain.setTargetAtTime(running ? Math.min(0.026, (speed / 150) ** 2 * 0.03) : 0, t, 0.4);
  }

  /** One round note: a mallet or a bell. echo: how much of it goes to the room. */
  private note(freq: number, o: { at?: number; length?: number; volume?: number; to?: number; type?: OscillatorType;
    echo?: number; shine?: number } = {}): void {
    const ctx = this.ctx!, { at = 0, length = 0.3, volume = 0.12, to, type = 'sine', echo = 0, shine = 0 } = o;
    const t = ctx.currentTime + at;
    for (const [ratio, part] of shine ? [[1, 1], [3.01, shine]] as const : [[1, 1]] as const) {
      const osc = ctx.createOscillator(), g = ctx.createGain(), len = ratio === 1 ? length : length * 0.4;
      osc.type = type;
      osc.frequency.setValueAtTime(freq * ratio, t);
      if (to) osc.frequency.exponentialRampToValueAtTime(to * ratio, t + len);
      g.gain.setValueAtTime(0.0001, t);
      g.gain.exponentialRampToValueAtTime(volume * part, t + 0.008);
      g.gain.exponentialRampToValueAtTime(0.0001, t + len);
      osc.connect(g).connect(this.fx);
      if (echo) {
        const send = ctx.createGain();
        send.gain.value = echo;
        g.connect(send).connect(this.room);
      }
      osc.start(t);
      osc.stop(t + len + 0.05);
    }
  }

  /** A breath of noise: a thud, a whoosh or a rumble, by its filter and how it moves. */
  private rush(o: { from: number; to?: number; length: number; volume: number; at?: number; attack?: number;
    type?: BiquadFilterType; echo?: number }): void {
    const ctx = this.ctx!, { from, to = from, length, volume, at = 0, attack = 0.006, type = 'lowpass', echo = 0 } = o;
    const t = ctx.currentTime + at;
    const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    s.buffer = this.noise;
    f.type = type;
    f.Q.value = type === 'bandpass' ? 1.1 : 0.5;
    f.frequency.setValueAtTime(from, t);
    f.frequency.exponentialRampToValueAtTime(to, t + length);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(volume, t + attack);
    g.gain.exponentialRampToValueAtTime(0.0001, t + length);
    s.connect(f).connect(g).connect(this.fx);
    if (echo) {
      const send = ctx.createGain();
      send.gain.value = echo;
      g.connect(send).connect(this.room);
    }
    s.start(t, Math.random() * 1.2);
    s.stop(t + length + 0.05);
  }

  private last: Record<string, number> = {};

  sfx(name: 'ring' | 'success' | 'touchdown' | 'crash' | 'warn' | 'click' | 'gun' | 'missile' | 'bomb' | 'hit' | 'boom'
    | 'enemy' | 'hurt' | 'pickup' | 'lock', loud = 1): void {
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    // the same sound many times in one instant only gets louder and uglier
    if (now - (this.last[name] ?? -1) < (name === 'gun' ? 0.09 : 0.05)) return;
    this.last[name] = now;
    switch (name) {
      case 'gun':
        this.rush({ from: about(1300, 0.15), to: 500, length: 0.07, volume: 0.14 });
        this.note(about(165, 0.1), { to: 80, length: 0.07, volume: 0.09 });
        return;
      case 'missile':
        this.rush({ from: about(350), to: 2000, length: 0.85, volume: 0.22, attack: 0.09, type: 'bandpass', echo: 0.4 });
        return;
      case 'bomb':
        this.note(about(720), { to: 330, length: 0.45, volume: 0.07, echo: 0.3 });
        return;
      case 'hit':
        this.note(about(990, 0.12), { length: 0.09, volume: 0.07, shine: 0.3 });
        return;
      case 'boom':
        this.rush({ from: about(900, 0.2), to: 90, length: 1.4, volume: 0.55 * loud + 0.001, echo: 0.5 });
        this.note(about(72, 0.1), { to: 38, length: 0.6, volume: 0.28 * loud + 0.001 });
        return;
      case 'enemy':
        this.note(about(330), { to: 210, length: 0.14, volume: 0.035, type: 'triangle' });
        return;
      case 'hurt':
        this.note(150, { to: 60, length: 0.25, volume: 0.22 });
        this.rush({ from: 700, to: 150, length: 0.3, volume: 0.3 });
        return;
      case 'pickup':
        [784, 1047, 1319].forEach((f, i) => this.note(f, { at: i * 0.07, length: 0.35, volume: 0.09, echo: 0.6, shine: 0.2 }));
        return;
      case 'lock':
        [1319, 1760].forEach((f, i) => this.note(f, { at: i * 0.08, length: 0.16, volume: 0.07, echo: 0.3 }));
        return;
      case 'ring':
        [523, 659, 784, 1047].forEach((f, i) => this.note(f, { at: i * 0.055, length: 0.6, volume: 0.09, echo: 0.8, shine: 0.25 }));
        return;
      case 'success':
        [[262, 0], [392, 0.09], [523, 0.18], [659, 0.27], [784, 0.4], [1047, 0.4]].forEach(([f, at]) =>
          this.note(f!, { at: at!, length: 0.95, volume: 0.08, type: f! < 500 ? 'triangle' : 'sine', echo: 0.7, shine: 0.12 }));
        return;
      case 'touchdown':
        this.note(110, { to: 60, length: 0.22, volume: 0.18 });
        this.rush({ from: 2400, to: 700, length: 0.35, volume: 0.13, type: 'bandpass' });
        return;
      case 'crash':
        this.rush({ from: 1100, to: 70, length: 1.9, volume: 0.48, echo: 0.6 });
        this.note(65, { to: 32, length: 0.9, volume: 0.3 });
        return;
      case 'warn':
        [880, 660].forEach((f, i) => this.note(f, { at: i * 0.16, length: 0.28, volume: 0.09, echo: 0.35, shine: 0.15 }));
        return;
      case 'click':
        this.note(about(1050), { to: 760, length: 0.06, volume: 0.07 });
        return;
    }
  }
}
