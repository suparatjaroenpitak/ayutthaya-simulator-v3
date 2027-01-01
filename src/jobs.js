// Work, sightseeing, shops, home: everything that is "life" in the city.
import { FLEET } from './fleet.js';
import { A } from './assets.js';
import { nearestRoad, Person, Vehicle } from './actors.js';
import * as M from './map.js';
import { clamp } from './util.js';

const pick = (L) => L[Math.floor(Math.random() * L.length)];
const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
function kerb(x, z) { const n = nearestRoad(x, z), p = M.along(n.e, clamp(n.s, 14, n.e.L - 14)), o = n.e.w / 2 + 1.6; return { x: p[0] + p[3] * o, z: p[1] - p[2] * o, rx: p[0] + p[3] * 2.7, rz: p[1] - p[2] * 2.7, yaw: Math.atan2(-p[3], p[2]) }; }
function somewhere(from, lo, hi) { for (let i = 0; i < 300; i++) { const e = pick(M.edges.filter((q) => q.cls === 'main' || (q.cls === 'out' && !M.inIsland(from.x, from.z)))), s = 14 + Math.random() * (e.L - 28), p = M.along(e, s), d = Math.hypot(p[0] - from.x, p[1] - from.z); if (d > lo && d < hi) return kerb(p[0], p[1]); } return kerb(from.x + lo, from.z); }

export class Jobs {
  constructor(g) {
    this.g = g;
    this.job = null;
    this.mark = null;                                           // {x, z, r, color}
    this.seen = new Set();
    this.stats = { taxi: 0, food: 0, demo: 0 };
    const near = (ms, x, z) => M.items.filter((o) => ms.includes(o.m)).sort((a, b) => Math.hypot(a.x - x, a.z - z) - Math.hypot(b.x - x, b.z - z))[0];
    void near;
    this.home = { x: M.farm.x - 44, z: M.farm.z + 38 };
    this.shops = M.items.filter((o) => o.m === 'store').map((o) => ({ o, x: o.x + Math.sin(o.yaw) * 6.6, z: o.z + Math.cos(o.yaw) * 6.6 }));
    this.depots = M.items.filter((o) => o.m === 'warehouse' && !o.dark).map((o) => ({ o, x: o.x + Math.sin(o.yaw) * 11.4, z: o.z + Math.cos(o.yaw) * 11.4 }));
    this.gas = M.items.filter((o) => o.m === 'gas').map((o) => ({ o, x: o.x + Math.sin(o.yaw) * 3, z: o.z + Math.cos(o.yaw) * 3 }));
  }

  /** What E / the action button does here: {label, run} */
  action() {
    const g = this.g, p = g.player, coin = g.coins.action(); if (coin) return coin;
    const shut = !p.car && p.down <= 0 ? g.doors.action(p, true) : null, f = shut ?? g.gang.action() ?? g.farm.action();   // a shut door first, an open one last
    if (f) return f;
    if (p.car) {
      const s = this.gas.find((q) => dist(q, p) < 11);
      if (s && Math.abs(p.car.v) < 3 && p.car.hp < 99) return { label: 'ซ่อมรถ ฿150', run: () => { if (this.pay(150)) { p.car.hp = 100; p.car.dead = 0; g.ui.toast('ซ่อมรถเรียบร้อย'); } } };
      if (!this.job && Math.abs(p.car.v) < 4) {
        if (FLEET[p.car.kind]?.taxi) return { label: `เริ่มขับ${FLEET[p.car.kind].name}รับจ้าง`, run: () => this.start('taxi') };
        if (p.car.kind === 'motorbike') return { label: 'เริ่มส่งอาหาร', run: () => this.start('food') };
        if (p.car.kind === 'truck') return { label: 'รับงานรื้อถอน', run: () => this.start('demo') };
      }
      return null;
    }
    for (const q of g.crowd.peds) if (q.stall && q.state === 'work' && dist(q.stall, p) < 3.2) return { label: q.stall.m === 'cart0' ? 'กินก๋วยเตี๋ยวเรือ ฿50' : 'กินโรตีสายไหม ฿35', run: () => { const n = q.stall.m === 'cart0'; if (this.pay(n ? 50 : 35)) { p.food = Math.min(100, p.food + (n ? 45 : 28)); p.hp = Math.min(100, p.hp + 12); g.sound.eat(); g.ui.toast(n ? 'อร่อย! อิ่มท้องขึ้นมาก' : 'หวานกำลังดี!'); } } };
    const on = p.y > -1 && g.phys.indoors(p.x, p.y + 1, p.z), s = this.shops.find((q) => dist(q, p) < 3.4 || q.o === on), d = this.depots.find((q) => dist(q, p) < 4.5 || (q.o === on && dist(q, p) < 9));
    if (s) return { label: 'เข้าร้านสะดวกซื้อ', run: () => g.ui.shop('ร้านสะดวกซื้อ', [['ข้าวกล่อง (อิ่ม +40)', 45, () => { p.food = Math.min(100, p.food + 40); }], ['กาแฟเย็น (แรง +25)', 35, () => { p.energy = Math.min(100, p.energy + 25); p.stamina = 100; }], ['ชุดปฐมพยาบาล (เลือด +60)', 120, () => { p.hp = Math.min(100, p.hp + 60); }], ['ระเบิดรื้อถอน 3 ลูก', 180, () => { p.ammo.bomb += 3; }]]) };
    if (d) return { label: 'ซื้ออุปกรณ์รื้อถอน', run: () => g.ui.shop('โกดังอุปกรณ์รื้อถอน', [['ระเบิดรื้อถอน 5 ลูก', 250, () => { p.ammo.bomb += 5; }], ['จรวด 3 ลูก', 400, () => { p.ammo.launcher += 3; }], ['รถบรรทุกรื้อถอน (จอดหน้าโกดัง)', 1500, () => { const k = kerb(d.x, d.z), c = new Vehicle('truck', k.rx, k.rz, k.yaw); c.keep = true; g.vehicles.push(c); }]]) };
    for (const l of M.landmarks) if (!l.city && Math.abs(p.x - l.x) < l.w / 2 && Math.abs(p.z - l.z) < l.d / 2 && !(this.wai?.[l.id] > g.day - 1)) return { label: `ไหว้พระ ${l.name}`, run: () => { this.wai = { ...this.wai, [l.id]: g.day }; p.play('Wai'); p.busy = 1.6; g.sound.bell(); p.energy = Math.min(100, p.energy + 15); g.heat = Math.max(0, g.heat - .5); g.ui.toast('จิตใจสงบ แรงเพิ่มขึ้น'); } };
    return p.down <= 0 ? g.doors.action(p) : null;
  }

