/** The ground of the current region. X = east, -Z = north, metres. Israel is described here, the others in regions.ts. */
import { fbm, noise, smooth } from './noise';
import { REGIONS, type Box, type Region, type RegionId } from './regions';

export { fbm, noise, smooth };
export type { Box };

export const HALF = 12000;
export let BASE_H = 60;
export let region: Region = REGIONS.israel;
export const RUNWAY = { halfLength: 800, halfWidth: 30 };
export const MASADA = { x: 3300, z: 1800, a: 200, b: 340, top: 232 };
export const CITY = { x: -5300, z: -1600 };
export const DEAD_SEA = { x0: 3700, x1: 6700, z0: -4200, z1: 6200 };

const mix = (a: number, b: number, t: number) => a + (b - a) * t;

export function coastX(z: number): number {
  return -6200 + (fbm(z / 2600, 3.1, 3) - 0.5) * 1100;
}

export function heightAt(x: number, z: number): number {
  return airBase(x, z, region.height ? region.height(x, z) : israelHeight(x, z));
}

function israelHeight(x: number, z: number): number {
  const coast = coastX(z);
  const inland = x - coast;
  // plain rising from the sea, central hills
  let h = inland < 0 ? Math.max(-40, inland * 0.12) : 2 + smooth(0, 1200, inland) * 24;
  const hills = Math.exp(-(((x + 1900) / 1900) ** 2));
  h += smooth(300, 1600, inland) * hills * (90 + 520 * fbm(x / 1300, z / 1300, 5));
  // dry desert with eroded gullies
  const desert = smooth(300, 1900, x) * smooth(100, 900, inland);
  const ridged = 1 - Math.abs(fbm(x / 700, z / 900, 5) * 2 - 1);
  h += desert * (35 + 150 * ridged * ridged * ridged);
  // the rift and the Dead Sea
  const wobble = (fbm(z / 1900, 8.4, 3) - 0.5) * 700;
  const rift = 1 - smooth(750, 1900, Math.abs(x - 5200 - wobble));
  const wet = smooth(DEAD_SEA.z0, DEAD_SEA.z0 + 900, z) * (1 - smooth(DEAD_SEA.z1 - 900, DEAD_SEA.z1, z));
  h = mix(h, mix(14 + 10 * noise(x / 220, z / 220), -22, wet), rift);
  // mountains east of the rift
  const east = smooth(6300, 8600, x + wobble);
  h += east * (260 + 620 * fbm(x / 1500, z / 1500, 5));
  // Masada: a boat-shaped mesa with steep cliffs
  const d = Math.hypot((x - MASADA.x) / MASADA.a, (z - MASADA.z) / MASADA.b);
  if (d < 1.9) {
    const edge = 1 + (noise(x / 45, z / 45) - 0.5) * 0.16;
    const cliff = smooth(edge, edge + 0.55, d);
    h = mix(MASADA.top, h, cliff) + (d < edge ? (noise(x / 30, z / 30) - 0.5) * 1.5 : 0);
  }
  return h;
}

/** Every region has the same flat air base around the origin, with a clear approach. */
function airBase(x: number, z: number, h: number): number {
  // keep the approach to the runway low
  const side = 1 - smooth(350, 1100, Math.abs(x));
  const along = Math.max(0, Math.abs(z) - 1300);
  if (side > 0 && along < 6000) h = mix(h, Math.min(h, BASE_H + along * 0.035), side);
  // flat air base
  const outside = Math.hypot(Math.max(0, Math.abs(x) - 420), Math.max(0, Math.abs(z) - 1250));
  return mix(BASE_H, h, smooth(0, 850, outside));
}

export function onRunway(x: number, z: number): boolean {
  return Math.abs(x) <= RUNWAY.halfWidth && Math.abs(z) <= RUNWAY.halfLength;
}

export const OBSTACLES: Box[] = [];

/** A flat deck the plane can land on and roll along (top: metres above the sea). */
export interface Deck { x: number; z: number; hw: number; hd: number; top: number }
/** The squadron's unmanned carrier at sea off the Haifa port, bow to the north. Its deck is the top of the model's
 *  deck part (the model floats 8 m deep); lane: the landing line, a little right of the middle. Wires: arresting
 *  cables, from the stern; catapult: where the launch starts. */
export const CARRIER = { x: Math.round(coastX(-3400) - 1700), z: -3400, top: 10, hw: 37.5, hd: 150, lane: 5,
  wires: [119, 80] as [number, number], catapult: { x: -6.8, z: -65 } };
export const DECKS: Deck[] = [];

function obstacles(): void {
  const base: Box[] = [
    { x: 210, z: 120, hw: 9, hd: 9, top: BASE_H + 32 },          // control tower
    { x: 190, z: 330, hw: 22, hd: 20, top: BASE_H + 14 },        // hangar 1
    { x: 190, z: 400, hw: 22, hd: 20, top: BASE_H + 14 },        // hangar 2
  ];
  const city: Box[] = region.id !== 'israel' ? [] : [
    { x: CITY.x - 55, z: CITY.z, hw: 24, hd: 24, top: heightAt(CITY.x, CITY.z) + 185 },
    { x: CITY.x + 5, z: CITY.z + 30, hw: 24, hd: 24, top: heightAt(CITY.x, CITY.z) + 165 },
    { x: CITY.x + 60, z: CITY.z - 10, hw: 22, hd: 22, top: heightAt(CITY.x, CITY.z) + 150 },
  ];
  // the carrier's island (its control tower and radar mast) is solid; its deck is ground
  const island: Box[] = region.id !== 'israel' ? [] : [{ x: CARRIER.x + 28.3, z: CARRIER.z - 4, hw: 8, hd: 19, top: CARRIER.top + 27 }];
  OBSTACLES.splice(0, OBSTACLES.length, ...base, ...region.boxes, ...city, ...island);
  DECKS.splice(0, DECKS.length, ...(region.id !== 'israel' ? [] : [{ x: CARRIER.x, z: CARRIER.z, hw: CARRIER.hw, hd: CARRIER.hd,
    top: CARRIER.top }]));
}

/** What the wheels stand on: the ground, the sea floor, or a carrier's deck. */
export function groundAt(x: number, z: number): number {
  for (const d of DECKS) if (Math.abs(x - d.x) <= d.hw && Math.abs(z - d.z) <= d.hd) return Math.max(d.top, heightAt(x, z));
  return heightAt(x, z);
}

/** The deck under this point, if any. */
export const deckAt = (x: number, z: number): Deck | null =>
  DECKS.find((d) => Math.abs(x - d.x) <= d.hw && Math.abs(z - d.z) <= d.hd) ?? null;

/** Must run before the world is built. */
export function setRegion(id: RegionId): void {
  region = REGIONS[id];
  BASE_H = region.base;
  obstacles();
}

/** The roof of the highest building within `radius` of this point (0 when there is none). */
export function obstacleTop(x: number, z: number, radius: number): number {
  let top = 0;
  for (const b of OBSTACLES) {
    if (Math.abs(x - b.x) < b.hw + radius && Math.abs(z - b.z) < b.hd + radius) top = Math.max(top, b.top);
  }
  return top;
}

export function hitsObstacle(x: number, y: number, z: number, radius: number): boolean {
  return OBSTACLES.some((b) => Math.abs(x - b.x) < b.hw + radius && Math.abs(z - b.z) < b.hd + radius && y < b.top);
}

obstacles();
