/** Scenery that makes each region lively: trees, houses, ships, balloons. Where everything stands, as pure data.
 *  The view loads the models and shows only those that exist. None of it is solid. */
import { noise } from './noise';
import { AQUEDUCT, creekZ, harbourZ, OCEAN_X, PALM, tiberX } from './bonusRegions';
import { bayX, nileX, seineZ, straitX, thamesZ, type RegionId } from './regions';
import { CARRIER, coastX, heightAt, region } from './terrain';

/** lift: height above the ground (or above the sea for things that float). */
export interface Spot { x: number; y: number; z: number; turn: number; scale: number }
export type Decor = Record<string, Spot[]>;

export const FLOATS = new Set(['cargo_ship', 'ferry', 'sailboat', 'carrier', 'salt_formation']);
export const FLIES = new Set(['hot_air_balloon']);
/** How deep each floating thing sits: the models are built from the keel up. */
const DRAUGHT: Record<string, number> = { cargo_ship: 5, ferry: 2.2, sailboat: 2.4, carrier: 8, salt_formation: 0.2 };

/** Kept clear: the air base and the way in and out of it. */
export const clear = (x: number, z: number) => !(Math.abs(x) < 480 && Math.abs(z) < 1400)
  && !(Math.abs(x) < 130 && Math.abs(z) < 3200);

/** Groves of model trees around these places; plainer trees fill the distance. */
interface Grove { x: number; z: number; r: number; n: number; trees: string[] }
/** A cluster of houses around a place. */
interface Village { x: number; z: number; rx: number; rz: number; n: number; houses: string[] }
type Single = [model: string, x: number, z: number, turn?: number, lift?: number, scale?: number];

interface Plan { groves: Grove[]; villages: Village[]; singles: Single[] }

const grove = (x: number, z: number, r: number, n: number, ...trees: string[]): Grove => ({ x, z, r, n, trees });
const village = (x: number, z: number, rx: number, rz: number, n: number, ...houses: string[]): Village =>
  ({ x, z, rx, rz, n, houses });

const DESERT = ['house_desert_a', 'house_desert_b', 'house_desert_c'];
const EURO = ['euro_house_a', 'euro_house_b', 'euro_house_c', 'euro_office'];
const MODERN = ['city_block_a', 'city_block_b', 'city_block_c', 'city_block_d'];
const QUARTER = Math.PI / 2;

