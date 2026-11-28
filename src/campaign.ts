/** The campaign: six chapters, one per lesson of unit 6, each over its own region. Pure data.
 *  The order of STEPS is the story order. Required steps are the story (yellow beacons in the world), optional steps
 *  are side missions (purple). Where each step waits in the world, and what is said, is in sim/story.ts. */
import type { LessonId } from './lessons';
import type { MissionKind } from './sim/mission';
import { BONUS_IDS, isBonus, type BonusRegion, type RegionId } from './sim/regions';

export type GameId = 'rings17' | 'tower18' | 'sky19' | 'radio20' | 'junction21' | 'radar22';

export interface Step {
  id: string; chapter: RegionId; name: string; note: string;
  lesson?: LessonId; game?: GameId;
  mission?: MissionKind;                  // a battle or a ring route that existed before the open world
  task?: 'photo' | 'escort' | 'drop' | 'low' | 'course' | 'stunt' | 'waves' | 'carrier';   // the newer kinds of flight missions
  optional?: boolean;                     // a side mission: does not have to be done before what comes after it
}

export const GAMES: Record<GameId, { name: string; note: string; paint: string; colour: number; how: string }> = {
  rings17: { name: 'טבעות הרשת', note: 'עוברים רק בכתובת מהרשת שלכם', paint: 'זהב', colour: 0xd9a62a,
    how: 'עברו רק בטבעת שכתובתה ברשת שלכם' },
  tower18: { name: 'מגדל הפיקוח', note: 'מנחיתים כל מטוס במסלול הנכון', paint: 'אדום', colour: 0xb8342b,
    how: 'לחצו על המסלול לפני שייגמר הדלק' },
  sky19: { name: 'חלוקת שמיים', note: 'מחלקים את השמיים לתתי-רשתות', paint: 'תכלת', colour: 0x3aa8d8,
    how: 'בחרו את האזור או את הכתובות' },
  radio20: { name: 'קריאה בקשר', note: 'בקשות ARP ותשובות', paint: 'ירוק', colour: 0x2f9a5a, how: 'על מי שואלים, ולאן שולחים' },
  junction21: { name: 'צומת שמיים', note: 'טסים ביציאה שהנתב היה בוחר', paint: 'סגול', colour: 0x7a4fb5,
    how: 'עברו בטבעת של היציאה הנכונה לפי הטבלה' },
  radar22: { name: 'בלש המכ״ם', note: 'מוצאים את הקפיצה השבורה', paint: 'שחור', colour: 0x2b2f36,
    how: 'בדקו בחוכמה: מספר הפינגים מוגבל' },
};

export type Chapter = { id: RegionId; name: string; steps: Step[]; bonus?: boolean };
type Fly = [id: string, name: string, note: string, task: NonNullable<Step['task']>];

const fly = (chapter: RegionId, [id, name, note, task]: Fly, optional = false): Step =>
  ({ id: `${chapter}-${id}`, chapter, name, note, task, ...(optional ? { optional } : {}) });

/** before: story missions before the lesson; after: after the mini-game, before the battle; side: side missions. */
function chapter(id: RegionId, name: string, lesson: LessonId, title: string, game: GameId, battle: [string, string],
  before: Fly[], after: Fly[], side: Fly[]): Chapter {
  const steps: Step[] = [
    ...before.map((f) => fly(id, f)),
    { id: `${id}-lesson`, chapter: id, name: `תדריך: ${title}`, note: 'שיעור, הדמיות וחידון', lesson },
    { id: `${id}-game`, chapter: id, name: GAMES[game].name, note: GAMES[game].note, game },
    ...after.map((f) => fly(id, f)),
    { id: `${id}-raid`, chapter: id, name: battle[0], note: battle[1], mission: 'raid' },
    tour(id),
    ...side.map((f) => fly(id, f, true)),
  ];
  return { id, name, steps };
}

const TOUR_NOTE: Partial<Record<RegionId, string>> = {
  egypt: 'הפירמידות, הנילוס ומגדל קהיר', france: 'מגדל אייפל, שער הניצחון והרי השלג', london: 'גשר המגדל, ביג בן והגלגל',
  usa: 'שער הזהב, גורדי השחקים וסכר הובר', japan: 'מגדל טוקיו, הטירה והר השלג',
  dubai: 'המגדל הגבוה, המפרץ והאי דקל', sydney: 'בית האופרה, גשר הנמל וההרים הכחולים', rome: 'הקולוסיאום, הטיבר ואמת המים',
};
const tour = (id: RegionId): Step =>
  ({ id: `${id}-tour`, chapter: id, name: 'סיור אווירי', note: TOUR_NOTE[id] ?? '', mission: 'school', optional: true });

