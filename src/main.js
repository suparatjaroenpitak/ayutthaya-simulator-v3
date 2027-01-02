import { Fresh } from './fresh.js';
import { Stats } from './stats.js';
import { Pace } from './pace.js';
import { Coins } from './coins.js';
import { FLEET } from './fleet.js';
import '@fontsource/sarabun/thai-400.css';
import '@fontsource/sarabun/latin-400.css';
import '@fontsource/sarabun/thai-700.css';
import '@fontsource/sarabun/latin-700.css';
import * as THREE from 'three';
import * as Dr from './doors.js';
import { A, ALL, loadAll, loadDense, loadUltra, dropUltra, mobileSet, sharper, SMALL, U } from './assets.js';
import { Post } from './post.js';
import { solve } from './grip.js';
import { fire, GUNS, reload, trace } from './guns.js';
import { clamp, damp, lerp, LEVEL, NAMES, mat, wrap } from './util.js';

const KEY = 'krungkao-save', SETKEY = 'krungkao-settings';
const store = { get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, set(k, v) { try { const old = localStorage.getItem(k); if (old) localStorage.setItem(k + '.bak', old); localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } } };

const MEM = navigator.deviceMemory ?? 4, HEAVY = 'ayutthaya.heavy', PACE = 'ayutthaya.pace';      // GB as far as the browser tells; HEAVY: the ultra set of a phone is being loaded
/** First guess of the picture quality from what the browser tells about the device. */
function guess() {
  const coarse = matchMedia('(pointer: coarse)').matches, mem = navigator.deviceMemory ?? 4;
  let gpu = '';
  try { const c = document.createElement('canvas').getContext('webgl2'), e = c.getExtension('WEBGL_debug_renderer_info'); gpu = c.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : c.RENDERER) || ''; c.getExtension('WEBGL_lose_context')?.loseContext(); } catch { /* no WebGL 2: main() tells it */ }
  if (/swiftshader|llvmpipe|basic render|software/i.test(gpu)) return 'low';
  if (coarse) return (mem >= 6 && /Adreno \(TM\) (7[3-9]|8[3-9])\d|Immortalis|Mali-G7[12]\d|Xclipse 9/i.test(gpu)) || /Apple M\d/.test(gpu) || (/Apple/.test(gpu) && Math.min(screen.width, screen.height) >= 744) ? 'mid' : 'low';
  if (/RTX [2-9]0[6-9]0|RTX [2-9]0[5]0|RX (6[6-9]|7|9)\d\d|Apple M\d/i.test(gpu)) return 'ultra';
  return /GTX 1[06]|RTX|RX \d|Radeon Pro|Arc/i.test(gpu) ? 'high' : 'mid';
}

class Input {
  constructor(g, touch) {
    this.g = g; this.k = {}; this.stick = [0, 0]; this.tb = {}; this.touch = touch;
    const cv = g.canvas;
    addEventListener('keydown', (e) => { if (e.repeat || (e.target.matches?.('input[type=text]') && e.code !== 'Escape')) return; if (g.ui.talking) { if (['KeyE', 'Space', 'Enter', 'KeyF'].includes(e.code)) { e.preventDefault(); g.ui.nextTalk(); } return; } this.k[e.code] = true; if (['KeyW', 'KeyS', 'ArrowUp', 'ArrowDown'].includes(e.code)) this.setAuto(false); if (['Space', 'Tab', 'ArrowUp', 'ArrowDown'].includes(e.code)) e.preventDefault(); g.key(e.code); });
    addEventListener('keyup', (e) => { this.k[e.code] = false; });
    addEventListener('blur', () => { this.stop(); });
    addEventListener('contextmenu', (e) => e.preventDefault());
    cv.addEventListener('mousedown', (e) => { if (touch || !g.on) return; g.sound.start(); if (!document.pointerLockElement) { this.lock(); if (!this.free) return; } if (e.button === 0) this.fire = true; if (e.button === 2) this.aim = true; });
    addEventListener('mouseup', (e) => { if (e.button === 0) this.fire = false; if (e.button === 2) this.aim = false; });
    addEventListener('mousemove', (e) => { if (document.pointerLockElement === cv || (this.free && e.buttons)) g.cam.turn(e.movementX, e.movementY); });
    addEventListener('wheel', (e) => { if (g.on && !g.paused) g.tool(Math.sign(e.deltaY)); }, { passive: true });
    if (touch) this.pads();
  }

  lock() { if (this.touch || !this.g.on) return; const p = this.g.canvas.requestPointerLock?.(); p?.catch?.(() => { this.free = true; }); if (!this.g.canvas.requestPointerLock) this.free = true; }

  pads() {
    const g = this.g, st = document.querySelector('#stick'), dot = st.firstChild;
    let id = null, look = null, x0 = 0;
    const mv = (t) => {
      if (this.wheel) {                                            // in a vehicle: only left and right, measured from where the thumb came down
        const R = st.offsetHeight * .85, d = clamp((t.clientX - x0) / R, -1, 1), a = Math.max(0, Math.abs(d) - .07) / .93;
        this.stick = [Math.sign(d) * a ** 1.4, 0]; dot.style.transform = `translateX(${d * (st.offsetWidth / 2 - dot.offsetWidth / 2 - 5)}px)`; return;
      }
       const r = st.getBoundingClientRect(), x = (t.clientX - r.left - r.width / 2) / (r.width / 2), y = (t.clientY - r.top - r.height / 2) / (r.height / 2), l = Math.max(1, Math.hypot(x, y)); this.stick = [x / l, -y / l]; dot.style.transform = `translate(${x / l * 40}px,${y / l * 40}px)`; };
    st.addEventListener('pointerdown', (e) => { this.setAuto(false); id = e.pointerId; x0 = e.clientX; st.setPointerCapture(id); mv(e); });
    st.addEventListener('pointermove', (e) => { if (e.pointerId === id) mv(e); });
    this.freeStick = () => { id = null; this.stick = [0, 0]; dot.style.transform = ''; };
    for (const n of ['pointerup', 'pointercancel']) st.addEventListener(n, (e) => { if (e.pointerId === id) this.freeStick(); });
    g.canvas.addEventListener('pointerdown', (e) => { look = { id: e.pointerId, x: e.clientX, y: e.clientY }; });
    addEventListener('pointermove', (e) => { if (look && e.pointerId === look.id) { g.cam.turn((e.clientX - look.x) * 2.2, (e.clientY - look.y) * 2.2); look.x = e.clientX; look.y = e.clientY; } });
    for (const n of ['pointerup', 'pointercancel']) addEventListener(n, (e) => { if (look?.id === e.pointerId) look = null; });
    document.querySelectorAll('[data-k]').forEach((b) => {
      const k = b.dataset.k;
      b.addEventListener('pointerdown', (e) => { e.preventDefault(); b.setPointerCapture(e.pointerId); g.sound.start(); this.tb[k] = true; if (k === 'fire') this.drag = { id: e.pointerId, x: e.clientX, y: e.clientY }; const m = { reload: 'KeyR', car: 'KeyF', act: 'KeyE', map: 'KeyM', menu: 'Escape', seed: 'KeyG', auto: 'KeyQ', low: 'KeyC', say: 'KeyT' }[k]; if (k === 'full') g.fullscreen(); if (m) g.key(m); if (k === 'tool') g.tool(1); if (k === 'sprint') { this.run = !this.run; if (this.run) g.player.duck(false); b.classList.toggle('on', this.run); } });
      for (const n of ['pointerup', 'pointercancel', 'pointerleave']) b.addEventListener(n, () => { this.tb[k] = false; if (k === 'fire') this.drag = null; });
      if (k === 'fire') b.addEventListener('pointermove', (e) => { const d = this.drag; if (d?.id === e.pointerId) { g.cam.turn((e.clientX - d.x) * 1.8, (e.clientY - d.y) * 1.8); d.x = e.clientX; d.y = e.clientY; } });   // the thumb on the trigger also aims
    });
  }

