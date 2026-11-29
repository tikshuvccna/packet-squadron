/** DOM instruments, objective marker and round map. */
import { PerspectiveCamera, Vector3 } from 'three';
import { alive, bombImpact, ENEMIES, lead, looksFriendly, type Combat } from '../sim/combat';
import { maskText, octets } from '../sim/iff';
import { angles, forward, type FlightState } from '../sim/flight';
import { APPROACH, type Mission } from '../sim/mission';
import { BASE_H, groundAt, HALF, heightAt, region, RUNWAY } from '../sim/terrain';

export const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

const WARNINGS: Record<string, string> = {
  stall: 'לאט מדי! הוסיפו מצערת', 'pull-up': 'הר לפניכם! המטוס מתרומם', gear: 'פתחו גלגלים (G)',
  edge: 'קצה המפה, חוזרים פנימה',
};

export class Hud {
  private map = $<HTMLCanvasElement>('map').getContext('2d')!;
  private ground = paintMap();
  /** The open world says what the marker points at (null: nothing); undefined leaves it to the mission. */
  goal: { pos: Vector3 | null; label: string } | undefined;

  /** Points the open world draws on the round map (missions, the gate, the running mission's goal). */
  marks: { x: number; z: number; color: string; big?: boolean }[] = [];
  /** Half the width of the round map in metres (the radar upgrade widens it). */
  range = 3600;
  touch = false;

  get groundImage(): HTMLCanvasElement {
    return this.ground;
  }
  private cache: Record<string, string> = {};
  private toastTimer = 0;

  private text(id: string, value: string): void {
    if (this.cache[id] !== value) {
      this.cache[id] = value;
      $(id).textContent = value;
    }
  }

  toast(message: string, seconds = 2.4): void {
    this.text('toast', message);
    $('toast').classList.add('show');
    this.toastTimer = seconds;
  }

  heading(title: string, text: string): void {
    this.text('obj-title', title);
    this.text('obj-text', text);
  }

  objective(m: Mission, touch: boolean, combat: Combat | null = null, easy = false): void {
    const k = (keys: string, fingers: string) => (touch ? fingers : keys);
    const ring = m.rings[m.next];
    const wave = m.waves[m.wave - 1];
    const text = {
      throttle: k('הגדילו את המצערת עד הסוף (W)', 'הרימו את ידית המצערת עד הסוף'),
      takeoff: k('כשהמהירות מעל 140 קמ״ש, משכו למעלה (חץ למעלה)', 'מעל 140 קמ״ש, דחפו את הג׳ויסטיק למעלה'),
      gear: k('באוויר! קפלו את הגלגלים (G)', 'באוויר! לחצו "גלגלים"'),
      rings: `טבעת ${m.next + 1} מתוך ${m.rings.length}: ${ring?.label ?? ''}`,
      combat: wave && combat ? `${wave.title} (נשארו ${alive(combat).length}). ${wave.hint}` : 'מטרות בדרך…',
      return: 'חזרו לבסיס, פתחו גלגלים, האטו לכ-180 קמ״ש ונחתו',
      rollout: k('בלמו עד לעצירה (רווח)', 'הורידו מצערת ולחצו על הבלם'),
      free: '',
      done: `${m.kind === 'school' && region.id === 'israel' ? 'הוסמכתם' : 'המשימה הושלמה'}! זמן: ${Math.floor(m.time / 60)}:${String(Math.floor(m.time % 60)).padStart(2, '0')}. טוסו חופשי`,
    }[m.stage];
    const simple: Partial<Record<Mission['stage'], string>> = {
      throttle: 'ההמראה אוטומטית. תיכף אתם טסים', takeoff: 'ההמראה אוטומטית. תיכף אתם טסים',
      gear: 'עולים לגובה…', return: 'חוזרים לבסיס ונוחתים אוטומטית', rollout: 'נוחתים…' };
    this.text('obj-text', (easy && simple[m.stage]) || text);
    this.text('obj-title', m.kind === 'free' ? (m.stage === 'return' || m.stage === 'rollout' || m.stage === 'done' ? 'נחיתה בבסיס' : 'המראה') : m.stage === 'done' ? 'טיסה חופשית' : m.kind === 'strike' ? 'משימת קרב: מתקפה ראשונה' : m.kind === 'sea' ? 'קרב בים' : m.kind === 'raid' ? `קרב: ${region.name}` : region.id === 'israel' ? 'טיסת הסמכה' : `סיור אווירי: ${region.name}`);
  }

