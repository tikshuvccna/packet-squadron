/** A card over the paused game: who speaks, a title, a few lines and buttons. Used for briefings before a lesson or a
 *  mini-game, knowledge-card questions, the routing gate and the ending. */
import { SPEAKERS, type Question, type Speaker } from '../lessons/types';
import { $ } from './hud';

export interface Choice { label: string; small?: string; primary?: boolean; disabled?: boolean; press: () => void }

const el = (tag: string, className = '', text = '') => {
  const node = document.createElement(tag);
  node.className = className;
  node.textContent = text;
  return node;
};

export function closeDialog(): void {
  $('dialog').hidden = true;
}

export const dialogOpen = () => !$('dialog').hidden;

export function showDialog(o: { who?: Speaker; title: string; lines?: string[]; body?: HTMLElement; choices: Choice[] }): void {
  const panel = $('dialog-panel');
  panel.replaceChildren();
  const head = el('div', 'dhead');
  if (o.who) {
    const img = el('img', 'avatar') as HTMLImageElement;
    img.src = `assets/portraits/char_${o.who}.png`;
    img.alt = SPEAKERS[o.who];
    img.onerror = () => img.remove();
    head.append(img, el('small', o.who === 'static' ? 'foe' : '', SPEAKERS[o.who]));
  }
  panel.append(head, el('h2', '', o.title));
  for (const line of o.lines ?? []) panel.append(el('p', '', line));
  if (o.body) panel.append(o.body);
  const row = el('div', 'choices');
  for (const c of o.choices) {
    const b = el('button', c.primary ? 'primary' : '', c.label) as HTMLButtonElement;
    if (c.small) b.append(el('small', '', c.small));
    b.disabled = !!c.disabled;
    b.onclick = () => c.press();
    row.append(b);
  }
  panel.append(row);
  $('dialog').hidden = false;
  panel.scrollTop = 0;
  (row.querySelector('button.primary:not(:disabled)') as HTMLButtonElement | null)?.focus();
}

/** One question: a wrong answer can be tried again; `done` gets whether the first try was right. */
export function askQuestion(title: string, hint: string, q: Question, sound: (ok: boolean) => void, done: (first: boolean) => void): void {
  const body = el('div', 'lbody');
  body.append(el('p', 'question', q.q));
  const note = el('p', 'explain');
  let tries = 0;
  const go = el('button', 'primary', 'להמשיך לטוס') as HTMLButtonElement;
  go.hidden = true;
  go.onclick = () => done(tries === 1);
  const buttons = q.options.map((option, i) => {
    const b = el('button', 'option', option) as HTMLButtonElement;
    b.dir = 'auto';
    b.onclick = () => {
      tries++;
      const right = i === q.correct;
      sound(right);
      b.classList.add(right ? 'right' : 'wrong');
      b.disabled = true;
      if (right) {
        buttons.forEach((x) => (x.disabled = true));
        note.textContent = `נכון! ${q.explain}`;
        go.hidden = false;
        go.focus();
      } else note.textContent = 'לא מדויק. נסו שוב.';
    };
    return b;
  });
  body.append(...buttons, note, go);
  showDialog({ title, lines: [hint], body, choices: [] });
}
