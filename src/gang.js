// The gang: story, places, opponents, evidence, and the gun shop with its shooting range.
import { CARRY, SORT } from './arms.js';
import { A } from './assets.js';
import { mul, Person, turn } from './actors.js';
import { baht } from './farm.js';
import { FOLK } from './farmdata.js';
import { BOSS, BOUNTY, CUT, DARK, FROM, GANG, PEOPLE, SITES } from './gangdata.js';
import { GUNS, LICENCE, shootAt, VEST } from './guns.js';
import * as M from './map.js';
import { gunAt } from './grip.js';
import { gunIcon } from './ui.js';
import { lin, mat } from './util.js';

const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z), LAY = [1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0];
Object.assign(FOLK, PEOPLE);

export class Thug extends Person {
  constructor(kind, p, gun, boss) {
    super(kind, p.x, p.z, p.yaw ?? 0);
    Object.assign(this, { y: p.y, gun, boss, hp: boss ? 240 : gun ? 80 : 60, home: { x: p.x, z: p.z }, mood: 'idle', cool: 1 + Math.random(), stun: 0, sideT: 0, side: 1, pitch: 0, aim: false });
    if (gun) { const L = CARRY[gun]; this.arm = L[Math.floor(Math.random() * L.length)]; }
    this.shirt = lin(boss ? 0xf0ece0 : [0x17181b, 0x2a1418, 0x1d2226][Math.floor(Math.random() * 3)]); this.pants = lin(boss ? 0xe6e0d0 : 0x14161a);
  }

  wield() { return this.gun && this.hp > 0 ? { id: this.arm ?? this.gun, aim: this.aim, pitch: this.pitch, load: 0 } : null; }

  gunMat() { return gunAt(this); }

  gear(w) {
    if (this.hp <= 0) return;
    if (this.gun) w.hand(this.arm ?? this.gun, Math.hypot(this.x - w.eye.x, this.z - w.eye.z))?.push(this.gunMat()); else { const J = A.joints.hand_r; w.batch('bat', 0).push(this.held('hand_r', [...LAY, J[0] - .10, J[1] - .035, J[2] + .02, 1])); }
  }
}

export class Gang {
  data = SITES;

  constructor(g) {
    this.g = g; this.q = 0; this.on = false; this.prog = {}; this.took = []; this.thugs = []; this.bounty = null; this.stats = { down: 0, bounty: 0 }; this.lanes = [];
    const P = g.farm.place, S = M.dark, yard = (p) => ({ x: p.x, z: p.z, y: M.LAND, yaw: 0 });
    this.at = { farm: yard(P.home), market: yard(P.market), loan: S.loan, depot: S.depot, den: S.den, pier: S.pier };
    this.shopO = S.gunshop;
    const ps = M.items.find((o) => o.m === 'policestation'), add = (k, p, yaw) => { const d = PEOPLE[k], q = new Person(d.kind, p.x, p.z, yaw); q.y = p.y; q.hair = lin(d.hair); q.shirt = lin(d.shirt); q.id = k; q.name = d.name; q.home = yaw; q.keep = true; g.farm.folk[k] = q; };
    add('dao', this.spot(ps, 3.4, A.models.policestation.max[2] + 1.6), ps.yaw);
    add('chat', this.spot(this.shopO, -1.1, -3.85), this.shopO.yaw);
    this.desk = this.spot(this.shopO, -2.2, -2.1);
    this.lanes = [1.1, 3, 4.9, 6.8].map((u) => ({ ...this.spot(this.shopO, u, -4.5), yaw: this.shopO.yaw, down: 0 }));
  }

  /** Point u to the right and v to the front of a building. */
  spot(o, u, v, h = .2) { const c = Math.cos(o.yaw), s = Math.sin(o.yaw), m = A.models[o.m]; return { x: o.x + u * c + v * s, z: o.z - u * s + v * c, y: o.y + (m && u > m.min[0] && u < m.max[0] && v > m.min[2] && v < m.max[2] ? h : 0), yaw: o.yaw }; }

  // ---------------------------------------------------------------- shooting range and shop
  local(p) { const o = this.shopO, c = Math.cos(o.yaw), s = Math.sin(o.yaw), x = p.x - o.x, z = p.z - o.z; return [x * c - z * s, x * s + z * c]; }

