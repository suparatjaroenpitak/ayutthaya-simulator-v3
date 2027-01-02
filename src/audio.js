// Every sound is a recording from a free (CC0) library: cut by tools/sounds.py, listed in docs/SOUNDS.md. Nothing is synthesised here.
import { FLEET } from './fleet.js';
import { bytes, text } from './assets.js';
import { clamp, damp } from './util.js';
import * as M from './map.js';

const PAD = .06;                                                                      // mp3 players start a little late: loops are longer than one round on both sides
const LONG = new Set(['city', 'day', 'night', 'crowd', 'fry', 'river', 'wind', 'rain']);
/** Which recording a gun has, how fast it is played (a shorter or longer barrel), how loud. */
const GUN = { pistol: ['pistol', 1, .8], smg: ['small', .92, .85], semi: ['rifle', 1, 1], auto: ['rifle', 1.06, .95], mg: ['rifle', .9, 1], bolt: ['bolt', 1, 1.1], heavy: ['bolt', .74, 1.3], shotgun: ['shotgun', 1, 1.15], rifle: ['rifle', 1, 1] };
const ENGINE = (k, boat) => (boat ? 'boat' : k === 'motorbike' || k === 'tuktuk' || k === 'huakob' || k === 'tractor' || k === 'harvester' ? 'moto' : 'car');

export class Sound {
  constructor() { this.on = true; this.last = 0; this.buf = {}; this.beds = {}; this.played = {}; this.gap = {}; this.near = []; this.env = 0; }

  /** Browsers allow sound only after a touch or a key: this is called from there. */
  start() {
    if (this.c) { if (this.c.state !== 'running') this.c.resume()?.catch?.(() => {}); return; }
    const C = window.AudioContext || window.webkitAudioContext;
    if (!C) return;
    const c = this.c = new C(), m = this.m = c.createDynamicsCompressor(), v = this.v = c.createGain();
    m.threshold.value = -10; m.ratio.value = 4; m.connect(v); v.connect(c.destination); v.gain.value = this.on ? .9 : 0;
    this.ready = this.load().catch((e) => { console.warn('sound', e); });
  }

  /** The file is small; what is needed first is decoded first, one piece after the other, so that the game never waits for it. */
  async load() {
    const [I, P] = await Promise.all([this.idx ?? text('sfx.json').then(JSON.parse), bytes('sfx.pack')]), c = this.c; this.idx = I;
    const dec = (a, n) => c.decodeAudioData(P.slice(a, a + n));
    for (const k of ['car', 'day', 'city', 'night', 'rain']) this.buf['~' + k] = await dec(...I.loop[k]);
    for (const k in I.one) { const L = []; for (const e of I.one[k]) { const b = await dec(...e), d = b.getChannelData(0); let i = 0; while (i < d.length && Math.abs(d[i]) < .006) i++; L.push({ b, at: Math.max(0, i / b.sampleRate - .002) }); } this.buf[k] = L; }
    for (const k in I.loop) this.buf['~' + k] ??= await dec(...I.loop[k]);
    this.all = true;
  }

  mute(v) { this.on = !v; if (this.v) this.v.gain.value = v ? 0 : .9 * (this.duck ?? 1); }

  /** The game steps back a little while somebody talks (k = what is left of it). */
  quiet(k) { if (!this.v || (this.duck ?? 1) === k) return; this.duck = k; if (this.on) this.v.gain.setTargetAtTime(.9 * k, this.c.currentTime, .12); }

  /** The voice of a friend comes out of the same place as the game: where one is heard, the other is too. Gives the volume knob, or nothing without sound. */
  voice(stream) {
    const c = this.c; if (!c) return null;
    if (!this.folks) { const m = this.folks = c.createDynamicsCompressor(); m.threshold.value = -18; m.ratio.value = 5; m.connect(c.destination); }
    const s = c.createMediaStreamSource(stream), g = c.createGain(); g.gain.value = 0; s.connect(g); g.connect(this.folks);
    return { set: (v) => g.gain.setTargetAtTime(v, c.currentTime, .05), end: () => { s.disconnect(); g.disconnect(); } };
  }

  /** A phone may stop the sound of a page when the microphone opens or a call comes: it is started again. */
  awake() { const n = performance.now(); if (this.c && this.c.state !== 'running' && n - (this.woke ?? -9e9) > 700) { this.woke = n; this.c.resume()?.catch?.(() => {}); } return this.c?.state === 'running'; }

  dist(p) { const L = this.ear; return L ? 1 / (1 + (Math.hypot(p.x - L.x, p.z - L.z) / 14) ** 1.6) : 1; }

