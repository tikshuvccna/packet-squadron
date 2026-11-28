/** The briefing board: lesson cards with little simulations and comprehension checks, then a quiz. */
import { SPEAKERS, type Card, type Lesson, type Question, type Speaker } from '../lessons/types';
import { classify, describe, maskOf, sameNetwork, toInt, toIp } from '../sim/net';
import { $ } from './hud';

const el = (tag: string, className = '', text = '') => {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
};

/** Addresses read left to right inside Hebrew text. */
const ltr = (tag: string, className: string, text: string) => {
  const node = el(tag, className, text);
  node.dir = 'ltr';
  return node;
};

const portrait = (who: Speaker, className: string) => {
  const img = el('img', className) as HTMLImageElement;
  img.src = `assets/portraits/char_${who}.png`;
  img.alt = SPEAKERS[who];
  // a missing picture takes no room
  img.onerror = () => img.remove();
  return img;
};

export class LessonBoard {
  private lesson: Lesson | null = null;
  private step = 0;
  private game = '';
  private score = 0;
  private done: (passed: boolean, score: number) => void = () => {};
  private sound: (name: 'click' | 'success' | 'warn') => void = () => {};

  /** `game` is the name of the mini-game that follows the quiz. */
  open(lesson: Lesson, game: string, sound: LessonBoard['sound'], done: LessonBoard['done']): void {
    Object.assign(this, { lesson, game, sound, done, step: 0, score: 0 });
    $('lesson').hidden = false;
    this.card();
  }

  close(): void {
    $('lesson').hidden = true;
    this.lesson = null;
  }

  private frame(title: string, progress: string): { body: HTMLElement; next: HTMLButtonElement } {
    const panel = $('lesson-panel');
    panel.replaceChildren();
    const head = el('div', 'lhead');
    const exit = el('button', 'lexit', 'יציאה') as HTMLButtonElement;
    exit.onclick = () => {
      this.close();
      this.done(false, -1);
    };
    head.append(portrait(this.lesson!.speaker, 'avatar'), el('small', '', `${this.lesson!.title} · ${progress}`), exit);
    const body = el('div', 'lbody');
    const next = el('button', 'primary', 'המשך') as HTMLButtonElement;
    panel.append(head, el('h2', '', title), body, next);
    panel.scrollTop = 0;
    return { body, next };
  }

  private card(): void {
    const lesson = this.lesson!;
    const card = lesson.cards[this.step];
    if (!card) {
      this.question(0);
      return;
    }
    const progress = `חלק ${this.step + 1} מתוך ${lesson.cards.length}`;
    const advance = () => {
      this.step++;
      this.sound('click');
      this.card();
    };
    if (card.type === 'check') {
      this.ask(card, 'בדיקת הבנה', progress, false, advance);
      return;
    }
    const { body, next } = this.frame(card.title, progress);
    // the first card, and any card with its own face, is told by a figure
    const who = card.type === 'text' ? card.face ?? (this.step === 0 ? lesson.speaker : null) : null;
    if (who) {
      const figure = el('figure', who === 'static' ? 'teller foe' : 'teller');
      figure.append(portrait(who, 'face'), el('figcaption', '', SPEAKERS[who]));
      body.append(figure);
    }
    for (const line of card.lines) body.append(el('p', '', line));
    if (card.type === 'text' && card.code) body.append(ltr('pre', 'code', card.code));
    if (card.type === 'widget') body.append(widget(card));
    next.onclick = advance;
    next.focus();
  }

