// People and vehicles: the player's own ones and the crowd.
import { anger, arm, brawl, POCKET, SHARE } from './armed.js';
import { A } from './assets.js';
import { FLEET, kindOf, paint } from './fleet.js';
import { ease, write } from './grip.js';
import * as M from './map.js';
import { ONE as AS_IS, cast, vary } from './people.js';
import { deck } from './physics.js';
import { clamp, damp, lerp, lin, mat, rng, wrap } from './util.js';

export { arm };
const R = rng(Date.now() & 0xffff);
const SHIRT = [0xf4f4f0, 0x3a6ea5, 0xc9302c, 0xe0b23a, 0x4b8b5a, 0x20252b, 0xe89ab5, 0x7a4f9a, 0x9fc4d8, 0xf28c38].map(lin);
const FPS = 30, pack = (c) => { const [r, g, b] = c.map((v) => Math.round(Math.sqrt(clamp(v, 0, 1)) * 255)); return r * 65536 + g * 256 + b; };   // 3 colours in 3 floats: only 16 vertex attributes exist

// ---------------------------------------------------------------- people
const CALM = new Set(['Idle', 'Walk', 'Run']);
export class Person {
  constructor(kind, x, z, yaw = 0) {
    kind = cast(kind, R);
    Object.assign(this, { kind, x, z, y: M.LAND, yaw, vx: 0, vz: 0, clip: 'Idle', t: R() * 3, last: 'Idle', lt: 0, mix: 1, rate: 1, hp: 100, state: 'walk', wait: 0 });
    this.shirt = this.pants = this.skin = this.hair = AS_IS;            // as sculpted
  }

  play(c, rate = 1) {
    this.rate = rate;
    if (c === this.clip) return;
    this.last = this.clip; this.lt = this.t; this.clip = c; this.t = 0; this.mix = 0;
  }

  frame(c, t) { const k = A.clips[c], n = k.frames - 1, f = t * FPS; return k.start + (k.loop ? Math.floor(f) % n : Math.min(n, Math.floor(f))); }

  done() { return this.t * FPS >= A.clips[this.clip].frames - 1; }

  tick(dt) { this.t += dt * this.rate; this.mix = Math.min(1, this.mix + dt * 6); if (this.wield) ease(this, dt); }

  draw(world, cx, cz, D) {
    const q = Math.hypot(this.x - cx, this.z - cz);
    if (q > 170 * D || (q > 12 && !world.sees(this.x, this.y + 1, this.z, 1.6) && !world.shades(this.x, this.y, this.z, 1, 1.8))) return;
    const l = q < world.hi * .5 ? (q < world.xr * .45 ? world.fine.level(this.kind) : 'h') : q < 26 * D ? 0 : 1, s = this.wield ? write(this) : -1;                          // a gun in the hands: this body was solved for it
    this.put(world, l, s);
    if (A.models[this.kind].hold.length && q < 60 && this.carries) this.put(world, l === 'x' ? 'xh' : 'x' + l, s);
  }

  /** What the model carries is in the way of everything else the hands do. */
  get carries() { return CALM.has(this.clip) && (this.mix >= 1 || CALM.has(this.last)) && !this.wield?.() && !this.prop && !this.tool && !this.busy; }

  /** How tall this person is, 1 = 175 cm. */
  get tall() { return A.models[this.kind].height; }

  put(world, l, s) {
    const h = this.tall, b = world.person(this.kind, l), i = b.push(mat(this.x, this.y, this.z, this.yaw, h, h, h), this.shirt), g = b.mesh.geometry.attributes;
    g.iAnim.array.set([s < 0 ? this.frame(this.last, this.lt) : s, s < 0 ? this.frame(this.clip, this.t) : s, s < 0 ? this.mix : 1, world.blood ? this.wound ?? 0 : 0], i * 4);
    g.iCs.array.set([pack(this.pants), pack(this.skin), pack(this.hair)], i * 3);
  }

  /** World matrix of something held by a bone; q = local 16-matrix in T-pose space. */
  held(bone, q) {
    const f = this.frame(this.clip, this.t), o = (f * A.boneW + A.bones.indexOf(bone) * 3) * 4, d = A.boneData;
    const r = [0, 1, 2].map((i) => [d[o + i * 4], d[o + i * 4 + 1], d[o + i * 4 + 2], d[o + i * 4 + 3]]), B = [r[0][0], r[1][0], r[2][0], 0, r[0][1], r[1][1], r[2][1], 0, r[0][2], r[1][2], r[2][2], 0, r[0][3], r[1][3], r[2][3], 1];
    return mul(mat(this.x, this.y, this.z, this.yaw, this.tall, this.tall, this.tall), mul(B, q));
  }
}
export function mul(a, b) { const o = new Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; }

