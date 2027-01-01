// Hands on a gun, solved live: the gun is placed first, both hands go onto it, arms follow by two-bone IK, fingers close as fitted by tools/grips.py.
// Everything here is in body space (T-pose axes, y up, looking along +z); matrices are 3 rows of 4, as in the bone texture.
import { A, U } from './assets.js';
import GRIPS from './grips.json';
import { clamp, damp } from './util.js';

export const ROWS = 32;                                             // people with a gun that can be solved in one frame
const FIN = ['thumb', 'index', 'middle', 'ring', 'pinky'], ID = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0];
const TURN = -.60;                                                  // the chest stands sideways behind a long gun
const FIST = ['Swing', 'Punch', 'PunchL', 'Kick', 'Hoe', 'Water', 'Reap', 'Work', 'Drive', 'Ride', 'Throw'];
const TWO = /^(Idle|Walk|Run|Crouch|Creep|Gun|Rifle|Aim)/;            // in these the left hand may stay on a long gun
let N = 0, row = 0, ix, J, EX, loose, last = null;

// ---------------------------------------------------------------- small mathematics
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], len = (a) => Math.hypot(a[0], a[1], a[2]), unit = (a) => { const l = len(a) || 1e-9; return [a[0] / l, a[1] / l, a[2] / l]; };
const mix3 = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
/** a then placed in b: o = a · b */
function mm(a, b) { const o = new Array(12); for (let r = 0; r < 12; r += 4) { for (let c = 0; c < 4; c++) o[r + c] = a[r] * b[c] + a[r + 1] * b[4 + c] + a[r + 2] * b[8 + c]; o[r + 3] += a[r + 3]; } return o; }
const at = (m, p) => [m[0] * p[0] + m[1] * p[1] + m[2] * p[2] + m[3], m[4] * p[0] + m[5] * p[1] + m[6] * p[2] + m[7], m[8] * p[0] + m[9] * p[1] + m[10] * p[2] + m[11]];
const turnV = (m, p) => [m[0] * p[0] + m[1] * p[1] + m[2] * p[2], m[4] * p[0] + m[5] * p[1] + m[6] * p[2], m[8] * p[0] + m[9] * p[1] + m[10] * p[2]];
const inv = (m) => { const t = [m[3], m[7], m[11]], r = [m[0], m[4], m[8], 0, m[1], m[5], m[9], 0, m[2], m[6], m[10], 0], q = turnV(r, t); r[3] = -q[0]; r[7] = -q[1]; r[11] = -q[2]; return r; };
const put = (m, t) => { const o = m.slice(); o[3] = t[0]; o[7] = t[1]; o[11] = t[2]; return o; };
/** rotation matrix from a rotation vector */
function rv(x, y, z) {
  const a = Math.hypot(x, y, z); if (a < 1e-7) return ID.slice();
  const s = Math.sin(a), c = Math.cos(a), k = 1 - c; x /= a; y /= a; z /= a;
  return [c + x * x * k, x * y * k - z * s, x * z * k + y * s, 0, y * x * k + z * s, c + y * y * k, y * z * k - x * s, 0, z * x * k - y * s, z * y * k + x * s, c + z * z * k, 0];
}
/** the same rotation, about a point, sending it to q */
const about = (r, p, q = p) => put(r, sub(q, turnV(r, p)));
function quat(m) {
  const t = m[0] + m[5] + m[10]; let q;
  if (t > 0) { const s = Math.sqrt(t + 1) * 2; q = [(m[9] - m[6]) / s, (m[2] - m[8]) / s, (m[4] - m[1]) / s, s / 4]; } else if (m[0] > m[5] && m[0] > m[10]) { const s = Math.sqrt(1 + m[0] - m[5] - m[10]) * 2; q = [s / 4, (m[1] + m[4]) / s, (m[2] + m[8]) / s, (m[9] - m[6]) / s]; } else if (m[5] > m[10]) { const s = Math.sqrt(1 + m[5] - m[0] - m[10]) * 2; q = [(m[1] + m[4]) / s, s / 4, (m[6] + m[9]) / s, (m[2] - m[8]) / s]; } else { const s = Math.sqrt(1 + m[10] - m[0] - m[5]) * 2; q = [(m[2] + m[8]) / s, (m[6] + m[9]) / s, s / 4, (m[4] - m[1]) / s]; }
  return q;
}
/** between two placements; p = the point whose path is straight */
function blend(a, b, k, p = [0, 0, 0]) {
  if (k <= 0) return a; if (k >= 1) return b;
  const u = quat(a), v = quat(b), s = u[0] * v[0] + u[1] * v[1] + u[2] * v[2] + u[3] * v[3] < 0 ? -1 : 1, q = u.map((n, i) => n * (1 - k) + v[i] * k * s), l = Math.hypot(...q), [x, y, z, w] = q.map((n) => n / l);
  const r = [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0, 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0, 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0];
  return about(r, p, mix3(at(a, p), at(b, p), k));
}
/** the bones of two frames are mixed number by number: make a real rotation of it again */
function square(m) { const x = unit([m[0], m[4], m[8]]), b = [m[1], m[5], m[9]], y = unit(add(b, x, -dot(b, x))), z = cross(x, y); return [x[0], y[0], z[0], m[3], x[1], y[1], z[1], m[7], x[2], y[2], z[2], m[11]]; }