  /** Called when the player gets into or out of a vehicle: the controls under the thumbs change. */
  mode(car) { if (!this.touch) return; this.wheel = car; this.tb = {}; this.freeStick(); }

  stop() { this.k = {}; this.tb = {}; this.fire = this.aim = false; this.setAuto(false); }

  /** The player crouches or stands: the buttons follow. */
  lowered(on) { if (on) { this.run = false; document.querySelector('[data-k=sprint]')?.classList.remove('on'); } const b = document.querySelector('[data-k=low]'); if (b) { b.classList.toggle('on', on); b.textContent = on ? 'ลุก' : 'ย่อ'; } }

  /** Running by itself: the player keeps going where the camera looks until told otherwise. */
  setAuto(on) { if (!!this.auto === on) return; this.auto = on; this.breath = true; document.querySelector('[data-k=auto]')?.classList.toggle('on', on); }

  read() {
    if (this.auto) {
      const p = this.g.player;
      if (p.car || p.down > 0 || p.hp <= 0) this.setAuto(false);
      else if (p.stamina < 5) this.breath = false; else if (p.stamina > 60) this.breath = true;          // out of breath: jogs until there is strength for a run again
    }
    const k = this.k, x = (k.KeyD || k.ArrowRight ? 1 : 0) - (k.KeyA || k.ArrowLeft ? 1 : 0) + this.stick[0], z = (k.KeyW || k.ArrowUp ? 1 : 0) - (k.KeyS || k.ArrowDown ? 1 : 0) + this.stick[1];
    const T = this.tb, c = this.touch && this.wheel, tx = c ? (T.right ? 1 : 0) - (T.left ? 1 : 0) : 0, tz = c ? (T.brake ? -1 : T.gas ? 1 : 0) : 0;
    return { x: clamp(x + tx, -1, 1), z: this.auto ? 1 : clamp(z + tz, -1, 1), assist: c, sprint: k.ShiftLeft || k.ShiftRight || (this.auto ? this.breath : this.run), walk: k.AltLeft || k.ControlLeft, jump: k.Space || this.tb.jump, horn: k.KeyH, act: k.KeyE || this.tb.act, fire: this.fire || this.tb.fire, aim: this.aim || this.touch || (this.g.player.tool === 3) };
  }
}

class Cam {
  constructor(g) { this.g = g; this.c = new THREE.PerspectiveCamera(62, 1, .2, 5200); this.yaw = 0; this.pitch = .16; this.d = 4.4; this.shakeV = 0; this.idle = 9; this.pos = new THREE.Vector3(); }

  turn(dx, dy) { const s = .0023 * this.g.set.sens * (this.g.player?.gun?.zoom ? Math.min(1, this.c.fov / 62) : 1); this.yaw = wrap(this.yaw - dx * s); this.pitch = clamp(this.pitch + dy * s, -.75, 1.25); this.idle = 0; }

  dir() { const p = this.pitch - .05; return { x: Math.sin(this.yaw) * Math.cos(p), y: -Math.sin(p), z: Math.cos(this.yaw) * Math.cos(p) }; }

  aim() { const c = this.c, f = new THREE.Vector3(); c.getWorldDirection(f); const h = this.g.phys.ray(c.position.x, c.position.y, c.position.z, f.x, f.y, f.z, 260), t = Math.max(h.t, 6); return c.position.clone().addScaledVector(f, t); }

  update(dt) {
    const g = this.g, p = g.player, car = p.car;
    if (g.pick) { g.pick.cam(this, dt); return; }
    this.idle += dt;
    const tch = g.input.touch;
    if (car && this.idle > (tch ? .6 : 1.1) && Math.abs(car.v) > 2) { this.yaw = wrap(this.yaw + wrap(car.yaw + (car.v < -1 ? Math.PI : 0) - this.yaw) * (1 - Math.exp(-(tch ? 4.2 : 2.6) * dt))); this.pitch = damp(this.pitch, .2, 2, dt); }
    const far = car ? (FLEET[car.kind]?.cam ?? 7) * (this.c.aspect < .8 ? 1.45 : 1) : p.aiming ? 2.6 : p.tool === 3 ? 3.1 : 4.3, up = car ? (FLEET[car.kind]?.eye ?? 1.6) : p.swimming ? 1.2 : p.sit?.lie ? .8 : p.low ? 1.02 : 1.55;
    const sx = car || p.tool < 2 ? 0 : this.c.aspect < .8 ? .32 : .55, ty = damp(this.ty ?? p.y + up, (car ? car.y : p.y) + up, 14, dt), tx = (car ?? p).x - Math.cos(this.yaw) * sx, tz = (car ?? p).z + Math.sin(this.yaw) * sx;
    this.ty = Math.abs(ty - p.y) > 6 ? p.y + up : ty;
    const cp = Math.cos(this.pitch), dx = -Math.sin(this.yaw) * cp, dy = Math.sin(this.pitch), dz = -Math.cos(this.yaw) * cp;
    const h = g.phys.ray(tx, this.ty, tz, dx, dy, dz, far + .4), want = clamp(h.t - .35, .6, far);
    this.d = want < this.d ? want : damp(this.d, want, 7, dt);
    this.shakeV *= Math.exp(-5 * dt);
    const s = this.shakeV, r = () => (Math.random() - .5) * s;
    this.c.position.set(tx + dx * this.d + r(), Math.max(this.ty + dy * this.d + r(), M.landY(tx + dx * this.d, tz + dz * this.d) + .3, .35), tz + dz * this.d + r());
    this.c.lookAt(tx, this.ty, tz);
    const fov = (p.aiming && g.I?.aim && !tch ? (p.gun.zoom ? 20 : 47) : p.aiming && p.gun.zoom ? 44 : 62) + (car ? clamp(Math.abs(car.v) - 8, 0, 26) * .45 : 0);
    if (Math.abs(fov - this.c.fov) > .05) { this.c.fov = damp(this.c.fov, fov, car ? 4 : 10, dt); this.c.updateProjectionMatrix(); }
    this.c.updateMatrixWorld();
  }
}

