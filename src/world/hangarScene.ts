/** The hangar the menu stands in: its own small scene with its own lights, drawn instead of the world while the menu is
 *  open (so the outside world costs nothing there). The camera glides between the stations; the DOM panels are in
 *  ui/hangarMenu.ts. Models are the game's own (hangar, map table, boards, racks, crew). */
import {
  AdditiveBlending, BoxGeometry, CanvasTexture, Color, CylinderGeometry, DirectionalLight, Group, HemisphereLight, Mesh,
  MeshBasicMaterial, MeshStandardMaterial, Object3D, PerspectiveCamera, PlaneGeometry, PMREMGenerator, PointLight, Raycaster,
  Scene, SphereGeometry, SpotLight, SRGBColorSpace, Vector2, Vector3, WebGLRenderer, WireframeGeometry, LineSegments,
  LineBasicMaterial, Texture,
} from 'three';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { loadModel } from './assets';

export type Station = 'home' | 'plane' | 'rack' | 'bench' | 'map' | 'brief' | 'radio' | 'photo';

interface Shot { target: Vector3; from: Vector3; radius: number }

/** The doors are at -z; the plane stands in the middle with its nose to them. */
export const STAND = new Vector3(0, 0, 1.5);

/** Where the camera looks and from which side, and how big the thing is (it is fitted to the free part of the screen). */
const SHOTS: Record<Station, Shot> = {
  home: { target: new Vector3(0, 2, 2.2), from: new Vector3(-0.45, 0.3, -1), radius: 8.2 },
  plane: { target: new Vector3(0, 1.6, 1.5), from: new Vector3(0.75, 0.32, -0.75), radius: 7 },
  rack: { target: new Vector3(-13.2, 1.1, -3), from: new Vector3(1, 0.42, -0.25), radius: 3.1 },
  bench: { target: new Vector3(14.2, 1.2, -2.2), from: new Vector3(-1, 0.4, -0.15), radius: 3.4 },
  map: { target: new Vector3(-9, 1.9, 11), from: new Vector3(0.55, 0.5, -0.85), radius: 3.4 },
  brief: { target: new Vector3(0, 1.8, 15.2), from: new Vector3(0, 0.12, -1), radius: 2.9 },
  radio: { target: new Vector3(9.5, 1.3, 12), from: new Vector3(-0.45, 0.35, -1), radius: 2.4 },
  photo: { target: new Vector3(17.6, 1.9, 7), from: new Vector3(-1, 0.1, -0.12), radius: 2.6 },
};

export const STATIONS: Station[] = ['plane', 'rack', 'bench', 'map', 'brief', 'radio', 'photo'];

const smooth = (t: number) => t * t * (3 - 2 * t);
/** The hangar's furniture is drawn a little large, so the people are too. */
const CREW = 1.18;

/** A board screen: a canvas the menu draws on (mission log, photos). */
export class Board {
  readonly canvas = document.createElement('canvas');
  readonly texture: CanvasTexture;
  constructor(w = 1024, h = 640) {
    this.canvas.width = w;
    this.canvas.height = h;
    this.texture = new CanvasTexture(this.canvas);
    this.texture.colorSpace = SRGBColorSpace;
    this.texture.anisotropy = 4;
    // the board models carry glTF texture coordinates
    this.texture.flipY = false;
  }
  get g(): CanvasRenderingContext2D {
    return this.canvas.getContext('2d')!;
  }
  done(): void {
    this.texture.needsUpdate = true;
  }
}

export class HangarScene {
  readonly scene = new Scene();
  readonly camera = new PerspectiveCamera(46, 1, 0.2, 260);
  readonly brief = new Board();
  readonly photo = new Board();
  /** Things the pointer can pick, by station. */
  private pickable: [Object3D, Station][] = [];
  private globe = new Group();
  private stand = new Group();
  private plane: Object3D | null = null;
  private from = new Vector3();
  private to = new Vector3();
  private look = new Vector3();
  private lookFrom = new Vector3();
  private lookTo = new Vector3();
  private t = 1;
  private ray = new Raycaster();
  station: Station = 'home';
  /** The middle of the free part of the screen, and its size (the panels cover the rest). */
  free = { x: 0.5, y: 0.5, w: 1, h: 1 };
  private spin = 0;

