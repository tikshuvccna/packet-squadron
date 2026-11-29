/** The classmates board on the photo board: my pilot code, pasting friends' codes and the small table, one category at
 *  a time. Everything stays in this browser (localStorage key ps-friends); the logic is sim/pilotCode.ts. */
import type { Progress } from '../progress';
import {
  addFriend, CALL_SIGNS, CATEGORIES, decode, encode, improvement, pilotName, recordsOf, removeFriend, table, type Friend, type Pilot,
} from '../sim/pilotCode';

const KEY = 'ps-friends';
interface Stored { friends: { code: string; before?: string }[]; sent?: string; category?: string }

const el = <K extends keyof HTMLElementTagNameMap>(tag: K, cls = '', text = '') => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text) e.textContent = text;
  return e;
};

function read(): Stored {
  try {
    const s = JSON.parse(localStorage.getItem(KEY) ?? '{}') as Partial<Stored>;
    return { friends: Array.isArray(s.friends) ? s.friends.filter((f) => typeof f?.code === 'string') : [], sent: s.sent,
      category: s.category };
  } catch {
    return { friends: [] };
  }
}

function write(s: Stored): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(s));
  } catch { /* private window: the table lasts until the tab closes */ }
}

const records = (code: string | undefined) => {
  const d = code ? decode(code) : null;
  return d?.ok ? d.records : undefined;
};

export class CompareBoard {
  private root: HTMLElement | null = null;
  private state = read();
  private friends: Friend[] = [];
  private parts!: { sign: HTMLSelectElement; num: HTMLInputElement; code: HTMLElement; copy: HTMLButtonElement; mine: HTMLElement;
    paste: HTMLInputElement; say: HTMLElement; category: HTMLSelectElement; rows: HTMLElement; codeRow: HTMLElement };

  constructor(private host: { progress: Progress; save(): void; sfx(name: 'click' | 'success' | 'warn'): void }) {
    this.friends = this.state.friends.flatMap((f) => {
      const d = decode(f.code);
      return d.ok ? [{ pilot: d.pilot, records: d.records, before: records(f.before) }] : [];
    });
  }

  private store(): void {
    this.state.friends = this.friends.map((f) => ({ code: encode(f.pilot, f.records),
      ...(f.before ? { before: encode(f.pilot, f.before) } : {}) }));
    write(this.state);
  }

  private build(box: HTMLElement): void {
    this.root = box;
    const head = el('h3', 'c-head', 'השוואה עם חברים');
    const lead = el('p', 'lead', 'בלי שרת ובלי שמות: שלחו לחברים את קוד הטייס שלכם, והדביקו כאן את שלהם.');
    const who = el('div', 'c-who');
    const sign = el('select') as HTMLSelectElement;
    sign.setAttribute('aria-label', 'כינוי טייס');
    sign.append(new Option('בחרו כינוי', ''), ...CALL_SIGNS.map((name, i) => new Option(name, String(i))));
    const num = el('input') as HTMLInputElement;
    Object.assign(num, { type: 'number', min: '1', max: '99', inputMode: 'numeric' });
    num.setAttribute('aria-label', 'מספר טייס');
    who.append(el('small', '', 'כינוי טייס'), sign, num);
    const codeRow = el('div', 'c-code');
    const code = el('code');
    code.dir = 'ltr';
    const copy = el('button', '', 'להעתיק') as HTMLButtonElement;
    codeRow.append(code, copy);
    const mine = el('p', 'c-mine');
    const pasteRow = el('div', 'c-paste');
    const paste = el('input') as HTMLInputElement;
    paste.dir = 'ltr';
    paste.placeholder = 'XXXXX-XXXXX-XXXXX-XXXXX-XXXXX';
    paste.setAttribute('aria-label', 'קוד טייס של חבר');
    const add = el('button', 'primary', 'להוסיף') as HTMLButtonElement;
    pasteRow.append(paste, add);
    const say = el('p', 'c-say');
    say.setAttribute('role', 'status');
    const category = el('select', 'c-cat') as HTMLSelectElement;
    category.setAttribute('aria-label', 'קטגוריה');
    category.append(...CATEGORIES.map((c) => new Option(c.name, c.id)));
    category.value = this.state.category && CATEGORIES.some((c) => c.id === this.state.category) ? this.state.category : 'story';
    const rows = el('div', 'c-rows');
    box.replaceChildren(head, lead, who, codeRow, mine, pasteRow, say, category, rows);
    this.parts = { sign, num, code, copy, mine, paste, say, category, rows, codeRow };

    const choose = () => {
      const s = sign.value === '' ? -1 : Number(sign.value), n = Math.round(Number(num.value));
      if (s >= 0 && n >= 1 && n <= 99) {
        this.host.progress.pilot = { sign: s, number: n };
        this.host.save();
      }
      this.render();
    };
    sign.onchange = () => {
      if (sign.value !== '' && !num.value) num.value = String(1 + Math.floor(Math.random() * 99));
      choose();
    };
    num.onchange = choose;
    copy.onclick = () => {
      const text = code.textContent ?? '';
      // the code sent now is the one improvement is measured from next time
      this.state.sent = text;
      write(this.state);
      void navigator.clipboard?.writeText(text).then(() => this.tell('הקוד הועתק. שלחו אותו לחברים.', true),
        () => this.tell('סמנו את הקוד והעתיקו אותו.', true));
      if (!navigator.clipboard) this.tell('סמנו את הקוד והעתיקו אותו.', true);
    };
    const tryAdd = () => {
      const r = addFriend(this.friends, paste.value, this.host.progress.pilot);
      this.tell(r.message, r.ok);
      if (!r.ok) return;
      this.friends = r.friends;
      paste.value = '';
      this.store();
      this.render();
    };
    add.onclick = tryAdd;
    paste.onkeydown = (e) => {
      if (e.key === 'Enter') tryAdd();
    };
    category.onchange = () => {
      this.state.category = category.value;
      write(this.state);
      this.render();
    };
  }