const bend = (p, n) => unit(add(p, n, -dot(p, n)));
const frame = (v, h) => { const e = unit(v), k = bend(h, e), c = cross(k, e); return [e[0], c[0], k[0], 0, e[1], c[1], k[1], 0, e[2], c[2], k[2], 0]; };
/** Two-bone IK -> [upper, lower] as skin matrices. pole = the side to which the elbow points. */
function limb(s, H, T, pole) {
  const a = J['upperarm_' + s], b = J['lowerarm_' + s], c = J['hand_' + s], u = sub(b, a), l = sub(c, b), p = len(u), q = len(l), v = sub(T, H), d = clamp(len(v), Math.abs(p - q) + .001, (p + q) * .9995), n = unit(v), w = bend(pole, n);
  const k = clamp((p * p + d * d - q * q) / (2 * p * d), -1, 1), K = add(add(H, n, p * k), w, p * Math.sqrt(1 - k * k)), E = add(H, n, d), r = unit(sub(c, a)), h0 = cross(bend([0, 0, -1], r), r), h1 = cross(w, n);
  return [about(mm(frame(sub(K, H), h1), inv(frame(u, h0))), a, H), about(mm(frame(sub(E, K), h1), inv(frame(l, h0))), b, K)];
}

/** Swings the elbow to where the wrist has to bend least, without leaving the natural side by much. */
function easy(s, H, T, pole, M, k) {
  const n = unit(sub(T, H)), w = bend(pole, n), c = cross(n, w), x = s === 'l' ? 1 : -1, h = turnV(M, [x, 0, 0]), to = (a) => add(w.map((v) => v * Math.cos(a)), c, Math.sin(a));
  let m = 0, z = 0;
  for (let i = -5; i <= 5; i++) { const a = i * .2, d = turnV(limb(s, H, T, to(a))[1], [x, 0, 0]), e = Math.exp(-14 * (Math.acos(clamp(dot(d, h), -1, 1)) + .26 * Math.abs(a))); m += a * e; z += e; }
  return to(z > 0 ? m / z * k : 0);
}

// ---------------------------------------------------------------- fingers
/** Three rotation vectors of one finger -> three matrices relative to the hand. */
function finger(out, s, f, V) {
  let m = ID;
  for (let i = 0; i < 3; i++) { m = mm(m, about(rv(V[i * 3], V[i * 3 + 1], V[i * 3 + 2]), EX[`${f}_0${i + 1}_${s}`])); out.push(m); }
}
const lerpV = (a, b, k) => (k <= 0 ? a : k >= 1 ? b : a.map((v, i) => v + (b[i] - v) * k));
/** An open or closed hand that holds nothing special. */
function curled(s, fist) {
  const g = s === 'l' ? -1 : 1, T = GRIPS.ak47.r.thumb, k = fist ? 1 : .45, o = {};
  o.thumb = T.map((v, i) => (i % 3 && s === 'l' ? -v : v) * k);
  [[.28, .40, .22], [.36, .46, .26], [.42, .50, .30], [.48, .54, .32]].forEach((c, i) => { o[FIN[i + 1]] = c.flatMap((v, j) => [0, 0, g * (fist ? [1.05, 1.25, .75][j] : v)]); });
  return o;
}