  pay(n) { const g = this.g; if (g.player.money < n) { g.ui.toast('เงินไม่พอ'); g.sound.bad(); return false; } g.player.money -= n; g.sound.coin(); return true; }

  earn(n, why) { this.g.player.money += Math.round(n); this.g.sound.good(); this.g.ui.big(`+฿${Math.round(n)}`, why); }

  sleep() { const g = this.g, p = g.player; if (g.net) return; g.ui.fade(() => { const h = g.hour > 6 ? 30.5 - g.hour : 6.5 - g.hour; if (g.hour > 6) g.day++; g.farm.pass(Math.max(0, h)); g.hour = 6.5; p.energy = 100; p.hp = 100; p.food = Math.max(25, p.food - 20); g.heat = 0; g.save(); }); g.ui.toast('พักผ่อนเต็มอิ่ม บันทึกเกมแล้ว'); }

  start(k) {
    const g = this.g, p = g.player;
    this.job = { k, step: 0, n: 0, t: 0 };
    if (k === 'taxi') this.fare();
    if (k === 'food') { this.job.left = 3; this.job.pot = 0; const s = M.stalls.filter((o) => !o.gone).sort((a, b) => dist(a, p) - dist(b, p))[0]; this.to(kerb(s.x, s.z), 'ไปรับอาหารที่ร้าน'); this.job.step = 'get'; }
    if (k === 'demo') {
      const c = M.items.filter((o) => (['woodhouse', 'warehouse', 'shopwood'].includes(o.m) || M.isHouse(o.m)) && !o.dark && g.gang.bounty?.i !== o.i && !g.phys.damaged.has(o) && dist(o, p) > 80 && dist(o, p) < 700);
      const o = pick(c.length ? c : M.items.filter((q) => M.isHouse(q.m)));
      this.job.o = o; this.job.total = A.models[o.m].chunks.length; this.job.t = 240;
      this.mark = { x: o.x, z: o.z, r: 9, big: true };
      this.text = `รื้อ${A.models[o.m].title}ที่ได้รับอนุญาตให้ได้ 70%`;
      g.ui.toast('อาคารนี้มีใบอนุญาตรื้อถอน ตำรวจจะไม่ยุ่ง');
    }
  }

  to(k, text) { this.mark = { x: k.rx, z: k.rz, r: 4.2, k }; this.text = text; }

  fare() { const g = this.g, k = somewhere(g.player, 110, 420), p = new Person(pick(['man', 'woman', 'woman_skirt', 'man_cap']), k.x, k.z, Math.atan2(k.rx - k.x, k.rz - k.z)); p.state = 'wave'; p.keep = true; g.crowd.peds.push(p); this.job.p = p; this.job.step = 'pick'; this.to(k, 'ไปรับผู้โดยสาร'); }

