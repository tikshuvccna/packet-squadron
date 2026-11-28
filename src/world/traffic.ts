/** Friendly aircraft passing by: a transport circling wide and a rescue helicopter near the base. Only to look at. */
import { Object3D, Scene } from 'three';
import { BASE_H } from '../sim/terrain';
import { loadModel } from './assets';

interface Flyer {
  model: Object3D; radius: number; speed: number; x: number; z: number; height: number; phase: number;
  spin: [Object3D, 'x' | 'y' | 'z'][];
}

export class Traffic {
  private flyers: Flyer[] = [];

  constructor(scene: Scene) {
    const add = async (id: string, path: Omit<Flyer, 'model' | 'spin'>, spinning: [string, 'x' | 'y' | 'z'][]) => {
      const model = await loadModel(id);
      if (!model) return;
      const spin = spinning.flatMap(([name, axis]) => {
        const part = model.getObjectByName(name);
        return part ? [[part, axis] as [Object3D, 'x' | 'y' | 'z']] : [];
      });
      scene.add(model);
      this.flyers.push({ model, spin, ...path });
    };
    void add('plane_cargo', { x: 300, z: -300, radius: 2300, speed: 62, height: 420, phase: 0.6 },
      [1, 2, 3, 4].map((n) => [`Prop_${n}`, 'z'] as [string, 'z']));
    void add('heli_rescue', { x: -950, z: 500, radius: 420, speed: 24, height: 150, phase: 3.4 },
      [['Rotor', 'y'], ['TailRotor', 'x']]);
  }

  /** Hidden during a battle, so that nothing friendly is mistaken for a target. */
  update(time: number, dt: number, visible: boolean): void {
    for (const f of this.flyers) {
      f.model.visible = visible;
      const a = f.phase + (time * f.speed) / f.radius;
      f.model.position.set(f.x + Math.cos(a) * f.radius, BASE_H + f.height, f.z + Math.sin(a) * f.radius);
      // the nose points along the circle
      f.model.rotation.set(0, Math.PI - a, 0);
      for (const [part, axis] of f.spin) part.rotation[axis] += dt * 24;
    }
  }
}
