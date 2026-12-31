// Plays the built game in a real browser and checks that it works. Usage: npm run build && npm test
// Needs Playwright with Chromium (npm i -g playwright && npx playwright install chromium).
const { spawn } = require('node:child_process');
const path = require('node:path');
let chromium;
try { ({ chromium } = require('playwright')); } catch { console.error('Playwright is not installed'); process.exit(2); }
const PORT = 5231, URL = process.env.GAME_URL || `http://localhost:${PORT}/`, only = process.argv[2];
const ok = (c, m, v = '') => { if (!c) throw new Error(`${m} ${JSON.stringify(v)}`); };

// waits in game time: without a graphics card frames are slow and real seconds say little
const played = async (p, s) => { const t = await p.evaluate(() => game.time); await p.waitForFunction((x) => game.time > x, t + s, { timeout: 40000 }); };

const T = {
  async walk({ p, ev }) {
    await ev(() => { game.manual = false; });
    const a = await ev(() => [game.player.x, game.player.z]);
    await p.keyboard.down('KeyW'); await played(p, 1.5); await p.keyboard.up('KeyW');
    const b = await ev(() => [game.player.x, game.player.z]);
    ok(Math.hypot(a[0] - b[0], a[1] - b[1]) > 2, 'W key does not walk', [a, b]);
    await p.keyboard.press('KeyM'); ok(await p.isVisible('#fm'), 'map does not open'); await p.keyboard.press('KeyM');
    await p.keyboard.press('Escape'); ok(await p.isVisible('text=ปุ่มควบคุม'), 'menu does not open'); await p.click('[data-a=back]');
    ok(!(await ev(() => game.paused)), 'still paused');
  },
  async drive({ ev }) {
    const r = await ev(() => { const n = game.near(700, -188), q = game.M.along(n.e, 20), y = Math.atan2(q[2], q[3]), out = {}; for (const k of ['sedan', 'hatch', 'pickup', 'van', 'police', 'truck', 'motorbike', 'tuktuk']) { game.crowd.maxCars = 0; game.vehicles.length = 0; const c = new game.Vehicle(k, q[0] + 2.7 * q[3], q[1] - 2.7 * q[2], y); game.vehicles.push(c); go(c.x, c.z); game.player.enter(c); run(3, { z: 1 }); const v = c.v; run(3, { z: -.6 }); out[k] = [v, Math.hypot(c.x - q[0], c.z - q[1])]; game.player.leave(); } return out; });
    for (const [k, [v, d]] of Object.entries(r)) ok(v > 5 && d > 5, `${k} does not drive`, r[k]);
    const b = await ev(() => { const q = game.M.piers[0]; go(q.x, q.z); run(.6); const c = game.vehicles.find((v) => v.boat); game.player.enter(c); run(5, { z: 1 }); return [c.v, game.M.sample(game.M.water, c.x, c.z)]; });
    ok(b[0] > 4 && b[1] < 0, 'boat', b);
  },
  async destroy({ ev }) {
    const r = await ev(() => { game.police.spawn = () => {}; const seen = {}, bad = []; for (const o of game.M.items) { if (!game.M.isBuilding(o.m) || seen[o.m]) continue; seen[o.m] = 1; const s = game.M; void s; game.player.hp = 100; game.player.down = 0; const L = game.destroy.state(o), n0 = L.left; if (game.destroy.unsupported(L).length) bad.push([o.m, 'falls by itself']); for (let i = 0; i < 40 && L.left > n0 * .3; i++) { const a = i * 2.4, k = L.L.filter((c) => L.alive[c.i])[0]; if (!k) break; const c = Math.cos(o.yaw), q = Math.sin(o.yaw); void a; game.destroy.hit(o.x + k.c[0] * c + k.c[2] * q, o.y + k.c[1], o.z - k.c[0] * q + k.c[2] * c, 4.6, 2.6); } if (L.left > n0 * .3) bad.push([o.m, L.left, n0]); } run(3); return { kinds: Object.keys(seen).length, bad, bodies: game.destroy.bodies.length }; });
    ok(r.kinds >= 24 && !r.bad.length && r.bodies <= 170, 'some buildings cannot be destroyed', r);
    const h = await ev(() => { const o = game.M.items.find((q) => q.m === 'woodhouse' && !game.phys.damaged.has(q)); let n = 0; const c = game.phys.boxes(o); void c; for (let i = 0; i < 8; i++) n += game.destroy.hit(o.x + Math.sin(o.yaw) * 4, 3.4, o.z + Math.cos(o.yaw) * 4, 1.3, 1.05); const t = game.M.items.find((q) => q.m === 'mango' && !q.gone); game.destroy.topple(t, 5, 0); run(2); game.destroy.repairAll(); return [n, t.gone, game.phys.damaged.size]; });
    ok(h[0] > 0 && !h[1] && h[2] === 0, 'hammer / tree / repair', h);
  },
  async life({ ev }) {
    const r = await ev(() => { const o = {}, p = game.player; const s = game.M.stalls[3]; go(s.x + Math.sin(s.yaw) * 2, s.z + Math.cos(s.yaw) * 2); game.crowd.maxCars = 0; p.food = 20; run(1); const a = game.jobs.action(); o.stall = a?.label; a?.run(); o.food = p.food; const m0 = p.money; const c = new game.Vehicle('tuktuk', 0, 0, 0); game.vehicles.push(c); const n = game.near(300, 400), q = game.M.along(n.e, n.s); c.x = q[0]; c.z = q[1]; p.enter(c); game.jobs.action().run(); for (let i = 0; i < 2; i++) { const k = game.jobs.mark; c.x = k.x; c.z = k.z; c.v = 0; run(.3); } o.taxi = p.money - m0; game.jobs.stop(); const f = game.jobs.shops[0]; go(f.x, f.z); run(.2); const b = game.jobs.action(); o.shop = b?.label; b?.run(); o.open = game.ui.isOpen; game.ui.close(); const l = game.M.lm.sanphet, seen = game.jobs.seen.size; go(l.x + 5, l.z + l.d / 2 - 3); run(.2); o.found = game.jobs.seen.size - seen; return o; });
    ok(r.stall?.includes('กิน') && r.food > 40 && r.taxi > 0 && r.shop && r.open && r.found === 1, 'life', r);
  },
  async police({ p, ev }) {
    const r = await ev(() => { const n = game.near(700, -188), q = game.M.along(n.e, n.s); go(q[0] + 8 * q[3], q[1] - 8 * q[2]); let t = 0; for (; t < 60 && !game.losing; t += 1.5) { game.heat = 3.2; game.player.hp = 100; game.player.down = 0; run(1.5, {}, () => game.losing); } return [t, game.losing, game.police.cars.length]; });
    ok(r[1], 'never arrested', r);
    await p.waitForFunction('!game.losing', null, { timeout: 15000 });
    const a = await ev(() => { run(.2); return [game.heat, game.player.money, game.police.cars.length, game.losing, game.jobs.seen.size]; });
    ok(a[0] === 0 && a[1] === 425 + 100 * a[4] && a[2] === 0 && !a[3], 'arrest', a);
  },
  async traffic({ ev }) {
    const r = await ev(() => { go(640, -188); let v = 0, n = 0, off = 0, stuck = 0; for (let i = 0; i < 12; i++) { game.player.hp = 100; run(4); const V = game.vehicles.filter((c) => c.ai); if (i > 5) for (const c of V) { v += Math.abs(c.v); n++; if (game.near(c.x, c.z).d > 8) off++; if (c.ai.stuck > 20) stuck++; } } return { v: v / n, n, off: off / n, stuck: stuck / n, hp: Math.min(...game.vehicles.map((c) => c.hp)) }; });
    ok(r.v > 4 && r.off < .05 && r.stuck < .15, 'traffic jam', r);
  },
  async save({ p, ev }) {
    const a = await ev(() => { const o = game.M.items.find((q) => q.m === 'store'); go(o.x + 25, o.z + 25); game.explode(o.x, 3, o.z, 1); game.player.money = 777; const d = game.phys.damaged.get(o); return [game.save(), d.left]; });
    await p.reload(); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await ev(() => { game.manual = true; }); await p.click('[data-a=go]');
    const b = await ev(() => { const d = [...game.phys.damaged.values()][0]; return [game.player.money, d?.o.m, d?.left]; });
    ok(a[0] && b[0] === 777 && b[1] === 'store' && b[2] === a[1], 'save', [a, b]);
  },
  async phone({ p, ev }) {
    const m = await ev(() => { run(.1); const r = (s) => document.querySelector(s).getBoundingClientRect(), all = [...document.querySelectorAll('#pad button, #stick, #tbtn button')].map((e) => [e.dataset.k ?? 'stick', e.getBoundingClientRect()]), hit = []; for (let i = 0; i < all.length; i++) { const a = all[i][1]; if (a.left < 0 || a.top < 0 || a.right > innerWidth || a.bottom > innerHeight) hit.push(all[i][0] + ' off screen'); for (let j = i + 1; j < all.length; j++) { const b = all[j][1]; if (a.left < b.right - 9 && b.left < a.right - 9 && a.top < b.bottom - 9 && b.top < a.bottom - 9) hit.push(all[i][0] + '×' + all[j][0]); } } void r; return hit; });
    ok(!m.length, 'controls overlap', m);
    await ev(() => { game.manual = false; });
    const a = await ev(() => [game.player.x, game.player.z]), s = await p.locator('#stick').boundingBox(), c = await p.context().newCDPSession(p), x = s.x + s.width / 2, y = s.y + s.height / 2;
    await c.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] }); await c.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x, y: y - 60 }] }); await played(p, 1.5); await c.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    const b = await ev(() => [game.player.x, game.player.z, ...game.input.stick]);
    ok(Math.hypot(a[0] - b[0], a[1] - b[1]) > 2 && b[2] === 0 && b[3] === 0, 'stick', [a, b]);
  },
};