  inRange(p) { const [u, v] = this.local(p); return u > 0 && u < 7.9 && Math.abs(v) < 6 && !this.g.phys.damaged.has(this.shopO); }

  targets() { return dist(this.shopO, this.g.player) < 40 ? this.lanes : []; }

  knockTarget(t) { t.down = 1.3; this.g.sound.ding(); this.ev('range', 1); }

  shop() {
    const g = this.g, p = g.player;
    g.ui.list(() => ({ h: 'ร้านปืนลุงชาติ', sub: p.licence ? 'มีใบอนุญาตแล้ว · สนามซ้อมอยู่ประตูข้าง กระสุนซ้อมฟรี' : 'ต้องมีใบอนุญาตก่อนซื้อปืน ตำรวจต้องไม่ตามตัวอยู่', sec: [
      ...(p.licence ? [] : [{ h: 'ใบอนุญาต', rows: [{ t: `ใบอนุญาตมีและใช้ปืน <b>${baht(LICENCE)}</b>`, d: 'ยื่นเรื่องและตรวจประวัติที่ร้านได้เลย', b: [['ขอใบอนุญาต', () => { if (g.heat >= 1) { g.ui.toast('ตำรวจตามตัวอยู่ ลุงออกใบให้ไม่ได้'); return; } if (g.jobs.pay(LICENCE)) p.licence = true; }]] }] }]),
      { h: 'กระสุนและเกราะ', rows: [...Object.entries(GUNS).filter(([k]) => p.guns[k].own).map(([k, G]) => ({ t: `กระสุน${G.no ? ' ' : ''}${G.name} ${G.box} นัด <b>${baht(G.boxCost)}</b>`, d: `มี ${p.guns[k].mag + p.ammo[k]} นัด`, b: [['ซื้อ', () => { if (g.jobs.pay(G.boxCost)) p.ammo[k] += G.box; }], ['ซื้อ 5', () => { if (g.jobs.pay(G.boxCost * 5)) p.ammo[k] += G.box * 5; }]] })), { t: `เสื้อเกราะ <b>${baht(VEST)}</b>`, d: `ลดแรงกระสุน · ตอนนี้ ${Math.round(p.armor)}%`, b: [['สวม', () => { if (g.jobs.pay(VEST)) p.armor = 100; }, p.armor > 95]] }] },
      ...Object.entries(SORT).map(([s, h]) => ({ h, rows: Object.entries(GUNS).filter(([, G]) => G.sort === s).map(([k, G]) => ({ t: `${gunIcon(k)}${G.name} <b>${baht(G.cost)}</b>`, d: `${G.d} · แม็กละ ${G.mag} นัด${G.zoom ? ' · มีกล้อง' : ''}`, b: [[p.guns[k].own ? p.gunId === k ? 'ถืออยู่' : 'ถือ' : 'ซื้อ', () => { if (p.guns[k].own) p.take(p.toolOf(k)); else if (g.jobs.pay(G.cost)) { p.guns[k].own = true; p.guns[k].mag = G.mag; p.ammo[k] += G.mag * 2; p.take(p.toolOf(k)); this.check(); } }, p.guns[k].own ? p.gunId === k : !p.licence]] })) })),
    ] }));
  }

  // ---------------------------------------------------------------- story
  get quest() { return DARK[this.q]; }

  get open() { return this.q > 0 || this.on || this.g.farm.q >= FROM; }

  /** Share taken from every sale at the market until chapter 4 is done */
  get cut() { return (this.q > 0 || this.on) && this.q <= 3 ? CUT : 0; }

  wants(k) { return this.open && !this.on && this.quest?.by === k; }

  ev(e, n) { if (!this.on || !this.quest) return; for (const [i, o] of this.quest.go.entries()) if (o.e === e) this.prog[i] = Math.min(o.n, (this.prog[i] ?? 0) + n); this.check(); }

  goals() { return this.quest?.go.map((o, i) => ({ e: o.e ?? o.is, t: o.t, n: o.n, v: Math.min(o.n, o.is === 'gun' ? +Object.values(this.g.player.guns).some((s) => s.own) : this.prog[i] ?? 0) })) ?? []; }

