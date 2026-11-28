/** Comparison demo, version C: no Blender, only the basic Three.js shapes. */
import {
  BoxGeometry, BufferGeometry, ConeGeometry, CylinderGeometry, ExtrudeGeometry, Group, Mesh, MeshStandardMaterial,
  Shape, SphereGeometry,
} from 'three';

export function buildJetSimple(): Group {
  const paint = new MeshStandardMaterial({ color: '#7f93a6', roughness: 0.42, metalness: 0.45 });
  const blue = new MeshStandardMaterial({ color: '#1f4e86', roughness: 0.4, metalness: 0.4 });
  const dark = new MeshStandardMaterial({ color: '#25282d', roughness: 0.5, metalness: 0.6 });
  const glass = new MeshStandardMaterial({ color: '#d8a54a', roughness: 0.05, metalness: 0.5, transparent: true,
    opacity: 0.55 });
  const plane = new Group();
  const add = (g: BufferGeometry, m: MeshStandardMaterial, x = 0, y = 0, z = 0) => {
    const mesh = new Mesh(g, m);
    mesh.position.set(x, y, z);
    mesh.castShadow = mesh.receiveShadow = true;
    plane.add(mesh);
    return mesh;
  };
  const flat = (points: [number, number][], thickness: number) => {
    const s = new Shape();
    points.forEach(([x, y], i) => (i ? s.lineTo(x, y) : s.moveTo(x, y)));
    return new ExtrudeGeometry(s, { depth: thickness, bevelEnabled: false });
  };
  add(new CylinderGeometry(0.7, 0.7, 11, 20).rotateX(Math.PI / 2), paint, 0, 0, 1);
  add(new ConeGeometry(0.7, 3.4, 20).rotateX(-Math.PI / 2), paint, 0, 0, -6.2);
  add(new CylinderGeometry(0.55, 0.45, 1, 20).rotateX(Math.PI / 2), dark, 0, 0, 6.9);
  add(flat([[-5.2, 3.4], [-5.2, 4.2], [5.2, 4.2], [5.2, 3.4], [0.6, -1.4], [-0.6, -1.4]], 0.14).rotateX(Math.PI / 2),
    paint, 0, 0.02, 0);
  add(flat([[-2.8, 6.8], [-2.8, 7.4], [2.8, 7.4], [2.8, 6.8], [0.6, 4.8], [-0.6, 4.8]], 0.1).rotateX(Math.PI / 2),
    paint, 0, 0.05, 0);
  add(flat([[-6.8, 0], [-4, 0], [-6.2, 2.4], [-7, 2.4]], 0.14).rotateY(Math.PI / 2), blue, -0.07, 0.5, 0);
  add(new SphereGeometry(0.55, 20, 14).scale(0.85, 0.8, 3), glass, 0, 0.62, -3);
  add(new BoxGeometry(1.1, 0.6, 4), paint, 0, -0.7, -1);
  add(new BoxGeometry(0.9, 0.42, 0.05), dark, 0, -0.7, -3.02);
  for (const [x, y, z] of [[0, -1.5, -2.7], [-1.2, -1.5, 1.4], [1.2, -1.5, 1.4]] as const) {
    add(new CylinderGeometry(0.08, 0.08, 1, 8), dark, x, y + 0.5, z);
    add(new CylinderGeometry(0.36, 0.36, 0.22, 20).rotateZ(Math.PI / 2), dark, x, y, z);
  }
  return plane;
}