const stunt = (place: string): Fly => ['stunt', `פעלולים: ${place}`, 'נגד השעון, עם שיא אישי', 'stunt'];

const israel: Chapter = {
  id: 'israel', name: 'ישראל', steps: [
    { id: 'israel-school', chapter: 'israel', name: 'טיסת הסמכה', note: 'טבעות מעל מצדה וים המלח', mission: 'school' },
    fly('israel', ['photo', 'צילום המגדלים', 'מאתרים את האות המוזר בתל אביב', 'photo']),
    { id: 'israel-lesson', chapter: 'israel', name: 'תדריך: כתובת IPv4', note: 'שיעור, הדמיות וחידון', lesson: 'l17' },
    { id: 'israel-game', chapter: 'israel', name: GAMES.rings17.name, note: GAMES.rings17.note, game: 'rings17' },
    fly('israel', ['low', 'טיסה נמוכה', 'מתחת למכ״ם, מעל ים המלח', 'low']),
    { id: 'israel-raid', chapter: 'israel', name: 'משימת קרב', note: 'רחפנים, תותחי נ״מ וטילים', mission: 'strike' },
    { id: 'israel-sea', chapter: 'israel', name: 'קרב בים', note: 'ספינות תותח ונושאת רחפנים', mission: 'sea', optional: true },
    fly('israel', stunt('מצדה'), true),
    fly('israel', ['carrier', 'נחיתה על נושאת המטוסים', 'מול נמל חיפה, ושיגור חזרה', 'carrier'], true),
  ],
};

export const CHAPTERS: Chapter[] = [
  israel,
  chapter('egypt', 'מצרים', 'l18', 'מחלקות וסוגי כתובות', 'tower18', ['קרב הפירמידות', 'משדרים מוסתרים במדבר'],
    [['photo', 'צילום הפירמידות', 'מאתרים את המשדרים', 'photo']],
    [['escort', 'ליווי לאורך הנילוס', 'שומרים על מטוס התובלה', 'escort']],
    [stunt('מגדל קהיר'), ['drop', 'ציוד לכפרים', 'מצניחים ארגזים ליד הנילוס', 'drop']]),
  chapter('france', 'צרפת', 'l19', 'תתי-רשתות', 'sky19', ['קרב מעל פריז והאלפים', 'המנטה מעל המגדל'],
    [['relay', 'הממסרים של אייפל', 'מחברים את הרשת המפוצלת', 'course']],
    [['drop', 'ציוד לבקתות', 'מצניחים ארגזים בהרים', 'drop']],
    [stunt('העמק')]),
  chapter('london', 'לונדון', 'l20', 'ARP', 'radio20', ['קרב התמזה', 'מתחזים מעל הנהר'],
    [['photo', 'האות מביג בן', 'צילום מגדל השעון', 'photo']],
    [['low', 'נמוך מעל התמזה', 'מתחת למכ״ם, לאורך הנהר', 'low']],
    [stunt('הגלגל')]),
  chapter('usa', 'ארצות הברית', 'l21', 'נתב ושער', 'junction21', ['קרב שער הזהב', 'ספינות במפרץ ודבורים בין המגדלים'],
    [['low', 'חדירה בקניון', 'מתחת למכ״ם', 'low']],
    [['strike', 'תחנות הסכר', 'תקיפת קרקע ליד סכר הובר', 'waves']],
    [stunt('גורדי השחקים')]),
  chapter('japan', 'יפן', 'l22', 'ping ו-tracert', 'radar22', ['הקרב האחרון: ספינת האם', 'המקור של הנחיל'],
    [['photo', 'מגדל טוקיו', 'מאתרים את האות', 'photo']],
    [['trace', 'מסלול tracert', 'קפיצה אחרי קפיצה', 'course'], ['escort', 'ליווי אל הטירה', 'שומרים על התיקון', 'escort']],
    [stunt('המפרץ')]),
];

/** Bonus regions: side missions only (the missions of the story, no new lessons), opened by stars. */
const bonus = (id: BonusRegion, name: string, flights: Fly[]): Chapter =>
  ({ id, name, bonus: true, steps: [tour(id), ...flights.map((f) => fly(id, f, true))] });

