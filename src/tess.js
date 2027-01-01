// Real extra geometry, made on the player's machine: round things get rounder, brick, bark, wood and soil get their relief modelled.
// edges that are still sharp get a small bevel first (the "midpoly" stack of the skill blender-hardsurface-modeling), and every bevel is
// split until it is round enough to the eye. Flat plain faces are left alone, there a triangle more changes nothing. No THREE in here: it runs in a worker (tess.worker.js).
// Two sides of an edge always get the same new points, so the surface never tears.

const D8 = 1 / 127;

/** m: { pos (x y z u v, float), small (12 bytes: normal 3 + ao, colour 4, layer 4), idx, skin?: 8 bytes: 4 bones, 4 weights }  relief: metres per layer  heights: 256 x 256 bytes per layer */
export function tessellate(m, relief, heights, leaf, budget) {
  let nv = m.pos.length / 5, idx = m.idx, cap = Math.max(nv * 2, 1024);
  let P = new Float32Array(cap * 5), S = new Uint8Array(cap * 12), N = new Float32Array(cap * 3);
  P.set(m.pos); S.set(m.small);
  const i8 = new Int8Array(m.small.buffer, m.small.byteOffset, m.small.length);
  for (let i = 0; i < nv; i++) for (let k = 0; k < 3; k++) N[i * 3 + k] = i8[i * 12 + k] * D8;
  let K8 = m.skin ? new Uint8Array(cap * 8) : null; if (K8) K8.set(m.skin);
  const t0 = idx.length / 3, lay = (v) => S[v * 12 + 8], L = pitch();

  /** Edge length for the relief that uses up the budget. */
  function pitch() {
    const A = [];
    for (let t = 0; t < idx.length; t += 3) {
      const a = idx[t], b = idx[t + 1], c = idx[t + 2];
      if (!relief[lay(a)]) continue;
      const ux = P[b * 5] - P[a * 5], uy = P[b * 5 + 1] - P[a * 5 + 1], uz = P[b * 5 + 2] - P[a * 5 + 2], vx = P[c * 5] - P[a * 5], vy = P[c * 5 + 1] - P[a * 5 + 1], vz = P[c * 5 + 2] - P[a * 5 + 2];
      A.push(.5 * Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx));
    }
    const area = A.reduce((s, x) => s + x, 0);
    return Math.min(.6, Math.max(.025, Math.sqrt(area / (.30 * Math.max(1, budget - t0)))));
  }

  /** Number of the place of every vertex: corners in the same spot share it. */
  function weld() {
    let bits = 1; while (bits < nv * 2) bits *= 2;
    const T = new Int32Array(bits).fill(-1), W = new Uint32Array(nv), Q = (v) => Math.round(v * 8192);
    for (let i = 0; i < nv; i++) {
      const x = Q(P[i * 5]), y = Q(P[i * 5 + 1]), z = Q(P[i * 5 + 2]);
      let h = (Math.imul(x, 73856093) ^ Math.imul(y, 19349663) ^ Math.imul(z, 83492791)); h = (h ^ (h >>> 15)) & (bits - 1);
      for (;;) {
        const j = T[h];
        if (j < 0) { T[h] = i; W[i] = i; break; }
        if (Q(P[j * 5]) === x && Q(P[j * 5 + 1]) === y && Q(P[j * 5 + 2]) === z) { W[i] = j; break; }
        h = (h + 1) & (bits - 1);
      }
    }
    return W;
  }

  /** Tells whether the surface really bends along the edge a-b: behind each end it must go on, about as far and in about the same direction.
   *  The big face of a box with rounded edges has bent normals too, but behind its ends comes only the narrow bevel: it has to stay flat. */
  function around(W) {
    const at = new Uint32Array(nv + 1), pairs = idx.length * 2;
    for (let t = 0; t < idx.length; t++) at[W[idx[t]] + 1] += 2;
    for (let i = 0; i < nv; i++) at[i + 1] += at[i];
    const to = new Uint32Array(pairs), o = at.slice();
    for (let t = 0; t < idx.length; t += 3) for (let k = 0; k < 3; k++) { const a = W[idx[t + k]]; to[o[a]++] = W[idx[t + (k + 1) % 3]]; to[o[a]++] = W[idx[t + (k + 2) % 3]]; }
    const on = (a, x, y, z, len) => {                   // x y z: unit vector that points away from the edge
      for (let i = at[a]; i < at[a + 1]; i++) {
        const b = to[i], p = P[b * 5] - P[a * 5], q = P[b * 5 + 1] - P[a * 5 + 1], r = P[b * 5 + 2] - P[a * 5 + 2], l = Math.hypot(p, q, r);
        if (l > len * .3 && p * x + q * y + r * z > .6 * l) return true;
      }
      return false;
    };
    return (a, b, x, y, z, len) => on(a, -x / len, -y / len, -z / len, len) && on(b, x / len, y / len, z / len, len);
  }

  /** Bones of a new point: those of both ends, the four strongest. */
  function blend(v, a, b) {
    const M = new Map();
    for (const q of [a, b]) for (let k = 0; k < 4; k++) { const w = K8[q * 8 + 4 + k]; if (w) M.set(K8[q * 8 + k], (M.get(K8[q * 8 + k]) ?? 0) + w); }
    const L = [...M].sort((x, y) => y[1] - x[1]).slice(0, 4), s = L.reduce((q, x) => q + x[1], 0) || 1; let left = 255;
    for (let k = 3; k >= 0; k--) { const w = k ? Math.round((L[k]?.[1] ?? 0) / s * 255) : left; K8[v * 8 + k] = L[k]?.[0] ?? 0; K8[v * 8 + 4 + k] = w; left -= w; }
  }

  /** Cuts the sharp outer edges: the faces beside one draw back a little, a strip joins them, and where three or more meet a small cap. */
  function bevel() {
    const W = weld(), nt = idx.length / 3, F = new Float32Array(nt * 3), E = new Map(), at = (v, k) => P[v * 5 + k];
    for (let t = 0; t < nt; t++) {
      const [a, b, c] = [idx[t * 3], idx[t * 3 + 1], idx[t * 3 + 2]];
      const ux = at(b, 0) - at(a, 0), uy = at(b, 1) - at(a, 1), uz = at(b, 2) - at(a, 2), vx = at(c, 0) - at(a, 0), vy = at(c, 1) - at(a, 1), vz = at(c, 2) - at(a, 2);
      const x = uy * vz - uz * vy, y = uz * vx - ux * vz, z = ux * vy - uy * vx, l = Math.hypot(x, y, z);
      if (l > 1e-10) { F[t * 3] = x / l; F[t * 3 + 1] = y / l; F[t * 3 + 2] = z / l; }
      for (let k = 0; k < 3; k++) { const p = W[idx[t * 3 + k]], q = W[idx[t * 3 + (k + 1) % 3]]; if (p === q) continue; const key = p < q ? p * 67108864 + q : q * 67108864 + p, e = E.get(key); if (e) e.push(t * 3 + k); else E.set(key, [t * 3 + k]); }
    }
    const next = (h) => (h % 3 === 2 ? h - 2 : h + 1), prev = (h) => (h % 3 ? h - 1 : h + 2), dist = (a, b) => Math.hypot(at(a, 0) - at(b, 0), at(a, 1) - at(b, 1), at(a, 2) - at(b, 2));
    const dot = (s, t) => F[s * 3] * F[t * 3] + F[s * 3 + 1] * F[t * 3 + 1] + F[s * 3 + 2] * F[t * 3 + 2], off = (t, v, o) => F[t * 3] * (at(v, 0) - at(o, 0)) + F[t * 3 + 1] * (at(v, 1) - at(o, 1)) + F[t * 3 + 2] * (at(v, 2) - at(o, 2));
    const lock = new Uint8Array(nv), R = new Float32Array(nv).fill(1), sharp = [], U = Uint32Array.from({ length: nt * 3 }, (_, i) => i), of = (i) => { while (U[i] !== i) i = U[i] = U[U[i]]; return i; };
    const join = [];
    for (const e of E.values()) {
      const h = e[0], a = idx[h], b = idx[next(h)];
      if (e.length !== 2 || W[idx[e[1]]] !== W[b]) { lock[W[a]] = lock[W[b]] = 1; continue; }
      const g = e[1], s = Math.floor(h / 3), t = Math.floor(g / 3), d = dot(s, t), l = dist(a, b), c = idx[prev(g)];
      const r = d > .53 || d < -.75 || l < .02 || leaf[lay(a)] || lay(a) !== lay(idx[g]) || off(s, c, a) > -1e-5 ? 0 : Math.min(.006 + .5 * (relief[lay(a)] ?? 0), l * .25, dist(a, c) * .3, dist(b, c) * .3, dist(a, idx[prev(h)]) * .3, dist(b, idx[prev(h)]) * .3);
      if (r > .0009) sharp.push([h, g, l, r]); else join.push([h, next(g)], [next(h), g]);
    }
    for (let least = .02; sharp.length * 20 > budget * .4 && least < 2; least *= 1.5) for (let i = sharp.length - 1; i >= 0; i--) if (sharp[i][2] < least) { const [h, g] = sharp[i]; join.push([h, next(g)], [next(h), g]); sharp[i] = sharp[sharp.length - 1]; sharp.pop(); }
    if (!sharp.length) return;
    for (const [i, j] of join) U[of(i)] = of(j);                                             // corners at one place that stay together: a fan
    const fan = new Map(), edges = new Map(), put = (h, x, y, z) => { const f = of(h); let o = fan.get(f); if (!o) fan.set(f, o = { v: W[idx[h]], p: [], n: Math.floor(h / 3), ix: new Set() }); o.p.push([x, y, z]); return o; };
    const inner = (h) => { const t = Math.floor(h / 3) * 3, a = idx[h], b = idx[next(h)], l = dist(a, b) || 1, x = (at(b, 0) - at(a, 0)) / l, y = (at(b, 1) - at(a, 1)) / l, z = (at(b, 2) - at(a, 2)) / l; return [F[t + 1] * z - F[t + 2] * y, F[t + 2] * x - F[t] * z, F[t] * y - F[t + 1] * x]; };
    for (const q of sharp) {
      const [h, g, , r] = q;
      for (const k of [h, g]) { const i = inner(k); put(k, ...i); put(next(k), ...i); }
      for (const k of [h, next(h)]) { const w = W[idx[k]]; R[w] = Math.min(R[w], r); let L = edges.get(w); if (!L) edges.set(w, L = []); L.push(k === h ? [of(h), of(next(g))] : [of(next(h)), of(g)]); }
    }
    const whose = new Int32Array(nv).fill(-1), round = new Map();
    for (let h = 0; h < nt * 3; h++) {
      const w = W[idx[h]]; if (!edges.has(w)) continue;
      const f = of(h), o = fan.get(f), t = Math.floor(h / 3);
      if (!o) { lock[w] = 1; continue; }
      if (F[t * 3] || F[t * 3 + 1] || F[t * 3 + 2]) { if (dot(t, o.n) < .99) lock[w] = 1; }
      if (whose[idx[h]] >= 0 && whose[idx[h]] !== f) lock[w] = 1;
      whose[idx[h]] = f; o.ix.add(idx[h]); let L = round.get(w); if (!L) round.set(w, L = []); L.push(t);
    }
    for (const [w, L] of edges) if (L.length < 2 || R[w] === 1) lock[w] = 1;
    for (const o of fan.values()) {
      if (o.p.length !== 2) { lock[o.v] = 1; continue; }
      const [a, b] = o.p, c = a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
      if (c < -.6) { lock[o.v] = 1; continue; }
      o.o = [0, 1, 2].map((k) => (a[k] + b[k]) / (1 + c));
    }
    for (const w of edges.keys()) if (lock[w]) R[w] = 0;
    // never so far that a triangle turns over
    const old = P.slice(0, nv * 5), place = () => { for (const o of fan.values()) for (const i of o.ix) for (let k = 0; k < 3; k++) P[i * 5 + k] = old[i * 5 + k] + (o.o ? o.o[k] * R[o.v] : 0); };
    const cross = (Q, t) => { const a = idx[t * 3] * 5, b = idx[t * 3 + 1] * 5, c = idx[t * 3 + 2] * 5, ux = Q[b] - Q[a], uy = Q[b + 1] - Q[a + 1], uz = Q[b + 2] - Q[a + 2], vx = Q[c] - Q[a], vy = Q[c + 1] - Q[a + 1], vz = Q[c + 2] - Q[a + 2]; return F[t * 3] * (uy * vz - uz * vy) + F[t * 3 + 1] * (uz * vx - ux * vz) + F[t * 3 + 2] * (ux * vy - uy * vx); };
    const near = new Set([...round.values()].flat());
    for (let k = 0; k < 6; k++) { place(); let bad = 0; for (const t of near) { const s = cross(old, t); if (s > 1e-10 && cross(P, t) < s * .15) { bad++; for (let j = 0; j < 3; j++) { const w = W[idx[t * 3 + j]]; if (edges.has(w)) R[w] = k < 3 ? R[w] * .5 : 0; } } } if (!bad) break; if (k === 5) { R.fill(0); place(); } }
    const add = [], twin = (v, from) => { more(); const i = nv++; for (let k = 0; k < 5; k++) P[i * 5 + k] = P[(k < 3 ? v : from) * 5 + k]; for (let k = 0; k < 12; k++) S[i * 12 + k] = S[(k < 3 ? v : from) * 12 + k]; for (let k = 0; k < 3; k++) N[i * 3 + k] = N[v * 3 + k]; return i; };
    for (const [h, g] of sharp) {
      const a = idx[h], b = idx[next(h)], x = idx[g], y = idx[next(g)], ra = R[W[a]], rb = R[W[b]];
      if (!ra && !rb) continue;
      const y1 = ra ? twin(y, a) : -1, x1 = rb ? twin(x, b) : -1;
      if (ra && rb) add.push(b, a, y1, b, y1, x1); else if (ra) add.push(b, a, y1); else add.push(b, a, x1);
    }
    for (const [w, L] of edges) {
      if (!R[w] || L.length < 3) continue;
      const ring = [L[0][0], L[0][1]], left = L.slice(1);                                     // from fan to fan over the cut edges
      while (left.length) { const i = left.findIndex((q) => q.includes(ring[ring.length - 1])); if (i < 0) break; const [q] = left.splice(i, 1), z = q[0] === ring[ring.length - 1] ? q[1] : q[0]; if (z === ring[0]) break; ring.push(z); }
      const V = ring.map((f) => [...fan.get(f).ix][0]), T = V.map((v) => twin(v, V[0])), n = [0, 1, 2].map((k) => V.reduce((s, v) => s + N[v * 3 + k], 0));
      for (let i = 1; i + 1 < T.length; i++) {
        const [a, b, c] = [T[0], T[i], T[i + 1]], u = [0, 1, 2].map((k) => at(b, k) - at(a, k)), v = [0, 1, 2].map((k) => at(c, k) - at(a, k));
        if (n[0] * (u[1] * v[2] - u[2] * v[1]) + n[1] * (u[2] * v[0] - u[0] * v[2]) + n[2] * (u[0] * v[1] - u[1] * v[0]) > 0) add.push(a, b, c); else add.push(a, c, b);
      }
    }
    const all = new Uint32Array(idx.length + add.length); all.set(idx); all.set(add, idx.length); idx = all;
  }

  const more = () => {
    if (nv < cap) return;
    cap *= 2;
    const p = new Float32Array(cap * 5), s = new Uint8Array(cap * 12), n = new Float32Array(cap * 3);
    p.set(P); s.set(S); n.set(N); P = p; S = s; N = n;
    if (K8) { const k = new Uint8Array(cap * 8); k.set(K8); K8 = k; }
  };

  { const W = weld(); for (let i = 0; i < nv; i++) for (let k = 0; k < 3; k++) P[i * 5 + k] = P[W[i] * 5 + k]; }      // exactly the same place, so that all halves meet too
  if (!K8) bevel();
  const EPS = (() => { const a = [1e9, 1e9, 1e9], b = [-1e9, -1e9, -1e9]; for (let i = 0; i < nv; i++) for (let k = 0; k < 3; k++) { a[k] = Math.min(a[k], P[i * 5 + k]); b[k] = Math.max(b[k], P[i * 5 + k]); } return Math.min(.0006, Math.max(.00012, Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) / 4000)); })();      // metres a curve may be off

  for (let pass = 0; pass < 7 && idx.length / 3 < budget; pass++) {
    const W = weld(), nt = idx.length / 3, goes = around(W);
    // every edge once: [split?, bulge xyz, normal sets seen]
    let bits = 1; while (bits < nt * 4) bits *= 2;
    const K = new Float64Array(bits).fill(-1), slot = new Uint32Array(bits), E = new Uint32Array(nt * 3), split = [], bulge = [], seen = [], bends = [];
    let any = 0;
    for (let t = 0; t < nt * 3; t++) {
      let a = idx[t], b = idx[t % 3 === 2 ? t - 2 : t + 1], wa = W[a], wb = W[b];
      if (wa > wb) { [a, b] = [b, a]; [wa, wb] = [wb, wa]; }
      const key = wa * 67108864 + wb;
      let h = Math.imul(wa, 2654435761) ^ Math.imul(wb, 1597334677); h = (h ^ (h >>> 13)) & (bits - 1);
      while (K[h] >= 0 && K[h] !== key) h = (h + 1) & (bits - 1);
      let e;
      if (K[h] < 0) { K[h] = key; e = slot[h] = split.length; split.push(0); bulge.push(0, 0, 0); seen.push(null); bends.push(-1); } else e = slot[h];
      E[t] = e;
      const n1 = a * 3, n2 = b * 3, l = lay(idx[t]);
      if (leaf[l] || wa === wb) continue;
      const dx = P[b * 5] - P[a * 5], dy = P[b * 5 + 1] - P[a * 5 + 1], dz = P[b * 5 + 2] - P[a * 5 + 2], len = Math.hypot(dx, dy, dz);
      const c = N[n1] * N[n2] + N[n1 + 1] * N[n2 + 1] + N[n1 + 2] * N[n2 + 2], old = seen[e];
      const bent = c < .998 && c > (len < .06 ? -.3 : .2) && len * Math.acos(c) > 8 * EPS && (bends[e] < 0 ? bends[e] = +goes(wa, wb, dx, dy, dz, len) : bends[e]);
      if ((relief[l] && len > L * 1.4) || bent) { if (!split[e]) any++; split[e] = 1; }
      if (!bent) continue;
      if (old && old.some((q) => q[0] * N[n1] + q[1] * N[n1 + 1] + q[2] * N[n1 + 2] > .98 && q[3] * N[n2] + q[4] * N[n2 + 1] + q[5] * N[n2 + 2] > .98)) continue;
      (seen[e] ??= []).push([N[n1], N[n1 + 1], N[n1 + 2], N[n2], N[n2 + 1], N[n2 + 2]]);
      const w1 = (dx * N[n1] + dy * N[n1 + 1] + dz * N[n1 + 2]) / 8, w2 = -(dx * N[n2] + dy * N[n2 + 1] + dz * N[n2 + 2]) / 8;
      if (w1 * w2 < 0 || Math.abs(w1) + Math.abs(w2) > len * (c < .6 ? .2 : .12)) continue;            // an S-bend or a wild normal: stay on the straight line
      for (let k = 0; k < 3; k++) bulge[e * 3 + k] -= w1 * N[n1 + k] + w2 * N[n2 + k];
    }
    if (!any) break;
    const out = [], mid = new Map();
    const half = (t, a, b) => {
      const e = E[t];
      if (!split[e]) return -1;
      const key = a < b ? a * 67108864 + b : b * 67108864 + a;
      let v = mid.get(key);
      if (v !== undefined) return v;
      more();
      v = nv++;
      for (let k = 0; k < 5; k++) P[v * 5 + k] = (P[a * 5 + k] + P[b * 5 + k]) / 2 + (k < 3 ? bulge[e * 3 + k] : 0);
      for (let k = 0; k < 12; k++) S[v * 12 + k] = k > 3 && k < 7 ? (S[a * 12 + k] + S[b * 12 + k]) >> 1 : S[a * 12 + k];
      const x = N[a * 3] + N[b * 3], y = N[a * 3 + 1] + N[b * 3 + 1], z = N[a * 3 + 2] + N[b * 3 + 2], q = 1 / (Math.hypot(x, y, z) || 1);
      N[v * 3] = x * q; N[v * 3 + 1] = y * q; N[v * 3 + 2] = z * q;
      const s = (o) => (S[o * 12 + 3] << 24) >> 24; S[v * 12 + 3] = (s(a) + s(b)) >> 1;
      if (K8) blend(v, a, b);
      mid.set(key, v);
      return v;
    };
    for (let t = 0; t < nt * 3; t += 3) {
      const a = idx[t], b = idx[t + 1], c = idx[t + 2], x = half(t, a, b), y = half(t + 1, b, c), z = half(t + 2, c, a), n = (x >= 0) + (y >= 0) + (z >= 0);
      if (n === 0) out.push(a, b, c);
      else if (n === 3) out.push(a, x, z, x, b, y, z, y, c, x, y, z);
      else if (n === 1) { if (x >= 0) out.push(a, x, c, x, b, c); else if (y >= 0) out.push(b, y, a, y, c, a); else out.push(c, z, b, z, a, b); }
      else if (x < 0) out.push(c, z, y, z, a, b, z, b, y);
      else if (y < 0) out.push(a, x, z, x, b, c, x, c, z);
      else out.push(b, y, x, y, c, a, y, a, x);
    }
    idx = Uint32Array.from(out);
  }

  // relief: only where the surface is smooth and closed round the point; hard edges and rims stay where they are
  if (heights) {
    const W = weld(), fix = new Uint8Array(nv), sum = new Float32Array(nv), cnt = new Uint16Array(nv), rim = new Map();
    for (let i = 0; i < nv; i++) { const w = W[i]; if (N[i * 3] * N[w * 3] + N[i * 3 + 1] * N[w * 3 + 1] + N[i * 3 + 2] * N[w * 3 + 2] < .97 || lay(i) !== lay(w)) fix[w] = 1; }
    for (let t = 0; t < idx.length; t++) { const l = lay(idx[t]); if (!relief[l]) { fix[W[idx[t]]] = 1; continue; } const a = W[idx[t]], b = W[idx[t % 3 === 2 ? t - 2 : t + 1]], k = a < b ? a * 67108864 + b : b * 67108864 + a; if (rim.has(k)) rim.set(k, 2); else rim.set(k, 1); }
    for (const [k, n] of rim) if (n === 1) { fix[Math.floor(k / 67108864)] = 1; fix[k % 67108864] = 1; }
    for (let i = 0; i < nv; i++) {
      const r = relief[lay(i)];
      if (!r || fix[W[i]]) continue;
      const u = P[i * 5 + 3], v = P[i * 5 + 4], x = Math.floor((u - Math.floor(u)) * 256) & 255, y = Math.floor((v - Math.floor(v)) * 256) & 255;
      sum[W[i]] += (heights[lay(i) * 65536 + y * 256 + x] / 255 - .6) * r; cnt[W[i]]++;
    }
    for (let i = 0; i < nv; i++) { const w = W[i]; if (cnt[w]) { const d = sum[w] / cnt[w]; for (let k = 0; k < 3; k++) P[i * 5 + k] += N[w * 3 + k] * d; } }
  }
  const small = S.slice(0, nv * 12), s8 = new Int8Array(small.buffer);
  for (let i = 0; i < nv; i++) for (let k = 0; k < 3; k++) s8[i * 12 + k] = Math.round(N[i * 3 + k] * 127);
  return { pos: P.slice(0, nv * 5), small, idx, skin: K8?.slice(0, nv * 8), before: t0, after: idx.length / 3, pitch: L };
}
