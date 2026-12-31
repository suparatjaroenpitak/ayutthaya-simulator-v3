// Keeps the game smooth: even steps of time, and just enough picture for the device.
// Two things can be made cheaper: the pixels (px) and how far the finely modelled levels reach (work). Every change is tried and
// taken back when it does not help, for example because the screen itself shows no more than 30 pictures a second.
const PX = [1, .85, .72, .62, .55], WORK = [1, .8, .62], SOON = 1 / 52, BAD = 1 / 34, GOOD = 1 / 57, N = 40;

export class Pace {
  constructor(set, stuck) { this.set = set; this.stuck = stuck; this.reset(); }

  reset() { this.i = { px: 0, work: 0 }; this.dead = { px: 0, work: 0 }; this.no = 0; this.t = 0; this.L = []; this.wait = 1.5; this.trial = null; this.fine = 0; this.lost = 0; this.avg = 0; this.debt = 0; }

  get px() { return PX[this.i.px]; }
  get work() { return WORK[this.i.work]; }

  /** The time step of the game: the frame time without its jitter, but never drifting away from the clock. */
  step(raw) {
    if (raw > .1) { this.avg = 0; this.debt = 0; return .05; }
    this.avg = this.avg ? this.avg + (raw - this.avg) * .15 : raw;
    const dt = Math.min(.05, Math.max(0, this.avg + this.debt * .12));
    this.debt = Math.max(-.1, Math.min(.1, this.debt + raw - dt));
    return dt;
  }

  change(k, d, m) { this.trial = { k, d, m }; this.i[k] += d; this.wait = .6; this.L = []; this.set(k); }

  /** One frame took raw seconds. */
  tick(raw) {
    if (raw > .5) { this.L = []; this.wait = 1; return; }
    this.t += raw;
    if ((this.wait -= raw) > 0) return;
    this.L.push(raw);
    if (this.L.length < N) return;
    const m = this.L.sort((a, b) => a - b)[N / 2], T = this.trial;
    this.L = []; this.trial = null;
    if (T) {
      const back = T.d > 0 ? m > T.m * .94 : m > SOON;
      if (back) { this.i[T.k] -= T.d; this.set(T.k); this.wait = .6; if (T.d > 0) this.dead[T.k] = this.t + 60; else this.no = this.t + 120; return; }
    }
    if (this.heavy && m > .038 && ++this.lost > 1) { this.lost = 0; this.stuck?.(); return; }          // a level made for stronger devices: do not try for long
    if (m > SOON) {
      this.fine = 0;
      const can = { px: this.i.px < (m > BAD ? PX.length - 1 : 2) && this.t > this.dead.px, work: this.i.work < WORK.length - 1 && this.t > this.dead.work }, k = can.px ? 'px' : can.work ? 'work' : null;
      if (k) this.change(k, 1, m); else if (m > .038 && ++this.lost > 4) { this.lost = 0; this.stuck?.(); }           // under 26 pictures a second and nothing left to try
    } else if (m < GOOD && this.t > this.no) {
      if ((this.fine += N * m) > 15) { this.fine = 0; const k = this.i.work ? 'work' : this.i.px ? 'px' : null; if (k) this.change(k, -1, m); }
    }
  }
}
