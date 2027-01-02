// Gold coins in the rooms: when the player enters a building, most rooms have one to three at random places on the floor and the furniture.
// The places are drawn from the building and the day, so a saved game remembers what is gone and new coins come every day.
import { A } from './assets.js';
import { GUNS } from './guns.js';
import { hash2, mat, rng } from './util.js';

const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

export class Coins {
  constructor(g) { this.g = g; this.day = -1; this.got = new Set(); this.o = null; this.list = []; this.t = 0; this.drops = []; }

  /** Can somebody who stands at p take the coin l? Not from too far, another floor or through a wall. */
  reach(p, l, far = 1.9) { const d = dist(l, p), k = d || 1; return d < far && Math.abs(l.y - p.y) < 1.3 && this.g.phys.ray(p.x, l.y + .35, p.z, (l.x - p.x) / k, 0, (l.z - p.z) / k, d).t > d - .25; }

  /** Random free places in the rooms of building o. */
  place(o) {
    const g = this.g, P = g.phys, rooms = A.models[o.m].rooms, r = rng(Math.floor(hash2(o.i + 7, g.day * 31 + 5) * 4294967295)), L = [], c = Math.cos(o.yaw), s = Math.sin(o.yaw);
    const want = rooms.map(() => { const q = r(); return q < .22 ? 0 : q < .72 ? 1 : q < .94 ? 2 : 3; }); if (!want.some(Boolean)) want[Math.floor(r() * want.length)] = 1;      // some rooms are empty: looking is part of the fun
    for (let j = 0, k = 0, n = 0; j < rooms.length; k++) {
      if (n >= want[j] || k >= 40) { j++; k = -1; n = 0; continue; }
      const [u, h, v] = rooms[j], a = r() * 6.283, d = .6 + r() * 3.6, dx = Math.cos(a), dz = Math.sin(a), R = { x: o.x + u * c + v * s, y: o.y + h, z: o.z - u * s + v * c }, x = R.x + dx * d, z = R.z + dz * d;
      const y = P.floor(x, z, R.y + .1, .95), up = y - R.y, q = { x, z };
      if (up < -.1 || (up > .06 && up < .3)) continue;                                                      // a flat floor, or the top of a table or a cupboard
      if (P.walls(q, .16, y + .05, y + .5)) continue;
      const w = { x: R.x, y: R.y, z: R.z };                                                                 // walk there from the middle of the room, as the player would
      for (let i = 0; i < 16 && dist(w, q) > 1.1; i++) { const e = { x: w.x + dx * .25, z: w.z + dz * .25 }, f = P.floor(e.x, e.z, w.y, .3); if (Math.abs(f - w.y) > .3 || P.walls(e, .32, f + .35, f + 1.6)) break; w.x = e.x; w.z = e.z; w.y = f; }
      if (!this.reach(w, { x, y, z }, 1.6)) continue;
      if (P.indoors(x, y + .5, z) !== o || L.some((l) => dist(l, q) < 1.2)) continue;
      L.push({ x, y, z, room: j, id: `${o.i}.${L.length}` }); n++;
    }
    return L;
  }

  /** A dead officer loses the gun he carried, a tin of its cartridges and two to four coins; a walker (coins = false) only the first two. They lie around for two minutes. */
  spill(q, coins = true) {
    const g = this.g, n = coins ? 2 + Math.floor(Math.random() * 3) : 0, id = q.arm ?? 'pistol', L = [{ k: 'gun', id }, { k: 'ammo', id, n: id === 'mp5' ? 15 + Math.floor(Math.random() * 31) : 6 + Math.floor(Math.random() * 13) }, ...Array.from({ length: n }, () => ({ k: 'coin', n: Math.round(25 + 75 * Math.random() ** 1.4) }))], a0 = q.yaw - 1.7;                                        // he lies on his back: nothing under him
    L.sort(() => Math.random() - .5).forEach((l, i) => {
      const a = a0 + (i + Math.random() * .4) / (L.length - .6) * 3.4, r = .6 + Math.random() * .4, p = { x: q.x + Math.sin(a) * r, z: q.z + Math.cos(a) * r };
      g.phys.walls(p, .3, q.y + .3, q.y + .9);
      this.drops.push({ ...l, ...p, y: g.phys.floor(p.x, p.z, q.y + .3, .5), yaw: a * 2.3, t: 120, fall: .5 });
    });
    if (this.drops.length > 48) this.drops.splice(0, this.drops.length - 48);
    if (!this.toldDrop) { this.toldDrop = true; g.ui.toast(g.input.touch ? 'ของตก! เข้าไปใกล้แล้วกดปุ่ม ทำ เพื่อเก็บ' : 'ของตก! เข้าไปใกล้แล้วกด E เพื่อเก็บ'); }
  }

