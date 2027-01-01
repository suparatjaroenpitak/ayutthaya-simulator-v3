// Keeps the game smooth: even steps of time, and just enough picture for the device.
// Three things can be made cheaper: the pixels (px), how far the finely modelled levels reach (work), and the extras (few: shadows and
// crowds). Every change is tried and taken back when it does not help, for example because the screen shows no more pictures a second.
const PX = [1, .85, .72, .62, .55], WORK = [1, .8, .62], FEW = [0, 1], N = 40;
// pictures a second to reach: when to save, when to save a lot, when there is room again, when the level is too heavy; which of the
// 40 frame times counts (a phone at an even 30 may not miss more than one in six)
const GOAL = { 60: { soon: 1 / 52, bad: 1 / 34, good: 1 / 57, lost: .038, at: .5, gain: .94 }, 30: { soon: .0375, bad: .046, good: .0355, lost: .044, at: .84, gain: .985 } };

export class Pace {
  constructor(set, stuck) { this.set = set; this.stuck = stuck; this.cap = 0; this.reset(); }

  reset() { this.i = { px: 0, work: 0, few: 0 }; this.dead = { px: 0, work: 0, few: 0 }; this.no = 0; this.t = 0; this.L = []; this.wait = 1.5; this.trial = null; this.fine = 0; this.lost = 0; this.avg = 0; this.debt = 0; }

  /** Start where the last game on this device ended, not with a minute of stutter. */
  recall(o) { for (const [k, L] of [['px', PX], ['work', WORK], ['few', FEW]]) this.i[k] = Math.min(L.length - 1, Math.max(0, o?.[k] | 0)); }

  get px() { return PX[this.i.px]; }
  get work() { return WORK[this.i.work]; }
  get few() { return FEW[this.i.few]; }

  /** With a cap: is it time for the next picture? The screen calls 60, 90 or 120 times a second; every picture stays equally long. */
  due(now, last) { return !this.cap || now - last > 1000 / this.cap - 4.5; }

  /** The time step of the game: the frame time without its jitter, but never drifting away from the clock. */
  step(raw) {
    if (raw > .1) { this.avg = 0; this.debt = 0; return .05; }
    this.avg = this.avg ? this.avg + (raw - this.avg) * .15 : raw;
    const dt = Math.min(.05, Math.max(0, this.avg + this.debt * .12));
    this.debt = Math.max(-.1, Math.min(.1, this.debt + raw - dt));
    return dt;
  }

  change(k, d, m, mean) { this.trial = { k, d, m, mean }; this.i[k] += d; this.wait = .6; this.L = []; this.set(k); }

  /** One frame took raw seconds. */
  tick(raw) {
    if (raw > .5) { this.L = []; this.wait = 1; return; }
    this.t += raw;
    if ((this.wait -= raw) > 0) return;
    this.L.push(raw);
    const n = this.L.length, sum = this.L.reduce((a, b) => a + b, 0);
    if (n < N && (n < 14 || sum < 1.3)) return;                     // a slow device is not left to stutter for 40 long frames first
    const G = GOAL[this.cap === 30 ? 30 : 60], mean = sum / n, m = this.L.sort((a, b) => a - b)[Math.floor(n * G.at)], T = this.trial;
    this.L = []; this.trial = null;
    if (T) {
      const back = T.d > 0 ? (this.cap === 30 ? mean > T.mean * G.gain && m > G.soon : m > T.m * G.gain) : m > G.soon;
      if (back) { this.i[T.k] -= T.d; this.set(T.k); this.wait = .6; if (T.d > 0) this.dead[T.k] = this.t + 60; else this.no = this.t + 120; return; }
    }
    if (this.heavy && m > G.lost && ++this.lost > 1) { this.lost = 0; this.stuck?.(); return; }          // a level made for stronger devices: do not try for long
    if (m > G.soon) {
      this.fine = 0;
      const can = { px: this.i.px < (this.cap === 30 || m > G.bad ? PX.length - 1 : 2) && this.t > this.dead.px, work: this.i.work < WORK.length - 1 && this.t > this.dead.work, few: this.cap === 30 && !this.i.few && this.t > this.dead.few }, k = can.px ? 'px' : can.work ? 'work' : can.few ? 'few' : null;
      if (k) this.change(k, k === 'px' && m > G.bad * 1.3 ? Math.min(2, PX.length - 1 - this.i.px) : 1, m, mean); else if (m > G.lost && ++this.lost > 4) { this.lost = 0; this.stuck?.(); }           // too slow and nothing left to try
    } else if (m < G.good && this.t > this.no) {
      if ((this.fine += n * m) > 15) { this.fine = 0; const k = this.i.few ? 'few' : this.i.work ? 'work' : this.i.px ? 'px' : null; if (k) this.change(k, -1, m, mean); }
    }
  }
}
