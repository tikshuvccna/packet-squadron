/** The soundtrack as pure data: which notes sound on each sixteenth, for a mood over a region.
 *  The theme is written in scale steps, so every region plays it in its own colour. */
export type Mood = 'menu' | 'flight' | 'combat' | 'boss' | 'calm';
export type Voice = 'pad' | 'bass' | 'lead' | 'pluck' | 'brass' | 'kick' | 'snare' | 'hat' | 'drum';
export type Lead = 'flute' | 'reed' | 'horn' | 'strings' | 'bell';

/** `length` is in sixteenths, `midi` is ignored by the drums. */
export interface Note { voice: Voice; midi: number; length: number; volume: number }

export interface Flavour {
  root: number;                 // midi note of the home key
  scale: number[];              // seven steps in semitones
  easy: number[];               // chord progression (scale steps) of the open moods
  tense: number[];              // and of the fighting ones
  lead: Lead;
  steps: number;                // sixteenths in a bar of the open moods (12 = waltz)
  /** the only scale steps the melody may use */
  melody?: number[];
}

const MAJOR = [0, 2, 4, 5, 7, 9, 11], MINOR = [0, 2, 3, 5, 7, 8, 10];

export const FLAVOURS: Record<string, Flavour> = {
  israel: { root: 50, scale: [0, 2, 3, 5, 7, 9, 10], easy: [0, 3, 6, 0], tense: [0, 6, 3, 4], lead: 'flute', steps: 16 },
  egypt: { root: 52, scale: [0, 1, 4, 5, 7, 8, 10], easy: [0, 1, 0, 6], tense: [0, 3, 1, 0], lead: 'reed', steps: 16 },
  france: { root: 53, scale: MAJOR, easy: [0, 5, 1, 4], tense: [5, 3, 1, 4], lead: 'strings', steps: 12 },
  london: { root: 55, scale: [0, 2, 4, 5, 7, 9, 10], easy: [0, 6, 3, 0], tense: [0, 4, 6, 3], lead: 'horn', steps: 16 },
  usa: { root: 48, scale: MAJOR, easy: [0, 3, 5, 4], tense: [5, 3, 0, 4], lead: 'horn', steps: 16 },
  japan: { root: 57, scale: MINOR, easy: [0, 5, 0, 3], tense: [0, 5, 6, 0], lead: 'bell', steps: 16, melody: [0, 1, 2, 4, 5] },
  // the bonus regions: a dark desert mode, a bright open one, and a lilting 6/8 in harmonic minor
  dubai: { root: 50, scale: [0, 1, 3, 5, 7, 8, 10], easy: [0, 6, 5, 0], tense: [0, 1, 6, 0], lead: 'reed', steps: 16 },
  sydney: { root: 55, scale: [0, 2, 4, 6, 7, 9, 11], easy: [0, 1, 5, 4], tense: [5, 3, 0, 4], lead: 'flute', steps: 16 },
  rome: { root: 52, scale: [0, 2, 3, 5, 7, 8, 11], easy: [0, 3, 4, 0], tense: [0, 5, 4, 0], lead: 'strings', steps: 12 },
};

export const TEMPO: Record<Mood, number> = { menu: 88, flight: 100, combat: 134, boss: 146, calm: 72 };

export const stepsPerBar = (mood: Mood, f: Flavour) => (mood === 'combat' || mood === 'boss' || mood === 'calm' ? 16 : f.steps);

/** The squadron theme: eight bars of [sixteenth, scale step, length]. */
const THEME: [number, number, number][][] = [
  [[0, 0, 4], [4, 2, 2], [6, 4, 6], [12, 5, 4]],
  [[0, 4, 8], [8, 2, 4], [12, 1, 4]],
  [[0, 0, 4], [4, 2, 2], [6, 4, 6], [12, 7, 4]],
  [[0, 6, 6], [6, 4, 2], [8, 4, 8]],
  [[0, 7, 6], [6, 6, 2], [8, 5, 4], [12, 4, 4]],
  [[0, 5, 8], [8, 2, 8]],
  [[0, 3, 4], [4, 5, 4], [8, 4, 4], [12, 2, 4]],
  [[0, 1, 4], [4, 2, 4], [8, 0, 8]],
];

/** Midi note of a scale step; steps beyond the scale climb into the next octaves. */
export function pitch(f: Flavour, degree: number, octave = 0): number {
  const n = f.scale.length, o = Math.floor(degree / n);
  return f.root + f.scale[degree - o * n]! + 12 * (octave + o);
}

