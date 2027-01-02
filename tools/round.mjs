// Chamfers that shade like rounded edges: the "midpoly" stack of the skill blender-hardsurface-modeling (bevel, then weighted normals),
// done on the finished packs. Every box, frame, panel and machine part has its edges cut at 45 degrees, but each cut had a hard line on
// both sides. Here the cut shares its normals with the big faces beside it: these stay flat, the cut turns from one to the other.
// No point and no triangle is added or moved, so lists of triangles made from the packs (hold.json, lean.json) stay valid.
// Running it again changes nothing. Usage: node tools/round.mjs [pack ...]      after make_world.py / make_people.py, before lean.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { execFileSync } from 'node:child_process';

const dir = new URL('../public/assets/', import.meta.url), SETS = ['buildings', 'houses', 'things', 'props', 'vehicles', 'farm', 'arms', 'trees', 'people'];
const layers = JSON.parse(readFileSync(new URL('layers.json', dir))).map((l) => l.name), soft = layers.map((n) => ['Leaf', 'Palm', 'Grass', 'Flower', 'Blade', 'Window', 'Feather'].includes(n));
const NARROW = .035, FROM = Math.cos(58 / 57.2958), TO = Math.cos(30 / 57.2958);           // metres; angle between cut and face

/** m: { n: points, pos(i, k), lay(i), nor(i) -> array, ix: triangles } -> Map(point -> new normal) */
export function weighted(m) {
  const { n, pos, lay, ix } = m, nt = ix.length / 3, at = new Map(), w = new Uint32Array(n);
  for (let i = 0; i < n; i++) { const k = `${Math.round(pos(i, 0) * 8192)},${Math.round(pos(i, 1) * 8192)},${Math.round(pos(i, 2) * 8192)}`, j = at.get(k); if (j === undefined) at.set(k, w[i] = i); else w[i] = j; }
  const N = new Float64Array(nt * 3), A = new Float64Array(nt), E = new Map(), set = (k) => { const P = Uint32Array.from({ length: k }, (_, i) => i); P.of = (i) => { while (P[i] !== i) i = P[i] = P[P[i]]; return i; }; return P; };
  for (let t = 0; t < nt; t++) {
    const [a, b, c] = [ix[t * 3], ix[t * 3 + 1], ix[t * 3 + 2]], u = [0, 1, 2].map((k) => pos(b, k) - pos(a, k)), v = [0, 1, 2].map((k) => pos(c, k) - pos(a, k));
    const g = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...g);
    if (l < 1e-9 || soft[lay(a)]) continue;
    A[t] = l / 2; for (let k = 0; k < 3; k++) N[t * 3 + k] = g[k] / l;
    for (let k = 0; k < 3; k++) { const x = w[ix[t * 3 + k]], y = w[ix[t * 3 + (k + 1) % 3]]; if (x === y) continue; const q = x < y ? x * 4194304 + y : y * 4194304 + x, e = E.get(q); if (e) e.push(t * 3 + k); else E.set(q, [t * 3 + k]); }
  }
  const face = set(nt), turn = set(n), hit = new Uint8Array(n), cut = [], inner = [], P = (i) => [pos(i, 0), pos(i, 1), pos(i, 2)];
  for (const e of E.values()) {
    if (e.length !== 2) continue;
    const [p, q] = e, s = Math.floor(p / 3), t = Math.floor(q / 3), d = N[s * 3] * N[t * 3] + N[s * 3 + 1] * N[t * 3 + 1] + N[s * 3 + 2] * N[t * 3 + 2];
    const a = ix[p], b = ix[s * 3 + (p + 1) % 3], x = ix[q], y = ix[t * 3 + (q + 1) % 3];
    if (w[a] !== w[y] || w[b] !== w[x]) continue;                                             // turned against each other
    if (d > .9998) { face[face.of(s)] = face.of(t); continue; }
        const mine = d >= FROM && lay(a) === lay(x);
    const A0 = P(a), B0 = P(b), C = P(ix[t * 3 + (q + 2) % 3]), len = Math.hypot(...A0.map((v, k) => v - B0[k]));
    if (A0.reduce((r, v, k) => r + (C[k] - v) * N[s * 3 + k], 0) > 0) { if (d < .94) inner.push([s, len], [t, len]); continue; }              // an inner corner stays sharp
    if (!mine) continue;
    const hs = A[s] * 2 / len, ht = A[t] * 2 / len, lo = Math.min(hs, ht), hi = Math.max(hs, ht);
    // a cut is much narrower than the face beside it; the sides of a thin eight-sided rod are all alike; the ribs of a grip are neither
    if (d > TO || (lo < NARROW && (lo < hi * .45 || (lo > hi * .97 && Math.abs(d - Math.SQRT1_2) < .01)))) cut.push([a, y, b, x, d <= TO, hs < ht ? s : t, len]);
  }
  // a cut falls away on both sides; the flank of a rib or a step has an inner corner at its foot and keeps its hard line
  const foot = new Map(); for (const [t, l] of inner) { const f = face.of(t); foot.set(f, Math.max(foot.get(f) ?? 0, l)); }
  for (const [a, y, b, x, c, t, l] of cut) if (!c || (foot.get(face.of(t)) ?? 0) < l * .5) for (const [i, j] of [[a, y], [b, x]]) if (c) { turn[turn.of(i)] = turn.of(j); hit[i] = hit[j] = 1; } else if (near(m.nor(i), m.nor(j))) turn[turn.of(i)] = turn.of(j);
  const F = new Float64Array(nt), G = new Map();
  for (let t = 0; t < nt; t++) F[face.of(t)] += A[t];
  const live = new Set(); for (let i = 0; i < n; i++) if (hit[i]) live.add(turn.of(i));
  for (let t = 0; t < nt; t++) if (A[t]) for (let k = 0; k < 3; k++) { const r = turn.of(ix[t * 3 + k]); if (!live.has(r)) continue; let g = G.get(r); if (!g) G.set(r, g = new Map()); g.set(face.of(t), t); }
  const sum = new Map(), out = new Map();
  for (const [r, g] of G) { const s = [0, 0, 0]; for (const [f, t] of g) for (let k = 0; k < 3; k++) s[k] += N[t * 3 + k] * F[f] * F[f]; const l = Math.hypot(...s); if (l > 0) sum.set(r, s.map((v) => v / l)); }
  for (let i = 0; i < n; i++) { const s = sum.get(turn.of(i)); if (s) out.set(i, s); }
  return out;
}
const near = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2] > .985;

