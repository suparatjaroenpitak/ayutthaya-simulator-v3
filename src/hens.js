// The hens: laying hens and hens for the market, their yard, the woman who keeps them, and their own line of quests beside the story of the farm.
// Models: tools/hens.py. A hen close by is moved part by part (body, neck, head, wings, legs); from some way off she is one piece.
import { A } from './assets.js';
import { turn } from './actors.js';
import * as M from './map.js';
import { clamp, lin, mat, wrap } from './util.js';

const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z), R = (a, b) => a + Math.random() * (b - a), ONE = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
const baht = (n) => `฿${Math.round(n).toLocaleString('th-TH')}`;
/** Hours of the game. lay = from one egg to the next, grow = from chick to market, cost = of a bird, sack = of feed. Everything can be changed here. */
export const HEN = { lay: 5, grow: 30, sack: 90, more: 3500, room: 12, big: 20, nest: 18, tray: 6, days: .9 };
export const BREEDS = [
  { name: 'ไก่บาร์พลีมัทร็อก', d: 'ไก่ไข่ ลายขาวดำ', lay: true, cost: 180, leg: lin(0xe0ab4e) },
  { name: 'ไก่ดำคอทอง', d: 'ไก่เนื้อ ขนดำเหลือบเขียว', cost: 50, leg: lin(0x77706c) },
  { name: 'ไก่บัฟออร์พิงตัน', d: 'ไก่เนื้อ ตัวใหญ่ ขนสีทอง', cost: 45, leg: lin(0xcf9d84) },
  { name: 'ไก่โรดแดง', d: 'ไก่ไข่ ขนแดงหางขาว', lay: true, cost: 160, leg: lin(0xe0ab4e) },
  { name: 'ไก่เล็กฮอร์นขาว', d: 'ไก่ไข่ หงอนใหญ่ ไข่ดก', lay: true, cost: 190, leg: lin(0xdfa83d) },
];
/** goal: e = event, is = state, as in farmdata.js */
export const HENQ = [
  { t: 'คอกไก่ของพ่อ', say: ['คอกไก่ของพ่อเอ็งยังดีอยู่เลย ป้าช่วยดูไว้ให้', 'เอาแม่ไก่ไข่ไปก่อนสามตัว กับอาหารอีกสามถุง', 'เติมอาหารที่รางเหล็ก แล้วเติมน้ำในถัง ไก่อิ่มถึงจะออกไข่นะ'], go: [{ e: 'hfeed', n: 1, t: 'เติมอาหารไก่' }, { e: 'hwater', n: 1, t: 'เติมน้ำให้ไก่' }], pay: 150, give: { birds: [0, 3, 4], feed: 3 } },
  { t: 'ไข่ฟองแรก', say: ['แม่ไก่เข้ารังแล้ว เดี๋ยวก็ได้ไข่', 'เก็บไข่ในรังฟางให้ครบหกฟอง หกฟองได้หนึ่งแผง'], go: [{ e: 'egg', n: 6, t: 'เก็บไข่จากรังฟาง' }], pay: 200, tip: 'นอนที่บ้านเพื่อข้ามเวลาได้ แต่เติมอาหารกับน้ำให้ไก่ก่อน' },
  { t: 'ไข่สดส่งตลาด', say: ['ไข่สด ๆ แบบนี้แม่ค้าน้อยรับหมดแน่', 'ไข่ที่เก็บแล้วป้าเอาไปไว้ในยุ้ง ขนขึ้นรถไปขายที่ตลาดเจ้าพรหมได้เลย'], go: [{ e: 'sell:egg', n: 2, t: 'ขายไข่ไก่ที่ตลาด (แผง)' }], pay: 300 },
  { t: 'ไก่เนื้อรุ่นแรก', say: ['ทีนี้ลองเลี้ยงไก่เนื้อดูบ้าง', 'ลูกไก่ตัวละไม่กี่สิบบาท เลี้ยงวันกว่า ๆ ก็โตพอขาย', 'เลือกพันธุ์กับป้าได้เลย มีไก่ดำคอทองกับไก่สีทอง'], go: [{ e: 'hbuy:meat', n: 4, t: 'ซื้อลูกไก่เนื้อ' }], pay: 200, give: { feed: 2 } },
  { t: 'ขุนให้อ้วน', say: ['ลูกไก่กินเก่ง อย่าให้อาหารกับน้ำหมด', 'โตเต็มที่แล้วจับใส่กรงที่หน้าคอก เอาไปขายทั้งตัวเป็น ๆ ที่ตลาดนะ'], go: [{ e: 'hcatch', n: 4, t: 'จับไก่เนื้อที่โตแล้วใส่กรง' }, { e: 'sell:hen', n: 4, t: 'ขายไก่เนื้อที่ตลาด (ตัว)' }], pay: 700 },
  { t: 'ฟาร์มไก่ห้าสายพันธุ์', say: ['ใคร ๆ ก็ถามถึงคอกไก่ของเอ็งแล้วตอนนี้', 'เลี้ยงให้ครบห้าสายพันธุ์ รวมแล้วสิบตัว คอกเราก็เป็นฟาร์มเต็มตัวแล้ว'], go: [{ is: 'breeds', n: 5, t: 'มีไก่ครบสายพันธุ์' }, { is: 'birds', n: 10, t: 'มีไก่ในคอก (ตัว)' }], pay: 1500, end: ['คอกไก่ของพ่อเอ็งกลับมามีชีวิตอีกครั้งแล้ว', 'ป้าขยายคอกให้เป็นของขวัญ เลี้ยงได้ยี่สิบตัวเลยนะ'] },
];

