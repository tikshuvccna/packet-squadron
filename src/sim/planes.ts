/** The player's planes: how each one flies, what it carries and what opens it. Pure data. */
import { CHAPTERS, STEPS, type Done } from '../campaign';
import { TRAINER, type PlaneParams } from './flight';
import type { RegionId } from './regions';

export interface Loadout { hp: number; gun: number; missiles: number; bombs: number }
/** A plane opens when a chapter is finished, or after this many mini-games passed on hard. */
export type Need = null | { chapter: RegionId } | { hard: number };
export interface PlaneDef { id: string; name: string; params: Omit<PlaneParams, 'gearHeight'>; load: Loadout; need: Need }

const P = (thrust: number, maxSpeed: number, stall: number, rotate: number, rollRate: number, pitchRate: number) =>
  ({ thrust, maxSpeed, stall, rotate, rollRate, pitchRate });
const L = (hp: number, gun: number, missiles: number, bombs: number): Loadout => ({ hp, gun, missiles, bombs });
const after = (chapter: RegionId): Need => ({ chapter });

export const PLANES: PlaneDef[] = [
  { id: 'plane_trainer', name: 'מטוס אימון', params: TRAINER, load: L(100, 500, 8, 4), need: null },
  { id: 'plane_fighter', name: 'מטוס יירוט', params: P(13, 230, 40, 48, 2.9, 1.2), load: L(110, 600, 10, 4), need: after('israel') },
  { id: 'plane_delta', name: 'דלתא', params: P(12.5, 215, 38, 46, 3.2, 1.35), load: L(110, 700, 10, 5), need: after('egypt') },
  { id: 'plane_strike', name: 'מטוס תקיפה', params: P(9, 160, 36, 45, 1.8, 0.85), load: L(150, 600, 9, 10), need: after('france') },
  { id: 'plane_twin', name: 'קרב כבד', params: P(14, 240, 43, 52, 2.5, 1.1), load: L(160, 700, 12, 6), need: after('london') },
  { id: 'plane_swing', name: 'כנפיים מתקפלות', params: P(13, 235, 40, 50, 2.3, 1.05), load: L(150, 800, 12, 7), need: after('usa') },
  { id: 'plane_elite', name: 'מטוס העל', params: P(16, 270, 40, 50, 3, 1.3), load: L(180, 900, 14, 8), need: after('japan') },
  { id: 'plane_classic', name: 'קלאסי', params: P(8, 150, 33, 40, 2.6, 1.05), load: L(120, 900, 8, 5), need: { hard: 2 } },
  { id: 'plane_vtol', name: 'המראה אנכית', params: P(11, 190, 28, 34, 2.4, 1.1), load: L(140, 700, 11, 7), need: { hard: 4 } },
];

export function planeOpen(plane: PlaneDef, done: Done, open: boolean): boolean {
  const need = plane.need;
  if (open || !need) return true;
  if ('hard' in need) return STEPS.filter((s) => s.game && (done[s.id] ?? 0) >= 3).length >= need.hard;
  const chapter = CHAPTERS.find((c) => c.id === need.chapter)!;
  return chapter.steps.every((s) => s.optional || !!done[s.id]);
}

export function needText(need: Need): string {
  if (!need) return '';
  if ('hard' in need) return `נפתח אחרי ${need.hard} משחקים ברמה קשה`;
  return `נפתח בסיום פרק ${CHAPTERS.find((c) => c.id === need.chapter)!.name}`;
}
