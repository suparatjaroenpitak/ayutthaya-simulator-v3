// The farm: plots, crops, barn, trade, debt, house, and the story that ties them together.
import { nearestRoad, Person, Vehicle } from './actors.js';
import { BUYS, CROPS, DEBT, DRY, FOLK, GOODS, HOUSES, landCost, MILL_FEE, QUESTS, RANKS, TILE, UPS } from './farmdata.js';
import { FLEET, TUK } from './fleet.js';
import * as M from './map.js';
import { clamp, hash2, lin, mat } from './util.js';

const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z), sum = (o) => Object.values(o).reduce((a, b) => a + b, 0), TREE = ['ban', 'mango', 'durian'];
const DRYC = [1, .93, .84], WETC = [.5, .44, .40];
export const baht = (n) => `฿${Math.round(n).toLocaleString('th-TH')}`;
const field = (L) => L.flatMap((p) => Array.from({ length: 12 }, (_, i) => ({ p, x: p.x + (i % 4 - 1.5) * TILE, z: p.z + (Math.floor(i / 4) - 1) * TILE, till: false, c: null, g: 0, w: 0, f: 0, yaw: Math.floor(hash2(p.i, i) * 4) * Math.PI / 2 })));
/** A whole farm in 149 signs, for the other players: owned plots, house, pump, then one sign per tile (crop, stage, wet). */
const KINDS = Object.keys(CROPS), LAST = (c) => CROPS[c].st.length + 1, stageOf = (t) => { const c = CROPS[t.c], i = c.st.findIndex((s) => t.g / c.grow < s); return i < 0 ? LAST(t.c) : i + 1; };
const zero = (o) => Object.fromEntries(Object.keys(o).map((k) => [k, 0]));

export class Farm {
  constructor(g) {
    this.g = g; this.seat = 0; this.F = M.steads[0];
    this.lots = M.land.map(field); this.tiles = this.lots[0];      // all the farms; tiles = ours
    for (let k = 1; k < this.lots.length; k++) for (const [i, t] of this.lots[k].entries()) if (t.p.own) Object.assign(t, { till: true, c: 'rice', g: CROPS.rice.grow * [.1, .45, .8, 1][(k + Math.floor(i / 12)) % 4], w: .6 });      // the neighbours are at work too
    this.store = zero(GOODS); this.seeds = { ...zero(CROPS), rice: 0 }; this.fert = 0; this.seed = 'rice';
    this.debt = DEBT; this.up = {}; this.house = 0; this.sold = zero(GOODS); this.orders = []; this.order = null; this.q = 0; this.on = false; this.prog = {}; this.stats = { harvest: 0, income: 0, orders: 0 };
    this.fed = 0; this.t = 0; this.stallT = 0;
    M.plots.forEach((p, i) => { p.own = i < 3; });
    this.homeO = M.steads[0].home;
    const at = (x, z) => ({ x: this.F.x + x, z: this.F.z + z });
    this.place = { home: at(-44, 38), barn: at(-22, 35), board: at(9, 40), mill: { x: M.farm.mill.x - 9, z: M.farm.mill.z - 20 }, market: { x: M.lm.market.x + 2, z: M.lm.market.z + 41 }, stand: at(20, 35) };
    this.folk = Object.fromEntries([['kaew', at(-37, 35.5), 0], ['som', at(-12, 12.5), .3], ['heng', { x: M.farm.mill.x - 12, z: M.farm.mill.z - 14 }, Math.PI], ['noi', this.place.market, 0], ['yai', at(12, 42), -.4], ['chan', at(M.pen.x + 1.5, M.pen.z + 5), 0]].map(([k, p, yaw]) => { const d = FOLK[k], q = new Person(d.kind, p.x, p.z, yaw); if (d.shirt) q.shirt = lin(d.shirt); q.id = k; q.name = d.name; q.home = yaw; q.keep = true; return [k, q]; }));
    this.newOrders(1);
  }

  /** Online: this player's farm is number k, and nobody works on a farm without a player. */
  settle(k) {
    const g = this.g, s = M.steads[k], dx = s.x - this.F.x, dz = s.z - this.F.z;
    M.settle(k); this.seat = k; this.F = s; this.tiles = this.lots[k]; this.homeO = s.home;
    for (let i = 0; i < this.lots.length; i++) { M.land[i].forEach((p, j) => { p.own = i === k && j < 3; }); for (const t of this.lots[i]) Object.assign(t, { till: false, c: null, g: 0, w: 0, f: 0 }); }
    for (const q of ['home', 'barn', 'board', 'stand']) { this.place[q].x += dx; this.place[q].z += dz; }
    for (const q of ['kaew', 'som', 'yai', 'chan']) { this.folk[q].x += dx; this.folk[q].z += dz; }
    Object.assign(g.jobs.home, { x: this.place.home.x, z: this.place.home.z }); Object.assign(g.gang.at.farm, { x: this.place.home.x, z: this.place.home.z });
    g.world.gc?.clear(); g.world.lc?.clear(); g.hens?.settle();
  }

  /** The hens travel in the signs of the last tiles, one yes or no in each (+256): the rules of the database know 149 signs and no more. */
  pack() {
    const H = this.g.hens?.bits ?? 0, s = this.tiles.map((t, i) => String.fromCharCode(48 + (i > 119 && H >> i - 120 & 1 ? 256 : 0) + (!t.till ? 0 : !t.c ? (t.w > .25 ? 2 : 1) : 3 + (KINDS.indexOf(t.c) * 4 + stageOf(t) - 1) * 2 + (t.w > .45 ? 1 : 0)))).join('');
    return M.plots.reduce((n, p, i) => n + (p.own ? 1 << i : 0), 0).toString(16).padStart(3, '0') + this.house + (this.up.pump ? 1 : 0) + s;
  }

  /** What another player's computer says about farm k. null = nobody lives there any more. Nothing in it is trusted. */
  unpack(k, v) {
    if (k === this.seat || !this.lots[k] || (v !== null && !/^[0-9a-f]{3}[0-3][01].{144}$/.test(v))) return;
    const own = v ? parseInt(v.slice(0, 3), 16) : 0, g = this.g; let other = false;
    M.land[k].forEach((p, i) => { const o = !!(own >> i & 1); other ||= o !== p.own; p.own = o; });
    this.lots[k].pump = v?.[4] === '1';
    let hens = 0;
    this.lots[k].forEach((t, i) => {
      let n = v ? v.charCodeAt(5 + i) - 48 : 0; if (n > 255) { n -= 256; if (i > 119) hens |= 1 << i - 120; }
      if (!(n > 0 && n < 3 + KINDS.length * 8)) { Object.assign(t, { till: false, c: null, w: 0, g: 0 }); return; }
      const q = (n - 3) >> 1, c = n > 2 ? KINDS[q >> 2] : null, s = Math.min((q & 3) + 1, c ? LAST(c) : 1);
      Object.assign(t, { till: true, c, w: n > 2 ? ((n - 3) & 1 ? .8 : .2) : n === 2 ? .8 : 0, g: !c ? 0 : s === LAST(c) ? CROPS[c].grow : (CROPS[c].st[s - 1] - .02) * CROPS[c].grow });
    });
    g.hens?.show(k, hens);
    if (other && Math.hypot(M.steads[k].x - g.player.x, M.steads[k].z - g.player.z) < 260) { g.world.gc?.clear(); g.world.lc?.clear(); }      // the grass is laid anew only where somebody sees it
    const h = v ? +v[3] : 0; if (M.steads[k].home.m !== HOUSES[h].m) this.build(M.steads[k].home, h);
  }