  constructor(renderer: WebGLRenderer, private light: boolean) {
    const pmrem = new PMREMGenerator(renderer);
    this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    this.scene.environmentIntensity = 0.55;
    pmrem.dispose();
    this.scene.background = new Color('#9fb8cc');
    this.scene.add(new HemisphereLight('#dfe9f5', '#4a3b2c', 0.9));
    // daylight through the open doors
    const day = new DirectionalLight('#fff0d8', 1.4);
    day.position.set(-6, 14, -30);
    day.target.position.set(0, 0, 4);
    this.scene.add(day, day.target);
    // warm work lamps under the roof
    const lamp = (x: number, z: number, power: number, shadow = false) => {
      const s = new SpotLight('#ffd9a8', power, 34, 0.75, 0.6, 1.4);
      s.position.set(x, 12.5, z);
      s.target.position.set(x, 0, z);
      if (shadow && !light) {
        s.castShadow = true;
        s.shadow.mapSize.set(1024, 1024);
        s.shadow.bias = -0.0006;
        s.shadow.camera.near = 4;
        s.shadow.camera.far = 20;
      }
      this.scene.add(s, s.target);
    };
    lamp(0, 2, 260, true);
    lamp(-12, -2, 120);
    lamp(12, -2, 120);
    lamp(-6, 12, 120);
    lamp(8, 12, 120);
    this.stand.position.copy(STAND);
    this.scene.add(this.stand);
    this.camera.position.set(-8, 6, -14);
    this.lookTo.copy(SHOTS.home.target);
    this.look.copy(this.lookTo);
    this.to.copy(this.cameraFor('home'));
    this.from.copy(this.to);
  }

  async load(): Promise<void> {
    const place = async (id: string, x: number, z: number, turn = 0, station: Station | null = null, scale = 1, y = 0) => {
      const m = await loadModel(id);
      if (!m) return null;
      m.position.set(x, y, z);
      m.rotation.y = turn;
      m.scale.setScalar(scale);
      if (this.light) m.traverse((o) => (o.castShadow = false));
      this.scene.add(m);
      if (station) this.pickable.push([m, station]);
      return m;
    };
    const hangar = await place('hangar', 0, 0);
    hangar?.traverse((o) => {
      if (o.name.startsWith('Col_')) o.visible = false;
      o.castShadow = false;
    });
    // the turning stand under the plane
    const disc = new Mesh(new CylinderGeometry(7.4, 7.6, 0.18, 48),
      new MeshStandardMaterial({ color: '#2b3440', metalness: 0.6, roughness: 0.35 }));
    disc.position.y = 0.24;
    disc.receiveShadow = true;
    const rim = new Mesh(new CylinderGeometry(7.62, 7.62, 0.06, 48, 1, true),
      new MeshBasicMaterial({ color: '#ffb83d' }));
    rim.position.y = 0.32;
    this.stand.add(disc, rim);
    this.pickable.push([disc, 'plane']);

    await Promise.all([
      // the weapon rack, with what it holds laid on it
      place('ammo_rack', -14.6, -3.8, Math.PI / 2, 'rack'),
      place('ammo_rack', -14.6, -0.6, Math.PI / 2, 'rack'),
      place('msl_air', -14.6, -3.8, 0, 'rack', 1, 1.45),
      place('msl_ground', -14.25, -0.6, 0, 'rack', 1, 1.45),
      place('rocket_pod', -14.95, -0.6, 0, 'rack', 1, 1.45),
      place('bomb_standard', -14.25, -3.8, 0, 'rack', 1, 1.45),
      place('lockers', -16.6, -7.2, Math.PI / 2),
      place('tool_cart', -12.4, -6.2, 0.6),
      // the work bench, the engine on its stand and the mechanic
      place('workbench', 15.2, -2.6, -Math.PI / 2, 'bench'),
      place('jet_engine_stand', 16, -7, 0.2, 'bench'),
      place('tool_cart', 13.4, 0.4, -0.9, 'bench'),
      // the crew stand beside their stations
      place('crew_mechanic', 13.3, 1.3, Math.PI / 2 + 0.3, 'bench', CREW),
      // the map table and its globe
      place('map_table', -9, 11, 0, 'map'),
      place('crew_wingman', -7, 12.3, -0.57, 'map', CREW),
      // the briefing board on the back wall, and the commander
      place('briefing_board', 0, 15.6, 0, 'brief', 1.25),
      place('crew_commander', 2.85, 14.6, -0.25, 'brief', CREW),
      // the radio corner
      place('crew_radio', 10.2, 14.1, 0.3, 'radio', CREW),
      place('lockers', 13.8, 15.8, Math.PI),
      // the photo board on the right wall
      place('briefing_board', 18.1, 7, Math.PI / 2, 'photo', 1.15),
      place('lockers', 18.6, 2.2, -Math.PI / 2),
      place('fuel_truck', -15.5, -11.5, 0.1),
      place('tow_tractor', 9.5, -10.5, 2.2),
    ]).then((models) => {
      // the screens show what the menu draws
      const screens = [models[14], models[18]];
      screens.forEach((m, i) => {
        const screen = m?.getObjectByName('Screen');
        const board = i === 0 ? this.brief : this.photo;
        screen?.traverse((o) => {
          if (o instanceof Mesh) {
            o.material = new MeshBasicMaterial({ map: board.texture, toneMapped: false });
          }
        });
      });
    });
    this.buildRadio();
    this.buildGlobe();
    this.scene.updateMatrixWorld(true);
  }

