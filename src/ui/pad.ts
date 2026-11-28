/** A gamepad may lie on the desk with a stick pushed or broken. Nothing it says counts until the player presses a
 *  button on it, and an axis or trigger counts only after it has been seen at rest. Pure, so it can be tested. */
export interface PadLike {
  id: string;
  mapping: string;
  axes: readonly number[];
  buttons: readonly { pressed: boolean; value: number }[];
}

export interface PadState { roll: number; pitch: number; yaw: number; throttleUp: number; throttleDown: number;
  held: boolean[] }

const DEAD = 0.18;
const STICK_CLICKS = [10, 11];

export class PadGuard {
  active = false;
  private id = '';
  private released: boolean[] = [];
  private centred: boolean[] = [];
  private triggers = [false, false];

  /** null: ignore the pad. */
  read(pad: PadLike | null | undefined): PadState | null {
    if (!pad || pad.mapping !== 'standard') return null;
    if (pad.id !== this.id) {
      this.id = pad.id;
      this.active = false;
      this.released = [];
      this.centred = [];
      this.triggers = [false, false];
    }
    const held = pad.buttons.map((b, i) => {
      if (!b.pressed) this.released[i] = true;
      return b.pressed && !!this.released[i];
    });
    if (held.some((h, i) => h && !STICK_CLICKS.includes(i))) this.active = true;
    const axis = (i: number) => {
      const v = pad.axes[i] ?? 0;
      if (Math.abs(v) < DEAD) {
        this.centred[i] = true;
        return 0;
      }
      return this.centred[i] ? v : 0;
    };
    const trigger = (k: 0 | 1, i: number) => {
      const v = pad.buttons[i]?.value ?? 0;
      if (v < 0.1) this.triggers[k] = true;
      return this.triggers[k] ? v : 0;
    };
    const state = { roll: axis(0), pitch: -axis(1), yaw: axis(2), throttleUp: trigger(0, 7), throttleDown: trigger(1, 6),
      held };
    return this.active ? state : null;
  }
}
