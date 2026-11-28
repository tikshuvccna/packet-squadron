/** The open world while it is being played: what happens when the plane flies into a beacon, a card or near a
 *  famous place; the running mission; what the radio says; the map. main.ts owns the plane, the camera and the
 *  screens, and lends them through Host. */
import { PerspectiveCamera, Scene, Vector3 } from 'three';
import { bonusNeed, CHAPTERS, chapterDone, chapterOf, GAMES, prize, STEPS, unlocked, type Step } from '../campaign';
import type { Progress } from '../progress';
import { bombImpact, type Combat } from '../sim/combat';
import { angles, type Assist, type Controls, type FlightState, type PlaneParams } from '../sim/flight';
import type { Level } from '../sim/gates';
import { isBonus, type RegionId } from '../sim/regions';
import { albumReward, cardReward, iffReward, medalReward, type Medal } from '../sim/rewards';
import { ENDING, GATE_LINES, HANDOVER, INTRO, REGION_STORY, STORY, type Line } from '../sim/story';
import {
  autoRoute, clockText, createTask, dropReady, needsCombat, stepTask, taskAim, taskCrashed, taskMarker, taskPilot, taskRestart,
  taskText, type Task, type TaskEvent,
} from '../sim/tasks';
import { albumNear, cardTouched, createWorld, entered, refresh, regionsOpen, target, type Beacon, type World } from '../sim/world';
import { Comms } from '../ui/comms';
import { askQuestion, closeDialog, showDialog } from '../ui/dialog';
import { $, type Hud } from '../ui/hud';
import { regionButtons, WorldMap } from '../ui/worldMap';
import { WorldView } from '../world/worldView';

type Sfx = 'ring' | 'success' | 'warn' | 'click' | 'pickup' | 'bomb' | 'lock';

export interface Host {
  progress: Progress;
  save(): void;
  sfx(name: Sfx): void;
  hud: Hud;
  assist(): Assist;
  touch: boolean;
  combat(): Combat | null;
  newCombat(): Combat;            // fresh, with the chosen plane's load
  setCombat(c: Combat | null): void;
  freeFlight(): boolean;          // in the air, not taking off or landing
  pause(): void;                  // the game stops under a card or the map
  resume(): void;
  lesson(step: Step): void;
  game(step: Step, level: Level): void;
  finish(step: Step, value: number): string;   // saves and pays; tells what it brought
  pay(credits: number): void;
  land(): void;
  travel(region: RegionId): void;
}

const LEVEL_NAME: Record<Level, string> = { 1: 'קל', 2: 'בינוני', 3: 'קשה' };
const HALF: Record<Task['type'], string> = {
  course: 'חצי מהדרך. ממשיכים!', waves: 'יפה, הנחיל נחלש!', escort: 'התובלה בחצי הדרך. שמרו עליה!',
  drop: 'יפה! עוד קצת.', photo: 'תמונה מצוינת. עוד אחת!', low: 'עדיין לא ראו אתכם. המשיכו נמוך.',
  carrier: 'יפה, אתם על קו הנחיתה!',
};

export class OpenWorld {
  world: World;
  task: Task | null = null;
  step: Step | null = null;
  readonly comms = new Comms();
  private map = new WorldMap();
  private view: WorldView;
  private inside: string | null = null;     // a beacon the plane is in but did not start
  private dropCombat = 0;                   // seconds until the finished battle's wrecks go
  private tags: HTMLElement[] = [];
  private flash = 0;

  constructor(scene: Scene, private host: Host, readonly region: RegionId) {
    this.world = createWorld(region, host.progress);
    this.world.picked = null;
    this.view = new WorldView(scene);
    this.comms.mapWord = host.touch ? 'הכפתור "מפה"' : 'המקש M';
    this.tags = Array.from({ length: 5 }, () => {
      const tag = document.createElement('b');
      $('tags').appendChild(tag);
      return tag;
    });
  }

