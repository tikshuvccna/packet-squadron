import { ACESFilmicToneMapping, PCFShadowMap, PerspectiveCamera, Quaternion, Scene, Vector3, WebGLRenderer } from 'three';
import './ui/style.css';
import { Sound } from './audio/audio';
import type { Mood } from './audio/playlist';
import {
  ALL_CHAPTERS, bonusNeed, chapterDone, chapterOf, extraMissiles, GAMES, nextIndex, paints, prize, STEPS, unlocked, type GameId, type Step,
} from './campaign';
import { LESSONS } from './lessons';
import { OpenWorld, type Host } from './play/openWorld';
import * as store from './progress';
import { autopilot, autoWeapons, newPilot } from './sim/autopilot';
import { alive, createCombat, createIff, ENEMIES, refit, stepCombat, type Combat, type Weapons } from './sim/combat';
import { battleParams, goal, takeover, type Phase } from './sim/easy';
import { angles, setAngles, spawnInAir, spawnOnRunway, step, type Assist, type Controls, type PlaneParams } from './sim/flight';
import { createGates, explain, finished, RING_RADIUS, startPoint, stepGates, type GateGame, type Gates, type Level } from './sim/gates';
import { passMark } from './sim/games';
import { createMission, restartAfterCrash, resumeStage, updateMission, type Mission, type MissionKind } from './sim/mission';
import { needText, PLANES, planeOpen } from './sim/planes';
import { isBonus, REGIONS, type RegionId } from './sim/regions';
import { stepReward } from './sim/rewards';
import { REGION_STORY, STORY } from './sim/story';
import { arms, tunedLoad, tunedParams } from './sim/upgrades';
import { ruleFor, why } from './sim/iff';
import { createTask, place, taskAim } from './sim/tasks';
import { heightAt, setRegion } from './sim/terrain';
import { Arcade, type BoardGame } from './ui/arcade';
import { closeDialog, showDialog } from './ui/dialog';
import { $, Hud } from './ui/hud';
import { Input, type Command } from './ui/input';
import { Keys } from './ui/keys';
import { LessonBoard } from './ui/lesson';
import { modelList } from './world/assets';
import { Cockpit } from './world/cockpit';
import { CombatView } from './world/combatView';
import { DecorView } from './world/decorView';
import { Effects } from './world/effects';
import { Environment, SUN_DIR } from './world/environment';
import { GateView } from './world/gateView';
import { HangarScene } from './world/hangarScene';
import { HangarMenu } from './ui/hangarMenu';
import { PlaneView } from './world/planeView';
import { buildProps, Rings } from './world/props';
import { Terrain } from './world/terrainMesh';
import { Traffic } from './world/traffic';

const query = new URLSearchParams(location.search);
const touch = query.has('touch') || matchMedia('(pointer: coarse)').matches;
const auto = query.has('auto');
const warp = Math.min(20, Number(query.get('warp') ?? 1) || 1);
document.body.classList.toggle('touch', touch);

const progress = store.load();
// light graphics: the address wins, then the player's choice (or what we found out), then the kind of device
let low = query.get('q') === 'low' || (query.get('q') !== 'high' && (progress.low ?? touch));
// the region comes from the address, else from the next thing to do; the whole world is built once for it
const wanted = query.get('region') as RegionId | null;
const regionId: RegionId = wanted && wanted in REGIONS ? wanted : auto || query.has('at') ? 'israel'
  : STEPS[nextIndex(progress.done)]!.chapter;
setRegion(regionId);

const renderer = new WebGLRenderer({ antialias: !low, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, low ? 1.25 : 1.6));
renderer.toneMapping = ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.55;
renderer.shadowMap.enabled = !low;
renderer.shadowMap.type = PCFShadowMap;
$('view').appendChild(renderer.domElement);

const scene = new Scene();
const camera = new PerspectiveCamera(60, 1, 2, 70000);
const environment = new Environment(scene, renderer, !low);
const terrain = new Terrain(!low);
scene.add(terrain.group);
buildProps(scene, low ? 0.45 : 1);
const decor = new DecorView(scene, low ? 0.35 : 1);
const traffic = new Traffic(scene);
const room = new HangarScene(renderer, low);
const view = new PlaneView(scene);
const effects = new Effects(scene);
const hud = new Hud();
hud.touch = touch;
const input = new Input();
const keys = new Keys();
const sound = new Sound();
const combatView = new CombatView(scene);
const cockpit = new Cockpit();
const gateView = new GateView(scene);
const board = new LessonBoard();
const arcade = new Arcade();

/** The step to offer in this region: the address, else the first not done, else the first. */
function stepHere(): number {
  const asked = STEPS.findIndex((s) => s.id === query.get('step') && s.chapter === regionId);
  if (asked >= 0) return asked;
  const open = STEPS.findIndex((s) => s.chapter === regionId && !progress.done[s.id]);
  return open >= 0 ? open : STEPS.findIndex((s) => s.chapter === regionId);
}

const named = query.get('mission') as MissionKind | null;
let kind: MissionKind = named ?? 'strike';
let selected = stepHere();
let playing: Step | null = null;            // the campaign step being played
let level: Level = 1;
let gates: Gates | null = null;
let combat: Combat | null = null;
// the clock of "fly for a while, then go and learn the next lesson"
let wandering = 0, resultIn = 0, damageFlash = 0, wasLocked = false, relaunch = 0;

let mission = createMission('school');
const rings = new Rings(scene, mission);
let params: PlaneParams;
let planeIndex = 0;
// the test pilot keeps the classic handling unless the address says otherwise
let assist: Assist = (query.get('assist') as Assist | null) ?? (auto ? 'beginner' : progress.assist);
let helping: Phase | null = null;
const EASY_RING = 55, EASY_GATE = 1.45;
const LEVEL_NAME: Record<Level, string> = { 1: 'קל', 2: 'בינוני', 3: 'קשה' };
const MODE_NOTE: Record<Assist, string> = {
  easy: 'המטוס ממריא ונוחת לבד, בלי התרסקויות', beginner: 'ממריאים ונוחתים בעצמכם',
  pro: 'שליטה מלאה: גלגולים, לולאות וטיסה הפוכה',
};
/** away: the open world goes on under a lesson, a mini-game, a card or the map, but nothing moves. */
let mode: 'menu' | 'fly' | 'pause' | 'crash' | 'over' | 'away' = 'menu';
let state = spawnOnRunway({ ...PLANES[0]!.params, gearHeight: 1.85 });
let pilot = newPilot();
let controls: Controls = { pitch: 0, roll: 0, yaw: 0, throttle: 0, brake: false, gearDown: true };
let cameraMode = Number(query.get('cam') ?? 0) % 3;
let crashTime = 0, warned = '', clock = 0, accumulator = 0, fps = 60;
const camQuat = new Quaternion();

