// Food stalls and restaurants: order, pay, sit down, the cook makes it and brings it to the table, and the player eats it. And every stool, chair, sofa and bench can be sat on,
// every bed and sofa can be lain on.
import { A } from './assets.js';
import { Person, turn } from './actors.js';
import * as M from './map.js';
import { vary } from './people.js';
import { clamp, lerp, mat, wrap } from './util.js';

const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z), KINDS = ['man', 'man_cap', 'woman', 'woman_skirt'], ONE = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
// m = what stands on the table, left = what is left of it, tool = what it is eaten with; food, energy and hp are what it is good for
const NOODLES = { m: 'noodles', left: 'bowl_left', tool: 'chopsticks' }, RICE = { m: 'ricedish', left: 'plate_left', tool: 'spoon' }, ROTI = { m: 'roti', left: 'plate_left', tool: 'rotiroll' };
const DISH = {
  boat: { ...NOODLES, n: 'ก๋วยเตี๋ยวเรือ', c: 50, food: 45, energy: 5, hp: 12 }, big: { ...NOODLES, n: 'ก๋วยเตี๋ยวเรือพิเศษ', c: 70, food: 65, energy: 8, hp: 18 }, boatTea: { ...NOODLES, n: 'ก๋วยเตี๋ยวเรือกับชาเย็น', c: 75, food: 50, energy: 30, hp: 14, tea: true },
  rice: { ...RICE, n: 'ข้าวกะเพราไข่ดาว', c: 60, food: 60, energy: 8, hp: 14 }, riceTea: { ...RICE, n: 'ข้าวกะเพราไข่ดาวกับชาเย็น', c: 85, food: 65, energy: 33, hp: 16, tea: true },
  roti: { ...ROTI, n: 'โรตีสายไหม', c: 35, food: 28, energy: 10, hp: 12 }, rotiTea: { ...ROTI, n: 'โรตีสายไหมกับชาเย็น', c: 60, food: 33, energy: 35, hp: 14, tea: true },
};
const KIND = { noodle: { n: 'ร้านก๋วยเตี๋ยวเรือ', L: ['boat', 'big', 'boatTea', 'rice', 'riceTea'] }, roti: { n: 'ร้านโรตีสายไหม', L: ['roti', 'rotiTea'] }, cafe: { n: 'ร้านกาแฟโบราณ', L: ['rotiTea', 'roti', 'rice', 'riceTea'] }, wok: { n: 'ร้านอาหารตามสั่ง', L: ['rice', 'riceTea', 'boat', 'big', 'boatTea'] } };
// ground floors with a kitchen: [middle of the unit, kind], see shophouse() and shop_room() in tools/
const UNITS = { shop3: [[-6, 'noodle'], [2, 'roti']], shopwood: [[-6, 'noodle'], [2, 'roti'], [6, 'cafe']], shop4: [[2, 'cafe']] };
// houses with an eatery on the ground floor; where its tables and its stove are is in A.seats, see tools/seats.py
const HOUSES = { h31: 'noodle', h35: 'wok', h37: 'cafe', h39: 'wok' }, CELL = .15;
// h = height of the seat; at = places on it [right, forward]; back = it has a front
const SEAT = { redstool: { h: .449 }, woodstool: { h: .452 }, stump: { h: .45 }, bench: { h: .45, back: true, at: [[-.45, .04], [.45, .04]] }, rattanchair: { h: .43, back: true, at: [[0, .05]] }, campchair: { h: .42, back: true, at: [[0, .03]] } };
// the same for furniture that is part of a building (A.seats): f = how far in front of the middle people sit
const KITCHEN = ['dining', 'stove'], FIX = { chair: { f: .03 }, pew: { f: .05 }, sofa: { f: .0 }, lounge: { f: .0 } };
const SAT = .45, BITES = 4, BITE = 2.4, TABLE = .74;
const world = (o, x, z) => { const c = Math.cos(o.yaw), s = Math.sin(o.yaw); return { x: o.x + x * c + z * s, z: o.z - x * s + z * c }; };
const joint = (p, b, x = 0, y = 0, z = 0) => { const J = A.joints[b], q = [...ONE]; q[12] = J[0] + x; q[13] = J[1] + y; q[14] = J[2] + z; const m = p.held(b, q); return [m[12], m[13], m[14]]; };
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
/** Something long with its tip at a, pointing to b. */
function along(a, b) {
  let d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]]; const l = Math.hypot(...d) || 1; d = d.map((v) => v / l);
  const k = Math.hypot(d[0], d[2]) || 1e-6, x = [d[2] / k, 0, -d[0] / k], z = [x[1] * d[2] - x[2] * d[1], x[2] * d[0] - x[0] * d[2], x[0] * d[1] - x[1] * d[0]];
  return [...x, 0, ...d, 0, ...z, 0, ...a, 1];
}

export const HEAL = { lie: 8, sofa: 5, seat: 3, wait: 5 };                 // health a second, and how long after a wound it starts

