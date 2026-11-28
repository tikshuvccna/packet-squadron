/** Rounds of the board mini-games (lessons 18, 19, 20 and 22). Every right answer is computed here. Pure. */
import type { Level } from './gates';
import { classify, describe, sameNetwork, toInt, toIp, type AddressKind } from './net';

// ---------------------------------------------------------------- 18: control tower (sort the arriving planes)
export interface Plane { address: string; answer: number }
export interface Tower { runways: string[]; planes: Plane[]; seconds: number; why: (address: string) => string }

const KIND_NAME: Record<AddressKind, string> = { public: 'ציבורית', private: 'פרטית', loopback: 'המחשב עצמו',
  apipa: 'אין DHCP', broadcast: 'שידור לכולם', group: 'שידור לקבוצה', reserved: 'שמורה' };

const ARRIVALS: Record<Level, string[]> = {
  1: ['10.5.5.5', '192.168.1.1', '150.10.1.1', '120.1.1.1', '200.100.50.25', '172.20.3.4', '191.255.1.1', '1.1.1.1', '223.9.9.9', '128.0.0.5'],
  2: ['10.20.30.40', '8.8.8.8', '172.16.5.5', '172.32.0.1', '192.168.50.1', '192.169.1.1', '172.31.200.9', '172.15.1.1', '100.50.4.4', '192.168.0.77'],
  3: ['127.0.0.1', '10.1.1.1', '169.254.33.7', '255.255.255.255', '224.0.0.5', '8.8.4.4', '172.20.1.1', '127.10.0.3', '239.1.1.1', '169.200.1.1', '192.168.8.8', '193.5.5.5'],
};

export function createTower(level: Level): Tower {
  const kinds: AddressKind[] = level === 2 ? ['private', 'public'] : ['public', 'private', 'loopback', 'apipa', 'broadcast', 'group'];
  const runways = level === 1 ? ['מחלקה A', 'מחלקה B', 'מחלקה C'] : kinds.map((k) => KIND_NAME[k]);
  const planes = ARRIVALS[level].map((address) => {
    const c = classify(address)!;
    return { address, answer: level === 1 ? ['A', 'B', 'C'].indexOf(c.cls) : kinds.indexOf(c.kind) };
  });
  const why = (address: string) => {
    const c = classify(address)!;
    return level === 1 ? `${address} מתחילה ב-${address.split('.')[0]}: מחלקה ${c.cls}` : `${address} היא ${KIND_NAME[c.kind]}`;
  };
  return { runways, planes, seconds: [10, 8, 7][level - 1]!, why };
}

// ---------------------------------------------------------------- 19: airspace (subnets)
/** pick: how many tiles to choose. */
export interface SkyRound { prompt: string; code: string; tiles: string[]; correct: number[]; pick: 1 | 2; explain: string }

/** Which zone (network at `prefix`) holds the address, among four neighbouring zones. */
function zone(address: string, prefix: 8 | 16 | 24, base: string, basePrefix: number, shift: number): SkyRound {
  const right = describe(address, prefix)!.network;
  const size = 2 ** (32 - prefix), n = toInt(right)!;
  const tiles = [-1, 1, 2].map((k) => toIp(n + k * size));
  tiles.splice(shift, 0, right);
  return { prompt: `באיזה אזור טיסה נמצא המטוס ${address}?`, code: `${base}/${basePrefix} מחולקת לאזורי /${prefix}`,
    tiles: tiles.map((t) => `${t}/${prefix}`), correct: [shift], pick: 1,
    explain: `ב-/${prefix} מאפסים את אוקטטות המארח: ${right}` };
}

/** Mark the two addresses that no plane may use. */
function reserved(network: string, prefix: 8 | 16 | 24, others: string[], a: number, b: number): SkyRound {
  const d = describe(network, prefix)!;
  const tiles = [...others];
  tiles.splice(a, 0, d.network);
  tiles.splice(b, 0, d.broadcast);
  return { prompt: 'סמנו את שתי הכתובות שאסור לתת למטוס', code: `${d.network}/${prefix}`, tiles,
    correct: [tiles.indexOf(d.network), tiles.indexOf(d.broadcast)].sort((x, y) => x - y), pick: 2,
    explain: `${d.network} היא שם הרשת, ו-${d.broadcast} היא הברודקסט` };
}

