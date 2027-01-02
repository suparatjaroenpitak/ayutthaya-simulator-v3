// People who carry a weapon: officers, and some of those who walk around. A pistol sits in its holster until it is needed; a bat is in the hand.
import { A } from './assets.js';
import { turn } from './actors.js';
import { gunAt } from './grip.js';
import { GUNS, shootAt } from './guns.js';
import { mat } from './util.js';

const LAY = [1, 0, 0, 0, 0, 0, 1, 0, 0, -1, 0, 0], HIP = [...LAY, -.232, 1.0, .0, 1], BUSY = /^(Fall|Lie|Drive|Ride|Swim)/, R = Math.random;
/** How many of a hundred who walk around have something with them, and what. */
export const SHARE = .14, POCKET = ['pistol', 'makarov', 'nagant', 'm1911', 'bat', 'bat'];

function wield() { return this.drawn && this.arm !== 'bat' && !this.dead && !(this.downT > 0) && !BUSY.test(this.clip) ? { id: this.arm, aim: this.aim, pitch: this.pitch, load: 0 } : null; }
function gunMat() { return gunAt(this); }

export function arm(p, id) { Object.assign(p, { arm: id, drawn: false, aim: false, pitch: 0, cool: .8 + R() * .8, wield, gunMat, gear }); if (id === 'bat') p.tool = 'bat'; return p; }

/** The weapon of somebody on foot. The dead have lost theirs. */
function gear(w) {
  const p = this;
  if (!p.arm || p.dead || p.clip === 'Drive') return;
  const d = Math.hypot(p.x - w.eye.x, p.z - w.eye.z); if (d > 60 * w.detail) return;
  if (p.arm === 'bat') { const J = A.joints.hand_r; w.batch('bat', 0)?.push(p.held('hand_r', [...LAY, J[0] - .10, J[1] - .035, J[2] + .02, 1])); return; }
  const m = p.wield() ? p.gunMat() : GUNS[p.arm].clip === 'Gun' ? p.held('thigh_r', HIP) : null;
  if (m) w.hand(p.arm, d)?.push(m);
}

/** A free view of the player, looked for four times a second. */
export function sees(g, t, dt, far) {
  if ((t.lookT = (t.lookT ?? R() * .25) - dt) > 0) return t.sees;
  t.lookT = .25;
  const p = g.player, q = p.car ?? p, y = t.y + 1.5, dx = q.x - t.x, dy = q.y + (p.low ? .8 : 1.2) - y, dz = q.z - t.z, l = Math.hypot(dx, dy, dz) || 1;
  return (t.sees = l < far && !g.losing && g.phys.ray(t.x, y, t.z, dx / l, dy / l, dz / l, l).t >= l - .5);
}

/** Stands or steps aside, aims and shoots in bursts. o = {acc: how good, hold: aims only}. */
export function duel(g, t, dt, o) {
  const p = g.player, q = p.car ?? p, dx = q.x - t.x, dz = q.z - t.z, d = Math.hypot(dx, dz) || 1, G = GUNS[t.arm], auto = G.sort === 'smg';
  t.drawn = t.aim = true; t.yaw = turn(t.yaw, Math.atan2(dx, dz), 9 * dt); t.pitch = Math.atan2(q.y + (p.low ? .7 : 1.1) - t.y - 1.4, d);
  if ((t.sideT = (t.sideT ?? 0) - dt) < 0) { t.sideT = 1 + R() * 2; t.side = Math.floor(R() * 3) - 1; }
  const back = d < 5 ? -1 : 0, v = t.side || back ? 1.25 : 0;
  t.x += (dz / d * t.side + dx / d * back) * v * dt; t.z += (-dx / d * t.side + dz / d * back) * v * dt;
  t.play(v ? G.clip + 'Walk' : G.clip);
  t.cool -= dt;
  if (t.cool > 0 || o.hold || p.down > 0 || g.losing) return;
  const fast = p.speed > 3 || p.car;
  shootAt(g, t, t.arm, Math.max(.05, o.acc - d * .012) * (fast ? .4 : 1) * (p.low ? .8 : 1), fast ? 2.4 : 1.4);      // who runs is hard to hit
  t.burst = (t.burst ?? 0) + 1;
  t.cool = t.burst % (auto ? 5 : 2) === 0 ? 1.3 + R() * 1.2 : auto ? .13 : .5;
}

/** Out of the window of a driving car. */
export function window(g, c) {
  const p = g.player, q = p.car ?? p, yaw = Math.atan2(q.x - c.x, q.z - c.z), s = Math.sin(yaw - c.yaw) > 0 ? .95 : -.95, x = c.x + Math.cos(c.yaw) * s, z = c.z - Math.sin(c.yaw) * s;
  shootAt(g, { x: c.x, y: c.y - .32, z: c.z, arm: 'pistol', gunMat: () => mat(x, c.y + 1.12, z, yaw) }, 'pistol', .42);
}

/** A walker who was attacked, or saw it from near, and has the nerve: not more than two at a time. */
export function anger(g, p) {
  if (p.state === 'fight') return true;
  if (!p.arm || p.cop || p.dead || p.keep || ['fall', 'lie', 'rest', 'x'].includes(p.state) || g.player.down > 0 || g.losing) return false;
  p.brave ??= R() < .65;
  if (!(p.brave || p.struck) || Math.hypot(p.x - g.player.x, p.z - g.player.z) > 30 || g.crowd.peds.filter((q) => q.state === 'fight').length > 1) return false;
  p.state = 'fight'; p.mad = 11; p.cool = .9 + R() * .7; p.sees = true;
  if (!g.crowd.warned) { g.crowd.warned = true; g.ui.toast('บางคนพกอาวุธ ระวังโดนสู้กลับ'); }
  return true;
}

/** ... until the anger is gone or the player is. */
export function brawl(g, t, dt) {
  const p = g.player, q = p.car ?? p, dx = q.x - t.x, dz = q.z - t.z, d = Math.hypot(dx, dz) || 1, see = sees(g, t, dt, 50), gun = t.arm !== 'bat';
  t.mad -= dt * (see ? .45 : 1.6); t.aim = false; t.drawn = true;
  if (t.mad < 0 || d > 55 || p.down > 0 || g.losing) { t.drawn = false; t.struck = false; t.state = 'x'; g.crowd.scare(t, p.x, p.z, 6); return; }
  if (gun && see && d < 22) duel(g, t, dt, { acc: .5 });
  else if (!gun && d < 1.55 + (p.car ? 1.2 : 0)) {
    t.yaw = turn(t.yaw, Math.atan2(dx, dz), 10 * dt); t.cool -= dt;
    if (t.cool < 0) { t.cool = 1.6 + R() * .7; t.play('Swing', 1.1); t.t = 0; g.after(.42, () => { if (t.state === 'fight' && Math.hypot(p.x - t.x, p.z - t.z) < 1.95) { if (p.car) p.car.damage(g, 4, t.x, t.z); else { p.shot(5, false); g.sound.hit(p, .5); } } }); } else if (t.clip !== 'Swing' || t.done()) t.play('Work', 1.3);
  } else { t.x += dx / d * 3.9 * dt; t.z += dz / d * 3.9 * dt; t.yaw = turn(t.yaw, Math.atan2(dx, dz), 9 * dt); t.play('Run', 1.3); }
  const h = g.phys.walls(t, .35, t.y + .5, t.y + 1.6); if (h?.door) g.doors.set(h.door.o, h.door.n, true);
}
