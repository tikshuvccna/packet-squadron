/** The radio: a portrait and one short line at a time, over the flight. It never stops the game. */
import { SPEAKERS, type Speaker } from '../lessons/types';
import type { Line } from '../sim/story';
import { $ } from './hud';

export class Comms {
  private queue: Line[] = [];
  private left = 0;
  private who: Speaker | null = null;
  /** {map} in a line becomes this (the key or the button that opens the map). */
  mapWord = 'M';

  /** Lines wait their turn; `now` drops whatever was still waiting. */
  say(lines: Line[], now = false): void {
    if (now) {
      this.queue = [];
      this.left = 0;
    }
    this.queue.push(...lines);
  }

  clear(): void {
    this.queue = [];
    this.left = 0;
    $('comms').hidden = true;
  }

  get talking(): boolean {
    return this.left > 0 || this.queue.length > 0;
  }

  update(dt: number, visible: boolean): void {
    const box = $('comms');
    if (!visible) {
      box.hidden = true;
      return;
    }
    if (this.left > 0 && (this.left -= dt) > 0) {
      box.hidden = false;
      return;
    }
    const next = this.queue.shift();
    if (!next) {
      box.hidden = true;
      return;
    }
    const [who, raw] = next;
    const text = raw.replace('{map}', this.mapWord);
    // long enough to read slowly
    this.left = Math.max(3.2, 1.4 + text.length * 0.075);
    if (who !== this.who) {
      this.who = who;
      const img = box.querySelector('img')!;
      img.hidden = false;
      img.onerror = () => (img.hidden = true);
      img.src = `assets/portraits/char_${who}.png`;
      img.alt = SPEAKERS[who];
      box.classList.toggle('foe', who === 'static');
    }
    box.querySelector('b')!.textContent = SPEAKERS[who];
    box.querySelector('span')!.textContent = text;
    box.hidden = false;
  }
}
