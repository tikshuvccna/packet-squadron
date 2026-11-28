/** The board mini-games, drawn over the world. Each reports how many rounds were right. */
import type { Level } from '../sim/gates';
import { createHunts, createRadio, createSky, createTower, frames, ME, NEIGHBOURS, passMark, ping } from '../sim/games';
import { $ } from './hud';

export type BoardGame = 'tower18' | 'sky19' | 'radio20' | 'radar22';
type Sound = (name: 'click' | 'success' | 'warn' | 'ring') => void;

const el = (tag: string, className = '', text = '') => {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
};
const button = (className: string, text: string, press: () => void) => {
  const b = el('button', className, text) as HTMLButtonElement;
  b.dir = 'auto';
  b.onclick = press;
  return b;
};

export class Arcade {
  private timers = new Set<number>();
  private sound: Sound = () => {};
  private done: (score: number, rounds: number) => void = () => {};
  private score = 0;
  private open = false;

  start(game: BoardGame, level: Level, title: string, sound: Sound, done: Arcade['done']): void {
    this.stop();
    Object.assign(this, { sound, done, score: 0, open: true });
    $('arcade').hidden = false;
    $('arcade-title').textContent = title;
    $('arcade-exit').onclick = () => {
      this.stop();
      done(-1, 0);
    };
    if (game === 'tower18') this.tower(level);
    else if (game === 'sky19') this.sky(level);
    else if (game === 'radio20') this.radio(level);
    else this.radar(level);
  }

  stop(): void {
    this.open = false;
    for (const t of this.timers) clearTimeout(t);
    this.timers.clear();
    $('arcade').hidden = true;
  }

  private later(ms: number, f: () => void): void {
    const t = window.setTimeout(() => {
      this.timers.delete(t);
      if (this.open) f();
    }, ms);
    this.timers.add(t);
  }

  private stage(round: number, rounds: number): HTMLElement {
    $('arcade-count').textContent = `${Math.min(round + 1, rounds)} / ${rounds}`;
    $('arcade-score').textContent = String(this.score);
    const body = $('arcade-body');
    body.replaceChildren();
    return body;
  }

  private finish(rounds: number): void {
    const score = this.score;
    this.stop();
    this.done(score, rounds);
  }

  private mark(right: boolean, note: HTMLElement, text: string, next: () => void): void {
    if (right) this.score++;
    this.sound(right ? 'ring' : 'warn');
    $('arcade-score').textContent = String(this.score);
    note.textContent = `${right ? 'נכון. ' : 'לא. '}${text}`;
    note.classList.add(right ? 'good' : 'bad');
    const go = button('primary', 'המשך', next);
    note.after(go);
    go.focus();
  }

  // ------------------------------------------------ control tower: tap the runway before the fuel runs out
  private tower(level: Level): void {
    const game = createTower(level);
    const turn = (i: number) => {
      const plane = game.planes[i];
      if (!plane) {
        this.finish(game.planes.length);
        return;
      }
      const body = this.stage(i, game.planes.length);
      const sky = el('div', 'approach'), craft = el('div', 'craft', '✈'), tag = el('b', 'tag', plane.address);
      tag.dir = 'ltr';
      craft.append(tag);
      sky.append(craft);
      const fuel = el('div', 'fuel'), left = el('span');
      fuel.append(left);
      const note = el('p', 'note');
      let over = false;
      const answer = (choice: number) => {
        if (over) return;
        over = true;
        const right = choice === plane.answer;
        craft.style.animationPlayState = left.style.animationPlayState = 'paused';
        runways.forEach((r, k) => {
          r.disabled = true;
          if (k === plane.answer) r.classList.add('right');
        });
        this.mark(right, note, game.why(plane.address), () => turn(i + 1));
        // a right landing moves on by itself, so the traffic keeps its pace
        if (right) this.later(900, () => turn(i + 1));
        if (right) note.nextElementSibling?.remove();
      };
      const runways = game.runways.map((name, k) => button('runway', name, () => answer(k)));
      const row = el('div', 'runways');
      row.append(...runways);
      body.append(el('p', 'ask', 'לאיזה מסלול ינחת המטוס?'), sky, fuel, row, note);
      craft.style.animationDuration = left.style.animationDuration = `${game.seconds}s`;
      left.addEventListener('animationend', () => answer(-1));
    };
    turn(0);
  }