  load(light: boolean): Promise<void> {
    return this.view.load(this.world, light);
  }

  private get story() {
    return REGION_STORY[this.region];
  }

  private seen(id: string): boolean {
    const p = this.host.progress;
    if (p.seen.includes(id)) return true;
    p.seen.push(id);
    this.host.save();
    return false;
  }

  /** Taking off into the world. start: a mission to begin at once (the shortcut from the mission log). */
  begin(start: string | null = null): void {
    this.comms.clear();
    if (!this.seen('intro')) this.comms.say(INTRO);
    else if (!this.seen(`arrive-${this.region}`)) this.comms.say(this.story.arrive);
    const b = start ? this.world.beacons.find((x) => x.id === start) : null;
    if (b) this.enter(b, true);
  }

  refresh(): void {
    refresh(this.world, this.host.progress);
  }

  /** Where the nose drifts in easy mode. */
  aim(from: Vector3): Vector3 | undefined {
    if (this.task) return taskAim(this.task, from, this.host.combat());
    const b = target(this.world, this.host.progress.done);
    return b && b.id !== this.inside && b.kind !== 'land' ? b.pos : undefined;
  }

  /** For the test pilot: the ring to fly through and the enemies to chase. */
  auto(from: Vector3) {
    if (this.task) return autoRoute(this.task, from, this.host.combat());
    const aim = this.aim(from) ?? from.clone().add(new Vector3(0, 0, -600));
    return { ring: { pos: aim, normal: aim.clone().sub(from).setY(0).normalize(), radius: 30, label: '' }, foes: null };
  }

  /** One physics step. prev: the position before it. drop: the crate key was pressed. */
  tick(prev: Vector3, s: FlightState, h: number, drop: boolean): void {
    if (this.task) {
      stepTask(this.task, s, prev, h, drop, this.host.combat());
      for (const ev of this.task.events) this.event(ev);
      this.task.events.length = 0;
      if (this.task?.done) this.complete();
    }
    if (s.onGround || s.crashed) return;
    const place = albumNear(this.world, s.pos);
    if (place) {
      place.have = true;
      this.host.progress.album.push(place.id);
      this.host.pay(albumReward());
      this.host.save();
      this.host.sfx('pickup');
      this.host.hud.toast(`נוסף לאלבום: ${place.name} (${albumReward()} קרדיטים)`, 2.6);
      this.comms.say([['radio', place.fact]]);
    }
    if (!this.host.freeFlight()) return;
    const card = cardTouched(this.world, s.pos);
    if (card) {
      this.card(card);
      return;
    }
    if (this.task) return;
    const b = entered(this.world, s.pos);
    if (!b) this.inside = null;
    else if (b.id !== this.inside) this.enter(b);
  }

  private brief(step: Step): Line[] {
    return STORY[step.id]?.brief ?? [];
  }

  /** Flying into a beacon. asked: the player chose this mission (the log), not merely flew through it. */
  private enter(b: Beacon, asked = false): void {
    this.inside = b.id;
    if (b.id === 'gate') {
      this.gate();
      return;
    }
    if (b.id === 'land') {
      this.host.land();
      return;
    }
    const step = b.step!;
    if (!b.open) return;
    if (step.lesson || step.game) {
      this.board(step);
      return;
    }
    if (step.optional && !asked && this.world.picked !== b.id) {
      this.offer(step);
      return;
    }
    this.start(step);
  }

  /** A side mission met on the way to somewhere else starts only if the player wants it. */
  private offer(step: Step): void {
    this.host.pause();
    showDialog({ who: this.brief(step)[0]?.[0], title: `משימת צד: ${step.name}`, lines: this.brief(step).map(([, text]) => text),
      choices: [{ label: 'להתחיל', primary: true, press: () => {
        this.close();
        this.start(step);
      } }, { label: 'לא עכשיו', press: () => this.close() }] });
  }

