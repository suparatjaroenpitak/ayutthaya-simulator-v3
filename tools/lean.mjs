// The light set for phones: the same models with fewer triangles, made from the packs of the game with meshoptimizer.
// Every level may differ from the original by about one pixel of a phone at the distance where it is drawn. Mostly only
// new lists of triangles are stored: they use the points that the game has loaded already. One level has points of its own,
// as each face needs its own normal: "far" (houses and trees, from which the game builds whole
// blocks of the distant city in one piece, see blocks() in world.js).
// Usage: node tools/lean.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { gunzipSync, gzipSync } from 'node:zlib';
import { MeshoptSimplifier as S } from 'meshoptimizer';

await S.ready;
const dir = new URL('../public/assets/', import.meta.url), load = (f) => { const b = readFileSync(new URL(f, dir)); return b[0] === 0x1f && b[1] === 0x8b ? gunzipSync(b) : b; };
// metres a surface may move, per level: near, middle, far
const ERR = { building: [.03, .09, .2], temple: [.03, .1, .25], ruin: [.03, .1, .25], tree: [.02, .06, .2], pole: [.012, .05, .12], prop: [.008, .025, .08], prop0: [.02, .06, .15], tool: [.003, .012, .04], small: [.005, .02, .05], plant: [.02, .05, .12], crop: [.02, .05, .12], part: [.008, .03, .07], vehicle: [.012, .05, .12], glass: [.01, .03, .05], person: [.005, .02] };
const FAR = { building: .5, tree: .6 }, MOST = { building: 90, tree: 24 };
const WIN = JSON.parse(readFileSync(new URL('layers.json', dir))).findIndex((l) => l.name === 'Window');
const models = {}, IX = [], FV = [];
let ni = 0, fv = 0, was = [0, 0, 0, 0], now = [0, 0, 0, 0];

/** One range of a pack as its own little mesh. */
function piece(P, [v0, nv, i0, c]) {
  const pos = new Float32Array(nv * 3), at = new Float32Array(nv * 7), lock = new Uint8Array(nv), ix = new Uint32Array(c);
  for (let i = 0; i < nv; i++) {
    const o = (v0 + i) * 32;
    for (let k = 0; k < 3; k++) { pos[i * 3 + k] = P.v.getFloat32(o + k * 4, true); at[i * 7 + k] = P.v.getInt8(o + 20 + k) / 127; at[i * 7 + 3 + k] = P.v.getUint8(o + 24 + k) / 255; }
    at[i * 7 + 6] = P.v.getUint8(o + 28);                                   // the material: never mixed
  }
  for (let i = 0; i < c; i++) ix[i] = P.v.getUint32(P.nv * 32 + (i0 + i) * 4, true);
  return { pos, at, ix, lock };
}
const area = (g, q) => { let s = 0; for (let i = 0; i < q.length; i += 3) { const [a, b, c] = [q[i], q[i + 1], q[i + 2]].map((v) => v * 3), P = g.pos, u = [0, 1, 2].map((k) => P[b + k] - P[a + k]), v = [0, 1, 2].map((k) => P[c + k] - P[a + k]); s += Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]); } return s; };
function lighter(g, err, skinned, keep = .84) {
  const least = Math.min(g.ix.length, Math.max(72, g.ix.length * .04)), w = Math.min(.5, err * 2), full = area(g, g.ix);
  for (let e = err; e > 1e-4; e *= .6) {                                       // thin things like a bicycle must not vanish
    const [r] = S.simplifyWithAttributes(g.ix, g.pos, 3, g.at, 7, [w, w, w, w * .6, w * .6, w * .6, e * 3], g.lock, 0, e, ['ErrorAbsolute', ...(skinned ? [] : ['Prune']), 'Permissive']);
    if (r.length >= least && (skinned || area(g, r) > full * keep)) return r;             // nor may a straw hat lose half of its brim
  }
  return g.ix;
}

/** Triangles without the windows. */
const plain = (g, q) => { const L = []; for (let i = 0; i < q.length; i += 3) if (Math.round(g.at[q[i] * 7 + 6]) !== WIN) L.push(q[i], q[i + 1], q[i + 2]); return L; };
/** Windows are what makes a far wall a house: the panes of the second level that look outwards, the biggest first. */
function panes(P, m, most) {
  const g = piece(P, m.lod[1]), W = [], cx = (m.min[0] + m.max[0]) / 2, cz = (m.min[2] + m.max[2]) / 2;
  for (let i = 0; i < g.ix.length; i += 3) {
    const t = [...g.ix.slice(i, i + 3)]; if (Math.round(g.at[t[0] * 7 + 6]) !== WIN) continue;
    const p = t.map((v) => [0, 1, 2].map((k) => g.pos[v * 3 + k])), u = p[1].map((x, k) => x - p[0][k]), v = p[2].map((x, k) => x - p[0][k]), a = Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]);
    const nx = g.at[t[0] * 7], nz = g.at[t[0] * 7 + 2], side = Math.abs(nx) > Math.abs(nz) ? Math.sign(nx) * (p[0][0] - cx) / (m.max[0] - cx) : Math.sign(nz) * (p[0][2] - cz) / (m.max[2] - cz);
    if (a > .3 && side > .3) W.push([a * (1 + side), t]);
  }
  return { g, q: W.sort((a, b) => b[0] - a[0]).slice(0, most).flatMap((w) => w[1]) };
}

