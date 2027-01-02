// Screen: status, maps, menus, touch controls.
import { LANG, choose } from './lang.js';
import { Pick } from './pick.js';
import { CAST } from './people.js';
import { FLEET, TUK } from './fleet.js';
import { held, warp } from './warp.js';
import * as M from './map.js';
import { baht } from './farm.js';
import { Online } from './online.js';
import { TOOLS } from './player.js';
import { ICONS, SORT } from './arms.js';
import { LEVEL, NAMES } from './util.js';

/** Small picture of a gun. */
export const gunIcon = (k) => { const i = ICONS.indexOf(k); return `<i class="gi" style="background-position:${(i % 5) * 25}% ${Math.floor(i / 5) * 100 / 6}%"></i>`; };

const $ = (h) => { const d = document.createElement('div'); d.innerHTML = h.trim(); return d.firstChild; };
const ARROW = { go: 'M12 21V5M5 12l7-7 7 7', left: 'M18 21v-8a3 3 0 0 0-3-3H5M10 5l-5 5 5 5', right: 'M6 21v-8a3 3 0 0 1 3-3h10M14 5l5 5-5 5', back: 'M18 21V9a5 5 0 0 0-10 0v8M3 12l5 5 5-5', off: 'M12 5v14M5 12h14' };
export const touch = matchMedia('(pointer: coarse)').matches || new URLSearchParams(location.search).has('touch');

export class Ui {
  constructor(g) {
    this.g = g;
    const r = this.r = document.getElementById('ui');
    r.innerHTML = `
    <div id="hud" class="hide">
      <div id="mini"><canvas width="${touch ? 330 : 440}" height="${touch ? 330 : 440}" role="button" aria-label="เปิดแผนที่ใหญ่"></canvas><div id="place"></div></div>
      <div id="bars">${[['hp', 'เลือด'], ['food', 'อิ่ม'], ['energy', 'แรง'], ['armor', 'เกราะ']].map(([k, n]) => `<div class="bar ${k}"><i></i><span>${n}</span></div>`).join('')}</div>
      <div id="side"><button id="nav" class="hide" aria-label="เปลี่ยนเป้าหมายนำทาง"><i></i><span><b></b><small></small></span></button><div id="quest" class="hide"></div></div><div id="tags"></div><div id="note" class="hide"></div><div id="fps" class="hide"></div>
      <div id="top"><div id="money"></div><div id="rank"></div><div id="clock"></div><div id="stars" aria-label="ระดับตำรวจ"></div></div>
      <div id="tools"></div><div id="speed" class="hide"><b></b><small>กม./ชม.</small><div class="bar car"><i></i></div></div>
      <div id="job" class="hide"></div><div id="act" class="hide"></div><div id="cross" class="hide"></div><div id="cap" class="hide"><span>กำลังถูกจับ</span><i></i></div>
      <div id="toast"></div><div id="big"></div>
      <div id="pad" class="hide"><div id="stick"><i></i></div>
        <button data-k="fire" class="b1">${'ตี/ยิง'}</button><button data-k="jump" class="b2">โดด</button><button data-k="car" class="b3">รถ</button><button data-k="act" class="b4">ทำ</button><button data-k="tool" class="b5">อาวุธ</button><button data-k="sprint" class="b6">วิ่ง</button><button data-k="auto" class="b9">วิ่ง<small>อัตโนมัติ</small></button><button data-k="low" class="b10">ย่อ</button><button data-k="seed" class="b7">พันธุ์</button><button data-k="reload" class="b8">บรรจุ</button>
        <button data-k="gas" class="g1">เร่ง</button><button data-k="brake" class="g2">เบรก<small>ถอย</small></button><button data-k="left" class="g3" aria-label="เลี้ยวซ้าย">◀</button><button data-k="right" class="g4" aria-label="เลี้ยวขวา">▶</button>
      </div>
      <div id="tbtn" class="hide"><button data-k="map">แผนที่</button><button data-k="menu">เมนู</button><button data-k="full">เต็มจอ</button><button data-k="say">ทัก</button></div>
    </div>
    <div id="turn"><i></i><b>หมุนเครื่องเป็นแนวนอน</b><span>เกมนี้เล่นแนวนอน ถ้าหมุนแล้วภาพไม่ตาม ให้ปิดล็อกการหมุนหน้าจอของเครื่อง</span><button>เล่นแนวตั้งต่อ</button></div><div id="red"></div><div id="black"></div><div id="panel" class="hide"></div><div id="talk" class="hide" role="dialog"><b></b><p></p><small></small></div>
    <div id="load"><h1><img src="./logo.webp" width="1200" height="608" alt="Ayutthaya simulator"></h1><p>โอเพนเวิลด์เมืองอยุธยา 5 × 5 กม.</p><div class="pb"><i></i></div><small>กำลังสร้างเมือง…</small></div>`;
    this.q = (s) => r.querySelector(s);
    this.mini = this.q('#mini canvas').getContext('2d'); this.mini.scale(touch ? 1.5 : 2, touch ? 1.5 : 2); this.q('#mini canvas').onclick = () => { if (this.g.on && !this.isOpen && !this.talking) this.bigMap(); };
    this.queue = [];
    this.q('#quest').addEventListener('scroll', () => this.scrollQuest(this.q('#quest')._v), { passive: true });
    this.q('#nav').onclick = (e) => { e.currentTarget.blur(); this.g.nav.next(); };
    this.q('#tools').onclick = () => { if (!g.paused && !g.player.car) this.bag(); };
    this.q('#talk').onclick = () => { g.sound.talk(); this.nextTalk(); };
    document.addEventListener('click', (e) => { if (e.target.closest?.('button')) { g.sound.start(); g.sound.tap(); } }, true);
    this.q('#turn button').onclick = () => { g.keep('upright', true); screen.orientation?.unlock?.(); };
    if (touch) { this.q('#pad').classList.remove('hide'); this.q('#tbtn').classList.remove('hide'); document.body.classList.add('touch'); }
  }