/** The nearest allowed melody step. */
function singable(f: Flavour, degree: number): number {
  if (!f.melody) return degree;
  for (let d = 0; d < 7; d++) {
    for (const c of [degree - d, degree + d]) if (f.melody.includes(((c % 7) + 7) % 7)) return c;
  }
  return degree;
}

export function chordAt(mood: Mood, f: Flavour, bar: number): number {
  const line = mood === 'combat' || mood === 'boss' ? f.tense : f.easy;
  // fighting moves a chord every bar, the rest breathe for two
  const held = mood === 'combat' || mood === 'boss' ? 1 : 2;
  return line[Math.floor(bar / held) % line.length]!;
}

/** Is the theme being played on this bar? Often in the menu, now and then in flight, as a short call in battle. */
export function themed(mood: Mood, bar: number): boolean {
  if (mood === 'menu') return bar % 16 < 8;
  if (mood === 'flight') return bar % 32 >= 8 && bar % 32 < 16;
  if (mood === 'combat' || mood === 'boss') return bar % 16 >= 8 && bar % 16 < 12;
  return false;
}

/** Everything that starts on sixteenth number `step` since the mood began. */
export function notesAt(mood: Mood, f: Flavour, step: number): Note[] {
  const per = stepsPerBar(mood, f), bar = Math.floor(step / per), at = step % per;
  const chord = chordAt(mood, f, bar);
  const out: Note[] = [];
  const add = (voice: Voice, midi: number, length: number, volume: number) => out.push({ voice, midi, length, volume });
  const tones = [chord, chord + 2, chord + 4, chord + 7];
  const fight = mood === 'combat' || mood === 'boss';

  // the pad holds the chord for the whole bar
  if (at === 0) {
    const level = fight ? 0.35 : mood === 'calm' ? 0.55 : 0.5;
    for (const d of [chord, chord + 2, chord + 4]) add('pad', pitch(f, d, 0), per, level);
    if (mood === 'boss' && bar % 4 === 3) add('pad', pitch(f, chord, 1) + 1, per, 0.22);
  }

  if (fight) {
    if (at % 2 === 0) add('bass', pitch(f, at % 8 === 6 ? chord + 4 : chord, -1), 2, at % 4 === 0 ? 0.75 : 0.5);
    if (at === 0 || at === 8 || (at === 6 && bar % 2 === 1)) add('kick', 0, 2, 0.9);
    if (at === 4 || at === 12) add('snare', 0, 2, 0.6);
    if (at % 2 === 0) add('hat', 0, 1, at % 4 === 2 ? 0.32 : 0.18);
    if (at === 0 || at === 10) for (const d of [chord, chord + 4]) add('brass', pitch(f, d, 0), at === 0 ? 5 : 3, 0.34);
    if (bar % 8 >= 4) add('pluck', pitch(f, tones[at % 4]!, 1), 1, 0.22);
    if (mood === 'boss' && (at === 3 || at === 11 || at === 14)) add('drum', 0, 3, 0.75);
    if (bar % 8 === 7 && at >= 12) add('snare', 0, 1, 0.25 + (at - 12) * 0.1);
  } else if (mood === 'calm') {
    if (at === 0) add('bass', pitch(f, chord, -1), per, 0.35);
    if (at === 4) add('pluck', pitch(f, tones[bar % 4]!, 1), 6, 0.3);
    if (at === 11 && bar % 2 === 0) add('pluck', pitch(f, tones[(bar + 2) % 4]!, 1), 5, 0.22);
  } else {
    const half = per / 2;
    if (at === 0) add('bass', pitch(f, chord, -1), half, 0.6);
    if (at === half) add('bass', pitch(f, per === 12 ? chord + 4 : chord, -1), half - 2, 0.45);
    if (per === 16 && at === 14 && bar % 2 === 1) add('bass', pitch(f, chord + 4, -1), 2, 0.35);
    // a rolling arpeggio: eighths in the menu, quarters in flight
    const gap = mood === 'menu' ? 2 : 4;
    if (at % gap === 2 % gap) add('pluck', pitch(f, tones[(at / gap + bar) % 4 | 0]!, 1), gap, 0.24);
    if (at === 0 && mood === 'flight' && bar >= 4) add('kick', 0, 2, 0.35);
    if (bar >= 4 && at % 4 === 2) add('hat', 0, 1, mood === 'flight' ? 0.13 : 0.08);
  }

  if (themed(mood, bar)) {
    const line = THEME[bar % THEME.length]!;
    for (const [when, degree, length] of line) {
      if (Math.round((when * per) / 16) !== at) continue;
      add('lead', pitch(f, singable(f, degree), 1), Math.max(1, Math.round((length * per) / 16)), fight ? 0.4 : 0.5);
    }
  }
  return out;
}
