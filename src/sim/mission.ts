/** Missions: flight school (rings over Masada and the Dead Sea) and the first combat sortie. */
import { Vector3 } from 'three';
import { alive, spawnWave, type Combat } from './combat';
import type { Wave } from './regions';
import type { FlightState, PlaneParams } from './flight';
import { heightAt, onRunway, region } from './terrain';

/** 'free': the open world, flying about between missions (the world's own tasks say where to go). */
export type Stage = 'throttle' | 'takeoff' | 'gear' | 'rings' | 'combat' | 'free' | 'return' | 'rollout' | 'done';
export type MissionKind = 'school' | 'strike' | 'sea' | 'raid' | 'free';

export interface Ring { pos: Vector3; normal: Vector3; radius: number; label: string }

export interface Mission {
  kind: MissionKind;
  waves: Wave[];
  wave: number;               // combat: index of the next wave
  stage: Stage;
  next: number;
  rings: Ring[];
  time: number;
  crashes: number;
  grade: string;
}

export type MissionEvent = 'ring' | 'airborne' | 'rings-done' | 'wave' | 'area-clear' | 'touchdown' | 'done';

export type { Wave };

/** The battles over the home region; every other region brings its own. */
const HOME: Record<'strike' | 'sea', Wave[]> = {
  strike: [
    { title: 'יירטו את להק היתושים', hint: 'רחפנים קטנים בדרך לבסיס',
      units: [['mosquito', 200, 300, -2100], ['mosquito', 520, 330, -2350], ['mosquito', -150, 290, -2500],
        ['mosquito', 380, 370, -2800]] },
    { title: 'הפילו את הצרעות', hint: 'חזקות יותר. טיל נעול עושה את העבודה',
      units: [['wasp', 1700, 380, -2200], ['wasp', 2200, 420, -1700], ['mosquito', 1500, 350, -1600],
        ['mosquito', 2400, 360, -2300]] },
    { title: 'השתיקו את עמדת השיבוש', hint: 'מטרות קרקע: טילים ופצצות. שימו לב לטיל שרודף אחריכם',
      units: [['turret', 2250, 0, 120], ['turret', 2520, 0, 330], ['sam', 2420, 0, -60], ['wasp', 2600, 420, 900]] },
  ],
  sea: [
    { title: 'דבורים מעל החוף', hint: 'מהירים יותר מהצרעות', units: [['hornet', -2900, 340, -500], ['hornet', -3400, 380, 200],
      ['mosquito', -3000, 300, 100]] },
    { title: 'ספינות התותח והמדוזה', hint: 'מטרות בים. המדוזה משבשת את הקשר', units: [['gunboat', -7300, 0, -300],
      ['gunboat', -7500, 0, 500], ['jellyfish', -6900, 260, 100]] },
    { title: 'הטביעו את נושאת הרחפנים', hint: 'היא יורה טילים. והמנטה שומרת עליה', units: [['carrier', -8100, 0, 100],
      ['manta', -7700, 330, -200]] },
  ],
};

export const wavesFor = (kind: MissionKind): Wave[] => (kind === 'school' || kind === 'free' ? [] : kind === 'raid' ? region.raid : HOME[kind]);

/** Where the final approach begins (south of the runway, flying north). */
export const APPROACH = new Vector3(0, 190, 3000);

export function createMission(kind: MissionKind = 'school', ringRadius = 32): Mission {
  const route = region.route;
  const pts = route.map(([x, y, z]) => new Vector3(x, Math.max(y, heightAt(x, z) + 55, 55), z));
  const rings = pts.map((pos, i) => {
    const prev = pts[i - 1] ?? new Vector3(0, 100, 0);
    const nextP = pts[i + 1] ?? APPROACH;
    const normal = nextP.clone().sub(prev).setY(0).normalize();
    return { pos, normal, radius: ringRadius, label: route[i]![3] };
  });
  return { kind, waves: wavesFor(kind), wave: 0, stage: 'throttle', next: 0, rings: kind === 'school' ? rings : [], time: 0, crashes: 0, grade: '' };
}

export function updateMission(m: Mission, s: FlightState, p: PlaneParams, dt: number,
  combat?: Combat): MissionEvent | null {
  if (m.stage !== 'done') m.time += dt;
  const agl = s.pos.y - p.gearHeight - Math.max(0, heightAt(s.pos.x, s.pos.z));
  switch (m.stage) {
    case 'throttle':
      if (s.throttle > 0.85) m.stage = 'takeoff';
      return null;
    case 'takeoff':
      if (!s.onGround && agl > 35) {
        m.stage = 'gear';
        return 'airborne';
      }
      return null;
    case 'gear':
      if (s.gear < 0.1) m.stage = m.kind === 'free' ? 'free' : m.kind === 'school' ? 'rings' : 'combat';
      return null;
    case 'rings': {
      const ring = m.rings[m.next];
      if (ring && s.pos.distanceTo(ring.pos) < ring.radius) {
        m.next++;
        if (m.next >= m.rings.length) {
          m.stage = 'return';
          return 'rings-done';
        }
        return 'ring';
      }
      return null;
    }
    case 'combat': {
      if (!combat || alive(combat).length > 0) return null;
      const wave = m.waves[m.wave];
      if (!wave) {
        m.stage = 'return';
        return 'area-clear';
      }
      m.wave++;
      spawnWave(combat, wave.units);
      return 'wave';
    }
    case 'return':
      if (s.landed) {
        const soft = s.landed.sink < 3.5, centred = onRunway(s.pos.x, s.pos.z);
        m.grade = !centred ? 'נחיתה מחוץ למסלול' : soft ? 'נחיתה מושלמת!' : 'נחיתה טובה';
        m.stage = 'rollout';
        return 'touchdown';
      }
      return null;
    case 'rollout':
      if (!s.onGround) m.stage = 'return';
      else if (s.speed < 2) {
        m.stage = 'done';
        return 'done';
      }
      return null;
    default:
      return null;
  }
}

/** After a crash the plane returns to the runway; passed rings stay passed. */
export function restartAfterCrash(m: Mission): void {
  m.crashes++;
  if (m.stage !== 'done') m.stage = 'throttle';
}

/** Called when the gear stage is skipped because all rings are already behind us. */
export function resumeStage(m: Mission): void {
  if (m.stage === 'rings' && m.next >= m.rings.length) m.stage = 'return';
}
