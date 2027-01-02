// Two players meet in a room and talk, others come as bare requests, against the Firebase emulator (no real account or project is touched).
// npx firebase-tools@14 emulators:start --only auth,database --project demo-ayutthaya   (needs Java), then: npm run build && npm run test:online
const { spawn } = require('node:child_process');
const path = require('node:path');
const { chromium } = require('playwright');
const PORT = 5232, URL = `http://localhost:${PORT}/?q=low&emu=1`, DB = 'http://127.0.0.1:9000', NS = 'ns=demo-ayutthaya-default-rtdb';
const ok = (c, m, v = '') => { if (!c) throw new Error(`${m} ${JSON.stringify(v)}`); console.log(`  ok ${m}`); };
const args = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream', '--disable-features=WebRtcHideLocalIpsWithMdns', '--autoplay-policy=no-user-gesture-required'];

(async () => {
  const sv = spawn(process.execPath, [path.join(__dirname, '../node_modules/vite/bin/vite.js'), 'preview', '--outDir', process.env.OUT_DIR || 'dist', '--port', PORT, '--strictPort'], { cwd: path.join(__dirname, '..'), stdio: 'ignore' });
  const B = [], errs = []; let bad = 0;
  /** The game runs as usual but draws only for pictures: two pages without a graphics card would take minutes. */
  const light = async (p) => { await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await p.evaluate(() => { game.manual = true; game.crowd.maxCars = game.crowd.maxPeds = 0; setInterval(() => { if (game.on && !game.paused) game.step(.05); game.online.update(.05); game.ui.update(.05); }, 50); }); };
  const open = async (o = {}) => {
    const b = await chromium.launch({ args }), c = await b.newContext({ viewport: { width: 640, height: 400 }, locale: 'th-TH', permissions: ['microphone'], ...o }), p = await c.newPage(); B.push(b);
    p.on('pageerror', (e) => errs.push(String(e.stack).slice(0, 300)));
    await p.goto(URL); await light(p);
    return p;
  };
  /** The emulator takes a made-up Google account. The real Google window is not part of this test. */
  const login = async (p, mail, name) => {
    await p.click('[data-a=net]'); await p.click('[data-a=play]'); await p.waitForSelector('[data-n=in]:not([disabled])', { timeout: 20000 });
    await p.evaluate(([email, name]) => { const o = game.online; o.signIn = async () => { await o.U.signInWithCredential(o.auth, o.U.GoogleAuthProvider.credential(JSON.stringify({ sub: email, email, email_verified: true, name }))); o.user = o.auth.currentUser; }; }, [mail, name]);
    await p.click('[data-n=in]'); await p.waitForSelector('[data-n=new]:not([disabled])', { timeout: 20000 });
  };
  const google = (p, mail, name) => p.evaluate(([email, name]) => { const o = game.online; o.signIn = async () => { await o.U.signInWithCredential(o.auth, o.U.GoogleAuthProvider.credential(JSON.stringify({ sub: email, email, email_verified: true, name }))); o.user = o.auth.currentUser; }; }, [mail, name]);
  const quiet = (p) => p.evaluate(() => { while (game.ui.talking) game.ui.nextTalk(); });
  const admin = async (q = '') => (await fetch(`${DB}/${q}.json?${NS}`, { headers: { Authorization: 'Bearer owner' } })).json();
  /** A player without a browser: only an account and its requests. */
  const guest = async (mail) => { const r = await (await fetch('http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1/accounts:signInWithIdp?key=demo', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ requestUri: 'http://localhost', returnSecureToken: true, postBody: `providerId=google.com&id_token=${encodeURIComponent(JSON.stringify({ sub: mail, email: mail, email_verified: true }))}` }) })).json(); return [r.idToken, r.localId]; };
  const send = async (m, q, d, k) => (await fetch(`${DB}/${q}.json?${NS}${k ? `&auth=${k}` : ''}`, { method: m, body: d === undefined ? undefined : JSON.stringify(d) })).status;
  const shot = async (p, n) => { if (!process.env.SHOTS) return; await p.evaluate(() => { for (let i = 0; i < 4; i++) game.render(.3, .01); }); await p.screenshot({ path: path.join(process.env.SHOTS, `net_${n}.png`) }); };
  try {
    await new Promise((r) => setTimeout(r, 1200));
    await fetch(`${DB}/.json?${NS}`, { method: 'DELETE', headers: { Authorization: 'Bearer owner' } });
    await fetch(`${DB}/stats.json?${NS}`, { method: 'DELETE', headers: { Authorization: 'Bearer owner' } });
    const [a, b] = await Promise.all([open(), open({ viewport: { width: 844, height: 390 }, hasTouch: true, isMobile: true })]);
    await Promise.all([login(a, 'a@example.com', 'Real Name A'), login(b, 'b@example.com', 'Real Name B')]);
    ok(true, 'sign in, computer and phone'); await shot(a, 'list');
    // the lobby
    await a.fill('[data-m=name]', 'สมชาย'); await a.click('[data-n=new]'); await a.waitForFunction('game.online.on', null, { timeout: 15000 });
    const code = await a.evaluate(() => game.online.code); ok(/^[A-HJ-NP-Z2-9]{5}$/.test(code), 'a room with a code', code);
    await b.fill('[data-m=name]', '<b>x</b>'); await b.click('[data-n=again]'); await b.waitForSelector(`[data-c="${code}"]`); await shot(b, 'rooms');
    await b.fill('[data-m=code]', 'ZZZZZ'); await b.click('[data-n=code]'); await b.waitForFunction('document.querySelector(".msg").textContent.includes("ไม่พบห้อง")'); ok(true, 'a wrong code is told');
    await b.fill('[data-m=code]', code.toLowerCase()); await b.click('[data-n=code]'); await b.waitForFunction('game.online.on', null, { timeout: 15000 });
    await a.waitForFunction('document.querySelectorAll(".seat:not(.none)").length === 2');
    ok(await a.evaluate(() => document.querySelector('.seats').textContent.includes('<b>x</b>') && document.querySelector('[data-n=go]').disabled), 'the lobby shows both; the host waits until the other is ready');
    // voice, already in the lobby
    for (const p of [a, b]) await p.waitForFunction('[...game.online.voice.peers.values()][0]?.state === "on"', null, { timeout: 20000 });
    const heard = (p) => p.evaluate(async () => { const c = [...game.online.voice.peers.values()][0]; let e = 0; for (const r of (await c.pc.getStats()).values()) if (r.type === 'inbound-rtp' && r.kind === 'audio') e += r.packetsReceived ?? 0; return e; });      // nothing at all is sent in silence
    const q0 = await heard(b); await b.waitForTimeout(1500); const q1 = await heard(b); ok(q1 - q0 < 1e-6, 'silence while nobody presses', [q0, q1]);
    await a.keyboard.down('KeyP'); await b.waitForFunction('document.querySelector(".seat.mic")', null, { timeout: 8000 }); await b.waitForTimeout(2500); await shot(b, 'voice'); const q2 = await heard(b);
    await a.keyboard.up('KeyP'); await b.waitForFunction('!document.querySelector(".seat.mic")'); await b.waitForTimeout(700); const q3 = await heard(b); await b.waitForTimeout(1500); const q4 = await heard(b);
    ok(q2 > q1 + 1e-4 && q4 - q3 < 1e-6, 'P on the computer: the voice arrives while it is held and stops after', [q1, q2, q3, q4]);
    await b.click('[data-n=go]'); await a.waitForSelector('[data-n=go]:not([disabled])'); await shot(a, 'lobby'); await a.click('[data-n=go]');
    for (const p of [a, b]) { await p.waitForFunction('game.on && game.net', null, { timeout: 15000 }); await quiet(p); }
    ok(true, 'the host starts and both are in the game');
    // one clock, different places, different farms
    for (const p of [a, b]) await p.waitForFunction('[...game.online.others.values()][0]?.x !== undefined', null, { timeout: 15000 });
    const who = (p) => p.evaluate(() => ({ x: game.player.x, z: game.player.z, h: game.online.clock.all, now: Date.now(), seat: game.online.seat, own: game.M.plots.filter((q) => q.own).length, px: game.M.plots[0].x, home: game.jobs.home.x, wet: game.M.sample(game.M.water, game.player.x, game.player.z) }));
    const [A, B2] = await Promise.all([who(a), who(b)]);
    ok(Math.abs(A.h - B2.h - (A.now - B2.now) / 60000) < .02, 'the same clock', [A, B2]);
    ok(Math.hypot(A.x - B2.x, A.z - B2.z) > 100 && A.wet > 5 && B2.wet > 5, 'random places, apart and dry');
    ok(A.seat !== B2.seat && A.px !== B2.px && A.home !== B2.home && A.own === 3 && B2.own === 3, 'everybody has an own farm');
    await a.evaluate(() => { if (!game.ui.isOpen) game.key('Escape'); }); ok(await a.evaluate(() => game.paused), 'menu'); await shot(a, 'menu'); await a.waitForTimeout(4000); await a.evaluate(() => game.ui.close()); await a.waitForTimeout(600);
    const [h1, h2] = await Promise.all([a, b].map((p) => p.evaluate(() => [game.day * 24 + game.hour, Date.now()]))); ok(Math.abs(h1[0] - h2[0] - (h1[1] - h2[1]) / 60000) < .03, 'a menu does not stop the time', [h1, h2]);
    ok(await a.evaluate(() => { const h = game.hour, d = game.day; game.farm.homePanel(); const t = document.querySelector('#panel').textContent; game.ui.close(); game.jobs.sleep(); return !t.includes('นอน') && t.includes('นั่งพัก') && game.day === d && Math.abs(game.hour - h) < .01; }), 'nobody can sleep');
    // the friend's field
    await a.evaluate(() => { const F = game.farm; for (let i = 0; i < 12; i++) Object.assign(F.tiles[i], { till: true, c: 'rice', g: 15, w: .1 }); Object.assign(F.tiles[0], { g: 3 }); });
    await b.waitForFunction('game.farm.lots[[...game.online.others.values()][0].seat][1].c === "rice"', null, { timeout: 8000 });
    await b.evaluate(() => { const s = [...game.online.others.values()][0].seat, t = game.farm.lots[s][0]; Object.assign(game.player, { x: t.x, z: t.z - .9, y: 2.3, yaw: 0 }); game.cam.yaw = 0; game.cam.pitch = .35; });
    await b.waitForTimeout(1500); await shot(b, 'friendfarm'); ok(await b.evaluate(() => { const q = game.jobs.action(); if (!q?.label.includes('รดน้ำ')) return q?.label ?? 'none'; q.run(); return true; }) === true, 'the friend may water');
    await a.waitForFunction('game.farm.tiles[0].w > .9', null, { timeout: 8000 });
    await b.evaluate(() => { const s = [...game.online.others.values()][0].seat, t = game.farm.lots[s][1]; Object.assign(game.player, { x: t.x, z: t.z - .9, yaw: 0, busy: 0 }); }); await b.waitForTimeout(300);
    const st = await a.evaluate(() => game.farm.store.paddy); await b.evaluate(() => game.jobs.action().run()); await a.waitForFunction((n) => game.farm.store.paddy === n + 2, st, { timeout: 8000 }); ok(true, 'help on the field: the harvest goes to the owner');
    // voices carry as far as in the street: b walks away from a, who keeps talking
    const apart = async (d) => { await Promise.all([a, b].map((p, i) => p.evaluate(([i, d]) => { const o = [...game.online.others.values()][0], q = game.player; if (i) { q.x = o.x + d; q.z = o.z; } }, [i, d]))); for (const p of [a, b]) await p.waitForFunction((d) => Math.abs(game.online.far([...game.online.others.keys()][0]) - d) < 2.5, d, { timeout: 12000 }); };
    const ear = async () => { const e0 = await heard(b), out = await b.evaluate(async () => { const S = game.sound, c = S.c, m = (n) => { const a = c.createAnalyser(); a.fftSize = 2048; n.connect(a); return a; }, A = S.folks && m(S.folks), G = m(S.v), d = new Float32Array(2048), top = [0, 0]; for (let t = 0; t < 30; t++) { await new Promise((r) => setTimeout(r, 50)); [A, G].forEach((a, i) => { if (!a) return; a.getFloatTimeDomainData(d); for (const x of d) top[i] = Math.max(top[i], Math.abs(x)); }); } if (A) S.folks.disconnect(A); S.v.disconnect(G); return [...top, c.state]; }), e1 = await heard(b);
      return b.evaluate(([e, out]) => { const p = [...game.online.voice.peers.values()][0]; return { e, out, v: +p.v.toFixed(2), off: p.v < .01, play: !p.el.paused && p.el.muted === (game.sound.c.state === 'running' || p.v < .01), hud: !!document.querySelector('#net svg') }; }, [e1 - e0, out]); };
    await a.keyboard.down('KeyP'); const E = {}; for (const d of [3, 20, 45, 120, 3.5]) { await apart(d); await b.waitForTimeout(700); E[d] = await ear(); if (d === 120) { E.alone = await a.evaluate(() => document.querySelector('#net').textContent); await shot(a, 'alone'); } }
    const el = await b.evaluate(() => { const o = game.online; o.voice.mute([...o.others.keys()][0]); const p = [...o.voice.peers.values()][0], m = p.v === 0; o.voice.mute([...o.others.keys()][0]); return [m, p.v === 0]; }); await a.keyboard.up('KeyP');
    const loudly = (x) => x.e > 1e-4 && x.v === 1 && x.out[0] > .02 && x.out[1] > .001 && x.out[2] === 'running' && x.play && x.hud;
    ok(loudly(E[3]) && E[20].e > 1e-4 && E[20].v > .2 && E[20].v < .6 && E[20].out[0] > .002 && E[20].out[0] < E[3].out[0] && E[45].out[0] < 1e-3 && E[45].off && !E[45].hud && E[120].e < 1e-6 && E[120].off && !E[120].hud && E.alone.includes('ไม่มีใครอยู่ใกล้') && loudly(E[3.5]) && el[0] && !el[1], 'a voice is loud close by, weaker at 20 m, silent at 45 m, not even sent at 120 m, and back again', [E, el]);
    // a button on the phone
    const m = await (await b.$('#mic')).boundingBox(); ok(m.width >= 44 && m.height >= 44, 'a button to talk', m);
    await b.evaluate(() => document.querySelector('#mic').dispatchEvent(new PointerEvent('pointerdown', { pointerId: 1, bubbles: true }))).catch(() => {}); await a.waitForFunction('document.querySelector("#net svg")', null, { timeout: 8000 }); await shot(a, 'talk');
    await b.evaluate(() => document.querySelector('#mic').dispatchEvent(new PointerEvent('pointerup', { pointerId: 1, bubbles: true }))); await a.waitForFunction('!document.querySelector("#net svg")', null, { timeout: 8000 }); ok(true, 'the button talks as long as it is held');
    await a.keyboard.press('KeyP'); ok(!(await a.evaluate(() => game.ui.isOpen)), 'P opens no menu here');
    // food: the friends see what somebody has ordered, and the cook brings it on their screen too; at a cart and in a restaurant
    for (const [m, dish, model] of [['cart1', 'rotiTea', 'roti'], ['h37', 'riceTea', 'ricedish']]) {
      const to = (p, n) => p.evaluate(([m, n]) => { const g = game, E = g.eat, P = window.P = E.places.find((v) => v.o.m === m), q = g.player; E.plan(P); const w = P.seats[n].path.at(-1); Object.assign(q, { x: w.x, z: w.z, y: P.y + .05, hp: 100, food: 20, down: 0, busy: 0, speed: 0, money: 500 }); E.t = 0; g.crowd.maxPeds = g.crowd.maxCars = 0; }, [m, n]);
      await Promise.all([to(a, 0), to(b, 1)]); await Promise.all([a, b].map((p) => p.waitForFunction('game.eat.man(P)', null, { timeout: 15000 }))); await b.waitForFunction('Math.hypot([...game.online.others.values()][0].x - game.player.x, [...game.online.others.values()][0].z - game.player.z) < 6', null, { timeout: 15000 });
      ok(await a.evaluate((k) => game.eat.order(P, k), dish), 'ordered in a room', m);
      await b.waitForFunction('[...game.online.others.values()][0].dish?.man?.work?.has', null, { timeout: 30000 }); const g1 = await b.evaluate(() => { const o = [...game.online.others.values()][0], f = o.dish; return [f.d.m, !!f.s, f.man === game.eat.man(P), game.eat.taken(f.s)]; }); ok(g1[0] === model && g1[1] && g1[2] && g1[3], 'the cook carries the food of the friend', g1);
      await a.waitForFunction('game.eat.meal?.state === "ready"', null, { timeout: 30000 }); await b.waitForFunction('[...game.online.others.values()][0].dish?.state === "ready"', null, { timeout: 20000 }); await a.evaluate(() => game.jobs.action().run());
      await b.waitForFunction('[...game.online.others.values()][0].dish?.st === "e" && [...game.online.others.values()][0].man.clip === "Eat"', null, { timeout: 10000 }); await shot(b, `meal_${m}`);
      await b.waitForFunction('game.eat.man(P)?.state === "work"', null, { timeout: 15000 }); ok(await b.evaluate(() => game.eat.order(P, game.eat.menus[P.kind].L[0]) && !!game.player.sit && Math.hypot(game.player.sit.x - [...game.online.others.values()][0].man.x, game.player.sit.z - [...game.online.others.values()][0].man.z) > .35), 'the friend orders at the same table and gets another seat');
      await a.waitForFunction('[...game.online.others.values()][0].dish?.s', null, { timeout: 10000 }); await a.waitForFunction('game.eat.meal?.state === "done"', null, { timeout: 40000 }); await Promise.all([a, b].map((p) => p.evaluate(() => game.eat.rise()))); await b.waitForFunction('![...game.online.others.values()][0].dish', null, { timeout: 10000 }); ok(await a.evaluate(() => game.player.food > 40 && !game.player.sit), 'eaten together', m);
    }
    // driving and phrases
    await a.evaluate(() => { const n = game.near(700, -188), q = game.M.along(n.e, 60), c = new game.Vehicle('songthaew', q[0], q[1], Math.atan2(q[2], q[3])); game.crowd.maxCars = 0; game.vehicles.push(c); Object.assign(game.player, { x: q[0], z: q[1], y: 2.3 }); game.player.enter(c); });
    await a.keyboard.down('KeyW'); await a.waitForTimeout(2500); await a.keyboard.up('KeyW');
    await b.waitForFunction('[...game.online.others.values()][0].car?.kind === "songthaew"');
    await a.evaluate(() => { game.player.car.v = 0; }); await a.waitForTimeout(3500);
    const at = await a.evaluate(() => [game.player.car.x, game.player.car.z]), seen = await b.evaluate(() => { const o = [...game.online.others.values()][0]; return [o.x, o.z, o.man.clip]; });
    ok(Math.hypot(at[0] - seen[0], at[1] - seen[1]) < 3 && seen[2] === 'Drive', 'the other sees the same vehicle in the same place', [at, seen]);
    // friends are solid and hurt each other: cars, fists and feet
    const front = (p, d) => p.evaluate((d) => { const o = [...game.online.others.values()][0], c = o.car ?? o.left; Object.assign(game.player, { x: c.x + Math.sin(c.yaw) * d, z: c.z + Math.cos(c.yaw) * d, y: c.y + .1, hp: 100, down: 0, busy: 0, speed: 0 }); }, d);
    await front(b, 14); await a.waitForTimeout(900); await a.evaluate(() => { game.player.car.v = 11; }); await a.keyboard.down('KeyW'); await b.waitForFunction('game.player.clip === "Fall" && game.player.hp < 90', null, { timeout: 8000 }); await a.keyboard.up('KeyW'); await a.evaluate(() => { game.player.car.v = 0; });
    ok(true, 'the car of a friend knocks over and hurts'); await b.waitForFunction('game.player.down <= 0', null, { timeout: 8000 });
    await a.evaluate(() => game.player.leave()); await b.waitForFunction('[...game.online.others.values()][0].left && game.online.cars.length === 1', null, { timeout: 8000 });
    await front(b, 8); await b.evaluate(() => { const c = [...game.online.others.values()][0].left; game.cam.yaw = Math.atan2(c.x - game.player.x, c.z - game.player.z); }); await b.evaluate(() => { game.input.k.KeyW = true; }); await b.waitForTimeout(3500); await b.evaluate(() => { game.input.k.KeyW = false; });
    const gap = await b.evaluate(() => { const c = [...game.online.others.values()][0].left, p = game.player; return Math.hypot(c.x - p.x, c.z - p.z) - c.L / 2; }); ok(gap > .2 && gap < 1, 'nobody walks through the car that a friend left', gap);
    const meet = (p, d) => p.evaluate((d) => { const o = [...game.online.others.values()][0]; Object.assign(game.player, { x: o.x, z: o.z + d, y: o.y, hp: 100, down: 0, busy: 0, speed: 0, tool: 0 }); game.cam.yaw = game.player.yaw = Math.PI; }, d);
    await meet(b, 0); await b.waitForTimeout(900); const dist = () => Promise.all([a, b].map((p) => p.evaluate(() => [game.player.x, game.player.z]))).then(([p, q]) => Math.hypot(p[0] - q[0], p[1] - q[1])); ok(await dist() > .55, 'nobody stands inside a friend', await dist());
    await meet(b, 1.2); await a.evaluate(() => { game.player.hp = 100; }); await a.waitForTimeout(900);
    await b.evaluate(() => { window.hitting = setInterval(() => game.player.attack({}), 50); }); await a.waitForFunction('game.player.hp < 95', null, { timeout: 8000 }); await a.waitForFunction('/Punch|Kick/.test([...game.online.others.values()][0].man.clip)', null, { timeout: 8000 }); await a.evaluate(() => { const o = [...game.online.others.values()][0]; game.cam.yaw = Math.atan2(o.x - game.player.x, o.z - game.player.z) + .9; }); await shot(a, 'fight'); await a.waitForFunction('game.player.clip === "Fall"', null, { timeout: 8000 }); await b.evaluate(() => clearInterval(window.hitting));
    await b.waitForFunction('["Fall", "Lie"].includes([...game.online.others.values()][0].man.clip)', null, { timeout: 8000 }); ok(true, 'punches and a kick hurt the friend, both see it'); await a.evaluate(() => { game.player.hp = 100; }); await a.waitForTimeout(1500);
    await b.evaluate(() => game.online.toggleSay()); await b.click('#say [data-i="1"]'); await a.waitForFunction('document.querySelector("#names i").textContent === "ตามมาเลย"', null, { timeout: 8000 }); ok(true, 'phrases arrive');
    // the totals: two players, two games; anybody may add one, nobody may set them
    for (let i = 0; i < 20 && (await admin('stats'))?.plays !== 2; i++) await a.waitForTimeout(250);
    ok(JSON.stringify(await admin('stats')) === '{"players":2,"plays":2}', 'both players were counted once', await admin('stats'));
    const s5 = [await send('PUT', 'stats/plays', 900), await send('PUT', 'stats/plays', 1), await send('PUT', 'stats', { plays: 3 }), await send('DELETE', 'stats'), await send('DELETE', 'stats/plays'), await send('PUT', 'stats/x', 1), await send('PUT', 'stats/players', 'x')]; ok(s5.every((s) => s === 401), 'the totals cannot be set or deleted', s5);
    // who is playing now: both, until one of them closes the game; the sign of life says nothing about them
    { const L = await admin('live') ?? {}, k = Object.keys(L); ok(k.length === 2 && k.every((i) => /^[0-9a-f]{16}$/.test(i) && Math.abs(L[i] - Date.now()) < 3e5), 'two people are playing', L);
      const c = await open(); await c.waitForFunction('document.querySelector("#load .live b")?.textContent === "2"', null, { timeout: 15000 }); ok(await c.isVisible('#load .live'), 'the first page says so'); if (process.env.SHOTS) await c.screenshot({ path: path.join(process.env.SHOTS, 'net_live.png') });
      await c.click('[data-a=new]'); await c.click('[data-a=play]'); for (let i = 0; i < 40 && Object.keys(await admin('live')).length !== 3; i++) await c.waitForTimeout(250); ok(Object.keys(await admin('live')).length === 3, 'somebody who plays alone counts');
      await c.goto('about:blank'); for (let i = 0; i < 40 && Object.keys(await admin('live')).length !== 2; i++) await c.waitForTimeout(250); ok(Object.keys(await admin('live')).length === 2, 'and no more when the game is closed'); await c.close();
      const s = [await send('PUT', 'live/00112233445566aa', 1), await send('PUT', 'live/x', { '.sv': 'timestamp' }), await send('PUT', 'live/00112233445566aa', { n: 'x' }), await send('DELETE', 'live'), await send('PUT', 'clock', 5), await send('GET', 'clock')]; ok(s.every((v) => v === 401), 'only the time of the server can be written', s);
      const now = Date.now(); await fetch(`${DB}/live/00000000000000ff.json?${NS}`, { method: 'PUT', headers: { Authorization: 'Bearer owner' }, body: String(now - 7e5) }); const n = await a.evaluate(async () => { const l = game.stats.live; await l.look(); return l.n; }); for (let i = 0; i < 20 && Object.keys(await admin('live')).length !== 2; i++) await a.waitForTimeout(200); ok(n === 2 && Object.keys(await admin('live')).length === 2, 'who went silent is not counted, and is swept away', n); }
    ok(await send('GET', 'stats') === 200 && await send('GET', 'room') === 401, 'everybody may read the totals, and nothing else');
    // what is stored, and what the rules refuse
    ok(!/example\.com|Real Name/.test(JSON.stringify(await admin())), 'no e-mail or real name in the database');
    const G = await Promise.all(Array.from({ length: 19 }, (_, i) => guest(`g${i}@example.com`))), last = G[18], free = Array.from({ length: 20 }, (_, i) => i).filter((i) => ![A.seat, B2.seat].includes(i)), R = `room/${code}`, [t, u] = await a.evaluate(async () => [await game.online.user.getIdToken(), game.online.user.uid]), v = await b.evaluate(() => game.online.user.uid);
    const man = (k, o) => ({ n: 'a', l: '0-0', s: 'q', k: String(k), t: { '.sv': 'timestamp' }, j: { '.sv': 'timestamp' }, p: '1,2,3,4,Idle,1', r: true, g: false, ...o });
    ok(await send('GET', R, undefined, G[0][0]) === 401, 'a stranger cannot look into a room');
    const fill = (await Promise.all(free.map(async (f, i) => [await send('PUT', `${R}/seat/${f}`, G[i][1], G[i][0]), await send('PUT', `${R}/p/${G[i][1]}`, man(f, { g: true, p: `${700 + i * 3},-188,2,0,Idle,1` }), G[i][0])]))).flat();
    ok(fill.every((s) => s === 200), 'twenty players are in one room', fill); for (const q of [a, b]) await q.waitForFunction('game.online.others.size === 19 && document.querySelector("#net").textContent.includes("20/20")', null, { timeout: 15000 });
    ok(await a.evaluate(() => new Set([game.online.seat, ...[...game.online.others.values()].map((o) => o.seat)]).size === 20), 'twenty different farms');
    await a.evaluate(() => { game.key('Escape'); }); await a.click('[data-a=net]'); await a.waitForSelector('.seat'); await shot(a, 'full'); ok(await a.evaluate(() => { const n = document.querySelectorAll('.seat:not(.none)').length, b = document.querySelector('[data-n=leave]'); b.scrollIntoView(); const r = b.getBoundingClientRect(); return n === 20 && r.top >= 0 && r.bottom <= innerHeight; }), 'the list shows all and the buttons can be reached'); await a.click('[data-n=x]');
    const e5 = []; for (let i = 0; i < 22; i++) e5.push(await send('PUT', `${R}/seat/${i}`, last[1], last[0])); e5.push(await send('PUT', `${R}/p/${last[1]}`, man(0), last[0]), await send('GET', R, undefined, last[0]), await send('PUT', `open/${code}/${last[1]}`, '0x', last[0]), await send('PUT', `sig/${code}/${u}/${last[1]}`, 'x', last[0]));
    ok(e5.every((s) => s === 401), 'the rules keep number 21 out', e5);
    const c = G[0], no = [await send('PUT', `${R}/p/${v}`, man(B2.seat), c[0]), await send('PUT', `${R}/seat/${free[1]}`, c[1], c[0]), await send('DELETE', `${R}/seat/${A.seat}`, undefined, c[0]), await send('PUT', 'room/abc/seat/0', c[1], c[0]), await send('PUT', `${R}/p/${c[1]}`, man(free[0], { n: 'x'.repeat(40) }), c[0]), await send('PUT', `${R}/p/${c[1]}`, man(free[0], { p: 'x'.repeat(400) }), c[0]), await send('PUT', `${R}/p/${c[1]}`, man(free[0], { z: 1 }), c[0]), await send('PUT', `${R}/p/${c[1]}`, man(free[0], { t: 5 }), c[0]), await send('PUT', `${R}/p/${c[1]}`, man(free[0], { a: 9e15 }), c[0]), await send('GET', `sig/${code}/${u}`, undefined, c[0]), await send('PUT', 'x', 1, c[0]), await send('GET', 'open')];
    ok(no.every((s) => s === 401), 'the rules refuse other players, long texts and unknown fields', no);
    for (const [i, g] of G.slice(0, 18).entries()) { await send('DELETE', `sig/${code}/${g[1]}`, undefined, g[0]); await send('DELETE', `${R}/p/${g[1]}`, undefined, g[0]); await send('DELETE', `${R}/seat/${free[i]}`, undefined, g[0]); }
    await a.waitForFunction('game.online.others.size === 1');
    const junk = await b.evaluate(() => { const o = [...game.online.others.values()][0]; for (const p of ['a,b,c,d', '1e99,0,0,0,=__proto__,1,1,z', '1,1,1,1,=zzz,1,1,1', '9999,1,1,1,constructor,NaN', '']) o.add(p, performance.now()); for (const f of ['', 'zzz', 'fff91' + '~'.repeat(144), 'fff31' + '~'.repeat(144)]) game.farm.unpack(o.seat, f); game.online.helped(o, ['1', String(game.online.seat), 'x', '999']); game.online.voice.got('nobody', '{"i":"1","k":"offer","sdp":"x"}'); game.online.update(.05); game.render(.02); return Number.isFinite(o.x); });
    ok(junk, 'broken data does no harm');
    // a lost connection comes back with the same place
    await b.evaluate(() => { const o = game.online; o.D.goOffline(o.db); }); await a.waitForFunction('game.online.others.size === 0', null, { timeout: 15000 }); await b.evaluate(() => { const o = game.online; o.D.goOnline(o.db); });
    await a.waitForFunction('game.online.others.size === 1 && [...game.online.voice.peers.values()][0]?.state === "on"', null, { timeout: 25000 }); ok(await b.evaluate((s) => game.online.on && game.online.seat === s, B2.seat), 'after a lost connection: same farm, voice again');
    // the phone network stutters: the database has removed the player already, and positions are still on their way
    const uid = await b.evaluate(() => game.online.user.uid), seat = await b.evaluate(() => game.online.seat), still = async (m) => { await b.waitForFunction('game.online.on && game.online.up', null, { timeout: 20000 }); await b.waitForTimeout(1500); await a.waitForFunction('game.online.others.size === 1', null, { timeout: 15000 }); ok(await b.evaluate((s) => game.net && game.online.on && game.online.up && game.online.seat === s && !document.querySelector('[data-n=lobby]'), seat) && (await admin(`room/${code}/seat/${seat}`)) === uid, m); };
    const walk = () => b.evaluate(() => { game.player.x += .7; const o = game.online; o.put({ p: o.state() }); });
    await b.evaluate(() => { const o = game.online; o.D.goOffline(o.db); for (let i = 0; i < 3; i++) o.D.update(o.mine, { p: o.state(), t: o.D.serverTimestamp() }).catch(() => {}); o.put({ p: o.state() }); o.D.goOnline(o.db); for (let i = 0; i < 3; i++) o.put({ p: o.state() }); }); await walk(); await still('a short break in the network does not end the game');
    const rm = (q) => fetch(`${DB}/${q}.json?${NS}`, { method: 'DELETE', headers: { Authorization: 'Bearer owner' } });
    await Promise.all([rm(`room/${code}/p/${uid}`), rm(`room/${code}/seat/${seat}`)]); await walk(); await walk(); await still('removed by an old connection: back at once');
    for (let i = 0; i < 2; i++) { await rm(`room/${code}/p/${uid}`); await walk(); await b.waitForTimeout(300); } await still('and again');
    ok(await a.evaluate((n) => [...game.online.others.values()][0]?.seat === n && game.online.voice.peers.size === 1, seat), 'the friend sees the same player on the same farm');
    // leaving: the online game is saved apart, the next visit finds it again
    await b.evaluate(() => { game.player.money = 7777; game.key('Escape'); }); await b.evaluate(() => { Object.assign(game.farm.tiles[0], { till: true, c: 'durian', g: 1, w: 1 }); }); await b.click('[data-a=net]'); await shot(b, 'ingame'); await Promise.all([b.waitForEvent('load', { timeout: 30000 }), b.click('[data-n=leave]')]);
    await light(b); await b.waitForSelector('[data-n=new]:not([disabled])'); await a.waitForFunction('game.online.others.size === 0', null, { timeout: 15000 });
    ok(await b.evaluate(() => JSON.parse(localStorage['krungkao-save-net']).player.money === 7777 && !localStorage['krungkao-save']), 'back in the lobby, online game saved apart');
    await b.click('[data-n=again]'); await b.click(`[data-c="${code}"]`); await b.waitForFunction('document.querySelector("[data-n=go]")?.textContent === "เข้าเกม"', null, { timeout: 15000 }); await b.click('[data-n=go]'); await b.waitForFunction('game.on && game.net');
    ok(await b.evaluate(() => game.player.money === 7777 && game.farm.tiles[0].g < 3), 'joining a running game with the saved farm');
    // second window with the same account
    const a2 = await a.context().newPage(); await a2.goto(`${URL}&room=${code}`); await light(a2);
    const told = (p) => p.waitForFunction('document.querySelector(".msg")?.textContent.includes("กำลังเล่นห้องนี้อยู่ที่อีกเครื่อง")', null, { timeout: 20000 });
    await told(a2); ok(await a.evaluate(() => game.online.on && game.net), 'the same account on a second device is told, and the first one plays on'); await a2.click('[data-n=code]');
    await a2.waitForFunction((c) => game.online.on && game.online.code === c && document.querySelector('.seats .seat') && !game.on, code, { timeout: 20000 }); ok(await a2.textContent('[data-n=go]') === 'เข้าเกม', 'the link leads into the lobby of that room, still signed in'); await a.waitForFunction('!game.online.on && document.querySelector("[data-n=lobby]")', null, { timeout: 15000 }); await a2.waitForFunction('game.online.on'); ok(true, 'a second window takes over from the first');
    // somebody new with the link: signs in and stands in the same lobby, picks a name and a person there
    const n = await open(); await n.goto(`${URL}&room=${code}&openExternalBrowser=1`); await light(n); await n.waitForSelector('[data-n=in]:not([disabled])', { timeout: 20000 }); ok((await n.textContent('.box')).includes(code) && !await n.$('[data-n=new]'), 'an invitation shows its room'); await shot(n, 'invite');
    await google(n, 'n@example.com', 'Real Name N'); await n.click('[data-n=in]'); await n.waitForFunction((c) => game.online.on && game.online.code === c && document.querySelectorAll('.seat:not(.none)').length === 3, code, { timeout: 20000 });
    ok(await n.evaluate(() => /^ผู้เล่น \d{3}$/.test(game.online.me.name) && new URLSearchParams(location.search).get('room') === game.online.code && !location.search.includes('openExternal')), 'and leads into its lobby', await n.evaluate(() => [game.online.me.name, location.search])); await shot(n, 'guest');
    await n.fill('[data-m=name]', 'น้องใหม่'); await n.press('[data-m=name]', 'Tab'); await n.click('[data-n=who]'); await n.waitForSelector('#pick'); await n.click('#pick .faces button[data-i="4"]'); await n.click('#pick [data-a=play]'); await n.waitForSelector('[data-n=go]');
    await b.waitForFunction(() => [...game.online.others.values()].some((o) => o.name === 'น้องใหม่'), null, { timeout: 8000 });
    ok(await n.evaluate(() => game.player.kind) === await b.evaluate(() => [...game.online.others.values()].find((o) => o.name === 'น้องใหม่').man.kind), 'name and person chosen in the lobby reach the others'); await n.reload(); await light(n); await n.waitForFunction((c) => game.online.on && game.online.code === c && document.querySelector('.seats'), code, { timeout: 20000 }); ok(true, 'loading the page again leads back to the lobby');
    await n.click('[data-n=leave]'); await n.waitForSelector('[data-n=new]:not([disabled])', { timeout: 15000 }); ok(!(await n.evaluate(() => location.search)).includes('room='), 'leaving forgets the room'); await n.goto(`${URL}&room=ZZZZZ`); await light(n); await n.waitForFunction('document.querySelector(".msg")?.textContent.includes("ไม่พบห้อง")', null, { timeout: 20000 }); ok(true, 'an invitation to a room that is gone is told'); await n.evaluate(() => game.online.signOut()); await n.close();
    // alone in the room, the same account from another device: the room is there, and the second press moves the game
    const x = await open(), y = await open(); for (const q of [x, y]) { await login(q, 'x@example.com', 'X'); await q.fill('[data-m=name]', q === x ? 'Inwza007' : 'Inwza008'); }
    await x.click('[data-n=new]'); await x.waitForSelector('[data-n=go]'); await x.click('[data-n=go]'); await x.waitForFunction('game.on && game.net'); const cx = await x.evaluate(() => [game.online.code, game.online.at]);
    await y.click('[data-n=again]'); await y.waitForSelector(`[data-c="${cx[0]}"]`); ok((await y.textContent('.rooms')).includes('บัญชีนี้อยู่ในห้องแล้ว'), 'the list marks the room this account is in'); await y.click(`[data-c="${cx[0]}"]`); await told(y); await shot(y, 'sameaccount'); ok(await x.evaluate(() => game.online.on && game.online.up), 'alone in a room: not "no such room" but why');
    await y.click(`[data-c="${cx[0]}"]`); await y.waitForFunction((c) => game.online.on && game.online.code === c[0] && game.online.at === c[1], cx, { timeout: 20000 }); await x.waitForFunction('!game.online.on', null, { timeout: 15000 }); ok(true, 'pressed again, the game moves to this device with the clock of the room'); await y.evaluate(() => game.online.signOut()); await x.close(); await y.close();
    await a2.close(); await b.waitForFunction('game.online.others.size === 0', null, { timeout: 15000 }); ok(true, 'closing the page removes the player');
    await b.evaluate(() => game.online.signOut()); await b.waitForTimeout(500); { const { stats, live, clock, ...rest } = await admin() ?? {}; void live; void clock; ok(stats && !Object.keys(rest).length, 'nothing but the totals is left behind', rest); }
    ok(!errs.length, 'no browser errors', errs.slice(0, 3)); console.log('PASS online');
  } catch (e) { bad = 1; console.log(`FAIL online: ${String(e.message).slice(0, 900)}`, errs.slice(0, 3)); if (process.env.SHOTS) for (const [i, b] of B.entries()) await b.contexts()[0].pages()[0]?.screenshot({ path: path.join(process.env.SHOTS, `fail${i}.png`) })?.catch(() => {}); }
  for (const b of B) await b.close();
  sv.kill(); process.exit(bad);
})();
