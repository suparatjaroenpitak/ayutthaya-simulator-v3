// Going somewhere at once: a place is chosen on the big map (ui.js) and the player stands beside it, with the car on the nearest street.
import * as M from './map.js';
import { nearestRoad } from './actors.js';
import { clamp } from './util.js';

/** What speaks against it now, or nothing. */
export function held(g) {
  const p = g.player;
  if (g.losing || p.down > 0 || p.hp <= 0) return 'ยังไปไม่ได้ ตัวละครล้มอยู่';
  if (g.police.stars) return 'ตำรวจกำลังตามอยู่ หนีให้ดาวหมดก่อนแล้วค่อยวาร์ป';
  if (g.jobs.job) return 'ทำงานรับจ้างอยู่ ทำให้เสร็จหรือเลิกงานก่อนแล้วค่อยวาร์ป';
  return '';
}

/** Room for a person: dry, not in a wall, not inside a house, no vehicle on it. */
function room(g, x, z) {
  if (Math.abs(x) > 2470 || Math.abs(z) > 2470 || M.sample(M.water, x, z) < 2.5) return false;
  const y = M.landY(x, z), q = { x, z }; g.phys.walls(q, .5, y + .3, y + 1.7);
  if (Math.hypot(q.x - x, q.z - z) > .01) return false;
  for (const o of g.world.close(x, z)) if (!o.gone && M.isBuilding(o.m)) { const m = g.A.models[o.m], c = Math.cos(o.yaw), s = Math.sin(o.yaw), a = x - o.x, b = z - o.z, u = a * c - b * s, v = a * s + b * c; if (u > m.min[0] && u < m.max[0] && v > m.min[2] && v < m.max[2]) return false; }
  return !g.vehicles.some((c) => c !== g.player.car && Math.hypot(c.x - x, c.z - z) < c.L / 2 + 1);
}

/** The nearest good place to (x, z): [x, z, yaw], the face towards what was chosen. */
export function beside(g, x, z) {
  for (let r = 0; r < 400; r += r < 60 ? 2 : 8) for (let i = 0, n = r ? Math.min(40, 8 + r) : 1; i < n; i++) {
    const a = i / n * 2 * Math.PI, X = x + Math.sin(a) * r, Z = z + Math.cos(a) * r;
    if (room(g, X, Z)) return [X, Z, r ? Math.atan2(x - X, z - Z) : g.player.yaw];
  }
  return road(g, x, z);
}

/** A free piece of the left lane. */
export function road(g, x, z) {
  const n = nearestRoad(x, z), L = n.e.L;
  for (let k = 0; k < 24; k++) {
    const s = clamp(n.s + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * 9, Math.min(8, L / 2), Math.max(L - 8, L / 2)), q = M.along(n.e, s), o = Math.min(2.2, n.e.w / 4), X = q[0] + q[3] * o, Z = q[1] - q[2] * o;
    if (k > 22 || !g.vehicles.some((c) => c !== g.player.car && Math.hypot(c.x - X, c.z - Z) < (c.L + (g.player.car?.L ?? 2)) / 2 + 1.5)) return [X, Z, Math.atan2(q[2], q[3])];
  }
}

/** Off it goes, behind a dark picture. Gives what speaks against it, or nothing. */
export function warp(g, x, z, name) {
  const no = held(g); if (no) return no;
  g.input.setAuto(false);
  g.ui.fade(() => {
    const p = g.player; if (held(g)) return;
    if (p.sit) g.eat.rise();
    if (p.car?.boat) p.leave();
    const c = p.car, [X, Z, yaw] = c ? road(g, x, z) : beside(g, x, z);
    if (c) Object.assign(c, { x: X, z: Z, y: M.landY(X, Z) + .1, yaw, v: 0 });
    Object.assign(p, { x: X, z: Z, y: M.landY(X, Z) + .1, yaw, vy: 0, speed: 0 }); g.cam.yaw = yaw;
    if (g.way && Math.hypot(g.way.x - x, g.way.z - z) < 120) g.way = null;
    if (name) g.ui.toast(`ถึง${name}แล้ว`);
  });
  return '';
}