  stop(why) { const j = this.job; if (!j) return; if (j.p) { j.p.keep = false; if (j.p.state !== 'fall' && j.p.state !== 'lie' && !j.p.dead) { j.p.state = 'x'; this.g.crowd.scare(j.p, j.p.x + 1, j.p.z, .1); } } this.job = null; this.mark = null; this.text = ''; if (why) this.g.ui.toast(why); }

  update(dt) {
    const g = this.g, p = g.player, j = this.job, c = p.car;
    for (const l of M.landmarks) if (!l.farm && !this.seen.has(l.id) && Math.abs(p.x - l.x) < l.w / 2 + 6 && Math.abs(p.z - l.z) < l.d / 2 + 6) { this.seen.add(l.id); this.earn(100, `ค้นพบ ${l.name} (${this.seen.size}/${M.landmarks.filter((q) => !q.farm).length})`); }
    if (!j) return;
    const at = this.mark && dist(this.mark, p) < this.mark.r, slow = c && Math.abs(c.v) < 1.2;
    if (j.k === 'taxi') {
      if (!c || !FLEET[c.kind]?.taxi) { j.off = (j.off ?? 0) + dt; if (j.off > 20) this.stop('เลิกงานรับจ้างแล้ว'); return; }
      j.off = 0;
      if (j.step === 'pick') {
        if (['fall', 'lie', 'flee'].includes(j.p.state)) { this.stop('ผู้โดยสารหนีไปแล้ว'); return; }
        if (at && slow) { const q = j.p; g.crowd.peds = g.crowd.peds.filter((o) => o !== q); q.state = 'ride'; const d = somewhere(p, 280, 1100); j.from = { x: p.x, z: p.z }; j.len = dist(d, p); j.t = j.len / 7.5 + 25; j.hp = c.hp; j.step = 'drop'; this.to(d, `ไปส่งที่ ${M.place(d.x, d.z)}`); g.sound.coin(); }
      } else {
        j.t -= dt;
        c.seat(j.p, FLEET[c.kind].pax); j.p.tick(dt); j.p.rideDraw = true;
        if (at && slow) { const q = j.p, k2 = this.mark.k; q.x = k2.x; q.z = k2.z; q.y = M.LAND; q.keep = false; q.state = 'x'; q.speed = 1.3; g.crowd.peds.push(q); g.crowd.scare(q, q.x + 1, q.z, .1); this.stats.taxi++; const pay = 30 + j.len * .22 + (j.t > 0 ? 40 : 0) - Math.max(0, j.hp - c.hp); this.earn(Math.max(20, pay), j.t > 0 ? 'ส่งทันเวลา มีทิป!' : 'ค่าโดยสาร'); j.p = null; this.fare(); }
      }
    } else if (j.k === 'food') {
      if (!c && j.step !== 'get') { j.off = (j.off ?? 0) + dt; if (j.off > 60) this.stop('งานส่งอาหารถูกยกเลิก'); } else j.off = 0;
      if (j.step !== 'get') { j.t -= dt; if (j.t < 0) { this.stop('ส่งไม่ทัน อาหารเย็นหมดแล้ว'); g.sound.bad(); return; } }
      if (at && (slow || !c)) {
        if (j.step !== 'get') { j.pot += 70 + j.len * .12; j.left--; g.sound.coin(); }
        if (j.left <= 0) { this.stats.food++; const n = j.pot; this.stop(); this.earn(n, 'ส่งอาหารครบแล้ว'); return; }
        const d = somewhere(p, 180, 620); j.len = dist(d, p); j.t = j.len / 9 + 22; j.step = 'go'; this.to(d, `ส่งอาหาร เหลือ ${j.left} บ้าน`);
      }
    } else if (j.k === 'demo') {
      j.t -= dt;
      const d = g.phys.damaged.get(j.o), f = d ? 1 - d.left / d.L.length : 0;
      j.f = f;
      if (f >= .7) { const n = 450 + j.total * 7 + Math.max(0, j.t) * 1.5; this.stats.demo++; this.stop(); this.earn(n, 'รื้อถอนสำเร็จ'); } else if (j.t < 0) { this.stop('หมดเวลางานรื้อถอน'); g.sound.bad(); }
    }
  }

  get status() { const j = this.job; if (!j) return ''; const t = j.t > 0 && (j.k !== 'taxi' || j.step === 'drop') ? ` · ${Math.floor(j.t / 60)}:${String(Math.floor(j.t % 60)).padStart(2, '0')}` : ''; return this.text + (j.k === 'demo' ? ` (${Math.round(j.f * 100 || 0)}%)` : '') + t; }
}
