/** IPv4 arithmetic for the lessons and their mini-games. Pure. */
export function toInt(ip: string): number | null {
  const parts = ip.trim().split('.');
  if (parts.length !== 4 || parts.some((p) => !/^\d{1,3}$/.test(p) || Number(p) > 255)) return null;
  return parts.reduce((n, p) => n * 256 + Number(p), 0);
}

export const toIp = (n: number) => [24, 16, 8, 0].map((s) => Math.floor(n / 2 ** s) % 256).join('.');

export const maskOf = (prefix: number) => (prefix === 0 ? 0 : (0xffffffff << (32 - prefix)) >>> 0);

export function describe(ip: string, prefix: number): { mask: string; network: string; broadcast: string; hosts: number } | null {
  const n = toInt(ip);
  if (n === null || prefix < 0 || prefix > 32) return null;
  const mask = maskOf(prefix), net = (n & mask) >>> 0, size = 2 ** (32 - prefix);
  return { mask: toIp(mask), network: toIp(net), broadcast: toIp(net + size - 1), hosts: Math.max(0, size - 2) };
}

export function sameNetwork(a: string, b: string, prefix: number): boolean {
  const x = describe(a, prefix), y = describe(b, prefix);
  return !!x && !!y && x.network === y.network;
}

export type Verdict = 'host' | 'other' | 'network' | 'broadcast';

/** May this address belong to a computer in network/prefix? */
export function judge(address: string, network: string, prefix: number): Verdict {
  const d = describe(network, prefix)!;
  if (!sameNetwork(address, network, prefix)) return 'other';
  if (address === d.network) return 'network';
  return address === d.broadcast ? 'broadcast' : 'host';
}

export type AddressKind = 'public' | 'private' | 'loopback' | 'apipa' | 'group' | 'broadcast' | 'reserved';

/** Class (A-E) and use of an address, as taught in lesson 18. null: not an address. */
export function classify(ip: string): { cls: 'A' | 'B' | 'C' | 'D' | 'E' | '-'; kind: AddressKind } | null {
  if (toInt(ip) === null) return null;
  const [a, b] = ip.split('.').map(Number) as [number, number];
  const cls = a === 0 || a === 127 ? '-' : a < 127 ? 'A' : a < 192 ? 'B' : a < 224 ? 'C' : a < 240 ? 'D' : 'E';
  const kind: AddressKind = ip === '255.255.255.255' ? 'broadcast' : a === 127 ? 'loopback' : a === 169 && b === 254 ? 'apipa'
    : a === 10 || (a === 172 && b >= 16 && b <= 31) || (a === 192 && b === 168) ? 'private'
      : cls === 'D' ? 'group' : cls === 'E' || cls === '-' ? 'reserved' : 'public';
  return { cls, kind };
}
