// Who do you want to be? Comes before every start: the person stands there as in the game, can be turned with a finger or the mouse.
import { url } from './assets.js';
import { CAST } from './people.js';
import { clamp, damp, wrap } from './util.js';
import * as M from './map.js';

export class Pick {
  /** done(): the choice is made; back(): to the title. */
  constructor(g, label, done, back) {
    const p = g.player; Object.assign(this, { g, done, back, i: Math.max(0, CAST.findIndex((c) => c[0] === p.kind)), face: .5, turn: .35, tool: p.tool });
    g.pick = this; p.tool = 0; p.y = M.landY(p.x, p.z); p.play('Idle');
    const e = this.e = document.createElement('div'); e.id = 'pick';
    e.innerHTML = `<div class="stage"><button data-a="prev" aria-label="คนก่อนหน้า">‹</button><button data-a="next" aria-label="คนถัดไป">›</button></div>
      <div class="side"><h2>เลือกตัวละคร</h2><div class="faces">${CAST.map(([, t], i) => `<button data-i="${i}" aria-label="${t}" style="--x:${i % 5};--y:${Math.floor(i / 5)}"></button>`).join('')}</div><b class="name" role="status"></b><div class="go"><button data-a="back" class="quiet">กลับ</button><button data-a="play">${label}</button></div></div>`;
    e.style.setProperty('--cast', `url(${new URL(url('cast.webp'), document.baseURI)})`);
    document.getElementById('ui').append(e);
    e.onclick = (q) => { const b = q.target.closest('button'); if (!b) return; if (b.dataset.i) this.show(+b.dataset.i); else this[b.dataset.a](); };
    const st = e.querySelector('.stage'); let drag = null;
    st.onpointerdown = (q) => { if (q.target !== st) return; drag = q.clientX; st.setPointerCapture(q.pointerId); };
    st.onpointermove = (q) => { if (drag === null) return; this.turn += (q.clientX - drag) * .012; drag = q.clientX; this.held = 3; };
    st.onpointerup = st.onpointercancel = () => { drag = null; };
    this.key = (q) => { const f = { ArrowLeft: 'prev', KeyA: 'prev', ArrowRight: 'next', KeyD: 'next', Enter: 'play', Space: 'play', Escape: 'leave' }[q.code]; if (!f || !this.e.isConnected) return; q.preventDefault(); q.stopImmediatePropagation(); if (!q.repeat) this[f === 'leave' ? 'back' : f](); };
    addEventListener('keydown', this.key, true);
    this.back = () => { this.close(); back(); };
    this.show(this.i, true);
  }

  show(i, first) {
    const g = this.g, p = g.player, n = CAST.length; this.i = (i + n) % n; p.kind = CAST[this.i][0]; p.shirt = p.pants = p.skin = [1, 1, 1];
    this.e.querySelector('.name').textContent = CAST[this.i][1];
    this.e.querySelectorAll('.faces button').forEach((b, k) => { b.classList.toggle('on', k === this.i); b.setAttribute('aria-pressed', k === this.i); });
    this.e.querySelector('.faces .on').scrollIntoView({ block: 'nearest', inline: 'nearest' });
    if (!first) { this.turn = .35; this.held = 0; p.play('Wave'); if (p.clip !== 'Wave') p.play('Idle'); this.wave = 1.6; }
  }
  prev() { this.show(this.i - 1); }
  next() { this.show(this.i + 1); }

  play() {
    const g = this.g, k = CAST[this.i][0];
    g.keep('who', k); g.online.me.kind = this.i; if (g.set.net) g.keep('net', { ...g.online.me });
    this.close(); this.done();
  }

  close() { const g = this.g; removeEventListener('keydown', this.key, true); this.e.remove(); g.pick = null; g.player.tool = this.tool; g.player.play('Idle'); g.cam.c.clearViewOffset(); g.cam.ty = undefined; }

  /** The camera stands in front; the person moves aside for the panel. */
  cam(C, dt) {
    const g = this.g, p = g.player, c = C.c, w = innerWidth, h = innerHeight, wide = w > h;
    if ((this.held = (this.held ?? 0) - dt) < 0) this.turn = damp(this.turn, .35 + .2 * Math.sin(performance.now() / 2600), 1.6, dt);
    if (this.wave > 0 && (this.wave -= dt) <= 0) p.play('Idle');
    p.yaw = wrap(this.face + this.turn); p.tick(dt);
    const d = wide ? 4.5 : 7.4, y = p.y + .93;
    c.position.set(p.x + Math.sin(this.face) * d, y + .25, p.z + Math.cos(this.face) * d); c.lookAt(p.x, y, p.z);
    if (c.fov !== 30) c.fov = 30;
    c.setViewOffset(w, h, wide ? clamp(w * .19, 0, 330) : 0, wide ? 0 : h * .25, w, h); c.updateMatrixWorld(); C.d = d;
  }
}