function fit(planes: number): SkyRound {
  const prefixes = [24, 16, 8] as const;
  const right = prefixes.findIndex((p) => 2 ** (32 - p) - 2 >= planes);
  return { prompt: `באזור יטוסו ${planes.toLocaleString('en-US')} מטוסים. מה המסכה הקטנה ביותר שמספיקה?`,
    code: 'על גבול אוקטטה', tiles: prefixes.map((p) => `/${p}`), correct: [right], pick: 1,
    explain: `/${prefixes[right]} מספיקה ל-${(2 ** (32 - prefixes[right]!) - 2).toLocaleString('en-US')} מחשבים` };
}

function count(base: string, from: 8 | 16, to: 16 | 24, shift: number): SkyRound {
  const right = (2 ** (to - from)).toLocaleString('en-US');
  const others = ['254', '16', '65,536', '8', '255', '65,534'].filter((x) => x !== right).slice(0, 3);
  others.splice(shift, 0, right);
  return { prompt: 'כמה אזורים (תתי-רשתות) ייווצרו?', code: `${base}/${from} מחולקת לרשתות /${to}`, tiles: others,
    correct: [shift], pick: 1, explain: `לקחנו ${to - from} ביטים: 2 בחזקת ${to - from} = ${right}` };
}

export function createSky(level: Level): SkyRound[] {
  if (level === 1) {
    return [
      zone('192.168.40.77', 24, '192.168.0.0', 16, 2),
      reserved('192.168.5.0', 24, ['192.168.5.1', '192.168.5.100', '192.168.5.254', '192.168.5.20'], 3, 0),
      zone('172.16.45.200', 24, '172.16.0.0', 16, 0),
      reserved('10.1.1.0', 24, ['10.1.1.7', '10.1.1.200', '10.1.1.254', '10.1.1.1'], 1, 4),
      zone('10.25.25.1', 24, '10.0.0.0', 8, 3),
      fit(200),
    ];
  }
  if (level === 2) {
    return [
      zone('10.5.7.20', 16, '10.0.0.0', 8, 1),
      fit(3000),
      reserved('172.20.0.0', 16, ['172.20.0.1', '172.20.255.254', '172.20.1.0', '172.20.0.255'], 2, 5),
      zone('172.16.9.130', 24, '172.16.0.0', 16, 2),
      fit(100000),
      reserved('10.0.0.0', 8, ['10.0.0.1', '10.255.0.0', '10.0.0.255', '10.255.255.254'], 4, 1),
      fit(250),
    ];
  }
  return [
    count('172.16.0.0', 16, 24, 1),
    zone('10.200.14.9', 16, '10.0.0.0', 8, 3),
    count('10.0.0.0', 8, 16, 2),
    fit(255),
    reserved('172.31.7.0', 24, ['172.31.7.1', '172.31.7.128', '172.31.7.254', '172.31.8.1'], 0, 3),
    count('10.0.0.0', 8, 24, 0),
    zone('10.88.3.250', 24, '10.0.0.0', 8, 1),
    fit(65535),
  ];
}

// ---------------------------------------------------------------- 20: radio call (ARP)
export interface Station20 { name: string; ip: string; mac: string }
export const ME: Station20 = { name: 'אתם', ip: '192.168.1.10', mac: 'AA-AA-AA-00-00-10' };
export const GATEWAY = 'נתב';
export const NEIGHBOURS: Station20[] = [
  { name: 'מגדל', ip: '192.168.1.20', mac: 'B4-2E-99-11-00-20' },
  { name: 'מכ״ם', ip: '192.168.1.30', mac: 'C8-5A-CF-22-00-30' },
  { name: 'מוסך', ip: '192.168.1.40', mac: 'D0-17-C2-33-00-40' },
  { name: GATEWAY, ip: '192.168.1.1', mac: '00-1B-0D-44-00-01' },
];

