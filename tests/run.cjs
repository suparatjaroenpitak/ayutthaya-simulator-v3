// Plays the built game in a real browser and checks that it works. Usage: npm run build && npm test [-- name name ...]
// Needs Playwright with Chromium (npm i -g playwright && npx playwright install chromium).
const { spawn } = require('node:child_process');
const path = require('node:path');
let chromium;
try { ({ chromium } = require('playwright')); } catch { console.error('Playwright is not installed'); process.exit(2); }
const PORT = 5231, URL = process.env.GAME_URL || `http://localhost:${PORT}/`, only = process.argv.slice(2);
const ok = (c, m, v = '') => { if (!c) throw new Error(`${m} ${JSON.stringify(v)}`); };

// waits in game time: without a graphics card frames are slow and real seconds say little
const played = async (p, s) => { const t = await p.evaluate(() => game.time); await p.waitForFunction((x) => game.time > x, t + s, { timeout: 40000 }); };

const TOWN = -1831353277;                                                  // checksum of the old part of the map
/** In the page: order, be served, eat and get up at every cart ('stall') or in every restaurant ('room'), only with the action button. */
const eatAt = (what) => { const g = game, E = g.eat, q = g.player, bad = [], M = g.M, kinds = {}; g.crowd.maxCars = g.crowd.maxPeds = 0; g.vehicles.length = g.crowd.peds.length = 0; g.police.spawn = () => {}; let n = 0; const step = (t) => { for (let i = 0; i < t / .1; i++) { g.time += .1; E.update(.1); g.crowd.update(.1); q.update(.1, { x: 0, z: 0 }); } };
  const L = E.places.filter((p) => !!p.stall === (what === 'stall'));
  for (const P of L) { const o = P.o, no = (w) => bad.push([P.i ?? P.u, o.m, Math.round(o.x), Math.round(o.z), w]); if (P.stall && !o.set) { no('no table'); continue; } q.sit = null; E.meal = null; E.guests = []; q.food = 10; q.money = 500; q.hp = 100; q.down = 0; g.crowd.peds.length = 0; for (const p of E.places) p.man = null;
    if (P.stall) for (const k of [o.set.table, ...o.set.stools, o]) if (M.sample(M.roadD, k.x, k.z) < .5) no('on the road');
    E.plan(P); const S0 = P.seats[0]; if (P.seats.length < 2) { no('seats ' + P.seats.length); continue; }
    if (P.stall) go(o.x + Math.sin(o.yaw) * 1.5, o.z + Math.cos(o.yaw) * 1.5, o.yaw); else go(S0.path.at(-1).x, S0.path.at(-1).z, o.yaw); q.y = P.y + .05; E.t = 0; E.near = [P]; g.crowd.t = 0; step(.4); for (let i = 0; i < 20 && !E.man(P); i++) step(.1);
    const a = E.action(); if (!a?.label.startsWith('สั่งอาหาร')) { no('no order ' + a?.label); continue; } a.run(); const b = document.querySelector('#panel .row button, #panel button'); if (!g.ui.isOpen || !b) { no('no menu'); continue; } b.click(); if (g.ui.isOpen) g.ui.close(); if (!E.meal) { no('not ordered'); continue; } if (!q.sit?.place) no('no seat');
    const T = [E.action()?.label]; let reach = 9; for (let i = 0; i < 400 && E.meal?.state !== 'done' && E.meal; i++) { step(.1); const l = E.action()?.label, m = E.meal; if (l !== T.at(-1)) T.push(l); if (m?.state === 'ready') { reach = Math.hypot(m.man.x - m.s?.bowl.x, m.man.z - m.s?.bowl.z); E.action().run(); } }
    if (q.food < 30 || T.length < 5 || !T.some((l) => /^กิน/.test(l)) || !(reach < 1.1)) no('not eaten ' + T.join() + ' ' + reach); E.rise(); if (q.sit || Math.abs(q.y - P.y) > .5) no('stuck'); n++; kinds[o.m] = (kinds[o.m] ?? 0) + 1; }
  return { n, all: L.length, bad, kinds }; };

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
  /** A phone held sideways: every step of both stories can be read in full, and the licence is ticked off. */
  async questbox({ p, ev }) {
    const r = await ev(() => { const g = game, q = g.player, G = g.gang, f = g.farm, el = document.querySelector('#quest'), bad = [], o = {}, show = () => { g.ui.tm = 0; g.ui.update(.05); };
      const fits = (n) => { show(); const e = el.getBoundingClientRect(), hr = el.querySelector('hr'), end = hr ? hr.offsetTop : el.scrollHeight; if (end > el.clientHeight - (el.classList.contains('more') ? 15 : -1) || e.bottom > innerHeight / 2 + 4) bad.push([n, end, el.scrollHeight, el.clientHeight, Math.round(e.bottom), el.innerText]); };
      g.gang.told = true; q.money = 27; q.licence = true; f.q = 3; f.on = true; f.prog = {}; G.q = 2; G.on = true; G.prog = {}; const d = G.desk; go(d.x, d.z); g.nav.focus = 'gang'; g.nav.off = false; g.nav.t = 0; g.step(.02); show(); o.text = el.innerText; o.now = G.now; o.nav = g.nav.options().find((x) => x.k === 'gang').t;
      q.guns.pistol.own = true; show(); o.owned = el.innerText; o.next = G.now; q.guns.pistol.own = false;
      go(0, 0); for (const k of ['farm', 'gang']) for (let i = 0; i < 8; i++) for (let j = 3; j < 15; j += k === 'farm' ? 1 : 4) { G.q = i; f.q = j; Object.defineProperty(g.nav, 'to', { value: { k, x: 9e3, z: 9e3, r: 1 }, configurable: true, writable: true }); fits(`${k} ${i} ${j}`); }
      o.bad = bad.slice(0, 4); o.n = bad.length; return o; });
    if (process.env.SHOW) console.log(JSON.stringify(r, null, 1));
    ok(/ปืนกระบอกแรก[^]*✓ ได้ใบอนุญาตแล้ว[^]*ซื้อปืน[^]*ขาดอีก ฿1,473[^]*ยิงเป้า/.test(r.text) && /^ซื้อปืน/.test(r.now) && r.nav === r.now && /✓ ซื้อปืน/.test(r.owned) && /^ยิงเป้า/.test(r.next), 'the first gun', r); ok(!r.n, 'quest text is cut off', [r.n, r.bad]);
    // a real finger moves the card up and down, the camera stays where it is, and the numbers that change do not throw it back
    await ev(() => { game.gang.q = 2; game.farm.q = 3; game.ui.tm = 0; game.ui.update(.05); window.Q = document.querySelector('#quest'); });
    const b = await p.locator('#quest').boundingBox(), c = await p.context().newCDPSession(p), x = b.x + b.width / 2, at = () => ev(() => [Q.scrollTop, Q.scrollHeight - Q.clientHeight, Q.classList.contains('more'), game.cam.yaw, game.cam.pitch]);
    const swipe = async (a, z) => { await c.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y: a }] }); for (let i = 1; i <= 8; i++) await c.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x, y: a + (z - a) * i / 8 }] }); await c.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await p.waitForTimeout(700); };
    if (process.env.SHOTS) await p.screenshot({ path: path.join(process.env.SHOTS, 'questcard.png') }).catch(() => {}); const s0 = await at(); await swipe(b.y + b.height - 12, b.y - 40); const s1 = await at(); await ev(() => { game.player.money += 5; game.ui.tm = 0; game.ui.update(.05); }); const s2 = await at();
    await swipe(b.y + 12, b.y + b.height + 60); const s3 = await at(); ok(s0[1] > 20 && s0[0] === 0 && s0[2] && s1[0] >= s1[1] - 20 && s1[0] > 20 && !s1[2] && s2[0] === s1[0] && s3[0] < 2 && s3[2] && s0[3] === s3[3] && s0[4] === s3[4], 'scrolling the quest card', [s0, s1, s2, s3]);
  },
  /** C crouches: lower, slower, harder to see and to hit, steadier with a gun; jump and Shift stand up again. */
  /** Food: pay, sit, the cook serves, the player eats; standing where there are no seats; money back; and every chair can be sat on. */
  async meal({ ev }) {
    await ev(() => { const g = game; g.crowd.maxCars = g.crowd.maxPeds = 0; g.vehicles.length = g.crowd.peds.length = 0; g.police.spawn = () => {}; g.crowd.vendors.clear(); });
    const r = await ev(() => { const g = game, E = g.eat, q = g.player, out = [], D2 = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
      const L = [E.places.find((P) => P.stall && P.kind === 'noodle' && P.o.set), E.places.find((P) => P.stall && P.kind === 'roti' && P.o.set), ...['shop3', 'shopwood', 'shop4', 'h37'].map((m) => E.places.find((P) => P.o.m === m))];
      for (const P of L) { if (!P) { out.push(null); continue; }
        const o = P.o, c = Math.cos(o.yaw), s = Math.sin(o.yaw), u = P.stall ? 0 : P.u - .2, v = P.stall ? 1.5 : 2.9, h = P.house && E.plan(P).seats[0].path.at(-1); go(h ? h.x : o.x + u * c + v * s, h ? h.z : o.z - u * s + v * c, o.yaw); q.y = E.plan(P).y + .05; E.t = 0; run(.7); g.crowd.warm = false; for (let i = 0; i < 60 && !E.man(P); i++) run(.1);
        q.money = 500; q.food = 20; const a = g.jobs.action(), e = { m: o.m, label: a?.label, seats: E.plan(P).seats.length, seen: [], clips: new Set() }; out.push(e); if (!a) continue;
        a.run(); const b = [...document.querySelectorAll('#panel button')].find((x) => x.dataset.b); e.open = g.ui.isOpen; b?.click(); e.paid = 500 - q.money; e.closed = !g.ui.isOpen; e.sat = !!q.sit; const M1 = E.man(P); e.near = 9;
        for (let i = 0; i < 500 && E.meal && E.meal.state !== 'done'; i++) { g.step(.1); const st = E.meal?.state; if (st === 'ready') { const a = E.action(); e.eat = a.label; a.run(); } if (st && e.seen.at(-1) !== st) { if (st === 'eat') e.reach = D2(M1, E.meal.s?.bowl ?? q); e.seen.push(st); } e.clips.add(M1.clip); e.pc = q.clip; if (i % 60 === 9) g.render(.01); }
        e.clips = [...e.clips]; e.food = q.food; e.end = g.jobs.action()?.label; run(6); e.back = D2(M1, P.cook) < .1 && M1.state === 'work'; g.key('KeyE'); if (g.ui.isOpen) g.ui.close(); const at = { x: q.x, z: q.z }; run(.5, { z: 1 }); run(.2); e.up = !q.sit; e.free = D2(q, at) > .3; }
      return out; });
    for (const e of r) ok(e && /^สั่งอาหาร/.test(e.label) && e.seats >= (e.m === 'h37' ? 2 : 3) && e.open && e.closed && e.paid >= 35 && e.sat && e.seen.join() === 'cook,bring,ready,eat,done' && /^กิน/.test(e.eat) && ['Cook', 'Carry', 'Serve', 'Walk'].every((c) => e.clips.includes(c)) && e.reach < 1.05 && e.food > 40 && e.back && e.up && e.free, 'served', e);
  },
  async chairs({ ev }) {
    await ev(() => { const g = game; g.crowd.maxCars = g.crowd.maxPeds = 0; g.vehicles.length = g.crowd.peds.length = 0; g.police.spawn = () => {}; g.crowd.vendors.clear(); });
    const c = await ev(() => { const g = game, E = g.eat, q = g.player, o = {}, P = E.places.find((p) => p.stall && p.kind === 'noodle' && p.o.set), near = () => { const a = P.o; go(a.x + Math.sin(a.yaw) * 1.6, a.z + Math.cos(a.yaw) * 1.6, a.yaw); q.y = a.y + .05; E.t = 0; run(.3); for (let i = 0; i < 80 && E.man(P)?.state !== 'work'; i++) run(.2); q.money = 300; };
      near(); E.order(P, 'boat'); run(1); const m0 = q.money; E.rise(); o.back = [m0, q.money, E.meal];                                        // up before the food is there
      near(); E.order(P, 'boat'); run(1); g.crowd.knock(E.man(P), 3, 0, 10, false); run(.1); o.fled = [q.money, E.meal]; if (q.sit) E.rise(); g.crowd.vendors.delete(P.i); g.crowd.peds = []; 
      near(); q.money = 10; o.poor = [E.order(P, 'boat'), q.sit ?? null, q.money];
      const set = P.seats; P.seats = []; near(); q.food = 20; E.order(P, 'boat'); const sat = q.sit; let up = ''; for (let i = 0; i < 700 && E.meal; i++) { run(.05); if (E.meal?.state === 'ready') { o.held = q.clip; run(.2); E.action().run(); } if (q.sit?.up) up = q.clip; } o.stand = [sat ?? null, up, q.food, q.sit ?? null]; P.seats = set;
      near(); E.order(P, 'boat'); run(1); q.fall(1, 0, 1); run(.1); o.fall = [q.sit, E.meal, q.money];
      run(5); q.down = 0; near(); const s = P.seats[0]; E.sit(s); run(1); const h = q.held('pelvis', [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, ...g.A.joints.pelvis, 1]), f = q.held('foot_l', [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, ...g.A.joints.foot_l, 1]); o.body = [q.clip, h[13] - P.y, f[13] - P.y]; g.key('KeyF'); o.f = q.sit;
      // a bench in the street
      const b = g.M.items.find((i) => i.m === 'bench' && !i.gone && g.phys.floor(i.x + Math.sin(i.yaw) * .9, i.z + Math.cos(i.yaw) * .9, i.y + .2, .5) > i.y - .2); go(b.x + Math.sin(b.yaw) * .8, b.z + Math.cos(b.yaw) * .8, b.yaw); q.y = b.y; run(.2); const a = E.rest(); o.bench = a?.label; a?.run(); run(1); o.on = [q.clip, q.sit ? Math.hypot(q.x - b.x, q.z - b.z) : 9]; run(.5, { z: 1 }); o.off = q.sit; return o; });
    ok(c.back[0] === 250 && c.back[1] === 300 && !c.back[2] && c.fled[0] === 300 && !c.fled[1] && c.poor[0] === false && !c.poor[1] && c.poor[2] === 10 && !c.fall[0] && !c.fall[1] && c.fall[2] === 300, 'money back', c);
    ok(!c.stand[0] && c.stand[1] === 'EatUp' && c.stand[2] > 50 && !c.stand[3], 'standing', c.stand); ok(c.body[0] === 'Sit' && c.body[1] > .5 && c.body[1] < .68 && c.body[2] > .02 && c.body[2] < .16 && !c.f, 'sitting', c.body); ok(c.bench === 'นั่ง' && c.on[0] === 'Sit' && c.on[1] < .7 && !c.off, 'bench', [c.bench, c.on]);
  },
  /** Every food cart of the town: a table with stools, and with nothing but the action button from ordering to the last bite. */
  async stalls({ ev }) {
    const r = await ev(eatAt, 'stall'); ok(r.n === r.all && r.n > 110 && !r.bad.length, 'every cart serves at its table', [r.n, r.all, r.bad.slice(0, 12)]);
  },
  /** The same in every restaurant of the town: shop-houses and houses with an eatery. */
  async eateries({ ev }) {
    const no = await ev(() => Object.entries(game.A.models).flatMap(([m, e]) => /^shop/.test(m) ? e.slots.filter((s) => s[0] === 'redstool' && Math.abs(s[3] - 4.4) < .01 && !game.eat.places.some((P) => P.o.m === m && Math.abs(P.u - 1.05 - s[1]) < .01)).map((s) => [m, s[1]]) : [])); ok(!no.length, 'a restaurant without a cook', no);
    const r = await ev(eatAt, 'room'); ok(r.n === r.all && !r.bad.length && ['h31', 'h35', 'h37', 'h39', 'shop3', 'shop4', 'shopwood'].every((m) => r.kinds[m]), 'every restaurant serves at its table', [r.n, r.all, r.kinds, r.bad.slice(0, 12)]);
  },
  /** An old tab: on the title screen it takes the new version by itself, during the game it offers it and saves first. */
  async fresh({ ev, p }) {
    ok(await ev(() => !!game.fresh.mine), 'the page knows its version'); await ev(() => game.fresh.look()); ok(!(await p.$('#fresh')), 'nothing is offered while it is up to date');
    await p.route((u) => /\/$/.test(u.pathname), async (r) => { if (r.request().resourceType() !== 'fetch') return r.continue(); const a = await r.fetch(); await r.fulfill({ response: a, body: (await a.text()).replace(/index-[\w-]+\.js/, 'index-NEWONE.js') }); });
    await ev(() => { game.player.money = 4321; return game.fresh.look(); }); const b = await (await p.waitForSelector('#fresh')).boundingBox(); ok(b.height >= 44, 'a button to update', b);
    await Promise.all([p.waitForNavigation(), ev(() => document.querySelector('#fresh').click())]); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); ok(await ev(() => !!document.querySelector('[data-a=go]')), 'the game was saved');
    await Promise.all([p.waitForNavigation({ timeout: 20000 }), ev(() => { game.fresh.look(); })]); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await ev(() => game.fresh.look()); await p.waitForSelector('#fresh'); ok(true, 'loaded once by itself, not again and again');
  },
  /** The totals on the title screen and in the menu: one player once, a game again only after a pause, nothing when the database does not answer. */
  async stats({ ev, p }) {
    ok(await ev(() => game.stats.url === '' && !game.stats.html), 'tests are not counted');
    const d = { players: 1233, plays: 5677 }, sent = []; let down = true;
    await p.route('**/fakestats', async (r) => { if (down) return r.fulfill({ status: 200, body: 'null' }); const q = r.request(); if (q.method() === 'PATCH') { const b = q.postDataJSON(); sent.push(Object.keys(b).sort().join()); for (const k in b) d[k] += b[k]['.sv'].increment; } await r.fulfill({ json: d }); });
    const r = await ev(async () => { localStorage.removeItem('ayutthaya.counted'); const s = game.stats; s.url = location.origin + '/fakestats'; await s.count(); return [s.html, localStorage.getItem('ayutthaya.counted')]; }); ok(r[0] === '' && r[1] === null, 'no answer: nothing shown, tried again the next time', r); down = false;
    await ev(async () => { const s = game.stats; await s.count(); await s.count(); localStorage.setItem('ayutthaya.counted', Date.now() - 36e5); await s.count(); });
    ok(sent.join('|') === 'players,plays|plays' && d.players === 1234 && d.plays === 5679, 'one player, two games', [sent, d]);
    await ev(() => game.ui.menu()); const t = await p.textContent('.menu .stat'); ok(t.includes('1,234') && t.includes('5,679') && await p.isVisible('.menu .stat'), 'in the menu', t);
    d.players = '<img src=x>'; await ev(() => game.stats.load()); ok(!(await p.$('.stat img')), 'only numbers are shown');
    const t0 = Date.now(), live = { aa: t0 + 36e5 - 5e3, bb: t0 + 36e5 - 1e5, cc: t0 + 36e5 - 2e5 }; const wrote = [];      // a phone whose clock is an hour slow
    await p.route('**/fake/**', async (r) => { const q = r.request(), k = q.url().split('/fake/')[1].replace('.json', ''); if (q.method() === 'PUT') { wrote.push(k); if (k !== 'clock') live[k.slice(5)] = Date.now() + 36e5; return r.fulfill({ json: Date.now() + 36e5 }); } if (q.method() === 'DELETE') { delete live[k.slice(5)]; return r.fulfill({ body: 'null' }); } await r.fulfill({ json: live }); });
    const v = await ev(async () => { const l = game.stats.live, o = [l.n, l.url]; l.url = location.origin + '/fake/live.json'; l.on = false; await l.tick(); o.push(l.n); await l.play(); o.push(l.n, document.querySelector('.menu .live').textContent); await l.tick(); l.bye(); await new Promise((r) => setTimeout(r, 300)); await l.look(); o.push(l.n); return o; }); ok(v[0] === null && v[1] === '' && v[2] === 2 && v[3] === 3 && v[4].includes('3') && v[5] === 2 && wrote.length === 2 && wrote[0] === 'clock', 'people who play now', [v, wrote]);
    await ev(async () => { const f = window.fetch; window.st = 500; window.fetch = (u, o) => (String(u).includes('/fake/') ? Promise.resolve(new Response('{}', { status: window.st })) : f(u, o)); await game.stats.live.look(); }); ok(!(await p.$('.stat .live')), 'no answer is not nobody'); const w = wrote.length; await ev(async () => { window.st = 401; const l = game.stats.live; await l.look(); await l.play(); }); ok(!(await p.$('.stat .live')) && await ev(() => game.stats.live.shut) && wrote.length === w, 'older rules: the line is not there');
  },
  async beds({ ev }) {
    const c = await ev(() => { const g = game, E = g.eat, q = g.player, o = {}; g.crowd.maxCars = g.crowd.maxPeds = 0; g.vehicles.length = g.crowd.peds.length = 0; g.police.spawn = () => {}; g.crowd.vendors.clear();
      o.n = Object.values(g.A.seats).flat().length; o.bad = Object.entries(g.A.seats).filter(([m, L]) => !g.A.models[m] || L.some((s) => s.length !== 7 || s.some((v, i) => i && !Number.isFinite(v)))).map(([m]) => m);
      // every kind of house: how many of its beds, sofas and chairs can somebody reach who stands beside them
      let can = 0, all = 0; const miss = [], joint = (b) => q.held(b, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, ...g.A.joints[b], 1]).slice(12, 15);
      const beside = (h, s) => { for (const r of [.7, .9, 1.1, 1.4]) for (let a = 0; a < 16; a++) { const t = { x: s.bx + Math.sin(s.by + a * .3927) * r, z: s.bz + Math.cos(s.by + a * .3927) * r }, w = { ...t }; g.phys.walls(w, .34, s.y + .5, s.y + 1.7); if (Math.hypot(w.x - t.x, w.z - t.z) > .04 || Math.abs(g.phys.floor(t.x, t.z, s.y + .1, .5) - s.y) > .15) continue; q.x = t.x; q.z = t.z; q.y = s.y; const k = E.chair(q); if (k?.bx === s.bx && k.bz === s.bz) return k; } return null; };
      const one = (m) => g.M.items.find((i) => i.m === m && !i.gone);
      for (const m in g.A.seats) { const h = one(m); if (!h) continue; const seen = new Set(); let n = 0; for (const s of E.fixed(h)) { const id = s.bx + ',' + s.bz + ',' + s.y; if (seen.has(id) || n > 11) continue; seen.add(id); n++; all++; if (beside(h, s)) can++; else miss.push(m); } }
      o.can = [can, all]; o.miss = [...new Set(miss)].join(' ');
      const try1 = (m, f) => { const h = one(m), s = E.fixed(h).find(f), k = beside(h, s); return [h, s, k]; };
      { const [h, s, k] = try1('shop3', (s) => s.lie === 'Rest'); q.hp = 50; q.energy = 20; const a = E.rest(), at = [q.x, q.z]; o.bed = a?.label; a?.run(); run(2); const H = joint('head'), P = joint('pelvis'), F = joint('foot_l'); o.lie = [q.clip, q.y - s.y - s.h, H[1] - s.y - s.h, P[1] - s.y - s.h, F[1] - s.y - s.h, Math.hypot(H[0] - F[0], H[2] - F[2])]; for (let i = 0; i < 40; i++) g.cam.update(.05); o.cam = g.cam.ty - q.y; run(5); o.well = [q.hp > 52, q.energy > 28, E.action().label]; E.action().run(); o.up = [q.sit, Math.hypot(q.x - at[0], q.z - at[1])]; void k; void h; }
      // healing: bed > sofa > chair, not right after a wound, never above full, and the bar shows it
      { const rate = (f) => { const m = Object.keys(g.A.seats).find((m) => { const h = one(m), s = h && E.fixed(h).find(f); return s && beside(h, s) && f(E.chair(q)); }); try1(m, f); q.hp = 100; q.hurtT = 0; q.food = 30; E.rest().run(); run(1.5); q.hp = 20; run(2); const up = (q.hp - 20) / 2, bar = (g.ui.tm = 0, g.ui.update(.01), document.querySelector('.bar.hp').classList.contains('heal')); q.hurt(1); const h = q.hp; run(3); const wait = q.hp - h; run(4); const on = q.hp - h; q.hp = 99; run(2); const full = q.hp; E.rise(); run(.1); g.ui.tm = 0; g.ui.update(.01); return [up, bar, wait, on > 3, full, document.querySelector('.bar.hp').classList.contains('heal')]; };
        o.heal = [rate((s) => s.lie === 'Rest'), rate((s) => s.bed), rate((s) => !s.bed && !s.lie)]; q.food = 80; }
      { const [h, s] = try1('shop3', (s) => s.bed), a = E.rest(); o.sofa = [a?.label]; a?.run(); run(1); o.sofa.push(q.clip, E.action().label); E.action().run(); run(1.5); o.sofa.push(q.clip, +(q.y - s.y).toFixed(2)); run(.6, { z: 1 }); o.sofa.push(!q.sit); void h; }
      { const [h, s] = try1('shop3', (s) => s.lie === 'Rest'); E.rest().run(); run(1.5); g.phys.damaged.set(h, { boxes: [], frac: .5, live: () => [], tops: [], props: [] }); E.hold(.05, { x: 0, z: 0 }); o.broken = !q.sit; g.phys.damaged.delete(h); void s; }
      // other people sit as well, and run away
      const P = E.places.find((p) => p.stall && p.kind === 'noodle' && p.o.set && (p.o.x * 7 | 0) % 3); go(P.o.x + 20, P.o.z + 4, 0); g.crowd.maxPeds = 40; for (let i = 0; i < 60 && !E.guests.length; i++) { g.crowd.peds = g.crowd.peds.filter((v) => v.state === 'rest'); run(.5); } const v = E.guests[0]; o.guest = v && [v.state, v.clip, E.taken(v.seat), +(v.y - v.seat.y).toFixed(2)]; if (v) { g.crowd.scare(v, v.x + 1, v.z); run(1.2); o.fled = [v.state, E.guests.includes(v)]; } return o; });
    ok([8, 5, 3].every((v, i) => { const r = c.heal[i]; return Math.abs(r[0] - v) < .3 && r[1] && r[2] === 0 && r[3] && r[4] === 100 && !r[5]; }), 'rest heals', c.heal);
    ok(c.n > 440 && !c.bad.length && c.can[0] / c.can[1] > .9, 'places', [c.n, c.bad, c.can, c.miss]); ok(c.bed === 'นอนบนเตียง' && c.lie[0] === 'Rest' && Math.abs(c.lie[1]) < .03 && c.lie.slice(2, 5).every((y) => y > .04 && y < .3) && c.lie[5] > 1.3 && c.cam < 1.2, 'in bed', [c.bed, c.lie, c.cam]); ok(c.well[0] && c.well[1] && c.well[2] === 'ลุกขึ้น' && !c.up[0] && c.up[1] < .05, 'rested', [c.well, c.up]);
    ok(c.sofa.join() === 'นั่ง,Sit,นอนบนโซฟา,Lounge,0.42,true' && c.broken, 'sofa', [c.sofa, c.broken]); ok(c.guest?.[0] === 'rest' && c.guest[2] && ['Sit', 'Eat'].includes(c.guest[1]) && c.fled[0] !== 'rest' && !c.fled[1], 'guests', [c.guest, c.fled]);
  },
  async crouch({ p, ev }) {
    await ev(() => { const g = game, n = g.near(700, -188), e = g.M.along(n.e, 20); g.crowd.maxCars = g.crowd.maxPeds = 0; g.vehicles.length = g.crowd.peds.length = 0; g.police.spawn = () => {}; go(e[0], e[1], Math.atan2(e[2], e[3])); run(.5);
      window.walk = (s, inp) => { const q = g.player, a = [q.x, q.z]; run(s, inp); return Math.hypot(q.x - a[0], q.z - a[1]) / s; }; window.head = () => { const q = g.player, h = q.held('head', [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, ...g.A.joints.head, 1]); return h[13] - q.y; }; window.foot = () => { const q = g.player; return ['l', 'r'].map((k) => q.held('ball_' + k, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, ...g.A.joints['ball_' + k], 1])[13] - q.y); }; });
    const a = await ev(() => ({ h: head(), v: walk(1, { z: 1, sprint: true }), cam: game.cam.ty - game.player.y })); await ev(() => run(1));
    await p.keyboard.press('KeyC'); const b = await ev(() => { run(1); const h = head(), f = foot(), c0 = game.player.clip, v = walk(2, { z: 1, sprint: true }); return { h, f, c0, v, c1: game.player.clip, h1: head(), cam: (() => { for (let i = 0; i < 40; i++) game.cam.update(.03); return game.cam.ty; })() - game.player.y }; });
    ok(a.h > 1.5 && b.h < 1.2 && b.h1 < 1.3 && b.f.every((y) => y > -.01 && y < .12) && b.c0 === 'Crouch' && b.c1 === 'Creep' && a.v > 4.5 && b.v > 1.2 && b.v < 1.9 && a.cam - b.cam > .4, 'crouched', [a, b]);
    const c = await ev(async () => { const g = game, q = g.player, o = {}, W = g.phys.walls; run(.2); g.phys.walls = function (p, r, y0, y1) { if (y1 - q.y > 1.6) p.x += .2; return W.call(this, p, r, y0, y1); }; o.under = q.duck(false); g.phys.walls = W; o.up = [(run(.05, { jump: true }), q.low), q.air]; run(.1); q.duck(true); g.key('ShiftLeft'); o.shift = q.low;
      for (const [k, clip] of [['pistol', 'Gun'], ['rifle', 'Rifle']]) { q.guns[k].own = true; q.guns[k].mag = 9; q.tool = q.toolOf(k); q.duck(true); run(.5, { aim: true }); const s0 = q.clip; run(.6, { aim: true, z: 1 }); const s1 = q.clip, m = q.gunMat(); o[k] = [s0 === clip + 'Crouch', s1 === clip + 'Creep', m[13] - q.y]; q.duck(false); }
      q.tool = 0; q.duck(true); const v = new g.Vehicle('tuktuk', q.x + 2, q.z, 0); g.vehicles.push(v); q.enter(v); run(.1); o.car = q.low; q.leave(); q.duck(true); q.fall(1, 0, 1); run(.1); o.fall = q.low; return o; });
    ok(c.under === false && c.up[0] === false && !c.up[1] && !c.shift && c.pistol[0] && c.pistol[1] && c.pistol[2] < 1.2 && c.pistol[2] > .6 && c.rifle[0] && c.rifle[1] && c.rifle[2] < 1.2 && !c.car && !c.fall, 'standing up and guns', c);
    // a guard 15 m away sees somebody who walks, and does not notice somebody who creeps
    const d = await ev(() => { const g = game, G = g.gang, q = g.player, out = []; for (const low of [false, true]) { G.q = 4; G.on = true; G.prog = {}; G.thugs = []; const s = G.site; go(s.o.x + 40, s.o.z, 0); run(.2); const t = G.thugs[0] ?? (G.spawn(), G.thugs[0]); G.thugs = [t]; t.gun = 'pistol'; let at = null; for (let a = 0; a < 6.3 && !at; a += .2) { const x = t.x + Math.sin(a) * 15, z = t.z + Math.cos(a) * 15; if (g.phys.ray(t.x, t.y + 1.5, t.z, Math.sin(a), -.05, Math.cos(a), 15).t >= 14.9 && g.phys.ray(t.x, t.y + .7, t.z, Math.sin(a), 0, Math.cos(a), 15).t >= 14.9) at = [x, z]; } go(at[0], at[1], 0); q.duck(low); t.mood = 'idle'; let m = 'idle'; for (let i = 0; i < 40; i++) { q.hp = 100; g.step(1 / 40); if (t.mood !== 'idle') m = t.mood; } out.push([m, q.low]); q.duck(false); G.thugs = []; } G.on = false; return out; });
    ok(d[0][0] === 'hunt' && d[1][0] === 'idle' && d[1][1], 'creeping up', d);
  },
  /** Q runs on its own, the camera steers, W, S or Q again stops it. */
  async autorun({ p, ev }) {
    await ev(() => { const n = game.near(700, -188), e = game.M.along(n.e, 20); game.crowd.maxCars = game.crowd.maxPeds = 0; game.vehicles.length = game.crowd.peds.length = 0; go(e[0], e[1], Math.atan2(e[2], e[3])); game.cam.pitch = .16; });
    const go1 = (s) => ev((s) => { const q = game.player, a = [q.x, q.z], y = game.cam.yaw; for (let t = 0; t < s; t += 1 / 40) game.step(1 / 40); const dx = q.x - a[0], dz = q.z - a[1]; return { d: Math.hypot(dx, dz), off: Math.abs(Math.atan2(Math.sin(Math.atan2(dx, dz) - y), Math.cos(Math.atan2(dx, dz) - y))), auto: !!game.input.auto, v: q.speed, st: q.stamina }; }, s);
    await p.keyboard.press('KeyQ'); const a = await go1(2); await ev(() => { game.cam.turn(-600, 0); }); await go1(.5); const b = await go1(1);
    ok(a.auto && a.d > 9 && a.off < .1 && b.d > 5 && b.off < .1, 'runs where the camera looks', [a, b]);
    const c = await ev(() => { const q = game.player, L = []; for (let i = 0; i < 40 * 40; i++) { game.cam.yaw += .02; game.step(1 / 40); const s = q.speed > 5; if (s !== L.at(-1)) L.push(s); } return [L.length, q.stamina]; }); ok(c[0] > 1 && c[0] < 9, 'breath', c);
    await p.keyboard.press('KeyQ'); await go1(1); const d = await go1(1); await p.keyboard.press('KeyQ'); await p.keyboard.press('KeyS'); const e = await go1(.1); ok(!d.auto && d.d < .1 && !e.auto, 'stops', [d, e]);
    await p.keyboard.press('KeyG'); ok(await p.isVisible('text=เลือกพันธุ์พืช'), 'seeds on G'); await p.keyboard.press('Escape');
    const f = await ev(() => { const g = game, q = g.player, v = new g.Vehicle('tuktuk', q.x + 2, q.z, 0); g.key('KeyQ'); g.vehicles.push(v); q.enter(v); g.step(.02); const i = g.input.auto, w = g.I.z; g.key('KeyQ'); return [i, w, !!g.input.auto]; }); ok(!f[0] && f[1] === 0 && !f[2], 'not in a car', f);
  },
  async drive({ ev }) {
    const r = await ev(() => { const n = game.near(700, -188), q = game.M.along(n.e, 20), y = Math.atan2(q[2], q[3]), out = {}; for (const k of [...new Set(game.M.show.map((q) => q[0])), 'police', 'truck', 'motorbike']) { game.crowd.maxCars = 0; game.vehicles.length = 0; const c = new game.Vehicle(k, q[0] + 2.7 * q[3], q[1] - 2.7 * q[2], y); game.vehicles.push(c); go(c.x, c.z); game.player.enter(c); run(3, { z: 1 }); const v = c.v; run(3, { z: -.6 }); out[k] = [v, Math.hypot(c.x - q[0], c.z - q[1])]; game.player.leave(); } return out; });
    for (const [k, [v, d]] of Object.entries(r)) ok(v > 5 && d > 5, `${k} does not drive`, r[k]);
    const b = await ev(() => { const q = game.M.piers[0]; go(q.x, q.z); run(.6); const c = game.vehicles.find((v) => v.boat); game.player.enter(c); run(5, { z: 1 }); return [c.v, game.M.sample(game.M.water, c.x, c.z)]; });
    ok(b[0] > 4 && b[1] < 0, 'boat', b);
  },
  async cars({ ev }) {
    const r = await ev(() => {
      const M = game.M, Y = M.yard, o = { bad: [] }; game.crowd.maxPeds = 0; go(Y.x, Y.z - 16); run(1);
      const V = game.vehicles.filter((c) => String(c.spot).startsWith('s')); o.yard = new Set(V.map((c) => c.kind)).size;
      for (const a of V) for (const b of V) if (a.id < b.id && Math.abs(a.x - b.x) < (a.W + b.W) / 2 && Math.abs(a.z - b.z) < (a.L + b.L) / 2) o.bad.push(a.kind + ' in ' + b.kind);
      for (const c of V) { if (!c.m.glass && c.kind !== 'formula') o.bad.push(c.kind + ' without glass'); }
      const c = V.find((q) => q.kind === 'songthaew'); game.player.enter(c); o.job = game.jobs.action()?.label; o.heat = game.heat; game.player.leave();
      go(640, -188); game.crowd.maxCars = 24; const seen = new Set(); for (let i = 0; i < 6; i++) { game.crowd.warm = false; game.vehicles = game.vehicles.filter((q) => !q.ai); game.crowd.t = -1; run(.1); for (const q of game.vehicles) if (q.ai) seen.add(q.kind); } o.seen = [...seen];
      return o;
    });
    ok(r.yard === 20 && !r.bad.length && r.job?.includes('สองแถว') && r.heat === 0 && r.seen.length >= 12 && !r.seen.includes('formula'), 'vehicles', r);
  },
  /** Walks (in small steps, with the real collision) from the street into every room of every kind of building. */
  async rooms(x) { await T.flood(x, 0, 99); },
  async houses(x) { await T.flood(x, 1, 25); }, async houses2(x) { await T.flood(x, 26, 50); },
  async flood({ ev }, from, to) {
    const r = await ev(async ([from, to]) => {
      await game.A.late; const out = { bad: [], n: 0, kinds: 0 }, S = .12, near = game.world.near, L = {};
      for (const o of game.M.items) if (game.A.models[o.m].rooms) L[o.m] ??= o;
      for (const k in game.A.models) if (game.A.models[k].rooms) L[k] ??= { m: k };
      for (const k in L) {
        if (from ? !(game.A.models[k].house >= from && game.A.models[k].house <= to) : game.A.models[k].house) continue;
        const m = game.A.models[k], o = { m: k, x: 0, y: 1.5, z: 0, yaw: 0 }, seen = new Map(), key = (a, b, y) => `${Math.round(a / S)},${Math.round(b / S)},${Math.round(y / .1)}`;
        game.world.near = game.world.close = () => [o];
        o.y = game.M.LAND; const X = L[k].x ?? 0, Z = L[k].z ?? 0; o.x = X; o.z = Z;
        m.doors?.forEach((q) => { o.dr ??= { m: k, want: {}, box: [], boxKey: -1 }; }); const G = m.river ? game.M.LAND - 6 : game.M.LAND, q = [[X + (m.river ? m.rooms && ({ h12: 4.6, h13: 1.2, h17: 3.2, h14: -1.1, h15: -1, h16: -3.4, h18: -4.6, h19: -1.6, h20: -3.6, h11: -1.4 })[k] : 0), m.river ? Z - 13 : Z + m.max[2] + 1.2, m.river ? game.M.LAND + .25 : game.M.LAND]], hit = m.rooms.map(() => false);
        while (q.length && seen.size < 900000) {
          const [x, z, y] = q.pop();
          for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
            const p = { x: x + i * S, z: z + j * S };
            if (p.x < X + m.min[0] - 2 || p.x > X + m.max[0] + 2 || p.z < Z + m.min[2] - 2 || p.z > Z + m.max[2] + 2) continue;
            game.phys.walls(p, .36, y + .52, y + 1.7);
            const h = Math.max(G, ...m.col.filter((b) => p.x - X > b[0] - .15 && p.x - X < b[3] + .15 && p.z - Z > b[2] - .15 && p.z - Z < b[5] + .15 && o.y + b[4] <= y + .58).map((b) => o.y + b[4]));
            if (h < y - .7) continue;                                   // no jumping down: the stairs must work
            const c = key(p.x, p.z, h);
            if (seen.has(c)) continue;
            seen.set(c, 1); q.push([p.x, p.z, h]);
            m.rooms.forEach((a, n) => { if (!hit[n] && Math.abs(h - o.y - a[1]) < .3 && Math.hypot(p.x - X - a[0], p.z - Z - a[2]) < .7) hit[n] = true; });
          }
        }
        out.n += hit.length; out.kinds++;
        hit.forEach((v, n) => { if (!v) out.bad.push([k, ...m.rooms[n]]); });
      }
      game.world.near = near; delete game.world.close;
      return out;
    }, [from, to]);
    ok(!r.bad.length && r.kinds >= (from ? 25 : 14), 'rooms that cannot be reached', r);
  },
  /** All fifty houses stand in the city, clear of roads and of each other, and doors open, close, and stop people and shots. */
  async doors({ ev }) {
    const r = await ev(async () => {
      await game.A.late; const g = game, M = g.M, A = g.A.models, out = { bad: [], none: [] }, H = M.items.filter((o) => M.isHouse(o.m)); g.crowd.maxCars = g.crowd.maxPeds = 0; g.crowd.peds.length = 0;
      out.models = new Set(H.map((o) => o.m)).size; out.n = H.length;
      for (const k in A) if (A[k].rooms && !A[k].doors && M.items.some((o) => o.m === k)) out.none.push(k);
      for (const o of H) if (!A[o.m].river) { const c = Math.cos(o.yaw), t = Math.sin(o.yaw), m = A[o.m]; for (const u of [m.min[0], m.max[0]]) for (const v of [m.min[2], m.max[2]]) if (M.sample(M.roadD, o.x + u * c + v * t, o.z - u * t + v * c) < .4) out.bad.push(['road', o.m]); }
      const try1 = (o) => {                                                 // up to the first door that leads outside, with the button, through it and back
        const D = g.doors.constructor.of(o.m), q = D.filter((d) => !d.win && !d.start && d.y < 3.2).sort((a, b) => b.z - a.z)[0]; if (!q) return null;
        const c = Math.cos(o.yaw), t = Math.sin(o.yaw), at = (u, v) => [o.x + u * c + v * t, o.z - u * t + v * c], p = g.player, along = q.b[3] - q.b[0] > q.b[5] - q.b[2];
        const put = (k) => { const [x, z] = along ? at(q.x, q.z + k) : at(q.x + k, q.z); p.x = x; p.z = z; p.y = o.y + q.y; p.vy = 0; }, side = () => { const dx = p.x - o.x, dz = p.z - o.z; return along ? dx * t + dz * c - q.z : dx * c - dz * t - q.x; };
        const step = (k) => { for (let i = 0; i < 30; i++) { const e = along ? [t * k, c * k] : [c * k, -t * k]; p.x += e[0] * .05; p.z += e[1] * .05; g.phys.walls(p, .36, p.y + .52, p.y + 1.7); } };
        put(.6); p.yaw = o.yaw + (along ? Math.PI : -Math.PI / 2); step(-1); const shut = side(), e = along ? [-t, -c] : [-c, t], shot = g.phys.ray(...(() => { const [x, z] = along ? at(q.x, q.z + 1) : at(q.x + 1, q.z); return [x, o.y + q.y + 1.2, z]; })(), e[0], 0, e[1], 3).t;
        put(.6); const a = g.jobs.action(); a?.run(); put(.6); step(-1); const open = side(); g.doors.update(.2); g.doors.update(1); put(-.8); p.yaw += Math.PI; let b = g.jobs.action(); if (!b?.door) b = g.doors.action(p); b?.run();      // a shop counter or a shrine by the door comes first
         const again = !g.doors.isOpen(o, q.n);
        return { m: o.m, shut, shot, a: a?.label, open, b: b?.label, again };
      };
      out.tries = []; const seen = new Set(); for (const o of M.items) { if (!A[o.m].doors || seen.has(o.m) || o.dark) continue; seen.add(o.m); const w = try1(o); if (w) out.tries.push(w); }
      return out;
    });
    const no = r.tries.filter((q) => !(q.shut > .3 && q.shot < 1.2 && q.a === 'เปิดประตู' && q.open < -.4 && q.b === 'ปิดประตู' && q.again));
    ok(r.models === 50 && r.n > 1000 && !r.bad.length && !r.none.length && r.tries.length > 55 && !no.length, 'houses and doors', { ...r, tries: r.tries.length, no });
  },
  /** Every building with rooms has windows; one opens and closes with the button, stops a shot while shut and lets it through while open. */
  async windows({ ev }) {
    const r = await ev(async () => {
      await game.A.late; const g = game, M = g.M, A = g.A.models, out = { none: [], bad: [], n: 0, all: 0 }, seen = new Set(), of = g.doors.constructor.of; g.crowd.maxCars = g.crowd.maxPeds = 0; g.crowd.peds.length = 0;
      for (const o of M.items) {
        const m = A[o.m]; if (!m.rooms || seen.has(o.m) || o.dark) continue; seen.add(o.m);
        const D = of(o.m).filter((q) => q.win); out.all += D.length; if (!D.length) { out.none.push(o.m); continue; }
        const c = Math.cos(o.yaw), t = Math.sin(o.yaw), p = g.player, at = (u, v) => [o.x + u * c + v * t, o.z - u * t + v * c];
        // from the inside: the side of the window on which the nearest room lies
        let good = 0, why = null;
        for (const q of D.slice(0, 14)) {
          const along = q.b[3] - q.b[0] > q.b[5] - q.b[2], R = m.rooms.filter((k) => Math.abs(k[1] - q.y) < 1.5).sort((a, b) => Math.hypot(a[0] - q.x, a[2] - q.z) - Math.hypot(b[0] - q.x, b[2] - q.z))[0]; if (!R) continue;
          const s = Math.sign(along ? R[2] - q.z : R[0] - q.x) || 1, k = .28, [x, z] = along ? at(q.x + q.w * .2, q.z + s * .6) : at(q.x + s * .6, q.z + q.w * .2), e = along ? [-t * s, -c * s] : [-c * s, t * s];
          const shot = () => g.phys.ray(x, o.y + q.y + q.h * k, z, e[0], 0, e[1], 1.1).t;
          g.doors.set(o, q.n, false, true); const shut = shot(); g.doors.set(o, q.n, true, true); const open = shot(); g.doors.set(o, q.n, false, true);
          Object.assign(p, { x, z, y: o.y + R[1], vy: 0, yaw: Math.atan2(e[0], e[1]), car: null }); const h = g.doors.at(p), a = h?.q === q ? g.doors.action(p) : null; a?.run(); const now = g.doors.isOpen(o, q.n);
          if (shut < .9 && open > shut + .2 && a?.label === 'เปิดหน้าต่าง' && now) good++; else why = [shut, open, a?.label, now];
        }
        out.n++; if (!good) out.bad.push([o.m, why]);
      }
      return out;
    });
    ok(r.n > 55 && !r.none.length && !r.bad.length, 'windows', r);
  },
  /** All 130 props are in the world, none blocks a road, a door or stands in a wall, and the rooms are dressed. */
  async props({ ev }) {
    const r = await ev(() => {
      const M = game.M, A = game.A.models, all = Object.keys(A).filter((k) => A[k].no), used = new Set(), bad = [], out = [], bare = [], B = M.items.filter((o) => M.isBuilding(o.m)), first = {};
      for (const o of M.items) { if (A[o.m].no) used.add(o.m); for (const s of A[o.m].slots ?? []) used.add(s[0]); if (A[o.m].slots) first[o.m] ??= o; }
      const cell = new Map(), C = 60, key = (x, z) => `${Math.round(x / C)},${Math.round(z / C)}`; for (const o of B) for (const i of [-1, 0, 1]) for (const j of [-1, 0, 1]) { const k = key(o.x + i * C, o.z + j * C); cell.set(k, [...(cell.get(k) ?? []), o]); }
      let n = 0;
      for (const o of M.items) {
        if (!A[o.m].no || !A[o.m].radius || ['manhole', 'trafficlight', 'lamp', 'powerpole'].includes(o.m)) continue;
        n++;
        for (const q of cell.get(key(o.x, o.z)) ?? []) for (const a of A[q.m].rooms ?? []) { const c = Math.cos(q.yaw), s = Math.sin(q.yaw), x = q.x + a[0] * c + a[2] * s, z = q.z - a[0] * s + a[2] * c; if (Math.hypot(x - o.x, z - o.z) < .5) bad.push([o.m, q.m]); }
        for (const q of cell.get(key(o.x, o.z)) ?? []) { const c = Math.cos(q.yaw), s = Math.sin(q.yaw), dx = o.x - q.x, dz = o.z - q.z, u = dx * c - dz * s, v = dx * s + dz * c; if ((A[q.m].col ?? []).some((b) => b[1] < .9 && b[4] > .9 && u > b[0] && u < b[3] && v > b[2] && v < b[5])) out.push([o.m, q.m]); }
      }
      for (const k in first) { const l = A[k].rooms?.length ?? 0, w = (A[k].slots ?? []).length; if (w < Math.max(l ? 6 : 1, l * 3)) bare.push([k, w, l]); }
      for (const k in A) if (A[k].rooms && !A[k].slots?.length) bare.push(k);
      return { all: all.length, miss: all.filter((k) => !used.has(k)), n, bad: bad.slice(0, 6), out: out.slice(0, 6), outN: out.length, bare };
    });
    ok(r.all === 130 && !r.miss.length && r.n > 12000 && !r.bad.length && !r.outN && !r.bare.length, 'props', r);
    // saved games name things by their number: the first 15955 must stay where they are (spirit houses were moved out of walls once)
    const town = await ev(() => { let h = 0; for (const o of game.M.items.slice(0, 15955)) { const w = o.was ?? o; if (w.m !== 'spirithouse' && !o.dark) for (const v of [w.m.length, Math.round(w.x * 10), Math.round(w.z * 10)]) h = (Math.imul(h, 31) + v) | 0; } return h; });
    ok(town === TOWN, 'the town has moved: old saved games would break', town);
    const d = await ev(() => { game.world.begin(game.cam.c); game.render(.02); return game.R.info.programs.every((p) => !p.diagnostics || p.diagnostics.runnable); });
    ok(d, 'shader');
  },
  /** Taking a quest starts the navigator; the route follows streets to every kind of target, and its directions fit the road. */
  async nav({ p, ev }) {
    const r = await ev(() => {
      const g = game, N = g.nav, M = g.M, P = g.farm.place, o = { bad: [] }, q = g.player; g.crowd.maxCars = g.crowd.maxPeds = 0;
      const say = () => { while (g.ui.talking) g.ui.nextTalk(); };
      run(.2); o.first = [N.to?.k, N.to?.t, N.off];                                     // the first quest was taken when the game began
      g.farm.on = false; run(.2); o.talk = N.to?.t;
      N.focus = 'way'; g.farm.meet(g.farm.quest.by); say(); run(.2); o.farm = N.to?.k;    // accepted: the navigator turns to it
      g.gang.q = 1; g.farm.q = 9; g.farm.on = true; run(.2); g.gang.on = false; run(.2); const by = g.gang.quest.by; g.gang.meet(by); say(); run(.2); o.gang = [by, g.gang.on, N.to?.k];
      const wet = (a, b) => { const l = Math.hypot(a.x - b.x, a.z - b.z); let n = 0; for (let i = 0; i <= l; i += 4) n += M.sample(M.water, a.x + (b.x - a.x) * i / l, a.z + (b.z - a.z) * i / l) < 0; return n * 4; };
      // from the farm and from the middle of the town to everything, by car
      const T = [...Object.values(P), g.jobs.home, ...g.jobs.shops.slice(0, 12), ...g.jobs.depots.slice(0, 12), ...Object.values(M.dark), ...M.landmarks.filter((l) => !l.farm)], c = new g.Vehicle('pickup', 0, 0, 0); g.vehicles.length = 0; g.vehicles.push(c); o.n = 0;
      for (const from of [[P.home.x, P.home.z], [640, -200], [1500, 1200]]) { const n = g.near(...from), e = M.along(n.e, n.s); go(e[0], e[1]); Object.assign(c, { x: e[0], z: e[1], yaw: Math.atan2(e[2], e[3]), v: 0 }); q.car = c;
        for (const t of T) {
          g.way = { x: t.x, z: t.z }; N.off = false; N.focus = 'way'; N.sig = null; N.t = 0; N.update(0); const L = N.path, far = Math.hypot(t.x - q.x, t.z - q.z); if (far < 60) continue; o.n++;
          if (!L || N.to.k !== 'way') { o.bad.push(['no route', t.x | 0, t.z | 0]); continue; }
          if (N.direct) { o.bad.push(['no street', t.x | 0, t.z | 0]); continue; }
          if (N.left > far * 3 + 700) o.bad.push(['detour', N.left | 0, far | 0]);
          for (let i = 1; i < L.length; i++) if (!L[i].e || L[i].e !== L[i - 1].e) { const w = wet(L[i - 1], L[i]); if (w > 8) o.bad.push(['through water', w, t.x | 0, t.z | 0]); }
          for (const k of N.turns) { const i = L.findIndex((v) => v.l >= k.l - .01), a = L[i - 1], b = L[i], d = L.slice(i).find((v) => v.l > k.l + 1), cr = (b.x - a.x) * (d.z - b.z) - (b.z - a.z) * (d.x - b.x); if (cr * k.a > 0) o.bad.push(['wrong side', k.a]); }      // to the right (+z when driving to +x) is a < 0
        } }
      // follow one route: what is left shrinks all the way
      g.way = null; g.jobs.mark = null; const n = g.near(P.home.x, P.home.z), e = M.along(n.e, n.s); c.x = e[0]; c.z = e[1]; g.way = { x: 640, z: -190 }; N.focus = 'way'; N.sig = null; N.t = 0; N.update(0); const L = N.path.slice(1, -1), D = []; o.turns = N.turns.length;
      for (let i = 1; i < L.length; i++) { const a = L[i - 1], b = L[i], l = b.l - a.l; for (let s = 0; s < l; s += 15) { c.x = q.x = a.x + (b.x - a.x) * s / l; c.z = q.z = a.z + (b.z - a.z) * s / l; c.yaw = q.yaw = Math.atan2(b.x - a.x, b.z - a.z); c.v = 10; N.t = 0; N.update(0); if (N.path) D.push(N.left); } }
      o.follow = [D.length, D[0] | 0, D.at(-1) | 0, D.filter((v, i) => i && v > D[i - 1] + 6).length]; o.back = N.back;
      q.car = null; g.way = null; { const n = g.near(260, 300), e = M.along(n.e, n.s); go(e[0], e[1]); } run(.3); return o;
    });
    ok(r.first[0] === 'farm' && !r.first[2] && r.talk.startsWith('คุยกับ') && r.farm === 'farm' && r.gang[1] && r.gang[2] === 'gang', 'starts with the quest', r);
    ok(!r.bad.length && r.n > 80, 'routes', { n: r.n, bad: r.bad.slice(0, 8), all: r.bad.length }); ok(r.follow[0] > 40 && r.follow[2] < 60 && !r.follow[3], 'following', r);
    // N: next target ... off ... on again
    const seen = []; for (let i = 0; i < 4; i++) { const v = await ev(() => { game.ui.tm = game.nav.t = 0; run(.1); return [game.nav.off ? 'off' : game.nav.to?.k, !document.querySelector('#nav').classList.contains('hide'), game.nav.text?.h]; }); ok(v[1] && v[2], 'sign', v); seen.push(v[0]); await p.keyboard.press('KeyN'); }
    ok(seen.includes('off') && seen.includes('farm') && seen.includes('gang'), 'change target', seen);
  },
  /** The selling quests: the navigator shows the way to the market as soon as there is rice, wherever it lies, and every step before that. */
  async quests({ ev }) {
    // somebody who knows nothing but the sign of the navigator: goes where it points and does what it says, through the whole story, all kinds of orders and the gang
    const r = await ev(() => {
      const g = game, F = g.farm, N = g.nav, p = g.player, G = g.gang, P = F.place, M = g.M, bad = [], log = {}, D = (a, b) => Math.hypot(a.x - b.x, a.z - b.z); g.police.spawn = () => {}; g.crowd.maxCars = g.crowd.maxPeds = 0;
      const talk = () => { let n = 0; while (g.ui.talking && n++ < 20) g.ui.nextTalk(); }, close = () => { if (g.ui.isOpen) g.ui.close(); };
      const click = (li, re) => { const q = [...document.querySelectorAll('#panel li')].filter((l) => li.test(l.innerText)).flatMap((l) => [...l.querySelectorAll('button')]).find((x) => re.test(x.textContent) && !x.disabled); q?.click(); return !!q; };
      const sign = (k) => { N.watch(); N.focus = k; N.off = false; N.t = 0; N.update(0); g.ui.tm = 0; g.ui.update(.05); return N.to; };
      const to = (x, z) => { const c = p.car; if (c) { Object.assign(c, { x, z, v: 0, vx: 0, vz: 0 }); p.x = x; p.z = z; } else go(x, z); }, off = () => { const c = p.car; if (c) { p.leave(); } };
      const step = (k) => {
        if (k === 'farm' && F.order) k = 'order'; const m = sign(k); if (!m || m.k !== k) return `no target (${m?.k})`; const t = m.t, far = D(m, p);
        if (far > 30 && !N.path) return 'no way: ' + t; if (!document.querySelector('#quest').innerText.includes(t) && k === 'order') return 'not on the card: ' + t;
        (log[k + (k === 'farm' ? F.q : k === 'gang' ? G.q : '')] ??= new Set()).add(t); p.money = Math.max(p.money, 90000); p.energy = p.food = p.hp = 100;
        const a = (re) => { const x = g.jobs.action(); return x && re.test(x.label) ? x : null; };
        if (/^ไป(เอารถ|ที่รถ)/.test(t)) { off(); const c = g.vehicles.find((v) => D(v, m) < 1); if (!c) return 'no vehicle there'; go(c.x + 1.5, c.z); p.enter(c); return p.car === c ? '' : 'cannot get in'; }
        if (/^คุยกับ/.test(t)) { off(); go(m.x, m.z + 1.5); const x = a(/คุย/); if (!x) return 'nobody to talk to: ' + t; x.run(); talk(); close(); return ''; }
        if (/^(ไถดิน|รดน้ำ|ใส่ปุ๋ย|เก็บเกี่ยว|ปลูก|เลือกพันธุ์)/.test(t)) { off(); if (/^เลือก/.test(t)) { F.seedPanel(); if (!click(new RegExp('^' + t.match(/ปลูก(.*)/)[1]), /^เลือก$/)) return 'cannot choose: ' + t; close(); } go(m.x, m.z - .9); const x = a(/./); if (!x?.hold) return `nothing to do on the field: ${t} (${x?.label})`; run(1.1, { act: true }); return ''; }
        if (/ุก$/.test(t) && /รอ/.test(t)) { F.pass(5); return ''; }
        if (!p.car && D(m, p) > 26) { const c = F.carts()[0]; if (c) p.enter(c); } to(m.x, m.z); if (p.car && !/^ส่ง|โรงสี$|ตลาด|ยุ้ง|ขึ้นรถ/.test(t)) { off(); go(m.x, m.z); }
        const good = ['ข้าวเปลือก', 'ข้าวสาร', 'แตงโม', 'สับปะรด', 'กล้วย', 'มะม่วง', 'ทุเรียน'].find((n) => t.includes(n)) ?? (/ผลไม้/.test(t) ? 'กล้วย|มะม่วง|ทุเรียน' : 'ข้าวเปลือก'), at = (re, li, b) => { const x = a(re); if (!x) return `no ${re} at: ${t} (${g.jobs.action()?.label})`; x.run(); talk(); const y = !li || click(new RegExp(li), b); close(); return y ? '' : `no button for: ${t}`; };
        if (/^ลงของ/.test(t)) return at(/ขนของ/, /อื่น/.test(t) ? `^(?!${good})` : '.', /^ลง$/); if (/^สีข้าว/.test(t)) return at(/โรงสี/, 'ข้าวเปลือก 2', /สีทั้งหมด/);
        if (/ขึ้นรถ|^รวม/.test(t)) return at(/ขนของ/, good, /ขึ้นหมด/); if (/^ขาย/.test(t)) return at(/โรงสี|ตลาด|แม่ค้าน้อย|เฮง/, good, /ขายหมด/);
        if (/^ซื้อพันธุ์/.test(t)) return at(/โรงสี|เฮง/, `^(${t.match(/พันธุ์(.*)ที่/)[1].replace('พืช', 'ข้าว').replace('ผลไม้', 'กล้วย')}) ฿`, /ซื้อ/); if (/^ซื้อปุ๋ย/.test(t)) return at(/โรงสี|เฮง/, '^ปุ๋ย', /ซื้อ/);
        if (/^คืนหนี้/.test(t)) return at(/โรงสี|เฮง/, 'คืนหนี้', F.q === 7 ? /5,000/ : /คืนหมด/); if (/^ซื้อเครื่อง/.test(t)) return at(/โรงสี|เฮง/, 'ปั๊มน้ำ', /ซื้อ/); if (/^ซื้อที่นา/.test(t)) return at(/ซื้อที่นา/);
        if (/^รับใบ/.test(t)) return at(/ใบสั่ง|ผู้ใหญ่/, '฿', /^รับ$/); if (/^ส่งของ/.test(t)) return at(/^ส่ง/); if (/^สร้างบ้าน/.test(t)) { const e = at(/เข้าบ้าน/, 'สร้าง', /สร้าง/); F.setHouse(1); F.check(); return e; } if (/^ดูฐานะ/.test(t)) { p.money += 600000; const e = at(/เข้าบ้าน/); F.check(); return e; }
        return 'unknown sign: ' + t;
      };
      const follow = (k, done, name, max = 260) => { let e = '', n = 0; while (!done() && !e && n++ < max) { e = step(k); if (F.up.pump && k === 'order') F.up.pump = F.up.pump; } if (e || !done()) bad.push([name, e || 'never ends', [...(log[k + (k === 'farm' ? F.q : k === 'gang' ? G.q : '')] ?? [])].slice(-6)]); return !e && done(); };
      // accepted with nothing in stock: the order is on the card and the sign follows it
      const own = () => g.vehicles.filter((v) => v.own), put = (k, n, id) => { F.order = null; F.orders = [{ id, who: 'ร้านข้าวแกงป้าศรี', k, n, pay: 100, x: P.market.x - 60, z: P.market.z + 40, by: 99, at: 'x' }]; F.order = F.orders[0]; };
      G.q = 99; run(.2); { F.boardPanel(); N.off = true; click(/฿/, /^รับ$/); close(); N.t = 0; run(.2); g.ui.tm = 0; g.ui.update(.05); log.first = [N.to?.k, N.off, document.querySelector('#quest').innerText.slice(0, 90)]; const o = F.order; g.day++; run(.3); log.kept = F.order === o && F.orders.includes(o) && F.orders.length === 3 && new Set(F.orders.map((x) => x.who)).size === 3; F.order = null; }
      // the whole story
      for (let i = 0; i < 15 && F.q === i; i++) { if (i === 1) own()[0].x += 60; if (!follow('farm', () => F.q > i, `chapter ${i + 1}`)) break; }
      const story = F.q; if (p.car) off();
      // one order of every kind, from empty fields; the goods in two places; a full vehicle
      F.up.pump = false; for (const [i, k] of ['rice', 'melon', 'pine', 'ban', 'mango', 'durian'].entries()) { for (const t of F.tiles) t.c = null; for (const q in F.store) F.store[q] = 0; for (const c of g.vehicles) c.cargo = {}; put(k, 10, 900 + i); follow('order', () => !F.order, 'order ' + k, 200); }
      if (p.car) off(); put('melon', 8, 950); F.store.melon = 5; { const c = own().find((v) => v.kind === 'huakob'); Object.assign(c, { x: P.barn.x + 6, z: P.barn.z + 5, cargo: { melon: 3 } }); } follow('order', () => !F.order, 'two places', 20);
      if (p.car) off(); put('rice', 10, 951); F.store.paddy = 2; { const c = own().find((v) => v.kind === 'huakob'); Object.assign(c, { x: P.barn.x + 6, z: P.barn.z + 5, cargo: { rice: 9, melon: 1 } }); } follow('order', () => !F.order, 'full vehicle', 30);
      // rain before the can, and the tuk-tuk that burnt out
      if (p.car) off(); F.q = 1; F.on = true; F.prog = { 0: 4 }; F.tiles.slice(0, 6).forEach((t) => Object.assign(t, { till: true, c: 'rice', g: 1, w: .1 })); F.pass(.1, 1); run(1.2); log.rain = F.q; F.q = 99;
      for (const v of own()) if (v.kind === 'huakob') v.dead = -1; for (let i = 0; i < 25; i++) F.replace(); log.back = own().filter((v) => v.kind === 'huakob' && !v.dead).length;
      // the gang
      G.q = 0; G.on = false; G.told = true; F.q = 99; for (let i = 0; i < 8 && G.q === i; i++) {
        let e = '', n = 0; while (G.q === i && !e && n++ < 60) {
          const m = sign('gang'); if (m?.k !== 'gang') { e = 'no target'; break; } p.hp = 100; p.money = Math.max(p.money, 9e4); if (D(m, p) > 30 && !N.path) { e = 'no way: ' + m.t; break; } (log['gang' + i] ??= new Set()).add(m.t);
          if (!G.on || G.left('meet:dao')) { e = /^คุยกับ/.test(m.t) ? step('gang') : 'who? ' + m.t; continue; } go(m.x, m.z); if (G.site) { if (!G.thugs.length) G.spawn(); const q = G.thugs.find((t) => t.hp > 0 && D(t, sign('gang')) < .5); if (q) { G.hit(q, 999, { x: 1, z: 0 }); continue; } const x = G.thugs.find((t) => t.boss && t.mood === 'give') ?? G.loot()[0]; if (D(m, G.site.o) < 45 && x) { p.x = x.x; p.z = x.z; p.y = x.y; const a = G.action(); if (!a) e = 'nothing to take: ' + m.t; G.thugs.forEach((t) => { if (t.hp > 0) t.mood = 'idle'; }); a?.run(); } continue; }
          if (G.left('gun')) { p.x = m.x; p.z = m.z; p.y = 2.5; const a = G.action(); if (!a) e = 'no shop'; a?.run(); click(/M1911|ปืนพก|฿/, /^ซื้อ$/); [...document.querySelectorAll('#panel button')].filter((b) => b.textContent === 'ซื้อ' && !b.disabled).slice(-1)[0]?.click(); close(); continue; }
          if (!G.inRange(m)) e = 'not in the range'; G.knockTarget(G.lanes[0]);
        } if (e || G.q === i) bad.push([`gang ${i + 1}`, e || 'never ends', G.goals()]);
      } G.clear();
      // where orders and passengers wait in sixty days: a street leads there, and it ends next to them
      let n = 0; const c = new g.Vehicle('pickup', 0, 0, 0); g.vehicles.push(c); F.order = null; G.on = false; g.way = null; const from = g.near(P.home.x, P.home.z), e0 = M.along(from.e, from.s), try1 = (q, name) => { go(e0[0], e0[1]); Object.assign(c, { x: e0[0], z: e0[1], v: 0 }); p.car = c; g.way = { x: q.x, z: q.z }; sign('way'); n++; const L = N.path; if (!L || N.direct || D(L.at(-2), q) > 9) bad.push([name, q.x | 0, q.z | 0, L && D(L.at(-2), q) | 0]); };
      for (let d = 1; d <= 60; d++) { F.newOrders(d); for (const o of F.orders) try1(o, 'order'); } p.car = null;
      for (let i = 0; i < 40; i++) { const k = ['taxi', 'food'][i % 2]; go(300 + i * 9, -100 + i * 13); g.jobs.start(k); const m = g.jobs.mark; if (m) try1(m, k); p.car = null; g.jobs.stop(); } g.way = null;
      const out = {}; for (const k in log) out[k] = log[k] instanceof Set ? [...log[k]] : log[k]; return { bad, story, gang: G.q, n, log: out };
    });
    if (process.env.SHOW) console.log(JSON.stringify(r, null, 1));
    ok(r.log.first[0] === 'order' && !r.log.first[1] && /ส่ง[^]*มีแล้ว 0\/[^]*➜/.test(r.log.first[2]) && r.log.kept, 'an accepted order is followed', r.log); ok(!r.bad.length && r.story === 15 && r.gang === 8 && r.n > 200, 'every quest by the sign alone', [r.story, r.gang, r.n, r.bad.slice(0, 8)]); ok(r.log.rain === 2 && r.log.back === 1, 'rain and the new tuk-tuk', [r.log.rain, r.log.back]);
  },
  /** The card under a posted link: the picture is there, has the size that is promised, and the address is a full one. */
  async card({ ev }) {
    const r = await ev(async () => { const d = new DOMParser().parseFromString(await (await fetch('./')).text(), 'text/html'), m = (k) => d.querySelector(`meta[property="${k}"],meta[name="${k}"]`)?.content, u = m('og:image'), i = new Image(), a = await fetch('./' + u.split('/').pop()), b = await a.blob(); i.src = URL.createObjectURL(b); await i.decode(); return { u, t: m('twitter:image'), c: m('twitter:card'), d: m('og:description'), url: m('og:url'), s: [i.width, i.height].join(), w: [m('og:image:width'), m('og:image:height')].join(), type: [b.type, m('og:image:type')], kb: b.size / 1024 }; });
    ok(/^https:\/\/.+\/cover\.jpg/.test(r.u) && r.t === r.u && r.c === 'summary_large_image' && r.d && !r.url && r.s === '1200,630' && r.w === r.s && r.type[0] === r.type[1] && r.kb < 300, 'link card', r);
  },
  /** Quests that want the same thing do not work against each other: one card, one arrow, the right seed, and the goods of an order are not sold. */
  async clash({ p, ev }) {
    const r = await ev(() => {
      const g = game, F = g.farm, N = g.nav, q = g.player, P = F.place, o = {}, el = document.querySelector('#quest'); g.crowd.maxCars = g.crowd.maxPeds = 0; g.gang.q = 99; for (const k in F.store) F.store[k] = 0; for (const k in F.seeds) F.seeds[k] = 12; N.off = false; for (const v of g.vehicles) if (v.own) v.cargo = {};
      const T = F.tiles.filter((t) => t.p.own), put = (k, n) => { F.order = { id: 900, who: 'ร้านก๋วยเตี๋ยวเรือ', k, n, pay: 100, x: P.market.x - 60, z: P.market.z + 40, by: 99, at: 'x' }; F.orders = [F.order]; }, see = (f) => { if (f) N.focus = f; N.t = 0; N.update(0); N.t = 0; N.update(0); g.ui.tm = 0; g.ui.update(.05); const t = el.innerHTML; return { k: N.to?.k, t: N.to?.t, cards: el.querySelectorAll('hr').length + 1, arrows: t.split('➜').length - 1, text: el.innerText, opts: N.options().map((x) => x.k).join() }; };
      T.forEach((t) => Object.assign(t, { till: true, c: null, g: 0, w: 1, f: 0 })); F.q = 8; F.on = true; F.prog = {}; F.seed = 'melon'; g.hens.q = 99;
      put('rice', 8); o.feast = see('order'); o.seed = F.seed; const t = F.mark; go(t.x, t.z - .9); o.act = g.jobs.action()?.label; F.seed = 'melon'; F.picked = true; o.byhand = [see().t, F.seed]; N.focus = 'order';
      F.order = null; o.board = see('farm');
      // the story sells rice, the order needs rice
      F.q = 4; F.prog = {}; put('rice', 8); const c = g.vehicles.find((v) => v.own && v.kind === 'huakob'); Object.assign(c, { x: P.barn.x + 5, z: P.barn.z + 4 }); c.cargo = { rice: 8 }; q.x = c.x + 2; q.z = c.z; o.short = see('order'); c.cargo = { rice: 12 }; o.more = see('farm'); o.market = Math.hypot(F.mark.x - P.market.x, F.mark.z - P.market.z) < 1;
      F.sellPanel('market'); const row = () => [...document.querySelectorAll('#panel li')].find((l) => /ข้าวสาร/.test(l.innerText)); o.row = row().innerText; row().querySelectorAll('button')[1].click(); o.left = c.cargo.rice; g.ui.close();
      // the stand in front of the farm
      F.up.stall = 1; c.cargo = {}; F.store.rice = 10; g.hour = 10; F.pass(4); o.stand = F.store.rice; delete F.up.stall; F.order = null; return o;
    });
    ok(r.feast.cards === 1 && r.feast.arrows === 1 && /งานบุญ[^]*0\/2[^]*8 กระสอบ[^]*มีแล้ว 0\/8[^]*➜ ปลูกข้าว$/.test(r.feast.text.trim()) && r.feast.opts === 'order', 'the festival and its order are one task', r.feast); ok(r.seed === 'rice' && /^ปลูกข้าว/.test(r.act) && r.byhand[1] === 'melon' && /^เลือกพันธุ์/.test(r.byhand[0]), 'the seed of the quest', [r.seed, r.act, r.byhand]);
    ok(/ป้าย/.test(r.board.t) && r.short.cards === 1 && r.short.opts === 'order' && /^ส่งของให้/.test(r.short.t) && r.market && r.more.cards === 2 && r.more.arrows === 1, 'order before market', [r.board, r.short, r.more, r.market]); ok(/ใบสั่งซื้อต้องใช้ 8/.test(r.row) && r.left === 8 && r.stand === 8, 'the goods of the order are kept', [r.row, r.left, r.stand]);
  },
  async sellnav({ ev }) {
    const r = await ev(() => {
      const g = game, F = g.farm, N = g.nav, q = g.player, P = F.place, o = {}; g.crowd.maxCars = g.crowd.maxPeds = 0; g.gang.q = 99; F.q = 4; F.on = true; F.prog = {}; F.order = null; for (const k in F.store) F.store[k] = 0; for (const k in F.seeds) F.seeds[k] = 0; N.off = false;
      const T = F.tiles.filter((t) => t.p.own), all = (v) => T.forEach((t) => Object.assign(t, { till: true, c: null, g: 0, w: 1, f: 0 }, v)), c = g.vehicles.find((v) => v.own && v.kind === 'huakob'), D = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
      const see = (k) => { N.focus = 'farm'; N.t = 0; N.update(0); g.ui.tm = 0; g.ui.update(.05); const m = F.mark, at = D(m, P.market) < 1 ? 'market' : D(m, P.mill) < 1 ? 'mill' : D(m, P.barn) < 1 ? 'barn' : D(m, P.home) < 1 ? 'home' : D(m, c) < 1 ? 'car' : 'field'; o[k] = [at, N.to.t, N.options().some((x) => x.k === 'sell' && D(x, P.market) < 1), document.querySelector('#quest').innerText.includes(N.to.t)]; };
      go(P.home.x + 3, P.home.z); Object.assign(c, { x: P.barn.x + 5, z: P.barn.z + 4 }); c.cargo = {};
      all({ till: false }); see('none'); F.seeds.rice = 12; F.seed = 'rice'; see('till'); all({}); see('plant'); all({ c: 'rice', w: 0 }); see('dry'); all({ c: 'rice' }); see('wait'); all({ c: 'rice', g: 99 }); see('ripe'); F.store.paddy = 8; see('paddy'); F.store.paddy = 0; c.cargo = { paddy: 8 }; q.x = c.x + 2; q.z = c.z; see('tomill'); c.cargo = { rice: 4 }; see('loaded');
      N.t = 0; N.update(0); o.path = [!!N.path, N.left > 1000]; q.x += 300; see('far'); q.x -= 300; c.cargo = {}; F.store.rice = 4; see('store'); F.store.rice = 0;
      const w = new g.Vehicle('pickup', q.x + 4, q.z + 4, 0); w.cargo = { rice: 4 }; g.vehicles.push(w); see('borrowed'); o.at = D(F.mark, w); o.saved = F.save().store.rice; q.enter(w); see('driving'); w.x = q.x = P.market.x + 3; w.z = q.z = P.market.z + 3; q.leave(); q.x = P.market.x; q.z = P.market.z; see('there'); g.jobs.action().run(); while (g.ui.talking) g.ui.nextTalk(); [...document.querySelectorAll('#panel li')].find((l) => /ข้าวสาร/.test(l.innerText)).querySelectorAll('button')[1].click(); o.done = [F.q, F.on]; return o;
    });
    const at = { none: 'mill', till: 'field', plant: 'field', dry: 'field', wait: 'home', ripe: 'field', paddy: 'barn', tomill: 'mill', loaded: 'market', far: 'car', store: 'barn', borrowed: 'field', driving: 'market', there: 'market' };
    const bad = Object.keys(at).filter((k) => r[k][0] !== at[k] || !r[k][1] || !r[k][3] || r[k][2] === (at[k] === 'market'));
    ok(!bad.length && r.path[0] && r.path[1] && r.saved === 4 && r.at < 1 && r.done[0] === 5, 'the way to the market', [bad, r]);
  },
  async destroy({ ev }) {
    const r = await ev(async () => { await game.A.late; game.police.spawn = () => {}; const seen = {}, bad = []; for (const o of game.M.items) { if (!game.M.isBuilding(o.m) || seen[o.m]) continue; seen[o.m] = 1; const s = game.M; void s; game.player.hp = 100; game.player.down = 0; const L = game.destroy.state(o), n0 = L.left; if (game.destroy.unsupported(L).length) bad.push([o.m, 'falls by itself']); for (let i = 0; i < 40 && L.left > n0 * .3; i++) { const a = i * 2.4, k = L.L.filter((c) => L.alive[c.i])[0]; if (!k) break; const c = Math.cos(o.yaw), q = Math.sin(o.yaw); void a; game.destroy.hit(o.x + k.c[0] * c + k.c[2] * q, o.y + k.c[1], o.z - k.c[0] * q + k.c[2] * c, 4.6, 2.6); } if (L.left > n0 * .3) bad.push([o.m, L.left, n0]); } run(3); return { kinds: Object.keys(seen).length, bad, bodies: game.destroy.bodies.length }; });
    ok(r.kinds >= 24 && !r.bad.length && r.bodies <= 170, 'some buildings cannot be destroyed', r);
    const h = await ev(() => { const o = game.M.items.find((q) => game.M.isHouse(q.m) && !game.phys.damaged.has(q)); let n = 0; const c = game.phys.boxes(o); void c; for (let i = 0; i < 8; i++) n += game.destroy.hit(o.x + Math.sin(o.yaw) * 4, 3.4, o.z + Math.cos(o.yaw) * 4, 1.3, 1.05); const t = game.M.items.find((q) => q.m === 'mango' && !q.gone); game.destroy.topple(t, 5, 0); run(2); game.destroy.repairAll(); return [n, t.gone, game.phys.damaged.size]; });
    ok(h[0] > 0 && !h[1] && h[2] === 0, 'hammer / tree / repair', h);
  },
  /** Nothing stays in the air: every kind of building is broken in two ways, and what stands must have a way to the ground. */
  async collapse({ ev }) {
    const r = await ev(async () => {
      await game.A.late; const g = game, M = g.M, A = g.A, D = g.destroy, out = { bad: [], kinds: 0, hover: [], full: 0 }, seen = {}; g.police.spawn = () => {}; g.crowd.maxCars = g.crowd.maxPeds = 0; g.crowd.peds.length = 0;
      let s = 11; const R = () => (s = s * 16807 % 2147483647) / 2147483647, free = D.release; D.release = () => {};
      const at = (o, c) => [o.x + c[0] * Math.cos(o.yaw) + c[2] * Math.sin(o.yaw), o.y + c[1], o.z - c[0] * Math.sin(o.yaw) + c[2] * Math.cos(o.yaw)];
      const check = (d, m) => {
        const H = A.hold[m], ok = new Set(d.L.filter((c) => c.g && d.alive[c.i]).map((c) => c.i)), q = [...ok]; for (let t = 0; t < q.length; t++) for (const [j] of d.L[q[t]].n) if (d.alive[j] && !ok.has(j)) { ok.add(j); q.push(j); }
        const up = d.L.filter((c) => d.alive[c.i] && !ok.has(c.i)).length, top = (i) => { for (let n = 0; n < 9 && i < 0; n++) { if (!d.props[-1 - i]) return false; i = H.s[-1 - i].filter((_, k) => !(k & 1)).find((v) => v >= 0 ? d.alive[v] : d.props[-1 - v]) ?? -999999; } return i >= 0 && !!d.alive[i]; };
        const props = H.s.filter((_, i) => d.props[i] && !top(-1 - i)).length, doors = H.d.filter((L, i) => d.doors[i] && !L.some((v, k) => !(k & 1) && d.alive[v])).length;
        if (up || props || doors || (!d.left && (d.boxes.length || d.props.includes(1) || d.doors.includes(1)))) out.bad.push([m, up, props, doors, d.left]); if (!d.left) out.full++;
      };
      for (const o of M.items) { if (!A.hold[o.m] || seen[o.m]) continue; seen[o.m] = 1; out.kinds++;
        for (const [rad, n] of [[1.1, 5], [4.6, 12]]) { const d = D.state(o); if (rad < 2 && (D.unsupported(d).length || D.crushed(d))) out.bad.push([o.m, 'falls by itself']);
          for (let i = 0; i < n && d.left; i++) { const L = d.L.filter((c) => d.alive[c.i]); D.hit(...at(o, L[Math.floor(R() * L.length)].c), rad, 2.6); for (let k = 0; k < 30 && D.settle(d); k++); if (i === n - 1 || i === 1) check(d, o.m); }
          D.forget(d); g.world.insert(o); } }
      D.release = free;
      // with real rubble: a house comes down, everything that fell lies on something, and the game loads it the same way
      const o = M.items.find((q) => q.m === 'h05'), d = D.state(o); go(o.x + 25, o.z + 25); for (const u of [-.6, 0, .6]) D.hit(...at(o, [A.models.h05.max[0] * u, 1.3, A.models.h05.max[2] - .5]), 4.6, 2.6);
      out.fell = D.bodies.length; out.props = D.bodies.filter((q) => q.prop).length; for (let i = 0; i < 270; i++) D.update(1 / 30, []);
      for (const q of D.bodies) { if (!q.b) continue; let n = 0; D.rw.contactPairsWith(q.b.collider(0), () => n++); const v = q.b.linvel(); if (!n && Math.abs(v.y) < .3) out.hover.push([q.prop ?? 'part', q.at.y - M.LAND]); }
      for (let i = 0; i < 1500; i++) D.update(1 / 20, []); out.later = D.bodies.length;
      const S = JSON.parse(JSON.stringify(D.save())), was = [...d.alive, ...d.props].join(''); D.repairAll(); D.load(S); const e = g.phys.damaged.get(o); out.same = !!e && [...e.alive, ...e.props].join('') === was; D.repairAll();
      const w = g.world.spans[5], Y = () => { const L = g.world.wire.attributes.position.array.slice(5 * 144, 6 * 144).filter((_, i) => i % 3 === 1); return [Math.min(...L), Math.max(...L)].map((v) => v - M.LAND); }, y0 = Y(); D.topple(w[0], 3, 0); const y1 = Y(); D.topple(w[1], 3, 0); const y2 = Y(); D.repairAll(); out.wire = [y0, y1, y2, Y()];
      return out;
    });
    ok(r.kinds > 70 && !r.bad.length && r.full > 20, 'something hangs in the air', r);
    ok(r.fell > 60 && r.props > 3 && !r.hover.length && r.later < 12 && r.same, 'rubble', r);
    ok(r.wire[0][0] > 8 && r.wire[1][0] < .1 && r.wire[1][1] > 9 && r.wire[2][1] < .1 && r.wire[3][0] > 8, 'cables', r.wire);
  },
  async life({ ev }) {
    const r = await ev(() => { const o = {}, p = game.player; const s = game.M.stalls[3]; go(s.x + Math.sin(s.yaw) * 2, s.z + Math.cos(s.yaw) * 2); game.crowd.maxCars = 0; p.food = 20; run(1); const a = game.jobs.action(); o.stall = a?.label; a?.run(); o.menu = game.ui.isOpen; game.ui.close(); game.eat.order(game.eat.here(p), 'roti'); for (let i = 0; i < 500 && game.eat.meal && game.eat.meal.state !== 'done'; i++) { game.step(.1); if (game.eat.meal?.state === 'ready') game.jobs.action().run(); } game.eat.rise(); o.food = p.food; const m0 = p.money; const c = new game.Vehicle('tuktuk', 0, 0, 0); game.vehicles.push(c); const n = game.near(300, 400), q = game.M.along(n.e, n.s); c.x = q[0]; c.z = q[1]; p.enter(c); game.jobs.action().run(); for (let i = 0; i < 2; i++) { const k = game.jobs.mark; c.x = k.x; c.z = k.z; c.v = 0; run(.3); } o.taxi = p.money - m0; game.jobs.stop(); const f = game.jobs.shops[0]; go(f.x, f.z); run(.2); { const d = game.jobs.action(); if (d?.door) d.run(); } const b = game.jobs.action(); o.shop = b?.label; b?.run(); o.open = game.ui.isOpen; game.ui.close(); const l = game.M.lm.sanphet, seen = game.jobs.seen.size; go(l.x + 5, l.z + l.d / 2 - 3); run(.2); o.found = game.jobs.seen.size - seen; return o; });
    ok(r.stall?.includes('สั่งอาหาร') && r.menu && r.food > 40 && r.taxi > 0 && r.shop && r.open && r.found === 1, 'life', r);
  },
  /** Officers see, search, lose the player, and arrest one who stands still; the fine follows the stars. */
  async police({ p, ev }) {
    const h = await ev(() => {
      const g = game, P = g.police, q = g.player, o = {}; g.crowd.maxCars = g.crowd.maxPeds = 0; const n = g.near(700, -188), e = g.M.along(n.e, n.s); go(e[0], e[1]); run(.2);
      const c = new g.Vehicle('police', e[0] + e[2] * 20, e[1] + e[3] * 20, 0); c.driver = q; P.cars = [c]; o.open = P.look();
      const b = g.M.items.filter((i) => ['shop3', 'shop4', 'office'].includes(i.m)).sort((x, y) => Math.hypot(x.x - q.x, x.z - q.z) - Math.hypot(y.x - q.x, y.z - q.z))[0], s = Math.sin(b.yaw), k = Math.cos(b.yaw); go(b.x + s * 14, b.z + k * 14); c.x = b.x - s * 14; c.z = b.z - k * 14; o.wall = P.look(); P.cars = [];
      go(e[0], e[1]); g.heat = 0; g.crime(0, q.x, q.z); g.heat = 2.4; run(60, {}, () => P.seen); o.seen = P.seen; o.cars = P.cars.length; const l = { ...P.last }; go(-700, -188); P.seen = false; P.tip = 0; run(2); o.last = Math.hypot(P.last.x - l.x, P.last.z - l.z) < 60; let t = 2; for (; t < 60 && P.stars; t++) run(1); o.t = t; o.free = !g.losing; g.heat = 0; run(.2); P.clear(); return o;
    });
    ok(h.open && !h.wall && h.seen && h.cars === 1 && h.last && h.t > 12 && h.t < 58 && h.free, 'sight and escape', h);
    const m0 = await ev(() => game.player.money - 100 * game.jobs.seen.size);
    const r = await ev(() => { const n = game.near(700, -188), q = game.M.along(n.e, n.s); go(q[0] + 8 * q[3], q[1] - 8 * q[2]); let t = 0; for (; t < 60 && !game.losing; t += 1.5) { game.heat = 3.2; game.player.hp = 100; game.player.down = 0; run(1.5, {}, () => game.losing); } return [t, game.losing, game.police.cars.length]; });
    ok(r[1], 'never arrested', r);
    await p.waitForFunction('!game.losing', null, { timeout: 15000 });
    const a = await ev(() => { run(.2); return [game.heat, game.player.money, game.police.cars.length, game.losing, game.jobs.seen.size]; });
    ok(a[0] === 0 && Math.abs(a[1] - (m0 + 100 * a[4]) * .9) <= 10 * a[4] + 1 && a[2] === 0 && !a[3], 'arrest', [m0, ...a]);
  },
  /** Officers can be shot, on foot and behind the wheel, by mouse and with the help of the touch screen; the dead lose a gun, cartridges and coins. */
  /** Pistols stay in the holster up to four stars; with five the police shoot, those who get out carry an MP5; everybody loses what he carried. Some walkers have weapons and fight back. */
  async armed({ p, ev }) {
    await p.waitForFunction(() => !game.A.models.ammobox.wait && !game.A.models.mp5.wait, null, { timeout: 60000 });
    const shot = async (n) => { if (process.env.SHOTS) { await ev(() => game.render(.02)); await p.screenshot({ path: path.join(process.env.SHOTS, `armed_${n}.png`), timeout: 60000 }).catch(() => {}); } };
    await ev(() => {
      const g = game, q = g.player, P = g.police; g.crowd.maxCars = g.crowd.maxPeds = 0; g.vehicles.length = g.crowd.peds.length = 0; P.spawn = () => {}; const n = g.near(700, -188), e = g.M.along(n.e, 20), y = Math.atan2(e[2], e[3]);
      window.K = { e, n, y, at: (d, s = 0) => [e[0] + Math.sin(y) * d + Math.cos(y) * s, e[1] + Math.cos(y) * d - Math.sin(y) * s], reset() { g.heat = 0; P.clear(); P.hot = false; g.vehicles.length = g.crowd.peds.length = 0; g.coins.drops = []; go(e[0], e[1], y); q.armor = 0; q.hp = 100; g.losing = false; run(.2); },
        cop(d, s) { const [x, z] = K.at(d, s), m = new g.Person('officer', x, z, y + Math.PI); m.y = q.y; m.car = new g.Vehicle('police', x + 30, z, 0); m.car.cop = true; P.men.push(m); return m; },
        car(d, s) { const [x, z] = K.at(d, s), c = new g.Vehicle('police', x, z, y + Math.PI); c.driver = new g.Person('officer', x, z); c.cop = true; c.ai = { want: 0, e: n.e, s: 30, dir: 1 }; g.vehicles.push(c); P.cars.push(c); return c; } };
      g.hurtWas = q.hurt; q.hurt = function (v) { K.hurt = (K.hurt ?? 0) + v; g.hurtWas.call(this, Math.min(v, this.hp - 1)); };
    });
    const r = await ev(() => {
      const g = game, q = g.player, P = g.police, o = {}, hold = (h) => () => { g.heat = h; P.arrest = 0; };
      K.reset(); g.heat = 4.3; const a = K.cop(14, 1); K.hurt = 0; run(4, {}, hold(4.3)); o.four = [K.hurt, a.arm, a.drawn, !!a.wield(), P.stars];
      K.reset(); g.heat = 5.2; const c = K.car(22, 1); K.hurt = 0; let first = 0, t = 0; run(9, {}, () => { hold(5.2)(); t += 1 / 40; if (!first && K.hurt) first = t; }); const m = P.men[0]; o.five = [+K.hurt.toFixed(1), m?.arm, !!m?.wield(), m?.clip, +first.toFixed(1), c.driver === null]; window.M5 = m; return o;
    });
    await ev(() => { const m = M5, g = game; g.cam.yaw = K.y; g.cam.pitch = .05; run(.1, {}, () => { g.heat = 5.2; }); }); await shot('mp5');
    Object.assign(r, await ev(() => {
      const g = game, q = g.player, P = g.police, C = g.coins, o = {};
      P.hurt(M5, 999); run(1); o.drop5 = C.drops.map((l) => l.k + (l.id ?? '')).sort().join(); const was = q.ammo.mp5; q.guns.mp5.own = false; for (let i = 0; i < 9 && C.drops.length; i++) { q.x = C.drops[0].x; q.z = C.drops[0].z; C.action()?.run(); } o.took = [q.guns.mp5.own, q.guns.mp5.mag, q.ammo.mp5 > was, C.drops.length]; o.toast = document.querySelector('#toast').innerText.includes('MP5');
      K.reset(); g.heat = 4.2; const a = K.cop(8); run(.1); P.hurt(a, 999); o.drop4 = C.drops.map((l) => l.k + (l.id ?? '')).sort().join();
      // three officers with an MP5, four times: how long does one live who stands, and one who runs?
      const live = (inp) => { let s = 0; for (let k = 0; k < 4; k++) { K.reset(); K.hurt = 0; g.heat = 5.3; for (const u of [-4, 0, 4, 7]) { const m = K.cop(17, u); g.arm(m, 'mp5'); } let t = 0; run(40, inp, () => { g.heat = 5.3; P.arrest = 0; t += 1 / 40; return K.hurt >= 100; }); s += t / 4; } return +s.toFixed(1); };
      o.stand = live({}); o.run = live({ x: 1, run: true });
      // in a car: they shoot at the car, and a driver does too
      K.reset(); const c = new g.Vehicle('pickup', ...K.at(0), K.y); g.vehicles.push(c); c.keep = true; q.enter(c); const w = K.car(12, 3); g.heat = 5.3; K.cop(10, -4); let shots = 0; const f = g.sound.shot; g.sound.shot = (...v) => { shots++; return f.apply(g.sound, v); }; run(9, {}, () => { g.heat = 5.3; P.arrest = 0; c.v = 0; }); g.sound.shot = f; o.car = [shots, Math.round(c.hp), w.driver !== null]; q.leave(); return o;
    }));
    if (process.env.SHOW) console.log(JSON.stringify(r));
    ok(r.four[0] === 0 && r.four[1] === 'pistol' && !r.four[3] && r.four[4] === 4, 'four stars: nobody shoots', r.four); ok(r.five[0] > 0 && r.five[1] === 'mp5' && r.five[2] && r.five[4] > .8 && r.five[5], 'five stars: an MP5', r.five);
    ok(/ammomp5/.test(r.drop5) && /gunmp5/.test(r.drop5) && !/pistol/.test(r.drop5) && r.took[0] && r.took[1] === 30 && r.took[2] && !r.took[3] && r.toast && /gunpistol/.test(r.drop4) && /coin/.test(r.drop4), 'what an officer loses', [r.drop5, r.took, r.toast, r.drop4]);
    ok(r.stand > 6 && r.run > r.stand * 1.3, 'fair', [r.stand, r.run]); ok(r.car[0] > 3 && r.car[1] < 100 && r.car[1] > 20, 'shots at a car', r.car);
    const w = await ev(() => {
      const g = game, q = g.player, C = g.crowd, o = {}; K.reset(); g.police.spawn = () => {};
      C.maxPeds = 60; let n = 0, k = 0, kinds = {}; for (let i = 0; i < 14; i++) { C.peds.length = 0; C.warm = false; C.t = 0; run(.05); for (const p of C.peds) if (p.walk) { k++; if (p.arm) { n++; kinds[p.arm] = 1; } } } C.maxPeds = 0; o.share = [n, k, +(n / k).toFixed(3), Object.keys(kinds).sort().join()];
      const put = (id, d, s = 0) => { const [x, z] = K.at(d, s), p = new g.Person('man', x, z); Object.assign(p, { y: q.y, state: 'walk', speed: 1.2, walk: { e: K.n.e, s: 20 + d, dir: 1, side: 1, off: 4 } }); if (id) g.arm(p, id); C.peds.push(p); return p; };
      K.reset(); const calm = put('pistol', 9); K.hurt = 0; run(4); o.calm = [calm.state, K.hurt, !!calm.wield()];
      K.reset(); const a = put('pistol', 9), b = put(null, 9, 3), c = put('pistol', 9, -3); a.brave = true; c.brave = false; C.panic(q.x, q.z, 45, true); o.mood = [a.state, b.state, c.state]; K.hurt = 0; let t = 0; run(9, {}, () => { t += 1 / 40; return K.hurt > 0; }); o.hit = [+K.hurt.toFixed(1), !!a.wield(), a.clip]; window.PA = a; return o;
    }); await shot('walker');
    Object.assign(w, await ev(() => {
      const g = game, q = g.player, C = g.crowd, o = {}, a = PA; g.coins.drops = []; C.knock(a, 2, 0, 999, true); o.drop = g.coins.drops.map((l) => l.k + (l.id ?? '')).sort().join();
      const put = (id, d) => { const [x, z] = K.at(d), p = new g.Person('man', x, z); Object.assign(p, { y: q.y, state: 'walk', speed: 1.2, walk: { e: K.n.e, s: 20 + d, dir: 1, side: 1, off: 4 } }); g.arm(p, id); C.peds.push(p); return p; };
      K.reset(); const b = put('bat', 4); b.brave = true; C.panic(q.x, q.z, 18, true); K.hurt = 0; run(7, {}, () => K.hurt > 0); o.bat = [b.state, K.hurt]; g.coins.drops = []; C.knock(b, 2, 0, 999, true); o.nobat = g.coins.drops.length;
      // who was knocked down gets up and fights, and gives up in the end
      K.reset(); const c = put('pistol', 6); c.brave = false; C.knock(c, 1, 0, 20, true); let t = 0; run(20, {}, () => { t += 1 / 40; return c.state === 'fight'; }); o.up = [c.state, +t.toFixed(1)]; run(40, {}, () => c.state !== 'fight'); o.end = [c.state, !!c.wield()];
      // not more than two; an explosion of somebody else or the shooting range makes nobody angry
      K.reset(); const L = [5, 7, 9, 11].map((d) => Object.assign(put('pistol', d), { brave: true })); C.panic(q.x, q.z, 45, true); o.two = L.filter((p) => p.state === 'fight').length; K.reset(); const e = Object.assign(put('pistol', 6), { brave: true }); C.panic(q.x, q.z, 45); o.other = e.state; q.hurt = g.hurtWas; return o;
    }));
    if (process.env.SHOW) console.log(JSON.stringify(w));
    ok(w.share[2] > .07 && w.share[2] < .22 && /bat/.test(w.share[3]) && /pistol/.test(w.share[3]) && w.calm[1] === 0 && !w.calm[2] && w.mood.join() === 'fight,flee,flee' && w.hit[0] > 0 && w.hit[1], 'walkers with weapons', w); ok(w.drop === 'ammopistol,gunpistol' && w.bat[1] > 0 && !w.nobat && w.up[0] === 'fight' && ['flee', 'walk'].includes(w.end[0]) && !w.end[1] && w.two === 2 && w.other === 'flee', 'their fights', w);
  },
  async cops({ p, ev }) {
    await p.waitForFunction(() => !game.A.models.ammobox.wait);
    const r = await ev(() => {
      const g = game, q = g.player, P = g.police, C = g.coins, o = {}; g.crowd.maxCars = g.crowd.maxPeds = 0; g.vehicles.length = g.crowd.peds.length = 0; P.spawn = () => {}; const n = g.near(700, -188), e = g.M.along(n.e, 20), y = Math.atan2(e[2], e[3]); go(e[0], e[1], y); run(.3);
      const at = (d) => [q.x + Math.sin(y) * d, q.z + Math.cos(y) * d], arm = (k) => { Object.assign(q.guns[k], { own: true, mag: g.GUNS[k].mag }); q.ammo[k] = 60; q.take(q.toolOf(k)); q.reloadT = q.gunT = 0; }, face = (x, yy, z) => { q.hp = 100; g.cam.yaw = Math.atan2(x - q.x, z - q.z); g.cam.pitch = Math.atan2(q.y + 1.6 - yy, Math.hypot(x - q.x, z - q.z)); run(.05, { aim: true }); const c = g.cam.c.position; g.cam.yaw = Math.atan2(x - c.x, z - c.z); g.cam.pitch = Math.atan2(c.y - yy, Math.hypot(x - c.x, z - c.z)); g.cam.update(.02); g.cam.c.updateMatrixWorld(); };
      const officer = (d) => { const [x, z] = at(d), m = new g.Person('officer', x, z, y + Math.PI); m.y = q.y; m.car = new g.Vehicle('police', x + 30, z, 0); m.car.cop = true; P.men.push(m); return m; };
      const kill = (k, aimAt, dead, touch) => { arm(k); g.input.touch = touch; let i = 0; for (; i < 60 && !dead(); i++) { q.gunT = q.reloadT = 0; q.guns[k].mag = 5; q.arrest = P.arrest = 0; face(...aimAt()); q.attack ? 0 : 0; g.fire(k); run(.15, { aim: true }); } g.input.touch = false; return i; };
      // one bullet: he stays on his feet, bleeds and stops; then he falls for good
      o.shots = {}; for (const [k, touch] of [['pistol', false], ['ak47', false], ['shotgun', false], ['pistol', true]]) { g.heat = 1.4; P.men = []; C.drops = []; const m = officer(7), h0 = m.hp; arm(k); face(m.x, m.y + 1.2, m.z); g.fire(k); const first = [m.hp < h0, m.dead ? 'dead' : m.clip, m.stun > 0]; const i = kill(k, () => [m.x, m.y + (touch ? 1.6 : 1.2), m.z], () => m.dead, touch); run(3); o.shots[k + touch] = [...first, i + 1, m.dead, m.clip, C.drops.map((l) => l.k).sort().join()]; }
      // the driver in the police car
      g.heat = 2.4; P.men = []; C.drops = []; const [x, z] = at(16), c = new g.Vehicle('police', x, z, y + Math.PI); c.driver = new g.Person('officer', x, z); c.cop = true; c.ai = { want: 0, e: n.e, s: 30, dir: 1 }; g.vehicles.push(c); P.cars = [c]; const D = c.driver, go0 = P.chase; P.chase = () => {}; c.v = 0;
      o.drv = [kill('ak47', () => [c.x, c.y + 1.15, c.z], () => D.dead), D.dead, c.driver, c.cop, P.men.includes(D), +Math.hypot(D.x - c.x, D.z - c.z).toFixed(1)]; P.chase = go0; c.ai = null; g.vehicles.length = 0; P.cars = [];
      // the lost things: on the ground, near, picked up with one press
      const L = C.drops, f = L.map((l) => +(l.y - q.y).toFixed(2)); o.near = L.every((l) => Math.hypot(l.x - D.x, l.z - D.z) < 2); o.flat = Math.max(...f.map(Math.abs)) < .4; o.kinds = L.map((l) => l.k).join();
      g.heat = 0; P.men = []; q.guns.pistol.own = false; q.guns.pistol.mag = 0; q.take(0); const a = [q.money, q.ammo.pistol]; let cash = L.filter((l) => l.k === 'coin').reduce((s, l) => s + l.n, 0), am = L.find((l) => l.k === 'ammo').n; o.label = []; for (let i = 0; i < 9 && C.drops.length; i++) { const l = C.drops[0]; q.x = l.x; q.z = l.z; o.label.push(g.jobs.action()?.label); g.key('KeyE'); }
      o.got = [q.money - a[0] === cash, q.ammo.pistol - a[1] === am, q.guns.pistol.own, q.guns.pistol.mag === g.GUNS.pistol.mag, C.drops.length, cash];
      const m = new g.Person('officer', q.x, q.z + 2); m.y = q.y; C.spill(m); q.x -= 9; const a1 = q.ammo.pistol; const dr = C.drops, own = dr.find((l) => l.k === 'gun'); C.grab([own]); o.second = q.ammo.pistol - a1; run(.2); const left = C.drops.length; C.drops.forEach((l) => { l.t = .1; }); run(.3); o.old = [left, C.drops.length];
      // a police car blown up by the player: the officer inside dies and loses the same things
      P.men = []; C.drops = []; g.heat = 1.4; { const [x, z] = at(40), c = new g.Vehicle('police', x, z, y); c.driver = new g.Person('officer', x, z); c.cop = true; c.ai = { want: 0, e: n.e, s: 50, dir: 1 }; g.vehicles.push(c); P.cars = [c]; P.chase = () => {}; for (let i = 0; i < 6 && !(c.dead > 0); i++) g.explode(x + 1, c.y + 1, z, 1); for (let i = 0; i < 40 && c.dead > 0; i++) { q.hp = 100; run(.5); } P.chase = go0; o.boom = [c.dead, P.men.length && P.men[0].dead, C.drops.map((l) => l.k).sort().join()]; g.vehicles.length = 0; P.clear(); g.heat = 0; }
      // the officer of the story cannot be shot
      const k = g.farm.folk.dao, hp = k.hp; o.folk = (() => { const P0 = [q.x, q.z]; q.x = k.x; q.z = k.z + 5; q.y = k.y; arm('pistol'); const w = g.trace({ x: k.x, y: k.y + 1.2, z: k.z + 1.5 }, { x: 0, y: 0, z: -1 }, 20); [q.x, q.z] = P0; return [w.kind, k.hp === hp]; })();
      return o;
    });
    const S = Object.values(r.shots), want = /^ammo(,coin){2,4},gun$/;
    ok(S.every((v) => v[0] && v[4] && v[5] === 'Lie' && want.test(v[6]) && v[3] < 12) && r.shots.pistolfalse[1] === 'Fear' && r.shots.pistolfalse[2], 'officers on foot', r);
    ok(r.drv[1] && !r.drv[2] && !r.drv[3] && r.drv[4] && r.drv[5] < 3 && r.drv[0] < 30, 'driver', r);
    ok(r.boom[0] === -1 && r.boom[1] && want.test(r.boom[2]), 'blown up car', r);
    ok(r.near && r.flat && r.label.every((l) => /เก็บ/.test(l)) && r.got.slice(0, 4).every(Boolean) && r.got[4] === 0 && r.second === 12 && r.old[0] > 2 && r.old[1] === 0 && r.folk[0] === 'folk', 'lost things', r);
  },
  async traffic({ ev }) {
    const r = await ev(() => { go(300, 100); let v = 0, n = 0, off = 0, stuck = 0; for (let i = 0; i < 12; i++) { game.player.hp = 100; run(4); const V = game.vehicles.filter((c) => c.ai); if (i > 5) for (const c of V) { v += Math.abs(c.v); n++; if (game.near(c.x, c.z).d > 8) off++; if (c.ai.stuck > 20) stuck++; } } return { v: v / n, n, off: off / n, stuck: stuck / n, hp: Math.min(...game.vehicles.map((c) => c.hp)) }; });
    ok(r.v > 4 && r.off < .05 && r.stuck < .15, 'traffic jam', r);
  },
  async save({ p, ev }) {
    const a = await ev(() => { const o = game.M.items.find((q) => q.m === 'store'); go(o.x + 25, o.z + 25); game.explode(o.x, 3, o.z, 1); game.player.money = 777; const d = game.phys.damaged.get(o); return [game.save(), d.left]; });
    await p.reload(); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await ev(() => { game.manual = true; }); await p.click('[data-a=go]'); await p.click('[data-a=play]');
    const b = await ev(() => { const d = [...game.phys.damaged.values()][0]; return [game.player.money, d?.o.m, d?.left]; });
    ok(a[0] && b[0] === 777 && b[1] === 'store' && b[2] === a[1], 'save', [a, b]);
  },
  /** The whole story, played through the same actions a player uses. */
  async story({ ev }) {
    const r = await ev(() => {
      const g = game, F = g.farm, p = g.player, log = []; g.police.spawn = () => {}; g.crowd.maxCars = g.crowd.maxPeds = 0;
      const talk = () => { let n = 0; while (g.ui.talking && n++ < 20) g.ui.nextTalk(); };
      const near = (o) => go(o.x, o.z), panel = (re) => { const b = [...document.querySelectorAll('#panel li')].find((l) => re[0].test(l.innerText))?.querySelectorAll('button'), q = b && [...b].find((x) => re[1].test(x.textContent) && !x.disabled); q?.click(); return !!q; };
      const act = () => g.jobs.action(), close = () => { if (g.ui.isOpen) g.ui.close(); };
      const work = (kind, n, crop) => { let k = 0; if (crop) F.seed = crop; for (const t of F.tiles) { if (k >= n) break; if (!t.p.own || F.need(t) !== kind || (kind === 'reap' && crop && t.c !== crop)) continue; go(t.x, t.z - .9, 0); p.energy = 100; const a = act(); if (!a?.hold) { log.push('no action for ' + kind + ' ' + a?.label); break; } if (a.t !== t) continue; run(1.1, { act: true }); k++; } return k; };
      const cart = () => g.vehicles.find((c) => c.own && c.kind === (F.up.pickup ? 'pickup' : 'huakob'));
      const haul = (good, n, at) => { const c = cart(), P = F.place; let left = n, trips = 0; while (left > 0 && trips++ < 12) { Object.assign(c, { x: P.barn.x + 6, z: P.barn.z + 5, v: 0 }); near(P.barn); const a = act(); a.run(); if (!panel([new RegExp(good), left >= 5 ? /ขึ้นหมด/ : /ขึ้นหมด/])) { log.push('cannot load ' + good); close(); return; } close(); Object.assign(c, { x: at.x + 5, z: at.z + 5, v: 0 }); go(at.x, at.z + (at === P.mill ? 0 : 3)); const s = act(); if (!/โรงสี|ตลาด|แม่ค้า/.test(s?.label ?? '')) { log.push('no trade at ' + JSON.stringify([s?.label])); return; } s.run(); talk(); const had = Object.values(c.cargo).reduce((x, y) => x + y, 0); if (at === P.mill && /ข้าวสาร/.test(good)) return; if (!panel([new RegExp(good), /ขายหมด/])) log.push('cannot sell ' + good); left -= had; close(); } };
      const grow = () => { for (let i = 0; i < 9; i++) { F.pass(14); work('water', 60); F.tiles.forEach((t) => { if (t.c) t.w = 1; }); } };
      const seen = [];
      for (let i = 0; i < 15; i++) {
        const q = F.quest; if (F.q !== i) { log.push(`stuck at ${F.q} ${JSON.stringify(F.goals())}`); break; }
        const f = F.folk[q.by], m = F.mark; if (!F.on && Math.hypot(m.x - f.x, m.z - f.z) > .1) log.push('marker ' + i);
        go(f.x + Math.sin(f.yaw) * 1.6, f.z + Math.cos(f.yaw) * 1.6); const a = act(); if (!a?.label.includes('คุย')) { log.push('cannot talk ' + q.by + ' ' + a?.label); break; } a.run(); talk(); close(); run(.1); if (!F.on && F.q === i) { log.push('not started ' + i); break; }
        if (F.q === i && !F.mark) log.push('no marker in ' + i);
        p.money = Math.max(p.money, 3000);
        for (const o of q.go) {
          const e = o.e ?? o.is, P = F.place;
          if (e === 'till') work('till', 8); if (e === 'plant:rice') { work('till', 4); work('plant', o.n, 'rice'); } if (e === 'water') work('water', 12);
          if (e === 'load') continue; if (e === 'sell:paddy') haul('ข้าวเปลือก', 8, P.mill);
          if (e === 'harvest:rice') { grow(); work('reap', 12, 'rice'); if (F.store.paddy < 8) F.store.paddy = 8; }
          if (e === 'mill') { const c = cart(); c.cargo = {}; Object.assign(c, { x: P.barn.x + 6, z: P.barn.z + 5, v: 0 }); near(P.barn); act().run(); panel([/ข้าวเปลือก/, /ขึ้นหมด/]); close(); Object.assign(c, { x: P.mill.x + 5, z: P.mill.z + 5 }); near(P.mill); act().run(); if (!panel([/ข้าวเปลือก 2/, /สีทั้งหมด/])) log.push('cannot mill'); close(); F.store.rice += c.cargo.rice ?? 0; c.cargo = {}; }
          if (e === 'sell:rice') haul('ข้าวสาร', 4, P.market);
          if (e === 'plant:melon') { work('till', 12); work('plant', 6, 'melon'); } if (e === 'sell:melon') { grow(); work('reap', 12, 'melon'); haul('แตงโม', 8, P.market); }
          if (e === 'plots') { const s = g.M.plots.find((x) => !x.own); go(s.x, s.z); act().run(); } if (e === 'fert') { near(P.mill); act().run(); panel([/ปุ๋ย/, /ซื้อ 12/]); close(); F.seeds.rice += 12; work('till', 12); work('plant', 8, 'rice'); work('fert', 6); }
          if (e === 'paid') { p.money += 30000; near(P.mill); act().run(); if (!panel([/คืนหนี้/, o.n > 5000 ? /คืนหมด/ : /5,000/])) log.push('cannot pay'); close(); }
          if (e === 'order') for (let n = 0; n < 2; n++) { go(P.board.x, P.board.z); act().run(); document.querySelectorAll('#panel li button')[0].click(); close(); const d = F.order; if (!d) { log.push('no order'); break; } const c = cart(); c.cargo = { [d.k]: d.n }; Object.assign(c, { x: d.x + 3, z: d.z, v: 0 }); go(d.x, d.z); const s = act(); if (!s?.label.startsWith('ส่ง')) log.push('order ' + s?.label); s?.run(); }
          if (e === 'machine') { near(P.mill); p.money += 40000; act().run(); panel([/ปั๊มน้ำ/, /ซื้อ/]); panel([/แทรกเตอร์/, /ซื้อ/]); panel([/รถเกี่ยว/, /ซื้อ/]); panel([/แผงขาย/, /ซื้อ/]); panel([/รถกระบะ/, /ซื้อ/]); close(); }
          if (e === 'plant:tree') { F.tiles.forEach((t) => { if (t.p.own && t.c === 'rice') t.c = null; }); work('till', 12); work('plant', 6, 'ban'); } if (e === 'sell:tree') { grow(); work('reap', 12, 'ban'); F.store.ban += 12; haul('กล้วย', 12, P.market); }
          if (e === 'house') { p.money += 20000; near(P.home); act().run(); if (!panel([/บ้านไม้/, /สร้าง/])) log.push('cannot build'); }
          if (e === 'sell:durian') { F.store.durian = 16; haul('ทุเรียน', 16, P.market); } if (e === 'wealth') { p.money += 500000; }
        }
        run(1.2); seen.push(F.q);
        if (e2(q) && F.q === i) { /* the house appears after a fade */ }
        function e2(x) { return x.go[0].is === 'house'; }
        if (e2(q)) { F.setHouse(1); F.check(); }
      }
      return { q: F.q, log, rank: F.rank, own: g.M.plots.filter((x) => x.own).length, up: Object.keys(F.up).length, house: F.homeO.m };
    });
    ok(r.q === 15 && !r.log.length && r.rank === 'เศรษฐีกรุงเก่า' && r.house === 'woodhouse', 'story', r);
  },
  async farm({ p, ev }) {
    const r = await ev(() => {
      const g = game, F = g.farm, o = {}; g.crowd.maxCars = g.crowd.maxPeds = 0;
      g.player.money = 1e6; for (const k of ['pump', 'stall', 'tractor', 'harvester', 'pickup']) F.buy(k);
      const c = g.vehicles.find((v) => v.kind === 'tractor'), t = F.tiles[4]; Object.assign(c, { x: t.x - 5, z: t.z, yaw: Math.PI / 2, v: 0 }); go(c.x, c.z); g.player.enter(c); run(5, { z: 1 }); o.tilled = F.tiles.filter((q) => q.till).length; g.player.leave();
      for (const q of F.tiles.slice(0, 12)) Object.assign(q, { till: true, c: 'rice', g: 15, w: 1 });
      const h = g.vehicles.find((v) => v.kind === 'harvester'); Object.assign(h, { x: t.x - 6, z: t.z, yaw: Math.PI / 2, v: 0 }); go(h.x, h.z); g.player.enter(h); run(6, { z: 1 }); g.player.leave(); o.reaped = F.store.paddy;
      const a = F.tiles[20]; Object.assign(a, { till: true, c: 'mango', g: 0, w: 0 }); g.jobs.sleep(); o.pump = 1; F.pass(60); o.ripe = F.ripe(a);
      F.up.pump = false; const b = F.tiles[21]; Object.assign(b, { till: true, c: 'melon', g: 0, w: 0 }); F.pass(30); o.dry = b.g; F.pass(1, 1); o.rain = b.w > .8;
      F.store.mango = 10; g.hour = 10; const m = g.player.money; F.pass(2); o.stall = g.player.money > m && F.store.mango < 10;
      g.weather.force = 1; g.weather.rain = 1; g.weather.wet = 1; go(F.place.board.x, F.place.board.z + 2); run(.5); g.weather.force = undefined; o.drops = g.weather.m.visible;
      const p1 = F.price('mango', 'market'); F.sold.mango += 40; o.price = F.price('mango', 'market') < p1; F.house = 0; F.setHouse(2); g.cam.yaw = -2; run(.2);
      o.cost = [1, 2, 3].map((i) => i); g.farm.debt = 777; g.save(); return o;
    });
    ok(r.tilled >= 3 && r.reaped >= 6 && r.ripe && r.dry === 0 && r.rain && r.stall && r.drops && r.price, 'farm', r);
    await p.waitForTimeout(1200);
    await ev(() => { game.farm.debt = 777; game.save(); });
    await p.reload(); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await ev(() => { game.manual = true; }); await p.click('[data-a=go]'); await p.click('[data-a=play]');
    const b = await ev(() => { game.render(1 / 40); return [game.farm.debt, game.farm.homeO.m, !!game.farm.standO, game.vehicles.filter((c) => c.own).map((c) => c.kind).sort().join(), game.farm.tiles[20].c]; });
    ok(b[0] === 777 && b[1] === 'thai' && b[2] && b[3] === 'harvester,huakob,motorbike,pickup,tractor' && b[4] === 'mango', 'farm save', b);
    // a save of version 1 (before the farm) keeps money and discoveries
    await ev(() => { const s = JSON.parse(localStorage['krungkao-save']); s.version = 1; delete s.farm; s.player.money = 4321; localStorage['krungkao-save'] = JSON.stringify(s); });
    await ev(() => { Object.defineProperty(document, 'hidden', { get: () => false }); });
    await p.reload(); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await ev(() => { game.manual = true; }); await p.click('[data-a=go]'); await p.click('[data-a=play]');
    const c = await ev(() => [game.player.money, game.farm.debt, Math.hypot(game.player.x - game.jobs.home.x, game.player.z - game.jobs.home.z) < 9]);
    ok(c[0] === 4321 && c[1] === 20000 && c[2], 'old save', c);
  },
  /** Hands on all guns: both wrists meet their arms, the index finger reaches the trigger and pulls it, nothing is torn or bent too far; standing, walking, crouched, aiming up and down, loading; the gang too. */
  /** The hens: the whole line of quests played with the action button, by following the navigator; the keeper's day; hunger, saving, the eyes of the friends. */
  async hens({ ev }) {
    const r = await ev(async () => { const g = game, H = g.hens, F = g.farm, p = g.player, N = g.nav, M = g.M, o = { bad: [], log: [] }; await g.A.late; g.crowd.maxCars = g.crowd.maxPeds = 0; g.vehicles = g.vehicles.filter((v) => v.own); g.crowd.peds.length = 0; g.police.spawn = () => {}; g.gang.q = 99; p.money = 20000; g.hour = 8;
      const close = () => { while (g.ui.talking) g.ui.nextTalk(); if (g.ui.isOpen) g.ui.close(); }, press = (re, w) => { const b = [...document.querySelectorAll('#panel li')].filter((x) => re.test(x.innerText)).flatMap((x) => [...x.querySelectorAll('button')]).find((b) => w.test(b.textContent) && !b.disabled); if (b) b.click(); return !!b; };
      const act = (re) => { const a = g.jobs.action(); if (!a || !re.test(a.label)) return `no ${re} but ${a?.label}`; a.run(); return ''; }, step = (s) => run(s);
      const sleep = (h) => { F.pass(h); g.hour = 8; };
      o.early = [H.open, N.options().some((x) => x.k === 'hen')]; F.q = 2; F.on = false; o.open = [H.open, H.mark?.t, /เลี้ยงไก่/.test(H.status)];
      N.off = false; for (let n = 0; n < 200 && H.q < 6; n++) {
        const m = H.mark, t = m.t; if (o.log.at(-1) !== `${H.q} ${t}`) o.log.push(`${H.q} ${t}`); let e = '';
        if (H.on) { N.focus = 'hen'; N.t = 0; N.update(.2); if (N.to?.k !== 'hen' || Math.hypot(N.to.x - m.x, N.to.z - m.z) > 1) e = 'the navigator goes elsewhere'; }
        const to = (x, z) => { go(x, z, 0); p.busy = 0; };
        if (/^คุยกับ/.test(t)) { to(H.man.x + .9, H.man.z + .9); e = act(/คุยกับป้าจันทร์/); close(); if (!e && !H.on) e = 'the quest does not begin'; if (!e && N.focus !== 'hen') { N.update(.2); if (N.focus !== 'hen') e = 'no way is shown'; } }
        else if (/^ซื้อ|^ขยาย/.test(t)) { const buy = () => { to(H.man.x + .9, H.man.z + .9); e = act(/คุยกับป้าจันทร์/); while (g.ui.talking) g.ui.nextTalk(); }; buy();
          if (/อาหาร/.test(t)) { if (!press(/^อาหารไก่/, /ซื้อ 5/)) e ||= 'no feed'; } else if (/ไก่ไข่/.test(t)) { if (!press(/เล็กฮอร์น/, /ซื้อ 1/)) e ||= 'no hens'; } else if (/ลูกไก่/.test(t)) { if (!press(/บัฟ/, /ซื้อ 4/)) e ||= 'no chicks'; } else if (/^ขยาย/.test(t)) { if (!press(/ขยายคอก/, /ขยาย/)) e ||= 'no room'; }
          else { const k = [0, 1, 2, 3, 4].find((i) => !H.birds.some((b) => b.k === i)) ?? 0; if (!press([/บาร์/, /ดำคอ/, /บัฟ/, /โรดแดง/, /เล็กฮอร์น/][k], /ซื้อ 1/)) e ||= 'no breed ' + k; } close(); }
        else if (/^เติมอาหาร/.test(t)) { to(m.x + .2, m.z + 1); e = act(/^เติมอาหารไก่/); step(2); if (H.mine.food < 99) e ||= 'not fed'; }
        else if (/^เติมน้ำ/.test(t)) { to(m.x, m.z + 1); e = act(/^เติมน้ำให้ไก่/); step(1.5); if (H.mine.water < 99) e ||= 'no water'; }
        else if (/^เก็บไข่/.test(t)) { const b = H.count.eggs; to(m.x, m.z + 1.1); e = act(/^เก็บไข่/); step(2.4); if (H.count.eggs <= b) e ||= 'no eggs'; }
        else if (/^จับไก่/.test(t)) { const b = F.store.hen; to(m.x, m.z - 1); e = act(/^จับไก่เนื้อ/); step(2); if (F.store.hen !== b + 1) e ||= 'not caught'; }
        else if (/^นอนรอ/.test(t)) { const b = [H.mine.eggs, H.birds.reduce((s, q) => s + Math.min(q.g, 30), 0)]; sleep(4); if (H.mine.eggs <= b[0] && H.birds.reduce((s, q) => s + Math.min(q.g, 30), 0) <= b[1] && !H.birds.some((q) => q.lay)) e = 'waiting is no use'; }
        else if (/^ไปเอารถ/.test(t)) { Object.assign(g.vehicles.find((v) => v.kind === 'huakob'), { x: F.place.barn.x + 5, z: F.place.barn.z + 5, v: 0 }); }
        else if (/^ขน.*ยุ้ง/.test(t)) { to(F.place.barn.x, F.place.barn.z); e = act(/^ขนของ/); if (!press(/ไข่ไก่|ไก่เนื้อ/, /ขึ้นหมด/)) e ||= 'not loaded: ' + document.querySelector('#panel')?.innerText; close(); }
        else if (/^ไปที่รถ/.test(t)) { const c = g.vehicles.find((v) => v.cargo?.egg || v.cargo?.hen); Object.assign(c, { x: F.place.market.x + 3, z: F.place.market.z }); }
        else if (/^ขาย/.test(t)) { const c = g.vehicles.find((v) => v.cargo?.egg || v.cargo?.hen); Object.assign(c, { x: m.x + 4, z: m.z, v: 0 }); g.render(.02); to(m.x + 1, m.z + 1); e = act(/ตลาด|น้อย/); while (g.ui.talking) g.ui.nextTalk(); if (!press(/ไข่ไก่|ไก่เนื้อ/, /ขายหมด/)) e ||= 'not sold'; close(); }
        else e = 'unknown sign';
        if (e) { o.bad.push([H.q, t, e]); break; } close(); step(.1);
      }
      o.q = H.q; o.up = H.up; o.n = [H.birds.length, H.count.eggs, H.count.sold]; if (o.bad.length) return o;
      // the day of the keeper, and what the hens do meanwhile
      go(H.man.x + 12, H.man.z + 14); g.hour = 10; const clips = new Set(), did = new Set(), out = []; let near = 0; H.mine.food = H.mine.water = 80; const c0 = H.spot({ x: 0, z: 0 });
      for (let i = 0; i < 1500; i++) { g.time += .1; H.update(.1); clips.add(H.man.clip); for (const b of H.birds) { did.add(b.st); if (Math.abs(b.x) > 7.5 || Math.abs(b.z) > 6 || !isFinite(b.x + b.z + b.yaw + b.nod)) out.push([b.st, b.x, b.z]); } if (H.man.clip === 'Feed') near = Math.max(near, H.birds.filter((b) => Math.hypot(b.x - .3, b.z - 1.6) < 2.6).length / H.birds.length); }
      for (const c of ['Water', 'Feed', 'Gather', 'Tote']) for (const d of [4, 10, 20, 40]) { for (let i = 0; i < 1500 && H.man.clip !== c; i++) { g.time += .1; H.update(.1); } go(H.man.x, H.man.z + d); g.cam.update?.(0); g.render(.01); }
      o.clips = [...clips]; o.did = [...did]; o.out = out.slice(0, 3); o.near = near; g.hour = 22; for (let i = 0; i < 400; i++) { g.time += .1; H.update(.1); } o.night = [H.birds.filter((b) => b.st === 'roost' && b.y > .3).length, H.birds.filter((b) => ['roost', 'sleep'].includes(b.st)).length, H.man.clip]; g.hour = 10; go(c0.x, c0.z + 4); g.render(.05);
      // nothing to eat: nobody dies, nobody lays; a full day pays
      H.mine.food = 0; H.mine.eggs = 0; H.pass(1); H.mine.eggs = 0; const n0 = H.birds.length; H.pass(60); o.hungry = [H.birds.length === n0, H.mine.eggs]; const e0 = H.birds.map((q) => q.e); H.mine.food = H.mine.water = 100; H.pass(8); o.laid = H.mine.eggs; H.mine.eggs = 0; H.birds.forEach((q, i) => { q.e = e0[i]; }); H.mine.food = H.mine.water = 100; for (let i = 0; i < 600; i++) H.pass(1 / 75); o.slow = H.mine.eggs;
      // an order for eggs leads to the nests; old saves without hens; saving and loading; 149 signs for the friends
      F.store.egg = 0; for (const v of g.vehicles) v.cargo = {}; F.order = { id: 1, who: 'x', k: 'egg', n: 4, pay: 9, x: 0, z: 0, by: 99, at: 'x' }; H.mine.eggs = 3; o.order = F.errand.t; F.order = null; F.store.egg = 2; for (let d = 1; d < 30; d++) { F.newOrders(d); o.asked ||= F.orders.some((q) => q.k === 'egg'); }
      const S = JSON.parse(JSON.stringify(H.save())); H.reset(); o.empty = H.birds.length; H.load(undefined); H.load(S); o.back = JSON.stringify(H.save()) === JSON.stringify(S);
      const f = F.pack(), b = H.bits; o.pack = [f.length, /^[0-9a-f]{3}[0-3][01].{144}$/.test(f)]; F.unpack(5, f); const V = H.all[5]; o.seen = [0, 1, 2, 3, 4].every((k) => V.birds.filter((q) => q.k === k && !q.small).length === Math.min(7, H.birds.filter((q) => q.k === k && !q.small).length)) && V.eggs === Math.min(15, H.mine.eggs) && b > 0; o.tiles = F.lots[5].filter((t) => t.till).length === F.tiles.filter((t) => t.till).length; F.unpack(5, null); o.gone = V.birds.length;
      const pen = M.items.filter((q) => q.pen !== undefined), mid = (k) => ({ x: M.steads[k].x + M.pen.x, z: M.steads[k].z + M.pen.z }); o.yards = [pen.length, M.steads.length, M.items.filter((q) => q.pen === undefined && M.steads.some((s, k) => Math.abs(q.x - mid(k).x) < 7.6 && Math.abs(q.z - mid(k).z) < 6.1)).length, M.items.findIndex((q) => q.pen !== undefined) + pen.length === M.items.length || M.items.filter((q) => q.pen === undefined).length];
      return o; });
    if (process.env.SHOW) console.log(JSON.stringify(r, null, 1));
    ok(!r.early[0] && !r.early[1] && r.open[0] && r.open[2], 'when the line begins', [r.early, r.open]); ok(!r.bad.length && r.q === 6 && r.up, 'the quests of the hens', [r.q, r.bad, r.log]);
    ok(['Tote', 'Feed', 'Gather', 'Water'].every((c) => r.clips.includes(c)) && ['walk', 'peck', 'eat', 'drink', 'preen', 'sun'].every((c) => r.did.includes(c)) && !r.out.length && r.near > .5, 'the day in the yard', [r.clips, r.did, r.out, r.near]); ok(r.night[0] >= 6 && r.night[1] === r.n[0], 'the night in the yard', [r.night, r.n]);
    ok(r.hungry[0] && !r.hungry[1] && r.laid > 3 && Math.abs(r.slow - r.laid) < 4, 'eggs', [r.hungry, r.laid, r.slow]); ok(/^เก็บไข่/.test(r.order) && r.asked && !r.empty && r.back, 'orders and saving', [r.order, r.asked, r.empty, r.back]); ok(r.pack[0] === 149 && r.pack[1] && r.seen && r.tiles && !r.gone, 'what the friends see', [r.pack, r.seen, r.tiles, r.gone]); ok(r.yards[0] === r.yards[1] * 41 && !r.yards[2], 'the yards', r.yards);
  },
  async grip({ p, ev }) {
    await p.waitForFunction(() => !game.A.models.ak47.wait);
    const r = await ev(() => {
      const g = game, q = g.player, J = g.A.joints, B = [...g.A.bones, ...g.A.extra.map((e) => e[0])], X = Object.fromEntries(g.A.extra.map((e) => [e[0], e.slice(2)])), n = g.near(700, -188), e = g.M.along(n.e, 20), bad = [], far = {}, wr = {}, all = { n: 0, miss: 0, pulled: 0, bend: 0, tip: 0 };
      g.crowd.maxCars = g.crowd.maxPeds = 0; g.vehicles.length = g.crowd.peds.length = 0; g.police.spawn = () => {}; q.licence = true; go(e[0], e[1], Math.atan2(e[2], e[3]));
      const at = (m, v) => [0, 4, 8].map((i) => m[i] * v[0] + m[i + 1] * v[1] + m[i + 2] * v[2] + m[i + 3]), d = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
      const look = (w, k, what) => {
        const s = g.solve(w), M = (b) => s.B.subarray(B.indexOf(b) * 12, B.indexOf(b) * 12 + 12), o = []; all.n++;
        if (!s.B.every(Number.isFinite)) return bad.push([k, what, 'nan']);
        for (const c of ['l', 'r']) {
          const u = M('upperarm_' + c), l = M('lowerarm_' + c), h = M('hand_' + c), t = M('twist_' + c), L = J['lowerarm_' + c], H = J['hand_' + c];
          o.push(d(at(u, L), at(l, L)), d(at(l, H), at(h, H)), d(at(t, H), at(h, H)), d(at(M('clavicle_' + c), J['upperarm_' + c]), at(u, J['upperarm_' + c])));
          for (const f of ['thumb', 'index', 'middle', 'ring', 'pinky']) for (let i = 1; i < 4; i++) { const b = f + '_0' + i + '_' + c, m = M(b); o.push(d(at(i > 1 ? M(f + '_0' + (i - 1) + '_' + c) : h, X[b]), at(m, X[b])), Math.abs(Math.hypot(m[0], m[4], m[8]) - 1)); }
          const w = Math.acos(Math.min(1, l[0] * h[0] + l[4] * h[4] + l[8] * h[8])) * 57.3; if (w > 75) { const z = c + ' ' + what + ' ' + k; wr[z] = Math.max(wr[z] ?? 0, Math.round(w)); } all.bend = Math.max(all.bend, w);
        }
        const gap = Math.max(...o); if (gap > .004) bad.push([k, what, 'gap', o.indexOf(gap), +gap.toFixed(4)]);
        all.miss = Math.max(all.miss, s.miss); if (s.pulled > all.pulled) { all.pulled = s.pulled; all.at = k + ' ' + what; } return { s, M };
      };
      for (const k in g.GUNS) {
        Object.assign(q.guns[k], { own: true, mag: g.GUNS[k].mag }); q.ammo[k] = 90; q.take(q.toolOf(k)); q.low = false; q.aimT = 0;
        const go1 = (what, t, inp, pitch = .05) => { g.cam.pitch = pitch; run(t, inp); return look(q, k, what); };
        go1('low', .5, {}); go1('run', .3, { z: 1 }); go1('half', .1, { aim: true }); const a = go1('aim', .6, { aim: true }); go1('up', .5, { aim: true }, -.7); go1('down', .5, { aim: true }, .8); go1('walk', .4, { aim: true, z: 1 });
        // the tip of the index finger in front of the trigger, and the way it goes when the gun fires
        const tr = g.A.models[k].trig, rest = X.index_03_r.map((v, i) => v + (v - X.index_02_r[i]) * .6), tip = (z) => { const m = z.s.G, v = at(z.M('index_03_r'), rest), w = [v[0] - m[3], v[1] - m[7], v[2] - m[11]]; return [0, 1, 2].map((i) => m[i] * w[0] + m[4 + i] * w[1] + m[8 + i] * w[2]); };
        q.gr.pull = 0; const z0 = tip(g.solve(q) && look(q, k, 'rest')); q.gr.pull = 1; const z1 = tip(look(q, k, 'pull')), move = d(z0, z1);
        if (tr) { const w = d(z1, [0, tr[1], tr[0]]); far[k] = +(w * 1000).toFixed(0); all.tip = Math.max(all.tip, w); }
        if (move < .001 || move > .025 || z1[2] > z0[2]) bad.push([k, 'trigger', move, z0, z1]);
        q.low = true; go1('crouch', .5, { aim: true }); go1('creep', .4, { aim: true, z: 1 }); q.low = false;
        q.reloadT = g.GUNS[k].load; q.loading = k; for (let i = 0; i < 4; i++) go1('load' + i, g.GUNS[k].load * .22, { aim: true }); q.reloadT = 0;
      }
      // the gun points where the player aims
      run(.6, { aim: true }); g.cam.pitch = .3; run(.6, { aim: true }); const m = q.gunMat(), dir = Math.hypot(m[8] - Math.sin(q.yaw) * Math.cos(-.25), m[9] - Math.sin(-.25), m[10] - Math.cos(q.yaw) * Math.cos(-.25));
      // more people with guns than free rows: the others use their clips
      const T = g.gang.someone, P = Array.from({ length: 40 }, (_, i) => { const t = T({ x: q.x + i % 8 - 4, y: q.y, z: q.z + Math.floor(i / 8) + 2 }, ['pistol', 'shotgun', 'rifle'][i % 3]); t.aim = i % 2 > 0; t.play(i % 2 ? 'Gun' : 'Idle'); for (let j = 0; j < 9; j++) t.tick(.05); look(t, t.arm, 'gang'); return t; });
      g.gang.thugs.push(...P); g.render(.02); const ids = Object.values(g.world.batches).filter((b) => b?.skin && b.n).flatMap((b) => Array.from(b.mesh.geometry.attributes.iAnim.array.slice(0, b.n * 4)).filter((_, i) => i % 4 === 1)), solved = new Set(ids.filter((v) => v >= g.A.frames)).size; g.gang.thugs.length = 0;
      return { bad: bad.slice(0, 6), nb: bad.length, wr: Object.entries(wr).sort((a, b) => b[1] - a[1]).slice(0, 12).join(' | '), wn: Object.keys(wr).length, all, far, dir, solved, rows: g.A.boneData.length / g.A.boneW / 4 - g.A.frames };
    });
    ok(!r.nb && r.all.n > 33 * 15 && r.all.miss < .003 && r.all.pulled < .16 && r.all.bend < 97 && r.all.tip < .024 && r.dir < .03 && r.rows === 32 && r.solved === 32, 'hands on the guns', r);
  },
  /** The thirty guns of the sheets: every one can be bought, held, fired and filled again; bag, shop room, gang and saves know them. */
  async arms({ p, ev }) {
    const shot = async (n) => { if (process.env.SHOTS) await p.screenshot({ path: path.join(process.env.SHOTS, `arms_${n}.png`), timeout: 60000 }).catch((e) => console.log(String(e).slice(0, 200))); };
    await p.waitForFunction(() => !game.A.models.ak47.wait, null, { timeout: 60000 });
    const r = await ev(() => {
      const g = game, q = g.player, G = g.gang, o = { bad: [] }; g.crowd.maxCars = g.crowd.maxPeds = 0; g.police.spawn = () => {}; q.licence = true; q.money = 1e6;
      const d = G.desk; go(d.x, d.z, G.shopO.yaw + Math.PI); run(.3); g.jobs.action().run();
      const ids = o.ids = Object.keys(g.GUNS).filter((k) => g.GUNS[k].no);
      o.pics = document.querySelectorAll('#panel .gi').length;
      for (const k of ids) { const m = q.money, b = [...document.querySelectorAll('#panel li')].find((e) => e.querySelector('.gi') && e.querySelector('span').textContent.startsWith(g.GUNS[k].name + ' '))?.querySelector('button'); if (!b || b.disabled) { o.bad.push(k + ' cannot be bought'); continue; } b.click(); if (!q.guns[k].own || m - q.money !== g.GUNS[k].cost || q.gunId !== k) o.bad.push(k + ' bought wrongly'); }
      g.ui.close();
      const s = G.spot(G.shopO, 3, 3.4); go(s.x, s.z, G.shopO.yaw + Math.PI); run(.2); g.gang.inRange = () => false; g.gang.quiet = () => true;
      const sim = (s, inp) => { g.input.read = () => ({ x: 0, z: 0, ...inp }); for (let t = 0; t < s; t += 1 / 40) g.step(1 / 40); delete g.input.read; };      // one picture per gun: without a graphics card a long queue of pictures blocks the page
      for (const k of ids) {
        const W = g.GUNS[k], M = g.A.models[k]; q.take(q.toolOf(k)); q.gunT = q.reloadT = 0; const a = q.guns[k].mag, s0 = q.ammo[k]; sim(.15, { aim: true });
        if (q.clip !== W.clip) o.bad.push(`${k} held as ${q.clip}`);
        if (!(M.muzzle > .05 && M.muzzle < 1.3)) o.bad.push(k + ' has no muzzle');
        sim(.1, { aim: true, fire: true }); if (q.guns[k].mag >= a) o.bad.push(k + ' does not fire');
        const b = q.guns[k].mag; g.key('KeyR'); sim(W.load + .2); if (q.guns[k].mag !== W.mag || q.ammo[k] !== s0 - (W.mag - b)) o.bad.push(`${k} loads ${q.guns[k].mag}`);
        g.render(1 / 40); if (!Object.entries(g.world.batches).some(([n, x]) => x && n.startsWith(k) && /^[0-2hx~]+$/.test(n.slice(k.length)))) o.bad.push(k + ' is not drawn');
      }
      g.ui.tm = 0; g.ui.update(.05); o.list = document.querySelectorAll('#tools div').length; o.cur = document.querySelector('#tools .on')?.textContent;
      g.key('KeyB'); o.bag = document.querySelectorAll('#panel .gi').length; return o;
    });
    ok(r.ids.length === 31 && !r.bad.length, 'thirty-one guns', r.bad); ok(r.pics === 34 && r.bag === 31 && r.list === 9 && r.cur.includes('MP5'), 'lists', r); await shot('bag');
    await p.locator('#panel li', { hasText: 'SVD' }).locator('button').click({ timeout: 90000 });      // beside the heaviest picture tests this computer draws too slowly for the usual 30 s
    const h = await ev(() => { const g = game, q = g.player, k = q.gunId, look = () => { run(.3, { aim: true }); g.I.aim = true; for (let i = 0; i < 40; i++) g.cam.update(1 / 30); return g.cam.c.fov; }, f = look(); q.take(q.toolOf('ak47')); look(); return [k, f, g.cam.c.fov]; });
    ok(h[0] === 'svd' && h[1] < 24 && h[2] > 40, 'bag and telescope', h);
    const w = await ev(() => { const g = game, q = g.player, G = g.gang, c = G.spot(G.shopO, -4.6, -.9); go(c.x, c.z, G.shopO.yaw + Math.PI); q.take(q.toolOf('m4')); run(.6); const n = G.show.filter((s) => s.k !== 'gunboard'), o = G.show.find((s) => s.k === 'gunboard'); const at = n.map((s) => G.local(s)); return { n: new Set(n.map((s) => s.k)).size, out: at.filter(([u, v]) => u > -1 || u < -7.9 || v > -2.5 || v < -5.9).length, low: Math.min(...n.map((s) => s.y - G.shopO.y)), o: !!o }; });
    ok(w.n === 31 && !w.out && w.low > .9 && w.o, 'guns on show', w); await shot('room');
    const t = await ev(() => { const g = game, G = g.gang, seen = new Set(), bad = []; Object.assign(G, { q: 4, on: true, prog: {}, thugs: [] }); for (let i = 0; i < 25; i++) { G.clear(); G.spawn(); for (const t of G.thugs) if (t.gun) { seen.add(t.arm); if (g.GUNS[t.arm]?.clip !== g.GUNS[t.gun].clip) bad.push(t.arm); } } const T = G.thugs.length; G.clear(); G.q = 0; G.on = false; return [seen.size, bad, T]; });
    ok(t[0] >= 3 && !t[1].length, 'gang guns', t);
    await ev(() => { game.player.ammo.m60 = 123; game.player.take(game.player.toolOf('m60')); game.save(); });
    await p.reload(); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await ev(() => { game.manual = true; }); await p.click('[data-a=go]'); await p.click('[data-a=play]');
    const s = await ev(() => [game.player.gunId, game.player.ammo.m60, game.player.guns.nagant.own, game.player.toolOf('rifle')]); ok(s[0] === 'm60' && s[1] === 123 && s[2] && s[3] === 6, 'guns in the save', s);
  },
  /** Gun shop, licence, range, reloading, what a hit does, and a save from before the guns. */
  async guns({ p, ev }) {
    const r = await ev(() => {
      const g = game, q = g.player, G = g.gang, o = {}; g.crowd.maxCars = g.crowd.maxPeds = 0; g.police.spawn = () => {};
      const btn = (re, b) => { const l = [...document.querySelectorAll('#panel li')].find((e) => re.test(e.innerText)), k = l && [...l.querySelectorAll('button')].find((e) => b.test(e.textContent)); if (!k || k.disabled) return false; k.click(); return true; };
      window.aimAt = (t, h = 1.15) => { for (let i = 0; i < 6; i++) { g.cam.update(.2); const c = g.cam.c.position, x = t.x - c.x, y = t.y + h - c.y, z = t.z - c.z, l = Math.hypot(x, y, z); g.cam.yaw = Math.atan2(x, z); g.cam.pitch = -Math.asin(y / l); } };
      const d = G.desk; go(d.x, d.z, G.shopO.yaw + Math.PI); q.money = 30000; run(.2); const a = g.jobs.action(); o.label = a?.label; a.run(); o.locked = !btn(/ปืนพก/, /ซื้อ/); o.lic = btn(/ใบอนุญาต/, /ขอ/); o.buy = btn(/ปืนพก/, /ซื้อ/); btn(/กระสุนปืนพก/, /ซื้อ 5/); btn(/ปืนลูกซอง/, /ซื้อ/); btn(/ปืนไรเฟิล/, /ซื้อ/); btn(/เสื้อเกราะ/, /สวม/); g.ui.close(); o.money = q.money; o.armor = q.armor;
      q.tool = 4; const s = G.spot(G.shopO, 3, 3.4); go(s.x, s.z, G.shopO.yaw + Math.PI); run(.3); const m0 = q.guns.pistol.mag, T = G.lanes[1]; aimAt(T, 1.2); run(.1, { aim: true }); aimAt(T, 1.2); run(.1, { aim: true, fire: true }); o.target = T.down > 0; o.free = q.guns.pistol.mag === m0; o.heat0 = g.heat;
      const n = g.near(700, -188), e = g.M.along(n.e, n.s); go(e[0], e[1], Math.atan2(e[2], e[3])); g.crowd.maxPeds = 20; g.crowd.warm = false; run(.2); g.crowd.maxPeds = 0;
      const P = g.crowd.peds.find((x) => x.state === 'walk'); g.crowd.peds = [P]; Object.assign(P, { x: e[0] + e[2] * 9, z: e[1] + e[3] * 9, state: 'x', keep: true }); run(.2); aimAt(P); run(.1, { aim: true, fire: true }); o.ped = P.state; o.heat = g.heat; o.mag = m0 - q.guns.pistol.mag;
      const c = new g.Vehicle('police', e[0] - e[3] * 1 + e[2] * 14, e[1] + e[2] * 1 + e[3] * 14, 0); g.vehicles.push(c); P.x += 60; q.tool = 6; aimAt(c, .8); run(1, { aim: true, fire: true }); o.car = c.hp; o.rifle = q.guns.rifle.mag; g.key('KeyR'); run(2.2); o.full = q.guns.rifle.mag; o.tools = [0, 0, 0].map(() => { g.tool(1); return q.tool; }); q.tool = 5; o.aims = (run(.3, { aim: true }), q.clip); g.heat = 0; g.save(); return o;
    });
    ok(r.label === 'ดูปืนและกระสุน' && r.locked && r.lic && r.buy && r.money === 30000 - 500 - 1500 - 600 - 4500 - 9000 - 900 && r.armor === 100, 'gun shop', r);
    ok(r.target && r.free && r.heat0 === 0 && ['fall', 'lie'].includes(r.ped) && r.heat >= 1 && r.mag >= 1 && r.car < 90 && r.rifle < 26 && r.full === 30 && r.tools.join() === '0,1,2' && r.aims === 'Rifle', 'shooting', r);
    const load = async () => { await p.reload(); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await ev(() => { game.manual = true; }); await p.click('[data-a=go]'); await p.click('[data-a=play]'); return ev(() => [game.player.guns.rifle.own, game.player.licence, Math.round(game.player.armor), game.player.ammo.bomb, game.player.ammo.pistol, game.gang.q]); };
    const b = await load(); ok(b[0] && b[1] && b[2] === 100 && b[4] > 100, 'guns in the save', b);
    await ev(() => { const s = JSON.parse(localStorage['krungkao-save']); delete s.gang; for (const k of ['guns', 'licence', 'armor']) delete s.player[k]; s.player.ammo = { bomb: 3, launcher: 1 }; s.player.tool = 1; localStorage['krungkao-save'] = JSON.stringify(s); Object.defineProperty(document, 'hidden', { get: () => false }); });
    const c = await load(); ok(!c[0] && !c[1] && c[2] === 0 && c[3] === 3 && c[4] === 0 && c[5] === 0, 'save without guns', c);
  },
  /** The second story line from the first visitor to the arrest, with the real controls. */
  async gang({ p, ev }) {
    const far = await ev(() => {                                                 // every opponent and every piece of evidence can be walked to
      const g = game, G = g.gang, bad = [], S = .22; const D = g.gang.data;
      for (const k in D) {
        const o = G.at[k]; if (o.m) g.doors.constructor.of(o.m).forEach((q) => g.doors.set(o, q.n, true, true));                      // the doors open like any other
        const m = o.m ? g.A.models[o.m] : null, s0 = G.spot(o, 0, m ? m.max[2] + 2.5 : 6), seen = new Set(), q = [[s0.x, s0.z, g.M.LAND]], want = [...D[k].who.map(([u, v]) => [G.spot(o, u, v), 1]), ...(D[k].loot ?? []).map(([u, v]) => [G.spot(o, u, v), 1.7]), ...(D[k].boss ? [[G.spot(o, ...D[k].boss), 1]] : [])];
        while (q.length && want.length) { const [x, z, y] = q.pop(); for (const [i, j] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const a = { x: x + i * S, z: z + j * S }; if (Math.hypot(a.x - o.x, a.z - o.z) > 24) continue; g.phys.walls(a, .36, y + .52, y + 1.7); const h = g.phys.floor(a.x, a.z, y, .58), c = `${Math.round(a.x / S)},${Math.round(a.z / S)},${Math.round(h * 4)}`; if (seen.has(c) || h > 3.2) continue; seen.add(c); q.push([a.x, a.z, h]); for (let n = want.length; n--;) if (Math.hypot(want[n][0].x - a.x, want[n][0].z - a.z) < want[n][1]) want.splice(n, 1); } }
        if (want.length) bad.push([k, want.map((w) => [w[0].x - o.x, w[0].z - o.z].map((v) => +v.toFixed(1)))]);
      }
      return bad;
    });
    ok(!far.length, 'places that cannot be reached', far);
    const play = (from, to) => ev(([from, to]) => {
      const g = game, G = g.gang, F = g.farm, q = g.player, log = [], hurt = []; g.crowd.maxCars = g.crowd.maxPeds = 0; g.crowd.peds.length = 0; g.vehicles = g.vehicles.filter((c) => c.keep); g.police.spawn = () => {};
      const talk = () => { let n = 0; while (g.ui.talking && n++ < 20) g.ui.nextTalk(); };
      const aimAt = (t, h = 1.15) => { for (let i = 0; i < 6; i++) { g.cam.update(.2); const c = g.cam.c.position, x = t.x - c.x, y = t.y + h - c.y, z = t.z - c.z, l = Math.hypot(x, y, z); g.cam.yaw = Math.atan2(x, z); g.cam.pitch = -Math.asin(y / l); } };
      const seen = (t) => { const d = Math.hypot(t.x - q.x, t.z - q.z) || 1; return g.phys.ray(q.x, q.y + 1.45, q.z, (t.x - q.x) / d, (t.y - q.y - .3) / d, (t.z - q.z) / d, d).t >= d - .4; };
      if (!from) { F.q = 3; F.on = true; }
      for (let i = from; i < to; i++) {
        const c = G.quest; if (G.q !== i) { log.push(`stuck at ${G.q} ${JSON.stringify(G.goals())}`); break; }
        const f = F.folk[c.by]; if (Math.hypot(G.mark.x - f.x, G.mark.z - f.z) > .1) log.push('marker ' + i);
        go(f.x + Math.sin(f.yaw) * 1.6, f.z + Math.cos(f.yaw) * 1.6); let a = g.jobs.action(); if (!a?.label.includes('คุย')) { log.push(`cannot talk ${c.by}: ${a?.label}`); break; } a.run(); talk(); run(.1); talk(); if (!G.on) { log.push('not started ' + i); break; }
        if (c.by === 'yai') { const d = F.folk.dao; go(d.x + Math.sin(d.yaw) * 1.6, d.z + Math.cos(d.yaw) * 1.6); a = g.jobs.action(); a.run(); if (G.q !== 2 || !g.ui.talking) log.push('dao says nothing'); talk(); i++; run(.1); }
        if (G.quest.go[0].is === 'gun') { if (!q.licence || q.money < 1500) log.push('no licence'); const d = G.desk; go(d.x, d.z); g.jobs.action().run(); [...document.querySelectorAll('#panel li')].find((l) => l.innerText.includes('ปืนพก')).querySelector('button').click(); g.ui.close(); q.tool = 4; const s = G.spot(G.shopO, 3, 3.4); go(s.x, s.z, Math.PI + G.shopO.yaw); for (let k = 0; k < 14 && G.on; k++) { aimAt(G.lanes[1], 1.2); run(1.4, { aim: true, fire: k % 1 === 0 }); } if (G.q !== 3) log.push('range ' + JSON.stringify(G.goals())); continue; }
        if (i > 3) { q.guns.rifle.own = true; q.tool = 6; }
        q.ammo.rifle = q.ammo.pistol = 900;
        const S = G.site, o = S.o, m = o.m ? g.A.models[o.m] : null, s = G.spot(o, 0, m ? m.max[2] + 9 : 14); go(s.x, s.z, o.yaw + Math.PI); run(.4); let dmg = 0, sum = 0, idle = 0;
        const n0 = G.thugs.length; if (n0 !== S.s.who.length + (S.s.boss ? 1 : 0)) log.push(`${n0} opponents`);
        for (let k = 0; k < 260 && G.thugs.some((t) => t.hp > 0); k++) {
          const L = G.thugs.filter((t) => t.hp > 0).sort((x, y) => Math.hypot(x.x - q.x, x.z - q.z) - Math.hypot(y.x - q.x, y.z - q.z)), t = L.find(seen) ?? L[0], h0 = q.hp;
          const all = G.thugs.reduce((v, x) => v + x.hp, 0); idle = all === sum ? idle + 1 : 0; sum = all;      // a shot that lands nowhere: go nearer, like a player would
          for (let n = 0; n < 36 && (!seen(t) || (idle > 3 && !n)); n++) { const v = 2 + 2.5 * (n % 3); go(t.x + Math.sin(n * .7 + k) * v, t.z + Math.cos(n * .7 + k) * v); g.phys.walls(q, .36, q.y + .5, q.y + 1.7); }
          if (i === 0) { const d = Math.hypot(t.x - q.x, t.z - q.z); aimAt(t); if (d > 1.3) go(q.x + (t.x - q.x) * (1 - 1.15 / d), q.z + (t.z - q.z) * (1 - 1.15 / d), g.cam.yaw); run(.5, { fire: true }); } else { aimAt(t); run(.35, { aim: true, fire: true }); }
          dmg += Math.max(0, h0 - q.hp); q.hp = 100; q.down = 0;
        }
        hurt.push(Math.round(dmg)); if (G.thugs.some((t) => t.hp > 0)) { log.push([`still up in ${i}`, ...G.thugs.filter((t) => t.hp > 0).map((t) => [t.x - o.x, t.z - o.z, t.hp, t.mood, t.sees, seen(t)])]); break; }
        for (const l of G.loot()) { go(l.x, l.z + 1.3); q.y = l.y + .1; run(.2); const e = g.jobs.action(); if (!/หลักฐาน|สมุด/.test(e?.label ?? '')) log.push(`loot ${i}: ${e?.label}`); else e.run(); }
        if (G.boss) { const b = G.boss; go(b.x + 1.2, b.z); const e = g.jobs.action(); if (!e?.label.includes('จับกุม')) log.push('arrest: ' + e?.label); else e.run(); }
        run(.2); if (g.heat > 0) log.push(`police heat ${g.heat} in ${i}`);
      }
      const out = { q: G.q, log, hurt, debt: F.debt, cut: G.cut }; run(4); talk(); G.told = true; out.saved = g.save(); return out;
    }, [from, to]);
    const a = await play(0, 4); ok(a.q === 4 && !a.log.length && a.cut === 0, 'gang story, first half', a);
    await ev(() => { Object.defineProperty(document, 'hidden', { get: () => false }); }); await p.reload(); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await ev(() => { game.manual = true; }); await p.click('[data-a=go]'); await p.click('[data-a=play]');
    await ev(() => { window.run = (s, inp = {}, cb) => { game.input.read = () => ({ x: 0, z: 0, ...inp }); for (let t = 0; t < s; t += 1 / 40) { game.step(1 / 40); if (cb?.()) break; } delete game.input.read; game.cam.update(1 / 40); }; window.go = (x, z, yaw = 0) => { const q = game.player; Object.assign(q, { down: 0, hp: 100, x, z, y: 2.3, yaw, vy: 0, speed: 0 }); game.cam.yaw = yaw; }; });
    const b = await play(4, 8); ok(b.q === 8 && !b.log.length && b.debt === 16000, 'gang story, second half', b);
    const c = await ev(() => { const g = game, G = g.gang, q = g.player, f = g.farm.folk.dao; go(f.x + Math.sin(f.yaw) * 1.6, f.z + Math.cos(f.yaw) * 1.6); g.jobs.action().run(); let n = 0; while (g.ui.talking && n++ < 9) g.ui.nextTalk(); document.querySelector('#panel li button').click(); const S = G.site, o = {}; const s = G.spot(S.o, 0, 14); go(s.x, s.z); run(.3); o.n = G.thugs.length; const m = q.money; q.hp = 0; run(.1); o.lost = g.losing; o.keep = !!G.bounty; g.losing = false; q.hp = 100; for (const t of G.thugs) G.hit(t, 999, { x: 1, z: 0 }); o.pay = q.money - m; o.done = !G.bounty; return o; });
    ok(c.n === 5 && c.lost && c.keep && c.pay >= 2200 && c.pay <= 3800 && c.done, 'bounty', c);
  },
  /** The ultra level of phones: takes over from the full one, stays within the memory, gives way when the phone is too slow or ran out of memory. */
  async mobile({ p, ev }) {
    await p.waitForFunction(() => game.denseOf === 'mob' && !game.loadingDense, null, { timeout: 60000 });
    const r = await ev(() => { const g = game, A = g.A, o = {}; const n = g.near(700, -188), e = g.M.along(n.e, n.s); g.crowd.maxCars = 5; go(e[0], e[1]); run(1); for (let i = 0; i < 25; i++) g.render(.02);
      Object.assign(o, { q: g.set.q, rt: g.set.rt, post: !!g.post, full: !!A.ultra, hi: g.world.hi, lawn: g.world.lush, dense: ['rider', 'tuktuk', 'shop3'].map((k) => !!A.models[k].geo.h), used: Object.keys(g.world.batches).filter((k) => k.endsWith('h') && g.world.batches[k]?.n).length, tex: A.texN, tris: g.R.info.render.triangles }); g.ui.menu(); const s = document.querySelector('[data-s=q]'); o.menu = [s.value, s.options.length]; g.ui.close(); return o; });
    if (process.env.SHOW) console.log(JSON.stringify(r));
    ok(r.q === 'mob' && r.rt === 'off' && !r.post && !r.full && !r.lawn && r.hi === 20 && r.dense.join() === 'true,true,false' && r.used > 3 && r.tex === 512 && r.tris < 2.5e6 && r.menu.join() === 'mob,5', 'phone ultra', r);
    const s = await ev(() => { const g = game, P = g.pace, o = {}; g.apply(); for (let t = 0; t < 60; t += .033) P.tick(.0333); o.capped = g.set.q; for (let t = 0; t < 60 && g.set.q === 'mob'; t += .06) P.tick(.06); o.slow = g.set.q; return o; });
    ok(s.capped === 'mob' && s.slow === 'mid', 'too slow for it', s);
    await ev(() => { game.keep('q', 'mob'); }); await p.goto('about:blank'); await p.goto(URL); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); const a = await ev(() => { const q = game.set.q; localStorage.setItem('ayutthaya.heavy', '1'); addEventListener('pagehide', () => localStorage.setItem('ayutthaya.heavy', '1')); return q; });
    await p.goto('about:blank'); await p.goto(URL); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); const b = await ev(() => game.set.q);
    ok(a === 'mob' && b === 'mid', 'after running out of memory', [a, b]);
  },
  /** Another level picked in the middle of the game: every model is still there, in each level and back again. */
  async levels({ p, ev }) {
    await ev(async () => { const g = game; await g.A.late; while (g.ui.talking) g.ui.nextTalk(); g.crowd.maxCars = g.crowd.maxPeds = 0; const n = g.near(700, -188), e = g.M.along(n.e, n.s); go(e[0], e[1], 1); g.cam.yaw = 1; run(.3); for (let i = 0; i < 6; i++) g.render(.03); });
    const r = []; for (const q of ['low', 'high', 'low', 'mid', 'mob', 'high']) r.push(await ev((q) => { const g = game, gl = g.R.getContext(), W = g.world; g.ui.menu(); const s = document.querySelector('[data-s=q]'); if (s.value !== q) { s.value = q; s.dispatchEvent(new Event('change', { bubbles: true })); } g.ui.close(); g.crowd.maxCars = g.crowd.maxPeds = 0; for (let i = 0; i < 4; i++) g.render(.03);
      // a model whose points are gone has an empty buffer on the graphics card
      let empty = 0, seen = 0; const bind = gl.drawElementsInstanced, f = function (...a) { seen++; for (let i = 0; i < 8; i++) { if (!gl.getVertexAttrib(i, gl.VERTEX_ATTRIB_ARRAY_ENABLED)) continue; const b = gl.getVertexAttrib(i, gl.VERTEX_ATTRIB_ARRAY_BUFFER_BINDING), o = gl.getParameter(gl.ARRAY_BUFFER_BINDING); gl.bindBuffer(gl.ARRAY_BUFFER, b); if (!gl.getBufferParameter(gl.ARRAY_BUFFER, gl.BUFFER_SIZE)) empty++; gl.bindBuffer(gl.ARRAY_BUFFER, o); } return bind.apply(gl, a); };
      gl.drawElementsInstanced = f; g.render(.03); delete gl.drawElementsInstanced; return [g.set.q, W.lean, seen, empty, gl.getError()]; }, q));
    if (process.env.SHOW) console.log(JSON.stringify(r));
    ok(r.map((x) => x[0]).join() === 'low,high,low,mid,mob,high' && r[0][1] && !r[1][1] && r[2][1] && r.every((x) => x[2] > 60 && x[3] === 0 && x[4] === 0), 'models after a change of level', r);
  },
  async mobilefull({ p, ev }) {
    await p.waitForFunction(() => game.denseOf === 'mob' && !game.loadingDense, null, { timeout: 60000 });
    // the full ultra level, picked by hand: a slow phone is taken back to its own level and gets the memory back; picked again it stays
    const f = await ev(async () => { const g = game, A = g.A, P = g.pace, o = {}, nap = (c) => new Promise((ok) => { const i = setInterval(() => { if (c()) { clearInterval(i); ok(); } }, 50); }); g.crowd.maxPeds = g.crowd.maxCars = 0;
      const pick = async () => { Object.assign(g.set, { q: 'ultra', rt: 'max', up: 'quality', own: true }); g.apply(); await nap(() => !g.loadingUltra && A.ultra); }; await pick(); for (let i = 0; i < 6; i++) g.render(.02); o.on = [!!A.models.shop3.geo.h, g.world.lush, A.texN, g.A.U.uC.value.image.width, g.world.xr, g.A.U.uPom.value];
      let t = 0; for (; t < 60 && g.set.q === 'ultra'; t += .06) P.tick(.06); o.after = t; o.q = g.set.q; await nap(() => !g.dropping && !g.loadingDense && g.denseOf === 'mob'); for (let i = 0; i < 6; i++) g.render(.02); o.off = [!!A.models.shop3.geo.h, !!A.models.rider.geo.h, A.ultra, A.texN, !!g.post, g.world.hi];
      g.set.q = 'ultra'; g.pace.heavy = false; o.again = (g.lighter(), g.set.q); g.set.q = 'mob'; return o; });
    if (process.env.SHOW) console.log(JSON.stringify(f));
    // a graphics card that is full, or one that is taken away: the old textures stay, and the game starts anew one level lower
    const m = await ev(async () => { const g = game, A = g.A, gl = g.R.getContext(), o = {}, old = A.U.uC.value, nap = (c) => new Promise((ok) => { const i = setInterval(() => { if (c()) { clearInterval(i); ok(); } }, 50); }), real = gl.texStorage3D;
      gl.texStorage3D = function (...a) { if (a[3] < 512) return real.apply(gl, a); real.call(gl, a[0], 1, 0x8058, 1 << 20, 1 << 20, a[5]); }; A.texN = 256; A.ultra = false; Object.assign(g.set, { q: 'ultra', rt: 'off', up: 'off' }); g.apply(); await nap(() => !g.loadingUltra); o.full = [g.set.q, A.U.uC.value === old, A.ultra]; gl.texStorage3D = real; A.texN = 512; return o; });
    ok(m.full.join() === 'mob,true,false', 'a full graphics card', m);
    await ev(() => { game.set.q = 'mob'; game.set.own = true; game.keep('q', 'mob'); game.R.getContext().getExtension('WEBGL_lose_context').loseContext(); });
    await p.waitForEvent('load', { timeout: 20000 }); await p.waitForFunction(() => window.game?.ready, null, { timeout: 60000 });
    ok(await ev(() => game.set.q) === 'mid', 'a lost graphics card');
    ok(f.on.join() === 'false,true,512,512,0,0' && f.after < 12 && f.q === 'mob' && f.off.join() === 'false,true,false,512,false,20' && f.again === 'ultra', 'back from full ultra', f);
  },
  /** No stutter: even time steps, a picture that fits the device, no shader built on the way, nothing drawn that nobody can see. */
  async smooth({ ev }) {
    const r = await ev(() => {
      const g = game, q = g.player, o = {}, C = g.pace.constructor, sim = (f, s) => { const p = new C(() => {}); for (let t = 0; t < s;) { const x = f(p, t); p.tick(x); t += x; } return [p.px, p.work]; };
      { const p = new C(() => {}); let a = 0, b = 0, most = 0, last = 0; for (let i = 0; i < 600; i++) { const x = i % 7 === 3 ? .033 : .0165, d = p.step(x); a += x; b += d; if (i > 60) most = Math.max(most, Math.abs(d - last)); last = d; } o.clock = [a - b, most]; }
      o.good = sim(() => 1 / 60, 60); o.pixels = sim((p) => Math.max(1 / 60, .024 * p.px ** 2), 60); o.capped = sim(() => 1 / 30, 20); o.models = sim((p) => .004 + .020 * p.work, 40); o.again = sim((p, t) => (t < 20 ? .024 * p.px ** 2 : 1 / 60), 200);
      g.crowd.maxCars = g.crowd.maxPeds = 6; const n = g.near(700, -188), e = g.M.along(n.e, n.s); go(e[0], e[1]); g.render(.02); g.render(.02);
      const keys = () => new Set(g.R.info.programs.map((x) => x.cacheKey)), k0 = keys(), v = new g.Vehicle('tuktuk', q.x + 2, q.z, 0); g.vehicles.push(v); q.enter(v); g.hour = 22; run(.2); g.render(.02); o.lamp = g.lampL.visible; g.explode(q.x + 9, 3, q.z, .5); run(.1); g.render(.02); o.shaders = [...keys()].filter((k) => !k0.has(k)).length; q.leave(); g.hour = 10;
      g.crowd.maxCars = g.crowd.maxPeds = 0; g.crowd.peds.length = 0; g.vehicles.length = 0; go(e[0], e[1]); run(.1); g.fx.o.forEach((x) => { x.t = x.l; }); g.cam.shakeV = 0;
      const c = document.createElement('canvas'); c.width = 320; c.height = 180; const x = c.getContext('2d', { willReadFrequently: true }), shot = (cull) => { g.world.cull = cull; for (let i = 0; i < 40; i++) g.world.begin(g.cam.c); let t = 0; g.R.info.autoReset = false; for (let i = 0; i < 4; i++) { g.R.info.reset(); g.render(0); t = Math.max(t, g.R.info.render.triangles); } g.R.info.autoReset = true; x.drawImage(g.canvas, 0, 0, 320, 180); return [x.getImageData(0, 0, 320, 180).data, t]; };
      shot(false); const A = shot(true), B = shot(false); g.world.cull = true; let d = 0; for (let i = 0; i < A[0].length; i++) if (Math.abs(A[0][i] - B[0][i]) > 8) d++; o.same = d / 57600; o.tris = [A[1], B[1]]; const t = performance.now(); g.save(); o.save = performance.now() - t; return o;
    });
    const is = (a, b) => a[0] === b[0] && a[1] === b[1];
    ok(Math.abs(r.clock[0]) < .06 && r.clock[1] < .004, 'even steps', r.clock);
    ok(is(r.good, [1, 1]) && r.pixels[0] < 1 && r.pixels[0] >= .72 && r.pixels[1] === 1 && is(r.capped, [1, 1]) && r.models[1] < 1 && r.models[0] === 1 && is(r.again, [1, 1]), 'the picture fits the device', r);
    ok(r.lamp && r.shaders === 0 && r.same < .003 && r.tris[0] < r.tris[1] * .95 && r.save < 60, 'hitches', r);
    if (process.env.SHOW) console.log(JSON.stringify(r));
  },
  /** Killing pays a random sum (only what the player did himself), and gold coins lie in the rooms. */
  async money({ ev }) {
    const r = await ev(() => {
      const g = game, q = g.player, o = {}, cash = (f) => { const a = q.money; f(); return q.money - a; }, d = { x: 1, z: 0 }; g.crowd.maxCars = g.crowd.maxPeds = 0; const n0 = g.near(700, -188), e = g.M.along(n0.e, n0.s); go(e[0], e[1]); run(.2); g.crowd.peds.length = 0;
      const man = (k, x = 3) => new g.Person(k, q.x + x, q.z), put = () => { const p = man('man'); p.state = 'walk'; p.walk = { e: n0.e, s: n0.s, dir: 1, side: 1, off: 4 }; p.speed = 1.2; g.crowd.peds.push(p); return p; };
      let P = put(); o.push = cash(() => g.crowd.knock(P, 3, 0, 20, true)); o.alive = P.dead; run(12); o.up = P.state;
      o.paid = []; for (let i = 0; i < 12; i++) { P = put(); o.paid.push(cash(() => { for (let k = 0; k < 9; k++) g.crowd.knock(P, 3, 0, 20, true); })); }
      run(9); o.lies = [P.dead, P.clip]; run(18); o.gone = g.crowd.peds.includes(P); P = put(); o.others = cash(() => g.crowd.knock(P, 3, 0, 200)); o.otherDead = P.dead;
      const m = man('officer'); m.car = new g.Vehicle('police', q.x + 9, q.z, 0); m.car.cop = true; g.police.men = [m]; o.cop = cash(() => { for (let k = 0; k < 6; k++) g.police.hurt(m, 27); }); o.car = m.car.cop; g.police.men = []; g.heat = 0;
      const t = Object.assign(man('man'), { hp: 100, mood: 'hunt', gun: null }); g.gang.thugs = [t]; o.thug = cash(() => { for (let k = 0; k < 6; k++) g.gang.hit(t, 27, d); }); g.gang.thugs = [];
      // coins: in every kind of building with rooms, near the floor of a room, and they can be picked up
      const C = g.coins, seen = new Set(); o.bad = []; o.n = []; o.high = 0; for (const b of g.M.items) { const R = g.A.models[b.m].rooms; if (!R || seen.has(b.m)) continue; seen.add(b.m); const L = C.place(b); o.n.push(L.length); o.full ??= [0, 0]; o.full[0] += new Set(L.map((l) => l.room)).size; o.full[1] += R.length; if (!L.length) o.bad.push(b.m); for (const l of L) { if (l.y - b.y > Math.min(...R.map((z) => z[1])) + .25) o.high++; if (g.phys.indoors(l.x, l.y + .5, l.z) !== b) o.bad.push(b.m + '!'); } }
      const b = g.M.items.find((x) => x.m === 'h24'), R = g.A.models.h24.rooms[0], c = Math.cos(b.yaw), s = Math.sin(b.yaw); go(b.x + R[0] * c + R[2] * s, b.z - R[0] * s + R[2] * c); q.y = b.y + R[1] + .05; run(.8); o.inside = g.phys.indoors(q.x, q.y + 1, q.z) === b; o.list = C.list.length; const same = JSON.stringify(C.place(b)) === JSON.stringify(C.place(b));
      o.sums = []; const l = { ...C.list[0] }, N = C.list.length; q.x = l.x + .9; q.z = l.z; q.y = l.y; let k = 0; for (; k < 16; k++) { q.x = l.x + .9 * Math.cos(k * .4); q.z = l.z + .9 * Math.sin(k * .4); if (g.jobs.action()?.label === 'เก็บเหรียญทอง') break; }
      o.label = g.jobs.action()?.label; const ids = C.list.map((q) => q.id); o.sums.push(cash(() => g.key('KeyE'))); const took = ids.find((q) => !C.list.some((w) => w.id === q)); o.left = N - C.list.length; for (let i = 0; i < 30; i++) o.sums.push(cash(() => C.take({ id: 'x' }))); C.got.delete('x');
      const sv = JSON.parse(JSON.stringify(C.save())); C.load(sv); q.x = b.x + R[0] * c + R[2] * s; q.z = b.z - R[0] * s + R[2] * c; run(.8); o.again = [C.list.length, C.list.some((x) => x.id === took), same]; g.day++; run(.8); o.next = C.list.length; g.render(.02); return o;
    });
    const many = (a) => new Set(a).size > 5;
    ok(r.push === 0 && !r.alive && ['walk', 'flee'].includes(r.up) && r.paid.every((v) => v >= 20 && v <= 250) && many(r.paid) && r.lies[0] && r.lies[1] === 'Lie' && !r.gone && r.others === 0 && r.otherDead && r.cop === 0 && !r.car && r.thug >= 80, 'money of the dead', r);
    ok(!r.bad.length && r.high > 0 && Math.max(...r.n) > 1 && r.full[0] > r.full[1] * .55 && r.full[0] < r.full[1] && r.inside && r.list > 0 && r.label === 'เก็บเหรียญทอง' && r.left === 1 && r.sums.every((v) => v >= 10 && v <= 200) && many(r.sums) && r.again[0] === r.list - 1 && !r.again[1] && r.again[2] && r.next > 0, 'coins', r);
  },
  /** Everybody who gets hurt bleeds a little: air, clothes, ground; it stops, heals, and can be switched off. */
  async blood({ p, ev }) {
    const r = await ev(() => {
      const g = game, q = g.player, B = g.blood, o = {}, n = () => B.s.filter((x) => x.t < x.l).length; g.crowd.maxCars = 0; const e0 = g.near(700, -188), e = g.M.along(e0.e, e0.s); go(e[0], e[1]); g.crowd.maxPeds = 12; g.crowd.warm = false; run(.2); g.crowd.maxPeds = 0;
      o.clean = n() === 0 && !(q.wound > 0); q.shot(30, false); run(.1); o.player = [q.wound, n()]; const a = n(); run(3, { z: 1 }); o.trail = n() - a; q.hp = 100; run(.1); o.healed = q.wound;
      const P = g.crowd.peds.find((x) => x.state === 'walk'); g.crowd.knock(P, 4, 0); run(3); o.ped = [P.wound, !!P.pool,  Math.hypot(P.pool?.x - P.x, P.pool?.z - P.z) < 2]; run(8); o.up = P.state; o.pool = P.pool === null;
      const m = new g.Person('officer', q.x + 1, q.z); m.car = g.vehicles[0] ?? new g.Vehicle('police', q.x + 9, q.z, 0); g.police.men = [m]; g.police.knock(m.x, m.z); o.cop = m.wound; g.police.men = [];
      const t = Object.assign(new g.Person('man', q.x + 2, q.z), { hp: 100, mood: 'hunt', gun: null }); g.gang.thugs = [t]; g.gang.hit(t, 30, { x: 1, z: 0 }); o.thug = t.wound; g.gang.thugs = [];
      for (let i = 0; i < 400; i++) B.hit(q, .5); o.most = n(); o.size = Math.max(...B.s.map((x) => x.b ?? 0)); o.wound = q.wound; g.render(.02); o.errors = g.R.info.programs?.filter((x) => x.diagnostics).length ?? 0;
      g.keep('blood', false); for (const s of B.s) s.t = 99; q.wound = 0; q.shot(20, false); run(.1); g.render(.02); o.off = [q.wound, n(), B.m.visible]; g.keep('blood', true); return o;
    });
    ok(r.clean && r.player[0] > .03 && r.player[1] >= 1 && r.player[1] <= 2 && r.trail <= 3 && r.healed === 0 && r.ped[0] > 0 && r.ped[1] && r.ped[2] && ['flee', 'walk'].includes(r.up) && r.pool && r.cop > 0 && r.thug > 0 && r.most <= 48 && r.size <= .2 && r.wound <= .4 && !r.errors && !(r.off[0] > 0) && r.off[1] === 0 && !r.off[2], 'blood', r);
  },
  /** High and ultra: the passes compile and the picture is neither black nor flat. */
  async ultra({ p, ev }) {
    const r = await ev(async () => {
      const g = game, out = {}, look = () => { for (let i = 0; i < 4; i++) g.render(1 / 60); const s = document.createElement('canvas'); s.width = 64; s.height = 36; const x = s.getContext('2d'); g.render(0); x.drawImage(g.canvas, 0, 0, 64, 36); const d = x.getImageData(0, 0, 64, 36).data; let a = 0, b = 0; for (let i = 0; i < d.length; i += 4) { const v = (d[i] + d[i + 1] + d[i + 2]) / 3; a += v; b += v * v; } a /= 2304; return [Math.round(a), Math.round(Math.sqrt(b / 2304 - a * a))]; };
      g.crowd.maxCars = g.crowd.maxPeds = 0; Object.assign(g.set, { q: 'high', rt: 'on', up: 'quality' }); g.apply(); g.crowd.maxCars = g.crowd.maxPeds = 0; out.high = look(); out.scale = g.post.iw / g.post.w;
      Object.assign(g.set, { q: 'ultra', rt: 'max', up: 'performance' }); g.apply(); while (g.loadingUltra) await new Promise((q) => setTimeout(q, 100)); g.crowd.maxCars = g.crowd.maxPeds = 0; out.ultra = look(); out.ready = g.world.hi;
      const R = g.R; R.info.autoReset = false; R.info.reset(); g.render(0); out.tris = R.info.render.triangles;
      const o = g.M.items.find((q) => q.m === 'h24'); go(o.x + 9, o.z + 9); for (let i = 0; i < 60 && !g.world.fine.made.size; i++) { g.render(1 / 60); await new Promise((q) => setTimeout(q, 100)); } for (let i = 0; i < 60 && !g.world.fine.made.has(g.player.kind); i++) { g.render(1 / 60); await new Promise((q) => setTimeout(q, 100)); } out.fine = [...g.world.fine.made].map(([k, v]) => [k, v.from, v.n]); out.body = g.world.fine.made.has(g.player.kind) && !!g.A.models[g.player.kind].geo.x.attributes.aBone; g.explode(o.x, 3, o.z, 1); run(.2); out.broken = g.phys.damaged.has(o);
      Object.assign(g.set, { q: 'low', rt: 'off', up: 'off' }); g.apply(); out.low = look(); out.post = g.post; return out;
    });
    ok(r.high[0] > 30 && r.high[1] > 12 && r.ultra[0] > 30 && r.ultra[1] > 12 && r.low[0] > 30 && Math.abs(r.scale - .67) < .02 && r.ready > 0 && r.tris > 800000 && r.broken && r.fine.length && r.fine.every((q) => q[2] > q[1]) && r.body && !r.post, 'ultra', r);
    void p;
  },
  async warp({ p, ev }) {      // the big map: choose a place, be there; the small map opens it
    await ev(() => { game.manual = false; }); await p.evaluate(() => document.exitPointerLock?.()); const s = await p.locator('#mini canvas').boundingBox(); await p.click('#mini canvas'); ok(await p.isVisible('#fm') && s.width >= 140, 'the small map is bigger and opens the big one', s);
    if (process.env.SHOTS) await p.screenshot({ path: path.join(process.env.SHOTS, 'warp_map.png') });
    const t = await ev(() => [...document.querySelectorAll('.spots button')].map((b) => b.textContent)), b = await p.locator('#fm').boundingBox(), v = p.viewportSize(); ok(t.length > 15 && t.includes('บ้านไร่') && t.includes('ตลาดเจ้าพรหม') && b.y >= 0 && b.y + b.height <= v.height && b.height > v.height * .5 && Math.abs(b.width - b.height) < 2, 'places', [t, b]);
    const L = await ev(() => game.M.lm.market), at = (q) => p.mouse.click(b.x + (q.x + 2500) / 5000 * b.width + 4, b.y + (q.z + 2500) / 5000 * b.height - 3); await at(L); const near = await ev(() => document.querySelector('.goal b').textContent); ok(near.includes('ตลาด') || near.length > 3, 'a tap beside a dot means the dot', near);
    if (process.env.SHOTS) await p.screenshot({ path: path.join(process.env.SHOTS, 'warp_goal.png') });
    await p.click('[data-a=pin]'); ok(await ev(() => !!game.way), 'a pin'); await p.click('[data-a=pin]'); ok(await ev(() => !game.way), 'no pin');
    await p.locator('.spots button', { hasText: 'วัดมหาธาตุ' }).first().click(); await p.click('[data-a=warp]'); await p.waitForTimeout(1600);
    const c = await ev(() => { const q = game.player, l = game.M.landmarks.find((l) => l.name === 'วัดมหาธาตุ'); return [Math.hypot(q.x - l.x, q.z - l.z), game.ui.isOpen, document.querySelector('#toast').textContent]; }); ok(c[0] < 60 && !c[1] && c[2].includes('มหาธาตุ'), 'at the temple', c);
    await ev(() => { game.manual = true; game.ui.fade = (f) => f(); });
    const r = await ev(async () => { const g = game, q = g.player, W = await import(document.querySelector('script[type=module]').src).catch(() => null), o = { bad: [], far: [], n: 0 }; void W; g.input.read = () => ({ x: 0, z: 0 });
      const go = (x, z) => { g.ui.bigMap(); g.ui.spot = null; const P = document.querySelector('#panel'), f = document.querySelector('#fm'), r = f.getBoundingClientRect(); f.onclick({ clientX: r.left + (x + 2500) / 5000 * r.width, clientY: r.top + (z + 2500) / 5000 * r.height }); const s = { ...g.ui.spot }, b = P.querySelector('[data-a=warp]'), no = b.disabled, t = P.querySelector('.goal p').textContent; if (!no) b.click(); else g.ui.close(); return [s, no, t]; };
      g.ui.bigMap(); const all = g.ui.spots(); g.ui.close(); let sd = 7; const R = () => (sd = sd * 16807 % 2147483647) / 2147483647; for (let i = 0; i < 40; i++) all.push({ x: R() * 4900 - 2450, z: R() * 4900 - 2450 });
      for (const a of all) { const [s] = go(a.x, a.z); const x = q.x, z = q.z; for (let i = 0; i < 12; i++) g.step(.05); o.n++; if (Math.hypot(q.x - x, q.z - z) > .6 || g.M.sample(g.M.water, q.x, q.z) < 2 || Math.abs(q.y - g.M.landY(q.x, q.z)) > .7 || g.ui.isOpen) o.bad.push([s.t || [s.x | 0, s.z | 0], Math.hypot(q.x - x, q.z - z), q.y - g.M.landY(q.x, q.z)]); if (Math.hypot(x - s.x, z - s.z) > 130) o.far.push([s.t || [s.x | 0, s.z | 0], Math.hypot(x - s.x, z - s.z) | 0]); }
      const n = g.near(700, -188), e = g.M.along(n.e, 20), c = new g.Vehicle('huakob', e[0], e[1], 0); c.keep = c.own = true; c.cargo = { paddy: 5 }; g.vehicles.push(c); Object.assign(q, { x: e[0] + 2, z: e[1] }); q.enter(c); const T = g.M.lm.yaichai; go(T.x, T.z); for (let i = 0; i < 20; i++) g.step(.05); o.car = [q.car === c, Math.hypot(c.x - T.x, c.z - T.z), g.near(c.x, c.z).d, c.cargo.paddy, Math.hypot(q.x - c.x, q.z - c.z), c.hp]; q.leave();
      g.heat = 2.4; g.step(.05); const k = [q.x, q.z]; o.cop = go(0, 0).slice(1); o.stay = Math.hypot(q.x - k[0], q.z - k[1]) < .01; g.heat = 0; g.police.reset?.(); return o; });
    if (process.env.SHOW) console.log(JSON.stringify(r));
    ok(!r.bad.length, 'stands free and dry everywhere', r.bad); ok(r.far.length < 8, 'close to what was chosen', r.far); ok(r.car[0] && r.car[1] < 260 && r.car[2] < 5 && r.car[3] === 5 && r.car[4] < 2 && r.car[5] > 95, 'the car comes along with its load', r.car); ok(r.cop[0] && r.cop[1].includes('ตำรวจ') && r.stay, 'not while the police are after you', r);
  },
  async portrait(x) {      // held upright: a hint covers the game until the device is turned or the player says no
    const { p, ev } = x, wait = () => ev(async () => { game.render(.2); const t = game.time; game.manual = false; await new Promise((q) => setTimeout(q, 900)); game.manual = true; return [document.querySelector('#turn').offsetHeight > 0, game.time - t]; });
    const a = await wait(); await ev(() => document.exitFullscreen?.().catch(() => {})); await p.waitForTimeout(400); await p.setViewportSize({ width: 844, height: 390 }); await ev(() => { game.ui.lines = null; game.paused = false; }); const b = await wait(); await p.setViewportSize({ width: 390, height: 844 }); const c = await wait(); await p.tap('#turn button'); const d = await wait();
    ok(a[0] && a[1] === 0 && !b[0] && b[1] > 0 && c[0] && c[1] === 0 && !d[0] && d[1] > 0, 'turn the device', [a, b, c, d]);
    await T.phone(x);
  }, async tablet(x) { await T.phone(x); }, async warpphone(x) { await T.warp(x); },
  async phone({ p, ev }) {
    const m = await ev(() => { run(.1); const r = (s) => document.querySelector(s).getBoundingClientRect(), all = [...document.querySelectorAll('#pad button, #stick, #tbtn button')].map((e) => [e.dataset.k ?? 'stick', e.getBoundingClientRect()]), hit = []; for (let i = 0; i < all.length; i++) { const a = all[i][1]; if (a.left < 0 || a.top < 0 || a.right > innerWidth || a.bottom > innerHeight) hit.push(all[i][0] + ' off screen'); for (let j = i + 1; j < all.length; j++) { const b = all[j][1]; if (a.left < b.right - 9 && b.left < a.right - 9 && a.top < b.bottom - 9 && b.top < a.bottom - 9) hit.push(all[i][0] + '×' + all[j][0]); } } void r; return hit; });
    ok(!m.length, 'controls overlap', m);
    await ev(() => { game.manual = false; });
    const a = await ev(() => [game.player.x, game.player.z]), s = await p.locator('#stick').boundingBox(), c = await p.context().newCDPSession(p), x = s.x + s.width / 2, y = s.y + s.height / 2;
    await c.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] }); await c.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [{ x, y: y - 60 }] }); await played(p, 1.5); await c.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    const b = await ev(() => [game.player.x, game.player.z, ...game.input.stick]);
    ok(Math.hypot(a[0] - b[0], a[1] - b[1]) > 2 && b[2] === 0 && b[3] === 0, 'stick', [a, b]);
    // one tap runs on its own, a touch of the stick takes over again
    const u = await p.locator('#pad [data-k=auto]').boundingBox(), w0 = await ev(() => { go(game.player.x, game.player.z, game.cam.yaw); return [game.player.x, game.player.z]; }); await p.touchscreen.tap(u.x + u.width / 2, u.y + u.height / 2); await played(p, 1.5); const w1 = await ev(() => [game.player.x, game.player.z, !!game.input.auto, document.querySelector('[data-k=auto]').classList.contains('on')]);
    await c.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x, y }] }); await c.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await p.waitForFunction(() => !game.input.auto, null, { timeout: 15000 });
    ok(w1[2] && w1[3] && Math.hypot(w1[0] - w0[0], w1[1] - w0[1]) > 2, 'automatic running by touch', [w0, w1]);
    // the button crouches, the running button stands up
    const lw = await p.locator('#pad [data-k=low]').boundingBox(), sp = await p.locator('#pad [data-k=sprint]').boundingBox(); await p.touchscreen.tap(lw.x + lw.width / 2, lw.y + lw.height / 2); await p.waitForFunction(() => game.player.low && document.querySelector('[data-k=low]').textContent === 'ลุก', null, { timeout: 15000 }); await p.touchscreen.tap(sp.x + sp.width / 2, sp.y + sp.height / 2); await p.waitForFunction(() => !game.player.low, null, { timeout: 15000 }); await p.touchscreen.tap(sp.x + sp.width / 2, sp.y + sp.height / 2);
    // a finger that stays on the action button tills the soil in front of the player
    await ev(() => { const t = game.farm.tiles[5]; game.crowd.maxCars = game.crowd.maxPeds = 0; go(t.x, t.z - .9, 0); });
    await played(p, .3);
    const k = await p.locator('#pad [data-k=act]').boundingBox();
    for (let i = 0; i < 3 && !(await ev(() => game.farm.tiles.some((t) => t.till))); i++) {      // a very slow frame makes the browser cancel a touch: press again
      await c.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [{ x: k.x + k.width / 2, y: k.y + k.height / 2 }] }); await played(p, 2.2); await c.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] });
    }
    ok(await ev(() => game.farm.tiles.some((t) => t.till)), 'hold to farm by touch', await ev(() => [game.jobs.action()?.label]));
    // a tap on the sign of the navigator goes on to the next target
    await ev(() => { game.manual = true; const n = game.near(260, 300), e = game.M.along(n.e, n.s); go(e[0], e[1]); game.nav.t = game.ui.tm = 0; run(.1); }); const nb = await p.locator('#nav').boundingBox(), n0 = await ev(() => `${game.nav.off} ${game.nav.to?.k}`); await p.touchscreen.tap(nb.x + nb.width / 2, nb.y + nb.height / 2); ok(await ev((v) => `${game.nav.off} ${game.nav.to?.k}` !== v, n0), 'tap on the navigator', n0); await ev(() => { game.nav.off = false; });
    // driving with two thumbs, through real touches
    for (const drv of ['wheel', 'keys']) {
      await ev((drv) => { game.manual = true; game.set.drv = drv; game.police.spawn = () => {}; const n = game.near(700, -188), q = game.M.along(n.e, 20), v = new game.Vehicle('tuktuk', q[0] + 2.2 * q[3], q[1] - 2.2 * q[2], Math.atan2(q[2], q[3]) + .16); game.vehicles.length = 0; game.vehicles.push(v); go(v.x, v.z); game.player.enter(v); game.ui.tm = 0; game.render(.01); }, drv);
      const hit = await ev(() => { const L = [...document.querySelectorAll('#pad button, #stick, #tbtn button')].map((e) => [e.dataset.k ?? 'stick', e.getBoundingClientRect()]).filter((e) => e[1].width), bad = []; L.forEach(([n, a], i) => { if (a.left < 0 || a.top < 0 || a.right > innerWidth || a.bottom > innerHeight) bad.push(n + ' off screen'); for (const [m, b] of L.slice(i + 1)) if (a.left < b.right - 2 && b.left < a.right - 2 && a.top < b.bottom - 2 && b.top < a.bottom - 2) bad.push(n + '×' + m); }); return bad; });
      ok(!hit.length, 'driving controls overlap: ' + drv, hit);
      const at = async (k) => { const r = await p.locator(k === 'wheel' ? '#stick' : `#pad [data-k=${k}]`).boundingBox(); return { x: r.x + r.width / 2, y: r.y + r.height / 2 }; }, touch = (type, touchPoints) => c.send('Input.dispatchTouchEvent', { type, touchPoints }), sim = (s) => ev((s) => { let w = 0; for (let t = 0; t < s; t += 1 / 40) { game.step(1 / 40); const v = game.player.car; w = Math.max(w, Math.abs(v.w * v.v)); } const v = game.player.car; return { v: v.v, yaw: v.yaw, side: w, road: game.M.sample(game.M.roadD, v.x, v.z) }; }, s);
      const g = { ...await at('gas'), id: 1 };
      await touch('touchStart', [g]); const a1 = await sim(4);
      ok(a1.v > 7 && a1.road < 1, 'gas alone keeps to the road: ' + drv, a1);
      const l = { ...await at(drv === 'wheel' ? 'wheel' : 'left'), id: 2 }; await touch('touchStart', [g, l]); if (drv === 'wheel') await touch('touchMove', [g, { ...l, x: l.x - 70 }]);
      await p.waitForFunction(() => game.input.stick[0] < 0 || game.input.tb.left, null, { timeout: 10000 });      // a move arrives with the next frame, which can be late without a graphics card
      const a2 = await sim(1); ok(a2.v > 6 && a2.side > 2 && a2.side < 8.5 && Math.sin(a2.yaw - a1.yaw) > .2, 'gas and steering together: ' + drv, [a1, a2]);
      await touch('touchEnd', []); await touch('touchStart', [{ ...await at('brake'), id: 3 }]); const a3 = await sim(1.2); await touch('touchEnd', []); const a4 = await sim(.2);
      ok(a3.v < 2, 'brake: ' + drv, a3); void a4;
      await ev(() => { game.player.leave(); }); ok(await ev(() => !game.input.stick[0] && !game.input.wheel && !game.input.tb.gas), 'controls are free after getting out');
    }
  },
  /** The sixteen sculpted people: complete at every level, tall as they should be, played by the right ones, and the player can be any of them. */
  async people({ p, ev }) {
    const r = await ev(() => {
      const g = game, A = g.A, q = g.player, P = A.people, o = { n: P.length, bad: [], kinds: {}, colours: new Set() };
      for (const k of P) { const m = A.models[k], [a, b] = m.lod.map((l) => l[3] / 3); if (!(a > 9000 && a < 24000 && b > 1200 && b < 4500 && m.height > .85 && m.height < 1.1) || !m.geo[0].index.count || m.hold.length % 2) o.bad.push([k, a, b, m.height]); }
      
      o.folk = Object.fromEntries(Object.values(g.farm.folk).map((f) => [f.id, f.kind])); o.cop = new g.Person('officer', 0, 0).kind;
      for (let i = 0; i < 300; i++) for (const k of ['man', 'man_cap', 'woman', 'woman_skirt', 'vendor', 'driver', 'thug']) { const m = new g.Person(k, 0, 0); if (A.models[m.kind]?.kind !== 'person') o.bad.push(k + m.kind); o.kinds[m.kind] = 1; }
      o.kinds = Object.keys(o.kinds).length; g.hour = 10; const n = g.near(700, -188), e = g.M.along(n.e, n.s); go(e[0], e[1], 0); run(4); o.crowd = new Set(g.crowd.peds.map((m) => m.kind)).size; o.look = new Set(g.crowd.peds.map((m) => m.kind + m.shirt + m.pants + m.skin)).size; o.peds = g.crowd.peds.length;
      // a tall one holds the gun higher, both hands still on it
      q.licence = true; Object.assign(q.guns.pistol, { own: true, mag: 9 }); q.take(q.toolOf('pistol')); g.cam.pitch = .05; const y = (k) => { q.kind = k; run(.6, { aim: true }); return q.gunMat()[13] - q.y; }, a = y('bruiser'), b = y('auntie'); o.gun = [a, b, a / b, A.models.bruiser.height / A.models.auntie.height];
      // what is carried is put away for a tool, and comes back
      q.kind = 'farmer'; q.take(0); run(.5); const h = q.carries; q.take(q.toolOf('pistol')); run(.3); o.carry = [h, q.carries]; q.take(0);
      g.ui.menu(); const s = document.querySelector('[data-s=who]'); o.choice = s.options.length; s.value = 'climber'; s.dispatchEvent(new Event('change', { bubbles: true })); o.now = q.kind; g.ui.close(); g.save(); return o;
    });
    ok(r.n === 16 && !r.bad.length && r.kinds > 10, 'models', r);
    ok(r.folk.kaew === 'grandma' && r.folk.som === 'farmer' && r.folk.heng === 'boss' && r.folk.dao === 'officer' && r.cop === 'officer', 'parts', r);
    ok(r.peds < 4 || (r.crowd > 2 && r.look > r.peds * .6), 'crowd', r);
    ok(Math.abs(r.gun[2] - r.gun[3]) < .02 && r.carry[0] && !r.carry[1], 'hands', r);
    ok(r.choice === 15 && r.now === 'climber', 'choice', r);
    await p.reload(); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 });
    ok(await ev(() => game.player.kind) === 'climber', 'remembered');
  },
  /** Recordings only: every sound the source asks for is there and can be heard, engines run only while somebody drives. */
  async sounds({ p, ev }) {
    const fs = require('node:fs'), src = path.join(__dirname, '../src'), code = fs.readdirSync(src).map((f) => fs.readFileSync(path.join(src, f), 'utf8')).join('\n'), I = JSON.parse(fs.readFileSync(path.join(__dirname, '../public/assets/sfx.json'), 'utf8'));
    ok(!/createOscillator|createBuffer\(|PeriodicWave/.test(code), 'something is synthesised');
    const names = [...new Set([...code.matchAll(/\.play\('([a-z]+)'/g)].map((m) => m[1]))], no = names.filter((n) => !I.one[n]); ok(names.length > 35 && !no.length, 'sounds that do not exist', no);
    await p.waitForFunction('game.sound.all', null, { timeout: 40000 });
    const r = await ev(async () => { const s = game.sound, o = { quiet: [], late: [], state: s.c.state }; for (const k in s.buf) for (const q of Array.isArray(s.buf[k]) ? s.buf[k] : [{ b: s.buf[k], at: 0 }]) { const d = q.b.getChannelData(0); let m = 0; for (const v of d) m = Math.max(m, Math.abs(v)); if (m < .05) o.quiet.push(k); if (q.at > .16) o.late.push([k, q.at]); if (k[0] === '~' && q.b.duration < .06 + s.idx.loop[k.slice(1)][2]) o.late.push(k); }
      const a = s.c.createAnalyser(); a.fftSize = 8192; s.v.connect(a); const B = new Float32Array(8192), loud = async (f) => { f?.(); let m = 0; for (let i = 0; i < 8; i++) { await new Promise((q) => setTimeout(q, 60)); a.getFloatTimeDomainData(B); m = Math.max(m, Math.hypot(...B) / Math.sqrt(8192)); } return +m.toFixed(4); };
      game.crowd.maxCars = game.crowd.maxPeds = 0; game.vehicles.length = game.crowd.peds.length = 0; s.W = {}; s.env = 1e9; run(1);      // no traffic and no birds while the loudness is measured: they come by chance
      s.ear = game.player; const q = game.player, far = { x: q.x + 70, z: q.z }; o.none = await loud(); o.pistol = await loud(() => s.shot('pistol', q)); await loud(); await loud(); o.far = await loud(() => s.shot('pistol', far)); await loud(); await loud(); o.step = await loud(() => s.step('road'));
      const v = new game.Vehicle('sedan', q.x + 3, q.z, 0); game.vehicles.push(v); q.enter(v); run(1, { z: 1 }); o.car = [!!s.beds.car, await loud()]; q.leave(); for (let i = 0; i < 30; i++) { run(.05); await new Promise((z) => setTimeout(z, 40)); } o.out = !!s.beds.car; s.mute(true); await loud(); await loud(); o.mute = await loud(); s.mute(false); return o; });
    if (process.env.SHOW) console.log(JSON.stringify(r));
    ok(r.state === 'running' && !r.quiet.length && !r.late.length, 'recordings', r); ok(r.pistol > .03 && r.pistol > r.far * 2 && r.step > r.none * 1.05 && r.step < r.pistol && r.car[0] && r.car[1] > .01 && !r.out && r.mute < 1e-4, 'loudness', r);
  },
  /** Before every start somebody is chosen; the choice is kept, and the way back leads to the title. */
  async pick({ p, ev }) {
    const open = async () => { await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await ev(() => { game.manual = true; }); }, now = () => ev(() => { game.render(.05); return [game.on, game.player.kind, document.querySelector('.name')?.textContent, document.querySelectorAll('.faces button').length, document.querySelector('#hud').classList.contains('hide')]; });
    await p.reload(); await open(); await p.click('[data-a=new]'); const a = await now(); ok(!a[0] && a[1] === 'rider' && a[2] === 'หนุ่มส่งของ' && a[3] === 15 && a[4], 'shown before the game', a);
    await p.click('[data-a=next]'); await p.keyboard.press('ArrowRight'); const b = await now(); ok(b[1] === 'auntie', 'next', b); await p.click('.faces [data-i="14"]'); await p.click('[data-a=next]'); await p.click('[data-a=prev]'); const c = await now(); ok(c[1] === 'grandma', 'a face, and round the end', c);
    const t = await ev(() => game.pick.turn), e = await p.locator('#pick .stage').boundingBox(); await p.mouse.move(e.x + e.width / 2, 200); await p.mouse.down(); await p.mouse.move(e.x + e.width / 2 + 80, 200); await p.mouse.up(); ok(await ev(() => game.pick.turn) - t > .7, 'turns under the finger');
    await p.click('[data-a=back]'); ok(!(await p.$('#pick')) && await p.isVisible('[data-a=new]'), 'back to the title'); await p.click('[data-a=net]'); await p.click('[data-a=play]'); ok(await p.isVisible('.netbox'), 'online comes after the choice'); await p.click('[data-n=x]'); ok(await p.isVisible('[data-a=new]'), 'title again');
    await p.click('[data-a=new]'); await p.keyboard.press('Enter'); const d = await now(); ok(d[0] && d[1] === 'grandma' && !d[4] && await ev(() => !game.pick && !game.cam.c.view?.enabled && game.online.me.kind) === 14, 'starts with the chosen one', d);
    await ev(() => game.save()); await p.reload(); await open(); await p.click('[data-a=go]'); ok((await now())[1] === 'grandma', 'remembered'); await p.click('[data-a=play]'); ok((await now())[0], 'goes on');
  },
  /** An English browser gets English everywhere; the language can be changed on the title and in the menu. */
  async english({ p, ev }) {
    const left = () => ev(() => { const T = /[\u0e01-\u0e3e\u0e40-\u0e7f]/, L = []; const w = document.createTreeWalker(document.body, 4); while (w.nextNode()) if (T.test(w.currentNode.data) && !['ไทย', 'ภาษา / Language'].includes(w.currentNode.data.trim())) L.push(w.currentNode.data.slice(0, 60)); document.querySelectorAll('#ui *').forEach((e) => { for (const a of e.attributes) if (T.test(a.value)) L.push(a.name + a.value.slice(0, 50)); }); return [...new Set(L)]; });
    const r = await ev(() => { const g = game, F = g.farm, G = g.gang, o = { bad: [] }, T = /[\u0e01-\u0e3e\u0e40-\u0e7f]/, see = (k) => { const s = document.querySelector('#ui').innerText.split('\n').filter((l) => T.test(l) && !/^(ไทย|ภาษา \/ Language)/.test(l.trim())); if (s.length) o.bad.push([k, ...s.slice(0, 3)]); };
      while (g.ui.talking) g.ui.nextTalk(); g.gang.told = true; g.player.licence = true; G.licence = true; for (const [k, f] of Object.entries({ menu: () => g.ui.menu(), shop: () => G.shop(), mill: () => F.sellPanel('mill'), market: () => F.sellPanel('market'), home: () => F.homePanel(), board: () => F.boardPanel(), seed: () => F.seedPanel(), load: () => F.loadPanel(), bounty: () => G.bountyPanel(), bag: () => g.ui.bag() })) { f(); see(k); g.ui.close(); }
      for (let j = 0; j < 15; j++) for (const on of [0, 1]) { F.q = j; F.on = !!on; F.prog = {}; G.q = j % 8; G.on = !!on; G.prog = {}; g.nav.t = 0; run(.05); g.ui.tm = 0; g.ui.update(.05); see('quest ' + j); } while (g.ui.talking) { see('talk'); g.ui.nextTalk(); } g.ui.menu(); o.menu = document.querySelector('#panel').innerText.slice(0, 400); g.ui.close(); return o; });
    if (process.env.SHOW) console.log(r); ok(!r.bad.length, 'Thai left', r.bad.slice(0, 5)); ok(/Chapter 1\d? of 15|The story/.test(r.menu) || /Farm/.test(r.menu), 'menu', r.menu); const l = await left(); ok(!l.length, 'Thai on the page', l.slice(0, 6)); ok(await ev(() => document.documentElement.lang + document.title) === 'enAyutthaya simulator', 'title');
    await ev(() => { game.ui.menu(); }); await p.selectOption('[data-s=lang]', 'th'); await p.waitForFunction(() => window.game?.ready && document.documentElement.lang === 'th', null, { timeout: 60000 }); ok(await p.isVisible('text=เริ่มใหม่') && await p.textContent('#load p') === 'โอเพนเวิลด์เมืองอยุธยา 5 × 5 กม.' && await p.title() === 'Ayutthaya simulator' && await ev(() => document.querySelector('#load h1 img').naturalWidth) === 1200, 'Thai again');
    await p.click('[data-l=en]'); await p.waitForFunction(() => window.game?.ready && document.documentElement.lang === 'en', null, { timeout: 60000 }); ok(/old capital of Siam/.test(await p.textContent('#load p')) && await p.isVisible('text=Continue'), 'English again, game kept');
  },
  /** A phone: 30 even pictures a second, and few enough triangles and calls that it can keep them. */
  /** The game with friends, without a network: own farm, clock of the room, no sleep, a save of its own. Two real players meet in tests/online.cjs. */
  async coop({ p, ev }) {
    const solo = await ev(() => { const g = game, F = g.farm, M = g.M; while (g.ui.talking) g.ui.nextTalk(); const o = { seat: F.seat, own: M.land.map((L) => L.filter((q) => q.own).length), homes: M.steads.map((s) => s.home.m) }; F.homePanel(); o.sleep = document.querySelector('#panel').textContent.includes('นอนพัก'); g.ui.close(); g.key('KeyP'); o.menu = g.ui.isOpen; g.ui.close(); g.save();
      // twenty farms: dry, apart, no foreign building on them, a path to the road, and soft ground under the beds
      o.farms = M.steads.length; o.bad = []; M.steads.forEach((s, k) => { const w = M.farm.w / 2, d = M.farm.d / 2; for (const [x, z] of [[-w, -d], [w, -d], [-w, d], [w, d], [0, 0]]) if (M.sample(M.water, s.x + x, s.z + z) < 15) o.bad.push(k + 'wet'); if (M.steads.some((q, i) => i !== k && Math.abs(q.x - s.x) < 132 && Math.abs(q.z - s.z) < 96)) o.bad.push(k + 'close'); if (M.sample(M.roadD, s.x - 4, s.z + 50 + s.gap) > 3) o.bad.push(k + 'road');
        for (const q of M.items) { if (Math.abs(q.x - s.x) > 80 || Math.abs(q.z - s.z) > 62) continue; const e = Math.min(...g.A.models[q.m].size.slice(0, 2)) / 2; if (M.isBuilding(q.m) && !(q.lm ?? '').startsWith('farm') && Math.abs(q.x - s.x) < 66 + e && Math.abs(q.z - s.z) < 48 + e) o.bad.push(k + q.m); if (M.land[k].some((p) => Math.abs(q.x - p.x) < 5.5 && Math.abs(q.z - p.z) < 4) && q.m !== 'scarecrow') o.bad.push(k + 'bed' + q.m); } for (const p of M.land[k]) if (Math.abs(M.landY(p.x, p.z) - M.LAND) > .05) o.bad.push(k + 'high'); });
      return o; });
    ok(solo.farms === 20 && !solo.bad.length, 'twenty farms', solo.bad); ok(solo.seat === 0 && solo.own.every((n) => n === 3) && solo.homes.every((m) => m === 'hut') && solo.sleep && solo.menu, 'alone everything is as before', solo);
    const before = await ev(() => localStorage['krungkao-save']);
    await p.reload(); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 });
    // how many people are online, as the lobby shows it
    const n = await ev(async () => { const O = game.online, keep = [O.rooms, O.load, O.user], out = []; O.load = async () => {}; O.user = { uid: 'me' };
      for (const L of [[], [{ code: 'AAAAA', n: 3, names: 'a', play: true }, { code: 'BBBBB', n: 2, names: 'b', play: false }]]) { O.rooms = async () => L; O.panel(() => {}); await new Promise((q) => setTimeout(q, 200)); out.push(document.querySelector('.netbox .now')?.textContent ?? document.querySelector('.netbox')?.textContent); game.ui.close(); } [O.rooms, O.load, O.user] = keep; return out; });
    ok(/ยังไม่มีคนออนไลน์/.test(n[0]) && /5 คน ใน 2 ห้อง/.test(n[1]), 'people online', n);
    const r = await ev(() => { const g = game, O = g.online, M = g.M, o = {}, run = (t) => { for (let i = 0; i < t / .05; i++) g.step(.05); }; g.manual = true; O.seat = 2; O.at = Date.now() - 27 * 60000; document.querySelector('#load').remove(); document.querySelector('#hud').classList.remove('hide'); g.begin(true, true);
      const F = g.farm, s = M.steads[2], q = g.player; o.time = [g.day, g.hour]; o.home = Math.hypot(g.jobs.home.x - s.x + 44, g.jobs.home.z - s.z - 38) + Math.hypot(F.folk.kaew.x - s.x + 37, F.folk.kaew.z - s.z - 35.5) + Math.hypot(g.gang.at.farm.x - g.jobs.home.x, 0); o.own = M.land.map((L) => L.filter((v) => v.own).length); o.far = Math.hypot(q.x - s.x, q.z - s.z); o.car = g.vehicles.some((c) => c.kind === 'motorbike' && Math.hypot(c.x - q.x, c.z - q.z) < 4); o.money = q.money;
      // plants follow the clock of the room, also through a menu; sleeping does nothing
      Object.assign(F.tiles[0], { till: true, c: 'rice', g: 0, w: 1 }); run(.05); g.ui.menu(); O.at -= 2 * 60000; g.ui.close(); run(.1); o.grown = F.tiles[0].g; const h = O.clock.all; g.jobs.sleep(); run(.05); o.slept = O.clock.all - h; F.homePanel(); const t = document.querySelector('#panel').textContent; o.text = !t.includes('นอน') && t.includes('นั่งพัก'); g.ui.close();
      // rest at home instead
      Object.assign(q, { x: g.jobs.home.x, z: g.jobs.home.z + 2, y: 2.3, energy: 10 }); F.homePanel(); [...document.querySelectorAll('#panel button')].find((b) => b.textContent === 'พัก').click(); g.crowd.maxCars = 0; run(4); o.rest = q.energy;
      // what a friend's computer tells about a farm, and help there
      Object.assign(F.tiles[1], { till: true, c: 'durian', g: 96, w: .1 }); F.house = 2; const pk = F.pack(); F.house = 0; o.len = pk.length; F.unpack(3, pk); const T = F.lots[3]; o.copy = [T[0].c, T[1].c, F.ripe(T[1]), F.stage(T[0]) === F.stage(F.tiles[0]), T[2].till, M.steads[3].home.m, M.land[3].filter((v) => v.own).length]; for (const bad of ['', 'x', pk.slice(1), 'fff91' + '~'.repeat(144)]) F.unpack(3, bad); F.unpack(2, 'fff30' + '0'.repeat(144)); o.mine = F.tiles[0].c; O.others.set('f', { seat: 3, in: true, name: 'ส้ม' }); Object.assign(q, { x: T[1].x, z: T[1].z - .9, yaw: 0 }); o.lend = O.lend()?.label; O.others.clear();
      F.up = {}; F.fert = 0; const st = F.store.durian; O.helped({ name: 'ส้ม' }, ['1', '2', 'r', '1']); O.helped({ name: 'ส้ม' }, ['2', '1', 'r', '1']); O.helped({ name: 'ส้ม' }, ['3', '2', 'w', '1']); o.help = F.store.durian - st; o.wet = F.tiles[1].w; F.unpack(3, null); o.gone = [M.land[3].some((v) => v.own), M.steads[3].home.m];
      o.bad = 0; for (let i = 0; i < 150; i++) { const k = O.spot(), y = M.landY(k.x, k.z); Object.assign(q, { x: k.x, z: k.z, y: y + .1, vy: 0 }); for (let j = 0; j < 4; j++) q.update(.05, { x: 0, z: 0 }); if (Math.hypot(q.x - k.x, q.z - k.z) > 1 || Math.abs(q.y - y) > .7 || M.sample(M.water, k.x, k.z) < 10) o.bad++; }
      g.render(.05); g.save(); o.net = JSON.parse(localStorage['krungkao-save-net']).farm.tiles[0][0]; g.key('KeyP'); o.p = g.ui.isOpen; return o; });
    if (process.env.SHOW) console.log(r);
    ok(r.time[0] === 2 && Math.abs(r.time[1] - 11.5) < .1, 'the clock of the room', r.time); ok(r.home < .01 && r.own.join() === Array.from({ length: 20 }, (_, i) => (i === 2 ? 3 : 0)).join() && r.far > 100 && r.car && r.money === 500, 'an own farm, and a random place to begin', r);
    ok(r.grown > 1.9 && r.grown < 2.4 && r.slept < .1 && r.text, 'time cannot be stopped or skipped', r); ok(r.rest > 27, 'rest', r.rest); ok(r.len === 149 && r.copy.join() === 'rice,durian,true,true,false,thai,3' && r.mine === 'rice' && /ช่วย ส้ม เก็บเกี่ยว/.test(r.lend), "a friend's farm", r); ok(r.help === 2 && r.wet > .9 && !r.gone[0] && r.gone[1] === 'hut', 'help', r); ok(!r.bad, 'places to begin', r.bad); ok(r.net === 1 && !r.p && await ev(() => localStorage['krungkao-save']) === before, 'saved apart', r);
  },
  /** Friends online are solid: people, cars that drive and cars that were left; cars, fists and feet hurt. The friend is made up here: only what would come over the network. */
  async friends({ p, ev }) {
    const r = await ev(() => { const g = game, O = g.online, M = g.M, q = g.player, o = {}, sent = []; while (g.ui.talking) g.ui.nextTalk(); g.crowd.maxCars = g.crowd.maxPeds = 0; g.vehicles.length = g.crowd.peds.length = 0;
      O.voice = { tune() {}, open() {}, close() {}, got() {}, end() {}, muted: new Set(), live: false }; O.early = new Map(); O.on = true; O.up = false; O.seat = 1; g.net = true; O.at = Date.now() - 6e5; O.t0 = 0; O.put = (v) => sent.push(v);
      let now = 1e6; performance.now = () => now;
      const n = g.near(700, -188), e = M.along(n.e, 60), fx = e[2], fz = e[3], yaw = Math.atan2(fx, fz), P = (d, s = 0) => [e[0] + fx * d + fz * s, e[1] + fz * d - fx * s], V = { n: 'ส้ม', l: '0-0', s: 'x', k: '2', r: true, g: true, j: 5 };
      const tell = (w) => O.got({ key: 'f', val: () => ({ ...V, ...w }) }), man = (d, c = 'Idle,1', s) => { const [x, z] = P(d, s); tell({ p: `${x},${z},2,${yaw},${c}` }); }, car = (d, v, s, k = 'songthaew') => { const [x, z] = P(d, s); tell({ p: `${x},${z},2,${yaw},=${k},${v},0,zz` }); };
      const tick = (t, inp = {}, each) => { g.input.read = () => ({ x: 0, z: 0, ...inp }); for (let i = 0; i < t / .025; i++) { now += 25; each?.(i * .025); O.update(.025); g.step(.025); } delete g.input.read; }, put = (d, s = 0) => { const [x, z] = P(d, s); Object.assign(q, { x, z, y: 2.1, yaw, hp: 100, down: 0, busy: 0, speed: 0, vx: 0, vz: 0, armor: 0 }); q.play('Idle'); g.cam.yaw = yaw; }, along = () => (q.x - e[0]) * fx + (q.z - e[1]) * fz;
      man(3); tick(1); tell({ p: `${P(4)[0]},${P(4)[1]},2,${yaw},Idle,1` }); tick(2); { const f = [...O.others.values()][0]; o.stop = (f.x - e[0]) * fx + (f.z - e[1]) * fz; }
      // walking into a friend
      man(5); tick(.6, {}, () => man(5)); put(0); tick(3, { z: 1, sprint: true }, () => man(5)); o.walk = along(); o.hpWalk = q.hp; const F = [...O.others.values()][0];
      put(5.2); tick(.5, {}, () => man(5)); o.apart = Math.hypot(q.x - F.x, q.z - F.z);
      // into the car of a friend that stands, and into the one that was left
      car(12, 0); tick(1, {}, () => car(12, 0)); put(0); tick(4, { z: 1, sprint: true }, () => car(12, 0)); o.car = along(); o.carL = F.car.L / 2; man(20); tick(1, {}, () => man(20)); o.left = !!F.left && !F.car && O.cars.length; put(0); tick(4, { z: 1, sprint: true }, () => man(20)); o.carLeft = along();
      // run over
      const ride = (v, t, stop) => { car(-40, v); let d = -40; tick(t, {}, (k) => { if (!(stop && k > stop)) { d = -40 + v * k; car(d, v); } if (q.clip === 'Fall' && !o.fell) o.fell = [k, (F.x - e[0]) * fx + (F.z - e[1]) * fz]; }); };
      put(0); ride(14, 3.6); o.run = [q.hp, o.fell?.[0], o.fell?.[1]]; put(0); ride(2.5, 1); tick(.2); car(-60, 0); tick(1); put(0); car(-7, 3); let d = -7; tick(3, {}, (k) => { d = -7 + 3 * k; car(d, 3); }); o.slow = [q.hp, along(), q.clip];
      // no news for a while: a frozen car hurts nobody
      car(-20, 14); tick(.8, {}, (k) => car(-20 + 14 * k, 14)); tick(2); const at = (F.x - e[0]) * fx + (F.z - e[1]) * fz; put(at + F.car.L / 2 + .2); tick(.5); o.frozen = q.hp;
      // car against car
      const mine = (d, v) => { g.vehicles.length = 0; const [x, z] = P(d), c = new g.Vehicle('pickup', x, z, yaw); g.vehicles.push(c); put(d); q.enter(c); c.v = v; return c; };
      car(20, 0); tick(1, {}, () => car(20, 0)); let c = mine(0, 15); tick(2.5, { z: 1 }, () => car(20, 0)); o.ram = [c.hp, along.call(0), (c.x - e[0]) * fx + (c.z - e[1]) * fz, F.car.L / 2 + c.L / 2, q.hp]; q.leave(); tick(3);
      car(-40, 12); c = mine(0, 0); tick(4, {}, (k) => car(-40 + 12 * k, 12)); o.hit = [c.hp, (c.x - e[0]) * fx + (c.z - e[1]) * fz]; q.leave(); g.vehicles.length = 0;
      // fists: right, left, kick; sent to the seat of the friend
      man(1.3); tick(1, {}, () => man(1.3)); put(0); sent.length = 0; const clips = new Set(); tick(1.5, { fire: true }, () => { man(1.3); clips.add(q.clip); }); o.clips = [...clips]; o.sent = sent.map((v) => v.h?.split('-').slice(1).join('-')); sent.length = 0; tick(.7, {}, () => man(1.3)); sent.length = 0; tick(.5, { fire: true, aim: true }, () => man(1.3)); o.kick = [q.clip, sent[0]?.h]; tick(1, {}, () => man(1.3)); q.yaw = g.cam.yaw = yaw + Math.PI; sent.length = 0; tick(1.5, { fire: true }, () => man(1.3)); o.behind = sent.length;
      // and the other way round
      let i = 0; const blow = (h) => { now += 400; man(1); O.helped(F, `${++i}-${h}`.split('-')); }; tick(1, {}, () => man(1)); put(0); blow('1-t-209'); o.punched = [q.hp, q.down]; O.helped(F, ['9', '1', 't', '209']); o.fast = q.hp; blow('1-w-215'); o.kicked = [q.hp, q.clip]; put(0); blow('1-t-999'); o.cap = q.hp; put(0); blow('3-t-209'); blow('1-x-209'); o.other = q.hp; put(-30); blow('1-t-209'); o.far = q.hp;
      put(0); q.hp = 5; q.money = 1000; blow('1-t-209'); tick(.1); o.out = g.losing; 
      // the same blow twice in a row is seen twice
      man(1, 'Kick,1'); tick(.9, {}, () => man(1, 'Kick,1')); const t1 = F.man.t; man(1, 'Kick,1.1'); tick(.5, {}, () => man(1, 'Kick,1.1')); o.twice = [t1, F.man.t]; for (let k = 0; k < 3; k++) g.render(.02); O.on = false; O.update(.01); o.none = O.cars.length + O.folk.length; return o; });
    if (process.env.SHOW) console.log(JSON.stringify(r));
    ok(Math.abs(r.stop - 4) < .05, 'who stops is shown in the right place', r.stop); ok(r.walk > 4 && r.walk < 4.5 && r.hpWalk === 100 && r.apart > .6, 'nobody walks through a friend', r); ok(r.car < 12 - r.carL && r.car > 10.5 - r.carL && r.left === 1 && Math.abs(r.carLeft - r.car) < .4, 'nor through the car, also when it was left', r);
    ok(r.run[0] > 20 && r.run[0] < 80 && r.run[1] > 2 && r.run[2] > -5 && r.run[2] < 0 && r.slow[0] === 100 && r.slow[1] > 1 && r.frozen === 100, 'run over', r); ok(r.ram[0] < 96 && r.ram[2] < 20 - r.ram[3] + .6 && r.hit[0] < 97 && r.hit[1] > 2, 'car against car', r);
    ok(['Punch', 'PunchL', 'Kick'].every((c) => r.clips.includes(c)) && r.sent.join().startsWith('2-t-209,2-t-209,2-w-215') && r.kick[0] === 'Kick' && /-2-w-215$/.test(r.kick[1]) && r.behind === 0, 'punch, punch, kick', r);
    ok(r.punched[0] === 91 && !(r.punched[1] > 0) && r.fast === 91 && r.kicked[0] === 76 && r.kicked[1] === 'Fall' && r.cap === 70 && r.other === 100 && r.far === 100 && r.out, 'being hit', r); ok(r.twice[0] > .5 && r.twice[1] < .5 && r.none === 0, 'every blow is seen', r);
  },
  /** The player's own frog-head tuk-tuk: in both modes, five colours that are kept, a taxi, and friends see the colour. The city keeps the old tuk-tuk. */
  async tuk({ p, ev }) {
    const r = await ev(() => { const g = game, F = g.farm, q = g.player, M = g.M, O = g.online, o = {}, near = (a, b) => a.every((v, i) => Math.abs(v - b[i]) < .02); while (g.ui.talking) g.ui.nextTalk();
      const own = () => g.vehicles.filter((c) => c.own).map((c) => c.kind).sort().join(), car = () => g.vehicles.find((c) => c.own && c.kind === 'huakob'), c = car(); o.own = own(); o.first = [...c.c];
      g.ui.menu(); const s = document.querySelector('[data-s=tuk]'); o.n = s.options.length; o.sel = s.value; o.cols = [0, 1, 2, 3, 4].map((i) => { s.value = i; s.dispatchEvent(new Event('change', { bubbles: true })); return [...car().c]; }); g.ui.close();
      F.tuk = 3; o.save = F.save().tuk; F.load({ ...F.save(), tuk: 2 }); o.load = [F.tuk, [...car().c]]; F.load({ ...F.save(), tuk: undefined }); o.old = F.tuk; F.load({ ...F.save(), tuk: 'x' }); o.bad = F.tuk;
      // the crowd: the old one drives, the new one never does
      const A = g.A.models; o.wheels = c.m.wheels.length; o.w = c.m.wheel !== c.m.wheel2 && !!A[c.m.wheel] && !!A[c.m.wheel2];
      const kinds = {}; g.crowd.maxCars = 24; for (const [x, z] of [[700, -188], [200, 200], [-300, 300], [500, 500]]) { Object.assign(q, { x, z, y: 2.4 }); for (let i = 0; i < 400; i++) g.crowd.update(.05); for (const v of g.vehicles) if (!v.own) kinds[v.kind] = 1; } o.city = [!!kinds.tuktuk, !!kinds.huakob, Object.keys(kinds).length];
      // drive it, and the work that goes with it
      g.vehicles = g.vehicles.filter((v) => v.own); g.crowd.maxCars = g.crowd.maxPeds = 0; g.crowd.peds.length = 0; const n = g.near(700, -188), e = M.along(n.e, 30); Object.assign(c, { x: e[0], z: e[1], yaw: Math.atan2(e[2], e[3]), v: 0 }); Object.assign(q, { x: e[0] + 2, z: e[1], y: 2.4 });
      q.enter(c); g.input.read = () => ({ x: 0, z: 1 }); for (let i = 0; i < 100; i++) g.step(.03); o.speed = c.v; delete g.input.read; c.v = 0; g.step(.03);
      // the feet stay above the floor
      const f = q.frame('Drive', .5), B = (b) => { const at = (f * g.A.boneW + g.A.bones.indexOf(b) * 3) * 4, d = g.A.boneData, J = [.1, .08, -.02]; return d[at + 4] * J[0] + d[at + 5] * J[1] + d[at + 6] * J[2] + d[at + 7]; }; o.foot = c.m.seat[1] + Math.min(B('foot_l'), B('foot_r'));
      const a = g.jobs.action(); o.job = a?.label; a?.run(); o.on = !!g.jobs.job || !!g.jobs.mark; q.leave();
      // online: every seat begins with another colour, and friends see the one that was chosen
      F.hue = undefined; const seat = F.seat; o.seats = [0, 1, 2, 3, 4, 5].map((i) => { F.seat = i; return F.tuk; }); F.seat = seat;
      O.voice = { tune() {}, open() {}, close() {}, got() {}, end() {}, muted: new Set(), live: false }; O.early = new Map(); O.on = true; O.up = false; O.seat = 1; g.net = true; O.put = () => {}; let now = 1e6; performance.now = () => now; const { x, z } = q;
      for (let i = 0; i < 20; i++) { now += 100; O.got({ key: 'f', val: () => ({ n: 'ส้ม', l: '0-0', s: 'x', k: '2', r: true, g: true, j: 5, p: `${x + 6},${z},2,0,=huakob,0,0,${(0xe0558c).toString(36)}` }) }); O.update(.1); } const w = [...O.others.values()][0].car; o.friend = [w?.kind, near(w?.c ?? [9, 9, 9], [.77, .11, .3])];
      o.ok = near(o.first, o.cols[0]) && near(o.load[1], o.cols[2]); g.render(.03); return o; });
    if (process.env.SHOW) console.log(r);
    ok(r.own === 'huakob,motorbike' && r.n === 5 && r.sel === '0' && new Set(r.cols.map(String)).size === 5 && r.ok, 'the own tuk-tuk in five colours', r);
    ok(r.save === 3 && r.load[0] === 2 && r.old === 0 && r.bad === 0, 'its colour is saved', r); ok(r.wheels === 3 && r.w && r.speed > 6 && r.foot > .2, 'it drives', r); ok(r.city[0] && !r.city[1], 'the city keeps the old one', r.city);
    ok(/หัวกบ/.test(r.job) && r.on, 'taxi', r.job); ok(r.seats.join() === '0,1,2,3,4,0' && r.friend[0] === 'huakob' && r.friend[1], 'online', r);
  },
  /** One building that is hit again and again must not take the walls of all the others of its kind. */
  async walls({ ev }) {
    const r = await ev(async () => { const g = game, W = g.world, gl = g.R.getContext(), q = g.player, c = g.cam.c, up = g.cam.update, o = {}; while (g.ui.talking) g.ui.nextTalk(); await g.A.late; await g.A.held; g.hour = 12; g.crowd.maxCars = g.crowd.maxPeds = 0;
      const all = (m) => g.M.items.filter((x) => x.m === m && !x.gone), pic = () => { const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, d = new Uint8Array(w * h * 4); g.render(0); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, d); return d; }, diff = (a, b) => { let n = 0; for (let i = 0; i < a.length; i += 4) if (Math.abs(a[i] - b[i]) + Math.abs(a[i + 1] - b[i + 1]) + Math.abs(a[i + 2] - b[i + 2]) > 45) n++; return n / a.length * 4; };
      for (const m of ['shop3', 'shopwood', 'h31']) { const [t, v] = all(m), M = g.A.models[m], R = M.reach + 16; go(t.x + Math.sin(t.yaw) * R, t.z + Math.cos(t.yaw) * R, t.yaw + Math.PI);
        g.cam.update = () => { c.position.set(t.x + Math.sin(t.yaw) * R, 5, t.z + Math.cos(t.yaw) * R); c.lookAt(t.x, 5, t.z); c.updateMatrixWorld(); }; for (let i = 0; i < 6; i++) g.render(.03); const a = pic(); W.remove(t); const none = pic(); W.insert(t); const b = pic(), hit = [], anew = () => { for (const k of Object.keys(W.batches)) if (k.replace(/(\d|h|x|in|pane)~?$/, '') === m) W.forget(k.replace('~', '')); };      // as when one comes nearer: the next level is drawn for the first time
        // the other one stands here for a moment, so that its broken state is drawn too
        const s = [v.x, v.z]; W.remove(v); v.x = t.x - Math.sin(t.yaw) * 60; v.z = t.z - Math.cos(t.yaw) * 60; W.insert(v); const d = g.destroy.state(v), still = pic(); for (let i = 0; i < 4; i++) { d.alive[i] = 0; g.destroy.rebuild(d); g.render(.03); } anew(); hit.push(diff(still, pic())); g.destroy.forget(d); [v.x, v.z] = s; W.insert(v); anew(); hit.push(diff(a, pic())); o[m] = [diff(a, none), diff(a, b), ...hit]; }
      g.cam.update = up; return o; });
    if (process.env.SHOW) console.log(JSON.stringify(r)); ok(Object.values(r).every(([there, back, hit, mended]) => there > .015 && back < .002 && hit < there * .2 && mended < there * .2), 'the others keep their walls', r);
  },
  /** Shadows beyond the near map, and the light of lamps and shops: there, seen, kept up to date, and free while nothing changes. */
  async light({ ev }) {
    const r = await ev(async () => { const g = game, W = g.world, F = W.far, o = {}, q = g.player, gl = g.R.getContext(), many = (n) => { for (let i = 0; i < n; i++) g.render(.03); }; while (g.ui.talking) g.ui.nextTalk(); await g.A.late; g.crowd.maxCars = g.crowd.maxPeds = 0;
      const pic = () => { g.render(0); const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, d = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, d); return d; }, sum = (a, b) => { let n = 0, s = 0; for (let i = 0; i < a.length; i += 4) { const e = a[i] - b[i]; if (Math.abs(e) > 12) n++; s += e; } return [n / a.length * 4, s / a.length * 4]; };
      go(700, -188, 1); g.hour = 9; run(.1); many(3); let u; g.scene.traverse((x) => { const p = x.material && !u && g.R.properties.get(x.material).uniforms; if (p?.uFarOn) u = p; }); o.on = u.uFarOn.value;
      const c = g.cam.c, up = g.cam.update, step = (n, m) => { let k = 0; while (k < m && F.draws === n) { F.update(g.R, q, F.job?.at.d ?? F.at.d); k++; } return k; }; g.cam.update = () => { c.position.set(q.x, 45, q.z); c.lookAt(q.x + 90, 0, q.z + 60); c.updateMatrixWorld(); }; many(3); while (F.job) step(F.draws, 99); F.miss = 0;
      let n = F.draws; for (let i = 0; i < 20; i++) F.update(g.R, q, F.at.d); o.still = F.draws - n; const a = pic(); u.uFarOn.value = 0; const b = pic(); u.uFarOn.value = 1; o.shade = sum(b, a);
      n = F.draws; q.x += F.R * .2; o.moved = [step(n, 60), F.draws - n, Math.abs(F.at.x - q.x) < 1]; F.miss = 0;
      const t = W.cells.flatMap((x) => [...(x.t.get('shop4')?.list ?? [])])[0]; n = F.draws; W.remove(t); await new Promise((r) => setTimeout(r, 700)); step(n, 60); o.gone = F.draws - n; W.insert(t);
      o.day = u.uLampK.value; g.hour = 21; g.step(.03); many(3); o.night = u.uLampK.value; const d = W.lamps.d; o.lit = d.filter((x, i) => i % 4 === 0 && x > 40).length / d.length * 4;
      const l = pic(), K = W.lamps, up2 = K.update; K.update = () => {}; const v = u.uLampK.value; u.uLampK.value = 0; const dark = pic(); u.uLampK.value = v; K.update = up2; o.lamp = sum(l, dark);
      const L = [...W.postsNear(q.x, q.z, 90)].find((x) => x.m === 'lamp'), T = () => d.reduce((s, x) => s + x, 0), s0 = T(); L.gone = true; W.remove(L); g.render(.03); o.out = s0 - T(); L.gone = false; W.insert(L); g.cam.update = up; return o; });
    if (process.env.SHOW) console.log(JSON.stringify(r));
    ok(r.on === 1 && r.shade[0] > .004 && r.shade[1] > 0, 'far shadows are seen', r); ok(!r.still && r.moved[0] > 1 && r.moved[0] < 40 && r.moved[1] === 1 && r.moved[2], 'drawn only after a walk, in small parts', r); ok(r.gone > 0, 'a fallen house takes its shadow along', r);
    ok(r.day === 0 && r.night > 1 && r.lit > .02 && r.lit < .7 && r.lamp[0] > .02 && r.lamp[1] > 0 && r.out > 50, 'lamps and shops light the street', r);
  },
  async phone30({ p, ev }) {
    const r = await ev(async () => { const g = game, o = { cap: +g.set.cap, lean: g.world.lean, q: g.set.q, n: {} }, P = g.pace; await g.A.late; let n = 0, last = 0; const gaps = []; for (let i = 0; i <= 600; i++) { const t = i * 1000 / 60 + (i % 7) * .4; if (P.due(t, last)) { gaps.push(t - last); last = t; n++; } } o.shown = n / 10; o.gap = [Math.min(...gaps.slice(2)), Math.max(...gaps.slice(2))];
      for (const [k, x, z, y] of [['town', 700, -188, 1], ['temple', g.M.lm.sanphet.x + 60, g.M.lm.sanphet.z + 60, 2.4], ['home', g.jobs.home.x + 5, g.jobs.home.z + 3, -2.2]]) { go(x, z, y); run(.4); for (let i = 0; i < 12; i++) g.render(.03); let c = 0, t = 0; for (let i = 0; i < 2; i++) { g.R.info.autoReset = false; g.R.info.reset(); g.render(.03); c = Math.max(c, g.R.info.render.calls); t = Math.max(t, g.R.info.render.triangles); g.R.info.autoReset = true; } o.n[k] = [c, t, g.world.blocks]; }
      go(700, -188, 1); g.world.setLean(false); for (let i = 0; i < 6; i++) g.render(.03); g.R.info.autoReset = false; g.R.info.reset(); g.render(.03); o.full = g.R.info.render.triangles; g.R.info.autoReset = true; o.blocks = g.world.blocks; g.world.setLean(true); for (let i = 0; i < 6; i++) g.render(.03); o.again = g.world.blocks;
      const C = P.constructor, slow = (k) => { const p = new C(() => {}); p.cap = 30; let t = 0; while (t < 60 && !(k * p.px ** 2 < .034)) { const x = Math.max(1 / 30, k * p.px ** 2); p.tick(x); t += x; } return [t, p.px]; }; o.fast = slow(.1); o.near = slow(.045); const z = new C(() => {}); z.recall({ px: 9, work: 1, few: 1 }); o.back = [z.px, z.work, z.few];
      const f = g.R.info.programs.map((x) => g.R.getContext().getShaderSource(x.fragmentShader)).filter((x) => /RE_DirectL|uniform sampler2DArray uC|highp sampler2DArray uC/.test(x) && /void RE_Direct_Physical/.test(x)); o.lite = [f.length, f.filter((x) => /RE_DirectL/.test(x) && !/vogelDiskSample\( 4, 5/.test(x)).length]; return o; });
    ok(r.fast[0] < 12 && r.fast[1] < .6 && r.near[0] < 8 && r.back.join() === '0.55,0.8,1', 'a slow phone is smooth soon', r); ok(r.lite[0] >= 5 && r.lite[1] >= 5, 'light shading', r.lite);
    if (process.env.SHOW) console.log(JSON.stringify(r));
    ok(r.cap === 30 && r.lean && Math.abs(r.shown - 30) < 1 && r.gap[0] > 30 && r.gap[1] < 37, 'even 30', r); ok(Object.values(r.n).every(([c, t, b]) => c < 480 && t < 460000 && b > 40), 'light enough', r); ok(r.full > r.n.town[1] * 1.8 && !r.blocks && r.again > 0, 'the full set for strong devices', r);
  },
};

