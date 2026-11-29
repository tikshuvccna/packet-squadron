/** The hangar menu: the station buttons, the panel of the open station (the workshop shop, the map table, the photo
 *  board) and the two board screens drawn on canvases. The 3D room is world/hangarScene.ts; the mission log, the planes
 *  and the settings keep their elements and are filled by main.ts. Mouse, keyboard (arrows, 1-7, Esc) and touch. */
import { ALL_CHAPTERS, bonusNeed, CHAPTERS, chapterDone, chapterOf, MAX_STARS, stars, STEPS } from '../campaign';
import type { Progress } from '../progress';
import { PLANES } from '../sim/planes';
import { EASY } from '../sim/flight';
import { isBonus, type RegionId } from '../sim/regions';
import { REGION_STORY } from '../sim/story';
import { arms, buy, level, MAX_LEVEL, nextPrice, tunedLoad, tunedParams, UPGRADES, type UpgradeDef } from '../sim/upgrades';
import { regionsOpen } from '../sim/world';
import type { HangarScene, Station } from '../world/hangarScene';
import { STATIONS } from '../world/hangarScene';
import { CompareBoard } from './compare';
import { $ } from './hud';

export interface HangarHost {
  progress: Progress;
  region: RegionId;
  save(): void;
  sfx(name: 'click' | 'success' | 'warn' | 'pickup'): void;
  plane(): number;                   // index in PLANES
  bought(): void;                    // an upgrade was bought: tune the plane again
  fly(region: RegionId): void;       // take off here, or in another region
}

const TITLE: Record<Station, string> = {
  home: '', plane: 'המטוס על הבמה', rack: 'ארון החימוש', bench: 'שולחן העבודה', map: 'שולחן המפה', brief: 'לוח התדריכים',
  radio: 'מכשיר הקשר', photo: 'לוח הצילומים',
};

/** Where each region is on the globe (latitude, longitude). */
const EARTH: Record<RegionId, [number, number]> = {
  israel: [31.5, 35], egypt: [30, 31], france: [46, 4], london: [51.5, 0], usa: [37, -120], japan: [35.5, 138.5],
  dubai: [25.2, 55.3], sydney: [-33.9, 151.2], rome: [41.9, 12.5],
};

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = '', text = '') => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
};

export class HangarMenu {
  station: Station = 'home';
  private picked: RegionId;
  private flash: string | null = null;
  private compare: CompareBoard;

  constructor(private room: HangarScene, private host: HangarHost) {
    this.picked = host.region;
    this.compare = new CompareBoard(host);
    for (const b of document.querySelectorAll<HTMLButtonElement>('#stations button')) {
      b.onclick = () => {
        const s = b.dataset['station'] as Station;
        this.go(this.station === s ? 'home' : s);
        b.blur();
      };
    }
    $('h-back').onclick = () => this.go('home');
    $('map-fly').onclick = () => {
      host.sfx('click');
      host.fly(this.picked);
    };
    addEventListener('keydown', (e) => this.key(e));
    const canvas = document.querySelector<HTMLCanvasElement>('#view canvas');
    addEventListener('resize', () => this.measure());
    // pointing at a thing in the room opens its station
    canvas?.addEventListener('click', (e) => {
      if (!this.shown) return;
      const s = room.pick(e.clientX, e.clientY);
      if (s && s !== this.station) this.go(s);
    });
    canvas?.addEventListener('pointermove', (e) => {
      if (!this.shown || e.pointerType !== 'mouse') return;
      canvas.style.cursor = room.pick(e.clientX, e.clientY) ? 'pointer' : '';
    });
  }

  private get shown(): boolean {
    return !$('menu').hidden && !!$('lesson').hidden && !!$('arcade').hidden && !!$('dialog').hidden;
  }

  private key(e: KeyboardEvent): void {
    if (!this.shown || e.ctrlKey || e.altKey || e.metaKey) return;
    const tag = (document.activeElement as HTMLElement | null)?.tagName;
    if (tag === 'INPUT' && e.code !== 'Escape') return;
    const i = STATIONS.indexOf(this.station as Exclude<Station, 'home'>);
    // right to left: the left arrow goes on to the next station
    if (e.code === 'ArrowLeft' || e.code === 'ArrowRight') {
      const step = e.code === 'ArrowLeft' ? 1 : -1;
      const n = STATIONS.length;
      this.go(STATIONS[i < 0 ? (step > 0 ? 0 : n - 1) : (i + step + n) % n]!);
      e.preventDefault();
    } else if (e.code === 'Escape' && this.station !== 'home') {
      this.go('home');
      e.preventDefault();
    } else if (/^Digit[1-7]$/.test(e.code)) {
      this.go(STATIONS[Number(e.code.slice(5)) - 1]!);
    }
  }

