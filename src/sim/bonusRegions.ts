/** The three bonus regions (Dubai, Sydney, Rome): the shape of the land, the famous places and the battle of each.
 *  Pure data, like regions.ts. They are opened by stars from the mini-games and never block the story. */
import { fbm, noise, smooth } from './noise';
import type { Box, Landmark, Region } from './regions';

const mix = (a: number, b: number, t: number) => a + (b - a) * t;

/** A river bed below sea level with gentle banks (the same shape as in regions.ts). */
function carve(land: number, distance: number, half: number, bank: number): number {
  if (distance < half) return -7;
  return mix(distance < half + 25 ? -7 + (distance - half) * 0.44 : 4, land, smooth(half + 25, half + bank, distance));
}

/** A point of a model turned by `turn` (as Object3D.rotation.y does it), placed at cx, cz. */
export function turned(cx: number, cz: number, turn: number, lx: number, lz: number): [number, number] {
  return [cx + lx * Math.cos(turn) + lz * Math.sin(turn), cz - lx * Math.sin(turn) + lz * Math.cos(turn)];
}

const box = (x: number, z: number, hw: number, hd: number, top: number): Box => ({ x, z, hw, hd, top });

// ---------------------------------------------------------------- Dubai ----------------------------------------------------------------

/** Signed distance to the Gulf shore (negative: at sea). The shore runs from south-west to north-east. */
export const dubaiCoast = (x: number, z: number) => (x + 0.35 * z + 2600) / 1.06;
/** The creek: an arm of the sea that ends in a lagoon, north of the base. */
export const creekZ = (x: number) => -3500 + 260 * Math.sin(x / 1300);
const CREEK_END = 1500;
export const creekDistance = (x: number, z: number) =>
  dubaiCoast(x, z) < -60 ? 1e9 : x < CREEK_END ? Math.abs(z - creekZ(x)) : Math.hypot(x - CREEK_END, z - creekZ(CREEK_END));

/** The palm island: trunk, spine, fronds and the crescent around them. */
export const PALM = { x: -3900, z: 400, crescent: 1030 };
export const SAIL = { x: -2450, z: -1250 };
export const BURJ = { x: -1000, z: -2000 };
export const MUSEUM = { x: -650, z: -2550 };

/** 1 on the dry sand of a rectangle, 0 in the sea, with a soft edge. */
const rect = (x: number, z: number, cx: number, cz: number, hw: number, hd: number) =>
  1 - smooth(-6, 10, Math.max(Math.abs(x - cx) - hw, Math.abs(z - cz) - hd));

export function palmIsland(x: number, z: number): number {
  if (Math.abs(z - PALM.z) > 1150 || x > -2500 || x < -5100) return 0;
  let land = rect(x, z, -3175, PALM.z, 575, 55);                       // the trunk, from the shore out to sea
  land = Math.max(land, rect(x, z, -3820, PALM.z, 45, 640));           // the spine the fronds grow from
  for (const k of [-4, -3, -2, -1, 1, 2, 3, 4]) land = Math.max(land, rect(x, z, -4160, PALM.z + k * 155, 330, 34));
  const r = Math.hypot(x - PALM.x, z - PALM.z);
  // the crescent: a breakwater around the far side
  const ring = 1 - smooth(-6, 10, Math.max(Math.abs(r - PALM.crescent) - 34, x - (PALM.x + 420)));
  land = Math.max(land, ring);
  return land;
}

/** The round island of the sail hotel and its causeway to the shore. */
function sailIsland(x: number, z: number): number {
  const round = 1 - smooth(-6, 10, Math.hypot(x - SAIL.x, z - SAIL.z) - 75);
  return Math.max(round, rect(x, z, SAIL.x + 170, SAIL.z, 150, 7));
}