let strain = 0;            // seconds of slow frames

/** The open world of this region; `playingWorld` while the player is in it (not in the menu or a legacy mission). */
let world: OpenWorld;
let playingWorld = false;

async function choosePlane(i: number): Promise<void> {
  planeIndex = i;
  const def = PLANES[i]!;
  await view.load(def.id);
  tune();
  state = spawnOnRunway(params);
  view.update(state, controls, 0);
}

/** The chosen plane with the hangar's upgrades in (after a purchase too). */
function tune(): void {
  const a = arms(progress.upgrades);
  params = tunedParams({ ...PLANES[planeIndex]!.params, gearHeight: view.gearHeight }, a);
  hud.range = a.map;
}

/** A fresh fight for the chosen plane: its load, the mini-game missiles and the upgrades. */
function newCombat(): Combat {
  const a = arms(progress.upgrades);
  const c = createCombat(extraMissiles(progress.done), tunedLoad(PLANES[planeIndex]!.load, a), a);
  // friend or foe by address, by the rule of a lesson already learnt (none before the first one)
  const rule = query.get('iff') === '0' ? null : ruleFor(regionId, progress.done, progress.open);
  c.iff = rule ? createIff(rule) : null;
  return c;
}

function respawn(): void {
  state = spawnOnRunway(params);
  input.reset();
  pilot = newPilot();
  helping = null;
  view.reset();
  view.root.visible = true;
  effects.clear();
  if (combat) refit(combat);
  camQuat.identity();
  $('crash').hidden = true;
}

/** In the air at `at`, nose toward `toward`, wheels up. */
function spawnAir(at: Vector3, toward: Vector3, speed = 90): void {
  const heading = Math.atan2(-(toward.x - at.x), -(toward.z - at.z));
  state = spawnInAir(at.x, at.y, at.z, heading, speed);
  input.throttle = 0.6;
  input.gearDown = false;
  setAngles(camQuat, heading, 0, 0);
  if (mission.kind === 'free') mission.stage = 'free';
}

function setMode(next: typeof mode): void {
  mode = next;
  // the plane stands in the hangar while the menu is open, and flies in the world otherwise
  if (next === 'menu') {
    room.scene.add(view.root);
    room.hold(view.root, params.gearHeight);
  } else if (view.root.parent !== scene) {
    scene.add(view.root);
    room.hold(null);
  }
  $('menu').hidden = next !== 'menu';
  $('pause').hidden = next !== 'pause';
  $('hud').hidden = next === 'menu' || next === 'away';
  input.enabled = next !== 'menu' && next !== 'over' && next !== 'away';
  if (next !== 'over') $('result').hidden = true;
  if (next === 'pause') sound.suspend();
  else if (next !== 'menu') sound.start();
  else sound.wake();
  if (next === 'menu') renderMenu();
}

/** Back to the menu with nothing going on in the world. */
function leave(): void {
  if (playingWorld) world.leave();
  playingWorld = false;
  hud.goal = undefined;
  world.comms.clear();
  closeDialog();
  gates = null;
  combat = null;
  combatView.clear();
  mission = createMission('school');
  respawn();
  setMode('menu');
}

/** Hide the menu while a lesson or a board game covers the screen. */
function cover(): void {
  if (playingWorld) {
    setMode('away');
    return;
  }
  leave();
  $('menu').hidden = true;
  sound.start();
}

function takeOff(next: MissionKind): void {
  kind = next;
  gates = null;
  mission = createMission(kind, assist === 'easy' ? EASY_RING : 32);
  rings.rebuild(mission);
  combatView.clear();
  combat = kind === 'school' ? null : newCombat();
  resultIn = 0;
  respawn();
  setMode('fly');
  hud.toast(kind !== 'school' ? 'להק עוין זוהה. ממריאים!' : regionId === 'israel' ? 'ברוכים הבאים לבסיס!'
    : `ברוכים הבאים ל${REGIONS[regionId].name}!`);
}

/** Into the open world: from the runway, or in the air at a mission's beacon (start) or out of the gate (arrive). */
function enterWorld(start: string | null = null, arrive = false): void {
  playingWorld = true;
  gates = null;
  combat = null;
  combatView.clear();
  mission = createMission('free');
  rings.rebuild(mission);
  resultIn = 0;
  relaunch = 0;
  respawn();
  world.refresh();
  const beacon = start ? world.world.beacons.find((b) => b.id === start) : null;
  if (beacon && STORY[beacon.id]?.task) {
    const at = place(STORY[beacon.id]!.at);
    const probe = taskAimFor(beacon.id, at);
    spawnAir(at.clone().add(at.clone().sub(probe).setY(0).normalize().multiplyScalar(250)), probe);
  } else if (arrive) {
    const gate = world.world.gate, out = gate.clone().setY(0).normalize().multiplyScalar(-260);
    spawnAir(gate.clone().add(out), new Vector3(0, gate.y, 0));
  }
  setMode('fly');
  world.begin(start);
}

/** Where a mission's first goal is, to point the plane at it. */
function taskAimFor(id: string, from: Vector3): Vector3 {
  return taskAim(createTask(id, assist), from, null) ?? from.clone().add(new Vector3(0, 0, -500));
}

/** The ring games start slower than free flight, so there is time to read the labels (W still speeds up). */
const gateThrottle = () => (assist === 'easy' ? 0.3 : 0.45);

function startGates(game: GateGame): void {
  combat = null;
  combatView.clear();
  gates = createGates(game, level);
  gateView.scale = assist === 'easy' ? EASY_GATE : 1;
  resultIn = 0;
  const at = startPoint();
  if (playingWorld) {
    // the open world goes on around the mini-game: only the plane moves to the start
    spawnAir(at, at.clone().add(new Vector3(0, 0, -100)), 75);
    input.throttle = gateThrottle();
  } else {
    mission = createMission('school');
    mission.stage = 'done';            // no route rings and no marker: the labels are the only guide
    respawn();
    state = spawnInAir(at.x, at.y, at.z, 0, 75);
    input.throttle = gateThrottle();
    input.gearDown = false;
  }
  setMode('fly');
  hud.toast(GAMES[game].how, 3.5);
}

const isFlying = (game: GameId): game is GateGame => game === 'rings17' || game === 'junction21';

function startGame(game: GameId): void {
  if (isFlying(game)) {
    startGates(game);
    return;
  }
  cover();
  arcade.start(game as BoardGame, level, `${GAMES[game].name} · ${LEVEL_NAME[level]}`, (name) => sound.sfx(name),
    (score, rounds) => (score < 0 ? (playingWorld ? resumeWorld() : setMode('menu')) : gameOver(game, score, rounds)));
}