  go(station: Station): void {
    if (station !== this.station) this.host.sfx('click');
    this.station = station;
    $('h-panel').hidden = station === 'home';
    $('h-title').textContent = TITLE[station];
    for (const p of document.querySelectorAll<HTMLElement>('#h-body [data-panel]')) p.hidden = p.dataset['panel'] !== station;
    for (const b of document.querySelectorAll<HTMLButtonElement>('#stations button')) {
      b.classList.toggle('on', b.dataset['station'] === station);
      b.setAttribute('aria-pressed', String(b.dataset['station'] === station));
    }
    $('h-body').scrollTop = 0;
    this.render();
    this.measure();
    this.room.go(station);
  }

  /** The part of the screen the panels leave free, for the camera to frame the station there. */
  measure(): void {
    const W = innerWidth, H = innerHeight;
    const top = $('h-top').getBoundingClientRect().bottom, dock = $('h-dock').getBoundingClientRect().top;
    let x0 = 0, x1 = W, y0 = top, y1 = dock;
    const panel = $('h-panel');
    if (!panel.hidden) {
      const r = panel.getBoundingClientRect();
      if (r.width < W * 0.75) {
        // beside: the panel is on the right (the start of a Hebrew line)
        x1 = r.left;
        y0 = 0;
      } else y1 = r.top;
    }
    if (x1 - x0 < 80) x1 = W;
    if (y1 - y0 < 80) [y0, y1] = [0, H];
    this.room.free = { x: (x0 + x1) / 2 / W, y: (y0 + y1) / 2 / H, w: (x1 - x0) / W, h: (y1 - y0) / H };
    this.room.reframe();
  }

  /** Everything that depends on the save: the shop, the map, the album and the two boards. */
  render(): void {
    const p = this.host.progress;
    this.shop('weapon', $('shop-weapon'));
    this.shop('plane', $('shop-plane'));
    this.stats();
    this.regions();
    this.album();
    this.compare.render($('h-compare'));
    this.drawBrief();
    this.drawPhotos();
    const open = regionsOpen(p.done, p.open);
    this.room.setRegions(ALL_CHAPTERS.map((c) => ({ lat: EARTH[c.id][0], lon: EARTH[c.id][1], open: open.includes(c.id),
      here: c.id === this.host.region })));
    // a small dot on a station that has something new to buy
    const can = (g: UpgradeDef['group']) => UPGRADES.some((u) => u.group === g && (nextPrice(p.upgrades, u.id) ?? Infinity) <= p.credits);
    document.querySelector('#stations [data-station=rack]')!.classList.toggle('new', can('weapon'));
    document.querySelector('#stations [data-station=bench]')!.classList.toggle('new', can('plane'));
  }

  private shop(group: UpgradeDef['group'], box: HTMLElement): void {
    const p = this.host.progress;
    box.replaceChildren(...UPGRADES.filter((u) => u.group === group).map((u) => {
      const l = level(p.upgrades, u.id), price = nextPrice(p.upgrades, u.id);
      const item = el('div', `item${this.flash === u.id ? ' flash' : ''}`);
      const head = el('div', 'i-head');
      const pips = el('span', 'pips');
      pips.setAttribute('aria-label', `רמה ${l} מתוך ${MAX_LEVEL}`);
      for (let i = 1; i <= MAX_LEVEL; i++) pips.append(el('i', i <= l ? 'on' : ''));
      head.append(el('b', '', u.name), pips);
      const now = el('p', 'i-now', u.show(l));
      const next = price === null ? el('p', 'i-next', 'ברמה הגבוהה ביותר') : el('p', 'i-next', `אחרי: ${u.show(l + 1)}`);
      const b = el('button', price !== null && price <= p.credits ? 'buy ok' : 'buy') as HTMLButtonElement;
      b.dataset['upgrade'] = u.id;
      if (price === null) {
        b.textContent = 'מלא ✓';
        b.disabled = true;
      } else {
        b.textContent = `לשדרג · ${price}`;
        b.onclick = () => this.buy(u);
      }
      item.append(head, el('small', '', u.what), now, next, b);
      return item;
    }));
  }

  private buy(u: UpgradeDef): void {
    const p = this.host.progress;
    const r = buy(p.upgrades, p.credits, u.id);
    if (!r.ok) {
      this.host.sfx('warn');
      this.say(r.why === 'credits' ? `חסרים ${r.missing} קרדיטים. משימות, קלפים ואלבום מביאים עוד.` : 'כבר ברמה הגבוהה ביותר');
      return;
    }
    p.upgrades = r.levels;
    p.credits = r.credits;
    this.host.save();
    this.host.bought();
    this.host.sfx('success');
    this.flash = u.id;
    this.say(`${u.name}: רמה ${level(p.upgrades, u.id)}! ${u.show(level(p.upgrades, u.id))}`);
    this.render();
    setTimeout(() => {
      this.flash = null;
    }, 900);
  }

