// Crime and police. Officers chase what they can see, look around where they saw the player last, and arrest when they stay close.
// Up to four stars the pistol stays in the holster. With five they shoot, and who gets out of a car then has an MP5.
import { nearestRoad, Person, Vehicle, turn } from './actors.js';
import { arm, duel, sees, window as fromCar } from './armed.js';
import * as M from './map.js';
import { clamp, wrap } from './util.js';

const HOT = 5, MANY = 3;                                            // stars from which they shoot; how many of them at the same time
// by number of stars
const CARS = [0, 1, 1, 2, 3, 4], WAIT = [0, 14, 12, 10, 8, 6], RUN = [0, 3.4, 3.6, 3.9, 4.2, 4.5], TOP = [0, 17, 21, 25, 29, 33];

export class Police {
  constructor(g) { this.g = g; this.cars = []; this.men = []; this.t = 0; this.arrest = 0; this.quiet = 0; this.last = null; this.tip = 0; }                    // tip: seconds in which people on the street still point out the way

  get stars() { return Math.min(5, Math.floor(this.g.heat)); }

  /** They have given up the search and go on patrol. */
  get lost() { return this.quiet > 14 + 4 * this.stars; }

  /** Somebody called: the officers know this place. */
  report(at) { if (!this.stars) return; this.quiet = 0; this.last = { x: at.x, z: at.z }; if (at === this.g.player) this.tip = 4 + 3 * this.stars; if (!this.told) { this.told = true; this.g.ui.toast('ตำรวจตามแล้ว หลบให้พ้นสายตา เช่นหลังตึก แล้วดาวจะค่อย ๆ หาย'); } }

  /** Does one of them have a free view of the player? */
  look() {
    const g = this.g, p = g.player, far = (g.hour < 5.5 || g.hour > 19 ? 42 : 60) * (p.low ? .6 : 1), top = p.low ? .75 : 1.4;
    return [...this.cars.filter((c) => c.driver), ...this.men.filter((m) => !(m.downT > 0))].some((c) => {
      const dx = p.x - c.x, dy = p.y + top - c.y - 1.5, dz = p.z - c.z, l = Math.hypot(dx, dy, dz) || 1;
      return l < 3 || (l < far && g.phys.ray(c.x, c.y + 1.5, c.z, dx / l, dy / l, dz / l, l).t >= l - .5);
    });
  }

