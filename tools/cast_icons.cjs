// Faces of the people for the choice before the game: public/assets/cast.webp (5 in a row). Needs Playwright and the built game on GAME_URL.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await (await b.newContext({ viewport: { width: 400, height: 400 } })).newPage();
  p.on('pageerror', (e) => console.log('ERR', e.message));
  await p.goto((process.env.GAME_URL ?? 'http://localhost:5310/') + '?q=mid'); await p.waitForFunction('window.game?.ready', null, { timeout: 80000 });
  const d = await p.evaluate(async () => {
    const g = game, N = 192, P = g.player, R = g.R, w = g.world, s = g.scene, out = document.createElement('canvas'), q = out.getContext('2d'); g.manual = true; out.width = N * 5; out.height = N * 3; document.querySelector('[data-a=new]').click();
    R.setPixelRatio(1); R.setSize(N * 2, N * 2, false); const c = g.cam.c;
    for (let i = 0; i < 15; i++) {
      const K = g.pick; K.show(i); P.play('Idle'); P.mix = 1; P.wave = 0; K.held = 9; K.turn = .3; P.t = .5; g.post?.dispose(); g.post = null; g.render(.001);
      const h = P.y + P.tall * g.A.joints.head[1] - .01; c.clearViewOffset(); c.aspect = 1; c.fov = 8.4; c.updateProjectionMatrix(); c.position.set(P.x + Math.sin(K.face) * 4, h + .03, P.z + Math.cos(K.face) * 4); c.lookAt(P.x, h, P.z); c.updateMatrixWorld();
      const off = []; s.traverse((o) => { if ((o.isMesh || o.isLine || o.isPoints || o.isLineSegments) && o.visible && !Object.entries(w.batches).some(([n, z]) => z?.mesh === o && n.startsWith('#' + P.kind))) { o.visible = false; off.push(o); } });
      const was = s.background, shot = (bg) => { const THREE = s.fog.color.constructor; s.background = new THREE(bg); R.render(s, c); const e = document.createElement('canvas'); e.width = e.height = N; const x = e.getContext('2d'); x.drawImage(R.domElement, 0, 0, N, N); return x.getImageData(0, 0, N, N); }, f = s.fog; const a = shot(0), z = shot(0xffffff); s.background = was; void f; for (const o of off) o.visible = true;
      const m = new ImageData(N, N), hi = z.data[1] - a.data[1] || 255; for (let k = 0; k < m.data.length; k += 4) { const al = Math.min(1, Math.max(0, 1 - (z.data[k + 1] - a.data[k + 1]) / hi)); m.data[k + 3] = al * 255; for (let j = 0; j < 3; j++) m.data[k + j] = al > .02 ? Math.min(255, a.data[k + j] / al * 1.15) : 0; }
      m.data.fill(0, N * (N - 4) * 4);                              // nothing at the edge that could show in the picture below
      q.putImageData(m, i % 5 * N, Math.floor(i / 5) * N);
    }
    return out.toDataURL('image/webp', .88);
  });
  const f = path.join(__dirname, '../public/assets/cast.webp'); fs.writeFileSync(f, Buffer.from(d.split(',')[1], 'base64')); console.log(fs.statSync(f).size, 'bytes'); await b.close();
})();
