/** Plays the score with synthesised instruments, scheduling a little ahead of the audio clock.
 *  Works on a live context and on an offline one (tools/music_check.py renders it to files). */
import { FLAVOURS, notesAt, TEMPO, type Flavour, type Lead, type Mood, type Note } from './score';

const hz = (midi: number) => 440 * 2 ** ((midi - 69) / 12);
const AHEAD = 0.6, FADE = 0.9;

export class Music {
  private out: GainNode;
  private echo: GainNode;
  private noise: AudioBuffer;
  private group: { dry: GainNode; wet: GainNode } | null = null;
  private timer: ReturnType<typeof setInterval> | null = null;
  private mood: Mood = 'menu';
  private flavour: Flavour = FLAVOURS['israel']!;
  private step = 0;
  private next = 0;
  private level = 0.55;

  constructor(private ctx: BaseAudioContext, destination: AudioNode) {
    this.out = ctx.createGain();
    this.out.gain.value = this.level;
    // keeps loud bars from clipping together with the engine and the effects
    const squeeze = ctx.createDynamicsCompressor();
    squeeze.threshold.value = -18;
    squeeze.ratio.value = 4;
    this.out.connect(squeeze).connect(destination);
    const delay = ctx.createDelay(1), back = ctx.createGain(), soft = ctx.createBiquadFilter();
    delay.delayTime.value = 0.33;
    back.gain.value = 0.32;
    soft.type = 'lowpass';
    soft.frequency.value = 2200;
    this.echo = ctx.createGain();
    this.echo.gain.value = 0.5;
    this.echo.connect(delay);
    delay.connect(soft).connect(this.out);
    soft.connect(back).connect(delay);
    this.noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const data = this.noise.getChannelData(0);
    let seed = 7;
    for (let i = 0; i < data.length; i++) {
      seed = (seed * 16807) % 2147483647;
      data[i] = (seed / 2147483647) * 2 - 1;
    }
  }

  /** 0 is silent, 1 is the normal level. */
  volume(v: number): void {
    this.level = 0.55 * v;
    this.out.gain.setTargetAtTime(this.level, this.ctx.currentTime, 0.1);
  }

  /** Change what is playing; the old music fades out while the new one starts. */
  set(mood: Mood, region: string): void {
    const flavour = FLAVOURS[region] ?? FLAVOURS['israel']!;
    if (this.group && mood === this.mood && flavour === this.flavour) return;
    const now = this.ctx.currentTime;
    if (this.group) {
      const old = this.group;
      for (const g of [old.dry, old.wet]) g.gain.setTargetAtTime(0, now, FADE / 4);
      setTimeout(() => {
        old.dry.disconnect();
        old.wet.disconnect();
      }, (FADE + AHEAD + 4) * 1000);
    }
    const dry = this.ctx.createGain(), wet = this.ctx.createGain();
    for (const g of [dry, wet]) {
      g.gain.setValueAtTime(0.0001, now);
      g.gain.linearRampToValueAtTime(1, now + FADE);
    }
    dry.connect(this.out);
    wet.connect(this.echo);
    this.group = { dry, wet };
    this.mood = mood;
    this.flavour = flavour;
    this.step = 0;
    this.next = now + 0.05;
  }

  start(): void {
    if (this.timer !== null) return;
    this.timer = setInterval(() => this.schedule(this.ctx.currentTime + AHEAD), 120);
  }

  stop(): void {
    if (this.timer !== null) clearInterval(this.timer);
    this.timer = null;
  }

  /** Queue every note that begins before `until` (seconds on the audio clock). */
  schedule(until: number): void {
    if (!this.group) return;
    const sixteenth = 60 / TEMPO[this.mood] / 4;
    // after a sleeping tab, carry on from now instead of playing everything at once
    if (this.next < this.ctx.currentTime - 0.2) this.next = this.ctx.currentTime + 0.05;
    while (this.next < until) {
      for (const note of notesAt(this.mood, this.flavour, this.step)) this.play(note, this.next, note.length * sixteenth);
      this.next += sixteenth;
      this.step++;
    }
  }

  private envelope(at: number, attack: number, length: number, release: number, peak: number, echo = 0): GainNode {
    const g = this.ctx.createGain();
    g.gain.setValueAtTime(0.0001, at);
    g.gain.linearRampToValueAtTime(peak, at + attack);
    g.gain.setValueAtTime(peak, at + Math.max(attack, length));
    g.gain.exponentialRampToValueAtTime(0.0001, at + Math.max(attack, length) + release);
    g.connect(this.group!.dry);
    if (echo) {
      const send = this.ctx.createGain();
      send.gain.value = echo;
      g.connect(send).connect(this.group!.wet);
    }
    return g;
  }