  /** A friend may plough, water and harvest here; the harvest belongs to the farm. */
  lend(k) {
    const p = this.g.player, x = p.x + Math.sin(p.yaw) * .9, z = p.z + Math.cos(p.yaw) * .9, L = this.lots[k];
    let b = null, q = 2.7;
    L.forEach((t, i) => { if (!t.p.own) return; const d = Math.max(Math.abs(t.x - x), Math.abs(t.z - z)), n = !t.till ? 'till' : this.ripe(t) ? 'reap' : t.c && t.w < .45 && !L.pump ? 'water' : null; if (n && d < q) { q = d; b = { t, i, n }; } });
    return b;
  }

  // ---------------------------------------------------------------- time and plants
  /** h game hours go by */
  pass(h, rain = 0) {
    for (const t of this.tiles) {
      if (!t.till) continue;
      if ((this.up.pump && t.p.own) || rain > .3) t.w = 1;
      if (t.c) { const c = CROPS[t.c]; t.g = Math.min(c.grow, t.g + Math.min(h, this.up.pump ? h : t.w * DRY) * (t.f ? 1.3 : 1)); }
      t.w = Math.max(0, t.w - h / DRY);
    }
    this.g.hens?.pass(h);
    for (const k in this.sold) this.sold[k] *= Math.exp(-h / 20);
    if (this.up.stall) {
      const H = this.g.hour;
      this.stallT += h > 3 ? 5 : H > 7 && H < 19 ? h : 0;
      let got = 0, n = 0;
      while (this.stallT >= .5) { this.stallT -= .5; const k = Object.keys(BUYS.stall).filter((q) => this.store[q] > this.keep(q, this.store[q])).sort((a, b) => this.price(b, 'stall') - this.price(a, 'stall'))[0]; if (!k) { this.stallT = 0; break; } got += this.price(k, 'stall'); n++; this.store[k]--; this.sold[k] += .5; this.ev('sell:' + k, 1); }
      if (n) { this.g.player.money += got; this.stats.income += got; this.g.sound.coin(); this.g.ui.toast(`แผงหน้าไร่ขายได้ ${n} หน่วย ${baht(got)}`); }
    }
  }

  stage(t) { return stageOf(t); }

  ripe(t) { return t.c && t.g >= CROPS[t.c].grow; }

  /** What the tile needs next */
  need(t) {
    if (!t.p.own) return null;
    if (!t.till) return 'till';
    if (this.ripe(t)) return 'reap';
    if (!t.c) return this.seeds[this.seed] > 0 ? 'plant' : null;
    if (!t.f && this.fert > 0) return 'fert';
    return t.w < .45 && !this.up.pump ? 'water' : null;
  }

  tileNear(p) {
    const x = p.x + Math.sin(p.yaw) * .9, z = p.z + Math.cos(p.yaw) * .9;
    let b = null, q = 2.7;
    for (const t of this.tiles) { const d = Math.max(Math.abs(t.x - x), Math.abs(t.z - z)); if (d < q && this.need(t)) { q = d; b = t; } }
    return b;
  }

  work(t) {
    const g = this.g, p = g.player, n = this.need(t), c = CROPS[t.c ?? this.seed];
    const A1 = Farm.act(t, n, c, this);
    return { label: A1[2], hold: true, t, run: () => {
      if (p.busy > 0 || p.down > 0) return;
      if (p.energy < 2) { g.ui.toast(g.net ? 'หมดแรงแล้ว นั่งพักที่บ้านหรือกินข้าวก่อน' : 'หมดแรงแล้ว นอนพักหรือกินข้าวก่อน'); p.busy = .6; return; }
      this.swing(t, A1);
      g.after(.5, () => { if (this.need(t) === n) this.done(t, n); });
    } };
  }

  swing(t, A1) { const p = this.g.player; p.yaw = Math.atan2(t.x - p.x, t.z - p.z); p.busy = .92; p.prop = A1[1]; p.play(A1[0], 1.12); p.t = 0; p.speed *= .2; p.energy = Math.max(0, p.energy - .35); }

  static act(t, n, c, f) {
    return { till: ['Hoe', 'hoe', 'ไถดิน'], plant: ['Plant', 'bundle', `ปลูก${c.name} (เหลือ ${f.seeds[f.seed]})`], water: ['Water', 'can', 'รดน้ำ'], fert: ['Plant', null, `ใส่ปุ๋ย (เหลือ ${f.fert})`], reap: t.c === 'rice' ? ['Reap', 'sickle', 'เกี่ยวข้าว'] : ['Plant', null, `เก็บ${c.name}`] }[n];
  }

  done(t, n, by = 'hand') {
    const g = this.g, fx = g.fx, R = () => Math.random() - .5;
    if (n === 'till') { t.till = true; t.w = 0; t.f = 0; this.ev('till', 1); for (let i = 0; i < 7; i++) fx.add(t.x + R() * 1.6, M.LAND + .2, t.z + R() * 1.6, R() * 2, 1.4 + Math.random(), R() * 2, .16, .1, .5, .16, .10, .06, .9, 9); g.sound.dig(); }
    if (n === 'plant') { t.c = this.seed; t.g = 0; this.seeds[t.c]--; this.ev('plant:' + t.c, 1); g.sound.soft(); if (!this.seeds[t.c]) g.ui.toast(`${CROPS[t.c].name}หมดแล้ว ซื้อพันธุ์เพิ่มที่โรงสี`); }
    if (n === 'water') { t.w = 1; this.ev('water', 1); g.sound.pour(); for (let i = 0; i < 16; i++) fx.add(t.x + R() * 2.2, M.LAND + .9 + Math.random() * .3, t.z + R() * 2.2, 0, -.5, 0, .05, 0, .45, .7, .85, 1, .8, 6); }
    if (n === 'fert') { t.f = 1; this.fert--; this.ev('fert', 1); g.sound.soft(); }
    if (n === 'reap') {
      const c = CROPS[t.c], k = c.get + (t.f ? 1 : 0);
      this.store[c.good] += k; this.stats.harvest += k; this.ev('harvest:' + t.c, 1);
      t.f = 0;
      if (c.again) t.g = Math.max(0, c.grow - c.again); else { t.c = null; t.g = 0; t.till = by !== 'machine' && t.till; }
      if (by === 'hand' || !((this.beep = (this.beep ?? 0) + 1) % 3)) g.sound.coin();
      g.ui.pop(`+${k} ${GOODS[c.good].name}`);
    }
  }

  // ---------------------------------------------------------------- trade
  price(k, at) { const b = BUYS[at][k]; if (!b) return 0; return Math.max(1, Math.round(GOODS[k].price * b * (.84 + .36 * hash2(this.g.day * 7 + k.length * 13 + k.charCodeAt(0), 5)) * Math.max(.45, Math.exp(-this.sold[k] / 90)))); }

