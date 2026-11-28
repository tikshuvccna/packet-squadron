export interface Question { q: string; options: string[]; correct: number; explain: string }

/** Who gives the briefing. The names follow the design document. */
export const SPEAKERS = {
  commander: 'מפקדת הטייסת', mechanic: 'המכונאי', radio: 'צוות הקשר', wingman: 'צוות האוויר', static: 'סטטיק',
} as const;
export type Speaker = keyof typeof SPEAKERS;

export type Card =
  | { type: 'text'; title: string; lines: string[]; code?: string; face?: Speaker }
  | { type: 'widget'; widget: 'bits' | 'mask' | 'and' | 'classify' | 'subnets' | 'arp' | 'route' | 'ping'; title: string; lines: string[] }
  | ({ type: 'check' } & Question);

export interface Lesson { id: string; title: string; speaker: Speaker; cards: Card[]; quiz: Question[]; pass: number }
