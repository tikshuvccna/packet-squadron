/** What the player has already done, kept in this browser. Every field added later has a default, so old saves load. */
import { migrate, type Done } from './campaign';
import type { Assist } from './sim/flight';
import { creditsFor, type Medal } from './sim/rewards';
import { cleanLevels, type Levels } from './sim/upgrades';

export interface Progress {
  done: Done; open: boolean; assist: Assist; paint: number | null;
  plane: string;
  low: boolean | null;       // light graphics: null = decide by the device
  credits: number;           // earned by the rules in sim/rewards.ts
  cards: string[];           // knowledge cards found (ids from sim/story.ts)
  album: string[];           // famous places photographed
  best: Record<string, number>;   // best time in seconds per stunt course (step id)
  medals: Record<string, Medal>;  // best medal per stunt course
  seen: string[];            // story moments already told (intro, arrivals, hand-overs, ending)
  upgrades: Levels;          // bought in the hangar (sim/upgrades.ts); a save without them has none
  iff: string[];             // battles finished with every friend and foe told apart (paid once each)
  pilot: { sign: number; number: number } | null;   // call sign (sim/pilotCode.ts) and number, for the classmates board
  v: number;                 // 2 = the open world
}

const KEY = 'ps-progress';
const VERSION = 2;
const fresh = (): Progress => ({ done: {}, open: false, assist: 'easy', paint: null, plane: 'plane_trainer', low: null,
  credits: 0, cards: [], album: [], best: {}, medals: {}, seen: [], upgrades: {}, iff: [], pilot: null, v: VERSION });

/** Saves from before the six chapters used one flag per step. */
const OLD: Record<string, string> = { school: 'israel-school', lesson17: 'israel-lesson', gates: 'israel-game',
  strike: 'israel-raid', sea: 'israel-sea', egypt: 'egypt-tour', london: 'london-tour' };

/** A call sign and number from the save, or none when it is missing or broken. */
function pilotOf(v: unknown): Progress['pilot'] {
  const p = v as { sign?: unknown; number?: unknown } | null;
  const sign = Number(p?.sign), number = Number(p?.number);
  return Number.isInteger(sign) && sign >= 0 && sign < 32 && Number.isInteger(number) && number >= 1 && number <= 99
    ? { sign, number } : null;
}

const strings = (v: unknown) => (Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : []);

export function load(): Progress {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? '{}') as Partial<Progress> & Record<string, unknown>;
    let done: Done = { ...(saved.done ?? {}) };
    for (const [old, id] of Object.entries(OLD)) {
      const value = Number(saved[old] ?? 0);
      if (value) done[id] = Math.max(value, done[id] ?? 0);
    }
    const start = fresh();
    const old = (saved.v ?? 0) < VERSION;
    // a save from before the open world: the new story steps it is past count as done, and what it did pays
    if (old) done = migrate(done);
    return { done, open: !!saved.open, assist: saved.assist ?? start.assist, paint: saved.paint ?? null,
      plane: saved.plane ?? start.plane, low: saved.low ?? null,
      credits: old ? creditsFor(done) : Math.max(0, Number(saved.credits) || 0),
      cards: strings(saved.cards), album: strings(saved.album),
      best: typeof saved.best === 'object' && saved.best ? saved.best : {},
      medals: typeof saved.medals === 'object' && saved.medals ? saved.medals : {},
      seen: old && Object.keys(done).length ? ['intro'] : strings(saved.seen), upgrades: cleanLevels(saved.upgrades),
      iff: strings(saved.iff), pilot: pilotOf(saved.pilot), v: VERSION };
  } catch {
    return fresh();
  }
}

export function save(p: Progress): void {
  try {
    localStorage.setItem(KEY, JSON.stringify({ ...p, v: VERSION }));
  } catch { /* private window: progress lasts until the tab closes */ }
}
