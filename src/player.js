// The player: walking, swimming, driving, tools, needs, crime.
import { A } from './assets.js';
import { mul, nearestRoad, Person, turn } from './actors.js';
import { HEAL } from './eat.js';
import { gunAt } from './grip.js';
import { arm } from './armed.js';
import { fire, GUNS } from './guns.js';
import * as M from './map.js';
import { clamp, damp, lerp, wrap } from './util.js';

export const TOOLS = [
  { id: 'fist', name: 'มือเปล่า', icon: '✋' }, { id: 'hammer', name: 'ค้อนปอนด์', icon: '🔨' }, { id: 'bomb', name: 'ระเบิดรื้อถอน', icon: '🧨', ammo: true }, { id: 'launcher', name: 'เครื่องยิงจรวด', icon: '🚀', ammo: true },
  ...Object.entries(GUNS).map(([id, G]) => ({ id, name: G.name, gun: G })),
];
/** Bare hands, one after the other: clip, when it lands, how long it takes, what it does to somebody of the city / a gangster / a friend online, reach. */
const BLOWS = [{ c: 'Punch', at: .2, t: .44, n: 15, gang: 14, friend: 9, r: 1.1 }, { c: 'PunchL', at: .19, t: .43, n: 15, gang: 14, friend: 9, r: 1.1 }, { c: 'Kick', at: .3, t: .72, n: 26, gang: 24, friend: 15, r: 1.3, kick: true }];
export const BLOW = /^(Punch|PunchL|Kick)$/;
const LAY = [1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0];                  // tool's up axis -> forward in the T-posed hand

export class Player extends Person {
  constructor(g, x, z) {
    super('rider', x, z, 0);
    Object.assign(this, { g, car: null, vy: 0, speed: 0, stamina: 100, food: 80, energy: 90, money: 500, tool: 0, ammo: { bomb: 6, launcher: 4 }, busy: 0, down: 0, air: false, isPlayer: true, keep: true });
    Object.assign(this, { guns: Object.fromEntries(Object.keys(GUNS).map((k) => [k, { own: false, mag: 0 }])), licence: false, armor: 0, gunT: 0, reloadT: 0, aimT: 0, gunP: 0, low: false });
    for (const k in GUNS) this.ammo[k] = 0;
    const k = g.set?.who; if (A.models[k]?.kind === 'person') this.kind = k;
  }

  /** The gun in the hand, or undefined */
  get gun() { return TOOLS[this.tool].gun; }

  get gunId() { return this.gun && TOOLS[this.tool].id; }

  toolOf(id) { return TOOLS.findIndex((t) => t.id === id); }

  /** Take tool number i into the hand. */
  take(i) { if (!this.has(i)) return; this.tool = i; this.reloadT = 0; }

  has(i) { const t = TOOLS[i]; return !!t && (!t.gun || this.guns[t.id].own); }

  get aiming() { return !!this.gun && !this.car && !this.sit && this.down <= 0 && (this.aimT > 0 || (this.g.input.touch ? this.g.gang.fight : !!this.g.I?.aim)); }

  /** The gun in the hands: read by grip.js, which bends arms and fingers around it. load = 0..1 while cartridges go in. */
  wield() { return this.gun && !this.car && !this.sit && this.down <= 0 && !this.prop && this.clip !== 'Swim' ? { id: this.gunId, aim: this.aiming, pitch: this.aimT > 0 ? this.gunP : clamp(-this.g.cam.pitch + .05, -1, 1), load: this.reloadT > 0 ? clamp(1 - this.reloadT / GUNS[this.loading].load, .001, 1) : 0 } : null; }

  gunMat() { return gunAt(this); }

  /** What the body does with a gun in the hands. */
  gunClip(G) { const v = this.speed > .4; return G.clip + (this.low ? (v ? 'Creep' : 'Crouch') : v ? 'Walk' : ''); }

  /** Crouch or stand up. There is no standing up under something low. true = done */
  duck(on) {
    if (on === this.low) return true;
    if (on) { if (this.car || this.down > 0 || this.air || this.swimming || this.hp <= 0) return false; } else if (!this.car && this.down <= 0 && this.hp > 0) {
      const q = { x: this.x, z: this.z }; this.g.phys.walls(q, .3, this.y + 1.2, this.y + 1.7);
      if (Math.hypot(q.x - this.x, q.z - this.z) > .04) { this.g.ui.toast('ตรงนี้เตี้ย ลุกไม่ได้'); return false; }
    }
    this.low = on; this.g.input.lowered(on);
    return true;
  }

