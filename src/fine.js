// The finest level: models near the camera get far more triangles, made here in a worker (tess.js), so nothing has to be downloaded for it.
// On the level "high" only edges and curves get rounder; on "ultra" the relief of brick, wood and soil is modelled too.
import * as THREE from 'three';
import { A, REL } from './assets.js';

const MODEL = 1e5, BODY = 2.4e5, BIG = 4e5, KEEP = (navigator.deviceMemory ?? 8) >= 8 ? 9e6 : 4e6;      // triangles: smallest and largest aim for one model, all together

export class Fine {
  constructor(world) { this.world = world; this.jobs = 0; this.total = 0; this.frame = 0; this.made = new Map(); }

  start() {
    this.w = new Worker(new URL('./tess.worker.js', import.meta.url), { type: 'module' });
    this.w.postMessage({ relief: A.layers.map((l) => (this.full && l.name in REL && !['Concrete', 'PaintedWood', 'Asphalt'].includes(l.name) ? REL[l.name] * .7 : 0)), leaf: A.layers.map((l) => ['Leaf', 'Palm', 'Grass', 'Flower', 'Blade'].includes(l.name)), heights: A.heights });
    this.w.onmessage = ({ data: d }) => { this.jobs--; this.take(d); };
    this.w.onerror = () => { this.dead = true; };
  }

  /** full: with the relief of the surfaces. A change starts again from nothing. */
  mode(full) {
    if (this.full === full) return;
    this.full = full; this.clear(); this.w?.terminate(); this.w = null; this.jobs = 0;
    for (const m of Object.values(A.models)) { m.asked = false; if (m.hd) m.flat = false; }
  }

  /** The level to draw for a model in the finest range: 'x' when it is ready, 'h' until then. */
  level(id) {
    const m = A.models[id];
    if (m.geo.x) { this.made.get(id).at = this.frame; return 'x'; }
    if (!m.hd || m.flat || m.asked || this.dead || this.jobs > 1) return 'h';
    if (!this.w) this.start();
    const [a0, n, b0, c] = m.hd.lod, v0 = a0 - m.hd.pack.v, i0 = b0 - m.hd.pack.i, at = m.hd.pack.at;
    m.asked = true; this.jobs++;
    const pos = at.position.data.array.slice(v0 * 5, (v0 + n) * 5), small = at.aCol.data.array.slice(v0 * 12, (v0 + n) * 12), idx = m.hd.pack.idx.slice(i0, i0 + c), bone = at.aBone && at.aBone.data.array.slice(v0 * 8, (v0 + n) * 8);
    this.w.postMessage({ id, pos, small, idx, skin: bone, budget: bone ? BODY : this.full ? Math.min(BIG, Math.max(MODEL, c / 3 * 4)) : Math.max(6e4, c / 3 * 2) }, [pos.buffer, small.buffer, idx.buffer, ...(bone ? [bone.buffer] : [])]);
    return 'h';
  }

  take(d) {
    const m = A.models[d.id];
    m.asked = false;
    if (d.error || d.after < d.before * 1.05) { m.flat = true; if (d.error) console.warn(d.id, d.error); return; }
    const P = new THREE.InterleavedBuffer(d.pos, 5), B = new THREE.InterleavedBuffer(d.small, 12), S = new THREE.InterleavedBuffer(new Int8Array(d.small.buffer), 12), g = new THREE.BufferGeometry(), I = (b, n, o, k) => new THREE.InterleavedBufferAttribute(b, n, o, k);
    g.setAttribute('position', I(P, 3, 0)); g.setAttribute('uv', I(P, 2, 3)); g.setAttribute('normal', I(S, 3, 0, true)); g.setAttribute('aAO', I(S, 1, 3, true)); g.setAttribute('aCol', I(B, 3, 4, true)); g.setAttribute('aLay', I(B, 3, 8, false));
    if (d.skin) { const w = new THREE.InterleavedBuffer(d.skin, 8); g.setAttribute('aBone', I(w, 4, 0, false)); g.setAttribute('aWeight', I(w, 4, 4, true)); }
    g.setIndex(new THREE.BufferAttribute(d.idx, 1));
    g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);
    g.userData.solid = m.geo.h.userData.solid;
    m.geo.x = g; this.total += d.after; this.made.set(d.id, { n: d.after, from: d.before, at: this.frame });
  }

  /** Once a frame, before drawing: forget what has not been seen for longest when the memory is full. */
  tick() {
    this.frame++;
    while (this.total > KEEP) {
      const [id, o] = [...this.made].sort((a, b) => a[1].at - b[1].at)[0];
      if (o.at > this.frame - 30) break;
      this.drop(id);
    }
  }

  drop(id) {
    this.world.forget(id + 'x'); this.world.lose('#' + id + 'x');
    this.total -= this.made.get(id).n; this.made.delete(id);
    A.models[id].geo.x.dispose(); A.models[id].geo.x = null;
  }

  clear() { for (const id of [...this.made.keys()]) this.drop(id); }
}
