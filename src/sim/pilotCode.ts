/** Comparing with classmates without any server: "my records" in a short pilot code with a checksum. A student sends
 *  the code to a friend, and pasting friends' codes builds a small table in this browser, a few categories apart (no
 *  one overall ranking). No names: a call sign from a fixed list and a number. Nothing leaves the browser.
 *  Pure and deterministic. The code is 25 letters and digits (Crockford's base 32, read without regard to case, dashes
 *  or spaces): a version, the pilot, the records and a CRC-12 check, so a typo or an edited code is refused. */
import { BONUS, CHAPTERS, chapterDone, MAX_STARS, stars, STEPS, type Done } from '../campaign';
import type { Medal } from './rewards';
import { REGION_STORY } from './story';

/** Call signs: birds of the land, one for each pilot, chosen in the hangar. */
export const CALL_SIGNS = ['נץ', 'עיט', 'בז', 'דרור', 'סנונית', 'ינשוף', 'שחף', 'חסידה', 'אנפה', 'תור', 'דוכיפת', 'פשוש',
  'זרזיר', 'שקנאי', 'זמיר', 'סלעית', 'חוחית', 'שלדג', 'עגור', 'כחל', 'קורא', 'נחליאלי', 'בולבול', 'צופית'];

export interface Pilot { sign: number; number: number }

/** The stunt courses of the six chapters, in order: their medals and best times travel in the code. */
export const COURSES = CHAPTERS.map((c) => `${c.id}-stunt`);

export interface Records {
  story: number;        // story steps done
  chapters: number;     // chapters finished
  stars: number;        // mini-game stars (easy 1, medium 2, hard 3)
  medals: number[];     // per course: 0 none, 1 bronze, 2 silver, 3 gold
  times: number[];      // per course: best time in seconds (2-second steps), 0 = not flown
  cards: number;        // knowledge cards found
  album: number;        // famous places in the album
  iff: number;          // battles with every disguise found and no shot at a friend
  bonus: number;        // bonus missions flown
}

const MEDAL: Record<Medal, number> = { bronze: 1, silver: 2, gold: 3 };
export const LIMITS = {
  story: STEPS.filter((s) => !s.optional).length, chapters: CHAPTERS.length, stars: MAX_STARS,
  cards: Object.values(REGION_STORY).reduce((n, r) => n + r.cards.length, 0),
  album: Object.values(REGION_STORY).reduce((n, r) => n + r.album.length, 0),
  iff: 31, bonus: BONUS.reduce((n, c) => n + c.steps.length, 0), time: 510,
};

interface Saved { done: Done; cards: string[]; album: string[]; best: Record<string, number>; medals: Record<string, Medal>;
  iff: string[] }

/** What a save has achieved, as it goes into the code. */
export function recordsOf(p: Saved): Records {
  const count = (list: string[]) => new Set(list).size;
  return {
    story: STEPS.filter((s) => !s.optional && p.done[s.id]).length,
    chapters: CHAPTERS.filter((c) => chapterDone(p.done, c.id)).length,
    stars: stars(p.done),
    medals: COURSES.map((id) => (p.medals[id] ? MEDAL[p.medals[id]!] ?? 0 : 0)),
    times: COURSES.map((id) => (p.best[id] && p.best[id]! > 0 ? Math.min(LIMITS.time, Math.max(2, Math.round(p.best[id]! / 2) * 2)) : 0)),
    cards: Math.min(LIMITS.cards, count(p.cards)), album: Math.min(LIMITS.album, count(p.album)),
    iff: Math.min(LIMITS.iff, count(p.iff)),
    bonus: BONUS.reduce((n, c) => n + c.steps.filter((s) => p.done[s.id]).length, 0),
  };
}

export const pilotName = (p: Pilot) => `${CALL_SIGNS[p.sign] ?? '?'} ${p.number}`;
export const samePilot = (a: Pilot, b: Pilot) => a.sign === b.sign && a.number === b.number;

const VERSION = 1, LENGTH = 25;
const ALPHABET = '0123456789ABCDEFGHJKMNPQRSTVWXYZ';

/** The fields in order, with their width in bits. */
function fields(pilot: Pilot, r: Records): [number, number][] {
  return [[VERSION, 3], [pilot.sign, 5], [pilot.number, 7], [r.story, 6], [r.stars, 5], [r.chapters, 3],
    ...r.medals.map((m): [number, number] => [m, 2]), ...r.times.map((t): [number, number] => [t / 2, 8]),
    [r.cards, 6], [r.album, 6], [r.iff, 5], [r.bonus, 5]];
}