  left(e) { const o = this.goals().find((x) => x.e === e); return o ? o.n - o.v : 0; }

  check() {
    const q = this.quest, g = this.g;
    if (!this.on || !q || this.goals().some((o) => o.v < o.n)) return;
    if (this.site) this.calm = { o: this.site.o, t: g.time + 25 };
    this.on = false; this.prog = {}; this.took = []; this.q++;
    g.player.money += q.pay;
    const d = q.give?.after?.debt, cut = d ? Math.min(d, g.farm.debt) : 0;
    if (cut) { g.farm.debt -= cut; g.farm.check(); }
    const nx = this.quest;
    g.sound.good(); g.ui.big(q.t, `สำเร็จ +${baht(q.pay)}${cut ? ` · ตัดดอกเบี้ยเถื่อน ${baht(cut)}` : ''}${nx ? ` · ต่อไปคุยกับ${FOLK[nx.by].name}` : ''}`);
    if (q.end) g.after(3.2, () => g.ui.talk(FOLK[q.by].name, q.end));
  }

  /** Talk to somebody: true when it was about the gang. */
  meet(k) {
    const g = this.g, q = this.quest, p = g.player;
    if (this.on && this.left('meet:' + k)) { this.ev('meet:' + k, 1); return this.meet(k); }
    if (!this.wants(k)) return false;
    g.ui.talk(FOLK[k].name, q.say, () => {
      this.clear(); this.bounty = null; this.on = true; this.prog = {}; this.took = [];
      if (q.give?.licence) p.licence = true;
      if (q.give?.money) g.jobs.earn(q.give.money, 'เงินค่าสืบคดี'); else g.ui.big(q.t, `เงามืดกรุงเก่า ${this.q + 1} จาก ${DARK.length}`);
      if (q.tip) g.after(3, () => g.ui.toast(q.tip));
      this.check();
    });
    return true;
  }

  /** What the inspector offers when the story is over */
  bountyPanel() {
    const g = this.g, L = M.items.filter((o) => o.m === 'warehouse' && !o.dark);
    g.ui.list(() => ({ h: 'หมายจับที่เหลือ', sub: `ส่งตัวไปแล้ว ${this.stats.bounty} กลุ่ม`, rows: [{ t: `ลูกน้องเก่าของ${GANG} <b>${baht(BOUNTY)}</b>`, d: 'ซ่อนตัวอยู่ในโกดังแห่งหนึ่ง มีปืน', b: [[this.bounty ? 'ยกเลิก' : 'รับหมายจับ', () => { this.clear(); this.bounty = this.bounty ? null : { i: L[Math.floor(Math.random() * L.length)].i, left: 5 }; g.ui.close(); }]] }] }));
  }

  /** One opponent, for the tests. */
  someone(p, gun) { return new Thug('man', p, gun, false); }

  /** The place where something happens now: {o, s} */
  get site() {
    if (this.bounty) return { o: M.items[this.bounty.i], s: SITES.depot, left: this.bounty.left };
    const k = this.on && this.quest?.site;
    return k ? { o: this.at[k], s: SITES[k], left: this.left('thug') } : null;
  }

  /** Evidence that still lies about */
  loot() {
    const S = this.site;
    if (!S?.s.loot || this.bounty) return [];
    return S.s.loot.map(([u, v, m, h], i) => ({ i, m, h: h ?? 0, ...this.spot(S.o, u, v) })).filter((l) => !this.took.includes(l.i) && this.left(l.m));
  }

  get boss() { return this.thugs.find((t) => t.boss); }

  get mark() {
    const g = this.g, q = this.quest, p = g.player, r = (a, n = 2) => ({ x: a.x, z: a.z, r: n }), S = this.site;
    if (!S && (!this.open || !q)) return null;
    if (!S && !this.on) return r(g.farm.folk[q.by], 1.6);
    if (S) {
      const L = [...this.thugs.filter((t) => t.hp > 0 && !t.boss), ...this.loot()].sort((a, b) => dist(a, p) - dist(b, p))[0] ?? this.boss;
      return dist(S.o, p) < 45 && L ? r(L, 1.4) : r(this.spot(S.o, S.s.who[0][0], S.s.who[0][1]), 5);
    }
    if (this.left('meet:dao')) return r(g.farm.folk.dao, 1.6);
    return this.left('gun') ? r(this.desk, 1.5) : r(this.spot(this.shopO, 3, 3.4), 1.5);
  }

