// Online mode: Google sign-in and other players in the same city. Shared: where players are, what they drive, short phrases.
// Not shared: farms, money, traffic, destroyed buildings. The Firebase code is fetched only when the online panel is opened.
import { LANG } from './lang.js';
import { A } from './assets.js';
import { Person, Vehicle } from './actors.js';
import CONFIG from './online.config.js';
import { FLEET } from './fleet.js';
import { CAST } from './people.js';
import { clamp, lin, wrap } from './util.js';

const ROOMS = 8, FULL = 12;                                         // 96 players: the free Firebase plan allows 100 connections
const SEND = 250, BEAT = 12000, GONE = 40000, LATE = 350;           // ms: between updates, sign of life, forget a player, playback delay
export const SAY = ['สวัสดี!', 'ตามมาเลย', 'มาทางนี้', 'ไปแข่งรถกัน', 'ขอบคุณ', 'เก่งมาก!', 'รอแป๊บนะ', 'ช่วยด้วย!', 'ไปก่อนนะ', '555'];
const LOOKS = CAST, SHIRTS = [[0xc4161c, 'แดง'], [0x2f6fb0, 'น้ำเงิน'], [0x3f8a4a, 'เขียว'], [0xe0b23a, 'เหลือง'], [0xe89ab5, 'ชมพู'], [0xf4f4f0, 'ขาว'], [0xffffff, 'ตามชุดเดิม']];
/** Two digits are all that the rules of the database let through: people from number 10 on wear only their own clothes and say so with a 9. */
const code = (k, s) => (k > 9 ? `${k - 10}-9` : `${k}-${s}`), looks = (v) => { let [k, s] = String(v ?? '').split('-').map(Number); if (s === 9) { k += 10; s = 6; } return [(LOOKS[k] ?? LOOKS[0])[0], lin((SHIRTS[s] ?? SHIRTS[0])[0])]; };
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`), clean = (s) => String(s ?? '').replace(/[\p{C}\s]+/gu, ' ').trim().slice(0, 16);
const LOCAL = ['localhost', '127.0.0.1'].includes(location.hostname) && new URLSearchParams(location.search).has('emu');      // tests talk to the Firebase emulator
const APPS = /\bLine\/|FBAN|FBAV|Instagram|TikTok|musical_ly/i;       // Google refuses to sign in inside these apps
const WHY = {
  'auth/popup-closed-by-user': 'ปิดหน้าต่าง Google ก่อนเข้าสู่ระบบเสร็จ ลองกดอีกครั้ง', 'auth/cancelled-popup-request': 'เปิดหน้าต่าง Google อยู่แล้ว',
  'auth/popup-blocked': 'เบราว์เซอร์บล็อกหน้าต่าง Google อนุญาตป๊อปอัปของเว็บนี้แล้วกดอีกครั้ง', 'auth/network-request-failed': 'ต่ออินเทอร์เน็ตไม่ได้ ลองใหม่อีกครั้ง',
  'auth/unauthorized-domain': `เจ้าของเกมยังไม่ได้เพิ่ม ${location.hostname} ใน Firebase (Authentication > Settings > Authorized domains)`,
  'auth/operation-not-allowed': 'เจ้าของเกมยังไม่ได้เปิดล็อกอิน Google ใน Firebase', 'auth/configuration-not-found': 'เจ้าของเกมยังไม่ได้เปิดล็อกอิน Google ใน Firebase',
};
const reason = (e) => WHY[e?.code] ?? (/permission/i.test(e?.code + e?.message) ? 'ฐานข้อมูลไม่อนุญาต เจ้าของเกมต้องใส่กฎจากไฟล์ database.rules.json' : `เข้าออนไลน์ไม่ได้ (${e?.code ?? e?.message ?? e})`);

/** Someone else's player: a few positions with their time, played back a moment later so that movement is smooth. */
class Other {
  constructor(id) { this.id = id; this.q = []; this.man = new Person('man', 0, 0); this.man.keep = true; this.car = null; this.said = ''; }

  look(v) { [this.man.kind, this.man.shirt] = looks(v); }

  /** p = "x,z,y,yaw,clip,rate" or "x,z,y,yaw,=kind,speed,steer,colour". Nothing in it is trusted. */
  add(p, now) {
    if (typeof p !== 'string') return;
    const a = p.split(','), [x, z, y, yaw] = a.map(Number);
    if (![x, z, y, yaw].every(Number.isFinite)) return;
    const s = { t: now, x: clamp(x, -2500, 2500), z: clamp(z, -2500, 2500), y: clamp(y, -5, 120), yaw: wrap(yaw), v: clamp(+a[5] || 0, -80, 80), st: clamp(+a[6] || 0, -1, 1) }, k = String(a[4]);
    if (k[0] === '=') { if (!Object.hasOwn(FLEET, k.slice(1)) || !A.models[k.slice(1)]) return; s.car = k.slice(1); s.c = clamp(parseInt(a[7], 36) || 0, 0, 0xffffff); } else s.clip = Object.hasOwn(A.clips, k) ? k : 'Idle';
    const l = this.q[this.q.length - 1];
    if (l && (Math.hypot(l.x - s.x, l.z - s.z) > 60 || l.car !== s.car)) this.q = [];      // moved far away or changed vehicle: no sliding
    else if (l && now - l.t > SEND * 2.4) this.q.push({ ...l, t: now - SEND });            // stood still until now
    this.q.push(s); this.seen = now;
    if (this.q.length > 12) this.q.shift();
  }

  update(dt, now) {
    const Q = this.q, t = now - LATE;
    if (!Q.length) return;
    while (Q.length > 2 && Q[1].t <= t) Q.shift();
    const a = Q[0], b = Q[1] ?? a, u = b === a ? 0 : clamp((t - a.t) / Math.max(1, b.t - a.t), 0, 1.6), m = u > .5 ? b : a, x = a.x + (b.x - a.x) * u, z = a.z + (b.z - a.z) * u, y = a.y + (b.y - a.y) * Math.min(1, u), yaw = a.yaw + wrap(b.yaw - a.yaw) * Math.min(1, u);
    if (m.car) {
      if (this.car?.kind !== m.car) { this.car = new Vehicle(m.car, x, z, yaw, [1, 1, 1]); this.car.driver = this.man; }
      const c = this.car;
      c.c = [16, 8, 0].map((s) => (((m.c >> s) & 255) / 255) ** 2);
      Object.assign(c, { x, z, y, yaw, v: m.v, steer: m.st });
      c.spin += c.v * dt / (c.m.wheels[0]?.[1] ?? 1);
      c.seat(this.man);
    } else { this.car = null; Object.assign(this.man, { x, z, y, yaw }); this.man.play(m.clip, m.v || 1); }
    this.man.tick(dt);
    this.x = x; this.z = z; this.y = y;
  }
}

export class Online {
  constructor(g) {
    this.g = g; this.on = false; this.others = new Map(); this.user = null; this.n = 0; this.off = [];
    this.me = { name: '', kind: Math.max(0, LOOKS.findIndex((l) => l[0] === g.player.kind)), shirt: 6, ...g.set.net };
    const ui = document.getElementById('ui').querySelector('#hud');
    ui.insertAdjacentHTML('beforeend', '<div id="names"></div><div id="net" class="hide"></div><div id="say" class="hide"></div>');
    this.elNames = ui.querySelector('#names'); this.elNet = ui.querySelector('#net'); this.elSay = ui.querySelector('#say');
    this.elSay.innerHTML = SAY.map((s, i) => `<button data-i="${i}">${g.input.touch ? '' : `<kbd>${(i + 1) % 10}</kbd>`}${s}</button>`).join('');
    this.elSay.onclick = (e) => { const b = e.target.closest('button'); if (b) this.say(+b.dataset.i); };
    if (g.set.net) this.dress();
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
      u.onAuthStateChanged(this.auth, (v) => { this.user = v; if (!v && this.on) this.leave(); });
    })().catch((e) => { this.loading = null; throw e; });
  }

  async signIn() {
    const p = new this.U.GoogleAuthProvider();
    p.setCustomParameters({ prompt: 'select_account' });
    await this.U.signInWithPopup(this.auth, p);                    // only the default profile scope; the e-mail address is never sent to other players
    this.user = this.auth.currentUser;
  }

  async signOut() { await this.leave(); await this.U.signOut(this.auth); this.user = null; }

  /** Number of players in every city. */
  async rooms() {
    this.D.goOnline(this.db);
    const s = (await this.D.get(this.D.ref(this.db, 'lobby'))).val() ?? {};
    return Array.from({ length: ROOMS }, (_, i) => Object.keys(s[`r${i + 1}`] ?? {}).filter((k) => k !== this.user?.uid).length);
  }

  dress() { const p = this.g.player; [p.kind, p.shirt] = looks(code(this.me.kind, this.me.shirt)); }

  /** room 1..8, or 0 = the fullest one that still has a place. */
  async join(room = 0) {
    await this.leave();
    const D = this.D, n = await this.rooms();
    if (room ? n[room - 1] >= FULL : Math.min(...n) >= FULL) throw new Error(room ? 'เมืองนี้เต็มแล้ว เลือกเมืองอื่น' : 'ทุกเมืองเต็มแล้ว ลองใหม่ภายหลัง');
    if (!room) { const free = n.map((v, i) => [v, i + 1]).filter((q) => q[0] < FULL).sort((a, b) => b[0] - a[0] || a[1] - b[1]); room = free[0][1]; }
    const id = this.user.uid, all = D.ref(this.db, `rooms/r${room}`), mine = this.mine = D.child(all, id), lobby = this.lobby = D.ref(this.db, `lobby/r${room}/${id}`), key = Math.random().toString(36).slice(2, 12);
    this.key = key; this.room = room; this.last = '';
    const enter = async () => {                                     // also after every lost connection
      if (this.key !== key) return;
      await Promise.all([D.onDisconnect(mine).remove(), D.onDisconnect(lobby).remove()]);
      if (this.key !== key) return;
      this.last = this.state();
      await Promise.all([D.set(mine, { n: this.me.name, l: code(this.me.kind, this.me.shirt), s: key, t: D.serverTimestamp(), p: this.last }), D.set(lobby, true)]);
      this.sent = performance.now();
    };
    this.dress(); this.g.keep('who', this.g.player.kind);
    await enter();
    this.on = true; this.up = true;
    let first = true;
    this.off.push(
      D.onValue(D.ref(this.db, '.info/connected'), (s) => { this.up = !!s.val(); if (this.up && !first) enter().catch((e) => this.fail(e)); first = false; }),
      D.onChildAdded(all, (s) => this.got(s, true), (e) => this.fail(e)), D.onChildChanged(all, (s) => this.got(s)),
      D.onChildRemoved(all, (s) => { const o = this.others.get(s.key); if (o) { this.g.ui.toast(`${o.name} ออกจากเมือง`); this.drop(s.key); } }),
    );
  }

  fail(e) { console.warn(e); if (!this.on) return; this.leave(); this.g.ui.toast(reason(e)); }

  got(s, fresh) {
    const v = s.val(), now = performance.now();
    if (!v || typeof v !== 'object') return;
    if (s.key === this.user?.uid) { if (v.s !== this.key && this.on) { this.stolen = true; this.leave(); this.g.ui.toast('บัญชีนี้เข้าเล่นจากอีกหน้าต่างหรืออีกเครื่องแล้ว'); } return; }
    let o = this.others.get(s.key);
    if (!o) { o = new Other(s.key); o.el = document.createElement('div'); o.el.innerHTML = '<i></i><span></span>'; this.elNames.append(o.el); this.others.set(s.key, o); }
    const name = clean(v.n) || 'ผู้เล่น';
    if (o.name !== name) { const hello = !o.name && this.on && now - this.t0 > 2500; o.name = name; o.el.lastChild.textContent = name; if (hello) this.g.ui.toast(`${name} เข้ามาในเมือง`); }
    o.look(v.l);
    if (o.p !== v.p) { o.p = v.p; o.add(v.p, now); }
    o.seen = now;
    if (typeof v.e === 'string' && v.e !== o.said) { o.said = v.e; if (!fresh) this.bubble(o, +v.e.split('-')[1]); }
  }

  bubble(o, i) { const e = o.el.firstChild; e.textContent = SAY[i] ?? ''; o.talk = performance.now() + 5000; const p = this.g.player; if (SAY[i] && Math.hypot(o.x - p.x, o.z - p.z) > 60) this.g.ui.toast(`${o.name}: ${SAY[i]}`); }

  drop(k) { this.others.get(k)?.el.remove(); this.others.delete(k); }

  async leave() {
    if (!this.mine) return;
    const D = this.D, mine = this.mine, lobby = this.lobby, taken = this.stolen;
    for (const f of this.off) f();
    this.off = []; this.on = false; this.mine = this.lobby = this.key = null; this.stolen = false;
    for (const k of [...this.others.keys()]) this.drop(k);
    this.elSay.classList.add('hide');
    try { await Promise.all([D.onDisconnect(mine).cancel(), D.onDisconnect(lobby).cancel(), ...(taken ? [] : [D.remove(mine), D.remove(lobby)])]); } catch (e) { console.warn(e); }
    if (!this.mine) D.goOffline(this.db);                          // a player who is not in a city uses no connection
  }

  state() {
    const p = this.g.player, c = p.car, o = c ?? p, r = (v, k = 10) => Math.round(v * k) / k, a = [r(o.x), r(o.z), r(o.y, 20), r(wrap(o.yaw), 50)];
    if (c) a.push('=' + c.kind, r(c.v), r(c.steer, 20), c.c.reduce((n, v) => n * 256 + Math.round(Math.sqrt(clamp(v, 0, 1)) * 255), 0).toString(36)); else a.push(p.clip, r(p.rate));
    return a.join(',');
  }

  say(i) {
    this.elSay.classList.add('hide');
    if (!this.on || !SAY[i] || performance.now() - (this.saidT ?? -9e9) < 1500) return;
    this.saidT = performance.now(); this.n = (this.n + 1) % 99999;
    this.g.ui.toast(`คุณ: ${SAY[i]}`);
    this.D.update(this.mine, { e: `${this.n}-${i}`, t: this.D.serverTimestamp() }).catch((e) => this.fail(e));
  }

  toggleSay() { if (this.on) this.elSay.classList.toggle('hide'); }

  /** Every frame, also while a menu is open. */
  update(dt) {
    const now = performance.now(), t = this.on ? `ออนไลน์ · เมือง ${this.room} · ${this.others.size + 1} คน${this.up ? '' : ' · กำลังต่อใหม่…'}` : '';
    if (this.text !== t) { this.text = t; this.elNet.textContent = t; this.elNet.classList.toggle('hide', !t); document.body.classList.toggle('online', this.on); }
    if (!this.on) { this.t0 = now; return; }
    if (this.up && now - this.sent > SEND) {
      const p = this.state();
      if (p !== this.last || now - this.sent > BEAT) { this.last = p; this.sent = now; this.D.update(this.mine, { p, t: this.D.serverTimestamp() }).catch((e) => this.fail(e)); }
    }
    for (const [k, o] of this.others) { if (now - o.seen > GONE) this.drop(k); else o.update(dt, now); }
  }

  draw(w, cx, cz, D) {
    const g = this.g, c = g.cam.c, now = performance.now();
    for (const o of this.others.values()) {
      if (o.x === undefined) { o.el.style.display = 'none'; continue; }
      if (o.car) o.car.draw(w, cx, cz, D);
      if (!o.car || Math.hypot(o.x - cx, o.z - cz) < 80) o.man.draw(w, cx, cz, D);
      const d = Math.hypot(o.x - g.player.x, o.z - g.player.z), a = Math.sin(g.cam.yaw) * (o.x - c.position.x) + Math.cos(g.cam.yaw) * (o.z - c.position.z);
      if (d > 120 || a < .5) { o.el.style.display = 'none'; continue; }
      const v = c.position.clone().set(o.x, o.y + (o.car ? o.car.m.size[2] + .55 : 2.05), o.z).project(c);
      o.el.style.display = ''; o.el.classList.toggle('talk', now < (o.talk ?? 0));
      o.el.style.transform = `translate(-50%,-100%) translate(${(v.x * .5 + .5) * innerWidth}px,${(.5 - v.y * .5) * innerHeight}px)`;
    }
  }

  icons() { return [...this.others.values()].filter((o) => o.x !== undefined).map((o) => ({ x: o.x, z: o.z, c: '#19a7a0', t: esc(o.name) === o.name ? o.name : '', edge: true })); }

  // ---------------------------------------------------------------- the panel
  /** start = called when the player enters from the title screen. */
  panel(start) {
    const ui = this.g.ui, p = ui.open(''), box = p.querySelector('.box'), me = this.me;
    let msg = '', busy = '', n = null, room = 0;
    box.classList.add('netbox');
    const alive = () => box.isConnected, show = () => {
      if (!alive()) return;
      const head = '<h2>เล่นออนไลน์</h2>', foot = `<p class="msg" role="status">${esc(busy || msg)}</p>`, back = '<button data-n="x" class="quiet">ปิด</button>';
      if (!this.ready) { box.innerHTML = `${head}<p>เจ้าของเกมยังไม่ได้เปิดโหมดออนไลน์ เล่นคนเดียวได้ตามปกติ</p>${back}`; return; }
      if (APPS.test(navigator.userAgent)) { box.innerHTML = `${head}<p>Google ไม่ให้เข้าสู่ระบบจากเบราว์เซอร์ในแอปแชต เปิดหน้านี้ใน Chrome หรือ Safari แล้วลองอีกครั้ง</p>${back}`; return; }
      if (this.on) { box.innerHTML = `${head}<p>คุณอยู่ที่<b>เมือง ${this.room}</b> ชื่อ <b>${esc(me.name)}</b> มีผู้เล่น ${this.others.size + 1} คน</p><p>${[...this.others.values()].map((o) => esc(o.name)).join(' · ') || 'ยังไม่มีคนอื่น ชวนเพื่อนให้เลือกเมืองเดียวกัน'}</p>${foot}<button data-n="x">กลับเข้าเกม</button><button data-n="leave" class="quiet">ออกจากเมือง</button><button data-n="out" class="quiet">ออกจากระบบ</button>`; return; }
      if (!this.user) { box.innerHTML = `${head}<p>เดินและขับรถในเมืองเดียวกับผู้เล่นคนอื่น ไร่นา เงิน และอาคารที่พังยังเป็นของคุณคนเดียว</p><p>ผู้เล่นอื่นเห็นเฉพาะชื่อเล่นที่คุณตั้ง ไม่เห็นชื่อจริงหรืออีเมล</p>${foot}<button data-n="in" ${busy ? 'disabled' : ''}>เข้าสู่ระบบด้วย Google</button>${back}`; return; }
      const opt = (L, v) => L.map(([, t], i) => `<option value="${i}" ${i === v ? 'selected' : ''}>${t}</option>`).join('');
      box.innerHTML = `${head}<label>ชื่อเล่นในเกม <input data-m="name" type="text" maxlength="16" autocomplete="off" value="${esc(me.name)}" placeholder="ไม่เกิน 16 ตัวอักษร"></label><label>ตัวละคร <select data-m="kind">${opt(LOOKS, me.kind)}</select></label><label>สีเสื้อ <select data-m="shirt">${opt(SHIRTS, me.shirt)}</select></label>
        <label>เมือง <select data-m="room"><option value="0">เลือกให้อัตโนมัติ</option>${Array.from({ length: ROOMS }, (_, i) => `<option value="${i + 1}" ${room === i + 1 ? 'selected' : ''} ${n?.[i] >= FULL ? 'disabled' : ''}>เมือง ${i + 1}${n ? ` (${n[i]}/${FULL} คน)` : ''}</option>`).join('')}</select></label>${foot}<button data-n="join" ${busy ? 'disabled' : ''}>เข้าเมือง</button>${back}<button data-n="out" class="quiet">ออกจากระบบ</button>`;
    };
    const run = async (t, f) => { busy = t; msg = ''; show(); try { await f(); } catch (e) { console.warn(e); msg = e?.code || !e?.message || e instanceof TypeError ? reason(e) : /permission/i.test(e.message) ? reason(e) : e.message; } busy = ''; show(); };
    const count = async () => { if (this.user && !this.on) { n = await this.rooms(); } };
    const exit = () => { ui.close(); if (!this.on && this.D && !this.mine) this.D.goOffline(this.db); };
    p.onchange = (e) => { const k = e.target.dataset.m; if (!k) return; if (k === 'name') me.name = clean(e.target.value); else if (k === 'room') room = +e.target.value; else me[k] = +e.target.value; };
    p.onclick = (e) => {
      const a = e.target.dataset?.n;
      if (!a) return;
      if (a === 'x') exit();
      if (a === 'in' && this.U) run('รอการยืนยันจากหน้าต่าง Google…', async () => { await this.signIn(); await count(); });
      if (a === 'out') run('กำลังออกจากระบบ…', () => this.signOut());
      if (a === 'leave') run('กำลังออก…', async () => { await this.leave(); await count(); });
      if (a === 'join') {
        me.name = clean(box.querySelector('[data-m=name]').value);
        if (!me.name) { msg = 'ตั้งชื่อเล่นก่อน'; show(); box.querySelector('[data-m=name]').focus(); return; }
        run('กำลังเข้าเมือง…', async () => { await this.join(room); this.g.keep('net', { ...me }); if (!alive()) return; ui.close(); if (start) start(); ui.toast(`เข้าเมือง ${this.room} แล้ว ${this.g.input.touch ? 'แตะ "ทัก" เพื่อทักทาย' : 'กด T เพื่อทักทาย'}`); });
      }
    };
    p.onkeydown = (e) => { if (e.key === 'Enter' && e.target.dataset.m === 'name') { e.preventDefault(); box.querySelector('[data-n=join]')?.click(); } };
    if (this.ready && !this.on) run('กำลังเชื่อมต่อ…', async () => { await this.load(); await count(); }); else show();
  }
}