  get swimming() { return !this.car && M.sample(M.water, this.x, this.z) < 0 && this.y < -.2; }

  update(dt, I) {
    const g = this.g;
    this.tick(dt);
    this.busy = Math.max(0, this.busy - dt); this.hurtT = Math.max(0, (this.hurtT ?? 0) - dt); if (!this.sit) this.healing = false;
    if (this.busy <= 0) this.prop = null;
    this.gunT = Math.max(0, this.gunT - dt); this.aimT = Math.max(0, this.aimT - dt);
    if (this.reloadT > 0 && (this.reloadT -= dt) <= 0) { const k = this.loading, s = this.guns[k], n = Math.min(GUNS[k].mag - s.mag, this.ammo[k]); s.mag += n; this.ammo[k] -= n; }
    this.food = Math.max(0, this.food - dt * .035);
    this.energy = Math.max(0, this.energy - dt * .022);
    if (this.hp <= 0) { /* knocked out: main.js takes over */ } else if (this.food <= 0 || this.energy <= 0) this.hp = Math.max(5, this.hp - dt * .4); else if (this.food > 35 && this.hp < 100) this.hp = Math.min(100, this.hp + dt * .7);
    if (this.low && (this.car || this.down > 0 || this.hp <= 0 || this.swimming)) this.duck(false);
    if (this.sit && (this.car || this.down > 0)) g.eat.hold(dt, I);
    if (this.car) { this.inCar(dt, I); return; }
    if (this.down > 0) {
      this.down -= dt;
      this.x += this.vx * dt; this.z += this.vz * dt; this.vx *= Math.exp(-3 * dt); this.vz *= Math.exp(-3 * dt);
      g.phys.walls(this, .35, this.y + .4, this.y + 1.4);
      this.y = damp(this.y, g.phys.floor(this.x, this.z, this.y, .4), 10, dt);
      if (this.clip === 'Fall' && this.done()) this.play('Lie');
      return;
    }
    if (this.sit && g.eat.hold(dt, I)) return;
    const yaw = g.cam.yaw, mx = I.x, mz = I.z, l = Math.hypot(mx, mz), wx = Math.sin(yaw) * mz - Math.cos(yaw) * mx, wz = Math.cos(yaw) * mz + Math.sin(yaw) * mx;
    const swim = this.swimming, sprint = I.sprint && !this.low && this.stamina > 2 && l > .3;
    const want = l < .08 ? 0 : swim ? 2.1 : this.low ? 1.7 * Math.min(1, l * 1.1) * (this.busy > 0 ? .4 : 1) : I.walk ? 1.4 : (sprint ? 6.4 : 3.8) * Math.min(1, l * 1.1) * (this.busy > 0 ? .25 : 1) * (this.energy < 12 ? .7 : 1) * (this.aiming ? .62 : 1);
    this.speed = damp(this.speed, want, 10, dt);
    this.stamina = clamp(this.stamina + (sprint ? -11 : 9) * dt, 0, 100);
    if (l > .08) { this.dx = wx / l; this.dz = wz / l; this.yaw = turn(this.yaw, Math.atan2(wx, wz), 11 * dt); }
    this.x += (this.dx ?? 0) * this.speed * dt; this.z += (this.dz ?? 0) * this.speed * dt;
    if ((TOOLS[this.tool].id === 'launcher' && I.aim) || this.aiming) this.yaw = turn(this.yaw, yaw, 14 * dt);
    g.phys.walls(this, .36, this.y + .52, this.y + (this.low ? 1.2 : 1.7));
    for (const o of g.world.postsNear(this.x, this.z, .28)) { const m = A.models[o.m]; if (m.radius > .8 && m.kind === 'tree') continue; const dx = this.x - o.x, dz = this.z - o.z, d = Math.hypot(dx, dz) || 1, q = Math.min(m.radius, .75) * (o.s ?? 1) + .28; if (d < q) { this.x = o.x + dx / d * q; this.z = o.z + dz / d * q; } }
    g.online.bump(this);
    for (const c of g.online.cars.length ? [...g.vehicles, ...g.online.cars] : g.vehicles) {
      if (Math.abs(c.x - this.x) > 7 || Math.abs(c.z - this.z) > 7) continue;
      const dx = this.x - c.x, dz = this.z - c.z, s = Math.sin(c.yaw), k = Math.cos(c.yaw), f = dx * s + dz * k, r = dx * k - dz * s, a = c.L / 2 + .3 - Math.abs(f), b = c.W / 2 + .3 - Math.abs(r);
      if (a <= 0 || b <= 0 || this.y > c.y + 1.3) continue;
      const v = Math.hypot(c.vx ?? 0, c.vz ?? 0);
      if (v > 4.5) { this.fall(c.vx * .8, c.vz * .8, v * 2.4); g.sound.hit(this, .7); break; }
      if (a < b) { const q = Math.sign(f) * a; this.x += s * q; this.z += k * q; } else { const q = Math.sign(r) * b; this.x += k * q; this.z -= s * q; }
    }
    this.x = clamp(this.x, -2480, 2480); this.z = clamp(this.z, -2480, 2480);
    if (this.down > 0) return;                                         // run over just now: nothing below may stand him up again
    const h = M.sample(M.water, this.x, this.z) < -1.5 && this.y < .5 ? -.72 : g.phys.floor(this.x, this.z, this.y, this.air ? .25 : .58);
    if (!I.jump) this.held0 = false; else if (this.low && !this.held0) { this.held0 = true; this.duck(false); }          // the jump key first of all gets up
    if (I.jump && !this.held0 && !this.air && !swim && this.busy <= 0) { this.vy = 5.4; this.air = true; this.play('Jump', 1.1); this.t = .55; }
    if (this.air || this.y > h + .35) {
      this.air = true;
      this.vy -= 13.5 * dt;
      this.y += this.vy * dt;
      if (this.y <= h) { if (this.vy < -3) g.sound.land(); if (this.vy < -11) this.hurt((-this.vy - 11) * 7); this.y = h; this.vy = 0; this.air = false; }
    } else { this.y = damp(this.y, h, 16, dt); this.vy = 0; }
    if (this.busy > 0 && BLOW.test(this.clip)) return;
    if (this.busy > 0 && ['Swing', 'Throw', 'Wai', 'Hoe', 'Plant', 'Water', 'Reap'].includes(this.clip)) return;
    if (swim) { this.play('Swim', .5 + this.speed * .4); this.stepT = (this.stepT ?? 0) + dt * (.4 + this.speed); if (this.stepT > 1.6) { this.stepT = 0; g.sound.swim(); } }
    else if (this.air) { if (this.clip !== 'Jump') { this.play('Jump'); this.t = .8; } } else if (this.aiming) this.play(this.gunClip(this.gun), this.speed > .4 ? Math.max(.7, this.speed / (this.low ? 1.1 : 1.6)) : 1);
    else if (TOOLS[this.tool].id === 'launcher' && I.aim && this.speed < .4 && !this.low) this.play('Aim');
    else if (this.low) this.play(this.speed > .25 ? 'Creep' : 'Crouch', this.speed > .25 ? this.speed / 1.1 : 1);
    else if (this.speed > 2) { this.play('Run', this.speed / 3.1); this.stepT = (this.stepT ?? 0) + dt * this.speed; if (this.stepT > 1.5) { this.stepT = 0; this.foot(); } } else if (this.speed > .25) { this.play('Walk', this.speed / 1.35); this.stepT = (this.stepT ?? 0) + dt * this.speed; if (this.stepT > .72) { this.stepT = 0; this.foot(.55); } }
    else this.play('Idle');
  }