function dubaiHeight(x: number, z: number): number {
  const c = dubaiCoast(x, z);
  let land = 4 + smooth(0, 1800, c) * 8 + fbm(x / 600, z / 600, 3) * 4;
  // long dune lines inland
  const dunes = smooth(400, 2600, x + (fbm(z / 2000, 2.2, 2) - 0.5) * 900);
  const ridge = 1 - Math.abs(fbm(x / 420 + z / 1300, z / 1000, 3) * 2 - 1);
  land += dunes * (10 + 52 * ridge * ridge);
  // the rocky mountains far in the east
  land += smooth(6200, 9200, x) * (140 + 520 * fbm(x / 1400, z / 1400, 5));
  const sea = -3 + Math.max(-22, c * 0.012);
  land = mix(sea, land, smooth(-30, 30, c));
  if (c < 60) land = mix(land, 3.2 + noise(x / 40, z / 40) * 0.6, Math.max(palmIsland(x, z), sailIsland(x, z)));
  return carve(land, creekDistance(x, z), 85, 170);
}

const burjGround = dubaiHeight(BURJ.x, BURJ.z), museumGround = dubaiHeight(MUSEUM.x, MUSEUM.z);
const DUBAI_BOXES: Box[] = [
  // the tower narrows as it rises (its collision parts)
  box(BURJ.x, BURJ.z, 24, 24, burjGround + 150), box(BURJ.x, BURJ.z, 14, 14, burjGround + 364), box(BURJ.x, BURJ.z, 6, 6, burjGround + 600),
  box(SAIL.x + 8, SAIL.z, 12, 10, 3 + 215), box(SAIL.x, SAIL.z, 40, 40, 3 + 40),
  box(MUSEUM.x, MUSEUM.z, 38, 30, museumGround + 75),
];
const dubaiTop = (x: number, z: number, height: number) => dubaiHeight(x, z) + height;

export const DUBAI: Region = {
  id: 'dubai', name: 'דובאי', base: 14, height: dubaiHeight, river: creekDistance, bonus: true,
  landmarks: [
    { model: 'burj_khalifa', x: BURJ.x, z: BURJ.z, lod: true },
    { model: 'sail_hotel', x: SAIL.x, z: SAIL.z, y: 3, turn: -0.4, lod: true },
    { model: 'ring_museum', x: MUSEUM.x, z: MUSEUM.z, turn: 0.35, lod: true },
    { model: 'sky_glass_a', x: -1300, z: -2350, turn: 0.4 }, { model: 'sky_glass_b', x: -1550, z: -1900, turn: -0.3 },
    { model: 'sky_glass_a', x: -1250, z: -1550, turn: 1.2 }, { model: 'sky_glass_b', x: -700, z: -1650, turn: 0.8 },
  ],
  boxes: [...DUBAI_BOXES, box(-1300, -2350, 30, 30, dubaiTop(-1300, -2350, 262)), box(-1550, -1900, 24, 24, dubaiTop(-1550, -1900, 192)),
    box(-1250, -1550, 30, 30, dubaiTop(-1250, -1550, 262)), box(-700, -1650, 24, 24, dubaiTop(-700, -1650, 192))],
  cities: [{ x: -1300, z: -2200, rx: 900, rz: 900, count: 420, hue: 0.1, light: 0.72, height: 30 },
    { x: -200, z: -3300, rx: 900, rz: 500, count: 260, hue: 0.09, light: 0.7, height: 14 }],
  route: [
    [-600, 260, -1200, 'אל העיר'], [BURJ.x + 300, 420, BURJ.z, 'ליד המגדל הגבוה'], [-2000, 180, -3200, 'מעל המפרץ'],
    [-3200, 140, PALM.z - 900, 'אל האי דקל'], [-4300, 140, PALM.z, 'מעל העלים'], [-2200, 170, 1500, 'לאורך החוף'],
    [2500, 230, 1800, 'מעל הדיונות'], [900, 300, 3300, 'מתיישרים לנחיתה'],
  ],
  raid: [
    { title: 'ספינות מול המפרש', hint: 'ספינות תותח במפרץ. המלון לא ייפגע', units: [['gunboat', -3200, 0, -1600],
      ['gunboat', -3500, 0, -900], ['wasp', -2700, 320, -2100]] },
    { title: 'להק מעל העיר', hint: 'רחפנים בין המגדלים', units: [['mosquito', -900, 420, -2900], ['wasp', -400, 380, -3200],
      ['mosquito', -1700, 400, -3000], ['jellyfish', -1200, 380, -3400]] },
    { title: 'תחנת שיבוש בדיונות', hint: 'מטרות קרקע ודבור ששומר עליהן', units: [['jammer', 3200, 0, -1200], ['turret', 3450, 0, -900],
      ['hornet', 2800, 400, -1500]] },
  ],
};