function resumeWorld(): void {
  closeDialog();
  gates = null;
  setMode('fly');
}

function openLesson(step: Step): void {
  cover();
  const index = STEPS.indexOf(step);
  const after = STEPS[index + 1]!;
  board.open(LESSONS[step.lesson!], after.name, (name) => sound.sfx(name), (ok) => {
    if (!ok) {
      if (playingWorld) resumeWorld();
      else setMode('menu');
      return;
    }
    wandering = 0;
    const was = chapterDone(progress.done, regionId);
    const brought = finishStep(step, 1);
    if (playingWorld) {
      world.stepDone(step, was);
      hud.toast(`התדריך הושלם!${brought}`, 3.5);
    }
    // straight on to the chapter's mini-game
    selected = index + 1;
    playing = STEPS[index + 1]!;
    level = 1;
    if (playing.chapter === regionId && playing.game) startGame(playing.game);
    else if (playingWorld) resumeWorld();
    else setMode('menu');
  });
}

/** Start whatever the chosen step is (the mission log in the menu): lessons and games at once, flights in the air. */
function begin(): void {
  const step = STEPS[selected]!;
  playing = step;
  if (STORY[step.id]?.task) {
    enterWorld(step.id);
    return;
  }
  // lessons and board games open straight from the menu: leaving them returns to the hangar, not to a flight
  if (step.lesson) { openLesson(step); return; }
  if (step.game && !isFlying(step.game)) { startGame(step.game); return; }
  enterWorld();
  if (step.game) startGame(step.game);
}

/** Esc closes an open lesson or board game, like its "exit" button. */
addEventListener('keydown', (e) => {
  if (e.code !== 'Escape') return;
  const btn = !$('lesson').hidden ? document.querySelector<HTMLButtonElement>('#lesson-panel .lexit')
    : !$('arcade').hidden ? $('arcade-exit') as HTMLButtonElement : null;
  if (!btn) return;
  e.preventDefault(); e.stopImmediatePropagation();
  btn.click();
}, true);

/** Things worth keeping across a reload of the page for another region. */
function address(extra: Record<string, string>): string {
  const keep = new URLSearchParams();
  for (const k of ['touch', 'q', 'auto', 'warp', 'assist', 'plane']) if (query.has(k)) keep.set(k, query.get(k)!);
  for (const [k, v] of Object.entries(extra)) keep.set(k, v);
  return keep.toString();
}

/** Another region is another world: load the page again for it. */
function travel(step: Step): void {
  location.search = address({ region: step.chapter, step: step.id });
}

function choose(index: number): void {
  const step = STEPS[index]!;
  if (step.chapter !== regionId) {
    travel(step);
    return;
  }
  selected = index;
  renderMenu();
}

const button = (className: string, press: () => void, ...children: (Node | string)[]) => {
  const b = document.createElement('button');
  b.className = className;
  b.append(...children);
  b.onclick = press;
  return b;
};
const tag = (name: string, text: string) => {
  const node = document.createElement(name);
  node.textContent = text;
  return node;
};

function renderMenu(): void {
  const done = progress.done;
  const region = chapterOf(regionId);
  world.refresh();
  const next = world.world.beacons.find((b) => b.kind === 'story' && b.open && !b.done);
  $('menu-sub').textContent = `${region.name} · ${REGION_STORY[regionId].title}`;
  $('fly-note').textContent = next ? `המשימה הבאה: ${next.name}` : chapterDone(done, regionId) ? 'טיסה חופשית, משימות צד ושער הניתוב'
    : 'טיסה חופשית';
  const cards = progress.cards.length, album = progress.album.length;
  // a phone shows only the credits
  $('wallet').innerHTML = `<b>קרדיטים ${progress.credits}</b><span> · קלפי ידע ${cards} · אלבום ${album}</span>`;
  $('chapters').replaceChildren(...ALL_CHAPTERS.map((chapter, i) => {
    const first = STEPS.indexOf(chapter.steps[0]!);
    // a bonus region counts all its missions, a chapter its story
    const needed = chapter.steps.filter((s) => chapter.bonus || !s.optional);
    const count = needed.filter((s) => done[s.id]).length;
    const open = unlocked(done, progress.open, first);
    const b = button([chapter.id === regionId ? 'on' : count === needed.length ? 'done' : '', chapter.bonus ? 'bonus' : ''].join(' ').trim(), () => {
      const nextStep = chapter.steps.find((s) => !done[s.id]) ?? chapter.steps[0]!;
      choose(STEPS.indexOf(nextStep));
    }, tag('b', chapter.bonus ? `★ ${chapter.name}` : chapter.name), tag('small', open ? `${count}/${needed.length}` : '🔒'));
    b.disabled = !open;
    b.title = isBonus(chapter.id) ? (open ? 'אזור בונוס' : bonusNeed(done, chapter.id)) : `פרק ${i + 1}`;
    return b;
  }));
  $('campaign').replaceChildren(...STEPS.map((s, i) => ({ s, i })).filter(({ s }) => s.chapter === regionId).map(({ s, i }, n) => {
    const open = unlocked(done, progress.open, i);
    const b = button([i === selected ? 'on' : '', done[s.id] ? 'done' : '', s.optional ? 'side' : ''].join(' ').trim(), () => choose(i),
      tag('span', done[s.id] ? '✓' : open ? (s.optional ? '◆' : String(n + 1)) : '🔒'), tag('b', s.name), tag('small', s.note));
    b.disabled = !open;
    return b;
  }));
  const step = STEPS[selected]!;
  $('levels').hidden = !step.game;
  for (const b of $('levels').querySelectorAll<HTMLButtonElement>('button')) {
    const n = Number(b.dataset['level']) as Level;
    b.classList.toggle('on', n === level);
    if (step.game) b.querySelector('small')!.textContent = prize(n, step.game);
  }
  $('start').textContent = `${step.lesson ? 'לתדריך' : step.game ? 'למשחק' : 'למשימה'} עכשיו: ${step.name}`;
  ($('start') as HTMLButtonElement).disabled = !unlocked(done, progress.open, selected);
  renderPlanes();
  const won = paints(done);
  $('paints').hidden = !won.length;
  $('paints').replaceChildren(...[null, ...won].map((p) => button(progress.paint === (p?.colour ?? null) ? 'on' : '', () => {
    progress.paint = p?.colour ?? null;
    store.save(progress);
    view.paint(progress.paint);
    renderMenu();
  }, p ? p.paint : 'צבע רגיל')));
  $<HTMLInputElement>('open-all').checked = progress.open;
  menu.render();
}

/** The planes whose models exist, as the menu offers them. */
let hangar: number[] = [];