  progress(f, t) { this.q('#load .pb i').style.width = `${Math.round(f * 100)}%`; if (t) this.q('#load small').textContent = t; }

  title(hasSave) {
    const L = this.q('#load');
    L.classList.add('ready');
    L.querySelector('small').innerHTML = `${hasSave ? '<button data-a="go">เล่นต่อ</button>' : ''}<button data-a="new">${hasSave ? 'เริ่มใหม่' : 'เริ่มเล่น'}</button><button data-a="net">เล่นออนไลน์</button><span class="lang" role="group" aria-label="Language"><button data-l="th" lang="th">ไทย</button><button data-l="en" lang="en">English</button></span>`;
    if (!L.querySelector('.stat')) L.insertAdjacentHTML('beforeend', '<div class="stat" hidden></div>');
    this.g.stats?.show();
    L.querySelector(`[data-l=${LANG}]`).setAttribute('aria-pressed', 'true');
    L.onclick = (e) => { const l = e.target.dataset.l, a = e.target.dataset.a; if (l && l !== LANG) choose(l); if (!a) return; const start = (cont, net) => { L.remove(); this.q('#hud').classList.remove('hide'); this.g.begin(cont, net); }, title = () => L.classList.remove('hide');
      if (a === 'lobby') { this.g.online.panel(() => start(true, true)); return; }
      L.classList.add('hide'); new Pick(this.g, a === 'net' ? 'ต่อไป' : 'เข้าเกม', a === 'net' ? () => { title(); this.g.online.panel(() => start(true, true)); } : () => start(a === 'go'), title); };
    if (Online.asked || Online.invite) L.onclick({ target: { dataset: { a: 'lobby' } } });
  }

  drawMap() {                                                     // whole map once, 1 px = 2.5 m
    const N = 2000, c = document.createElement('canvas'), x = c.getContext('2d'), k = N / 5000, P = (v) => (v + 2500) * k;
    c.width = c.height = N;
    const im = x.createImageData(N / 4, N / 4);
    for (let j = 0; j < N / 4; j++) for (let i = 0; i < N / 4; i++) { const wx = (i + .5) * 10 - 2500, wz = (j + .5) * 10 - 2500, w = M.sample(M.water, wx, wz), f = w < 0 ? 0 : M.FIELD(wx, wz), o = (j * N / 4 + i) * 4, a = w < 0 ? [78, 122, 140] : f > .5 ? [150, 172, 92] : M.inIsland(wx, wz) ? [205, 200, 176] : [170, 186, 130]; im.data.set([...a, 255], o); }
    const t = document.createElement('canvas'); t.width = t.height = N / 4; t.getContext('2d').putImageData(im, 0, 0);
    x.imageSmoothingEnabled = true; x.drawImage(t, 0, 0, N, N);
    for (const l of M.landmarks) { x.fillStyle = l.city ? '#c3b7a2' : '#b9925a'; x.fillRect(P(l.x - l.w / 2), P(l.z - l.d / 2), l.w * k, l.d * k); }
    x.strokeStyle = '#6b5a50'; x.lineWidth = 2; x.setLineDash([6, 4]); x.beginPath(); x.moveTo(P(M.RAIL_X), 0); x.lineTo(P(M.RAIL_X), N); x.stroke(); x.setLineDash([]);
    for (const [w, col] of [[2.5, '#8a8272'], [0, '#f7f3e6']]) for (const e of M.edges) { x.strokeStyle = col; x.lineWidth = (e.cls === 'soi' ? 5 : 12) * k + w; x.lineCap = 'round'; x.beginPath(); e.pts.forEach((p, i) => (i ? x.lineTo(P(p[0]), P(p[1])) : x.moveTo(P(p[0]), P(p[1])))); x.stroke(); }
    x.fillStyle = '#9b8c78';
    for (const o of M.items) if (M.isBuilding(o.m) && o.m !== 'ruinwall') x.fillRect(P(o.x) - 1.6, P(o.z) - 1.6, 3.2, 3.2);
    this.map = c;
  }

