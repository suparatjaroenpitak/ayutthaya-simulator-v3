// Pictures of the guns for the shop and the bag: public/assets/arms.webp. Needs Playwright and a running `npx vite --port 5320`.
const { chromium } = require(process.env.NODE_PATH ? process.env.NODE_PATH + '/playwright' : 'playwright'), fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] }), p = await (await b.newContext({ viewport: { width: 1100, height: 700 }, deviceScaleFactor: 1 })).newPage();
  p.on('pageerror', (e) => console.log('ERR', e.message));
  await p.goto((process.env.DEV_URL ?? 'http://localhost:5320/') + 'look.html?fov=10'); await p.waitForFunction('window.ready', null, { timeout: 80000 });
  const d = await p.evaluate(async () => {
    const { ICONS } = await import('/src/arms.js'), { loadDense } = await import('/src/assets.js'); await A.late; await loadDense(['arms', 'props']);
    const s = w.scene, W = 1100, H = 700, tall = 2 * Math.tan(5 * Math.PI / 180) * 20, k = tall / H;              // metres of a pixel
    window.extra = (w) => ICONS.forEach((id, i) => {
      const m = A.models[id], z = Math.min(208 * k / m.size[1], 90 * k / m.size[2]), x = (-W / 2 + 110 + i % 5 * 220) * k, y = (H / 2 - 50 - Math.floor(i / 5) * 100) * k, c = (m.min[2] + m.max[2]) / 2, h = (m.min[1] + m.max[1]) / 2;
      w.batch(id, 'h').push([0, 0, -z, 0, 0, z, 0, 0, z, 0, 0, 0, x - z * c, 300 + y - z * h, 0, 1]);
    });
    const shot = (bg) => {
      look({ x: 0, y: 300, z: 20, tx: 0, ty: 300, tz: 0, h: 11, sh: 8 });
      const off = []; s.traverse((o) => { if (o.isMesh && o.visible && !Object.entries(w.batches).some(([n, q]) => q?.mesh === o && ICONS.some((id) => n === id + 'h'))) { o.visible = false; off.push(o); } });
      const R = window.renderer, cam = window.camera, was = s.background; s.background = new THREE.Color(bg); R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure *= 1.5; R.render(s, cam); R.toneMappingExposure /= 1.5; s.background = was; for (const o of off) o.visible = true;
      const c = document.createElement('canvas'); c.width = W; c.height = H; const q = c.getContext('2d'); q.drawImage(R.domElement, 0, 0); return [c, q, q.getImageData(0, 0, W, H)];
    };
    const [, , a] = shot(0x000000), [c, q, e] = shot(0xffffff), o = q.createImageData(W, H), hi = e.data[0] - a.data[0];
    for (let i = 0; i < a.data.length; i += 4) { const al = Math.min(1, Math.max(0, 1 - (e.data[i + 1] - a.data[i + 1]) / hi)); o.data[i + 3] = al * 255; for (let j = 0; j < 3; j++) o.data[i + j] = al > .02 ? Math.min(255, a.data[i + j] / al) : 0; }
    q.putImageData(o, 0, 0); return c.toDataURL('image/webp', .9);
  });
  const f = path.join(__dirname, '../public/assets/arms.webp'); fs.writeFileSync(f, Buffer.from(d.split(',')[1], 'base64')); console.log(fs.statSync(f).size, 'bytes'); await b.close();
})();