// ---------------------------------------------------------------- the yard, from the middle of it; the gate is in front (+z)
const W = 7.5, D = 6, FEED = { x: -2.6, z: -1.2 }, WATER = { x: 3.2, z: -.6 }, NESTS = [-5.6, -4.6, -3.6].map((x) => ({ x, z: -4.9 })), ROOST = { x: 3.6, z: -4.2 }, CRATE = { x: 5.4, z: 4.6 }, STOCK = { x: -6.2, z: -3.3 }, GATE = { x: 1.5, z: 6 };
const GEAR = [[FEED, .62], [WATER, .55], ...NESTS.map((q) => [q, .62]), [ROOST, .8], [CRATE, .55], [STOCK, .6]];
const PERCH = [[.395, .225], [.69, .135]].flatMap(([y, z]) => [-.48, -.16, .16, .48].map((x) => ({ x: ROOST.x + x, y: y + .03, z: ROOST.z + z })));        // on the two canes of the roost
const PN = [.290, .085], PH = [.392, .188], PW = [.096, .286, .098], PL = [.043, .150, -.002], HIP = .17;          // joints, see PIVOT in tools/hens.py: up, forward
const at = (k, q) => ({ x: M.steads[k].x + M.pen.x + q.x, z: M.steads[k].z + M.pen.z + q.z });

/** b = a * (translate, then turn about X, then Z), written out: this runs for every part of every hen. */
function joint(a, x, y, z, rx = 0, rz = 0, s = 1) {
  const c = Math.cos(rx), n = Math.sin(rx), d = Math.cos(rz) * s, e = Math.sin(rz) * s, o = new Array(16);
  for (let i = 0; i < 4; i++) {
    const A = a[i], B = a[4 + i], C = a[8 + i], p = B * c + C * n;
    o[i] = A * d + p * e; o[4 + i] = -A * e + p * d; o[8 + i] = (C * c - B * n) * s; o[12 + i] = A * x + B * y + C * z + a[12 + i];
  }
  return o;
}

class Bird {
  constructor(k, x, z, g = 99) { Object.assign(this, { k, g, x, z, y: 0, yaw: R(0, 6.28), v: 0, ph: R(0, 6), st: 'idle', t: R(0, 2), e: R(0, HEN.lay), nod: 0, tip: 0, flap: 0, sit: 0, look: 0, id: Math.random() }); }

  get lay() { return !!BREEDS[this.k].lay; }
  get ripe() { return !this.lay && this.g >= HEN.grow; }
  get small() { return !this.lay && this.g < HEN.grow * .3; }
  get size() { return this.lay ? 1.05 : this.small ? 1.15 + 1.3 * this.g / (HEN.grow * .3) : .58 + .52 * clamp((this.g / HEN.grow - .3) / .7, 0, 1); }

  go(x, z, next, fast) { this.to = { x, z }; this.next = next; this.st = 'walk'; this.fast = fast; this.t = 0; }

  think(F, H) {
    const q = Math.random(), night = H > 18.7 || H < 5.3;
    if (this.up) { this.up = null; this.y = 0; this.flap = .5; }
    if (night) {
      const s = PERCH[F.birds.indexOf(this)];
      if (s && !this.small) this.go(s.x, s.z + .45, 'roost'); else this.go(NESTS[0].x - .2 + R(0, 3), -3.5 + R(0, .8), 'sleep');
    } else if (this.nest) this.go(NESTS[this.nest - 1].x, NESTS[this.nest - 1].z + .62, 'nest');
    else if (F.grain && q < .95) this.go(F.grain.x + R(-.9, .9), F.grain.z + R(-.9, .9), 'peck', dist(this, F.grain) > 1.6);
    else if (q < .18 && F.food > 0) this.go(FEED.x + R(-.17, .17), FEED.z + .50, 'eat');
    else if (q < .32 && F.water > 0 && !this.small) this.go(WATER.x + (q < .25 ? -.12 : .12), WATER.z + .44, 'drink');
    else if (q < .62) this.go(clamp(this.x + R(-2.4, 2.4), -W + .6, W - .6), clamp(this.z + R(-2.4, 2.4), -D + .6, D - .6), 'peck');
    else if (q < .7) { this.st = 'preen'; this.t = R(1.2, 2.6); } else if (q < .78) { this.st = 'sun'; this.t = R(4, 9); } else if (q < .82) { this.st = 'idle'; this.flap = .9; this.t = 1.1; } else { this.st = 'idle'; this.t = R(.6, 2.4); this.look = R(-.7, .7); }
  }

