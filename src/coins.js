// Gold coins in the rooms: when the player enters a building, one to five lie at random places on the floor and the furniture.
// The places are drawn from the building and the day, so a saved game remembers what is gone and new coins come every day.
import { A } from './assets.js';
import { hash2, mat, rng } from './util.js';

const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

export class Coins {
  constructor(g) { this.g = g; this.day = -1; this.got = new Set(); this.o = null; this.list = []; this.t = 0; }

  /** Can somebody who stands at p take the coin l? Not from too far, another floor or through a wall. */
  reach(p, l, far = 1.9) { const d = dist(l, p), k = d || 1; return d < far && Math.abs(l.y - p.y) < 1.3 && this.g.phys.ray(p.x, l.y + .35, p.z, (l.x - p.x) / k, 0, (l.z - p.z) / k, d).t > d - .25; }

  /** Random free places in the rooms of building o. */
  place(o) {
    const g = this.g, P = g.phys, rooms = A.models[o.m].rooms, r = rng(Math.floor(hash2(o.i + 7, g.day * 31 + 5) * 4294967295)), n = 1 + Math.floor(r() * Math.min(5, 1.6 + rooms.length * .7)), L = [], c = Math.cos(o.yaw), s = Math.sin(o.yaw);
    for (let k = 0; k < 90 && L.length < n; k++) {
      const [u, h, v] = r.pick(rooms), a = r() * 6.283, d = .6 + r() * 3.6, dx = Math.cos(a), dz = Math.sin(a), R = { x: o.x + u * c + v * s, y: o.y + h, z: o.z - u * s + v * c }, x = R.x + dx * d, z = R.z + dz * d;
      const y = P.floor(x, z, R.y + .1, .95), up = y - R.y, q = { x, z };
      if (up < -.1 || (up > .06 && up < .3)) continue;                                                      // a flat floor, or the top of a table or a cupboard
      if (P.walls(q, .16, y + .05, y + .5)) continue;
      const w = { x: R.x, y: R.y, z: R.z };                                                                 // walk there from the middle of the room, as the player would
      for (let i = 0; i < 16 && dist(w, q) > 1.1; i++) { const e = { x: w.x + dx * .25, z: w.z + dz * .25 }, f = P.floor(e.x, e.z, w.y, .3); if (Math.abs(f - w.y) > .3 || P.walls(e, .32, f + .35, f + 1.6)) break; w.x = e.x; w.z = e.z; w.y = f; }
      if (!this.reach(w, { x, y, z }, 1.6)) continue;
      if (P.indoors(x, y + .5, z) !== o || L.some((l) => dist(l, q) < 1.2)) continue;
      L.push({ x, y, z, id: `${o.i}.${L.length}` });
    }
    return L;
  }

  update(dt) {
    const g = this.g, p = g.player;
    if (this.day !== g.day) { this.day = g.day; this.got.clear(); this.o = null; this.list = []; }
    if ((this.t -= dt) > 0) return;
    this.t = .3;
    const o = p.car ? null : g.phys.indoors(p.x, p.y + 1, p.z);
    if (o && o !== this.o) {
      this.o = o; this.list = this.place(o).filter((l) => !this.got.has(l.id));
      if (this.list.length && !this.told) { this.told = true; g.ui.toast(g.input.touch ? 'มีเหรียญทองในอาคาร เข้าไปใกล้แล้วกดปุ่ม ทำ' : 'มีเหรียญทองในอาคาร เข้าไปใกล้แล้วกด E'); }
    }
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
    const b = this.list.filter((l) => this.reach(p, l)).sort((a, c) => dist(a, p) - dist(c, p))[0];
    if (!b) return null;
    return { label: 'เก็บเหรียญทอง', run: () => this.take(b) };
  }

  take(l) {
    const g = this.g, n = Math.round(10 + 190 * Math.random() ** 2.2);
    this.list = this.list.filter((q) => q !== l); this.got.add(l.id);
    g.player.money += n; g.sound.coin(); g.ui.pop(`+฿${n}`); g.ui.toast(`เก็บเหรียญทองได้ ฿${n}`);
  }

  draw(w) { const t = this.g.time; this.list.forEach((l, i) => w.batch('coin', 0).push(mat(l.x, l.y + .05 + .035 * Math.sin(t * 2.4 + i), l.z, t * 2 + i))); }

  save() { return { day: this.day, got: [...this.got] }; }

  load(S) { if (!S) return; this.day = S.day; this.got = new Set(S.got); this.o = null; this.list = []; }
}
