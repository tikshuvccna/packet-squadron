/** The workshop: plane and weapon upgrades bought with credits. Pure and deterministic (no luck). Every level changes
 *  something the player can see or feel, also in easy mode, and none is ever needed to finish a mission.
 *  Nothing learning-related is for sale: no answers, no hints, no help telling friend from foe, no extra time before
 *  a lesson. That is also why there is no fuel tank: fuel only sets the lesson clock, and that clock is not for sale. */
import type { PlaneParams } from './flight';
import { EASY } from './flight';
import type { Loadout } from './planes';

export type UpgradeId = 'engine' | 'armour' | 'agility' | 'radar' | 'flares' | 'gun' | 'airMissile' | 'groundMissile'
  | 'rockets' | 'bombs';
export type Levels = Partial<Record<UpgradeId, number>>;

export interface UpgradeDef {
  id: UpgradeId;
  group: 'plane' | 'weapon';
  name: string;
  what: string;                    // one short line: what it improves
  prices: [number, number, number];
  /** What the player gets at a level (0..3), in a few words, to compare now and next. */
  show: (level: number) => string;
}

export const MAX_LEVEL = 3;

/** Every number an upgrade changes. Level 0 is the game as it was before the workshop. */
export interface Arms {
  thrust: number; speed: number;        // multipliers of the plane's own engine numbers
  easyFast: number; easyAccel: number;  // easy mode: top speed it holds (m/s) and how fast it gets there
  hp: number;                           // multiplier of the plane's strength
  turn: number; easyTurn: number;       // multiplier of roll and pitch rates; easy-mode turn rate (rad/s)
  radar: number; lock: number; map: number;   // lock range (m), lock time multiplier, round-map range (m)
  flares: number;
  gunDamage: number; gunAmmo: number;
  missiles: number; missileTurn: number;
  groundDamage: number; groundBlast: number;
  rockets: number; rocketDamage: number; rocketBlast: number;
  bombs: number; bombDamage: number; bombBlast: number;
}

const ROCKETS = [0, 8, 12, 16], FLARES = [0, 2, 4, 6];

export function arms(levels: Levels = {}): Arms {
  const n = (id: UpgradeId) => level(levels, id);
  return {
    thrust: 1 + 0.12 * n('engine'), speed: 1 + 0.06 * n('engine'),
    easyFast: EASY.fast + 7 * n('engine'), easyAccel: 18 + 6 * n('engine'),
    hp: 1 + 0.2 * n('armour'),
    turn: 1 + 0.12 * n('agility'), easyTurn: EASY.turn * (1 + 0.16 * n('agility')),
    radar: 2200 + 500 * n('radar'), lock: 1 - 0.18 * n('radar'), map: 3600 + 1000 * n('radar'),
    flares: FLARES[n('flares')]!,
    gunDamage: 7 + 2 * n('gun'), gunAmmo: 150 * n('gun'),
    missiles: 2 * n('airMissile'), missileTurn: 2.6 + 0.5 * n('airMissile'),
    groundDamage: 110 + 45 * n('groundMissile'), groundBlast: 22 + 8 * n('groundMissile'),
    rockets: ROCKETS[n('rockets')]!, rocketDamage: 35 + 10 * n('rockets'), rocketBlast: 12 + 3 * n('rockets'),
    bombs: n('bombs'), bombDamage: 160 + 35 * n('bombs'), bombBlast: 55 + 12 * n('bombs'),
  };
}

const kmh = (ms: number) => Math.round(ms * 3.6);

