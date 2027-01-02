// Guns: numbers, the straight shot through the city, holding and firing. Hits knock people down; there is no blood.
import { ARMS } from './arms.js';
import { A } from './assets.js';
import { shot } from './grip.js';
import { clamp, wrap } from './util.js';

/** rate = seconds between shots; spread in radians; muzzle = distance from the grip; cost of the gun and of one box of cartridges */
export const GUNS = {
  pistol: { sort: 'pistol', name: 'ปืนพก', d: 'เบา เล็งแม่น เหมาะกับมือใหม่', mag: 12, rate: .27, load: 1.3, dmg: 27, n: 1, far: 80, spread: .010, kick: .010, muzzle: .18, up: .05, clip: 'Gun', cost: 1500, box: 24, boxCost: 120 },
  shotgun: { sort: 'shotgun', name: 'ปืนลูกซอง', d: 'แรงมากในระยะใกล้', mag: 6, rate: .85, load: 2.2, dmg: 15, n: 8, far: 34, spread: .055, kick: .035, muzzle: .72, up: .06, clip: 'Rifle', cost: 4500, box: 12, boxCost: 180 },
  rifle: { sort: 'auto', name: 'ปืนไรเฟิล', d: 'ยิงต่อเนื่อง ระยะไกล', mag: 30, rate: .11, load: 1.9, dmg: 20, n: 1, far: 160, spread: .016, kick: .007, muzzle: .62, up: .05, clip: 'Rifle', cost: 9000, box: 60, boxCost: 300 },
  ...ARMS,
};
export const LICENCE = 500, VEST = 900;

const R = () => Math.random() - .5;

/** When does a line meet an upright cylinder ? */
function post(o, d, x, y0, y1, z, r) {
  const dx = x - o.x, dz = z - o.z, l = Math.hypot(d.x, d.z) || 1e-6, t = (dx * d.x + dz * d.z) / (l * l), q = Math.hypot(o.x + d.x * t - x, o.z + d.z * t - z);
  if (q > r) return 1e9;
  const e = t - Math.sqrt(r * r - q * q) / l, y = o.y + d.y * e;
  return e > 0 && y > y0 && y < y1 ? e : 1e9;
}
const man = (o, d, p) => (['Fall', 'Lie'].includes(p.clip) ? post(o, d, p.x, p.y, p.y + .5, p.z, .55) : post(o, d, p.x, p.y, p.y + (p.low ? 1.16 : 1.78), p.z, .34));

/** First thing on the way: {t, kind: wall | ped | cop | thug | car | target | player, q}. side = who shoots. */
export function trace(g, o, d, far, side = 'player') {
  const w = g.phys.ray(o.x, o.y, o.z, d.x, d.y, d.z, far), b = { t: w.t, kind: w.t < far ? 'wall' : null, q: w.o };
  const see = (t, kind, q) => { if (t < b.t) Object.assign(b, { t, kind, q }); };
  for (const v of g.vehicles) {
    if (v === (side === 'player' ? g.player.car : null) || Math.abs(v.x - o.x) > far + 6 || Math.abs(v.z - o.z) > far + 6) continue;
    const s = Math.sin(v.yaw), c = Math.cos(v.yaw), px = o.x - v.x, pz = o.z - v.z, P = [px * c - pz * s, o.y - v.y, px * s + pz * c], D = [d.x * c - d.z * s, d.y, d.x * s + d.z * c], H = Math.min(3, v.m.size[2] ?? 1.5);
    let a = 0, e = b.t;
    for (const [i, lo, hi] of [[0, -v.W / 2, v.W / 2], [1, .2, H], [2, -v.L / 2, v.L / 2]]) { const k = 1 / (D[i] || 1e-9), t0 = (lo - P[i]) * k, t1 = (hi - P[i]) * k; a = Math.max(a, Math.min(t0, t1)); e = Math.min(e, Math.max(t0, t1)); }
    if (a <= e && a > 0) see(a, 'car', v);
  }
  if (side === 'player') {
    for (const p of g.crowd.peds) see(man(o, d, p), 'ped', p);
    for (const p of g.police.men) see(man(o, d, p), 'cop', p);
    for (const k in g.farm.folk) see(man(o, d, g.farm.folk[k]), 'folk', g.farm.folk[k]);
    for (const p of g.gang.thugs) if (p.hp > 0) see(man(o, d, p), 'thug', p);
    for (const p of g.gang.targets()) if (!p.down) see(post(o, d, p.x, p.y + .75, p.y + 1.85, p.z, .27), 'target', p);
  } else if (!g.player.car) see(man(o, d, g.player), 'player', g.player);
  return b;
}

