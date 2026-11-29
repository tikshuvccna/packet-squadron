/** Arcade-realistic flight model. Pure: no rendering. Forward = local -Z, up = +Y. */
import { Euler, Quaternion, Vector3 } from 'three';
import { BASE_H, groundAt, HALF, heightAt, hitsObstacle, obstacleTop } from './terrain';

export interface PlaneParams {
  thrust: number;     // m/s^2 at full throttle
  maxSpeed: number;   // m/s in level flight
  stall: number;
  rotate: number;     // speed from which the nose can be raised on the ground
  rollRate: number;
  pitchRate: number;
  gearHeight: number; // origin height above the ground when parked
  /** Easy mode with upgrades: the speed it holds at full throttle, how fast it gets there, the turn rate. */
  easy?: { fast: number; accel: number; turn: number };
}

export const TRAINER: PlaneParams = {
  thrust: 7, maxSpeed: 135, stall: 31, rotate: 38, rollRate: 2.1, pitchRate: 0.95, gearHeight: 1.85,
};

export interface Controls {
  pitch: number;      // +1 = nose up
  roll: number;       // +1 = right
  yaw: number;        // +1 = nose right
  throttle: number;   // wanted throttle 0..1
  brake: boolean;
  gearDown: boolean;
}

export type Assist = 'easy' | 'beginner' | 'pro';

export interface Landing { sink: number; speed: number }

export interface FlightState {
  pos: Vector3;
  quat: Quaternion;
  speed: number;
  throttle: number;
  gear: number;             // 0 up .. 1 down
  onGround: boolean;
  crashed: null | 'ground' | 'water' | 'hard' | 'gear' | 'building' | 'shot';
  vel: Vector3;
  warning: '' | 'stall' | 'pull-up' | 'gear' | 'edge';
  landed: Landing | null;   // set on the frame of a touchdown
  idle: number;             // easy mode: seconds without steering
}

const G = 9.81;
const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));
const approach = (v: number, to: number, step: number) => v + clamp(to - v, -step, step);
const wrap = (a: number) => Math.atan2(Math.sin(a), Math.cos(a));

const _e = new Euler(0, 0, 0, 'YXZ');
const _q = new Quaternion();
const _f = new Vector3();
const X = new Vector3(1, 0, 0), Y = new Vector3(0, 1, 0), Z = new Vector3(0, 0, 1);

export function angles(q: Quaternion): { heading: number; pitch: number; bank: number } {
  _e.setFromQuaternion(q, 'YXZ');
  return { heading: _e.y, pitch: _e.x, bank: _e.z };
}

export function setAngles(q: Quaternion, heading: number, pitch: number, bank: number): void {
  q.setFromEuler(_e.set(pitch, heading, bank, 'YXZ'));
}

export function forward(q: Quaternion, out = new Vector3()): Vector3 {
  return out.set(0, 0, -1).applyQuaternion(q);
}

export function spawnOnRunway(p: PlaneParams): FlightState {
  return {
    pos: new Vector3(0, BASE_H + p.gearHeight, 590), quat: new Quaternion(), speed: 0, throttle: 0, gear: 1,
    onGround: true, crashed: null, vel: new Vector3(), warning: '', landed: null, idle: 0,
  };
}

export function spawnInAir(x: number, y: number, z: number, heading: number, speed = 80): FlightState {
  const quat = new Quaternion();
  setAngles(quat, heading, 0, 0);
  return {
    pos: new Vector3(x, y, z), quat, speed, throttle: 0.7, gear: 0, onGround: false, crashed: null,
    vel: forward(quat).multiplyScalar(speed), warning: '', landed: null, idle: 0,
  };
}

/** How steep the ground under the wheels is (a carrier's deck is flat). */
function slope(x: number, z: number): number {
  const d = 8;
  return Math.hypot(groundAt(x + d, z) - groundAt(x - d, z), groundAt(x, z + d) - groundAt(x, z - d)) / (2 * d);
}