  icons() {
    const g = this.g, J = g.jobs, P = g.farm.place, L = [{ x: J.home.x, z: J.home.z, c: '#2b7a3f', t: 'บ้านไร่' }, { x: P.mill.x, z: P.mill.z, c: '#8a5a2b', t: 'โรงสี' }, { x: P.market.x, z: P.market.z, c: '#8a5a2b', t: '' }, { ...M.yard, c: '#1b6fb3', t: 'ลานรถ' }], k = J.mark ? null : g.farm.mark, O = g.farm.order, e = g.farm.errand;
    if (k) L.push({ x: k.x, z: k.z, c: '#f2b705', t: Math.hypot(k.x - J.home.x, k.z - J.home.z) > 150 ? 'เควส' : '', big: true, edge: true });
    const h = g.hens.mark; if (h) L.push({ x: h.x, z: h.z, c: '#6fbf4a', t: 'ไก่', big: g.nav.to?.k === 'hen', edge: g.nav.to?.k === 'hen' });
    L.push(...g.gang.icons());
    if (O) L.push({ x: O.x, z: O.z, c: '#e2711d', t: 'ส่งของ', big: true, edge: true });
    if (e && Math.hypot(e.x - O.x, e.z - O.z) > 1) L.push({ x: e.x, z: e.z, c: '#e2711d', t: '', big: true, edge: g.nav.to?.k === 'order' });
    if (J.mark) L.push({ x: J.mark.x, z: J.mark.z, c: '#f2b705', t: 'งาน', big: true, edge: true });
    if (g.way) L.push({ ...g.way, c: '#b03aa0', t: 'หมุด', big: true, edge: true });
    L.push(...g.online.icons());
    for (const c of g.police.cars) if (g.police.stars) L.push({ x: c.x, z: c.z, c: '#2350e8', t: '' });
    return L;
  }

  minimap() {
    const x = this.mini, g = this.g, p = g.player, R = 110, z = p.car ? .34 : .62, k = 2000 / 5000, a = g.cam.yaw;
    x.save(); x.clearRect(0, 0, 220, 220); x.beginPath(); x.arc(R, R, R - 3, 0, 7); x.clip(); x.fillStyle = '#4e7a8c'; x.fillRect(0, 0, 220, 220);
    x.translate(R, R); x.rotate(Math.PI + a); x.scale(z / k, z / k); x.drawImage(this.map, -(p.x + 2500) * k, -(p.z + 2500) * k); g.nav.line(x, (v) => (v - p.x) * k, (v) => (v - p.z) * k, 5.5 * k / z); x.restore();
    const put = (wx, wz, edge) => { const dx = wx - p.x, dz = wz - p.z, c = Math.cos(a), s = Math.sin(a); let u = (-dx * c + dz * s) * z, v = -(dx * s + dz * c) * z; const l = Math.hypot(u, v); if (l > R - 12) { if (!edge) return null; u *= (R - 12) / l; v *= (R - 12) / l; } return [R + u, R + v]; };
    for (const i of this.icons()) { const q = put(i.x, i.z, i.edge); if (!q) continue; x.fillStyle = i.c; x.strokeStyle = '#fff'; x.lineWidth = 2; x.beginPath(); x.arc(q[0], q[1], i.big ? 8 : 5.5, 0, 7); x.fill(); x.stroke(); }
    x.save(); x.translate(R, R); x.rotate(-(p.yaw - a)); x.fillStyle = '#c4161c'; x.strokeStyle = '#fff'; x.lineWidth = 2; x.beginPath(); x.moveTo(0, -10); x.lineTo(7, 8); x.lineTo(0, 4); x.lineTo(-7, 8); x.closePath(); x.fill(); x.stroke(); x.restore();
    x.strokeStyle = 'rgba(20,20,20,.75)'; x.lineWidth = 4; x.beginPath(); x.arc(R, R, R - 3, 0, 7); x.stroke();
  }

