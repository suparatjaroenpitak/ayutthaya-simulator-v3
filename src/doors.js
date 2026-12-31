// Doors that open and close. A model lists its leaves (tools/housekit.py):
//   [leaf, x, y, z, yaw, width, height, direction, mode, door number, r, g, b, open at the start]
//   mode 0 swings, 1 rolls up, 2 folds together; windows: 3 a sash that swings, 4 a shutter that folds back against the wall
// The leaves of one door number move together. Closed doors are walls (physics.js).
import { A } from './assets.js';

const cache = new Map(), NONE = [], TURN = [1.75, 0, 0, 1.6, 2.85];
/** The doors of a model: [{L: leaves, x, y, z: middle on the floor, w, h, b: box while closed}] */
export function doorsOf(m) {
  const D = A.models[m].doors;
  if (!D) return NONE;
  if (cache.has(m)) return cache.get(m);
  const G = new Map();
  D.forEach((q, i) => { if (!G.has(q[9])) G.set(q[9], []); G.get(q[9]).push(i); });
  const R = [...G.values()].map((L, n) => {
    const b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9];
    for (const i of L) { const [, x, y, z, a, w, h] = D[i]; for (const k of [0, w]) { const u = x + Math.cos(a) * k, v = z - Math.sin(a) * k; b[0] = Math.min(b[0], u); b[3] = Math.max(b[3], u); b[2] = Math.min(b[2], v); b[5] = Math.max(b[5], v); } b[1] = Math.min(b[1], y); b[4] = Math.max(b[4], y + h); }
    const d = { n, L, x: (b[0] + b[3]) / 2, y: b[1], z: (b[2] + b[5]) / 2, w: Math.max(b[3] - b[0], b[5] - b[2]), h: b[4] - b[1], roll: D[L[0]][8] === 1 || D[L[0]][8] === 2, start: D[L[0]][13] ? 1 : 0, win: D[L[0]][8] > 2 };
    for (const k of [0, 2]) if (b[k + 3] - b[k] < .1) { b[k] -= .04; b[k + 3] += .04; }
    if (!d.win) b.door = n;                                     // nobody walks through a window
    d.b = b;
    return d;
  });
  cache.set(m, R);
  return R;
}

export class Doors {
  static of(m) { return doorsOf(m); }

  constructor(g) { this.g = g; this.moving = new Set(); }

  isOpen(o, n) { return !!(o.dr?.m === o.m ? o.dr.want[n] : doorsOf(o.m)[n].start); }

  state(o) { const D = doorsOf(o.m); return o.dr?.m === o.m ? o.dr : (o.dr = { m: o.m, want: Uint8Array.from(D, (q) => q.start), k: Float32Array.from(D, (q) => q.start), mx: null, box: null }); }

  /** Boxes of the doors that are closed. A door whose wall has been blown away is gone. */
  closed(o) {
    const D = doorsOf(o.m);
    if (!D.length) return NONE;
    const d = this.g.phys.damaged.get(o);
    if (!d && !(o.dr?.m === o.m)) return D.all ??= D.filter((q) => !q.start).map((q) => q.b);
    const s = this.state(o), key = d ? d.left : -1;
    if (!s.box || s.boxKey !== key) { s.box = D.filter((q) => !s.want[q.n] && this.stands(q, d)).map((q) => q.b); s.boxKey = key; }
    return s.box;
  }

  stands(q, d) { return !d || d.L.some((c) => d.alive[c.i] && q.x > c.b[0] - .25 && q.x < c.b[3] + .25 && q.z > c.b[2] - .25 && q.z < c.b[5] + .25 && q.y + q.h + .1 > c.b[1] && q.y + q.h + .1 < c.b[4] + .1); }

  set(o, n, open, quiet) {
    const s = this.state(o);
    if (!!s.want[n] === !!open) return;
    s.want[n] = open ? 1 : 0; s.box = null; this.moving.add(o);
    const q = doorsOf(o.m)[n], p = this.world(o, q);
    if (!quiet) this.g.sound.door?.(p, q.roll, open);
  }

  world(o, q) { const c = Math.cos(o.yaw), t = Math.sin(o.yaw); return { x: o.x + q.x * c + q.z * t, y: o.y + q.y, z: o.z - q.x * t + q.z * c }; }