  tick(dt, F, H, who) {
    const S = this.size; this.t -= dt; this.flap = Math.max(0, this.flap - dt);
    // somebody comes too near: off she goes, wings and all
    for (const p of who) if (!this.up && p.v > .5) { const dx = this.x - p.x, dz = this.z - p.z, d = Math.hypot(dx, dz); if (d < (p.v > 2.5 ? 1.5 : .75) && !(this.fast && this.st === 'walk')) { this.go(clamp(this.x + dx / (d || 1) * 1.8, -W + .5, W - .5), clamp(this.z + dz / (d || 1) * 1.8, -D + .5, D - .5), 'idle', true); this.flap = .55; } }
    let nod = 0, tip = 0, sit = 0, v = 0;
    if (this.st === 'walk') {
      const dx = this.to.x - this.x, dz = this.to.z - this.z, d = Math.hypot(dx, dz), a = Math.atan2(dx, dz), off = wrap(a - this.yaw);
      this.yaw = wrap(this.yaw + clamp(off, -7 * dt, 7 * dt)); v = (this.fast ? 1.9 : .42) * (this.small ? .7 : 1) * Math.max(.1, Math.cos(off));
      const s = Math.min(v * dt, d); this.x += Math.sin(this.yaw) * s; this.z += Math.cos(this.yaw) * s; this.ph += s * 21 / S;
      for (const [q, r] of GEAR) { if (dist(q, this.to) < r + .1) continue; const ex = this.x - q.x, ez = this.z - q.z, e = Math.hypot(ex, ez) || 1, w = r + .1 - e; if (w > 0) { this.x += ex / e * w - ez / e * w * .8; this.z += ez / e * w + ex / e * w * .8; } }         // round the things that stand there
      if (d < .07 || (this.fast && d < .25) || this.t < -12) { this.st = this.next; this.fast = false; this.t = { peck: R(1.5, 4.5), eat: R(3, 7), drink: R(2.5, 5), nest: R(9, 16), roost: 1e9, sleep: 1e9, idle: R(.3, 1) }[this.st]; if (this.st === 'nest') this.nest = 0; }
      tip = this.fast ? .16 : 0;
    } else if (this.st === 'peck') { const c = (this.t * 1.25 + this.id * 3) % 1; nod = c < .62 ? 1 - .22 * Math.abs(Math.sin(c * 15)) : 0; if (c > .9 && Math.random() < dt * 4) this.yaw += R(-.5, .5); } else if (this.st === 'eat') { this.face(0, -1, dt); nod = .56 - .14 * Math.abs(Math.sin(this.t * 7)); } else if (this.st === 'drink') { this.face(0, -1, dt); const c = (this.t * .42) % 1; nod = c > .45 ? .24 : -.30; } else if (this.st === 'preen') { nod = .30; this.look = 2.1 + .12 * Math.sin(this.t * 17); } else if (this.st === 'sun' || this.st === 'sleep') sit = 1; else if (this.st === 'nest') {
      if (!this.up) { const q = NESTS.reduce((a, b) => (dist(a, this) < dist(b, this) ? a : b)); this.up = { x: q.x, y: .165, z: q.z + .04, n: 1 }; }
      sit = 1;
    } else if (this.st === 'roost') { if (!this.up) { const s = PERCH[F.birds.indexOf(this)]; if (s) { this.up = s; this.flap = .5; } else this.t = 0; } sit = .8; if (H > 5.3 && H < 18.7) this.t = 0; } else if (this.st === 'idle' && this.t < .5) this.look *= Math.exp(-5 * dt);
    if (this.st === 'sleep' && H > 5.3 && H < 18.7) this.t = 0;
    if (this.up) { this.x += (this.up.x - this.x) * Math.min(1, dt * 5); this.z += (this.up.z - this.z) * Math.min(1, dt * 5); this.y += (this.up.y - this.y) * Math.min(1, dt * 6); this.face(this.up.n ? 0 : .02, 1, dt); } else this.y = 0;
    if (this.st !== 'preen' && this.st !== 'idle') this.look *= Math.exp(-6 * dt);
    const f = Math.min(1, dt * 13); this.nod += (nod - this.nod) * f; this.tip += (tip - this.tip) * f; this.sit += (sit - this.sit) * Math.min(1, dt * 4); this.v += (v - this.v) * f;
    if (this.t <= 0 && this.st !== 'walk') this.think(F, H);
  }

  face(x, z, dt) { this.yaw = turn(this.yaw, Math.atan2(x, z), 6 * dt); }

  /** ox, oz: middle of the yard; d: metres to the camera; near: metres in which the parts move */
  draw(w, ox, oz, d, near) {
    const s = this.size, x = ox + this.x, z = oz + this.z, y = M.LAND + this.y, go = Math.min(1, this.v / .3), step = Math.sin(this.ph), C = BREEDS[this.k], n = this.k + 1;
    if (this.small) { const e = mat(x, y + .008 * Math.abs(step) * go, z, this.yaw, s, s, s); w.batch('chick', w.hi && d < 4 ? 'h' : d < near ? 0 : d < 22 ? 1 : 2)?.push(joint(e, 0, 0, 0, this.nod * .75, step * .1 * go)); return; }
    const down = this.sit * .098;
    if (d > near) { w.batch('hen' + n, d < 26 ? 1 : 2)?.push(joint(mat(x, y - down * s, z, this.yaw, s, s, s), 0, 0, 0, Math.max(0, this.nod) * .45, 0)); return; }
    const l = w.hi && d < 5 ? 'h' : 0, put = (m, e, c) => w.batch(m, l)?.push(e, c), root = mat(x, y - down * s + (.007 * Math.abs(Math.cos(this.ph)) - .003) * go * s, z, this.yaw, s, s, s);
    const nod = this.nod, a = Math.max(0, nod) * .52 + this.tip * 1.4, body = joint(joint(root, 0, HIP, 0, a, step * .055 * go), 0, -HIP, 0);
    put(`hen${n}b`, body);
    // the head stays where it is while the body moves on, then catches up: that is how hens walk
    const k = ((this.ph / Math.PI) % 1 + 1) % 1, thrust = (k < .7 ? k / .7 : (1 - k) / .3) * .34 * go - .12 * go, na = nod * 1.42 + thrust + (this.fast ? .35 : 0) + this.sit * -.12, L = clamp(this.look, -.8, .8);
    const neck = spin(joint(body, 0, PN[0], PN[1], na, 0), L * .55); put(`hen${n}n`, neck);
    const head = spin(joint(neck, 0, PH[0] - PN[0], PH[1] - PN[1], (nod > 0 ? nod * -.28 : nod * .5) - thrust * .9 - a * (nod > .3 ? 0 : 1), 0), clamp(this.look - L * .55, -1.5, 1.5)); put(`hen${n}h`, head);
    const f = this.flap > 0 ? .25 + 1.05 * Math.abs(Math.sin(this.flap * 26)) * Math.min(1, this.flap * 4) : 0;
    for (const g of [1, -1]) {
      put(`hen${n}w`, joint(body, g * PW[0] * (n === 5 ? .93 : 1), PW[1], PW[2], f * -.25, g * (f - .20)));
      if (this.sit < .5) { const q = Math.sin(this.ph + (g > 0 ? 0 : Math.PI)) * .52 * go; put('hen_leg', joint(root, g * PL[0], PL[1] + .012 * Math.max(0, Math.cos(this.ph + (g > 0 ? 0 : Math.PI))) * go, PL[2], -q, 0), C.leg); }
    }
  }
}
/** Turn about the upright axis of a part. */
function spin(a, r) { if (Math.abs(r) < .01) return a; const c = Math.cos(r), s = Math.sin(r), o = a.slice(); for (let i = 0; i < 3; i++) { o[i] = a[i] * c - a[8 + i] * s; o[8 + i] = a[i] * s + a[8 + i] * c; } return o; }