  update(dt) {
    const g = this.g, p = g.player, S = this.stars;
    this.cars = this.cars.filter((c) => g.vehicles.includes(c) && c.cop);
    if ((this.lookT = (this.lookT ?? 0) - dt) < 0) { this.lookT = .25; this.seen = S > 0 && this.look(); }
    if (!S) this.last = null; else if (this.seen || !this.last || (this.tip -= dt) > 0) this.last = { x: p.x, z: p.z };
    const L = this.last, came = L && [...this.cars, ...this.men].some((c) => Math.hypot(c.x - L.x, c.z - L.z) < 40);
    this.quiet = this.seen ? 0 : this.quiet + dt * (came ? 1 : .5);                // the search starts when they get there
    if (g.heat > 0) g.heat = Math.max(0, g.heat - dt * (S ? (this.quiet > 11 + 2 * S ? .12 : 0) : .05));
    this.t -= dt;
    this.rt = (this.rt ?? 0) - dt;
    if (S && this.rt < 0) { this.rt = 1.5; this.route(); }
    if (S && !this.lost && this.t < 0 && this.cars.length < CARS[S]) { this.t = WAIT[S]; this.spawn(); }
    for (const c of this.cars) this.chase(c, dt, S);
    const hot = S >= HOT && !this.lost; let close = false, firing = 0;
    if (hot && !this.hot) { this.hot = true; g.ui.toast('5 ดาว: ตำรวจยิงแล้ว หาที่กำบังหรือหนีให้พ้นสายตา'); } else if (S < HOT - 1) this.hot = false;
    for (const m of this.men) {
      m.tick(dt);
      const L = this.last ?? p, dx = L.x - m.x, dz = L.z - m.z, d = Math.hypot(dx, dz) || 1, near = Math.hypot(p.x - m.x, p.z - m.z);
      if (m.dead) m.gone ||= (m.goneT -= dt) < 0;
      if (!m.arm) arm(m, 'pistol');
      m.aim = false; m.drawn = hot || m.arm === 'mp5';
      if (m.stun > 0) { m.stun -= dt; continue; }                                  // hit by a bullet: stops for a moment
      if (m.downT > 0) { m.downT -= dt; if (m.clip === 'Fall' && m.done()) m.play('Lie'); continue; }
      if (hot && sees(g, m, dt, 50) && near < (m.arm === 'mp5' ? 30 : 24) && near > (p.car ? 0 : 1.5)) { duel(g, m, dt, { acc: m.arm === 'mp5' ? .48 : .55, hold: ++firing > MANY }); if (near < 1.8) close = true; } else if (S && !this.lost && !p.car && d < 45) {
        m.puff = ((m.puff ?? 0) + dt) % 12;                                       // out of breath now and then
        const v = d > 1.3 ? RUN[S] * (m.puff > 9 ? .55 : 1) : 0; m.x += dx / d * v * dt; m.z += dz / d * v * dt; m.yaw = turn(m.yaw, Math.atan2(dx, dz), 9 * dt); m.play(v ? 'Run' : this.seen ? 'Work' : 'Idle', v ? v / 3.1 : 1.5);
        if (near < 1.8) close = true;
      } else { const c = m.car, ex = c.x - m.x, ez = c.z - m.z, e = Math.hypot(ex, ez); m.play('Run', 1.4); m.x += ex / e * 4.2 * dt; m.z += ez / e * 4.2 * dt; m.yaw = turn(m.yaw, Math.atan2(ex, ez), 9 * dt); if (e < 2.2 || !g.vehicles.includes(c)) { m.gone = true; if (c.cop) { c.driver = m; c.outT = 0; } } }
      { const h = g.phys.walls(m, .35, m.y + .5, m.y + 1.6); if (h?.door) g.doors.set(h.door.o, h.door.n, true); }
      m.y = Math.max(g.phys.floor(m.x, m.z, m.y, .5), m.y - 8 * dt);
      for (const c of g.vehicles) if (Math.hypot(c.vx ?? 0, c.vz ?? 0) > 4 && Math.hypot(c.x - m.x, c.z - m.z) < 1.6) { m.downT = 9; m.play('Fall', 1.2); g.blood.hit(m, .7, { x: c.vx / 9, z: c.vz / 9 }); if (c === p.car) { g.crime(1, m.x, m.z); this.hurt(m, Math.hypot(c.vx, c.vz) * 5.5); } }
    }
    this.men = this.men.filter((m) => !m.gone && Math.hypot(m.x - p.x, m.z - p.z) < 200);
    if (S && p.car && Math.abs(p.car.v) < 1.6 && this.cars.some((c) => Math.hypot(c.x - p.x, c.z - p.z) < 6.5)) close = true;
    this.arrest = clamp(this.arrest + dt * (close && S ? (.14 + .04 * S) * (p.car ? .65 : p.speed > 2 ? .3 : 1) : -.7), 0, 1);
    if (this.arrest >= 1) { this.arrest = 0; g.busted(); }
  }

  /** The player hurts an officer: down for a while, or dead. */
  hurt(m, n) {
    if (m.dead) return;
    if (!(m.downT > 0)) this.knock(m.x, m.z);
    m.hp -= n;
    if (m.hp > 0) return;
    m.dead = true; m.downT = 1e9; m.goneT = 25; this.g.crime(.8, m.x, m.z); this.g.coins.spill(m);
    if (m.car && !m.car.driver) { m.car.cop = false; m.car.ai = null; }                 // nobody comes back to this car
  }

  /** A bullet: the officer staggers, bleeds, stays on his feet so that the next one hits too, and falls for good at the end. */
  shot(m, n, d) {
    if (m.dead) return;
    const g = this.g, last = m.hp - n <= 0;
    g.ui.hitmark(); g.blood.hit(m, n / 90, d);
    g.crime(m.wounded ? .15 : 1.2, m.x, m.z); m.wounded = true;
    if (!last) { m.hp -= n; if (!(m.downT > 0)) { m.stun = .4; m.play('Fear', 1.4); } return; }
    if (!(m.downT > 0)) { m.yaw = Math.atan2(-d.x, -d.z); m.play('Fall', 1.2); }
    m.downT = 1e9; this.hurt(m, n);
  }

  /** A bullet into a police car, h metres above the road: through the windows it finds the driver; the others make him get out. */
  fired(c, n, d, h) {
    const m = c.driver; if (!m || m === this.g.player) return;
    c.out = true;
    if (h < .75) return;
    const last = m.hp - n * .8 <= 0;
    if (last) this.leave(c);
    m.x = last ? m.x : c.x; m.z = last ? m.z : c.z; m.y = c.y;
    this.shot(m, n * .8, d);
  }

  /** The player blew up the car: the officer lies beside it. */
  thrown(c, m) { c.driver = m; this.leave(c); m.downT = 1e9; m.play('Fall', 1.2); this.hurt(m, 1e3); }

  /** The driver stands beside the car. */
  leave(c) { const m = c.driver, p = { x: c.x - Math.cos(c.yaw) * 1.6, z: c.z + Math.sin(c.yaw) * 1.6 }; this.g.phys.walls(p, .35, c.y + .5, c.y + 1.6); c.driver = null; m.car = c; if (!m.arm || this.stars >= HOT) arm(m, this.stars >= HOT ? 'mp5' : 'pistol'); m.x = p.x; m.z = p.z; m.y = c.y; m.play('Run'); this.men.push(m); return m; }

