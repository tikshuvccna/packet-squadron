/** Three versions of one aircraft, same camera, same light.
 *  ?vs=gpt compares my Blender fighter with the one GPT built. Extra: &only=0|1, &pose=1 deflects every moving part,
 *  &gear=up retracts the wheels. */
import {
  ACESFilmicToneMapping, Color, DirectionalLight, Group, Mesh, Object3D, PCFShadowMap, PerspectiveCamera,
  PlaneGeometry, PMREMGenerator, Scene, ShadowMaterial, Vector3, WebGLRenderer,
} from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { buildJetCode } from './jetCode';
import { buildJetSimple } from './jetSimple';

const renderer = new WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = ACESFilmicToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = PCFShadowMap;
document.body.prepend(renderer.domElement);
const environment = new PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.03).texture;
const camera = new PerspectiveCamera(34, 1, 0.1, 500);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 0, 0);
controls.autoRotate = true;
controls.autoRotateSpeed = 1.6;
controls.enablePan = false;

function stage(model: Group): Scene {
  const scene = new Scene();
  scene.background = new Color('#8ea3b8');
  scene.environment = environment;
  scene.environmentIntensity = 0.75;
  const sun = new DirectionalLight('#fff0d8', 2.2);
  sun.position.set(14, 22, 8);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14 });
  sun.shadow.normalBias = 0.03;
  const floor = new Mesh(new PlaneGeometry(120, 120), new ShadowMaterial({ opacity: 0.22 }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -1.92;
  floor.receiveShadow = true;
  scene.add(sun, floor, model);
  return scene;
}

function stats(model: Group): { triangles: number; meshes: number } {
  let triangles = 0, meshes = 0;
  model.traverse((o) => {
    if (!(o instanceof Mesh) || !o.visible) return;
    meshes++;
    triangles += (o.geometry.index?.count ?? o.geometry.getAttribute('position').count) / 3;
  });
  return { triangles: Math.round(triangles), meshes };
}

const scenes: Scene[] = [];
function show(i: number, id: string, model: Group, ms: number): void {
  scenes[i] = stage(model);
  const s = stats(model);
  document.getElementById(id)!.textContent = `${s.triangles.toLocaleString()} משולשים · ${s.meshes} חלקי ציור · ${ms} מילישניות`;
  Object.assign(window, { [`__stats${i}`]: { ...s, ms } });
}

const query = new URLSearchParams(location.search);
const versusGpt = query.get('vs') === 'gpt';
const only = query.has('only') ? Number(query.get('only')) : null;
const VIEWS: Record<string, [number, number, number]> = {
  front: [14, 6, -24], side: [30, 1, 0], top: [0, 31, 0.1], rear: [13, 7, 25], close: [7, 3.4, -9],
  below: [12, -14, -14], tail: [9, 4.5, 14], gear: [10, -1.6, -3], nose: [0.01, 1.2, -26], back: [0.01, 1.5, 26],
  gearfront: [0.01, -1.0, -13], surfaces: [10, 9, 15], gearleft: [-10, -1.6, -3], gearq: [6, -1.6, -8],
};
const TARGETS: Record<string, [number, number, number]> = {
  close: [0, 0.2, -2.6], tail: [0, 0.6, 5.2], gear: [0, -0.9, -0.5], gearfront: [0, -0.9, 0], surfaces: [0, 0.2, 2.5],
  gearleft: [0, -0.9, -0.5], gearq: [0, -0.9, -0.5],
};
function view(name: string): void {
  controls.autoRotate = name === 'spin';
  const p = VIEWS[name] ?? [19, 7, -23];
  camera.position.set(...p);
  controls.target.copy(new Vector3(...(TARGETS[name] ?? [0, 0, 0])));
  document.querySelectorAll<HTMLButtonElement>('#bar button')
    .forEach((b) => b.classList.toggle('on', b.dataset['view'] === name));
}
document.querySelectorAll<HTMLButtonElement>('#bar button').forEach((b) => (b.onclick = () => view(b.dataset['view']!)));
view(query.get('view') ?? 'spin');

function frame(): void {
  renderer.setSize(innerWidth, innerHeight, false);
  renderer.domElement.style.width = '100%';
  renderer.domElement.style.height = '100%';
  controls.update();
  const tall = innerHeight >= innerWidth;
  const count = only !== null ? 1 : versusGpt ? 2 : 3;
  const w = tall ? innerWidth : innerWidth / count, h = tall ? innerHeight / count : innerHeight;
  camera.aspect = w / h;
  // narrow columns: widen the view so the whole aircraft stays inside
  camera.zoom = Math.min(1, camera.aspect * 1.15);
  camera.updateProjectionMatrix();
  renderer.setScissorTest(true);
  (only !== null ? [scenes[only]!] : scenes).forEach((scene, i) => {
    const x = tall ? 0 : i * w, y = tall ? innerHeight - (i + 1) * h : 0;
    renderer.setViewport(x, y, w - (tall ? 0 : 2), h - (tall ? 2 : 0));
    renderer.setScissor(x, y, w - (tall ? 0 : 2), h - (tall ? 2 : 0));
    renderer.render(scene, camera);
  });
  requestAnimationFrame(frame);
}

/** Deflect surfaces and retract gear to prove the pivots are right. */
function pose(model: Object3D): void {
  const turn = (name: string, angle: number) => model.getObjectByName(name)?.rotateX(angle);
  if (query.has('pose')) {
    for (const n of ['AileronL', 'FlapL', 'FlapR']) turn(n, 0.55);
    turn('AileronR', -0.55);
    for (const n of ['ElevatorL', 'ElevatorR']) turn(n, -0.45);
    turn('Rudder', 0.5);
  }
  if (query.get('gear') === 'up') for (const n of ['GearF', 'GearL', 'GearR']) turn(n, -1.45);
}

async function loadGlb(i: number, id: string, url: string): Promise<void> {
  const start = performance.now();
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url);
  gltf.scene.traverse((o) => {
    if (o.name.startsWith('Afterburner')) o.visible = false;
    if (o instanceof Mesh) {
      o.castShadow = o.receiveShadow = true;
      if (o.material.name === 'Glass') Object.assign(o.material, { transparent: true, opacity: 0.4, depthWrite: false });
    }
  });
  pose(gltf.scene);
  show(i, id, gltf.scene, Math.round(performance.now() - start));
}

async function boot(): Promise<void> {
  const labels = [...document.querySelectorAll<HTMLElement>('#labels div')];
  if (versusGpt) {
    labels[0]!.querySelector('b')!.textContent = 'המטוס שלי';
    labels[1]!.querySelector('b')!.textContent = 'המטוס של GPT';
    labels[2]!.remove();
    document.body.classList.add('two');
    await Promise.all([loadGlb(0, 'info-a', 'compare/jet_blender.glb'),
      loadGlb(1, 'info-b', 'assets/models/plane_fighter.glb')]);
  } else {
    let t = performance.now();
    const code = buildJetCode();
    show(1, 'info-b', code, Math.round(performance.now() - t));
    t = performance.now();
    const simple = buildJetSimple();
    show(2, 'info-c', simple, Math.round(performance.now() - t));
    await loadGlb(0, 'info-a', 'compare/jet_blender.glb');
  }
  if (only !== null) {
    labels.forEach((l, i) => (l.hidden = i !== only));
    document.getElementById('labels')!.style.gridTemplateColumns = '1fr';
    document.getElementById('labels')!.style.gridTemplateRows = 'auto';
  }
  Object.assign(window, { __ready: true });
  frame();
}

void boot();