  private target(s: FlightState, m: Mission, combat: Combat | null): Vector3 | null {
    if (m.stage === 'combat' && combat) {
      return alive(combat).sort((a, b) => s.pos.distanceToSquared(a.pos) - s.pos.distanceToSquared(b.pos))[0]?.pos ?? null;
    }
    if (m.stage === 'rings') return m.rings[m.next]?.pos ?? null;
    if (m.stage !== 'return') return null;
    const lined = Math.abs(s.pos.x) < 350 && s.pos.z > 300 && s.pos.z < 3600;
    return lined ? new Vector3(0, BASE_H + 2, 550) : APPROACH;
  }

  update(s: FlightState, m: Mission, camera: PerspectiveCamera, gearDown: boolean, throttle: number,
    gearHeight: number, dt: number, combat: Combat | null = null): void {
    this.text('speed', String(Math.round(s.speed * 3.6)));
    this.text('alt', String(Math.max(0, Math.round(s.pos.y - gearHeight - Math.max(0, groundAt(s.pos.x, s.pos.z))))));
    this.text('thr', `${Math.round(throttle * 100)}%`);
    $('thr-bar').style.width = `${s.throttle * 100}%`;
    $('lever-fill').style.height = `${throttle * 100}%`;
    this.text('gear', gearDown || s.onGround ? 'למטה' : 'מקופלים');
    const flares = combat && combat.flares > 0 ? (this.touch ? ' או "נורים"' : ' או Q לנורים') : '';
    this.text('warning', combat?.incoming ? `טיל רודף אחריכם! פנו חזק${flares}` : WARNINGS[s.warning] ?? '');
    if (this.toastTimer > 0 && (this.toastTimer -= dt) <= 0) $('toast').classList.remove('show');
    this.marker(s, this.goal ? this.goal.pos : this.target(s, m, combat), camera, this.goal?.label ?? '');
    this.drawMap(s, m, combat);
    this.combat(s, camera, combat);
    this.declutter();
  }

  /** The lock box already tells its target's distance: when the goal marker sits on the same spot, its words step aside. */
  private declutter(): void {
    const at = (el: HTMLElement) => {
      const m = /translate\(([-\d.]+)px, ([-\d.]+)px\)/.exec(el.style.transform);
      return m ? [Number(m[1]), Number(m[2])] : null;
    };
    const lock = $('lock'), mark = $('marker');
    const a = !lock.hidden && !$('combat').hidden ? at(lock) : null, b = !mark.hidden ? at(mark) : null;
    mark.classList.toggle('quiet', !!a && !!b && Math.abs(a[0]! - b[0]!) < 110 && Math.abs(a[1]! - b[1]!) < 80);
  }

  /** Place an element on a world point; false (and hidden) when it is behind or off the screen. */
  pin(el: HTMLElement, at: Vector3, camera: PerspectiveCamera): boolean {
    const view = at.clone().applyMatrix4(camera.matrixWorldInverse), ndc = at.clone().project(camera);
    const on = view.z < 0 && Math.abs(ndc.x) < 1 && Math.abs(ndc.y) < 1;
    el.hidden = !on;
    if (on) el.style.transform = `translate(${((ndc.x + 1) / 2) * innerWidth}px, ${((1 - ndc.y) / 2) * innerHeight}px)`;
    return on;
  }

  private foes: HTMLElement[] = [];

