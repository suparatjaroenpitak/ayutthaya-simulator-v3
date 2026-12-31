// Crime and police. No shooting: officers chase, and arrest when they stay close.
import { nearestRoad, Person, Vehicle, turn } from './actors.js';
import * as M from './map.js';
import { clamp, wrap } from './util.js';

export class Police {
  constructor(g) { this.g = g; this.cars = []; this.men = []; this.t = 0; this.arrest = 0; this.quiet = 0; }

  get stars() { return Math.min(5, Math.floor(this.g.heat)); }

  update(dt) {
    const g = this.g, p = g.player, S = this.stars;
    this.cars = this.cars.filter((c) => g.vehicles.includes(c) && c.cop);
    const seen = Math.min(...[...this.cars, ...this.men].map((c) => Math.hypot(c.x - p.x, c.z - p.z)), 999) < 75;
    this.quiet = seen ? 0 : this.quiet + dt;
    if (g.heat > 0) g.heat = Math.max(0, g.heat - dt * (S ? (this.quiet > 9 ? .11 : 0) : .03));
    this.t -= dt;
    this.rt = (this.rt ?? 0) - dt;
    if (S && this.rt < 0) { this.rt = 1.5; this.route(); }
    if (S && this.t < 0 && this.cars.length < [0, 1, 2, 3, 4, 6][S]) { this.t = 5; this.spawn(); }
    for (const c of this.cars) this.chase(c, dt, S);
    let close = false;
    for (const m of this.men) {
      m.tick(dt);
      const dx = p.x - m.x, dz = p.z - m.z, d = Math.hypot(dx, dz);
      if (m.downT > 0) { m.downT -= dt; if (m.clip === 'Fall' && m.done()) m.play('Lie'); continue; }
      if (S && !p.car && d < 60) {
        const v = d > 1.3 ? 4.7 : 0; m.x += dx / d * v * dt; m.z += dz / d * v * dt; m.yaw = turn(m.yaw, Math.atan2(dx, dz), 9 * dt); m.play(v ? 'Run' : 'Work', 1.5);
        if (d < 1.9) close = true;
      } else { const c = m.car, ex = c.x - m.x, ez = c.z - m.z, e = Math.hypot(ex, ez); m.play('Run', 1.4); m.x += ex / e * 4.2 * dt; m.z += ez / e * 4.2 * dt; m.yaw = turn(m.yaw, Math.atan2(ex, ez), 9 * dt); if (e < 2.2 || !g.vehicles.includes(c)) { m.gone = true; if (c.cop) { c.driver = m; c.outT = 0; } } }
      g.phys.walls(m, .35, m.y + .5, m.y + 1.6);
      m.y = g.phys.floor(m.x, m.z, m.y, .5);
      for (const c of g.vehicles) if (Math.hypot(c.vx ?? 0, c.vz ?? 0) > 4 && Math.hypot(c.x - m.x, c.z - m.z) < 1.6) { m.downT = 6; m.play('Fall', 1.2); if (c === p.car) g.crime(1, m.x, m.z); }
    }
    this.men = this.men.filter((m) => !m.gone && Math.hypot(m.x - p.x, m.z - p.z) < 200);
    if (S && p.car && Math.abs(p.car.v) < 1.6 && this.cars.some((c) => Math.hypot(c.x - p.x, c.z - p.z) < 6.5)) close = true;
    this.arrest = clamp(this.arrest + dt * (close && S ? .42 : -.5), 0, 1);
    if (this.arrest >= 1) { this.arrest = 0; g.busted(); }
  }

  /** The player floors an officer. */
  knock(x, z) { for (const m of this.men) if (!(m.downT > 0) && Math.hypot(m.x - x, m.z - z) < 1.5) { m.downT = 7; m.play('Fall', 1.2); this.g.crime(1.2, x, z); } }