/** Triangles with points of their own. Gives [first point, points]. */
function own(P, r, g, q, smooth, out = 0) {
  const at = fv;
  for (let i = 0; i < q.length; i += 3) {
    const [a, b, c] = [0, 1, 2].map((k) => q[i + k]), p = (v, k) => g.pos[v * 3 + k], u = [0, 1, 2].map((k) => p(b, k) - p(a, k)), v = [0, 1, 2].map((k) => p(c, k) - p(a, k));
    let n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]; const l = Math.hypot(...n);
    if (l < 1e-4) continue;
    n = n.map((x) => x / l);
    for (const k of [a, b, c]) { const o = Buffer.from(P.raw.subarray((r[0] + k) * 32, (r[0] + k) * 32 + 32)); if (!smooth) n.forEach((x, j) => o.writeInt8(Math.round(x * 127), 20 + j)); if (out) for (let j = 0; j < 3; j++) o.writeFloatLE(g.pos[k * 3 + j] + n[j] * out * (o.readInt8(20 + j) * n[j] < 0 ? -1 : 1), j * 4); P.raw.copy(o, 28, (r[0] + a) * 32 + 28, (r[0] + a) * 32 + 31); FV.push(o); fv++; }
  }
  return [at, fv - at];
}

for (const p of ['buildings', 'props', 'things', 'trees', 'vehicles', 'farm', 'people', 'arms', 'houses']) {
  const info = JSON.parse(readFileSync(new URL(p + '.json', dir))), raw = load(p + '.pack'), P = { v: new DataView(raw.buffer, raw.byteOffset, raw.byteLength), nv: info.vertices, raw };
  for (const k in info.models) {
    const m = info.models[k], E = ERR[m.kind] ?? ERR.prop, o = models[k] = { lod: [] }, skin = m.kind === 'person', house = m.kind === 'building';
    const add = (r, err, lv, coarse) => { const g = piece(P, r); let q = lighter(g, err, skin, coarse ? .5 : .84), base = r[0];
      if (house && lv) {                                           // the walls of a lighter level, the windows of the second one
        const w = panes(P, m, lv === 1 ? 160 : 90), b = Math.min(r[0], m.lod[1][0]); q = [...plain(g, q).map((i) => i + r[0] - b), ...w.q.map((i) => i + m.lod[1][0] - b)]; base = b; if (Math.max(...q) > 65535) throw new Error(k);
      }
      IX.push(Uint16Array.from(q)); const a = [ni, q.length, base]; ni += q.length; return a; };
    // leaves are single cards: joining them would only make holes
    const leafy = m.kind === 'tree' || m.kind === 'plant' || m.kind === 'crop';
    m.lod.forEach((r, i) => { const e = i < 3 && r[3] ? (leafy ? null : house && i ? add(m.lod[i + 1]?.[3] ? m.lod[i + 1] : r, E[i], i) : add(r, E[i], 0, i === 2)) : null; o.lod.push(e); if (r[3]) { was[i] += r[3] / 3; now[i] += (e ? e[1] : r[3]) / 3; } });
    if (m.hold) o.hold = m.hold.map((r, i) => (r[3] ? add(r, E[i]) : null));
    if (m.in) o.in = add(m.in, .03);
    if (FAR[m.kind]) {
      const r = m.lod[3] ?? m.lod[2], g = piece(P, r); let q = leafy ? g.ix : lighter(g, FAR[m.kind]);
      const most = MOST[m.kind] * 3;
      if (q.length > most) { const [s] = S.simplifySloppy(g.ix, g.pos, 3, null, most, 2.5, ['ErrorAbsolute']); if (s.length > 30 && s.length < q.length) q = s; }
      if (house) { q = plain(g, q); const w = panes(P, m, 32); o.far = own(P, r, g, q, false); if (w.q.length) { const e = own(P, m.lod[1], w.g, w.q, true, .22); o.far[1] += e[1]; } continue; }
      o.far = own(P, r, g, q, leafy);
    }
  }
}
const a = new Uint16Array(ni); let n = 0; for (const q of IX) { a.set(q, n); n += q.length; }
const buf = Buffer.concat([...FV, Buffer.from(a.buffer)]);
writeFileSync(new URL('lean.pack', dir), gzipSync(buf, { level: 9 }));
writeFileSync(new URL('lean.json', dir), JSON.stringify({ vertices: fv, indices: ni, models }));
console.log('triangles of all models, near to far:', was.map(Math.round).join(' '), '->', now.map(Math.round).join(' '), '| points of its own', fv, '|', (gzipSync(buf).length / 1e6).toFixed(2), 'MB');
const show = (k) => { const m = models[k]; return `${k} ${m.lod.map((e) => (e ? e[1] / 3 : '-'))} far ${m.far ? m.far[1] / 3 : ''}`; };
console.log(['shop3', 'shop4', 'h35', 'h08', 'office', 'rider', 'sedan', 'bougain_pot', 'bin', 'powerpole', 'raintree', 'campchair', 'bicycle'].filter((k) => models[k]).map(show).join('\n'));
