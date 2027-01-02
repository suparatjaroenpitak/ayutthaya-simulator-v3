// Contact sheets of single models, to compare them with the reference pictures.
//   GAME_URL=http://localhost:5310/ node tests/studio.cjs OUT_DIR [quality] [first-last | name,name...]
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const [out = 'studio', q = 'high', which = '1-100'] = process.argv.slice(2), T = +(process.env.SIZE ?? 300), COLS = +(process.env.COLS ?? 5), ZOOM = process.env.ZOOM ?? 1;      // ZOOM=3: closer
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const b = await chromium.launch({ executablePath: process.env.CHROME, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: T, height: T } }); p.on('pageerror', (e) => console.log('ERROR', e.message));
  await p.goto(`${process.env.GAME_URL ?? 'http://localhost:5173/'}?q=${q}`); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await p.evaluate(() => { document.querySelector('[data-a=new]').click(); document.querySelector('[data-a=play]').click(); });
  const names = await p.evaluate(async (which) => {
    const g = game; g.manual = true; while (g.loadingUltra || g.loadingDense) await new Promise((r) => setTimeout(r, 200));
    g.crowd.update = () => {}; g.crowd.peds = []; g.vehicles.length = 0; document.getElementById('ui').style.visibility = 'hidden'; g.hour = 10; g.time = 40; g.player.draw = () => {}; g.weather.update = () => {}; g.cam.update = () => {};
    const L = Object.entries(g.A.models), [a, z] = which.split('-').map(Number);
    return z ? L.filter(([, m]) => m.no >= a && m.no <= z).sort((u, v) => u[1].no - v[1].no).map(([k]) => k) : which.split(',');
  }, which);
  const shots = [];
  for (const k of names) {
    await p.evaluate(async ([k, ZOOM, YAW]) => {
      const g = game, m = g.A.models[k], kind = m.kind; if (!['building', 'temple', 'ruin', 'tree', 'prop', 'small'].includes(kind)) m.kind = 'prop';      // cars and guns are drawn by their owners otherwise
      const o = { m: k, x: 0, y: 300, z: 0, yaw: YAW }, P = g.player;
      g.world.insert(o); Object.assign(P, { x: 40, y: 300, z: 40, vy: 0, down: 0 });
      const c = g.cam.c, C = [0, 1, 2].map((i) => (m.min[i] + m.max[i]) / 2), R = Math.max(.02, Math.hypot(...[0, 1, 2].map((i) => m.max[i] - m.min[i])) / 2), d = R / Math.sin(.26) * .95 / ZOOM;
      c.near = d / 50; c.fov = 30; c.position.set(C[0] - d * .48, 300 + C[1] + d * .3, d * .82 + C[2]); c.lookAt(C[0], 300 + C[1], C[2]); c.updateProjectionMatrix(); c.updateMatrixWorld();
      if (g.world.xr) for (let i = 0; i < 200; i++) { g.world.begin(c); g.world.finish(); if (!g.world.fine.jobs) break; await new Promise((q) => setTimeout(q, 30)); }
      if (g.post) g.post.reset = 1; for (let i = 0; i < 4; i++) g.render(.02);
      g.world.remove(o); m.kind = kind;
    }, [k, +ZOOM, +(process.env.YAW ?? 0)]);
    shots.push([k, (await p.screenshot({ type: 'jpeg', quality: 90 })).toString('base64')]);
  }
  const s = await b.newPage({ viewport: { width: COLS * T, height: Math.ceil(shots.length / COLS) * T } });
  await s.setContent(`<style>body{margin:0;display:grid;grid-template-columns:repeat(${COLS},${T}px)}div{position:relative;height:${T}px}b{position:absolute;left:6px;top:4px;font:bold 17px sans-serif;color:#012}</style>` + shots.map(([k, d]) => `<div><img src="data:image/jpeg;base64,${d}"><b>${k}</b></div>`).join(''));
  await s.screenshot({ path: path.join(out, `${which.replace(/[^\w-]+/g, '_').slice(0, 40)}.png`) });
  await b.close();
})();