/** aim: in easy mode the nose drifts toward it while the player is not steering. */
export function step(s: FlightState, c: Controls, p: PlaneParams, assist: Assist, dt: number, aim?: Vector3): void {
  s.landed = null;
  if (s.crashed) return;
  s.throttle = approach(s.throttle, clamp(c.throttle, 0, 1), dt * 0.9);
  // in easy mode the wheels look after themselves
  s.gear = approach(s.gear, s.onGround || (c.gearDown && assist !== 'easy') ? 1 : 0, dt * 0.8);
  const drag = p.thrust / (p.maxSpeed * p.maxSpeed);
  const a = angles(s.quat);
  if (s.onGround) {
    ground(s, c, p, assist === 'pro' ? 'pro' : 'beginner', dt, a, drag);
    return;
  }
  if (assist === 'easy') {
    easyAir(s, c, p, dt, a, aim);
    return;
  }

  const ground0 = groundAt(s.pos.x, s.pos.z);
  const surface = Math.max(ground0, 0);
  const agl = s.pos.y - p.gearHeight - surface;
  const auth = clamp((s.speed - p.stall * 0.6) / (p.stall * 0.8), 0.15, 1);
  s.warning = '';

  if (assist === 'beginner') {
    let { heading, pitch, bank } = a;
    let bankT = -c.roll * 1.05;
    let pitchT = c.pitch * (c.pitch > 0 ? 0.6 : 0.55);
    // too slow: the nose settles by itself
    const margin = (s.speed - p.stall * 1.12) / 25;
    if (pitchT > margin) pitchT = margin;
    const landing = s.gear > 0.9 && slope(s.pos.x, s.pos.z) < 0.06 && ground0 > 0.5;
    if (landing && agl < 28) {
      // automatic flare: soften the last metres and level the wings
      const sinkLimit = -(2 + agl * 0.2);
      pitchT = Math.max(pitchT, Math.asin(clamp(sinkLimit / Math.max(s.speed, 30), -0.5, 0.5)));
      if (agl < 12) bankT *= 0.35;
    } else if (!landing) {
      // ground avoidance
      const f = forward(s.quat, _f);
      let need = 0;
      for (const t of [0.4, 1.2, 2.2, 3.2]) {
        const hx = s.pos.x + f.x * s.speed * t, hz = s.pos.z + f.z * s.speed * t;
        const gap = Math.max(heightAt(hx, hz), 0) + 28 - (s.pos.y + Math.min(0, f.y) * s.speed * t);
        if (gap > 0) need = Math.max(need, clamp(gap / 50, 0, 1));
      }
      if (need > 0 && !(s.gear > 0.5)) {
        pitchT = Math.max(pitchT, need * 0.65);
        s.warning = 'pull-up';
      }
    }
    // stay inside the map
    const out = Math.max(Math.abs(s.pos.x), Math.abs(s.pos.z)) - (HALF - 1200);
    let steer = 0;
    if (out > 0) {
      const home = Math.atan2(s.pos.x, s.pos.z);
      const err = wrap(home - heading);
      if (Math.abs(err) > 0.5) {
        steer = clamp(err, -1, 1);
        bankT = steer * 1.0;
        s.warning = 'edge';
      }
    }
    bank = approach(bank, bankT, dt * p.rollRate * auth * (0.35 + Math.min(1, Math.abs(bankT - bank))));
    pitch = approach(pitch, pitchT, dt * p.pitchRate * auth);
    const turn = (G * Math.tan(clamp(bank, -1.2, 1.2)) / Math.max(s.speed, 45)) * 2.4;
    heading = wrap(heading + (turn - c.yaw * 0.35) * dt);
    setAngles(s.quat, heading, pitch, bank);
  } else {
    s.quat.multiply(_q.setFromAxisAngle(X, c.pitch * p.pitchRate * auth * dt));
    s.quat.multiply(_q.setFromAxisAngle(Z, -c.roll * p.rollRate * auth * dt));
    s.quat.multiply(_q.setFromAxisAngle(Y, -c.yaw * 0.45 * auth * dt));
    // banked wings turn the aircraft
    const right = _f.set(1, 0, 0).applyQuaternion(s.quat);
    s.quat.premultiply(_q.setFromAxisAngle(Y, (G * right.y / Math.max(s.speed, 45)) * 1.1 * dt));
    if (s.speed < p.stall) {
      const f = forward(s.quat, _f);
      const axis = new Vector3().crossVectors(f, new Vector3(0, -1, 0));
      if (axis.lengthSq() > 1e-4) {
        s.quat.premultiply(_q.setFromAxisAngle(axis.normalize(), (1 - s.speed / p.stall) * 1.6 * dt));
      }
    }
    // stay inside the map: past the border the nose is brought round toward home
    if (Math.max(Math.abs(s.pos.x), Math.abs(s.pos.z)) > HALF - 1200) {
      const err = wrap(Math.atan2(s.pos.x, s.pos.z) - angles(s.quat).heading);
      if (Math.abs(err) > 0.5) {
        s.quat.premultiply(_q.setFromAxisAngle(Y, clamp(err, -1, 1) * 0.6 * dt));
        s.warning = 'edge';
      }
    }
    s.quat.normalize();
  }

  const f = forward(s.quat, _f);
  const gearDrag = 1 + s.gear * 0.35;
  s.speed += (p.thrust * s.throttle - drag * s.speed * s.speed * gearDrag - G * f.y * 0.75
    - (c.brake ? 4 : 0)) * dt;
  s.speed = clamp(s.speed, 8, p.maxSpeed * 1.5);
  const sink = Math.max(0, p.stall * 1.05 - s.speed) * (assist === 'pro' ? 1.5 : 0.7);
  if (s.speed < p.stall * 1.08) s.warning = s.warning || 'stall';
  s.vel.copy(f).multiplyScalar(s.speed);
  s.vel.y -= sink;
  s.pos.addScaledVector(s.vel, dt);
  s.pos.y = Math.min(s.pos.y, 3200);

  if (hitsObstacle(s.pos.x, s.pos.y, s.pos.z, 3)) {
    s.crashed = 'building';
    return;
  }
  const g1 = groundAt(s.pos.x, s.pos.z);
  if (g1 < 0 && s.pos.y - p.gearHeight * 0.5 <= 0) {
    s.crashed = 'water';
    return;
  }
  if (s.pos.y - p.gearHeight <= g1) {
    const now = angles(s.quat);
    const maxSink = assist === 'beginner' ? 14 : 8;
    if (s.gear < 0.9) s.crashed = agl < 3 && slope(s.pos.x, s.pos.z) < 0.06 ? 'gear' : 'ground';
    else if (slope(s.pos.x, s.pos.z) > 0.09) s.crashed = 'ground';
    else if (s.vel.y < -maxSink || Math.abs(now.bank) > 0.4 || now.pitch < -0.16 || s.speed > 95) s.crashed = 'hard';
    else {
      s.landed = { sink: -s.vel.y, speed: s.speed };
      s.onGround = true;
      s.pos.y = g1 + p.gearHeight;
      setAngles(s.quat, now.heading, clamp(now.pitch, 0, 0.2), 0);
      s.warning = '';
    }
  } else if (agl < 60 && s.gear < 0.5 && s.vel.y < 0 && Math.abs(s.pos.x) < 250 && Math.abs(s.pos.z) < 2200) {
    s.warning = 'gear';
  }
}