  private osc(type: OscillatorType, frequency: number, at: number, stop: number, into: AudioNode, detune = 0): OscillatorNode {
    const o = this.ctx.createOscillator();
    o.type = type;
    o.frequency.value = frequency;
    o.detune.value = detune;
    o.connect(into);
    o.start(at);
    o.stop(stop);
    return o;
  }

  private filter(type: BiquadFilterType, frequency: number, into: AudioNode): BiquadFilterNode {
    const f = this.ctx.createBiquadFilter();
    f.type = type;
    f.frequency.value = frequency;
    f.connect(into);
    return f;
  }

  private hiss(at: number, length: number, type: BiquadFilterType, frequency: number, peak: number): void {
    const s = this.ctx.createBufferSource();
    s.buffer = this.noise;
    s.connect(this.filter(type, frequency, this.envelope(at, 0.002, 0.002, length, peak)));
    s.start(at, (at * 7.3) % 0.5);
    s.stop(at + length + 0.05);
  }

  private thump(at: number, from: number, to: number, length: number, peak: number): void {
    const o = this.osc('sine', from, at, at + length + 0.05, this.envelope(at, 0.003, 0.01, length, peak));
    o.frequency.exponentialRampToValueAtTime(to, at + length * 0.6);
  }

  private play(n: Note, at: number, length: number): void {
    const f = hz(n.midi), v = n.volume;
    switch (n.voice) {
      case 'pad': {
        const g = this.envelope(at, Math.min(0.5, length * 0.3), length, 0.7, v * 0.07, 0.15);
        const low = this.filter('lowpass', 1100, g);
        for (const d of [-8, 8]) this.osc('sawtooth', f, at, at + length + 0.8, low, d);
        return;
      }
      case 'bass': {
        const g = this.envelope(at, 0.012, length * 0.75, 0.12, v * 0.3);
        const low = this.filter('lowpass', 520, g);
        this.osc('triangle', f, at, at + length + 0.2, low);
        this.osc('square', f, at, at + length + 0.2, low, 4);
        return;
      }
      case 'pluck': {
        const g = this.envelope(at, 0.004, 0.01, Math.max(0.18, length * 0.7), v * 0.24, 0.5);
        this.osc('triangle', f, at, at + length + 0.4, g);
        return;
      }
      case 'brass': {
        const g = this.envelope(at, 0.03, length * 0.6, 0.15, v * 0.14, 0.1);
        const low = this.filter('lowpass', 500, g);
        low.frequency.setValueAtTime(500, at);
        low.frequency.linearRampToValueAtTime(2400, at + 0.06);
        for (const d of [-6, 6]) this.osc('sawtooth', f, at, at + length + 0.2, low, d);
        return;
      }
      case 'lead': return this.sing(this.flavour.lead, f, at, length, v);
      case 'kick': return this.thump(at, 130, 45, 0.16, v * 0.55);
      case 'drum': {
        this.thump(at, 95, 52, 0.4, v * 0.45);
        return this.hiss(at, 0.12, 'lowpass', 500, v * 0.18);
      }
      case 'snare': {
        this.thump(at, 220, 160, 0.08, v * 0.16);
        return this.hiss(at, 0.13, 'highpass', 1600, v * 0.22);
      }
      case 'hat': return this.hiss(at, 0.04, 'highpass', 7500, v * 0.2);
    }
  }

  private sing(lead: Lead, f: number, at: number, length: number, v: number): void {
    const end = at + length + 0.6;
    if (lead === 'bell') {
      const g = this.envelope(at, 0.004, 0.02, Math.max(0.5, length), v * 0.2, 0.55);
      this.osc('sine', f, at, end + length, g);
      const high = this.ctx.createGain();
      high.gain.value = 0.25;
      high.connect(g);
      this.osc('sine', f * 2.76, at, at + 0.35, high);
      return;
    }
    const shape: Record<Exclude<Lead, 'bell'>, { type: OscillatorType; cut: number; attack: number; peak: number }> = {
      flute: { type: 'triangle', cut: 2600, attack: 0.06, peak: 0.24 },
      reed: { type: 'square', cut: 1700, attack: 0.04, peak: 0.11 },
      horn: { type: 'sawtooth', cut: 1300, attack: 0.07, peak: 0.14 },
      strings: { type: 'sawtooth', cut: 2100, attack: 0.12, peak: 0.12 },
    };
    const s = shape[lead];
    const g = this.envelope(at, s.attack, length * 0.85, 0.2, v * s.peak, 0.4);
    const low = this.filter('lowpass', s.cut, g);
    const wobble = this.ctx.createGain();
    wobble.gain.setValueAtTime(0, at);
    wobble.gain.linearRampToValueAtTime(9, at + Math.min(0.5, length));
    this.osc('sine', 5.2, at, end, wobble);
    for (const d of lead === 'strings' ? [-7, 7] : [0]) wobble.connect(this.osc(s.type, f, at, end, low, d).detune);
  }
}
