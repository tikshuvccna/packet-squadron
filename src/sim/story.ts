/** The story of the open world: where every mission waits, who briefs it, what is said, and the shape of each new
 *  kind of mission. Pure data (positions are [x, metres above the ground, z]; see tasks.ts for the logic). */
import type { LessonId } from '../lessons';
import type { Speaker } from '../lessons/types';
import { AQUEDUCT, BRIDGE, BURJ, COLOSSEUM, creekZ, harbourZ, MUSEUM, OCEAN_X, OPERA, PALM, SAIL, tiberX } from './bonusRegions';
import { bayX, canyonX, nileX, seineZ, straitX, thamesZ, type RegionId, type Wave } from './regions';
import { CARRIER } from './terrain';

export type P3 = [x: number, agl: number, z: number];
export type Line = [Speaker, string];

export type TaskSpec =
  /** Rings in order. timed: a stunt course against the clock, with a personal best. labels: shown per ring. */
  | { type: 'course'; rings: P3[]; labels?: string[]; timed?: boolean }
  /** The region's sightseeing route (the old flight school and tours), without the final approach. */
  | { type: 'route' }
  /** Battles: waves of unmanned machines. from: the battles that existed before the open world. */
  | { type: 'waves'; waves?: Wave[]; from?: 'strike' | 'sea' | 'raid' }
  /** A transport plane flies the path; drones come at it when it reaches a point of the path. */
  | { type: 'escort'; path: P3[]; waves: { at: number; title: string; units: Wave['units'] }[] }
  /** Supply crates onto marked spots: x, z, name. */
  | { type: 'drop'; targets: [number, number, string][] }
  /** Fly through every photo frame around a famous place: x, z and height of the place. */
  | { type: 'photo'; subject: [number, number, number]; shots: P3[] }
  /** Checkpoints flown low, under radar cover (after the first checkpoint the radar listens). */
  | { type: 'low'; path: P3[]; ceiling: number }
  /** Land on the carrier off the Haifa port (terrain.ts CARRIER), then the catapult launches the plane again. */
  | { type: 'carrier' };

export interface StoryEntry {
  at: P3;              // the beacon
  place: string;       // where it is, for the map
  brief: Line[];       // 2-3 short lines when it starts
  win: Line[];         // when it is done
  task?: TaskSpec;     // flight missions; lessons and mini-games have none
}

/** lesson: in a bonus region every card reviews a lesson of the story, and waits until that lesson is learnt. */
export interface CardSpot { id: string; at: P3; hint: string; lesson?: LessonId }
export interface AlbumSpot { id: string; name: string; x: number; z: number; reach: number; fact: string }

export interface RegionStory { title: string; arrive: Line[]; cards: CardSpot[]; album: AlbumSpot[] }

/** The routing gate stands at the same spot in every region. */
export const GATE_AT: P3 = [1800, 260, 3600];
/** Lessons and board games wait near the base, west and east of the runway. */
const LESSON_AT: P3 = [-700, 200, 300], BOARD_AT: P3 = [700, 200, 300], RINGS_AT: P3 = [0, 300, 3700];

const circle = (cx: number, cz: number, r: number, n: number, agl: number, from = 0): P3[] =>
  Array.from({ length: n }, (_, i) => {
    const a = from + (i / n) * Math.PI * 2;
    return [cx + Math.cos(a) * r, agl, cz + Math.sin(a) * r];
  });

const lesson = (brief: Line[], win: Line[]): StoryEntry => ({ at: LESSON_AT, place: 'חדר התדריכים בבסיס', brief, win });
const board = (brief: Line[], win: Line[]): StoryEntry => ({ at: BOARD_AT, place: 'מגדל הפיקוח בבסיס', brief, win });

const EIFFEL_Z = seineZ(-700) + 330, WEST_Z = thamesZ(-750) - 235, DAM_X = canyonX(900);
/** A point of the aqueduct's line, `t` metres from its south-eastern end. */
const AQ = (t: number, agl: number): P3 => [AQUEDUCT.x + AQUEDUCT.dx * t, agl, AQUEDUCT.z + AQUEDUCT.dz * t];
const BONUS_TOUR: P3 = [-300, 220, -350];

