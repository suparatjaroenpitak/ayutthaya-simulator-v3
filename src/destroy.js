// Breakable buildings. The fracture chunks of a model are split into the parts that really touch (tools/hold.py): every part knows its
// neighbours, its weight and how much of it a horizontal cut meets; every prop and door knows what carries it. Hits knock parts loose.
// What has no way to the ground any more falls at once; where the walls that are left are too few for the weight above them, or stand
// on one side only, everything above comes down a moment later, towards the weak side. Falling things are Rapier rigid bodies.
import * as THREE from 'three';
import RAPIER from '@dimforge/rapier3d-compat';
import { A, rangeGeometry } from './assets.js';
import * as M from './map.js';
import { clamp } from './util.js';
import { doorsOf } from './doors.js';

const cache = new Map(), TOUGH = { ruin: 1.35, temple: 1.2, building: 1 }, TIMBER = /^(woodhouse|thai|shopwood|sala|barn|hut|h1[1-9]|h20)$/;
const PLANE = .6, STEP = 1.2, CRUSH = .27, NONE = [];
const PLAIN = 1, BED = 2, WALL = 4, BODY = 8, CAR = 16, groups = (a, b) => (a << 16) | b;      // what touches what

/** The parts of a model and what holds them, prepared once. */
function partsOf(m) {
  if (cache.has(m)) return cache.get(m);
  const E = A.models[m], H = A.hold[m], low = E.river ? E.min[1] : 0;
  const L = H.b.map((q, i) => {
    const b = q.map((v) => v / 100), c = E.chunks[H.c[i]], r = H.r[i], R = [];
    for (let k = 0; k < r.length; k += 2) R.push([c[0], c[1], c[2] + r[k], r[k + 1]]);
    const h = [(b[3] - b[0]) / 2, (b[4] - b[1]) / 2, (b[5] - b[2]) / 2];
    return { i, r: R, hd: null, run: H.h[i], chunk: H.c[i], b, n: [], k: 0, g: b[1] < low + .32, c: [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2], h, v: 8 * Math.max(.1, h[0]) * Math.max(.1, h[1]) * Math.max(.1, h[2]), w: H.m[i], q: H.q[i], p: H.p[i], box: [], top: [] };
  });
  for (let k = 0; k < H.l.length; k += 3) { const [a, b, n] = [H.l[k], H.l[k + 1], H.l[k + 2]]; L[a].n.push([b, n]); L[b].n.push([a, n]); L[a].k += n; L[b].k += n; }
  const cut = (S, list, to) => { for (const [j, ...N] of S) for (const i of N) { const b = list[j], c = L[i].b, q = [0, 1, 2].map((k) => Math.max(b[k], c[k] - .02)), e = [3, 4, 5].map((k) => Math.min(b[k], c[k] + .02)); if (q.every((v, k) => e[k] - v > .005)) L[i][to].push([...q, ...e]); } };
  cut(H.w, E.col, 'box'); cut(H.t, E.top ?? NONE, 'top');
  const own = (E.slots ?? NONE).map(() => []); for (let k = 0; k < H.o.length; k += 2) own[H.o[k + 1]].push(E.col[H.o[k]]);
  const P = { L, low, own, slots: H.s, doors: H.d, mass: L.reduce((s, c) => s + c.w, 0), each: 0, planes: 0, far: null, base: [] };
  P.each = P.mass / E.chunks.length; P.planes = Math.max(0, ...L.map((c) => (c.p.length ? c.p[0] + c.p.length - 1 : 0)));
  const all = new Uint8Array(L.length).fill(1);
  P.far = reach(P, all).map((v) => Math.max(5, v * 1.5 + 2));
  for (let n = 0; n < P.planes; n++) { const B = P.base[n] = new Float32Array(L.length), S = new Uint8Array(L.length); for (const q of above(P, all, n)) for (const i of q.list) { B[i] = q.sup / Math.max(1, q.load); S[i] = q.off > 0 ? 1 : 0; } B.lean = S; }
  cache.set(m, P);
  return P;
}

