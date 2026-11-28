/** The rings of the mini-game, each with its address floating above it. */
import { Group, Mesh, MeshBasicMaterial, PerspectiveCamera, Scene, TorusGeometry, Vector3 } from 'three';
import { RING_RADIUS, type Gates } from '../sim/gates';
import { $ } from '../ui/hud';

type Box = { x: number; y: number; w: number; h: number };

export class GateView {
  private rings: Group[] = [];
  private labels: HTMLElement[] = [];
  private built: Gates | null = null;

  constructor(private scene: Scene) {}

  private build(g: Gates): void {
    this.clear();
    this.built = g;
    const geometry = new TorusGeometry(RING_RADIUS, 1.7, 10, 48);
    for (const station of g.stations) {
      const group = new Group();
      for (const gate of station.gates) {
        // all three look the same: only the address tells them apart
        const ring = new Mesh(geometry, new MeshBasicMaterial({ color: '#ffd24a', transparent: true, fog: false }));
        ring.position.copy(gate.pos);
        ring.scale.setScalar(this.scale);
        group.add(ring);
      }
      this.scene.add(group);
      this.rings.push(group);
    }
    this.labels = [0, 1, 2].map(() => {
      const label = document.createElement('b');
      label.dir = 'ltr';
      $('gate-labels').appendChild(label);
      return label;
    });
  }

  /** Easy mode draws (and counts) larger rings. */
  scale = 1;

  update(g: Gates | null, camera: PerspectiveCamera): void {
    $('gatehud').hidden = !g;
    document.body.classList.toggle('routing', !!g?.stations[g.next]?.table.length);
    if (!g) {
      if (this.built) this.clear();
      return;
    }
    if (this.built !== g) this.build(g);
    this.rings.forEach((group, i) => {
      group.visible = i >= g.next && i < g.next + 2;
      for (const ring of group.children) {
        ((ring as Mesh).material as MeshBasicMaterial).opacity = i === g.next ? 0.95 : 0.25;
      }
    });
    const station = g.stations[g.next];
    // outer rings first: when two addresses would collide, the later one (the middle) steps up
    const buttons = $('buttons').getBoundingClientRect(), placed: Box[] = [];
    for (const i of [0, 2, 1]) {
      const label = this.labels[i]!, gate = station?.gates[i];
      if (!gate) {
        label.hidden = true;
        continue;
      }
      const at = gate.pos.clone().add(new Vector3(0, RING_RADIUS * this.scale + 9, 0));
      const view = at.clone().applyMatrix4(camera.matrixWorldInverse), ndc = at.project(camera);
      label.hidden = view.z > 0;
      if (label.hidden) continue;
      label.textContent = gate.label;
      const w = label.offsetWidth, h = label.offsetHeight;
      let x = ((Math.max(-0.82, Math.min(0.82, ndc.x)) + 1) / 2) * innerWidth;
      let y = ((1 - Math.max(-0.5, Math.min(0.6, ndc.y))) / 2) * innerHeight;
      x = Math.max(w / 2 + 4, Math.min(innerWidth - w / 2 - 4, x));
      // never under the buttons in the corner, and never on another address: slide left, then step up
      const hits = (o: Box) => Math.abs(o.x - x) < (o.w + w) / 2 + 3 && Math.abs(o.y - y) < (o.h + h) / 2 + 2;
      for (let tries = 0; tries <= placed.length; tries++) {
        if (y - h / 2 < buttons.bottom + 2) x = Math.min(x, buttons.left - w / 2 - 4);
        const other = placed.find(hits);
        if (!other) break;
        y = other.y - (other.h + h) / 2 - 3;
      }
      placed.push({ x, y, w, h });
      label.style.transform = `translate(${x}px, ${y}px) translate(-50%, -50%)`;
    }
    if (station) {
      $('gate-title').textContent = station.title;
      $('gate-net').textContent = station.ask;
      $('gate-table').hidden = !station.table.length;
      $('gate-table').textContent = station.table.join('\n');
    }
    $('gate-count').textContent = `${Math.min(g.next + 1, g.stations.length)} / ${g.stations.length}`;
    $('gate-score').textContent = String(g.score);
  }

  clear(): void {
    for (const group of this.rings) this.scene.remove(group);
    this.labels.forEach((l) => l.remove());
    this.rings = [];
    this.labels = [];
    this.built = null;
  }
}