let M;
class Game {
  constructor() {
    this.canvas = document.getElementById('view');
    const q = new URLSearchParams(location.search).get('q') ?? guess();
    this.set = { q, ...LEVEL[q], sens: 1, snd: true, fps: false, blood: true, drv: 'wheel', hold: true, ...store.get(SETKEY) };
    if (!LEVEL[this.set.q]) this.set.q = 'mid';
    this.coarse = matchMedia('(pointer: coarse)').matches; this.kept = {};
    // the full ultra level is made for a graphics card: phones and tablets that had it get their own, unless it is picked again in the menu
    if (this.set.q === 'ultra' && !this.set.own && this.coarse) Object.assign(this.set, { q: 'mob', ...LEVEL.mob });
    // phones that were given a level by an older, more generous guess: guess again, but never higher
    if (this.coarse && store.get(SETKEY) && !this.set.own && this.set.v !== 2 && this.set.q === 'mid' && guess() === 'low') Object.assign(this.set, { q: 'low', ...LEVEL.low });
    this.set.v = 2;
    const heavy = store.get(HEAVY);      // 2: the graphics card was lost, which also happens to a computer
    if (heavy) { store.set(HEAVY, 0); if ((this.coarse || heavy === 2) && this.set.q !== 'low' && this.set.q !== 'mid') { const n = this.coarse ? (this.set.q === 'mob' ? 'mid' : 'mob') : this.set.q === 'ultra' ? 'high' : 'mid'; Object.assign(this.set, { q: n, own: false, ...LEVEL[n] }); this.news = `ครั้งก่อนเครื่องรับภาพระดับนั้นไม่ไหว จึงใช้ระดับ${NAMES[n]}แทน`; } }
    addEventListener('pagehide', () => { if (!this.dark) store.set(HEAVY, 0); });      // left on purpose; a browser that ran out of memory does not get here
    if (this.set.rt === undefined) Object.assign(this.set, LEVEL[this.set.q]);
    this.set.cap ??= this.coarse ? 30 : 0;                      // phones: an even 30 pictures a second instead of 60 that are not reached; it also keeps them cool
    this.pace = new Pace((k) => { this.world.thrift = this.pace.work; if (k === 'px') { this.scale = this.pace.px; this.size(); } if (k === 'few') this.extras(); if (this.coarse) store.set(PACE, { q: this.set.q, ...this.pace.i }); }, () => this.lighter());
    this.vehicles = []; this.shots = []; this.timers = []; this.time = 0; this.hour = 8.5; this.day = 1; this.heat = 0; this.on = false; this.paused = false;
  }

  size() {
    const phone = matchMedia('(pointer: coarse)').matches, q = { low: phone ? 1 : .75, mid: phone ? 1.25 : 1, mob: 1.5, high: 1.5, ultra: 2 }[this.set.q], R = this.R, w = innerWidth, h = innerHeight;
    const post = this.set.rt !== 'off' || this.set.up !== 'off', k = this.scale ?? 1;
    R.setPixelRatio(Math.min(devicePixelRatio, q) * (post ? 1 : k));
    R.setSize(w, h, false);
    if (post) { const P = this.post ??= new Post(R); P.rt = this.set.rt; P.up = this.set.up === 'off' ? 'native' : this.set.up; P.size(this.canvas.width, this.canvas.height, k); } else { this.post?.dispose(); this.post = null; }
    this.cam.c.aspect = w / h; this.cam.c.updateProjectionMatrix();
  }

  /** Phones and tablets: too slow with everything tried, so one level down. A level that the player picks again after that is left alone. */
  lighter() {
    const s = this.set, q = s.q, post = s.rt !== 'off' || s.up !== 'off', n = q === 'ultra' || q === 'high' || (q === 'mob' && post) ? 'mob' : q === 'mob' || (q === 'mid' && post) ? 'mid' : q === 'mid' ? 'low' : null;
    if (!n || !this.coarse || this.kept[q] || this.loadingDense || this.loadingUltra) return;
    this.kept[q] = true;
    Object.assign(s, { q: n, own: false, ...LEVEL[n] });
    this.apply();
    this.ui.toast(n === q ? 'ภาพช้าเกินไป จึงปิด ray tracing และอัปสเกล' : `เครื่องช้าเกินไปสำหรับระดับ${NAMES[q]} จึงปรับเป็น${NAMES[n]}`);
  }

  /** The system took the graphics card away (too little memory, a driver that started anew): everything on it is gone. Save and start again one level lower. */
  lost() {
    if (this.dark) return;
    this.dark = true;
    const shown = !document.hidden;
    try { if (this.on) this.save(); } catch (e) { console.warn(e); }
    const go = () => { if (shown) store.set(HEAVY, 2); if (this.net) this.online.constructor.reload(true); else location.reload(); };
    if (shown) { this.ui.toast('หน่วยความจำภาพเต็ม กำลังเปิดเกมใหม่'); setTimeout(go, 1500); } else document.addEventListener('visibilitychange', () => { if (!document.hidden) go(); });
  }

  /** Give the memory of the full ultra level back. */
  async drop() {
    if (this.dropping) return;
    this.dropping = true;
    try { for (const k of await dropUltra(mobileSet(MEM))) this.world.forget(k + 'h'); this.denseOf = null; } catch (e) { console.warn(e); return; } finally { this.dropping = false; }
    this.apply();
  }

  apply() {
    store.set(SETKEY, this.set);
    const q = this.set.q, sh = this.world.sun.shadow, n = { low: 1024, mid: 2048, mob: 2048, high: 3072, ultra: 4096 }[q] * (!this.coarse ? 1 : { mid: .75, high: .67, ultra: .5 }[q] ?? 1);
    if (this.coarse && q !== 'ultra' && A.ultra) this.drop(); else if (q === 'ultra' && !A.ultra) this.ultra(); else if (q !== 'low' && !(this.coarse && q === 'mid')) this.dense(q);
    this.world.reachK = { low: 1, mid: 1.15, mob: 1.35 }[q] ?? 1;
    this.world.setLean(this.coarse && q !== 'high' && q !== 'ultra', this.coarse && q !== 'ultra');
    const lush = this.world.lush = q === 'ultra' && !!A.ultra;
    this.world.hi = lush ? 38 : q === 'high' && this.denseOf === 'high' ? 24 : q === 'mob' && this.denseOf ? 20 : q === 'mid' && this.denseOf ? 12 : 0;      // metres
    this.world.xr = lush && !this.coarse ? 14 : q === 'high' && this.world.hi && !this.coarse ? 8 : 0;
    if (this.world.xr) this.world.fine.mode(lush); else this.world.fine.clear();
    U.uPom.value = lush && A.ultra !== 'phone' ? 1 : 0; U.uAge.value = q === 'low' ? 0 : 1;
    this.world.detail = { low: .62, mid: 1, mob: 1, high: 1.45, ultra: 1.8 }[q];
    this.world.far.size(...({ low: [300, 1024], mid: this.coarse ? [340, 1024] : [420, 2048], mob: [380, 1024] }[q] ?? [480, 2048]));
    this.world.setShadow({ low: 42, mid: this.coarse ? 52 : 70, mob: 60, high: 95, ultra: 95 }[q]);
    if (sh.mapSize.x !== n) { sh.mapSize.set(n, n); sh.map?.dispose(); sh.map = null; }
    this.sound.mute(!this.set.snd);
    this.pace.cap = +this.set.cap || 0; this.pace.reset();
    if (!this.recalled) { this.recalled = true; const o = this.coarse && store.get(PACE); if (o?.q === q) this.pace.recall(o); }
    this.extras(); this.pace.heavy = this.coarse && !this.kept[q] && q !== 'low' && (q === 'ultra' || q === 'high' || this.set.rt !== 'off' || this.set.up !== 'off'); this.scale = this.pace.px; this.world.thrift = this.pace.work;
    this.size();
  }

