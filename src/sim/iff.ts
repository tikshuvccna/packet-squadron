/** Identify friend or foe by IP address. In a battle the squadron has one network (address and mask); the relay drones
 *  of the squadron have addresses in it, the swarm's do not, and some swarm drones disguise themselves as relays, so
 *  only the address tells the truth. Pure and deterministic. The networking facts are those of lessons 17-19:
 *  a host is in the network when its network part (the bits under the mask) equals ours, and the network address
 *  itself and the broadcast address are never given to a host. */
import { STEPS, type Done } from '../campaign';
import { describe, judge, toInt, toIp } from './net';
import { isBonus, type RegionId, type StoryRegion } from './regions';

/** How much the screen helps: colours on every octet (the first chapter), the network part marked, or nothing. */
export type Help = 'full' | 'part' | 'none';
/** The kinds of wrong address a disguised drone uses. */
export type Trick = 'octet' | 'first' | 'subnet' | 'broadcast' | 'network';

export interface Rule {
  network: string; prefix: number;
  dotted: boolean;              // show the mask as 255.255.255.0 instead of /24
  help: Help;
  disguise: number[];           // disguised drones in each wave (the last number repeats)
  friends: number;              // relay drones of ours in the sky at once
  tricks: Trick[];
  intro: string;                // one line on the radio when the battle starts
}

export const RULES: Record<StoryRegion, Rule> = {
  // lesson 17: a simple /24, colours show which octets match
  israel: { network: '10.1.1.0', prefix: 24, dotted: false, help: 'full', disguise: [1, 0], friends: 2, tricks: ['octet', 'first'],
    intro: 'אימון זיהוי: הרחפנים הלבנים שלנו, ברשת 10.1.1.0/24. אחד מהם מתחזה. הכתובת מגלה מי.' },
  // lesson 18: a private class B network, /16
  egypt: { network: '172.16.0.0', prefix: 16, dotted: false, help: 'part', disguise: [1, 1, 0], friends: 2, tricks: ['octet', 'first'],
    intro: 'הרשת שלנו כאן: 172.16.0.0/16. רק שתי האוקטטות הראשונות קובעות.' },
  // lesson 19: our subnet is one /24 out of 172.16.0.0/16, and the swarm hides in the neighbouring subnets
  france: { network: '172.16.8.0', prefix: 24, dotted: false, help: 'part', disguise: [1, 1, 1], friends: 2, tricks: ['subnet', 'octet'],
    intro: 'אנחנו בתת-רשת 172.16.8.0/24. כתובת מתת-רשת שכנה היא לא שלנו.' },
  // the chapter of the impostors: more of them, no help, and one even takes the broadcast address
  london: { network: '192.168.20.0', prefix: 24, dotted: false, help: 'none', disguise: [2, 2, 1], friends: 2,
    tricks: ['octet', 'broadcast', 'first', 'subnet'],
    intro: 'מתחזים בכל מקום! הרשת שלנו 192.168.20.0/24. בדקו כל ממסר לפני שיורים.' },
  usa: { network: '10.40.0.0', prefix: 16, dotted: false, help: 'none', disguise: [1, 2, 1], friends: 2, tricks: ['octet', 'network', 'first'],
    intro: 'הרשת שלנו כאן: 10.40.0.0/16. ויש מי שמתחזה לכתובת של הרשת עצמה.' },
  japan: { network: '172.20.64.0', prefix: 24, dotted: true, help: 'none', disguise: [1, 2, 2], friends: 2,
    tricks: ['subnet', 'broadcast', 'first', 'octet'],
    intro: 'הרשת שלנו: 172.20.64.0 במסכה 255.255.255.0. קראו את המסכה ובדקו.' },
};

const CHAPTER_ORDER: StoryRegion[] = ['israel', 'egypt', 'france', 'london', 'usa', 'japan'];

/** The rule of a battle: the region's own once its lesson is done, else the one of the region before (whose lesson
 *  is done); none before the first lesson. Teacher mode uses the region's own. A bonus region has no lesson of its own:
 *  its battles review the newest lesson learnt (in teacher mode the last one). */
export function ruleFor(region: RegionId, done: Done, open = false): Rule | null {
  const lessonDone = (r: StoryRegion) => !!done[STEPS.find((s) => s.chapter === r && s.lesson)!.id];
  const from = isBonus(region) ? CHAPTER_ORDER.length - 1 : CHAPTER_ORDER.indexOf(region);
  if (open) return RULES[CHAPTER_ORDER[from]!];
  for (let i = from; i >= 0; i--) if (lessonDone(CHAPTER_ORDER[i]!)) return RULES[CHAPTER_ORDER[i]!];
  return null;
}

