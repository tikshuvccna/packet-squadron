import { describe, expect, it } from 'vitest';
import { decorate, fits, FLIES, FLOATS } from './decor';
import { REGIONS, type RegionId } from './regions';
import { heightAt, setRegion } from './terrain';

describe('scenery', () => {
  for (const id of Object.keys(REGIONS) as RegionId[]) {
    it(`${id}: ships float, houses and trees stand dry and clear of the runway`, () => {
      setRegion(id);
      const decor = decorate(id);
      const wrong: string[] = [];
      for (const [model, spots] of Object.entries(decor)) {
        for (const s of spots) {
          const at = `${model} ${Math.round(s.x)},${Math.round(s.z)} ground ${Math.round(heightAt(s.x, s.z))}`;
          if (model === 'stone_bridge') {
            if (s.y >= 0) wrong.push(at);
          } else if (!FLIES.has(model) && !fits(model, s.x, s.z)) wrong.push(at);
          if (FLOATS.has(model) && s.y > 1) wrong.push(`high ${at}`);
        }
      }
      expect(wrong).toEqual([]);
      const total = Object.values(decor).reduce((n, s) => n + s.length, 0);
      expect(total).toBeGreaterThan(80);
      expect(Object.values(decorate(id, 0.35)).reduce((n, s) => n + s.length, 0)).toBeLessThan(total * 0.65);
      setRegion('israel');
    });
  }
});
