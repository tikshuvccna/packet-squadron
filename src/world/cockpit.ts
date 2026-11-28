/** The inside of the cockpit, drawn in a second pass over the world so it never clips or flickers. */
import {
  CanvasTexture, DirectionalLight, HemisphereLight, Mesh, MeshBasicMaterial, Object3D, PerspectiveCamera, Quaternion,
  Scene, SRGBColorSpace, Vector3, WebGLRenderer,
} from 'three';
import { alive, type Combat } from '../sim/combat';
import { angles, type FlightState } from '../sim/flight';
import { loadModel } from './assets';

type Screen = { g: CanvasRenderingContext2D; texture: CanvasTexture };
const SIZE = 256;

export class Cockpit {
  private scene = new Scene();
  private camera = new PerspectiveCamera(60, 1, 0.03, 20);
  private sun = new DirectionalLight('#fff2da', 2.6);
  private screens: Record<string, Screen> = {};
  private stick: Object3D | null = null;
  private stickRest = new Quaternion();
  private clock = 0;
  ready = false;

  async load(): Promise<void> {
    const model = await loadModel('cockpit');
    if (!model) return;
    this.scene.add(model, new HemisphereLight('#d7e8ff', '#5a5148', 2.2), this.sun, this.sun.target);
    for (const name of ['Screen_Radar', 'Screen_Left', 'Screen_Right']) {
      const node = model.getObjectByName(name);
      if (!node) continue;
      const canvas = document.createElement('canvas');
      canvas.width = canvas.height = SIZE;
      const texture = new CanvasTexture(canvas);
      texture.flipY = false;                       // glTF texture coordinates
      texture.colorSpace = SRGBColorSpace;
      const material = new MeshBasicMaterial({ map: texture, toneMapped: false });
      node.traverse((o) => {
        if (o instanceof Mesh && o.geometry.getAttribute('uv')) o.material = material;
      });
      // the model's painted symbols would cover the live picture
      model.traverse((o) => {
        if (o.name.startsWith(`${name}_`)) o.visible = false;
      });
      this.screens[name] = { g: canvas.getContext('2d')!, texture };
    }
    this.stick = model.getObjectByName('Stick') ?? null;
    if (this.stick) this.stickRest.copy(this.stick.quaternion);
    this.ready = true;
  }

  private draw(name: string, paint: (g: CanvasRenderingContext2D) => void): void {
    const s = this.screens[name];
    if (!s) return;
    s.g.fillStyle = '#0a1c2c';
    s.g.fillRect(0, 0, SIZE, SIZE);
    s.g.fillStyle = s.g.strokeStyle = '#7fe0ff';
    s.g.textAlign = 'center';
    s.g.lineWidth = 3;
    paint(s.g);
    s.texture.needsUpdate = true;
  }

  private instruments(s: FlightState, combat: Combat | null): void {
    const a = angles(s.quat);
    this.draw('Screen_Radar', (g) => {
      for (const r of [40, 80, 120]) {
        g.beginPath();
        g.arc(128, 128, r, 0, Math.PI * 2);
        g.stroke();
      }
      g.fillRect(124, 118, 8, 20);
      g.fillStyle = '#ff6b5e';
      for (const e of combat ? alive(combat) : []) {
        const dx = e.pos.x - s.pos.x, dz = e.pos.z - s.pos.z;
        const x = dx * Math.cos(a.heading) - dz * Math.sin(a.heading), y = dx * Math.sin(a.heading) + dz * Math.cos(a.heading);
        const k = Math.min(1, 3500 / Math.max(1, Math.hypot(x, y))) * (118 / 3500);
        g.fillRect(124 + x * k, 124 + y * k, 9, 9);
      }
    });
    this.draw('Screen_Left', (g) => {
      g.font = 'bold 66px Rubik, Arial';
      g.fillText(String(Math.round(s.speed * 3.6)), 128, 70);
      g.fillText(String(Math.max(0, Math.round(s.pos.y))), 128, 168);
      g.font = '22px Rubik, Arial';
      g.fillText('km/h', 128, 96);
      g.fillText('ALT m', 128, 194);
      g.fillText(`THR ${Math.round(s.throttle * 100)}%`, 70, 238);
      g.fillText(s.gear > 0.5 ? 'GEAR DN' : 'GEAR UP', 188, 238);
    });
    this.draw('Screen_Right', (g) => {
      g.font = 'bold 40px Rubik, Arial';
      if (!combat) {
        g.fillText(`${Math.round(((-a.heading * 180) / Math.PI + 360) % 360)}°`, 128, 140);
        return;
      }
      g.fillText(`HP ${Math.round(combat.hp)}`, 128, 52);
      g.fillText(`GUN ${combat.gun}`, 128, 108);
      g.fillText(`MSL ${combat.missiles}`, 128, 164);
      g.fillText(`BMB ${combat.bombs}`, 128, 220);
    });
  }

  render(renderer: WebGLRenderer, main: PerspectiveCamera, s: FlightState, combat: Combat | null,
    sunDirection: Vector3, roll: number, pitch: number, dt: number): void {
    if (!this.ready) return;
    if ((this.clock -= dt) <= 0) {
      this.clock = 0.1;
      this.instruments(s, combat);
    }
    this.stick?.quaternion.copy(this.stickRest)
      .multiply(new Quaternion().setFromAxisAngle(new Vector3(1, 0, 0), pitch * 0.18))
      .multiply(new Quaternion().setFromAxisAngle(new Vector3(0, 0, 1), -roll * 0.18));
    // the sun stays where it is in the world while the cockpit turns under it
    this.sun.position.copy(sunDirection).applyQuaternion(s.quat.clone().invert()).multiplyScalar(5);
    this.camera.copy(main, false);
    this.camera.position.set(0, 0, 0);
    this.camera.quaternion.identity();
    this.camera.near = 0.03;
    this.camera.far = 20;
    this.camera.updateProjectionMatrix();
    renderer.autoClear = false;
    renderer.clearDepth();
    renderer.render(this.scene, this.camera);
    renderer.autoClear = true;
  }
}