/** CRC-12 (polynomial 0x80F) of a list of bits: catches any typo of one or two neighbouring letters. */
function crc12(bits: number[]): number {
  let crc = 0;
  for (const b of bits) {
    const top = ((crc >> 11) & 1) ^ b;
    crc = (crc << 1) & 0xfff;
    if (top) crc ^= 0x80f;
  }
  return crc;
}

const toBits = (value: number, width: number) => Array.from({ length: width }, (_, i) => (value >> (width - 1 - i)) & 1);

/** The pilot code: 25 characters in five groups. */
export function encode(pilot: Pilot, r: Records): string {
  const bits = fields(pilot, r).flatMap(([v, w]) => toBits(Math.max(0, Math.min(2 ** w - 1, Math.round(v))), w));
  bits.push(...toBits(crc12(bits), 12));
  while (bits.length < LENGTH * 5) bits.push(0);
  let out = '';
  for (let i = 0; i < LENGTH; i++) out += ALPHABET[parseInt(bits.slice(i * 5, i * 5 + 5).join(''), 2)];
  return out.match(/.{5}/g)!.join('-');
}

export type Decoded = { ok: true; pilot: Pilot; records: Records; code: string } | { ok: false; why: string };

export const WHY = {
  empty: 'הדביקו כאן קוד טייס של חבר או חברה.',
  length: 'קוד טייס הוא 25 אותיות ומספרים. בדקו שהעתקתם את כולו.',
  letters: 'בקוד יש סימן שלא שייך אליו. העתיקו אותו שוב.',
  check: 'הקוד לא עבר את הבדיקה. אולי נפלה טעות בהעתקה? בקשו אותו שוב.',
  version: 'הקוד הזה מגרסה אחרת של המשחק.',
};

/** Read a code; anything mistyped or edited is refused with a kind word. */
export function decode(text: string): Decoded {
  const clean = text.toUpperCase().replace(/[\s\-_.]/g, '').replace(/O/g, '0').replace(/[IL]/g, '1');
  if (!clean) return { ok: false, why: WHY.empty };
  if (clean.length !== LENGTH) return { ok: false, why: WHY.length };
  const values = [...clean].map((ch) => ALPHABET.indexOf(ch));
  if (values.some((v) => v < 0)) return { ok: false, why: WHY.letters };
  const bits = values.flatMap((v) => toBits(v, 5));
  let at = 0;
  const read = (w: number) => {
    const v = parseInt(bits.slice(at, at + w).join(''), 2);
    at += w;
    return v;
  };
  const version = read(3);
  const pilot: Pilot = { sign: read(5), number: read(7) };
  const story = read(6), starsGot = read(5), chapters = read(3);
  const medals = COURSES.map(() => read(2));
  const times = COURSES.map(() => read(8) * 2);
  const r: Records = { story, stars: starsGot, chapters, medals, times, cards: read(6), album: read(6), iff: read(5), bonus: read(5) };
  const payload = at;
  const check = read(12);
  if (crc12(bits.slice(0, payload)) !== check || bits.slice(at).some(Boolean)) return { ok: false, why: WHY.check };
  if (version !== VERSION) return { ok: false, why: WHY.version };
  // numbers no game can reach mean the code was edited
  const sane = pilot.sign < CALL_SIGNS.length && pilot.number >= 1 && pilot.number <= 99 && r.story <= LIMITS.story
    && r.chapters <= LIMITS.chapters && r.stars <= LIMITS.stars && r.cards <= LIMITS.cards && r.album <= LIMITS.album
    && r.bonus <= LIMITS.bonus && r.medals.every((m, i) => (m === 0) === (r.times[i] === 0));
  if (!sane) return { ok: false, why: WHY.check };
  return { ok: true, pilot, records: r, code: encode(pilot, r) };
}

/** A friend in the local table; `before`: their records from the code pasted before this one (for improvement). */
export interface Friend { pilot: Pilot; records: Records; before?: Records }