  private start(step: Step): void {
    this.world.picked = null;
    this.step = step;
    this.task = createTask(step.id, this.host.assist());
    this.host.setCombat(needsCombat(this.task) ? this.host.newCombat() : null);
    this.dropCombat = 0;
    this.comms.say(this.brief(step), true);
    // a battle that identifies by address: one line on how, on the radio
    const iff = this.host.combat()?.iff;
    if (iff) this.comms.say([['radio', iff.rule.intro]]);
    this.host.sfx('click');
    this.host.hud.toast(step.name, 2.2);
  }

  /** Lessons and mini-games cover the screen: they start from a card, and can wait. */
  private board(step: Step): void {
    this.host.pause();
    const [who, first] = this.brief(step)[0] ?? ['commander', ''];
    const lines = this.brief(step).map(([, text]) => text);
    const later = { label: 'אחר כך', press: () => this.close() };
    if (step.lesson) {
      showDialog({ who, title: step.name, lines, choices: [
        { label: 'לתדריך', primary: true, press: () => {
          closeDialog();
          this.host.lesson(step);
        } }, later] });
      return;
    }
    const best = this.host.progress.done[step.id] ?? 0;
    const game = step.game!;
    showDialog({ who, title: GAMES[game].name, lines: lines.length ? lines : [first], choices: [
      ...([1, 2, 3] as Level[]).map((level) => ({ label: `${LEVEL_NAME[level]}${best >= level ? ' ✓' : ''}`, small: prize(level, game),
        primary: level === Math.min(3, best + 1), press: () => {
          closeDialog();
          this.host.game(step, level);
        } })), later] });
  }

  private close(): void {
    closeDialog();
    this.host.resume();
  }

  private gate(): void {
    const p = this.host.progress;
    this.host.pause();
    if (!this.seen('gate')) this.comms.say(GATE_LINES);
    const open = regionsOpen(p.done, p.open);
    // a bonus region counts its missions (all of them are side missions)
    const count = (id: RegionId): [number, number] => {
      const steps = chapterOf(id).steps.filter((s) => isBonus(id) || !s.optional);
      return [steps.filter((s) => p.done[s.id]).length, steps.length];
    };
    showDialog({ who: 'radio', title: 'שער הניתוב', lines: ['לאן לשלוח את החבילה? בחרו אזור.'],
      body: regionButtons(this.region, open, count, (id) => (isBonus(id) ? bonusNeed(p.done, id) : '🔒'), (id) => {
        closeDialog();
        this.host.travel(id);
      }), choices: [{ label: 'להישאר כאן', primary: true, press: () => this.close() }] });
  }

  private card(card: World['cards'][number]): void {
    this.host.pause();
    this.host.sfx('pickup');
    askQuestion('קלף ידע!', `נמצא ${card.hint}. שאלה מהתדריך:`, card.question, (ok) => this.host.sfx(ok ? 'success' : 'warn'), (first) => {
      card.found = true;
      this.host.progress.cards.push(card.id);
      const credits = cardReward(first);
      this.host.pay(credits);
      this.host.save();
      this.close();
      this.host.hud.toast(`קלף ידע נאסף! קיבלתם ${credits} קרדיטים`, 2.4);
    });
  }

  private event(ev: TaskEvent): void {
    const hud = this.host.hud;
    const who = this.brief(this.step!)[0]?.[0] ?? 'radio';
    switch (ev.type) {
      case 'ring': this.host.sfx('ring'); hud.toast(ev.text, 1.3); break;
      case 'photo':
        this.host.sfx('click');
        this.flash = 1;
        hud.toast(`📷 ${ev.text}`, 1.6);
        break;
      case 'drop': this.host.sfx('bomb'); hud.toast(ev.text, 1.4); break;
      case 'hit': this.host.sfx('success'); hud.toast(ev.text, 2.2); break;
      case 'wave': this.host.sfx('warn'); hud.toast(ev.text, 2.6); break;
      case 'go': this.host.sfx('pickup'); hud.toast(ev.text, 2.2); break;
      case 'hold': this.host.sfx('warn'); hud.toast(ev.text, 3); this.comms.say([[who, 'התובלה מותקפת! עזרו לה!']]); break;
      case 'half': this.comms.say([[who, HALF[this.task!.type]]]); break;
      case 'done': break;
      default: this.host.sfx('warn'); hud.toast(ev.text, ev.type === 'caught' ? 3 : 2.4);
    }
  }