  // ------------------------------------------------ airspace: choose the zone tiles
  private sky(level: Level): void {
    const rounds = createSky(level);
    const turn = (i: number) => {
      const r = rounds[i];
      if (!r) {
        this.finish(rounds.length);
        return;
      }
      const body = this.stage(i, rounds.length);
      const code = el('pre', 'code', r.code);
      code.dir = 'auto';
      const note = el('p', 'note');
      const chosen = new Set<number>();
      let over = false;
      const check = () => {
        over = true;
        const right = r.correct.length === chosen.size && r.correct.every((c) => chosen.has(c));
        tiles.forEach((t, k) => {
          t.disabled = true;
          if (r.correct.includes(k)) t.classList.add('right');
        });
        confirm.remove();
        this.mark(right, note, r.explain, () => turn(i + 1));
      };
      const confirm = button('primary', 'בדיקה', check);
      confirm.disabled = true;
      const tiles = r.tiles.map((text, k) => {
        const t = button('zone', text, () => {
          if (over) return;
          if (chosen.has(k)) chosen.delete(k);
          else if (chosen.size < r.pick) chosen.add(k);
          this.sound('click');
          tiles.forEach((o, j) => o.classList.toggle('on', chosen.has(j)));
          confirm.disabled = chosen.size !== r.pick;
          if (r.pick === 1 && chosen.size === 1) check();
        });
        t.dir = 'ltr';
        return t;
      });
      const grid = el('div', 'zones');
      grid.append(...tiles);
      body.append(el('p', 'ask', r.prompt), code, grid);
      if (r.pick === 2) body.append(confirm);
      body.append(note);
    };
    turn(0);
  }

  // ------------------------------------------------ radio call: whom does ARP ask, and where does the frame go
  private radio(level: Level): void {
    const calls = createRadio(level);
    const table = new Set<number>();
    const turn = (i: number) => {
      const call = calls[i];
      if (!call) {
        this.finish(calls.length);
        return;
      }
      const body = this.stage(i, calls.length);
      const me = el('p', 'me', `המחשב שלכם: ${ME.ip}/24 · שער ברירת מחדל: ${NEIGHBOURS.find((n) => n.name === 'נתב')!.ip}`);
      const arp = el('pre', 'code', table.size
        ? [...table].map((k) => `${NEIGHBOURS[k]!.ip}   ${NEIGHBOURS[k]!.mac}`).join('\n') : 'טבלת ה-ARP ריקה');
      arp.dir = 'auto';
      const ask = el('p', 'ask', `שולחים הודעה אל ‎${call.destination}. על איזו כתובת תשאל בקשת ה-ARP?`);
      const note = el('p', 'note');
      const net = el('div', 'lan');
      let first = false, phase = 0;
      const nodes = NEIGHBOURS.map((n, k) => {
        const b = button('node', '', () => choose(k));
        const ip = el('span', '', n.ip);
        ip.dir = 'ltr';
        b.append(el('b', '', n.name), ip, el('i'));
        return b;
      });
      const none = button('node none', 'אין צורך לשאול', () => choose(-1));
      const choose = (k: number) => {
        if (phase !== 0) return;
        phase = 1;
        first = k === call.ask;
        this.sound('click');
        nodes.forEach((b) => (b.disabled = true));
        none.disabled = true;
        // the request reaches everybody, only the owner answers
        if (call.ask >= 0) nodes.forEach((b) => b.classList.add('heard'));
        this.later(call.ask >= 0 ? 900 : 100, () => {
          nodes.forEach((b) => b.classList.remove('heard'));
          const owner = nodes[call.frameTo]!;
          owner.classList.add('right');
          owner.querySelector('i')!.textContent = NEIGHBOURS[call.frameTo]!.mac;
          table.add(call.frameTo);
          second();
        });
      };
      const second = () => {
        ask.textContent = `עכשיו שולחים את ההודעה אל ‎${call.destination}. מה יהיה כתוב עליה?`;
        const options = frames(call, i);
        const row = el('div', 'macs');
        const choices = options.map((f) => {
          const b = button('zone frame', '', () => {
            choices.forEach((o, j) => {
              o.disabled = true;
              if (options[j]!.ok) o.classList.add('right');
            });
            const message = `על ההודעה כותבים MAC של התחנה הבאה (${NEIGHBOURS[call.frameTo]!.name}) ו-IP של היעד הסופי.`;
            this.mark(first && f.ok, note, !f.ok ? message : first ? call.why : `בקשת ה-ARP לא הייתה נכונה. ${call.why}`,
              () => turn(i + 1));
          });
          for (const [name, value] of [['MAC יעד', f.mac], ['IP יעד', f.ip]] as const) {
            const line = el('span'), v = el('b', '', value);
            v.dir = 'ltr';
            line.append(el('small', '', name), v);
            b.append(line);
          }
          return b;
        });
        row.append(...choices);
        net.after(row);
        row.scrollIntoView({ block: 'nearest' });
      };
      net.append(...nodes, none);
      body.append(me, arp, ask, net, note);
    };
    turn(0);
  }

