/** Sky, sun, haze, water and clouds. */
import {
  BackSide, Color, DirectionalLight, FogExp2, Group, HemisphereLight, Mesh, MeshStandardMaterial, PlaneGeometry,
  PMREMGenerator, Scene, ShaderMaterial, SphereGeometry, Sprite, SpriteMaterial, Vector2, Vector3, WebGLRenderer,
} from 'three';
import { Sky } from 'three/examples/jsm/objects/Sky.js';
import { DEAD_SEA, region, noise } from '../sim/terrain';
import { cloudPuff, waterNormals } from './textures';

export const SUN_DIR = new Vector3(-0.45, 0.62, 0.42).normalize();
/** How strong the light is that stands in for the sun's disc (matched by eye and by pixels to the earlier look). */
const SUN_DISC_LIGHT = 5.9;

export class Environment {
  readonly sun = new DirectionalLight('#fff1d8', 2.7);
  private sky = new Sky();
  private clouds = new Group();
  private water: MeshStandardMaterial;

  constructor(scene: Scene, renderer: WebGLRenderer, shadows: boolean) {
    this.sky.scale.setScalar(45000);
    const u = this.sky.material.uniforms;
    u['turbidity']!.value = 3.2;
    u['rayleigh']!.value = 1.15;
    u['mieCoefficient']!.value = 0.0035;
    u['mieDirectionalG']!.value = 0.82;
    u['sunPosition']!.value.copy(SUN_DIR);
    if (u['cloudCoverage']) u['cloudCoverage'].value = 0;
    // Mobile GPUs (Adreno/Mali) can return >1.0 from normalize() at the zenith, making acos() NaN in Three's Sky shader.
    this.sky.material.fragmentShader = this.sky.material.fragmentShader
      .replace('acos( max( 0.0, direction.y ) )', 'acos( clamp( direction.y, 0.0, 1.0 ) )')
      .replace('acos( direction.y )', 'acos( clamp( direction.y, -1.0, 1.0 ) )');

    // Build scene.environment from a guaranteed-finite procedural sky dome instead of Three's Preetham Sky shader:
    // on mobile GPUs, Preetham's extreme constants (1e14 * 1e-18) and un-clamped acos() poison the upper hemisphere
    // of the FP16 PMREM cubemap with NaN/Inf, turning upward-facing surfaces (ground, plane top) pure black.
    const envScene = new Scene();
    const envGeo = new SphereGeometry(10, 24, 16);
    const envMat = new ShaderMaterial({
      side: BackSide,
      depthWrite: false,
      uniforms: { uSun: { value: SUN_DIR.clone() } },
      vertexShader: /* glsl */`
        varying vec3 vDir;
        void main() {
          vDir = normalize(position);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }`,
      fragmentShader: /* glsl */`
        uniform vec3 uSun;
        varying vec3 vDir;
        void main() {
          vec3 d = normalize(vDir);
          float h = clamp(d.y, -1.0, 1.0);
          vec3 sky = mix(vec3(0.78, 0.86, 0.94), vec3(0.28, 0.54, 0.85), pow(max(h, 0.0), 0.55));
          vec3 ground = mix(vec3(0.55, 0.48, 0.37), vec3(0.30, 0.25, 0.19), clamp(-h * 2.0, 0.0, 1.0));
          vec3 col = h >= 0.0 ? sky : mix(vec3(0.70, 0.74, 0.78), ground, clamp(-h * 6.0, 0.0, 1.0));
          float sunHalo = pow(max(dot(d, uSun), 0.0), 8.0);
          col += vec3(1.1, 0.95, 0.75) * sunHalo * smoothstep(-0.05, 0.15, h);
          gl_FragColor = vec4(clamp(col, 0.0, 4.0), 1.0);
        }`,
    });
    envScene.add(new Mesh(envGeo, envMat));
    const pmrem = new PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(envScene, 0, 0.1, 100).texture;
    scene.environmentIntensity = 0.45;
    pmrem.dispose();
    envGeo.dispose();
    envMat.dispose();
    scene.add(this.sky);
    // from the sun's side, without shadows (the disc in the ambient lighting never cast any)
    const glow = new DirectionalLight('#ffffff', SUN_DISC_LIGHT);
    glow.position.copy(SUN_DIR);
    scene.add(glow);
    scene.fog = new FogExp2(new Color('#a9c3da'), 0.000072);

    this.sun.castShadow = shadows;
    this.sun.shadow.mapSize.set(2048, 2048);
    const cam = this.sun.shadow.camera;
    cam.left = cam.bottom = -90;
    cam.right = cam.top = 90;
    cam.near = 10;
    cam.far = 900;
    this.sun.shadow.bias = -0.0004;
    this.sun.shadow.normalBias = 0.05;
    scene.add(this.sun, this.sun.target, new HemisphereLight('#bfd9ff', '#8c7658', 0.75));

    const normals = waterNormals();
    normals.repeat.set(500, 500);
    this.water = new MeshStandardMaterial({
      color: '#1a5a7c', roughness: 0.22, metalness: 0.15, normalMap: normals, normalScale: new Vector2(0.45, 0.45),
    });
    // the warm shallow Gulf is turquoise
    if (region.id === 'dubai') this.water.color.set('#1f8592');
    const sea = new Mesh(new PlaneGeometry(90000, 90000), this.water);
    sea.rotation.x = -Math.PI / 2;
    scene.add(sea);
    const dead = this.water.clone();
    dead.color.set('#3f9c9a');
    const deadNormals = normals.clone();
    deadNormals.repeat.set(30, 100);
    dead.normalMap = deadNormals;
    dead.normalScale.set(0.18, 0.18);
    const lake = new Mesh(new PlaneGeometry(DEAD_SEA.x1 - DEAD_SEA.x0, DEAD_SEA.z1 - DEAD_SEA.z0), dead);
    lake.rotation.x = -Math.PI / 2;
    lake.position.set((DEAD_SEA.x0 + DEAD_SEA.x1) / 2, 0.35, (DEAD_SEA.z0 + DEAD_SEA.z1) / 2);
    if (region.id === 'israel') scene.add(lake);

    const puff = new SpriteMaterial({ map: cloudPuff(), transparent: true, depthWrite: false, opacity: 0.88 });
    for (let i = 0; i < 42; i++) {
      const cx = (noise(i * 5.3, 1.7) - 0.5) * 30000 + ((i % 7) - 3) * 1500;
      const cz = (noise(2.9, i * 4.1) - 0.5) * 30000 + ((i % 5) - 2) * 1700;
      const cy = 900 + noise(i, i * 2.2) * 700;
      for (let k = 0; k < 5; k++) {
        const s = new Sprite(puff);
        const size = 380 + noise(i + k, k * 3.7) * 420;
        s.position.set(cx + (k - 2) * 230, cy + noise(k, i) * 90, cz + (noise(i * 2, k * 5) - 0.5) * 420);
        s.scale.set(size, size * 0.62, 1);
        this.clouds.add(s);
      }
    }
    scene.add(this.clouds);
  }

  /** For a computer that cannot keep up: no sun shadows and half the clouds. */
  lighten(): void {
    this.sun.castShadow = false;
    this.clouds.children.forEach((c, i) => (c.visible = i % 2 === 0));
  }

  update(focus: Vector3, camera: Vector3, time: number): void {
    this.sky.position.copy(camera);
    this.sun.position.copy(focus).addScaledVector(SUN_DIR, 400);
    this.sun.target.position.copy(focus);
    const n = this.water.normalMap!;
    n.offset.set(time * 0.006, time * 0.004);
    this.clouds.position.x = Math.sin(time * 0.004) * 600;
  }
}
