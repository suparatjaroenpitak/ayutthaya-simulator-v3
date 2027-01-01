// Contact sheet of rooms, seen from their middle at eye height.
//   GAME_URL=http://localhost:5310/ node tests/inside.cjs OUT.png QUALITY model:room:degrees ...
const { chromium } = require('playwright');
const [out, q = 'high', ...L] = process.argv.slice(2), W = 640, H = 400, COLS = 3;
(async () => {
  const b = await chromium.launch({ executablePath: process.env.CHROME, args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: W, height: H } }); p.on('pageerror', (e) => console.log('ERROR', e.message));
  await p.goto(`${process.env.GAME_URL ?? 'http://localhost:5173/'}?q=${q}`); await p.waitForFunction('window.game?.ready', null, { timeout: 60000 }); await p.evaluate(() => { document.querySelector('[data-a=new]').click(); document.querySelector('[data-a=play]').click(); });
  await p.evaluate(async () => { const g = game; g.manual = true; while (g.loadingUltra || g.loadingDense) await new Promise((r) => setTimeout(r, 200)); g.crowd.update = () => {}; g.crowd.peds = []; document.getElementById('ui').style.visibility = 'hidden'; g.hour = 10.5; g.time = 40; g.player.draw = () => {}; g.weather.update = () => {}; g.cam.update = () => {}; });
  const shots = [];
  for (const v of L) {
    const [m, r, a] = v.split(':');
    await p.evaluate(async ([m, r, a]) => {
      const g = game, o = g.M.items.find((o) => o.m === m && !o.gone), k = g.A.models[m].rooms?.[r] ?? [0, .2, 0], c = Math.cos(o.yaw), s = Math.sin(o.yaw), h = a * Math.PI / 180;
      const x = o.x + k[0] * c + k[2] * s, y = o.y + k[1], z = o.z - k[0] * s + k[2] * c, u = Math.sin(h), w = Math.cos(h), C = g.cam.c;
      Object.assign(g.player, { x, y, z, vy: 0, down: 0 });
      C.fov = 72; C.position.set(x - (u * c + w * s) * .9, y + 1.62, z - (-u * s + w * c) * .9); C.lookAt(x + (u * c + w * s) * 3, y + .75, z + (-u * s + w * c) * 3); C.updateProjectionMatrix(); C.updateMatrixWorld();
      for (let i = 0; i < 8; i++) g.render(.1);
      if (g.world.xr) for (let i = 0; i < 60 && g.world.fine.jobs; i++) { g.render(.02); await new Promise((q) => setTimeout(q, 20)); }
    }, [m, +r, +a]);
    shots.push([v, (await p.screenshot({ type: 'jpeg', quality: 88 })).toString('base64')]);
  }
  const s = await b.newPage({ viewport: { width: COLS * W, height: Math.ceil(shots.length / COLS) * H } });
  await s.setContent(`<style>body{margin:0;display:grid;grid-template-columns:repeat(${COLS},${W}px)}div{position:relative;height:${H}px}b{position:absolute;left:6px;top:4px;font:bold 17px sans-serif;color:#fff;text-shadow:0 0 3px #000}</style>` + shots.map(([k, d]) => `<div><img src="data:image/jpeg;base64,${d}"><b>${k}</b></div>`).join(''));
  await s.screenshot({ path: out });
  await b.close();
})();