  private combat(s: FlightState, camera: PerspectiveCamera, c: Combat | null): void {
    $('combat').hidden = !c;
    if (!c) return;
    this.text('hp', String(Math.ceil(c.hp)));
    $('hp-bar').style.width = `${(100 * c.hp) / c.full.hp}%`;
    $('hp-bar').classList.toggle('low', c.hp < c.full.hp * 0.35);
    this.text('ammo-gun', String(c.gun));
    this.text('ammo-msl', String(c.missiles));
    this.text('ammo-bomb', String(c.bombs));
    $('st-rkt').hidden = !c.arms.rockets;
    $('st-flr').hidden = !c.arms.flares;
    this.text('ammo-rkt', String(c.rockets));
    this.text('ammo-flr', String(c.flares));
    const flying = !s.onGround && !s.crashed;
    if (flying) this.pin($('sight'), s.pos.clone().addScaledVector(forward(s.quat), 450), camera);
    else $('sight').hidden = true;
    // everything still flying, the squadron's relays too: they are drawn like the drones dressed as them
    const living = c.enemies.filter((e) => !e.dead);
    const target = living.find((e) => e.id === c.target);
    $('iff').hidden = !c.iff;
    if (c.iff) this.text('iff-net', maskText(c.iff.rule));
    if (target && flying && this.pin($('lock'), target.pos, camera)) {
      $('lock').classList.toggle('locked', c.lock >= 1 && !looksFriendly(target));
      $('lock').classList.toggle('ally', looksFriendly(target));
      $('lock').querySelector('span')!.textContent =
        `${looksFriendly(target) ? 'רחפן ממסר' : ENEMIES[target.kind].name} ${Math.round(s.pos.distanceTo(target.pos))}`;
      this.address(c.iff && target.ip ? target.ip : '', c);
      // where to shoot so the bullets meet it
      if (s.pos.distanceTo(target.pos) < 900) this.pin($('lead'), lead(s.pos, target.pos, target.vel, 850), camera);
      else $('lead').hidden = true;
    } else $('lock').hidden = $('lead').hidden = true;
    while (this.foes.length < living.length) {
      const el = document.createElement('i');
      $('foes').appendChild(el);
      this.foes.push(el);
    }
    this.foes.forEach((el, i) => {
      const e = living[i];
      if (!e || (e.id === c.target && flying) || s.pos.distanceTo(e.pos) > 4500) el.hidden = true;
      else {
        this.pin(el, e.pos, camera);
        el.classList.toggle('ally', looksFriendly(e));
      }
    });
    const ground = living.some((e) => !ENEMIES[e.kind].air && s.pos.distanceTo(e.pos) < 1600);
    if (ground && flying && c.bombs > 0) this.pin($('bombmark'), bombImpact(s), camera);
    else $('bombmark').hidden = true;
  }

  private shownIp = '';

  /** The locked target's address under its box; the first chapters mark the network part (and colour each octet). */
  private address(ip: string, c: Combat): void {
    const key = ip + (c.iff?.rule.network ?? '');
    if (key === this.shownIp) return;
    this.shownIp = key;
    const em = $('lock').querySelector('em')!;
    em.hidden = !ip;
    if (!ip || !c.iff) return;
    em.innerHTML = octets(c.iff.rule, ip).map((o) =>
      `<i class="${o.net ? 'net' : ''} ${o.same === true ? 'same' : o.same === false ? 'diff' : ''}">${o.text}</i>`).join('.');
  }

  private marker(s: FlightState, target: Vector3 | null, camera: PerspectiveCamera, label = ''): void {
    const el = $('marker');
    el.hidden = !target;
    if (!target) return;
    const view = target.clone().applyMatrix4(camera.matrixWorldInverse);
    const ndc = target.clone().project(camera);
    let x = ndc.x, y = ndc.y;
    const behind = view.z > 0;
    const off = behind || Math.abs(x) > 0.86 || Math.abs(y) > 0.7;
    if (off) {
      const a = Math.atan2(view.y, view.x);
      x = Math.cos(a) * 0.82;
      y = Math.sin(a) * 0.62;
    }
    el.classList.toggle('off', off);
    // off the screen the mark becomes an arrow that points the way
    el.querySelector('i')!.style.transform = off ? `rotate(${90 - (Math.atan2(y, x) * 180) / Math.PI}deg)` : '';
    const name = el.querySelector('em')!;
    if (name.textContent !== label) name.textContent = label;
    el.style.transform = `translate(${((x + 1) / 2) * innerWidth}px, ${((1 - y) / 2) * innerHeight}px)`;
    const d = s.pos.distanceTo(target);
    el.querySelector('span')!.textContent = d > 950 ? `${(d / 1000).toFixed(1)} km` : `${Math.round(d)} m`;
  }