if (process.argv[1]?.endsWith('round.mjs')) for (const s of process.argv.length > 2 ? process.argv.slice(2) : SETS.flatMap((s) => [s, 'u_' + s])) {
  const info = JSON.parse(readFileSync(new URL(s + '.json', dir))), f = new URL(s + '.pack', dir), raw = readFileSync(f), b = raw[0] === 0x1f && raw[1] === 0x8b ? gunzipSync(raw) : Buffer.from(raw), nv = info.vertices, t0 = Date.now();
  const D = new DataView(b.buffer, b.byteOffset, b.length), id = (i) => D.getUint32(nv * 32 + i * 4, true); let all = 0, moved = 0;
  for (const m of Object.values(info.models)) {
    const R = new Map(), add = (r) => { if (!r?.[3]) return; const k = r[0] + ',' + r[1], o = R.get(k); if (!o) R.set(k, [r[0], r[1], [[r[2], r[3]]]]); else if (!o[2].some(([i, c]) => r[2] >= i && r[2] + r[3] <= i + c)) o[2].push([r[2], r[3]]); };
    if (info.bones) m.hold?.forEach(add); else { m.lod.forEach(add); add(m.in); m.chunks?.forEach(add); }          // the sculpted bodies are smooth already
    for (const [v0, n, L] of R.values()) {
      const ix = new Uint32Array(L.reduce((q, r) => q + r[1], 0)); let o = 0; for (const [i, c] of L) for (let k = 0; k < c; k++) ix[o++] = id(i + k);
      const W = weighted({ n, ix, pos: (i, k) => D.getFloat32((v0 + i) * 32 + k * 4, true), lay: (i) => b[(v0 + i) * 32 + 28], nor: (i) => [0, 1, 2].map((k) => D.getInt8((v0 + i) * 32 + 20 + k) / 127) });
      for (const [i, q] of W) { const c = [0, 1, 2].map((k) => D.getInt8((v0 + i) * 32 + 20 + k) / 127); if (c[0] * q[0] + c[1] * q[1] + c[2] * q[2] < .99) moved++; for (let k = 0; k < 3; k++) D.setInt8((v0 + i) * 32 + 20 + k, Math.round(q[k] * 127)); }
      all += n;
    }
  }
  const z = execFileSync('gzip', ['-9n'], { input: b, maxBuffer: 1e9 });           // packs smaller than the one inside node
  writeFileSync(f, z);
  console.log(s.padEnd(12), `${moved} of ${all} normals turned, ${(raw.length / 1e6).toFixed(1)} -> ${(z.length / 1e6).toFixed(1)} MB, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