  /** Road distance from every junction to the player (Dijkstra on the street graph). */
  route() {
    const p = this.g.player, r = this.to = nearestRoad(p.x, p.z), D = this.D = new Float64Array(M.nodes.length).fill(1e9), open = new Set([r.e.a, r.e.b]);
    D[r.e.a] = r.s; D[r.e.b] = r.e.L - r.s;
    while (open.size) {
      let n = -1;
      for (const k of open) if (n < 0 || D[k] < D[n]) n = k;
      open.delete(n);
      for (const i of M.nodes[n].e) { const e = M.edges[i]; if (e.cls === 'soi' && e !== r.e) continue; const o = e.a === n ? e.b : e.a, d = D[n] + e.L; if (d < D[o] - .01) { D[o] = d; open.add(o); } }
    }
  }

  /** Length of the way to the player when leaving junction n along street e. */
  cost(e, n) { if (!this.D) this.route(); if (e === this.to.e) return e.a === n ? this.to.s : e.L - this.to.s; return e.L + this.D[e.a === n ? e.b : e.a]; }

  spawn() {
    const g = this.g, p = g.player;
    for (let k = 0; k < 40; k++) {
      const a = Math.random() * 6.28, d = 130 + Math.random() * 90, n = nearestRoad(p.x + Math.cos(a) * d, p.z + Math.sin(a) * d), [x, z] = M.along(n.e, n.s);
      if (n.d > 50 || Math.hypot(x - p.x, z - p.z) < 95) continue;
      this.route();
      const toB = n.e === this.to.e ? this.to.s > n.s : n.e.L - n.s + this.D[n.e.b] < n.s + this.D[n.e.a], c = g.crowd.car('police', n.e, toB ? 1 : -1, clamp(n.s, 8, n.e.L - 8));
      c.c = [1, 1, 1]; c.cop = true; c.driver = new Person('officer', x, z); c.ai.want = 24; c.v = 12;
      this.cars.push(c);
      return c;
    }
  }

  chase(c, dt, S) {
    const g = this.g, p = g.player, dx = p.x - c.x, dz = p.z - c.z, d = Math.hypot(dx, dz);
    c.chase = S ? p : null;
    if (!c.ai) return;
    if (!S) { c.ai.want = 11; c.calm = (c.calm ?? 0) + dt; if (c.driver) g.crowd.drive(c, dt); if (c.calm > 12) c.cop = d < 90; return; }
    c.calm = 0; c.ai.want = 25;
    if (!c.driver) { c.drive(dt, 0, 0, true); return; }
    if (!p.car && d < 15) {                                       // get out and run
      c.drive(dt, 0, 0, true);
      if (Math.abs(c.v) < 1.5) { const m = c.driver; c.driver = null; m.car = c; m.x = c.x + Math.cos(c.yaw) * -1.6; m.z = c.z + Math.sin(c.yaw) * 1.6; m.y = c.y; m.play('Run'); this.men.push(m); }
      return;
    }
    if (d < 55) {
      const lead = clamp(d / 22, 0, 1.2), tx = p.x + (p.car?.vx ?? 0) * lead, tz = p.z + (p.car?.vz ?? 0) * lead, e = wrap(Math.atan2(tx - c.x, tz - c.z) - c.yaw);
      c.stuckT = Math.abs(c.v) < 1 ? (c.stuckT ?? 0) + dt : 0;
      if (c.stuckT > 1.2) c.rev = 1.1;
      if (c.rev > 0) { c.rev -= dt; c.drive(dt, -1, -Math.sign(e)); } else c.drive(dt, Math.abs(e) > 1.3 && Math.abs(c.v) > 9 ? -.6 : 1, clamp(e * 2.4, -1, 1), Math.abs(e) > 1.5 && Math.abs(c.v) > 10);
      const n = nearestRoad(c.x, c.z); c.ai.e = n.e; c.ai.s = n.s; c.ai.next = null; const q = M.along(n.e, n.s); c.ai.dir = q[2] * Math.sin(c.yaw) + q[3] * Math.cos(c.yaw) > 0 ? 1 : -1;
    } else g.crowd.drive(c, dt);
  }

  clear() { for (const c of this.cars) { const i = this.g.vehicles.indexOf(c); if (i >= 0 && c !== this.g.player.car) this.g.vehicles.splice(i, 1); } this.cars = []; this.men = []; }
}
void Vehicle;