  /** The door in front of somebody: {o, q, facing}. */
  at(p, reach = 1.7, doorsOnly = false) {
    let best = null, bd = reach;
    for (const o of this.g.world.close(p.x, p.z)) {
      const m = A.models[o.m];
      if (!m.doors) continue;
      const c = Math.cos(o.yaw), t = Math.sin(o.yaw), dx = p.x - o.x, dz = p.z - o.z, u = dx * c - dz * t, v = dx * t + dz * c;
      if (u < m.min[0] - 2 || u > m.max[0] + 2 || v < m.min[2] - 2 || v > m.max[2] + 2) continue;
      const D = this.g.phys.damaged.get(o), fx = Math.sin(p.yaw - o.yaw), fz = Math.cos(p.yaw - o.yaw);
      for (const q of doorsOf(o.m)) {
        if ((q.win ? doorsOnly || p.y - o.y - q.y > .3 || p.y - o.y - q.y < -1.5 : Math.abs(p.y - o.y - q.y) > 1.2) || !this.stands(q, D)) continue;
        const b = q.b, ax = Math.max(b[0], Math.min(b[3], u)) - u, az = Math.max(b[2], Math.min(b[5], v)) - v, a = Math.hypot(ax, az), d = a - (a > .05 ? .5 * (ax * fx + az * fz) / a : 0) + (q.win ? .25 : 0);      // the one you look at comes first
        if (a < reach && d < bd) { bd = d; best = { o, q, facing: a < .05 || (ax * fx + az * fz) / a > .4 }; }
      }
    }
    return best;
  }

  /** What the action button does at a door. */
  action(p, onlyClosed) {
    const h = this.at(p, 1.7, onlyClosed);
    if (!h) return null;
    const { o, q } = h, open = this.isOpen(o, q.n);
    if (onlyClosed && (open || !h.facing)) return null;                  // beside a shut door the other things to do come first
    return { label: (open ? 'ปิด' : 'เปิด') + (q.win ? 'หน้าต่าง' : 'ประตู'), door: h, run: () => { if (open && !q.win && this.blocked(o, q)) { this.g.ui.toast('มีคนยืนขวางประตูอยู่'); return; } this.set(o, q.n, !open); } };
  }

  blocked(o, q) {
    const c = Math.cos(o.yaw), t = Math.sin(o.yaw), b = q.b, g = this.g;
    return [g.player, ...g.police.men, ...g.gang.thugs].some((p) => { const dx = p.x - o.x, dz = p.z - o.z, u = dx * c - dz * t, v = dx * t + dz * c; return Math.abs(p.y - o.y - q.y) < 1.5 && u > b[0] - .37 && u < b[3] + .37 && v > b[2] - .37 && v < b[5] + .37; });
  }

  update(dt) {
    for (const o of this.moving) {
      const s = this.state(o); let busy = false;
      doorsOf(o.m).forEach((q) => { const w = s.want[q.n], v = dt * (q.roll ? 1.1 : 2.4); if (s.k[q.n] !== w) { s.k[q.n] = w ? Math.min(1, s.k[q.n] + v) : Math.max(0, s.k[q.n] - v); busy = true; } });
      s.mx = null;
      if (!busy) this.moving.delete(o);
    }
  }

  /** One 4x4 matrix per leaf. */
  matrices(o) {
    const s = o.dr?.m === o.m ? o.dr : null, c = Math.cos(o.yaw), t = Math.sin(o.yaw);
    if (s ? s.mx : o.dmx?.m === o.m && o.dmx) return s ? s.mx : o.dmx;
    const R = [];
    for (const q of doorsOf(o.m)) for (const i of q.L) {
      const [, x, y, z, a, w, h, sg, mode] = A.models[o.m].doors[i], e = s ? s.k[q.n] : q.start, k = e * e * (3 - 2 * e);
      const r = o.yaw + a + sg * k * (TURN[mode] ?? 0), sx = mode === 2 ? w * (1 - .84 * k) : w, up = mode === 1 ? .9 * k : 0, sy = h / 2 * (1 - up), C = Math.cos(r), T = Math.sin(r), dz = mode === 2 ? 1 + 2.2 * k : 1;
      R[i] = [C * sx, 0, -T * sx, 0, 0, sy, 0, 0, T * dz, 0, C * dz, 0, o.x + x * c + z * t, o.y + y + h * up, o.z - x * t + z * c, 1];
    }
    R.m = o.m;
    if (s) s.mx = R; else o.dmx = R;
    return R;
  }

  draw(o, dist, D, far) {
    const W = this.g.world, L = A.models[o.m].doors, M = this.matrices(o), dm = this.g.phys.damaged.get(o), l = dist < 7 * D ? 'h' : dist < 22 * D ? 0 : dist < 45 * D ? 1 : 2;
    for (const q of doorsOf(o.m)) {
      if (dm && !this.stands(q, dm)) continue;
      for (const i of q.L) { const m = 'leaf_' + L[i][0], c = L[i].c ??= L[i].slice(10, 13); W.batch(m, l)?.push(M[i], c, far); if (l !== 1 && l !== 2 && A.models[m].geo.pane) W.batch(m, 'pane').push(M[i], c); }
    }
  }
}