function renderPlanes(): void {
  const box = $('planes');
  box.hidden = $('plane-note').hidden = hangar.length < 2;
  box.replaceChildren(...hangar.map((i) => {
    const plane = PLANES[i]!, open = planeOpen(plane, progress.done, progress.open);
    const b = button(i === planeIndex ? 'on' : '', () => {
      progress.plane = plane.id;
      store.save(progress);
      void choosePlane(i).then(() => {
        view.paint(progress.paint);
        renderMenu();
      });
    }, open ? plane.name : `🔒 ${plane.name}`);
    b.disabled = !open;
    b.title = open ? '' : needText(plane.need);
    return b;
  }));
  const { load } = PLANES[planeIndex]!;
  const locked = hangar.map((i) => PLANES[i]!).find((p) => !planeOpen(p, progress.done, progress.open));
  $('plane-note').textContent = `חוסן ${load.hp} · טילים ${load.missiles} · פצצות ${load.bombs}`
    + (locked ? ` · ${locked.name}: ${needText(locked.need)}` : '');
}

/** Saves the step, pays its credits (sim/rewards.ts) and tells what it brought: credits and new planes. */
function finishStep(step: Step, value: number): string {
  const closed = hangar.map((i) => PLANES[i]!).filter((p) => !planeOpen(p, progress.done, progress.open));
  const before = progress.done[step.id] ?? 0;
  progress.done[step.id] = Math.max(value, before);
  const credits = stepReward(step, before, progress.done[step.id]!);
  progress.credits += credits;
  store.save(progress);
  if (playingWorld) world.refresh();
  const opened = closed.filter((p) => planeOpen(p, progress.done, progress.open));
  return (credits ? ` קיבלתם ${credits} קרדיטים.` : '') + (opened.length ? ` מטוס חדש בהאנגר: ${opened.map((p) => p.name).join(', ')}.` : '');
}

/** The card after a step: go on to the next one, or stay. */
function result(title: string, text: string, next: number, stay: [string, () => void]): void {
  setMode('over');
  $('result').hidden = false;
  $('result-title').textContent = title;
  $('result-text').textContent = text;
  const step = STEPS[next];
  $('result-next').hidden = !step;
  $('result-next').textContent = step ? `לצעד הבא: ${step.name}` : '';
  $('result-next').onclick = () => {
    if (!step) return;
    if (step.chapter !== regionId) {
      travel(step);
      return;
    }
    selected = next;
    level = 1;
    leave();
  };
  $('result-stay').textContent = stay[0];
  $('result-stay').onclick = stay[1];
}

function gameOver(game: GameId, score: number, rounds: number): void {
  const won = score >= passMark(rounds);
  const step = playing;
  let opened = '';
  const was = chapterDone(progress.done, regionId);
  if (won && step) {
    opened = finishStep(step, level);
    view.paint(progress.paint);
    sound.sfx('success');
    wandering = 0;
  }
  const text = `${score} מתוך ${rounds} נכונות. `
    + (won ? `זכיתם: ${prize(level, game)}.${opened}` : `צריך ${passMark(rounds)}. אפשר לנסות שוב בלי הגבלה.`);
  if (playingWorld && step) {
    // in the open world the card leads back into the air
    if (won) world.stepDone(step, was);
    setMode('away');
    const again = (n: Level) => () => {
      closeDialog();
      level = n;
      startGame(game);
    };
    showDialog({ who: STORY[step.id]?.brief[0]?.[0], title: won ? 'עברתם!' : 'כמעט', lines: [text], choices: [
      { label: 'חזרה לטיסה', primary: true, press: () => resumeWorld() },
      { label: 'לנסות שוב', press: again(level) },
      ...(won && level < 3 ? [{ label: `לרמה ${LEVEL_NAME[(level + 1) as Level]}`, small: prize((level + 1) as Level, game),
        press: again((level + 1) as Level) }] : []),
    ] });
    return;
  }
  result(won ? 'עברתם!' : 'כמעט', text, won && step ? STEPS.indexOf(step) + 1 : -1, ['לנסות שוב', () => startGame(game)]);
  if (!isFlying(game)) $('hud').hidden = true;
}

function missionDone(): void {
  const step = playing?.mission === mission.kind ? playing : null;
  const opened = step ? finishStep(step, 1) : '';
  const next = step ? STEPS.indexOf(step) + 1 : -1;
  const all = !!step && !step.optional && STEPS.every((s) => s.optional || progress.done[s.id]);
  result(all ? 'ניצחתם את הנחיל!' : 'המשימה הושלמה',
    `${mission.grade} זמן טיסה: ${Math.floor(mission.time / 60)} דקות ו-${Math.floor(mission.time % 60)} שניות.${opened}`,
    next < STEPS.length ? next : -1, ['להמשיך לטוס', () => setMode('fly')]);
}

const menu = new HangarMenu(room, {
  progress, region: regionId,
  save: () => store.save(progress),
  sfx: (name) => sound.sfx(name),
  plane: () => planeIndex,
  bought: () => tune(),
  fly: (id) => {
    sound.start();
    if (id === regionId) enterWorld();
    else location.search = address({ region: id, world: '1' });
  },
});

/** The world lends the plane, the screens and the progress through this. */
const host: Host = {
  progress,
  save: () => store.save(progress),
  sfx: (name) => sound.sfx(name),
  hud,
  assist: () => assist,
  touch,
  combat: () => combat,
  newCombat,
  setCombat: (c) => {
    if (!c) combatView.clear();
    combat = c;
  },
  freeFlight: () => mission.stage === 'free' && !gates,
  pause: () => setMode('away'),
  resume: () => resumeWorld(),
  lesson: (s) => {
    playing = s;
    openLesson(s);
  },
  game: (s, n) => {
    playing = s;
    level = n;
    startGame(s.game!);
  },
  finish: (s, value) => finishStep(s, value),
  pay: (credits) => {
    progress.credits += credits;
    store.save(progress);
  },
  land: () => {
    if (mission.stage !== 'free') return;
    mission.stage = 'return';
    pilot = newPilot();
    hud.toast(assist === 'easy' ? 'חוזרים לבסיס ונוחתים' : 'חזרו לבסיס ונחתו על המסלול', 3);
  },
  travel: (id) => {
    location.search = address({ region: id, world: '1' });
  },
};

function command(c: Command | 'gear'): void {
  if (c === 'mute') sound.toggle();
  if (c === 'keys') keys.toggle();
  if (mode === 'menu') return;
  if (c === 'camera') cameraMode = (cameraMode + 1) % 3;
  if (c === 'gear') input.gearDown = !input.gearDown;
  if (c === 'map' && playingWorld && mode === 'fly' && !gates) world.openMap(state);
  if (c === 'pause' && (mode === 'fly' || mode === 'pause')) setMode(mode === 'pause' ? 'fly' : 'pause');
  if (c === 'restart' && mode === 'fly' && !gates) {
    restartAfterCrash(mission);
    mission.crashes--;
    if (playingWorld) world.crashed();
    respawn();
  }
}

