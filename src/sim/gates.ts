/** The flying mini-games: at every station three rings carry labels and exactly one is right.
 *  Lesson 17 "network rings": the address that belongs to a computer in your network.
 *  Lesson 21 "sky junction": the exit a router chooses for the destination. Pure. */
import { Vector3 } from 'three';
import { judge, sameNetwork } from './net';

export type Level = 1 | 2 | 3;
export type GateGame = 'rings17' | 'junction21';

export interface Gate { pos: Vector3; label: string; ok: boolean; why: string }
/** ask: shown large above the rings. table: lines shown beside it. */
export interface Station { ask: string; title: string; table: string[]; gates: Gate[]; z: number }
export interface Gates { game: GateGame; level: Level; stations: Station[]; next: number; score: number; last: null | Gate | 'miss' }

export const RING_RADIUS = 30;
const SPACING = 105, STEP = 760, START_Z = 2300, HEIGHT = 330;

/** A station before it gets a place in the sky: the labels, the right one first, each with why it is wrong. */
export interface Ask { ask: string; title: string; table: string[]; right: string; wrong: [string, string][] }

type Net = [network: string, prefix: number, host: string, wrong: [string, string]];

// every wrong address teaches one thing: another network, the network name, or the broadcast
const NETS: Record<Level, Net[]> = {
  1: [
    ['192.168.10.0', 24, '192.168.10.25', ['192.168.11.25', '192.168.1.10']],
    ['192.168.10.0', 24, '192.168.10.200', ['192.168.10.255', '10.168.10.5']],
    ['192.168.10.0', 24, '192.168.10.1', ['192.168.10.0', '192.169.10.1']],
    ['192.168.4.0', 24, '192.168.4.77', ['192.168.40.77', '192.168.5.4']],
    ['192.168.4.0', 24, '192.168.4.254', ['192.168.4.255', '172.168.4.9']],
    ['192.168.4.0', 24, '192.168.4.130', ['192.168.3.130', '192.168.4.0']],
  ],
  2: [
    ['172.16.0.0', 16, '172.16.5.2', ['172.17.5.2', '172.16.255.255']],
    ['172.16.0.0', 16, '172.16.255.20', ['172.61.1.20', '172.16.0.0']],
    ['10.0.0.0', 8, '10.255.0.9', ['11.0.0.9', '10.255.255.255']],
    ['10.0.0.0', 8, '10.25.25.4', ['100.25.25.4', '10.0.0.0']],
    ['172.20.0.0', 16, '172.20.0.255', ['172.2.0.1', '172.21.20.1']],
    ['192.168.0.0', 16, '192.168.200.1', ['192.186.200.1', '192.168.255.255']],
    ['10.0.0.0', 8, '10.1.1.255', ['1.10.1.1', '12.1.1.1']],
  ],
  3: [
    ['192.168.10.0', 25, '192.168.10.77', ['192.168.10.200', '192.168.10.127']],
    ['192.168.10.128', 25, '192.168.10.200', ['192.168.10.77', '192.168.10.128']],
    ['192.168.10.128', 25, '192.168.10.129', ['192.168.10.127', '192.168.10.255']],
    ['10.1.1.64', 26, '10.1.1.100', ['10.1.1.60', '10.1.1.127']],
    ['10.1.1.128', 26, '10.1.1.190', ['10.1.1.192', '10.1.1.128']],
    ['10.1.1.0', 26, '10.1.1.62', ['10.1.1.64', '10.1.1.63']],
    ['172.16.8.192', 26, '172.16.8.193', ['172.16.8.191', '172.16.8.255']],
    ['192.168.5.0', 25, '192.168.5.126', ['192.168.5.130', '192.168.5.127']],
  ],
};

function networkAsks(level: Level): Ask[] {
  return NETS[level].map(([network, prefix, host, wrong]) => ({
    ask: `${network}/${prefix}`, title: 'הרשת שלכם', table: [], right: host,
    wrong: wrong.map((address) => {
      const why = { host: '', other: 'שייכת לרשת אחרת', network: 'היא שם הרשת (שמורה)',
        broadcast: 'היא כתובת הברודקסט (שמורה)' }[judge(address, network, prefix)];
      return [address, `${address} ${why}`] as [string, string];
    }),
  }));
}

export interface Route { network: string; prefix: number; port: string }
export const DROP = 'לזרוק';

/** Where a router with this table sends the packet. */
export function routeFor(destination: string, table: Route[], fallback: string | null): string {
  return table.find((r) => sameNetwork(destination, r.network, r.prefix))?.port ?? fallback ?? DROP;
}