export const BONUS: Chapter[] = [
  bonus('dubai', 'דובאי', [['photo', 'צילום המגדל הגבוה', 'סביב בורג׳ ח׳ליפה', 'photo'], stunt('האי דקל'),
    ['drop', 'ציוד למחנות', 'מצניחים ארגזים בדיונות', 'drop'], ['low', 'נמוך מעל המפרץ', 'מתחת למכ״ם, לאורך הנחל', 'low'],
    ['raid', 'קרב מעל המפרץ', 'ספינות ורחפנים', 'waves']]),
  bonus('sydney', 'סידני', [['photo', 'צילום בית האופרה', 'שלוש מסגרות סביב הגגות', 'photo'], stunt('הנמל והגשר'),
    ['low', 'נמוך מעל האוקיינוס', 'מתחת למכ״ם, לאורך הצוקים', 'low'], ['escort', 'ליווי אל הנמל', 'שומרים על מטוס התובלה', 'escort'],
    ['raid', 'קרב הנמל', 'ספינות ומדוזות', 'waves']]),
  bonus('rome', 'רומא', [['photo', 'צילום הקולוסיאום', 'שלוש מסגרות סביב הזירה', 'photo'],
    ['aqueduct', 'לאורך אמת המים', 'טבעות מעל הקשתות', 'course'], stunt('שבע הגבעות'),
    ['drop', 'ציוד לכפרים', 'מצניחים ארגזים בגבעות', 'drop'], ['raid', 'קרב מעל השדות', 'רחפנים ועמדות', 'waves']]),
];

/** Every region in the order of the map: the story, then the bonus regions. */
export const ALL_CHAPTERS: Chapter[] = [...CHAPTERS, ...BONUS];
export const chapterOf = (id: RegionId) => ALL_CHAPTERS.find((c) => c.id === id)!;

export const STEPS: Step[] = ALL_CHAPTERS.flatMap((c) => c.steps);

export type Done = Record<string, number>;

/** A story step opens when everything required before it is done (teacher mode opens all).
 *  A side mission opens as soon as its chapter has begun. */
export function unlocked(done: Done, open: boolean, index: number): boolean {
  const step = STEPS[index];
  if (open || !step) return open;
  if (isBonus(step.chapter)) return bonusOpen(done, false, step.chapter);
  if (step.optional) {
    const first = STEPS.findIndex((s) => s.chapter === step.chapter);
    return STEPS.slice(0, first).every((s) => s.optional || !!done[s.id]);
  }
  return STEPS.slice(0, index).every((s) => s.optional || !!done[s.id]);
}

/** The first required step not yet done (the last step when all are done). */
export function nextIndex(done: Done): number {
  const i = STEPS.findIndex((s) => !s.optional && !done[s.id]);
  return i < 0 ? STEPS.length - 1 : i;
}

/** Steps that came with the open world. A save from before it has done the old ones only, so a new story step counts
 *  as done when the player is already past it: when any step after it that existed before is done. */
const OLD_STEP = /-(school|lesson|game|raid|sea|tour)$/;
export function migrate(done: Done): Done {
  const out = { ...done };
  STEPS.forEach((s, i) => {
    if (OLD_STEP.test(s.id) || s.optional || out[s.id]) return;
    if (STEPS.slice(i + 1).some((later) => OLD_STEP.test(later.id) && !later.optional && done[later.id])) out[s.id] = 1;
  });
  return out;
}

/** Rewards: every mini-game passed on medium or higher adds a missile, every one on hard opens its paint. */
export const extraMissiles = (done: Done) => STEPS.filter((s) => s.game && (done[s.id] ?? 0) >= 2).length;
export const paints = (done: Done) => STEPS.filter((s) => s.game && (done[s.id] ?? 0) >= 3).map((s) => GAMES[s.game!]);
export const prize = (level: 1 | 2 | 3, game: GameId) =>
  level === 1 ? 'פותח את ההמשך' : level === 2 ? 'עוד טיל בכל קרב' : `צבע ${GAMES[game].paint} למטוס`;

/** Is the whole required story of this chapter done? */
export const chapterDone = (done: Done, id: RegionId) => chapterOf(id).steps.every((s) => s.optional || !!done[s.id]);

/** Stars from the mini-games: a game's best level (easy 1, medium 2, hard 3). Six games, 18 stars in all. */
export const stars = (done: Done) => STEPS.reduce((n, s) => n + (s.game ? Math.min(3, Math.max(0, done[s.id] ?? 0)) : 0), 0);
export const MAX_STARS = 18;
/** How many stars open each bonus region. */
export const BONUS_STARS: Record<BonusRegion, number> = { dubai: 5, sydney: 9, rome: 13 };
export const bonusOpen = (done: Done, open: boolean, id: BonusRegion) => open || stars(done) >= BONUS_STARS[id];
export const openBonus = (done: Done, open: boolean) => BONUS_IDS.filter((id) => bonusOpen(done, open, id));
/** What a locked bonus region needs, in a few words. */
export const bonusNeed = (done: Done, id: BonusRegion) => `נפתח ב-${BONUS_STARS[id]} כוכבים (יש ${stars(done)})`;