export const STORY: Record<string, StoryEntry> = {
  // ---------------- 1. Israel: a new pilot ----------------
  'israel-school': { at: [0, 240, -1500], place: 'צפונית לבסיס', task: { type: 'route' },
    brief: [['commander', 'טיסת הסמכה: עברו בטבעות מעל מצדה וים המלח.'], ['commander', 'אין לחץ. כל טבעת שעברתם נשמרת.']],
    win: [['commander', 'הוסמכתם! מעכשיו אתם טייסים בטייסת.'], ['radio', 'רגע... קלטנו אות מוזר מהמגדלים בתל אביב.']] },
  'israel-photo': { at: [-4300, 260, -1300], place: 'מגדלי תל אביב',
    task: { type: 'photo', subject: [-5300, -1600, 190], shots: [[-4800, 260, -1450], [-5250, 260, -2150], [-5800, 260, -1350]] },
    brief: [['radio', 'האות המוזר מגיע מאזור המגדלים.'], ['radio', 'טוסו דרך שלוש מסגרות הצילום סביבם.']],
    win: [['radio', 'יש תמונות: על אחד הגגות הוצב משדר זר.'], ['static', 'שקט... רעש... הרשת שלכם תהיה שלי.']] },
  'israel-lesson': lesson([['commander', 'מי זה שמשדר? כדי לדעת, קוראים כתובות IP.'], ['commander', 'בואו לתדריך, ואחריו לאימון.']],
    [['commander', 'עכשיו אתם יודעים לקרוא כתובת ומסכה.']]),
  'israel-game': { at: RINGS_AT, place: 'דרומית לבסיס',
    brief: [['wingman', 'אימון: עברו רק בטבעת שכתובתה ברשת שלכם.']], win: [['wingman', 'יפה! אתם מזהים כתובות גם במהירות.']] },
  'israel-low': { at: [4300, 200, -4300], place: 'צפון ים המלח',
    task: { type: 'low', ceiling: 150, path: [[5150, 70, -3300], [5150, 70, -1600], [5250, 70, 100], [5050, 70, 1800], [5200, 70, 3500]] },
    brief: [['wingman', 'המשדר הזר מאזין לשמיים מעל ים המלח.'], ['wingman', 'טוסו נמוך, מתחת ל-150 מטר, כדי שלא יגלו אתכם.']],
    win: [['wingman', 'עברנו בלי שראו אותנו, ומצאנו את הרחפנים!']] },
  'israel-raid': { at: [700, 260, -1300], place: 'צפונית לבסיס', task: { type: 'waves', from: 'strike' },
    brief: [['commander', 'להק רחפנים לא מאוישים בדרך לבסיס.'], ['commander', 'יירטו אותם והשתיקו את עמדת השיבוש.']],
    win: [['commander', 'השמיים של ישראל נקיים!'], ['static', 'זה היה רק אות אחד. יש לי עוד הרבה.']] },
  'israel-sea': { at: [-2600, 220, -300], place: 'מול החוף', task: { type: 'waves', from: 'sea' },
    brief: [['radio', 'נושאת רחפנים לא מאוישת מול החוף.'], ['radio', 'נטרלו אותה. זו משימת צד.']],
    win: [['radio', 'הים שקט. כל הכבוד!']] },
  'israel-carrier': { at: [CARRIER.x, 250, CARRIER.z + 2700], place: 'מול נמל חיפה', task: { type: 'carrier' },
    brief: [['commander', 'נושאת המטוסים הלא מאוישת שלנו מחכה מול נמל חיפה.'], ['commander', 'נחתו על הסיפון והמריאו שוב. הטבעות מראות את הדרך.']],
    win: [['commander', 'נחיתה על נושאת מטוסים ושיגור! זה כבר טייס אמיתי.']] },
  'israel-stunt': { at: [2400, 220, 900], place: 'מצדה', task: { type: 'course', timed: true, rings: circle(3300, 1800, 680, 8, 130, Math.PI) },
    brief: [['wingman', 'מסלול פעלולים סביב מצדה.'], ['wingman', 'השעון רץ מהטבעת הראשונה. נסו לשבור את השיא שלכם.']],
    win: [['wingman', 'איזה סיבוב!']] },

  // ---------------- 2. Egypt: the first signal ----------------
  'egypt-photo': { at: [1500, 250, -400], place: 'הפירמידות',
    task: { type: 'photo', subject: [2650, -1250, 180], shots: [[2000, 250, -950], [2650, 250, -1950], [3350, 250, -1150]] },
    brief: [['radio', 'משהו משדר מאחורי הפירמידות.'], ['radio', 'צלמו את המישור משלוש נקודות.']],
    win: [['radio', 'רואים אותם: אנטנות קטנות בחול, ליד הפירמידות.']] },
  'egypt-lesson': lesson([['wingman', 'המשדרים משתמשים בכתובות מוזרות.'], ['wingman', 'בתדריך: מחלקות, ומה פרטי ומה ציבורי.']],
    [['wingman', 'מעכשיו תדעו איזו כתובת מגיעה מהאינטרנט ואיזו מרשת פרטית.']]),
  'egypt-game': board([['radio', 'במגדל הפיקוח: הנחיתו כל מטוס במסלול הנכון לפי הכתובת.']], [['radio', 'המגדל עובד חלק!']]),
  'egypt-escort': { at: [nileX(3900) + 300, 220, 3900], place: 'דרום הנילוס',
    task: { type: 'escort', path: [[nileX(3700) + 120, 220, 3700], [nileX(2400) + 120, 220, 2400], [nileX(1100) + 120, 230, 1100],
      [nileX(-100) + 120, 230, -100], [nileX(-900) + 300, 230, -900], [-1350, 230, -1500]],
    waves: [{ at: 1, title: 'יתושים מעל הנהר', units: [['mosquito', nileX(1300) + 500, 300, 1300], ['mosquito', nileX(1100) - 400, 280, 1100],
      ['mosquito', nileX(900) + 100, 320, 900]] },
    { at: 3, title: 'צרעות מנסות לשבש', units: [['wasp', nileX(-600) + 500, 330, -600], ['mosquito', nileX(-800) - 300, 300, -800],
      ['wasp', nileX(-1000), 350, -1000]] }] },
    brief: [['commander', 'מטוס תובלה מביא נתבים חדשים לקהיר.'], ['commander', 'לוו אותו לאורך הנילוס. רחפנים יבואו לשבש אותו.']],
    win: [['commander', 'התובלה הגיעה. הנתבים בדרך למגדל קהיר.']] },
  'egypt-raid': { at: [1300, 250, -2300], place: 'צפונית לפירמידות', task: { type: 'waves', from: 'raid' },
    brief: [['commander', 'עכשיו משתיקים את המשדרים.'], ['commander', 'רחפנים מגינים עליהם. היזהרו מהמכ״ם.']],
    win: [['commander', 'המשדרים שותקים. מצרים מחוברת!'], ['static', 'חשבתם שניצחתם? עכשיו אני מפצל את הרשת.']] },
  'egypt-tour': { at: [300, 220, -1300], place: 'צפונית לבסיס', task: { type: 'route' },
    brief: [['radio', 'סיור אווירי: הפירמידות, הנילוס ומגדל קהיר.']], win: [['radio', 'סיור יפה!']] },
  'egypt-stunt': { at: [-200, 220, -1500], place: 'מגדל קהיר', task: { type: 'course', timed: true, rings: circle(-950, -1100, 470, 8, 120) },
    brief: [['wingman', 'מסלול פעלולים סביב מגדל קהיר.'], ['wingman', 'השעון רץ מהטבעת הראשונה.']], win: [['wingman', 'מהיר!']] },
  'egypt-drop': { at: [nileX(3000) + 1000, 220, 3000], place: 'הכפרים ליד הנילוס',
    task: { type: 'drop', targets: [[nileX(2100) + 420, 2100, 'הכפר הדרומי'], [nileX(900) + 420, 900, 'הכפר האמצעי'],
      [nileX(-300) + 420, -300, 'הכפר הצפוני']] },
    brief: [['mechanic', 'הכפרים ליד הנילוס צריכים ציוד רשת.'], ['mechanic', 'הצניחו ארגז על כל סימון ירוק.']],
    win: [['mechanic', 'כל הכפרים קיבלו ציוד!']] },

  // ---------------- 3. France: split ----------------
  'france-relay': { at: [300, 220, -700], place: 'מגדל אייפל',
    task: { type: 'course', rings: [[0, 170, -1150], [-250, 190, EIFFEL_Z - 160], [-700, 210, EIFFEL_Z - 430], [-1150, 190, EIFFEL_Z - 120],
      [-1500, 170, -2120], [-900, 150, -2700], [300, 160, -2250]],
    labels: ['ממסר 1', 'ממסר 2', 'ממסר 3', 'ממסר 4', 'ממסר 5', 'ממסר 6', 'ממסר 7'] },
    brief: [['mechanic', 'הנחיל פיצל את הרשת. בנינו ממסרים זמניים סביב מגדל אייפל.'], ['mechanic', 'עברו בכל טבעת כדי לחבר אותם.']],
    win: [['mechanic', 'הממסרים מחוברים. פריז שומעת שוב את האלפים.']] },
  'france-lesson': lesson([['mechanic', 'כדי לתקן פיצול, צריך לחלק נכון: תתי-רשתות.']],
    [['mechanic', 'עכשיו אתם יודעים כמה רשתות וכמה מחשבים יש בכל חלוקה.']]),
  'france-game': board([['wingman', 'חלוקת שמיים: חלקו את השמיים לתתי-רשתות.']], [['wingman', 'חלוקה מדויקת!']]),
  'france-drop': { at: [1700, 250, 450], place: 'הבקתות בהרים',
    task: { type: 'drop', targets: [[2960, -600, 'הבקתה בצפון'], [2810, 300, 'הבקתה במרכז'], [3060, 1200, 'הבקתה בדרום']] },
    brief: [['mechanic', 'הבקתות בהרים מנותקות מהרשת.'], ['mechanic', 'הצניחו לכל אחת ארגז עם נתב חדש.']],
    win: [['mechanic', 'כל הבקתות מחוברות!']] },
  'france-raid': { at: [-1400, 280, -800], place: 'מעל פריז', task: { type: 'waves', from: 'raid' },
    brief: [['commander', 'הנחיל מתקבץ מעל פריז והאלפים.'], ['commander', 'נטרלו אותו. המגדל עצמו לא ייפגע.']],
    win: [['commander', 'צרפת מחוברת מחדש!'], ['static', 'בלונדון אף אחד כבר לא יבטח בכם.']] },
  'france-tour': { at: [-300, 220, -350], place: 'צפונית לבסיס', task: { type: 'route' },
    brief: [['radio', 'סיור אווירי: מגדל אייפל, שער הניצחון והרי השלג.']], win: [['radio', 'סיור יפה!']] },
  'france-stunt': { at: [1700, 220, -500], place: 'העמק באלפים',
    task: { type: 'course', timed: true, rings: [[2200, 100, 380], [2700, 100, 250], [3150, 110, 120], [3350, 120, -300], [2950, 110, -720],
      [2450, 100, -560], [2050, 100, -120]] },
    brief: [['wingman', 'מסלול פעלולים בעמק, ליד הרכבל.'], ['wingman', 'השעון רץ מהטבעת הראשונה.']], win: [['wingman', 'טיסה נקייה!']] },

  // ---------------- 4. London: false identity ----------------
  'london-photo': { at: [-200, 220, -1500], place: 'ביג בן',
    task: { type: 'photo', subject: [-750, WEST_Z, 100], shots: [[-300, 200, WEST_Z - 150], [-750, 200, WEST_Z - 480], [-1220, 200, WEST_Z + 60]] },
    brief: [['radio', 'אות מוזר יוצא ממגדל השעון.'], ['radio', 'צלמו אותו משלוש נקודות.']],
    win: [['radio', 'המתחזים שולחים הודעות בשם המגדל!']] },
  'london-lesson': lesson([['radio', 'כדי לתפוס מתחזה, צריך להבין איך מוצאים MAC: ARP.']],
    [['radio', 'עכשיו תזהו מי באמת עונה לכם.']]),
  'london-game': board([['radio', 'קריאה בקשר: על מי שואלים, ולאן שולחים.']], [['radio', 'הקשר נקי!']]),
  'london-low': { at: [-3400, 200, -1700], place: 'התמזה',
    task: { type: 'low', ceiling: 150, path: [[-2600, 70, thamesZ(-2600)], [-1400, 70, thamesZ(-1400)], [0, 70, thamesZ(0)],
      [1200, 70, thamesZ(1200)], [2300, 70, thamesZ(2300)], [3400, 70, thamesZ(3400)]] },
    brief: [['wingman', 'המתחזים מאזינים לשמיים מעל התמזה.'], ['wingman', 'טוסו נמוך לאורך הנהר, מתחת ל-150 מטר.']],
    win: [['wingman', 'עברנו. ראינו מאיפה הם ממריאים.']] },
  'london-raid': { at: [600, 250, -1500], place: 'מעל התמזה', task: { type: 'waves', from: 'raid' },
    brief: [['commander', 'המתחזים ממריאים מעל התמזה.'], ['commander', 'נטרלו אותם, וגם את הספינות בנהר.']],
    win: [['commander', 'לונדון בטוחה!'], ['static', 'שער הניתוב הגדול כבר שלי.']] },
  'london-tour': { at: [-300, 220, -350], place: 'צפונית לבסיס', task: { type: 'route' },
    brief: [['radio', 'סיור אווירי: גשר המגדל, ביג בן והגלגל.']], win: [['radio', 'סיור יפה!']] },
  'london-stunt': { at: [1000, 220, -1100], place: 'הגלגל וגורדי השחקים',
    task: { type: 'course', timed: true, rings: [[200, 120, -1900], [-420, 220, -2330], [-1100, 140, -2120], [-1500, 160, -2780],
      [-700, 220, -3150], [300, 150, -2850], [1300, 120, -2450], [2100, 200, -1850]] },
    brief: [['wingman', 'מסלול פעלולים: הגלגל, הנהר וגורדי השחקים.'], ['wingman', 'השעון רץ מהטבעת הראשונה.']], win: [['wingman', 'מרשים!']] },

  // ---------------- 5. USA: the gate ----------------
  'usa-low': { at: [canyonX(-3800), 200, -3800], place: 'הקניון',
    task: { type: 'low', ceiling: 150, path: [[canyonX(-3000), 70, -3000], [canyonX(-2000), 70, -2000], [canyonX(-1000), 70, -1000],
      [canyonX(-100), 70, -100]] },
    brief: [['wingman', 'חודרים נמוך דרך הקניון.'], ['wingman', 'הישארו מתחת ל-150 מטר עד הטבעת האחרונה.']],
    win: [['wingman', 'לא ראו אותנו. תחנות השיבוש ליד הסכר!']] },
  'usa-lesson': lesson([['commander', 'בלי נתב ושער ברירת מחדל, אף חבילה לא יוצאת מהרשת.']],
    [['commander', 'עכשיו אתם יודעים לאן הולכת כל חבילה.']]),
  'usa-game': { at: RINGS_AT, place: 'דרומית לבסיס',
    brief: [['wingman', 'צומת שמיים: עברו בטבעת של היציאה הנכונה לפי הטבלה.']], win: [['wingman', 'ניתוב מושלם!']] },
  'usa-strike': { at: [2300, 250, 1700], place: 'סכר הובר',
    task: { type: 'waves', waves: [
      { title: 'תחנות השיבוש ליד הסכר', hint: 'מטרות קרקע: טילים ופצצות. הסכר לא ייפגע',
        units: [['jammer', DAM_X + 520, 0, 600], ['radar', DAM_X - 540, 0, 1250], ['turret', DAM_X + 470, 0, 1250]] },
      { title: 'משגר הטילים', hint: 'שימו לב לטיל שרודף אחריכם', units: [['sam', DAM_X - 500, 0, 450], ['turret', DAM_X + 560, 0, 1000],
        ['hornet', DAM_X - 300, 420, 1700]] }] },
    brief: [['commander', 'תחנות שיבוש עומדות ליד סכר הובר.'], ['commander', 'נטרלו אותן. הסכר עצמו לא ייפגע.']],
    win: [['commander', 'התחנות שותקות. עכשיו אל המפרץ.']] },
  'usa-raid': { at: [-1300, 250, -800], place: 'שער הזהב', task: { type: 'waves', from: 'raid' },
    brief: [['commander', 'הקרב הגדול: מעל שער הזהב.'], ['commander', 'שחררו את המפרץ מהנחיל.']],
    win: [['commander', 'שער הניתוב חופשי!'], ['static', 'בואו ליפן. שם אני מחכה.']] },
  'usa-tour': { at: [-400, 220, -300], place: 'צפונית לבסיס', task: { type: 'route' },
    brief: [['radio', 'סיור אווירי: שער הזהב, גורדי השחקים וסכר הובר.']], win: [['radio', 'סיור יפה!']] },
  'usa-stunt': { at: [-800, 220, -1600], place: 'גורדי השחקים',
    task: { type: 'course', timed: true, rings: [[-1000, 180, -2300], [-560, 180, -2580], [-250, 180, -2610], [100, 180, -2650],
      [350, 180, -2600], [700, 200, -2300], [300, 230, -2000], [-600, 210, -2000]] },
    brief: [['wingman', 'סלאלום בין גורדי השחקים.'], ['wingman', 'השעון רץ מהטבעת הראשונה.']], win: [['wingman', 'בדיוק בין המגדלים!']] },

  // ---------------- 6. Japan: Static ----------------
  'japan-photo': { at: [-200, 230, -1100], place: 'מגדל טוקיו',
    task: { type: 'photo', subject: [-700, -2000, 330], shots: [[-200, 300, -2050], [-700, 300, -2520], [-1220, 300, -1880]] },
    brief: [['radio', 'האם סטטיק משדר ממגדל טוקיו?'], ['radio', 'צלמו את המגדל משלוש נקודות.']],
    win: [['radio', 'המגדל רק מעביר את האות. המקור במקום אחר.']] },
  'japan-lesson': lesson([['commander', 'כדי למצוא את המקור, משתמשים ב-ping וב-tracert.']],
    [['commander', 'עכשיו נדע איפה הדרך נשברת.']]),
  'japan-game': board([['radio', 'בלש המכ״ם: מצאו את הקפיצה השבורה.']], [['radio', 'מצאתם את התקלה!']]),
  'japan-trace': { at: [900, 220, -250], place: 'צפון-מזרח לבסיס',
    task: { type: 'course', rings: [[600, 200, -900], [1400, 230, -1500], [2200, 230, -2000], [1800, 240, -2900], [1100, 220, -3300],
      [600, 200, -2700]],
    labels: ['10.0.0.1', '192.0.2.1', '198.51.100.1', '198.51.100.9', '203.0.113.1', '203.0.113.66'] },
    brief: [['radio', 'tracert הראה את הדרך: קפיצה אחרי קפיצה.'], ['radio', 'טוסו דרך כל הקפיצות, לפי הסדר.']],
    win: [['radio', 'הקפיצה האחרונה מובילה לליבה. מצאנו את סטטיק!']] },
  'japan-escort': { at: [-2700, 220, 3000], place: 'המפרץ',
    task: { type: 'escort', path: [[-2400, 220, 2600], [-1600, 220, 1400], [-600, 240, 600], [400, 260, 1500], [1050, 280, 620]],
      waves: [{ at: 1, title: 'רחפנים מעל הכפרים', units: [['mosquito', -1000, 300, 1000], ['wasp', -1300, 320, 700], ['mosquito', -700, 280, 1200]] },
        { at: 3, title: 'דבור ליד הטירה', units: [['hornet', 900, 380, 1700], ['mosquito', 600, 320, 900], ['mosquito', 1200, 330, 1300]] }] },
    brief: [['mechanic', 'מטוס התובלה מביא תיקון לרשת אל הטירה.'], ['mechanic', 'לוו אותו. סטטיק ישלח רחפנים.']],
    win: [['mechanic', 'התיקון הגיע. הרשת של יפן מתחזקת.']] },
  'japan-raid': { at: [300, 300, -1300], place: 'מגדל טוקיו והר השלג', task: { type: 'waves', from: 'raid' },
    brief: [['commander', 'הקרב האחרון: הליבה וספינת האם.'], ['static', 'שקט. רעש. כולם יהיו שלי.']],
    win: [['commander', 'ניצחתם את הנחיל!']] },
  'japan-tour': { at: [-400, 220, -300], place: 'צפונית לבסיס', task: { type: 'route' },
    brief: [['radio', 'סיור אווירי: מגדל טוקיו, הטירה והר השלג.']], win: [['radio', 'סיור יפה!']] },
  'japan-stunt': { at: [-1400, 220, 400], place: 'המפרץ',
    task: { type: 'course', timed: true, rings: [[-2000, 150, 0], [-2700, 150, -350], [-3250, 160, -1500], [-2500, 150, -1950],
      [-1700, 150, -1450], [-1500, 150, -650]] },
    brief: [['wingman', 'מסלול פעלולים מעל המפרץ.'], ['wingman', 'השעון רץ מהטבעת הראשונה.']], win: [['wingman', 'כמו מקצוענים!']] },

  // ---------------- bonus: Dubai ----------------
  'dubai-tour': { at: BONUS_TOUR, place: 'צפונית לבסיס', task: { type: 'route' },
    brief: [['radio', 'סיור אווירי: המגדל הגבוה, המפרץ והאי דקל.']], win: [['radio', 'סיור יפה!']] },
  'dubai-photo': { at: [-300, 260, -900], place: 'בורג׳ ח׳ליפה',
    task: { type: 'photo', subject: [BURJ.x, BURJ.z, 600], shots: [[-300, 380, -2100], [-1000, 380, -2750], [-1750, 380, -1800]] },
    brief: [['radio', 'הנחיל מנסה להציב משדר על המגדל הגבוה.'], ['radio', 'צלמו אותו משלוש נקודות.']],
    win: [['radio', 'רואים את המשדר בתמונות. צוות הקרקע כבר בדרך.']] },
  'dubai-stunt': { at: [-2300, 220, 1400], place: 'האי דקל', task: { type: 'course', timed: true, rings: circle(PALM.x, PALM.z, 720, 8, 80) },
    brief: [['wingman', 'מסלול פעלולים סביב האי דקל.'], ['wingman', 'השעון רץ מהטבעת הראשונה.']], win: [['wingman', 'טיסה מעל הים!']] },
  'dubai-drop': { at: [2000, 220, -300], place: 'המחנות בדיונות',
    task: { type: 'drop', targets: [[3000, -1600, 'המחנה בצפון'], [3900, 600, 'המחנה המזרחי'], [2700, 2200, 'המחנה בדרום']] },
    brief: [['mechanic', 'המחנות במדבר מנותקים מהרשת.'], ['mechanic', 'הצניחו לכל מחנה ארגז עם נתב.']],
    win: [['mechanic', 'כל המחנות מחוברים!']] },
  'dubai-low': { at: [-2700, 200, -3900], place: 'הנחל',
    task: { type: 'low', ceiling: 150, path: [[-1300, 60, creekZ(-1300)], [-300, 60, creekZ(-300)], [700, 60, creekZ(700)],
      [1500, 60, creekZ(1500)]] },
    brief: [['wingman', 'רחפני הנחיל מאזינים לשמיים מעל הנחל.'], ['wingman', 'טוסו נמוך, מתחת ל-150 מטר.']],
    win: [['wingman', 'עברנו בלי שראו אותנו!']] },
  'dubai-raid': { at: [-2000, 260, -800], place: 'מעל המפרץ', task: { type: 'waves', from: 'raid' },
    brief: [['commander', 'שרידי הנחיל מתקבצים מעל המפרץ.'], ['commander', 'נטרלו אותם. המגדלים והמלון לא ייפגעו.']],
    win: [['commander', 'המפרץ נקי. כל הכבוד!']] },

  // ---------------- bonus: Sydney ----------------
  'sydney-tour': { at: BONUS_TOUR, place: 'צפונית לבסיס', task: { type: 'route' },
    brief: [['radio', 'סיור אווירי: בית האופרה, גשר הנמל וההרים הכחולים.']], win: [['radio', 'סיור יפה!']] },
  'sydney-photo': { at: [600, 240, -1000], place: 'בית האופרה',
    task: { type: 'photo', subject: [OPERA.x, OPERA.z, 67], shots: [[OPERA.x + 430, 160, OPERA.z], [OPERA.x, 160, OPERA.z - 460],
      [OPERA.x - 430, 160, OPERA.z + 60]] },
    brief: [['radio', 'אות מוזר ליד בית האופרה.'], ['radio', 'צלמו אותו משלוש נקודות.']],
    win: [['radio', 'זה רק רחפן קטן שנתקע על הגג. צוות הקרקע יוריד אותו.']] },
  'sydney-stunt': { at: [1700, 220, -1300], place: 'הנמל',
    task: { type: 'course', timed: true, rings: [[1200, 120, harbourZ(1200)], [300, 120, harbourZ(300)], [OPERA.x, 150, OPERA.z - 400],
      [BRIDGE.x, 200, BRIDGE.z], [-2200, 130, harbourZ(-2200)], [-1700, 150, harbourZ(-1700) - 600], [-400, 140, harbourZ(-400) - 600]] },
    brief: [['wingman', 'מסלול פעלולים: הנמל, האופרה ומעל הגשר.'], ['wingman', 'השעון רץ מהטבעת הראשונה.']],
    win: [['wingman', 'מעל הקשת, בדיוק!']] },
  'sydney-low': { at: [OCEAN_X + 900, 200, 4200], place: 'הצוקים',
    task: { type: 'low', ceiling: 150, path: [[OCEAN_X + 700, 70, 2800], [OCEAN_X + 700, 70, 1200], [OCEAN_X + 700, 70, -400],
      [OCEAN_X + 700, 70, -2000], [OCEAN_X + 700, 70, -3600]] },
    brief: [['wingman', 'מכ״ם של הנחיל סורק את החוף.'], ['wingman', 'טוסו נמוך מעל הים, מתחת ל-150 מטר.']],
    win: [['wingman', 'לא ראו אותנו. מצאנו מאיפה הם באים!']] },
  'sydney-escort': { at: [OCEAN_X + 1300, 220, -1600], place: 'פתח הנמל',
    task: { type: 'escort', path: [[OCEAN_X + 1000, 220, harbourZ(OCEAN_X + 1000)], [4300, 220, harbourZ(4300)],
      [2400, 220, harbourZ(2400)], [700, 230, harbourZ(700)], [-500, 240, -1500]],
    waves: [{ at: 1, title: 'יתושים מעל המים', units: [['mosquito', 3600, 300, -2900], ['mosquito', 3300, 280, -2200],
      ['wasp', 3000, 320, -2700]] },
    { at: 3, title: 'צרעות מעל העיר', units: [['wasp', 600, 330, -2600], ['mosquito', 200, 300, -1900], ['mosquito', 1000, 310, -2000]] }] },
    brief: [['commander', 'מטוס תובלה מביא נתבים לעיר.'], ['commander', 'לוו אותו מהאוקיינוס אל תוך הנמל.']],
    win: [['commander', 'התובלה הגיעה. הרשת של סידני מתחזקת.']] },
  'sydney-raid': { at: [1500, 260, -1800], place: 'מעל הנמל', task: { type: 'waves', from: 'raid' },
    brief: [['commander', 'שרידי הנחיל מעל הנמל.'], ['commander', 'נטרלו אותם. הגשר והאופרה לא ייפגעו.']],
    win: [['commander', 'הנמל בטוח!']] },

  // ---------------- bonus: Rome ----------------
  'rome-tour': { at: BONUS_TOUR, place: 'צפונית לבסיס', task: { type: 'route' },
    brief: [['radio', 'סיור אווירי: הקולוסיאום, הטיבר ואמת המים.']], win: [['radio', 'סיור יפה!']] },
  'rome-photo': { at: [900, 230, -1500], place: 'הקולוסיאום',
    task: { type: 'photo', subject: [COLOSSEUM.x, COLOSSEUM.z, 50], shots: [[COLOSSEUM.x + 450, 150, COLOSSEUM.z],
      [COLOSSEUM.x, 150, COLOSSEUM.z - 450], [COLOSSEUM.x - 450, 150, COLOSSEUM.z + 120]] },
    brief: [['radio', 'משהו משדר מתוך הזירה העתיקה.'], ['radio', 'צלמו אותה משלוש נקודות.']],
    win: [['radio', 'רחפן של הנחיל מסתתר בקשתות. נוציא אותו בזהירות.']] },
  'rome-aqueduct': { at: AQ(-1000, 220), place: 'אמת המים',
    task: { type: 'course', rings: [AQ(-300, 90), AQ(150, 90), AQ(550, 90), AQ(950, 90), AQ(1350, 90), AQ(1800, 90)],
      labels: ['מקור המים', 'קשת 2', 'קשת 4', 'קשת 5', 'קשת 7', 'אל העיר'] },
    brief: [['mechanic', 'כמו המים באמה, גם חבילה עוברת קטע אחרי קטע עד היעד.'], ['mechanic', 'טוסו לאורך הקשתות, טבעת אחרי טבעת.']],
    win: [['mechanic', 'הגעתם לעיר, בדיוק כמו המים!']] },
  'rome-stunt': { at: [1300, 220, -1700], place: 'שבע הגבעות', task: { type: 'course', timed: true, rings: circle(150, -3000, 900, 8, 110) },
    brief: [['wingman', 'מסלול פעלולים סביב שבע הגבעות.'], ['wingman', 'השעון רץ מהטבעת הראשונה.']], win: [['wingman', 'סיבוב מושלם!']] },
  'rome-drop': { at: [3200, 220, 3300], place: 'הכפרים בגבעות',
    task: { type: 'drop', targets: [[4700, 3900, 'הכפר בגבעות'], [2300, 4300, 'החווה בדרום'], [5600, 1500, 'הכפר במזרח']] },
    brief: [['mechanic', 'הכפרים בגבעות צריכים ציוד רשת.'], ['mechanic', 'הצניחו ארגז על כל סימון ירוק.']],
    win: [['mechanic', 'כל הכפרים קיבלו ציוד!']] },
  'rome-raid': { at: [2400, 260, 400], place: 'מעל השדות', task: { type: 'waves', from: 'raid' },
    brief: [['commander', 'שרידי הנחיל מעל השדות והעיר.'], ['commander', 'נטרלו אותם. הקשתות והזירה לא ייפגעו.']],
    win: [['commander', 'השמיים של רומא נקיים!']] },
};