  /** Crowds and shadows of the level; a phone that is still too slow goes without a part of them. */
  extras() {
    const q = this.set.q, few = this.pace.few, sun = this.world.sun;
    this.crowd.maxCars = { low: 12, mid: this.coarse ? 16 : 24, mob: 16, high: 32, ultra: 36 }[q] - (few ? 5 : 0);
    this.crowd.maxPeds = { low: 18, mid: this.coarse ? 24 : 42, mob: 24, high: 60, ultra: 70 }[q] - (few ? 7 : 0);
    sun.shadow.intensity = few ? 0 : 1;                            // the light itself stays as it is: no shader is built anew
    this.flat = !!few;
  }

  /** Fetch the ultra set once; the game goes on meanwhile. */
  async ultra() {
    if (this.loadingUltra) return;
    this.loadingUltra = true;
    if (this.coarse) store.set(HEAVY, 1);
    try { await loadUltra((f) => this.ui.note(`กำลังโหลดชุดภาพอัลตรา ${Math.round(f * 100)}%`), this.coarse ? mobileSet(MEM) : null); this.apply(); this.ui.note(''); this.ui.toast('ชุดภาพอัลตราพร้อมแล้ว'); } catch (e) { console.warn(e); this.ui.note(''); this.ui.toast('โหลดชุดภาพอัลตราไม่สำเร็จ ใช้ระดับสูงแทน'); if (this.set.q === 'ultra') this.set.q = this.coarse ? 'mob' : 'high'; Object.assign(this.set, LEVEL[this.set.q]); this.apply(); }
    this.loadingUltra = false; setTimeout(() => store.set(HEAVY, 0), 15000);
  }

  /** Mid and high draw the dense models near the camera too: the small sets on mid, everything on high. Loaded in the background. */
  async dense(q) {
    if (this.dropping) return;
    if (A.ultra) { this.denseOf = 'high'; return; }
    if (this.denseOf === 'high' || this.denseOf === q || this.loadingDense) return;
    this.loadingDense = true;
    try {
      if (q === 'mob') {
        const L = mobileSet(MEM); let n = 0;
        store.set(HEAVY, 1);
        await loadDense(L, () => this.ui.note(`กำลังโหลดชุดอัลตรามือถือ ${Math.round(++n / L.length * 50)}%`));
        if (MEM >= 6) await sharper();
        this.ui.note(''); setTimeout(() => store.set(HEAVY, 0), 15000);
      } else await loadDense(q === 'high' ? ALL : SMALL);
      this.denseOf = q;
    } catch (e) { if (q === 'mob') { store.set(HEAVY, 0); this.ui.note(''); } console.warn(e); this.denseOf = null; this.loadingDense = false; return; }
    this.loadingDense = false;
    this.apply();
  }

