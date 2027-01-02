// The Unreal side without Unreal: the real game in Chromium sends to the real C++ of output/unreal/Source (tests/unreal/core.cpp).
// Usage: npm run unreal && node tests/unreal.cjs     Needs Playwright, clang++ or g++, zlib. SHOTS=folder keeps the pictures.
const { spawn, execFileSync } = require('node:child_process'), fs = require('node:fs'), os = require('node:os'), path = require('node:path'), { chromium } = require('playwright');
const root = path.join(__dirname, '..'), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'ayu-')), shots = process.env.SHOTS || tmp, PORT = 5377;
const ok = (c, m, v = '') => { if (!c) throw new Error(`${m} ${JSON.stringify(v)}`); };
(async () => {
  const t0 = Date.now(), bin = path.join(tmp, 'core'), cc = ['clang++', 'g++'].find((c) => { try { execFileSync(c, ['--version'], { stdio: 'ignore' }); return true; } catch { return false; } });
  fs.mkdirSync(shots, { recursive: true });
  execFileSync(cc, ['-std=c++20', '-O2', '-Wall', '-I' + path.join(root, 'output/unreal/Source/Ayutthaya/Public'), path.join(__dirname, 'unreal/core.cpp'), '-lz', '-lpthread', '-o', bin], { stdio: 'inherit' });
  const core = spawn(bin, [path.join(root, 'output/unreal'), String(PORT)], { stdio: ['pipe', 'pipe', 'inherit'] }), wait = [];
  let rest = ''; core.stdout.on('data', (d) => { rest += d; for (let i; (i = rest.indexOf('\n')) >= 0;) { wait.shift()?.(rest.slice(0, i)); rest = rest.slice(i + 1); } });
  const say = (l) => new Promise((r) => { wait.push((t) => r(t === 'ready' ? t : JSON.parse(t))); if (l) core.stdin.write(l + '\n'); });
  await say('');
  const b = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] }); let code = 0;
  try {
    const p = await b.newPage({ viewport: { width: 1280, height: 720 } }), err = [];
    p.on('pageerror', (e) => err.push(e.message)); p.on('console', (m) => { if (m.type() === 'error' && !/favicon|ERR_|googleapis/.test(m.text())) err.push(m.text()); });
    const ev = (f, a) => p.evaluate(f, a), tell = (o) => say('tell ' + JSON.stringify(o)), sleep = (t) => new Promise((r) => setTimeout(r, t));
    // other pages and folders get nothing
    const http = require('node:http'), ask = (pa, h = {}) => new Promise((r) => http.get({ host: '127.0.0.1', port: PORT, path: pa, headers: { host: 'localhost:' + PORT, ...h } }, (q) => { q.resume(); r(q.statusCode); }));
    ok(await ask('/../Setup/models.txt') === 404 && await ask('/index.html') === 200 && await ask('/', { host: 'evil.example' }) === 400, 'server guards');
    await p.goto(`http://localhost:${PORT}/?ue=1`);
    await p.waitForFunction(() => window.game?.ready, null, { timeout: 60000 });
    for (let i = 0; i < 100 && !(await ev(() => Object.values(game.A.models).every((m) => !m.wait) && !!game.A.hold)); i++) await sleep(200);
    await ev(() => { game.begin(false); game.hour = 10; game.weather.rain = 0; });
    await sleep(3000);
    const s = await say('stat'); if (process.env.SHOW) console.log(JSON.stringify(s).slice(0, 1500));
    ok(!err.length, 'errors', err); ok(s.bad === 0 && s.messages > 5, 'messages', s);
    const want = await ev(() => { const c = {}; for (const q of game.world.cells) for (const [m, g] of q.t) c[m] = (c[m] ?? 0) + g.list.length; return c; });
    for (const m in want) if (!/^(grass|lawn|bund|bed)/.test(m)) ok((s.by[m] ?? 0) >= want[m], 'not all copies of ' + m, [s.by[m], want[m]]);
    ok(s.grabbed === 1, 'mouse'); ok(s.people > 0, 'nobody there', s.people); ok(s.shapes > 400, 'ground and roads', s.shapes);
    // the mouse and the keys of Unreal move the game
    for (let i = 0; i < 30 && await ev(() => !!game.ui.talking); i++) { await tell({ k: 'key', code: 'KeyE', down: true }); await tell({ k: 'key', code: 'KeyE', down: false }); await sleep(120); }        // the talk at the start
    ok(await ev(() => !game.ui.talking && !game.ui.isOpen), 'talk'); await ev(() => game.input.lock());
    const a = await ev(() => [game.cam.yaw, game.player.x, game.player.z]); await tell({ k: 'look', x: 200, y: 0 }); await tell({ k: 'key', code: 'KeyW', down: true }); await sleep(2500); await tell({ k: 'key', code: 'KeyW', down: false });
    const c = await ev(() => [game.cam.yaw, game.player.x, game.player.z]); ok(Math.abs(c[0] - a[0]) > .2 && Math.hypot(c[1] - a[1], c[2] - a[2]) > 1, 'keys and mouse', [a, c]);
    await tell({ k: 'key', code: 'Escape', down: true }); await sleep(800); ok((await say('stat')).grabbed === 0 && await ev(() => game.ui.isOpen), 'menu lets the mouse go'); await ev(() => game.ui.close()); await ev(() => game.input.lock());
    // pictures of several places, painted only from what was sent
    const look = async (name, f) => { await ev(f); await sleep(1800); const r = await say(`shot ${path.join(shots, name + '.ppm')} 640 360`); if (process.env.SHOW) console.log(name, JSON.stringify(r)); ok(!r.missing && r.painted > .5, name, r); ok(r.front > r.back * 2, name + ': inside out', r); return r; };
    await look('street', () => { const P = game.player; P.x = 560; P.z = 205; P.y = game.M.LAND + .1; game.cam.yaw = P.yaw = 2.6; game.cam.pitch = .12; });
    await look('temple', () => { const q = game.M.lm.sanphet, P = game.player; P.x = q.x + 60; P.z = q.z + 60; P.y = game.M.LAND + .1; game.cam.yaw = P.yaw = -2.35; game.cam.pitch = .05; });
    await look('night', () => { const P = game.player; P.x = 560; P.z = 205; game.cam.yaw = 2.6; game.hour = 21; });
    // rest heals in the Unreal project as well: E sits down, sent the way the engine sends it
    await ev(() => { const g = game, P = g.player, o = g.M.items.find((i) => i.m === 'shop3' && !i.gone); for (const s of g.eat.fixed(o)) { if (s.lie || P.sit) continue; for (const r of [.7, .9, 1.1]) for (let a = 0; a < 16; a++) { const t = { x: s.bx + Math.sin(a * .3927) * r, z: s.bz + Math.cos(a * .3927) * r }, w = { ...t }; g.phys.walls(w, .34, s.y + .5, s.y + 1.7); if (Math.hypot(w.x - t.x, w.z - t.z) > .04) continue; P.x = t.x; P.z = t.z; P.y = s.y; if (g.eat.rest()) { P.hp = 30; P.hurtT = 0; return; } } } });
    await tell({ k: 'key', code: 'KeyE', down: true }); await sleep(200); await tell({ k: 'key', code: 'KeyE', down: false }); await p.waitForFunction(() => game.player.sit && game.player.healing && game.player.hp > 34, null, { timeout: 15000 }); await ev(() => { game.eat.rise(); game.player.x = 560; game.player.z = 205; });
    const n = await say('stat'); ok(n.night > .9 && n.lamps > 3, 'lamps', [n.night, n.lamps]);
    // standing still costs nearly nothing
    await ev(() => { game.crowd.maxCars = game.crowd.maxPeds = 0; game.vehicles.length = 0; game.crowd.peds.length = 0; }); await sleep(600); const q0 = await say('stat'); await sleep(1500); const q1 = await say('stat'); const each = (q1.bytes - q0.bytes) / Math.max(1, q1.messages - q0.messages); ok(each < 400000, 'too much is sent', each);
    // a broken building arrives as shapes, and its list loses one copy
    const k = await ev(() => { game.hour = 10; const o = game.world.near(560, 205).filter((o) => o.m === 'shop3')[0]; game.explode(o.x, 4, o.z + 6, 1.4); return [o.m]; }); await sleep(1500); const d = await say('stat'); ok(d.by.shop3 < q1.by.shop3 && d.by.kind2 > q1.by.kind2, 'broken building', [k, q1.by.shop3, d.by.shop3, q1.by.kind2, d.by.kind2]);
    await p.reload(); await p.waitForFunction(() => window.game?.ready, null, { timeout: 60000 }); await sleep(1500); const r = await say('stat'); ok(r.bad === 0 && r.messages > d.messages, 'after loading anew', r);
    ok(!err.length, 'errors', err);
    console.log('PASS unreal', Math.round((Date.now() - t0) / 1000), 's,', Math.round(each / 1000), 'kB a picture');
  } catch (e) { console.log('FAIL unreal:', e.message.slice(0, 900)); code = 1; }
  await b.close(); core.stdin.write('quit\n'); setTimeout(() => { core.kill(); fs.rmSync(tmp, { recursive: true, force: true }); process.exit(code); }, 300);
})();