  /** Picks up everything that lies within reach. */
  grab(L) {
    const g = this.g, p = g.player, got = []; let cash = 0, shots = 0; const guns = [];
    this.drops = this.drops.filter((l) => !L.includes(l));
    for (const l of L) {
      if (l.k === 'coin') cash += l.n; else if (l.k === 'ammo') { p.ammo[l.id] += l.n; shots += l.n; } else {
        const s = p.guns[l.id], m = GUNS[l.id].mag;
        if (s.own) { p.ammo[l.id] += m; shots += m; } else { s.own = true; s.mag = m; guns.push(GUNS[l.id].name); }        // a second gun of the same kind: only its cartridges
      }
    }
    got.push(...guns); if (shots) got.push(`กระสุน ${shots} นัด`);
    if (cash) { p.money += cash; got.push(`฿${cash}`); g.ui.pop(`+฿${cash}`); g.sound.coin(); } else g.sound.click();
    g.gang.check(); g.ui.toast(`เก็บได้: ${got.join(' · ')}`);
  }

  update(dt) {
    const g = this.g, p = g.player;
    for (const l of this.drops) { l.t -= dt; l.fall = Math.max(0, l.fall - dt * 1.6); if (Math.random() < dt * 5) g.fx.add(l.x + (Math.random() - .5) * .25, l.y + .1 + Math.random() * .3, l.z + (Math.random() - .5) * .25, 0, .12, 0, .035, 0, .6, 3.2, 2.3, .8, .9, 0); }
    if (this.drops.length) this.drops = this.drops.filter((l) => l.t > 0);
    if (this.day !== g.day) { this.day = g.day; this.got.clear(); this.o = null; this.list = []; }
    if ((this.t -= dt) > 0) return;
    this.t = .3;
    const o = p.car ? null : g.phys.indoors(p.x, p.y + 1, p.z);
    if (o && o !== this.o) {
      this.o = o; this.list = this.place(o).filter((l) => !this.got.has(l.id));
      if (this.list.length && !this.told) { this.told = true; g.ui.toast(g.input.touch ? 'มีเหรียญทองในอาคาร เข้าไปใกล้แล้วกดปุ่ม ทำ' : 'มีเหรียญทองในอาคาร เข้าไปใกล้แล้วกด E'); }
    }
    for (const l of this.drops) if (l.fall <= 0) l.y = Math.min(l.y, g.phys.floor(l.x, l.z, l.y + .05, .1));          // the floor under it may be gone
    if (!this.o) return;
    if (Math.hypot(this.o.x - p.x, this.o.z - p.z) > 60) { this.o = null; this.list = []; return; }
    for (const l of this.list) {
      if (g.phys.damaged.has(this.o)) l.y = g.phys.floor(l.x, l.z, l.y + .05, .1);                         // the table under it was blown away
      if (Math.random() < .3) g.fx.add(l.x + (Math.random() - .5) * .2, l.y + .12 + Math.random() * .25, l.z + (Math.random() - .5) * .2, 0, .12, 0, .035, 0, .6, 3.2, 2.3, .8, .9, 0);
    }
  }

  action() {
    const g = this.g, p = g.player;
    if (p.car || p.down > 0) return null;
    const D = this.drops.filter((l) => this.reach(p, l, 2.1));
    if (D.length) return { label: D.every((l) => l.k === 'coin') ? 'เก็บเหรียญทอง' : 'เก็บของที่ตก', run: () => this.grab(D) };
    const b = this.list.filter((l) => this.reach(p, l)).sort((a, c) => dist(a, p) - dist(c, p))[0];
    if (!b) return null;
    return { label: 'เก็บเหรียญทอง', run: () => this.take(b) };
  }

  take(l) {
    const g = this.g, n = Math.round(10 + 190 * Math.random() ** 2.2);
    this.list = this.list.filter((q) => q !== l); this.got.add(l.id);
    g.player.money += n; g.sound.coin(); g.ui.pop(`+฿${n}`); g.ui.toast(`เก็บเหรียญทองได้ ฿${n}`);
  }

  draw(w) {
    const t = this.g.time, e = w.eye;
    this.drops.forEach((l, i) => {
      const up = Math.sin(l.fall * 2 * Math.PI) * .45, c = Math.cos(l.yaw), s = Math.sin(l.yaw);
      if (l.k === 'coin') w.batch('coin', 0).push(mat(l.x, l.y + .05 + up + .035 * Math.sin(t * 2.4 + i), l.z, t * 2 + i));
      else if (l.k === 'ammo') w.hand('ammobox', Math.hypot(l.x - e.x, l.z - e.z))?.push(mat(l.x, l.y + up, l.z, l.yaw));
      else { const k = mat(l.x, l.y + .30 + up + .03 * Math.sin(t * 2.2 + i), l.z, t * 1.3 + l.yaw); for (let j = 0; j < 12; j++) k[j] *= 1.35; w.hand(l.id, Math.hypot(l.x - e.x, l.z - e.z))?.push(k); }      // hovers and turns like the coins: dark steel on dark asphalt is easy to miss
    });
    this.rooms(w);
  }

  rooms(w) { const t = this.g.time; this.list.forEach((l, i) => w.batch('coin', 0).push(mat(l.x, l.y + .05 + .035 * Math.sin(t * 2.4 + i), l.z, t * 2 + i))); }

  save() { return { day: this.day, got: [...this.got] }; }

  load(S) { if (!S) return; this.day = S.day; this.got = new Set(S.got); this.o = null; this.list = []; }
}