  // ------------------------------------------------ radar detective: few pings, find where the path breaks
  private radar(level: Level): void {
    const hunts = createHunts(level);
    const turn = (i: number) => {
      const h = hunts[i];
      if (!h) {
        this.finish(hunts.length);
        return;
      }
      const body = this.stage(i, hunts.length);
      let pings = h.pings, accusing = false, over = false;
      const left = el('p', 'me');
      const log = el('pre', 'code', '');
      log.dir = 'ltr';
      const note = el('p', 'note');
      const path = el('div', 'path');
      const show = () => (left.textContent = accusing
        ? 'לחצו על התחנה הראשונה שבה הדרך שבורה' : `נשארו ${pings} בדיקות ping. לחצו על תחנה לבדיקה`);
      const nodes = h.nodes.map((name, k) => {
        const b = button('hop', '', () => {
          if (over) return;
          if (accusing) {
            over = true;
            const right = k === h.broken;
            nodes[h.broken]!.classList.add('right');
            accuse.remove();
            this.mark(right, note, `הדרך נשברת ב: ${h.nodes[h.broken]}`, () => turn(i + 1));
            return;
          }
          if (!pings || b.dataset['asked']) return;
          b.dataset['asked'] = '1';
          pings--;
          const reply = ping(h, k);
          this.sound(reply === 'reply' ? 'click' : 'warn');
          b.classList.add(reply === 'reply' ? 'good' : 'bad');
          log.textContent += `ping ${k + 1}: ${reply === 'reply' ? 'Reply' : reply === 'timeout' ? 'Request timed out' : 'Destination Host Unreachable'}\n`;
          if (!pings) accusing = true;
          show();
        });
        b.append(el('i', '', String(k + 1)), el('span', '', name));
        return b;
      });
      const accuse = button('primary', 'מצאתי! לסמן את התקלה', () => {
        accusing = true;
        accuse.disabled = true;
        show();
      });
      path.append(...nodes);
      body.append(el('p', 'ask', 'השרת לא עונה. איפה הדרך נשברת?'));
      if (level === 3) body.append(el('p', 'me', 'זהירות: אחד הנתבים לא עונה לפינג, אבל כן מעביר הלאה.'));
      body.append(path, left, log, accuse, note);
      show();
    };
    turn(0);
  }
}

export { passMark };
