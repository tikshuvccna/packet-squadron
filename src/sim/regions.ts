/** The open-world regions: shape of the land, where the famous places stand and the sightseeing route. Pure data. */
import { DUBAI, ROME, SYDNEY } from './bonusRegions';
import type { EnemyKind } from './combat';
import { fbm, noise, smooth } from './noise';

/** The six regions of the story, one per lesson, and the three bonus regions (side missions only). */
export type StoryRegion = 'israel' | 'egypt' | 'london' | 'france' | 'usa' | 'japan';
export type BonusRegion = 'dubai' | 'sydney' | 'rome';
export type RegionId = StoryRegion | BonusRegion;
export const BONUS_IDS: BonusRegion[] = ['dubai', 'sydney', 'rome'];
export const isBonus = (id: RegionId): id is BonusRegion => (BONUS_IDS as RegionId[]).includes(id);

/** A group of enemies that appears together: kind, x, height (air only), z. */
export interface Wave { title: string; hint: string; units: [EnemyKind, number, number, number][] }

/** lod: drawn with the model's own simple shape (its LOD1 part) when far away. */
export interface Landmark { model: string; x: number; z: number; turn?: number; y?: number; scale?: number; lod?: boolean }
/** Axis aligned solid box. top is measured from the sea. */
export interface Box { x: number; z: number; hw: number; hd: number; top: number }
export interface City { x: number; z: number; rx: number; rz: number; count: number; hue: number; light: number;
  height: number }

export interface Region {
  id: RegionId;
  name: string;
  base: number;                                       // height of the air base
  height?: (x: number, z: number) => number;          // Israel keeps its own function in terrain.ts
  river?: (x: number, z: number) => number;           // distance to the middle of the river
  landmarks: Landmark[];
  boxes: Box[];
  cities: City[];
  route: [number, number, number, string][];
  raid: Wave[];                       // the battle of the chapter (Israel's battles are in mission.ts)
  bonus?: boolean;
}

const mix = (a: number, b: number, t: number) => a + (b - a) * t;

export const nileX = (z: number) => -1650 + 480 * Math.sin(z / 2500) + (fbm(z / 1400, 4.2, 3) - 0.5) * 260;
export const thamesZ = (x: number) => -2200 + 350 * Math.sin(x / 1700);

/** A river bed below sea level with gentle banks, blended into the land around it. */
function carve(land: number, distance: number, half: number, bank: number): number {
  if (distance < half) return -7;
  return mix(distance < half + 25 ? -7 + (distance - half) * 0.44 : 4, land, smooth(half + 25, half + bank, distance));
}

function egyptHeight(x: number, z: number): number {
  const d = Math.abs(x - nileX(z));
  const away = smooth(500, 1700, d);
  const ridge = 1 - Math.abs(fbm(x / 520, z / 900, 4) * 2 - 1);
  let land = 9 + away * (14 + 46 * ridge * ridge * ridge) + smooth(4600, 8000, Math.abs(x)) * (120 + 280 * fbm(x / 1300, z / 1300, 4));
  // the stone plateau of the pyramids
  const plateau = 1 - smooth(850, 1500, Math.hypot(x - 2650, z + 1250));
  land = mix(land, 34 + noise(x / 90, z / 90) * 1.5, plateau);
  return carve(land, d, 150, 330);
}

function londonHeight(x: number, z: number): number {
  const far = smooth(3800, 8000, Math.hypot(x * 0.8, z + 1500));
  const land = 8 + fbm(x / 800, z / 800, 3) * 7 + far * (20 + 110 * fbm(x / 1600, z / 1600, 4));
  return carve(land, Math.abs(z - thamesZ(x)), 125, 230);
}

/** A pyramid as three shrinking boxes, so a plane can pass beside the slope. */
function pyramid(x: number, z: number, half: number, ground: number, height: number): Box[] {
  return [0.75, 0.45, 0.18].map((k, i) => ({ x, z, hw: half * k, hd: half * k, top: ground + height * [0.25, 0.55, 0.85][i]! }));
}

export const seineZ = (x: number) => -1900 + 420 * Math.sin(x / 1500 + 0.6);
/** The strait under the Golden Gate runs north to south, west of the base. */
export const straitX = (z: number) => -2500 + 160 * Math.sin(z / 1900);
/** The deep canyon with the dam, east of the base. */
export const canyonX = (z: number) => 3300 + 260 * Math.sin(z / 1100);
export const FUJI = { x: 3900, z: -2700, radius: 2600, top: 980 };