/** Add a pasted code to the table: a new friend, or a newer code of one already there. */
export function addFriend(friends: Friend[], text: string, me: Pilot | null):
  { friends: Friend[]; ok: boolean; message: string } {
  const d = decode(text);
  if (!d.ok) return { friends, ok: false, message: d.why };
  if (me && samePilot(d.pilot, me)) return { friends, ok: false, message: 'זה הקוד שלכם. שלחו אותו לחברים, והדביקו כאן את שלהם.' };
  const name = pilotName(d.pilot);
  const i = friends.findIndex((f) => samePilot(f.pilot, d.pilot));
  if (i < 0) {
    if (friends.length >= 40) return { friends, ok: false, message: 'הטבלה מלאה (40). מחקו מישהו כדי להוסיף.' };
    return { friends: [...friends, { pilot: d.pilot, records: d.records }], ok: true, message: `${name} נוסף לטבלה!` };
  }
  const old = friends[i]!;
  if (encode(old.pilot, old.records) === d.code) return { friends, ok: false, message: `הקוד של ${name} כבר בטבלה.` };
  const next = [...friends];
  next[i] = { pilot: d.pilot, records: d.records, before: old.records };
  const gains = improvement(old.records, d.records);
  return { friends: next, ok: true, message: gains.length ? `${name} עודכן. השתפר ב: ${gains.join(', ')}` : `${name} עודכן.` };
}

export const removeFriend = (friends: Friend[], pilot: Pilot) => friends.filter((f) => !samePilot(f.pilot, pilot));

export interface Category {
  id: string; name: string;
  /** The number compared (higher is better); null: nothing to show yet. */
  value: (r: Records) => number | null;
  text: (r: Records) => string;
}

const clock = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
const courseName = (i: number) => CHAPTERS[i]!.name;

/** Separate categories, so everyone is good at something: no single overall ranking. */
export const CATEGORIES: Category[] = [
  { id: 'story', name: 'הסיפור', value: (r) => r.story, text: (r) => `${r.chapters}/${LIMITS.chapters} פרקים · ${r.story} משימות` },
  { id: 'stars', name: 'כוכבי אימון', value: (r) => r.stars, text: (r) => `${r.stars} ★` },
  { id: 'medals', name: 'מדליות פעלולים', value: (r) => r.medals.reduce((a, b) => a + b, 0),
    text: (r) => `${r.medals.filter((m) => m === 3).length} זהב · ${r.medals.filter((m) => m === 2).length} כסף · ${r.medals.filter((m) => m === 1).length} ארד` },
  ...COURSES.map((_, i): Category => ({ id: `time${i}`, name: `זמן: ${courseName(i)}`,
    // faster is better: the value is the time taken away from the limit
    value: (r) => (r.times[i] ? LIMITS.time - r.times[i]! : null), text: (r) => (r.times[i] ? clock(r.times[i]!) : 'עוד לא טסו') })),
  { id: 'cards', name: 'קלפי ידע', value: (r) => r.cards, text: (r) => `${r.cards}/${LIMITS.cards}` },
  { id: 'album', name: 'אלבום', value: (r) => r.album, text: (r) => `${r.album}/${LIMITS.album}` },
  { id: 'iff', name: 'זיהוי מושלם', value: (r) => r.iff, text: (r) => `${r.iff} קרבות` },
  { id: 'bonus', name: 'משימות בונוס', value: (r) => r.bonus, text: (r) => `${r.bonus}/${LIMITS.bonus}` },
];

/** Where a pilot got better since their previous records, in a few words. */
export function improvement(before: Records, now: Records): string[] {
  const out: string[] = [];
  for (const c of CATEGORIES) {
    const a = c.value(before), b = c.value(now);
    if (b !== null && (a === null || b > a)) out.push(c.name);
  }
  return out;
}

export interface Row { name: string; me: boolean; text: string; value: number; best: boolean; better: boolean }

/** One category's table: everyone with something to show, best first, without place numbers. `best` marks the top
 *  value (shared by everyone who has it); `better`: improved since their previous code (or, for me, since I last
 *  looked). */
export function table(category: Category, me: { pilot: Pilot | null; records: Records; before?: Records }, friends: Friend[]): Row[] {
  const rows: Row[] = [];
  const add = (name: string, isMe: boolean, r: Records, before?: Records) => {
    const v = category.value(r);
    if (v === null) return;
    const old = before ? category.value(before) : null;
    rows.push({ name, me: isMe, text: category.text(r), value: v, best: false, better: !!before && (old === null || v > old) });
  };
  add(me.pilot ? `${pilotName(me.pilot)} (אתם)` : 'אתם', true, me.records, me.before);
  for (const f of friends) add(pilotName(f.pilot), false, f.records, f.before);
  rows.sort((a, b) => b.value - a.value || Number(b.me) - Number(a.me) || a.name.localeCompare(b.name, 'he'));
  const top = rows[0]?.value;
  for (const r of rows) r.best = rows.length > 1 && r.value === top && r.value > 0;
  return rows;
}