  update(dt) {
    const g = this.g, p = g.player;
    this.tm = (this.tm ?? 0) - dt;
    this.tags();
    if ((this.mt = (this.mt ?? 0) - dt) <= 0) { this.mt = touch ? .06 : .03; this.minimap(); }
    if (this.up !== g.upright) { this.up = g.upright; document.body.classList.toggle('turn', this.up); if (this.up) g.input.stop(); }
    if (this.tm > 0) return;
    this.tm = .1;
    const set = (s, v) => { const e = this.q(s); if (e._v !== v) { e._v = v; e.innerHTML = v; } }, show = (s, v) => this.q(s).classList.toggle('hide', !v);
    for (const k of ['hp', 'food', 'energy']) this.q(`.bar.${k} i`).style.width = `${p[k]}%`;
    this.q('.bar.hp').classList.toggle('heal', !!p.healing);
    set('#money', `฿${Math.round(p.money).toLocaleString('th-TH')}`);
    set('#rank', g.farm.rank);
    set('#clock', `วันที่ ${g.day} · ${String(Math.floor(g.hour)).padStart(2, '0')}:${String(Math.floor(g.hour % 1 * 60)).padStart(2, '0')}`);
    const S = g.police.stars; set('#stars', S ? '★'.repeat(S) + '<s>' + '★'.repeat(5 - S) + '</s>' : ''); this.q('#stars').classList.toggle('lost', S > 0 && g.police.quiet > 2);
    set('#place', M.place(p.x, p.z));
    set('#tools', p.car ? '' : this.held(p).map(([t, i]) => (p.has(i) ? `<div class="${i === p.tool ? 'on' : ''}">${i < 9 ? `<kbd>${i + 1}</kbd>` : ''}${t.name}${t.gun ? ` <b>${p.reloadT > 0 && p.loading === t.id ? 'กำลังบรรจุ' : `${p.guns[t.id].mag}/${p.ammo[t.id]}`}</b>` : t.ammo ? ` <b>${p.ammo[t.id]}</b>` : ''}</div>` : '')).join(''));
    show('.bar.armor', p.armor > 0); this.q('.bar.armor i').style.width = `${p.armor}%`;
    show('#speed', p.car); if (p.car) { set('#speed b', Math.round(Math.abs(p.car.v) * 3.6)); this.q('#speed .bar i').style.width = `${p.car.hp}%`; }
    show('#cross', !p.car && (['bomb', 'launcher'].includes(TOOLS[p.tool].id) || p.aiming || (p.gun && touch)));
    const j = g.jobs.status; show('#job', j); set('#job', j);
    const dk = g.gang.status, fs = g.farm.status, dark = dk && (g.nav.to?.k === 'gang' || (g.gang.mark && Math.hypot(g.gang.mark.x - p.x, g.gang.mark.z - p.z) < 30)),
      ord = g.farm.same ? '' : g.farm.task, hs = g.hens.status, two = (dark ? [dk, ord, fs, hs] : g.nav.to?.k === 'order' ? [ord, fs, hs, dk] : g.nav.to?.k === 'hen' ? [hs, fs, ord, dk] : [fs, ord, hs, dk]).filter(Boolean), fq = g.gang.near ? dk : two.map((t, i) => (i ? t.replace(/<br><i>➜.*?<\/i>/g, '') : t)).join('<hr>');      // the story that is followed comes first
    show('#quest', fq); { const e = this.q('#quest'), y = touch ? e.scrollTop : 0; set('#quest', fq); if (y && e.scrollTop !== y) e.scrollTop = y; if (touch) this.scrollQuest(fq); }
    const nv = g.nav.text; show('#nav', nv); this.q('#side').classList.toggle('drive', !!p.car); if (nv) { set('#nav i', `<svg viewBox="0 0 24 24"><path d="${ARROW[nv.i]}"/></svg>`); this.q('#nav i').style.transform = `rotate(${nv.a}rad)`; this.q('#nav').style.setProperty('--c', nv.c); set('#nav b', nv.h); set('#nav small', nv.d || (touch ? 'แตะเพื่อเปิด' : 'กด N เพื่อเปิด')); this.q('#nav').classList.toggle('new', g.nav.ping > g.time); }
    const pad = this.q('#pad').classList, onFarm = g.farm.here && !p.car && !g.gang.near; pad.toggle('gun', !!p.gun); pad.toggle('farm', onFarm); pad.toggle('car', !!p.car); pad.toggle('keys', g.set.drv === 'keys'); const cb = this.q('#pad .b3'), ct = p.car ? 'ลง' : 'รถ'; if (cb.textContent !== ct) cb.textContent = ct;
    show('#fps', g.set.fps); if (g.set.fps) set('#fps', `${Math.round(g.fpsV ?? 0)} fps · ${NAMES[g.set.q]} · ${g.canvas.width}×${g.canvas.height}${g.post ? ` จาก ${g.post.iw}×${g.post.ih}` : ''}`);
    const near = g.nearCar(), a = g.jobs.action(), H = [];
    pad.toggle('can', !!a);
    if (p.car) H.push(`<kbd>F</kbd>ลงจากรถ`); else if (near && p.down <= 0) H.push(`<kbd>F</kbd>ขึ้น${FLEET[near.kind]?.name ?? 'รถ'}`);
    if (a) H.push(`<kbd>E</kbd>${a.hold && !touch ? 'ค้าง ' : ''}${a.label}`);
    if (onFarm && !touch) H.push('<kbd>G</kbd>เลือกพันธุ์');
    if (g.input.auto && !touch) H.push('<kbd>Q</kbd>หยุดวิ่งอัตโนมัติ');
    if (g.jobs.job && p.car) H.push('<kbd>X</kbd>เลิกงาน');
    show('#act', H.length); set('#act', H.map((h) => `<span>${h}</span>`).join(''));
    show('#cap', g.police.arrest > .02); this.q('#cap i').style.width = `${g.police.arrest * 100}%`;
    if (this.panelMap) this.fullMap();
  }

  toast(t) { const e = $(`<p></p>`); e.textContent = t; const b = this.q('#toast'); if ([...b.children].some((c) => c.textContent === t)) return; b.append(e); setTimeout(() => e.remove(), 3600); while (b.children.length > 3) b.firstChild.remove(); }

  big(a, b) { const e = this.q('#big'); e.innerHTML = `<b></b><span></span>`; e.firstChild.textContent = a; e.lastChild.textContent = b; e.classList.remove('go'); void e.offsetWidth; e.classList.add('go'); }

  /** Small text that floats up in the middle: a harvest. */
  pop(t) { const e = $('<em class="pop"></em>'); e.textContent = t; e.style.left = `${46 + Math.random() * 8}%`; this.q('#hud').append(e); setTimeout(() => e.remove(), 1000); }

  /** The quest card moves under the thumb when it is longer than its place. It starts at the top again with a new quest, not with every number that changes. */
  scrollQuest(t) {
    const e = this.q('#quest'), k = String(t).match(/<b(?: [^>]*)?>.*?<\/b>/g)?.join() ?? '';
    if (k !== this.questK) { this.questK = k; e.scrollTop = 0; }
    e.classList.toggle('more', e.scrollHeight - e.clientHeight - e.scrollTop > 20);
  }

