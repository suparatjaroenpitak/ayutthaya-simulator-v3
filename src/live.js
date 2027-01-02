// How many people are playing right now, alone or with friends. A game that is on screen leaves a sign of life in the database once a minute:
// a random number that is new every time and the time of the server, nothing about the person. It is taken away when the game ends.
const BEAT = 60e3, GONE = 150e3, LOOK = 30e3;
const NOW = JSON.stringify({ '.sv': 'timestamp' });

export class Live {
  constructor(url, show) {
    Object.assign(this, { url, show, n: null, off: null, on: false, id: [...crypto.getRandomValues(new Uint8Array(8))].map((v) => v.toString(16).padStart(2, '0')).join('') });
    if (!url) return;
    addEventListener('pagehide', () => this.bye());
    document.addEventListener('visibilitychange', () => { if (document.hidden) this.bye(); else this.tick(); });
    setInterval(() => this.tick(), LOOK); this.tick();
  }

  at(p) { return this.url.replace('live.json', p + '.json'); }

  async ask(p, o) {
    if (this.shut) return undefined;
    try { const r = await fetch(this.at(p), { signal: AbortSignal.timeout(8000), ...o }); if (r.status === 401) this.shut = true; return r.ok ? await r.json() : undefined; } catch { return undefined; }      // 401: the rules in the database are older than this game
  }

  play() { this.on = true; return this.tick(); }

  async tick() {
    if (!this.url || document.hidden) return;
    const t = performance.now();
    if (this.on && !(t - this.sent < BEAT - 1e3)) {
      this.sent = t; const v = await this.ask('live/' + this.id, { method: 'PUT', body: NOW });
      if (document.hidden) { this.bye(); return; }
      if (Number.isFinite(v)) this.off = v - Date.now(); else this.sent = undefined;
    }
    if (!this.on || document.querySelector('.menu .stat')) await this.look();      // the number is only fetched where somebody can read it
  }

  async look() {
    if (this.off === null) { const v = await this.ask('clock', { method: 'PUT', body: NOW }); if (!Number.isFinite(v)) return; this.off = v - Date.now(); }      // clocks of phones are often wrong: ask the server for its own
    const now = Date.now() + this.off, r = await this.ask('live', { cache: 'no-store' });
    if (r === undefined) { this.n = null; this.show(); return; }           // no answer is not the same as nobody
    const L = Object.entries(r ?? {});
    this.n = L.filter(([, v]) => Number.isFinite(v) && now - v < GONE).length; this.show();
    for (const [k, v] of L.filter(([, v]) => !(now - v < GONE * 4)).slice(0, 5)) { void v; this.ask('live/' + encodeURIComponent(k), { method: 'DELETE' }); }      // phones that lost their battery or net
  }

  bye() { if (this.sent === undefined || this.shut) return; this.sent = undefined; fetch(this.at('live/' + this.id), { method: 'DELETE', keepalive: true }).catch(() => {}); }
}