export const REGION_STORY: Record<RegionId, RegionStory> = {
  israel: {
    title: 'טייס חדש',
    arrive: [['commander', 'ברוכים הבאים לבסיס הבית.']],
    cards: [{ id: 'israel-1', at: [2700, 150, 2700], hint: 'ליד מצדה' }, { id: 'israel-2', at: [5300, 120, 4700], hint: 'בדרום ים המלח' },
      { id: 'israel-3', at: [-4600, 150, -2700], hint: 'ליד המגדלים בתל אביב' }],
    album: [
      { id: 'masada', name: 'מצדה', x: 3300, z: 1800, reach: 650, fact: 'מבצר עתיק על צוק מעל ים המלח. הורדוס בנה בו ארמונות.' },
      { id: 'deadsea', name: 'ים המלח', x: 5200, z: 1200, reach: 900, fact: 'המקום הנמוך ביותר ביבשה: יותר מ-400 מטר מתחת לפני הים.' },
      { id: 'tlv', name: 'המגדלים בתל אביב', x: -5300, z: -1600, reach: 650, fact: 'שלושה מגדלים: אחד עגול, אחד משולש ואחד מרובע.' },
      { id: 'port', name: 'הנמל', x: -6100, z: -2600, reach: 600, fact: 'בנמל מעמיסים מכולות על אוניות, בעזרת מנופי ענק.' },
    ],
  },
  egypt: {
    title: 'האות הראשון',
    arrive: [['wingman', 'ברוכים הבאים למצרים.'], ['wingman', 'כאן הנחיל מסתיר משדרים במדבר.']],
    cards: [{ id: 'egypt-1', at: [3300, 150, -2100], hint: 'מאחורי הפירמידות' }, { id: 'egypt-2', at: [nileX(1600), 120, 1600], hint: 'מעל הנילוס' },
      { id: 'egypt-3', at: [600, 150, -3300], hint: 'במדבר בצפון' }],
    album: [
      { id: 'pyramids', name: 'הפירמידות בגיזה', x: 2650, z: -1250, reach: 700, fact: 'הפירמידה הגדולה נבנתה לפני כ-4,500 שנה.' },
      { id: 'nile', name: 'הנילוס', x: nileX(0), z: 0, reach: 500, fact: 'אחד הנהרות הארוכים בעולם: יותר מ-6,600 ק״מ.' },
      { id: 'cairo', name: 'מגדל קהיר', x: -950, z: -1100, reach: 550, fact: 'מגדל בגובה 187 מטר, שעוצב בהשראת פרח הלוטוס.' },
    ],
  },
  france: {
    title: 'פיצול',
    arrive: [['mechanic', 'ברוכים הבאים לצרפת.'], ['mechanic', 'הרשת כאן מפוצלת: כל חלק מנותק מהאחרים.']],
    cards: [{ id: 'france-1', at: [-1600, 130, -1450], hint: 'בין אייפל לשער הניצחון' }, { id: 'france-2', at: [2400, 140, 1500], hint: 'למרגלות ההרים' },
      { id: 'france-3', at: [900, 140, -2650], hint: 'מעל העיר בצפון' }],
    album: [
      { id: 'eiffel', name: 'מגדל אייפל', x: -700, z: EIFFEL_Z, reach: 600, fact: 'נבנה לתערוכה העולמית של 1889. גובהו כ-330 מטר.' },
      { id: 'arc', name: 'שער הניצחון', x: -1500, z: seineZ(-1500) - 420, reach: 500, fact: 'קשת ענק בראש שדרת השאנז אליזה, נחנכה ב-1836.' },
      { id: 'louvre', name: 'פירמידת הזכוכית', x: 300, z: seineZ(300) - 300, reach: 450, fact: 'הכניסה למוזיאון הלובר, נחנכה ב-1989.' },
      { id: 'alps', name: 'האלפים', x: 3000, z: 100, reach: 900, fact: 'הרכס הגבוה במערב אירופה. מון בלאן מתנשא לכ-4,800 מטר.' },
    ],
  },
  london: {
    title: 'זהות בדויה',
    arrive: [['radio', 'ברוכים הבאים ללונדון.'], ['radio', 'כאן רחפנים מתחזים לידידים. בודקים כל כתובת.']],
    cards: [{ id: 'london-1', at: [1700, 140, thamesZ(1700) - 450], hint: 'ליד גשר המגדל' }, { id: 'london-2', at: [-2300, 130, -1000], hint: 'מערבית לעיר' },
      { id: 'london-3', at: [2900, 170, -900], hint: 'ליד גורדי השחקים' }],
    album: [
      { id: 'towerbridge', name: 'גשר המגדל', x: 1700, z: thamesZ(1700), reach: 500, fact: 'נפתח ב-1894. החלק האמצעי עולה כדי שאוניות יעברו.' },
      { id: 'bigben', name: 'ביג בן', x: -750, z: WEST_Z, reach: 550, fact: 'ביג בן הוא בעצם שם הפעמון הגדול שבמגדל השעון.' },
      { id: 'eye', name: 'הגלגל של לונדון', x: -420, z: thamesZ(-420) + 205, reach: 450, fact: 'גלגל ענק בגובה 135 מטר, נפתח לקהל בשנת 2000.' },
    ],
  },
  usa: {
    title: 'השער',
    arrive: [['commander', 'ברוכים הבאים לארצות הברית.'], ['commander', 'הנחיל משתלט כאן על שער הניתוב הגדול.']],
    cards: [{ id: 'usa-1', at: [straitX(-1700), 140, -1700], hint: 'במפרץ, צפונית לגשר' }, { id: 'usa-2', at: [canyonX(2400), 140, 2400], hint: 'בקניון, אחרי הסכר' },
      { id: 'usa-3', at: [-200, 160, -3700], hint: 'צפונית לגורדי השחקים' }],
    album: [
      { id: 'goldengate', name: 'שער הזהב', x: straitX(-600), z: -600, reach: 600, fact: 'גשר תלוי שנפתח ב-1937. אורכו כ-2.7 ק״מ.' },
      { id: 'hoover', name: 'סכר הובר', x: DAM_X, z: 900, reach: 550, fact: 'סכר בטון על נהר הקולורדו, הושלם ב-1936 ומפיק חשמל.' },
      { id: 'skyline', name: 'גורדי השחקים', x: -150, z: -2650, reach: 650, fact: 'מגדלים גבוהים נבנים סביב שלד פלדה חזק.' },
      { id: 'canyon', name: 'הקניון', x: canyonX(-1500), z: -1500, reach: 600, fact: 'נהר חצב את הקניון בסלע, במשך מיליוני שנים.' },
    ],
  },
  japan: {
    title: 'סטטיק',
    arrive: [['radio', 'ברוכים הבאים ליפן.'], ['radio', 'מכאן סטטיק שולח את הנחיל.']],
    cards: [{ id: 'japan-1', at: [1700, 150, 1650], hint: 'ליד הטירה' }, { id: 'japan-2', at: [3000, 200, -1150], hint: 'למרגלות ההר' },
      { id: 'japan-3', at: [bayX(-2200) + 500, 130, -2200], hint: 'מעל המפרץ בצפון' }],
    album: [
      { id: 'fuji', name: 'הר פוג׳י', x: 3900, z: -2700, reach: 1300, fact: 'ההר הגבוה ביפן, 3,776 מטר. זהו הר געש.' },
      { id: 'tokyotower', name: 'מגדל טוקיו', x: -700, z: -2000, reach: 550, fact: 'מגדל שידור בגובה 333 מטר, נבנה ב-1958.' },
      { id: 'rainbow', name: 'גשר הקשת', x: bayX(-900), z: -900, reach: 550, fact: 'גשר מעל מפרץ טוקיו, נפתח ב-1993.' },
      { id: 'train', name: 'הרכבת המהירה', x: 900, z: -3300, reach: 500, fact: 'הרכבת המהירה ביפן נוסעת מאז 1964.' },
    ],
  },
  dubai: {
    title: 'אזור בונוס',
    arrive: [['radio', 'ברוכים הבאים לדובאי, אזור בונוס.'], ['radio', 'כאן אין שיעור חדש: רק משימות, קלפים ואתרים.']],
    cards: [{ id: 'dubai-1', at: [-4900, 120, -400], hint: 'מערבית לאי דקל', lesson: 'l17' },
      { id: 'dubai-2', at: [2900, 140, 800], hint: 'בין הדיונות', lesson: 'l18' },
      { id: 'dubai-3', at: [-1900, 160, -2900], hint: 'ליד חוף העיר', lesson: 'l19' }],
    album: [
      { id: 'burj', name: 'בורג׳ ח׳ליפה', x: BURJ.x, z: BURJ.z, reach: 600, fact: 'הבניין הגבוה בעולם: 828 מטר. נחנך ב-2010.' },
      { id: 'sail', name: 'מלון המפרש', x: SAIL.x, z: SAIL.z, reach: 500, fact: 'מלון בצורת מפרש, על אי מלאכותי קטן. נפתח ב-1999.' },
      { id: 'future', name: 'מוזיאון העתיד', x: MUSEUM.x, z: MUSEUM.z, reach: 450, fact: 'מבנה בצורת טבעת, בלי עמודים בתוכו. נפתח ב-2022.' },
      { id: 'palm', name: 'האי דקל', x: PALM.x, z: PALM.z, reach: 900, fact: 'אי מלאכותי בצורת עץ דקל, שנבנה מחול מקרקעית הים.' },
    ],
  },
  sydney: {
    title: 'אזור בונוס',
    arrive: [['radio', 'ברוכים הבאים לסידני, אזור בונוס.'], ['radio', 'כאן אין שיעור חדש: רק משימות, קלפים ואתרים.']],
    cards: [{ id: 'sydney-1', at: [BRIDGE.x - 600, 130, BRIDGE.z - 550], hint: 'צפונית לגשר', lesson: 'l18' },
      { id: 'sydney-2', at: [-5200, 200, 1200], hint: 'בהרים הכחולים', lesson: 'l19' },
      { id: 'sydney-3', at: [OCEAN_X - 500, 140, 1500], hint: 'מעל הצוקים', lesson: 'l20' }],
    album: [
      { id: 'opera', name: 'בית האופרה', x: OPERA.x, z: OPERA.z, reach: 480, fact: 'הגגות שלו נראים כמו מפרשים. נחנך ב-1973.' },
      { id: 'harbourbridge', name: 'גשר הנמל', x: BRIDGE.x, z: BRIDGE.z, reach: 480, fact: 'גשר קשת מפלדה שנפתח ב-1932. מכנים אותו "הקולב".' },
      { id: 'harbour', name: 'נמל סידני', x: 1600, z: harbourZ(1600), reach: 650, fact: 'אחד הנמלים הטבעיים הגדולים בעולם.' },
      { id: 'bluemountains', name: 'ההרים הכחולים', x: -6600, z: 0, reach: 1300, fact: 'רכס מיוער. שמן עצי האקליפטוס צובע את האוויר בכחול.' },
    ],
  },
  rome: {
    title: 'אזור בונוס',
    arrive: [['radio', 'ברוכים הבאים לרומא, אזור בונוס.'], ['radio', 'כאן אין שיעור חדש: רק משימות, קלפים ואתרים.']],
    cards: [{ id: 'rome-1', at: [-2600, 140, -1300], hint: 'מעל הכפר ליד הנהר', lesson: 'l20' },
      { id: 'rome-2', at: [4600, 180, 2600], hint: 'ליד הקשתות', lesson: 'l21' },
      { id: 'rome-3', at: [-200, 160, -4500], hint: 'צפונית לעיר העתיקה', lesson: 'l22' }],
    album: [
      { id: 'colosseum', name: 'הקולוסיאום', x: COLOSSEUM.x, z: COLOSSEUM.z, reach: 550, fact: 'זירה ענקית שנבנתה לפני כ-1,950 שנה, לעשרות אלפי צופים.' },
      { id: 'aqueduct', name: 'אמת המים', x: AQ(800, 0)[0], z: AQ(800, 0)[2], reach: 700, fact: 'הרומאים הובילו מים לעיר בתעלה על קשתות, בשיפוע קל.' },
      { id: 'tiber', name: 'נהר הטיבר', x: tiberX(-1500), z: -1500, reach: 450, fact: 'הנהר שעל גדותיו נוסדה רומא.' },
      { id: 'hills', name: 'שבע הגבעות', x: -400, z: -3700, reach: 450, fact: 'העיר העתיקה נבנתה על שבע גבעות, ממזרח לנהר.' },
    ],
  },
};

