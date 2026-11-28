/** A building that never moves is drawn as one mesh per material instead of one per modelled part: same triangles,
 *  far fewer draw calls. */
import { BufferAttribute, BufferGeometry, Group, Material, Mesh, Object3D } from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';

function shown(o: Object3D): boolean {
  for (let p: Object3D | null = o; p; p = p.parent) if (!p.visible) return false;
  return true;
}

/** The part's shape in the model's own space, with only what its material needs. */
function bake(mesh: Mesh): BufferGeometry {
  const source = mesh.geometry, piece = new BufferGeometry();
  const textured = !!(mesh.material as Material & { map?: unknown }).map;
  for (const name of textured ? ['position', 'normal', 'uv'] : ['position', 'normal']) {
    piece.setAttribute(name, source.getAttribute(name).clone());
  }
  const count = source.getAttribute('position').count;
  const order = source.index ? Array.from(source.index.array) : Array.from({ length: count }, (_, i) => i);
  // a mirrored part turns its triangles inside out: wind them back
  if (mesh.matrixWorld.determinant() < 0) {
    for (let i = 0; i + 2 < order.length; i += 3) [order[i + 1], order[i + 2]] = [order[i + 2]!, order[i + 1]!];
  }
  piece.setIndex(new BufferAttribute(count > 65535 ? new Uint32Array(order) : new Uint16Array(order), 1));
  return piece.applyMatrix4(mesh.matrixWorld);
}

/** `model` must not be placed yet (it sits at the origin, as loaded). */
export function compact(model: Group): Group {
  model.updateMatrixWorld(true);
  const parts = new Map<Material, Mesh[]>();
  model.traverse((o) => {
    if (!(o instanceof Mesh) || !shown(o) || Array.isArray(o.material)) return;
    parts.set(o.material, [...(parts.get(o.material) ?? []), o]);
  });
  const out = new Group();
  for (const [material, meshes] of parts) {
    const shape = mergeGeometries(meshes.map(bake));
    // parts that cannot be joined stay as they were
    if (!shape) return model;
    const mesh = new Mesh(shape, material);
    mesh.castShadow = meshes.some((m) => m.castShadow);
    mesh.receiveShadow = true;
    out.add(mesh);
  }
  return out;
}
