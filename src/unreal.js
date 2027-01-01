// The game inside Unreal Engine (output/unreal). Started with ?ue by the Unreal project, never on the web.
// Everything the game does stays the same code as on the web: farming, quests, police, food, online play. Only the picture is made by Unreal:
// this file takes the place of the WebGL renderer and tells Unreal over a local socket what stands where. Unreal draws it with Nanite and Lumen
// and sends the mouse and the keys back. The format is described in output/unreal/Source/Ayutthaya/Public/AyuProtocol.h; both must fit.
import * as THREE from 'three';
import { A, Batch, U } from './assets.js';
import { begin as handsFree } from './grip.js';

let M;                                                         // the map: it can only be made once the sizes of the models are known, so attach() brings it
export const VERSION = 1;
const T = { VIEW: 1, GEOM: 2, DROP: 3, SET: 4, GONE: 5, BONES: 6, SPRITES: 7 };
export const KIND = { model: 0, skin: 1, city: 2, glass: 3, soil: 4, water: 5, glow: 6, wire: 7 };
const NEAR = 130, IDLE = 240;                                  // metres in which rooms are furnished; pictures until an unused shape is given back

/** Grows by itself; every block starts with its kind and its length and ends on four bytes. */
class Out {
  constructor() { this.b = new ArrayBuffer(1 << 20); this.view(); this.n = 0; }

  view() { this.f = new Float32Array(this.b); this.u = new Uint32Array(this.b); this.c = new Uint8Array(this.b); }

  room(k) { if ((this.n + k) * 4 <= this.b.byteLength) return; const o = this.c, n = this.n * 4; this.b = new ArrayBuffer(Math.max(this.b.byteLength * 2, (this.n + k) * 4 + 65536)); this.view(); this.c.set(o.subarray(0, n)); }

  start(frame) { this.n = 0; this.u[this.n++] = 0x31555941; this.u[this.n++] = frame; }        // 'AYU1'

  open(type) { this.room(2); this.u[this.n++] = type; this.at = this.n++; }

  close() { this.u[this.at] = (this.n - this.at - 1) * 4; }

  ints(...L) { this.room(L.length); for (const v of L) this.u[this.n++] = v; }

  nums(...L) { this.room(L.length); for (const v of L) this.f[this.n++] = v; }

  text(s) { const t = new TextEncoder().encode(s), k = Math.ceil(t.length / 4); this.room(k + 1); this.u[this.n++] = t.length; this.u.fill(0, this.n, this.n + k); this.c.set(t, this.n * 4); this.n += k; }
}

/** Stands where three.js expects its renderer. */
export class Mirror {
  constructor(canvas) {
    Object.assign(this, { domElement: canvas, shadowMap: {}, toneMapping: 0, toneMappingExposure: 1, autoClear: true, xr: { enabled: false }, capabilities: { isWebGL2: true, maxTextureSize: 16384 }, info: { autoReset: true, reset() {}, render: { calls: 0, triangles: 0 }, memory: { geometries: 0, textures: 0 }, programs: [] }, properties: { get: () => ({}) } });
    this.out = new Out(); this.frame = 0; this.ids = new WeakMap(); this.next = 1; this.geos = new Map(); this.sets = new Map(); this.sent = 0; this.skipped = 0; this.target = null;
    this.connect();
  }

  setPixelRatio() {} setSize() {} compile() {} initTexture() {} clear() {} dispose() {} getContext() { return null; }
  getRenderTarget() { return this.target; } setRenderTarget(t) { this.target = t; }

