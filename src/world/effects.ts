/** Crash: smoke puffs and the pilot floating down under a parachute. */
import {
  CylinderGeometry, DoubleSide, Group, Mesh, MeshBasicMaterial, MeshStandardMaterial, Scene, SphereGeometry, Sprite,
  SpriteMaterial, Texture, Vector3, BufferGeometry, Line, LineBasicMaterial,
} from 'three';
import { heightAt } from '../sim/terrain';
import { cloudPuff } from './textures';

interface Puff { sprite: Sprite; vel: Vector3; age: number }

export class Effects {
  private puffs: Puff[] = [];
  private chute = new Group();
  private texture: Texture = cloudPuff();

  constructor(private scene: Scene) {
    const canopy = new Mesh(new SphereGeometry(4, 20, 8, 0, Math.PI * 2, 0, Math.PI / 2.4),
      new MeshStandardMaterial({ color: '#ff7a29', side: DoubleSide, roughness: 0.8 }));
    canopy.position.y = 3;
    const body = new Mesh(new CylinderGeometry(0.35, 0.4, 1.5, 10), new MeshStandardMaterial({ color: '#46603f' }));
    body.position.y = -1.5;
    const head = new Mesh(new SphereGeometry(0.35, 12, 10), new MeshBasicMaterial({ color: '#e8e4da' }));
    head.position.y = -0.5;
    this.chute.add(canopy, body, head);
    const lines = new LineBasicMaterial({ color: '#333333' });
    for (let i = 0; i < 6; i++) {
      const a = (i / 6) * Math.PI * 2;
      this.chute.add(new Line(new BufferGeometry().setFromPoints(
        [new Vector3(Math.cos(a) * 3.8, 3.9, Math.sin(a) * 3.8), new Vector3(0, -0.8, 0)]), lines));
    }
    this.chute.visible = false;
    scene.add(this.chute);
  }

  crash(at: Vector3): void {
    for (let i = 0; i < 16; i++) {
      const sprite = new Sprite(new SpriteMaterial({ map: this.texture, color: i < 5 ? '#ffb35a' : '#555a60',
        transparent: true, depthWrite: false }));
      sprite.position.copy(at);
      this.scene.add(sprite);
      this.puffs.push({ sprite, age: 0,
        vel: new Vector3((Math.random() - 0.5) * 16, Math.random() * 12 + 2, (Math.random() - 0.5) * 16) });
    }
    this.chute.position.set(at.x + 6, Math.max(heightAt(at.x, at.z), 0, at.y) + 26, at.z + 6);
    this.chute.visible = true;
  }

  update(dt: number): void {
    for (const p of this.puffs) {
      p.age += dt;
      p.sprite.position.addScaledVector(p.vel, dt);
      p.vel.multiplyScalar(1 - dt * 0.9);
      p.sprite.scale.setScalar(2.5 + p.age * 4.5);
      p.sprite.material.opacity = Math.max(0, 0.6 - p.age * 0.18);
    }
    this.puffs = this.puffs.filter((p) => {
      if (p.age < 3.4) return true;
      this.scene.remove(p.sprite);
      p.sprite.material.dispose();
      return false;
    });
    if (this.chute.visible) {
      this.chute.position.y -= dt * 4;
      this.chute.rotation.z = Math.sin(this.chute.position.y * 0.4) * 0.12;
    }
  }

  clear(): void {
    this.chute.visible = false;
  }
}
