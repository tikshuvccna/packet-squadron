import { Vector3 } from 'three';
import { describe, expect, it } from 'vitest';
import { ALL_CHAPTERS, BONUS, CHAPTERS, migrate, nextIndex, STEPS, unlocked, type Done } from '../campaign';
import { LESSONS } from '../lessons';
import type { RegionId } from './regions';
import { albumReward, cardReward, creditsFor, medalFor, medalReward, REWARD, stepReward } from './rewards';
import { REGION_STORY } from './story';
import { albumNear, cardQuestions, cardTouched, createWorld, entered, nextGoal, refresh, regionsOpen, shown, target } from './world';
import { hitsObstacle, setRegion } from './terrain';

const saved = (done: Done = {}, open = false) => ({ done, open, cards: [] as string[], album: [] as string[] });
const REGION_IDS = CHAPTERS.map((c) => c.id) as RegionId[];

describe('the open world', () => {
  it('starts a new pilot at the flight school, and every chapter has about five story missions and some side ones', () => {
    setRegion('israel');
    const w = createWorld('israel', saved());
    expect(nextGoal(w, {})?.id).toBe('israel-school');
    expect(shown(w).map((b) => b.id)).toEqual(['israel-school', 'israel-sea', 'israel-stunt', 'israel-carrier']);
    for (const c of CHAPTERS) {
      expect(c.steps.filter((s) => !s.optional).length, c.id).toBeGreaterThanOrEqual(5);
      expect(c.steps.filter((s) => s.optional).length, c.id).toBeGreaterThanOrEqual(2);
    }
  });
  it('a beacon is started by flying into it, but only when it is open', () => {
    setRegion('israel');
    const w = createWorld('israel', saved());
    const school = w.beacons.find((b) => b.id === 'israel-school')!, photo = w.beacons.find((b) => b.id === 'israel-photo')!;
    expect(entered(w, school.pos.clone().add(new Vector3(40, 30, 0)))?.id).toBe('israel-school');
    expect(entered(w, photo.pos)).toBeNull();
    refresh(w, saved({ 'israel-school': 1 }));
    expect(entered(w, photo.pos)?.id).toBe('israel-photo');
    // done missions are hidden unless picked again from the map
    expect(entered(w, school.pos)).toBeNull();
    w.picked = 'israel-school';
    expect(entered(w, school.pos)?.id).toBe('israel-school');
  });
  it('lessons gate the story: after the lesson comes its mini-game, then the next missions', () => {
    const done: Done = { 'israel-school': 1, 'israel-photo': 1 };
    setRegion('israel');
    const w = createWorld('israel', saved(done));
    expect(nextGoal(w, done)?.id).toBe('israel-lesson');
    expect(w.beacons.find((b) => b.id === 'israel-low')!.open).toBe(false);
    done['israel-lesson'] = 1;
    refresh(w, saved(done));
    expect(nextGoal(w, done)?.id).toBe('israel-game');
  });
  it('points to the routing gate once the region is done, and the gate opens the next region', () => {
    const done = Object.fromEntries(CHAPTERS[0]!.steps.filter((s) => !s.optional).map((s) => [s.id, 1]));
    setRegion('israel');
    const w = createWorld('israel', saved(done));
    expect(nextGoal(w, done)?.id).toBe('gate');
    expect(regionsOpen(done, false)).toEqual(['israel', 'egypt']);
    expect(entered(w, w.gate)?.id).toBe('gate');
    expect(regionsOpen({}, false)).toEqual(['israel']);
    expect(regionsOpen({}, true)).toEqual(ALL_CHAPTERS.map((c) => c.id));
    expect(regionsOpen({ 'israel-game': 3, 'egypt-game': 2 }, false)).toEqual(['israel', 'dubai']);
  });
  it('the map pick wins over the next goal', () => {
    setRegion('israel');
    const w = createWorld('israel', saved());
    w.picked = 'israel-stunt';
    expect(target(w, {})?.id).toBe('israel-stunt');
    w.picked = 'israel-low';           // not open yet: ignored after a refresh
    refresh(w, saved());
    expect(target(w, {})?.id).toBe('israel-school');
  });
  for (const id of REGION_IDS) {
    it(`${id}: three hidden cards with a question from the lesson, and an album of its famous places`, () => {
      setRegion(id);
      const lessonStep = STEPS.find((s) => s.chapter === id && s.lesson)!;
      // the cards wait for the lesson
      expect(createWorld(id, saved()).cards.some((c) => c.ready || cardTouched(createWorld(id, saved()), c.pos))).toBe(false);
      const w = createWorld(id, saved({ [lessonStep.id]: 1 }));
      expect(w.cards).toHaveLength(3);
      const lesson = LESSONS[lessonStep.lesson!];
      for (const card of w.cards) {
        expect(lesson.quiz).toContain(card.question);
        expect(hitsObstacle(card.pos.x, card.pos.y, card.pos.z, 30)).toBe(false);
        expect(cardTouched(w, card.pos)?.id).toBe(card.id);
      }
      expect(new Set(cardQuestions(id)).size).toBe(3);
      expect(w.album.length).toBeGreaterThanOrEqual(3);
      for (const a of REGION_STORY[id].album) {
        expect(a.fact.length).toBeLessThanOrEqual(70);
        expect(albumNear(w, new Vector3(a.x, 300, a.z))?.id).toBe(a.id);
      }
      // missions do not sit on top of each other
      const beacons = w.beacons.filter((b) => b.kind !== 'land');
      for (const a of beacons) for (const b of beacons) {
        if (a !== b && a.pos.distanceTo(b.pos) < 1) expect([a.step?.game, b.step?.game].every(Boolean)).toBe(true);
      }
      setRegion('israel');
    });
  }
});