  /** The vehicle used for transport: driven, or standing near. */
  cart(r = 26) { const g = this.g, p = g.player; if (p.car && FLEET[p.car.kind]?.cap) return p.car; let b = null, q = r; for (const c of g.vehicles) if (FLEET[c.kind]?.cap && !c.driver && !c.dead && !c.sunk) { const d = dist(c, p) - (c.own ? 6 : 0); if (d < q && (c.own || c.cargo)) { q = d; b = c; } } return b; }

  sell(c, k, n, at) {
    const g = this.g;
    let got = 0;
    n = Math.min(n, c.cargo?.[k] ?? 0);
    for (let i = 0; i < n; i++) { got += this.price(k, at); this.sold[k]++; c.cargo[k]--; }
    const cut = at === 'market' ? Math.round(got * g.gang.cut) : 0; got -= cut;
    if (!n) return 0;
    if (!c.cargo[k]) delete c.cargo[k];
    g.player.money += got; this.stats.income += got; g.sound.cash(); g.ui.toast(`ขาย${GOODS[k].name} ${n} ${GOODS[k].unit} ได้ ${baht(got)}`);
    if (cut) g.ui.toast(`ถูกหักค่าคุ้มครอง ${baht(cut)}`);
    this.ev('sell:' + k, n);
    return got;
  }

  /** Vehicles that can be loaded here, the best one first: driven, already loaded for the order, then the biggest. */
  carts(r = 26) {
    const g = this.g, p = g.player, o = this.order, cap = (c) => FLEET[c.kind]?.cap ?? 0, has = (c) => (o && cap(c) >= o.n ? c.cargo?.[o.k] ?? 0 : 0);
    return g.vehicles.filter((c) => cap(c) && !c.dead && !c.sunk && (c === p.car || (!c.driver && (c.own || c.cargo) && dist(c, p) < r))).sort((a, b) => (b === p.car) - (a === p.car) || has(b) - has(a) || cap(b) - cap(a) || dist(a, p) - dist(b, p));
  }

  loadPanel() {
    const g = this.g, L = this.carts(); let c = L[0];
    if (!c) { g.ui.toast('เอารถมาจอดหน้ายุ้งก่อน'); return; }
    for (const q of L) q.cargo ??= {};
    const other = (k) => L.reduce((n, q) => n + (q === c ? 0 : q.cargo[k] ?? 0), 0), take = (q, k, n) => { q.cargo[k] = (q.cargo[k] ?? 0) + n; if (!q.cargo[k]) delete q.cargo[k]; }, cap = () => FLEET[c.kind].cap;
    const mv = (k, n) => {
      if (n < 0) { n = Math.min(-n, c.cargo[k] ?? 0); take(c, k, -n); this.store[k] += n; g.sound.soft(); return; }
      n = Math.min(n, this.store[k] + other(k), cap() - sum(c.cargo)); if (n <= 0) { if (sum(c.cargo) >= cap()) g.ui.toast('รถเต็มแล้ว'); return; }
      const s = Math.min(n, this.store[k]); let m = n - s; this.store[k] -= s; take(c, k, n);
      for (const q of L) if (q !== c && m > 0) { const v = Math.min(m, q.cargo[k] ?? 0); take(q, k, -v); m -= v; }      // the barn first, then from the other vehicles here
      if (s) this.ev('load', s); g.sound.soft();
    };
    g.ui.list(() => ({ h: 'ยุ้งข้าว', sub: `บนรถ ${sum(c.cargo)}/${cap()} · ราคาที่เห็นคือราคาดีที่สุดวันนี้`, rows: [
      ...(L.length > 1 ? [{ t: FLEET[c.kind].name, d: `ขนได้ ${cap()} หน่วย · มีรถจอดอยู่ ${L.length} คัน`, b: [['เปลี่ยนคัน', () => { c = L[(L.indexOf(c) + 1) % L.length]; }]] }] : []),
      ...Object.keys(GOODS).filter((k) => this.store[k] || c.cargo[k] || other(k)).map((k) => ({ t: GOODS[k].name, d: `ในยุ้ง ${this.store[k]} · บนรถ ${c.cargo[k] ?? 0}${other(k) ? ` · รถคันอื่น ${other(k)}` : ''} · ${baht(Math.max(this.price(k, 'mill'), this.price(k, 'market')))}`, b: [['ลง', () => mv(k, -5), !c.cargo[k]], ['ขึ้น 5', () => mv(k, 5), !this.store[k] && !other(k)], ['ขึ้นหมด', () => mv(k, 999), !this.store[k] && !other(k)]] }))], none: 'ยุ้งว่างอยู่ เก็บเกี่ยวก่อนแล้วค่อยกลับมา' }));
  }

  sellPanel(at) {
    const g = this.g, p = g.player, want = (q) => [...Object.keys(BUYS[at]), ...(at === 'mill' ? ['paddy'] : [])].some((k) => q?.cargo?.[k]), near = g.vehicles.filter((q) => want(q) && !q.driver && !q.dead && !q.sunk && dist(q, p) < 26).sort((a, b) => dist(a, p) - dist(b, p))[0], own = this.cart(), c = want(own) ? own : near ?? own, cg = c?.cargo ?? {}, name = at === 'mill' ? 'โรงสีข้าวเฮงเจริญ' : 'ตลาดเจ้าพรหม';
    g.ui.list(() => {
      const rows = Object.keys(BUYS[at]).map((k) => { const n = cg[k] ?? 0, s = this.keep(k, n), m = n - s; return { t: `${GOODS[k].name} <b>${baht(this.price(k, at))}</b>`, d: `บนรถ ${n} ${GOODS[k].unit}${s && n ? ` · ใบสั่งซื้อต้องใช้ ${Math.min(s, n)}` : ''}`, b: [['ขาย 1', () => this.sell(c, k, 1, at), !n], s && m > 0 ? [`ขาย ${m}`, () => this.sell(c, k, m, at)] : ['ขายหมด', () => this.sell(c, k, 999, at), !n]] }; });
      const S = [{ h: 'ขาย', rows }];
      if (at === 'mill') {
        const n = Math.floor((cg.paddy ?? 0) / 2);
        S.push({ h: 'สีข้าว', rows: [{ t: 'ข้าวเปลือก 2 → ข้าวสาร 1', d: `ค่าสี ${baht(MILL_FEE)} ต่อกระสอบ · สีได้ ${n}`, b: [[`สีทั้งหมด ${baht(n * MILL_FEE)}`, () => { if (g.jobs.pay(n * MILL_FEE)) { cg.paddy -= n * 2; if (!cg.paddy) delete cg.paddy; cg.rice = (cg.rice ?? 0) + n; this.ev('mill', n); } }, !n]] }] });
        S.push({ h: 'พันธุ์พืชและปุ๋ย', rows: [...Object.entries(CROPS).map(([k, v]) => ({ t: `${v.name} <b>${baht(v.seed)}</b>`, d: `มี ${this.seeds[k]} · โต ${v.grow} ชม.${v.again ? ` เก็บซ้ำทุก ${v.again} ชม.` : ''}`, b: [[`ซื้อ ${v.seed > 100 ? 1 : 12}`, () => { const m = v.seed > 100 ? 1 : 12; if (g.jobs.pay(v.seed * m)) this.stock(k, m); }], ...(v.seed > 100 ? [['ซื้อ 6', () => { if (g.jobs.pay(v.seed * 6)) this.stock(k, 6); }]] : [])] })), { t: `ปุ๋ย <b>${baht(9)}</b>`, d: `มี ${this.fert} · โตไวขึ้น 30% ได้ผลเพิ่ม 1`, b: [['ซื้อ 12', () => { if (g.jobs.pay(108)) this.fert += 12; }]] }] });
        S.push({ h: 'เครื่องจักร', rows: Object.entries(UPS).map(([k, v]) => ({ t: `${v.name} <b>${baht(v.cost)}</b>`, d: v.d, b: [[this.up[k] ? 'มีแล้ว' : 'ซื้อ', () => { if (g.jobs.pay(v.cost)) this.buy(k); }, this.up[k]]] })) });
        if (this.debt > 0) S.push({ h: `หนี้คงเหลือ ${baht(this.debt)}`, rows: [{ t: 'คืนหนี้', d: 'คืนเท่าไรก็ได้ ไม่มีดอกเบี้ย', b: [1000, 5000, this.debt].map((n, i) => [i === 2 ? 'คืนหมด' : baht(n), () => { n = Math.min(n, this.debt); if (g.jobs.pay(n)) { this.debt -= n; this.check(); if (!this.debt) g.ui.big('หมดหนี้แล้ว', 'เถ้าแก่เฮงฉีกสัญญาทิ้งต่อหน้า'); } }]) }] });
      }
      return { h: name, sub: c ? `รถของคุณบรรทุก ${sum(cg)} หน่วย · ขายมากในวันเดียวราคาจะลด` : 'ยังไม่มีรถบรรทุกของอยู่ใกล้ ๆ', sec: S };
    });
  }