// ---------------------------------------------------------------- vehicles
let ids = 0;
const ONE = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
export class Vehicle {
  constructor(kind, x, z, yaw, c) {
    const m = A.models[kind];
    Object.assign(this, { kind, m, x, z, yaw, y: M.LAND, v: 0, slip: 0, steer: 0, roll: 0, pitch: 0, spin: 0, hp: 100, id: ids++, driver: null, ai: null, vy: 0, L: m.size[1], W: this.wide(m), idle: 0, brake: 0, sway: 0 });
    this.c = c ?? paint(kind, R) ?? (m.boat ? R.pick(SHIRT) : [1, 1, 1]);
    this.boat = !!m.boat;
    this.y = this.boat ? 0 : this.ground(x, z);
  }

  /** Width of the body: the size in the model includes the mirrors. */
  wide(m) { const w = Math.max(0, ...m.wheels.map((k) => Math.abs(k[0]))); return w > .5 ? Math.min(m.size[0], w * 2 + .32) : Math.min(m.size[0], 2.6); }

  /** Distance between the axles. */
  get base() { const w = this.m.wheels; return w.length ? Math.max(1.2, w[0][2] - w[w.length - 1][2]) : 7; }

  get top() { return this.m.top * (this.hp < 30 ? .6 : 1); }

  ground(x, z) { const d = deck(x, z), l = M.landY(x, z); return d > l && d < this.y + 1.8 ? d : l + (M.sample(M.roadD, x, z) < 1 ? .05 : 0); }

  /** gas -1..1, turn -1 (right)..1 (left), hand brake */
  drive(dt, gas, turn, hand = false) {
    const m = this.m, top = this.top, a = m.power;
    this.brake = 0;
    if (this.boat) {
      this.v += (gas > 0 ? gas * a : gas * a * .5) * dt;
      this.v *= Math.exp(-(a / top) * .95 * dt);
    } else if (gas * this.v < -.3) { this.v = Math.sign(this.v) * Math.max(0, Math.abs(this.v) - 17 * Math.abs(gas) * dt); this.brake = 1; } else {
      const lim = gas < 0 ? top * .28 : top;
      this.v += gas * a * Math.max(0, 1 - (Math.abs(this.v) / lim) ** 1.6) * dt;
      if (!gas) this.v *= Math.exp(-.35 * dt);
    }
    if (hand) { this.v *= Math.exp(-1.5 * dt); this.brake = 1; }
    if (!this.boat && M.sample(M.roadD, this.x, this.z) > 2 && Math.abs(this.v) > 12) this.v *= Math.exp(-.35 * dt);
    const sp = Math.abs(this.v), max = this.boat ? .5 : lerp(.62, .09, clamp(sp / 34, 0, 1));
    this.steer = damp(this.steer, turn * max, this.boat ? 2.5 : 7, dt);
    const wb = this.base;
    let w = this.boat ? this.steer * clamp(this.v / 5, -1, 1) * 1.5 : this.v * Math.tan(this.steer) / wb;
    if (hand && sp > 6) w *= 1.55;
    w = clamp(w, -2.6, 2.6);
    this.yaw = wrap(this.yaw + w * dt);
    this.slip = damp(this.slip, -w * this.v * (hand ? .22 : .035), hand ? 3 : 7, dt);      // tail slides outwards
    this.w = w;
  }

  move(dt, g) {
    const fx = Math.sin(this.yaw), fz = Math.cos(this.yaw), lx = fz, lz = -fx;
    const vx = fx * this.v + lx * this.slip, vz = fz * this.v + lz * this.slip;
    this.vx = vx; this.vz = vz;
    if (Math.abs(this.v) + Math.abs(this.slip) > .02) { this.x += vx * dt; this.z += vz * dt; this.idle = 0; this.collide(dt, g); } else { this.idle += dt; if (this.driver === g.player && g.online?.cars.length) this.collide(dt, g); }      // a friend can run into a car that stands
    this.x = clamp(this.x, -2470, 2470); this.z = clamp(this.z, -2470, 2470);
    this.spin += this.v * dt / (this.m.wheels[0]?.[1] ?? 1);
    if (this.boat) {
      if (M.sample(M.water, this.x, this.z) > -2.2) { this.x -= vx * dt * 1.4; this.z -= vz * dt * 1.4; this.v *= -.25; }
      const t = g.time; this.y = .04 * Math.sin(t * 1.3 + this.id); this.roll = .03 * Math.sin(t * 1.1 + this.id * 2) - this.steer * clamp(this.v / 14, 0, 1) * .3; this.pitch = -.05 * clamp(this.v / 15, 0, 1) + .015 * Math.sin(t * 1.7 + this.id);
      return;
    }
    const h = this.ground(this.x, this.z);
    if (this.y > h + .05) { this.vy -= 14 * dt; this.y += this.vy * dt; if (this.y <= h) { if (this.vy < -5) g.shake?.(.15, this); this.vy = 0; this.y = h; } } else { this.vy = clamp((h - this.y) / Math.max(dt, .001), 0, 9) * .6; this.y = h; }
    const k = this.L * .33, a = this.ground(this.x + fx * k, this.z + fz * k), b = this.ground(this.x - fx * k, this.z - fz * k);
    this.pitch = damp(this.pitch, -Math.atan2(a - b, 2 * k) + (this.brake ? .025 : 0) * Math.sign(this.v), 9, dt);
    const lean = this.kind === 'motorbike' ? -clamp((this.w ?? 0) * this.v * .055, -.7, .7) : clamp((this.w ?? 0) * this.v * .0065, -.09, .09);
    this.roll = damp(this.roll, lean, 6, dt);
    this.sunk = M.landY(this.x, this.z) < -.9 && this.y < 0;
    if (this.sunk) { this.v *= Math.exp(-3 * dt); this.y = Math.max(this.y, -1.6); }
  }