  private say(text: string): void {
    let line = document.getElementById('h-say');
    if (!line) {
      line = el('p', '');
      line.id = 'h-say';
      line.setAttribute('role', 'status');
      $('h-panel').append(line);
    }
    line.textContent = text;
    line.classList.remove('show');
    void line.offsetWidth;
    line.classList.add('show');
  }

  /** The chosen plane's numbers with the upgrades in, as bars. */
  private stats(): void {
    const a = arms(this.host.progress.upgrades), def = PLANES[this.host.plane()]!;
    const top = arms(Object.fromEntries(UPGRADES.map((u) => [u.id, MAX_LEVEL])));
    const params = tunedParams(def.params, a), load = tunedLoad(def.load, a);
    const most = (f: (d: (typeof PLANES)[number]) => number) => Math.max(...PLANES.map(f));
    // easy mode holds its own top speed (the same for every plane, faster with the engine upgrade)
    const easy = this.host.progress.assist === 'easy';
    const speed = easy ? a.easyFast : params.maxSpeed, fastest = easy ? top.easyFast : most((d) => d.params.maxSpeed * top.speed);
    const rows: [string, number, number, string][] = [
      ['מהירות', speed - (easy ? EASY.slow : 0), fastest - (easy ? EASY.slow : 0),
        `${Math.round(speed * 3.6)} קמ״ש${easy ? ' (מצב קל)' : ''}`],
      ['זריזות', params.rollRate, most((d) => d.params.rollRate * top.turn), `${Math.round(params.rollRate * 100) / 100}`],
      ['חוסן', load.hp, most((d) => d.load.hp * top.hp), String(load.hp)],
      ['חימוש', load.missiles + load.bombs + a.missiles + a.rockets / 4,
        most((d) => d.load.missiles + d.load.bombs) + top.bombs + top.missiles + top.rockets / 4,
        `${load.missiles + a.missiles} טילים · ${load.bombs} פצצות${a.rockets ? ` · ${a.rockets} רקטות` : ''}`],
    ];
    $('plane-stats').replaceChildren(...rows.map(([name, v, max, text]) => {
      const row = el('div', 'stat');
      const bar = el('span', 'bar');
      const fill = el('span');
      fill.style.width = `${Math.round(Math.min(1, v / max) * 100)}%`;
      bar.append(fill);
      row.append(el('small', '', name), bar, el('b', '', text));
      return row;
    }));
  }

  private regions(): void {
    const p = this.host.progress, open = regionsOpen(p.done, p.open);
    if (!open.includes(this.picked)) this.picked = this.host.region;
    $('h-stars').textContent = `כוכבי אימון: ${stars(p.done)} מתוך ${MAX_STARS}. קל ★, בינוני ★★, קשה ★★★ בכל משחק.`;
    $('h-regions').replaceChildren(...ALL_CHAPTERS.map((c) => {
      // a bonus region counts all its missions; a story region its story
      const steps = c.steps.filter((s) => c.bonus || !s.optional), n = steps.filter((s) => p.done[s.id]).length;
      const can = open.includes(c.id);
      const b = el('button', [c.id === this.picked ? 'on' : '', n === steps.length ? 'done' : '', c.bonus ? 'bonus' : ''].join(' ').trim()) as HTMLButtonElement;
      b.dataset['region'] = c.id;
      const locked = isBonus(c.id) ? `🔒 ${bonusNeed(p.done, c.id)}` : '🔒';
      b.append(el('b', '', c.bonus ? `★ ${c.name}` : c.name), el('small', '', !can ? locked : c.id === this.host.region ? `אתם כאן · ${n}/${steps.length}`
        : `${n}/${steps.length}`));
      b.disabled = !can;
      b.onclick = () => {
        this.picked = c.id;
        this.host.sfx('click');
        this.regions();
      };
      return b;
    }));
    const name = chapterOf(this.picked).name;
    $('map-fly').textContent = this.picked === this.host.region ? `להמריא כאן: ${name}` : `לטוס אל ${name}`;
  }

