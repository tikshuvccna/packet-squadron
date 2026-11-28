import { describe, expect, it } from 'vitest';
import { PadGuard, type PadLike } from './pad';

const pad = (axes: number[], down: number[] = []): PadLike => ({
  id: 'test pad', mapping: 'standard', axes,
  buttons: Array.from({ length: 17 }, (_, i) => ({ pressed: down.includes(i), value: down.includes(i) ? 1 : 0 })),
});

describe('gamepad guard', () => {
  it('ignores a pad nobody touches, even with a stuck stick that is also clicked in', () => {
    const g = new PadGuard();
    for (let i = 0; i < 100; i++) expect(g.read(pad([0, 0, 0.66, 0], [11]))).toBeNull();
  });
  it('after a button press uses the good stick and still ignores the stuck one', () => {
    const g = new PadGuard();
    g.read(pad([0, 0, 0.66, 0], [11]));
    g.read(pad([0, 0, 0.66, 0], [11, 0]));
    const s = g.read(pad([0.9, -0.5, 0.66, 0], [11]))!;
    expect(s.roll).toBeCloseTo(0.9);
    expect(s.pitch).toBeCloseTo(0.5);
    expect(s.yaw).toBe(0);
    expect(s.held[11]).toBe(false);
  });
  it('ignores unknown layouts', () => {
    expect(new PadGuard().read({ ...pad([0, 0, 0, 0], [0]), mapping: '' })).toBeNull();
  });
});