describe('bonus regions', () => {
  for (const c of BONUS) {
    it(`${c.id}: review cards from the story's lessons, each waiting for its lesson, and an album of famous places`, () => {
      setRegion(c.id);
      const none = createWorld(c.id, saved());
      expect(none.cards).toHaveLength(3);
      expect(none.cards.every((x) => !x.ready && !cardTouched(none, x.pos))).toBe(true);
      const all = Object.fromEntries(STEPS.filter((s) => s.lesson).map((s) => [s.id, 1]));
      const w = createWorld(c.id, saved(all));
      const story = new Set(CHAPTERS.flatMap((r) => cardQuestions(r.id)));
      for (const card of w.cards) {
        expect(LESSONS[card.lesson].quiz).toContain(card.question);
        // a review question, not one of the story's own cards
        expect(story.has(card.question)).toBe(false);
        expect(hitsObstacle(card.pos.x, card.pos.y, card.pos.z, 30)).toBe(false);
        expect(Math.max(Math.abs(card.pos.x), Math.abs(card.pos.z))).toBeLessThan(10500);
        expect(cardTouched(w, card.pos)?.id).toBe(card.id);
      }
      // one lesson learnt: only its card shows
      const one = createWorld(c.id, saved({ [STEPS.find((s) => s.lesson === w.cards[0]!.lesson)!.id]: 1 }));
      expect(one.cards.map((x) => x.ready)).toEqual([true, false, false]);
      expect(new Set(w.cards.map((x) => x.lesson)).size).toBe(3);
      expect(w.album.length).toBeGreaterThanOrEqual(3);
      for (const a of REGION_STORY[c.id].album) {
        expect(a.fact.length).toBeLessThanOrEqual(70);
        expect(albumNear(w, new Vector3(a.x, 300, a.z))?.id).toBe(a.id);
      }
      // the arrow leads to the next bonus mission, never to the gate
      const open = { 'israel-game': 3, 'egypt-game': 3, 'france-game': 3, 'london-game': 3, 'usa-game': 1 };
      refresh(w, saved(open));
      expect(nextGoal(w, open)?.id).toBe(c.steps[0]!.id);
      const flown = Object.fromEntries(c.steps.map((s) => [s.id, 1]));
      refresh(w, saved({ ...open, ...flown }));
      expect(nextGoal(w, { ...open, ...flown })).toBeNull();
      setRegion('israel');
    });
  }
});

describe('rewards', () => {
  it('are fixed amounts, paid once per first time', () => {
    const lesson = STEPS.find((s) => s.lesson)!, game = STEPS.find((s) => s.game)!, story = STEPS.find((s) => s.task && !s.optional)!;
    const side = STEPS.find((s) => s.optional)!;
    expect(stepReward(lesson, 0, 1)).toBe(REWARD.lesson);
    expect(stepReward(lesson, 1, 1)).toBe(0);
    expect(stepReward(game, 0, 3)).toBe(REWARD.level[1] + REWARD.level[2] + REWARD.level[3]);
    expect(stepReward(game, 2, 2)).toBe(0);
    expect(stepReward(game, 1, 2)).toBe(REWARD.level[2]);
    expect(stepReward(story, 0, 1)).toBe(REWARD.story);
    expect(stepReward(side, 0, 1)).toBe(REWARD.side);
    expect(stepReward(story, 1, 1)).toBe(REWARD.replay);
    expect(cardReward(true)).toBeGreaterThan(cardReward(false));
    expect(albumReward()).toBe(REWARD.album);
  });
  it('medals pay up to gold once, whatever the order', () => {
    expect(medalFor(50, 60)).toBe('gold');
    expect(medalFor(70, 60)).toBe('silver');
    expect(medalFor(500, 60)).toBe('bronze');
    const one = medalReward(null, 'bronze') + medalReward('bronze', 'silver') + medalReward('silver', 'gold');
    expect(one).toBe(medalReward(null, 'gold'));
    expect(medalReward('gold', 'silver')).toBe(0);
  });
});

describe('old saves', () => {
  it('keep their progress: the new story steps they are past count as done', () => {
    const old: Done = { 'israel-school': 1, 'israel-lesson': 1, 'israel-game': 2, 'israel-raid': 1, 'egypt-lesson': 1 };
    const done = migrate(old);
    expect(done['israel-photo']).toBe(1);
    expect(done['israel-low']).toBe(1);
    expect(done['egypt-photo']).toBe(1);
    expect(done['egypt-escort']).toBeUndefined();
    expect(done['israel-stunt']).toBeUndefined();
    // the step they were about to play is still the next one
    expect(STEPS[nextIndex(done)]!.id).toBe('egypt-game');
    expect(unlocked(done, false, STEPS.findIndex((s) => s.id === 'egypt-game'))).toBe(true);
    expect(creditsFor(old)).toBe(REWARD.story * 2 + REWARD.lesson * 2 + REWARD.level[1] + REWARD.level[2]);
  });
  it('a side mission opens when its chapter begins', () => {
    const stunt = STEPS.findIndex((s) => s.id === 'egypt-stunt');
    expect(unlocked({}, false, stunt)).toBe(false);
    const israel = Object.fromEntries(CHAPTERS[0]!.steps.filter((s) => !s.optional).map((s) => [s.id, 1]));
    expect(unlocked(israel, false, stunt)).toBe(true);
    expect(unlocked({}, false, STEPS.findIndex((s) => s.id === 'israel-stunt'))).toBe(true);
  });
});