  circles() { const n = this.L > 9 ? 6 : this.L > 6 ? 4 : this.L > 3 ? 2 : 1, r = this.kind === 'motorbike' ? .45 : this.W * .52, q = this.L / 2 - r; return Array.from({ length: n }, (_, i) => [n === 1 ? 0 : -q + 2 * q * i / (n - 1), r]); }

  collide(dt, g) {
    const fx = Math.sin(this.yaw), fz = Math.cos(this.yaw), sp = Math.hypot(this.vx, this.vz), mass = this.m.mass;
    for (const [o, r] of this.circles()) {
      const p = { x: this.x + fx * o, z: this.z + fz * o }, ox = p.x, oz = p.z;
      if (!this.boat) {
        const h = g.phys.walls(p, r, this.y + .55, this.y + 1.7);
        if (h) {
          const into = -(this.vx * h.nx + this.vz * h.nz);
          if (into > 7 && this.driver) {
            const n = g.destroy.hit(h.x - h.nx * .5, this.y + 1.2, h.z - h.nz * .5, this.kind === 'truck' ? 2.6 : 1.5, into * Math.sqrt(mass) / 520, { x: this.vx, y: 1, z: this.vz }, this.driver === g.player ? 'player' : 'npc');
            const keep = n ? (this.kind === 'truck' ? .86 : .45) : -.15;
            this.v *= keep; this.slip *= .3;
            this.damage(g, into * (this.kind === 'truck' ? .15 : .9), h.x, h.z);
            if (n && this.kind === 'truck') { p.x = lerp(ox, p.x, .15); p.z = lerp(oz, p.z, .15); }
          } else { this.v *= Math.max(0, 1 - 3 * dt - (into > 2 ? .25 : 0)); if (into > 2) g.sound?.hit(this, .2); }
          this.x += p.x - ox; this.z += p.z - oz;
        }
        for (const o2 of g.world.postsNear(p.x, p.z, r)) {
          const m = A.models[o2.m], heavy = (m.mass ?? 50) * (o2.s ?? 1), e = sp * Math.sqrt(mass);
          if (e > heavy * .42 + 20) { g.destroy.topple(o2, this.vx, this.vz); this.v *= clamp(1 - heavy / (mass * 1.6), .3, .98); this.damage(g, Math.min(14, heavy / 60), o2.x, o2.z); if (this.driver === g.player) g.crime?.(.06, this.x, this.z); } else { const dx = p.x - o2.x, dz = p.z - o2.z, d = Math.hypot(dx, dz) || 1, q = m.radius * (o2.s ?? 1) + r - d; this.x += dx / d * q; this.z += dz / d * q; if (sp > 3) this.damage(g, sp * .6, o2.x, o2.z); this.v *= .2; }
        }
      }
      const mine = this.driver === g.player && g.online?.cars.length;
      for (const c of mine ? [...g.vehicles, ...g.online.cars] : g.vehicles) {
        if (c === this || Math.abs(c.x - p.x) > 9 || Math.abs(c.z - p.z) > 9 || Math.abs(c.y - this.y) > 2) continue;
        for (const [o3, r3] of c.circles()) {
          const dx = p.x - c.x - Math.sin(c.yaw) * o3, dz = p.z - c.z - Math.cos(c.yaw) * o3, d = Math.hypot(dx, dz) || .01, q = r + r3 - d;
          if (q <= 0) continue;
          const nx = dx / d, nz = dz / d, k = c.m.mass / (mass + c.m.mass), rel = -((this.vx - (c.vx ?? 0)) * nx + (this.vz - (c.vz ?? 0)) * nz);
          if (c.other) {                                                 // the car of a friend: each computer moves and dents only its own one
            this.x += nx * q; this.z += nz * q; this.idle = 0;
            if (rel > 1) {
              const a = rel * 1.15 * k; this.v += (fx * nx + fz * nz) * a; this.slip += (fz * nx - fx * nz) * a; this.vx += nx * a; this.vz += nz * a;
              if (g.time > (c.hitT ?? 0)) { c.hitT = g.time + .5; this.damage(g, rel * k * 1.3, p.x, p.z); }
            }
            continue;
          }
          this.x += nx * q * k; this.z += nz * q * k; c.x -= nx * q * (1 - k); c.z -= nz * q * (1 - k); c.idle = 0;
          if (rel > 1) {
            const a = rel * 1.15, cf = (c2, s) => { const f = Math.sin(c2.yaw) * nx + Math.cos(c2.yaw) * nz, l = Math.cos(c2.yaw) * nx - Math.sin(c2.yaw) * nz; c2.v += s * f * a; c2.slip += s * l * a; };
            cf(this, k); cf(c, -(1 - k));
            c.yaw += (R() - .5) * .04 * rel * (1 - k);
            this.damage(g, rel * k, p.x, p.z); c.damage(g, rel * (1 - k), p.x, p.z);
            if (c.ai) c.ai.stun = 1.5;
            if (this.driver === g.player && rel > 4) g.crime?.(c.kind === 'police' ? .45 : .06, this.x, this.z);
          }
        }
      }
    }
  }

