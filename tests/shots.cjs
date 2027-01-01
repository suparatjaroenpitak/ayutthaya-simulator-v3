// Fixed cameras: the same places, hours and weather every time, to compare pictures before and after a change.
//   GAME_URL=http://localhost:5310/ node tests/shots.cjs OUT_DIR [quality] [name,name...]
// Prints draw calls, triangles and the time of one frame (software rendering here: only good for comparing two runs on one machine).
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [out = 'shots', q = 'high', only = ''] = process.argv.slice(2), W = +(process.env.W ?? 800), H = +(process.env.H ?? 450);
const SHOTS = {                                                   // [x, y, z] of the eye, the point it looks at, hour, rain
  street: [[704, 3.9, -205], [698, 5.2, -60], 9.5], morning: [[704, 3.9, -205], [698, 6.5, -60], 7.1], temple: [[0, 0, 0], [0, 0, 0], 16.6], field: [[0, 0, 0], [0, 0, 0], 8.2], river: [[0, 0, 0], [0, 0, 0], 17.3],
  shop: [[0, 0, 0], [0, 0, 0], 11], night: [[704, 3.9, -205], [698, 5.2, -60], 20.5], rain: [[704, 3.9, -205], [698, 5.2, -60], 14, 1],
  brick: [[0, 0, 0], [0, 0, 0], 15.6], tree: [[0, 0, 0], [0, 0, 0], 9.5], front: [[0, 0, 0], [0, 0, 0], 9.5], cart: [[0, 0, 0], [0, 0, 0], 9.5], people: [[704, 3.75, -204.2], [704, 3.4, -202.6], 9.5], camp: [[0, 0, 0], [0, 0, 0], 16.8], pier: [[0, 0, 0], [0, 0, 0], 9.5], yard: [[0, 0, 0], [0, 0, 0], 9.5], depot: [[0, 0, 0], [0, 0, 0], 10], stop: [[0, 0, 0], [0, 0, 0], 9.5], car: [[704, 3.6, -205], [704, 2.8, -199.6], 9.5],      // close, for the finest models
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ executablePath: process.env.CHROME, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: W, height: H } }); p.on('pageerror', (e) => console.log('ERROR', e.message)); p.on('console', (m) => { if (m.type() === 'error') console.log(m.text().slice(0, 400)); });
  await p.goto(`${process.env.GAME_URL ?? 'http://localhost:5173/'}?q=${q}`); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await p.evaluate(() => { document.querySelector('[data-a=new]').click(); document.querySelector('[data-a=play]').click(); });
  await p.evaluate(async () => { const g = game; g.manual = true; while (g.loadingUltra || g.loadingDense) await new Promise((r) => setTimeout(r, 200)); g.crowd.update = () => {}; g.crowd.peds = []; g.vehicles.length = 0; document.getElementById('ui').style.visibility = 'hidden'; g.weather.update = () => {}; g.cam.update = () => {}; });
  for (const k of only ? only.split(',') : Object.keys(SHOTS)) {
    const r = await p.evaluate(async ([k, s]) => {
      const g = game, M = g.M, P = g.player, L = M.lm, G = (x, z) => M.landY(x, z); let [e, t, h, rain = 0] = s; const o = L.sanphet, f = M.farm;
      if (k === 'temple') { e = [o.x + 62, G(o.x + 62, o.z + 58) + 1.7, o.z + 58]; t = [o.x, 13, o.z - 6]; }
      if (k === 'field') { e = [f.x + 34, G(f.x + 34, f.z + 40) + 1.7, f.z + 40]; t = [f.x - 40, 3.5, f.z - 60]; }
      const by = (m, d, h, y) => { const q = M.items.find((i) => i.m === m), s = Math.sin(q.yaw), c = Math.cos(q.yaw); e = [q.x + d * s + d * .4 * c, q.y + h, q.z + d * c - d * .4 * s]; t = [q.x, q.y + y, q.z]; };
      if (k === 'brick') by('chedi_s', 7.5, 1.7, 2.4); if (k === 'tree') by('mango', 4.4, 1.7, 2.2); if (k === 'front') by('shopwood', 12, 1.8, 2.6); if (k === 'cart') by('cart0', 2.6, 1.6, .9);
      if (k === 'yard') by('fence', 7, 1.8, .7); if (k === 'depot') by('forklift', 6, 1.8, 1); if (k === 'stop') by('busshelter', 6, 1.8, 1.4);
      if (k === 'camp') { const q = M.camps[6]; e = [q.x + 4.2, G(q.x, q.z) + 1.7, q.z + 3.4]; t = [q.x, G(q.x, q.z) + .5, q.z]; }
      if (k === 'pier') { const w = M.piers[1], a = w.yaw; e = [w.x + 1 * Math.sin(a) * 5, 3.3, w.z + Math.cos(a) * 5]; t = [w.x - Math.sin(a) * 3 + Math.cos(a) * 1.5, 1.2, w.z - Math.cos(a) * 3 - Math.sin(a) * 1.5]; }
      if (k === 'people') ['woman', 'man', 'officer'].forEach((q, i) => { const o = new g.Person(q, 703 + i, -202.4 + .2 * i, Math.PI); g.crowd.peds.push(o); });
      if (k === 'car') { const v = new g.Vehicle('sedan', 704, -199.6, .7); g.vehicles.push(v); }
      if (k === 'river') { const w = M.piers[0]; e = [w.x, 3.6, w.z]; t = [w.x + (w.bx - w.x) * 6, 1.5, w.z + (w.bz - w.z) * 6 + 40]; }
      if (k === 'shop') { const d = g.gang.shopO, a = g.gang.spot(d, -4, 5.2), c = g.gang.spot(d, -5, -6); e = [a.x, a.y + 1.65, a.z]; t = [c.x, a.y + 1.2, c.z]; }
      Object.assign(P, { x: e[0], y: e[1] - 1.65, z: e[2], down: 0 }); g.hour = h; g.weather.rain = rain; g.world.rain = rain; if (g.weather.wet !== undefined) g.weather.wet = rain; g.time = 40;
      const c = g.cam.c; c.position.set(...e); c.lookAt(...t); c.fov = 62; c.updateProjectionMatrix(); c.updateMatrixWorld(); g.cam.d = 0;
      if (g.world.xr) { for (let i = 0; i < 400; i++) { g.world.begin(c); g.world.finish(); if (!g.world.fine.jobs) break; await new Promise((q) => setTimeout(q, 50)); } }
      if (g.post) g.post.reset = 1; for (let i = 0; i < 3; i++) g.render(.3); const gl = g.R.getContext(), px = new Uint8Array(4), done = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); done(); const T = [];
      g.R.info.autoReset = false; g.R.info.reset(); g.render(.02); done(); const n = { ...g.R.info.render }; g.R.info.autoReset = true;
      for (let i = 0; i < (g.post ? 9 : 2); i++) { const t0 = performance.now(); g.render(.02); done(); T.push(performance.now() - t0); } T.sort((a, b) => a - b);
      return { fine: g.world.fine.total | 0, calls: n.calls, triangles: n.triangles, ms: Math.round(T[T.length >> 1]) };
    }, [k, SHOTS[k]]);
    await p.evaluate(() => { game.render(.001); }); await p.screenshot({ path: path.join(out, `${k}.png`) }); console.log(k.padEnd(8), JSON.stringify(r));
  }
  await b.close();
})();
