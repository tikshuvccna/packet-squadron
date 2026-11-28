/** Optional GLB models. public/assets/models/manifest.json is written by tools/sync_models.py.
 *  Anything missing keeps the placeholder that is built in code. */
import { Group, Mesh, MeshStandardMaterial } from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

const HIDDEN = /^(Wreck|LOD1|Col_|Afterburner|Flash)/;
// the game's copies are packed by tools/compress_models.mjs
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
let manifest: Promise<Record<string, string>> | null = null;

export function modelList(): Promise<Record<string, string>> {
  manifest ??= fetch('assets/models/manifest.json')
    .then((r) => (r.ok ? (r.json() as Promise<Record<string, string>>) : {}))
    .catch(() => ({}));
  return manifest;
}

export async function loadModel(id: string): Promise<Group | null> {
  const url = (await modelList())[id];
  if (!url) return null;
  try {
    const gltf = await loader.loadAsync(url);
    gltf.scene.traverse((o) => {
      if (HIDDEN.test(o.name)) o.visible = false;
      if (o instanceof Mesh) {
        o.castShadow = true;
        o.receiveShadow = true;
        const m = o.material as MeshStandardMaterial;
        if (m.name === 'Glass') {
          m.transparent = true;
          m.opacity = Math.min(m.opacity, 0.38);
          m.depthWrite = false;
          o.castShadow = false;
        }
      }
    });
    return gltf.scene;
  } catch (e) {
    console.warn('model failed to load:', id, e);
    return null;
  }
}
