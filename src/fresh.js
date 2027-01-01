// A tab that stays open for days keeps playing the old game. So the page asks now and then (and whenever somebody comes back to it) which
// version is on the server: on the title screen it loads that by itself, during the game a button offers it, and the game is saved first.
const NAME = /assets\/index-[\w-]+\.js/, DONE = 'ayutthaya.fresh';

export class Fresh {
  constructor(g, every = 6e5) {
    this.g = g; this.mine = [...document.scripts].map((s) => s.src.match(NAME)?.[0]).find(Boolean); this.last = Date.now();
    if (!this.mine) return;                                      // the development server
    document.addEventListener('visibilitychange', () => { if (!document.hidden && Date.now() - this.last > 2e4) this.look(); });
    addEventListener('pageshow', (e) => { if (e.persisted) this.look(); });
    setInterval(() => { if (!document.hidden) this.look(); }, every);
  }

  async look() {
    this.last = Date.now();
    try {
      const r = await fetch(location.pathname, { cache: 'no-store' }), n = r.ok && (await r.text()).match(NAME)?.[0];
      if (!n || n === this.mine || this.el) return;
      const g = this.g, title = document.getElementById('load');
      // loaded already and still the old one: some cache in between, no endless loading
      if (!g.on && !g.online.on && title && !title.classList.contains('hide') && sessionStorage.getItem(DONE) !== n) { sessionStorage.setItem(DONE, n); location.reload(); return; }
      const b = this.el = document.createElement('button'); b.id = 'fresh'; b.textContent = 'มีเวอร์ชันใหม่ · แตะเพื่ออัปเดต';
      b.onclick = () => { if (g.on) g.save(); location.reload(); };
      document.getElementById('ui').append(b);
    } catch { /* offline: next time */ }
  }
}