export class Eat {
  constructor(g) {
    this.g = g; this.meal = null; this.t = 0; this.menus = KIND; this.guests = [];
    this.places = M.stalls.map((o, i) => ({ o, i, stall: true, kind: o.m === 'cart0' ? 'noodle' : 'roti' }));
    for (const o of M.items) {
      for (const [u, kind] of UNITS[o.m] ?? []) this.places.push({ o, u, kind });
      if (HOUSES[o.m]) this.places.push({ o, house: true, kind: HOUSES[o.m] });
    }
  }

  /** Where everything of a place is; made when somebody comes near. */
  plan(P) {
    if (P.seats) return P;
    const o = P.o, seat = (x, z, yaw, bx, bz, path, alive) => ({ ...world(o, x, z), y: P.y, h: SEAT.redstool.h, yaw: o.yaw + yaw, bowl: { ...world(o, bx, bz), y: P.y + TABLE }, path: path.map(([a, b]) => world(o, a, b)), alive, place: P });
    if (P.stall) {
      P.y = o.y; P.cook = { ...world(o, 0, -1), yaw: o.yaw }; P.seats = [];
      if (o.set) {
        const k = o.set.side, T = o.set.table, [a, b, c] = o.set.stools, ok = (s) => () => !s.gone && !T.gone, out = [[k * .7, -1.05], [k * 1.42, -.95]];
        P.seats.push(seat(k * 1.95, .93, Math.PI, k * 1.95, .47, [...out, [k * 1.42, .72]], ok(a)), seat(k * 2.6, .93, Math.PI, k * 2.6, .47, [...out, [k * 1.42, 1.5], [k * 3.2, 1.5], [k * 3.15, .8]], ok(b)), seat(k * 2.25, -.43, 0, k * 2.25, .02, [...out, [k * 1.6, -.42]], ok(c)));
      }
    } else if (P.house) this.room(P, seat);
    else {
      P.y = o.y + .16; P.cook = { ...world(o, P.u + .22, .9), yaw: o.yaw + Math.PI / 2 }; P.seats = [];
      const S = A.models[o.m].slots, x = P.u - 1.05;
      for (const z of [3.8, 1.9]) for (const k of [1, -1]) {
        const i = S.findIndex((q) => q[0] === 'redstool' && Math.hypot(q[1] - x, q[3] - z - k * .6) < .12); if (i < 0) continue;
        P.seats.push(seat(x, z + k * .6, k > 0 ? Math.PI : 0, x + .06, z + k * .17, [[P.u - .2, z + k * .5]], () => this.g.phys.damaged.get(o)?.props[i] !== 0));
      }
    }
    return P;
  }