  /** The running mission is done: save it, pay, say the closing lines and point to what comes next. */
  private complete(): void {
    const t = this.task!, step = this.step!, p = this.host.progress;
    let extra = '';
    if (t.type === 'course' && t.timed && t.clock !== null) {
      const had = p.best[step.id];
      if (!had || t.clock < had) {
        p.best[step.id] = Math.round(t.clock * 10) / 10;
        if (had) extra = ` שיא אישי חדש: ${clockText(t.clock)}!`;
      }
      const medal: Medal = t.medal ?? 'bronze';
      const pay = medalReward(p.medals[step.id] ?? null, medal);
      if (pay) {
        p.medals[step.id] = medal;
        this.host.pay(pay);
        extra += ` מדליית ${{ gold: 'זהב', silver: 'כסף', bronze: 'ארד' }[medal]}`;
      }
    }
    // every disguise found and no shot at one of ours: paid once per battle
    const iff = this.host.combat()?.iff;
    if (iff && iff.found > 0 && iff.mistakes === 0 && !p.iff.includes(step.id)) {
      p.iff.push(step.id);
      this.host.pay(iffReward());
      extra += ` זיהוי מושלם: ${iffReward()} קרדיטים`;
    }
    const wasDone = chapterDone(p.done, this.region);
    const brought = this.host.finish(step, 1);
    this.host.sfx('success');
    this.host.hud.toast(`המשימה הושלמה!${brought}${extra}`, 4);
    this.task = null;
    this.step = null;
    this.dropCombat = 4;
    this.stepDone(step, wasDone);
  }

  /** After any step (also a lesson or a mini-game): the closing lines, and the next region or the ending. */
  stepDone(step: Step, wasDone: boolean): void {
    this.refresh();
    const story = STORY[step.id];
    if (story) this.comms.say(story.win);
    const p = this.host.progress;
    // every mission of a bonus region flown: said once
    if (isBonus(this.region) && chapterOf(this.region).steps.every((x) => p.done[x.id]) && !this.seen(`bonus-${this.region}`)) {
      this.comms.say([['commander', `כל משימות הבונוס ב${chapterOf(this.region).name} הושלמו. כל הכבוד!`]]);
    }
    if (wasDone || !chapterDone(p.done, this.region)) return;
    const i = CHAPTERS.findIndex((c) => c.id === this.region), next = CHAPTERS[i + 1];
    if (next) {
      this.comms.say(HANDOVER.map(([who, text]) => [who, text.replace('{here}', CHAPTERS[i]!.name).replace('{next}', next.name)]));
      this.world.picked = 'gate';
    } else if (!this.seen('ending')) {
      // the ending, once, after the last battle
      this.host.pause();
      showDialog({ who: 'commander', title: 'ניצחתם את הנחיל!', lines: [
        ...ENDING.map(([who, text]) => (who === 'static' ? `סטטיק: ${text}` : text)), `צברתם ${p.credits} קרדיטים.`],
      choices: [{ label: 'להמשיך לטוס', primary: true, press: () => this.close() }] });
    }
  }

  crashed(): void {
    if (this.task) taskCrashed(this.task);
  }

  /** The running mission flies the plane for a while (the carrier in easy mode, or for the test pilot: player null). */
  pilot(s: FlightState, p: PlaneParams, player: Controls | null): Controls | null {
    return this.task ? taskPilot(this.task, s, p, player) : null;
  }