  get status() {
    const q = this.quest;
    if (this.bounty) return `<b class="dark">หมายจับ</b><br>· จับลูกน้องเก่า ${5 - this.bounty.left}/5`;
    if (!this.open || !q) return '';
    if (!this.on) return `<b class="dark">${q.t}</b><br>คุยกับ${FOLK[q.by].name}`;
    const p = this.g.player, first = q.go[0].is === 'gun', miss = GUNS.pistol.cost - p.money;
    return `<b class="dark">${q.t}</b>${first && p.licence ? '<br>✓ ได้ใบอนุญาตแล้ว' : ''}${this.goals().map((o) => `<br>${o.v >= o.n ? '✓' : '·'} ${o.t}${o.n > 1 ? ` ${o.v}/${o.n}` : ''}${o.e === 'gun' && !o.v && miss > 0 ? `<br><i>${GUNS.pistol.name} ${baht(GUNS.pistol.cost)} ขาดอีก ${baht(miss)}</i>` : ''}`).join('')}`;
  }

  /** What to do now, in a few words. */
  get now() { return (this.on && this.goals().find((o) => o.v < o.n)?.t) || this.quest?.t; }

  /** The gang is close: the story of the farm can wait. */
  get near() { const S = this.site; return !!S && dist(S.o, this.g.player) < 110; }

  get fight() { return this.thugs.some((t) => t.hp > 0 && t.mood === 'hunt' && dist(t, this.g.player) < 40); }

  /** Shots here do not bring the police: the range, and places they sent the player to. */
  quiet(p) { const S = this.site ?? (this.calm?.t > this.g.time ? this.calm : null); return this.inRange(p) || (!!S && dist(S.o, p) < 70); }

  action() {
    const g = this.g, p = g.player;
    if (p.car) return null;
    const b = this.boss;
    if (b?.mood === 'give' && dist(b, p) < 2.6) return { label: `จับกุม${BOSS}`, run: () => { this.thugs = this.thugs.filter((t) => t !== b); this.ev('boss', 1); } };
    for (const l of this.loot()) if (dist(l, p) < 2.3 && Math.abs(l.y - p.y) < 1.5) return { label: l.m === 'crate' ? 'ติดเครื่องหมายหลักฐาน' : 'เก็บสมุดบัญชี', run: () => { if (this.fight && l.m !== 'crate') { g.ui.toast('ยังมีคนตามอยู่ จัดการก่อน'); return; } this.took.push(l.i); g.sound.coin(); this.ev(l.m, 1); } };
    if (dist(this.desk, p) < 2.6 && this.local(p)[0] < 0) return this.wants('chat') ? null : { label: 'ดูปืนและกระสุน', run: () => this.shop() };
    return null;
  }

  // ---------------------------------------------------------------- opponents
  spawn() {
    const S = this.site, B = S.s.boss && !this.bounty && this.left('boss');
    if (S.left <= 0 && !B) return;
    const kinds = ['man', 'man_cap'], put = (u, v, gun, boss) => { const p = this.spot(S.o, u, v); this.g.phys.walls(p, .4, p.y + .5, p.y + 1.6); const t = new Thug(boss ? 'man' : kinds[Math.floor(Math.random() * 2)], p, gun, boss); t.yaw += (Math.random() - .5) * 2; this.thugs.push(t); };
    S.s.who.slice(-S.left || S.s.who.length).slice(0, S.left).forEach(([u, v, gun]) => put(u, v, gun));
    if (B) put(...S.s.boss, 'shotgun', true);
  }

  clear() { this.thugs = []; }

  alarm(t) { if (t.mood !== 'idle') return; for (const q of this.thugs) if (q.hp > 0 && q.mood === 'idle' && dist(q, t) < (this.site?.s.who.length > 4 ? 13 : 30)) q.mood = 'hunt'; this.g.ui.toast(['เฮ้ย! มันมาแล้ว', 'ใครวะ จัดการมัน!', 'อย่าให้มันเข้าไปได้!'][Math.floor(Math.random() * 3)]); }

