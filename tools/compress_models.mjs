/** Shrinks the game's copies of the models: node tools/compress_models.mjs [folder]
 *  Joins equal corners, stores normals and texture coordinates in fewer bits, trims the position numbers to about
 *  one part in 30,000 and packs everything with meshopt. Node names, transforms and materials are left as they are,
 *  because the game looks them up (Paint, Rotor, gear and weapon nodes). Safe to run again on packed files. */
import { readdirSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { Logger, NodeIO, PropertyType } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { dedup, quantize, reorder, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';

const folder = process.argv[2] ?? join(import.meta.dirname, '..', 'public', 'assets', 'models');
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS)
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

/** Drop the lowest 8 bits of each coordinate: invisible, and the packer then finds much more to share. */
function trim(document) {
  const done = new Set();
  for (const mesh of document.getRoot().listMeshes()) {
    for (const primitive of mesh.listPrimitives()) {
      const accessor = primitive.getAttribute('POSITION');
      const values = accessor?.getArray();
      if (!(values instanceof Float32Array) || done.has(accessor)) continue;
      done.add(accessor);
      const copy = values.slice(), bits = new Uint32Array(copy.buffer, copy.byteOffset, copy.length);
      for (let i = 0; i < bits.length; i++) bits[i] = ((bits[i] + 0x80) & 0xffffff00) >>> 0;
      accessor.setArray(copy);
    }
  }
}

let before = 0, after = 0, count = 0;
for (const name of readdirSync(folder).filter((n) => n.endsWith('.glb'))) {
  const path = join(folder, name);
  before += statSync(path).size;
  const document = await io.read(path);
  document.setLogger(new Logger(Logger.Verbosity.WARN));
  const packed = document.getRoot().listExtensionsUsed().some((e) => e.extensionName === 'EXT_meshopt_compression');
  if (!packed) {
    trim(document);
    await document.transform(
      // accessors only: equal-looking materials with different names must stay separate
      dedup({ propertyTypes: [PropertyType.ACCESSOR] }),
      weld(),
      quantize({ pattern: /^(NORMAL|TANGENT|TEXCOORD|COLOR)(_\d+)?$/, quantizeNormal: 8 }),
      reorder({ encoder: MeshoptEncoder, target: 'size' }),
    );
    document.createExtension(EXTMeshoptCompression).setRequired(true)
      .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
    await io.write(path, document);
    count++;
  }
  after += statSync(path).size;
}
console.log(`packed ${count} models: ${(before / 1e6).toFixed(1)} MB -> ${(after / 1e6).toFixed(1)} MB`);
