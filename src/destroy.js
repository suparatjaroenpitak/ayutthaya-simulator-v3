// Breakable buildings. Every building model has fracture chunks; hits knock chunks loose, and chunks without a path to the
// ground (more than 3 sideways steps from something that stands) come down too. Loose chunks are Rapier rigid bodies.
import * as THREE from 'three';
import RAPIER from '@dimforge/rapier3d-compat';
import { A, rangeGeometry } from './assets.js';
import * as M from './map.js';
import { clamp, mat } from './util.js';

const cache = new Map(), TOUGH = { ruin: 1.35, temple: 1.2, building: 1 };
function chunksOf(m) {                                          // neighbours are found once per model
  if (cache.has(m)) return cache.get(m);
  const L = A.models[m].chunks.map((c, i) => ({ i, r: c.slice(0, 4), b: c.slice(4), n: [], g: c[5] < .7, c: [(c[4] + c[7]) / 2, (c[5] + c[8]) / 2, (c[6] + c[9]) / 2], h: [(c[7] - c[4]) / 2, (c[8] - c[5]) / 2, (c[9] - c[6]) / 2] }));
  for (const a of L) for (const b of L) if (a.i < b.i) {
    const o = [0, 1, 2].map((k) => Math.min(a.b[k + 3], b.b[k + 3]) - Math.max(a.b[k], b.b[k]));
    if (o.every((v) => v > -.12)) { a.n.push(b.i); b.n.push(a.i); }
  }
  for (const a of L) a.v = 8 * a.h[0] * a.h[1] * a.h[2];
  cache.set(m, L);
  return L;
}

export class Destroy {
  constructor(game) {
    this.g = game;
    this.rw = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
    this.rw.createCollider(RAPIER.ColliderDesc.cuboid(4000, 1, 4000).setTranslation(0, M.LAND - 1, 0).setFriction(.9));
    this.bodies = [];
    this.max = 170;
    this.acc = 0;
    this.movers = [];                                           // kinematic boxes for vehicles near debris
    this.total = 0;
    this.reach = 2.6;                                           // how far a chunk may be from its support
  }

  static async init() { await RAPIER.init(); }