  hit(t, n, d, mine = true) {
    if (t.hp <= 0) return;
    const g = this.g;
    this.alarm(t); t.mood = 'hunt';
    g.blood.hit(t, n / 70, d);
    t.hp -= n; t.stun = t.boss ? .12 : .4; g.ui.hitmark();
    if (t.hp > 0) return;
    t.hp = 0; t.aim = false;
    if (t.boss) { t.mood = 'give'; t.play('Fear', .5); g.ui.big(BOSS + 'ยอมแพ้', 'เข้าไปจับกุมได้เลย'); return; }
    t.mood = 'down'; t.vx = d.x * 2.4; t.vz = d.z * 2.4; t.yaw = Math.atan2(-d.x, -d.z); t.play('Fall', 1.2);
    this.stats.down++;
    if (mine) g.reward(t);
    if (this.bounty) { if (--this.bounty.left <= 0) { this.calm = { o: this.site.o, t: g.time + 25 }; this.bounty = null; this.stats.bounty++; g.jobs.earn(BOUNTY, 'ส่งตัวตามหมายจับครบแล้ว'); } } else this.ev('thug', 1);
  }

  /** A blow or a blast of the player at x, z */
  strike(x, z, r, n, d, mine = true) { let k = 0; for (const t of this.thugs) if (t.hp > 0) { const a = Math.hypot(t.x - x, t.z - z); if (a < r) { this.hit(t, n * (r > 2 ? 1.2 - a / r : 1), d ?? { x: (t.x - x) / (a || 1), z: (t.z - z) / (a || 1) }, mine); k++; } } return k; }

