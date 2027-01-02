// The way to the quest: shortest route on the street graph, drawn on both maps and on the road, with turn by turn directions.
// It starts by itself when a quest, an order, a warrant or a job is taken. N (or a tap on the sign) goes on to the next target, then off.
import * as THREE from 'three';
import { nearestRoad } from './actors.js';
import * as M from './map.js';
import { clamp, lerp, wrap } from './util.js';

const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z), COUNT = 22, GAP = 6;
const COLOR = { job: '#f2b705', farm: '#f2b705', order: '#e2711d', sell: '#f2b705', gang: '#ff5a45', way: '#d565c8', hen: '#6fbf4a' };
export const metres = (d) => (d < 1000 ? `${Math.max(10, Math.round(d / 10) * 10)} ม.` : `${(d / 1000).toFixed(1)} กม.`);
const wet = (a, b) => { const l = dist(a, b), n = Math.ceil(l / 6); for (let i = 1; i < n; i++) if (M.sample(M.water, lerp(a.x, b.x, i / n), lerp(a.z, b.z, i / n)) < 1) return true; return false; };

export class Nav {
  constructor(g) {
    this.g = g; this.focus = null; this.off = false; this.sig = null; this.path = null; this.t = 0; this.ping = 0;
    const s = new THREE.Shape([[0, 1], [.95, -.15], [.95, -.75], [0, .35], [-.95, -.75], [-.95, -.15]].map((p) => new THREE.Vector2(...p)));
    this.mesh = new THREE.InstancedMesh(new THREE.ShapeGeometry(s).rotateX(Math.PI / 2), new THREE.MeshBasicMaterial({ transparent: true, opacity: .8, depthWrite: false, side: THREE.DoubleSide, fog: false }), COUNT);
    this.mesh.frustumCulled = false; this.mesh.count = 0; g.scene.add(this.mesh);
  }

  /** Everything that can be steered to now. */
  options() {
    const g = this.g, L = [], f = g.farm, o = f.errand, m = f.mark;
    if (g.jobs.mark) L.push({ k: 'job', ...g.jobs.mark, t: g.jobs.text });
    if (m && !(o && f.on && (dist(m, o) < .1 || f.same))) L.push({ k: 'farm', ...m, t: m.t ?? m.n ?? 'แปลงนา' });
    if (o) L.push({ k: 'order', ...o });
    const s = f.goal; if (s) L.push({ k: 'sell', ...s });
    const h = g.hens?.mark; if (h && !(o && h.t === o.t && dist(h, o) < .1)) L.push({ k: 'hen', ...h });
    const d = g.gang.mark;
    if (d) L.push({ k: 'gang', ...d, t: g.gang.bounty ? 'หมายจับ' : !g.gang.on && g.gang.quest ? `คุยกับ${f.folk[g.gang.quest.by].name}` : g.gang.now ?? 'คดี' });
    if (g.way) L.push({ k: 'way', ...g.way, r: 14, t: 'หมุด' });
    return L;
  }

  /** Something new was taken on: steer there. */
  watch() {
    const { farm: f, gang: d, jobs: j, way, hens: h } = this.g, now = { farm: `${f.q} ${f.on}`, hen: h?.on ? h.q + 1 : 0, gang: `${d.q} ${d.on} ${d.bounty?.i}`, order: f.order?.id ?? 0, job: j.job ? 1 : 0, way: way ? `${way.x} ${way.z}` : 0 }, old = this.sig;
    this.sig = now;
    if (!old) return;
    for (const k of ['farm', 'gang', 'order', 'job', 'way', 'hen']) if (now[k] !== old[k] && now[k] && (k !== 'gang' || d.on || d.bounty)) { this.focus = k; if (k !== 'farm' || f.on) this.off = false; this.t = 0; this.ping = this.g.time + 2; }
  }

  next() {
    const L = this.options();
    if (!L.length) return;
    const i = L.findIndex((o) => o.k === this.to?.k);
    if (this.off) { this.off = false; this.focus = L[0].k; } else if (i + 1 < L.length) this.focus = L[i + 1].k; else this.off = true;
    this.t = 0; this.update(0);
  }

