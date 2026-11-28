/** Draws the scenery of sim/decor.ts: one draw call per model and map square (the model's parts are welded into one
 *  coloured shape), hidden when far away. Wind turbines stay separate so that their blades turn. */
import {
  BufferAttribute, BufferGeometry, InstancedMesh, Matrix4, Mesh, MeshStandardMaterial, Object3D, Quaternion, Scene, Vector3,
} from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { decorate, type Spot } from '../sim/decor';
import { region } from '../sim/terrain';
import { loadModel } from './assets';

const CELL = 1400;
/** Beyond this distance a cluster is not worth its triangles. Small things disappear sooner. */
const RANGE: [RegExp, number][] = [[/^(tree|rock|salt)_/, 2200], [/^(house|euro|city|warehouse|water)/, 4200], [/./, 9000]];

interface Cluster { x: number; z: number; range: number; items: Object3D[] }

function shown(o: Object3D): boolean {
  for (let p: Object3D | null = o; p; p = p.parent) if (!p.visible) return false;
  return true;
}

/** All visible parts as one shape, each part's colour painted on its corners. */
function weld(template: Object3D): BufferGeometry | null {
  const pieces: BufferGeometry[] = [];
  template.updateMatrixWorld(true);
  template.traverse((o) => {
    if (!(o instanceof Mesh) || !shown(o)) return;
    const source = o.geometry as BufferGeometry;
    const flat = source.index ? source.toNonIndexed() : source.clone();
    const piece = new BufferGeometry();
    piece.setAttribute('position', flat.getAttribute('position').clone());
    piece.setAttribute('normal', flat.getAttribute('normal').clone());
    const { color } = o.material as MeshStandardMaterial;
    const count = piece.getAttribute('position').count, colours = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) colours.set([color.r, color.g, color.b], i * 3);
    piece.setAttribute('color', new BufferAttribute(colours, 3));
    pieces.push(piece.applyMatrix4(o.matrixWorld));
  });
  return pieces.length ? mergeGeometries(pieces) : null;
}

export class DecorView {
  private clusters: Cluster[] = [];
  private rotors: Object3D[] = [];
  private paint = new MeshStandardMaterial({ vertexColors: true, roughness: 0.72, metalness: 0.08 });

  constructor(private scene: Scene, private amount: number) {
    for (const [model, spots] of Object.entries(decorate(region.id, amount))) void this.add(model, spots);
  }

  private async add(model: string, spots: Spot[]): Promise<void> {
    const template = await loadModel(model);
    if (!template) return;
    const range = RANGE.find(([name]) => name.test(model))![1] * (this.amount < 1 ? 0.7 : 1);
    const squares = new Map<string, Spot[]>();
    for (const s of spots) {
      const key = `${Math.floor(s.x / CELL)},${Math.floor(s.z / CELL)}`;
      squares.set(key, [...(squares.get(key) ?? []), s]);
    }
    const turning = !!template.getObjectByName('Rotor');
    const shape = turning ? null : weld(template);
    const place = new Matrix4(), turn = new Quaternion(), up = new Vector3(0, 1, 0);
    for (const group of squares.values()) {
      const items: Object3D[] = [];
      if (shape) {
        const mesh = new InstancedMesh(shape, this.paint, group.length);
        group.forEach((s, i) => {
          place.compose(new Vector3(s.x, s.y, s.z), turn.setFromAxisAngle(up, s.turn), new Vector3().setScalar(s.scale));
          mesh.setMatrixAt(i, place);
        });
        mesh.receiveShadow = true;
        mesh.computeBoundingSphere();
        items.push(mesh);
      } else {
        for (const s of group) {
          const copy = template.clone(true);
          copy.position.set(s.x, s.y, s.z);
          copy.rotation.y = s.turn;
          copy.scale.setScalar(s.scale);
          const rotor = copy.getObjectByName('Rotor');
          if (rotor) this.rotors.push(rotor);
          items.push(copy);
        }
      }
      this.scene.add(...items);
      const mean = (key: 'x' | 'z') => group.reduce((sum, s) => sum + s[key], 0) / group.length;
      this.clusters.push({ x: mean('x'), z: mean('z'), range, items });
    }
  }

  update(camera: Vector3, dt: number): void {
    for (const c of this.clusters) {
      const near = Math.hypot(c.x - camera.x, c.z - camera.z) < c.range;
      for (const item of c.items) item.visible = near;
    }
    // the hub axis of a wind turbine points along the model's Z
    for (const rotor of this.rotors) rotor.rotateZ(dt * 0.7);
  }
}
