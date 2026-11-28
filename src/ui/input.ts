/** Keyboard (by physical key, so a Hebrew layout works), touch stick and gamepad. */
import type { Controls } from '../sim/flight';
import { PadGuard, type PadState } from './pad';

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));

export type Command = 'camera' | 'restart' | 'pause' | 'mute' | 'keys' | 'map';

export class Input {
  throttle = 0;
  gearDown = true;
  invert = false;
  enabled = false;            // off in menus and lessons, so keys keep their normal meaning there
  lookBack = false;
  brakeTouch = false;
  touch = { fire: false, missile: false, bomb: false, rocket: false, flare: false };
  private edge = { missile: false, bomb: false, rocket: false, flare: false };
  stick = { x: 0, y: 0 };
  onCommand: (c: Command) => void = () => {};
  private keys = new Set<string>();
  private axes = { pitch: 0, roll: 0, yaw: 0 };
  private padHeld: boolean[] = [];
  private guard = new PadGuard();
  onPad: () => void = () => {};

  /** The first usable gamepad, once the player has really picked it up. */
  private pad(): PadState | null {
    const was = this.guard.active;
    const state = this.guard.read(navigator.getGamepads?.().find((g) => g?.connected));
    if (!was && this.guard.active) this.onPad();
    return state;
  }

  pressed(code: string): boolean {
    return this.keys.has(code);
  }

  constructor() {
    addEventListener('keydown', (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey || !this.enabled) return;
      if (/^(Arrow|Space|Enter)/.test(e.code)) e.preventDefault();
      if (e.repeat) return;
      this.keys.add(e.code);
      if (e.code === 'KeyE' || e.code === 'Enter') this.edge.missile = true;
      if (e.code === 'KeyB') this.edge.bomb = true;
      if (e.code === 'KeyX') this.edge.rocket = true;
      if (e.code === 'KeyQ') this.edge.flare = true;
      if (e.code === 'KeyG') this.gearDown = !this.gearDown;
      if (e.code === 'KeyC') this.onCommand('camera');
      if (e.code === 'KeyR') this.onCommand('restart');
      if (e.code === 'Escape' || e.code === 'KeyP') this.onCommand('pause');
      if (e.code === 'KeyM') this.onCommand('map');
      if (e.code === 'KeyN') this.onCommand('mute');
      if (e.code === 'KeyH') this.onCommand('keys');
    });
    addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => this.keys.clear());
  }

  reset(): void {
    this.throttle = 0;
    this.gearDown = true;
    this.axes = { pitch: 0, roll: 0, yaw: 0 };
    this.stick = { x: 0, y: 0 };
    this.keys.clear();
    this.edge = { missile: false, bomb: false, rocket: false, flare: false };
    this.touch = { fire: false, missile: false, bomb: false, rocket: false, flare: false };
  }

  /** Gun is held; a missile, a bomb, a pair of rockets or the flares leave once per press. */
  weapons(): { fire: boolean; missile: boolean; bomb: boolean; rocket: boolean; flare: boolean } {
    const pad = this.pad();
    const held = (i: number) => !!pad?.held[i];
    const out = {
      fire: this.down('Space', 'KeyF') || this.touch.fire || held(5),
      missile: this.edge.missile || this.touch.missile || held(4),
      bomb: this.edge.bomb || this.touch.bomb || held(2),
      rocket: this.edge.rocket || this.touch.rocket || held(13),
      flare: this.edge.flare || this.touch.flare || held(12),
    };
    this.edge = { missile: false, bomb: false, rocket: false, flare: false };
    this.touch.missile = this.touch.bomb = this.touch.rocket = this.touch.flare = false;
    return out;
  }

  private down(...codes: string[]): boolean {
    return codes.some((c) => this.keys.has(c));
  }

  read(dt: number): Controls {
    const axis = (pos: boolean, neg: boolean, value: number) => {
      const target = (pos ? 1 : 0) - (neg ? 1 : 0);
      const rate = target === 0 ? 7 : 4.5;
      return value + clamp(target - value, -rate * dt, rate * dt);
    };
    const a = this.axes;
    a.pitch = axis(this.down('ArrowUp'), this.down('ArrowDown'), a.pitch);
    a.roll = axis(this.down('ArrowRight'), this.down('ArrowLeft'), a.roll);
    a.yaw = axis(this.down('KeyD'), this.down('KeyA'), a.yaw);
    if (this.down('KeyW', 'ShiftLeft', 'ShiftRight')) this.throttle = clamp(this.throttle + dt * 0.7, 0, 1);
    if (this.down('KeyS')) this.throttle = clamp(this.throttle - dt * 0.7, 0, 1);
    this.lookBack = this.down('KeyV');
    let pitch = a.pitch + this.stick.y, roll = a.roll + this.stick.x, yaw = a.yaw;
    let brake = this.down('Space') || this.brakeTouch;

    const pad = this.pad();
    if (pad) {
      roll += pad.roll;
      pitch += pad.pitch;
      yaw += pad.yaw;
      this.throttle = clamp(this.throttle + (pad.throttleUp - pad.throttleDown) * dt * 0.8, 0, 1);
      brake ||= !!pad.held[1];
      const once = (button: number, f: () => void) => {
        const now = !!pad.held[button];
        if (now && !this.padHeld[button]) f();
        this.padHeld[button] = now;
      };
      once(0, () => (this.gearDown = !this.gearDown));
      once(3, () => this.onCommand('camera'));
      once(9, () => this.onCommand('pause'));
    }
    if (this.invert) pitch = -pitch;
    return {
      pitch: clamp(pitch, -1, 1), roll: clamp(roll, -1, 1), yaw: clamp(yaw, -1, 1), throttle: this.throttle, brake,
      gearDown: this.gearDown,
    };
  }

  /** Virtual stick and throttle lever. */
  bindTouch(stick: HTMLElement, knob: HTMLElement, lever: HTMLElement): void {
    let sid: number | null = null;
    const move = (e: PointerEvent) => {
      const r = stick.getBoundingClientRect(), radius = r.width / 2;
      let x = (e.clientX - r.left - radius) / (radius * 0.75), y = (e.clientY - r.top - radius) / (radius * 0.75);
      const len = Math.hypot(x, y);
      if (len > 1) {
        x /= len;
        y /= len;
      }
      this.stick = { x, y: -y };
      knob.style.transform = `translate(${x * radius * 0.55}px, ${y * radius * 0.55}px)`;
    };
    stick.addEventListener('pointerdown', (e) => {
      sid = e.pointerId;
      stick.setPointerCapture(sid);
      move(e);
    });
    stick.addEventListener('pointermove', (e) => e.pointerId === sid && move(e));
    const end = (e: PointerEvent) => {
      if (e.pointerId !== sid) return;
      sid = null;
      this.stick = { x: 0, y: 0 };
      knob.style.transform = '';
    };
    stick.addEventListener('pointerup', end);
    stick.addEventListener('pointercancel', end);
    const set = (e: PointerEvent) => {
      const r = lever.getBoundingClientRect();
      this.throttle = clamp(1 - (e.clientY - r.top - 12) / (r.height - 24), 0, 1);
    };
    lever.addEventListener('pointerdown', (e) => {
      lever.setPointerCapture(e.pointerId);
      set(e);
    });
    lever.addEventListener('pointermove', (e) => lever.hasPointerCapture(e.pointerId) && set(e));
  }
}