async function one(n) {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });      // one browser each: pages of one browser share the renderer
  const t0 = Date.now(), ph = n === 'phone', c = await b.newContext(ph ? { viewport: { width: 844, height: 390 }, hasTouch: true, isMobile: true } : { viewport: { width: 640, height: 360 } }), p = await c.newPage(), errs = [];
  p.on('pageerror', (e) => errs.push(String(e.stack || e).slice(0, 300)));
  p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text().slice(0, 300)); });
  const ev = (f, a) => p.evaluate(f, a);
  try {
    await p.goto(URL); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await ev(() => { game.manual = true; }); await p.click('[data-a=new]');
    await ev(() => { game.manual = true; window.run = (s, inp = {}, cb) => { game.input.read = () => ({ x: 0, z: 0, ...inp }); for (let t = 0; t < s; t += 1 / 40) { game.step(1 / 40); if (cb?.()) break; } delete game.input.read; game.render(1 / 40); }; window.go = (x, z, yaw = 0) => { const q = game.player; if (q.car) q.leave(); Object.assign(q, { down: 0, hp: 100, x, z, y: 2.3, yaw, vy: 0, speed: 0 }); game.cam.yaw = yaw; }; });
    await T[n]({ p, ev });
    if (process.env.SHOTS) await p.screenshot({ path: path.join(process.env.SHOTS, `t_${n}.png`) });
    ok(!errs.length, 'browser errors', errs.slice(0, 3));
    console.log(`PASS ${n} ${((Date.now() - t0) / 1000).toFixed(0)} s`);
    return true;
  } catch (e) { console.log(`FAIL ${n}: ${String(e.message ?? e).slice(0, 900)} ${errs.slice(0, 2).join(' | ')}`); return false; } finally { await b.close(); }
}

(async () => {
  let sv;
  if (!process.env.GAME_URL) { sv = spawn(process.execPath, [path.join(__dirname, '../node_modules/vite/bin/vite.js'), 'preview', '--port', PORT, '--strictPort'], { cwd: path.join(__dirname, '..'), stdio: 'ignore' }); await new Promise((r) => setTimeout(r, 1500)); }
  const L = Object.keys(T).filter((k) => !only || k === only), res = [];
  await Promise.all([0, 1, 2].map(async () => { while (L.length) res.push(await one(L.shift())); }));
  sv?.kill();
  console.log(`${res.filter(Boolean).length}/${res.length} passed`);
  process.exit(res.every(Boolean) ? 0 : 1);
})();