  /** New seeds; they are taken in hand when those in hand are used up. */
  stock(k, n) { if (!this.seeds[this.seed]) this.seed = k; this.seeds[k] += n; }

  buy(k) {
    this.up[k] = true;
    if (UPS[k].car) this.spawn(k);
    if (k === 'stall') this.stand();
    this.g.ui.toast(`ได้${UPS[k].name}แล้ว${UPS[k].car ? ' จอดอยู่ในลานบ้าน' : ''}`);
    this.check();
  }

  stand() { if (this.standO) return; const o = this.standO = { m: 'farmstand', x: this.place.stand.x, y: M.LAND, z: this.place.stand.z + 3, yaw: 0, i: M.items.length, lm: 'farm' }; M.items.push(o); this.g.world.add(o); }

  spawn(k) { const i = ['huakob', 'motorbike', 'pickup', 'tractor', 'harvester'].indexOf(k), c = new Vehicle(k, this.F.x - 11 + i * 5.2, this.F.z + (i > 2 ? 24 : 30), 0, FLEET[k].c?.[k === 'huakob' ? this.tuk : 0] ?? [1, 1, 1]); c.keep = c.own = true; this.g.vehicles.push(c); return c; }

  /** Colour of the tuk-tuk, 0-4. Until one is chosen it is yellow, and online every seat starts with another one. */
  get tuk() { return this.hue ?? this.seat % TUK.length; }
  set tuk(i) { this.hue = TUK[i] ? i : undefined; for (const c of this.g.vehicles) if (c.own && c.kind === 'huakob' && !c.dead) c.c = FLEET.huakob.c[this.tuk]; }

  setHouse(n) {
    this.house = n; this.build(this.homeO, n);
  }

  build(o, n) {
    const g = this.g, d = g.phys.damaged.get(o);
    if (d) g.destroy.forget(d);
    if (o.m === HOUSES[n].m) return;
    g.world.remove(o); o.m = HOUSES[n].m; g.world.insert(o);
  }

  homePanel() {
    const g = this.g, n = HOUSES[this.house + 1];
    g.ui.list(() => ({ h: `บ้าน: ${HOUSES[this.house].name}`, sub: `ฐานะ ${this.rank} · ทรัพย์สินสุทธิ ${baht(this.wealth)}${this.debt ? ` · หนี้ ${baht(this.debt)}` : ''}`, rows: [
      ...(g.net ? [{ t: 'นั่งพักที่บ้าน', d: 'แรงค่อย ๆ กลับมาใน 20 วินาที เวลาเดินตามปกติ เพราะทุกคนใช้เวลาเดียวกัน', b: [['พัก', () => { g.ui.close(); this.rest = { x: g.player.x, z: g.player.z }; g.ui.toast('กำลังนั่งพัก ขยับตัวเพื่อเลิกพัก'); }], ['บันทึก', () => { g.save(); g.ui.toast('บันทึกแล้ว'); }]] }] : [{ t: 'นอนพักถึงเช้า', d: 'พืชที่มีน้ำจะโตต่อ และบันทึกเกม', b: [['นอน', () => { g.ui.close(); g.jobs.sleep(); }]] }]),
      { t: 'กินข้าวฝีมือยาย', d: this.fed === g.day ? 'วันนี้กินแล้ว' : 'อิ่มท้องและมีแรง วันละครั้ง', b: [['กิน', () => { this.fed = g.day; g.player.food = 100; g.player.energy = Math.min(100, g.player.energy + 35); }, this.fed === g.day]] },
      ...(n ? [{ t: `สร้าง${n.name} <b>${baht(n.cost)}</b>`, d: 'บ้านหลังใหม่แทนหลังเดิม', b: [['สร้าง', () => { if (this.q < QUESTS.length && this.house === 0 && this.debt > 0) { g.ui.toast('คืนหนี้ให้หมดก่อนค่อยสร้างบ้าน'); return; } if (g.jobs.pay(n.cost)) { g.ui.close(); g.ui.fade(() => { this.setHouse(this.house + 1); this.check(); g.ui.big(n.name, 'บ้านหลังใหม่ของครอบครัว'); }); } }]] }] : []),
    ] }));
  }

  // ---------------------------------------------------------------- orders
  newOrders(day) {
    const S = M.items.filter((o) => ['store', 'shop3', 'shop4', 'shopwood', 'policestation', 'school', 'station'].includes(o.m) && M.inIsland(o.x, o.z)), K = Object.keys(GOODS).filter((k) => k !== 'paddy');
    const know = K.filter((k) => k === 'rice' || (k === 'melon') || this.seeds[k] || this.store[k] || this.tiles.some((t) => t.c && CROPS[t.c].good === k)), W = ['ร้านข้าวแกงป้าศรี', 'ร้านก๋วยเตี๋ยวเรือ', 'ร้านน้ำปั่นหน้าวัด', 'ครัวโรงเรียน', 'ร้านขนมสายไหม', 'ร้านอาหารริมน้ำ'];
    this.orders = [0, 1, 2].map((i) => { const h = (n) => hash2(day * 17 + i * 5, n), o = S[Math.floor(h(1) * S.length)], k = know[Math.floor(h(2) * know.length)], n = 4 + Math.floor(h(3) * (k === 'durian' ? 4 : 7)), r = nearestRoad(o.x, o.z), p = M.along(r.e, r.s); return { id: day * 10 + i, who: W[(Math.floor(hash2(day * 17, 4) * W.length) + i) % W.length], k, n, pay: Math.round(GOODS[k].price * n * (1.35 + .3 * h(5)) / 10) * 10, x: p[0], z: p[1], by: day + 2, at: M.place(o.x, o.z) }; });
    if (this.order) this.orders = [this.order, ...this.orders.filter((o) => o.id !== this.order.id && o.who !== this.order.who)].slice(0, 3);      // the accepted one stays on the board
  }