  note(t) { const e = this.q('#note'); e.textContent = t; e.classList.toggle('hide', !t); }

  /** Names over the heads of the people of the story. */
  tags() {
    const g = this.g, c = g.cam.c, b = this.q('#tags'), q = g.farm.quest;
    this.tagE ??= {};
    for (const k in g.farm.folk) {
      const f = g.farm.folk[k], d = Math.hypot(f.x - g.player.x, f.z - g.player.z), e = this.tagE[k] ??= b.appendChild($(`<span>${f.name}</span>`));
      const a = Math.sin(g.cam.yaw) * (f.x - c.position.x) + Math.cos(g.cam.yaw) * (f.z - c.position.z);
      if (d > 26 || a < .5) { e.style.display = 'none'; continue; }
      const v = c.position.clone().set(f.x, f.y + 2.05, f.z).project(c);
      e.style.display = ''; e.style.transform = `translate(-50%,-100%) translate(${(v.x * .5 + .5) * innerWidth}px,${(.5 - v.y * .5) * innerHeight}px)`;
      e.classList.toggle('new', (!!q && !g.farm.on && q.by === k) || (k === 'chan' && g.hens.open && !g.hens.on) || g.gang.wants(k));
    }
  }

  get talking() { return !!this.lines; }

  talk(name, lines, then) { this.lines = [...lines]; this.then = then; this.g.paused = true; this.g.input.stop?.(); const t = this.q('#talk'); t.firstChild.textContent = name; t.lastChild.textContent = touch ? 'แตะเพื่ออ่านต่อ' : 'กด E เพื่ออ่านต่อ'; t.classList.remove('hide'); this.nextTalk(); }

  nextTalk() {
    if (!this.lines) return;
    if (this.lines.length) { this.q('#talk p').textContent = this.lines.shift(); return; }
    this.lines = null; this.q('#talk').classList.add('hide'); this.g.paused = false;
    const f = this.then; this.then = null; f?.();
  }

  /** The tools to show at the edge: all of them while they are few, else those next to the one in the hand. */
  held(p) { const L = TOOLS.map((t, i) => [t, i]).filter(([, i]) => p.has(i)), n = L.findIndex(([, i]) => i === p.tool); return L.length < 10 ? L : L.slice(Math.max(0, Math.min(n - 4, L.length - 9))).slice(0, 9); }

  /** A panel of rows with buttons. make() -> {h, sub, rows | sec: [{h, rows}], none}; it is asked again after every press. */
  list(make) {
    const row = (r, i, j) => `<li><div><span>${r.t}</span><small>${r.d}</small></div><nav>${r.b.map(([l, , off], n) => `<button data-b="${i},${j},${n}" ${off ? 'disabled' : ''}>${l}</button>`).join('')}</nav></li>`;
    let D;
    const html = () => { D = make(); const S = D.sec ?? [{ rows: D.rows }]; D.S = S; return `<h2>${D.h}<b>${baht(this.g.player.money)}</b></h2><p>${D.sub ?? ''}</p>${S.map((s, i) => `${s.h ? `<h3>${s.h}</h3>` : ''}<ul>${s.rows.map((r, j) => row(r, i, j)).join('')}</ul>`).join('')}${S.every((s) => !s.rows.length) ? `<p>${D.none}</p>` : ''}<button class="x">ปิด</button>`; };
    const p = this.open(html()), box = p.querySelector('.box');
    box.classList.add('list');
    p.onchange = null;
    p.onclick = (e) => { const b = e.target.closest('button'); if (!b) return; if (b.classList.contains('x')) { this.close(); return; } const [i, j, n] = b.dataset.b.split(',').map(Number); D.S[i].rows[j].b[n][1](); if (this.isOpen && box.isConnected) { const y = box.scrollTop; box.innerHTML = html(); box.scrollTop = y; } };
  }

  /** Everything that can be held, with pictures: with many guns this is quicker than going through them one by one. */
  bag() {
    const g = this.g, p = g.player, G = Object.keys(SORT), row = (t, i) => ({ t: `${t.gun ? gunIcon(t.id) : t.icon + ' '}${t.name}`, d: t.gun ? `${p.guns[t.id].mag} ในแม็ก · สำรอง ${p.ammo[t.id]} นัด` : t.ammo ? `เหลือ ${p.ammo[t.id]}` : 'ใช้ได้ตลอด', b: [[i === p.tool ? 'ถืออยู่' : 'ถือ', () => { p.take(i); this.close(); }, i === p.tool]] });
    this.list(() => ({ h: 'กระเป๋าอาวุธ', sub: 'ซื้อปืนเพิ่มได้ที่ร้านปืนลุงชาติ', sec: [{ h: 'เครื่องมือ', rows: TOOLS.slice(0, 4).map(row) }, ...G.map((s) => ({ h: SORT[s], rows: TOOLS.map((t, i) => (t.gun?.sort === s && p.has(i) ? row(t, i) : null)).filter(Boolean) })).filter((s) => s.rows.length)] }));
  }

  /** A shot or a blow landed. */
  hitmark() { const e = this.q('#cross'); e.classList.remove('hit'); void e.offsetWidth; e.classList.add('hit'); }

  flash() { const e = this.q('#red'); e.classList.remove('go'); void e.offsetWidth; e.classList.add('go'); }