const random = () => ({ x: R(-4, 5), z: R(-2.6, 4.6) }), flock = () => ({ birds: [], food: 60, water: 70, grain: null, eggs: 0 });

export class Hens {
  constructor(g, farm) {
    this.g = g; this.f = farm; this.reset();
    this.all = M.steads.map(flock);
    for (let k = 1; k < this.all.length; k++) for (let i = 0; i < 4 + k % 3; i++) { const q = random(); this.all[k].birds.push(new Bird((k + i * 2) % 5, q.x, q.z, 99)); this.all[k].eggs = k % 7; }          // the neighbours have some too
    this.gear = M.steads.map(() => null); this.man = farm.folk.chan; this.work = { i: 0, t: 0, step: 'go' };
  }

  reset() { this.bag = 0; this.loose = 0; this.up = false; this.q = 0; this.on = false; this.prog = {}; this.count = { eggs: 0, sold: 0 }; if (this.all) this.all[this.f.seat] = flock(); }

  get mine() { return this.all[this.f.seat]; }
  get birds() { return this.mine.birds; }
  get room() { return this.up ? HEN.big : HEN.room; }
  get ripe() { return this.birds.filter((b) => b.ripe).length; }
  spot(q) { return at(this.f.seat, q); }

  /** Online: another farm is ours now. */
  settle() { for (const F of this.all) Object.assign(F, flock()); this.reset(); Object.assign(this.man, this.spot(GATE)); this.work = { i: 0, t: 0, step: 'go' }; }

  add(k, grown) { const q = random(), b = new Bird(k, q.x, q.z, grown ? 99 : 0); this.birds.push(b); return b; }

  // ---------------------------------------------------------------- time
  /** h game hours go by: they eat and drink, chicks grow, hens lay. Without feed or water nothing goes on, but nobody dies of it. */
  pass(h) {
    const F = this.mine, n = F.birds.length; if (!n) return;
    const use = 100 / (HEN.room * 24 * HEN.days), e = Math.min(h, F.food / (use * n), F.water / (use * 1.25 * n));
    F.food = Math.max(0, F.food - use * n * e); F.water = Math.max(0, F.water - use * 1.25 * n * e);
    if (F.food < .01) F.food = 0; if (F.water < .01) F.water = 0;
    for (const b of F.birds) {
      if (!b.lay) { b.g = Math.min(HEN.grow, b.g + e); continue; }
      b.e += e * (b.k === 4 ? 1.12 : 1);
      while (b.e >= HEN.lay && F.eggs < HEN.nest) { b.e -= HEN.lay; F.eggs++; if (h < 1) { b.nest = 1 + F.eggs % 3; if (!b.up) b.t = 0; } }
      b.e = Math.min(b.e, HEN.lay);
    }
    if (!F.food || !F.water) { if (!this.told) { this.told = true; if (this.on || this.q) this.g.ui.toast(F.food ? 'น้ำของไก่หมดแล้ว' : 'อาหารไก่หมดแล้ว'); } } else this.told = false;
  }

  // ---------------------------------------------------------------- what the player does
  /** The hand does it: turns there, plays the movement, and run() when the hand is there. */
  act(q, clip, prop, s, run) {
    const g = this.g, p = g.player; if (p.busy > 0 || p.down > 0) return;
    const P = this.spot(q); p.yaw = Math.atan2(P.x - p.x, P.z - p.z); p.busy = s; p.prop = prop; p.play(clip, 1.1); p.t = 0; p.speed *= .2; g.after(s * .55, run);
  }

  fill(k) {
    const g = this.g, F = this.mine, W1 = k === 'water', q = W1 ? WATER : FEED;
    if (!W1 && !this.bag) { this.panel(); return; }
    this.act(q, W1 ? 'Water' : 'Feed', W1 ? 'can' : 'grainbasket', W1 ? .95 : 1.6, () => {
      if (W1) { F.water = 100; g.sound.pour(); this.ev('hwater', 1); } else if (this.bag > 0) { this.bag--; F.food = 100; g.sound.soft(); this.ev('hfeed', 1); this.strew(g.player, 7); this.call(this.spot({ x: FEED.x, z: FEED.z + 1.1 })); }
      g.ui.pop(W1 ? 'น้ำเต็มถังแล้ว' : 'อาหารเต็มรางแล้ว');
    });
  }

  collect() {
    const g = this.g, F = this.mine;
    this.act(NESTS[1], 'Gather', null, 2.2, () => {
      const n = F.eggs; if (!n) return; F.eggs = 0; this.loose += n; this.count.eggs += n; const t = Math.floor(this.loose / HEN.tray); this.loose -= t * HEN.tray; this.f.store.egg += t;
      g.sound.coin(); g.ui.pop(`+${n} ไข่`); g.ui.toast(t ? `ได้ไข่ ${t} แผง เก็บไว้ในยุ้งแล้ว${this.loose ? ` เหลืออีก ${this.loose} ฟอง` : ''}` : `มีไข่ ${this.loose}/${HEN.tray} ฟอง ครบแล้วได้หนึ่งแผง`); this.ev('egg', n);
    });
  }

