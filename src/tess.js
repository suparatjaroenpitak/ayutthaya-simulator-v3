// Real extra geometry, made on the player's machine: round things get rounder, brick, bark, wood and soil get their relief modelled.
// Flat plain faces are left alone, there a triangle more changes nothing. No THREE in here: it runs in a worker (tess.worker.js).
// Two sides of an edge always get the same new points, so the surface never tears.

const D8 = 1 / 127;

/** m: { pos (x y z u v, float), small (12 bytes: normal 3 + ao, colour 4, layer 4), idx, max }  relief: metres per layer  heights: 256 x 256 bytes per layer */
export function tessellate(m, relief, heights, leaf, budget) {
  let nv = m.pos.length / 5, idx = m.idx, cap = Math.max(nv * 2, 1024);
  let P = new Float32Array(cap * 5), S = new Uint8Array(cap * 12), N = new Float32Array(cap * 3);
  P.set(m.pos); S.set(m.small);
  const i8 = new Int8Array(m.small.buffer, m.small.byteOffset, m.small.length);
  for (let i = 0; i < nv; i++) for (let k = 0; k < 3; k++) N[i * 3 + k] = i8[i * 12 + k] * D8;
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

  const more = () => {
    if (nv < cap) return;
    cap *= 2;
    const p = new Float32Array(cap * 5), s = new Uint8Array(cap * 12), n = new Float32Array(cap * 3);
    p.set(P); s.set(S); n.set(N); P = p; S = s; N = n;
  };

  { const W = weld(); for (let i = 0; i < nv; i++) for (let k = 0; k < 3; k++) P[i * 5 + k] = P[W[i] * 5 + k]; }      // exactly the same place, so that all halves meet too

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
      const bent = c < .995 && c > .2 && len > .006 && (bends[e] < 0 ? bends[e] = +goes(wa, wb, dx, dy, dz, len) : bends[e]);
      if ((relief[l] && len > L * 1.4) || bent) { if (!split[e]) any++; split[e] = 1; }
      if (!bent) continue;
      if (old && old.some((q) => q[0] * N[n1] + q[1] * N[n1 + 1] + q[2] * N[n1 + 2] > .98 && q[3] * N[n2] + q[4] * N[n2 + 1] + q[5] * N[n2 + 2] > .98)) continue;
      (seen[e] ??= []).push([N[n1], N[n1 + 1], N[n1 + 2], N[n2], N[n2 + 1], N[n2 + 2]]);
      const w1 = (dx * N[n1] + dy * N[n1 + 1] + dz * N[n1 + 2]) / 8, w2 = -(dx * N[n2] + dy * N[n2 + 1] + dz * N[n2 + 2]) / 8;
      if (w1 * w2 < 0 || Math.abs(w1) + Math.abs(w2) > len * .12) continue;            // an S-bend or a wild normal: stay on the straight line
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
  return { pos: P.slice(0, nv * 5), small, idx, before: t0, after: idx.length / 3, pitch: L };
}