function plan(id: RegionId): Plan {
  if (id === 'israel') {
    const sea = (z: number, out: number) => coastX(z) - out;
    return {
      groves: [grove(-750, 500, 420, 40, 'tree_olive', 'tree_pine'), grove(800, -700, 380, 30, 'tree_olive'),
        grove(-1800, -900, 600, 40, 'tree_pine', 'tree_broadleaf'), grove(4300, 2900, 260, 16, 'tree_palm'),
        grove(3600, 2100, 600, 24, 'rock_a', 'rock_b', 'rock_c')],
      villages: [village(2300, 1300, 260, 220, 14, ...DESERT), village(-5000, -600, 300, 500, 16, ...MODERN),
        village(-4700, -2600, 260, 300, 6, 'warehouse', 'factory_stacks')],
      singles: [['water_tower', 2450, 1180], ['resort_hotel', 4000, 3300, -0.4], ['salt_formation', 4750, 2300],
        ['salt_formation', 4620, 1500, 1.4], ['salt_formation', 4900, 3500, 2.6],
        ['cargo_ship', sea(-2400, 700), -2400, 0.15], ['cargo_ship', sea(900, 1300), 900, -0.5],
        ['sailboat', sea(-900, 350), -900, 0.7], ['sailboat', sea(-300, 520), -300, 2.1],
        ['carrier', CARRIER.x, CARRIER.z, 0], ['lighthouse', coastX(-200) + 70, -200],
        ['wind_turbine', -2700, -3600, 0.3], ['wind_turbine', -2450, -3850, 0.3], ['wind_turbine', -2200, -4100, 0.3]],
    };
  }
  if (id === 'egypt') {
    return {
      groves: [-2800, -1500, -200, 1300, 2300].map((z, i) =>
        grove(nileX(z) + (i % 2 ? -300 : 300), z, 190, 18, 'tree_palm')),
      villages: [village(nileX(800) + 560, 800, 200, 320, 14, ...DESERT), village(nileX(-3300) - 540, -3300, 220, 300, 12, ...DESERT),
        village(1800, -2900, 250, 200, 8, ...DESERT)],
      singles: [['water_tower', nileX(800) + 780, 800], ['hot_air_balloon', 1500, -400, 0, 260],
        ['hot_air_balloon', 3200, -2200, 1, 330], ['sailboat', nileX(400), 400], ['sailboat', nileX(-2600), -2600]],
    };
  }
  if (id === 'london') {
    return {
      groves: [grove(-900, 900, 420, 36, 'tree_broadleaf'), grove(900, -900, 400, 30, 'tree_broadleaf'),
        grove(-2200, -1200, 500, 30, 'tree_broadleaf')],
      villages: [village(-1700, thamesZ(-1700) - 450, 450, 220, 18, ...EURO), village(500, thamesZ(500) + 430, 500, 220, 18, ...EURO),
        village(2200, thamesZ(2200) + 420, 400, 200, 10, ...EURO), village(-2600, 300, 300, 400, 5, 'warehouse', 'factory_stacks')],
      singles: [['clock_hall', 700, thamesZ(700) - 330], ['stone_bridge', -1450, thamesZ(-1450), QUARTER],
        ['stone_bridge', 650, thamesZ(650), QUARTER], ['ferry', -2600, thamesZ(-2600), QUARTER], ['sailboat', 300, thamesZ(300) + 40, QUARTER],
        ['sailboat', 2900, thamesZ(2900) - 30, QUARTER], ['hot_air_balloon', -2400, 500, 0, 240]],
    };
  }
  if (id === 'france') {
    return {
      groves: [grove(-900, 700, 460, 36, 'tree_broadleaf'), grove(1000, -700, 420, 30, 'tree_broadleaf', 'tree_pine'),
        grove(2300, 900, 600, 40, 'tree_pine'), grove(2600, -1800, 500, 30, 'tree_pine')],
      villages: [village(-2300, seineZ(-2300) + 380, 420, 200, 16, ...EURO), village(900, seineZ(900) - 380, 420, 220, 16, ...EURO),
        village(-1900, 700, 260, 260, 10, 'euro_house_a', 'euro_house_b')],
      singles: [['clock_hall', 1400, seineZ(1400) + 330, 0.3], ['stone_bridge', -1100, seineZ(-1100), QUARTER],
        ['stone_bridge', 1700, seineZ(1700), QUARTER], ['ferry', -2900, seineZ(-2900), QUARTER], ['sailboat', 1900, seineZ(1900), QUARTER],
        ['wind_turbine', -3400, 1500, 0.6], ['wind_turbine', -3750, 1750, 0.6], ['wind_turbine', -4100, 2000, 0.6],
        ['hot_air_balloon', 1200, 600, 0, 280], ['hot_air_balloon', -1800, -600, 2, 360], ['hot_air_balloon', 600, -3100, 1, 300]],
    };
  }
  if (id === 'usa') {
    return {
      groves: [grove(-900, 800, 420, 30, 'tree_broadleaf', 'tree_pine'), grove(900, -900, 420, 26, 'tree_pine'),
        grove(2700, -600, 700, 30, 'rock_a', 'rock_b', 'rock_c'), grove(3900, 1900, 600, 24, 'rock_b', 'rock_c')],
      villages: [village(-600, -1900, 400, 260, 16, ...MODERN), village(600, -3300, 450, 250, 14, ...MODERN),
        village(-1600, 1300, 300, 420, 8, 'warehouse', 'factory_stacks')],
      singles: [['cargo_ship', straitX(-2400), -2400, 0], ['ferry', straitX(1500) + 90, 1500, 0.1],
        ['sailboat', straitX(300) - 140, 300, 0.8], ['sailboat', straitX(-1100) + 150, -1100, 2],
        ['cargo_ship', -6400, 1600, 0.6], ['lighthouse', straitX(900) + 420, 900],
        ['wind_turbine', 1500, 3300, -0.5], ['wind_turbine', 1850, 3500, -0.5], ['water_tower', 2100, 2000]],
    };
  }
  if (id === 'dubai') {
    const camp = (x: number, z: number): Single[] => [['field_tent', x, z, 0.3], ['field_tent', x + 22, z + 8, 1.1], ['field_tent', x - 14, z + 20, 2]];
    return {
      groves: [grove(-1700, -1000, 500, 30, 'tree_palm'), grove(PALM.x - 250, PALM.z, 420, 34, 'tree_palm'),
        grove(-2300, 400, 300, 16, 'tree_palm'), ...[[3000, -1600], [3900, 600], [2700, 2200]].map(([x, z]) =>
          grove(x! + 90, z! + 60, 120, 10, 'tree_palm')), grove(7300, -800, 900, 22, 'rock_a', 'rock_b', 'rock_c')],
      villages: [village(-1900, -700, 380, 300, 14, ...MODERN), village(PALM.x - 250, PALM.z, 330, 620, 22, 'euro_house_a', 'house_desert_b', 'euro_house_b'),
        village(300, -4200, 500, 250, 8, 'warehouse', 'factory_stacks'), village(1400, -900, 300, 300, 8, ...DESERT)],
      singles: [...camp(3000, -1600), ...camp(3900, 600), ...camp(2700, 2200), ['resort_hotel', -2300, 250, 1.2],
        ['resort_hotel', PALM.x - PALM.crescent, PALM.z, QUARTER], ['water_tower', 1500, 1500],
        ['cargo_ship', -4600, -2600, 0.9], ['cargo_ship', -5600, 2600, 0.4], ['ferry', -600, creekZ(-600), QUARTER],
        ['sailboat', -3000, -300, 0.6], ['sailboat', -3400, 1900, 2.2], ['hot_air_balloon', 2500, 500, 0, 300],
        ['hot_air_balloon', 4300, -800, 1, 360]],
    };
  }
  if (id === 'sydney') {
    return {
      groves: [grove(-1500, -3400, 600, 36, 'tree_broadleaf', 'tree_pine'), grove(2500, 700, 600, 30, 'tree_broadleaf'),
        grove(-6500, 0, 1300, 44, 'tree_broadleaf', 'tree_pine'), grove(-6000, 2600, 900, 30, 'tree_pine', 'tree_broadleaf'),
        grove(4600, 1200, 500, 16, 'rock_a', 'rock_b', 'tree_broadleaf')],
      villages: [village(-300, -3350, 900, 300, 20, ...EURO), village(2300, -800, 700, 400, 16, 'euro_house_a', 'euro_house_b', 'euro_house_c'),
        village(-2700, -1300, 400, 300, 10, ...MODERN), village(1800, -3400, 400, 300, 8, 'warehouse', 'factory_stacks')],
      singles: [['ferry', -600, harbourZ(-600) + 60, QUARTER], ['ferry', 1800, harbourZ(1800) - 50, QUARTER + 0.2],
        ['sailboat', 600, harbourZ(600) + 40, QUARTER], ['sailboat', 2800, harbourZ(2800) - 60, 1.9], ['sailboat', -2000, harbourZ(-2000), 0.4],
        ['cargo_ship', OCEAN_X + 2200, -1000, 0.2], ['cargo_ship', OCEAN_X + 1800, 2500, 2.9], ['lighthouse', OCEAN_X - 250, -700],
        ['clock_hall', -1800, -1500, 0.2], ['hot_air_balloon', -3500, 800, 0, 320]],
    };
  }
  if (id === 'rome') {
    const along = (t: number, side: number): [number, number] =>
      [AQUEDUCT.x + AQUEDUCT.dx * t - AQUEDUCT.dz * side, AQUEDUCT.z + AQUEDUCT.dz * t + AQUEDUCT.dx * side];
    return {
      groves: [grove(-900, -1900, 400, 24, 'tree_pine'), grove(1500, -2400, 420, 24, 'tree_pine', 'tree_olive'),
        grove(3600, 4100, 700, 40, 'tree_olive'), grove(-3200, 1800, 700, 30, 'tree_olive', 'tree_broadleaf'),
        grove(...along(500, 260), 220, 14, 'tree_pine'), grove(...along(1200, -260), 220, 14, 'tree_pine'),
        grove(-1200, 2600, 600, 24, 'tree_pine', 'tree_broadleaf')],
      villages: [village(4700, 3900, 300, 250, 10, 'euro_house_a', 'euro_house_b', 'euro_house_c'),
        village(2300, 4300, 180, 150, 5, 'euro_house_b', 'warehouse'), village(5600, 1500, 280, 220, 9, 'euro_house_a', 'euro_house_c'),
        village(-2600, -1300, 400, 350, 12, ...EURO), village(-1800, 1500, 300, 300, 8, 'euro_house_a', 'euro_house_b')],
      singles: [['stone_bridge', tiberX(-2600), -2600, 0], ['stone_bridge', tiberX(-1000), -1000, 0], ['stone_bridge', tiberX(1400), 1400, 0],
        ['hot_air_balloon', 2000, -500, 0, 280], ['wind_turbine', -4300, 3600, 1], ['wind_turbine', -4600, 3850, 1],
        ['sailboat', -8800, -600, 0.4], ['cargo_ship', -9300, 1500, 0.2]],
    };
  }
  return {
    groves: [grove(-900, 650, 420, 40, 'tree_blossom', 'tree_pine'), grove(1500, 1250, 420, 34, 'tree_blossom'),
      grove(2500, -1200, 650, 40, 'tree_pine'), grove(700, -900, 380, 24, 'tree_blossom', 'tree_broadleaf'),
      grove(3000, -3400, 500, 26, 'tree_pine')],
    villages: [village(-1800, -2600, 420, 300, 16, ...MODERN), village(200, -2400, 380, 300, 12, ...MODERN),
      village(-2000, 1900, 300, 360, 8, 'warehouse', 'factory_stacks')],
    singles: [['cargo_ship', bayX(-2600), -2600, 0], ['ferry', bayX(500) + 70, 500, 0.1], ['sailboat', bayX(1500) - 120, 1500, 1.2],
      ['sailboat', bayX(-1500) + 130, -1500, 0.4], ['cargo_ship', -6800, -400, -0.4], ['lighthouse', bayX(2100) + 360, 2100]],
  };
}