  catch() {
    const g = this.g;
    this.act(CRATE, 'Gather', null, 1.7, () => { const b = this.birds.find((q) => q.ripe); if (!b) return; this.all[this.f.seat].birds = this.birds.filter((q) => q !== b); this.f.store.hen++; g.sound.play('hen', { v: .5 }); this.feathers(b); g.ui.pop('+1 ไก่เนื้อ'); this.ev('hcatch', 1); });
  }

  feathers(b) { const q = this.spot(b), fx = this.g.fx; for (let i = 0; i < 6; i++) fx.add(q.x + R(-.2, .2), M.LAND + .35, q.z + R(-.2, .2), R(-.6, .6), R(.4, 1), R(-.6, .6), .035, 0, 1.6, .8, .76, .7, .9, .8, 2.5); }

  /** A hen clucks; chicks have the same voice, higher. */
  cluckAt(big, p, v) { this.g.sound.play('hen', { p: p ?? undefined, v, rate: big ? 1 : 1.9, len: big ? undefined : .5 }); }

  /** Grain flies from the right hand of p. */
  strew(p, n = 9) { const fx = this.g.fx, a = p.yaw, r = a - .75; for (let i = 0; i < n; i++) { const v = R(1.1, 2.6), b = r + R(-.5, .7); fx.add(p.x + Math.sin(r) * .5, p.y + 1.02, p.z + Math.cos(r) * .5, Math.sin(b) * v, R(.3, 1.2), Math.cos(b) * v, .020, 0, .75, .62, .40, .10, 1, 7, .4); } }

  /** They come running to grain at q. */
  call(q) { const F = this.mine, s = M.steads[this.f.seat]; F.grain = { x: q.x - s.x - M.pen.x, z: q.z - s.z - M.pen.z, t: 9 }; for (const b of F.birds) if (!b.up && b.st !== 'walk') b.t = Math.min(b.t, R(0, .7)); }

  action(p) {
    const F = this.mine, o = this.spot({ x: 0, z: 0 }); if (Math.abs(p.x - o.x) > W + 2 || Math.abs(p.z - o.z) > D + 2) return null;
    const L = [];
    if (F.food < 90) L.push([FEED, 1.55, this.bag ? `เติมอาหารไก่ (เหลือ ${this.bag} ถุง)` : 'อาหารไก่หมด ซื้อเพิ่ม', () => this.fill('food')]);
    if (F.water < 90) L.push([WATER, 1.5, 'เติมน้ำให้ไก่', () => this.fill('water')]);
    if (F.eggs) L.push([NESTS[1], 1.95, `เก็บไข่ ${F.eggs} ฟอง`, () => this.collect()]);
    if (this.ripe) L.push([CRATE, 1.7, `จับไก่เนื้อใส่กรง (โตแล้ว ${this.ripe} ตัว)`, () => this.catch()]);
    const b = L.map((q) => [dist(this.spot(q[0]), p), q]).filter(([d, q]) => d < q[1]).sort((x, y) => x[0] - y[0])[0];
    return b ? { label: b[1][2], run: b[1][3], d: b[0] } : null;
  }

  panel() {
    const g = this.g, F = this.mine, pay = (n) => g.jobs.pay(n), full = () => F.birds.length >= this.room;
    const row = (b, k) => ({ t: `${b.name} <b>${baht(b.cost)}</b>`, d: `${b.d} · มี ${this.birds.filter((q) => q.k === k).length} ตัว`, b: (b.lay ? [1, 3] : [1, 4]).map((n) => [`ซื้อ ${n}`, () => { n = Math.min(n, this.room - this.birds.length); if (n > 0 && pay(b.cost * n)) { for (let i = 0; i < n; i++) this.add(k, b.lay); this.cluckAt(b.lay, null, .5); this.ev(b.lay ? 'hbuy:lay' : 'hbuy:meat', n); } }, full()]) });
    g.ui.list(() => ({ h: 'คอกไก่', sub: `ไก่ ${this.birds.length}/${this.room} ตัว · อาหาร ${Math.round(this.mine.food)}% · น้ำ ${Math.round(this.mine.water)}% · ไข่ในรัง ${this.mine.eggs} ฟอง`, sec: [
      { h: 'ไก่ไข่ (แม่ไก่พร้อมออกไข่)', rows: BREEDS.map((b, k) => [b, k]).filter(([b]) => b.lay).map(([b, k]) => row(b, k)) },
      { h: `ไก่เนื้อ (ลูกไก่ โตใน ${HEN.grow} ชม.)`, rows: BREEDS.map((b, k) => [b, k]).filter(([b]) => !b.lay).map(([b, k]) => row(b, k)) },
      { h: 'อาหารและคอก', rows: [{ t: `อาหารไก่ <b>${baht(HEN.sack)}</b>`, d: `หนึ่งถุงเต็มราง · มี ${this.bag} ถุง`, b: [1, 5].map((n) => [`ซื้อ ${n}`, () => { if (pay(HEN.sack * n)) this.bag += n; }]) },
        ...(this.up ? [] : [{ t: `ขยายคอก <b>${baht(HEN.more)}</b>`, d: `เลี้ยงได้ ${HEN.big} ตัว`, b: [['ขยาย', () => { if (pay(HEN.more)) { this.up = true; this.check(); } }]] }])] },
    ] }));
  }

  // ---------------------------------------------------------------- quests
  get quest() { return HENQ[this.q]; }
  /** She asks for help once the first rice is in the ground. */
  get open() { return !!this.quest && (this.f.q > 1 || this.q > 0 || this.on); }

  state(k) { return { breeds: new Set(this.birds.map((b) => b.k)).size, birds: this.birds.length }[k]; }

  goals() { return this.quest?.go.map((o, i) => ({ t: o.t, n: o.n, v: Math.min(o.n, o.is ? this.state(o.is) : this.prog[i] ?? 0) })) ?? []; }