  /** One step: a floor, a road or the ground. */
  foot(v = 1) { const g = this.g; g.sound.step(g.hall || this.y > M.landY(this.x, this.z) + .35 ? 'floor' : M.sample(M.roadD, this.x, this.z) < 3 ? 'road' : M.groundMix(this.x, this.z)?.[0] > .5 ? 'grass' : 'road', v); }

  /** Touch screens: calmer steering at speed, and the vehicle stays in line with the road while nobody steers. turn: 1 = left */
  steerHelp(turn) {
    const c = this.car, v = Math.abs(c.v);
    if (c.boat) return turn;
    const max = lerp(.62, .09, clamp(v / 34, 0, 1)), wb = c.base;
    const most = v < 1 ? 1 : Math.min(1, Math.atan(6.5 * wb / (v * v)) / max, Math.atan(1.35 * wb / v) / max);   // at most 6.5 m/s2 sideways and 77 degrees a second
    if (turn) return turn * most;
    if (!this.g.set.hold || c.v < 4 || M.sample(M.roadD, c.x, c.z) > 1) return 0;
    if (!this.road || this.g.time - this.roadT > .15 || this.g.time < this.roadT) { this.road = nearestRoad(c.x, c.z); this.roadT = this.g.time; }   // a search through all roads: not every frame
    const n = this.road, q = M.along(n.e, n.s), a = Math.atan2(q[2], q[3]), d = wrap(a - c.yaw), e = Math.abs(d) < Math.PI / 2 ? d : wrap(d + Math.PI);
    return Math.abs(e) < .5 ? clamp(e * 2.2, -.7, .7) * most : 0;        // 29 degrees: more than that is a turn, not a drift
  }

