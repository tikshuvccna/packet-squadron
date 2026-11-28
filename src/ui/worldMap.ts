/** The full map of the region (M, or the "מפה" button): every mission, where the plane is, and a list to pick the
 *  next goal from. Also the world map of the routing gate. */
import { ALL_CHAPTERS } from '../campaign';
import { LESSONS } from '../lessons';
import type { RegionId } from '../sim/regions';
import type { Beacon, World } from '../sim/world';
import { $ } from './hud';

const el = (tag: string, className = '', text = '') => {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
};

const DOT: Record<Beacon['kind'], string> = { story: '#ffc83d', side: '#b778ff', gate: '#45d2ff', land: '#6ee7a0' };
const RANGE = 6800;

export interface MapInfo {
  world: World; ground: HTMLCanvasElement; x: number; z: number; heading: number;
  picked: string | null; running: string | null;     // the mission being flown, if any
  credits: number; title: string;
  needs: (b: Beacon) => string;                      // why a closed mission is closed
}

export class WorldMap {
  private info: MapInfo | null = null;
  private pick: (id: string) => void = () => {};

  get open(): boolean {
    return !$('worldmap').hidden;
  }

  show(info: MapInfo, pick: (id: string) => void, leave: () => void, close: () => void): void {
    this.info = info;
    this.pick = (id) => {
      this.hide();
      pick(id);
    };
    $('map-title').textContent = info.title;
    $('map-close').onclick = () => {
      this.hide();
      close();
    };
    const w = info.world;
    $('map-stats').textContent = `קרדיטים ${info.credits} · קלפי ידע ${w.cards.filter((c) => c.found).length}/${w.cards.length}`
      + ` · אלבום ${w.album.filter((a) => a.have).length}/${w.album.length}`;
    const list = $('map-list');
    list.replaceChildren();
    if (info.running) {
      const b = el('button', 'leave', 'לעזוב את המשימה') as HTMLButtonElement;
      b.onclick = () => {
        this.hide();
        leave();
      };
      list.append(b);
    }
    const groups: [string, Beacon[]][] = [
      ['משימות סיפור', w.beacons.filter((b) => b.kind === 'story')],
      ['משימות צד', w.beacons.filter((b) => b.kind === 'side')],
      ['בבסיס ובשער', w.beacons.filter((b) => b.kind === 'gate' || b.kind === 'land')],
    ];
    for (const [name, beacons] of groups) {
      list.append(el('h3', '', name));
      for (const b of beacons) list.append(this.row(b));
    }
    list.append(el('h3', '', 'אלבום האתרים'));
    for (const a of w.album) {
      const row = el('p', a.have ? 'album have' : 'album', a.have ? `✓ ${a.name}: ${a.fact}` : `${a.name}: טוסו קרוב כדי לצלם`);
      list.append(row);
    }
    list.append(el('h3', '', 'קלפי ידע מוסתרים'));
    for (const c of w.cards) {
      const text = c.found ? '✓ נמצא' : c.ready ? `רמז: ${c.hint}` : `מופיע אחרי התדריך: ${LESSONS[c.lesson].title}`;
      list.append(el('p', c.found ? 'album have' : 'album', text));
    }
    $('worldmap').hidden = false;
    this.draw();
    const canvas = $<HTMLCanvasElement>('map-canvas');
    canvas.onclick = (e) => this.click(e);
    list.scrollTop = 0;
    ($('map-close') as HTMLButtonElement).focus();
  }

  hide(): void {
    $('worldmap').hidden = true;
  }

  private row(b: Beacon): HTMLElement {
    const info = this.info!;
    const d = Math.hypot(b.pos.x - info.x, b.pos.z - info.z);
    const button = el('button', [b.id === info.picked ? 'on' : '', b.done ? 'done' : ''].join(' ').trim()) as HTMLButtonElement;
    const dot = el('i');
    dot.style.background = DOT[b.kind];
    const mark = b.done ? '✓ ' : b.open ? '' : '🔒 ';
    const text = el('span');
    text.append(el('b', '', `${mark}${b.name}`), el('small', '', b.open ? `${b.place} · ${(d / 1000).toFixed(1)} ק״מ` : info.needs(b)));
    button.append(dot, text);
    button.disabled = !b.open || !!info.running;
    button.onclick = () => this.pick(b.id);
    return button;
  }

