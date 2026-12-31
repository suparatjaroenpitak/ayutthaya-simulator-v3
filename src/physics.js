// Ground height, walls and pushing things out of walls.
import { A } from './assets.js';
import * as M from './map.js';
import { clamp } from './util.js';

const bgrid = new Map(), BK = 100;
for (const e of M.bridges) for (let s = 0; s <= e.L; s += 20) { const [x, z] = M.along(e, s); for (const i of [-1, 0, 1]) for (const j of [-1, 0, 1]) { const k = (Math.floor(x / BK) + i) + ',' + (Math.floor(z / BK) + j); if (!bgrid.has(k)) bgrid.set(k, new Set()); bgrid.get(k).add(e); } }

/** Nearest point of a road: {s, d (signed, + = right)} */
export function onRoad(e, x, z) {
  let best = 1e9, s = 0, d = 0;
  for (let i = 1; i < e.pts.length; i++) {
    const [ax, az] = e.pts[i - 1], [bx, bz] = e.pts[i], ux = bx - ax, uz = bz - az, l = Math.hypot(ux, uz), t = clamp(((x - ax) * ux + (z - az) * uz) / (l * l), 0, 1), px = x - ax - ux * t, pz = z - az - uz * t, q = px * px + pz * pz;
    if (q < best) { best = q; s = e.len[i - 1] + t * l; d = (pz * ux - px * uz) / l; }
  }
  return { s, d, q: Math.sqrt(best) };
}
/** Deck of a bridge at x, z (or -99). */
export function deck(x, z) {
  let y = -99;
  const g = bgrid.get(Math.floor(x / BK) + ',' + Math.floor(z / BK));
  if (g) for (const e of g) { const p = onRoad(e, x, z); if (p.q < e.w / 2 + .9) { const l = M.lift(e, p.s); if (l > .05) y = Math.max(y, M.LAND + l + .05); } }
  return y;
}

/** Pavements beside the main streets are 17 cm high (world.js draws them: 3.4 m wide, open at the corners). */
const PAVE = .17, PK = 32, pgrid = new Map();
for (const e of M.edges) if (e.cls === 'main') for (let i = 1; i < e.pts.length; i++) {
  const [ax, az] = e.pts[i - 1], [bx, bz] = e.pts[i], l = Math.hypot(bx - ax, bz - az), r = e.w / 2 + 3.4, q = { e, ax, az, ux: (bx - ax) / l, uz: (bz - az) / l, l, s: e.len[i - 1] };
  for (let X = Math.floor((Math.min(ax, bx) - r) / PK); X <= Math.floor((Math.max(ax, bx) + r) / PK); X++) for (let Z = Math.floor((Math.min(az, bz) - r) / PK); Z <= Math.floor((Math.max(az, bz) + r) / PK); Z++) { const k = X * 4096 + Z; if (!pgrid.has(k)) pgrid.set(k, []); pgrid.get(k).push(q); }
}
export function pavement(x, z) {
  for (const q of pgrid.get(Math.floor(x / PK) * 4096 + Math.floor(z / PK)) ?? []) {
    const dx = x - q.ax, dz = z - q.az, t = dx * q.ux + dz * q.uz, o = Math.abs(dx * q.uz - dz * q.ux) - q.e.w / 2, s = q.s + t;
    if (t >= 0 && t <= q.l && o >= 0 && o <= 3.4 && s > 9.5 && s < q.e.L - 9.5) return M.LAND + PAVE + M.lift(q.e, s);
  }
  return -1e9;
}

export class Physics {
  constructor(world) { this.world = world; this.damaged = new Map(); }

  /** Collision boxes of a building: intact list, or what is left of it. */
  boxes(o) { return this.damaged.get(o)?.boxes ?? A.models[o.m].col; }

  /** The same with the doors that are shut. */
  *shut(o) { yield* this.boxes(o); if (this.doors && A.models[o.m].doors) yield* this.doors.closed(o); }

  /** What stops a look or a shot. Buildings can be entered, so their walls, floors and roofs count, not their outline. */
  solids(o) {
    const m = A.models[o.m], d = this.damaged.get(o);
    if (!m.top) return d ? d.live() : (m.sol ??= m.chunks.map((q) => q.slice(4)));
    return d ? (d.solid ??= [...d.boxes, ...d.tops]) : (m.sol ??= [...m.col, ...m.top]);
  }

  /** Is this point inside the walls of a building ? Under its roof, with walls on three sides at least: shop fronts are open. */
  indoors(x, y, z) {
    for (const o of this.world.close(x, z)) {
      const m = A.models[o.m];
      if (!m.rooms) continue;
      const c = Math.cos(o.yaw), s = Math.sin(o.yaw), dx = x - o.x, dz = z - o.z, u = dx * c - dz * s, v = dx * s + dz * c, h = y - o.y;
      if (u < m.min[0] || u > m.max[0] || v < m.min[2] || v > m.max[2]) continue;
      const M = m.hall ??= m.col.filter((b) => b[4] - b[1] > 1.8 && Math.max(b[3] - b[0], b[5] - b[2]) > .8);   // walls: some on each of the four sides
      if (!this.solids(o).some((b) => b[1] > h && u > b[0] && u < b[3] && v > b[2] && v < b[5])) continue;                     // open sky
      if ([[0, 1], [0, -1], [1, 1], [1, -1]].filter(([a, g]) => M.some((b) => h > b[1] - .3 && h < b[4] && (a ? u > b[0] - 1.6 && u < b[3] + 1.6 && (g > 0 ? b[2] > v : b[5] < v) : v > b[2] - 1.6 && v < b[5] + 1.6 && (g > 0 ? b[0] > u : b[3] < u)))).length > 2) return o;
    }
    return null;
  }