  damage(g, n, x, z) {
    if (n < .8) return;
    this.hp = Math.max(0, this.hp - n);
    g.sound?.hit(this, clamp(n / 14, .1, 1), 'car');
    if (n > 3) g.fx?.sparks(x, this.y + .7, z, 6);
    if (this.driver === g.player) { g.shake?.(clamp(n / 30, 0, .5), this); if (n > 9) g.hurt?.((n - 9) * .8); }
    if (this.hp <= 0 && !this.dead) { this.dead = 3.2; }
  }

  wheelMat(w) {
    const out = w[0] < -.1 ? -1 : 1, sp = this.spin * (this.m.wheels[0][1] / w[1]) * out, cs = Math.cos(sp), sn = Math.sin(sp), st = (w[2] > .5 && !this.boat ? this.steer : 0) + (out < 0 ? Math.PI : 0);      // the left wheels show their outer side too
    return mul(mat(w[0], w[1], w[2], st), [1, 0, 0, 0, 0, cs, sn, 0, 0, -sn, cs, 0, 0, 0, 0, 1]);
  }

  get body() {
    const cp = Math.cos(this.pitch), sp = Math.sin(this.pitch), cr = Math.cos(this.roll), sr = Math.sin(this.roll);
    return mul(mat(this.x, this.y, this.z, this.yaw), mul([1, 0, 0, 0, 0, cp, sp, 0, 0, -sp, cp, 0, 0, 0, 0, 1], [cr, sr, 0, 0, -sr, cr, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]));
  }

  draw(world, cx, cz, D) {
    const q = Math.hypot(this.x - cx, this.z - cz);
    if (q > 420 * D) return;
    const far = !world.shades(this.x, this.y, this.z, this.L * .6, this.m.size[2] ?? 2);
    if (far && !world.sees(this.x, this.y + 1.2, this.z, this.L * .7 + 1.5)) return;
    const hi = q < world.hi * .8, l = hi ? world.near1(this.kind, q - 2) : q < 38 * D ? 0 : q < 130 * D ? 1 : 2, B = this.body, wl = hi ? world.near1(this.m.wheel ?? this.kind, q - 1) : q < 22 * D ? 0 : q < 70 * D ? 1 : 2, w = this.m.wheel && q < 230 * D ? world.batch(this.m.wheel, wl) : null, w2 = w && this.m.wheel2 ? world.batch(this.m.wheel2, wl) : w;
    world.batch(this.kind, l)?.push(B, this.dead ? [.05, .05, .05] : this.c, far);
    if (this.m.glass && (hi || l === 0)) world.batch(this.m.glass, l)?.push(B);                 // see-through windows; far cars have dark ones in the body
    if (w) this.m.wheels.forEach((k, i, L) => (i > L.length - 3 ? w2 : w)?.push(mul(B, this.wheelMat(k)), undefined, far));
    if (this.cargo && q < 90 * D) this.load(world, B);
  }

  /** Sacks and boxes lying on the vehicle. */
  load(world, B) {
    const P = FLEET[this.kind]?.hold;
    if (!P) return;
    const n = Object.values(this.cargo).reduce((a, b) => a + b, 0), cap = FLEET[this.kind].cap, L = [];
    for (const k in this.cargo) for (let i = 0, m = Math.ceil(this.cargo[k] / cap * P[3] * P[4] * P[5]); i < m; i++) L.push(k);
    if (n) L.slice(0, P[3] * P[4] * P[5]).forEach((k, i) => { const a = i % P[3], b = Math.floor(i / P[3]) % P[4], h = Math.floor(i / P[3] / P[4]), s = k === 'paddy' || k === 'rice'; world.batch(s ? 'sack' : 'box_' + k, 0)?.push(mul(B, mul(mat(P[0] + (a - (P[3] - 1) / 2) * .66, P[1] + h * .36, P[2] - b * .5, s ? (i % 3 - 1) * .1 : 0), s ? [1, 0, 0, 0, 0, .55, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1] : ONE)), k === 'paddy' ? [1, .86, .6] : undefined); });
  }

  /** Put a person on the driver's seat. */
  seat(p, at) { const s = this.m.seat, B = this.body, x = at ? at[0] : -s[0], y = at ? at[1] : s[1], z = at ? at[2] : s[2]; p.x = B[0] * x + B[4] * y + B[8] * z + B[12]; p.y = B[1] * x + B[5] * y + B[9] * z + B[13]; p.z = B[2] * x + B[6] * y + B[10] * z + B[14]; p.yaw = this.yaw + (at?.[3] ?? 0); p.play(this.kind === 'motorbike' ? 'Ride' : 'Drive'); }
}