  private draw(): void {
    const info = this.info!, canvas = $<HTMLCanvasElement>('map-canvas'), g = canvas.getContext('2d')!;
    const n = canvas.width, scale = n / (RANGE * 2);
    const px = (x: number) => x * scale + n / 2, pz = (z: number) => z * scale + n / 2;
    const k = info.ground.width / 24000;
    g.drawImage(info.ground, (12000 - RANGE) * k, (12000 - RANGE) * k, RANGE * 2 * k, RANGE * 2 * k, 0, 0, n, n);
    // the runway
    g.fillStyle = '#222';
    g.fillRect(px(-30), pz(-800), Math.max(3, 60 * scale), 1600 * scale);
    for (const b of info.world.beacons) {
      if (b.kind === 'land') continue;
      g.globalAlpha = b.open ? 1 : 0.35;
      g.fillStyle = b.done ? '#9fb3c8' : DOT[b.kind];
      g.strokeStyle = b.id === info.picked ? '#ffffff' : '#0b1a2b';
      g.lineWidth = b.id === info.picked ? 4 : 2;
      g.beginPath();
      g.arc(px(b.pos.x), pz(b.pos.z), b.kind === 'gate' ? 11 : 9, 0, 7);
      g.fill();
      g.stroke();
    }
    g.globalAlpha = 1;
    for (const c of info.world.cards) {
      if (!c.found) continue;
      g.fillStyle = '#9fe8ff';
      g.fillRect(px(c.pos.x) - 4, pz(c.pos.z) - 4, 8, 8);
    }
    g.save();
    g.translate(px(info.x), pz(info.z));
    g.rotate(-info.heading);
    g.fillStyle = '#fff';
    g.strokeStyle = '#000';
    g.lineWidth = 2;
    g.beginPath();
    g.moveTo(0, -14);
    g.lineTo(10, 10);
    g.lineTo(0, 5);
    g.lineTo(-10, 10);
    g.closePath();
    g.stroke();
    g.fill();
    g.restore();
  }

  private click(e: MouseEvent): void {
    const info = this.info!;
    if (info.running) return;
    const canvas = $<HTMLCanvasElement>('map-canvas'), r = canvas.getBoundingClientRect();
    const x = ((e.clientX - r.left) / r.width - 0.5) * RANGE * 2, z = ((e.clientY - r.top) / r.height - 0.5) * RANGE * 2;
    const near = info.world.beacons.filter((b) => b.open && b.kind !== 'land')
      .sort((a, b) => Math.hypot(a.pos.x - x, a.pos.z - z) - Math.hypot(b.pos.x - x, b.pos.z - z))[0];
    if (near && Math.hypot(near.pos.x - x, near.pos.z - z) < RANGE * 0.06) this.pick(near.id);
  }
}

/** The routing gate: which region to fly to. locked: what a closed region needs, in a few words. */
export function regionButtons(here: RegionId, open: RegionId[], doneCount: (id: RegionId) => [number, number],
  locked: (id: RegionId) => string, go: (id: RegionId) => void): HTMLElement {
  const grid = el('div', 'regions');
  for (const c of ALL_CHAPTERS) {
    const can = open.includes(c.id);
    const [n, of] = doneCount(c.id);
    const b = el('button', [c.id === here ? 'on' : n === of ? 'done' : '', c.bonus ? 'bonus' : ''].join(' ').trim()) as HTMLButtonElement;
    b.append(el('b', '', c.bonus ? `★ ${c.name}` : c.name), el('small', '', !can ? locked(c.id) : c.id === here ? 'אתם כאן' : `${n}/${of}`));
    b.disabled = !can || c.id === here;
    b.onclick = () => go(c.id);
    grid.append(b);
  }
  return grid;
}