  /** Build the shaders of everything before the game starts, also those with the head lamps of a car at night. */
  warm() {
    const w = this.world, R = this.R, old = R.getRenderTarget(), v = this.lampL.visible, L = [[w.bare], [w.mat], [w.glassMat], [w.clearMat], [w.skinMat]].map(([m]) => { const q = new THREE.InstancedMesh(A.models.rider.geo[0], m, 1); q.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(3), 3); q.receiveShadow = true; this.scene.add(q); return q; });
    if (this.post) R.setRenderTarget(this.post.t.scene);
    for (const on of [true, false]) { this.lampL.visible = on; R.compile(this.scene, this.cam.c); }
    this.lampL.visible = v; R.setRenderTarget(old);
    for (const q of L) { this.scene.remove(q); q.dispose(); }
  }

  keep(k, v) { this.set[k] = v; store.set(SETKEY, this.set); }

  fullscreen(on) { const d = document, e = d.documentElement, full = d.fullscreenElement ?? d.webkitFullscreenElement; if (full && !on) { (d.exitFullscreen ?? d.webkitExitFullscreen)?.call(d); return; } const f = full ? null : (e.requestFullscreen ?? e.webkitRequestFullscreen)?.call(e); Promise.resolve(f).catch(() => {}).then(() => this.landscape()); }

  /** Phones and tablets are held sideways. Android turns the picture by itself; iPhone and iPad do not allow it, there a hint asks for it. */
  landscape() { if (!this.input.touch || this.set.upright) return; try { screen.orientation?.lock?.('landscape')?.catch?.(() => {}); } catch { /* not allowed here */ } }

  /** Held upright although the game wants to be sideways: wait. */
  get upright() { return this.on && this.input.touch && !this.set.upright && innerHeight > innerWidth; }

  /** net = a room with friends: another saved game, the clock of the room, an own farm, and a random place to wake up. */
  begin(cont, net) {
    this.on = true; this.net = !!net; this.gone = 0; this.stats?.count(); this.stats?.live.play();
    if (net) { this.online.settle(); this.tell(this.online.clock); }
    if (this.news) { this.ui.toast(this.news); this.news = null; }
    this.sound.start();
    if (this.input.touch) this.fullscreen(true);
    const S = cont || net ? store.get(this.slot) ?? store.get(this.slot + '.bak') : null;
    if (S) this.restore(S);
    if (S?.version !== 2) { const h = this.jobs.home, p = this.player; p.x = h.x + 4.6; p.z = h.z + 2.4; p.y = M.LAND + .1; p.yaw = this.cam.yaw = -2.2; this.cam.pitch = .2; }
    if (net) this.land(!S);
    this.homeCar();
    this.input.lock();
    if (!S && !net) this.after(.8, () => this.farm.meet('kaew'));
  }

  get slot() { return this.net ? KEY + '-net' : KEY; }

  /** The time as the room says it; gone = hours since the last look, also those while a menu was open. */
  tell(c) { this.gone = this.seenH === undefined ? 0 : clamp(c.all - this.seenH, 0, 48); this.seenH = c.all; this.day = c.day; this.hour = c.hour; }

  land(fresh) {
    const p = this.player, s = this.online.spot(), c = new this.Vehicle('motorbike', s.x + Math.sin(s.yaw) * 2.4, s.z + Math.cos(s.yaw) * 2.4, s.yaw, [1, 1, 1]);
    Object.assign(p, { x: s.x, z: s.z, y: M.landY(s.x, s.z) + .1, yaw: s.yaw, down: 0, speed: 0 }); p.hp = Math.max(p.hp, 60); this.cam.yaw = s.yaw; this.cam.pitch = .2; this.heat = 0;
    c.keep = true; this.vehicles.push(c);
    this.farm.today();
    this.ui.big(M.place(s.x, s.z), `คุณมาโผล่ที่นี่ ไร่ของคุณคือไร่ ${this.online.seat + 1} ในทุ่งนาทางเหนือ`);
    this.after(4, () => this.ui.toast(fresh ? 'มอเตอร์ไซค์ข้างตัวเป็นของคุณ ขับตามลูกศรไปหายายแก้วที่ไร่' : 'มอเตอร์ไซค์ข้างตัวเป็นของคุณ'));
  }

  homeCar() { this.farm.spawn('huakob'); this.farm.spawn('motorbike'); }

  after(t, f) { this.timers.push([this.time + t, f]); }

  key(c) {
    if (!this.on) return;
    if (c === 'KeyP' && this.net) return;                         // talks, see online.js
    if (c === 'Escape' || c === 'KeyP') { if (this.ui.isOpen) this.ui.close(); else this.ui.menu(); return; }
    if (c === 'KeyT' && !this.ui.isOpen) { this.online.toggleSay(); return; }
    if (c.startsWith('Digit') && !this.online.elSay.classList.contains('hide')) { this.online.say((+c.slice(5) + 9) % 10); return; }
    if (c === 'KeyN' && !this.ui.isOpen) { this.nav.next(); return; }
    if (c === 'KeyM') { if (this.ui.panelMap) this.ui.close(); else if (!this.ui.isOpen) this.ui.bigMap(); return; }
    if (this.paused) return;
    const p = this.player;
    if (c === 'KeyF' && p.sit) { this.eat.rise(); return; }
    if (c === 'KeyF' && p.down <= 0) { if (p.car) p.leave(); else { const v = this.nearCar(); if (v) p.enter(v); } }
    if (c === 'KeyE') { const a = this.jobs.action(); if (a && !a.hold) a.run(); if (a?.hold || this.ui.talking || this.ui.isOpen) this.input.setAuto(false); }
    if (c === 'KeyQ' && !p.sit && !p.car && p.down <= 0) this.input.setAuto(!this.input.auto);
    if (c === 'KeyC' && !p.sit) p.duck(!p.low);
    if ((c === 'ShiftLeft' || c === 'ShiftRight') && p.low) p.duck(false);
    if (c === 'KeyG' && !p.car) this.farm.seedPanel();
    if (c === 'KeyX') this.jobs.stop('เลิกงานแล้ว');
    const n = +c.slice(5);
    if (c.startsWith('Digit') && n >= 1 && p.has(n - 1)) p.tool = n - 1;
    if (c === 'KeyR' && p.gun && !p.car) reload(this, p, p.gunId);
    if (c === 'KeyB' && !p.car && p.down <= 0) this.ui.bag();
  }

  tool(d) { const p = this.player, n = 4 + Object.keys(GUNS).length; do p.tool = (p.tool + d + n) % n; while (!p.has(p.tool)); p.reloadT = 0; }

  nearCar() { const p = this.player; if (p.car) return null; let b = null, q = 1e9; for (const c of this.vehicles) { const dx = p.x - c.x, dz = p.z - c.z, d = Math.hypot(dx, dz) - c.L / 2; if (d < 2.4 && d < q && !c.dead && !c.sunk && Math.abs(c.y - p.y) < 3) { q = d; b = c; } } return b; }

  onEnter(c) { if (c.kind === 'boat') this.ui.toast('เรือหางยาว: ล่องรอบเกาะเมืองได้เลย'); }

  onLeave() { /* jobs time out by themselves */ }

  /** The player killed somebody: what was in the pockets, different every time. */
  reward(q) {
    const [a, b] = q.kind === 'officer' ? [60, 300] : this.gang.thugs.includes(q) ? [80, 400] : [20, 250], n = Math.round(a + (b - a) * Math.random() ** 1.6);
    this.player.money += n; this.sound.coin(); this.ui.pop(`+฿${n}`); this.ui.toast(`ได้เงินจากคนตาย ฿${n}`);
    return n;
  }

  shake(k, at) { const d = Math.hypot(at.x - this.player.x, at.z - this.player.z); this.cam.shakeV = Math.min(1.1, this.cam.shakeV + k / (1 + d / 14)); }

  hurt(n) { this.player.hurt(n); }

  crime(k, x, z) {
    const w = this.crowd.peds.some((p) => p.state !== 'lie' && !p.dead && Math.hypot(p.x - x, p.z - z) < 60) || this.police.cars.some((c) => Math.hypot(c.x - x, c.z - z) < 90);
    this.heat = Math.min(5.4, this.heat + k * (w ? 1 : .25));                       // nobody saw it: hardly anybody calls
    this.police.report(w ? this.player : { x, z });
  }

  /** A blow landed on something solid. */
  touchWall(x, y, z) { return !!this.phys.walls({ x, z }, .5, y - .3, y + .3); }

  onDestroyed(n, D, by, x, y, z) {
    this.sound.crumble({ x, z }, n);
    this.fx.dust(x, y, z, Math.min(5, 1 + n * .3), Math.min(16, 4 + n));
    if (by !== 'player') return;
    const j = this.jobs.job;
    for (const d of D) if (!(j?.k === 'demo' && j.o === d.o)) { this.crime((d.o.lm ? .07 : .028) * n, x, z); if (d.o.lm && !this.warned) { this.warned = true; this.ui.toast('ทำลายโบราณสถาน: ตำรวจให้ความสำคัญเป็นพิเศษ'); } }
    this.crowd.panic(x, z, 32);
  }

  debrisLanded(p, big, v) {
    if (big > .7) this.sound.hit(p, clamp(big / 4, .1, .6), 'wall');
    if (Math.hypot(p.x - this.player.x, p.z - this.player.z) < big * .8 + .3 && Math.abs(p.y - this.player.y) < 2 && !this.player.car && v.y < -3) { this.player.fall(0, 0, big * 9); }
    for (const q of this.crowd.peds) if (Math.hypot(p.x - q.x, p.z - q.z) < big * .8 + .3) this.crowd.knock(q, 0, 0);
  }

  shoot(k, x, y, z, vx, vy, vz) { this.shots.push({ k, x, y, z, vx, vy, vz, t: 0, r: 0 }); }

  explode(x, y, z, k = 1, by = 'player') {
    this.fx.boom(x, y, z, k); this.sound.boom({ x, z }); this.shake(.9 * k, { x, z });
    this.destroy.hit(x, y, z, 4.6 * k, 2.6 * k, null, by);
    for (const o of [...this.world.postsNear(x, z, 4.2 * k)]) { const d = Math.hypot(o.x - x, o.z - z) || 1; this.destroy.topple(o, (o.x - x) / d * 6, (o.z - z) / d * 6); }
    for (const p of this.crowd.peds) { const d = Math.hypot(p.x - x, p.z - z) || 1; if (d < 6.5 * k && !p.dead) { p.state = 'x'; this.crowd.knock(p, (p.x - x) / d * 7, (p.z - z) / d * 7, 150 * (1.15 - d / (6.5 * k)), by === 'player'); if (by === 'player') this.crime(.5, x, z); } }
    if (by === 'player') for (const m of [...this.police.men]) { const d = Math.hypot(m.x - x, m.z - z); if (d < 6.5 * k) this.police.hurt(m, 150 * (1.15 - d / (6.5 * k))); }
    this.gang.strike(x, z, 6.5 * k, 220, undefined, by === 'player');
    for (const c of this.vehicles) { const d = Math.hypot(c.x - x, c.z - z) || 1; if (d < 7 * k) { const f = (1 - d / (7 * k)); if (c.cop && by === 'player') c.out = true; c.damage(this, 90 * f * k, c.x, c.z); c.v += f * 5 * (Math.sin(c.yaw) * (c.x - x) + Math.cos(c.yaw) * (c.z - z)) / d; c.slip += f * 6 * (Math.cos(c.yaw) * (c.x - x) - Math.sin(c.yaw) * (c.z - z)) / d; c.idle = 0; if (!c.boat) c.vy = 3 * f; } }
    const p = this.player, d = Math.hypot(p.x - x, p.y + 1 - y, p.z - z) || 1;
    if (d < 6 * k && !p.car) p.fall((p.x - x) / d * 7, (p.z - z) / d * 7, 65 * (1 - d / (6 * k)));
    if (by === 'player') this.crime(.35, x, z);
    this.crowd.panic(x, z, 70, by === 'player');
  }

  updateShots(dt) {
    for (const s of this.shots) {
      s.t += dt; s.r += dt * 9;
      const l = Math.hypot(s.vx, s.vy, s.vz) * dt, h = this.phys.ray(s.x, s.y, s.z, s.vx * dt / l, s.vy * dt / l, s.vz * dt / l, l + .1);
      let hit = h.t < l;
      if (s.k === 'rocket') for (const c of this.vehicles) if (c !== this.player.car && Math.hypot(c.x - s.x, c.z - s.z) < c.L * .42 && Math.abs(s.y - c.y - .8) < 1.2 && s.t > .05) hit = true;
      if (s.k === 'bomb') {
        if (hit) { const g = s.y - M.LAND < .5 || !h.o; s.x += s.vx * dt * .5 * (g ? 1 : -1); s.z += s.vz * dt * .5 * (g ? 1 : -1); s.vx *= g ? .5 : -.25; s.vz *= g ? .5 : -.25; s.vy = Math.abs(s.vy) * .28; hit = false; } else { s.x += s.vx * dt; s.y += s.vy * dt; s.z += s.vz * dt; }
        s.vy -= 13 * dt;
        const f = M.landY(s.x, s.z) + .1; if (s.y < f) { s.y = f; s.vy = Math.abs(s.vy) * .25; s.vx *= .6; s.vz *= .6; }
        if (Math.random() < dt * 30) this.fx.sparks(s.x, s.y + .3, s.z, 1);
        if (s.t > 2.6) { s.end = true; this.explode(s.x, s.y + .5, s.z, 1); }
      } else {
        const k = Math.min(1, h.t / l); s.x += s.vx * dt * k; s.y += s.vy * dt * k; s.z += s.vz * dt * k;
        this.fx.add(s.x, s.y, s.z, 0, .3, 0, .35, 1.2, 1.1, .75, .73, .7, .5);
        if (hit || s.t > 6) { s.end = true; this.explode(s.x, Math.max(s.y, .3), s.z, 1.12); }
      }
    }
    this.shots = this.shots.filter((s) => !s.end);
  }

  busted() { this.lose('ถูกจับแล้ว', M.lm.police, [.05, .05, .08, .1, .12, .15][this.police.stars]); }

  lose(t, at, cut) {
    if (this.losing) return;
    this.losing = true;
    this.sound.bad();
    this.ui.big(t, at === M.lm.police ? `เสียค่าปรับ ${Math.round(cut * 100)}% ของเงินที่มี` : 'ฟื้นที่บ้าน เสียค่ารักษา 10%');
    this.input.setAuto(false);
    this.ui.fade(() => { const p = this.player; if (p.car) { p.car.driver = null; p.car.keep = false; p.car = null; this.input.mode(false); } this.jobs.stop(); p.money = Math.floor(p.money * (1 - cut)); p.hp = 100; p.food = Math.max(p.food, 40); p.energy = Math.max(p.energy, 40); p.down = 0; p.speed = 0; p.vy = 0; this.heat = 0; this.police.clear(); if (at === M.lm.police) { p.x = at.x; p.z = at.z - 16; } else { p.x = this.jobs.home.x; p.z = this.jobs.home.z; } p.y = M.LAND + .3; p.play('Idle'); this.gang.clear(); this.losing = false; this.save(); });
  }

  goHome() { this.input.setAuto(false); const p = this.player, h = this.jobs.home; if (p.car) p.leave(); p.down = 0; p.x = h.x; p.z = h.z; p.y = M.LAND + .1; p.speed = 0; }

  save() {
    const p = this.player, r = (v) => Math.round(v * 10) / 10;
    return store.set(this.slot, { version: 2, coins: this.coins.save(), farm: this.farm.save(), gang: this.gang.save(), day: this.day, hour: r(this.hour), heat: r(this.heat), player: { x: r(p.x), y: r(p.y), z: r(p.z), yaw: r(p.yaw), hp: r(p.hp), food: r(p.food), energy: r(p.energy), money: Math.round(p.money), tool: p.tool, ammo: p.ammo, guns: p.guns, licence: p.licence, armor: Math.round(p.armor) }, seen: [...this.jobs.seen], stats: this.jobs.stats, total: this.destroy.total, damage: this.net ? undefined : this.destroy.save() });
  }

  restore(S) {
    const { x, y, z, ...o } = S.player, p = this.player;
    o.ammo = { ...p.ammo, ...o.ammo }; o.guns = { ...p.guns, ...o.guns };        // saves from before the guns
    Object.assign(p, o, { x, z, y: Math.max(y, M.landY(x, z)) });
    if (!this.net) { this.day = S.day; this.hour = S.hour; } this.heat = Math.min(1, S.heat);
    this.jobs.seen = new Set(S.seen); this.jobs.stats = S.stats; this.destroy.total = S.total;
    if (!this.net) this.coins.load(S.coins);
    if (S.version === 2) { this.farm.load(S.farm); this.gang.load(S.gang); if (S.damage) this.destroy.load(S.damage); }      // version 1 had another map: keep money and progress only
    this.cam.yaw = p.yaw;
  }

  step(dt) {
    this.time += dt;
    if (this.net) this.tell(this.online.clock); else this.hour += dt / 60;       // one game day = 24 minutes
    if (this.hour >= 24) { this.hour -= 24; this.day++; }
    for (const t of this.timers) if (t[0] <= this.time) { t[2] = true; t[1](); }
    this.timers = this.timers.filter((t) => !t[2]);
    const I = this.I = this.input.read(), p = this.player;
    if (I.fire && !p.car) p.attack(I);
    p.update(dt, I);
    this.crowd.update(dt);
    this.police.update(dt);
    for (const c of [...this.vehicles]) {
      if (c.ai && !c.cop) this.crowd.drive(c, dt); else if (!c.driver && !c.cop) { if (c.idle < 1) c.drive(dt, 0, 0, true); }
      if (c.driver || c.idle < 1 || c.boat || c.dead) c.move(dt, this);
      if (c.hp < 30 && !c.dead && Math.random() < dt * 12) this.fx.add(c.x + Math.sin(c.yaw) * c.L * .38, c.y + 1, c.z + Math.cos(c.yaw) * c.L * .38, 0, 1.4, 0, .5, 1, 1.6, .2, .2, .2, .4);
      if (c.dead > 0) { c.dead -= dt; if (Math.random() < dt * 40) this.fx.add(c.x, c.y + .9, c.z, (Math.random() - .5), 2.5, (Math.random() - .5), .7, 1, .6, 4, 1.4, .3, .7); if (c.dead <= 0) { c.dead = -1; if (p.car === c) p.leave(); if (c.driver) { const q = c.driver; c.driver = null; q.x = c.x + 2; q.z = c.z; q.y = c.y; q.state = 'x'; if (q.kind !== 'officer') { this.crowd.peds.push(q); this.crowd.scare(q, c.x, c.z); } else if (c.out) this.police.thrown(c, q); } c.ai = null; this.explode(c.x, c.y + .8, c.z, .8, 'npc'); } }
      if (c.dead === -1) { c.wreck = (c.wreck ?? 0) + dt; if (c.wreck > 40 && Math.hypot(c.x - p.x, c.z - p.z) > 40) this.vehicles.splice(this.vehicles.indexOf(c), 1); }
    }
    this.jobs.update(dt);
    this.weather.update(dt);
    this.doors.update(dt);
    this.farm.update(dt);
    this.hens.update(dt);
    this.gang.update(dt);
    if (I.act && !p.car && p.busy <= 0) { const a = this.jobs.action(); if (a?.hold) a.run(); }
    this.updateShots(dt);
    this.blood.update(dt);
    this.coins.update(dt); this.eat.update(dt);
    this.destroy.update(dt, this.vehicles.filter((c) => Math.abs(c.v) > 1 && Math.hypot(c.x - p.x, c.z - p.z) < 60).slice(0, 8));
    if (this.way && Math.hypot(this.way.x - p.x, this.way.z - p.z) < 14) { this.way = null; this.ui.toast('ถึงหมุดแล้ว'); }
    if (p.hp <= 0) this.lose('สลบไปแล้ว', null, .1);
    if ((this.saveT = (this.saveT ?? 45) - dt) < 0) { this.saveT = 45; if (!p.car && !this.police.stars) this.save(); }
    this.sound.ear = p;
    const cop = this.police.stars ? Math.max(0, ...this.police.cars.map((c) => this.sound.dist(c))) : 0;
    this.sound.update(p.car, cop, this.time, this.weather.rain, this, dt);
  }

  render(dt, real = dt) {
    this.online.update(real);
    U.uTime.value = this.time;
    this.cam.update(dt);
    const w = this.world, c = this.cam.c, cx = c.position.x, cz = c.position.z, D = w.detail, p = this.player;
    // indoors: the eye gets used to the dark, the ceiling lamps are on
    const cc = c.position, hall = !p.car && this.phys.indoors(p.x, p.y + 1, p.z);
    U.uIn.value = clamp(U.uIn.value + ((this.hall = !!hall && !!this.phys.indoors(cc.x, cc.y, cc.z)) ? 1 : -1) * dt * 2.5, 0, 1);
    this.R.toneMappingExposure = 1.05 * (1 + .55 * U.uIn.value);
    this.weather.draw(c);
    w.time(this.hour, p);
    w.begin(c); w.blood = this.set.blood;
    for (const d of this.phys.damaged.values()) if (A.models[d.o.m].slots && Math.hypot(d.o.x - cx, d.o.z - cz) - A.models[d.o.m].reach < 24 * D) w.slots(d.o, c.position, D, d.props);
    for (const d of this.phys.damaged.values()) if (A.models[d.o.m].doors && d.left) { const q = Math.hypot(d.o.x - cx, d.o.z - cz) - A.models[d.o.m].reach; if (q < 95 * D) this.doors.draw(d.o, Math.max(0, q), D); }
    this.destroy.draw(w, c.position, D);
    for (const v of this.vehicles) { v.draw(w, cx, cz, D); if (v.driver && v.driver !== p) { v.seat(v.driver); v.driver.tick(dt); if (Math.hypot(v.x - cx, v.z - cz) < 80) v.driver.draw(w, cx, cz, D); } }
    for (const q of this.crowd.peds) { q.draw(w, cx, cz, D); q.gear?.(w); }
    for (const q of this.police.men) { q.draw(w, cx, cz, D); q.gear?.(w); }
    this.online.draw(w, cx, cz, D);
    this.farm.draw(w, cx, cz);
    this.hens.draw(w, cx, cz);
    this.gang.draw(w, cx, cz);
    const r = this.jobs.job?.p; if (r?.state === 'ride') r.draw(w, cx, cz, D);
    if (this.cam.d > .9) p.draw(w, cx, cz, D);
    p.tools(w);
    this.coins.draw(w); this.eat.draw(w);
    for (const s of this.shots) w.batch(s.k, 0).push(s.k === 'rocket' ? (() => { const l = Math.hypot(s.vx, s.vz) || 1, yaw = Math.atan2(s.vx, s.vz), pt = -Math.atan2(s.vy, l), m = mat(s.x, s.y, s.z, yaw), a = Math.cos(pt), b = Math.sin(pt); return [m[0], 0, m[2], 0, m[8] * b, a, m[10] * b, 0, m[8] * a, -b, m[10] * a, 0, s.x, s.y, s.z, 1]; })() : mat(s.x, s.y, s.z, s.r));
    this.marker(dt);
    if (this.on) this.nav.update(dt);
    w.finish();
    this.fx.update(dt, lerp(1, .12, U.uNight.value), this.canvas.height / (2 * Math.tan(c.fov * Math.PI / 360)));
    if (!this.post) { const m = this.R.shadowMap, half = this.set.q !== 'high' && this.set.q !== 'ultra'; m.autoUpdate = !half; m.needsUpdate = half && !this.flat && (this.odd = !this.odd); }      // light levels: shadows are drawn anew in every second picture
    if (this.post) this.post.render(this.scene, c, w.light); else this.R.render(this.scene, c);
    this.ui.update(dt);
  }

  marker() {
    const k0 = this.nav.to?.k, m = k0 === 'order' ? this.farm.errand : k0 === 'farm' ? this.farm.mark : k0 === 'hen' ? this.hens.mark : this.jobs.mark ?? this.farm.mark ?? this.farm.errand ?? null, g = this.ringM, h = this.jobs.home;
    g.visible = !!m;
    if (m) { const c = this.cam.c.position, k = Math.min(1, Math.max(0, (Math.hypot(c.x - m.x, c.z - m.z) - m.r) / 8)); g.position.set(m.x, M.LAND + .05, m.z); g.scale.set(m.r, .7 + (m.big ? 39 : 6.3) * k, m.r); g.material.opacity = .5 + .14 * Math.sin(this.time * 3); }   // low when the camera is close, so it never covers the view
    const k = this.gang.mark; this.gangM.visible = !!k; if (k) { this.gangM.position.set(k.x, Math.max(M.LAND, this.phys.floor(k.x, k.z, M.LAND + .3, .5)) + .05, k.z); this.gangM.scale.set(k.r, k.r > 4 ? 14 : 2.4, k.r); }
    this.homeM.position.set(h.x, M.LAND + .1, h.z);
    this.homeM.material.opacity = .25 + .1 * Math.sin(this.time * 2);
    const night = U.uNight.value;                                   // the nearest street lamps really light the street
    if ((this.lampT = (this.lampT ?? 0) - 1) < 0) {
      this.lampT = 12;
      const p = this.player, L = night > .3 ? [...this.world.postsNear(p.x, p.z, 45)].filter((o) => o.m === 'lamp').sort((a, b) => Math.hypot(a.x - p.x, a.z - p.z) - Math.hypot(b.x - p.x, b.z - p.z)) : [];
      if (U.uIn.value > 0) this.lampT = 0;
      this.street.forEach((q, i) => { const o = L[i]; q.intensity = o ? 45 * night : 0; if (o) q.position.set(o.x + Math.sin(o.yaw) * 1.5, M.LAND + 6, o.z + Math.cos(o.yaw) * 1.5); });
      if (U.uIn.value > 0 && this.street[0]) { const q = this.street[0]; q.intensity = 16 * U.uIn.value; q.position.set(p.x + Math.sin(this.cam.yaw) * .8, p.y + 2.35, p.z + Math.cos(this.cam.yaw) * .8); }
    }
    const l = this.lampL, c = this.player.car, n = U.uNight.value;
    l.visible = !!c && n > .35;
    if (l.visible) { l.position.set(c.x + Math.sin(c.yaw) * c.L * .5, c.y + 1, c.z + Math.cos(c.yaw) * c.L * .5); l.target.position.set(c.x + Math.sin(c.yaw) * 24, c.y - .6, c.z + Math.cos(c.yaw) * 24); }
  }

  loop() {
    let last = performance.now();
    const f = (now) => {
      requestAnimationFrame(f);
      if (!this.pace.due(now, last)) return;
      const raw = (now - last) / 1000;
      last = now;
      if (this.manual) return;
      const dt = this.pace.step(raw);
      if (this.on && !this.paused && !this.upright) { const n = dt > .035 ? 2 : 1; for (let i = 0; i < n; i++) this.step(dt / n); }
      if (!this.on) { this.cam.yaw += dt * .04; }
      this.render(this.paused ? 0 : dt, dt);
      // keep the frame rate: draw fewer pixels when frames are slow
      if (raw < .5) this.fpsV = this.fpsV ? this.fpsV + (1 / Math.max(raw, .001) - this.fpsV) * .06 : 1 / raw;
      if (this.on && !this.paused && !document.hidden) this.pace.tick(raw);
    };
    requestAnimationFrame(f);
  }
}