  /** Nearest street that can be reached without swimming. */
  road(p) {
    const n = nearestRoad(p.x, p.z), at = (r) => { const q = M.along(r.e, r.s); return { x: q[0], z: q[1] }; };
    if (n.d < 25 || !wet(p, at(n))) return n;
    for (const a of [40, 90, 160, 260]) for (let i = 0; i < 12; i++) { const r = nearestRoad(p.x + Math.cos(i * .5236) * a, p.z + Math.sin(i * .5236) * a); if (!wet(p, at(r))) return r; }
    return n;
  }

  /** Distances of all junctions to the target, once for every target. */
  plan(to) {
    const key = `${Math.round(to.x / 4)},${Math.round(to.z / 4)}`;
    if (this.key === key) return;
    this.key = key;
    const r = this.end = this.road(to), D = this.D = new Float64Array(M.nodes.length).fill(1e9), via = this.via = [], open = new Set([r.e.a, r.e.b]);
    D[r.e.a] = r.s; D[r.e.b] = Math.min(D[r.e.b], r.e.L - r.s);
    while (open.size) {
      let n = -1;
      for (const k of open) if (n < 0 || D[k] < D[n]) n = k;
      open.delete(n);
      for (const i of M.nodes[n].e) { const e = M.edges[i], o = e.a === n ? e.b : e.a, d = D[n] + e.L; if (d < D[o] - .01) { D[o] = d; via[o] = e; open.add(o); } }
    }
  }

  /** this.path = points {x, z, e, s, l: metres from the player}; this.turns = [{l, a}], a > 0 is left. */
  route() {
    const g = this.g, p = g.player, to = this.to, c = p.car, l = dist(p, to), P = [{ x: p.x, z: p.z }], T = [];
    const stop = () => { P.push({ x: to.x, z: to.z }); let q = 0; P.forEach((v, i) => { if (i) q += dist(v, P[i - 1]); v.l = q; }); this.path = P; this.turns = T.map(([i, a]) => ({ l: P[i].l, a })); this.left = q; };
    this.direct = !!c?.boat || l < 25 || (!c && l < 170 && !wet(p, to));
    if (this.direct) return stop();
    this.plan(to);
    const E = this.end, a = this.road(p), off = (r) => { const q = M.along(r.e, r.s); return [q[0], q[1]]; }, ra = off(a), rb = off(E);
    if (l < 60 && !wet(p, to) && Math.hypot(ra[0] - p.x, ra[1] - p.z) + Math.hypot(rb[0] - to.x, rb[1] - to.z) > l * .6) { this.direct = true; return stop(); }      // across the yard, not out to the street and back
    const e = a.e, dir = M.along(e, a.s), h = dir[2] * Math.sin(p.yaw) + dir[3] * Math.cos(p.yaw), turn = (s) => (c && s * h < -.3 ? 45 : 0);      // a turn round in the road costs something
    const ways = [[a.s + this.D[e.a] + turn(-1), -1], [e.L - a.s + this.D[e.b] + turn(1), 1]];
    if (e === E.e) ways.push([Math.abs(E.s - a.s) + turn(Math.sign(E.s - a.s)), 0]);
    const w = ways.sort((x, y) => x[0] - y[0])[0];
    if (w[0] > 1e8) { this.direct = true; return stop(); }                          // no street leads there
    const run = (q, s0, s1) => { const f = s1 > s0 ? 1 : -1, put = (s) => { const v = M.along(q, s); P.push({ x: v[0], z: v[1], e: q, s }); }; put(s0); for (const s of f > 0 ? q.len : [...q.len].reverse()) if ((s - s0) * f > .5 && (s1 - s) * f > .5) put(s); put(s1); const u = M.along(q, clamp(s0 + f * .1, 0, q.L)), v = M.along(q, clamp(s1 - f * .1, 0, q.L)); return [Math.atan2(u[2] * f, u[3] * f), Math.atan2(v[2] * f, v[3] * f)]; };
    let y, n;
    if (!w[1]) y = run(e, a.s, E.s); else {
      y = run(e, a.s, w[1] < 0 ? 0 : e.L); n = w[1] < 0 ? e.a : e.b;
      for (let i = 0; i < 300; i++) {
        const last = !this.via[n], q = last ? E.e : this.via[n], from = q.a === n ? 0 : q.L, k = P.length - 1, z = run(q, from, last ? E.s : q.L - from), v = wrap(z[0] - y[1]);
        if (Math.abs(v) > .6) T.push([k, v]);
        y = z; if (last) break; n = q.a === n ? q.b : q.a;
      }
    }
    this.back = !!c && Math.abs(c.v) < 12 && (w[1] || Math.sign(E.s - a.s)) * h < -.5;
    stop();
  }