const riverAt = (x: number, z: number) => region.river?.(x, z) ?? 1e9;

/** May a thing of this kind stand here? Landmarks keep their room, houses stay dry and off steep ground. */
export function fits(model: string, x: number, z: number): boolean {
  if (FLIES.has(model)) return true;
  if (FLOATS.has(model)) return heightAt(x, z) < -0.5;
  if (!clear(x, z)) return false;
  const h = heightAt(x, z);
  if (h < 1.5) return false;
  return !region.boxes.some((b) => Math.abs(x - b.x) < b.hw + 40 && Math.abs(z - b.z) < b.hd + 40);
}

/** The scenery of the current region (`amount` below 1 thins the trees and houses). */
export function decorate(id: RegionId, amount = 1): Decor {
  const out: Decor = {};
  const add = (model: string, x: number, z: number, turn: number, lift: number, scale: number) => {
    const ground = FLOATS.has(model) ? 0 : Math.max(0, heightAt(x, z));
    const sink = FLOATS.has(model) ? DRAUGHT[model] ?? 0 : FLIES.has(model) ? 0 : 0.6;
    (out[model] ??= []).push({ x, y: ground + lift - sink, z, turn, scale });
  };
  const { groves, villages, singles } = plan(id);
  groves.forEach((g, k) => {
    const wanted = Math.round(g.n * amount);
    for (let i = 0, n = 0; i < wanted * 4 && n < wanted; i++) {
      const a = i * 2.39996, r = Math.sqrt(noise(i * 1.7, k * 3.1 + 2)) * g.r;
      const x = g.x + Math.cos(a) * r, z = g.z + Math.sin(a) * r;
      const model = g.trees[i % g.trees.length]!;
      if (!fits(model, x, z) || riverAt(x, z) < 190) continue;
      add(model, x, z, i * 1.3, 0, 0.8 + noise(i, k + 7) * 0.5);
      n++;
    }
  });
  villages.forEach((v, k) => {
    const wanted = Math.max(3, Math.round(v.n * amount));
    const placed: [number, number][] = [];
    for (let i = 0; i < wanted * 12 && placed.length < wanted; i++) {
      const x = v.x + (noise(i * 1.31, k + 21) - 0.5) * 2 * v.rx, z = v.z + (noise(k + 23, i * 1.17) - 0.5) * 2 * v.rz;
      const model = v.houses[i % v.houses.length]!;
      if (!fits(model, x, z) || riverAt(x, z) < 200 || placed.some(([px, pz]) => Math.hypot(px - x, pz - z) < 48)) continue;
      add(model, x, z, Math.round(noise(i, 31) * 4) * QUARTER, 0, 1);
      placed.push([x, z]);
    }
  });
  for (const [model, x, z, turn = 0, lift = 0, scale = 1] of singles) {
    // a bridge is three low spans, end to end, with their feet in the river bed
    if (model === 'stone_bridge') {
      // along the bridge's own length (the model's x axis, turned)
      for (const span of [-96, 0, 96]) {
        const sx = x + span * Math.cos(turn), sz = z - span * Math.sin(turn);
        add(model, sx, sz, turn, -3 - Math.max(0, heightAt(sx, sz)), 1.2);
      }
    } else add(model, x, z, turn, lift, scale);
  }
  return out;
}