// ---------------------------------------------------------------- traffic
const ROADS = M.edges.filter((e) => e.cls !== 'soi'), LEN = ROADS.reduce((s, e) => s + e.L, 0);
export const green = (n, dx, dz, t) => { const p = (t + n.id * 3.7) % 26, ns = Math.abs(dz) > Math.abs(dx); return ns ? p < 11 : p > 13 && p < 24; };

export class Crowd {
  constructor(g) { this.g = g; this.peds = []; this.t = 0; this.maxCars = 24; this.maxPeds = 42; this.used = new Set(); this.vendors = new Map(); }

  spawnCar(px, pz, near) {
    for (let k = 0; k < 12; k++) {
      let q = R() * LEN, e = ROADS[0];
      for (e of ROADS) { q -= e.L; if (q < 0) break; }
      const s = R() * e.L, [x, z] = M.along(e, s), d = Math.hypot(x - px, z - pz);
      if (d < near || d > 270) continue;
      if (this.g.vehicles.some((c) => Math.hypot(c.x - x, c.z - z) < 14)) continue;
      const dir = R() < .5 ? 1 : -1, kind = kindOf('go', R());
      if (FLEET[kind].big && e.cls === 'soi') continue;                 // buses and lorries keep to the wide streets
      const c = this.car(kind, e, dir, s);
      c.v = 7;
      return c;
    }
  }

  car(kind, e, dir, s) {
    const [x, z, dx, dz] = M.along(e, s), fx = dx * dir, fz = dz * dir, c = new Vehicle(kind, x + fz * 2.7, z - fx * 2.7, Math.atan2(fx, fz));
    c.y = M.LAND + M.lift(e, s) + .05;
    c.ai = { e, dir, s, stun: 0, want: lerp(8, 13, R()) * (FLEET[kind].slow ?? 1), stuck: 0 };
    c.driver = vary(new Person('driver', x, z), R);
    this.g.vehicles.push(c);
    return c;
  }

  drive(c, dt) {
    const g = this.g, a = c.ai;
    if (a.stun > 0) { a.stun -= dt; c.drive(dt, 0, 0, true); return; }
    const look = clamp(4 + c.v * .55, 5, 12);
    let e = a.e, s = a.s;
    const pr = nearS(e, c.x, c.z, a.dir, s);
    s = a.s = pr;
    const left = a.dir > 0 ? e.L - s : s, n = M.nodes[a.dir > 0 ? e.b : e.a];
    a.next ??= this.pick(n, e, c);
    if (left < 8.5) { const nx = a.next; a.e = nx.e; a.dir = nx.dir; a.s = nx.dir > 0 ? 7 : nx.e.L - 7; a.next = null; e = a.e; s = a.s; }
    if (a.pass > 0) a.pass -= dt;
    const cop = !!c.chase, W = cop ? .3 : a.pass > 0 ? -1.1 : 2.7;
    let tx, tz;
    const L = a.dir > 0 ? e.L - s : s;
    if (L > look + 6 || !a.next) { const p = M.along(e, s + look * a.dir); tx = p[0] + p[3] * a.dir * W; tz = p[1] - p[2] * a.dir * W; } else { const q = a.next, d = clamp(look + 6 - L + 6, 7, q.e.L / 2), p = M.along(q.e, q.dir > 0 ? d : q.e.L - d); tx = p[0] + p[3] * q.dir * W; tz = p[1] - p[2] * q.dir * W; const p0 = M.along(e, a.dir > 0 ? e.L - 6 : 6); if (L > 10) { tx = p0[0] + p0[3] * a.dir * W; tz = p0[1] - p0[2] * a.dir * W; } }
    const er = wrap(Math.atan2(tx - c.x, tz - c.z) - c.yaw);
    let want = a.want * (1 - clamp(Math.abs(er) * 1.1, 0, .72));
    const p = M.along(e, s);
    if (!cop && a.next && M.nodes[a.dir > 0 ? e.b : e.a].light && L > 11 && L < 14 + c.v * 1.4 && !green(M.nodes[a.dir > 0 ? e.b : e.a], p[2], p[3], g.time)) want = 0;
    if (L < 26) want = Math.min(want, cop ? 11 : 6.5);
    const fx = Math.sin(c.yaw), fz = Math.cos(c.yaw), see = 5 + c.v * 1.15 + c.L / 2;
    const block = (x, z, r) => { const dx = x - c.x, dz = z - c.z, f = dx * fx + dz * fz, l = Math.abs(dx * fz - dz * fx); return f > 0 && f < see + r && l < c.W / 2 + r * .8 ? f - c.L / 2 - r : 99; };
    let gap = 99, who = null;
    for (const o of g.vehicles) if (o !== c && Math.abs(o.x - c.x) < 30 && Math.abs(o.z - c.z) < 30) { const h = o.L > 6 ? o.L / 2 - 1.7 : 0, a = Math.sin(o.yaw) * h, b = Math.cos(o.yaw) * h, r = o.L > 4 ? 1.7 : 1, q = h ? Math.min(block(o.x - a, o.z - b, r), block(o.x, o.z, r), block(o.x + a, o.z + b, r)) : block(o.x, o.z, r); if (q < gap && !(a.pass > 0 && !o.driver)) { gap = q; who = o; } }
    for (const o of this.peds) if (Math.abs(o.x - c.x) < 18 && Math.abs(o.z - c.z) < 18 && o.state !== 'lie') gap = Math.min(gap, block(o.x, o.z, .5));
    if (!g.player.car) { const q = block(g.player.x, g.player.z, .6); if (q < gap) { gap = q; who = g.player; } }
    if (gap < 90) want = Math.min(want, Math.max(0, (gap - 2.2) * 1.1));
    if (want < .5 && who === g.player && R() < dt * .5) g.sound?.horn(c);
    a.stuck = want < .6 && Math.abs(c.v) < .5 ? a.stuck + dt : Math.max(0, a.stuck - dt * 2);
    if (a.stuck > 2 && who?.kind && !who.driver) { a.pass = 4.5; a.stuck = 0; }       // drive round a parked car
    if (a.pass > 0) want = Math.min(want, 5);
    c.drive(dt, clamp((want - c.v) * .5, -1, 1), clamp(er * 2.2, -1, 1) );
  }