// ---------------------------------------------------------------- Sydney ----------------------------------------------------------------

/** The harbour runs from west to east into the ocean; the city is on its south shore. */
export const harbourZ = (x: number) => -2300 + 280 * Math.sin(x / 1500 + 1);
export const OCEAN_X = 5400;
export const oceanX = (z: number) => OCEAN_X + (fbm(z / 1800, 3.3, 3) - 0.5) * 900;
const BRIDGE_X = -1100;
/** Half the harbour's width: narrow up the river in the west, wider and uneven elsewhere, exact under the bridge. */
const harbourHalf = (x: number) => mix(80, 190, smooth(-4500, -2200, x))
  + 140 * (fbm(x / 700, 4.4, 3) - 0.5) * smooth(150, 600, Math.abs(x - BRIDGE_X)) * smooth(-4500, -2200, x);
/** Bays along the shores: x, side (+1 south, -1 north), radius. */
const COVES: [number, number, number][] = [[-2600, 1, 160], [600, 1, 150], [2600, 1, 190], [-1900, -1, 170], [300, -1, 160],
  [3300, -1, 210], [4300, 1, 150]];
const COVE_AT = COVES.map(([x, side, r]) => [x, harbourZ(x) + side * (190 + r * 0.35), r] as const);
/** Middle Harbour: an arm of water going north. */
const ARM = { x0: 1700, z0: harbourZ(1700), x1: 1950, z1: -3900, half: 100 };
/** Distance to the water's edge plus 190 (the harbour carves a channel 190 m either side of this). */
export function harbourDistance(x: number, z: number): number {
  let d = Math.abs(z - harbourZ(x)) - (harbourHalf(x) - 190);
  for (const [cx, cz, r] of COVE_AT) d = Math.min(d, Math.hypot(x - cx, z - cz) - (r - 190));
  const ax = ARM.x1 - ARM.x0, az = ARM.z1 - ARM.z0, t = Math.max(0, Math.min(1, ((x - ARM.x0) * ax + (z - ARM.z0) * az) / (ax * ax + az * az)));
  return Math.min(d, Math.hypot(x - ARM.x0 - ax * t, z - ARM.z0 - az * t) - (ARM.half - 190));
}

export const BRIDGE = { x: BRIDGE_X, z: harbourZ(BRIDGE_X), turn: Math.PI / 2 - Math.atan((280 / 1500) * Math.cos(BRIDGE_X / 1500 + 1)) };
export const OPERA = { x: -350, z: harbourZ(-350) + 300 };

function sydneyHeight(x: number, z: number): number {
  let land = 16 + fbm(x / 650, z / 650, 4) * 32;
  // the sandstone plateau of the Blue Mountains in the west
  land += smooth(-4800, -8200, x) * (200 + 480 * fbm(x / 1300, z / 1300, 5));
  // the land ends at the ocean in sandstone cliffs
  const coast = oceanX(z) - x;
  land = mix(mix(-8, -30, smooth(0, 700, -coast)), land + 40, smooth(0, 40, coast));
  return carve(land, Math.max(0, harbourDistance(x, z)), 190, 240);
}

const sydneyTop = (x: number, z: number, height: number) => sydneyHeight(x, z) + height;
const BRIDGE_BOXES: Box[] = [[-229, 20.5], [-229, -20.5], [229, 20.5], [229, -20.5]].map(([lx, lz]) => {
  const [x, z] = turned(BRIDGE.x, BRIDGE.z, BRIDGE.turn, lx!, lz!);
  return box(x, z, 11, 11, 90);
});

