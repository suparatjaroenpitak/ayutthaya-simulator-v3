// Two players meet in the online mode, against the Firebase emulator (no real account or project is touched).
// npx firebase-tools emulators:start --only auth,database --project demo-ayutthaya   (needs Java), then: npm run build && npm run test:online
const { spawn } = require('node:child_process');
const path = require('node:path');
const { chromium } = require('playwright');
const PORT = 5232, URL = `http://localhost:${PORT}/?q=low&emu=1`, DB = 'http://127.0.0.1:9000', NS = 'ns=demo-ayutthaya-default-rtdb';
const ok = (c, m, v = '') => { if (!c) throw new Error(`${m} ${JSON.stringify(v)}`); console.log(`  ok ${m}`); };
const args = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'];

(async () => {
  const sv = spawn(process.execPath, [path.join(__dirname, '../node_modules/vite/bin/vite.js'), 'preview', '--port', PORT, '--strictPort'], { cwd: path.join(__dirname, '..'), stdio: 'ignore' });
  const B = [], errs = []; let bad = 0;
  const open = async (o = {}) => {
    const b = await chromium.launch({ args }), c = await b.newContext({ viewport: { width: 640, height: 400 }, locale: 'th-TH', ...o }), p = await c.newPage(); B.push(b);
    p.on('pageerror', (e) => errs.push(String(e.stack).slice(0, 300)));
    await p.goto(URL); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 });
    return p;
  };
  /** The emulator takes a made-up Google account. The real Google window is not part of this test. */
  const login = async (p, mail, name) => {
    await p.click('[data-a=net]'); await p.click('[data-a=play]'); await p.waitForSelector('[data-n=in]:not([disabled])', { timeout: 20000 });
    await p.evaluate(([email, name]) => { const o = game.online; o.signIn = async () => { await o.U.signInWithCredential(o.auth, o.U.GoogleAuthProvider.credential(JSON.stringify({ sub: email, email, email_verified: true, name }))); o.user = o.auth.currentUser; }; }, [mail, name]);
    await p.click('[data-n=in]'); await p.waitForSelector('[data-n=join]:not([disabled])', { timeout: 20000 });
  };
  const enter = async (p, name, room) => { await p.fill('[data-m=name]', name); if (room) await p.selectOption('[data-m=room]', String(room)); await p.click('[data-n=join]'); await p.waitForFunction('game.online.on', null, { timeout: 15000 }); await p.evaluate(() => { while (game.ui.talking) game.ui.nextTalk(); }); };
  try {
    await new Promise((r) => setTimeout(r, 1200));
    await fetch(`${DB}/.json?${NS}`, { method: 'DELETE', headers: { Authorization: 'Bearer owner' } });
    const [a, b] = await Promise.all([open(), open({ viewport: { width: 844, height: 390 }, hasTouch: true, isMobile: true })]);
    await Promise.all([login(a, 'a@example.com', 'Real Name A'), login(b, 'b@example.com', 'Real Name B')]);
    ok(true, 'sign in, computer and phone');
    if (process.env.SHOTS) { await a.screenshot({ path: path.join(process.env.SHOTS, 'net_p1.png') }); await b.screenshot({ path: path.join(process.env.SHOTS, 'net_p2.png') }); }
    await enter(a, 'สมชาย', 2); await enter(b, '<b>x</b>');
    ok(await b.evaluate(() => game.online.room) === 2, 'automatic city = the one with a player');
    await a.waitForFunction('[...game.online.others.values()][0]?.x !== undefined'); await b.waitForFunction('[...game.online.others.values()][0]?.x !== undefined');
    ok(await a.evaluate(() => document.querySelector('#names span').textContent === '<b>x</b>' && !document.querySelector('#names b')), 'names are shown as plain text');
    await a.waitForTimeout(2500);
    await a.evaluate(() => { const n = game.near(700, -188), q = game.M.along(n.e, 60), c = new game.Vehicle('songthaew', q[0], q[1], Math.atan2(q[2], q[3])); game.crowd.maxCars = 0; game.vehicles.push(c); Object.assign(game.player, { x: q[0], z: q[1], y: 2.3 }); game.player.enter(c); });
    await a.keyboard.down('KeyW'); await a.waitForTimeout(3000); await a.keyboard.up('KeyW');
    await b.waitForFunction('[...game.online.others.values()][0].car?.kind === "songthaew"');
    await a.evaluate(() => { game.player.car.v = 0; }); await a.waitForTimeout(3500);
    const at = await a.evaluate(() => [game.player.car.x, game.player.car.z]), seen = await b.evaluate(() => { const o = [...game.online.others.values()][0]; return [o.x, o.z, o.man.clip]; });
    ok(Math.hypot(at[0] - seen[0], at[1] - seen[1]) < 3 && seen[2] === 'Drive', 'the other sees the same vehicle in the same place', [at, seen]);
    await b.evaluate(() => game.online.toggleSay()); await b.click('#say [data-i="1"]'); await a.waitForFunction('document.querySelector("#names i").textContent === "ตามมาเลย" && document.querySelector("#toast").textContent.includes("ตามมาเลย")', null, { timeout: 8000 });
    ok(true, 'phrases arrive');
    if (process.env.SHOTS) { await b.evaluate(() => { const o = [...game.online.others.values()][0]; Object.assign(game.player, { x: o.x + 6, z: o.z + 6, y: 2.3 }); game.cam.yaw = Math.atan2(-6, -6); game.cam.pitch = .15; }); await a.evaluate(() => game.online.say(0)); await b.waitForTimeout(3000); await b.screenshot({ path: path.join(process.env.SHOTS, 'net_b.png') }); }
    // what is stored, and what the rules refuse
    const all = JSON.stringify(await (await fetch(`${DB}/.json?${NS}`, { headers: { Authorization: 'Bearer owner' } })).json());
    ok(!/example\.com|Real Name/.test(all), 'no e-mail or real name in the database');
    const [t, u, v] = await a.evaluate(async () => [await game.online.user.getIdToken(), game.online.user.uid, [...game.online.others.keys()][0]]);
    const put = async (p, d, k = t) => (await fetch(`${DB}/${p}.json?${NS}${k ? `&auth=${k}` : ''}`, { method: 'PUT', body: JSON.stringify(d) })).status, good = { n: 'a', l: '0-0', s: 'q', t: { '.sv': 'timestamp' }, p: '1,2,3,4,Idle,1' };
    ok((await fetch(`${DB}/rooms/r2.json?${NS}`)).status === 401, 'nothing can be read without signing in');
    ok(await put(`rooms/r3/${u}`, good) === 200, 'own place can be written'); await fetch(`${DB}/rooms/r3/${u}.json?${NS}&auth=${t}`, { method: 'DELETE' });
    const no = [await put(`rooms/r2/${v}`, good), await put(`rooms/r9/${u}`, good), await put(`rooms/r3/${u}`, good, ''), await put(`rooms/r3/${u}`, { ...good, n: 'x'.repeat(40) }), await put(`rooms/r3/${u}`, { ...good, p: 'x'.repeat(400) }), await put(`rooms/r3/${u}`, { ...good, z: 1 }), await put(`rooms/r3/${u}`, { ...good, t: 5 }), await put('x', 1)];
    ok(no.every((s) => s === 401), 'the rules refuse other players, long texts and unknown fields', no);
    const junk = await b.evaluate(() => { const o = [...game.online.others.values()][0]; for (const p of ['a,b,c,d', '1e99,0,0,0,=__proto__,1,1,z', '1,1,1,1,=zzz,1,1,1', '9999,1,1,1,constructor,NaN', '']) o.add(p, performance.now()); game.online.update(.05); return Number.isFinite(o.x); });
    ok(junk, 'broken data does no harm');
    // second window with the same account, then leaving
    for (const p of [a, b]) await p.evaluate(() => { game.manual = true; });         // lighter while the third page loads
    const a2 = await a.context().newPage(); await a2.goto(URL); await a2.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await a2.click('[data-a=net]'); await a2.click('[data-a=play]'); await a2.waitForSelector('[data-n=join]:not([disabled])', { timeout: 20000 });
    for (const p of [a, b]) await p.evaluate(() => { game.manual = false; }); ok(true, 'still signed in after opening the page again'); await enter(a2, 'สมชาย', 2);
    await a.waitForFunction('!game.online.on', null, { timeout: 10000 }); await b.waitForTimeout(1000);
    ok(await b.evaluate(() => game.online.others.size) === 1 && await a2.evaluate(() => game.online.on), 'a second window takes over from the first');
    await a2.close(); await b.waitForFunction('game.online.others.size === 0', null, { timeout: 15000 }); ok(true, 'closing the page removes the player');
    await b.evaluate(() => { while (game.ui.talking) game.ui.nextTalk(); if (!game.ui.isOpen) game.key('Escape'); }); await b.click('[data-a=net]'); await b.click('[data-n=out]'); await b.waitForSelector('[data-n=in]:not([disabled])');
    ok(await (await fetch(`${DB}/.json?${NS}`, { headers: { Authorization: 'Bearer owner' } })).json() === null, 'signing out leaves nothing behind');
    ok(!errs.length, 'no browser errors', errs.slice(0, 3)); console.log('PASS online');
  } catch (e) { bad = 1; console.log(`FAIL online: ${String(e.message).slice(0, 900)}`, errs.slice(0, 3)); if (process.env.SHOTS) for (const [i, b] of B.entries()) await b.contexts()[0].pages()[0].screenshot({ path: path.join(process.env.SHOTS, `fail${i}.png`) }).catch(() => {}); }
  for (const b of B) await b.close();
  sv.kill(); process.exit(bad);
})();