export const UPGRADES: UpgradeDef[] = [
  { id: 'engine', group: 'plane', name: 'מנוע', what: 'מהירות ותאוצה, גם במצב קל', prices: [120, 220, 340],
    show: (l) => `${kmh(arms({ engine: l }).easyFast)} קמ״ש במצב קל · דחף +${l * 12}%` },
  { id: 'armour', group: 'plane', name: 'שריון', what: 'המטוס עומד ביותר פגיעות', prices: [100, 200, 320],
    show: (l) => `חוסן +${l * 20}%` },
  { id: 'agility', group: 'plane', name: 'זריזות', what: 'פניות חדות ומהירות יותר', prices: [100, 200, 320],
    show: (l) => `פנייה +${l * 16}%` },
  { id: 'radar', group: 'plane', name: 'מכ״ם', what: 'נעילה רחוקה ומהירה, מפה גדולה יותר', prices: [90, 180, 280],
    show: (l) => `נעילה עד ${(arms({ radar: l }).radar / 1000).toFixed(1)} ק״מ · מפה ${(arms({ radar: l }).map / 1000).toFixed(1)} ק״מ` },
  { id: 'flares', group: 'plane', name: 'נורים', what: 'מנתקים טיל שרודף אחריכם (Q)', prices: [120, 200, 300],
    show: (l) => (l ? `${FLARES[l]} נורים בכל טיסה` : 'אין נורים') },
  { id: 'gun', group: 'weapon', name: 'תותח', what: 'נזק לכל פגיעה ועוד כדורים', prices: [100, 200, 320],
    show: (l) => `נזק ${7 + 2 * l} · ${l ? `+${150 * l} כדורים` : 'כדורים רגיל'}` },
  { id: 'airMissile', group: 'weapon', name: 'טילי אוויר', what: 'עוד טילים, ופונים חד יותר אחרי המטרה', prices: [110, 210, 330],
    show: (l) => `+${2 * l} טילים · היגוי ${Math.round((arms({ airMissile: l }).missileTurn / 2.6) * 100)}%` },
  { id: 'groundMissile', group: 'weapon', name: 'טילי קרקע', what: 'טיל אל מטרת קרקע: נזק ופיצוץ גדולים', prices: [110, 210, 330],
    show: (l) => `נזק ${110 + 45 * l} · רדיוס ${22 + 8 * l} מ׳` },
  { id: 'rockets', group: 'weapon', name: 'רקטות', what: 'צרור רקטות ישרות למטרות קרקע (X)', prices: [150, 230, 340],
    show: (l) => (l ? `${ROCKETS[l]} רקטות · נזק ${35 + 10 * l}` : 'אין תרמיל רקטות') },
  { id: 'bombs', group: 'weapon', name: 'פצצות', what: 'עוד פצצה, ופיצוץ רחב יותר', prices: [90, 180, 280],
    show: (l) => `+${l} פצצות · רדיוס ${55 + 12 * l} מ׳` },
];

export const upgrade = (id: UpgradeId) => UPGRADES.find((u) => u.id === id)!;

export function level(levels: Levels, id: UpgradeId): number {
  const v = Math.floor(Number(levels[id] ?? 0));
  return Number.isFinite(v) ? Math.min(MAX_LEVEL, Math.max(0, v)) : 0;
}

/** Price of the next level, or null when already at the top. */
export function nextPrice(levels: Levels, id: UpgradeId): number | null {
  const l = level(levels, id);
  return l >= MAX_LEVEL ? null : upgrade(id).prices[l]!;
}

export type BuyResult = { ok: true; levels: Levels; credits: number } | { ok: false; why: 'max' | 'credits'; missing: number };

/** Buy the next level. Never touches anything but the credits and the levels. */
export function buy(levels: Levels, credits: number, id: UpgradeId): BuyResult {
  const price = nextPrice(levels, id);
  if (price === null) return { ok: false, why: 'max', missing: 0 };
  if (credits < price) return { ok: false, why: 'credits', missing: price - credits };
  return { ok: true, levels: { ...levels, [id]: level(levels, id) + 1 }, credits: credits - price };
}

/** Clean levels from a save: unknown names dropped, numbers clamped. */
export function cleanLevels(v: unknown): Levels {
  const out: Levels = {};
  if (!v || typeof v !== 'object') return out;
  for (const u of UPGRADES) {
    const l = level(v as Levels, u.id);
    if (l) out[u.id] = l;
  }
  return out;
}

export const totalCost = () => UPGRADES.reduce((sum, u) => sum + u.prices.reduce((a, b) => a + b, 0), 0);
export const spent = (levels: Levels) =>
  UPGRADES.reduce((sum, u) => sum + u.prices.slice(0, level(levels, u.id)).reduce((a, b) => a + b, 0), 0);

/** The plane's handling with the upgrades in. */
export function tunedParams<P extends Omit<PlaneParams, 'gearHeight'> | PlaneParams>(p: P, a: Arms): P {
  return { ...p, thrust: p.thrust * a.thrust, maxSpeed: p.maxSpeed * a.speed, rollRate: p.rollRate * a.turn,
    pitchRate: p.pitchRate * a.turn, easy: { fast: a.easyFast, accel: a.easyAccel, turn: a.easyTurn } };
}

/** What the plane carries with the upgrades in. */
export function tunedLoad(load: Loadout, a: Arms): Loadout {
  return { hp: Math.round(load.hp * a.hp), gun: load.gun + a.gunAmmo, missiles: load.missiles, bombs: load.bombs + a.bombs };
}