input.onCommand = command;
input.onPad = () => hud.toast('בקר משחק חובר', 2);
input.bindTouch($('stick'), $('knob'), $('lever'));
for (const b of document.querySelectorAll<HTMLButtonElement>('#buttons [data-cmd]')) {
  b.onclick = () => {
    command(b.dataset['cmd'] as Command | 'gear');
    b.blur();
  };
}
const brake = $('brake');
brake.onpointerdown = () => (input.brakeTouch = true);
brake.onpointerup = brake.onpointercancel = brake.onpointerleave = () => (input.brakeTouch = false);
/** The flying mode is chosen beside the take-off button, on the pause screen or at the radio: all three agree. */
function showAssist(): void {
  for (const b of document.querySelectorAll<HTMLButtonElement>('button[data-assist]')) {
    const on = b.dataset['assist'] === assist;
    b.classList.toggle('on', on);
    b.setAttribute('aria-pressed', String(on));
  }
  for (const note of document.querySelectorAll('.mode-note')) note.textContent = MODE_NOTE[assist];
}
for (const b of document.querySelectorAll<HTMLButtonElement>('button[data-assist]')) {
  b.onclick = () => {
    const was = assist;
    assist = b.dataset['assist'] as Assist;
    progress.assist = assist;
    store.save(progress);
    b.blur();
    sound.sfx('click');
    showAssist();
    // changed in the air, out of easy mode: wheels up and enough power, as easy mode looked after both
    if (mode === 'pause' && was === 'easy' && assist !== 'easy' && !state.onGround) {
      input.gearDown = false;
      input.throttle = Math.max(input.throttle, 0.7);
    }
    // the plane's speed bar shows the speed of the chosen handling
    menu.render();
  };
}
showAssist();
for (const b of $('levels').querySelectorAll<HTMLButtonElement>('button')) {
  b.onclick = () => {
    level = Number(b.dataset['level']) as Level;
    renderMenu();
  };
}
$<HTMLInputElement>('music').checked = sound.musicOn;
$<HTMLInputElement>('music').onchange = (e) => sound.setMusic((e.target as HTMLInputElement).checked);
// a hidden tab is a quiet one
document.addEventListener('visibilitychange', () => {
  if (document.hidden) sound.suspend();
  else if (mode !== 'pause') sound.wake();
});
// browsers let sound begin only after the player has done something
for (const first of ['pointerdown', 'keydown']) {
  addEventListener(first, () => {
    if (mode !== 'pause') sound.start();
  }, { once: true });
}
$<HTMLInputElement>('low-gfx').checked = low;
$<HTMLInputElement>('low-gfx').onchange = (e) => {
  progress.low = (e.target as HTMLInputElement).checked;
  store.save(progress);
  location.reload();
};
$<HTMLInputElement>('open-all').onchange = (e) => {
  progress.open = (e.target as HTMLInputElement).checked;
  store.save(progress);
  renderMenu();
};
for (const b of document.querySelectorAll<HTMLButtonElement>('#triggers button')) {
  const weapon = b.dataset['weapon'] as 'fire' | 'missile' | 'bomb' | 'rocket' | 'flare';
  b.onpointerdown = (e) => {
    e.preventDefault();
    input.touch[weapon] = true;
  };
  b.onpointerup = b.onpointercancel = b.onpointerleave = () => {
    if (weapon === 'fire') input.touch.fire = false;
  };
}
$<HTMLInputElement>('invert').onchange = (e) => (input.invert = (e.target as HTMLInputElement).checked);
$('fly').onclick = () => {
  sound.start();
  sound.sfx('click');
  $('fly').blur();
  enterWorld();
};
$('start').onclick = () => {
  sound.start();
  sound.sfx('click');
  $('start').blur();
  begin();
};
$('resume').onclick = () => setMode('fly');
$('to-base').onclick = () => {
  if (gates) {
    startGates(gates.game);
    return;
  }
  restartAfterCrash(mission);
  mission.crashes--;
  if (playingWorld) world.crashed();
  respawn();
  setMode('fly');
};
$('to-menu').onclick = () => leave();
document.addEventListener('visibilitychange', () => {
  if (document.hidden && mode === 'fly' && !auto) setMode('pause');
});