  /** The player floors an officer. */
  knock(x, z) { for (const m of this.men) if (!(m.downT > 0) && Math.hypot(m.x - x, m.z - z) < 1.5) { m.downT = 10; m.play('Fall', 1.2); this.g.blood.hit(m, .4, { x: 0, z: 0 }); this.g.crime(1.2, x, z); } }

  /** Road distance from every junction to the player (Dijkstra on the street graph). */
  route() {
    const p = this.last ?? this.g.player, r = this.to = nearestRoad(p.x, p.z), D = this.D = new Float64Array(M.nodes.length).fill(1e9), open = new Set([r.e.a, r.e.b]);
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
    const g = this.g, p = g.player, l = this.last ?? p;                          // they come to where the player was seen
    for (let k = 0; k < 40; k++) {
      const a = Math.random() * 6.28, d = 120 + Math.random() * 80, n = nearestRoad(l.x + Math.cos(a) * d, l.z + Math.sin(a) * d), [x, z] = M.along(n.e, n.s);
      if (n.d > 50 || Math.hypot(x - p.x, z - p.z) < 95) continue;
      this.route();
      const toB = n.e === this.to.e ? this.to.s > n.s : n.e.L - n.s + this.D[n.e.b] < n.s + this.D[n.e.a], c = g.crowd.car('police', n.e, toB ? 1 : -1, clamp(n.s, 8, n.e.L - 8));
      c.c = [1, 1, 1]; c.cop = true; c.driver = new Person('officer', x, z); c.ai.want = 16; c.v = 12;
      this.cars.push(c);
      return c;
    }
  }

  chase(c, dt, S) {
    const g = this.g, p = g.player, L = this.last ?? p, dx = L.x - c.x, dz = L.z - c.z, d = Math.hypot(dx, dz);
    if (this.lost) S = 0;
    c.chase = S ? p : null;
    if (!c.ai) return;
    if (!S) { c.ai.want = 11; c.calm = (c.calm ?? 0) + dt; if (c.driver) g.crowd.drive(c, dt); if (c.calm > 12) c.cop = d < 90; return; }
    c.calm = 0; c.ai.want = TOP[S];
    if (!c.driver) { c.drive(dt, 0, 0, true); return; }
    if (!p.car && (d < (S >= HOT && this.seen ? 27 : 15) || (c.out && d < 42))) {                                       // get out and run
      c.drive(dt, 0, 0, true);
      if (Math.abs(c.v) < 1.5) this.leave(c);
      return;
    }
    if (S >= HOT && this.seen && p.car && d < 26 && !g.losing && (c.shotT = (c.shotT ?? 1.5) - dt) < 0) { c.shotT = 1 + Math.random() * 1.3; fromCar(g, c); }
    if (d < 55) {
      const lead = clamp(d / 22, 0, 1.2), mv = this.seen ? p.car : null, tx = L.x + (mv?.vx ?? 0) * lead, tz = L.z + (mv?.vz ?? 0) * lead, e = wrap(Math.atan2(tx - c.x, tz - c.z) - c.yaw);
      c.stuckT = Math.abs(c.v) < 1 ? (c.stuckT ?? 0) + dt : 0;
      if (c.stuckT > 1.2) c.rev = 1.1;
      const top = S < 3 && d < 14 ? Math.min(TOP[S], Math.abs(p.car?.v ?? 0) + 3) : TOP[S];      // one or two stars: follow closely, do not ram
      if (!this.seen && d < 9) c.drive(dt, 0, 0, true); else if (c.rev > 0) { c.rev -= dt; c.drive(dt, -1, -Math.sign(e)); } else c.drive(dt, Math.abs(e) > 1.3 && Math.abs(c.v) > 9 ? -.6 : c.v > top + 3 ? -.4 : c.v > top ? 0 : 1, clamp(e * 2.4, -1, 1), Math.abs(e) > 1.5 && Math.abs(c.v) > 10);
      const n = nearestRoad(c.x, c.z); c.ai.e = n.e; c.ai.s = n.s; c.ai.next = null; const q = M.along(n.e, n.s); c.ai.dir = q[2] * Math.sin(c.yaw) + q[3] * Math.cos(c.yaw) > 0 ? 1 : -1;
    } else g.crowd.drive(c, dt);
  }

  clear() { for (const c of this.cars) { const i = this.g.vehicles.indexOf(c); if (i >= 0 && c !== this.g.player.car) this.g.vehicles.splice(i, 1); } this.cars = []; this.men = []; this.last = null; this.seen = false; this.arrest = 0; this.tip = 0; this.quiet = 0; }
}
void Vehicle;