  ev(e, n) {
    if (e === 'sell:egg' || e === 'sell:hen') this.count.sold += n;
    if (!this.on || !this.quest) return;
    for (const [i, o] of this.quest.go.entries()) if (o.e === e) this.prog[i] = Math.min(o.n, (this.prog[i] ?? 0) + n);
    this.check();
  }

  check() {
    const q = this.quest, g = this.g; if (!this.on || !q || this.goals().some((o) => o.v < o.n)) return;
    this.on = false; this.prog = {}; this.q++; g.player.money += q.pay; g.sound.good();
    g.ui.big(q.t, `สำเร็จ +${baht(q.pay)}${this.quest ? ' · ต่อไปคุยกับป้าจันทร์' : ''}`);
    if (q.end) { this.up = true; g.after(3, () => g.ui.talk(this.man.name, q.end)); }
  }

  meet() {
    const g = this.g, q = this.quest; this.man.play('Wai'); this.work.step = 'go';
    if (q && !this.on) {
      g.ui.talk(this.man.name, q.say, () => {
        this.on = true; this.prog = {}; for (const k of q.give?.birds ?? []) if (this.birds.length < this.room) this.add(k, true);
        this.bag += q.give?.feed ?? 0; if (!this.q) { this.mine.food = Math.min(this.mine.food, 20); this.mine.water = Math.min(this.mine.water, 20); }
        g.ui.big(q.t, `เควสเลี้ยงไก่ ${this.q + 1} จาก ${HENQ.length}`); if (q.tip) g.after(3, () => g.ui.toast(q.tip)); this.check(); if (this.on && this.q === 3) this.panel();
      });
      return;
    }
    const L = ['ไก่อิ่มถึงจะออกไข่ อย่าลืมดูอาหารกับน้ำ', 'ไก่แดงนี่ใจดี ให้อุ้มได้ด้วยนะ', 'เช้า ๆ ป้าหว่านข้าวโพดให้มันกิน มันวิ่งมากันทั้งคอก']; g.ui.talk(this.man.name, [L[Math.floor(Math.random() * L.length)]], () => this.panel());
  }

  /** What the hens lack before anything more can come: {x, z, r, t} */
  want(wait) {
    const F = this.mine, S = (q, r, t) => ({ ...this.spot(q), r, t }), shop = (t) => ({ x: this.man.x, z: this.man.z, r: 1.6, t });
    if (F.food < 8) return this.bag ? S(FEED, 1.3, 'เติมอาหารไก่ที่ราง') : shop('ซื้ออาหารไก่กับป้าจันทร์');
    if (F.water < 8) return S(WATER, 1.3, 'เติมน้ำให้ไก่ที่ถัง');
    return { x: this.f.place.home.x, z: this.f.place.home.z, r: 2, t: this.g.net ? `รอให้${wait}` : `นอนรอให้${wait}` };
  }

  /** How to get some of k, 'egg' or 'hen'. Orders of the board ask for them too. */
  grow(k) {
    const S = (q, r, t) => ({ ...this.spot(q), r, t }), shop = (t) => ({ x: this.man.x, z: this.man.z, r: 1.6, t }), E = k === 'egg';
    if (E ? this.mine.eggs : this.ripe) return E ? S(NESTS[1], 1.6, 'เก็บไข่ในรังฟาง') : S(CRATE, 1.4, 'จับไก่เนื้อใส่กรง');
    if (!this.birds.some((b) => b.lay === E)) return this.birds.length >= this.room && !E && !this.up ? shop('ขยายคอกกับป้าจันทร์') : shop(E ? 'ซื้อไก่ไข่กับป้าจันทร์' : 'ซื้อลูกไก่เนื้อกับป้าจันทร์');
    return this.want(E ? 'แม่ไก่ออกไข่' : 'ไก่เนื้อโต');
  }

  get mark() {
    const q = this.quest; if (!q || !this.open) return null;
    const S = (p, r, t) => ({ ...this.spot(p), r, t }), shop = (t) => ({ x: this.man.x, z: this.man.z, r: 1.6, t });
    if (!this.on) return shop('คุยกับป้าจันทร์');
    const o = q.go[this.goals().findIndex((v) => v.v < v.n)] ?? q.go[0], e = o.e ?? o.is;
    if (e === 'hfeed') return this.bag ? S(FEED, 1.3, 'เติมอาหารไก่ที่ราง') : shop('ซื้ออาหารไก่กับป้าจันทร์');
    if (e === 'hwater') return S(WATER, 1.3, 'เติมน้ำให้ไก่ที่ถัง');
    if (e === 'egg') return this.grow('egg');
    if (e === 'hcatch') return this.grow('hen');
    if (e === 'sell:egg' || e === 'sell:hen') { const k = e.slice(5), i = q.go.indexOf(o); if (this.f.first([k])) return this.f.errand; if (this.f.have(k) < o.n - (this.prog[i] ?? 0)) return this.grow(k);          // not before there is enough
      return this.f.haul([k], this.f.place.market, k === 'egg' ? 'ขายไข่ไก่ที่ตลาดเจ้าพรหม' : 'ขายไก่เนื้อที่ตลาดเจ้าพรหม') ?? this.grow(k); }
    if (this.birds.length >= this.room) return !this.up ? shop('ขยายคอกกับป้าจันทร์') : this.ripe ? S(CRATE, 1.4, 'จับไก่เนื้อใส่กรง') : this.want('ไก่เนื้อโต');
    return shop(e === 'breeds' ? 'ซื้อไก่พันธุ์ที่ยังขาดกับป้าจันทร์' : e === 'birds' ? 'ซื้อไก่เพิ่มกับป้าจันทร์' : 'ซื้อลูกไก่เนื้อกับป้าจันทร์');
  }

