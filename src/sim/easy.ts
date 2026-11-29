/** "Easy" mode for players who never flew a simulator: the game takes off and lands by itself, and the nose helps
 *  toward the goal. The player only turns, climbs and presses the weapon keys. Pure. */
import type { Vector3 } from 'three';
import { autopilot, type Pilot } from './autopilot';
import { alive, type Combat } from './combat';
import { EASY, type Controls, type FlightState, type PlaneParams } from './flight';
import type { Mission } from './mission';

export type Phase = 'takeoff' | 'landing';

/** While taking off or landing the game flies; otherwise null and the player flies. */
export function takeover(pilot: Pilot, s: FlightState, m: Mission, p: PlaneParams, combat?: Combat):
  { controls: Controls; phase: Phase } | null {
  const phase: Phase | null = m.stage === 'throttle' || m.stage === 'takeoff' || m.stage === 'gear' ? 'takeoff'
    : m.stage === 'return' || m.stage === 'rollout' || (m.stage === 'done' && s.onGround && s.speed > 0) ? 'landing' : null;
  return phase ? { controls: autopilot(pilot, s, m, p, combat), phase } : null;
}

/** In a battle easy mode holds a lower top speed, so a beginner can keep drones in the sight. The engine upgrade
 *  still counts. */
export function battleParams(p: PlaneParams): PlaneParams {
  const e = p.easy ?? { fast: EASY.fast, accel: 18, turn: EASY.turn };
  return { ...p, easy: { ...e, fast: EASY.battle + (e.fast - EASY.fast) } };
}

/** What the nose may drift toward when the player is not steering. */
export function goal(m: Mission, combat: Combat | null, from: Vector3): Vector3 | undefined {
  if (m.stage === 'rings') return m.rings[m.next]?.pos;
  if (m.stage !== 'combat' || !combat) return undefined;
  const enemies = alive(combat);
  const chosen = enemies.find((e) => e.id === combat.target)
    ?? enemies.sort((a, b) => from.distanceToSquared(a.pos) - from.distanceToSquared(b.pos))[0];
  if (!chosen) return undefined;
  // never dive onto a ground target: look at it from above
  return chosen.pos.clone().setY(Math.max(chosen.pos.y, 220));
}