  /** Where the plane comes back after a crash, when the running mission has its own place for it. */
  restart(): [Vector3, Vector3] | null {
    return this.task ? taskRestart(this.task) : null;
  }

  /** Give up the running mission (from the map). Nothing done is lost; it can be started again. */
  leave(): void {
    if (!this.task) return;
    this.task = null;
    this.step = null;
    this.host.setCombat(null);
    this.comms.say([['radio', 'המשימה תחכה לכם. אפשר לחזור אליה מתי שרוצים.']], true);
  }

  openMap(s: FlightState): void {
    const p = this.host.progress;
    this.host.pause();
    const needs = (b: Beacon) => {
      if (!b.step) return 'נפתח בסיום האזור';
      const before = STEPS.slice(0, b.index).find((x) => !x.optional && !p.done[x.id]);
      return before ? `נפתח אחרי: ${before.name}` : '';
    };
    this.map.show({ world: this.world, ground: this.host.hud.groundImage, x: s.pos.x, z: s.pos.z, heading: angles(s.quat).heading,
      picked: target(this.world, p.done)?.id ?? null, running: this.step?.name ?? null, credits: p.credits,
      title: `${chapterOf(this.region).name} · ${this.story.title}`, needs },
    (id) => {
      if (id === 'land') this.host.land();
      else this.world.picked = id;
      this.inside = null;
      this.host.resume();
    }, () => {
      this.leave();
      this.host.resume();
    }, () => this.host.resume());
  }

  get mapOpen(): boolean {
    return this.map.open;
  }

  /** Every frame: the world's marks, the line under the title, the arrow, labels and the radio. */
  frame(dt: number, camera: PerspectiveCamera, s: FlightState, time: number, flying: boolean): void {
    const p = this.host.progress, hud = this.host.hud, combat = this.host.combat();
    if (this.dropCombat > 0 && (this.dropCombat -= dt) <= 0 && !this.task) this.host.setCombat(null);
    const goal = this.task ? null : target(this.world, p.done);
    this.view.update(this.world, goal?.id ?? null, this.task, time, dt, flying);
    const chapter = chapterOf(this.region);
    const mapKey = this.host.touch ? '"מפה"' : 'M';
    if (this.task && this.step) {
      hud.heading(this.step.name, taskText(this.task, this.host.touch, combat));
      hud.goal = { pos: taskMarker(this.task, s.pos, combat), label: '' };
    } else if (goal) {
      const what = goal.kind === 'side' ? (isBonus(this.region) ? 'משימת בונוס' : 'משימת צד') : goal.kind === 'gate' ? 'לאזור הבא'
        : 'המשימה הבאה';
      // a phone has room for a few words only
      hud.heading(`${chapter.name} · ${this.story.title}`, this.host.touch ? `${what}: ${goal.name}`
        : `${what}: ${goal.name}. טוסו לתוך הקרן (${mapKey} למפה)`);
      hud.goal = { pos: goal.pos, label: goal.name };
    } else {
      hud.heading(`${chapter.name} · ${this.story.title}`, `טיסה חופשית. ${mapKey} למפה ולמשימות צד`);
      hud.goal = { pos: null, label: '' };
    }
    this.labels(camera, s);
    // the round map: open missions, and the goal of the running one
    const colour = { story: '#ffc83d', side: '#b778ff', gate: '#45d2ff', land: '#6ee7a0' };
    const marker = this.task ? taskMarker(this.task, s.pos, combat) : null;
    hud.marks = this.task ? (marker ? [{ x: marker.x, z: marker.z, color: '#ffffff', big: true }] : [])
      : this.world.beacons.filter((b) => b.open && b.kind !== 'land' && (!b.done || b.id === goal?.id))
        .map((b) => ({ x: b.pos.x, z: b.pos.z, color: colour[b.kind], big: b.id === goal?.id }));
    const drop = this.task?.type === 'drop' && !s.onGround;
    const mark = $('dropmark');
    if (drop && this.task!.type === 'drop' && this.task!.targets.some((x) => !x.hit && x.pos.distanceTo(s.pos) < 2200)) {
      hud.pin(mark, bombImpact(s), camera);
      mark.classList.toggle('ready', dropReady(this.task!, bombImpact(s)));
    } else mark.hidden = true;
    this.flash = Math.max(0, this.flash - dt * 3);
    $('flash').style.opacity = String(this.flash * 0.8);
    this.comms.update(dt, flying);
  }