  private album(): void {
    const p = this.host.progress;
    const box = $('h-album');
    const total = (Object.keys(REGION_STORY) as RegionId[]).reduce((n, r) => n + REGION_STORY[r].album.length, 0);
    const cards = (Object.keys(REGION_STORY) as RegionId[]).reduce((n, r) => n + REGION_STORY[r].cards.length, 0);
    const head = el('p', 'lead', `אתרים ${p.album.length}/${total} · קלפי ידע ${p.cards.length}/${cards} · קרדיטים ${p.credits}`);
    const list = el('div', 'album');
    for (const c of ALL_CHAPTERS) {
      const story = REGION_STORY[c.id];
      const group = el('div', 'a-region');
      group.append(el('b', '', c.bonus ? `★ ${c.name}` : c.name));
      const row = el('div', 'a-row');
      for (const a of story.album) row.append(el('span', p.album.includes(a.id) ? 'have' : '', p.album.includes(a.id) ? a.name : '?'));
      const found = story.cards.filter((x) => p.cards.includes(x.id)).length;
      row.append(el('span', found ? 'card have' : 'card', `קלפים ${found}/${story.cards.length}`));
      const stunt = STEPS.find((s) => s.chapter === c.id && s.id.endsWith('-stunt'));
      if (stunt) {
        const medal = p.medals[stunt.id], best = p.best[stunt.id];
        const word = medal ? { gold: 'זהב', silver: 'כסף', bronze: 'ארד' }[medal] : '';
        row.append(el('span', medal ? `medal ${medal}` : 'medal',
          best ? `פעלולים: ${word} · ${Math.floor(best / 60)}:${String(Math.floor(best % 60)).padStart(2, '0')}` : 'פעלולים: עוד אין'));
      }
      group.append(row);
      list.append(group);
    }
    box.replaceChildren(head, list);
  }

  /** The briefing board: the chapters and how far each one is. */
  private drawBrief(): void {
    const b = this.room.brief, g = b.g, p = this.host.progress, W = b.canvas.width, H = b.canvas.height;
    g.fillStyle = '#0b1c2c';
    g.fillRect(0, 0, W, H);
    g.direction = 'rtl';
    g.textAlign = 'right';
    g.fillStyle = '#ffb83d';
    g.font = '800 54px Rubik, Arial';
    g.fillText('יומן המשימות', W - 50, 86);
    CHAPTERS.forEach((c, i) => {
      const y = 150 + i * 76, steps = c.steps.filter((s) => !s.optional), n = steps.filter((s) => p.done[s.id]).length;
      g.fillStyle = c.id === this.host.region ? '#45d2ff' : '#e8f1ff';
      g.font = '700 40px Rubik, Arial';
      g.fillText(`${i + 1}. ${c.name}`, W - 50, y + 12);
      g.fillStyle = '#ffffff22';
      g.fillRect(60, y - 14, 520, 26);
      g.fillStyle = chapterDone(p.done, c.id) ? '#6ee7a0' : '#ffb83d';
      g.fillRect(60, y - 14, (520 * n) / steps.length, 26);
    });
    b.done();
  }

  /** The photo board: one card per famous place, a photo-like square for those in the album. */
  private drawPhotos(): void {
    const b = this.room.photo, g = b.g, p = this.host.progress, W = b.canvas.width, H = b.canvas.height;
    g.fillStyle = '#6d5236';
    g.fillRect(0, 0, W, H);
    const places = ALL_CHAPTERS.flatMap((c) => REGION_STORY[c.id].album.map((a) => ({ ...a, region: c.id })));
    const cols = 6, cw = W / cols, rows = Math.ceil(places.length / cols), ch = Math.min(150, (H - 30) / rows);
    g.direction = 'rtl';
    g.textAlign = 'center';
    places.forEach((a, i) => {
      const x = W - (i % cols + 1) * cw + 10, y = 15 + Math.floor(i / cols) * ch, have = p.album.includes(a.id);
      g.save();
      g.translate(x + cw / 2, y + ch / 2);
      g.rotate((((i * 37) % 9) - 4) * 0.012);
      g.fillStyle = have ? '#f4efe4' : '#00000030';
      g.fillRect(-cw / 2 + 8, -ch / 2 + 6, cw - 26, ch - 14);
      if (have) {
        const hue = (EARTH[a.region][1] * 3 + i * 40) % 360;
        const grad = g.createLinearGradient(0, -ch / 2, 0, ch / 2 - 40);
        grad.addColorStop(0, `hsl(${hue} 45% 62%)`);
        grad.addColorStop(1, `hsl(${(hue + 40) % 360} 35% 38%)`);
        g.fillStyle = grad;
        g.fillRect(-cw / 2 + 16, -ch / 2 + 14, cw - 42, ch - 56);
        g.fillStyle = '#1b2430';
        g.font = '600 19px Rubik, Arial';
        g.fillText(a.name.length > 14 ? `${a.name.slice(0, 13)}…` : a.name, -5, ch / 2 - 18);
      } else {
        g.fillStyle = '#ffffff55';
        g.font = '800 46px Rubik, Arial';
        g.fillText('?', -5, 14);
      }
      g.restore();
    });
    b.done();
  }
}
