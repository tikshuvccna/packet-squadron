/** Credits: every earning rule of the game in one place. Pure and deterministic (no luck, nothing for sale).
 *  A later upgrade shop spends progress.credits; it must never take away progress. */
import { STEPS, type Done, type Step } from '../campaign';

export type Medal = 'gold' | 'silver' | 'bronze';

export const REWARD = {
  story: 100,              // a story mission, the first time
  side: 60,                // a side mission, the first time
  replay: 15,              // any flight mission flown again
  lesson: 150,             // a lesson passed, the first time
  level: { 1: 50, 2: 80, 3: 120 } as Record<1 | 2 | 3, number>,   // a mini-game level reached for the first time
  card: 30,                // a knowledge card answered right at the first try
  cardRetry: 15,           // answered right after a mistake
  album: 20,               // a famous place added to the album
  medal: { bronze: 10, silver: 30, gold: 60 } as Record<Medal, number>,   // best medal on a stunt course (paid up to)
  iff: 25,                 // a battle where every disguised drone was found and no shot went at one of ours (once each)
};

/** What finishing a step pays, given its saved value before and after (a mini-game's value is its best level). */
export function stepReward(step: Step, before: number, after: number): number {
  if (step.lesson) return before ? 0 : REWARD.lesson;
  if (step.game) {
    let sum = 0;
    for (const level of [1, 2, 3] as const) if (level > before && level <= after) sum += REWARD.level[level];
    return sum;
  }
  if (before) return REWARD.replay;
  return step.optional ? REWARD.side : REWARD.story;
}

export const cardReward = (firstTry: boolean) => (firstTry ? REWARD.card : REWARD.cardRetry);
export const albumReward = () => REWARD.album;
export const iffReward = () => REWARD.iff;

const ORDER: Medal[] = ['bronze', 'silver', 'gold'];

/** A better medal pays the difference to the one already held, so the total per course is at most the gold value. */
export function medalReward(had: Medal | null, now: Medal): number {
  if (had && ORDER.indexOf(had) >= ORDER.indexOf(now)) return 0;
  return REWARD.medal[now] - (had ? REWARD.medal[had] : 0);
}

/** Medal for a time on a course whose par time is `par` seconds. Finishing always earns at least bronze. */
export const medalFor = (seconds: number, par: number): Medal =>
  seconds <= par ? 'gold' : seconds <= par * 1.3 ? 'silver' : 'bronze';

/** What a save from before credits existed has earned already (cards, album and medals did not exist then). */
export function creditsFor(done: Done): number {
  return STEPS.reduce((sum, s) => sum + (done[s.id] ? stepReward(s, 0, done[s.id]!) : 0), 0);
}
