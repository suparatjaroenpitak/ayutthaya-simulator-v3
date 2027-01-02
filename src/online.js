// Online mode: Google sign-in and rooms of at most twenty friends. Everybody in a room has the same clock and weather, an own farm that the others see and may
// work on, and a voice. Not shared: money, traffic, story people, destroyed buildings. The Firebase code is fetched only when the online panel is opened.
import { LANG } from './lang.js';
import { A } from './assets.js';
import { Person, Vehicle } from './actors.js';
import CONFIG from './online.config.js';
import { FLEET } from './fleet.js';
import { CAST } from './people.js';
import { BLOW } from './player.js';
import { Pick } from './pick.js';
import { clamp, lin, wrap } from './util.js';
import { Voice, FAR } from './voice.js';
import * as M from './map.js';

export const SEATS = M.steads.length;                               // twenty: also in database.rules.json, which is what really keeps one more out
const ABC = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789', CODE = /^[A-HJ-NP-Z2-9]{5}$/;
const SEND = 250, CALM = 500, AWAY = 2000, BEAT = 12000, GONE = 40000, LATE = 350;           // ms: between updates (somebody close, in sight, nobody near), sign of life, forget a player, playback delay
export const SAY = ['สวัสดี!', 'ตามมาเลย', 'มาทางนี้', 'ไปแข่งรถกัน', 'ขอบคุณ', 'เก่งมาก!', 'รอแป๊บนะ', 'ช่วยด้วย!', 'ไปก่อนนะ', '555'];
const LOOKS = CAST, SHIRTS = [[0xc4161c, 'แดง'], [0x2f6fb0, 'น้ำเงิน'], [0x3f8a4a, 'เขียว'], [0xe0b23a, 'เหลือง'], [0xe89ab5, 'ชมพู'], [0xf4f4f0, 'ขาว'], [0xffffff, 'ตามชุดเดิม']];
/** Two digits are all that the rules of the database let through: people from number 10 on wear only their own clothes and say so with a 9. */
const code = (k, s) => (k > 9 ? `${k - 10}-9` : `${k}-${s}`), lookOf = (m) => code(m.kind, m.shirt), looks = (v) => { let [k, s] = String(v ?? '').split('-').map(Number); if (s === 9) { k += 10; s = 6; } return [(LOOKS[k] ?? LOOKS[0])[0], lin((SHIRTS[s] ?? SHIRTS[0])[0])]; };
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`), clean = (s) => String(s ?? '').replace(/[\p{C}\s]+/gu, ' ').trim().slice(0, 16);
const LOCAL = ['localhost', '127.0.0.1'].includes(location.hostname) && new URLSearchParams(location.search).has('emu');      // tests talk to the Firebase emulator
const APPS = /\bLine\/|FBAN|FBAV|Instagram|TikTok|musical_ly/i;       // Google refuses to sign in inside these apps
const WHY = {
  'auth/popup-closed-by-user': 'ปิดหน้าต่าง Google ก่อนเข้าสู่ระบบเสร็จ ลองกดอีกครั้ง', 'auth/cancelled-popup-request': 'เปิดหน้าต่าง Google อยู่แล้ว',
  'auth/popup-blocked': 'เบราว์เซอร์บล็อกหน้าต่าง Google อนุญาตป๊อปอัปของเว็บนี้แล้วกดอีกครั้ง', 'auth/network-request-failed': 'ต่ออินเทอร์เน็ตไม่ได้ ลองใหม่อีกครั้ง',
  'auth/unauthorized-domain': `เจ้าของเกมยังไม่ได้เพิ่ม ${location.hostname} ใน Firebase (Authentication > Settings > Authorized domains)`,
  'auth/operation-not-allowed': 'เจ้าของเกมยังไม่ได้เปิดล็อกอิน Google ใน Firebase', 'auth/configuration-not-found': 'เจ้าของเกมยังไม่ได้เปิดล็อกอิน Google ใน Firebase',
};
const denied = (e) => /permission/i.test(e?.code + e?.message), wait = (t) => new Promise((f) => setTimeout(f, t));
const reason = (e) => WHY[e?.code] ?? (/permission/i.test(e?.code + e?.message) ? 'ฐานข้อมูลไม่อนุญาต เจ้าของเกมต้องใส่กฎจากไฟล์ database.rules.json' : `เข้าออนไลน์ไม่ได้ (${e?.code ?? e?.message ?? e})`);

/** Someone else's player: a few positions with their time, played back a moment later so that movement is smooth. */
class Other {
  constructor(id) { this.id = id; this.late = LATE; this.q = []; this.man = new Person('man', 0, 0); this.man.keep = true; this.car = this.left = null; this.said = ''; }

  look(v) { [this.man.kind, this.man.shirt] = looks(v); }

  /** p = "x,z,y,yaw,clip,rate", with ",0,dish:state" behind it while there is a meal (see told in eat.js), or "x,z,y,yaw,=kind,speed,steer,colour". Nothing in it is trusted. */
  add(p, now) {
    if (typeof p !== 'string') return;
    const a = p.split(','), [x, z, y, yaw] = a.map(Number);
    if (![x, z, y, yaw].every(Number.isFinite)) return;
    const s = { t: now, x: clamp(x, -2500, 2500), z: clamp(z, -2500, 2500), y: clamp(y, -5, 120), yaw: wrap(yaw), v: clamp(+a[5] || 0, -80, 80), st: clamp(+a[6] || 0, -1, 1) }, k = String(a[4]);
    if (k[0] === '=') { if (!Object.hasOwn(FLEET, k.slice(1)) || !A.models[k.slice(1)]) return; s.car = k.slice(1); s.c = clamp(parseInt(a[7], 36) || 0, 0, 0xffffff); } else { s.clip = Object.hasOwn(A.clips, k) ? k : 'Idle'; if (/^[a-zA-Z]{2,8}:[cbred]$/.test(a[7] ?? '')) s.e = a[7]; }
    const l = this.q[this.q.length - 1];
    if (l && (Math.hypot(l.x - s.x, l.z - s.z) > 60 || l.car !== s.car)) this.q = [];      // moved far away or changed vehicle: no sliding
    else if (l && now - l.t > CALM * 1.5) this.q.push({ ...l, t: now - SEND });            // stood still until now
    else if (l) this.late += (Math.min(900, Math.max(LATE, (now - l.t) * 1.4)) - this.late) * .25;      // who sends less often is played back later
    this.q.push(s); this.seen = now;
    if (this.q.length > 12) this.q.shift();
  }

  update(dt, now) {
    const Q = this.q, t = now - this.late;
    if (!Q.length) return;
    // no news for a moment: a little further the same way, then back to the last place that is known (who stopped sends nothing more)
    while (Q.length > 2 && Q[1].t <= t) Q.shift();
    const a = Q[0], b = Q[1] ?? a, k = b === a ? 0 : Math.max(0, (t - a.t) / Math.max(1, b.t - a.t)), u = k > 1.6 ? Math.max(1, 2.2 - k * .375) : k, m = u > .5 ? b : a, x = a.x + (b.x - a.x) * u, z = a.z + (b.z - a.z) * u, y = a.y + (b.y - a.y) * Math.min(1, u), yaw = a.yaw + wrap(b.yaw - a.yaw) * Math.min(1, u);
    if (m.car) {
      if (this.car?.kind !== m.car) { this.car = this.left?.kind === m.car ? this.left : new Vehicle(m.car, x, z, yaw, [1, 1, 1]); this.car.driver = this.man; this.car.other = true; this.left = null; Object.assign(this.car, { x, z }); }
      const c = this.car, sx = (x - c.x) / Math.max(dt, .001), sz = (z - c.z) / Math.max(dt, .001), sp = Math.hypot(sx, sz), s = Math.min(1, (Math.abs(m.v) + 2) / (sp || 1));      // the speed it really moves with here: a car that waits for news hurts nobody
      c.vx = sx * s; c.vz = sz * s;
      c.c = [16, 8, 0].map((s) => (((m.c >> s) & 255) / 255) ** 2);
      Object.assign(c, { x, z, y, yaw, v: m.v, steer: m.st });
      c.spin += c.v * dt / (c.m.wheels[0]?.[1] ?? 1);
      c.seat(this.man);
    } else {
      if (this.car) { this.left = this.car; Object.assign(this.left, { driver: null, v: 0, vx: 0, vz: 0, steer: 0 }); this.car = null; }      // the car stays where it was left
      if (this.left && Math.hypot(this.left.x - x, this.left.z - z) > 120) this.left = null;
      const man = this.man; Object.assign(man, { x, z, y, yaw });
      if (m.clip === man.clip && BLOW.test(m.clip) && m.v !== man.rate) { man.t = 0; man.last = man.clip; }                                // the same blow once more
      man.play(m.clip, m.v || 1);
    }
    this.man.tick(dt); this.e = m.car ? '' : m.e ?? '';
    this.x = x; this.z = z; this.y = y;
  }
}

const MIC = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a3 3 0 0 0-3 3v5a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM6 11a6 6 0 0 0 12 0M12 17v4M9 21h6"/></svg>';
const LOBBY = 'krungkao-lobby', DO = { t: 'till', w: 'water', r: 'reap' };

export class Online {
  constructor(g) {
    this.g = g; this.on = false; this.others = new Map(); this.cars = []; this.folk = []; this.user = null; this.n = 0; this.off = []; this.at = 0; this.skew = 0; this.move = ''; this.dead = new Set();       // dead = rooms of the list that turned out to be empty
    this.me = { name: '', shirt: 6, open: true, ...g.set.net, kind: Math.max(0, LOOKS.findIndex((l) => l[0] === g.player.kind)) };
    const ui = document.getElementById('ui').querySelector('#hud');
    ui.insertAdjacentHTML('beforeend', `<div id="names"></div><div id="net" class="hide"></div><div id="say" class="hide"></div><button id="mic" aria-label="กดค้างเพื่อพูด">${MIC}<span>${g.input.touch ? 'พูด' : '<kbd>P</kbd> พูด'}</span></button>`);
    this.elNames = ui.querySelector('#names'); this.elNet = ui.querySelector('#net'); this.elSay = ui.querySelector('#say'); this.hold(ui.querySelector('#mic'));
    this.elSay.innerHTML = SAY.map((s, i) => `<button data-i="${i}">${g.input.touch ? '' : `<kbd>${(i + 1) % 10}</kbd>`}${s}</button>`).join('');
    this.elSay.onclick = (e) => { const b = e.target.closest('button'); if (b) this.say(+b.dataset.i); };
    addEventListener('keydown', (e) => { if (e.code === 'KeyP' && !e.repeat && this.on && !e.target.matches?.('input')) this.voice.talk(true); });
    addEventListener('keyup', (e) => { if (e.code === 'KeyP') this.voice?.talk(false); });
    addEventListener('blur', () => this.voice?.want && this.voice.talk(false));
    document.addEventListener('visibilitychange', () => { if (document.hidden && this.voice?.want) this.voice.talk(false); });
  }

  /** A button that talks as long as it is held. */
  hold(b) {
    b.addEventListener('pointerdown', (e) => { if (!this.on) return; e.preventDefault(); b.setPointerCapture(e.pointerId); this.voice.talk(true); });
    for (const n of ['pointerup', 'pointercancel', 'lostpointercapture']) b.addEventListener(n, () => { if (this.voice?.want) this.voice.talk(false); });
    b.addEventListener('contextmenu', (e) => e.preventDefault());
  }

  get ready() { return LOCAL || !!(CONFIG.apiKey && CONFIG.databaseURL && CONFIG.authDomain); }

  /** Fetch the Firebase code and find out whether this browser is signed in already. */
  load() {
    return this.loading ??= (async () => {
      const [a, u, d] = await Promise.all([import('firebase/app'), import('firebase/auth'), import('firebase/database')]);
      const app = a.initializeApp(LOCAL ? { apiKey: 'demo', authDomain: 'demo-ayutthaya.firebaseapp.com', projectId: 'demo-ayutthaya', databaseURL: 'http://127.0.0.1:9000?ns=demo-ayutthaya-default-rtdb' } : CONFIG);
      this.U = u; this.D = d; this.auth = u.getAuth(app); this.db = d.getDatabase(app);
      if (LOCAL) u.connectAuthEmulator(this.auth, 'http://127.0.0.1:9099', { disableWarnings: true });
      this.auth.languageCode = LANG;
      await this.auth.authStateReady();
      this.user = this.auth.currentUser;
      u.onAuthStateChanged(this.auth, (v) => { this.user = v; if (!v && this.on) this.end('ออกจากระบบแล้ว'); });
      d.onValue(d.ref(this.db, '.info/serverTimeOffset'), (s) => { this.skew = s.val() ?? 0; });
    })().catch((e) => { this.loading = null; throw e; });
  }

  async signIn() {
    const p = new this.U.GoogleAuthProvider();
    p.setCustomParameters({ prompt: 'select_account' });
    await this.U.signInWithPopup(this.auth, p);                    // only the default profile scope; the e-mail address is never sent to other players
    this.user = this.auth.currentUser;
  }

  async signOut() { await this.leave(); await this.U.signOut(this.auth); this.user = null; }

  ref(p) { return this.D.ref(this.db, p); }

  /** Rooms whose players want to be found: [{code, n, names, play}] */
  async rooms() {
    this.D.goOnline(this.db);
    const s = (await this.D.get(this.ref('open'))).val() ?? {};
    return Object.entries(s).filter(([c]) => CODE.test(c) && !this.dead.has(c)).map(([code, p]) => { const L = Object.values(p).map(String); return { code, mine: this.user?.uid in p, n: L.length, names: L.slice(0, 4).map((v) => clean(v.slice(1))).join(', ') + (L.length > 4 ? ` +${L.length - 4}` : ''), play: L.some((v) => v[0] === '1') }; }).sort((a, b) => (a.n >= SEATS) - (b.n >= SEATS) || b.n - a.n);
  }

  // ---------------------------------------------------------------- the clock of the room
  get now() { return Date.now() + this.skew; }

  /** One hour of the game is one minute for everybody, counted from the moment the room started. Nobody can stop or skip it. */
  get clock() { const h = 8.5 + Math.max(0, this.now - this.at) / 60000; return { all: h, day: 1 + Math.floor(h / 24), hour: h % 24 }; }

  // ---------------------------------------------------------------- rooms
  /** A free place, or the one this account has already. The database refuses places that are taken. */
  async seatIn(code) {
    const D = this.D, id = this.user.uid, have = await D.get(this.ref(`room/${code}/seat`)).then((s) => s.val() ?? {}, () => ({}));
    for (let i = 0; i < SEATS; i++) if (have[i] === id) return i;
    const L = Array.from({ length: SEATS }, (_, i) => i).map((i) => [Math.random(), i]).sort((a, b) => a[0] - b[0]);           // the farm is drawn by lot
    for (const [, i] of L) { try { await D.set(this.ref(`room/${code}/seat/${i}`), id); return i; } catch (e) { if (!/permission/i.test(e?.code + e?.message)) throw e; } }
    const n = await D.get(this.ref(`open/${code}`)).then((s) => s.size, () => 0);
    throw new Error(n && n < SEATS ? 'เข้าห้องนี้ไม่ได้ เจ้าของเกมต้องใส่กฎใหม่จากไฟล์ database.rules.json ก่อน ตอนนี้ยังรับได้ 4 คน' : 'ห้องนี้เต็มแล้ว (20 คน)');
  }

  /** code = a friend's room; without it a new one is made. */
  async join(code) {
    await this.leave();
    const D = this.D, fresh = !code, id = this.user.uid;
    if (fresh) code = Array.from(crypto.getRandomValues(new Uint8Array(5)), (v) => ABC[v % 32]).join('');
    else { code = String(code).toUpperCase().replace(/[^A-Z0-9]/g, ''); if (!CODE.test(code)) throw new Error('รหัสห้องมี 5 ตัว ลองดูอีกครั้ง'); }
    D.goOnline(this.db);
    await D.get(this.ref('open'));                                  // tells missing rules from a full room
    const seat = await this.seatIn(code), place = this.ref(`room/${code}/seat/${seat}`), all = this.ref(`room/${code}/p`), mine = D.child(all, id), sig = this.ref(`sig/${code}/${id}`), key = Math.random().toString(36).slice(2, 12);
    // One account is one player. When it is in this room already, on another device, the room is not empty: say so, and move here when asked again.
    const in_ = (await D.get(all)).val() ?? {}, own = in_[id], there = Object.values(in_), moved = this.move === code; this.move = '';
    if (own && own.s !== sessionStorage.getItem('krungkao-seat') && this.now - own.t < GONE && !moved) { this.move = code; throw new Error('บัญชี Google นี้กำลังเล่นห้องนี้อยู่ที่อีกเครื่อง ถ้าจะเล่นด้วยกันสองเครื่อง ให้ออกจากระบบแล้วใช้บัญชี Google อื่น หรือกดเข้าอีกครั้งเพื่อย้ายมาเล่นที่เครื่องนี้'); }
    if (!fresh && !there.length) { await Promise.all([place, this.ref(`open/${code}/${id}`)].map((p) => D.remove(p).catch(() => {}))); this.dead.add(code); throw new Error('ไม่พบห้องนี้ ตรวจรหัสอีกครั้ง หรือสร้างห้องใหม่'); }
    sessionStorage.setItem('krungkao-seat', key);
    Object.assign(this, { code, seat, key, mine, last: '', lastF: '', at: Math.min(...there.map((v) => +v.a || Infinity)), born: 0, rdy: false, in: false });
    if (!Number.isFinite(this.at)) this.at = 0;
    const list = this.me.open ? this.ref(`open/${code}/${id}`) : null;
    this.paths = [place, mine, sig, ...(list ? [list] : [])];
    this.voice = new Voice({ me: () => id, send: (to, t) => D.set(this.ref(`sig/${code}/${to}/${id}`), t), say: (t) => this.tell(t), on: (v) => this.put({ v }), far: (k) => this.far(k), sound: this.g.sound, touch: this.g.input.touch, changed: () => this.changed?.() });
    const enter = async () => {                                     // also after every lost connection
      if (this.key !== key) return;
      await D.set(place, id);
      if (this.key !== key) return;
      await Promise.all(this.paths.map((p) => D.onDisconnect(p).remove()));
      if (this.key !== key) return;
      this.last = this.state(); this.lastF = this.in ? this.g.farm.pack() : '';
      await D.set(mine, { n: this.me.name, l: lookOf(this.me), s: key, k: String(seat), t: D.serverTimestamp(), j: this.born || D.serverTimestamp(), p: this.last, r: this.rdy, g: this.in, ...(this.at ? { a: this.at } : {}), ...(this.lastF ? { f: this.lastF } : {}) });
      if (list) await D.set(list, (this.at ? 1 : 0) + this.me.name);
      this.sent = performance.now();
    };
    this.list = list; this.early = new Map();
    // Only members may listen, so after a lost connection the place comes first and the ears are opened again after it.
    const ears = [], deaf = () => { for (const f of ears.splice(0)) f(); };
    const listen = () => {
      if (this.key !== key) return;
      deaf();
      ears.push(
        D.onChildAdded(all, (s) => this.got(s, true), (e) => this.lost(e)), D.onChildChanged(all, (s) => this.got(s)),
        D.onChildRemoved(all, (s) => { const o = this.others.get(s.key); if (o) { this.tell(`${o.name} ออกจากห้อง`); this.drop(s.key); } }),
        ...[D.onChildAdded, D.onChildChanged].map((f) => f(sig, (s) => { const t = s.val(); D.remove(s.ref).catch(() => {}); if (typeof t !== 'string') return; if (this.others.has(s.key)) this.voice.got(s.key, t); else this.early.set(s.key, t); })),
      );
    };
    await enter();
    this.on = this.up = true; Online.address(code);
    // The database takes a player out of the room when a connection breaks, sometimes a minute later, when a dead one is noticed while
    // a new one is at work (a phone that changes its network). Everything that is sent then is refused. So: take the place again,
    // and only give up when that is refused several times. Nothing is sent until the place is ours.
    let busy = false, again = false, link = true;
    this.back = async () => {
      if (this.key !== key) return;
      this.up = false; again = true;
      if (busy) return;
      busy = true; deaf(); for (const k of [...this.others.keys()]) this.voice.close(k); this.changed?.();
      for (let n = 0; again;) {
        again = false;
        try { await enter(); } catch (e) {
          if (this.key !== key) return;
          if (++n > 5) { console.warn(e); this.end(denied(e) ? 'เน็ตหลุด และต่อกลับเข้าห้องไม่ได้ เพราะที่ของคุณมีคนอื่นใช้แล้ว เข้าห้องเดิมใหม่ได้จากล็อบบี้' : reason(e)); return; }
          again = true; await wait(300 * 2 ** n);
        }
        if (this.key !== key) return;
      }
      busy = false; this.early.clear(); for (const k of [...this.others.keys()]) this.drop(k);
      this.t0 = performance.now(); this.up = true; listen(); this.put({ r: this.rdy, g: this.in }); this.changed?.();
    };
    this.off.push(deaf, D.onValue(this.ref('.info/connected'), (s) => {
      if (!!s.val() === link) return;
      link = !link;
      if (link) this.back(); else { this.up = false; deaf(); for (const k of [...this.others.keys()]) this.voice.close(k); this.changed?.(); }
    }));
    listen();
  }

  /** How long until the next position: often for somebody close, seldom when nobody is near. Twenty players would otherwise use up the free database within hours. */
  get pause() { const p = this.g.player; let d = 1e9; for (const o of this.others.values()) if (o.in && o.x !== undefined) d = Math.min(d, Math.hypot(o.x - p.x, o.z - p.z)); return d < 70 ? SEND : d < 420 ? CALM : AWAY; }

  put(o) { if (this.mine && this.up) this.D.update(this.mine, { ...o, t: this.D.serverTimestamp() }).catch((e) => this.lost(e)); }

  tell(t) { if (this.g.on) this.g.ui.toast(t); else this.note?.(t); }

  /** Something was refused. Mostly the place in the room is gone (see back); when it happens again and again the rules of the database are the reason. */
  lost(e) {
    if (!this.on) return;
    const now = performance.now();
    if (!denied(e)) { this.fail(e); return; }
    if (!this.up) return;                                          // on the way back already
    this.falls = (this.falls ?? []).filter((t) => now - t < 60000); this.falls.push(now);
    if (this.falls.length > 8) this.fail(e); else this.back();
  }

  fail(e) { console.warn(e); if (this.on) this.end(reason(e)); }

  /** The room is over for this player, whatever the reason. */
  async end(why) { const g = this.g, play = g.net; if (play) g.save(); await this.leave(); if (play) this.over(why); else { this.note?.(why); this.changed?.(); } }

  got(s, fresh) {
    const v = s.val(), now = performance.now(), g = this.g;
    if (!v || typeof v !== 'object') return;
    if (s.key === this.user?.uid) {
      if (v.s === undefined) return;                                // only a part: our place was removed while something was on its way, see back
      if (v.s !== this.key) { if (this.on) { this.stolen = true; this.end('บัญชีนี้เข้าห้องจากอีกหน้าต่างหรืออีกเครื่องแล้ว'); } return; }
      this.born = +v.j || this.born; if (+v.a) this.start(+v.a);
      this.changed?.(); return;
    }
    let o = this.others.get(s.key);
    if (!o) {
      o = new Other(s.key); o.el = document.createElement('div'); o.el.innerHTML = '<i></i><span></span>'; this.elNames.append(o.el); this.others.set(s.key, o);
      this.voice.open(s.key); const t = this.early.get(s.key); if (t) { this.early.delete(s.key); this.voice.got(s.key, t); }
    }
    if (o.ses && o.ses !== v.s) { this.voice.close(s.key); this.voice.open(s.key); }             // the same friend after loading the page again
    o.ses = v.s;
    const name = clean(v.n) || 'ผู้เล่น', seat = /^1?\d$/.test(v.k) ? +v.k : -1, sig = `${name}${seat}${v.r}${v.g}${v.v}`;
    if (o.name !== name) { const hello = !o.name && this.on && now - this.t0 > 2500; o.name = name; o.el.lastChild.textContent = name; if (hello) this.tell(`${name} เข้ามาในห้อง`); }
    Object.assign(o, { seat, rdy: v.r === true, in: v.g === true, mic: v.v === true, born: +v.j || 0 });
    o.look(v.l);
    if (o.p !== v.p) { o.p = v.p; if (o.in) o.add(v.p, now); }
    o.seen = now;
    if (typeof v.f === 'string' && v.f !== o.f) { o.f = v.f; if (g.net) g.farm.unpack(seat, v.f); }
    if (typeof v.e === 'string' && v.e !== o.said) { o.said = v.e; if (!fresh) this.bubble(o, +v.e.split('-')[1]); }
    if (typeof v.h === 'string' && v.h !== o.help) { o.help = v.h; if (!fresh && g.net) this.helped(o, v.h.split('-')); }
    if (!this.at && +v.a) { this.put({ a: +v.a }); this.start(+v.a); }
    if (o.sig !== sig) { o.sig = sig; this.changed?.(); }
  }

  /** The room plays from now on. */
  start(a) { const was = this.at; this.at = a; if (!was) { if (this.list && this.on) this.D.set(this.list, 1 + this.me.name).catch(() => {}); this.begun?.(); } }

  /** The game of this player begins: the own farm, and what the friends have on theirs. */
  settle() { const g = this.g; g.farm.settle(this.seat); for (const o of this.others.values()) if (o.f) g.farm.unpack(o.seat, o.f); }

  /** Everybody waits for the one who has been here longest to start. */
  get host() { let b = this.user?.uid, j = this.born || Infinity; for (const [k, o] of this.others) if (o.born && (o.born < j || (o.born === j && k < b))) { b = k; j = o.born; } return b; }

  bubble(o, i) { const e = o.el.firstChild; e.textContent = SAY[i] ?? ''; o.talk = performance.now() + 5000; const p = this.g.player; if (SAY[i] && !(Math.hypot(o.x - p.x, o.z - p.z) < 60)) this.tell(`${o.name}: ${SAY[i]}`); }

  drop(k) { const o = this.others.get(k); if (!o) return; o.el.remove(); this.others.delete(k); this.voice?.close(k); if (this.g.net && o.seat >= 0) this.g.farm.unpack(o.seat, null); this.changed?.(); }

  async leave() {
    if (!this.mine) return;
    const D = this.D, L = this.paths, taken = this.stolen; this.wasIn = taken ? '' : this.code; Online.address('');
    for (const f of this.off) f();
    this.off = []; this.on = false; this.mine = this.paths = this.key = this.list = null; this.stolen = false; this.falls = []; if (!this.g.net) this.at = 0;            // a game that is ending keeps its clock until the page is loaded again
    this.voice.end(); this.voice = null;
    for (const k of [...this.others.keys()]) this.drop(k);
    this.elSay.classList.add('hide');
    await Promise.all(L.map((p) => Promise.race([D.onDisconnect(p).cancel(), new Promise((r) => setTimeout(r, 2500))]).catch(() => {})));
    if (!taken) await Promise.all([...L].reverse().map((p) => Promise.race([D.remove(p), new Promise((r) => setTimeout(r, 2500))]).catch(() => {})));
    if (!this.mine) D.goOffline(this.db);                          // a player who is not in a room uses no connection
  }

  state() {
    const p = this.g.player, c = p.car, o = c ?? p, r = (v, k = 10) => Math.round(v * k) / k, a = [r(o.x), r(o.z), r(o.y, 20), r(wrap(o.yaw), 50)];
    if (c) a.push('=' + c.kind, r(c.v), r(c.steer, 20), c.c.reduce((n, v) => n * 256 + Math.round(Math.sqrt(clamp(v, 0, 1)) * 255), 0).toString(36)); else { a.push(p.clip, r(p.rate)); const e = this.g.eat?.told; if (e) a.push(0, e); }
    return a.join(',');
  }

  say(i) {
    this.elSay.classList.add('hide');
    if (!this.on || !SAY[i] || performance.now() - (this.saidT ?? -9e9) < 1500) return;
    this.saidT = performance.now(); this.n = (this.n + 1) % 99999;
    this.g.ui.toast(`คุณ: ${SAY[i]}`);
    this.put({ e: `${this.n}-${i}` });
  }

  toggleSay() { if (this.on) this.elSay.classList.toggle('hide'); }

  // ---------------------------------------------------------------- working on a friend's farm
  lend() {
    const g = this.g, p = g.player, F = g.farm;
    for (const o of this.others.values()) {
      const s = M.steads[o.seat];
      if (!o.in || !s || Math.abs(s.x - p.x) > 70 || Math.abs(s.z - p.z) > 60) continue;
      const q = F.lend(o.seat);
      if (!q) continue;
      const { t, i, n } = q, A1 = { till: ['Hoe', 'hoe'], water: ['Water', 'can'], reap: t.c === 'rice' ? ['Reap', 'sickle'] : ['Plant', null] }[n], name = clean(o.name.replace(/[<>&]/g, ''));
      return { label: n === 'till' ? `ช่วย ${name} ไถดิน` : n === 'water' ? `ช่วย ${name} รดน้ำ` : `ช่วย ${name} เก็บเกี่ยว`, hold: true, t, run: () => {
        if (p.busy > 0 || p.down > 0) return;
        if (p.energy < 2) { g.ui.toast('หมดแรงแล้ว นั่งพักที่บ้านหรือกินข้าวก่อน'); p.busy = .6; return; }
        F.swing(t, A1);
        g.after(.5, () => { if (!this.on) return; this.n = (this.n + 1) % 99999; this.put({ h: `${this.n}-${o.seat}-${n[0]}-${i}` }); if (n === 'till') { t.till = true; g.sound.dig(); } else if (n === 'water') { t.w = .8; g.sound.pour(); } else { t.c = null; g.sound.soft(); } o.f = null; });
      } };
    }
    return null;
  }

  // ---------------------------------------------------------------- friends are solid and can hurt each other
  /** Nobody walks through a friend. Only the own player moves: the friend's computer does the same there. */
  bump(p) {
    for (const o of this.folk) {
      if (o.clip === 'Fall' || o.clip === 'Lie' || Math.abs(o.y - p.y) > 1.5) continue;
      const dx = p.x - o.x, dz = p.z - o.z, d = Math.hypot(dx, dz);
      if (d >= .62) continue;
      const a = d > .01 ? Math.atan2(dx, dz) : this.seat * 1.57; p.x = o.x + Math.sin(a) * .62; p.z = o.z + Math.cos(a) * .62;
      this.g.phys.walls(p, .36, p.y + .52, p.y + 1.7);
    }
  }

  /** A blow of this player lands at x, z. The friend's computer decides about the health there. It travels in the field of the farm help, with numbers from 200 on. */
  strike(x, z, r, k, n) {
    if (!this.on || !this.g.net) return false;
    let b = null, m = r;
    for (const o of this.others.values()) { const q = o.man, d = Math.hypot(q.x - x, q.z - z); if (o.in && !o.car && o.x !== undefined && o.seat >= 0 && q.clip !== 'Fall' && q.clip !== 'Lie' && d < m && Math.abs(q.y - this.g.player.y) < 1.5) { m = d; b = o; } }
    if (!b) return false;
    this.n = (this.n + 1) % 99999; this.put({ h: `${this.n}-${b.seat}-${k}-${200 + n}` });
    const p = this.g.player, l = Math.hypot(b.x - p.x, b.z - p.z) || 1; this.g.blood.hit(b.man, n / 45, { x: (b.x - p.x) / l, z: (b.z - p.z) / l });
    return true;
  }

  /** A friend hit this player. Nothing is believed that is too far away, too often or too hard. */
  struck(o, k, n) {
    const g = this.g, p = g.player, now = performance.now(), l = o.q[o.q.length - 1], dx = p.x - o.x, dz = p.z - o.z, d = Math.hypot(dx, dz) || 1;
    if (!o.in || o.car || p.car || p.down > 0 || p.hp <= 0 || g.paused || g.losing || !(Math.min(d, l ? Math.hypot(p.x - l.x, p.z - l.z) : d) < 4.5) || Math.abs(o.y - p.y) > 2.5 || now - (o.blowT ?? -9e9) < 250) return;
    o.blowT = now; n = clamp(n, 1, 30) || 1;
    g.sound.hit(p, k === 'w' ? .8 : .6); g.shake(.2, p);
    if (k === 'w' || n > 20) p.fall(dx / d * 4, dz / d * 4, n); else { p.hurt(n); p.speed = 0; const q = { x: p.x + dx / d * .25, z: p.z + dz / d * .25 }; g.phys.walls(q, .36, p.y + .52, p.y + 1.7); p.x = q.x; p.z = q.z; }
    if (now - (o.foe ?? -9e9) > 8000) g.ui.toast(k === 'w' ? `${o.name} เตะคุณ!` : `${o.name} ต่อยคุณ!`);
    o.foe = now;
  }

  /** A friend worked on our farm: checked here, because only this computer knows the real state of the field. */
  helped(o, [, seat, k, i]) {
    if (+i >= 200) { if (+seat === this.seat && DO[k]) this.struck(o, k, +i - 200); return; }
    const F = this.g.farm, t = F.tiles[+i], n = DO[k];
    if (+seat !== this.seat || !t?.p.own) return;
    if (n === 'till' ? t.till : n === 'water' ? !t.c || t.w > .45 : n === 'reap' ? !F.ripe(t) : true) return;
    F.done(t, n, 'hand');
    if (performance.now() - (o.thank ?? -9e9) > 8000) this.g.ui.toast(`${o.name} มาช่วยทำนาของคุณ`);
    o.thank = performance.now();
  }

  /** Metres to a friend, for the voice. In the lobby all sit together; who plays does not hear the lobby and the other way round. */
  far(k) { const o = this.others.get(k), g = this.g, q = g.player; return !o || !!o.in !== !!g.net ? Infinity : !g.net ? 0 : o.x === undefined ? Infinity : Math.hypot(o.x - q.x, o.z - q.z); }

  // ---------------------------------------------------------------- every frame, also while a menu is open
  update(dt) {
    const now = performance.now(), v = this.voice; if (this.on) { v.heard = [...this.others.values()].some((o) => o.mic && !v.muted.has(o.id) && this.far(o.id) < FAR); v.tune(); if (v.near !== this.nigh) { this.nigh = v.near; this.changed?.(); } }
    const L = this.on ? [...(v.live ? [v.near || !this.others.size ? 'คุณ' : 'คุณ (ไม่มีใครอยู่ใกล้พอจะได้ยิน)'] : []), ...[...this.others.values()].filter((o) => o.mic && !v.muted.has(o.id) && this.far(o.id) < FAR).map((o) => o.name)] : [];
    const t = this.on && this.g.net ? `<b>ห้อง ${this.code}</b> · ${this.others.size + 1}/${SEATS} คน${this.up ? '' : ' · กำลังต่อใหม่…'}${L.length ? `<br>${MIC} ${esc(L.slice(0, 4).join(', ') + (L.length > 4 ? ` +${L.length - 4}` : ''))}` : ''}` : '';
    if (this.text !== t) { this.text = t; this.elNet.innerHTML = t; this.elNet.classList.toggle('hide', !t); document.body.classList.toggle('online', !!t); document.body.classList.toggle('talking', !!v?.live); }
    this.cars = []; this.folk = [];
    if (!this.on) { this.t0 = now; return; }
    if (this.up && this.sent && now - this.sent > this.pause) {
      const p = this.state(), o = {};
      if (this.in && p !== this.last) o.p = this.last = p;
      if (this.in && now - (this.sentF ?? 0) > 1000) { this.sentF = now; const f = this.g.farm.pack(); if (f !== this.lastF) o.f = this.lastF = f; }
      if (Object.keys(o).length || now - this.sent > BEAT) { this.sent = now; this.put(o); }
    }
    for (const [k, o] of this.others) { if (now - o.seen > GONE) this.drop(k); else if (o.in) {
      const was = o.man.clip; o.update(dt, now);
      if (o.x === undefined || !this.g.net) continue;
      if (o.car) this.cars.push(o.car); else { this.folk.push(o.man); if (o.left) this.cars.push(o.left); }
      if (o.man.clip === 'Fall' && was !== 'Fall') { this.g.sound.hit(o.man, .6); this.g.blood.hit(o.man, .5); }                         // run over or kicked down
    } }
  }

  /** How much of the city's own crowd there is room for: every friend close by takes the place of somebody, and phones get fewer from the start. */
  get room() { return this.g.net ? clamp((this.g.input.touch ? .7 : .9) - (this.by ?? 0) * .05, .35, 1) : 1; }

  draw(w, cx, cz, D) {
    const g = this.g, c = g.cam.c, now = performance.now(), L = [...this.others.values()], hi = w.hi;
    for (const o of L) o.far = o.in && o.x !== undefined ? Math.hypot(o.x - cx, o.z - cz) : 1e9;
    L.sort((a, b) => a.far - b.far); this.by = L.filter((o) => o.far < 150).length;
    for (const [i, o] of L.entries()) {
      if (o.x === undefined || !o.in) { o.el.style.display = 'none'; continue; }
      if (i > 2) w.hi = 0;                                              // the three nearest in full detail; twenty of them would be more than the whole street
      const E = i > 7 ? D * .5 : D;
      if (o.car ?? o.left) (o.car ?? o.left).draw(w, cx, cz, E);
      if (!o.car || o.far < 80) o.man.draw(w, cx, cz, i > 7 ? Math.max(E, Math.min(D, .7)) : D);
      w.hi = hi;
      const d = Math.hypot(o.x - g.player.x, o.z - g.player.z), a = Math.sin(g.cam.yaw) * (o.x - c.position.x) + Math.cos(g.cam.yaw) * (o.z - c.position.z);
      if (d > 120 || a < .5) { o.el.style.display = 'none'; continue; }
      const v = c.position.clone().set(o.x, o.y + (o.car ? o.car.m.size[2] + .55 : 2.05), o.z).project(c);
      o.el.style.display = ''; o.el.classList.toggle('talk', now < (o.talk ?? 0)); o.el.classList.toggle('mic', o.mic);
      const to = `translate(-50%,-100%) translate(${Math.round((v.x * .5 + .5) * innerWidth)}px,${Math.round((.5 - v.y * .5) * innerHeight)}px)`;
      if (o.to !== to) o.el.style.transform = o.to = to;
    }
  }

  icons() {
    const L = [...this.others.values()].filter((o) => o.in), name = (o) => (esc(o.name) === o.name ? o.name : '');
    return [...L.filter((o) => M.steads[o.seat]).map((o) => ({ x: M.steads[o.seat].x - 44, z: M.steads[o.seat].z + 38, c: '#4f8f86', t: name(o) ? `ไร่ของ ${name(o)}` : '' })), ...L.filter((o) => o.x !== undefined).map((o) => ({ x: o.x, z: o.z, c: '#19a7a0', t: name(o), edge: true }))];
  }

  /** Somewhere in the province: dry, beside a road, no walls around, and not next to a friend. */
  /** Of four random places the one with the fewest buildings around: the old town is the heaviest part of the map, above all while everything is still loading. */
  spot() {
    const L = [0, 1, 2, 3].map(() => { const s = this.place(); let n = 0; for (const o of M.items) if (Math.abs(o.x - s.x) < 160 && Math.abs(o.z - s.z) < 160 && M.isBuilding(o.m)) n++; return [n, s]; });
    return L.sort((a, b) => a[0] - b[0])[0][1];
  }

  place() {
    const near = [...this.others.values()].filter((o) => o.in && o.x !== undefined), E = M.edges.filter((e) => e.L > 60);
    for (let i = 0; i < 400; i++) {
      const e = E[Math.floor(Math.random() * E.length)], s = 20 + Math.random() * (e.L - 40), [x0, z0, dx, dz] = M.along(e, s), k = (e.w / 2 + 1.4) * (Math.random() < .5 ? -1 : 1), x = x0 - dz * k, z = z0 + dx * k;
      if (Math.abs(x) > 2250 || Math.abs(z) > 2250 || M.lift(e, s) > .05 || M.sample(M.water, x, z) < 14 || Math.hypot(x - M.farm.x, z - M.farm.z) > 2000) continue;
      if (near.some((o) => Math.hypot(o.x - x, o.z - z) < 150) || M.steads.some((q) => Math.hypot(q.x - x, q.z - z) < 150)) continue;
      if (this.g.world.near(x, z).some((o) => M.isBuilding(o.m) && Math.hypot(o.x - x, o.z - z) < A.models[o.m].reach + 1)) continue;
      if (Math.abs(this.g.phys.floor(x, z, 4, .5) - M.landY(x, z)) > .4) continue;
      return { x, z, yaw: Math.atan2(dx, dz) };
    }
    const h = this.g.jobs.home; return { x: h.x + 4.6, z: h.z + 2.4, yaw: 0 };
  }

  // ---------------------------------------------------------------- the panel: sign in, list of rooms, lobby
  /** The page is loaded again between the two kinds of game: nothing of one can leak into the other. */
  static reload(lobby) { try { if (lobby) sessionStorage.setItem(LOBBY, '1'); } catch { /* no storage: the title appears */ } location.reload(); }

  /** The room of an invitation: ?room=CODE. It stays in the address while the player is in it, so loading the page again leads back to it. */
  static get invite() { const c = (new URLSearchParams(location.search).get('room') ?? '').toUpperCase(); return CODE.test(c) ? c : ''; }

  static address(code) {
    const q = new URLSearchParams(location.search); q.delete('room'); q.delete('openExternalBrowser'); if (code) q.set('room', code);
    try { history.replaceState(null, '', location.pathname + (String(q) ? `?${q}` : '') + location.hash); } catch { /* the address stays as it is */ }
  }

  static get asked() { try { const v = sessionStorage.getItem(LOBBY); sessionStorage.removeItem(LOBBY); return !!v; } catch { return false; } }

  over(why) { const p = this.g.ui.open(`<h2>ออกจากห้องแล้ว</h2><p>${esc(why)}</p><p>ไร่และเงินออนไลน์ของคุณบันทึกไว้แล้ว</p><button data-n="lobby">กลับห้องล็อบบี้</button><button data-n="title" class="quiet">หน้าแรก</button>`); this.g.net = false; this.g.on = false; const c = this.wasIn; p.onclick = (e) => { const a = e.target.dataset?.n; if (!a) return; Online.address(a === 'lobby' ? c : ''); Online.reload(a === 'lobby'); }; }

  /** go() = called when the game starts, from the title screen. */
  panel(go) {
    const g = this.g, ui = g.ui, p = ui.open(''), box = p.querySelector('.box'), me = this.me;
    let msg = '', busy = '', rooms = null, view = '', code = Online.invite, called = code;       // called = the room of the invitation, until it has been tried
    box.classList.add('netbox');
    const alive = () => box.isConnected, $ = (q) => box.querySelector(q), head = '<h2>เล่นออนไลน์</h2>', foot = '<p class="msg" role="status"></p>', back = '<button data-n="x" class="quiet">ปิด</button>';
    const once = (k, html) => { if (view !== k) { view = k; box.innerHTML = html(); const m = $('[data-n=mic]'); if (m) this.hold(m); } };
    const start = () => { if (!go || g.on) return; g.pick?.play(); this.begun = this.changed = this.note = null; ui.close(); this.rdy = true; this.in = true; go(); this.lastF = g.farm.pack(); this.last = this.state(); this.put({ g: true, r: true, p: this.last, f: this.lastF }); };
    const show = () => {
      if (!alive()) return;
      if (!this.ready) { once('no', () => `${head}<p>เจ้าของเกมยังไม่ได้เปิดโหมดออนไลน์ เล่นคนเดียวได้ตามปกติ</p>${back}`); return; }
      if (APPS.test(navigator.userAgent)) { once('app', () => `${head}<p>Google ไม่ให้เข้าสู่ระบบจากเบราว์เซอร์ในแอปแชต เปิดหน้านี้ใน Chrome หรือ Safari แล้วลองอีกครั้ง</p>${foot}${/Android/i.test(navigator.userAgent) ? '<button data-n="chrome">เปิดใน Chrome</button>' : ''}<button data-n="copy" class="quiet">คัดลอกลิงก์</button>${back}`); $('.msg').textContent = msg; return; }
      if (g.on && !g.net) { once('solo', () => `${head}<p>เกมเดี่ยวจะถูกบันทึกไว้ก่อน แล้วไปที่ห้องล็อบบี้ ไร่และเงินในโหมดออนไลน์แยกจากเกมเดี่ยว</p><button data-n="lobby">บันทึกแล้วไปล็อบบี้</button>${back}`); return; }
      if (this.on) {
        once('room', () => `<h2>ห้อง <span class="code">${this.code}</span></h2>${g.net ? '' : `<div class="who"><label>ชื่อเล่นในเกม <input data-m="name" type="text" maxlength="16" autocomplete="off" value="${esc(me.name)}"></label><button data-n="who" class="quiet">เลือกตัวละคร</button></div>`}<div class="seats"></div><p class="tip"></p>${foot}<div class="row"><button data-n="mic" class="mic">${MIC} ${g.input.touch ? 'กดค้างเพื่อพูด' : 'กดค้างหรือกด P เพื่อพูด'}</button><button data-n="share" class="quiet">คัดลอกลิงก์ชวนเพื่อน</button></div>${g.net ? '<button data-n="x">กลับเข้าเกม</button>' : '<button data-n="go"></button>'}<button data-n="leave" class="quiet">ออกจากห้อง</button>`);
        const host = this.host, id = this.user?.uid, mine = host === id, wait = [...this.others.entries()].filter(([k, o]) => k !== host && !o.rdy && !o.in).length, V = { on: 'ได้ยินเสียง', wait: 'กำลังต่อเสียง', off: 'ต่อเสียงไม่ได้' };
        const L = [{ id, name: me.name, seat: this.seat, rdy: this.rdy, in: g.net, self: true, mic: this.voice.live }, ...[...this.others].map(([k, o]) => ({ id: k, name: o.name, seat: o.seat, rdy: o.rdy, in: o.in, mic: o.mic }))].sort((a, b) => a.seat - b.seat);
        $('.seats').innerHTML = L.map((o) => { const i = o.seat; return `<div class="seat ${o.mic ? 'mic' : ''}"><b>${o.mic ? MIC : ''}${esc(o.name)}${o.self ? ' (คุณ)' : ''}</b><small>ไร่ ${i + 1} · ${o.in ? 'อยู่ในเกม' : o.id === host ? 'หัวหน้าห้อง' : o.rdy ? 'พร้อมแล้ว' : 'ยังไม่พร้อม'}</small>${o.self ? '' : `<small>${this.voice.state(o.id) === 'on' && this.far(o.id) >= FAR ? 'อยู่ไกล ไม่ได้ยินเสียง' : V[this.voice.state(o.id)]}</small><button data-u="${esc(o.id)}">${this.voice.muted.has(o.id) ? 'เปิดเสียง' : 'ปิดเสียง'}</button>`}</div>`; }).join('') + (L.length < SEATS ? `<div class="seat none"><b>ว่างอีก ${SEATS - L.length} ที่</b><small>${L.length}/${SEATS} คน</small></div>` : '');
        $('.tip').textContent = g.net ? '' : this.at ? 'ห้องนี้เริ่มเล่นแล้ว เข้าไปสมทบได้เลย' : mine ? (wait ? `รอเพื่อนอีก ${wait} คนกดพร้อม` : this.others.size ? 'ทุกคนพร้อมแล้ว' : 'ส่งรหัสห้องให้เพื่อน หรือเริ่มก่อนแล้วให้เพื่อนตามมาก็ได้') : 'เกมเริ่มพร้อมกันเมื่อหัวหน้าห้องกดเริ่ม';
        const b = $('[data-n=go]'); if (b) { b.textContent = this.at ? 'เข้าเกม' : mine ? 'เริ่มเกม' : this.rdy ? 'ยกเลิกพร้อม' : 'พร้อม'; b.disabled = !this.at && mine && wait > 0; }
      } else if (!this.user) {
        once('in', () => called ? `<h2>คำชวนเข้าห้อง <span class="code">${called}</span></h2><p>เข้าสู่ระบบแล้วจะไปที่ล็อบบี้ของห้องนี้ทันที</p><div class="set"><label>ชื่อเล่นในเกม <input data-m="name" type="text" maxlength="16" autocomplete="off" value="${esc(me.name)}" placeholder="ไม่เกิน 16 ตัวอักษร"></label></div><p>ผู้เล่นอื่นเห็นเฉพาะชื่อเล่นที่คุณตั้ง ไม่เห็นชื่อจริงหรืออีเมล</p>${foot}<button data-n="in">เข้าสู่ระบบด้วย Google</button>${back}` : `${head}<p>เล่นกับเพื่อนในห้องเดียวกันได้ถึง 20 คน เกิดคนละที่ มีที่นาคนละไร่ เวลาเดินพร้อมกัน และคุยกันด้วยเสียงได้</p><p>ผู้เล่นอื่นเห็นเฉพาะชื่อเล่นที่คุณตั้ง ไม่เห็นชื่อจริงหรืออีเมล</p>${foot}<button data-n="in">เข้าสู่ระบบด้วย Google</button>${back}`);
        $('[data-n=in]').disabled = !!busy;
      } else {
        once('list', () => `<h2>ล็อบบี้</h2><p class="now" role="status"></p><div class="set"><label>ชื่อเล่นในเกม <input data-m="name" type="text" maxlength="16" autocomplete="off" value="${esc(me.name)}" placeholder="ไม่เกิน 16 ตัวอักษร"></label><label>สีเสื้อ <select data-m="shirt">${SHIRTS.map(([, t], i) => `<option value="${i}" ${i === me.shirt ? 'selected' : ''}>${t}</option>`).join('')}</select></label></div>
          <div class="two"><section><h3>สร้างห้องใหม่</h3><label class="chk"><input type="checkbox" data-m="open" ${me.open ? 'checked' : ''}> ให้คนอื่นเห็นห้องนี้</label><button data-n="new">สร้างห้อง</button></section><section><h3>เข้าห้องเพื่อน</h3><input data-m="code" type="text" maxlength="5" autocomplete="off" autocapitalize="characters" spellcheck="false" value="${esc(code)}" placeholder="รหัส 5 ตัว" aria-label="รหัสห้อง"><button data-n="code">เข้าห้อง</button></section></div>
          <h3>ห้องที่เปิดอยู่ <button data-n="again" class="small">โหลดใหม่</button></h3><div class="rooms"></div>${foot}${back}<button data-n="out" class="quiet">ออกจากระบบ</button>`);
        const all = (rooms ?? []).reduce((a, r) => a + r.n, 0);          // players in rooms that are not hidden; a hidden room is known only to those in it
        $('.now').innerHTML = !rooms ? '' : all ? `<b>ออนไลน์อยู่ ${all} คน ใน ${rooms.length} ห้อง</b> <small>ไม่นับห้องที่ซ่อนไว้</small>` : '<b>ตอนนี้ยังไม่มีคนออนไลน์</b> <small>ไม่นับห้องที่ซ่อนไว้</small>';
        $('.rooms').innerHTML = rooms?.length ? rooms.slice(0, 30).map((r) => `<div><span><b>${esc(r.names)}</b><small>${r.n}/${SEATS} คน · ${r.play ? 'กำลังเล่น' : 'รอในล็อบบี้'}${r.mine ? ' · บัญชีนี้อยู่ในห้องแล้ว' : ''}</small></span><button data-c="${r.code}" ${r.n >= SEATS || busy ? 'disabled' : ''}>${r.n >= SEATS ? 'เต็ม' : 'เข้า'}</button></div>`).join('') : `<p>${rooms ? 'ยังไม่มีห้องที่เปิดอยู่ สร้างห้องแรกได้เลย' : ''}</p>`;
        for (const b of box.querySelectorAll('[data-n=new],[data-n=code]')) b.disabled = !!busy;
      }
      const m = $('.msg'); if (m) m.textContent = busy || msg;
    };
    const run = async (t, f) => { busy = t; msg = ''; show(); try { await f(); } catch (e) { console.warn(e); msg = e?.code || !e?.message || e instanceof TypeError || /permission/i.test(e.message) ? reason(e) : e.message; } busy = ''; show(); };
    const count = async () => { if (this.user && !this.on) rooms = await this.rooms(); };
    const tick = setInterval(async () => {                            // the number stays true while the list is open
      if (!alive()) { clearInterval(tick); return; }
      if (view !== 'list' || busy || document.hidden || !this.user || this.on) return;
      try { await count(); if (alive() && view === 'list' && !busy) show(); } catch { /* the next time */ }
    }, 15000);
    const enter = (c) => {
      me.name = clean($('[data-m=name]')?.value ?? me.name);
      if (!me.name) { msg = 'ตั้งชื่อเล่นก่อน'; show(); $('[data-m=name]')?.focus(); return; }
      me.kind = Math.max(0, LOOKS.findIndex((l) => l[0] === g.player.kind)); g.keep('net', { name: me.name, shirt: me.shirt, open: me.open });
      run('กำลังเข้าห้อง…', async () => { try { await this.join(c); } catch (e) { await count().catch(() => {}); throw e; } [g.player.kind, g.player.shirt] = looks(lookOf(me)); });
    };
    // an invitation leads straight to the lobby of that room; who has no name yet gets one and can change it there
    const answer = () => {
      const c = called; if (!c || !this.user || this.on) return false;
      called = ''; me.name ||= `ผู้เล่น ${100 + Math.floor(Math.random() * 900)}`; view = ''; show(); enter(c); return true;
    };
    const look = () => { p.classList.add('hide'); new Pick(g, 'ตกลง', back2, back2); };
    const back2 = () => { if (!alive()) return; p.classList.remove('hide'); g.paused = true; me.kind = Math.max(0, LOOKS.findIndex((l) => l[0] === g.player.kind)); if (this.on) this.put({ l: lookOf(me) }); show(); };
    const named = (v) => { const n = clean(v); if (!n || n === me.name) return; me.name = n; if (!this.on) return; g.keep('net', { name: n, shirt: me.shirt, open: me.open }); this.put({ n }); if (this.list) this.D.set(this.list, (this.at ? 1 : 0) + n).catch(() => {}); show(); };
    this.changed = show; this.note = (t) => { msg = t; show(); }; this.begun = () => { if (alive() && !busy) start(); };
    p.onchange = (e) => { const k = e.target.dataset.m; if (k === 'name') named(e.target.value); else if (k === 'shirt') me.shirt = +e.target.value; else if (k === 'open') me.open = e.target.checked; };
    p.oninput = (e) => { if (e.target.dataset.m === 'code') code = e.target.value = e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, ''); };
    p.onclick = async (e) => {
      const b = e.target.closest('button'), a = b?.dataset.n;
      if (!b) return;
      if (b.dataset.u) { this.voice?.mute(b.dataset.u); show(); return; }
      if (b.dataset.c) { enter(b.dataset.c); return; }
      if (a === 'x') { this.changed = this.note = this.begun = null; ui.close(); if (!this.on && this.D && !this.mine) this.D.goOffline(this.db); }
      if (a === 'lobby') { g.save(); Online.reload(true); }
      if (a === 'in' && this.U) run('รอการยืนยันจากหน้าต่าง Google…', async () => { await this.signIn(); await count(); }).then(answer);
      if (a === 'who') look();
      if (a === 'chrome') location.href = `intent://${location.host}${location.pathname}${location.search}#Intent;scheme=${location.protocol.slice(0, -1)};package=com.android.chrome;end`;
      if (a === 'copy') { try { await navigator.clipboard.writeText(location.href); msg = 'คัดลอกลิงก์แล้ว'; } catch { msg = location.href; } show(); }
      if (a === 'out') run('กำลังออกจากระบบ…', () => this.signOut());
      if (a === 'again') run('กำลังโหลด…', count);
      if (a === 'new') enter();
      if (a === 'code') enter(code || ' ');
      if (a === 'leave') { if (g.net) { g.save(); await this.leave(); Online.reload(true); } else run('กำลังออก…', async () => { await this.leave(); await count(); }); }
      if (a === 'share') { const u = `${location.origin}${location.pathname}?room=${this.code}&openExternalBrowser=1`; if (g.input.touch && navigator.share) { try { await navigator.share({ title: 'Ayutthaya simulator', text: `มาเล่นด้วยกันในห้อง ${this.code}`, url: u }); } catch { /* closed again */ } return; } try { await navigator.clipboard.writeText(u); msg = 'คัดลอกลิงก์แล้ว ส่งให้เพื่อนได้เลย'; } catch { msg = u; } show(); }
      if (a === 'go') { if (this.at) start(); else if (this.host === this.user.uid) this.put({ a: this.D.serverTimestamp() }); else { this.rdy = !this.rdy; this.put({ r: this.rdy }); show(); } }
    };
    p.onkeydown = (e) => { if (e.key !== 'Enter') return; const k = e.target.dataset.m; if (k === 'code') { e.preventDefault(); $('[data-n=code]')?.click(); } };
    if (this.ready && !this.on && !(g.on && !g.net)) run('กำลังเชื่อมต่อ…', async () => { await this.load(); await count(); }).then(answer); else show();
  }
}