  boardPanel() {
    const g = this.g;
    g.ui.list(() => ({ h: 'ใบสั่งซื้อวันนี้', sub: 'รับได้ทีละใบ ขนของขึ้นรถแล้วไปส่งตามหมุด', rows: this.orders.map((o) => ({ t: `${o.who} <b>${baht(o.pay)}</b>`, d: `${GOODS[o.k].name} ${o.n} ${GOODS[o.k].unit} · ${o.at} · ภายในวันที่ ${o.by} · มีแล้ว ${Math.min(o.n, this.have(o.k))}/${o.n}`, b: [[this.order?.id === o.id ? 'ยกเลิก' : 'รับ', () => { this.order = this.order?.id === o.id ? null : o; }]] })), none: 'วันนี้ส่งครบแล้ว พรุ่งนี้มาดูใหม่' }));
  }

  // ---------------------------------------------------------------- story
  /** Another room has another calendar: new orders, and grandma cooks again. */
  today() { const g = this.g; this.order = null; this.fed = 0; this.day = g.day; this.newOrders(g.day); }

  get quest() { return QUESTS[this.q]; }

  ev(e, n) {
    if (e.startsWith('plant:') && TREE.includes(e.slice(6))) this.ev('plant:tree', n);
    if (e.startsWith('sell:') && TREE.includes(e.slice(5))) this.ev('sell:tree', n);
    if (e.startsWith('sell:')) this.g.hens?.ev(e, n);
    if (!this.on || !this.quest) return;
    for (const [i, o] of this.quest.go.entries()) if (o.e === e) this.prog[i] = Math.min(o.n, (this.prog[i] ?? 0) + n);
    this.check();
  }

  state(k) { return { plots: M.plots.filter((p) => p.own).length, paid: DEBT - this.debt, machine: this.up.pump || this.up.tractor ? 1 : 0, house: this.house, wealth: Math.max(0, Math.round(this.wealth)) }[k]; }

  goals() { return this.quest?.go.map((o, i) => ({ t: o.t, n: o.n, v: Math.min(o.n, o.is ? this.state(o.is) : this.prog[i] ?? 0) })) ?? []; }

  check() {
    const q = this.quest, g = this.g;
    if (!this.on || !q || this.goals().some((o) => o.v < o.n)) return;
    this.on = false; this.prog = {}; this.q++;
    g.player.money += q.pay;
    const nx = this.quest;
    g.sound.good(); g.ui.big(q.t, `สำเร็จ +${baht(q.pay)}${nx ? ` · ต่อไปคุยกับ${FOLK[nx.by].name}` : ''}`);
    if (q.end) g.after(3, () => g.ui.talk(FOLK[q.by].name, q.end));
  }

  /** Rain and the pump water too: the quest must not wait for dry ground. */
  soak() {
    const i = this.on && this.quest ? this.quest.go.findIndex((o) => o.e === 'water') : -1; if (i < 0) return;
    this.prog[i] = Math.min(this.quest.go[i].n, Math.max(this.prog[i] ?? 0, this.tiles.filter((t) => t.p.own && t.c && t.w >= .45).length));
  }

  /** A vehicle of ours that burnt out or sank comes back to the yard after a while: without one nothing can be sold. */
  replace() {
    const g = this.g;
    for (const k of ['huakob', ...Object.keys(this.up).filter((u) => UPS[u].car)]) {
      const L = g.vehicles.filter((c) => c.own && c.kind === k); if (!L.length || L.some((c) => !c.dead && !c.sunk)) continue;
      if ((L[0].lost = (L[0].lost ?? 0) + 1) < 20) continue;
      for (const c of L) c.own = c.keep = false;
      this.spawn(k); g.ui.toast(`${FLEET[k].name}คันใหม่จอดอยู่ในลานบ้านแล้ว`);
    }
  }

  /** Talk to somebody: next chapter, or small talk. */
  meet(k) {
    if (k === 'chan') { this.g.hens.meet(); return; }
    const g = this.g, d = FOLK[k], q = this.quest;
    this.folk[k].play('Wai');
    if (q && !this.on && q.by === k) {
      g.ui.talk(d.name, q.say, () => {
        this.on = true; this.prog = {};
        for (const [w, o] of Object.entries(q.give ?? {})) for (const s in o) this[w === 'seed' ? 'seeds' : w][s] += o[s];
        if (q.give?.seed) this.seed = Object.keys(q.give.seed)[0];
        g.ui.big(q.t, `บทที่ ${this.q + 1} จาก ${QUESTS.length}`); if (q.tip) g.after(3, () => g.ui.toast(q.tip));
        this.check();
      });
      return;
    }
    if (g.gang.meet(k)) return;
    const say = g.net && k === 'kaew' ? d.idle.slice(0, 2) : d.idle;      // no talk of sleeping where nobody can sleep
    g.ui.talk(d.name, [say[Math.floor(Math.random() * say.length)]], k === 'heng' ? () => this.sellPanel('mill') : k === 'noi' ? () => this.sellPanel('market') : k === 'yai' ? () => this.boardPanel() : k === 'chat' ? () => g.gang.shop() : k === 'dao' && !g.gang.quest ? () => g.gang.bountyPanel() : null);
  }

  /** The vehicle with n of k on it: the one that is driven, or one that stands near. */
  carrier(k, n) { const p = this.g.player, has = (c) => (c?.cargo?.[k] ?? 0) >= n && !c.dead && !c.sunk; return has(p.car) ? p.car : this.g.vehicles.filter((c) => has(c) && !c.driver && dist(c, p) < 26).sort((a, b) => dist(a, p) - dist(b, p))[0] ?? null; }

  /** To the barn, by way of the vehicle when that stands somewhere else. */
  toBarn(t, n = 8) {
    const g = this.g, p = g.player, B = this.place.barn, big = (c) => (FLEET[c?.kind]?.cap ?? 0) >= n, L = g.vehicles.filter((c) => c.own && big(c) && !c.driver && !c.dead && !c.sunk).sort((a, b) => dist(a, p) - dist(b, p));
    if (big(p.car) || !L.length || L.some((c) => dist(c, B) < 24)) return { x: B.x, z: B.z, r: 5, t };
    return { x: L[0].x, z: L[0].z, r: 3, t: 'ไปเอารถมาจอดหน้ายุ้ง' };
  }