/** The very first take-off of a new pilot. {map} becomes the key or the button that opens the map. */
export const INTRO: Line[] = [
  ['commander', 'ברוכים הבאים לטייסת החבילות. אנחנו שומרים על רשת התקשורת של העולם.'],
  ['commander', 'החץ הצהוב מראה לאן לטוס. {map} פותח את המפה.'],
  ['radio', 'קרן צהובה: משימת סיפור. קרן סגולה: משימת צד. טסים לתוך הקרן.'],
];

/** After the last story mission of a region. {here} and {next} are region names. */
export const HANDOVER: Line[] = [
  ['commander', 'הרשת של {here} חזרה לפעול!'],
  ['commander', 'נפתח אזור חדש: {next}. טוסו אל שער הניתוב, הקרן הכחולה.'],
];

export const ENDING: Line[] = [
  ['static', 'שקט... רעש... שק...'],
  ['commander', 'הנחיל כבה. הרשת של העולם חזרה לפעול, וכל חבילה מגיעה ליעד.'],
  ['commander', 'תודה, טייסים. השמיים פתוחים: אספו קלפים והשלימו את האלבום.'],
];

/** What is said about the routing gate. */
export const GATE_LINES: Line[] = [['radio', 'שער הניתוב: בוחרים לאן לשלוח את החבילה, כלומר אתכם.']];