  /** Height under the feet. y = current height, step = how high one can step up. */
  floor(x, z, y, step = .5) {
    let h = M.landY(x, z);
    const d = deck(x, z);
    if (d > h && d < y + 1.2) h = d;
    const pv = pavement(x, z); if (pv > h && pv <= y + step) h = pv;
    for (const o of this.world.close(x, z)) {
      const c = Math.cos(o.yaw), s = Math.sin(o.yaw), dx = x - o.x, dz = z - o.z, u = dx * c - dz * s, v = dx * s + dz * c, m = A.models[o.m];
      if (u < m.min[0] - .5 || u > m.max[0] + .5 || v < m.min[2] - .5 || v > m.max[2] + .5) continue;
      for (const b of this.boxes(o)) { const top = o.y + b[4]; if (top > h && top <= y + step && u > b[0] - .15 && u < b[3] + .15 && v > b[2] - .15 && v < b[5] + .15) h = top; }
    }
    return h;
  }

  /** Push a circle out of walls. Returns null or {o, nx, nz, depth, x, z}. p is changed. */
  walls(p, r, y0, y1) {
    let hit = null, door = null;
    for (const o of this.world.close(p.x, p.z)) {
      const m = A.models[o.m], c = Math.cos(o.yaw), s = Math.sin(o.yaw);
      let dx = p.x - o.x, dz = p.z - o.z, u = dx * c - dz * s, v = dx * s + dz * c;
      if (u < m.min[0] - r - .5 || u > m.max[0] + r + .5 || v < m.min[2] - r - .5 || v > m.max[2] + r + .5) continue;
      for (const b of this.shut(o)) {
        if (o.y + b[4] <= y0 || o.y + b[1] >= y1) continue;
        const qx = clamp(u, b[0], b[3]), qz = clamp(v, b[2], b[5]);
        let nx = u - qx, nz = v - qz, d = Math.hypot(nx, nz);
        if (d >= r) continue;
        if (d < 1e-5) {                                         // centre inside: leave by the nearest side
          const e = [u - b[0], b[3] - u, v - b[2], b[5] - v], k = e.indexOf(Math.min(...e));
          nx = [-1, 1, 0, 0][k]; nz = [0, 0, -1, 1][k]; d = -e[k];
        } else { nx /= d; nz /= d; }
        const q = r - d;
        u += nx * q; v += nz * q;
        if (b.door !== undefined) door = { o, n: b.door };
        const wx = nx * c + nz * s, wz = -nx * s + nz * c;
        if (!hit || q > hit.depth) hit = { o, nx: wx, nz: wz, depth: q };
      }
      p.x = o.x + u * c + v * s;
      p.z = o.z - u * s + v * c;
    }
    if (hit) { hit.door = door; hit.x = p.x - hit.nx * r; hit.z = p.z - hit.nz * r; }
    return hit;
  }

  /** First thing a straight shot meets: {t, o} */
  ray(ox, oy, oz, dx, dy, dz, far) {
    let best = far, obj = null;
    const seen = new Set();
    for (let t = 0; t <= far + 60; t += 60) for (const o of this.world.near(ox + dx * Math.min(t, far), oz + dz * Math.min(t, far))) {
      if (seen.has(o)) continue;
      seen.add(o);
      { const m = A.models[o.m], r = Math.hypot(Math.max(-m.min[0], m.max[0]), Math.max(-m.min[2], m.max[2])), x = o.x - ox, z = o.z - oz, k = dx * dx + dz * dz, q = k ? Math.max(0, Math.min(best, (x * dx + z * dz) / k)) : 0; if ((x - dx * q) ** 2 + (z - dz * q) ** 2 > r * r + .01) continue; }      // passes by far away
      const c = Math.cos(o.yaw), s = Math.sin(o.yaw), px = ox - o.x, pz = oz - o.z, P = [px * c - pz * s, oy - o.y, px * s + pz * c], D = [dx * c - dz * s, dy, dx * s + dz * c], m = A.models[o.m];
      const slab = (lo, hi) => { let a = 0, b = best; for (let i = 0; i < 3; i++) { const q = 1 / (D[i] || 1e-9), t0 = (lo[i] - P[i]) * q, t1 = (hi[i] - P[i]) * q; a = Math.max(a, Math.min(t0, t1)); b = Math.min(b, Math.max(t0, t1)); } return a <= b ? a : 1e9; };
      if (slab(m.min, m.max) >= best) continue;
      for (const b of this.solids(o)) { const h = slab(b, b.slice(3)); if (h < best) { best = h; obj = o; } }
      if (this.doors && m.doors) for (const b of this.doors.closed(o)) { const h = slab(b, b.slice(3)); if (h < best) { best = h; obj = o; } }
    }
    if (dy < 0) { const t = (M.LAND - oy) / dy; if (t > 0 && t < best && M.sample(M.water, ox + dx * t, oz + dz * t) > 8) { best = t; obj = null; } const w = -oy / dy; if (w > 0 && w < best) { best = w; obj = null; } }
    return { t: best, o: obj };
  }
}
