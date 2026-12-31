// Fixed cameras: the same places, hours and weather every time, to compare pictures before and after a change.
//   GAME_URL=http://localhost:5310/ node tests/shots.cjs OUT_DIR [quality] [name,name...]
// Prints draw calls, triangles and the time of one frame (software rendering here: only good for comparing two runs on one machine).
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [out = 'shots', q = 'high', only = ''] = process.argv.slice(2), W = +(process.env.W ?? 800), H = +(process.env.H ?? 450);
const SHOTS = {                                                   // [x, y, z] of the eye, the point it looks at, hour, rain
  street: [[704, 3.9, -205], [698, 5.2, -60], 9.5], morning: [[704, 3.9, -205], [698, 6.5, -60], 7.1], temple: [[0, 0, 0], [0, 0, 0], 16.6], field: [[0, 0, 0], [0, 0, 0], 8.2], river: [[0, 0, 0], [0, 0, 0], 17.3],
  shop: [[0, 0, 0], [0, 0, 0], 11], night: [[704, 3.9, -205], [698, 5.2, -60], 20.5], rain: [[704, 3.9, -205], [698, 5.2, -60], 14, 1],
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ executablePath: process.env.CHROME, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: W, height: H } }); p.on('pageerror', (e) => console.log('ERROR', e.message)); p.on('console', (m) => { if (m.type() === 'error') console.log(m.text().slice(0, 400)); });
  await p.goto(`${process.env.GAME_URL ?? 'http://localhost:5173/'}?q=${q}`); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await p.click('[data-a=new]');
  await p.evaluate(async () => { const g = game; g.manual = true; while (g.loadingUltra) await new Promise((r) => setTimeout(r, 200)); g.crowd.update = () => {}; g.crowd.peds = []; g.vehicles.length = 0; document.getElementById('ui').style.visibility = 'hidden'; g.weather.update = () => {}; g.cam.update = () => {}; });
  for (const k of only ? only.split(',') : Object.keys(SHOTS)) {
    const r = await p.evaluate(([k, s]) => {
      const g = game, M = g.M, P = g.player, L = M.lm, G = (x, z) => M.landY(x, z); let [e, t, h, rain = 0] = s; const o = L.sanphet, f = M.farm;
      if (k === 'temple') { e = [o.x + 62, G(o.x + 62, o.z + 58) + 1.7, o.z + 58]; t = [o.x, 13, o.z - 6]; }
      if (k === 'field') { e = [f.x + 34, G(f.x + 34, f.z + 40) + 1.7, f.z + 40]; t = [f.x - 40, 3.5, f.z - 60]; }
      if (k === 'river') { const w = M.piers[0]; e = [w.x, 3.6, w.z]; t = [w.x + (w.bx - w.x) * 6, 1.5, w.z + (w.bz - w.z) * 6 + 40]; }
      if (k === 'shop') { const d = g.gang.shopO, a = g.gang.spot(d, -4, 5.2), c = g.gang.spot(d, -5, -6); e = [a.x, a.y + 1.65, a.z]; t = [c.x, a.y + 1.2, c.z]; }
      Object.assign(P, { x: e[0], y: e[1] - 1.65, z: e[2], down: 0 }); g.hour = h; g.weather.rain = rain; g.world.rain = rain; if (g.weather.wet !== undefined) g.weather.wet = rain; g.time = 40;
      const c = g.cam.c; c.position.set(...e); c.lookAt(...t); c.fov = 62; c.updateProjectionMatrix(); c.updateMatrixWorld(); g.cam.d = 0;
      if (g.post) g.post.reset = 1; for (let i = 0; i < 3; i++) g.render(.3); const gl = g.R.getContext(), px = new Uint8Array(4), done = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); done(); const T = [];
      g.R.info.autoReset = false; g.R.info.reset(); g.render(.02); done(); const n = { ...g.R.info.render }; g.R.info.autoReset = true;
      for (let i = 0; i < (g.post ? 9 : 2); i++) { const t0 = performance.now(); g.render(.02); done(); T.push(performance.now() - t0); } T.sort((a, b) => a - b);
      return { calls: n.calls, triangles: n.triangles, ms: Math.round(T[T.length >> 1]) };
    }, [k, SHOTS[k]]);
    await p.evaluate(() => { game.render(.001); }); await p.screenshot({ path: path.join(out, `${k}.png`) }); console.log(k.padEnd(8), JSON.stringify(r));
  }
  await b.close();
})();