  /** A radio set built from plain shapes: a cabinet, a glowing dial panel and an antenna. */
  private buildRadio(): void {
    const g = new Group();
    const body = new Mesh(new BoxGeometry(2.4, 1.1, 0.8), new MeshStandardMaterial({ color: '#3c4a3a', roughness: 0.6, metalness: 0.3 }));
    body.position.y = 0.55;
    const desk = new Mesh(new BoxGeometry(2.8, 0.08, 1.2), new MeshStandardMaterial({ color: '#6b5a44', roughness: 0.7 }));
    desk.position.y = 1.13;
    const panel = new Mesh(new PlaneGeometry(2.1, 0.5), new MeshBasicMaterial({ map: dial(), toneMapped: false }));
    panel.position.set(0, 0.72, -0.41);
    panel.rotation.y = Math.PI;
    const set = new Mesh(new BoxGeometry(1.4, 0.55, 0.6), new MeshStandardMaterial({ color: '#2c3632', roughness: 0.5, metalness: 0.4 }));
    set.position.set(-0.3, 1.45, 0.1);
    const screen = new Mesh(new PlaneGeometry(1.1, 0.36), new MeshBasicMaterial({ color: '#57f0a6', toneMapped: false }));
    screen.position.set(-0.3, 1.48, -0.21);
    screen.rotation.y = Math.PI;
    const mast = new Mesh(new CylinderGeometry(0.02, 0.03, 2.2, 6), new MeshStandardMaterial({ color: '#c8c8c8', metalness: 0.8 }));
    mast.position.set(0.8, 2.3, 0.2);
    const tip = new Mesh(new SphereGeometry(0.07, 10, 8), new MeshBasicMaterial({ color: '#ff5040' }));
    tip.position.set(0.8, 3.42, 0.2);
    const glow = new PointLight('#5dffb0', 6, 5, 2);
    glow.position.set(-0.3, 1.5, -0.8);
    g.add(body, desk, panel, set, screen, mast, tip, glow);
    g.position.set(9.2, 0, 13.6);
    g.rotation.y = 0;
    this.scene.add(g);
    this.pickable.push([g, 'radio']);
  }

  /** The hologram over the map table: a turning wire globe. */
  private buildGlobe(): void {
    const wire = new LineSegments(new WireframeGeometry(new SphereGeometry(0.85, 16, 10)),
      new LineBasicMaterial({ color: '#45d2ff', transparent: true, opacity: 0.3, blending: AdditiveBlending, depthWrite: false }));
    const core = new Mesh(new SphereGeometry(0.8, 24, 16), new MeshBasicMaterial({ color: '#0f4a6a', transparent: true,
      opacity: 0.35, blending: AdditiveBlending, depthWrite: false }));
    const beam = new Mesh(new CylinderGeometry(0.9, 0.3, 1.2, 24, 1, true), new MeshBasicMaterial({ color: '#45d2ff',
      transparent: true, opacity: 0.12, blending: AdditiveBlending, depthWrite: false }));
    beam.position.y = -0.9;
    this.globe.add(core, wire, beam);
    this.globe.position.set(-9, 2.75, 11);
    const glow = new PointLight('#45d2ff', 5, 6, 2);
    glow.position.set(-9, 2.4, 11);
    this.scene.add(this.globe, glow);
  }

  /** Dots on the globe for the regions (lat, lon in degrees); open ones glow. */
  setRegions(spots: { lat: number; lon: number; open: boolean; here: boolean }[]): void {
    this.globe.children.filter((o) => o.userData['dot']).forEach((o) => this.globe.remove(o));
    for (const s of spots) {
      const lat = (s.lat * Math.PI) / 180, lon = (s.lon * Math.PI) / 180;
      const dot = new Mesh(new SphereGeometry(s.here ? 0.07 : 0.05, 8, 6), new MeshBasicMaterial({
        color: s.here ? '#ffb83d' : s.open ? '#6ee7a0' : '#55687a', toneMapped: false }));
      dot.position.set(Math.cos(lat) * Math.sin(lon), Math.sin(lat), Math.cos(lat) * Math.cos(lon)).multiplyScalar(0.87);
      dot.userData['dot'] = true;
      this.globe.add(dot);
    }
  }

  /** The plane model stands here while the menu is open. */
  hold(plane: Object3D | null, gearHeight = 1.85): void {
    this.plane = plane;
    this.gear = gearHeight;
  }

  private gear = 1.85;