function resize(): void {
  renderer.setSize(innerWidth, innerHeight);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
addEventListener('resize', resize);
resize();

/** The test pilot in the open world: take-off and landing as before, then toward the world's goal. */
function autoWorld(): Controls {
  if (mission.stage !== 'free') return autopilot(pilot, state, mission, params, combat ?? undefined);
  const { ring, foes } = world.auto(state.pos);
  const route = { ...mission, stage: foes ? 'combat' : 'rings', next: 0, rings: [ring] } as Mission;
  return autopilot(pilot, state, route, params, foes ?? undefined);
}

function simulate(dt: number): void {
  controls = input.read(dt);
  accumulator = Math.min(accumulator + dt * warp, 0.05 * warp + 0.05);
  const h = 1 / 120;
  let weapons: Weapons = input.weapons();
  const before = new Vector3();
  while (accumulator >= h && mode === 'fly') {
    accumulator -= h;
    if (auto) {
      // in the ring games the test pilot is simply told where the right rings are
      const route = gates ? { ...mission, stage: 'rings' as const, next: gates.next, rings: gates.stations.map((s) => ({
        pos: s.gates.find((x) => x.ok)!.pos, normal: new Vector3(0, 0, -1), radius: 30, label: '' })) } : mission;
      controls = playingWorld && !gates ? autoWorld() : autopilot(pilot, state, route, params, combat ?? undefined);
      if (combat) weapons = autoWeapons(state, combat);
      input.throttle = controls.throttle;
      input.gearDown = controls.gearDown;
    }
    before.copy(state.pos);
    let physics = assist, aim: Vector3 | undefined;
    // a mission that flies the plane itself for a while (landing on the carrier in easy mode, or the test pilot)
    const flown = playingWorld && !gates && mission.stage === 'free' ? world.pilot(state, params, auto ? null : controls) : null;
    if (flown) {
      controls = flown;
      physics = 'beginner';
      input.throttle = controls.throttle;
      input.gearDown = controls.gearDown;
    } else if (assist === 'easy' && !auto && !gates) {
      const help = takeover(pilot, state, mission, params, combat ?? undefined);
      if (help) {
        // taking off and landing: the game flies, with the handling its pilot knows
        controls = help.controls;
        physics = 'beginner';
        input.throttle = controls.throttle;
        input.gearDown = controls.gearDown;
      } else {
        if (helping === 'takeoff') {
          input.throttle = 0.65;
          input.gearDown = false;
          hud.toast('עכשיו אתם הטייסים: חצים לפנות ולעלות', 3.5);
        }
        aim = playingWorld ? world.aim(state.pos) : goal(mission, combat, state.pos);
      }
      helping = help?.phase ?? null;
    }
    const fighting = physics === 'easy' && !!combat && alive(combat).length > 0;
    step(state, controls, fighting ? battleParams(params) : params, physics, h, aim);
    if (gates && stepGates(gates, before, state.pos, RING_RADIUS * gateView.scale)) {
      const passed = gates.stations[gates.next - 1]!;
      const right = gates.last !== 'miss' && !!gates.last?.ok;
      sound.sfx(right ? 'ring' : 'warn');
      hud.toast(explain(passed, gates.last!), right ? 1.4 : 3.2);
      if (finished(gates)) resultIn = 2.5;
    }
    // the test pilot lets the crate go when the prompt says so
    const drop = playingWorld && world.dropping && (weapons.bomb || (auto && !!world.hint(state)));
    if (combat) {
      stepCombat(combat, state, weapons, assist, h);
      combatEvents(combat);
    }
    // one press, one missile, bomb or crate
    weapons = { fire: weapons.fire, missile: false, bomb: false, rocket: false, flare: false };
    if (playingWorld && !gates) {
      world.tick(before, state, h, drop);
      if (mode !== 'fly') break;
    }
    resumeStage(mission);
    const event = updateMission(mission, state, params, h, combat ?? undefined);
    if (event === 'wave') {
      sound.sfx('warn');
      hud.toast(mission.waves[mission.wave - 1]!.title, 3);
    }
    if (event === 'area-clear') {
      sound.sfx('success');
      hud.toast('השמיים נקיים! חזרו לנחות', 4);
    }
    if (event === 'ring') {
      sound.sfx('ring');
      hud.toast(`עברתם ${mission.next} מתוך ${mission.rings.length}`, 1.4);
    }
    if (event === 'airborne') {
      if (assist !== 'pro') hud.toast('המראה מעולה!');
      else {
        hud.toast(touch ? 'מצב מתקדם: סטיק לצד מגלגל את המטוס, ומשיכה ארוכה למעלה עושה לולאה'
          : 'מצב מתקדם: החזיקו ← או → לגלגול, והחזיקו ↑ בגובה ללולאה', 6);
      }
    }
    if (event === 'rings-done') {
      sound.sfx('success');
      hud.toast('עברתם בכל הטבעות!');
    }
    if (event === 'done') {
      sound.sfx('success');
      hud.toast(mission.grade, 3);
      // in the open world a landing is a stop at the base: repaired, then up again
      if (playingWorld) relaunch = 3;
      else resultIn = 3;
    }
    if (state.landed) {
      sound.sfx('touchdown');
      if (event === 'touchdown') hud.toast(mission.grade);
    }
    if (state.crashed) {
      mode = 'crash';
      crashTime = 4;
      sound.sfx('crash');
      effects.crash(state.pos.clone());
      view.root.visible = false;
      $('crash-title').textContent = {
        ground: 'פגעתם בקרקע', water: 'נחתתם במים', hard: 'נחיתה חזקה מדי', gear: 'שכחתם לפתוח גלגלים',
        building: 'פגעתם במבנה', shot: 'המטוס נפגע',
      }[state.crashed];
      $('crash').hidden = false;
    }
  }
}

function combatEvents(c: Combat): void {
  for (const ev of c.events) {
    combatView.event(ev, state.pos);
    if (ev.type === 'gun' || ev.type === 'missile' || ev.type === 'bomb' || ev.type === 'hit') sound.sfx(ev.type);
    if (ev.type === 'rocket') sound.sfx('missile');
    if (ev.type === 'flare') sound.sfx('pickup');
    if (ev.type === 'decoyed') hud.toast('הטיל נמשך אל הנורים!', 1.8);
    if (ev.type === 'enemy-fire') sound.sfx('enemy');
    if (ev.type === 'explosion') {
      const loud = Math.max(0, 1 - state.pos.distanceTo(ev.pos) / 2600);
      if (loud > 0.05) sound.sfx('boom', loud);
    }
    if (ev.type === 'incoming') sound.sfx('warn');
    if (ev.type === 'no-target') hud.toast('אין מטרה לפניכם. פנו אל הנקודה האדומה במפה', 1.8);
    if (ev.type === 'hurt') {
      sound.sfx('hurt');
      damageFlash = 1;
    }
    if (ev.type === 'kill') hud.toast(`${ENEMIES[ev.kind].name} נוטרל`, 1.3);
    // identification: a shot held back at one of ours, a stray round on a shield, a disguise that drops
    if (ev.type === 'friendly' && c.iff) {
      sound.sfx('warn');
      hud.toast(`הירי נעצר. ${why(c.iff.rule, ev.ip)}`, 3.6);
    }
    if (ev.type === 'shield') {
      combatView.shield(ev.pos);
      hud.toast('המגן של הממסר שלנו עצר את הכדורים', 1.8);
    }
    if (ev.type === 'unmasked' && c.iff) {
      sound.sfx('success');
      hud.toast(`נחשף! ${why(c.iff.rule, ev.ip)}`, 3.6);
    }
    if (ev.type === 'pickup') {
      sound.sfx('pickup');
      hud.toast(ev.kind === 'repair' ? 'תיקון!' : 'תחמושת!', 1.5);
    }
    if (ev.type === 'rearm') {
      sound.sfx('pickup');
      hud.toast('צוות הקרקע תיקן וחימש', 2.5);
    }
  }
  c.events.length = 0;
}

/** After a long time in the air without learning, the fuel runs out and the next lesson opens. Nothing is lost:
 *  in the open world the plane is back where it was after the lesson, and a running mission is never cut off. */
function lessonClock(dt: number): void {
  if (auto || gates) return;
  if (playingWorld && world.task) return;
  const index = playingWorld ? STEPS.findIndex((s) => !!s.lesson && !progress.done[s.id])
    : STEPS.findIndex((s) => s.chapter === regionId && !!s.lesson);
  const lesson = STEPS[index];
  if (!lesson || progress.done[lesson.id]) return;
  // the next lesson is here (in the open world it may come early: learning is never locked), or open in another region
  const here = lesson.chapter === regionId;
  if (!(playingWorld ? here || unlocked(progress.done, progress.open, index) : unlocked(progress.done, progress.open, index))) return;
  const before = wandering;
  wandering += dt;
  if (before < 600 && wandering >= 600) hud.toast('הדלק אוזל: בעוד שתי דקות חוזרים לתדריך', 5);
  if (wandering < 720) return;
  wandering = 0;
  selected = index;
  playing = lesson;
  if (here) openLesson(lesson);
  else location.search = address({ region: lesson.chapter, world: '1', lesson: '1' });
}

function placeCamera(dt: number): void {
  if (mode === 'menu') {
    const a = clock * 0.12 + 2.5;
    const wide = innerWidth > innerHeight;
    const r = 20 * view.reach;
    camera.position.set(state.pos.x + Math.sin(a) * r, state.pos.y + 4.5 * view.reach, state.pos.z + Math.cos(a) * r);
    camera.up.set(0, 1, 0);
    camera.lookAt(state.pos.x, state.pos.y + (wide ? 0.4 : -5), state.pos.z);
    // keep the plane clear of the menu panel, which sits on the right
    camera.setViewOffset(innerWidth, innerHeight, wide ? innerWidth * 0.22 : 0, 0, innerWidth, innerHeight);
    camera.fov = 48;
  } else {
    // on a tall phone keep the plane above the instruments
    if (touch && innerHeight > innerWidth) {
      camera.setViewOffset(innerWidth, innerHeight, 0, innerHeight * (combat ? 0.17 : 0.13), innerWidth, innerHeight);
    } else camera.clearViewOffset();
    const a = angles(state.quat);
    // calm camera in easy mode: the horizon stays level and the view follows softly, so nobody gets dizzy
    const calm = assist === 'easy';
    const follow = assist === 'pro' ? state.quat : new Quaternion();
    if (assist !== 'pro') setAngles(follow, a.heading, a.pitch * (calm ? 0.3 : 0.75), calm ? 0 : a.bank * 0.35);
    if (mode !== 'crash') camQuat.slerp(follow, 1 - Math.exp(-dt * (calm ? 2.4 : 4.5) * warp));
    const inside = cameraMode === 2 && mode !== 'crash';
    view.root.visible = !inside && !state.crashed;
    if (inside) {
      camera.position.copy(view.cockpit).applyQuaternion(state.quat).add(state.pos);
      camera.quaternion.copy(state.quat);
      if (input.lookBack) camera.rotateY(Math.PI);
    } else {
      const distance = calm ? (cameraMode === 0 ? 25 : 42) : (cameraMode === 0 ? 17 : 32) + state.speed * 0.025;
      const back = input.lookBack ? -1 : 1;
      const above = calm ? (cameraMode === 0 ? 7.5 : 13) : cameraMode === 0 ? 4 : 8;
      const offset = new Vector3(0, above, distance * back).multiplyScalar(view.reach).applyQuaternion(camQuat);
      camera.position.copy(state.pos).add(offset);
      const floor = Math.max(heightAt(camera.position.x, camera.position.z), 0) + 1.5;
      camera.position.y = Math.max(camera.position.y, floor);
      camera.up.set(0, 1, 0).applyQuaternion(camQuat);
      camera.lookAt(new Vector3(0, 1.6, -14 * back).applyQuaternion(camQuat).add(state.pos));
    }
    // the view widens with speed; in easy mode only a little, and only when flying fast
    const wider = calm ? Math.min(10, Math.max(0, state.speed - 70) * 0.13) : Math.min(18, Math.max(0, state.speed - 35) * 0.16);
    camera.fov = (calm ? 56 : 58) + wider + (innerHeight > innerWidth ? 14 : 0);
  }
  // in the cockpit the horizon sits above the middle, leaving room for the instrument panel
  if (cameraMode === 2 && mode !== 'menu' && mode !== 'crash') {
    camera.setViewOffset(innerWidth, innerHeight, 0, innerHeight * 0.14, innerWidth, innerHeight);
  }
  if (combatView.shake > 0 && mode !== 'menu' && assist !== 'easy') {
    const power = combatView.shake * combatView.shake * 0.9;
    camera.position.x += (Math.random() - 0.5) * power;
    camera.position.y += (Math.random() - 0.5) * power;
  }
  camera.near = cameraMode === 2 && mode !== 'menu' ? 1 : 2;
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
}

/** Several seconds of slow frames: lighten the picture now, and build the whole world lighter from the next visit. */
function watchSpeed(dt: number): void {
  if (low || auto || progress.low !== null || query.has('q') || clock < 8 || document.hidden) return;
  strain = fps < 32 ? strain + dt : Math.max(0, strain - dt * 2);
  if (strain < 5) return;
  low = true;
  progress.low = true;
  store.save(progress);
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1));
  environment.lighten();
  resize();
  $<HTMLInputElement>('low-gfx').checked = true;
  hud.toast('המחשב מתקשה: עברנו לגרפיקה קלה', 4);
}