  /** An eatery in a house: the ways of the cook are searched on a grid over the room, round the furniture. */
  room(P, seat) {
    const o = P.o, L = A.seats[o.m], [, x, y, z, yaw] = L.find((q) => q[0] === 'stove'), T = L.filter((q) => q[0] === 'dining'), all = [[0, x, y, z], ...T];
    P.y = o.y + y; const cx = x + Math.sin(yaw) * .78, cz = z + Math.cos(yaw) * .78; P.cook = { ...world(o, cx, cz), yaw: o.yaw + yaw + Math.PI }; P.seats = [];
    const x0 = Math.min(...all.map((q) => q[1])) - 1.7, z0 = Math.min(...all.map((q) => q[3])) - 1.7, nx = Math.ceil((Math.max(...all.map((q) => q[1])) + 1.7 - x0) / CELL), nz = Math.ceil((Math.max(...all.map((q) => q[3])) + 1.7 - z0) / CELL);
    const W = new Uint8Array(nx * nz), far = new Float32Array(nx * nz).fill(1e9), from = new Int32Array(nx * nz).fill(-1), at = (i) => [x0 + (i % nx + .5) * CELL, z0 + (Math.floor(i / nx) + .5) * CELL], cell = (a, b) => { const i = Math.floor((a - x0) / CELL), j = Math.floor((b - z0) / CELL); return i < 0 || j < 0 || i >= nx || j >= nz ? -1 : j * nx + i; };
    for (const b of A.models[o.m].col) if (b[1] < y + 1.7 && b[4] > y + .3) for (let j = Math.max(0, Math.ceil((b[2] - .24 - z0) / CELL - .5)); j < nz && z0 + (j + .5) * CELL < b[5] + .24; j++) for (let i = Math.max(0, Math.ceil((b[0] - .24 - x0) / CELL - .5)); i < nx && x0 + (i + .5) * CELL < b[3] + .24; i++) W[j * nx + i] = 1;
    for (const q of T) for (const k of [-1, 1]) { const c = cell(q[1] + Math.cos(q[4]) * k * .64, q[3] - Math.sin(q[4]) * k * .64); for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) if (c >= 0) W[c + j * nx + i] = 1; }            // who sits there is in the way
    const s = cell(cx, cz), Q = [s]; W[s] = 0; far[s] = 0;
    while (Q.length) { let n = 0; for (let i = 1; i < Q.length; i++) if (far[Q[i]] < far[Q[n]]) n = i; const c = Q.splice(n, 1)[0], i = c % nx, j = Math.floor(c / nx); for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { const u = i + a, v = j + b, k = v * nx + u; if (u < 0 || v < 0 || u >= nx || v >= nz || W[k] || (a && b && (W[c + a] || W[c + b * nx]))) continue; const d = far[c] + Math.hypot(a, b) * CELL; if (d < far[k] - 1e-4) { if (far[k] > 1e8) Q.push(k); far[k] = d; from[k] = c; } } }
    const open = ([a, b], [c, d]) => { const n = Math.ceil(Math.hypot(c - a, d - b) / .05); for (let i = 1; i < n; i++) if (W[cell(a + (c - a) * i / n, b + (d - b) * i / n)]) return false; return true; };
    for (const [, tx, , tz, r] of T) for (const k of [-1, 1]) {
      const X = (a, b) => [tx + a * Math.cos(r) + b * Math.sin(r), tz - a * Math.sin(r) + b * Math.cos(r)], [sx, sz] = X(k * .64, 0), [bx, bz] = X(k * .24, .02), i = (A.models[o.m].slots ?? []).findIndex((q) => q[0] === 'redstool' && Math.hypot(q[1] - sx, q[3] - sz) < .12);
      let to = -1, m = 1.02; for (let c = 0; c < far.length; c++) if (far[c] < 1e8) { const [a, b] = at(c), d = Math.hypot(a - bx, b - bz); if (d > .55 && d < m) { m = d; to = c; } }
      if (i < 0 || to < 0) continue;
      const way = []; for (let c = to; c >= 0; c = from[c]) way.unshift(at(c)); const path = []; for (let n = 0; n < way.length - 1;) { let e = way.length - 1; while (e > n + 1 && !open(way[n], way[e])) e--; path.push(way[n = e]); }
      P.seats.push(seat(sx, sz, r - k * Math.PI / 2, bx, bz, path, () => this.g.phys.damaged.get(o)?.props[i] !== 0));
    }
    P.inside = (a, b) => { const c = cell(a, b); return c >= 0 && (far[c] < 6 || (W[c] && [1, -1, nx, -nx, 2, -2, 2 * nx, -2 * nx].some((d) => far[c + d] < 6))); };
  }

  /** The cook of a place, if one is at work. */
  man(P) { const v = P.stall ? this.g.crowd.vendors.get(P.i) : P.man; return v && !v.dead && (v.state === 'work' || v.state === 'serve') ? v : null; }

  whole(P) { return !P.o.gone && (P.stall || (this.g.phys.damaged.get(P.o)?.frac ?? 1) > .75); }

  /** The food place the player stands in. */
  here(p) {
    for (const P of this.near ?? []) {
      if (!this.whole(P) || Math.abs(p.y - P.o.y) > 1.2) continue;
      if (P.stall) { if (dist(P.o, p) < 3.5) return P; continue; }
      const c = Math.cos(P.o.yaw), s = Math.sin(P.o.yaw), dx = p.x - P.o.x, dz = p.z - P.o.z, u = dx * c - dz * s, v = dx * s + dz * c;
      if (P.house) { if (this.plan(P).inside(u, v)) return P; continue; }
      if (Math.abs(u - P.u) < 1.9 && v > -.6 && v < 7.4) return P;
    }
    return null;
  }

  taken(s) { return this.guests.some((q) => q.state === 'rest' && dist(q.seat, s) < .35 && Math.abs(q.seat.y - s.y) < .6) || this.friend(s); }

  /** Does a friend from the room sit there? */
  friend(s) { const L = this.g.online.others; if (L) for (const o of L.values()) if (o.man && o.in && dist(o.man, s) < .35 && Math.abs(o.man.y - s.y) < 1) return true; return false; }

  free(P) { const p = this.g.player; return this.plan(P).seats.filter((s) => s.alive() && !this.taken(s)).sort((a, b) => dist(a, p) - dist(b, p))[0]; }

  /** A stool, chair or bench within reach. */
  chair(p) {
    const g = this.g, o = p.y > -1 ? g.phys.indoors(p.x, p.y + 1, p.z) : null, L = []; let b = null, m = 1.05;
    for (const q of g.world.postsNear(p.x, p.z, 1.3)) if (SEAT[q.m]) L.push([q, () => !q.gone]);
    if (o && A.models[o.m].slots) { const S = g.world.stood(o); for (let i = 0; i < S.length; i++) if (SEAT[S[i].m] && g.phys.damaged.get(o)?.props[i] !== 0) L.push([S[i], () => g.phys.damaged.get(o)?.props[i] !== 0]); }
    for (const [q, alive] of L) {
      const T = SEAT[q.m], k = q.s ?? 1; if (Math.abs(q.y - p.y) > .6) continue;
      for (const [a, f] of T.at ?? [[0, 0]]) {
        const w = world(q, a * k, f * k), s = { ...w, y: q.y, h: T.h * k, yaw: T.back ? q.yaw : Math.atan2(p.x - w.x, p.z - w.z), alive }, d = dist(s, p);
        if (d < m && !this.taken(s) && g.coins.reach(p, { ...w, y: q.y + .3 }, 1.2)) { m = d; b = s; }
      }
    }
    // chairs, sofas and beds that belong to the building
    if (p.y > -1) for (const h of g.world.close(p.x, p.z)) if (A.seats[h.m] && !h.gone && !g.phys.damaged.has(h)) for (const s of this.fixed(h)) {
      if (Math.abs(s.y - p.y) > .6) continue;
      const c = Math.cos(s.by), n = Math.sin(s.by), dx = p.x - s.bx, dz = p.z - s.bz, u = Math.abs(dx * c - dz * n), v = Math.abs(dx * n + dz * c);
      const d = Math.hypot(Math.max(0, u - s.w / 2), Math.max(0, v - (s.lie ? 1 : s.bed ? .4 : .22))) + .3 + dist(s, p) * .05;            // the edge counts: a bed is big
      if (d < m && !this.taken(s) && g.coins.reach(p, { x: s.x, z: s.z, y: s.y + s.h + .15 }, 2)) { m = d; b = s; }
    }
    // at the table of a stall people face the food
    if (b) for (const P of this.near ?? []) for (const s of this.plan(P).seats) if (dist(s, b) < .2 && Math.abs(s.y - b.y) < .4) return s;
    return b;
  }

  /** Places on the furniture that is part of a building. */
  fixed(o) {
    if (o.fix?.m === o.m) return o.fix.L;
    const L = [], alive = () => !o.gone && !this.g.phys.damaged.has(o);
    for (const [k, x, y, z, yaw, w, h] of A.seats[o.m] ?? []) {
      if (KITCHEN.includes(k)) continue;
      const at = world(o, x, z), q = { ...at, yaw: o.yaw + yaw }, base = { y: o.y + y, h, yaw: q.yaw, alive, bx: at.x, bz: at.z, by: q.yaw, w };
      if (k === 'bed') for (const a of w > 1.2 ? [-w / 4, w / 4] : [0]) L.push({ ...base, ...world(q, a, .02), lie: 'Rest' });
      else {
        // on a sofa for two or more there is room to lie, the head on one arm
        const n = k === 'chair' ? 1 : Math.max(1, Math.floor((w - .3) / .62)), bed = (k === 'sofa' || k === 'lounge') && w > 1.55 ? { ...base, ...world(q, w / 2 - .8, .0), yaw: q.yaw - Math.PI / 2, lie: 'Lounge' } : null;
        for (let i = 0; i < n; i++) L.push({ ...base, ...world(q, (i - (n - 1) / 2) * .62, FIX[k].f), bed });
      }
    }
    o.fix = { m: o.m, L }; return L;
  }

  action() {
    const g = this.g, p = g.player;
    if (p.car || p.down > 0) return null;
    if (p.sit) {
      const P = p.sit.place;
      if (!this.meal && P && this.whole(P) && this.man(P)) return { label: 'สั่งอาหาร', run: () => this.menu(P) };
      if (!this.meal && p.sit.bed && !p.sit.lie && !this.taken(p.sit.bed)) return { label: 'นอนบนโซฟา', run: () => this.lie(p.sit.bed) };
      const m = this.meal, st = m?.state;
      if (st === 'ready') return { label: `กิน${m.d.n}`, run: () => this.start() };
      if (st === 'cook' || st === 'bring' || st === 'eat') return { label: { cook: 'รออาหาร', bring: 'อาหารกำลังมา', eat: 'กำลังกิน' }[st], run: () => this.g.ui.toast('เดินหรือกระโดดเพื่อลุกขึ้น') };       // pressing again must not throw the food away
      return { label: 'ลุกขึ้น', run: () => this.rise() };
    }
    if (this.meal) return null;
    const P = this.here(p);
    if (P && this.man(P)) return { label: `สั่งอาหาร · ${KIND[P.kind].n}`, run: () => this.menu(P) };
    return null;
  }

  /** Only when there is nothing more important to do here. */
  rest() { const p = this.g.player; if (p.car || p.down > 0 || p.sit || p.swimming || p.air) return null; const s = this.chair(p); return s && { label: s.lie ? 'นอนบนเตียง' : 'นั่ง', run: () => this.sit(s) }; }

  menu(P) {
    const g = this.g, p = g.player, K = KIND[P.kind], s = p.sit ?? this.free(P);
    g.ui.list(() => ({ h: K.n, sub: s ? 'จ่ายแล้วนั่งรอที่โต๊ะ คนขายจะยกมาเสิร์ฟ' : 'ไม่มีที่นั่งว่าง จ่ายแล้วยืนกินหน้าร้านได้', rows: K.L.map((k) => { const d = DISH[k]; return { t: `${d.n} <b>฿${d.c}</b>`, d: `อิ่ม +${d.food} · แรง +${d.energy} · เลือด +${d.hp}`, b: [['สั่ง', () => { if (this.order(P, k)) g.ui.close(); }, p.money < d.c]] }; }) }));
  }

  order(P, k) {
    const g = this.g, p = g.player, d = DISH[k], man = this.man(P);
    if (this.meal || !man || man.state === 'serve') { g.ui.toast('คนขายยังไม่ว่าง รอสักครู่'); return false; }
    if (!g.jobs.pay(d.c)) return false;
    this.plan(P);
    let s = p.sit?.place === P ? p.sit : null;
    if (!s) { const f = this.free(P); if (f) { this.sit(f); s = p.sit; } }
    this.meal = { P, k, d, man, s, state: 'cook', t: 0, n: 0 };
    Object.assign(man, { state: 'serve', work: { step: 'cook', t: 0, m: this.meal } });
    g.ui.toast(s ? `จ่าย ฿${d.c} แล้ว นั่งรอ${d.n}` : `จ่าย ฿${d.c} แล้ว ยืนรอรับ${d.n}หน้าร้าน`);
    return true;
  }

  sit(s) {
    const g = this.g, p = g.player;
    p.duck(false); g.input.setAuto?.(false);
    p.sit = { ...s, from: { x: p.x, y: p.y, z: p.z, yaw: p.yaw }, in: 0 }; p.speed = 0; p.busy = .2; p.reloadT = 0; p.prop = null; this.moved = 0;
  }

  /** From sitting on a sofa to lying on it. */
  lie(b) { const p = this.g.player, f = p.sit.from; p.sit = { ...b, from: { x: p.x, y: p.y, z: p.z, yaw: p.yaw }, up0: f, in: 0 }; this.moved = 0; }

  /** Get up: beside the chair, where there is room. */
  rise() {
    const g = this.g, p = g.player, s = p.sit, m = this.meal;
    if (!s) return;
    p.sit = null; p.busy = 0;
    if (m) { if (m.state === 'cook' || m.state === 'bring' || m.state === 'ready') this.refund('ยกเลิกแล้ว ได้เงินคืน'); else { if (m.state === 'eat') g.ui.toast('ลุกก่อนกินหมด'); this.meal = null; } }
    if (s.up || dist(p, s) > 1) return;
    if (s.lie) { Object.assign(p, s.up0 ?? s.from); return; }                       // where the player came from there is room
    const fits = (q) => { const w = { ...q }; g.phys.walls(w, .34, s.y + .5, s.y + 1.7); if (dist(w, q) > .04 || Math.abs(g.phys.floor(q.x, q.z, s.y + .1, .5) - s.y) > .35) return false; for (const o of g.world.postsNear(q.x, q.z, .26)) { void o; return false; } return true; };
    for (const r of [.6, .8]) for (const a of s.place ? [Math.PI, 2.2, -2.2, 1.57, -1.57] : [0, .7, -.7, 1.57, -1.57, Math.PI]) { const q = { x: s.x + Math.sin(s.yaw + a) * r, z: s.z + Math.cos(s.yaw + a) * r }; if (fits(q)) { p.x = q.x; p.z = q.z; p.y = s.y; return; } }
    Object.assign(p, { x: s.from.x, y: s.from.y, z: s.from.z });
  }

  refund(why) { const m = this.meal; if (!m) return; this.g.player.money += m.d.c; this.g.sound.coin(); this.g.ui.toast(why); this.meal = null; }

  /** Rest heals: most in bed, less on a sofa, least on a chair or bench. Not in the middle of a fight, and standing at a stall is no rest. */
  heal(dt, s) {
    const p = this.g.player;
    p.healing = !s.up && s.in >= 1 && p.hp < 100 && !(p.hurtT > 0);
    if (!p.healing) return;
    if (!s.told) { s.told = true; this.g.ui.toast(s.lie ? 'นอนพัก เลือดฟื้นเร็ว' : 'นั่งพัก เลือดค่อย ๆ ฟื้น'); }
    p.hp = Math.min(100, p.hp + dt * (s.lie ? HEAL.lie : s.bed ? HEAL.sofa : HEAL.seat));
    if (p.hp >= 100) { p.healing = false; this.g.ui.toast('เลือดเต็มแล้ว'); this.g.sound.good(); }
  }

  /** Called by the player in place of walking. -> still sitting */
  hold(dt, I) {
    const g = this.g, p = g.player, s = p.sit, T = p.tall;
    if (p.car || p.down > 0 || p.hp <= 0 || (s.in >= 1 && dist(p, s) > 1)) { p.sit = null; if (this.meal) { if (this.meal.state === 'eat' || this.meal.state === 'done') this.meal = null; else this.refund('ไม่ได้กิน ได้เงินคืน'); } return false; }
    if (s.alive && !s.alive()) { g.ui.toast('ที่นั่งพังแล้ว'); this.rise(); return false; }
    p.busy = .2; p.speed = 0; p.air = false; p.vy = 0;
    const eating = this.meal?.state === 'eat';
    if (s.in < 1) {
      s.in = Math.min(1, s.in + dt / (s.lie ? .9 : .55)); const u = s.in * s.in * (3 - 2 * s.in);
      p.x = lerp(s.from.x, s.x, u); p.z = lerp(s.from.z, s.z, u); p.yaw = s.from.yaw + wrap(s.yaw - s.from.yaw) * u; p.y = lerp(s.from.y, this.seatY(s, T), u);
    } else { p.x = s.x; p.z = s.z; p.yaw = s.yaw; p.y = this.seatY(s, T); }
    p.play(s.up && this.meal?.state === 'ready' ? 'Hold' : s.lie ? (s.in < .4 && !s.up0 ? 'Sit' : s.lie) : s.up ? 'EatUp' : eating ? 'Eat' : 'Sit');
    p.energy = Math.min(100, p.energy + dt * (s.lie ? 2 : .5)); this.heal(dt, s); p.stamina = clamp(p.stamina + 12 * dt, 0, 100);
    // moving gets up, but not by accident from a meal that has been paid for
    this.moved = Math.hypot(I.x, I.z) > .35 ? this.moved + dt : 0;
    const busy = this.meal && this.meal.state !== 'done';
    if (s.in >= 1 && ((I.jump && !this.held) || this.moved > (busy ? 1.2 : .15))) this.rise();
    this.held = !!I.jump;
    return !!p.sit;
  }

  seatY(s, T) { return s.lie ? s.y + s.h : s.up ? s.y : s.y + s.h - SAT * T; }

  update(dt) {
    const g = this.g, p = g.player;
    if ((this.t -= dt) <= 0) {
      this.t = .5;
      this.near = this.places.filter((P) => !P.o.gone && (!P.house || A.seats[P.o.m]?.some((q) => q[0] === 'dining')) && Math.abs(P.o.x - p.x) < 62 && Math.abs(P.o.z - p.z) < 62);
      for (const P of this.near) if (!P.stall) {
        this.plan(P);
        const on = this.whole(P) && dist(P.cook, p) < 42;
        if (on && !P.man) { const q = P.man = vary(new Person('vendor', P.cook.x, P.cook.z, P.cook.yaw)); Object.assign(q, { y: P.y, state: 'work', keep: true, shopkeeper: true }); g.crowd.peds.push(q); }
        else if (P.man && !on && P.man.keep) { P.man.keep = false; g.crowd.scare(P.man, p.x, p.z); }
      }
      for (const P of this.places) if (P.man && dist(P.cook, p) > (P.man.state === 'work' || P.man.state === 'serve' ? 70 : 25)) { const m = P.man; g.crowd.peds = g.crowd.peds.filter((q) => q !== m); P.man = null; }
    }
    this.friends();
    for (const P of this.near ?? []) { const q = P.stall ? g.crowd.vendors.get(P.i) : P.man; if (q?.state === 'serve') this.serve(P, q, dt); }
    if (this.t === .5) this.visit();
    const m = this.meal; if (!m) return;
    if (m.state === 'cook' || m.state === 'bring') {
      if (m.man.state !== 'serve' || m.man.dead) { this.refund('คนขายหนีไปแล้ว ได้เงินคืน'); return; }
      if (!m.s && dist(p, m.P.cook) > 9) { this.refund('เดินออกจากร้าน ได้เงินคืน'); return; }
    } else if (m.state === 'eat') {
      m.t += dt;
      const n = Math.min(BITES, Math.floor((m.t + BITE * .55) / BITE));
      while (m.n < n) { m.n++; const d = m.d, a = 1 / BITES; p.food = Math.min(100, p.food + d.food * a); p.energy = Math.min(100, p.energy + d.energy * a); p.hp = Math.min(100, p.hp + d.hp * a); if (m.n % 2) g.sound.eat(); }
      if (m.t >= BITES * BITE) { m.state = 'done'; m.t = 0; g.sound.good(); g.ui.toast(`${m.d.n}หมดแล้ว อิ่มขึ้น ${m.d.food}`); if (p.sit?.up) this.rise(); if (!m.s) this.meal = null; }
    } else if (m.state === 'done' && ((m.t += dt) > 25 || !p.sit)) this.meal = null;
  }

  /** What is told to the friends in the room: the dish and how far it is. */
  get told() { const m = this.meal; return m ? `${m.k}:${m.state[0]}` : ''; }

  /** The meals of the friends: the cook here makes and brings them too. o.dish = { who, k, d, st: as told (c, b, r, e, d), s: seat, man: cook here, state } */
  friends() {
    const g = this.g, p = g.player;
    if (!g.net) return;
    for (const o of g.online.others.values()) {
      const q = o.man, [k, st] = (o.e ?? '').split(':'), on = o.in && o.x !== undefined && !o.car && Object.hasOwn(DISH, k) && dist(q, p) < 60;
      if (!on) { o.dish = null; continue; }
      let f = o.dish; if (!f || f.k !== k || (st === 'c' && f.st !== 'c')) f = o.dish = { who: o, k, d: DISH[k], s: null, man: null, state: 'wait' };
      f.st = st;
      if (!f.s) for (const P of this.near ?? []) { const s = this.plan(P).seats.find((v) => dist(v, q) < .35 && Math.abs(v.y - q.y) < 1); if (s) { f.s = s; break; } }
      if (f.man || (st !== 'c' && st !== 'b')) continue;
      const P = f.s?.place ?? (q.clip !== 'Sit' && this.here(q)), man = P && this.man(P);
      if (man?.state === 'work') { f.man = man; f.state = 'cook'; Object.assign(man, { state: 'serve', work: { step: 'cook', t: 0, m: f } }); }
    }
  }

  /** Other people sit too: guests of the food places, and some of the benches in the street. */
  visit() {
    const g = this.g, p = g.player, C = g.crowd, most = Math.min(5, Math.floor(C.maxPeds / 7));
    this.guests = this.guests.filter((q) => {
      if (q.state === 'rest' && !q.dead && dist(q, p) < 62 && q.seat.alive() && !this.friend(q.seat) && C.peds.includes(q)) return true;
      q.keep = false; if (q.state === 'rest' && !q.dead) { if (dist(q, p) < 62) C.scare(q, p.x, p.z); else C.peds = C.peds.filter((o) => o !== q); } return false;
    });
    if (this.guests.length >= most) return;
    const add = (s, pose) => {
      if (this.guests.length >= most || dist(s, p) < 14 || dist(s, p) > 48 || !s.alive() || this.taken(s)) return;
      const q = vary(new Person(KINDS[Math.floor(Math.random() * KINDS.length)], s.x, s.z, s.yaw)); Object.assign(q, { state: 'rest', seat: s, pose, y: this.seatY(s, q.tall), t: Math.random() * 3 }); C.peds.push(q); this.guests.push(q);
    };
    for (const P of this.near) if (this.whole(P) && this.man(P)) { const L = this.plan(P).seats; if (L.length > 1 && (P.o.x * 7 | 0) % 3) add(L[L.length - 1], 'Eat'); }
    for (const o of g.world.postsNear(p.x, p.z, 48)) if (o.m === 'bench' && ((o.x * 13 + o.z * 7) | 0) % 2) { const [a, f] = SEAT.bench.at[(o.x | 0) & 1]; add({ ...world(o, a, f), y: o.y, h: SEAT.bench.h, yaw: o.yaw, alive: () => !o.gone }, 'Sit'); }
  }

  /** The cook: makes it, carries it to the table, puts it down, goes back. */
  serve(P, q, dt) {
    const g = this.g, w = q.work ??= { step: 'back', t: 0, i: 0 }, m = w.m && (w.m === this.meal || w.m.who?.dish === w.m) ? w.m : null, eater = m?.who?.man ?? g.player, C = P.cook;
    w.t += dt;
    const go = (to, clip, v) => { const dx = to.x - q.x, dz = to.z - q.z, d = Math.hypot(dx, dz), k = Math.min(d, v * dt); if (d < .03) return true; q.x += dx / d * k; q.z += dz / d * k; q.yaw = turn(q.yaw, Math.atan2(dx, dz), 9 * dt); q.play(clip, v / 1.35); return d - k < .03; };
    if (w.step === 'cook') {
      if (!m) { w.step = 'back'; w.i = -1; return; }
      q.yaw = turn(q.yaw, C.yaw, 8 * dt); q.play('Cook');
      if (w.t > 3.6) { m.state = 'bring'; w.step = 'bring'; w.i = 0; w.t = 0; if (!m.s) w.step = 'hand'; }
    } else if (w.step === 'bring' || w.step === 'hand') {
      w.has = !!m;
      if (!m) { w.step = 'back'; w.i--; return; }
      const L = w.path = m.s?.path ?? [];
      if (w.step === 'bring' && w.i < L.length) { if (go(L[w.i], 'Carry', 1.3)) w.i++; return; }
      const at = m.s ? m.s.bowl : eater, a = Math.atan2(at.x - q.x, at.z - q.z);
      q.yaw = turn(q.yaw, a, 9 * dt);
      if (q.clip !== 'Hold') { q.play('Hold'); w.t = 0; }
      if (w.t > .3 && Math.abs(wrap(a - q.yaw)) < .15 && (m.s || dist(eater, q) < 3.8)) { w.step = 'put'; w.t = 0; q.play('Serve'); }
    } else if (w.step === 'put') {
      if (w.t > .58 && w.has) { w.has = false; if (m) this.served(m); }
      if (q.done()) { w.step = 'back'; w.i = w.path.length - 2; }
    } else {
      w.has = false; w.path ??= [];
      if (w.i >= 0 && w.path[w.i]) { if (go(w.path[w.i], 'Walk', 1.35)) w.i--; return; }
      if (!go(C, 'Walk', 1.35)) return;
      q.yaw = turn(q.yaw, C.yaw, 7 * dt); q.play('Idle');
      if (Math.abs(wrap(C.yaw - q.yaw)) < .05) { q.state = 'work'; q.work = null; }
    }
  }

  /** The food stands there: the player says when to eat. */
  start() { const m = this.meal; if (m?.state !== 'ready') return; m.state = 'eat'; m.t = -.35; m.n = 0; this.moved = 0; }

  served(m) {
    const g = this.g, p = g.player;
    if (m.who) { m.state = 'ready'; return; }
    m.state = 'ready'; m.t = 0; g.sound.tap(); g.ui.toast(`${m.d.n}มาแล้ว กด ${g.input.touch ? '"ทำ"' : 'E'} เพื่อกิน`);
    if (m.s) return;
    p.duck(false); p.sit = { x: p.x, y: p.y, z: p.z, yaw: Math.atan2(m.man.x - p.x, m.man.z - p.z), from: { x: p.x, y: p.y, z: p.z, yaw: p.yaw }, in: 1, up: true, h: 0 }; this.moved = 0;
  }

  // ---------------------------------------------------------------- pictures
  draw(w) {
    const g = this.g, m = this.meal, p = g.player, put = (k, x, y, z, yaw = 0) => w.batch(k, 0).push(mat(x, y, z, yaw));
    for (const P of this.near ?? []) { const q = P.stall ? g.crowd.vendors.get(P.i) : P.man; if (q?.state === 'serve' && q.work?.has && q.work.m) { const a = mix(joint(q, 'hand_l', .08), joint(q, 'hand_r', -.08), .5); put(q.work.m.d.m, a[0], a[1] - .015, a[2], q.yaw); } }
    if (m && m.state === 'ready' && p.sit?.up && p.clip === 'Hold') { const a = mix(joint(p, 'hand_l', .08), joint(p, 'hand_r', -.08), .5); put(m.d.m, a[0], a[1] - .015, a[2], p.yaw); }
    if (m && (m.state === 'eat' || m.state === 'done' || m.state === 'ready')) {
      if (m.s) this.laid(w, m.s, m.d, m.state);
      if (m.state === 'eat' && p.sit && (p.clip === 'Eat' || p.clip === 'EatUp')) this.tools(w, p, m.d, m.s?.bowl);
    }
    for (const q of this.guests) if (q.state === 'rest' && q.pose === 'Eat' && q.seat.bowl && dist(q, p) < 30) { const b = q.seat.bowl, K = KIND[q.seat.place.kind], d = DISH[K.L[0]]; put(d.m, b.x, b.y, b.z, q.seat.yaw); this.tools(w, q, d, b); }
    if (g.net) for (const o of g.online.others.values()) if (o.man && o.in && !o.car && dist(o.man, p) < 40) {
      const q = o.man, f = o.dish, bites = q.clip === 'Eat' || q.clip === 'EatUp';
      if (f) {
        const here = f.state === 'ready' || ('red'.includes(f.st) && !(f.man?.work?.m === f && f.man.work.has));
        if (!here) continue;
        if (f.s) this.laid(w, f.s, f.d, f.st === 'd' ? 'done' : bites ? 'eat' : 'ready');
        else if (q.clip === 'Hold') { const a = mix(joint(q, 'hand_l', .08), joint(q, 'hand_r', -.08), .5); put(f.d.m, a[0], a[1] - .015, a[2], q.yaw); }
        if (bites && (f.s || q.clip === 'EatUp')) this.tools(w, q, f.d, f.s?.bowl);
      } else if (bites) {                                            // an older version of the game does not tell the dish: noodles
        const b = { x: q.x + Math.sin(q.yaw) * .45, z: q.z + Math.cos(q.yaw) * .45, y: q.y + TABLE - SAT + SAT * q.tall };
        if (q.clip === 'Eat') put('noodles', b.x, b.y, b.z, q.yaw);
        this.tools(w, q, DISH.boat, b);
      }
    }
  }

  /** The food on the table before somebody. */
  laid(w, seat, d, state) {
    const b = seat.bowl, c = Math.cos(seat.yaw), s = Math.sin(seat.yaw), put = (k, x, y, z, yaw) => w.batch(k, 0).push(mat(x, y, z, yaw));
    put(state === 'done' ? d.left : d.m, b.x, b.y, b.z, seat.yaw);
    if (d.tea) put('icetea', b.x - c * .19 + s * .02, b.y, b.z + s * .19 + c * .02, seat.yaw + 2);
    if (state !== 'eat' && d.tool !== 'rotiroll') w.batch(d.tool, 0).push(d.tool === 'spoon' ? mat(b.x - c * .03, b.y + .024, b.z + s * .03, seat.yaw - 2.2) : along([b.x + c * .1 + s * .03, b.y + .073, b.z - s * .1 + c * .03], [b.x - c * .14, b.y + .075, b.z + s * .14]));          // across the bowl, never upright in it
  }

  /** Chopsticks, a spoon or a roll between the food and the mouth. */
  tools(w, q, d, bowl) {
    const up = q.clip === 'EatUp', r = joint(q, 'hand_r', -.11, -.015, .015), h = (joint(q, 'hand_r')[1] - q.y) / q.tall, t = clamp((h - (up ? 1.315 : .915)) / (up ? .05 : .09), 0, 1);
    let b = bowl && [bowl.x, bowl.y + .05, bowl.z];
    if (up) { const l = joint(q, 'hand_l', .09, .02, .01); b = [l[0], l[1] + .06, l[2]]; w.batch(d.m, 0).push(mat(l[0], l[1] + .012, l[2], q.yaw)); }
    const mouth = joint(q, 'head', 0, .005, .12), e = mix(b, mouth, t * t * (3 - 2 * t)), rising = t > .08 && t < .9 && (q.t % BITE) < BITE * .45;
    if (d.tool === 'rotiroll') { if (t > .05) w.batch('rotiroll', 0).push(along(mix(e, r, t * .1), r)); return; }
    w.batch(d.tool, 0).push(d.tool === 'spoon' ? mat(e[0], e[1] + .01, e[2], Math.atan2(r[0] - e[0], r[2] - e[2])) : along(e, r));
    if (rising && d.tool === 'chopsticks') w.batch('bite', 0).push(mat(...e, q.yaw));
  }
}
