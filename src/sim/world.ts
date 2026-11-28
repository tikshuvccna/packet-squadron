/** The open world of one region: the mission beacons, the next goal, hidden knowledge cards, the landmark album and
 *  the routing gate. Pure: it reads the saved progress and tells what was touched. */
import { Vector3 } from 'three';
import { CHAPTERS, chapterDone, openBonus, STEPS, unlocked, type Done, type Step } from '../campaign';
import { LESSONS, type LessonId } from '../lessons';
import type { Question } from '../lessons/types';
import { isBonus, type RegionId } from './regions';
import { GATE_AT, REGION_STORY, STORY, type AlbumSpot } from './story';
import { place } from './tasks';
import { APPROACH } from './mission';

export type BeaconKind = 'story' | 'side' | 'gate' | 'land';

export interface Beacon {
  id: string;                 // step id, or 'gate' / 'land'
  kind: BeaconKind;
  name: string; place: string; note: string;
  pos: Vector3;
  step: Step | null; index: number;
  open: boolean;              // can be started now
  done: boolean;
}

/** ready: the lesson it asks about is learnt (before that the card is not shown). */
export interface Card { id: string; pos: Vector3; hint: string; question: Question; found: boolean; lesson: LessonId; ready: boolean }

export interface World {
  region: RegionId;
  beacons: Beacon[];
  picked: string | null;      // what the arrow points at
  cards: Card[];
  album: (AlbumSpot & { have: boolean })[];
  gate: Vector3;
}

export const BEACON_RADIUS = 110, BEACON_HEIGHT = 170, CARD_RADIUS = 130, GATE_RADIUS = 80;

const size = (q: Question) => q.q.length + q.options.join('').length;
/** A lesson's quiz from the shortest question to the longest (ties in the lesson's order). */
const byLength = (lesson: LessonId) => [...LESSONS[lesson].quiz].map((q, i) => ({ q, i }))
  .sort((a, b) => size(a.q) - size(b.q) || a.i - b.i);

/** The lesson of a region of the story. */
const lessonOf = (region: RegionId): LessonId => STEPS.find((s) => s.chapter === region && s.lesson)!.lesson!;

/** The questions of the region's cards, always the same: the three shortest of its lesson; in a bonus region a review
 *  question from each card's own lesson (the fourth shortest, so not one of the story's cards). */
export function cardQuestions(region: RegionId): Question[] {
  if (isBonus(region)) return REGION_STORY[region].cards.map((c) => byLength(c.lesson!)[3]!.q);
  return byLength(lessonOf(region)).slice(0, 3).sort((a, b) => a.i - b.i).map(({ q }) => q);
}

export interface Saved { done: Done; open: boolean; cards: string[]; album: string[] }

export function createWorld(region: RegionId, saved: Saved): World {
  const questions = cardQuestions(region);
  const story = REGION_STORY[region];
  const world: World = {
    region, beacons: [], picked: null,
    cards: story.cards.map((c, i) => ({ id: c.id, pos: place(c.at), hint: c.hint, question: questions[i % questions.length]!,
      found: saved.cards.includes(c.id), lesson: c.lesson ?? lessonOf(region), ready: false })),
    album: story.album.map((a) => ({ ...a, have: saved.album.includes(a.id) })),
    gate: place(GATE_AT),
  };
  refresh(world, saved);
  return world;
}

/** Rebuild the beacons after the progress changed. */
export function refresh(world: World, saved: Saved): void {
  const beacons: Beacon[] = [];
  STEPS.forEach((step, index) => {
    if (step.chapter !== world.region) return;
    const story = STORY[step.id];
    if (!story) return;
    beacons.push({ id: step.id, kind: step.optional ? 'side' : 'story', name: step.name, place: story.place, note: step.note,
      pos: place(story.at), step, index, open: unlocked(saved.done, saved.open, index), done: !!saved.done[step.id] });
  });
  const leave = regionsOpen(saved.done, saved.open).length > 1;
  beacons.push({ id: 'gate', kind: 'gate', name: 'שער הניתוב', place: 'דרום-מזרח לבסיס', note: 'מעבר לאזור אחר',
    pos: world.gate.clone(), step: null, index: -1, open: leave, done: false });
  beacons.push({ id: 'land', kind: 'land', name: 'נחיתה בבסיס', place: 'המסלול', note: 'תיקון וחימוש',
    pos: APPROACH.clone(), step: null, index: -1, open: true, done: false });
  world.beacons = beacons;
  const learnt = (lesson: LessonId) => saved.open || STEPS.some((s) => s.lesson === lesson && !!saved.done[s.id]);
  for (const card of world.cards) {
    card.found = saved.cards.includes(card.id);
    card.ready = learnt(card.lesson);
  }
  for (const a of world.album) a.have = saved.album.includes(a.id);
  if (world.picked && !beacons.some((b) => b.id === world.picked && b.open)) world.picked = null;
}

/** Regions the player may fly to: a region opens when the story before it is done; a bonus region by stars. */
export function regionsOpen(done: Done, open: boolean): RegionId[] {
  return [...CHAPTERS.filter((c, i) => open || i === 0 || chapterDone(done, CHAPTERS[i - 1]!.id)).map((c) => c.id),
    ...openBonus(done, open)];
}

/** The next story goal in this region: the first story mission open and not done; else the gate when the region is
 *  done and another one is open; else null. */
export function nextGoal(world: World, done: Done): Beacon | null {
  // a bonus region has no story: the next of its missions not flown yet
  if (isBonus(world.region)) return world.beacons.find((b) => b.kind === 'side' && b.open && !b.done) ?? null;
  const story = world.beacons.find((b) => b.kind === 'story' && b.open && !b.done);
  if (story) return story;
  const gate = world.beacons.find((b) => b.id === 'gate');
  const next = CHAPTERS[CHAPTERS.findIndex((c) => c.id === world.region) + 1];
  if (gate?.open && chapterDone(done, world.region) && next && !chapterDone(done, next.id)) return gate;
  return null;
}

/** What the arrow points at: the player's pick, else the next goal. */
export function target(world: World, done: Done): Beacon | null {
  return world.beacons.find((b) => b.id === world.picked) ?? nextGoal(world, done);
}

/** Beacons drawn in the world: open missions not done yet, plus whatever is picked, plus the gate when it leads on. */
export function shown(world: World): Beacon[] {
  return world.beacons.filter((b) => b.kind !== 'land' && b.open && (!b.done || b.id === world.picked));
}

/** A beacon is entered by flying into its column of light. */
export function entered(world: World, pos: Vector3): Beacon | null {
  for (const b of shown(world)) {
    const radius = b.kind === 'gate' ? GATE_RADIUS : BEACON_RADIUS;
    if (Math.hypot(pos.x - b.pos.x, pos.z - b.pos.z) < radius && Math.abs(pos.y - b.pos.y) < (b.kind === 'gate' ? 90 : BEACON_HEIGHT)) {
      return b;
    }
  }
  return null;
}

export function cardTouched(world: World, pos: Vector3): Card | null {
  return world.cards.find((c) => c.ready && !c.found && c.pos.distanceTo(pos) < CARD_RADIUS) ?? null;
}

/** A famous place joins the album when the plane flies close to it. */
export function albumNear(world: World, pos: Vector3): World['album'][number] | null {
  return world.album.find((a) => !a.have && Math.hypot(pos.x - a.x, pos.z - a.z) < a.reach && pos.y < 1400) ?? null;
}
