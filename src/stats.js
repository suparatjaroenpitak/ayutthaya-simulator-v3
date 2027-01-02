// How many people have played, and how many times. The database holds two totals and nothing about anybody: this browser remembers by itself that it was counted.
import CONFIG from './online.config.js';
import { Live } from './live.js';

const KEY = 'ayutthaya.counted', REST = 18e5;                          // somebody who reloads or comes back within half an hour is still at the same game
const Q = new URLSearchParams(location.search), EMU = ['localhost', '127.0.0.1'].includes(location.hostname) && Q.has('emu');
const URL_ = EMU ? 'http://127.0.0.1:9000/stats.json?ns=demo-ayutthaya-default-rtdb' : navigator.webdriver || !CONFIG.databaseURL ? '' : CONFIG.databaseURL + '/stats.json';      // tests are no players
const num = (v) => (Number.isSafeInteger(v) && v >= 0 ? v : 0);

export class Stats {
  constructor(url = URL_) { this.url = url; this.all = null; this.live = new Live(url.replace('stats.json', 'live.json'), () => this.show()); this.load(); }

  async ask(o) {
    if (!this.url) return null;
    try { const r = await fetch(this.url, { signal: AbortSignal.timeout(8000), ...o }); return r.ok ? await r.json() : null; } catch { return null; }
  }

  async load() {
    const r = await this.ask({ cache: 'no-store' });
    if (r) { this.all = { players: num(r.players), plays: num(r.plays) }; this.show(); }
  }

  /** A game begins. */
  async count() {
    let was = 0;
    try { was = +localStorage.getItem(KEY) || 0; } catch { return; }      // a browser that remembers nothing would be new every time
    const now = Date.now();
    if (now >= was && now - was < REST) return;
    const one = { '.sv': { increment: 1 } };
    const r = await this.ask({ method: 'PATCH', body: JSON.stringify(was ? { plays: one } : { plays: one, players: one }) });
    if (!r) return;                                                       // not counted: the next game tries again
    try { localStorage.setItem(KEY, now); } catch { /* full */ }
    await this.load();
  }

  get html() {
    const a = this.all, l = this.live.n, n = (v) => `<b>${v.toLocaleString('en-US')}</b>`;
    return (l === null ? '' : `<span class="live"><i></i>กำลังเล่นอยู่ตอนนี้ ${n(l)} คน</span>`) + (a?.plays ? `<span>ผู้เล่นทั้งหมด ${n(a.players)} คน · เล่นไปแล้ว ${n(a.plays)} ครั้ง</span>` : '');
  }

  show() { for (const e of document.querySelectorAll('.stat')) { e.innerHTML = this.html; e.hidden = !this.html; } }
}