  fade(fn) { const e = this.q('#black'); e.classList.add('on'); setTimeout(() => { fn(); setTimeout(() => e.classList.remove('on'), 350); }, 650); }

  open(html) { const p = this.q('#panel'); p.innerHTML = `<div class="box">${html}</div>`; p.classList.remove('hide'); this.g.paused = true; document.exitPointerLock?.(); return p; }

  close() { this.q('#panel').classList.add('hide'); this.q('#panel').innerHTML = ''; this.panelMap = null; this.g.paused = false; this.g.input.lock(); }

  get isOpen() { return !this.q('#panel').classList.contains('hide'); }

  shop(name, items) {
    const p = this.open(`<h2>${name}</h2>${items.map(([n, c], i) => `<button data-i="${i}"><span>${n}</span><b>฿${c}</b></button>`).join('')}<button class="x">ออกจากร้าน</button>`);
    p.onclick = (e) => { const b = e.target.closest('button'); if (!b) return; if (b.classList.contains('x')) { this.close(); return; } const [n, c, f] = items[+b.dataset.i]; if (this.g.jobs.pay(c)) { f(); this.toast(`ซื้อ ${n} แล้ว`); } };
  }

  menu() {
    const g = this.g, J = g.jobs, keys = [['W A S D', 'เดิน / ขับรถ'], ['เมาส์', 'หันกล้อง'], ['คลิกซ้าย', 'ต่อย–เตะ / ตี / ขว้าง / ยิง'], ['คลิกขวา', 'เล็งปืน · มือเปล่า: กดค้างแล้วคลิกซ้าย = เตะอย่างเดียว'], ['R', 'บรรจุกระสุน'], ['1–7 หรือล้อเมาส์', 'เปลี่ยนอุปกรณ์'], ['Shift', 'วิ่งเร็ว'], ['Space', 'กระโดด / เบรกมือ'], ['F', 'ขึ้น–ลงรถและเรือ'], ['E', 'ใช้งาน คุย · กดค้างเพื่อทำนา'], ['Q', 'วิ่งอัตโนมัติ เลี้ยวด้วยเมาส์'], ['C', 'ย่อตัว / ลุก'], ['B', 'กระเป๋าอาวุธ'], ['G', 'เลือกพันธุ์พืช'], ['H', 'แตร'], ['M', 'แผนที่'], ['N', 'เปลี่ยนเป้าหมาย / ปิดนำทาง'], ['X', 'เลิกงาน'], ['T', 'ทักทาย (ออนไลน์)']];
    const p = this.open(`<h2>เมนู</h2><p class="stat" ${g.stats?.html ? '' : 'hidden'}>${g.stats?.html ?? ''}</p><div class="cols"><div><h3>ไร่นา</h3><p>${g.farm.quest ? `บทที่ ${g.farm.q + 1} จาก 15 · ${g.farm.quest.t}` : 'จบเนื้อเรื่องแล้ว ทำไร่ต่อได้ตามใจ'}</p><p>ฐานะ <b>${g.farm.rank}</b> · ทรัพย์สินสุทธิ ${baht(g.farm.wealth)} · หนี้ ${baht(g.farm.debt)}</p><h3>งานเสริมในเมือง</h3><p>ขึ้น<b>ตุ๊กตุ๊ก</b>แล้วกด E เพื่อรับผู้โดยสาร</p><p>ขึ้น<b>มอเตอร์ไซค์</b>แล้วกด E เพื่อส่งอาหาร</p><p>ขึ้น<b>รถบรรทุก</b> (ซื้อที่โกดัง) แล้วกด E เพื่อรับงานรื้อถอน</p><p>ค้นพบสถานที่ ${J.seen.size}/${M.landmarks.filter((l) => !l.farm).length} · พังไปแล้ว ${g.destroy.total.toLocaleString('th-TH')} ชิ้น</p>
      </div><div><h3>ภาพ</h3><label>รายละเอียด <select data-s="q"><option value="low">ต่ำ</option><option value="mid">กลาง</option>${g.input.touch || g.set.q === 'mob' ? '<option value="mob">อัลตรามือถือ (โหลดเพิ่ม 5–50 MB)</option>' : ''}<option value="high">สูง${g.input.touch ? ' (หนัก)' : ''}</option><option value="ultra">${g.input.touch ? 'อัลตราเต็ม สำหรับคอม หนักมาก' : 'อัลตรา'} (โหลดเพิ่ม ~155 MB)</option></select></label><label>Ray tracing บนจอ <select data-s="rt"><option value="off">ไม่ใช้</option><option value="on">เปิด</option><option value="max">สูงสุด</option></select></label><label>อัปสเกลตามเวลา <select data-s="up"><option value="off">ไม่ใช้</option><option value="native">ความละเอียดเต็ม</option><option value="quality">คุณภาพ 67%</option><option value="balanced">สมดุล 58%</option><option value="performance">ลื่น 50%</option></select></label><label>เฟรมต่อวินาที <select data-s="cap"><option value="30">30 คงที่ (ไม่ร้อน ไม่กระตุก)</option><option value="60">ไม่เกิน 60</option><option value="0">ไม่จำกัด</option></select></label><label>แสดงเฟรมต่อวินาที <input data-s="fps" type="checkbox"></label><small>เกมคำนวณแสงสะท้อน เงา และการอัปสเกลเอง ใช้ได้กับการ์ดจอทุกยี่ห้อ ไม่ใช่ NVIDIA RTX / DLSS เพราะเบราว์เซอร์เรียกใช้สองอย่างนั้นไม่ได้</small>
      ${g.input.touch ? `<h3>ขับรถบนจอสัมผัส</h3><label>พวงมาลัย <select data-s="drv"><option value="wheel">แถบเลื่อน</option><option value="keys">ปุ่มซ้าย–ขวา</option></select></label><label>ช่วยประคองรถตามถนน <input data-s="hold" type="checkbox"></label><h3>หน้าจอ</h3><label>เล่นแนวตั้งได้ <input data-s="upright" type="checkbox"></label>` : ''}
      <h3>ตั้งค่าอื่น</h3><label>ภาษา / Language <select data-s="lang"><option value="th" ${LANG === 'th' ? 'selected' : ''}>ไทย</option><option value="en" ${LANG === 'en' ? 'selected' : ''}>English</option></select></label><label>ตัวละครของเรา <select data-s="who">${CAST.map(([k, t]) => `<option value="${k}" ${k === g.player.kind ? 'selected' : ''}>${t}</option>`).join('')}</select></label><label>สีตุ๊กตุ๊กของเรา <select data-s="tuk">${TUK.map((t, i) => `<option value="${i}" ${i === g.farm.tuk ? 'selected' : ''}>${t}</option>`).join('')}</select></label><label>ความไวกล้อง <input data-s="sens" type="range" min=".3" max="2.5" step=".1"></label><label>เสียง <input data-s="snd" type="checkbox"></label><label>แสดงเลือด <input data-s="blood" type="checkbox"></label></div>
      <div class="keys"><h3>ปุ่มควบคุม</h3><table>${keys.map(([a, b]) => `<tr><td><kbd>${a}</kbd></td><td>${b}</td></tr>`).join('')}</table></div></div>
      <button data-a="back">กลับเข้าเกม</button><button data-a="net">${g.net ? `ห้อง ${g.online.code} · เพื่อนและเสียง` : 'เล่นออนไลน์'}</button><button data-a="save">บันทึกเกม</button><button data-a="fix">ซ่อมทุกอาคาร</button><button data-a="home">กลับบ้าน</button><button data-a="full">เต็มจอ</button>`);
    p.querySelector('.box').classList.add('menu');
    const s = g.set, fill = () => { for (const k of ['q', 'rt', 'up', 'cap']) p.querySelector(`[data-s=${k}]`).value = s[k]; }; fill(); p.querySelector('[data-s=fps]').checked = s.fps; p.querySelector('[data-s=sens]').value = s.sens; p.querySelector('[data-s=snd]').checked = s.snd; p.querySelector('[data-s=blood]').checked = s.blood; if (g.input.touch) { p.querySelector('[data-s=drv]').value = s.drv; p.querySelector('[data-s=hold]').checked = s.hold; p.querySelector('[data-s=upright]').checked = !!s.upright; }
    p.onchange = (e) => { const k = e.target.dataset.s; if (!k) return; if (k === 'lang') { if (g.on && !g.player.car && !g.police.stars) g.save(); choose(e.target.value); return; } if (k === 'tuk') { g.farm.tuk = +e.target.value; return; } if (k === 'who') { g.keep('who', e.target.value); g.player.kind = e.target.value; g.player.shirt = [1, 1, 1]; return; } s[k] = k === 'snd' || k === 'blood' || k === 'fps' || k === 'hold' || k === 'upright' ? e.target.checked : k === 'sens' ? +e.target.value : e.target.value; if (k === 'q') { Object.assign(s, LEVEL[s.q]); s.own = s.q === 'ultra'; fill(); } g.apply(); };
    p.onclick = (e) => { const a = e.target.dataset?.a; if (!a) return; if (a === 'net') { g.online.panel(); return; } if (a === 'save') { g.save(); this.toast('บันทึกแล้ว'); return; } if (a === 'fix') { g.destroy.repairAll(); this.toast('อาคารทุกหลังกลับมาเหมือนเดิม'); } if (a === 'home') g.goHome(); if (a === 'full') g.fullscreen(); this.close(); };
  }