  /** One recording out of a group. p = where it happens, v = how loud, rate = pitch, wait = seconds from now */
  play(k, { p, v = 1, rate = 1, wait = 0, vary = .06, len, gap = 0 } = {}) {
    const c = this.c, L = this.buf[k];
    this.played[k] = (this.played[k] ?? 0) + 1;
    if (!c || !L || !this.on || c.state !== 'running') return;
    const d = p ? this.dist(p) : 1, g = v * d, t = c.currentTime + wait;
    if (g < .008 || (gap && t < (this.gap[k] ?? 0))) return;
    this.gap[k] = t + gap;
    const s = c.createBufferSource(), a = c.createGain(), i = L.length > 1 ? (this.pick = ((this.pick ?? 0) + 1 + Math.floor(Math.random() * (L.length - 1)))) % L.length : 0;
    s.buffer = L[i].b; s.playbackRate.value = rate * (1 + (Math.random() - .5) * 2 * vary); a.gain.value = g;
    s.connect(a); let o = a;
    if (d < .5) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 900 + 14000 * d; o.connect(f); o = f; }      // far away only the low part is left
    if (p && this.ear && c.createStereoPanner && p !== this.ear) { const q = c.createStereoPanner(), x = p.x - this.ear.x, z = p.z - this.ear.z, l = Math.hypot(x, z); q.pan.value = l < 1 ? 0 : clamp((x * (this.rx ?? 1) + z * (this.rz ?? 0)) / l, -1, 1) * .65 * Math.min(1, l / 6); o.connect(q); o = q; }
    o.connect(this.m); s.start(t, L[i].at); if (len) { a.gain.setValueAtTime(g, t + len * .6); a.gain.linearRampToValueAtTime(0, t + len); s.stop(t + len); }
    return s;
  }

  /** A sound that goes on: it runs only while it can be heard. */
  bed(k, vol, rate = 1, ease = .25) {
    const c = this.c, b = this.buf['~' + k]; let q = this.beds[k];
    if (!c || !b) return;
    if (vol < .004) { if (q) { q.g.gain.setTargetAtTime(0, c.currentTime, ease); if ((q.off ??= c.currentTime + ease * 6) < c.currentTime) { q.s.stop(); q.g.disconnect(); delete this.beds[k]; } } return; }
    if (!q) { const s = c.createBufferSource(), g = c.createGain(); s.buffer = b; s.loop = true; s.loopStart = PAD; s.loopEnd = PAD + this.idx.loop[k][2]; g.gain.value = 0; s.connect(g); g.connect(this.m); s.start(0, PAD + (LONG.has(k) ? Math.random() * this.idx.loop[k][2] : 0)); q = this.beds[k] = { s, g }; }
    q.off = undefined; q.g.gain.setTargetAtTime(vol, c.currentTime, ease); q.s.playbackRate.setTargetAtTime(rate, c.currentTime, .07);
  }

  hit(p, k, of) { const n = performance.now(); if (n - this.last < 70) return; this.last = n; const v = Math.min(1.1, .35 + k); if (of === 'car') { this.play('metal', { p, v }); if (k > .35) this.play('crash', { p, v: v * .9 }); } else if (of === 'wall') this.play('stone', { p, v }); else this.play('punch', { p, v }); }

  /** A gun: every sort has its own recording. */
  shot(k, p) { const [id, rate, v] = GUN[k] ?? GUN.pistol; this.play(id, { p, v, rate, vary: .035 }); if (this.dist(p) > .6) this.play('casing', { p, v: .9, wait: .32 + Math.random() * .2, gap: .1 }); }
  reload(k, t, p) { const a = k === 'shotgun' || k === 'bolt' || k === 'heavy'; this.play(a ? 'shell' : 'reload', { p, v: .8 }); if (a) this.play('shell', { p, v: .7, wait: t * .35 }); this.play('rack', { p, v: .8, wait: t * .72 }); }
  click() { this.play('click'); }
  tap() { this.play('ui', { vary: .02 }); }
  talk() { this.play('talk'); }
  ding() { this.play('ding', { vary: .02 }); }
  launch(p) { this.play('launch', { p }); }
  swing(p) { this.play('whoosh', { p }); }
  boom(p) { this.play('boom', { p, v: 1.3 * Math.min(1, .25 + this.dist(p)) / Math.max(.05, this.dist(p)) }); }
  crumble(p, n) { const v = Math.min(1, .3 + n / 20); this.play('ruin', { p, v, gap: .12 }); for (let i = 0; i < Math.min(4, n); i++) this.play(i % 3 === 2 ? 'wood' : 'stone', { p, v: v * .6, wait: .08 + i * .13 * Math.random() }); }
  horn(p) { this.play('horn', { p, rate: FLEET[p.kind]?.big ? .72 : ENGINE(p.kind, p.boat) === 'moto' ? 1.25 : 1, vary: 0 }); }
  coin() { this.play('coin'); }
  cash() { this.play('cash', { vary: 0 }); }
  good() { this.play('good', { vary: 0 }); }
  bad() { this.play('bad', { vary: 0 }); }
  door(p, roll, open) { if (roll) { this.play('shutter', { p }); return; } this.play(open ? 'open' : 'close', { p }); if (open && Math.random() < .4) this.play('creak', { p }); }
  car(p, on) { this.play('cardoor', { p }); if (on) this.play('start', { p, v: .8, wait: .25, len: 1.5 }); }
  bell() { this.play('bell', { vary: .01 }); }
  dig() { this.play('dig'); }
  chop() { this.play('chop'); }
  soft() { this.play('leaves'); }
  pour() { this.play('pour'); }
  splash(p) { this.play('splash', { p }); }
  swim() { this.play('swim'); }
  eat() { this.play('eat'); this.play('drink', { wait: .8 }); }
  step(on, v = 1) { this.play(on === 'grass' ? 'grass' : on === 'floor' ? 'floor' : 'step', { v, vary: .1 }); }
  land() { this.play('land'); }
  scream(p) { this.play('scream', { p, v: .8, gap: .35, rate: p.woman ? 1.12 : .95 }); }
  ouch() { this.play('ouch', { gap: .6 }); }

  /** What lies around the player, worked out a few times a second. */
  around(g, dt) {
    if ((this.env -= dt) > 0) return; this.env = .4;
    const p = g.player, h = g.hour, W = this.W ??= {}, d = (o) => Math.hypot(o.x - p.x, o.z - p.z), day = h > 5.6 && h < 18.4, k = g.hall ? .25 : 1, rain = g.weather.rain;
    let cars = 0, folk = 0, stall = 99; for (const c of g.vehicles) { const r = d(c); if (r < 90 && c !== p.car && Math.abs(c.v) > 1) cars += 1 - r / 90; } for (const q of g.crowd.peds) { const r = d(q); if (r < 26 && !q.dead) folk += 1 - r / 26; } for (const o of M.stalls) if (!o.gone) stall = Math.min(stall, d(o));
    const town = clamp(cars / 5, 0, 1), wild = 1 - clamp(M.density(p.x, p.z) - .25, 0, .6), bank = clamp(1 - M.sample(M.water, p.x, p.z) / 24, 0, 1);
    Object.assign(W, { city: (.05 + .5 * town) * k, day: day ? (.1 + .35 * wild) * k * (1 - rain) : 0, night: day ? 0 : (.12 + .3 * wild) * k * (1 - rain), rain: rain * (g.hall ? .35 : .9), crowd: clamp((folk - 2) / 7, 0, 1) * .4, fry: day ? clamp(1 - stall / 9, 0, 1) * .3 : 0, river: bank * .22 * k, wind: clamp((p.y - 9) / 30, 0, 1) * .5 });
    if (rain > .5 && Math.random() < .02) this.play('thunder', { v: .5 + Math.random() * .5, rate: .8 + Math.random() * .3 });
    if (day && !rain && Math.random() < .03 * (.3 + wild)) this.play('bird', { v: .6 });
    if (h > 4.8 && h < 7 && Math.random() < .03) this.play('rooster', { v: .5 });
    if (Math.random() < .006) this.play('dog', { v: day ? .25 : .5 });
  }

  update(car, siren, t, rain = 0, g, dt = .03) {
    if (!this.c || !g) return;
    const e = g.cam.c.matrixWorld.elements; this.rx = e[0]; this.rz = e[2];
    this.around(g, dt); for (const k in this.W) this.bed(k, this.W[k] * (k === 'rain' ? .8 : .42), 1, .5);      // the surroundings stay behind what happens
    const now = { car: [0, 1], moto: [0, 1], boat: [0, 1] };
    if (car && !car.dead) {
      const s = Math.abs(car.v), hum = FLEET[car.kind]?.hum ?? 42, gear = car.boat ? s / 17 : (s % 9) / 9 * .8 + Math.min(1, s / 30) * .5, k = ENGINE(car.kind, car.boat), base = { car: 46, moto: 78, boat: 48 }[k];
      this.rev = damp(this.rev ?? 0, gear, 9, dt); now[k] = [.34 + .3 * this.rev, (hum / base) ** .6 * (.72 + this.rev * .95)];
      if (!car.boat && s > 7 && Math.abs(car.slip ?? 0) > 2.2) this.play('skid', { v: Math.min(1, Math.abs(car.slip) / 6), gap: .5 });
    } else this.rev = 0;
    let b = null, r = 30; for (const c of g.vehicles) if (c !== car && Math.abs(c.v) > 1.5 && !c.dead) { const q = Math.hypot(c.x - this.ear.x, c.z - this.ear.z); if (q < r) { r = q; b = c; } }      // the nearest one that drives past
    if (b) { const k = ENGINE(b.kind, b.boat); if (!now[k][0]) now[k] = [.3 * (1 - r / 30), .8 + Math.abs(b.v) / 26]; }
    for (const k in now) this.bed(k, now[k][0], now[k][1], .12);
    this.bed('siren', siren * .45, 1, .1);
  }
}