  get status() {
    const q = this.quest; if (!q || !this.open) return '';
    if (!this.on) return `<b>เลี้ยงไก่: ${q.t}</b><br>คุยกับป้าจันทร์ที่คอกไก่`;
    return `<b>เลี้ยงไก่: ${q.t}</b>${this.goals().map((g) => `<br>${g.v >= g.n ? '✓' : '·'} ${g.t}${g.n > 1 ? ` ${g.v}/${g.n}` : ''}`).join('')}${this.mark ? `<br><i>➜ ${this.mark.t}</i>` : ''}`;
  }

  // ---------------------------------------------------------------- the keeper: scatters grain, looks into the nests, brings water, rests at the gate
  keeper(dt) {
    const g = this.g, q = this.man, w = this.work, p = g.player, d = dist(q, p), H = g.hour, night = H > 19.5 || H < 5.2;
    q.tick(dt); w.t += dt; q.y = M.LAND;
    if (q.clip === 'Wai' && !q.done()) return;
    if (!p.car && d < 2.6 && !['strew', 'nest'].includes(w.step)) { q.yaw = turn(q.yaw, Math.atan2(p.x - q.x, p.z - q.z), 6 * dt); q.play('Idle'); w.item = null; return; }
    const J = night ? { to: GATE, do: 'rest' } : [{ to: { x: .3, z: 1.6 }, do: 'strew', item: 'grainbasket' }, { to: { x: GATE.x + 1.2, z: 4.4 }, do: 'rest' }, { to: { x: NESTS[1].x, z: NESTS[1].z + .98 }, do: 'nest', item: 'eggbasket' }, { to: { x: WATER.x, z: WATER.z + .95 }, do: 'pour', item: 'can' }][w.i % 4], T = this.spot(J.to);
    if (w.step === 'go') {
      const dx = T.x - q.x, dz = T.z - q.z, l = Math.hypot(dx, dz); w.item = J.item;
      if (l > .05) { const k = Math.min(l, 1.15 * dt); q.x += dx / l * k; q.z += dz / l * k; q.yaw = turn(q.yaw, Math.atan2(dx, dz), 7 * dt); q.play(J.item && J.item !== 'can' ? 'Tote' : 'Walk', .85); return; }
      w.step = J.do; w.t = 0; w.n = 0;
    }
    const face = (a) => { q.yaw = turn(q.yaw, a, 5 * dt); return Math.abs(wrap(a - q.yaw)) < .1; }, next = () => { w.i++; w.step = 'go'; w.t = 0; };
    if (w.step === 'strew') {
      if (q.clip !== 'Feed') { q.play('Feed'); q.t = 0; w.n = 0; this.call(this.spot({ x: 0, z: .9 })); }
      const n = Math.floor((q.t + 1.35) / (66 / 30)); if (n > w.n) { w.n = n; if (d < 40) this.strew(q, 9); const a = q.yaw - .6; this.call({ x: q.x + Math.sin(a) * 1.5, z: q.z + Math.cos(a) * 1.5 }); }
      q.yaw += dt * .16; if (w.n > 4) next();
    } else if (w.step === 'nest') { if (q.clip !== 'Gather') { if (face(Math.PI)) { q.play('Gather'); q.t = 0; } else q.play('Idle'); } else if (q.done()) { q.play('Idle'); next(); } } else if (w.step === 'pour') {
      if (q.clip !== 'Water') { if (face(Math.PI)) { q.play('Water'); q.t = 0; } else q.play('Idle'); } else if (q.done()) { if (d < 30) g.sound.play('pour', { p: { x: q.x, z: q.z }, v: .5 }); if (++w.n > 2) next(); else q.t = 0; }
    } else { w.item = null; face(night ? 0 : Math.PI + .6); q.play('Idle'); if (!night && w.t > 7) next(); }
  }

  // ---------------------------------------------------------------- every frame
  update(dt) {
    const g = this.g, p = g.player, H = g.hour, me = { x: p.x, z: p.z, v: p.car ? Math.abs(p.car.v) : Math.abs(p.speed ?? 0) };
    this.keeper(dt);
    for (let k = 0; k < this.all.length; k++) {
      const F = this.all[k], o = at(k, { x: 0, z: 0 }), d = Math.hypot(o.x - p.x, o.z - p.z); if (d > 75 || !F.birds.length) continue;
      if (F.grain && (F.grain.t -= dt) < 0) F.grain = null;
      const who = [{ x: me.x - o.x, z: me.z - o.z, v: me.v }]; if (k === this.f.seat) who.push({ x: this.man.x - o.x, z: this.man.z - o.z, v: this.man.clip === 'Walk' || this.man.clip === 'Tote' ? .8 : 0 });
      for (const b of F.birds) b.tick(dt, F, H, who);
      for (let i = 0; i < F.birds.length; i++) for (let j = i + 1; j < F.birds.length; j++) { const a = F.birds[i], b = F.birds[j]; if (a.up || b.up) continue; const dx = a.x - b.x, dz = a.z - b.z, q = Math.hypot(dx, dz), r = .13 * (a.size + b.size); if (q < r && q > .001) { const s = (r - q) / 2 / q; a.x += dx * s; a.z += dz * s; b.x -= dx * s; b.z -= dz * s; } }
      F.step = F.birds.some((b) => b.st === 'eat') ? Math.min(1, (F.step ?? 0) + dt * 4) : Math.max(0, (F.step ?? 0) - dt * 3);
      if (d < 30 && (this.cluck = (this.cluck ?? 2) - dt) < 0) { this.cluck = R(2, 7); const b = F.birds[Math.floor(Math.random() * F.birds.length)], q = at(k, b); if (H > 5.5 && H < 18.5) this.cluckAt(!b.small, q, .55); }
    }
  }

  things(k) { return this.gear[k] ??= Object.fromEntries(['henfeeder', 'henwater', 'nestbox'].map((m) => [m, M.items.filter((o) => o.m === m && o.pen === k)])); }