  private cameraFor(station: Station): Vector3 {
    const shot = SHOTS[station];
    this.camera.fov = innerWidth < innerHeight ? 62 : 46;
    const v = this.camera.fov * (Math.PI / 180);
    const aspect = (innerWidth * this.free.w) / Math.max(1, innerHeight * this.free.h);
    const h = 2 * Math.atan(Math.tan(v / 2) * aspect);
    const dir = shot.from.clone().normalize();
    let distance = (shot.radius / Math.tan(Math.min(v, h) / 2)) * 1.02;
    // never through a wall: on a narrow screen the thing is cropped a little instead
    const room = [18.6, 11.5, 16.6], at = [shot.target.x, shot.target.y, shot.target.z], d = [dir.x, dir.y, dir.z];
    for (let i = 0; i < 3; i++) {
      if (Math.abs(d[i]!) > 1e-3) distance = Math.min(distance, ((Math.sign(d[i]!) * room[i]!) - at[i]!) / d[i]!);
    }
    return dir.multiplyScalar(Math.max(2, distance)).add(shot.target);
  }

  go(station: Station): void {
    this.station = station;
    this.from.copy(this.camera.position);
    this.lookFrom.copy(this.look);
    this.to.copy(this.cameraFor(station));
    this.lookTo.copy(SHOTS[station].target);
    this.t = 0;
  }

  /** The free part of the screen changed (a panel opened or the window turned): frame the same thing again. */
  reframe(): void {
    this.to.copy(this.cameraFor(this.station));
    if (this.t >= 1) this.camera.position.copy(this.to);
  }

  /** What is under the pointer (screen pixels), if it belongs to a station. */
  pick(x: number, y: number): Station | null {
    this.ray.setFromCamera(new Vector2((x / innerWidth) * 2 - 1, -(y / innerHeight) * 2 + 1), this.camera);
    const hits = this.ray.intersectObjects([...this.pickable.map(([o]) => o), ...(this.plane ? [this.plane] : [])], true);
    for (const hit of hits) {
      for (let o: Object3D | null = hit.object; o; o = o.parent) {
        if (o === this.plane) return 'plane';
        const found = this.pickable.find(([p]) => p === o);
        if (found) return found[1];
      }
    }
    return null;
  }

  update(dt: number): void {
    this.t = Math.min(1, this.t + dt / 0.9);
    const k = smooth(this.t);
    this.camera.position.lerpVectors(this.from, this.to, k);
    this.look.lerpVectors(this.lookFrom, this.lookTo, k);
    // a slow breath of the camera, so the room feels alive
    this.camera.lookAt(this.look);
    const W = innerWidth, H = innerHeight;
    this.camera.aspect = W / H;
    // a tall screen sees more of the room through a wider lens
    this.camera.fov = W < H ? 62 : 46;
    this.camera.setViewOffset(W, H, W * (0.5 - this.free.x), H * (0.5 - this.free.y), W, H);
    this.camera.updateProjectionMatrix();
    this.globe.rotation.y += dt * 0.35;
    // the stand turns slowly at the plane station, and is still elsewhere
    this.spin += dt * (this.station === 'plane' ? 0.22 : 0.05);
    this.stand.rotation.y = this.spin;
    if (this.plane) {
      this.plane.position.set(STAND.x, STAND.y + 0.33 + this.gear, STAND.z);
      this.plane.rotation.set(0, this.spin + Math.PI * 0.85, 0);
    }
  }

  dispose(): void {
    // nothing to free: the hangar lives as long as the page
  }
}

/** The dial panel of the radio: scales and a few lit numbers. */
function dial(): Texture {
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 128;
  const g = c.getContext('2d')!;
  g.fillStyle = '#10180f';
  g.fillRect(0, 0, 512, 128);
  g.strokeStyle = '#8bffbf';
  g.lineWidth = 2;
  for (let i = 0; i < 3; i++) {
    const x = 90 + i * 165;
    g.beginPath();
    g.arc(x, 74, 38, Math.PI, 0);
    g.stroke();
    for (let k = 0; k <= 8; k++) {
      const a = Math.PI + (k / 8) * Math.PI;
      g.beginPath();
      g.moveTo(x + Math.cos(a) * 30, 74 + Math.sin(a) * 30);
      g.lineTo(x + Math.cos(a) * 38, 74 + Math.sin(a) * 38);
      g.stroke();
    }
    g.strokeStyle = '#ffb83d';
    g.beginPath();
    g.moveTo(x, 74);
    const a = Math.PI * (1.2 + i * 0.25);
    g.lineTo(x + Math.cos(a) * 34, 74 + Math.sin(a) * 34);
    g.stroke();
    g.strokeStyle = '#8bffbf';
  }
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  return t;
}