  /** Where the goods K are, and the way to take them to the place at: {x, z, r, t: what to do there}. null = there are none. min = fewer than that are of no use. */
  haul(K, at, t, min = 1) {
    const g = this.g, p = g.player, has = (c) => K.some((k) => (c[k] ?? 0) >= min), L = g.vehicles.filter((c) => c.cargo && has(c.cargo) && !c.dead && !c.sunk && (!c.driver || c === p.car)), n = K.length > 1 ? 'ผลไม้' : GOODS[K[0]].name;
    const c = L.includes(p.car) ? p.car : L.sort((a, b) => dist(a, p) - dist(b, p))[0];
    if (c) return c === p.car || c === this.cart() || dist(c, at) < 20 ? { x: at.x, z: at.z, r: 6, t } : { x: c.x, z: c.z, r: 3, t: `ไปที่รถที่บรรทุก${n}` };      // also a car that was parked far away
    return has(this.store) ? this.toBarn(`ขน${n}ขึ้นรถที่ยุ้ง`) : null;
  }

  /** The nearest own tile for which f holds. */
  spot(f, t) { const p = this.g.player; let b = null, m = 1e9; for (const q of this.tiles) if (q.p.own && f(q)) { const d = dist(q, p); if (d < m) { m = d; b = q; } } return b && { x: b.x, z: b.z, r: 1.7, t }; }

  /** Nothing in stock: the next thing to do on the field until there is some of K. */
  grow(K) {
    if (K[0] === 'egg' || K[0] === 'hen') return this.g.hens.grow(K[0]);
    const P = this.place, ours = (k) => K.includes(CROPS[k].good), n = K.length > 1 ? 'ผลไม้' : CROPS[Object.keys(CROPS).find(ours)].name, mine = (q) => q.c && ours(q.c);
    const now = this.spot((q) => mine(q) && this.ripe(q), `เก็บเกี่ยว${n}ที่สุกแล้ว`) ?? (this.up.pump ? null : this.spot((q) => mine(q) && q.w < .45, `รดน้ำ${n}`));
    if (now) return now;
    if (this.tiles.some((q) => q.p.own && mine(q))) return { x: P.home.x, z: P.home.z, r: 2, t: this.g.net ? `รอให้${n}สุก` : `นอนรอให้${n}สุก` };
    return this.sow(Object.keys(CROPS).filter(ours), n);
  }

  /** Get one of the plants S into the ground. */
  sow(S, n) {
    const P = this.place, s = S.includes(this.seed) && this.seeds[this.seed] > 0 ? this.seed : S.find((k) => this.seeds[k] > 0);
    if (!s) return { x: P.mill.x, z: P.mill.z, r: 5, t: `ซื้อพันธุ์${n}ที่โรงสี` };
    const at = this.spot((q) => q.till && !q.c, `${this.seed === s ? '' : 'เลือกพันธุ์แล้ว'}ปลูก${CROPS[s].name}`); if (at) return { ...at, seed: s };
    return this.spot((q) => !q.till, `ไถดินเพื่อปลูก${n}`) ?? this.spot((q) => this.ripe(q), 'เก็บเกี่ยวแปลงที่สุกก่อน') ?? { x: P.home.x, z: P.home.z, r: 2, t: this.g.net ? 'รอให้พืชในแปลงสุก' : 'นอนรอให้พืชในแปลงสุก' };
  }

  /** How many of k there are: in the barn and on vehicles. */
  have(k) { return this.g.vehicles.reduce((n, c) => n + (c.dead || c.sunk || (c.driver && c !== this.g.player.car) ? 0 : c.cargo?.[k] ?? 0), this.store[k] ?? 0); }

  /** The order that was accepted: the next step until the goods are there. */
  get errand() {
    const o = this.order; if (!o) return null;
    const g = this.g, n = GOODS[o.k].name, go = this.haul([o.k], o, `ส่งของให้${o.who}`, o.n), miss = o.n - this.have(o.k);
    if (go) return go;
    if (miss <= 0) {                                                              // some here, some there
      const B = this.place.barn, p = g.player, away = g.vehicles.find((c) => c.cargo?.[o.k] && !c.driver && !c.dead && !c.sunk && dist(c, B) > 24), c = this.carts()[0];
      if (p.car?.cargo?.[o.k] && dist(p.car, B) > 24) return { ...B, r: 5, t: `รวม${n}ให้ครบ ${o.n} บนรถที่ยุ้ง` };
      if (away && !p.car?.cargo?.[o.k]) return { x: away.x, z: away.z, r: 3, t: `ไปที่รถที่บรรทุก${n}` };
      return this.toBarn(c && FLEET[c.kind].cap >= o.n && FLEET[c.kind].cap - sum(c.cargo ?? {}) + (c.cargo?.[o.k] ?? 0) < o.n ? `ลงของอื่นที่ยุ้งก่อน แล้วขน${n}ขึ้นรถ` : `รวม${n}ให้ครบ ${o.n} บนรถที่ยุ้ง`, o.n);
    }
    if (o.k !== 'rice') return this.grow([o.k]);
    if (this.have('paddy') < miss * 2) return this.grow(['paddy']);
    const c = this.carts()[0], full = c && FLEET[c.kind].cap - sum(c.cargo ?? {}) < 2 && (c.cargo?.paddy ?? 0) < 2;
    return full ? this.toBarn('ลงของที่ยุ้งก่อน แล้วขนข้าวเปลือกขึ้นรถ') : this.haul(['paddy'], this.place.mill, 'สีข้าวเป็นข้าวสารที่โรงสี', 2) ?? this.toBarn('ขนข้าวเปลือกขึ้นรถที่ยุ้ง');
  }

  /** The accepted order needs the same goods and there are not more of them than it takes: it has a date, so it goes before the market. */
  first(K) { const o = this.order; return !!o && K.includes(o.k) && this.have(o.k) <= o.n; }

  /** The story asks for just what the order asks for: one task, one card. */
  get same() { const e = this.on && this.errand, m = e && this.mark; return !!m && (m.t ?? m.n) === e.t && dist(m, e) < .1 && /^(order|sell)/.test(this.quest.go[this.goals().findIndex((o) => o.v < o.n)]?.e); }

  /** How many of the cg units of k in one place must stay for the order. */
  keep(k, cg) { const o = this.order, n = !o ? 0 : o.k === k ? o.n : o.k === 'rice' && k === 'paddy' ? 2 * Math.max(0, o.n - this.have('rice')) : 0; return Math.max(0, n - this.have(k) + cg); }

  /** The market or the mill of a selling quest while there is still something else to do first: a second target of the navigator. */
  get goal() {
    const o = this.on && this.quest?.go[this.goals().findIndex((q) => q.v < q.n)], m = this.mark; if (!o?.e?.startsWith('sell') || !m || this.same) return null;
    const mill = o.e === 'sell:paddy', at = mill ? this.place.mill : this.place.market;
    return dist(at, m) < 1 ? null : { x: at.x, z: at.z, r: 6, t: mill ? 'โรงสี' : 'ตลาดเจ้าพรหม' };
  }