  update(dt) {
    const g = this.g, p = g.player;
    this.watch();
    if ((this.t -= dt) <= 0) {
      this.t = .12;
      const L = this.options(), was = this.to?.k;
      this.to = this.off ? null : L.find((o) => o.k === this.focus) ?? L[0] ?? null;
      const f = g.farm, s = this.to?.seed;
      if (this.to?.k !== was) { this.key = null; f.picked = false; }
      if (s && s !== f.seed && !f.picked && f.seeds[s] > 0) { f.seed = s; this.to = this.options().find((o) => o.k === this.to.k) ?? this.to; }      // the button plants what the quest asks for, until another kind is picked by hand
      this.any = L.length > 0; this.back = false;
      if (this.to) this.route(); else this.path = null;
      if (this.to && dist(p, this.to) < Math.max(this.to.r ?? 3, 9)) this.path = null;       // there
      this.text = this.sign();
    }
    this.draw();
  }

  /** What the sign says: {i: picture, a: its angle, h: what to do, d: where to} */
  sign() {
    if (this.off) return this.any ? { i: 'off', a: 0, h: 'นำทางปิดอยู่', d: '', c: '#999' } : null;
    if (!this.path) return null;
    const g = this.g, p = g.player, to = this.to, c = COLOR[to.k], d = `${to.t} · ${metres(this.left)}`, n = this.turns[0], q = this.path[1];
    if (this.direct || dist(p, q) > 18) { const v = this.direct ? to : q; return { i: 'go', a: wrap(g.cam.yaw - Math.atan2(v.x - p.x, v.z - p.z)), h: this.direct ? 'ตรงไปที่หมาย' : 'ไปที่ถนน', d, c }; }
    if (this.back) return { i: 'back', a: 0, h: 'กลับรถ', d, c };
    if (n && n.l < 450) return { i: n.a > 0 ? 'left' : 'right', a: 0, h: `${n.l < 25 ? '' : `อีก ${metres(n.l)} `}เลี้ยว${n.a > 0 ? 'ซ้าย' : 'ขวา'}`, d, c };
    return { i: 'go', a: 0, h: `ตรงไป ${metres(n ? n.l : this.path.at(-2).l)}`, d, c };
  }

  /** Arrows on the road ahead, in the lane one drives in. */
  draw() {
    const m = this.mesh, P = this.path, g = this.g;
    let n = 0;
    if (P && !(g.player.car?.boat) && this.left > 22) {
      const O = new THREE.Object3D(), first = P[1].e ? P[1].l : 0, from = first + GAP * (1 - (g.time * .5) % 1);
      m.material.color.set(COLOR[this.to.k]);
      let i = 1;
      for (let l = from; n < COUNT && l < this.left - (this.to.r ?? 3); l += GAP) {
        while (i < P.length - 1 && P[i].l < l) i++;
        const a = P[i - 1], b = P[i], w = b.l - a.l || 1, t = (l - a.l) / w, dx = (b.x - a.x) / w, dz = (b.z - a.z) / w, on = a.e && a.e === b.e, off = on ? a.e.w * .2 : 0, x = lerp(a.x, b.x, t) + dz * off, z = lerp(a.z, b.z, t) - dx * off;
        if (l < 5) continue;
        O.position.set(x, on ? M.LAND + M.lift(a.e, lerp(a.s, b.s, t)) + .1 : g.phys.floor(x, z, M.LAND + .3, .3) + .1, z);
        O.rotation.y = Math.atan2(dx, dz); O.updateMatrix(); m.setMatrixAt(n++, O.matrix);
      }
      m.instanceMatrix.needsUpdate = true;
    }
    m.count = n; m.visible = n > 0;
  }

  /** The line on a map: X, Y turn metres into pixels. */
  line(x, X, Y, w) {
    if (!this.path) return;
    x.lineJoin = x.lineCap = 'round';
    for (const [c, k] of [['rgba(30,20,12,.8)', w * 1.7], [COLOR[this.to.k], w]]) { x.strokeStyle = c; x.lineWidth = k; x.beginPath(); this.path.forEach((p, i) => (i ? x.lineTo(X(p.x), Y(p.z)) : x.moveTo(X(p.x), Y(p.z)))); x.stroke(); }
  }
}