  /** The key to press now, when the mission needs one. */
  hint(s: FlightState): [string, string] | null {
    if (this.task?.type === 'drop' && dropReady(this.task, bombImpact(s))) return ['B', 'שחררו ארגז'];
    return null;
  }

  /** The crate button replaces the weapons on a touch screen during a drop. */
  get dropping(): boolean {
    return this.task?.type === 'drop';
  }

  /** Names over the nearest beacons, and the shield over the transport plane. */
  private labels(camera: PerspectiveCamera, s: FlightState): void {
    const hud = this.host.hud;
    const items: [Vector3, string, string][] = [];
    const cargo = this.view.cargoAt(this.task);
    if (cargo && this.task?.type === 'escort') items.push([cargo, `תובלה · ${Math.round(this.task.shield)}%`, 'cargo']);
    if (!this.task) {
      // the goal itself already carries its name on the marker
      const goal = target(this.world, this.host.progress.done)?.id;
      const near = this.world.beacons.filter((b) => b.open && b.kind !== 'land' && b.id !== goal && (!b.done || b.id === this.world.picked))
        .map((b) => ({ b, d: b.pos.distanceTo(s.pos) })).filter((x) => x.d < 4500 && x.d > 150)
        .sort((a, b) => a.d - b.d).slice(0, 4);
      for (const { b } of near) items.push([b.pos.clone().setY(b.pos.y + 60), b.name, b.kind]);
    }
    const placed: [number, number][] = [];
    this.tags.forEach((tag, i) => {
      const item = items[i];
      if (!item) {
        tag.hidden = true;
        return;
      }
      if (tag.textContent !== item[1]) tag.textContent = item[1];
      tag.className = item[2];
      // keep the labels in the middle of the view, clear of the instruments and buttons, and off each other
      if (hud.pin(tag, item[0], camera)) {
        const m = /translate\(([-\d.]+)px, ([-\d.]+)px\)/.exec(tag.style.transform);
        const x = Number(m?.[1]), y = Number(m?.[2]);
        const crowded = placed.some(([px, py]) => Math.abs(px - x) < 130 && Math.abs(py - y) < 26);
        const r = tag.getBoundingClientRect(), keep = $('buttons').getBoundingClientRect();
        const under = r.right > keep.left - 4 && r.top < keep.bottom + 4;
        tag.hidden = crowded || under || r.left < 4 || r.right > innerWidth - 4 || x < innerWidth * 0.14 || x > innerWidth * 0.86 || y < innerHeight * 0.2 || y > innerHeight * 0.62;
        if (!tag.hidden) placed.push([x, y]);
      }
    });
  }

  /** For the browser checks (window.__fs). */
  state() {
    const t = this.task;
    return { task: this.step?.id ?? null, type: t?.type ?? null, done: t ? t.done : null,
      picked: target(this.world, this.host.progress.done)?.id ?? null, inside: this.inside,
      cards: this.world.cards.filter((c) => c.found).length, album: this.world.album.filter((a) => a.have).length,
      shield: t?.type === 'escort' ? Math.round(t.shield) : null, cargo: t?.type === 'escort' ? t.cargo.pos.toArray().map(Math.round) : null };
  }

  /** Can this step be started from here (the mission log in the menu)? */
  static startable(step: Step, p: Progress): boolean {
    return unlocked(p.done, p.open, STEPS.indexOf(step));
  }
}