  pick(n, e, c) {
    const o = n.e.map((i) => M.edges[i]).filter((k) => k !== e), L = o.length ? o : [e];
    let k = R.pick(L);
    if (c.chase) k = [...L, e].map((q) => [this.g.police.cost(q, n.id), q]).sort((a, b) => a[0] - b[0])[0][1];
    return { e: k, dir: k.a === n.id ? 1 : -1 };
  }

  spawnPed(px, pz, near) {
    for (let k = 0; k < 10; k++) {
      const a = R() * 6.283, d = lerp(near, 95, R()), x0 = px + Math.cos(a) * d, z0 = pz + Math.sin(a) * d;
      let best = null, q = 60;
      for (const e of ROADS) { if (e.cls !== 'main' && R() < .6) continue; if (gap(e, x0, z0) >= q) continue; const o = near2(e, x0, z0); if (o.d < q) { q = o.d; best = { e, s: o.s }; } }
      if (!best) continue;
      const side = R() < .5 ? 1 : -1, w = R(), p = vary(new Person(w < .3 ? 'man' : w < .45 ? 'man_cap' : w < .7 ? 'woman' : 'woman_skirt', 0, 0), R);
      p.walk = { e: best.e, s: best.s, dir: R() < .5 ? 1 : -1, side, off: best.e.w / 2 + 1.1 + R() * 1.7 };
      const [x, z] = this.spot(p.walk);
      if (Math.hypot(x - px, z - pz) < near * .8 || M.lift(best.e, best.s) > .1) continue;
      if (R() < SHARE) arm(p, R.pick(POCKET));
      p.x = x; p.z = z; p.speed = lerp(1.05, 1.55, R());
      this.peds.push(p);
      return p;
    }
  }

  spot(w) { const p = M.along(w.e, w.s), o = w.off * w.side; return [p[0] + p[3] * o, p[1] - p[2] * o, p[2] * w.dir, p[3] * w.dir]; }

  update(dt) {
    const g = this.g, px = g.player.x, pz = g.player.z;
    this.t -= dt;
    if (this.t < 0) {
      this.t = .25;
      const V = g.vehicles, first = !this.warm;
      this.warm = true;
      const night = g.hour < 5 || g.hour > 22 ? .45 : 1, want = Math.round(this.maxCars * g.online.room * night * clamp(.45 + M.density(px, pz) * .7, .4, 1));
      let n = V.filter((c) => c.ai && !c.cop).length;
      for (let i = 0; n < want && i < (first ? 40 : 2); i++) if (this.spawnCar(px, pz, first ? 25 : 120)) n++;
      for (let i = V.length - 1; i >= 0; i--) { const c = V[i], d = Math.hypot(c.x - px, c.z - pz); if (c === g.player.car || c.keep) continue; if (d > (c.ai ? 310 : 260) || (c.ai?.stuck > 25 && d > 70)) { if (c.spot !== undefined) this.used.delete(c.spot); V.splice(i, 1); } }
      M.parked.forEach(([x, z, yaw], i) => { if (!this.used.has(i) && Math.hypot(x - px, z - pz) < 170) { this.used.add(i); const c = new Vehicle(kindOf('park', (i * 7919) % 1000 / 1000), x, z, yaw); c.spot = i; V.push(c); } });
      M.show.forEach(([k, x, z, yaw], i) => { const s = 's' + i; if (!this.used.has(s) && Math.hypot(x - px, z - pz) < 200) { this.used.add(s); const c = new Vehicle(k, x, z, yaw, FLEET[k].c[0]); c.spot = s; V.push(c); } });
      M.piers.forEach((p, i) => { const k = 'b' + i; if (!this.used.has(k) && Math.hypot(p.bx - px, p.bz - pz) < 220) { this.used.add(k); const c = new Vehicle('boat', p.bx, p.bz, p.byaw); c.spot = k; V.push(c); } });
      const wp = Math.round(this.maxPeds * g.online.room * night * clamp(.2 + M.density(px, pz) * .9, .15, 1));
      let np = this.peds.reduce((k, p) => k + (p.shopkeeper || p.state === 'rest' ? 0 : 1), 0);      // cooks and guests who sit come on top of those who walk
      for (let i = 0; np < wp && i < (first ? 60 : 2); i++) if (this.spawnPed(px, pz, first ? 8 : 45)) np++;
      this.peds = this.peds.filter((p) => p.keep || !(p.gone < 0) && Math.hypot(p.x - px, p.z - pz) < 120);
      for (const [i, v] of this.vendors) if (v.state !== 'work' && Math.hypot(M.stalls[i].x - px, M.stalls[i].z - pz) > 130) this.vendors.delete(i);      // somebody else takes over the stall
      M.stalls.forEach((o, i) => { const v = this.vendors.get(i), near = Math.hypot(o.x - px, o.z - pz) < 100; if (near && !v && !o.gone) { const p = vary(new Person(i % 3 ? 'vendor' : 'woman', o.x - Math.sin(o.yaw) * 1.0, o.z - Math.cos(o.yaw) * 1.0, o.yaw), R); p.state = 'work'; p.stall = o; p.keep = true; this.vendors.set(i, p); this.peds.push(p); } else if (v && (!near || o.gone) && v.state === 'work') { if (!near) { this.vendors.delete(i); this.peds = this.peds.filter((q) => q !== v); } else { v.keep = false; this.scare(v, px, pz); } } });
    }
    for (const p of this.peds) this.ped(p, dt);
  }