  bigMap() {
    const p = this.open(`<canvas id="fm" width="1000" height="1000"></canvas><div class="side"><h2>แผนที่อยุธยา</h2><button data-a="x">ปิดแผนที่</button><div class="goal" aria-live="polite"></div><div class="spots"></div></div>`);
    p.querySelector('.box').classList.add('mapbox');
    this.panelMap = p.querySelector('#fm');
    this.spot = null; const g = this.g, L = this.spots(); let why = '';
    const show = () => {
      const s = this.spot, no = why || held(g), pin = s && g.way && Math.hypot(g.way.x - s.x, g.way.z - s.z) < 120;
      p.querySelector('.goal').innerHTML = s ? `<b></b><div><button data-a="warp" ${no ? 'disabled' : ''}>วาร์ปไปที่นี่</button><button data-a="pin" class="quiet">${pin ? 'เอาหมุดออก' : 'ปักหมุดนำทาง'}</button></div><p></p>` : '<p></p>';
      if (s) p.querySelector('.goal b').textContent = s.t || 'จุดที่เลือก';
      p.querySelector('.goal p').textContent = s ? no : 'แตะจุดบนแผนที่หรือเลือกชื่อสถานที่ แล้วกดวาร์ป'; why = '';
      p.querySelectorAll('.spots button').forEach((b, i) => b.setAttribute('aria-pressed', String(!!s && L[i].x === s.x && L[i].z === s.z)));
      this.fullMap();
    };
    p.querySelector('.spots').innerHTML = L.map((s, i) => `<button data-s="${i}"><i style="background:${s.c}"></i><span></span></button>`).join(''); p.querySelectorAll('.spots span').forEach((e, i) => { e.textContent = L[i].t; });
    const go = () => { const s = this.spot; why = warp(g, s.x, s.z, s.t); if (why) show(); else this.close(); };
    // a finger is thicker than a dot on the map: what is close to it is meant
    const at = (e) => { const r = this.panelMap.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 5000 - 2500, z = (e.clientY - r.top) / r.height * 5000 - 2500, d = (s) => Math.hypot(s.x - x, s.z - z), b = [...L].sort((a, b) => d(a) - d(b))[0]; return b && d(b) < (touch ? 24 : 14) * 5000 / r.width ? b : { x, z, t: '' }; };
    this.panelMap.onclick = (e) => { this.spot = at(e); show(); };
    this.panelMap.ondblclick = (e) => { this.spot = at(e); go(); };
    p.onclick = (e) => { const b = e.target.closest?.('button'), a = b?.dataset.a; if (!b) return; if (a === 'x') this.close(); else if (b.dataset.s) { this.spot = L[+b.dataset.s]; show(); } else if (a === 'warp') go(); else if (a === 'pin') { const s = this.spot; g.way = g.way && Math.hypot(g.way.x - s.x, g.way.z - s.z) < 120 ? null : { x: s.x, z: s.z }; show(); } };
    show();
  }