  /** Where the story goes on: {x, z, r, t or n: what to do there}. t also stands on the quest card. */
  get mark() {
    const q = this.quest, P = this.place, r = (p, rad, n) => ({ x: p.x, z: p.z, r: rad, n });
    if (!q) return null;
    if (!this.on) return r(this.folk[q.by], 1.6, `คุยกับ${FOLK[q.by].name}`);
    const i = this.goals().findIndex((o) => o.v < o.n), o = q.go[i] ?? q.go[0], e = o.e ?? o.is, say = (m) => m && { x: m.x, z: m.z, r: m.r, n: m.t, seed: m.seed };
    if (e === 'till') return say(this.spot((t) => !t.till, 'ไถดิน') ?? this.sow(Object.keys(CROPS), 'พืช'));
    if (e.startsWith('plant')) { const k = e.slice(6); return say(k === 'tree' ? this.sow(TREE, 'ผลไม้') : this.sow([k], CROPS[k].name)); }
    if (e === 'water') return say(this.spot((t) => t.c && t.w < .45, 'รดน้ำ') ?? this.sow(Object.keys(CROPS), 'พืช'));
    if (e === 'fert') return say(!this.fert ? { ...P.mill, r: 5, t: 'ซื้อปุ๋ยที่โรงสี' } : this.spot((t) => t.c && !t.f && !this.ripe(t), 'ใส่ปุ๋ย') ?? this.sow(Object.keys(CROPS), 'พืช'));
    if (e.startsWith('harvest')) return this.grow([CROPS[e.slice(8)].good]);
    if (e === 'load') return say(sum(this.store) || this.have('paddy') ? this.toBarn('ขนข้าวขึ้นรถ') : this.grow(['paddy']));
    if (e === 'mill') return this.haul(['paddy'], P.mill, 'สีข้าวที่โรงสี', 2) ?? this.grow(['paddy']);
    if (e.startsWith('sell')) {
      const k = e.slice(5), K = k === 'tree' ? TREE : [k], n = k === 'tree' ? 'ผลไม้' : GOODS[k].name;
      if (this.first(K)) return this.errand;
      return this.haul(K, k === 'paddy' ? P.mill : P.market, `ขาย${n}ที่${k === 'paddy' ? 'โรงสี' : 'ตลาดเจ้าพรหม'}`) ?? (k === 'rice' ? this.haul(['paddy'], P.mill, 'สีข้าวเป็นข้าวสารที่โรงสี', 2) ?? this.grow(['paddy']) : this.grow(K));
    }
    if (e === 'order') return this.order ? say(this.errand) : r(P.board, 2.4, 'รับใบสั่งซื้อที่ป้าย');
    if (e === 'plots') { const s = M.plots.find((p) => !p.own); return s ? r({ x: s.x, z: s.z + 4 }, 2, 'ซื้อที่นาแปลงใหม่') : null; }
    if (e === 'paid') return r(P.mill, 5, 'คืนหนี้ที่โรงสี');
    if (e === 'machine') return r(P.mill, 5, 'ซื้อเครื่องจักรที่โรงสี');
    return r(P.home, 2, e === 'house' ? 'สร้างบ้านที่บ้านไร่' : 'ดูฐานะที่บ้านไร่');
  }

  /** The accepted order on the quest card. */
  get task() {
    const o = this.order; if (!o) return '';
    return `<b>ส่ง${GOODS[o.k].name} ${o.n} ${GOODS[o.k].unit}</b><br>${o.who} · ${o.at}<br>· มีแล้ว ${Math.min(o.n, this.have(o.k))}/${o.n} · ภายในวันที่ ${o.by}<br><i>➜ ${this.errand.t}</i>`;
  }

  get status() {
    const q = this.quest;
    if (!q) return '';
    if (!this.on) return `<b>${q.t}</b><br>คุยกับ${FOLK[q.by].name}`;
    const L = this.same && this.task.replace(/<\/?b>/g, '');
    return `<b>${q.t}</b>${this.goals().map((g) => `<br>${g.v >= g.n ? '✓' : '·'} ${g.t}${g.n > 1 ? ` ${g.v.toLocaleString('th-TH')}/${g.n.toLocaleString('th-TH')}` : ''}`).join('')}${L ? `<br>${L}` : this.mark?.t ? `<br><i>➜ ${this.mark.t}</i>` : ''}`;
  }

  get wealth() { const own = M.plots.filter((p) => p.own).length; let v = this.g.player.money - this.debt + own * 1400; for (const k in this.up) v += UPS[k].cost * .8; for (let i = 1; i <= this.house; i++) v += HOUSES[i].cost; for (const k in this.store) v += this.store[k] * GOODS[k].price * .7; return v; }

  get rank() { const w = this.wealth; return RANKS.filter(([n]) => w >= n).at(-1)[1]; }

  // ---------------------------------------------------------------- every frame
  action() {
    const g = this.g, p = g.player, P = this.place, car = p.car, slow = !car || Math.abs(car.v) < 2.5;
    if (!car) { const h = g.hens.action(p); if (h && h.d < dist(this.folk.chan, p)) return h; }
    if (!car) for (const k in this.folk) if (dist(this.folk[k], p) < 2.3) return { label: `คุยกับ${this.folk[k].name}`, run: () => this.meet(k) };
    if (!slow) return null;
    const o = this.order, c = car ?? null;
    if (o && dist(o, p) < 13 && this.carrier(o.k, o.n)) return { label: `ส่ง${GOODS[o.k].name} ${o.n} ${GOODS[o.k].unit}`, run: () => { const q = this.carrier(o.k, o.n); if (!q) return; q.cargo[o.k] -= o.n; if (!q.cargo[o.k]) delete q.cargo[o.k]; this.orders = this.orders.filter((s) => s !== o); this.order = null; this.stats.orders++; this.stats.income += o.pay; g.jobs.earn(o.pay, `${o.who}ได้รับของแล้ว`); this.ev('order', 1); } };
    if (dist(P.barn, p) < (c ? 13 : 5.5)) return { label: 'ขนของขึ้น–ลงรถ', run: () => this.loadPanel() };
    if (dist(P.mill, p) < (c ? 17 : 9)) return { label: 'ซื้อขายที่โรงสี', run: () => this.sellPanel('mill') };
    if (dist(P.market, p) < (c ? 20 : 7)) return { label: 'ขายของที่ตลาด', run: () => this.sellPanel('market') };
    if (c) return null;
    if (dist(P.home, p) < 3.2) return { label: 'เข้าบ้าน', run: () => this.homePanel() };
    if (dist(P.board, p) < 2.6) return { label: 'ดูใบสั่งซื้อ', run: () => this.boardPanel() };
    const s = M.plots.find((q) => !q.own && Math.abs(q.x - p.x) < 6.5 && Math.abs(q.z - p.z) < 5.5);
    if (s) { const n = landCost(this.state('plots')); return { label: `ซื้อที่นาแปลงนี้ ${baht(n)}`, run: () => { if (g.jobs.pay(n)) { s.own = true; g.world.gc?.clear(); g.world.lc?.clear(); g.ui.big('ที่นาแปลงใหม่', `รวม ${this.state('plots')} แปลง`); this.check(); } } }; }
    const t = this.tileNear(p);
    return t ? this.work(t) : g.net ? g.online.lend() : null;
  }

