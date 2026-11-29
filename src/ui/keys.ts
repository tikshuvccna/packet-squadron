/** The keyboard help: a panel that stays on screen (H hides it) with the keys lighting up as they are pressed,
 *  and one big prompt for the key that matters right now. Touch screens have labelled buttons instead. */
import { alive, bombImpact, ENEMIES, type Combat } from '../sim/combat';
import { forward, type FlightState, type PlaneParams } from '../sim/flight';
import type { Mission } from '../sim/mission';
import { $ } from './hud';

interface Row { codes: string[]; caps: string[]; label: string; combat?: boolean; need?: 'rockets' | 'flares' }

const easyRows = (invert: boolean): Row[] => [
  { codes: ['ArrowRight', 'ArrowLeft'], caps: ['→', '←'], label: 'פונים ימינה / שמאלה' },
  { codes: [invert ? 'ArrowDown' : 'ArrowUp', invert ? 'ArrowUp' : 'ArrowDown'], caps: invert ? ['↓', '↑'] : ['↑', '↓'],
    label: 'עולים / יורדים' },
  { codes: ['KeyE', 'Enter'], caps: ['E'], label: 'טיל (התותח יורה לבד)', combat: true },
  { codes: ['KeyB'], caps: ['B'], label: 'פצצה', combat: true },
  { codes: ['KeyX'], caps: ['X'], label: 'רקטות', combat: true, need: 'rockets' },
  { codes: ['KeyQ'], caps: ['Q'], label: 'נורים נגד טיל', combat: true, need: 'flares' },
  { codes: ['KeyW', 'KeyS'], caps: ['W', 'S'], label: 'מהר / לאט' },
  { codes: ['KeyC'], caps: ['C'], label: 'מצלמה' },
  { codes: ['KeyM'], caps: ['M'], label: 'מפה ומשימות' },
  { codes: ['KeyP', 'Escape'], caps: ['P'], label: 'עצירה' },
  { codes: ['KeyH'], caps: ['H'], label: 'הסתרת המקשים' },
];

const rows = (invert: boolean): Row[] => [
  { codes: [invert ? 'ArrowDown' : 'ArrowUp'], caps: [invert ? '↓' : '↑'], label: 'אף למעלה (עולים)' },
  { codes: [invert ? 'ArrowUp' : 'ArrowDown'], caps: [invert ? '↑' : '↓'], label: 'אף למטה (יורדים)' },
  { codes: ['ArrowRight', 'ArrowLeft'], caps: ['→', '←'], label: 'פנייה ימינה / שמאלה' },
  { codes: ['KeyW'], caps: ['W'], label: 'יותר מהירות' },
  { codes: ['KeyS'], caps: ['S'], label: 'פחות מהירות' },
  { codes: ['Space'], caps: ['רווח'], label: 'ירי (על הקרקע: בלם)' },
  { codes: ['KeyE', 'Enter'], caps: ['E'], label: 'טיל', combat: true },
  { codes: ['KeyB'], caps: ['B'], label: 'פצצה', combat: true },
  { codes: ['KeyX'], caps: ['X'], label: 'רקטות', combat: true, need: 'rockets' },
  { codes: ['KeyQ'], caps: ['Q'], label: 'נורים נגד טיל', combat: true, need: 'flares' },
  { codes: ['KeyG'], caps: ['G'], label: 'גלגלים' },
  { codes: ['KeyC'], caps: ['C'], label: 'מצלמה / תא טייס' },
  { codes: ['KeyM'], caps: ['M'], label: 'מפה ומשימות' },
  { codes: ['KeyP', 'Escape'], caps: ['P'], label: 'עצירה' },
  { codes: ['KeyH'], caps: ['H'], label: 'הסתרת המקשים' },
];

/** Advanced mode: the same keys, named for what they do when nothing holds the aircraft level. */
const proRows = (invert: boolean): Row[] => rows(invert).flatMap((r): Row[] => {
  if (r.codes[0] === 'ArrowRight') {
    return [{ ...r, label: 'גלגול (להחזיק: סיבוב שלם)' }, { codes: ['KeyD', 'KeyA'], caps: ['D', 'A'], label: 'היגוי ימינה / שמאלה' }];
  }
  if (r.label.startsWith('אף למעלה')) return [{ ...r, label: 'אף למעלה (להחזיק: לולאה)' }];
  return [r];
});