/** What the soundtrack should fit: learning is quiet, battles drive, the mother ship has its own music. */
function mood(): Mood {
  if (!$('lesson').hidden || !$('arcade').hidden || !$('dialog').hidden || gates) return 'calm';
  if (mode === 'menu') return 'menu';
  const foes = combat ? alive(combat) : [];
  return foes.some((e) => e.kind === 'boss') ? 'boss' : foes.length ? 'combat' : 'flight';
}

let last = performance.now();
function frame(now: number): void {
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  fps += (1 / Math.max(dt, 0.001) - fps) * 0.05;
  if (mode !== 'pause') clock += dt;
  if (mode === 'fly') {
    simulate(dt);
    lessonClock(dt);
    watchSpeed(dt);
  }
  if (resultIn > 0 && mode === 'fly' && (resultIn -= dt * warp) <= 0 && (!auto || playingWorld)) {
    if (gates) gameOver(gates.game, gates.score, gates.stations.length);
    else missionDone();
  }
  if (relaunch > 0 && mode === 'fly' && (relaunch -= dt * warp) <= 0 && mission.stage === 'done') {
    mission.stage = 'throttle';
    pilot = newPilot();
    hud.toast(assist === 'easy' ? 'ממריאים שוב' : 'מוכנים להמראה', 2.5);
  }
  if (mode === 'crash' && (crashTime -= dt * warp) <= 0) {
    restartAfterCrash(mission);
    if (playingWorld) world.crashed();
    respawn();
    // some missions start again in the air near where they happen
    const again = playingWorld ? world.restart() : null;
    if (again) spawnAir(again[0], again[1]);
    mode = 'fly';
  }
  if (mode !== 'pause' && mode !== 'over') {
    view.update(state, controls, dt);
    effects.update(dt);
    if (combat) combatView.update(combat, dt * Math.min(warp, 4), clock);
    damageFlash = Math.max(0, damageFlash - dt * 2.2);
    $('damage').style.opacity = String(damageFlash);
    if (combat && combat.lock >= 1 && !wasLocked) sound.sfx('lock');
    wasLocked = !!combat && combat.lock >= 1;
  }
  placeCamera(dt);
  terrain.update(state.pos.x, state.pos.z, warp > 1 ? 3 : 1);
  environment.update(state.pos, camera.position, clock);
  decor.update(camera.position, dt);
  traffic.update(clock, mode === 'pause' ? 0 : dt, !combat && !gates);
  rings.update(mission.next, mode !== 'menu' && mission.stage !== 'done' && mission.stage !== 'return'
    && mission.stage !== 'rollout', clock);
  if (playingWorld) world.frame(dt, camera, state, clock, mode === 'fly' || mode === 'crash');
  if (mode !== 'menu') {
    if (gates) hud.heading(`${GAMES[gates.game].name} · ${LEVEL_NAME[gates.level]}`, GAMES[gates.game].how);
    else if (!playingWorld) hud.objective(mission, touch, combat, assist === 'easy');
    else if (mission.stage !== 'free' && !world.task) {
      // taking off or landing in the open world: the flight's own instructions and marker
      hud.objective(mission, touch, combat, assist === 'easy');
      hud.goal = undefined;
    }
    if (gates) {
      hud.goal = { pos: null, label: '' };
      hud.marks = [];
    }
    if (!playingWorld) hud.marks = [];
    hud.update(state, mission, camera, input.gearDown, input.throttle, params.gearHeight, dt, combat);
    keys.update((code) => input.pressed(code), input.invert, !!combat || (playingWorld && world.dropping), assist === 'easy',
      { rockets: !!combat?.arms.rockets, flares: !!combat?.arms.flares }, assist === 'pro');
    keys.hint(state, mission, combat, params, input.invert, input.gearDown, assist === 'easy', playingWorld ? world.hint(state) : null);
    if (state.warning && state.warning !== warned) sound.sfx('warn');
    warned = state.warning;
  }
  gateView.update(mode === 'menu' ? null : gates, camera);
  document.body.classList.toggle('gating', !!gates && mode !== 'menu');
  sound.fly(state.throttle, state.speed, mode === 'fly' || mode === 'crash');
  if (mode === 'menu') sound.fly(0, 0, false);
  sound.score(mood(), regionId);
  if (mode === 'menu') {
    // the menu is the hangar: its own small scene, its own light, nothing of the world is drawn
    room.update(dt);
    renderer.toneMappingExposure = 0.85;
    renderer.render(room.scene, room.camera);
    renderer.toneMappingExposure = 0.55;
  } else renderer.render(scene, camera);
  const triangles = renderer.info.render.triangles, calls = renderer.info.render.calls;
  const lookingOut = cameraMode === 2 && mode !== 'menu' && !state.crashed && !input.lookBack;
  if (lookingOut) cockpit.render(renderer, camera, state, combat, SUN_DIR, controls.roll, controls.pitch, dt);
  const dropping = playingWorld && world.dropping;
  $('triggers').hidden = !combat && !dropping;
  $('triggers').classList.toggle('drop', dropping && !combat);
  $('triggers').querySelector('[data-weapon=bomb]')!.textContent = dropping && !combat ? 'ארגז' : 'פצצה';
  $('triggers').querySelector<HTMLElement>('[data-weapon=rocket]')!.hidden = !combat?.rockets;
  $('triggers').querySelector<HTMLElement>('[data-weapon=flare]')!.hidden = !combat?.flares;
  $('mapbtn').hidden = !playingWorld || !!gates;
  // in the cockpit the same numbers are on the screens in front of the pilot
  document.body.classList.toggle('inside', lookingOut && cockpit.ready);
  Object.assign(window, { __fs: {
    mode, stage: mission.stage, next: mission.next, crashes: mission.crashes, speed: state.speed,
    pos: state.pos.toArray(), fps: Math.round(fps), calls, tris: triangles, grade: mission.grade,
    wave: mission.wave, gate: gates?.next ?? -1, score: gates?.score ?? 0, region: regionId, kills: combat?.kills ?? 0,
    hp: combat ? Math.round(combat.hp) : 100, credits: progress.credits,
    world: playingWorld ? world.state() : null, song: sound.music.now,
  } });
  requestAnimationFrame(frame);
}