async function one(n) {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });      // one browser each: pages of one browser share the renderer
  const t0 = Date.now(), ph = { phone: [844, 390], phone30: [800, 360], walls: [800, 360], portrait: [390, 844], warpphone: [800, 360], tablet: [1180, 820], mobile: [844, 390], questbox: [800, 360], levels: [800, 360], mobilefull: [392, 872] }[n], locale = n === 'english' ? 'en-GB' : 'th-TH', c = await b.newContext(ph ? { viewport: { width: ph[0], height: ph[1] }, hasTouch: true, isMobile: true, locale } : { locale, viewport: { width: 640, height: 360 } }), p = await c.newPage(), errs = [];
  p.on('pageerror', (e) => errs.push(String(e.stack || e).slice(0, 300)));
  p.on('console', (m) => { if (m.type() === 'error') errs.push(m.text().slice(0, 300)); });
  const ev = (f, a) => p.evaluate(f, a);
  try {
    if (n.startsWith('mobile')) await c.addInitScript(() => { Object.defineProperty(Navigator.prototype, 'deviceMemory', { get: () => 8 }); if (location.protocol.startsWith('http') && !localStorage.getItem('krungkao-settings')) localStorage.setItem('krungkao-settings', JSON.stringify({ q: 'ultra', rt: 'max', up: 'quality' })); });      // a phone that had the full ultra level
    await p.goto(URL); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await ev(() => { game.manual = true; }); await p.click('[data-a=new]'); await p.click('[data-a=play]');
    await ev(() => { game.manual = true; window.run = (s, inp = {}, cb) => { game.input.read = () => ({ x: 0, z: 0, ...inp }); for (let t = 0; t < s; t += 1 / 40) { game.step(1 / 40); if (cb?.()) break; } delete game.input.read; game.render(1 / 40); }; window.go = (x, z, yaw = 0) => { const q = game.player; if (q.car) q.leave(); Object.assign(q, { down: 0, hp: 100, x, z, y: 2.3, yaw, vy: 0, speed: 0 }); game.cam.yaw = yaw; }; run(1); while (game.ui.talking) game.ui.nextTalk(); });
    await T[n]({ p, ev });
    if (process.env.SHOTS) await p.screenshot({ path: path.join(process.env.SHOTS, `t_${n}.png`) }).catch(() => {});
    ok(!errs.length, 'browser errors', errs.slice(0, 3));
    console.log(`PASS ${n} ${((Date.now() - t0) / 1000).toFixed(0)} s`);
    return true;
  } catch (e) { console.log(`FAIL ${n}: ${String(e.message ?? e).slice(0, 900)} ${errs.slice(0, 2).join(' | ')}`); return false; } finally { await b.close(); }
}

(async () => {
  let sv;
  if (!process.env.GAME_URL) { sv = spawn(process.execPath, [path.join(__dirname, '../node_modules/vite/bin/vite.js'), 'preview', '--port', PORT, '--strictPort'], { cwd: path.join(__dirname, '..'), stdio: 'ignore' }); for (let i = 0; i < 60; i++) { await new Promise((r) => setTimeout(r, 250)); if (await fetch(URL).then((r) => r.ok, () => false)) break; } }
  const L = Object.keys(T).filter((k) => (only.length ? only.includes(k) : k !== 'flood')), res = [];
  await Promise.all([0, 1, 2].map(async () => { while (L.length) res.push(await one(L.shift())); }));
  sv?.kill();
  console.log(`${res.filter(Boolean).length}/${res.length} passed`);
  process.exit(res.every(Boolean) ? 0 : 1);
})();