export class Keys {
  private shown = ''; // what the panel was built for
  private prompt = '';
  visible = innerHeight >= 560;

  constructor() {
    try {
      const saved = localStorage.getItem('ps-keys');
      if (saved) this.visible = saved === '1';
    } catch { /* private window: keep the default */ }
  }

  toggle(): void {
    this.visible = !this.visible;
    try {
      localStorage.setItem('ps-keys', this.visible ? '1' : '0');
    } catch { /* not saved, still toggled */ }
  }

  /** have: the upgrades that add a key (rockets, flares). */
  update(pressed: (code: string) => boolean, invert: boolean, combat: boolean, easy: boolean,
    have: { rockets: boolean; flares: boolean } = { rockets: false, flares: false }, pro = false): void {
    const panel = $('keyhelp');
    panel.hidden = !this.visible;
    const want = `${invert}${combat}${easy}${pro}${have.rockets}${have.flares}`;
    if (this.shown !== want) {
      this.shown = want;
      panel.innerHTML = '<b>מקשים</b>' + (easy ? easyRows : pro ? proRows : rows)(invert)
        .filter((r) => (combat || !r.combat) && (!r.need || have[r.need])).map((r) =>
        `<div><span>${r.caps.map((c, i) => `<kbd data-code="${r.codes[i] ?? r.codes[0]}">${c}</kbd>`).join('')}</span>`
        + `<i>${r.label}</i></div>`).join('');
    }
    for (const k of panel.querySelectorAll<HTMLElement>('kbd')) k.classList.toggle('on', pressed(k.dataset['code']!));
  }

  /** The one thing to press now. */
  hint(s: FlightState, m: Mission, c: Combat | null, p: PlaneParams, invert: boolean, gearDown: boolean,
    easy: boolean, extra: [string, string] | null = null): void {
    const up = invert ? '↓' : '↑';
    let key = '', text = '';
    if (easy && (m.stage === 'throttle' || m.stage === 'takeoff' || m.stage === 'gear')) [key, text] = ['✈', 'המראה אוטומטית'];
    else if (easy && (m.stage === 'return' || m.stage === 'rollout')) [key, text] = ['✈', 'חוזרים ונוחתים אוטומטית'];
    else if (m.stage === 'throttle') [key, text] = ['W', 'החזיקו עד שהמצערת מלאה'];
    else if (m.stage === 'takeoff' && s.onGround && s.speed > p.rotate) [key, text] = [up, 'עכשיו! משכו למעלה'];
    else if (m.stage === 'gear' && gearDown) [key, text] = ['G', 'קפלו את הגלגלים'];
    else if (m.stage === 'rollout' && s.speed > 2) [key, text] = ['רווח', 'בלמו'];
    else if (m.stage === 'return' && !gearDown && Math.hypot(s.pos.x, s.pos.z) < 3200) [key, text] = ['G', 'פתחו גלגלים לנחיתה'];
    else if (c && c.incoming && c.flares > 0 && !s.onGround) [key, text] = ['Q', 'טיל רודף! שחררו נורים'];
    else if (c && !s.onGround && !s.crashed) {
      const target = alive(c).find((e) => e.id === c.target);
      const ground = alive(c).filter((e) => !ENEMIES[e.kind].air);
      const impact = c.bombs > 0 && ground.length ? bombImpact(s) : null;
      if (impact && ground.some((e) => impact.distanceTo(e.pos) < 40)) [key, text] = ['B', 'שחררו פצצה'];
      else if (target && c.lock >= 1 && c.missiles > 0 && s.pos.distanceTo(target.pos) < 1500) [key, text] = ['E', 'ננעל! שגרו טיל'];
      else if (!easy && target && c.gun > 0 && s.pos.distanceTo(target.pos) < 800
        && forward(s.quat).angleTo(target.pos.clone().sub(s.pos)) < 0.12) [key, text] = ['רווח', 'ירי'];
    }
    if (!key && extra) [key, text] = extra;
    const next = key + text;
    if (next === this.prompt) return;
    this.prompt = next;
    $('hint').hidden = !key;
    $('hint').innerHTML = key ? `<kbd>${key}</kbd><span>${text}</span>` : '';
  }
}