function franceHeight(x: number, z: number): number {
  const alps = smooth(2200, 5200, x + (fbm(z / 2100, 6.3, 3) - 0.5) * 900);
  const ridge = 1 - Math.abs(fbm(x / 900, z / 900, 5) * 2 - 1);
  const land = 10 + fbm(x / 700, z / 700, 3) * 9 + alps * (80 + 720 * ridge * ridge);
  return carve(land, Math.abs(z - seineZ(x)) + alps * 4000, 105, 220);
}

function usaHeight(x: number, z: number): number {
  const east = smooth(2000, 3000, x), ridge = 1 - Math.abs(fbm(x / 600, z / 800, 4) * 2 - 1);
  const mesa = east * (90 + 190 * smooth(0.35, 0.65, fbm(x / 900, z / 900, 3)) + 40 * ridge);
  let land = 9 + fbm(x / 800, z / 800, 3) * 8 + mesa;
  const canyon = Math.abs(x - canyonX(z));
  if (canyon < 420) land = mix(-9, land, smooth(95, 420, canyon));
  // the open ocean west of the strait
  land = mix(land, -25, smooth(3600, 4800, -x));
  return carve(land, Math.abs(x - straitX(z)), 330, 300);
}

function japanHeight(x: number, z: number): number {
  let land = 9 + fbm(x / 700, z / 700, 4) * 12 + smooth(3000, 7500, Math.hypot(x, z + 800)) * 150 * fbm(x / 1400, z / 1400, 4);
  const d = Math.hypot(x - FUJI.x, z - FUJI.z) / FUJI.radius;
  if (d < 1) land = Math.max(land, 9 + (FUJI.top - 9) * (1 - d) ** 1.55 + noise(x / 60, z / 60) * 5 * (1 - d));
  // the castle stands on its own low hill
  land += 46 * (1 - smooth(120, 520, Math.hypot(x - 1500, z - 1000)));
  land = mix(land, -22, smooth(4200, 5400, -x));
  return carve(land, Math.abs(x - bayX(z)), 300, 260);
}
export const bayX = (z: number) => -3000 + 140 * Math.sin(z / 1500);

const box = (x: number, z: number, hw: number, hd: number, top: number): Box => ({ x, z, hw, hd, top });