  /** A check repeats until it is right; in the quiz one try counts. */
  private ask(q: Question, title: string, progress: string, quiz: boolean, after: () => void): void {
    const { body, next } = this.frame(title, progress);
    next.hidden = true;
    next.onclick = after;
    body.append(el('p', 'question', q.q));
    const note = el('p', 'explain');
    const buttons = q.options.map((option, i) => {
      const b = el('button', 'option', option) as HTMLButtonElement;
      b.dir = 'auto';
      b.onclick = () => {
        const right = i === q.correct;
        this.sound(right ? 'success' : 'warn');
        b.classList.add(right ? 'right' : 'wrong');
        if (right || quiz) {
          buttons.forEach((x) => (x.disabled = true));
          buttons[q.correct]!.classList.add('right');
          note.textContent = `${right ? 'נכון. ' : ''}${q.explain}`;
          if (quiz && right) this.score++;
          next.hidden = false;
          next.focus();
        } else {
          b.disabled = true;
          note.textContent = 'לא מדויק. נסו שוב.';
        }
      };
      return b;
    });
    body.append(...buttons, note);
  }

  private question(i: number): void {
    const lesson = this.lesson!;
    const q = lesson.quiz[i];
    if (q) {
      this.ask(q, 'חידון', `שאלה ${i + 1} מתוך ${lesson.quiz.length}`, true, () => this.question(i + 1));
      return;
    }
    const ok = this.score >= lesson.pass, score = this.score;
    const { body, next } = this.frame(ok ? 'עברתם את התדריך!' : 'כמעט', 'סיכום');
    body.append(el('p', 'question', `${score} מתוך ${lesson.quiz.length} תשובות נכונות`),
      el('p', '', ok ? `עכשיו למשחק: ${this.game}.` : `צריך ${lesson.pass}. אפשר לנסות את החידון שוב, בלי הגבלה.`));
    next.textContent = ok ? 'למשחק' : 'לחידון שוב';
    next.onclick = () => {
      if (ok) {
        this.close();
        this.done(true, score);
      } else {
        this.score = 0;
        this.question(0);
      }
    };
    if (!ok) {
      const again = el('button', '', 'לקרוא שוב את התדריך') as HTMLButtonElement;
      again.onclick = () => {
        this.step = 0;
        this.score = 0;
        this.card();
      };
      body.append(again);
    }
  }
}

function widget(card: Extract<Card, { type: 'widget' }>): HTMLElement {
  return { bits, mask, and: compare, classify: kinds, subnets, arp, route, ping: ladder }[card.widget]();
}

const facts = (rows: [string, string][]) => rows.map(([name, value]) => {
  const row = el('div');
  row.append(el('span', '', name), ltr('b', '', value));
  return row;
});

function kinds(): HTMLElement {
  const box = el('div', 'widget'), address = field('כתובת IP', '172.20.1.1'), table = el('div', 'facts');
  const draw = () => {
    const c = classify(address.input.value);
    if (!c) {
      table.replaceChildren(el('p', 'explain', 'כתובת לא חוקית.'));
      return;
    }
    const use = { public: 'ציבורית', private: 'פרטית', loopback: 'המחשב עצמו (Loopback)', apipa: 'APIPA: אין DHCP',
      broadcast: 'שידור לכולם', group: 'שידור לקבוצה', reserved: 'שמורה' }[c.kind];
    table.replaceChildren(...facts([['מחלקה', c.cls], ['סוג', use]]));
  };
  address.input.oninput = draw;
  const examples = el('div', 'bits');
  examples.dir = 'ltr';
  for (const sample of ['10.1.1.1', '8.8.8.8', '127.0.0.1', '169.254.3.9', '224.0.0.5']) {
    const b = el('button', '', sample) as HTMLButtonElement;
    b.onclick = () => {
      address.input.value = sample;
      draw();
    };
    examples.append(b);
  }
  box.append(address.wrap, examples, table);
  draw();
  return box;
}

function subnets(): HTMLElement {
  const box = el('div', 'widget'), table = el('div', 'facts'), list = ltr('pre', 'code', '');
  const draw = (prefix: number) => {
    const n = 2 ** (prefix - 16), size = 2 ** (32 - prefix), start = toInt('172.16.0.0')!;
    table.replaceChildren(...facts([['תתי-רשתות', n.toLocaleString('en-US')], ['מחשבים בכל אחת', (size - 2).toLocaleString('en-US')]]));
    const shown = [...Array(Math.min(n, 3)).keys()].concat(n > 3 ? [n - 1] : []);
    list.textContent = shown.map((k) => `${toIp(start + k * size)}/${prefix}   עד ${toIp(start + (k + 1) * size - 1)}`
      .replace('עד', '-')).join('\n');
  };
  const control = slider(24, draw);
  const range = control.querySelector('input')!;
  range.min = '16';
  box.append(control, table, list);
  draw(24);
  return box;
}