  private tell(text: string, ok: boolean): void {
    this.parts.say.textContent = text;
    this.parts.say.className = `c-say ${ok ? 'ok' : 'no'}`;
    this.host.sfx(ok ? 'success' : 'warn');
  }

  /** Fill the board into `box` (the photo board panel). */
  render(box?: HTMLElement): void {
    if (box && box !== this.root) this.build(box);
    if (!this.root) return;
    const p = this.host.progress, me = recordsOf(p), pilot: Pilot | null = p.pilot;
    const { sign, num, code, codeRow, mine, category, rows } = this.parts;
    if (pilot && document.activeElement !== sign && document.activeElement !== num) {
      sign.value = String(pilot.sign);
      num.value = String(pilot.number);
    }
    codeRow.hidden = !pilot;
    code.textContent = pilot ? encode(pilot, me) : '';
    const before = records(this.state.sent);
    const gains = before ? improvement(before, me) : [];
    mine.textContent = !pilot ? 'בחרו כינוי ומספר, ואז יופיע קוד הטייס שלכם.'
      : `השיאים שלי: ${me.chapters}/6 פרקים · ${me.stars} ★ · ${me.medals.filter((m) => m).length} מדליות · ${me.cards} קלפים`
        + ` · ${me.album} אתרים${gains.length ? ` · השתפרתם מאז הקוד האחרון: ${gains.join(', ')}` : ''}`;
    const cat = CATEGORIES.find((c) => c.id === category.value) ?? CATEGORIES[0]!;
    const list = table(cat, { pilot, records: me, before }, this.friends);
    if (!this.friends.length) {
      rows.replaceChildren(el('p', 'c-empty', 'עוד אין חברים בטבלה. הדביקו קוד של חבר או חברה.'));
      return;
    }
    rows.replaceChildren(...list.map((r) => {
      const row = el('div', ['c-row', r.me ? 'me' : '', r.best ? 'best' : ''].join(' ').trim());
      const badges = el('span', 'c-badge', `${r.best ? '★ הכי טוב' : ''}${r.best && r.better ? ' · ' : ''}${r.better ? '↑ השתפר' : ''}`);
      row.append(el('b', '', r.name), el('span', 'c-val', r.text), badges);
      const friend = this.friends.find((f) => !r.me && r.name === pilotName(f.pilot));
      if (friend) {
        const x = el('button', 'c-del', '✕') as HTMLButtonElement;
        x.setAttribute('aria-label', `להסיר את ${r.name}`);
        x.onclick = () => {
          this.friends = removeFriend(this.friends, friend.pilot);
          this.store();
          this.host.sfx('click');
          this.render();
        };
        row.append(x);
      }
      return row;
    }));
    // categories nobody has yet show who is missing
    if (list.length < this.friends.length + 1) rows.append(el('p', 'c-empty', 'מי שעוד לא טס כאן לא מופיע.'));
  }
}