const TABLES: Record<Level, { table: Route[]; fallback: string | null; destinations: string[] }> = {
  1: {
    table: [{ network: '192.168.1.0', prefix: 24, port: 'G0/0' }, { network: '192.168.2.0', prefix: 24, port: 'G0/1' },
      { network: '10.0.0.0', prefix: 8, port: 'G0/2' }],
    fallback: null,
    destinations: ['192.168.2.7', '192.168.1.20', '10.4.4.4', '192.168.1.200', '10.200.1.1', '192.168.2.99'],
  },
  2: {
    table: [{ network: '172.16.0.0', prefix: 16, port: 'G0/0' }, { network: '192.168.5.0', prefix: 24, port: 'G0/1' }],
    fallback: 'S0/0',
    destinations: ['172.16.9.9', '8.8.8.8', '192.168.5.40', '172.17.0.1', '172.16.200.3', '192.168.6.1', '1.1.1.1'],
  },
  3: {
    table: [{ network: '10.1.0.0', prefix: 16, port: 'G0/0' }, { network: '10.2.0.0', prefix: 16, port: 'G0/1' },
      { network: '192.168.100.0', prefix: 24, port: 'G0/2' }],
    fallback: null,
    destinations: ['10.2.3.4', '10.3.0.1', '192.168.100.9', '10.1.255.2', '192.168.101.9', '8.8.4.4', '10.2.0.77', '172.16.1.1'],
  },
};

function junctionAsks(level: Level): Ask[] {
  const { table, fallback, destinations } = TABLES[level];
  const lines = table.map((r) => `${r.network}/${r.prefix}  ${r.port}`);
  if (fallback) lines.push(`0.0.0.0/0  ${fallback}`);
  const ports = [...table.map((r) => r.port), ...(fallback ? [fallback] : []), DROP];
  return destinations.map((destination, i) => {
    const right = routeFor(destination, table, fallback);
    const others = ports.filter((p) => p !== right);
    // two of the other exits, in an order that changes from station to station
    const wrong = [others[i % others.length]!, others[(i + 1) % others.length]!];
    const matched = table.find((r) => r.port === right);
    const reason = right === DROP ? `${destination} לא מופיעה בטבלה, ואין ברירת מחדל`
      : matched ? `${destination} שייכת ל-${matched.network}/${matched.prefix}`
        : `${destination} לא מופיעה בטבלה, ולכן ברירת המחדל`;
    return { ask: destination, title: 'היעד', table: lines, right, wrong: wrong.map((p) => [p, reason] as [string, string]) };
  });
}

export function createGates(game: GateGame, level: Level): Gates {
  const asks = game === 'rings17' ? networkAsks(level) : junctionAsks(level);
  const stations = asks.map((a, i) => {
    const z = START_Z - i * STEP;
    // the right ring moves between the three places in a fixed order, so it cannot be guessed
    const place = (i * 2 + level) % 3;
    const entries = a.wrong.map(([label, why]) => ({ label, why, ok: false }));
    entries.splice(place, 0, { label: a.right, why: '', ok: true });
    const gates = entries.map((e, k) => ({ ...e, pos: new Vector3((k - 1) * SPACING, HEIGHT, z) }));
    return { ask: a.ask, title: a.title, table: a.table, gates, z };
  });
  return { game, level, stations, next: 0, score: 0, last: null };
}

export const startPoint = () => new Vector3(0, HEIGHT, START_Z + STEP);

/** Called every step with the position before and after it. Returns true when a station was just passed. */
export function stepGates(g: Gates, before: Vector3, after: Vector3, radius = RING_RADIUS): boolean {
  const station = g.stations[g.next];
  if (!station || !(before.z > station.z && after.z <= station.z)) return false;
  const t = (before.z - station.z) / (before.z - after.z);
  const at = before.clone().lerp(after, t);
  const hit = station.gates.find((gate) => at.distanceTo(gate.pos) < radius);
  g.last = hit ?? 'miss';
  if (hit?.ok) g.score++;
  g.next++;
  return true;
}

export const finished = (g: Gates) => g.next >= g.stations.length;

export function explain(station: Station, gate: Gate | 'miss'): string {
  const right = station.gates.find((x) => x.ok)!.label;
  if (gate === 'miss') return `פספסתם. הנכונה: ${right}`;
  if (gate.ok) return 'נכון!';
  return `${gate.why}. הנכונה: ${right}`;
}