async function boot(): Promise<void> {
  const models = await modelList();
  const available = PLANES.map((p, i) => ({ p, i })).filter(({ p }) => p.id in models);
  hangar = available.map(({ i }) => i);
  const saved = available.find(({ p }) => p.id === progress.plane && planeOpen(p, progress.done, progress.open));
  const first = available.find(({ p }) => p.id === query.get('plane')) ?? saved ?? available[0];
  await choosePlane(first?.i ?? 0);
  world = new OpenWorld(scene, host, regionId);
  await Promise.all([combatView.load(), cockpit.load(), world.load(low)]);
  view.paint(progress.paint);
  // a mission picked in the log opens the log
  await room.load();
  setMode('menu');
  // a mission picked in the log opens the briefing board
  if (query.has('step')) menu.go('brief');
  const at = query.get('at')?.split(',').map(Number);
  if (query.has('world')) {
    const task = query.get('task');
    enterWorld(task, !task && !at && !query.has('card'));
    // for checks: in the air at x, metres above the ground, z, flying toward heading (degrees)
    const card = world.world.cards.find((c) => c.id === query.get('card'));
    if (card) spawnAir(card.pos.clone().add(new Vector3(0, 0, 500)), card.pos);
    else if (at && !task) {
      const [x = 0, agl = 200, z = 0, heading = 0] = at, from = place([x, agl, z]);
      const a = (heading * Math.PI) / 180;
      spawnAir(from, from.clone().add(new Vector3(-Math.sin(a), 0, -Math.cos(a)).multiplyScalar(100)));
    }
    const lesson = STEPS.find((s) => s.chapter === regionId && s.lesson);
    if (query.has('lesson') && lesson) host.lesson(lesson);
  } else if (auto && query.has('gates')) {
    level = (Number(query.get('gates')) || 1) as Level;
    startGates(query.get('game') === 'junction21' ? 'junction21' : 'rings17');
  } else if ((auto && !query.has('menu')) || at) {
    takeOff(kind);
    if (at) {
      const [x = 0, y = 400, z = 0, heading = 0] = at;
      state = spawnInAir(x, y, z, (heading * Math.PI) / 180);
      input.throttle = 0.7;
      input.gearDown = false;
      mission.stage = 'rings';
      setAngles(camQuat, (heading * Math.PI) / 180, 0, 0);
    }
  }
  terrain.update(state.pos.x, state.pos.z, 40);
  $('loading').hidden = true;
  requestAnimationFrame(frame);
}

void boot();