  inCar(dt, I) {
    const c = this.car, g = this.g;
    if (c.dead) { c.v *= Math.exp(-2 * dt); c.drive(dt, 0, 0, true); } else c.drive(dt, I.gas ?? I.z, I.assist ? this.steerHelp(-I.x) : -I.x, I.jump || I.hand);
    if (I.assist && !I.z && !c.boat) c.v *= Math.exp(-.45 * dt);          // thumbs off: the vehicle slows down by itself
    if (I.horn && !this.hornT) { g.sound.horn(c); this.hornT = .5; g.crowd.peds.forEach((p) => { if (Math.hypot(p.x - c.x, p.z - c.z) < 14 && p.state === 'walk') g.crowd.scare(p, c.x, c.z, 2); }); }
    this.hornT = Math.max(0, (this.hornT ?? 0) - dt);
    c.seat(this);
    if (c.sunk) { this.leave(); g.ui.toast('รถจมน้ำแล้ว ว่ายขึ้นฝั่งก่อน'); }
  }

  enter(c) {
    const g = this.g;
    if (c.driver && c.driver !== this) {                               // someone else's car
      const p = c.driver, s = Math.cos(c.yaw), k = -Math.sin(c.yaw);
      p.x = c.x - s * (c.W / 2 + .8); p.z = c.z - k * (c.W / 2 + .8); p.y = c.y; p.state = 'x';
      g.crowd.peds.push(p);
      if (c.cop) { p.kind = 'officer'; p.shirt = p.pants = p.skin = [1, 1, 1]; p.cop = true; arm(p, 'pistol'); }
      g.crowd.scare(p, c.x, c.z, 9);
      g.crime(c.kind === 'police' ? 2 : .8, c.x, c.z);
    } else if (c.kind === 'police') g.crime(1.2, c.x, c.z);
    c.ai = null; c.cop = false; c.driver = this; c.keep = true; g.input.mode(true);
    this.car = c;
    this.air = false;
    g.cam.yawV = 0; g.sound.car(c, !c.boat);
    g.onEnter(c);
  }

  leave() {
    const c = this.car, g = this.g;
    if (!c) return;
    c.driver = null; c.keep = !!c.own; this.car = null; this.g.input.mode(false);
    const s = Math.cos(c.yaw), k = -Math.sin(c.yaw);
    for (const sd of [-1, 1]) {
      const p = { x: c.x + s * sd * (c.W / 2 + .7), z: c.z + k * sd * (c.W / 2 + .7) };
      const a = p.x, b = p.z;
      g.phys.walls(p, .36, c.y + .5, c.y + 1.7);
      if (Math.hypot(a - p.x, b - p.z) < .3 || sd > 0) { this.x = p.x; this.z = p.z; break; }
    }
    this.y = c.boat ? Math.max(.3, M.landY(this.x, this.z)) : Math.max(c.y, M.landY(this.x, this.z)) + .05;
    const v = Math.abs(c.v); g.sound.car(c, false);
    this.speed = 0; this.vy = 0;
    this.play('Idle');
    if (v > 7) this.fall(c.vx * .8, c.vz * .8, v * 1.5);
    g.onLeave(c);
  }