  think(t, dt, i) {
    const g = this.g, p = g.player, q = p.car ?? p, dx = q.x - t.x, dz = q.z - t.z, d = Math.hypot(dx, dz) || 1;
    t.tick(dt);
    if (t.mood === 'down') { t.x += t.vx * dt; t.z += t.vz * dt; t.vx *= Math.exp(-3 * dt); t.vz *= Math.exp(-3 * dt); g.phys.walls(t, .3, t.y + .3, t.y + 1); if (t.clip === 'Fall' && t.done()) t.play('Lie'); return; }
    if (t.mood === 'give') { t.play('Fear', .5); return; }
    for (const c of g.vehicles) if (Math.hypot(c.vx ?? 0, c.vz ?? 0) > 4 && dist(c, t) < 1.7) { this.hit(t, 200, { x: c.vx / 9, z: c.vz / 9 }, c === p.car); return; }
    if ((t.lookT = (t.lookT ?? i * .06) - dt) < 0) {                                // one look every quarter of a second
      t.lookT = .25;
      const y = t.y + 1.5, ey = q.y + (p.low ? .8 : 1.2) - y, l = Math.hypot(dx, ey, dz);
      t.sees = d < 60 && !g.losing && g.phys.ray(t.x, y, t.z, dx / l, ey / l, dz / l, l).t >= l - .5;
      if (t.sees && d < (t.gun ? 21 : 15) * (p.low ? .5 : 1)) this.alarm(t);          // somebody who creeps is noticed late
      if (t.mood === 'hunt' && (d > 75 || g.losing)) t.mood = 'idle';
    }
    t.stun -= dt; t.cool -= dt; t.aim = false;
    if (t.stun > 0) { t.play('Fear', 1.4); return; }
    let mx = 0, mz = 0, v = 0;
    if (t.mood === 'idle') {
      const hx = t.home.x - t.x, hz = t.home.z - t.z, h = Math.hypot(hx, hz);
      if (h > .7) { mx = hx / h; mz = hz / h; v = 1.4; t.yaw = turn(t.yaw, Math.atan2(mx, mz), 7 * dt); t.play('Walk'); } else t.play('Idle');
    } else if (t.gun && t.sees && d < (t.gun === 'shotgun' ? 13 : 34)) {
      const G = GUNS[t.arm ?? t.gun]; t.aim = true;
      t.yaw = turn(t.yaw, Math.atan2(dx, dz), 9 * dt); t.pitch = Math.atan2(q.y + (p.low ? .7 : 1.1) - t.y - 1.4, d);
      if ((t.sideT -= dt) < 0) { t.sideT = 1 + Math.random() * 2; t.side = [1, -1, 0][Math.floor(Math.random() * 3)]; }
      const back = d < 5 ? -1 : 0; mx = dz / d * t.side + dx / d * back; mz = -dx / d * t.side + dz / d * back; v = t.side || back ? 1.25 : 0;
      t.play(v ? G.clip + 'Walk' : G.clip);
      if (t.cool < 0) { shootAt(g, t, t.gun, Math.min(.75, .8 - d * .014) * (p.speed > 3 || p.car ? .55 : 1)); t.burst = (t.burst ?? 0) + 1; const rest = t.gun === 'shotgun' || t.burst % (t.gun === 'rifle' ? 4 : 2) === 0; t.cool = rest ? 1.1 + Math.random() * 1.1 : t.gun === 'rifle' ? .16 : .42; }
    } else if (!t.gun && d < 1.55 + (p.car ? 1.2 : 0)) {
      t.yaw = turn(t.yaw, Math.atan2(dx, dz), 10 * dt);
      if (t.cool < 0 && this.swings < 2) { t.cool = 1.7 + Math.random() * .7; t.play('Swing', 1.1); t.t = 0; g.after(.42, () => { if (t.hp > 0 && t.stun <= 0 && dist(t, p) < 1.95) { if (p.car) p.car.damage(g, 5, t.x, t.z); else { p.shot(5, false); g.sound.hit(p, .5); } } }); } else if (t.clip !== 'Swing' || t.done()) t.play('Work', 1.3);
    } else {                                                                        // run to the player; when stuck, go round
      mx = dx / d; mz = dz / d; v = t.gun ? 3.4 : 4.1;
      if (t.round > 0) { t.round -= dt; const a = mx; mx = mz * t.side + mx * .25; mz = -a * t.side + mz * .25; }
      if ((t.stepT = (t.stepT ?? 0) + dt) > .7) { if (Math.hypot(t.x - (t.ox ?? 1e9), t.z - (t.oz ?? 0)) < .9) { t.round = 1 + Math.random(); t.side = Math.random() < .5 ? 1 : -1; } t.ox = t.x; t.oz = t.z; t.stepT = 0; }
      t.yaw = turn(t.yaw, Math.atan2(mx, mz), 9 * dt); t.play('Run', v / 3.1);
    }
    t.x += mx * v * dt; t.z += mz * v * dt;
    for (const o of this.thugs) if (o !== t && o.hp > 0) { const ax = t.x - o.x, az = t.z - o.z, a = Math.hypot(ax, az); if (a < .8 && a > .01) { t.x += ax / a * (.8 - a) * .5; t.z += az / a * (.8 - a) * .5; } }
    { const h = g.phys.walls(t, .34, t.y + .5, t.y + 1.6); if (h?.door) g.doors.set(h.door.o, h.door.n, true); }
    t.y = g.phys.floor(t.x, t.z, t.y, .5);
  }

  update(dt) {
    const g = this.g, p = g.player, S = this.site;
    if (S && !this.thugs.length && !g.losing && dist(S.o, p) < 130) this.spawn();
    if (this.thugs.length && (!S || dist(S.o, p) > 260)) { if (dist(this.thugs[0], p) > 60) this.clear(); }
    this.swings = this.thugs.filter((t) => t.clip === 'Swing' && t.t < .6 && t.hp > 0).length;
    this.thugs.forEach((t, i) => this.think(t, dt, i));
    for (const t of this.lanes) t.down = Math.max(0, t.down - dt);
    if (this.open && !this.told && this.q === 0 && !this.on) { this.told = true; g.after(6, () => g.ui.toast('ยายแก้วมีเรื่องร้อนใจ รีบกลับไปหาที่บ้าน')); }
  }