export const SYDNEY: Region = {
  id: 'sydney', name: 'סידני', base: 30, height: sydneyHeight, river: harbourDistance, bonus: true,
  landmarks: [
    { model: 'harbour_bridge', x: BRIDGE.x, z: BRIDGE.z, y: 0, turn: BRIDGE.turn, lod: true },
    { model: 'opera_house', x: OPERA.x, z: OPERA.z, lod: true },
    { model: 'sky_glass_a', x: -1000, z: -1550, turn: 0.2 }, { model: 'sky_glass_b', x: -750, z: -1450 },
    { model: 'sky_glass_b', x: -1300, z: -1450, turn: 0.5, scale: 1.2 }, { model: 'sky_brick', x: -1550, z: -1650 },
  ],
  boxes: [...BRIDGE_BOXES, box(OPERA.x, OPERA.z, 56, 88, sydneyTop(OPERA.x, OPERA.z, 55)), box(-1000, -1550, 28, 24, sydneyTop(-1000, -1550, 262)),
    box(-750, -1450, 22, 22, sydneyTop(-750, -1450, 192)), box(-1300, -1450, 26, 26, sydneyTop(-1300, -1450, 230)),
    box(-1550, -1650, 26, 20, sydneyTop(-1550, -1650, 112))],
  cities: [{ x: -1100, z: -1300, rx: 900, rz: 450, count: 380, hue: 0.07, light: 0.62, height: 22 },
    { x: -300, z: -3100, rx: 1600, rz: 500, count: 360, hue: 0.04, light: 0.6, height: 11 },
    { x: 2200, z: -800, rx: 1300, rz: 700, count: 300, hue: 0.06, light: 0.6, height: 10 }],
  route: [
    [-300, 230, -1300, 'אל הנמל'], [OPERA.x, 200, OPERA.z - 380, 'ליד בית האופרה'], [BRIDGE.x, 230, BRIDGE.z, 'מעל גשר הנמל'],
    [-3200, 160, harbourZ(-3200), 'במעלה הנהר'], [-5600, 520, -900, 'אל ההרים הכחולים'], [-2500, 260, 1800, 'חזרה מזרחה'],
    [3500, 150, 400, 'אל החוף'], [900, 300, 3300, 'מתיישרים לנחיתה'],
  ],
  raid: [
    { title: 'ספינות בנמל', hint: 'ספינות תותח על המים. הגשר והאופרה לא ייפגעו', units: [['gunboat', 1000, 0, harbourZ(1000)],
      ['gunboat', 2600, 0, harbourZ(2600)], ['mosquito', 1800, 300, -2700]] },
    { title: 'מדוזות מעל הגשר', hint: 'הן משבשות את הקשר', units: [['jellyfish', -1600, 360, -2600], ['wasp', -700, 340, -2900],
      ['mosquito', -2200, 300, -2300]] },
    { title: 'המנטה מעל הצוקים', hint: 'גדולה ואיטית', units: [['manta', 4300, 420, -1000], ['hornet', 3800, 380, -400]] },
  ],
};

// ---------------------------------------------------------------- Rome ----------------------------------------------------------------

/** The Tiber winds from north to south, west of the base. */
export const tiberX = (z: number) => -1500 + 380 * Math.sin(z / 1400 + 0.3) + (fbm(z / 1500, 7.7, 3) - 0.5) * 260;
export const COLOSSEUM = { x: 200, z: -3000 };
/** The seven hills of the old city: x, z, radius, height. */
export const HILLS: [number, number, number, number][] = [
  [-80, -2700, 240, 34], [-700, -3150, 200, 30], [-350, -2250, 260, 28], [550, -2650, 230, 26],
  [650, -3350, 300, 30], [150, -3650, 220, 26], [-400, -3700, 260, 30],
];
/** The aqueduct: eight arched spans in a straight line across the countryside. */
export const AQUEDUCT = { x: 3600, z: 2000, dx: -0.64, dz: -0.768, spans: 8, span: 200, level: 44 };

/** Distance from the aqueduct's line and how far along it (0..1). */
export function aqueductAt(x: number, z: number): { d: number; t: number } {
  const len = AQUEDUCT.spans * AQUEDUCT.span, px = x - AQUEDUCT.x, pz = z - AQUEDUCT.z;
  const along = px * AQUEDUCT.dx + pz * AQUEDUCT.dz;
  const t = Math.max(0, Math.min(len, along));
  return { d: Math.hypot(px - AQUEDUCT.dx * t, pz - AQUEDUCT.dz * t), t: t / len };
}