  fall(vx, vz, dmg) { this.vx = vx; this.vz = vz; this.yaw = Math.atan2(-vx, -vz); this.down = 2.6; this.play('Fall', 1.3); this.hurt(dmg); }

  hurt(n) { this.hp = Math.max(0, this.hp - n); this.hurtT = HEAL.wait; if (n > 1) { this.g.sound.ouch(); this.g.ui.flash(); this.g.blood.hit(this, n / 30); } }

  /** Hit by a bullet or a stick: a vest takes most of a bullet. */
  shot(n, bullet = true) { if (bullet && this.armor > 0) { const k = Math.min(this.armor, n * .65); this.armor -= k; n -= k; } this.hurt(n); }

  /** Bare hands find whoever stands in front, half a step to the side too. -> where to turn */
  target(yaw) {
    const g = this.g; let b = yaw, m = 1;
    for (const q of [...g.online.folk, ...g.gang.thugs.filter((t) => t.hp > 0), ...g.crowd.peds.filter((p) => !p.dead && p.state !== 'fall' && p.state !== 'lie')]) {
      const dx = q.x - this.x, dz = q.z - this.z, d = Math.hypot(dx, dz), a = wrap(Math.atan2(dx, dz) - yaw), k = d / 2.1 + Math.abs(a) / 2;
      if (d < 2.1 && Math.abs(a) < .9 && Math.abs(q.y - this.y) < 1.5 && k < m) { m = k; b = wrap(yaw + a); }
    }
    return b;
  }

  /** Right, left, kick; with the right mouse button held only kicks. */
  box(I, yaw, dir) {
    const g = this.g, i = I?.aim ? 2 : g.time - (this.boxT ?? -9) < 1.5 ? ((this.blow ?? 2) + 1) % 3 : 0, B = BLOWS[i], fx = Math.sin(yaw), fz = Math.cos(yaw);
    this.blow = i; this.boxT = g.time; this.beat = !this.beat;
    this.yaw = yaw; this.busy = B.t; this.play(B.c, this.beat ? 1.1 : 1); this.t = 0;             // two speeds in turn: that is how friends online see that it is a new blow
    g.after(.06, () => g.sound.swing(this));
    g.after(B.at, () => {
      if (this.down > 0 || this.car) return;
      const k = B.kick ? 1.15 : .95, x = this.x + fx * k, z = this.z + fz * k, y = this.y + (B.kick ? .95 : 1.35) + clamp(dir.y, -.5, .4); let on = false;
      for (const p of g.crowd.peds) if (Math.hypot(p.x - x, p.z - z) < B.r && Math.abs(p.y - this.y) < 1.5) { const was = p.dead; g.crowd.knock(p, fx * (B.kick ? 5 : 3), fz * (B.kick ? 5 : 3), B.n, true); if (was) continue; on = true; g.crime(p.cop ? (B.kick ? 1.3 : .8) : B.kick ? .6 : .35, p.x, p.z); g.crowd.panic(p.x, p.z, 18, true); }
      if (g.gang.strike(x, z, B.r + .1, B.gang, { x: fx, z: fz })) on = true;
      if (g.online.strike(x, z, B.r, B.kick ? 'w' : 't', B.friend)) on = true;
      if (on) { g.sound.hit({ x, z }, B.kick ? .7 : .5); return; }
      for (const c of g.vehicles) if (Math.hypot(c.x - x, c.z - z) < c.W * .5 + .8) c.damage(g, B.kick ? 3 : 1, x, z);
      if (g.destroy.hit(x, y, z, .5, .12, null) || g.touchWall(x, y, z)) g.sound.hit(this, .3, 'wall');
    });
  }