/** How far every standing part is from the ground, along the parts that touch: sideways costs the most, upwards hardly anything. */
function reach({ L }, alive, far) {
  const cost = new Float32Array(L.length).fill(1e9), q = [];
  for (const c of L) if (alive[c.i] && c.g) { cost[c.i] = 0; q.push(c.i); }
  for (let t = 0; t < q.length; t++) {
    const a = L[q[t]];
    for (const [j] of a.n) {
      if (!alive[j]) continue;
      const b = L[j], up = b.c[1] - a.c[1], w = cost[a.i] + Math.max(0, Math.hypot(b.c[0] - a.c[0], b.c[2] - a.c[2]) - .5) * (up > .6 * (a.h[1] + b.h[1]) ? .3 : 1) + (up < 0 ? -up * .5 : up * .03);
      if (w < cost[j] - .01 && !(far && w > far[j])) { cost[j] = w; q.push(j); }
    }
  }
  return cost;
}

/** The connected pieces above the cut number n: their weight, what of them the cut meets, and how far the weight hangs over. */
function above({ L, low }, alive, n) {
  const y = low + PLANE + n * STEP, seen = new Uint8Array(L.length), out = [];
  for (const s of L) {
    if (seen[s.i] || !alive[s.i] || s.b[4] <= y) continue;
    const list = [s.i]; seen[s.i] = 1;
    for (let t = 0; t < list.length; t++) for (const [j] of L[list[t]].n) if (!seen[j] && alive[j] && L[j].b[4] > y) { seen[j] = 1; list.push(j); }
    let load = 0, sup = 0, x = 0, z = 0, sx = 0, sz = 0; const B = [1e9, 1e9, -1e9, -1e9];
    for (const i of list) {
      const c = L[i], k = c.p.length && n >= c.p[0] ? c.p[n - c.p[0] + 1] ?? 0 : 0;
      if (c.c[1] > y) { load += c.w; x += c.c[0] * c.w; z += c.c[2] * c.w; }
      if (k) { sup += k; sx += c.c[0] * k; sz += c.c[2] * k; B[0] = Math.min(B[0], c.b[0]); B[1] = Math.min(B[1], c.b[2]); B[2] = Math.max(B[2], c.b[3]); B[3] = Math.max(B[3], c.b[5]); }
    }
    if (load) { x /= load; z /= load; } if (sup) { sx /= sup; sz /= sup; }
    out.push({ y, list, load, sup, lean: [x - sx, z - sz], off: load && sup ? Math.max(B[0] - x, x - B[2], B[1] - z, z - B[3]) : -1 });
  }
  return out;
}

/** A hull, or null where the points lie in one plane. */
function solid(P) { const c = RAPIER.ColliderDesc.convexHull(P), q = c?.shape.intoRaw(); if (!q) return null; q.free(); return c; }

/** Only the list of triangles is this building's own. The points belong to every building of its kind and exist on the graphics card alone: throwing them away takes the walls of all of them. */
function release(g) { for (const k in g.attributes) g.deleteAttribute(k); g.dispose(); }

/** Points that wrap a model's box. */
const boxOf = (m) => { const q = A.models[m]; return [q.min, q.max]; };

export class Destroy {
  constructor(game) {
    this.g = game;
    this.rw = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
    this.rw.createCollider(RAPIER.ColliderDesc.cuboid(4000, 1, 4000).setTranslation(0, M.LAND - 1, 0).setFriction(.9).setCollisionGroups(groups(PLAIN, BODY)));
    this.bodies = [];
    this.max = 170;
    this.acc = 0;
    this.movers = [];                                           // kinematic boxes for vehicles near debris
    this.total = 0;
    this.due = new Map();                                       // damaged buildings that creak: when their statics are looked at again
  }