function arp(): HTMLElement {
  const box = el('div', 'widget'), row = el('div', 'bits'), log = ltr('pre', 'code', 'arp -a: (empty)');
  const hosts = [['192.168.1.20', 'B4-2E-99-11-00-20'], ['192.168.1.30', 'C8-5A-CF-22-00-30'], ['192.168.1.1', '00-1B-0D-44-00-01']] as const;
  const note = el('p', 'explain', 'לחצו על כתובת כדי לשאול עליה.');
  const table = new Map<string, string>();
  row.dir = 'ltr';
  for (const [ip, mac] of hosts) {
    const b = el('button', 'bit', ip) as HTMLButtonElement;
    b.onclick = () => {
      note.textContent = table.has(ip) ? 'כבר בטבלה: לא שולחים בקשה.'
        : `Broadcast לכולם: "מי זה ${ip}?" ורק הוא עונה, ישירות אליכם.`;
      table.set(ip, mac);
      log.textContent = [...table].map(([k, m]) => `${k}   ${m}`).join('\n');
    };
    row.append(b);
  }
  box.append(row, note, log);
  return box;
}

function route(): HTMLElement {
  const box = el('div', 'widget'), to = field('כתובת היעד', '8.8.8.8'), out = el('div', 'verdict');
  const draw = () => {
    out.replaceChildren();
    out.classList.remove('same', 'apart');
    if (toInt(to.input.value) === null) {
      out.append(el('p', '', 'הקלידו כתובת חוקית.'));
      return;
    }
    const local = sameNetwork(to.input.value, '192.168.10.5', 24);
    out.classList.add(local ? 'same' : 'apart');
    out.append(el('b', '', local ? 'אותה רשת: ישירות אל היעד' : 'רשת אחרת: אל שער ברירת המחדל'),
      ltr('span', '', local ? `MAC of ${to.input.value}` : 'MAC of 192.168.10.1'));
  };
  to.input.oninput = draw;
  box.append(el('p', '', 'המחשב: 192.168.10.5/24 · השער: 192.168.10.1'), to.wrap, out);
  draw();
  return box;
}

function ladder(): HTMLElement {
  const box = el('div', 'widget'), log = ltr('pre', 'code', '');
  const steps = ['127.0.0.1', 'my address', 'gateway', '8.8.8.8', 'google.com'];
  const faults: [string, number][] = [['כבל מנותק', 1], ['שער תקול', 2], ['הספק נפל', 3], ['DNS תקול', 4]];
  let broken = 4;
  const pick = el('div', 'bits'), run = el('div', 'bits');
  run.dir = 'ltr';
  for (const [name, at] of faults) {
    const b = el('button', '', name) as HTMLButtonElement;
    b.onclick = () => {
      broken = at;
      log.textContent = '';
      pick.querySelectorAll('button').forEach((o) => o.classList.toggle('on', o === b));
    };
    pick.append(b);
  }
  steps.forEach((target, k) => {
    const b = el('button', '', `ping ${target}`) as HTMLButtonElement;
    b.onclick = () => {
      const ok = k < broken;
      log.textContent += `ping ${target}: ${ok ? 'Reply' : k === 4 ? 'could not find host' : 'Request timed out'}\n`;
    };
    run.append(b);
  });
  box.append(pick, run, log);
  return box;
}