  state(o) {
    const P = this.g.phys;
    let d = P.damaged.get(o);
    if (d) return d;
    const L = chunksOf(o.m), m = A.models[o.m];
    d = { o, alive: new Uint8Array(L.length).fill(1), hp: L.map((c) => 1), boxes: [], tops: [], left: L.length, L };
    d.live = () => L.filter((c) => d.alive[c.i]).map((c) => c.b);
    P.damaged.set(o, d);
    this.g.world.remove(o);
    const g = rangeGeometry((m.hd ?? m).pack, []);
    d.mesh = new THREE.InstancedMesh(g, this.g.world.mat, 1);
    d.mesh.setMatrixAt(0, new THREE.Matrix4().fromArray(o.mx));
    d.mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(o.c ?? [1, 1, 1]), 3);
    d.mesh.castShadow = d.mesh.receiveShadow = true;
    d.mesh.customDepthMaterial = this.g.world.depth;
    const R = Math.hypot(...m.size) / 2 + 1;
    d.mesh.boundingSphere = new THREE.Sphere(new THREE.Vector3(o.x, o.y + m.size[2] / 2, o.z), R);
    this.g.scene.add(d.mesh);
    return d;
  }

  rebuild(d) {
    const m = A.models[d.o.m], hd = m.hd, pack = hd ? hd.pack : m.pack, live = d.L.filter((c) => d.alive[c.i]), col = A.models[d.o.m].col;
    const old = d.mesh.geometry, g = rangeGeometry(pack, live.map((c) => (hd ? hd.chunks[c.i] : c.r)));
    d.mesh.geometry = g;
    old.setIndex(null);
    old.dispose();
    d.mesh.visible = live.length > 0;
    d.left = live.length;
    // a wall box stays while a standing chunk still overlaps a good part of it; big boxes are cut to the chunks
    const cut = (list) => { const out = []; for (const b of list) for (const c of live) {
      const q = [0, 1, 2].map((k) => [Math.max(b[k], c.b[k]), Math.min(b[k + 3], c.b[k + 3])]);
      if (q.every(([lo, hi]) => hi - lo > .03)) out.push([q[0][0], q[1][0], q[2][0], q[0][1], q[1][1], q[2][1]]);
    } return out; };
    d.boxes = cut(col);
    d.tops = cut(m.top ?? []);
    d.solid = null;
  }

  /** Damage in a sphere. power 1 breaks ordinary walls at the centre. Returns number of chunks knocked loose. */
  hit(x, y, z, radius, power, dir = null, by = 'player') {
    let n = 0;
    const touched = [];
    for (const o of [...this.g.world.near(x, z)]) {
      const m = A.models[o.m], c = Math.cos(o.yaw), s = Math.sin(o.yaw), dx = x - o.x, dz = z - o.z, p = [dx * c - dz * s, y - o.y, dx * s + dz * c];
      if ([0, 1, 2].some((k) => p[k] < m.min[k] - radius || p[k] > m.max[k] + radius)) continue;
      if (m.wait) continue;
      const L = chunksOf(o.m), was = this.g.phys.damaged.get(o), loose = [];
      let d = was;
      for (const k of L) {
        if (was && !was.alive[k.i]) continue;
        const q = Math.hypot(...[0, 1, 2].map((a) => Math.max(0, Math.abs(p[a] - k.c[a]) - k.h[a])));
        if (q > radius) continue;
        d ??= this.state(o);
        d.hp[k.i] -= power * (1 - .65 * q / radius) / ((TOUGH[m.kind] ?? 1) * clamp((k.v / 14) ** .3, .5, 1.6));
        if (d.hp[k.i] <= 0) loose.push(k);
      }
      if (!loose.length) continue;
      for (const k of loose) d.alive[k.i] = 0;
      const fall = this.unsupported(d);
      for (const k of fall) d.alive[k.i] = 0;
      for (const k of loose) this.free(d, k, [x, y, z], power, dir);
      for (const k of fall) this.free(d, k, null, 0, null);
      if (!was) this.rebuild(d); else this.rebuild(d);
      n += loose.length + fall.length;
      touched.push(d);
    }
    // a never-damaged state with nothing loose still shows all of its chunks
    for (const d of this.g.phys.damaged.values()) if (!d.boxes.length && d.left === d.L.length) this.rebuild(d);
    if (n) { this.total += n; this.g.onDestroyed?.(n, touched, by, x, y, z); }
    return n;
  }

  unsupported(d) {
    // with less than 45 % of the ground storey left, nothing above can stand
    const G = d.L.filter((c) => c.g), v = (L) => L.reduce((s, c) => s + c.v, 0);
    if (v(G.filter((c) => d.alive[c.i])) < .45 * v(G)) return d.L.filter((c) => d.alive[c.i] && !c.g);
    const cost = new Float32Array(d.L.length).fill(1e9), q = [];
    for (const c of d.L) if (d.alive[c.i] && c.g) { cost[c.i] = 0; q.push(c.i); }
    while (q.length) {
      const i = q.shift(), a = d.L[i];
      for (const j of a.n) {
        if (!d.alive[j]) continue;
        const b = d.L[j], up = b.c[1] - a.c[1], side = up > .35 * (a.h[1] + b.h[1]) ? .25 : up < -.35 * (a.h[1] + b.h[1]) ? 1.6 : 1, w = cost[i] + side;
        if (w < cost[j] - 1e-3 && w <= this.reach) { cost[j] = w; q.push(j); }
      }
    }
    return d.L.filter((c) => d.alive[c.i] && cost[c.i] > 1e8);
  }

  free(d, k, at, power, dir) {
    if (this.bodies.length >= this.max) this.drop(this.bodies.shift());
    const o = d.o, c = Math.cos(o.yaw), s = Math.sin(o.yaw), x = o.x + k.c[0] * c + k.c[2] * s, y = o.y + k.c[1], z = o.z - k.c[0] * s + k.c[2] * c;
    const b = this.rw.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(x, y, z).setRotation({ x: 0, y: Math.sin(o.yaw / 2), z: 0, w: Math.cos(o.yaw / 2) }).setLinearDamping(.05).setAngularDamping(.35));
    const e = k.h.map((v) => Math.max(.08, v * .8));
    this.rw.createCollider(RAPIER.ColliderDesc.cuboid(...e).setFriction(.85).setRestitution(.05).setDensity(1.4), b);
    const R = () => Math.random() - .5;
    if (at) {
      const v = new THREE.Vector3(x - at[0], y - at[1] + .6, z - at[2]).normalize().multiplyScalar(Math.min(9, 2.2 + power * 2.4));
      if (dir) v.addScaledVector(dir, .55);
      b.setLinvel({ x: v.x + R(), y: Math.max(v.y, .4), z: v.z + R() }, true);
      b.setAngvel({ x: R() * 4, y: R() * 3, z: R() * 4 }, true);
    } else b.setAngvel({ x: R() * .8, y: R() * .4, z: R() * .8 }, true);
    const key = o.m + ':' + k.i;
    let g = cache.get(key);
    if (!g) cache.set(key, g = rangeGeometry(A.models[o.m].pack, [k.r], new THREE.Sphere(new THREE.Vector3(...k.c), Math.hypot(...k.h))));
    const m = new THREE.InstancedMesh(g, this.g.world.mat, 1);
    m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(o.c ?? [1, 1, 1]), 3);
    m.customDepthMaterial = this.g.world.depth;
    m.castShadow = m.receiveShadow = true;
    m.frustumCulled = false;
    this.g.scene.add(m);
    this.bodies.push({ b, m, k, t: 0, big: Math.max(...k.h), sink: 0, hit: false });
  }

  drop(q) { this.rw.removeRigidBody(q.b); this.g.scene.remove(q.m); q.m.dispose(); }

  /** A lamp, pole or tree that was knocked over. */
  topple(o, vx, vz) {
    const m = A.models[o.m], s = o.s ?? 1;
    if (o.gone) return;
    o.gone = true;
    this.g.world.remove(o);
    if (this.bodies.length >= this.max) this.drop(this.bodies.shift());
    const h = [.22, m.max[1] * s / 2, .22], b = this.rw.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(o.x, o.y + h[1] + .1, o.z).setRotation({ x: 0, y: Math.sin(o.yaw / 2), z: 0, w: Math.cos(o.yaw / 2) }).setAngularDamping(.5));
    this.rw.createCollider(RAPIER.ColliderDesc.cuboid(...h).setFriction(.9).setDensity(2), b);
    const l = Math.hypot(vx, vz) || 1, w = Math.min(2.4, 14 / m.max[1]);
    b.setLinvel({ x: vx * .35, y: .6, z: vz * .35 }, true);
    b.setAngvel({ x: vz / l * w, y: 0, z: -vx / l * w }, true);
    const g = m.geo[0].clone();
    for (const k in m.geo[0].attributes) g.setAttribute(k, m.geo[0].attributes[k]);
    const q = new THREE.InstancedMesh(m.geo[0], this.g.world.mat, 1);
    q.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(o.c ?? [1, 1, 1]), 3);
    q.customDepthMaterial = this.g.world.depth;
    q.castShadow = q.receiveShadow = true;
    q.frustumCulled = false;
    this.g.scene.add(q);
    this.bodies.push({ b, m: q, k: { c: [0, h[1], 0], h }, t: 0, big: 1, s, sink: 0, hit: true });
  }

  update(dt, cars) {
    const L = this.bodies;
    if (L.length) {
      this.acc = Math.min(this.acc + dt, .1);
      while (this.movers.length < cars.length) { const b = this.rw.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(0, -50, 0)); this.rw.createCollider(RAPIER.ColliderDesc.cuboid(.85, .7, 2).setFriction(.3), b); this.movers.push(b); }
      this.movers.forEach((b, i) => { const c = cars[i]; b.setNextKinematicTranslation(c ? { x: c.x, y: c.y + 1, z: c.z } : { x: 0, y: -50, z: 0 }); if (c) b.setNextKinematicRotation({ x: 0, y: Math.sin(c.yaw / 2), z: 0, w: Math.cos(c.yaw / 2) }); });
      while (this.acc >= 1 / 60) { this.rw.timestep = 1 / 60; this.rw.step(); this.acc -= 1 / 60; }
    }
    const M4 = this.M4 ??= new THREE.Matrix4(), Q = this.Q ??= new THREE.Quaternion(), V = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1), off = new THREE.Matrix4();
    for (let i = L.length - 1; i >= 0; i--) {
      const q = L[i], p = q.b.translation(), r = q.b.rotation(), v = q.b.linvel();
      q.t += dt;
      const slow = Math.hypot(v.x, v.y, v.z) < .5;
      if (!q.hit && p.y - Math.min(q.big, 1.5) < M.LAND + .5) { q.hit = true; if (q.big > .8) this.g.fx?.dust(p.x, M.LAND + .3, p.z, clamp(q.big * 1.3, 1, 4), 3); this.g.debrisLanded?.(p, q.big, v); }
      if (q.t > (q.big > 1.5 ? 26 : 16) && slow) q.sink += dt * .35;
      if (q.sink > 1.1 || p.y < -30) { this.drop(q); L.splice(i, 1); continue; }
      const s = q.s ?? 1;
      M4.compose(V.set(p.x, p.y - q.sink * Math.min(1.6, q.big * 1.1), p.z), Q.set(r.x, r.y, r.z, r.w), one);
      M4.multiply(off.makeScale(s, s, s).setPosition(-q.k.c[0], -q.k.c[1], -q.k.c[2]));
      q.m.setMatrixAt(0, M4);
      q.m.instanceMatrix.needsUpdate = true;
    }
  }

  /** Which chunks are gone, for the save file. */
  save() { return [...this.g.phys.damaged.values()].filter((d) => d.left < d.L.length).map((d) => [d.o.i, [...d.alive].map((v, i) => (v ? -1 : i)).filter((i) => i >= 0), d.L.length]); }

  load(S) {
    const late = (S ?? []).filter(([i]) => M.items[i] && A.models[M.items[i].m].wait);                      // houses whose geometry is still on the way
    if (late.length) A.late.then((ok) => { if (ok) this.load(late.filter(([i]) => !this.g.phys.damaged.has(M.items[i]))); });
    for (const [i, gone, n] of S ?? []) { if (M.items[i] && A.models[M.items[i].m].wait) continue; const o = M.items[i], c = o && A.models[o.m].chunks; if (!c || (n ? n !== c.length : A.models[o.m].rooms)) continue;    // saved before this model got its rooms: it stands again
      const d = this.state(o); for (const k of gone) if (k < d.alive.length) d.alive[k] = 0; this.rebuild(d); }
  }

  repairAll() { for (const d of this.g.phys.damaged.values()) { this.g.scene.remove(d.mesh); this.g.world.insert(d.o); } this.g.phys.damaged.clear();
    for (const o of M.items) if (o.gone) { o.gone = false; this.g.world.insert(o); }
  }
}