  /** North-up round map centred on the plane. */
  private drawMap(s: FlightState, m: Mission, combat: Combat | null): void {
    const g = this.map, size = 180, range = this.range, scale = size / (range * 2);
    const px = (x: number) => (x - s.pos.x) * scale + size / 2, pz = (z: number) => (z - s.pos.z) * scale + size / 2;
    g.fillStyle = '#17455f';
    g.fillRect(0, 0, size, size);
    const world = this.ground.width / (HALF * 2);
    g.drawImage(this.ground, (s.pos.x - range + HALF) * world, (s.pos.z - range + HALF) * world, range * 2 * world,
      range * 2 * world, 0, 0, size, size);
    g.fillStyle = '#222';
    g.fillRect(px(-RUNWAY.halfWidth) - 1, pz(-RUNWAY.halfLength), 4, RUNWAY.halfLength * 2 * scale);
    if (m.stage === 'rings') {
      m.rings.forEach((r, i) => {
        if (i < m.next) return;
        g.fillStyle = i === m.next ? '#ffb83d' : '#45d2ff';
        g.beginPath();
        const x = Math.min(size - 8, Math.max(8, px(r.pos.x))), y = Math.min(size - 8, Math.max(8, pz(r.pos.z)));
        g.arc(i === m.next ? x : px(r.pos.x), i === m.next ? y : pz(r.pos.z), i === m.next ? 7 : 4, 0, 7);
        g.fill();
      });
    }
    for (const mark of this.marks) {
      g.fillStyle = mark.color;
      g.strokeStyle = '#0b1a2b';
      g.lineWidth = 2;
      const r = mark.big ? 7 : 5, edge = size / 2 - r - 3;
      // a goal beyond the edge sits on the rim, in its direction
      let x = px(mark.x) - size / 2, y = pz(mark.z) - size / 2;
      const d = Math.hypot(x, y);
      if (d > edge) {
        x *= edge / d;
        y *= edge / d;
      }
      g.beginPath();
      g.arc(x + size / 2, y + size / 2, r, 0, 7);
      g.fill();
      g.stroke();
    }
    for (const e of combat ? combat.enemies.filter((x) => !x.dead) : []) {
      g.fillStyle = looksFriendly(e) ? '#7fe6ff' : '#ff4d5e';
      const x = Math.min(size - 20, Math.max(20, px(e.pos.x))), y = Math.min(size - 20, Math.max(20, pz(e.pos.z)));
      g.fillRect(x - 3, y - 3, 7, 7);
    }
    g.save();
    g.translate(size / 2, size / 2);
    g.rotate(-angles(s.quat).heading);
    g.fillStyle = '#fff';
    g.strokeStyle = '#000';
    g.beginPath();
    g.moveTo(0, -11);
    g.lineTo(8, 8);
    g.lineTo(0, 4);
    g.lineTo(-8, 8);
    g.closePath();
    g.stroke();
    g.fill();
    g.restore();
  }
}

function paintMap(): HTMLCanvasElement {
  const n = 320, c = document.createElement('canvas');
  c.width = c.height = n;
  const g = c.getContext('2d')!, img = g.createImageData(n, n);
  for (let j = 0; j < n; j++) {
    for (let i = 0; i < n; i++) {
      const x = (i / n) * HALF * 2 - HALF, z = (j / n) * HALF * 2 - HALF, h = heightAt(x, z);
      const shade = Math.max(0.65, Math.min(1.25, 1 + (h - heightAt(x + 90, z + 90)) / 140));
      const abroad = region.river?.(x, z);
      const green = region.id === 'egypt' ? abroad! < 600 : region.id === 'israel' ? x < 500 : region.id === 'dubai' ? false
        : !(region.id === 'usa' && x > 2100);
      const snow = (region.id === 'france' && h > 330) || (region.id === 'japan' && h > 520);
      const base = h < 0 ? [35, 95, 130] : snow ? [232, 236, 242] : green ? [100, 128, 66] : [190, 155, 105];
      const k = h < 0 ? 1 : shade;
      img.data.set([base[0]! * k, base[1]! * k, base[2]! * k, 255], (j * n + i) * 4);
    }
  }
  g.putImageData(img, 0, 0);
  return c;
}