/** Called once with the clips: adds the fingers and the twist of the forearm to every frame, and free rows for solved bodies. */
export function prepare(info, clips) {
  const n = info.bones.length, src = new Float32Array(clips), all = n + info.extra.length, w = all * 12, o = new Float32Array((info.frames + ROWS) * w);
  J = info.joints; EX = Object.fromEntries(info.extra.map((e) => [e[0], e.slice(2)])); N = all; ix = Object.fromEntries([...info.bones, ...info.extra.map((e) => e[0])].map((b, i) => [b, i]));
  const V = [0, 1].map((f) => ({ l: curled('l', f), r: curled('r', f) })), sets = V.map((c) => { const o = {}; for (const s of ['l', 'r']) { o[s] = []; for (const f of FIN) finger(o[s], s, f, c[s][f]); } return o; });
  loose = V[0].l;
  for (const c in info.clips) {
    const S = sets[+FIST.includes(c)], k = info.clips[c];
    for (let f = k.start; f < k.start + k.frames; f++) {
      const q = f * w; o.set(src.subarray(f * n * 12, (f + 1) * n * 12), q);
      for (const s of ['l', 'r']) {
        const h = o.subarray(q + ix['hand_' + s] * 12, q + ix['hand_' + s] * 12 + 12), e = q + ix['lowerarm_' + s] * 12;
        o.copyWithin(q + ix['twist_' + s] * 12, e, e + 12);
        S[s].forEach((m, i) => o.set(mm(h, m), q + (ix['thumb_01_' + s] + i) * 12));
      }
    }
  }
  return { data: o, width: all * 3, height: info.frames + ROWS };
}
export const begin = () => { row = 0; };

// ---------------------------------------------------------------- the person
const fresh = () => ({ a: 0, two: 1, pitch: 0, pull: 0, kick: 0, load: 0 });
export const armed = (p) => { const w = p.wield?.(); return w && GRIPS[w.id] ? w : null; };
/** Everything moves smoothly into place. */
export function ease(p, dt) {
  const w = armed(p); if (!w) { p.gr = null; return; }
  const g = p.gr ??= fresh(), to = (v, t, r) => (Math.abs(v - t) < .002 ? t : damp(v, t, r, dt)), on = w.aim || w.load > 0;
  g.a = to(g.a, +on, on ? 13 : 7); g.two = to(g.two, +TWO.test(p.clip), 10); g.pitch = to(g.pitch, w.load > 0 ? -.24 : w.pitch, 18); g.load = w.load;
  g.pull = Math.max(0, g.pull - dt * 7); g.kick = Math.max(0, g.kick - dt * 8);
}
/** One shot: gun up at once, trigger back, and it kicks. */
export function shot(p) { const w = armed(p); if (w) p.gr = { ...(p.gr ?? fresh()), a: 1, two: 1, pitch: w.pitch, pull: 1, kick: 1 }; }