  scare(p, x, z, t = 7) { if (p.state === 'fall' || p.state === 'lie' || p.dead || p.keep) return; if (p.state !== 'flee' && R() < .35) this.g.sound.scream(p); p.state = 'flee'; p.wait = t; p.fx = p.x - x; p.fz = p.z - z; const l = Math.hypot(p.fx, p.fz) || 1; p.fx /= l; p.fz /= l; }

  /** mine: the player attacks somebody. Who has a weapon may fight instead of running away. */
  panic(x, z, r, mine = false) { for (const p of this.peds) if (Math.hypot(p.x - x, p.z - z) < r && !(mine && anger(this.g, p)) && p.state !== 'fight') this.scare(p, x, z, 6 + R() * 5); }

  /** Somebody is thrown over. n = how much it hurts (100 kills), mine = the player did it. */
  knock(p, vx, vz, n = 0, mine = false) {
    if (p.dead) return;
    p.hp -= n; p.drawn = false; if (mine) p.struck = true;
    if (p.hp <= 0) { p.dead = true; p.gone = 25; if (mine) { if (p.cop) this.g.coins.spill(p); else { this.g.reward(p); if (p.arm && p.arm !== 'bat') this.g.coins.spill(p, false); } } }
    if (p.state === 'fall' || p.state === 'lie') return;
    p.state = 'fall'; this.g.sound.scream(p); p.keep = false; p.vx = vx; p.vz = vz; p.yaw = Math.atan2(-vx, -vz); p.play('Fall', 1.2); this.g.blood.hit(p, Math.hypot(vx, vz) / 9, { x: vx / 7, z: vz / 7 });
  }