/** Unicode isolates keep an address left to right inside a Hebrew line. */
export const ltr = (text: string) => `⁦${text}⁩`;

export const maskText = (r: Rule) => (r.dotted ? `${r.network} ${describe(r.network, r.prefix)!.mask}` : `${r.network}/${r.prefix}`);

const HOSTS = [12, 37, 101, 150, 203, 66, 9, 88, 177, 240, 54, 123];
const SPREAD = [3, 14, 120, 200, 7, 61, 33, 250];

/** The n-th address of a friend: always a usable host of our network (not the network or broadcast address). */
export function friendAddress(r: Rule, n: number): string {
  const net = toInt(r.network)!, size = 2 ** (32 - r.prefix);
  const offset = size > 256 ? SPREAD[n % SPREAD.length]! * 256 + HOSTS[(n * 5) % HOSTS.length]! : HOSTS[n % HOSTS.length]!;
  return toIp(net + (offset % (size - 2)) + (offset % (size - 2) === 0 ? 1 : 0));
}

/** The n-th address a foe uses: never a host of our network. */
export function foeAddress(r: Rule, n: number): string {
  const trick = r.tricks[n % r.tricks.length]!;
  const base = friendAddress(r, n + 3).split('.').map(Number);
  const d = describe(r.network, r.prefix)!;
  const lastNet = r.prefix / 8 - 1;        // the last octet of the network part (the masks here are /8, /16, /24)
  let out: number[];
  switch (trick) {
    case 'network': return d.network;
    case 'broadcast': return d.broadcast;
    case 'first': out = [...base]; out[0] = out[0] === 10 ? 11 : out[0] === 172 ? 173 : 193; break;
    case 'subnet': out = [...base]; out[lastNet] = (out[lastNet]! + 1 + (n % 3)) % 256; break;
    case 'octet': default: {
      out = [...base];
      // change an octet of the network part that is not the first, by a small, easy to miss amount
      const k = Math.max(0, lastNet - (n % Math.max(1, lastNet)));
      out[k] = (out[k]! + [1, 10, 2, 100][n % 4]!) % 256;
    }
  }
  const ip = out.join('.');
  return judge(ip, r.network, r.prefix) === 'host' ? toIp((toInt(ip)! ^ 0x01000000) >>> 0) : ip;
}

export const isFriend = (r: Rule, ip: string) => judge(ip, r.network, r.prefix) === 'host';

const ORDINAL = ['הראשונה', 'השנייה', 'השלישית', 'הרביעית'];

/** One short line that says why an address is or is not ours. */
export function why(r: Rule, ip: string): string {
  const v = judge(ip, r.network, r.prefix), ours = maskText(r);
  if (v === 'network') return `${ltr(ip)} היא כתובת הרשת עצמה. אף מטוס לא מקבל אותה: מתחזה!`;
  if (v === 'broadcast') return `${ltr(ip)} היא כתובת ה-Broadcast. אף מטוס לא מקבל אותה: מתחזה!`;
  const a = ip.split('.'), b = r.network.split('.'), n = r.prefix / 8;
  const part = a.slice(0, n).join('.');
  if (v === 'host') return `${ltr(ip)}: ${['', 'האוקטטה הראשונה', 'שתי האוקטטות הראשונות', 'שלוש האוקטטות הראשונות'][n]} ${ltr(part)} כמו שלנו. ידיד!`;
  const k = a.findIndex((x, i) => i < n && x !== b[i]);
  return `${ltr(ip)}: האוקטטה ${ORDINAL[k]} ${ltr(a[k]!)} ולא ${ltr(b[k]!)}. לא ברשת ${ltr(ours)}: מתחזה!`;
}

/** The octets of an address with what the help shows: in the network part or not, and (full help) whether it matches. */
export function octets(r: Rule, ip: string): { text: string; net: boolean; same: boolean | null }[] {
  const a = ip.split('.'), b = r.network.split('.'), n = r.prefix / 8;
  return a.map((text, i) => ({ text, net: r.help !== 'none' && i < n, same: r.help === 'full' && i < n ? text === b[i] : null }));
}

/** The plan of a wave: which of its drones are disguised and how many friends to add. */
export function disguisedIn(r: Rule, wave: number): number {
  return r.disguise[Math.min(wave, r.disguise.length - 1)] ?? 0;
}