export const REGIONS: Record<RegionId, Region> = {
  israel: {
    id: 'israel', name: 'ישראל', base: 60, landmarks: [], boxes: [], cities: [], raid: [],
    route: [
      [0, 210, -2100, 'טבעת ראשונה'], [1300, 330, -2300, 'אל המדבר'], [2600, 360, -300, 'לכיוון מצדה'],
      [3300, 330, 1800, 'מעל מצדה'], [4700, 75, 2700, 'נמוך מעל ים המלח'], [5200, 65, 800, 'לאורך החוף'],
      [3000, 420, -900, 'עולים חזרה'], [900, 300, 3300, 'מתיישרים לנחיתה'],
    ],
  },
  egypt: {
    id: 'egypt', name: 'מצרים', base: 42, height: egyptHeight, river: (x, z) => Math.abs(x - nileX(z)),
    landmarks: [
      { model: 'pyramid_great', x: 2350, z: -1550, y: 33 }, { model: 'pyramid_second', x: 2700, z: -1200, y: 33 },
      { model: 'pyramid_small', x: 3000, z: -900, y: 33 },
      { model: 'cairo_tower', x: -950, z: -1100 }, { model: 'sky_brick', x: -820, z: -760 },
      ...[-3200, -2100, -950, 250, 1500, 2700].map((z, i) => ({ model: 'felucca', x: nileX(z) + (i % 2 ? 60 : -60), z,
        y: 0.3, turn: i * 0.9, scale: 2 })),
      ...[-2500, -1800, -300, 900, 2100].flatMap((z, i) => [
        { model: 'house_nile_a', x: nileX(z) + 330, z, turn: i },
        { model: 'house_nile_b', x: nileX(z + 160) - 340, z: z + 160, turn: i * 1.7 },
      ]),
    ],
    boxes: [...pyramid(2350, -1550, 115, 33, 139), ...pyramid(2700, -1200, 107, 33, 143),
      ...pyramid(3000, -900, 52, 33, 65), { x: -950, z: -1100, hw: 12, hd: 12, top: 196 }],
    cities: [{ x: -850, z: -500, rx: 650, rz: 1500, count: 520, hue: 0.09, light: 0.62, height: 16 },
      { x: -2500, z: -900, rx: 420, rz: 1200, count: 220, hue: 0.08, light: 0.58, height: 12 }],
    route: [
      [0, 210, -1900, 'יוצאים למדבר'], [1500, 260, -2300, 'לכיוון הפירמידות'], [2350, 300, -1550, 'מעל הפירמידה הגדולה'],
      [3300, 190, -700, 'סביב המישור'], [1500, 200, 400, 'חזרה לנילוס'], [-1250, 100, 200, 'נמוך מעל הנילוס'],
      [-950, 290, -1100, 'מעל מגדל קהיר'], [900, 300, 3300, 'מתיישרים לנחיתה'],
    ],
    raid: [
      { title: 'להק מעל הנילוס', hint: 'רחפנים מגינים על המשדרים',
        units: [['mosquito', -500, 280, -1700], ['mosquito', -900, 320, -2000], ['wasp', -200, 340, -2300]] },
      { title: 'השתיקו את המשדרים', hint: 'מגדל שיבוש ומכ״ם ליד הפירמידות',
        units: [['jammer', 1900, 0, -1900], ['radar', 3300, 0, -1500], ['turret', 2100, 0, -750], ['mosquito', 2500, 330, -2000]] },
      { title: 'הדבורים והמדוזה', hint: 'מעל המישור', units: [['hornet', 2000, 360, -600], ['hornet', 3100, 400, -200],
        ['jellyfish', 2500, 300, -1900]] },
    ],
  },
  london: {
    id: 'london', name: 'לונדון', base: 30, height: londonHeight, river: (x, z) => Math.abs(z - thamesZ(x)),
    landmarks: [
      { model: 'tower_bridge', x: 1700, z: thamesZ(1700), turn: Math.PI / 2, y: -3 },
      { model: 'westminster', x: -750, z: thamesZ(-750) - 235, turn: -0.2 },
      { model: 'london_eye', x: -420, z: thamesZ(-420) + 205, turn: -0.2 },
      { model: 'sky_glass_a', x: 2500, z: -1380 }, { model: 'sky_glass_b', x: 2750, z: -1560, turn: 0.5 },
      { model: 'sky_brick', x: 2360, z: -1620 },
    ],
    boxes: [{ x: -750, z: thamesZ(-750) - 235, hw: 135, hd: 55, top: 62 },
      { x: -420, z: thamesZ(-420) + 205, hw: 66, hd: 20, top: 145 },
      { x: 2500, z: -1380, hw: 26, hd: 21, top: 275 }, { x: 2750, z: -1560, hw: 22, hd: 22, top: 205 },
      { x: 1700, z: thamesZ(1700) - 40, hw: 16, hd: 12, top: 62 }, { x: 1700, z: thamesZ(1700) + 40, hw: 16, hd: 12, top: 62 }],
    cities: [{ x: -300, z: -2200, rx: 2400, rz: 1100, count: 750, hue: 0.05, light: 0.5, height: 17 },
      { x: 2600, z: -1500, rx: 700, rz: 600, count: 160, hue: 0.58, light: 0.55, height: 40 },
      { x: -2600, z: 300, rx: 900, rz: 1300, count: 260, hue: 0.04, light: 0.46, height: 13 }],
    route: [
      [0, 190, -1450, 'אל התמזה'], [-420, 260, -2050, 'מעל הגלגל'], [-1450, 180, -2480, 'מעבר לביג בן'],
      [100, 90, thamesZ(100), 'נמוך מעל הנהר'], [1700, 130, thamesZ(1700), 'מעל גשר המגדל'],
      [3150, 330, -1250, 'מעל גורדי השחקים'], [2000, 300, 900, 'פונים הביתה'], [900, 300, 3300, 'מתיישרים לנחיתה'],
    ],
    raid: [
      { title: 'מתחזים מעל התמזה', hint: 'רחפנים שמתחזים לידידים', units: [['wasp', -300, 300, -2500], ['wasp', 500, 330, -2600],
        ['mosquito', -900, 280, -2000]] },
      { title: 'ספינות בנהר', hint: 'ספינות תותח על התמזה', units: [['gunboat', -1900, 0, thamesZ(-1900)],
        ['gunboat', 900, 0, thamesZ(900)], ['jellyfish', 0, 300, -2100]] },
      { title: 'המנטה והדבור', hint: 'מעל גורדי השחקים', units: [['manta', 2300, 420, -2200], ['hornet', 1500, 360, -1500]] },
    ],
  },
  france: {
    id: 'france', name: 'צרפת', base: 52, height: franceHeight, river: (x, z) => Math.abs(z - seineZ(x)),
    landmarks: [
      { model: 'eiffel_tower', x: -700, z: seineZ(-700) + 330 },
      { model: 'arc_triomphe', x: -1500, z: seineZ(-1500) - 420, turn: 0.4 },
      { model: 'glass_pyramid', x: 300, z: seineZ(300) - 300 },
      ...[[2900, -600], [3150, -250], [2750, 300], [3300, 650], [3000, 1200], [3600, -900]].map(([x, z], i) =>
        ({ model: 'chalet', x: x!, z: z!, turn: i * 1.3, scale: 1.6 })),
      ...[[2300, 250], [2750, 120], [3200, -10], [3650, -140], [4100, -270]].map(([x, z]) => ({ model: 'cable_pylon', x: x!, z: z!, scale: 1.4 })),
      { model: 'cable_cabin', x: 2975, z: 55, y: franceHeight(2975, 55) + 48, scale: 2 },
    ],
    boxes: [box(-700, seineZ(-700) + 330, 40, 40, 360), box(-1500, seineZ(-1500) - 420, 26, 14, 64)],
    cities: [{ x: -500, z: -1900, rx: 2200, rz: 1100, count: 800, hue: 0.09, light: 0.66, height: 17 }],
    route: [
      [0, 190, -1200, 'אל פריז'], [-700, 430, seineZ(-700) + 330, 'מעל מגדל אייפל'], [-1900, 200, -2500, 'מעל שער הניצחון'],
      [300, 130, seineZ(300), 'נמוך מעל הסיין'], [2200, 360, -1500, 'לכיוון האלפים'], [3200, 620, 100, 'מעל הרי השלג'],
      [2300, 420, 1900, 'יורדים מהעמק'], [900, 300, 3300, 'מתיישרים לנחיתה'],
    ],
    raid: [
      { title: 'להק מעל פריז', hint: 'רחפנים סביב המגדל', units: [['wasp', -900, 450, -1600], ['mosquito', -300, 300, -1900],
        ['mosquito', -1300, 320, -1300]] },
      { title: 'המנטה מעל המגדל', hint: 'גדולה ואיטית, יורה לכל הכיוונים', units: [['manta', -500, 520, -2200],
        ['hornet', 300, 380, -2400]] },
      { title: 'עמדות בעמק', hint: 'תותחים ומשגר טילים למרגלות ההרים', units: [['turret', 2000, 0, -700], ['sam', 2150, 0, -350],
        ['radar', 1900, 0, -100], ['hornet', 2300, 460, -900]] },
    ],
  },
  usa: {
    id: 'usa', name: 'ארצות הברית', base: 34, height: usaHeight,
    river: (x, z) => Math.min(Math.abs(x - straitX(z)), Math.abs(x - canyonX(z))),
    landmarks: [
      { model: 'golden_gate', x: straitX(-600), z: -600, y: -2 },
      { model: 'hoover_dam', x: canyonX(900), z: 900, y: -10, scale: 1.5 },
      { model: 'sky_deco_spire', x: -420, z: -2700 }, { model: 'sky_crown', x: -80, z: -2520 },
      { model: 'sky_glass_a', x: -700, z: -2450, turn: 0.4 }, { model: 'sky_glass_b', x: 260, z: -2800 },
      { model: 'sky_brick', x: -230, z: -2950 }, { model: 'sky_glass_a', x: 450, z: -2420, turn: 1 },
    ],
    boxes: [box(-420, -2700, 32, 32, 400), box(-80, -2520, 24, 24, 320), box(-700, -2450, 28, 24, 280),
      box(260, -2800, 22, 22, 210), box(450, -2420, 28, 24, 280),
      box(straitX(-600) - 215, -600, 14, 18, 205), box(straitX(-600) + 215, -600, 14, 18, 205)],
    cities: [{ x: -150, z: -2650, rx: 1100, rz: 800, count: 420, hue: 0.58, light: 0.55, height: 42 },
      { x: -1500, z: 300, rx: 600, rz: 1500, count: 280, hue: 0.07, light: 0.6, height: 12 }],
    route: [
      [-700, 230, -900, 'אל המפרץ'], [straitX(-600), 330, -600, 'מעל שער הזהב'], [-2300, 200, -2000, 'לאורך המים'],
      [-250, 500, -2650, 'בין גורדי השחקים'], [1900, 420, -1700, 'מזרחה למדבר'], [canyonX(900), 420, 900, 'מעל סכר הובר'],
      [2000, 380, 2400, 'פונים הביתה'], [900, 300, 3300, 'מתיישרים לנחיתה'],
    ],
    raid: [
      { title: 'ספינות במפרץ', hint: 'ספינות תותח ליד הגשר', units: [['gunboat', straitX(-1500), 0, -1500],
        ['gunboat', straitX(500), 0, 500], ['wasp', -1900, 360, -600]] },
      { title: 'דבורים בין המגדלים', hint: 'מהירים. טיל נעול עושה את העבודה', units: [['hornet', -400, 520, -2200],
        ['hornet', 300, 480, -2100], ['jellyfish', -1100, 400, -2900]] },
      { title: 'נושאת הרחפנים', hint: 'בים הפתוח, והיא יורה טילים', units: [['carrier', -5600, 0, -700], ['manta', -4700, 350, -400]] },
    ],
  },
  japan: {
    id: 'japan', name: 'יפן', base: 36, height: japanHeight, river: (x, z) => Math.abs(x - bayX(z)),
    landmarks: [
      { model: 'tokyo_tower', x: -700, z: -2000 },
      { model: 'rainbow_bridge', x: bayX(-900), z: -900, y: -2 },
      { model: 'japan_castle', x: 1500, z: 1000, scale: 1.5 },
      { model: 'bullet_train', x: 900, z: -3300, turn: Math.PI / 2, scale: 2 },
      ...[[1200, 650], [1850, 700], [1950, 1350], [1100, 1450], [900, 950], [-1200, 500], [-1400, 900], [-900, 1100]].map(([x, z], i) =>
        ({ model: i % 3 ? 'house_japan_a' : 'house_japan_b', x: x!, z: z!, turn: i * 0.9, scale: 1.5 })),
    ],
    boxes: [box(-700, -2000, 30, 30, 380), box(1500, 1000, 48, 40, 160)],
    cities: [{ x: -900, z: -1900, rx: 1300, rz: 1000, count: 650, hue: 0.6, light: 0.62, height: 24 }],
    route: [
      [-200, 230, -1100, 'אל טוקיו'], [-700, 450, -2000, 'מעל מגדל טוקיו'], [bayX(-900), 240, -900, 'מעל הגשר במפרץ'],
      [-1600, 260, 1100, 'לאורך הכפרים'], [1500, 260, 1000, 'מעל הטירה'], [2500, 640, -1300, 'מטפסים אל ההר'],
      [2600, 450, 2200, 'יורדים'], [900, 300, 3300, 'מתיישרים לנחיתה'],
    ],
    raid: [
      { title: 'פרקו את עמדות הנחיל', hint: 'מגדל שיבוש, מכ״ם, דלק ומפעל. הם לא יורים', units: [['jammer', 1700, 0, -900],
        ['radar', 2000, 0, -650], ['fuel', 1600, 0, -450], ['factory', 2150, 0, -1100], ['turret', 1850, 0, -800]] },
      { title: 'השמידו את ליבת הנוזקה', hint: 'שני דבורים מגינים עליה', units: [['core', 900, 0, -2900],
        ['hornet', 500, 380, -2600], ['hornet', 1300, 420, -3100]] },
      { title: 'ספינת האם!', hint: 'גדולה וחזקה. המשיכו לירות, והתרחקו כשהמצב נמוך', units: [['boss', 300, 520, -1700],
        ['mosquito', -100, 420, -1500], ['mosquito', 800, 440, -1400]] },
    ],
  },
  dubai: DUBAI, sydney: SYDNEY, rome: ROME,
};