function bits(): HTMLElement {
  const box = el('div', 'widget'), row = el('div', 'bits');
  row.dir = 'ltr';
  const total = ltr('div', 'total', '0'), note = el('p', 'explain');
  let value = 0;
  for (let i = 7; i >= 0; i--) {
    const b = el('button', 'bit') as HTMLButtonElement;
    const digit = el('b', '', '0');
    b.append(el('small', '', String(2 ** i)), digit);
    b.onclick = () => {
      value ^= 2 ** i;
      digit.textContent = value & (2 ** i) ? '1' : '0';
      b.classList.toggle('on', !!(value & (2 ** i)));
      total.textContent = String(value);
      note.textContent = value === 192 ? 'מצוין! 128 + 64 = 192' : value === 255 ? 'כל הביטים דלוקים: 255, המקסימום.' : '';
    };
    row.append(b);
  }
  box.append(row, total, note);
  return box;
}

function field(label: string, value: string): { wrap: HTMLElement; input: HTMLInputElement } {
  const wrap = el('label', 'field'), input = document.createElement('input');
  input.value = value;
  input.dir = 'ltr';
  input.inputMode = 'decimal';
  input.maxLength = 15;
  wrap.append(el('span', '', label), input);
  return { wrap, input };
}

function slider(value: number, change: (n: number) => void): HTMLElement {
  const wrap = el('label', 'field'), input = document.createElement('input'), shown = ltr('b', '', `/${value}`);
  Object.assign(input, { type: 'range', min: '8', max: '30', value: String(value) });
  input.dir = 'ltr';
  input.oninput = () => {
    shown.textContent = `/${input.value}`;
    change(Number(input.value));
  };
  wrap.append(el('span', '', 'Prefix'), input, shown);
  return wrap;
}

function mask(): HTMLElement {
  const box = el('div', 'widget'), address = field('כתובת IP', '192.168.1.58');
  const binary = ltr('div', 'binary', ''), table = el('div', 'facts');
  let prefix = 24;
  const draw = () => {
    const d = describe(address.input.value, prefix), n = toInt(address.input.value);
    binary.replaceChildren();
    table.replaceChildren();
    if (!d || n === null) {
      table.append(el('p', 'explain', 'כתובת לא חוקית: ארבעה מספרים בין 0 ל-255, עם נקודות.'));
      return;
    }
    for (let i = 0; i < 32; i++) {
      binary.append(el('span', i < prefix ? 'net' : 'host', String((n >>> (31 - i)) & 1)));
      if (i % 8 === 7 && i < 31) binary.append(el('i', '', '.'));
    }
    for (const [name, value] of [['מסכה', d.mask], ['כתובת הרשת', d.network], ['ברודקסט', d.broadcast],
      ['מחשבים אפשריים', d.hosts.toLocaleString('en-US')]] as const) {
      const row = el('div');
      row.append(el('span', '', name), ltr('b', '', value));
      table.append(row);
    }
  };
  address.input.oninput = draw;
  box.append(address.wrap, slider(prefix, (n) => {
    prefix = n;
    draw();
  }), binary, table);
  draw();
  return box;
}

function compare(): HTMLElement {
  const box = el('div', 'widget'), a = field('מקור', '192.168.10.77'), b = field('יעד', '192.168.10.200');
  const out = el('div', 'verdict');
  let prefix = 24;
  const draw = () => {
    const x = describe(a.input.value, prefix), y = describe(b.input.value, prefix);
    out.replaceChildren();
    out.classList.remove('same', 'apart');
    if (!x || !y || maskOf(prefix) === 0) {
      out.append(el('p', '', 'הקלידו שתי כתובות חוקיות.'));
      return;
    }
    const same = sameNetwork(a.input.value, b.input.value, prefix);
    out.classList.add(same ? 'same' : 'apart');
    out.append(el('b', '', same ? 'אותה רשת: שולחים ישירות' : 'רשתות שונות: שולחים לנתב'),
      ltr('span', '', `${x.network}  ${same ? '=' : '≠'}  ${y.network}`));
  };
  a.input.oninput = b.input.oninput = draw;
  box.append(a.wrap, b.wrap, slider(prefix, (n) => {
    prefix = n;
    draw();
  }), out);
  draw();
  return box;
}