  /** Real guns to look at in the sales room: long ones on a board behind the counter, short ones on the counters. */
  get show() {
    if (this.shown) return this.shown;
    const o = this.shopO, c = Math.cos(o.yaw), s = Math.sin(o.yaw), L = [], all = Object.keys(GUNS).filter((k) => GUNS[k].no), put = (k, u, v, y) => { const q = this.spot(o, u, v, 0); L.push({ k, x: q.x, y: o.y + y, z: q.z }); return L[L.length - 1]; };
    const long = all.filter((k) => GUNS[k].clip === 'Rifle').sort((a, b) => A.models[a].size[2] - A.models[b].size[2]), short = all.filter((k) => GUNS[k].clip === 'Gun');
    let y = 3.3;
    const few = [...long].sort((a, b) => A.models[a].size[1] - A.models[b].size[1]).slice(0, 5), rest = long.filter((k) => !few.includes(k));      // the five shortest share a row
    for (const row of [0, 1, 2, 3, 4].map((r) => rest.slice(r * 4, r * 4 + 4)).concat([few]).filter((r) => r.length)) {
      const H = Math.max(...row.map((k) => A.models[k].size[2])), W = row.reduce((n, k) => n + A.models[k].size[1], 0), gap = (5.36 - W) / row.length; let u = -4.6 - 2.68 + gap / 2;
      for (const k of row) { const m = A.models[k], q = put(k, u - m.min[2], -5.5, y - H / 2 - (m.min[1] + m.max[1]) / 2); q.m = mat(q.x, q.y, q.z, o.yaw + Math.PI / 2); u += m.size[1] + gap; }      // muzzle to the right
      y -= H + .05;
    }
    short.forEach((k, i) => { const m = A.models[k], q = put(k, -5.7 + 1.6 * Math.floor(i / 2) + (i % 2 ? .36 : -.36) - (m.min[2] + m.max[2]) / 2, -3.16, 1.15 + m.size[0] / 2); q.m = [0, -1, 0, 0, -s, 0, -c, 0, c, 0, -s, 0, q.x, q.y, q.z, 1]; });      // on its side
    const b = this.spot(o, -4.6, -5.545, 0); L.push({ k: 'gunboard', x: b.x, y: o.y + 1.02, z: b.z, m: mat(b.x, o.y + 1.02, b.z, o.yaw) });
    return (this.shown = L);
  }

  draw(w, cx, cz) {
    const D = w.detail, [su, sv] = this.local({ x: cx, z: cz });
    if (su > -8.2 && su < 3 && Math.abs(sv) < 12 && !A.models.ak47.wait && !this.g.phys.damaged.has(this.shopO)) for (const q of this.show) if (w.sees(q.x, q.y, q.z, 3)) w.hand(q.k, Math.hypot(q.x - cx, q.z - cz))?.push(q.m);
    for (const t of this.thugs) { t.draw(w, cx, cz, D); if (Math.hypot(t.x - cx, t.z - cz) < 90 * D) t.gear(w); }
    for (const l of this.loot()) { if (l.m === 'ledger' && !l.h) w.batch('crate', 0).push(mat(l.x, l.y, l.z, l.yaw)); w.batch(l.m, 0).push(mat(l.x, l.y + (l.m === 'ledger' ? l.h || .9 : 0), l.z, l.yaw + .3)); }
    if (Math.hypot(this.shopO.x - cx, this.shopO.z - cz) < 45 * D) for (const t of this.lanes) { const a = -Math.min(1, t.down * 5, (1.3 - t.down) * 9) * 1.35 * (t.down > 0), c = Math.cos(a), s = Math.sin(a); w.batch('target', 0).push(mul(mat(t.x, t.y, t.z, t.yaw), [1, 0, 0, 0, 0, c, s, 0, 0, -s, c, 0, 0, 0, 0, 1])); }
  }

  icons() {
    const L = [{ x: this.shopO.x, z: this.shopO.z, c: '#3f5a46', t: 'ร้านปืน' }], m = this.mark;
    if (m) L.push({ x: m.x, z: m.z, c: '#d2362b', t: this.site ? 'แก๊ง' : 'คดี', big: true, edge: true });
    return L;
  }

  save() { return { q: this.q, on: this.on, prog: this.prog, took: this.took, stats: this.stats, bounty: this.bounty, told: this.told }; }

  load(S) { if (!S) return; Object.assign(this, S); if (this.bounty && M.items[this.bounty.i]?.m !== 'warehouse') this.bounty = null; }
}