  get here() { const p = this.g.player; return Math.abs(p.x - this.F.x) < M.farm.w / 2 + 6 && Math.abs(p.z - this.F.z) < M.farm.d / 2 + 6; }

  seedPanel() {
    const g = this.g;
    g.ui.list(() => ({ h: 'เลือกพันธุ์พืช', sub: `ปุ๋ย ${this.fert} · ใส่ให้เองเมื่อมี`, rows: Object.entries(CROPS).map(([k, v]) => ({ t: v.name, d: `มี ${this.seeds[k]} · โต ${v.grow} ชม. · ขาย ${baht(GOODS[v.good].price)}`, b: [[this.seed === k ? 'เลือกอยู่' : 'เลือก', () => { this.seed = k; this.picked = true; g.ui.close(); }, this.seed === k]] })) }));
  }

  update(dt) {
    const g = this.g, p = g.player;
    this.t += g.net ? g.gone : dt / 60;                           // online the clock of the room also runs while a menu is open
    if (this.rest) { if (dist(this.rest, p) > .6 || p.car || p.down > 0) this.rest = null; else if ((p.energy = Math.min(100, p.energy + dt * 5)) >= 100) { this.rest = null; g.ui.toast('หายเหนื่อยแล้ว'); } }
    if (this.t > .012) { this.pass(this.t, g.weather.rain); this.t = 0; }
    if (this.day !== g.day) { if (this.day !== undefined) { if (this.order && this.order.by < g.day) { this.order = null; g.ui.toast('ใบสั่งซื้อหมดเวลาแล้ว'); } this.newOrders(g.day); } this.day = g.day; }
    for (const k in this.folk) { const q = this.folk[k], d = dist(q, p); if (d > 200 || k === 'chan') continue; q.tick(dt); if (q.clip !== 'Wai' || q.done()) q.play(k === 'som' && d > 7 ? 'Hoe' : k === 'noi' && d > 6 ? 'Work' : 'Idle'); if (k === 'som' && q.clip === 'Hoe' && q.done()) q.t = 0; const a = d < 6 ? Math.atan2(p.x - q.x, p.z - q.z) : q.home; q.yaw += Math.atan2(Math.sin(a - q.yaw), Math.cos(a - q.yaw)) * Math.min(1, dt * 5); q.y = g.phys.floor(q.x, q.z, 2.6, .5); }
    if ((this.ckT = (this.ckT ?? 0) - dt) < 0) { this.ckT = 1; this.soak(); this.check(); this.replace(); }
    const c = p.car;
    if (c && this.here && Math.abs(c.v) > .3 && (c.kind === 'tractor' || c.kind === 'harvester')) {
      const T = c.kind === 'tractor', o = T ? -1.8 : 2.4, x = c.x + Math.sin(c.yaw) * o, z = c.z + Math.cos(c.yaw) * o;
      for (const t of this.tiles) if (t.p.own && Math.abs(t.x - x) < 1.9 && Math.abs(t.z - z) < 1.9) { if (T ? !t.till : t.c === 'rice' && this.ripe(t)) this.done(t, T ? 'till' : 'reap', 'machine'); }
    }
  }

  draw(w, cx, cz) {
    const D = w.detail;
    for (const k in this.folk) this.folk[k].draw(w, cx, cz, D);
    for (let k = 0; k < this.lots.length; k++) if (Math.hypot(M.steads[k].x - cx, M.steads[k].z - cz) < (k === this.seat ? 280 : 190)) this.plant(w, cx, cz, k);
  }

  plant(w, cx, cz, k) {
    const Y = M.LAND, D = w.detail;
    for (const p of M.land[k]) {
      if (!p.own) { if (k === this.seat) w.batch('forsale', 0).push(mat(p.x, Y, p.z + 4.3, 0)); continue; }
      const d = Math.hypot(p.x - cx, p.z - cz), l = d < w.hi * .5 ? w.near1('bund', d) : d < 50 * D ? 0 : 1, b = w.batch('bund', l);
      for (let i = 0; i < 4; i++) for (const s of [-1, 1]) b.push(mat(p.x + (i - 1.5) * 3.08, Y - .02, p.z + s * 4.85, 0));
      for (let i = 0; i < 3; i++) for (const s of [-1, 1]) b.push(mat(p.x + s * 6.35, Y - .02, p.z + (i - 1) * 3.1, Math.PI / 2));
    }
    for (const t of this.lots[k]) {
      if (!t.till) continue;
      const d = Math.hypot(t.x - cx, t.z - cz), l = d < w.hi * .45 ? 'h' : d < 24 * D ? 0 : 1;
      w.batch('bed', l).push(mat(t.x, Y - .03, t.z, 0), WETC.map((v, i) => DRYC[i] + (v - DRYC[i]) * clamp(t.w * 1.6, 0, 1)));
      if (!t.c) continue;
      const c = CROPS[t.c];
      if (c.wet && t.w > .25) w.batch('flood', 0).push(mat(t.x, Y - .045, t.z, 0));
      const s = c.m + this.stage(t), k = .8 + .2 * Math.min(1, t.g / c.grow), e = mat(t.x, Y + .04, t.z, t.yaw);
      for (let i = 0; i < 11; i++) if (i % 4 < 3) e[i] *= k;
      w.batch(s, l)?.push(e, t.f ? [1, 1, 1] : undefined);
    }
  }

  // ---------------------------------------------------------------- save
  save() {
    const st = { ...this.store };
    for (const c of this.g.vehicles) if (c.cargo && !c.dead) for (const k in c.cargo) st[k] += c.cargo[k];
    return { own: M.plots.map((p) => +p.own), tiles: this.tiles.map((t) => (t.till ? [t.c ? Object.keys(CROPS).indexOf(t.c) + 1 : 0, +t.g.toFixed(2), +t.w.toFixed(2), t.f] : 0)), store: st, seeds: this.seeds, fert: this.fert, seed: this.seed, debt: this.debt, up: this.up, house: this.house, q: this.q, on: this.on, prog: this.prog, sold: this.sold, orders: this.orders, order: this.order?.id, stats: this.stats, fed: this.fed, tuk: this.hue, hens: this.g.hens?.save() };
  }

  load(S) {
    if (!S) return;
    for (const k of ['fert', 'seed', 'debt', 'up', 'q', 'on', 'prog', 'orders', 'stats', 'fed']) this[k] = S[k];
    this.tuk = S.tuk;
    for (const k of ['store', 'seeds', 'sold']) Object.assign(this[k], S[k]);
    M.plots.forEach((p, i) => { p.own = !!S.own[i]; });
    S.tiles.forEach((v, i) => { const t = this.tiles[i]; if (v) Object.assign(t, { till: true, c: v[0] ? Object.keys(CROPS)[v[0] - 1] : null, g: v[1], w: v[2], f: v[3] }); });
    this.order = this.orders.find((o) => o.id === S.order) ?? null;
    this.setHouse(S.house);
    if (this.up.stall) this.stand();
    for (const k in this.up) if (UPS[k].car) this.spawn(k);
    this.g.hens?.load(S.hens);
    this.day = this.g.day;
  }
}