async function main() {
  const ue = new URLSearchParams(location.search).has('ue') ? await import('./unreal.js') : null; ue?.prepare();      // the page runs inside Unreal Engine, which draws the picture (output/unreal)
  const g = window.game = new Game();
  if (ue) { Object.assign(g.set, { q: 'ultra', rt: 'off', up: 'off', cap: 0 }); g.coarse = false; }
  let R;
  try { R = g.R = ue ? new ue.Mirror(g.canvas) : new THREE.WebGLRenderer({ canvas: g.canvas, antialias: g.set.q !== 'low', powerPreference: 'high-performance' }); } catch { document.getElementById('ui').innerHTML = '<div id="load"><h1>เปิดเกมไม่ได้</h1><p>เบราว์เซอร์นี้ไม่รองรับ WebGL 2 ลองใช้ Chrome, Edge หรือ Safari รุ่นใหม่</p></div>'; return; }
  A.R = R; A.U = U; g.canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); g.lost(); });
  R.toneMapping = THREE.CustomToneMapping; R.toneMappingExposure = 1.05; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap;
  // map.js needs the model sizes, so the packs come first
  const load = document.getElementById('ui');
  load.innerHTML = '<div id="load"><h1><img src="./logo.webp" width="1200" height="608" alt="Ayutthaya simulator"></h1><p>โอเพนเวิลด์เมืองอยุธยา 5 × 5 กม.</p><div class="pb"><i></i></div><small>กำลังโหลด…</small></div>';
  try { await loadAll((f) => { const i = load.querySelector('.pb i'); if (i) i.style.width = `${f * 85}%`; }, g.set.q === 'low' || (g.set.q === 'mob' && MEM < 6), g.coarse); } catch (e) { load.querySelector('small').textContent = e.message; throw e; }
  const [map, W, P, D, Ac, Pl, J, Po, Fx, So, Ui, Fa, We, On, Ga, Bl, Na, Ea, He] = await Promise.all([import('./map.js'), import('./world.js'), import('./physics.js'), import('./destroy.js'), import('./actors.js'), import('./player.js'), import('./jobs.js'), import('./police.js'), import('./fx.js'), import('./audio.js'), import('./ui.js'), import('./farm.js'), import('./weather.js'), import('./online.js'), import('./gang.js'), import('./blood.js'), import('./nav.js'), import('./eat.js'), import('./hens.js')]);
  M = g.M = map; g.A = A; g.GUNS = GUNS; g.solve = solve; g.fire = (k) => fire(g, g.player, k); g.trace = (o, d, far) => trace(g, o, d, far);
  await D.Destroy.init();
  g.Vehicle = Ac.Vehicle; g.near = Ac.nearestRoad; g.Person = Ac.Person;
  g.ui = new Ui.Ui(g); g.ui.progress(.9);
  await new Promise((r) => setTimeout(r, 30));
  g.scene = new THREE.Scene();
  g.world = new W.World(g.scene, R);
  g.phys = new P.Physics(g.world); g.doors = g.world.doors = g.phys.doors = new Dr.Doors(g); g.destroy = new D.Destroy(g); g.fx = new Fx.Fx(g.scene); g.blood = new Bl.Blood(g); g.sound = new So.Sound(); g.cam = new Cam(g); g.crowd = new Ac.Crowd(g); g.arm = Ac.arm; g.police = new Po.Police(g); g.jobs = new J.Jobs(g); g.weather = new We.Weather(g);
  g.player = new Pl.Player(g, M.lm.sanphet.x + 60, M.lm.sanphet.z + 60);
  g.farm = new Fa.Farm(g);
  g.hens = new He.Hens(g, g.farm);
  g.gang = new Ga.Gang(g);
  g.nav = new Na.Nav(g); g.coins = new Coins(g); g.eat = new Ea.Eat(g);
  g.input = new Input(g, Ui.touch);
  g.online = new On.Online(g);
  const fade = new THREE.DataTexture(new Uint8Array(Array.from({ length: 64 }, (_, i) => { const v = Math.round(255 * (1 - (i >> 2) / 15) ** 1.6); return i % 4 < 3 ? v : 255; })), 1, 16);
  fade.magFilter = THREE.LinearFilter; fade.needsUpdate = true;
  const cyl = (c) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 32, 1, true).translate(0, .5, 0), new THREE.MeshBasicMaterial({ color: c, alphaMap: fade, transparent: true, opacity: .4, side: THREE.DoubleSide, depthWrite: false, fog: false })); g.scene.add(m); return m; };
  g.ringM = cyl(0xf2b705); g.gangM = cyl(0xe0392b); g.homeM = cyl(0x35a35a); g.homeM.scale.set(1.2, .5, 1.2);
  g.lampL = new THREE.SpotLight(0xfff0cf, 260, 60, .55, .6, 1.4); g.scene.add(g.lampL, g.lampL.target);
  g.street = Array.from({ length: { low: 0, mob: 2 }[g.set.q] ?? 4 }, () => { const l = new THREE.PointLight(0xffe0bd, 0, 28, 1.6); g.scene.add(l); return l; });
  g.ui.drawMap();
  g.cam.yaw = 2.4; g.cam.pitch = .12;
  addEventListener('resize', () => g.size());
  addEventListener('orientationchange', () => { for (const t of [80, 400, 900]) setTimeout(() => g.size(), t); });      // iPads tell the new size late
  document.addEventListener('visibilitychange', () => { if (document.hidden && g.on && !g.police.stars && !g.player.car) g.save(); });
  ue?.attach(g);
  g.apply();
  g.render(.001); g.warm();                                       // the first picture sets sky and lights, which the shaders depend on
  g.ui.title(!!(store.get(KEY) ?? store.get(KEY + '.bak')));
  g.loop(); g.fresh = new Fresh(g); g.stats = new Stats();
  g.ready = true;
}
main();
void A;
