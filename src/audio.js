// All sounds are synthesised here; there are no audio files.
import { FLEET } from './fleet.js';
export class Sound {
  constructor() { this.on = true; this.last = 0; }

  start() {
    if (this.c) { this.c.resume(); return; }
    const C = window.AudioContext || window.webkitAudioContext;
    if (!C) return;
    const c = this.c = new C(), m = this.m = c.createDynamicsCompressor(), v = this.v = c.createGain();
    m.connect(v); v.connect(c.destination); v.gain.value = this.on ? .7 : 0;
    const b = this.nb = c.createBuffer(1, c.sampleRate * 2, c.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    const e = this.e = { o: c.createOscillator(), o2: c.createOscillator(), f: c.createBiquadFilter(), g: c.createGain() };
    e.o.type = 'sawtooth'; e.o2.type = 'square'; e.f.type = 'lowpass'; e.f.frequency.value = 300; e.g.gain.value = 0;
    e.o.connect(e.f); e.o2.connect(e.f); e.f.connect(e.g); e.g.connect(m); e.o.start(); e.o2.start();
    const s = this.s = { o: c.createOscillator(), g: c.createGain() };
    s.o.type = 'square'; s.g.gain.value = 0; s.o.connect(s.g); s.g.connect(m); s.o.start();
    const a = this.a = { n: this.noise(), f: c.createBiquadFilter(), g: c.createGain() };       // wind / city
    a.f.type = 'lowpass'; a.f.frequency.value = 340; a.g.gain.value = .035; a.n.connect(a.f); a.f.connect(a.g); a.g.connect(m); a.n.start();
  }

  noise() { const n = this.c.createBufferSource(); n.buffer = this.nb; n.loop = true; return n; }

  mute(v) { this.on = !v; if (this.v) this.v.gain.value = v ? 0 : .7; }

  dist(p) { const L = this.ear; return L ? 1 / (1 + (Math.hypot(p.x - L.x, p.z - L.z) / 14) ** 1.6) : 1; }

  burst(f0, f1, len, vol, type = 'lowpass') { if (!this.c || vol < .004) return; const c = this.c, t = c.currentTime, n = this.noise(), f = c.createBiquadFilter(), g = c.createGain(); f.type = type; f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + len); g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(.0005, t + len); n.connect(f); f.connect(g); g.connect(this.m); n.start(t, Math.random()); n.stop(t + len); }

  tone(f0, f1, len, vol, type = 'sine', at = 0) { if (!this.c) return; const c = this.c, t = c.currentTime + at, o = c.createOscillator(), g = c.createGain(); o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + len); g.gain.setValueAtTime(.0001, t); g.gain.linearRampToValueAtTime(vol, t + .012); g.gain.exponentialRampToValueAtTime(.0005, t + len); o.connect(g); g.connect(this.m); o.start(t); o.stop(t + len); }

  hit(p, k) { const n = performance.now(); if (n - this.last < 70) return; this.last = n; const v = k * this.dist(p); this.burst(1500, 120, .28, v * .8); this.tone(140, 50, .2, v * .5, 'triangle'); }

  /** A gun: crack, body, tail */
  shot(k, p) { const id = { auto: 'rifle', semi: 'rifle', bolt: 'rifle', mg: 'rifle', heavy: 'shotgun' }[k] ?? k, v = this.dist(p), b = id === 'shotgun' ? 1.5 : id === 'rifle' ? 1 : .8; this.burst(6500, 700, .07, v * .5 * b, 'highpass'); this.burst(id === 'shotgun' ? 1500 : 2600, 110, .16 * b + .06, v * .75 * b); this.tone(id === 'shotgun' ? 130 : 190, 42, .12 * b, v * .5 * b, 'triangle'); this.burst(900, 120, .7, v * .1 * b); }

  click() { this.burst(5200, 2400, .04, .16, 'bandpass'); this.tone(1900, 900, .03, .05, 'square', .07); }

  ding() { this.tone(1760, 1740, .35, .14); this.tone(2640, 2600, .22, .07); }

  boom(p) { const v = this.dist(p) * 1.6 + .12; this.burst(1800, 60, 1.8, v); this.tone(90, 26, 1.2, v); }

  crumble(p, n) { const v = Math.min(1, .15 + n / 25) * this.dist(p); this.burst(900, 90, .5 + Math.min(2, n / 14), v); for (let i = 0; i < Math.min(6, n); i++) setTimeout(() => this.burst(2600 - i * 250, 260, .14, v * .5), 60 + i * 110 * Math.random()); }

  horn(p) { const v = .22 * this.dist(p); this.tone(420, 415, .35, v, 'square'); this.tone(525, 520, .35, v, 'square'); }

  coin() { this.tone(988, 988, .09, .2, 'square'); this.tone(1319, 1319, .25, .2, 'square', .08); }

  good() { [523, 659, 784, 1047].forEach((f, i) => this.tone(f, f, .35, .16, 'triangle', i * .1)); }

  door(p, roll, open) { const v = this.dist(p); if (roll) { this.burst(2600, 900, .7, v * .35, 'bandpass'); for (let i = 0; i < 5; i++) this.tone(180 + 30 * i, 150, .06, v * .12, 'square', i * .11); return; } this.tone(open ? 340 : 420, open ? 520 : 300, .32, v * .07, 'sawtooth'); this.burst(700, 110, open ? .1 : .16, v * (open ? .3 : .7)); }

  bad() { this.tone(300, 120, .6, .25, 'sawtooth'); }

  bell() { for (const [f, v] of [[220, .3], [441, .2], [662, .12], [1180, .06]]) this.tone(f, f * .995, 4, v); }

  dig() { this.burst(520, 90, .22, .28); this.tone(95, 55, .14, .18, 'triangle'); }

  soft() { this.burst(1600, 500, .10, .10); }

  splash() { this.burst(4200, 900, .5, .13, 'bandpass'); }

  step() { this.burst(700, 200, .07, .05); }

  update(car, siren, t, rain = 0) {
    if (!this.c) return;
    this.a.g.gain.setTargetAtTime(.035 + .16 * rain, this.c.currentTime, .4); this.a.f.frequency.setTargetAtTime(340 + 2600 * rain, this.c.currentTime, .4);
    const n = this.c.currentTime, e = this.e;
    if (car) { const s = Math.abs(car.v), base = FLEET[car.kind]?.hum ?? 42, gear = car.boat ? s / 17 : (s % 9) / 9 * .8 + Math.min(1, s / 30) * .5, f = base * (1 + gear * 1.5); e.o.frequency.setTargetAtTime(f, n, .06); e.o2.frequency.setTargetAtTime(f / 2, n, .06); e.f.frequency.setTargetAtTime(220 + s * 22 + gear * 260, n, .08); e.g.gain.setTargetAtTime(.10 + .07 * gear, n, .1); } else e.g.gain.setTargetAtTime(0, n, .15);
    this.s.o.frequency.setTargetAtTime(Math.floor(t * 2.2) % 2 ? 760 : 560, n, .02);
    this.s.g.gain.setTargetAtTime(siren * .07, n, .1);
  }
}