/** ask: index in NEIGHBOURS of whose address ARP asks for; -1 when the table already knows it. */
export interface Call { destination: string; ask: number; frameTo: number; why: string }

const CALLS: Record<Level, string[]> = {
  1: ['192.168.1.20', '192.168.1.30', '8.8.8.8', '192.168.1.40'],
  2: ['192.168.1.30', '10.0.0.7', '192.168.1.20', '1.1.1.1', '192.168.1.30'],
  3: ['8.8.8.8', '192.168.1.40', '172.16.1.1', '192.168.2.20', '192.168.1.40', '192.168.1.20'],
};

/** The calls in order: what is already in the table changes the right answer of later calls. */
export function createRadio(level: Level): Call[] {
  const known = new Set<number>();
  return CALLS[level].map((destination) => {
    const local = sameNetwork(destination, ME.ip, 24);
    const owner = NEIGHBOURS.findIndex((n) => (local ? n.ip === destination : n.name === GATEWAY));
    const cached = known.has(owner);
    known.add(owner);
    const target = NEIGHBOURS[owner]!;
    const why = cached ? `${target.ip} כבר בטבלת ה-ARP: אין צורך לשאול`
      : local ? `${destination} ברשת שלכם: שואלים עליה ישירות`
        : `${destination} ברשת אחרת: שואלים על שער ברירת המחדל ${target.ip}`;
    return { destination, ask: cached ? -1 : owner, frameTo: owner, why };
  });
}

/** After the ARP answer the player builds the message: the MAC is of the next stop, the IP of the final destination. */
export interface Frame { mac: string; ip: string; ok: boolean }

export function frames(call: Call, round: number): Frame[] {
  const owner = NEIGHBOURS[call.frameTo]!, gateway = NEIGHBOURS.find((n) => n.name === GATEWAY)!;
  const local = owner.ip === call.destination;
  const other = NEIGHBOURS.find((n) => n !== owner && n !== gateway)!;
  const wrong: [string, string][] = local
    ? [[gateway.mac, call.destination], [owner.mac, gateway.ip], ['FF-FF-FF-FF-FF-FF', call.destination]]
    : [[owner.mac, owner.ip], [other.mac, call.destination], ['FF-FF-FF-FF-FF-FF', call.destination]];
  const all: Frame[] = wrong.map(([mac, ip]) => ({ mac, ip, ok: false }));
  all.splice((round * 3 + 1) % 4, 0, { mac: owner.mac, ip: call.destination, ok: true });
  return all;
}

// ---------------------------------------------------------------- 22: radar detective (find the broken hop)
/** nodes[0] is the player's own computer. Everything before `broken` answers; from it on, nothing does.
 *  A silent node never answers although it forwards. */
export interface Hunt { nodes: string[]; broken: number; silent: number | null; pings: number }

const NODE_NAMES = ['127.0.0.1', 'הכתובת שלי', 'השער', 'נתב 2', 'נתב 3', 'נתב 4', 'נתב 5', 'השרת'];

export function createHunts(level: Level): Hunt[] {
  const size = [5, 7, 8][level - 1]!, pings = [4, 3, 4][level - 1]!;
  const nodes = [...NODE_NAMES.slice(0, size - 1), 'השרת'];
  const broken = [[3, 1, 4, 2], [4, 1, 6, 2, 5], [5, 2, 7, 4, 6]][level - 1]!;
  const silent = [[null, null, null, null], [null, null, null, null, null], [3, 5, 4, 2, 3]][level - 1]!;
  return broken.map((b, i) => ({ nodes, broken: b, silent: silent[i] ?? null, pings }));
}

export type Reply = 'reply' | 'timeout' | 'unreachable';

export function ping(h: Hunt, node: number): Reply {
  if (node >= h.broken) return node === h.broken ? 'unreachable' : 'timeout';
  return node === h.silent ? 'timeout' : 'reply';
}

/** Common to all games: how many of the rounds must be right. */
export const passMark = (rounds: number) => Math.ceil(rounds * 0.7);