  draw(w, cx, cz) {
    for (let k = 0; k < this.all.length; k++) {
      const F = this.all[k], o = at(k, { x: 0, z: 0 }), d = Math.hypot(o.x - cx, o.z - cz); if (d > 95 * Math.max(.6, w.detail)) continue;
      const far = (b) => Math.hypot(o.x + b.x - cx, o.z + b.z - cz), near = w.lean ? Math.min(6.5, F.birds.map(far).sort((a, b) => a - b)[6] ?? 99) : 15 * Math.min(1, w.detail), T = this.things(k), Y = M.LAND, l = d < 14 ? 0 : 1;
      for (const b of F.birds) { const x = o.x + b.x, z = o.z + b.z, e = far(b); if (e < 62 && w.sees(x, Y + b.y + .25, z, .5)) b.draw(w, o.x, o.z, e, near); }          // on a phone only the six nearest move part by part
      if (d > 45) continue;
      const q = T.henfeeder[0]; if (q && !q.gone) w.batch('henstep', l)?.push(joint(mat(q.x, q.y + .245, q.z + .186, 0), 0, 0, 0, .05 + .10 * (F.step ?? 0)));
      const t = T.henwater[0]; if (t && !t.gone && F.water > .5) { const e = mat(t.x, t.y + .566, t.z, 0); for (let i = 4; i < 7; i++) e[i] *= .002 * F.water; w.batch('waterfill', l)?.push(e); }
      for (let i = 0; i < F.eggs; i++) { const n = T.nestbox[i % 3]; if (n && !n.gone) { const j = Math.floor(i / 3), a = j * 1.15 + i; w.batch('egg', d < 9 ? 0 : 1)?.push(mat(n.x + (j ? .066 : 0) * Math.cos(a), n.y + .197 + (j ? .006 : 0), n.z + .05 + (j ? .060 : 0) * Math.sin(a), a * 2)); } }
      if (k === this.f.seat) {
        const s = this.spot(STOCK), n = Math.min(8, this.f.store.egg); if (this.loose || n) w.batch('eggbasket', l)?.push(mat(s.x, Y, s.z, 1.3));
        for (let i = 0; i < n; i++) w.batch('eggcarton', l)?.push(mat(s.x + .06, Y + .062 * (i >> 1), s.z + .45 + .15 * (i & 1), Math.PI / 2));
        for (let i = 0; i < Math.min(2, this.f.store.hen); i++) w.batch('box_hen', l)?.push(mat(...Object.values(this.spot({ x: CRATE.x + .1, z: CRATE.z - .8 - .55 * i })).toSpliced(1, 0, Y), 1.57));
        const m = this.man, c = this.work.item; if (c && dist(m, { x: cx, z: cz }) < 45 && ['Tote', 'Feed', 'Gather', 'Walk', 'Water'].includes(m.clip)) this.held(w, m, c, l);
      }
    }
  }

  /** What hangs from a hand: a basket from the left one, upright whatever the arm does, and the watering can in the right one. */
  held(w, q, m, l = 0) {
    const b = m === 'can' ? 'hand_r' : 'hand_l', J = A.joints[b], e = [...ONE]; e[12] = J[0] + (m === 'can' ? -.10 : .085); e[13] = J[1] - .03; e[14] = J[2] + .015;
    const h = q.held(b, e); if (m === 'can') { w.batch('can', 0)?.push(h); return; }
    w.batch(m, l)?.push(mat(h[12], h[13] - .392, h[14], q.yaw + Math.PI / 2));
  }

  // ---------------------------------------------------------------- saved and sent
  save() { const F = this.mine; return { b: F.birds.map((b) => [b.k, +Math.min(b.g, 99).toFixed(1), +b.e.toFixed(2)]), food: Math.round(F.food), water: Math.round(F.water), eggs: F.eggs, bag: this.bag, loose: this.loose, up: this.up, q: this.q, on: this.on, prog: this.prog, count: this.count }; }

  load(S) {
    if (!S || !Array.isArray(S.b)) return;
    const F = this.mine; F.birds = []; for (const [k, g, e] of S.b.slice(0, HEN.big)) if (BREEDS[k]) { const q = random(), b = new Bird(k, q.x, q.z, g); b.e = e; F.birds.push(b); }
    for (const k of ['food', 'water', 'eggs']) F[k] = S[k] ?? 0; for (const k of ['bag', 'loose', 'up', 'q', 'on', 'prog', 'count']) if (S[k] !== undefined) this[k] = S[k];
  }

  /** What the friends see of the yard, 24 yes or no: three for each breed, three for the chicks, six for the eggs, food, water. */
  get bits() { const F = this.mine, n = (k) => Math.min(7, F.birds.filter((b) => b.k === k && !b.small).length); return [0, 1, 2, 3, 4].reduce((s, k) => s | n(k) << k * 3, 0) | Math.min(7, F.birds.filter((b) => b.small).length) << 15 | Math.min(15, F.eggs) << 18 | (F.food > 0) << 22 | (F.water > 0) << 23; }

  show(k, v) {
    const F = this.all[k]; if (k === this.f.seat || !F || F.bits === v) return; F.bits = v;
    const want = [0, 1, 2, 3, 4].map((i) => [i, v >> i * 3 & 7, false]).concat([[2, v >> 15 & 7, true]]);
    for (const [i, n, small] of want) { const L = F.birds.filter((b) => b.k === i && b.small === small); for (const b of L.slice(n)) F.birds.splice(F.birds.indexOf(b), 1); for (let j = L.length; j < n; j++) { const q = random(); F.birds.push(new Bird(i, q.x, q.z, small ? 2 : 99)); } }
    F.eggs = v >> 18 & 15; F.food = v >> 22 & 1 ? 60 : 0; F.water = v >> 23 & 1 ? 70 : 0;
  }
}