  attack(I) {
    if (this.sit) return;
    if (this.busy > 0 || this.down > 0 || this.car || this.swimming) return;
    const g = this.g, T = TOOLS[this.tool].id, yaw = g.cam.yaw, dir = g.cam.dir();
    if (this.gun) { if (this.has(this.tool)) fire(g, this, T); return; }
    if (T === 'fist') this.box(I, this.target(yaw), dir); else if (T === 'hammer') {
      this.yaw = yaw; this.busy = .85; g.after(.25, () => g.sound.swing(this)); this.play('Swing', 1.15); this.t = 0;
      g.after(.42, () => {
        const x = this.x + Math.sin(yaw) * 1.25, z = this.z + Math.cos(yaw) * 1.25, y = this.y + 1.05 + clamp(dir.y, -.5, .7);
        for (const p of g.crowd.peds) if (Math.hypot(p.x - x, p.z - z) < 1.1 && Math.abs(p.y - this.y) < 1.5) { { const was = p.dead; g.crowd.knock(p, Math.sin(yaw) * 4, Math.cos(yaw) * 4, 55, true); if (was) continue; } g.sound.hit(p, .5); g.crime(p.cop ? 1.3 : .6, p.x, p.z); g.crowd.panic(p.x, p.z, 18, true); }
        const friend = g.online.strike(x, z, 1.1, 't', 30);
        if (g.gang.strike(x, z, 1.25, 45, { x: Math.sin(yaw), z: Math.cos(yaw) }) || friend) g.sound.hit(this, .6);
        for (const c of g.vehicles) if (Math.hypot(c.x - x, c.z - z) < c.W * .5 + 1) { c.damage(g, 16, x, z); g.crime(.25, x, z); }
        const o = g.phys.near?.(x, z), n = g.destroy.hit(x, y, z, 1.1, 1.05, null);
        if (n || g.touchWall(x, y, z)) { g.sound.hit(this, .8, 'wall'); g.fx.dust(x, y, z, .8, 6); g.shake(.12, this); }
        for (const q of g.world.postsNear(x, z, .5)) if ((A.models[q.m].mass ?? 99) < 200) g.destroy.topple(q, Math.sin(yaw) * 5, Math.cos(yaw) * 5);
        void o;
      });
    } else if (this.ammo[T] <= 0) { g.ui.toast('กระสุนหมด ซื้อเพิ่มได้ที่โกดังหรือร้านสะดวกซื้อ'); this.busy = .5; } else if (T === 'bomb') {
      this.yaw = yaw; this.busy = .95; this.play('Throw', 1.2); this.ammo.bomb--; g.after(.45, () => g.sound.swing(this));
      g.after(.5, () => g.shoot('bomb', this.x + Math.sin(yaw) * .5, this.y + 1.7, this.z + Math.cos(yaw) * .5, dir.x * 13, dir.y * 13 + 4.6, dir.z * 13));
    } else {
      this.yaw = yaw; this.busy = 1.1; this.play('Aim'); this.ammo.launcher--;
      const o = [this.x - Math.cos(yaw) * .25 + Math.sin(yaw) * .7, this.y + 1.5, this.z + Math.sin(yaw) * .25 + Math.cos(yaw) * .7], a = g.cam.aim(), l = Math.hypot(a.x - o[0], a.y - o[1], a.z - o[2]) || 1;
      g.shoot('rocket', ...o, (a.x - o[0]) / l * 46, (a.y - o[1]) / l * 46, (a.z - o[2]) / l * 46);
      g.sound.launch(this);
    }
  }

  tools(world) {
    if (this.car || this.down > 0 || this.swimming || this.sit) return;
    if (this.prop) { const J = A.joints.hand_r; world.batch(this.prop, 0).push(this.held('hand_r', [...LAY, J[0] - .10, J[1] - .035, J[2] + .02, 1])); return; }
    if (this.busy > 0 && ['Hoe', 'Plant', 'Water', 'Reap', 'Wai'].includes(this.clip)) return;
    const T = TOOLS[this.tool].id;
    if (this.gun) { const m = this.gunMat(); if (m) world.hand(T, 0)?.push(m); return; }
    if (T === 'fist' || (T === 'bomb' && this.busy > .2 && this.busy < .55)) return;
    const J = A.joints[T === 'launcher' ? 'spine_05' : 'hand_r'];
    if (T === 'launcher') {
      const aim = this.clip === 'Aim', a = aim ? 0 : -1.1, c = Math.cos(a), s = Math.sin(a);
      world.batch('launcher', 0).push(this.held('spine_05', mul([1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, J[0] - .22, J[1] + (aim ? .17 : .02), J[2] + (aim ? .12 : -.2), 1], [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1])));
    } else world.batch(T, 0).push(this.held('hand_r', [...LAY, J[0] - .10, J[1] - .035, J[2] + .02, 1]));
  }
}
