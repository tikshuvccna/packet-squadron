import { describe, expect, it } from 'vitest';
import { describe as net, judge, sameNetwork } from './net';
import { disguisedIn, foeAddress, friendAddress, isFriend, ltr, maskText, octets, ruleFor, RULES, why } from './iff';
import type { StoryRegion as RegionId } from './regions';

const strip = (s: string) => s.replace(/[⁦⁩]/g, '');

describe('identify friend or foe by address', () => {
  for (const [region, r] of Object.entries(RULES) as [RegionId, (typeof RULES)[RegionId]][]) {
    it(`${region}: every friend address is a usable host of ${r.network}/${r.prefix}`, () => {
      for (let n = 0; n < 60; n++) {
        const ip = friendAddress(r, n);
        expect(judge(ip, r.network, r.prefix), ip).toBe('host');
        expect(isFriend(r, ip)).toBe(true);
        expect(strip(why(r, ip))).toContain('ידיד');
      }
    });

    it(`${region}: no foe address is a host of ours, and each trick shows up`, () => {
      const seen = new Set<string>();
      for (let n = 0; n < 60; n++) {
        const ip = foeAddress(r, n);
        expect(ip.split('.').every((o) => Number(o) >= 0 && Number(o) <= 255), ip).toBe(true);
        expect(isFriend(r, ip), ip).toBe(false);
        expect(strip(why(r, ip)), ip).toContain('מתחזה');
        seen.add(judge(ip, r.network, r.prefix));
      }
      if (r.tricks.includes('broadcast')) expect(seen.has('broadcast')).toBe(true);
      if (r.tricks.includes('network')) expect(seen.has('network')).toBe(true);
      expect(seen.has('other')).toBe(true);
    });

    it(`${region}: the mask is on an octet boundary, as taught in lessons 17-19`, () => {
      expect([8, 16, 24]).toContain(r.prefix);
      expect(net(r.network, r.prefix)!.network).toBe(r.network);
    });
  }

  it('says exactly which octet differs', () => {
    const r = RULES.israel;
    expect(strip(why(r, '10.1.7.12'))).toBe('10.1.7.12: האוקטטה השלישית 7 ולא 1. לא ברשת 10.1.1.0/24: מתחזה!');
    expect(strip(why(r, '10.1.1.40'))).toBe('10.1.1.40: שלוש האוקטטות הראשונות 10.1.1 כמו שלנו. ידיד!');
    expect(strip(why(RULES.london, '192.168.20.255'))).toContain('Broadcast');
    expect(strip(why(RULES.usa, '10.40.0.0'))).toContain('כתובת הרשת עצמה');
  });

  it('a neighbouring subnet of the same /16 is not ours (France)', () => {
    const r = RULES.france;
    expect(sameNetwork('172.16.9.20', '172.16.8.0', 16)).toBe(true);
    expect(isFriend(r, '172.16.9.20')).toBe(false);
    expect(isFriend(r, '172.16.8.20')).toBe(true);
  });

  it('shows the mask as the chapter taught it', () => {
    expect(maskText(RULES.israel)).toBe('10.1.1.0/24');
    expect(maskText(RULES.japan)).toBe('172.20.64.0 255.255.255.0');
  });

  it('help: colours in the first chapter, the network part marked later, nothing at the end', () => {
    expect(octets(RULES.israel, '10.1.7.12').map((o) => o.same)).toEqual([true, true, false, null]);
    expect(octets(RULES.egypt, '172.17.3.9').map((o) => o.net)).toEqual([true, true, false, false]);
    expect(octets(RULES.egypt, '172.17.3.9').every((o) => o.same === null)).toBe(true);
    expect(octets(RULES.london, '192.168.21.9').some((o) => o.net)).toBe(false);
  });

  it('starts only after the first lesson, and uses a rule whose lesson is done', () => {
    expect(ruleFor('israel', {})).toBeNull();
    expect(ruleFor('israel', { 'israel-lesson': 1 })).toBe(RULES.israel);
    expect(ruleFor('egypt', { 'israel-lesson': 1 })).toBe(RULES.israel);
    expect(ruleFor('egypt', { 'israel-lesson': 1, 'egypt-lesson': 1 })).toBe(RULES.egypt);
    expect(ruleFor('japan', {}, true)).toBe(RULES.japan);
    // a bonus region reviews the newest lesson learnt
    expect(ruleFor('rome', {})).toBeNull();
    expect(ruleFor('dubai', { 'israel-lesson': 1, 'egypt-lesson': 1 })).toBe(RULES.egypt);
    expect(ruleFor('sydney', {}, true)).toBe(RULES.japan);
  });

  it('gentle at first: one disguised drone in Israel, more in London', () => {
    expect(disguisedIn(RULES.israel, 0)).toBe(1);
    expect(disguisedIn(RULES.israel, 5)).toBe(0);
    expect(RULES.london.disguise.reduce((a, b) => a + b, 0)).toBeGreaterThan(RULES.israel.disguise.reduce((a, b) => a + b, 0));
    expect(ltr('1.2.3.4')).toBe('⁦1.2.3.4⁩');
  });
});