  static async init() {
    await RAPIER.init();
    const w = new RAPIER.World({ x: 0, y: -9.81, z: 0 }), P = Float32Array.from([0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 1, 1, 1]);      // once in private: the first steps are the slow ones
    w.createCollider(RAPIER.ColliderDesc.cuboid(9, 1, 9));
    for (let i = 0; i < 12; i++) w.createCollider(i % 2 ? RAPIER.ColliderDesc.convexHull(P) : RAPIER.ColliderDesc.cuboid(.4, .4, .4), w.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(i % 3, 1.5 + i * .5, i % 2)));
    for (let i = 0; i < 20; i++) w.step();
    w.free();
  }

  /** The building next to the player is looked at before anything hits it: the first time takes a moment. */
  ready(dt) {
    if ((this.look = (this.look ?? 1) - dt) > 0 || !A.hold) return;
    this.look = .4;
    const p = this.g.player;
    for (const o of this.g.world.close(p.x, p.z)) if (A.hold[o.m] && !A.models[o.m].wait && !cache.has(o.m)) { partsOf(o.m); return; }
  }

  state(o) {
    const P = this.g.phys;
    let d = P.damaged.get(o);
    if (d) return d;
    const Q = partsOf(o.m), L = Q.L, m = A.models[o.m];
    d = { o, Q, L, alive: new Uint8Array(L.length).fill(1), props: new Uint8Array(Q.slots.length).fill(1), doors: new Uint8Array(Q.doors.length).fill(1), hp: o.wear ??= L.map(() => 1), glass: A.hold[o.m].x ?? NONE, boxes: [], tops: [], left: L.length, frac: 1, rev: 0, by: 'player' };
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
    const m = A.models[d.o.m], hd = m.hd, live = d.L.filter((c) => d.alive[c.i]), R = [];
    for (const c of live) {
      if (hd && c.hd?.pack !== hd.pack) { const q = hd.chunks[c.chunk]; c.hd = { pack: hd.pack, r: [] }; for (let k = 0; k < c.run.length; k += 2) c.hd.r.push([q[0], q[1], q[2] + c.run[k], c.run[k + 1]]); }
      R.push(...(hd ? c.hd.r : c.r));
    }
    const old = d.mesh.geometry, g = rangeGeometry(hd ? hd.pack : m.pack, R);
    d.mesh.geometry = g;
    release(old);
    d.mesh.visible = live.length > 0;
    d.left = live.length; d.frac = live.reduce((s, c) => s + c.w, 0) / d.Q.mass; d.rev++;
    d.boxes = live.flatMap((c) => c.box);
    d.Q.own.forEach((B, i) => { if (d.props[i]) d.boxes.push(...B); });
    d.tops = live.flatMap((c) => c.top);
    d.solid = null;
  }

  /** Damage in a sphere. power 1 breaks ordinary walls at the centre. Returns how much was knocked loose, in chunks. */
  hit(x, y, z, radius, power, dir = null, by = 'player') {
    let n = 0;
    const touched = [];
    if (!A.hold) return 0;
    for (const o of [...this.g.world.near(x, z)]) {
      const m = A.models[o.m], c = Math.cos(o.yaw), s = Math.sin(o.yaw), dx = x - o.x, dz = z - o.z, p = [dx * c - dz * s, y - o.y, dx * s + dz * c];
      if ([0, 1, 2].some((k) => p[k] < m.min[k] - radius || p[k] > m.max[k] + radius)) continue;
      if (m.wait || !A.hold[o.m]) continue;
      const L = partsOf(o.m).L, was = this.g.phys.damaged.get(o), loose = [], hp = was?.hp ?? (o.wear ??= L.map(() => 1)), tough = (TOUGH[m.kind] ?? 1) * (TIMBER.test(o.m) ? .75 : 1);
      let d = was;
      for (const k of L) {
        if (was && !was.alive[k.i]) continue;
        const q = Math.hypot(...[0, 1, 2].map((a) => Math.max(0, Math.abs(p[a] - k.c[a]) - k.h[a])));
        if (q > radius) continue;
        hp[k.i] -= power * (1 - .65 * q / radius) / (tough * clamp((k.v / 14) ** .3, .5, 1.6));
        if (hp[k.i] <= 0) loose.push(k);
      }
      if (!was && !loose.length) continue;                       // scratches: the building stays as it is
      d ??= this.state(o);
      // what stands in the blast flies too, also where the floor holds
      const T = [], D = [];
      if (power > .8) { const S = m.slots ?? NONE; for (let i = 0; i < S.length; i++) if (d.props[i] && Math.hypot(S[i][1] - p[0], S[i][2] + .3 - p[1], S[i][3] - p[2]) < radius * .8) { d.props[i] = 0; T.push(i); }
        for (const q of doorsOf(o.m)) if (d.doors[q.n] && Math.hypot(q.x - p[0], q.y + q.h / 2 - p[1], q.z - p[2]) < radius * .7) { d.doors[q.n] = 0; D.push(q.n); } }
      if (!loose.length && !T.length && !D.length) continue;
      for (const k of loose) d.alive[k.i] = 0;
      const G = d.glass.filter((i) => d.alive[i]).map((i) => L[i]); d.glass = NONE;
      for (const k of G) d.alive[k.i] = 0;
      const F = this.fallen(d);
      F.parts.push(...G);
      this.rebuild(d);
      this.release(d, loose, T, D, { at: [x, y, z], power, dir });
      this.release(d, F.parts, F.props, F.doors);
      d.by = by; if (loose.length) this.due.set(d, .3 + Math.random() * .3);
      const w = [...loose, ...F.parts].reduce((s, k) => s + k.w, 0) / d.Q.each;
      if (w) { n += Math.max(1, Math.round(w)); touched.push(d); }
    }
    // a never-damaged state with nothing loose still shows all of its parts
    for (const d of this.g.phys.damaged.values()) if (!d.rev) this.rebuild(d);
    if (n) { this.total += n; this.g.onDestroyed?.(n, touched, by, x, y, z); }
    return n;
  }

  /** Parts without a way to the ground, or that only hang on by a corner. */
  unsupported(d) {
    const { L, far } = d.Q, out = [], alive = d.alive.slice();
    for (;;) {
      const cost = reach(d.Q, alive, far), gone = L.filter((c) => alive[c.i] && (cost[c.i] > 1e8 || (!c.g && c.k > 0 && c.n.reduce((s, [j, n]) => s + (alive[j] && cost[j] < 1e8 ? n : 0), 0) < .1 * c.k)));
      if (!gone.length) return out;
      for (const c of gone) { alive[c.i] = 0; out.push(c); }
    }
  }

  /** What has to come down now: parts, then the props and doors that stood or hung on them, and the props on those props. Marks them as gone. */
  fallen(d) {
    const parts = this.unsupported(d), props = [], doors = [], S = d.Q.slots;
    for (const c of parts) d.alive[c.i] = 0;
    const held = (q) => { let a = 0, b = 0; for (let k = 0; k < q.length; k += 2) { a += q[k + 1]; if (q[k] < 0 ? d.props[-1 - q[k]] : d.alive[q[k]]) b += q[k + 1]; } return b > a * .5; };
    for (let more = true; more;) { more = false; for (let i = 0; i < S.length; i++) if (d.props[i] && !held(S[i])) { d.props[i] = 0; props.push(i); more = true; } }
    d.Q.doors.forEach((q, i) => { if (d.doors[i] && !held(q)) { d.doors[i] = 0; doors.push(i); } });
    return { parts, props, doors };
  }

  /** The lowest place where the walls are too weak for what stands on them: everything above it, or null. */
  crushed(d) {
    for (let n = 0; n < d.Q.planes; n++) for (const q of above(d.Q, d.alive, n)) {
      if (!q.sup || q.load < .01 * d.Q.mass) continue;
      const B = d.Q.base[n], k = q.list.find((i) => B[i] > 0), b = k === undefined ? 0 : B[k];
      if (q.sup / q.load >= CRUSH * b && !(q.off > .6 && !B.lean[k])) continue;
      const parts = q.list.filter((i) => d.L[i].c[1] > q.y).map((i) => d.L[i]);
      if (parts.length) return { y: q.y, lean: q.lean, parts };
    }
    return null;
  }

  /** The building gives way where it is too weak. quiet: at once and without rubble, for a loaded game. */
  settle(d, quiet) {
    const c = this.crushed(d);
    if (!c) { if (quiet) this.fallen(d); return false; }
    for (const k of c.parts) d.alive[k.i] = 0;
    const F = this.fallen(d);
    if (quiet) { this.settle(d, true); return true; }
    this.rebuild(d);
    this.release(d, [...c.parts, ...F.parts], F.props, F.doors, { tilt: c.lean, y: c.y });
    const o = d.o, a = Math.cos(o.yaw), s = Math.sin(o.yaw), n = Math.max(1, Math.round([...c.parts, ...F.parts].reduce((t, k) => t + k.w, 0) / d.Q.each)), B = c.parts.reduce((t, k) => [t[0] + k.c[0] / c.parts.length, t[1] + k.c[2] / c.parts.length], [0, 0]);
    this.total += n; this.g.onDestroyed?.(n, [d], d.by, o.x + B[0] * a + B[1] * s, o.y + c.y, o.z - B[0] * s + B[1] * a);
    return true;
  }

  /** The bed of a river house: its rubble sinks to the ground under the water instead of lying on it. */
  bed(d) {
    if (d.bed !== undefined) return d.bed;
    const o = d.o, R = A.models[o.m].reach + 14, N = 20, V = new Float32Array((N + 1) ** 2 * 3), I = []; let min = 1e9;
    for (let j = 0, k = 0; j <= N; j++) for (let i = 0; i <= N; i++) { const x = o.x + (i / N * 2 - 1) * R, z = o.z + (j / N * 2 - 1) * R, y = M.landY(x, z); min = Math.min(min, y); V[k++] = x; V[k++] = y; V[k++] = z; if (i < N && j < N) { const a = j * (N + 1) + i; I.push(a, a + N + 1, a + 1, a + 1, a + N + 1, a + N + 2); } }
    if (min > M.LAND - .3) return d.bed = false;
    this.rw.createCollider(RAPIER.ColliderDesc.trimesh(V, new Uint32Array(I)).setFriction(1).setCollisionGroups(groups(BED, BODY)), this.fix(d));
    return d.bed = true;
  }

  /** What still stands stops what falls: a fixed body with the walls and floors of every part. */
  fix(d) {
    if (d.fix) return d.fix;
    const o = d.o, f = d.fix = this.rw.createRigidBody(RAPIER.RigidBodyDesc.fixed().setTranslation(o.x, o.y, o.z).setRotation({ x: 0, y: Math.sin(o.yaw / 2), z: 0, w: Math.cos(o.yaw / 2) }));
    d.walls = d.L.map((c) => (d.alive[c.i] ? c.box.map((b) => this.rw.createCollider(RAPIER.ColliderDesc.cuboid((b[3] - b[0]) / 2, (b[4] - b[1]) / 2, (b[5] - b[2]) / 2).setTranslation((b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2).setFriction(.8).setCollisionGroups(groups(WALL, BODY)), f)) : null));
    return f;
  }

  /** Parts, props and doors become loose bodies. how: {at, power, dir} of a blast, or {tilt, y} of a building that leans. */
  release(d, parts, props, doors, how = {}) {
    if (!parts.length && !props.length && !doors.length) return;
    this.fix(d); this.bed(d);
    d.L.forEach((c) => { if (!d.alive[c.i] && d.walls[c.i]) { for (const q of d.walls[c.i]) this.rw.removeCollider(q, true); d.walls[c.i] = null; } });
    const o = d.o, p = this.g.player, W = this.g.world, m = A.models[o.m], list = [];
    for (const k of parts) list.push([Math.max(...k.h) * 2, () => this.free(d, k, how)]);
    if (props.length) { const S = W.stood(o); for (const i of props) { const w = S[i]; list.push([w.r * (Math.hypot(w.x - p.x, w.z - p.z) < 30 ? 1.2 : .5), () => this.loose(d, w.m, w.mx, w.c ?? null, how)]); } }
    if (doors.length) { const X = this.g.doors.matrices(o), D = doorsOf(o.m); for (const n of doors) for (const i of D[n].L) { const q = m.doors[i]; list.push([q[6] * .5, () => this.loose(d, 'leaf_' + q[0], X[i], q.c ??= q.slice(10, 13), how)]); } }
    // the biggest things first; what is too much for the computer goes under in the dust, it never stays behind in the air
    list.sort((a, b) => b[0] - a[0]);
    const room = Math.min(list.length, Math.round(this.max * .85));
    for (let n = this.bodies.length + room - this.max; n > 0; n--) this.drop(this.bodies.shift());
    for (let i = 0; i < room; i++) list[i][1]();
  }

  body(d, x, y, z, yaw, e, how, wall, hull) {
    const b = this.rw.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(x, y, z).setRotation({ x: 0, y: Math.sin(yaw / 2), z: 0, w: Math.cos(yaw / 2) }).setLinearDamping(.05).setAngularDamping(.35));
    this.rw.createCollider(((hull && solid(hull)) || RAPIER.ColliderDesc.cuboid(...e)).setFriction(.85).setRestitution(.05).setDensity(1.4).setCollisionGroups(groups(BODY, (d.bed ? BED : PLAIN) | BODY | CAR | (wall ? WALL : 0))), b);
    const R = () => Math.random() - .5, { at, power, dir, tilt } = how;
    if (at) {
      const v = new THREE.Vector3(x - at[0], y - at[1] + .6, z - at[2]).normalize().multiplyScalar(Math.min(9, 2.2 + power * 2.4) * clamp(.75 / Math.max(.1, e[0] * e[1] * e[2] * 8) ** .33, .3, 1))      // the heavier, the slower;
      if (dir) v.addScaledVector(dir, .55);
      const spin = clamp(1.6 / (Math.hypot(...e) + .3), .3, 1.6);
      b.setLinvel({ x: v.x + R(), y: Math.max(v.y, .4), z: v.z + R() }, true);
      b.setAngvel({ x: R() * 4 * spin, y: R() * 3 * spin, z: R() * 4 * spin }, true);
    } else if (tilt) {                                           // all of it turns round the foot of the weak side
      const o = d.o, a = Math.cos(o.yaw), s = Math.sin(o.yaw), l = Math.hypot(...tilt), k = Math.min(.42, l * .16) / (l || 1), u = (tilt[0] * a + tilt[1] * s) * k, v = (-tilt[0] * s + tilt[1] * a) * k, h = Math.max(0, y - o.y - how.y);
      b.setLinvel({ x: u * h + R() * .2, y: 0, z: v * h + R() * .2 }, true);
      b.setAngvel({ x: v + R() * .3, y: R() * .2, z: -u + R() * .3 }, true);
    } else b.setAngvel({ x: R() * .8, y: R() * .4, z: R() * .8 }, true);
    return b;
  }

  /** A part of the building. */
  free(d, k, how) {
    const o = d.o, c = Math.cos(o.yaw), s = Math.sin(o.yaw), x = o.x + k.c[0] * c + k.c[2] * s, y = o.y + k.c[1], z = o.z - k.c[0] * s + k.c[2] * c;
    const e = k.h.map((v) => Math.max(.04, v * .88)), inside = d.boxes.some((b) => [0, 1, 2].every((i) => Math.min(b[i + 3], k.c[i] + e[i]) - Math.max(b[i], k.c[i] - e[i]) > .06));
    const b = this.body(d, x, y, z, o.yaw, e, how, !inside, k.hull ??= Float32Array.from(k.q, (v, i) => (v / 100 - k.c[i % 3]) * .95));           // one that is caught between standing walls slips through them
    const key = o.m + ':' + k.i;
    let g = cache.get(key);
    if (!g) cache.set(key, g = rangeGeometry(A.models[o.m].pack, k.r, new THREE.Sphere(new THREE.Vector3(...k.c), Math.hypot(...k.h))));
    const m = new THREE.InstancedMesh(g, this.g.world.mat, 1);
    m.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(o.c ?? [1, 1, 1]), 3);
    m.customDepthMaterial = this.g.world.depth;
    m.castShadow = m.receiveShadow = true;
    m.frustumCulled = false;
    this.g.scene.add(m);
    this.bodies.push({ b, m, k, t: 0, big: Math.max(...k.h), low: Math.min(...k.h), from: inside ? null : [x, y, z], bed: d.bed, sink: 0, hit: false });
  }

  /** A prop or a door leaf: drawn with the others of its kind, mx is where it stood. */
  loose(d, m, mx, c, how) {
    const C = new THREE.Matrix4().fromArray(mx), yaw = Math.atan2(-mx[2], mx[0]), [a, b] = boxOf(m), p = new THREE.Vector3((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2).applyMatrix4(C);
    const e = [0, 1, 2].map((i) => Math.max(.025, (b[i] - a[i]) / 2 * Math.hypot(mx[i * 4], mx[i * 4 + 1], mx[i * 4 + 2]) * .96));
    C.premultiply(new THREE.Matrix4().makeRotationY(yaw).setPosition(p).invert());
    this.bodies.push({ b: this.body(d, p.x, p.y + .01, p.z, yaw, e, how, true), C, prop: m, c, mx: [...mx], r: Math.hypot(...e), t: 0, big: Math.max(...e), low: Math.min(...e), sink: 0, hit: false });
  }

  drop(q) { if (q.b) this.rw.removeRigidBody(q.b); if (q.m) { this.g.scene.remove(q.m); q.m.dispose(); } }

  /** The loose props and doors. */
  draw(w, c, D) {
    for (const q of this.bodies) {
      if (!q.prop) continue;
      const e = Math.hypot(q.mx[12] - c.x, q.mx[13] - c.y, q.mx[14] - c.z);
      if (e > (12 + 22 * q.r) * D || !w.sees(q.mx[12], q.mx[13], q.mx[14], q.r * 2 + 1)) continue;
      const g = A.models[q.prop].geo;
      w.soon(q.prop, g.h && e < (2.5 + 4 * q.r) * Math.min(1, D) ? 'h' : e < (5 + 7 * q.r) * D || !g[1] ? 0 : 1)?.push(q.mx, q.c);
      if (g.pane) w.soon(q.prop, 'pane')?.push(q.mx, q.c);
    }
  }

  /** A lamp, pole or tree that was knocked over. */
  topple(o, vx, vz) {
    const m = A.models[o.m], s = o.s ?? 1;
    if (o.gone) return;
    o.gone = true;
    this.g.world.remove(o);
    if (o.m === 'powerpole') this.g.world.wires(o);
    if (this.bodies.length >= this.max) this.drop(this.bodies.shift());
    const wide = m.kind === 'tree' || m.kind === 'pole' || m.kind === 'plant' ? null : [0, 2].map((i) => clamp((m.max[i] - m.min[i]) / 2 * s * .8, .1, 3)), h = [wide?.[0] ?? .22, m.max[1] * s / 2, wide?.[1] ?? .22], b = this.rw.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(o.x, o.y + h[1] + .1, o.z).setRotation({ x: 0, y: Math.sin(o.yaw / 2), z: 0, w: Math.cos(o.yaw / 2) }).setAngularDamping(.5));
    this.rw.createCollider(RAPIER.ColliderDesc.cuboid(...h).setFriction(.9).setDensity(2).setCollisionGroups(groups(BODY, PLAIN | BODY | CAR)), b);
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
    this.bodies.push({ b, m: q, k: { c: [0, h[1], 0], h }, t: 0, big: 1, low: .22, s, sink: 0, hit: true });
  }

  update(dt, cars) {
    this.ready(dt);
    const L = this.bodies;
    if (L.length) {
      this.acc = Math.min(this.acc + dt, .1);
      while (this.movers.length < cars.length) { const b = this.rw.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(0, -50, 0)); this.rw.createCollider(RAPIER.ColliderDesc.cuboid(.85, .7, 2).setFriction(.3).setCollisionGroups(groups(CAR, BODY)), b); this.movers.push(b); }
      this.movers.forEach((b, i) => { const c = cars[i]; b.setNextKinematicTranslation(c ? { x: c.x, y: c.y + 1, z: c.z } : { x: 0, y: -50, z: 0 }); if (c) b.setNextKinematicRotation({ x: 0, y: Math.sin(c.yaw / 2), z: 0, w: Math.cos(c.yaw / 2) }); });
      while (this.acc >= 1 / 60) { this.rw.timestep = 1 / 60; this.rw.step(); this.acc -= 1 / 60; }
    }
    for (const [d, t] of this.due) {                             // it creaks for a moment, then the next piece gives way
      if (t > dt) { this.due.set(d, t - dt); continue; }
      this.due.delete(d);
      if (this.g.phys.damaged.get(d.o) === d && this.settle(d)) this.due.set(d, .35 + Math.random() * .3);
    }
    const M4 = this.M4 ??= new THREE.Matrix4(), Q = this.Q ??= new THREE.Quaternion(), V = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1), off = new THREE.Matrix4(), w = this.g.world, E = this.g.player;
    for (let i = L.length - 1; i >= 0; i--) {
      const q = L[i];
      q.t += dt;
      if (q.b) {
        const p = q.at = q.b.translation(), v = q.b.linvel(), slow = Math.hypot(v.x, v.y, v.z) < .5, land = p.y < M.LAND + 3 ? Math.min(M.LAND, M.landY(p.x, p.z)) : M.LAND;
        q.rot = q.b.rotation();
        if (!q.hit && (p.y - Math.min(q.big, 1.5) < land + .5 || (q.t > .3 && v.y > -1 && (q.vy ?? 0) < -3))) {
          q.hit = true;
          if (land < -.3 && p.y < .6) this.g.sound.splash(p); else if (q.big > .8) this.g.fx?.dust(p.x, p.y - q.low + .2, p.z, clamp(q.big * 1.3, 1, 4), 3);
          this.g.debrisLanded?.(p, q.big, { x: v.x, y: Math.min(v.y, q.vy ?? 0), z: v.z });
        }
        q.vy = v.y;
        if (q.from && q.t > 1.6) {                               // wedged where it broke off: it slips out and comes down after all
          if (Math.hypot(p.x - q.from[0], p.y - q.from[1], p.z - q.from[2]) < 1.1 && p.y - q.big > land + .8) { q.b.collider(0).setCollisionGroups(groups(BODY, (q.bed ? BED : PLAIN) | BODY | CAR)); q.b.wakeUp(); }
          q.from = null;
        }
        if (p.y < -30) { this.drop(q); L.splice(i, 1); continue; }
        // rubble on the ground sinks in after a while. It stops holding others first, so that nothing stays up on top of it. What lies on a floor goes when nobody looks.
        if (q.t > (q.big > 1.5 ? 32 : 22) && slow) {
          if (p.y - q.big < land + .35) { this.rw.removeRigidBody(q.b); q.b = null; } else if (q.t > 150 || (q.t > 45 && (!w.sees(p.x, p.y, p.z, q.big * 2) || Math.hypot(p.x - E.x, p.z - E.z) > 70))) { this.drop(q); L.splice(i, 1); continue; }
        } else if (q.b.isSleeping() && q.still) continue;
        q.still = q.b?.isSleeping();
      } else q.sink += dt * .35;
      if (q.sink > 1.1) { this.drop(q); L.splice(i, 1); continue; }
      const s = q.s ?? 1, p = q.at, r = q.rot;
      M4.compose(V.set(p.x, p.y - q.sink * Math.min(1.9, q.big * 1.9 + .1), p.z), Q.set(r.x, r.y, r.z, r.w), one);
      if (q.prop) { M4.multiply(q.C).toArray(q.mx); continue; }
      M4.multiply(off.makeScale(s, s, s).setPosition(-q.k.c[0], -q.k.c[1], -q.k.c[2]));
      q.m.setMatrixAt(0, M4);
      q.m.instanceMatrix.needsUpdate = true;
    }
  }

  /** Which parts are gone, for the save file. */
  save() { const gone = (a) => [...a].map((v, i) => (v ? -1 : i)).filter((i) => i >= 0); return [...this.g.phys.damaged.values()].filter((d) => d.left < d.L.length || d.props.includes(0) || d.doors.includes(0)).map((d) => [d.o.i, gone(d.alive), d.L.length, gone(d.props), gone(d.doors)]); }

  load(S) {
    if (!S?.length) return;
    if (!A.hold) { A.held.then((ok) => { if (ok) this.load(S); }); return; }
    const late = S.filter(([i]) => M.items[i] && A.models[M.items[i].m].wait);                      // houses whose geometry is still on the way
    if (late.length) A.late.then((ok) => { if (ok) this.load(late.filter(([i]) => !this.g.phys.damaged.has(M.items[i]))); });
    for (const [i, gone, n, props, doors] of S) {
      const o = M.items[i];
      if (!o || A.models[o.m].wait || A.hold[o.m]?.b.length !== n) continue;                          // saved before this model was divided like this: it stands again
      const d = this.state(o);
      for (const [a, L] of [[d.alive, gone], [d.props, props], [d.doors, doors]]) for (const k of L ?? NONE) if (k < a.length) a[k] = 0;
      this.settle(d, true); this.rebuild(d);
    }
  }

  /** A building that was changed or repaired: its broken state goes. */
  forget(d) { d.o.wear = undefined; this.g.scene.remove(d.mesh); release(d.mesh.geometry); d.mesh.dispose(); if (d.fix) this.rw.removeRigidBody(d.fix); this.due.delete(d); this.g.phys.damaged.delete(d.o); }

  repairAll() {
    for (const d of [...this.g.phys.damaged.values()]) { this.forget(d); this.g.world.insert(d.o); }
    for (const q of this.bodies.splice(0)) this.drop(q);
    for (const o of M.items) if (o.gone) { o.gone = false; this.g.world.insert(o); }
    this.g.world.wires();
  }
}