/** Flash, smoke, sound and the bright line of one shot. */
export function flash(g, id, m, ends) {
  const G = GUNS[id], F = G.muzzle ? G : A.models[id], x = m[12] + m[8] * F.muzzle + m[4] * F.up, y = m[13] + m[9] * F.muzzle + m[5] * F.up, z = m[14] + m[10] * F.muzzle + m[6] * F.up;
  for (let i = 0; i < 3; i++) g.fx.add(x + m[8] * .07 * i, y + m[9] * .07 * i, z + m[10] * .07 * i, m[8], m[9], m[10], .22 - .05 * i, .4, .06, 5, 2.6, .8, 1, 0, 0);
  g.fx.add(x, y, z, m[8] * .8, .5, m[10] * .8, .12, .7, .7, .6, .6, .58, .35);
  g.fx.flash.position.set(x, y, z); g.fx.flash.intensity = Math.max(g.fx.flash.intensity, 26);
  for (const e of ends) { const l = Math.hypot(e.x - x, e.y - y, e.z - z), n = Math.min(5, Math.ceil(l / 7)); for (let i = 1; i < n; i++) { const k = (i + R() * .6) / n; g.fx.add(x + (e.x - x) * k, y + (e.y - y) * k, z + (e.z - z) * k, 0, 0, 0, .05, 0, .07, 4, 3, 1.4, .8, 0, 0); } }
  g.sound.shot(G.sort, { x, z });
  return { x, y, z };
}

const tilt = (d, k) => { const v = { x: d.x + R() * 2 * k, y: d.y + R() * 2 * k, z: d.z + R() * 2 * k }, l = Math.hypot(v.x, v.y, v.z); return { x: v.x / l, y: v.y / l, z: v.z / l }; };

/** What a bullet does where it lands. */
function land(g, h, e, d, G) {
  const { kind, q } = h;
  if (kind === 'folk') { g.ui.toast(`${q.name}เป็นคนสำคัญในเรื่อง ยิงไม่ได้`); return; }
  const fall = clamp(1.15 - h.t / G.far * .6, .35, 1);
  if (kind === 'wall') { g.sound.play('stone', { p: e, v: .3, gap: .07 }); g.fx.dust(e.x - d.x * .1, e.y - d.y * .1, e.z - d.z * .1, .28, 2); g.fx.sparks(e.x - d.x * .05, e.y, e.z - d.z * .05, 2); return; }
  if (kind === 'car') { g.sound.play('metal', { p: e, v: .5, gap: .07 }); q.idle = 0; q.damage(g, G.dmg * .16 * fall, e.x, e.z); g.fx.sparks(e.x, e.y, e.z, 4); if (q.driver && q.ai && !q.cop) g.crime(.25, e.x, e.z); if (q.cop) g.police.fired(q, G.dmg * fall, d, e.y - q.y); return; }
  if (kind === 'target' || !g.blood.on) g.fx.add(e.x, e.y, e.z, 0, .3, 0, .16, .5, .35, .62, .58, .52, .5); else if (kind !== 'cop') g.blood.hit(q, G.dmg / 90, d, e);      // a puff of dust, or a wound
  if (kind === 'target') { g.gang.knockTarget(q); return; }
  g.sound.hit(q, .35);
  if (kind === 'thug') g.gang.hit(q, G.dmg * fall, d);
  if (kind === 'ped') { if (!q.dead && q.state !== 'fall' && q.state !== 'lie') g.crime(q.cop ? 1.4 : 1.1, q.x, q.z); g.crowd.knock(q, d.x * 2.2, d.z * 2.2, G.dmg * 1.4 * fall, true); }
  if (kind === 'cop') g.police.shot(q, G.dmg * fall, d);
}

/** On touch screens (and only there) a shot near an opponent finds him. */
export function assist(g, o, d) {
  let b = null, m = .17;
  for (const t of [...g.gang.thugs.filter((q) => q.hp > 0), ...g.crowd.peds.filter((q) => q.state === 'fight'), ...g.police.men.filter((q) => !(q.downT > 0)), ...g.gang.targets().filter((q) => !q.down)]) {
    const x = t.x - o.x, y = t.y + 1.15 - o.y, z = t.z - o.z, l = Math.hypot(x, y, z), a = Math.acos(clamp((x * d.x + y * d.y + z * d.z) / l, -1, 1));
    if (l < 60 && a < m && g.phys.ray(o.x, o.y, o.z, x / l, y / l, z / l, l).t >= l - .4) { m = a; b = { x: x / l, y: y / l, z: z / l, t }; }
  }
  return b;
}