const soft = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
/** -> {G: gun in body space, B: all bones, miss: how far the wrists stay from where they should be} */
export function solve(p) {
  const w = armed(p); if (!w) return null;
  const S = GRIPS[w.id], g = p.gr ?? fresh(), D = A.boneData, L = N * 12, f0 = p.frame(p.last, p.lt) * L, f1 = p.frame(p.clip, p.t) * L, k = p.mix, B = new Float32Array(L), long = S.long;
  for (let i = 0; i < L; i++) B[i] = D[f0 + i] + (D[f1 + i] - D[f0 + i]) * k;
  const get = (b) => Array.from(B.subarray(ix[b] * 12, ix[b] * 12 + 12)), set = (b, m) => B.set(m, ix[b] * 12), a = soft(g.a), side = (c) => +c.startsWith('Rifle');
  // the chest turns sideways behind a long gun
  const t = (long ? a * TURN : 0) - TURN * (side(p.last) * (1 - k) + side(p.clip) * k), pivot = at(get('spine_05'), J.spine_05), neck = at(get('spine_05'), J.neck_01);
  const tip = -g.pitch * .38 * a;                                     // and leans back or forward with the aim
  if (Math.abs(t) > .001 || Math.abs(tip) > .001) {
    const R = about(mm(rv(tip, 0, 0), rv(0, t, 0)), pivot);
    for (const b of ['spine_05', ...['l', 'r'].flatMap((s) => ['clavicle_' + s, 'upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, 'twist_' + s])]) set(b, mm(R, get(b)));
    for (const s of ['l', 'r']) for (let i = 0; i < 15; i++) { const o = (ix['thumb_01_' + s] + i) * 12; B.set(mm(R, B.subarray(o, o + 12)), o); }
  }
  const chest = square(get('spine_05')), hands = { l: square(get('hand_l')), r: square(get('hand_r')) };
  // the head comes down to the sights and looks where the gun points
  const nod = rv(-(g.pitch * .55 - (long ? .17 : .05)) * a, 0, (long ? .30 : .04) * a), moved = about(nod, neck, at(chest, J.neck_01));
  for (const [b, q] of [['neck_01', .5], ['neck_02', .8], ['head', 1]]) set(b, mm(blend(about(ID, neck, at(chest, J.neck_01)), moved, q, neck), get(b)));
  // where the gun is
  const inHand = mm(hands.r, inv(S.r.m)), pitch = g.pitch + g.kick * (long ? .035 : .11), P = rv(-pitch, 0, 0), sh = { l: at(get('upperarm_l'), J.upperarm_l), r: at(get('upperarm_r'), J.upperarm_r) };
  let G;
  if (long) {
    const low = mm(chest, put(mm(rv(0, 1.02, 0), rv(.52, 0, 0)), [-.135, 1.165, .205]));
    const pocket = add(sh.r, [.082, .052, .088 - g.kick * .018 + .07 * clamp(-g.pitch, 0, .8)]), up = put(P, sub(pocket, turnV(P, [0, S.butt[0], S.butt[1]])));
    G = blend(blend(inHand, low, soft(g.two)), up, a);
  } else {
    const c = at(chest, [0, 1.43, .02]), up = put(P, add(c, turnV(P, [-.012, .085, .535 - g.kick * .022])));
    G = blend(inHand, up, a, [0, 0, 0]);
  }
  // the left hand: on the gun, or fetching cartridges
  const on = long ? Math.max(soft(g.two), a) : a, PALM = [.085, -.028, 0].map((v, i) => J.hand_l[i] + v);
  const left = () => {
    let m = mm(G, S.l.m);
    if (g.load > 0 && S.mag) {
      const q = g.load, go = (x, y) => soft((q - x) / (y - x)), mag = at(G, [0, S.mag[0], S.mag[1]]), belt = at(chest, [.17, 1.02, .16]), h = at(m, PALM);
      let c = mix3(h, mag, go(0, .18)); c = mix3(c, belt, go(.24, .42)); c = mix3(c, mag, go(.50, .68)); c = mix3(c, h, go(.78, 1));
      m = put(m, add([m[3], m[7], m[11]], sub(c, h)));
    }
    return blend(hands.l, m, on, J.hand_l);
  };
  const reach = .2557 + .2645, use = { r: long ? Math.max(soft(g.two), a) : a, l: on };
  let HL = left(), HR = mm(G, S.r.m), miss = 0, pulled = 0;
  // arms are only so long: first the shoulder comes forward, then the gun comes closer
  for (let i = 0; i < 4; i++) {
    const e = ['l', 'r'].map((s) => { const v = sub(at(s === 'l' ? HL : HR, J['hand_' + s]), sh[s]), d = len(v) - reach * .985 - .035; return d > 0 && use[s] > .01 ? v.map((n) => n / len(v) * d) : [0, 0, 0]; });
    const m = add(e[0], e[1]); if (len(m) < .001) break;
    pulled += len(m); G = put(G, sub([G[3], G[7], G[11]], m)); HL = left(); HR = mm(G, S.r.m);
  }
  for (const s of ['l', 'r']) {
    if (use[s] <= .001) continue;
    const M = s === 'l' ? HL : HR, T = at(M, J['hand_' + s]), x = s === 'l' ? 1 : -1, v = sub(T, sh[s]), over = len(v) - reach * .97, cl = at(get('clavicle_' + s), J['clavicle_' + s]);
    let H = sh[s];
    if (over > 0) {
      const c0 = sub(H, cl), c1 = unit(add(c0, unit(v), Math.min(over * 1.15, .07))).map((n) => n * len(c0)), ax = cross(c0, c1), l = len(ax);
      if (l > 1e-7) { const an = Math.asin(clamp(l / dot(c0, c0), 0, 1)), R = about(rv(ax[0] / l * an, ax[1] / l * an, ax[2] / l * an), cl); set('clavicle_' + s, mm(R, get('clavicle_' + s))); H = at(R, H); }
    }
    const pole = long ? (s === 'r' ? mix3([-.7, -.8, -.5], [-.75, -.8, -.1], a) : [.45, -1, -.1]) : [x * .55, -1, -.1];
    // while the arm leaves its clip, its elbow leaves it too
    const el = at(get('lowerarm_' + s), J['lowerarm_' + s]), was = sub(el, mix3(sh[s], at(hands[s], J['hand_' + s]), .5)), PL = mix3(len(was) > .02 ? unit(was) : unit(pole), unit(pole), use[s]);
    const [u, lo] = limb(s, H, T, easy(s, H, T, PL, M, use[s])), q = quat(mm(inv(lo), M)), tw = 2 * Math.atan2(q[0], q[3]), th = tw > Math.PI ? tw - 2 * Math.PI : tw < -Math.PI ? tw + 2 * Math.PI : tw, e = J['lowerarm_' + s];
    const W = at(lo, J['hand_' + s]); miss = Math.max(miss, len(sub(W, T)));
    set('upperarm_' + s, mm(u, about(rv(th * .12, 0, 0), J['upperarm_' + s]))); set('lowerarm_' + s, mm(lo, about(rv(th * .3, 0, 0), e))); set('twist_' + s, mm(lo, about(rv(th * .68, 0, 0), e))); set('hand_' + s, about(M, J['hand_' + s], W));
  }
  // fingers
  for (const s of ['l', 'r']) {
    const h = get('hand_' + s), F = S[s], k = s === 'l' ? on * (g.load > 0 ? .55 + .45 * Math.abs(g.load * 2 - 1) : 1) : 1, o = []; if (k <= .001) continue;
    for (const f of FIN) finger(o, s, f, s === 'r' && f === 'index' ? lerpV(lerpV(F.off, F.index, a), F.pull, soft(g.pull * 1.6)) : s === 'l' ? lerpV(loose[f], F[f], k) : F[f]);
    o.forEach((m, i) => B.set(mm(h, m), (ix['thumb_01_' + s] + i) * 12));
  }
  return { G, B, miss, pulled };
}

/** World matrix (16 numbers, column by column) of the gun in somebody's hands. */
export function gunAt(p) {
  const s = solve(p); if (!s) return null;
  const m = s.G, c = Math.cos(p.yaw), n = Math.sin(p.yaw), r = (i) => [m[i] * c + m[8 + i] * n, m[4 + i], m[8 + i] * c - m[i] * n, 0], t = r(3);
  const h = p.tall ?? 1;                                              // a tall person holds it higher; the gun keeps its size in the world
  return [...r(0), ...r(1), ...r(2), t[0] * h + p.x, t[1] * h + p.y, t[2] * h + p.z, 1];
}

/** Puts a solved body into a free row of the bone texture -> its number, or -1. */
export function write(p) {
  if (row >= ROWS) return -1;
  const s = solve(p); if (!s) return -1;
  const t = U.uBones.value, n = A.frames + row++, L = N * 12;
  A.boneData.set(s.B, n * L);
  // only this row goes to the graphics card, once the whole texture is there
  if (t !== last) { last = t; t.onUpdate = () => { t.seen = true; }; }
  if (t.seen && !t.updateRanges.some((r) => r.start === n * L)) t.addUpdateRange(n * L, L);
  t.needsUpdate = true;
  return n;
}