  connect() {
    const s = this.ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ayu?v=${VERSION}`); s.binaryType = 'arraybuffer';
    s.onopen = () => { this.geos.clear(); this.ids = new WeakMap(); this.sets.clear(); this.bones = null; this.on = true; };      // the other side knows nothing yet
    s.onclose = () => { this.on = false; setTimeout(() => this.connect(), 1000); };
    s.onmessage = (e) => { try { this.heard?.(JSON.parse(e.data)); } catch (x) { console.warn('unreal:', x); } };
  }

  id(o) { let i = this.ids.get(o); if (!i) this.ids.set(o, i = this.next++); return i; }

  render(scene, cam) {
    if (!this.on || this.target || scene !== this.g?.scene) return;
    if (this.ws.bufferedAmount > 6e7) { this.skipped++; return; }        // Unreal is busy (it builds shaders at the first start): what is missed is sent with the next picture
    const o = this.out; this.frame++;
    scene.updateMatrixWorld();
    o.start(this.frame);
    this.view(cam); this.skeleton(); this.sprites();
    const seen = this.seen = new Set();
    const walk = (x) => { if (!x.visible) return; if (x.isMesh || x.isLineSegments) this.thing(x); for (const c of x.children) walk(c); };
    for (const c of scene.children) walk(c);
    const gone = [...this.sets.keys()].filter((k) => !seen.has(k));
    if (gone.length) { o.open(T.GONE); o.ints(gone.length, ...gone); o.close(); for (const k of gone) this.sets.delete(k); }
    const old = []; for (const [k, v] of this.geos) if (this.frame - v.used > IDLE) { old.push(k); this.geos.delete(k); }
    if (old.length) { o.open(T.DROP); o.ints(old.length, ...old); o.close(); }
    this.ws.send(new Uint8Array(o.b, 0, o.n * 4)); this.sent += o.n * 4;
  }

  view(cam) {
    const o = this.out, g = this.g, w = g.world, e = cam.matrixWorld.elements, L = w.sun, d = L.position.clone().sub(L.target.position).normalize(), fog = w.scene.fog, l = g.lampL, t = l.target.position, F = g.fx.flash;
    o.open(T.VIEW);
    o.nums(e[12], e[13], e[14], -e[8], -e[9], -e[10], e[4], e[5], e[6], cam.fov, d.x, d.y, d.z, L.color.r, L.color.g, L.color.b, L.intensity, g.hour, U.uNight.value, w.rain, U.uWet.value, U.uIn.value, fog.density, fog.color.r, fog.color.g, fog.color.b, g.time, g.hall ? 1 : 0, this.grabbed ? 1 : 0, g.set.fps ? 1 : 0);
    o.nums(l.visible ? 1 : 0, l.position.x, l.position.y, l.position.z, t.x, t.y, t.z, F.intensity, F.position.x, F.position.y, F.position.z);
    const q = g.street[0], S = [...this.lamps(e), ...(U.uIn.value > 0 && q ? [q.position.x, q.position.y, q.position.z, -.35 * U.uIn.value] : [])]; o.ints(S.length / 4); o.nums(...S);      // below zero: the lamp of a room
    o.close();
  }

  /** The street lamps near by, each a real light in Unreal. Looked for anew every few metres. */
  lamps(e) {
    if (U.uNight.value < .25) return [];
    if (!this.lit || Math.hypot(this.lit.x - e[12], this.lit.z - e[14]) > 8 || this.lit.n !== this.g.world.changes) {
      const L = []; for (const q of this.g.world.postsNear(e[12], e[14], 130)) if (q.m === 'lamp') L.push(q);
      L.sort((a, b) => (a.x - e[12]) ** 2 + (a.z - e[14]) ** 2 - (b.x - e[12]) ** 2 - (b.z - e[14]) ** 2);
      this.lit = { x: e[12], z: e[14], n: this.g.world.changes, L: L.slice(0, 48).flatMap((q) => [q.x + Math.sin(q.yaw) * 1.5, M.LAND + 6, q.z + Math.cos(q.yaw) * 1.5, 1]) };
    }
    return this.lit.L;
  }

  /** The poses of everybody: all of them once, then only the rows that were written in this picture (hands round a gun). */
  skeleton() {
    const t = U.uBones.value, o = this.out; if (!t) return;
    const { data, width: w, height: h } = t.image, put = (y, n) => { o.open(T.BONES); o.ints(w, h, y, n); o.room(w * n * 4); o.f.set(data.subarray(y * w * 4, (y + n) * w * 4), o.n); o.n += w * n * 4; o.close(); };
    if (this.bones !== t) { this.bones = t; this.bonesAt = t.version; put(0, h); t.onUpdate?.(t); t.clearUpdateRanges(); return; }
    if (this.bonesAt === t.version) return;
    this.bonesAt = t.version;
    if (!t.updateRanges.length) put(0, h); else for (const r of t.updateRanges) { const y = Math.floor(r.start / (w * 4)); put(y, Math.ceil((r.start + r.count) / (w * 4)) - y); }
    t.clearUpdateRanges();
  }

  /** Smoke, sparks and dust (0), stains on the ground (1). */
  sprites() {
    const o = this.out, x = this.g.fx, b = this.g.blood, L = [];
    if (x.m.visible) for (let i = 0; i < x.s.length; i++) if (x.c[i * 4 + 3] > .004) L.push(x.p[i * 3], x.p[i * 3 + 1], x.p[i * 3 + 2], x.s[i], x.c[i * 4], x.c[i * 4 + 1], x.c[i * 4 + 2], x.c[i * 4 + 3], 0);
    if (b.m.visible) for (let i = 0; i < b.K.length / 3; i++) if (b.K[i * 3] > .02) L.push(b.P[i * 4], b.P[i * 4 + 1], b.P[i * 4 + 2], b.P[i * 4 + 3], .13, .006, .005, b.K[i * 3], 1);
    o.open(T.SPRITES); o.room(L.length + 1); o.ints(L.length / 9); o.f.set(L, o.n); o.n += L.length; o.close();
  }

  kind(m) { const w = this.g.world; return m === w.soil ? KIND.soil : m === w.water.material ? KIND.water : m === w.glassMat || m === w.clearMat ? KIND.glass : m === w.mat || m === w.bare ? KIND.city : m.isLineBasicMaterial ? KIND.wire : m.isMeshBasicMaterial ? KIND.glow : -1; }

  /** One thing of the scene: nothing is sent while it stays as it is. */
  thing(x) {
    const q = x.userData.ue, g = x.geometry, kind = q ? (q.skin ? KIND.skin : KIND.model) : this.kind(x.material);
    if (kind < 0 || (x.isInstancedMesh && !x.count)) return;
    const id = this.id(x), n = x.isInstancedMesh ? x.count : 1, geo = q ? 0 : this.shape(x, kind), c = x.material.color, tint = kind === KIND.glow ? [c.r, c.g, c.b, x.material.opacity, x.material.alphaMap ? 1 : 0] : [1, 1, 1, 1, 0];
    if (geo === null) return;
    this.seen.add(id);
    const ver = x.isInstancedMesh ? x.instanceMatrix.version : 0, old = this.sets.get(id);
    if (old && q && old.ver === ver && old.n === n) return;              // nobody touched the list
    const W = q?.skin ? 22 : 15, D = new Float32Array(n * W + 5), P = x.isInstancedMesh ? x.instanceMatrix.array : null, C = x.instanceColor?.array, at = g.attributes, E = x.matrixWorld.elements;
    for (let i = 0, o = 0; i < n; i++) {
      let m = P ? P.subarray(i * 16, i * 16 + 16) : E; if (P && !q && (E[12] || E[13] || E[14] || E[0] !== 1)) m = mul(E, m);
      D[o++] = m[0]; D[o++] = m[1]; D[o++] = m[2]; D[o++] = m[4]; D[o++] = m[5]; D[o++] = m[6]; D[o++] = m[8]; D[o++] = m[9]; D[o++] = m[10]; D[o++] = m[12]; D[o++] = m[13]; D[o++] = m[14];
      for (let k = 0; k < 3; k++) D[o++] = C ? C[i * 3 + k] : 1;
      if (q?.skin) { for (let k = 0; k < 4; k++) D[o++] = at.iAnim.array[i * 4 + k]; for (let k = 0; k < 3; k++) D[o++] = at.iCs.array[i * 3 + k]; }
    }
    D.set(tint, n * W);
    if (old && old.n === n && old.geo === geo && same(old.D, D)) { old.ver = ver; return; }
    this.sets.set(id, { ver, n, geo, D });
    const o = this.out; o.open(T.SET); o.ints(id, kind, geo, n, W); o.text(q ? q.name : ''); o.room(D.length); o.f.set(D, o.n); o.n += D.length; o.close();
  }

  /** A shape that is no model of the packs: ground, roads, water, what is left of a broken building. Sent once -> its number. */
  shape(x, kind) {
    const g = x.geometry, ix = g.index, key = this.id(g), ver = (ix?.version ?? 0) + (g.attributes.position?.version ?? 0), n0 = ix ? ix.count : g.attributes.position?.count ?? 0, old = this.geos.get(key);
    if (old && old.ver === ver && old.n0 === n0) { old.used = this.frame; return old.id; }
    if (!n0) return null;
    const id = this.next++, o = this.out, at = g.attributes, P = at.position, N = at.normal, UV = at.uv, C = at.aCol, L = at.aLay, AO = at.aAO, X = at.aMix;
    if (kind === KIND.wire) { o.open(T.GEOM); const s = P.array, k = s.length / 6; o.ints(id, k * 8, k * 12); this.ribbons(s, k); o.close(); } else {
      const map = new Map(), I = new Uint32Array(n0); for (let i = 0; i < n0; i++) { const v = ix ? ix.getX(i) : i; let j = map.get(v); if (j === undefined) map.set(v, j = map.size); I[i] = j; }
      o.open(T.GEOM); o.ints(id, map.size, n0); o.room(map.size * 16 + n0); const f = o.f; let p = o.n;
      for (const v of map.keys()) {
        f[p++] = P.getX(v); f[p++] = P.getY(v); f[p++] = P.getZ(v);
        f[p++] = N ? N.getX(v) : 0; f[p++] = N ? N.getY(v) : 1; f[p++] = N ? N.getZ(v) : 0;
        f[p++] = UV ? UV.getX(v) : 0; f[p++] = UV ? UV.getY(v) : 0;
        if (X) { f[p++] = X.getX(v); f[p++] = X.getY(v); f[p++] = X.getZ(v); f[p++] = X.getW(v); } else { f[p++] = C ? C.getX(v) : 1; f[p++] = C ? C.getY(v) : 1; f[p++] = C ? C.getZ(v) : 1; f[p++] = AO ? AO.getX(v) : 1; }
        f[p++] = L ? L.getX(v) : 0; f[p++] = L ? L.getY(v) : 0; f[p++] = L ? L.getZ(v) : 0; f[p++] = 0;
      }
      o.n = p; o.u.set(I, o.n); o.n += n0; o.close();
    }
    if (old) { o.open(T.DROP); o.ints(1, old.id); o.close(); }
    this.geos.set(key, { id, ver, n0, used: this.frame });
    return id;
  }

  /** Cables are lines on the web; here every piece is two thin crossed strips. */
  ribbons(s, k) {
    const o = this.out, r = .012, wire = A.L.Rubber; o.room(k * 140);
    for (let i = 0; i < k; i++) { const a = s.subarray(i * 6, i * 6 + 6), dx = a[3] - a[0], dz = a[5] - a[2], l = Math.hypot(dx, dz) || 1, sx = dz / l * r, sz = -dx / l * r;
      for (const [x, y, z] of [[sx, 0, sz], [0, r, 0]]) for (const [e, g] of [[0, 1], [0, -1], [3, 1], [3, -1]]) o.nums(a[e] + x * g, a[e + 1] + y * g, a[e + 2] + z * g, y ? sx / r : 0, y ? 0 : 1, y ? sz / r : 0, 0, 0, .1, .1, .1, 1, wire, 0, 0, 0); }
    for (let i = 0; i < k * 2; i++) { const b = i * 4; o.ints(b, b + 1, b + 2, b + 2, b + 1, b + 3); }
  }
}

const mul = (a, b) => { const r = new Float32Array(16); for (let c = 0; c < 4; c++) for (let i = 0; i < 4; i++) r[c * 4 + i] = a[i] * b[c * 4] + a[4 + i] * b[c * 4 + 1] + a[8 + i] * b[c * 4 + 2] + a[12 + i] * b[c * 4 + 3]; return r; };
const same = (a, b) => { if (a.length !== b.length) return false; for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false; return true; };

/** Before the game is made: the page lets the picture of Unreal through, and the mouse is held by Unreal. */
export function prepare() {
  const d = document, s = d.createElement('style'); s.textContent = 'html,body{background:transparent!important}canvas#view{opacity:0}'; d.head.append(s); d.documentElement.classList.add('ue');
  const R = window.__ue = { el: null }, tell = () => d.dispatchEvent(new Event('pointerlockchange'));
  Object.defineProperty(d, 'pointerLockElement', { configurable: true, get: () => R.el });
  Element.prototype.requestPointerLock = function () { R.el = this; tell(); return Promise.resolve(); };
  d.exitPointerLock = () => { if (R.el) { R.el = null; tell(); } };
}

/** Once the game stands: lists for Unreal instead of levels of detail for a browser. */
export function attach(g) {
  M = g.M;
  const w = g.world, R = g.R, none = new THREE.BufferGeometry(), lock = window.__ue; R.g = g;
  Object.defineProperty(R, 'grabbed', { get: () => !!lock.el });
  w.pm = { fromScene: () => ({ texture: null, dispose() {} }) }; w.far.update = w.lamps.update = () => {}; w.fine.tick = () => {};
  w.cull = false; w.changes = 0;
  w.make = w.budget = 1e9;
  const sets = { still: {}, rooms: {}, doors: {}, grass: {} }, dirty = new Set(M.items.map((o) => o.m));
  // one list for a model, whatever level the game asks for: Nanite takes care of the detail
  w.batch = (m, l) => { const k = l === 'pane' ? m + '__pane' : m; return w.batches[k] ??= list(k, false); };
  w.soon = (m, l, only) => (only ? null : w.batch(m, l));
  w.hand = (m) => w.batch(m, 0);
  w.person = (m, l) => { const k = m + (String(l)[0] === 'x' ? '__hold' : ''); return w.batches['#' + k] ??= list(k, true); };
  const list = (name, skin) => { const b = new Batch(w.still, none, w.mat, w.depth, { skin, cap: 16 }); b.mesh.userData.ue = { name, skin }; return b; };
  const fill = (k, f) => { const old = w.batches, B = w.batches = sets[k]; for (const i in B) if (!f.only || f.only.has(i.replace('__pane', ''))) B[i].begin(); f(); for (const i in B) if (!f.only || f.only.has(i.replace('__pane', ''))) B[i].end(); w.batches = old; };
  for (const k of ['insert', 'remove']) { const f = w[k]; w[k] = function (o) { dirty.add(o.m); w.changes++; return f.call(this, o); }; }
  w.setLean = () => {};
  const at = { rooms: [1e9, 0, 0], grass: [1e9, 0, 0] }, moved = (k, x, z, d) => { const a = at[k]; if (Math.hypot(x - a[0], z - a[1]) < d && a[2] === w.changes) return false; at[k] = [x, z, w.changes]; return true; };
  w.begin = function (camera) {
    this.eye = camera.position; handsFree();
    for (const k in this.batches) this.batches[k]?.begin();
    this.fr.setFromProjectionMatrix(this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const { x, z } = camera.position, D = this.detail;
    if (dirty.size) { const only = new Set(dirty); dirty.clear(); const f = () => { for (const c of this.cells) for (const m of only) { const q = c.t.get(m); if (q) for (const o of q.list) { this.batch(m, 0).push(o.mx, o.c); if (A.models[m].pane) this.batch(m, 'pane').push(o.mx, o.c); } } }; f.only = only; fill('still', f); }
    const room = moved('rooms', x, z, 10) || !!A.hold !== this.held;
    if (room) {
      this.held = !!A.hold; this.close0 = [];
      for (const c of this.cells) if (Math.abs(c.x - x) < NEAR + 120 && Math.abs(c.z - z) < NEAR + 120) for (const [m, q] of c.t) if (A.models[m].slots || A.models[m].doors) for (const o of q.list) if (Math.hypot(o.x - x, o.z - z) - A.models[m].reach < NEAR) this.close0.push(o);
      fill('rooms', () => { for (const o of this.close0) if (A.models[o.m].slots) for (const s of this.stood(o)) { this.batch(s.m, 0).push(s.mx, s.c); if (A.models[s.m].pane) this.batch(s.m, 'pane').push(s.mx); } });
    }
    const busy = this.doors.moving.size > 0;
    if (room || busy || this.busy) fill('doors', () => { for (const o of this.close0) if (A.models[o.m].doors) this.doors.draw(o, 0, D); });
    this.busy = busy;
    if (moved('grass', x, z, 5)) fill('grass', () => { this.grass(x, z, D); this.lawn(x, z); });
  };
  w.dome.visible = false; g.weather.m.visible = false; const rain = g.weather.draw; g.weather.draw = function (c) { rain.call(this, c); this.m.visible = false; };
  g.coarse = false; g.pace.tick = () => {};
  for (const k of ['uC', 'uN', 'uP']) U[k].value.image.data = null;      // Unreal has pictures of its own
  g.size = () => { g.canvas.width = innerWidth; g.canvas.height = innerHeight; g.cam.c.aspect = innerWidth / innerHeight; g.cam.c.updateProjectionMatrix(); };
  g.apply = () => { w.lush = true; w.detail = 1.8; w.reachK = 1; g.sound.mute(!g.set.snd); g.crowd.maxCars = 36; g.crowd.maxPeds = 70; g.pace.cap = +g.set.cap || 0; g.pace.reset(); g.size(); };
  g.fullscreen = () => R.ws.send(JSON.stringify({ k: 'full' }));
  // the mouse and the keys while Unreal holds the mouse; in menus the page gets them by itself
  const key = (t, c) => document.body.dispatchEvent(new KeyboardEvent(t, { code: c, key: c, bubbles: true, cancelable: true })), mouse = (t, o) => g.canvas.dispatchEvent(new MouseEvent(t, { bubbles: true, cancelable: true, ...o }));
  R.heard = (m) => {
    if (m.k === 'key') { if (m.down && m.code === 'Escape' && lock.el) document.exitPointerLock(); key(m.down ? 'keydown' : 'keyup', m.code); }
    if (m.k === 'look' && lock.el) mouse('mousemove', { movementX: m.x, movementY: m.y });
    if (m.k === 'btn') mouse(m.down ? 'mousedown' : 'mouseup', { button: m.b });
    if (m.k === 'wheel') dispatchEvent(new WheelEvent('wheel', { deltaY: m.d }));
    if (m.k === 'blur') { if (lock.el) document.exitPointerLock(); g.input.stop(); }
  };
}