  /** What can be chosen on the map: the marks of the quests and friends first, then home, shops and sights. */
  spots() {
    const L = this.icons().filter((i) => i.t).sort((a, b) => !!b.big - !!a.big), R = [];
    for (const l of M.landmarks) if (!l.farm) L.push({ x: l.x, z: l.z, t: l.name, c: this.g.jobs.seen.has(l.id) ? '#a8231c' : '#7b7368' });
    for (const s of L) if (!R.some((q) => q.t === s.t && Math.hypot(q.x - s.x, q.z - s.z) < 40)) R.push({ x: s.x, z: s.z, t: s.t, c: s.c });
    return R;
  }

  fullMap() {
    const x = this.panelMap.getContext('2d'), P = (v) => (v + 2500) / 5, g = this.g, p = g.player;
    x.drawImage(this.map, 0, 0, 1000, 1000);
    g.nav.line(x, P, P, 6);
    const px = Math.min(30, Math.max(16, 11.5 * 1000 / (this.panelMap.clientWidth || 700)));
    x.font = `700 ${px}px Sarabun, sans-serif`; x.textAlign = 'center'; x.lineJoin = 'round';
    const names = [], put = [], T = (t, a, b, k = 1) => names.push([t, a, b, this.spot?.t === t ? 0 : k]), draw = (t, a, b) => { const w = x.measureText(t).width / 2; a = Math.min(994 - w, Math.max(w + 6, a)); if (put.some(([p, q, v]) => Math.abs(p - a) < w + v && Math.abs(q - b) < px)) return; put.push([a, b, w]); x.lineWidth = 4; x.strokeStyle = 'rgba(255,255,255,.9)'; x.strokeText(t, a, b); x.fillStyle = '#2a211a'; x.fillText(t, a, b); };
    for (const l of M.landmarks) if (!l.farm) { x.fillStyle = g.jobs.seen.has(l.id) ? '#a8231c' : '#7b7368'; x.beginPath(); x.arc(P(l.x), P(l.z), 5, 0, 7); x.fill(); T(l.name, P(l.x), P(l.z) + ({ bophit: 24, police: 22, school: 22 }[l.id] ?? -10), 2); }
    for (const i of this.icons()) { x.fillStyle = i.c; x.strokeStyle = '#fff'; x.lineWidth = 3; x.beginPath(); x.arc(P(i.x), P(i.z), 8, 0, 7); x.fill(); x.stroke(); if (i.t) T(i.t, P(i.x), P(i.z) + 26); }
    for (const n of names.filter((n) => n[3]).sort((a, b) => a[3] - b[3])) draw(...n);      // where two names would lie on each other, only the more important one is written; all of them are in the list beside the map, and the chosen one is the heading there
    if (this.spot) { const a = P(this.spot.x), b = P(this.spot.z); for (const [w, c] of [[9, '#fff'], [5, '#0b7d76']]) { x.lineWidth = w; x.strokeStyle = c; x.beginPath(); x.arc(a, b, 20, 0, 7); x.stroke(); } }
    x.save(); x.translate(P(p.x), P(p.z)); x.rotate(Math.PI - p.yaw); x.fillStyle = '#c4161c'; x.strokeStyle = '#fff'; x.lineWidth = 3; x.beginPath(); x.moveTo(0, -14); x.lineTo(10, 11); x.lineTo(0, 5); x.lineTo(-10, 11); x.closePath(); x.fill(); x.stroke(); x.restore();
  }
}
