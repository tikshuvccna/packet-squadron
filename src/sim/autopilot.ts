/** Flies both missions. Used by tests and by ?auto. */
import { Vector3 } from 'three';
import { angles, forward, type Controls, type FlightState, type PlaneParams } from './flight';
import { alive, bombImpact, ENEMIES, lead, type Combat, type Enemy, type Weapons } from './combat';
import type { Mission } from './mission';
import { BASE_H, heightAt } from './terrain';

const GATE = new Vector3(0, 250, 4700);
const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

export interface Pilot { phase: 'route' | 'approach' | 'final'; away: number }
export const newPilot = (): Pilot => ({ phase: 'route', away: 0 });

/** Drones first (they come to us), then the ground sites. */
function quarry(s: FlightState, c: Combat): Enemy | undefined {
  const score = (e: Enemy) => s.pos.distanceTo(e.pos) + (ENEMIES[e.kind].air ? 0 : 5000);
  return alive(c).sort((x, y) => score(x) - score(y))[0];
}

export function autoWeapons(s: FlightState, c: Combat): Weapons {
  const out = { fire: false, missile: false, bomb: false };
  const e = quarry(s, c);
  if (!e || s.onGround) return out;
  const f = forward(s.quat);
  const to = lead(s.pos, e.pos, e.vel, 850).sub(s.pos), d = to.length();
  out.fire = d < 850 && f.angleTo(to) < 0.07;
  const locked = c.enemies.find((x) => x.id === c.target);
  // the test pilot reads addresses perfectly: never a missile at one of ours
  out.missile = c.lock >= 1 && !!locked && !locked.friend && d < 1500 && !c.shots.some((x) => x.kind === 'missile');
  if (!ENEMIES[e.kind].air && c.bombs > 0) out.bomb = bombImpact(s).distanceTo(e.pos) < 30;
  return out;
}

export function autopilot(pilot: Pilot, s: FlightState, m: Mission, p: PlaneParams, combat?: Combat): Controls {
  const c: Controls = { pitch: 0, roll: 0, yaw: 0, throttle: 1, brake: false, gearDown: true };
  if (m.stage === 'done' || m.stage === 'rollout') return { ...c, throttle: 0, brake: true };
  const a = angles(s.quat);
  if (s.onGround) {
    c.pitch = s.speed > p.rotate * 1.1 ? 0.7 : 0;
    c.roll = clamp(-wrap(Math.atan2(s.pos.x, 250) - a.heading) * 2, -1, 1);
    return c;
  }
  c.gearDown = false;
  let target: Vector3;
  let speed = 90;
  const ring = m.rings[m.next];
  const enemy = m.stage === 'combat' && combat ? quarry(s, combat) : undefined;
  if (enemy) {
    pilot.phase = 'route';
    const d = s.pos.distanceTo(enemy.pos);
    const ground = !ENEMIES[enemy.kind].air;
    pilot.away = Math.max(0, pilot.away - 1 / 120);
    const low = s.pos.y - Math.max(0, heightAt(s.pos.x, s.pos.z)) < 70;
    if (pilot.away === 0 && (d < (ground ? 330 : 140) || (ground && low && d < 700))) pilot.away = ground ? 7 : 3;
    if (pilot.away > 0) {
      const f = forward(s.quat);
      target = s.pos.clone().add(new Vector3(f.x * 700, 220, f.z * 700));
    } else if (ground) {
      target = enemy.pos.clone();
      target.y += d > 900 ? 230 : 6;
    } else target = lead(s.pos, enemy.pos, enemy.vel, 600);
    speed = 90;
  } else if (m.stage === 'combat' || m.stage === 'gear' || m.stage === 'takeoff' || m.stage === 'throttle') {
    target = new Vector3(0, BASE_H + 160, -1900);
  } else if (m.stage === 'rings' && ring) {
    // aim a little before the ring so we cross it roughly along its axis
    const d = s.pos.distanceTo(ring.pos);
    target = ring.pos.clone().addScaledVector(ring.normal, -clamp((d - 150) * 0.35, 0, 350));
    speed = 75;
    pilot.phase = 'route';
  } else {
    if (pilot.phase === 'route') pilot.phase = 'approach';
    if (pilot.phase === 'approach') {
      // join the centre line far enough out to line up before the runway
      target = GATE;
      speed = 65;
      if (Math.hypot(s.pos.x - GATE.x, s.pos.z - GATE.z) < 380) pilot.phase = 'final';
    } else {
      // glide down to the touchdown point, aiming ahead along the centre line
      const aim = s.pos.z - 450;
      // past the threshold aim slightly below the ground so the wheels really touch
      const height = aim > 450 ? BASE_H + p.gearHeight + (aim - 450) * 0.052 : BASE_H - 12;
      target = new Vector3(0, height, aim);
      speed = s.pos.z < 750 ? 36 : 48;
      c.gearDown = true;
      if (s.pos.z < -700) pilot.phase = 'approach';
    }
  }
  const dx = target.x - s.pos.x, dz = target.z - s.pos.z;
  const err = wrap(Math.atan2(-dx, -dz) - a.heading);
  c.roll = clamp(-err * 2.2, -1, 1);
  let wantPitch = Math.atan2(target.y - s.pos.y, Math.max(120, Math.hypot(dx, dz)));
  if (pilot.phase !== 'final') {
    for (const t of [1, 2.5, 4]) {
      const x = s.pos.x - Math.sin(a.heading) * s.speed * t, z = s.pos.z - Math.cos(a.heading) * s.speed * t;
      const gap = Math.max(heightAt(x, z), 0) + 55 - s.pos.y;
      if (gap > 0) wantPitch = Math.max(wantPitch, Math.atan2(gap, s.speed * t));
    }
  }
  c.pitch = clamp(wantPitch / (wantPitch > 0 ? 0.6 : 0.55), -1, 1);
  c.throttle = clamp(0.45 + (speed - s.speed) * 0.06, 0, 1);
  return c;
}