  ped(p, dt) {
    const g = this.g;
    p.tick(dt);
    if (p.dead) p.gone -= dt;
    if (p.state === 'walk') {
      const w = p.walk;
      if (p.wait > 0) { p.wait -= dt; p.play('Idle'); } else {
        w.s += w.dir * p.speed * dt;
        if (w.s < 8 || w.s > w.e.L - 8) { // round the corner onto the pavement of another street
          const n = M.nodes[w.s < 8 ? w.e.a : w.e.b], L = n.e.map((i) => M.edges[i]).filter((e) => e.cls === 'main' || n.e.length < 3), e = R.pick(L.length ? L : [w.e]);
          let b = null;
          for (const sd of [1, -1]) { const q = { e, s: e.a === n.id ? 10 : e.L - 10, dir: e.a === n.id ? 1 : -1, side: sd, off: e.w / 2 + 1.2 + R() * 1.4 }, [x, z] = this.spot(q), d = Math.hypot(x - p.x, z - p.z); if (!b || d < b.d) b = { q, d }; }
          p.walk = b.q; p.cut = true;
        }
        const [x, z, fx, fz] = this.spot(p.walk), dx = x - p.x, dz = z - p.z, d = Math.hypot(dx, dz);
        if (d > 1.2) { p.walk.s -= p.walk.dir * p.speed * dt; const k = p.speed * dt / d; p.x += dx * k; p.z += dz * k; p.yaw = turn(p.yaw, Math.atan2(dx, dz), 7 * dt); } else { p.x += dx * Math.min(1, dt * 4) ; p.z += dz * Math.min(1, dt * 4); p.yaw = turn(p.yaw, Math.atan2(fx, fz), 7 * dt); }
        p.play('Walk', p.speed / 1.35);
        if (R() < dt * .02) p.wait = 2 + R() * 6;
        if (Math.hypot(p.x - g.player.x, p.z - g.player.z) < 1.0 && !g.player.car) { p.wait = 1.5; }
      }
    } else if (p.state === 'flee') {
      p.wait -= dt;
      p.vx = p.fx * 3.9; p.vz = p.fz * 3.9;
      p.x += p.vx * dt; p.z += p.vz * dt;
      if (g.phys.walls(p, .35, p.y + .5, p.y + 1.6)) { const a = Math.atan2(p.fx, p.fz) + 2.2 * dt * 6; p.fx = Math.sin(a); p.fz = Math.cos(a); }
      if (M.sample(M.water, p.x, p.z) < 8) { p.fx = -p.fx; p.fz = -p.fz; p.x += p.fx * .4; p.z += p.fz * .4; }
      p.yaw = turn(p.yaw, Math.atan2(p.fx, p.fz), 9 * dt);
      p.play('Run', 1.35);
      if (p.wait < 0) { const n = nearestRoad(p.x, p.z), e = [n, n.e]; p.state = 'walk'; p.speed ??= 1.3; p.walk = { e: e[1], s: clamp(e[0].s, 9, e[1].L - 9), dir: R() < .5 ? 1 : -1, side: R() < .5 ? 1 : -1, off: e[1].w / 2 + 2 }; p.wait = 0; }
    } else if (p.state === 'fight') brawl(g, p, dt); else if (p.state === 'fall') {
      p.x += p.vx * dt; p.z += p.vz * dt; p.vx *= Math.exp(-3 * dt); p.vz *= Math.exp(-3 * dt);
      g.phys.walls(p, .3, p.y + .3, p.y + 1);
      if (p.done()) { p.state = 'lie'; p.wait = 4 + R() * 4; p.play('Lie'); }
    } else if (p.state === 'lie') { p.wait -= dt; if (!p.dead && p.wait < 0) { p.play('Idle'); this.scareUp(p); } } else if (p.state === 'work') p.play('Work'); else if (p.state === 'rest') { p.x = p.seat.x; p.z = p.seat.z; p.yaw = p.seat.yaw; p.play(p.pose); } else if (p.state === 'wave') p.play('Wave');
    if (p.state !== 'ride' && p.state !== 'rest') p.y = damp(p.y, g.phys.floor(p.x, p.z, p.y, .4), 12, dt);
    if (p.state === 'walk' || p.state === 'flee' || p.state === 'fight' || p.state === 'work' || p.state === 'serve' || p.state === 'rest' || p.state === 'wave') for (const c of g.vehicles) {
      const sp = Math.hypot(c.vx ?? 0, c.vz ?? 0);
      if (sp < 2.2) continue;
      const dx = p.x - c.x, dz = p.z - c.z, f = dx * Math.sin(c.yaw) + dz * Math.cos(c.yaw), l = dx * Math.cos(c.yaw) - dz * Math.sin(c.yaw);
      if (Math.abs(f) < c.L / 2 + .3 && Math.abs(l) < c.W / 2 + .25 && Math.abs(p.y - c.y) < 2) { { const mine = c === g.player.car; this.knock(p, c.vx * .75, c.vz * .75, mine ? sp * 6.5 : 0, mine); } g.sound?.hit(p, .3); if (c === g.player.car) { g.crime?.(.55, p.x, p.z); this.panic(p.x, p.z, 25); } } else if (c === g.player.car && f > 0 && f < sp * .8 && Math.abs(l) < 1.8 && p.state === 'walk') this.scare(p, c.x + Math.cos(c.yaw) * -Math.sign(l) * 4, c.z + Math.sin(c.yaw) * Math.sign(l) * 4, 2.5);
    }
  }

  scareUp(p) { p.state = 'up'; if (p.struck && anger(this.g, p)) return; p.state = 'x'; this.scare(p, this.g.player.x, this.g.player.z, 5); }
}
const near2 = (e, x, z) => { let d = 1e9, s = 0; for (let i = 1; i < e.pts.length; i++) { const [ax, az] = e.pts[i - 1], [bx, bz] = e.pts[i], ux = bx - ax, uz = bz - az, l = ux * ux + uz * uz, t = clamp(((x - ax) * ux + (z - az) * uz) / l, 0, 1), q = Math.hypot(x - ax - ux * t, z - az - uz * t); if (q < d) { d = q; s = e.len[i - 1] + t * Math.sqrt(l); } } return { d, s }; };
const nearS = (e, x, z) => near2(e, x, z).s;
/** At least so far away: distance to the box round a street. */
const gap = (e, x, z) => { const b = e.box ??= e.pts.reduce((q, [u, v]) => [Math.min(q[0], u), Math.min(q[1], v), Math.max(q[2], u), Math.max(q[3], v)], [1e9, 1e9, -1e9, -1e9]); return Math.hypot(Math.max(b[0] - x, 0, x - b[2]), Math.max(b[1] - z, 0, z - b[3])); };
export const nearestRoad = (x, z) => { let b = { d: 1e9 }, be = null; for (const e of ROADS) { if (gap(e, x, z) >= b.d) continue; const n = near2(e, x, z); if (n.d < b.d) { b = n; be = e; } } return { e: be, d: b.d, s: b.s }; };
export const turn = (a, b, k) => a + wrap(b - a) * Math.min(1, k);