export const EASY = { slow: 46, fast: 140, battle: 105, floor: 42, ceiling: 850, bank: 0.45, turn: 0.55 };

/** Flying made simple: left and right turn, up and down climb and descend, letting go flies level. The speed holds
 *  itself, and the ground, buildings and the sea cannot be hit. */
function easyAir(s: FlightState, c: Controls, p: PlaneParams, dt: number, a: { heading: number; pitch: number; bank: number },
  aim?: Vector3): void {
  let { heading, pitch, bank } = a;
  let roll = c.roll, lift = c.pitch;
  const fast = p.easy?.fast ?? EASY.fast, accel = p.easy?.accel ?? 18, turn = p.easy?.turn ?? EASY.turn;
  s.warning = '';
  s.idle = Math.abs(roll) < 0.1 && Math.abs(lift) < 0.1 ? s.idle + dt : 0;
  if (aim) {
    const dx = aim.x - s.pos.x, dz = aim.z - s.pos.z, flat = Math.hypot(dx, dz);
    const err = wrap(Math.atan2(-dx, -dz) - heading);
    // a goal ahead is helped at once; after a moment with no steering the plane also turns back to a goal behind,
    // and after a longer one even to a goal that stays close behind (drones that follow)
    const lost = (s.idle > 3 && flat > 450) || s.idle > 7;
    if ((Math.abs(err) < 1 || lost) && flat > 60) {
      if (Math.abs(roll) < 0.1) roll = clamp(-err * 1.8, -0.7, 0.7);
      if (Math.abs(lift) < 0.1) lift = clamp(Math.atan2(aim.y - s.pos.y, Math.max(150, flat)) / 0.28, -1, 1);
    }
  }
  if (Math.max(Math.abs(s.pos.x), Math.abs(s.pos.z)) > HALF - 1200) {
    const err = wrap(Math.atan2(s.pos.x, s.pos.z) - heading);
    if (Math.abs(err) > 0.5) {
      roll = clamp(-err, -1, 1);
      s.warning = 'edge';
    }
  }
  bank = approach(bank, -roll * EASY.bank, dt * 1.1);
  heading = wrap(heading + ((bank / EASY.bank) * turn - c.yaw * 0.25) * dt);
  let pitchT = lift * 0.28;
  if (s.pos.y > EASY.ceiling) pitchT = Math.min(pitchT, -0.08);
  // look ahead and rise gently before anything solid
  for (const t of [0, 1, 2.2, 3.6, 5]) {
    const x = s.pos.x - Math.sin(heading) * s.speed * t, z = s.pos.z - Math.cos(heading) * s.speed * t;
    const floor = Math.max(heightAt(x, z), 0, obstacleTop(x, z, 25) - 20) + EASY.floor + 12;
    const gap = floor - (s.pos.y + Math.sin(pitch) * s.speed * t * 0.5);
    if (gap > 0) pitchT = Math.max(pitchT, clamp(gap / 55, 0, 1) * 0.42);
  }
  pitch = approach(pitch, pitchT, dt * 0.55);
  setAngles(s.quat, heading, pitch, bank);
  const wanted = EASY.slow + (fast - EASY.slow) * clamp(c.throttle, 0, 1);
  s.speed = approach(s.speed, wanted, dt * accel);
  forward(s.quat, s.vel).multiplyScalar(s.speed);
  s.pos.addScaledVector(s.vel, dt);
  s.pos.y = Math.max(s.pos.y, Math.max(heightAt(s.pos.x, s.pos.z), 0) + EASY.floor * 0.7);
  if (hitsObstacle(s.pos.x, s.pos.y, s.pos.z, 4)) s.pos.y = obstacleTop(s.pos.x, s.pos.z, 4) + 6;
}