function romeHeight(x: number, z: number): number {
  let land = 24 + fbm(x / 900, z / 900, 4) * 24;
  for (const [hx, hz, r, h] of HILLS) land += h * (1 - smooth(r * 0.35, r, Math.hypot(x - hx, z - hz)));
  // the old volcano of the hills in the south-east
  land += (1 - smooth(1500, 4800, Math.hypot(x - 7800, z - 6600))) * (330 + 140 * fbm(x / 900, z / 900, 4));
  // the sea, far in the west
  land = mix(land, -20, smooth(-6600, -8200, x + (fbm(z / 2200, 1.3, 3) - 0.5) * 900));
  // the aqueduct stands on level ground
  const a = aqueductAt(x, z);
  land = mix(AQUEDUCT.level, land, smooth(40, 230, a.d));
  return carve(land, Math.abs(x - tiberX(z)), 65, 170);
}

const aqueductSpans = (): Landmark[] => Array.from({ length: AQUEDUCT.spans }, (_, i) => {
  const t = (i + 0.5) * AQUEDUCT.span;
  return { model: 'aqueduct', x: AQUEDUCT.x + AQUEDUCT.dx * t, z: AQUEDUCT.z + AQUEDUCT.dz * t, y: AQUEDUCT.level - 0.5,
    turn: Math.atan2(AQUEDUCT.dz, -AQUEDUCT.dx) + Math.PI, lod: true };
});

/** Thin columns along the aqueduct, so the arches are solid like any building. */
const aqueductBoxes = (): Box[] => Array.from({ length: AQUEDUCT.spans * 10 }, (_, i) => {
  const t = (i + 0.5) * (AQUEDUCT.span / 10);
  return box(AQUEDUCT.x + AQUEDUCT.dx * t, AQUEDUCT.z + AQUEDUCT.dz * t, 7, 7, AQUEDUCT.level + 35);
});

export const ROME: Region = {
  id: 'rome', name: 'רומא', base: 40, height: romeHeight, river: (x, z) => Math.abs(x - tiberX(z)), bonus: true,
  landmarks: [
    { model: 'colosseum', x: COLOSSEUM.x, z: COLOSSEUM.z, turn: 0.3, lod: true },
    ...aqueductSpans(),
  ],
  boxes: [box(COLOSSEUM.x, COLOSSEUM.z, 90, 85, romeHeight(COLOSSEUM.x, COLOSSEUM.z) + 50), ...aqueductBoxes()],
  cities: [{ x: -250, z: -3000, rx: 1300, rz: 1000, count: 700, hue: 0.06, light: 0.52, height: 15 },
    { x: -2600, z: -1500, rx: 700, rz: 900, count: 220, hue: 0.07, light: 0.54, height: 11 }],
  route: [
    [-300, 230, -1300, 'אל העיר העתיקה'], [COLOSSEUM.x, 230, COLOSSEUM.z, 'מעל הקולוסיאום'], [tiberX(-2200), 140, -2200, 'נמוך מעל הטיבר'],
    [-2400, 200, 600, 'מעל הכפרים'], [1200, 200, 1500, 'אל אמת המים'], [3600, 160, 2400, 'לאורך הקשתות'],
    [5000, 520, 4200, 'מעל הגבעות'], [900, 300, 3300, 'מתיישרים לנחיתה'],
  ],
  raid: [
    { title: 'להק מעל הקשתות', hint: 'רחפנים ליד אמת המים. הקשתות לא ייפגעו', units: [['mosquito', 2600, 300, 300],
      ['wasp', 3100, 330, 900], ['mosquito', 2200, 320, 1300]] },
    { title: 'עמדות בגבעות', hint: 'תותח ומכ״ם בשדות', units: [['turret', 4300, 0, 3000], ['radar', 4700, 0, 3400],
      ['wasp', 4000, 380, 2500]] },
    { title: 'הדבורים מעל העיר', hint: 'מהירים. טיל נעול עושה את העבודה', units: [['hornet', 900, 380, -2300],
      ['hornet', -600, 400, -2600], ['jellyfish', 300, 360, -1900]] },
  ],
};