/** The player pulls the trigger. */
export function fire(g, p, id) {
  const G = GUNS[id], s = p.guns[id], C = g.cam;
  if (p.gunT > 0 || p.reloadT > 0) return false;
  const free = g.gang.inRange(p);                                                 // cartridges are free in the shooting range
  if (s.mag <= 0) { reload(g, p, id); p.gunT = .3; return false; }
  if (!free) s.mag--;
  p.gunT = G.rate; p.aimT = 1.1; p.yaw = C.yaw;
  p.play(p.gunClip(G));
  const c = C.c.position, e = C.c.matrixWorld.elements, d = { x: -e[8], y: -e[9], z: -e[10] }, skip = C.d + .3, o = { x: c.x + d.x * skip, y: c.y + d.y * skip, z: c.z + d.z * skip };
  const far = trace(g, o, d, 220), eye = { x: p.x, y: p.y + (p.low ? 1.02 : 1.45), z: p.z }, a = { x: o.x + d.x * far.t - eye.x, y: o.y + d.y * far.t - eye.y, z: o.z + d.z * far.t - eye.z }, l = Math.hypot(a.x, a.y, a.z);
  let v = l > 1 ? { x: a.x / l, y: a.y / l, z: a.z / l } : d;
  if (g.input.touch) { const h = assist(g, eye, v); if (h) { v = h; C.yaw = wrap(C.yaw + wrap(Math.atan2(h.x, h.z) - C.yaw) * .35); } }
  p.gunP = Math.asin(clamp(v.y, -1, 1));
  const ends = [];
  for (let i = 0; i < G.n; i++) {
    const w = tilt(v, G.spread * (p.low ? .6 : p.speed > 2 ? 1.8 : 1) * (g.I?.aim && !g.input.touch ? .55 : 1)), h = trace(g, eye, w, G.far), q = { x: eye.x + w.x * h.t, y: eye.y + w.y * h.t, z: eye.z + w.z * h.t };
    ends.push(q);
    if (h.kind) land(g, h, q, w, G);
  }
  shot(p);
  flash(g, id, p.gunMat(), ends);
  C.pitch = clamp(C.pitch - G.kick, -.75, 1.25); C.shakeV = Math.min(.5, C.shakeV + G.kick * 1.6);
  if (!g.gang.quiet(p)) { g.crime(.14, p.x, p.z); }
  if (!free) g.crowd.panic(p.x, p.z, 45, !g.gang.quiet(p));
  if (s.mag <= 0 && p.ammo[id] > 0) reload(g, p, id);
  return true;
}

export function reload(g, p, id) {
  const G = GUNS[id];
  if (!G || p.reloadT > 0 || p.guns[id].mag >= G.mag) return;
  if (p.ammo[id] <= 0) { if (p.guns[id].mag <= 0) g.ui.toast('กระสุนหมด ซื้อเพิ่มได้ที่ร้านปืนลุงชาติ'); return; }
  p.reloadT = G.load; p.loading = id;
  g.sound.reload(G.sort, G.load, p);
}

/** Somebody of the gang, an officer or a walker shoots at the player. acc 0..1, miss = how far a bad shot goes astray */
export function shootAt(g, t, id, acc, miss = .9) {
  const G = GUNS[id], p = g.player, m = (shot(t), t.gunMat()), q = p.car ?? p, o = { x: t.x, y: t.y + 1.42, z: t.z }, hit = Math.random() < acc, k = hit ? .1 : miss;
  const x = q.x + R() * k * 2 - o.x, y = q.y + (p.car ? .9 : p.low ? .7 : 1.15) + R() * k - o.y, z = q.z + R() * k * 2 - o.z, l = Math.hypot(x, y, z), d = { x: x / l, y: y / l, z: z / l }, h = trace(g, o, d, G.far, 'thug');
  const e = { x: o.x + d.x * h.t, y: o.y + d.y * h.t, z: o.z + d.z * h.t };
  if (h.kind === 'player') p.shot(G.n > 1 ? clamp(26 - h.t, 6, 18) : id === 'rifle' ? 4 : id === 'mp5' ? 3.5 : 6); else if (h.kind === 'car') { h.q.damage(g, 2.2, e.x, e.z); g.fx.sparks(e.x, e.y, e.z, 3); } else if (h.kind === 'wall') g.fx.dust(e.x, e.y, e.z, .25, 1);
  flash(g, t.arm ?? id, m, [e]);
}