function ground(s: FlightState, c: Controls, p: PlaneParams, assist: Assist, dt: number,
  a: { heading: number; pitch: number; bank: number }, drag: number): void {
  const offRoad = slope(s.pos.x, s.pos.z);
  s.speed += (p.thrust * s.throttle - drag * s.speed * s.speed - (s.speed > 0.1 ? 0.5 : 0)
    - (c.brake ? 14 : 0)) * dt;
  if (c.brake && s.throttle < 0.3 && s.speed < 1) s.speed = 0;
  s.speed = Math.max(0, s.speed);
  const steer = clamp(c.roll + c.yaw, -1, 1);
  const heading = wrap(a.heading - steer * 0.7 * clamp(s.speed / 8, 0, 1) * (s.speed > 30 ? 0.45 : 1) * dt);
  let wanted = 0;
  if (s.speed > p.rotate * 0.9 && c.pitch > 0) wanted = c.pitch * 0.24;
  if (assist === 'beginner' && s.speed > p.rotate * 1.45 && s.throttle > 0.7 && c.pitch >= 0) wanted = 0.16;
  const pitch = approach(a.pitch, wanted, dt * 0.35);
  setAngles(s.quat, heading, pitch, 0);
  const f = forward(s.quat, _f);
  s.vel.set(f.x, 0, f.z).multiplyScalar(s.speed);
  s.pos.addScaledVector(s.vel, dt);
  const g1 = groundAt(s.pos.x, s.pos.z);
  s.pos.y = g1 + p.gearHeight;
  s.warning = '';
  if (g1 < 0.2) s.crashed = 'water';
  else if (offRoad > 0.14 && s.speed > 12) s.crashed = 'ground';
  else if (hitsObstacle(s.pos.x, s.pos.y, s.pos.z, 3)) s.crashed = 'building';
  else if (s.speed > p.rotate && pitch > 0.07 && s.throttle > 0.35) {
    s.onGround = false;
    s.pos.y += 0.3;
  }
}
