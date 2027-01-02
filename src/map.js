// The 5 x 5 km map: a simplified Ayutthaya island (rivers, street grid, landmarks near their real relative places, 0.8 : 1).
// x = east, z = south, metres. Built from a fixed seed, so every visit gives the same city.
import { SHOW } from './fleet.js';
import { A } from './assets.js';
import { clamp, hash2, lerp, noise2, rng, smooth } from './util.js';

export const HALF = 2500, LAND = 2.2, GRID = 8, GN = 641;     // terrain samples every 8 m over 5120 m
const G0 = -2560, r = rng(1350);                              // 1350: the year the city was founded

// ---------------------------------------------------------------- rivers
const ringCtl = [[1200, -560], [760, -650], [300, -565], [-200, -525], [-650, -545], [-1100, -620], [-1560, -520], [-1820, -350], [-1850, 0], [-1800, 400], [-1830, 800], [-1730, 1110], [-1350, 1130], [-900, 930], [-300, 880], [300, 915], [800, 900], [1130, 760], [1215, 450], [1150, 100], [1220, -250]];
const arms = [
  { w: 58, p: [[-1820, -350], [-2000, -850], [-1760, -1450], [-1900, -2050], [-1800, -2700]] },
  { w: 42, p: [[1200, -560], [1060, -1050], [1160, -1650], [900, -2150], [960, -2700]] },
  { w: 62, p: [[1130, 760], [1170, 1200], [960, 1800], [1060, 2700]] },
];
const cr = (a, b, c, d, t) => .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t * t * t);
function spline(P, closed, step = 14) {
  const out = [], n = P.length, at = (i) => (closed ? P[(i + n) % n] : P[clamp(i, 0, n - 1)]);
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const [a, b, c, d] = [at(i - 1), at(i), at(i + 1), at(i + 2)], k = Math.ceil(Math.hypot(c[0] - b[0], c[1] - b[1]) / step);
    for (let j = 0; j < k; j++) out.push([cr(a[0], b[0], c[0], d[0], j / k), cr(a[1], b[1], c[1], d[1], j / k)]);
  }
  if (!closed) out.push(P[n - 1]);
  return out;
}
export const ring = spline(ringCtl, true);
const ringW = ring.map(([x, z]) => (z < -430 && x > -1500 && x < 1120 ? 24 : x > 1050 && z < 700 ? 40 : 56));
for (let k = 0; k < 6; k++) { const q = ringW.slice(); ringW.forEach((_, i) => { ringW[i] = (q[i] + q[(i + 1) % q.length] + q.at(i - 1)) / 3; }); }
export const rivers = [{ pts: ring, w: ringW, closed: true }, ...arms.map((a) => { const pts = spline(a.p, false); return { pts, w: pts.map(() => a.w), closed: false }; })];
const LAKE = { x: -240, z: 0, a: 110, b: 135 };               // Bueng Phra Ram

export const water = new Float32Array(GN * GN).fill(400);     // distance to the bank, < 0 in the water
export const roadD = new Float32Array(GN * GN).fill(200);
function stamp(field, x0, z0, x1, z1, w0, w1, reach) {
  const m = reach + Math.max(w0, w1), i0 = Math.max(0, Math.floor((Math.min(x0, x1) - m - G0) / GRID)), i1 = Math.min(GN - 1, Math.ceil((Math.max(x0, x1) + m - G0) / GRID));
  const j0 = Math.max(0, Math.floor((Math.min(z0, z1) - m - G0) / GRID)), j1 = Math.min(GN - 1, Math.ceil((Math.max(z0, z1) + m - G0) / GRID));
  const dx = x1 - x0, dz = z1 - z0, l = dx * dx + dz * dz || 1;
  for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
    const x = G0 + i * GRID, z = G0 + j * GRID, t = clamp(((x - x0) * dx + (z - z0) * dz) / l, 0, 1);
    const d = Math.hypot(x - x0 - dx * t, z - z0 - dz * t) - lerp(w0, w1, t);
    if (d < field[j * GN + i]) field[j * GN + i] = d;
  }
}
for (const q of rivers) for (let i = 0; i < q.pts.length - (q.closed ? 0 : 1); i++) { const a = q.pts[i], j = (i + 1) % q.pts.length, b = q.pts[j]; stamp(water, a[0], a[1], b[0], b[1], q.w[i], q.w[j], 200); }
for (let j = 0; j < GN; j++) for (let i = 0; i < GN; i++) {
  const x = G0 + i * GRID - LAKE.x, z = G0 + j * GRID - LAKE.z, k = Math.hypot(x / LAKE.a, z / LAKE.b), d = (k - 1) * 110;
  const island = Math.hypot(x / 38, (z + 25) / 26) - 1;       // small island with a pavilion
  water[j * GN + i] = Math.min(water[j * GN + i], Math.max(d, -island * 30));
}
export function sample(f, x, z) {
  const u = clamp((x - G0) / GRID, 0, GN - 1.001), v = clamp((z - G0) / GRID, 0, GN - 1.001), i = Math.floor(u), j = Math.floor(v), a = u - i, b = v - j, o = j * GN + i;
  return lerp(lerp(f[o], f[o + 1], a), lerp(f[o + GN], f[o + GN + 1], a), b);
}
const inRing = (x, z) => { let c = false; for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) { const a = ring[i], b = ring[j]; if ((a[1] > z) !== (b[1] > z) && x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0]) c = !c; } return c; };

// ---------------------------------------------------------------- roads
export const nodes = [], edges = [];
const nodeAt = new Map();
function node(x, z) { const k = Math.round(x) + ',' + Math.round(z); if (!nodeAt.has(k)) { nodeAt.set(k, nodes.length); nodes.push({ x, z, e: [], id: nodes.length }); } return nodeAt.get(k); }
function edge(a, b, pts, w, cls) {
  if (a === b) return;
  const len = [0];
  for (let i = 1; i < pts.length; i++) len.push(len[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const e = { id: edges.length, a, b, pts, len, L: len.at(-1), w, cls };
  edges.push(e);
  if (cls !== 'soi') { nodes[a].e.push(e.id); nodes[b].e.push(e.id); }
  return e;
}
export function along(e, s) {                                 // -> [x, z, dirX, dirZ]
  s = clamp(s, 0, e.L);
  let i = 1;
  while (i < e.len.length - 1 && e.len[i] < s) i++;
  const a = e.pts[i - 1], b = e.pts[i], l = e.len[i] - e.len[i - 1] || 1, t = (s - e.len[i - 1]) / l;
  return [lerp(a[0], b[0], t), lerp(a[1], b[1], t), (b[0] - a[0]) / l, (b[1] - a[1]) / l];
}
const XI = [-1480, -1040, -420, -60, 260, 620, 960], ZI = [-400, -200, 190, 420, 680];
{ // island: grid cut by U Thong Road, which follows the inside of the river
  const inner = ring.map((p, i) => {
    const a = ring[(i + 3) % ring.length], b = ring.at(i - 3), l = Math.hypot(a[0] - b[0], a[1] - b[1]);
    let nx = -(a[1] - b[1]) / l, nz = (a[0] - b[0]) / l;
    if (!inRing(p[0] + nx * 20, p[1] + nz * 20)) { nx = -nx; nz = -nz; }
    const o = ringW[i] + 46;
    return [p[0] + nx * o, p[1] + nz * o];
  }).filter((p) => sample(water, p[0], p[1]) > 34);
  const hits = [];                                            // where grid lines meet the ring road
  const cross = (ax, v) => { const q = []; inner.forEach((p, i) => { const n = inner[(i + 1) % inner.length]; if ((p[ax] - v) * (n[ax] - v) <= 0 && p[ax] !== n[ax]) { const t = (v - p[ax]) / (n[ax] - p[ax]), h = { i, t, p: [lerp(p[0], n[0], t), lerp(p[1], n[1], t)] }; hits.push(h); q.push(h); } }); return q.map((h) => h.p[1 - ax]).sort((a, b) => a - b); };
  const spanX = XI.map((x) => cross(0, x)), spanZ = ZI.map((z) => cross(1, z));
  XI.forEach((x, i) => {
    const s = spanX[i], lo = s[0], hi = s.at(-1), zs = [lo, ...ZI.filter((z, k) => z > lo + 60 && z < hi - 60 && x > spanZ[k][0] + 60 && x < spanZ[k].at(-1) - 60), hi];
    for (let k = 1; k < zs.length; k++) edge(node(x, zs[k - 1]), node(x, zs[k]), [[x, zs[k - 1]], [x, zs[k]]], 11, 'main');
  });
  ZI.forEach((z, i) => {
    const s = spanZ[i], lo = s[0], hi = s.at(-1), xs = [lo, ...XI.filter((x, k) => x > lo + 60 && x < hi - 60 && z > spanX[k][0] + 60 && z < spanX[k].at(-1) - 60), hi];
    for (let k = 1; k < xs.length; k++) edge(node(xs[k - 1], z), node(xs[k], z), [[xs[k - 1], z], [xs[k], z]], z === 190 ? 13 : 11, 'main');
  });
  const used = hits.filter((h) => nodeAt.has(Math.round(h.p[0]) + ',' + Math.round(h.p[1]))).sort((a, b) => a.i + a.t - b.i - b.t);
  used.forEach((h, k) => {
    const n = used[(k + 1) % used.length], pts = [h.p];
    let i = (h.i + 1) % inner.length;
    while (i !== (n.i + 1) % inner.length) { pts.push(inner[i]); i = (i + 1) % inner.length; }
    pts.push(n.p);
    const q = pts.filter((p, j) => j === 0 || j === pts.length - 1 || (Math.hypot(p[0] - h.p[0], p[1] - h.p[1]) > 9 && Math.hypot(p[0] - n.p[0], p[1] - n.p[1]) > 9));
    edge(node(...h.p), node(...n.p), q, 11, 'main');
  });
}
{ // outside: country roads and bridges
  const zs = [-1800, -1150, 190, 1450, 2050], xw = -2330, xs = [1640, 2020], ringN = (x, up) => nodes.filter((n) => n.x === x && n.z > -900 && n.z < 1200).sort((a, b) => (up ? a.z - b.z : b.z - a.z))[0];
  const line = (fixed, vals, vertical, w = 11) => { for (let k = 1; k < vals.length; k++) { const a = vertical ? [fixed, vals[k - 1]] : [vals[k - 1], fixed], b = vertical ? [fixed, vals[k]] : [vals[k], fixed]; edge(node(...a), node(...b), [a, b], w, 'out'); } };
  line(xw, [-1800, -1150, 190, 1450, 2050], true);
  for (const x of xs) line(x, zs, true);
  for (const x of [-420, 620]) { line(x, [-1800, -1150, ringN(x, true).z], true); line(x, [ringN(x, false).z, 1450, 2050], true); }
  for (const z of [-1800, -1150, 1450, 2050]) line(z, [xw, -420, 620, ...xs], false);
  const rz = nodes.filter((n) => n.z === 190).sort((a, b) => a.x - b.x);
  const west = rz.find((n) => n.x > -1800 && n.x < 1300), east = rz.filter((n) => n.x > -1800 && n.x < 1300).at(-1);
  line(190, [xw, west.x], false, 13);
  line(190, [east.x, ...xs], false, 13);
}
// height of a road above the land where it crosses water
export const bridges = [];
for (const e of edges) {
  e.prof = null;
  const S = [];
  for (let s = 0; s <= e.L; s += 4) { const [x, z] = along(e, s); S.push(sample(water, x, z) < 6); }
  if (!S.some(Boolean)) continue;
  const n = S.length, y = new Float32Array(n + 1), wet = S.flatMap((v, i) => (v ? [i] : []));
  for (let i = 0; i <= n; i++) { let d = 1e9; for (const w of wet) d = Math.min(d, Math.abs(w - i)); const lim = Math.min(i, n - i) * 4; y[i] = 4.6 * smooth(0, 1, Math.min(1 - (d * 4 - 6) / 52, lim / 40)); }
  e.prof = y;
  bridges.push(e);
}
export const lift = (e, s) => { if (!e.prof) return 0; const u = clamp(s / 4, 0, e.prof.length - 1.001), i = Math.floor(u); return lerp(e.prof[i], e.prof[i + 1], u - i); };
for (const e of edges) for (let i = 1; i < e.pts.length; i++) stamp(roadD, ...e.pts[i - 1], ...e.pts[i], e.w / 2, e.w / 2, 90);

// ---------------------------------------------------------------- landmarks: [model, dx, dz, yaw]
export const landmarks = [
  { id: 'sanphet', name: 'วัดพระศรีสรรเพชญ์', x: -730, z: -40, w: 210, d: 150, items: [['chedi', -52, 0, 0], ['chedi', 0, 0, 0], ['chedi', 52, 0, 0], ['wihan', 88, 0, 0], ['chedi_s', -26, -34, 0], ['chedi_s', 26, -34, 0], ['chedi_s', -26, 34, 0], ['chedi_s', 26, 34, 0], ['chedi_b', -84, 30, 0], ['chedi_b', -84, -30, 0]] },
  { id: 'bophit', name: 'วิหารพระมงคลบพิตร', x: -700, z: 118, w: 90, d: 66, live: true, items: [['bophit', 0, 0, 0]] },
  { id: 'mahathat', name: 'วัดมหาธาตุ', x: 100, z: -10, w: 180, d: 190, items: [['prang_b', 0, 0, 0], ['wihan', 52, 0, 0], ['wihan', -50, 0, Math.PI], ['prang_s', 26, 34, 0], ['prang_s', -26, 34, 0], ['prang_s', 26, -34, 0], ['prang_s', -26, -34, 0], ['chedi_b', 60, 52, 0], ['chedi_s', -60, 54, 0], ['chedi_b', -62, -52, 0], ['chedi_s', 58, -56, 0]] },
  { id: 'ratburana', name: 'วัดราชบูรณะ', x: 110, z: -300, w: 170, d: 120, items: [['prang', 0, 0, 0], ['wihan', 50, 0, 0], ['chedi_s', 24, 28, 0], ['chedi_s', -24, 28, 0], ['chedi_s', 24, -28, 0], ['chedi_s', -24, -28, 0], ['wihan', -48, 0, Math.PI]] },
  { id: 'phraram', name: 'วัดพระราม', x: -480 + 230 - 0, z: 300, w: 130, d: 120, items: [['prang', 0, 0, 0], ['wihan', 42, 0, 0], ['chedi_b', -34, 28, 0], ['chedi_s', -34, -28, 0]] },
  { id: 'lokaya', name: 'วัดโลกยสุธาราม', x: -1260, z: 0, w: 150, d: 120, items: [['prang_b', -36, 0, 0], ['wihan', 22, 0, 0], ['ruinwall', 0, 40, 0], ['ruinwall', 22, 40, 0], ['chedi_b', -36, 38, 0]] },
  { id: 'chaiwat', name: 'วัดไชยวัฒนาราม', x: -2090, z: 960, w: 160, d: 150, items: [['prang', 0, 0, 0], ['prang_s', 30, 30, 0], ['prang_s', -30, 30, 0], ['prang_s', 30, -30, 0], ['prang_s', -30, -30, 0], ['chedi_s', 48, 0, 0], ['chedi_s', -48, 0, 0], ['chedi_s', 0, 48, 0], ['chedi_s', 0, -48, 0], ['chedi_s', 48, 48, 0], ['chedi_s', -48, 48, 0], ['chedi_s', 48, -48, 0], ['chedi_s', -48, -48, 0]] },
  { id: 'yaichai', name: 'วัดใหญ่ชัยมงคล', x: 2220, z: 860, w: 150, d: 150, live: true, items: [['chedi_white', -10, 0, 0], ['ubosot', 48, 0, 0], ['chedi_s', 26, 48, 0], ['chedi_s', 26, -48, 0], ['chedi_s', -50, 48, 0], ['chedi_s', -50, -48, 0]] },
  { id: 'phanan', name: 'วัดพนัญเชิง', x: 1390, z: 830, w: 130, d: 100, live: true, items: [['bophit', 0, 0, Math.PI], ['ubosot', 0, -36, Math.PI], ['chedi_s', 38, 34, 0]] },
  { id: 'phukhao', name: 'เจดีย์ภูเขาทอง', x: -2170, z: -1250, w: 110, d: 110, items: [['chedi_white', 0, 0, 0]] },
  { id: 'naphramen', name: 'วัดหน้าพระเมรุ', x: -640, z: -700, w: 90, d: 70, live: true, items: [['ubosot', 0, 0, 0], ['chedi_s', 30, 22, 0], ['chedi_s', 30, -22, 0]] },
  { id: 'market', name: 'ตลาดเจ้าพรหม', x: 790, z: -300, w: 110, d: 90, city: true, items: [['market', -20, 0, 0], ['market', 24, 0, 0]] },
  { id: 'station', name: 'สถานีรถไฟอยุธยา', x: 1422, z: -115, w: 60, d: 70, city: true, items: [['station', 0, 0, Math.PI / 2]] },
  { id: 'police', name: 'สถานีตำรวจ', x: 440, z: 305, w: 70, d: 60, city: true, items: [['policestation', 0, 6, 0]] },
  { id: 'school', name: 'โรงเรียนกรุงเก่า', x: 440, z: 550, w: 120, d: 90, city: true, items: [['school', 0, 14, 0]] },
];
// the player's farm (12 plots of 4 x 3 tiles, 3 m each) and the rice mill, both by the northern country road
export const farm = { x: 380, z: -1207, w: 132, d: 96, mill: { x: 510, z: -1112 } };
// Twenty farms along the two country roads of the north. The first one is the player's; in the online mode everybody gets one of them (see settle), alone the others
// belong to neighbours. gap = metres from the land to the road. The places were searched: no water, no building and nothing but trees on them.
export const steads = [[farm.x, farm.z, 4], [200, farm.z, 4], [30, farm.z, 4], [-105, farm.z, 4], [736, -1230, 26], [872, -1228, 24], [380, -1858, 4], [-264, -1228, 24], [104, -1866, 12], [244, -1880, 26], [660, -1878, 24], [-116, -1858, 4],
  [800, -1876, 22], [1236, -1230, 26], [-520, -1228, 24], [-372, -1874, 20], [-692, -1208, 4], [1224, -1884, 30], [1540, -1858, 4], [-1156, -1208, 4]].map(([x, z, gap]) => ({ x, z, gap }));
export const land = steads.map((s, k) => Array.from({ length: 12 }, (_, i) => ({ i, k, x: s.x - 36 + (i % 4) * 16, z: s.z + 4 - Math.floor(i / 4) * 14, own: k > 0 && i < 3 })));
export let plots = land[0];
export const settle = (k) => { plots = land[k]; };
export const pen = { x: 38, z: 11, w: 15, d: 12 };                // the yard of the hens on every farm, from its middle; see hens.js
export const farmBed = (x, z) => steads.some((s) => (Math.abs(x - s.x + 4) < 4.4 && z > s.z + 28 && z < s.z + 50 + s.gap) || (Math.abs(x - s.x - pen.x) < pen.w / 2 + .3 && Math.abs(z - s.z - pen.z) < pen.d / 2 + .3)) || (Math.abs(x - farm.mill.x) < 23.5 && Math.abs(z - farm.mill.z + 6) < 29) || land.some((L) => Math.abs(x - L[0].x - 24) < 34 && Math.abs(z - L[0].z + 14) < 22 && L.some((p) => p.own && Math.abs(x - p.x) < 6.6 && Math.abs(z - p.z) < 5.1));
landmarks.push({ id: 'farm', name: 'ไร่นาของเรา', x: farm.x, z: farm.z, w: farm.w, d: farm.d, city: true, farm: true, items: [['hut', -44, 26, 0], ['barn', -22, 27, 0], ['board', 9, 43, 0], ['pump', -54, 6, 0], ['scarecrow', -28, -3, .3], ['scarecrow', 4, -17, -.4]] },
  { id: 'mill', name: 'โรงสีข้าวเฮงเจริญ', x: farm.mill.x, z: farm.mill.z, w: 66, d: 66, city: true, farm: true, items: [['mill', 0, 6, Math.PI]] });
export const RAIL_X = 1470;
export const lm = Object.fromEntries(landmarks.map((l) => [l.id, l]));

// ---------------------------------------------------------------- occupancy grid (2.5 m)
const ON = 2048, OC = 2.5, occ = new Uint8Array(ON * ON);
const cell = (v) => Math.floor((v + 2560) / OC);
function boxCells(x, z, w, d, yaw, fn) {
  const c = Math.cos(yaw), s = Math.sin(yaw), R = (Math.abs(c) * w + Math.abs(s) * d) / 2, Q = (Math.abs(s) * w + Math.abs(c) * d) / 2;
  for (let j = cell(z - Q); j <= cell(z + Q); j++) for (let i = cell(x - R); i <= cell(x + R); i++) {
    const px = (i + .5) * OC - 2560 - x, pz = (j + .5) * OC - 2560 - z;
    if (Math.abs(px * c - pz * s) <= w / 2 + 1 && Math.abs(px * s + pz * c) <= d / 2 + 1 && fn(j * ON + i, i, j) === false) return false;
  }
  return true;
}
const mark = (x, z, w, d, yaw = 0, v = 1) => boxCells(x, z, w, d, yaw, (o, i, j) => { if (i >= 0 && j >= 0 && i < ON && j < ON) occ[o] = v; });
const free = (x, z, w, d, yaw = 0) => Math.abs(x) < HALF - 30 && Math.abs(z) < HALF - 30 && boxCells(x, z, w, d, yaw, (o, i, j) => i >= 0 && j >= 0 && i < ON && j < ON && !occ[o]);
for (let j = 0; j < ON; j++) for (let i = 0; i < ON; i++) { const x = (i + .5) * OC - 2560, z = (j + .5) * OC - 2560; if (sample(water, x, z) < 15) occ[j * ON + i] = 2; }

export const items = [];                                       // {m, x, y, z, yaw, c}
const put = (m, x, z, yaw = 0, c, y = LAND) => { const o = { m, x, y, z, yaw, c, i: items.length }; items.push(o); return o; };

// small lanes that open up the big blocks
const landHit = (x, z, m) => landmarks.some((l) => Math.abs(x - l.x) < l.w / 2 + m && Math.abs(z - l.z) < l.d / 2 + m);
const ZN = [...ZI], sois = [];
for (let i = 1; i < XI.length; i++) for (let k = 1; k < ZN.length; k++) {
  const x0 = XI[i - 1], x1 = XI[i], z0 = ZN[k - 1], z1 = ZN[k], n = Math.round((x1 - x0) / 95);
  for (let q = 1; q < n; q++) {
    const x = lerp(x0, x1, q / n);
    let ok = true;
    for (let z = z0; z <= z1; z += 10) if (sample(water, x, z) < 26 || landHit(x, z, 14)) ok = false;
    if (ok) sois.push(edge(-1, -2 - sois.length, [[x, z0], [x, z1]], 6, 'soi'));
  }
}
for (const e of edges) for (let s = 0; s <= e.L; s += 2.5) { const [x, z, dx, dz] = along(e, s); mark(x, z, e.w + (e.cls === 'main' ? 5 : 2), 4, Math.atan2(dx, dz), 3); if (e.cls === 'soi') stamp(roadD, x, z, x + .1, z, 3, 3, 40); }
for (let z = -2500; z < 2500; z += 5) mark(RAIL_X, z, 9, 6, 0, 3);
for (const l of landmarks) {
  mark(l.x, l.z, l.w, l.d, 0, 4);
  for (const [m, dx, dz, yaw] of l.items) { const o = put(m, l.x + dx, l.z + dz, yaw); o.lm = l.id; }
}

// ---------------------------------------------------------------- buildings along the streets
export const paved = [];                                       // ground plates
const PAINT = [0xf2ead8, 0xe8d3a8, 0xcfe0dc, 0xf0c9b0, 0xd8dcc0, 0xf4f1ea, 0xbcd3e6, 0xe6b7a0, 0xd6c6dc, 0xf3dc8f].map((h) => [((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255].map((v) => .3 + .7 * v ** 2.2));
const ROOF = [[1, .75, .6], [.7, .9, 1], [1, 1, 1], [.75, 1, .7], [.9, .55, .5]];
const S = (m) => A.models[m].size;
export const density = (x, z) => (inRing(x, z) ? (x > 180 ? 1 : x > -500 ? .62 : .45) : Math.hypot(x - 1500, z) < 700 ? .5 : .16);
function choose(x, z, cls) {
  const isl = inRing(x, z), q = r();
  if (isl && x > 180 && z < 700) return cls === 'soi' ? (q < .3 ? 'modern' : q < .6 ? 'woodhouse' : q < .72 ? 'thai' : 'shopwood') : q < .42 ? 'shop3' : q < .66 ? 'shop4' : q < .8 ? 'shopwood' : q < .86 ? 'store' : q < .9 ? 'office' : 'modern';
  if (isl) return q < .24 ? 'thai' : q < .5 ? 'woodhouse' : q < .76 ? 'modern' : q < .9 ? 'shopwood' : q < .95 ? 'store' : 'sala';
  if (x > 1250 && x < 2350 && Math.abs(z) < 900) return q < .25 ? 'warehouse' : q < .45 ? 'shop3' : q < .6 ? 'woodhouse' : q < .8 ? 'modern' : q < .87 ? 'gas' : 'store';
  return q < .36 ? 'thai' : q < .66 ? 'woodhouse' : q < .86 ? 'modern' : q < .93 ? 'warehouse' : q < .96 ? 'gas' : 'sala';
}
const order = [...edges].sort((a, b) => (a.cls === 'soi') - (b.cls === 'soi'));
for (const e of order) {
  for (const side of [-1, 1]) {
    let s = 14 + r() * 6;
    while (s < e.L - 14) {
      const [x, z, dx, dz] = along(e, s), den = density(x, z) * (e.cls === 'soi' ? 1.1 : 1);
      if (r() > den + .12) { s += 14 + r() * 26; continue; }
      const m = choose(x, z, e.cls), [w, d] = S(m), shop = m.startsWith('shop') || m === 'store' || m === 'office' || m === 'gas';
      const sc = s + w / 2, [cx, cz, ux, uz] = along(e, sc);
      const nx = -uz * side, nz = ux * side, off = e.w / 2 + (e.cls === 'main' ? 3.6 : 2) + (shop ? .8 : 5 + r() * 5) + d / 2;
      const px = cx + nx * off, pz = cz + nz * off, yaw = Math.atan2(-nx, -nz);
      void dx; void dz;
      if (e.prof && lift(e, sc) + lift(e, sc - w / 2) + lift(e, sc + w / 2) > .3) { s += 12; continue; }
      if (free(px, pz, w - 1.5, d - 1.5, yaw)) {
        mark(px, pz, w, d, yaw, 5);
        put(m, px, pz, yaw, /Corrug|ware|wood/.test(m) && m !== 'shopwood' ? r.pick([...ROOF, ...PAINT]) : r.pick(PAINT));
        if (e.cls !== 'soi' || r() < .3) paved.push([px, pz, w + (shop ? .4 : 5), d + (shop ? 3 : 9), yaw, shop ? 1 : 0]);
        s += w + (shop ? .6 + (r() < .18 ? 9 : 0) : 5 + r() * 12);
      } else s += 7;
    }
  }
}

// ---------------------------------------------------------------- ground
const HN = new Float32Array(GN * GN);
export const FIELD = (x, z) => (inRing(x, z) ? 0 : smooth(60, 120, sample(roadD, x, z)) * smooth(24, 60, sample(water, x, z)) * (noise2(x / 420 + 9, z / 420) > .36 || Math.hypot(x - farm.x, z - farm.z) < 420 ? 1 : 0));
for (let j = 0; j < GN; j++) for (let i = 0; i < GN; i++) {
  const x = G0 + i * GRID, z = G0 + j * GRID, w = water[j * GN + i];
  let h = LAND;
  if (w < 13) h = w > 0 ? lerp(-.9, LAND, smooth(0, 13, w)) : lerp(-.9, -5, smooth(0, 28, -w));
  if (roadD[j * GN + i] > 40 && w > 30 && !landHit(x, z, 20) && !occ[clamp(cell(z), 0, ON - 1) * ON + clamp(cell(x), 0, ON - 1)]) h -= .35 * smooth(40, 90, roadD[j * GN + i]) * noise2(x / 60, z / 60);
  HN[j * GN + i] = h;
}
export const heightField = HN;
export const landY = (x, z) => sample(HN, x, z);
/** Weights of grass, dirt, rice field, paving at a point. */
export function groundMix(x, z) {
  const w = sample(water, x, z), rd = sample(roadD, x, z), n = noise2(x / 23, z / 23), n2 = noise2(x / 90 + 50, z / 90);
  let dirt = smooth(10, 0, rd) * .8 + smooth(18, 4, w) * .8 + smooth(.62, .8, n) * .7, pav = 0;
  const pad = steads.some((s) => Math.abs(x - s.x) < farm.w / 2 && Math.abs(z - s.z) < farm.d / 2) ? 0 : FIELD(x, z), den = density(x, z);
  if (den > .9) { dirt += .35; pav = smooth(.3, .7, n2) * .8 * smooth(40, 5, rd); }
  for (const l of landmarks) { const a = Math.abs(x - l.x) - l.w / 2, b = Math.abs(z - l.z) - l.d / 2, k = Math.max(a, b); if (k < 6) { if (l.farm) dirt = Math.max(dirt * .6, smooth(.35, .75, n) * .75 * smooth(6, -2, k), 1.2 * smooth(6, 3, Math.abs(x - farm.x + 4 - 2.5 * Math.sin(z * .1))) * smooth(farm.z + 22, farm.z + 30, z)); else if (l.city || l.live) pav = Math.max(pav, smooth(6, -4, k)); else dirt = Math.max(dirt * .5, smooth(.45, .75, n) * .8); } }
  for (let i = 1; i < steads.length; i++) { const s = steads[i]; if (Math.abs(x - s.x) > 76 || Math.abs(z - s.z) > 92) continue; const k = Math.max(Math.abs(x - s.x) - farm.w / 2, z - s.z - farm.d / 2 - (Math.abs(x - s.x + 4) < 9 ? s.gap - 4 : 0), s.z - z - farm.d / 2); if (k < 6) dirt = Math.max(dirt * .6, smooth(.35, .75, n) * .75 * smooth(6, -2, k), 1.2 * smooth(6, 3, Math.abs(x - s.x + 4 - 2.5 * Math.sin(z * .1))) * smooth(s.z + 22, s.z + 30, z)); }
  dirt = clamp(dirt, 0, 1) * (1 - pav);
  const p = pad * (1 - dirt) * (1 - pav);
  return [Math.max(0, 1 - dirt - pav - p), dirt, p, pav];
}

// ---------------------------------------------------------------- trees and street furniture
const tree = (m, x, z, k = 1) => { const o = put(m, x, z, r() * 6.28, [lerp(.8, 1.1, r()), lerp(.85, 1.1, r()), lerp(.75, 1, r())], landY(x, z) - .05); o.s = k * lerp(.8, 1.2, r()); return o; };
// the show yard next to the rice mill: all twenty road vehicles, free to take. Small ones in front, lorries and the bus behind.
export const yard = { x: farm.mill.x + 50, z: farm.mill.z - 17 };
export const show = SHOW.map((k, i) => [k, yard.x - 18.9 + (i % 10) * 4.2, yard.z + (i < 10 ? -8 : i === 19 ? 6 : i > 16 ? 4.2 : 3.2), Math.PI]);
export const parked = [], stalls = [], piers = [];
for (const e of edges) {
  if (e.cls === 'soi') { for (let s = 20; s < e.L - 15; s += 45) if (r() < .35) { const [x, z, dx, dz] = along(e, s); parked.push([x - dz * 2.1, z + dx * 2.1, Math.atan2(dx, dz)]); } continue; }
  const main = e.cls === 'main', off = e.w / 2 + (main ? 2.6 : 2.2);
  for (let s = 22, k = 0; s < e.L - 18; s += 30, k++) {
    const [x, z, dx, dz] = along(e, s), sd = k % 2 ? 1 : -1, nx = -dz * sd, nz = dx * sd, yaw = Math.atan2(-nx, -nz);
    if (lift(e, s) > .1) continue;
    if (main || k % 3 === 0) put('lamp', x + nx * (e.w / 2 + .7), z + nz * (e.w / 2 + .7), yaw);
    if (k % 2 === 0) { const q = put('powerpole', x + dz * off, z - dx * off, Math.atan2(dx, dz)); q.line = e.id; }
    const f = r();
    const px = x + nx * (off + .3) + dx * 9, pz = z + nz * (off + .3) + dz * 9, ox = (px + 2560) / OC | 0, oz = (pz + 2560) / OC | 0;
    if (main && occ[oz * ON + ox] !== 5) {
      if (f < .26) tree(r.pick(['mango', 'bougainvillea', 'flametree']), px, pz, .75);
      else if (f < .34) put('bench', px, pz, yaw + Math.PI);
      else if (f < .44) put('bin', px, pz, yaw);
      else if (f < .58) { const c = put(r() < .5 ? 'cart0' : 'cart1', px, pz, yaw); stalls.push(c); } else if (f < .72 && density(x, z) > .5) parked.push([x + nx * (e.w / 2 - 1.1) + dx * 9, z + nz * (e.w / 2 - 1.1) + dz * 9, Math.atan2(dx, dz) + (sd < 0 ? 0 : Math.PI)]);
    }
  }
}
for (const n of nodes) if (n.e.length > 3 && Math.abs(n.x) < 1300 && Math.abs(n.z) < 1000) { n.light = true; for (const [a, b, y] of [[1, 1, 0], [-1, -1, Math.PI], [1, -1, Math.PI / 2], [-1, 1, -Math.PI / 2]]) { const o = put('trafficlight', n.x + a * 7.6, n.z + b * 7.6, y); o.node = n.id; } }
for (const l of landmarks) {
  if (l.farm) continue;
  for (let i = 0; i < (l.city ? 6 : 26); i++) { const e = r() < .5, x = l.x + (e ? (r() < .5 ? -1 : 1) * (l.w / 2 - 3 - r() * 8) : (r() - .5) * l.w), z = l.z + (e ? (r() - .5) * l.d : (r() < .5 ? -1 : 1) * (l.d / 2 - 3 - r() * 8)); if (!l.items.some(([m, dx, dz]) => Math.hypot(x - l.x - dx, z - l.z - dz) < Math.max(...S(m).slice(0, 2)) / 2 + 3)) tree(r.pick(l.live ? ['bodhi', 'bougainvillea', 'mango'] : ['raintree', 'bodhi', 'sugarpalm', 'raintree']), x, z, .85); }
  if (!l.city && !l.live) for (const s of [-1, 1]) for (let x = -l.w / 2 + 9; x < l.w / 2 - 8; x += 18) if (r() < .55) { const o = put('ruinwall', l.x + x, l.z + s * (l.d / 2 - 1), 0); o.lm = l.id; }
}
for (let k = 0; k < 15500; k++) {                              // clusters, then loose trees by zone
  const x = (r() - .5) * 4950, z = (r() - .5) * 4950, w = sample(water, x, z), rd = sample(roadD, x, z);
  if (w < 9 || rd < 5.5 || Math.abs(x - RAIL_X) < 8) continue;
  const o = occ[cell(z) * ON + cell(x)], cl = noise2(x / 130 + 7, z / 130 + 3), f = FIELD(x, z);
  if (o === 5 || o === 4 || o === 3 || Math.hypot(x - farm.x, z - farm.z) < 60) continue;
  if (f > .5 && r() > (cl > .7 ? .5 : .06)) continue;
  if (cl < .38 && r() < .6) continue;
  const river = w < 34, q = r();
  const m = f > .5 ? (q < .7 ? 'sugarpalm' : 'mango') : river ? (q < .45 ? 'coconut' : q < .7 ? 'banana' : 'bush') : inRing(x, z) ? (q < .22 ? 'raintree' : q < .5 ? 'mango' : q < .62 ? 'coconut' : q < .72 ? 'banana' : q < .8 ? 'flametree' : q < .88 ? 'bougainvillea' : 'bush') : (q < .14 ? 'raintree' : q < .4 ? 'mango' : q < .58 ? 'banana' : q < .74 ? 'coconut' : q < .84 ? 'sugarpalm' : 'bush');
  const big = m === 'raintree' ? 11 : m === 'bush' ? 1.5 : 4;
  if (!free(x, z, big, big)) continue;
  mark(x, z, big * .5, big * .5, 0, 6);
  tree(m, x, z);
}
for (let k = 0; k < 900; k++) { const x = (r() - .5) * 4900, z = (r() - .5) * 4900; if (FIELD(x, z) > .9 && r() < .5 && free(x, z, 4, 4)) put('haystack', x, z, r() * 6, undefined, landY(x, z) - .05); }
{ // life on the farm
  const F = (m, dx, dz, yaw = 0, c) => put(m, farm.x + dx, farm.z + dz, yaw, c, landY(farm.x + dx, farm.z + dz) - .03);
  F('buffalo', 47, 14, .6); F('buffalo', 54, 4, -1.2); F('buffalo_lie', 42, -2, 2.1); F('haystack', 34, 6, 1); F('haystack', 38, 12, 2);
  for (const [m, x, z, k] of [['mango', -60, 40, 1], ['raintree', 50, 34, .9], ['coconut', -61, 20, 1], ['coconut', -58, -14, .9], ['banana', -60, -4, 1], ['banana', -57, 32, 1], ['sugarpalm', 30, -34, 1], ['sugarpalm', 62, -22, 1.1], ['bougainvillea', -33, 41, .7], ['mango', 36, -14, .9]]) tree(m, farm.x + x, farm.z + z, k);
  for (let k = 0; k < 60; k++) { const a = r() * 6.28, q = 60 + r() * 260, x = farm.x + Math.cos(a) * q, z = farm.z + Math.sin(a) * q; if (FIELD(x, z) > .9 && free(x, z, 1, 1)) F('egret', x - farm.x, z - farm.z, r() * 6.28); }
  paved.push([farm.mill.x, farm.mill.z - 18, 46, 32, 0, 1], [yard.x, yard.z, 45, 25, 0, 1]);
}
for (let k = 0; k < 110; k++) { const a = r() * 6.28, q = .5 + r() * .42, x = LAKE.x + Math.cos(a) * LAKE.a * q, z = LAKE.z + Math.sin(a) * LAKE.b * q; if (sample(water, x, z) < -4) put('lotus', x, z, a, undefined, 0); }
put('sala', LAKE.x, LAKE.z - 25, 0, undefined, landY(LAKE.x, LAKE.z - 25));
for (const o of items.filter((q) => ['thai', 'modern', 'woodhouse'].includes(q.m))) if (r() < .3) { const c = Math.cos(o.yaw), s = Math.sin(o.yaw), dx = 6.5, dz = 6; put('spirithouse', o.x + dx * c + dz * s, o.z - dx * s + dz * c, o.yaw); }
// piers with boats, every ~400 m along the island bank
for (let i = 20; i < ring.length; i += 34) {
  const p = ring[i], a = ring[(i + 2) % ring.length], b = ring[i - 2], l = Math.hypot(a[0] - b[0], a[1] - b[1]);
  let nx = -(a[1] - b[1]) / l, nz = (a[0] - b[0]) / l;
  if (!inRing(p[0] + nx * 20, p[1] + nz * 20)) { nx = -nx; nz = -nz; }
  const o = ringW[i] - 2, x = p[0] + nx * o, z = p[1] + nz * o;
  if (Math.abs(sample(water, x, z)) > 9 || sample(roadD, x, z) < 6) continue;
  put('pier', x, z, Math.atan2(nx, nz), undefined, .55);
  piers.push({ x, z, yaw: Math.atan2(nx, nz), bx: x - nx * 9, bz: z - nz * 9, byaw: Math.atan2(a[0] - b[0], a[1] - b[1]) });
}
for (let z = -2490; z < 2490; z += 12) if (sample(roadD, RAIL_X, z) > 4) put('rail', RAIL_X, z, 0, undefined, LAND + .02);
for (const e of bridges) for (let s = 6; s < e.L - 4; s += 12) {
  const y = lift(e, s);
  if (y < .12) continue;
  const [x, z, dx, dz] = along(e, s), o = put('bridge', x, z, Math.atan2(dx, dz), undefined, LAND + y);
  o.pitch = -Math.atan2(lift(e, s + 6) - lift(e, s - 6), 12);
  o.wide = (e.w + 1.6) / 11.4;
  if (y > 3.5 && Math.round(s / 12) % 2 === 0) put('bridgepier', x, z, Math.atan2(dx, dz), undefined, LAND + y);
}
// Belts of trees along the edges of the rice fields and thickets on the river banks: they give the plain its middle distance.
// Last in the list, so that the numbers of all older things stay the same in saved games.
for (let k = 0; k < 170; k++) {
  const own = k < 26, a = k * .72, q0 = 215 + 13 * k, turn = r() < .5, len = 70 + r() * 150, x0 = own ? farm.x + Math.cos(a) * q0 - (turn ? len / 2 : 0) : (r() - .5) * 4600, z0 = own ? farm.z + Math.sin(a) * q0 - (turn ? 0 : len / 2) : (r() - .5) * 4600;      // the first ones stand round our own fields
  for (let s = 0; s < len; s += 6 + r() * 8) {
    const x = x0 + (turn ? s : r() * 7), z = z0 + (turn ? r() * 7 : s), q = r();
    if (FIELD(x, z) < .5 || Math.hypot(x - farm.x, z - farm.z) < 190 || !free(x, z, 3, 3)) continue;
    mark(x, z, 2, 2, 0, 6);
    tree(q < .34 ? 'mango' : q < .5 ? 'banana' : q < .62 ? 'sugarpalm' : q < .7 ? 'coconut' : q < .74 ? 'raintree' : 'bush', x, z);
  }
}
for (let k = 0; k < 9000; k++) {
  const x = (r() - .5) * 4900, z = (r() - .5) * 4900, w = sample(water, x, z), q = r();
  if (w < 4 || w > 13 || noise2(x / 40 + 3, z / 40) < .5 || sample(roadD, x, z) < 7 || piers.some((p) => Math.hypot(p.x - x, p.z - z) < 14) || !free(x, z, 1.5, 1.5)) continue;
  mark(x, z, 1.5, 1.5, 0, 6);
  tree(q < .6 ? 'bush' : q < .85 ? 'banana' : 'coconut', x, z);
}
// the places of the gang story take over plots that exist already, so that older saves still fit
const take = (from, x, z, to) => { const o = items.filter((q) => q.m === from && !q.dark && !q.lm).sort((a, b) => Math.hypot(a.x - x, a.z - z) - Math.hypot(b.x - x, b.z - z))[0]; o.dark = true; if (to) o.m = to; return o; };
export const dark = { gunshop: take('shop3', 560, 190, 'gunshop'), den: take('warehouse', 1750, 250, 'den'), depot: take('warehouse', 1700, -500), pier: take('warehouse', 1500, 1300), loan: take('shopwood', 560, 60) };
// ---------------------------------------------------------------- the fifty houses of tools/houses.py. They take over plots of the older houses (where they fit), and ten of them stand in the river.
// What stood there before is kept in `was`. Every part of the city uses about ten of them: a quarter has its own face, and few models are on screen at a time.
export const isHouse = (m) => /^h\d\d$/.test(m);
{
  const d = rng(5050), H = (...L) => L.map((n) => 'h' + String(n).padStart(2, '0')), used = {}, CELL = 24, grid = new Map(), BIG = ['building', 'temple', 'ruin'];
  const file = (o) => { const k = Math.floor(o.x / CELL) * 4096 + Math.floor(o.z / CELL); if (!grid.has(k)) grid.set(k, []); grid.get(k).push(o); };
  for (const o of items) if (!['rail', 'bridge', 'bridgepier', 'lotus', 'egret'].includes(o.m)) file(o);
  const around = function* (x, z) { const a = Math.floor(x / CELL), b = Math.floor(z / CELL); for (let i = a - 1; i <= a + 1; i++) for (let j = b - 1; j <= b + 1; j++) yield* grid.get(i * 4096 + j) ?? []; };
  const box = (m, x, z, yaw, e = 0) => { const q = A.models[m], c = Math.cos(yaw), t = Math.sin(yaw), u = (q.min[0] + q.max[0]) / 2, v = (q.min[2] + q.max[2]) / 2; return { x: x + u * c + v * t, z: z - u * t + v * c, a: (q.max[0] - q.min[0]) / 2 + e, b: (q.max[2] - q.min[2]) / 2 + e, c, t }; };
  const apart = (p, q) => [p, q].some((s) => [[s.c, -s.t], [s.t, s.c]].some(([ax, az]) => { const r = (g) => g.a * Math.abs(g.c * ax - g.t * az) + g.b * Math.abs(g.t * ax + g.c * az); return Math.abs((p.x - q.x) * ax + (p.z - q.z) * az) > r(p) + r(q); }));
  const inside = (p, x, z, r) => { const a = x - p.x, b = z - p.z; return Math.abs(a * p.c - b * p.t) < p.a + r && Math.abs(a * p.t + b * p.c) < p.b + r; };
  const corners = (p) => [[1, 1], [1, -1], [-1, 1], [-1, -1], [0, 1], [0, -1], [1, 0], [-1, 0]].map(([i, j]) => [p.x + i * p.a * p.c + j * p.b * p.t, p.z - i * p.a * p.t + j * p.b * p.c]);
  const foot = (o) => (o.m === 'raintree' ? 1.2 : ['spirithouse', 'cart0', 'cart1', 'bench'].includes(o.m) ? .9 : .55);
  const fits = (m, x, z, yaw, o) => {
    const p = box(m, x, z, yaw, .35);
    if (!corners(p).every(([a, b]) => sample(roadD, a, b) > .9 && sample(water, a, b) > 14 && Math.abs(a - RAIL_X) > 6 && !landHit(a, b, 1))) return false;
    for (const q of around(x, z)) if (q !== o && (BIG.includes(A.models[q.m].kind) ? !apart(p, box(q.m, q.x, q.z, q.yaw)) : inside(p, q.x, q.z, foot(q)))) return false;
    return true;
  };
  const SETS = {
    town: [H(31, 32, 33, 35, 36, 38, 39, 49, 34, 37), H(35, 32, 36, 39, 31, 30, 44, 23, 34, 40), H(33, 31, 37, 39, 32, 26, 41, 43, 47, 49)],
    west: [H(1, 2, 3, 5, 6, 26, 34, 45, 10, 41), H(8, 7, 10, 1, 40, 42, 50, 22, 23, 3), H(2, 5, 6, 24, 30, 46, 28, 43, 48, 9)],
    east: [H(23, 41, 28, 30, 36, 44, 47, 49, 22, 37), H(42, 46, 48, 45, 26, 27, 24, 31, 39, 50)],
    out: [H(21, 4, 9, 25, 24, 29, 1, 7, 22, 27), H(2, 10, 24, 26, 42, 45, 23, 3, 21, 9), H(29, 25, 27, 28, 41, 46, 50, 48, 4, 8), H(5, 6, 8, 7, 22, 43, 44, 47, 21, 26)],
  };
  const OLD = ['modern', 'thai', 'woodhouse', 'shopwood'];
  for (const o of [...items]) {
    if (!OLD.includes(o.m) || o.lm || o.dark || (o.m === 'shopwood' && d() < .45)) continue;
    const isl = inRing(o.x, o.z), k = isl ? (o.x > 180 ? 'town' : 'west') : o.x > 1100 && o.x < 2400 && Math.abs(o.z) < 1000 ? 'east' : 'out', T = SETS[k], L = T[Math.floor(hash2(Math.floor(o.x / 330), Math.floor(o.z / 330)) * T.length) % T.length];
    const front = A.models[o.m].max[2], fx = Math.sin(o.yaw), fz = Math.cos(o.yaw);
    // the rarest of the quarter first; the front stays on its line, or steps back a little
    for (const m of L.map((n) => [n, (used[n] ?? 0) + d() * 1.5]).sort((a, b) => a[1] - b[1]).map((q) => q[0])) {
      const at = [0, 1, 2.2, 3.5].map((back) => front - A.models[m].max[2] - back).map((s) => [o.x + fx * s, o.z + fz * s]).find(([x, z]) => fits(m, x, z, o.yaw, o));
      if (!at) continue;
      o.was = { m: o.m, x: o.x, z: o.z }; o.m = m; [o.x, o.z] = at; o.c = undefined; file(o); used[m] = (used[m] ?? 0) + 1;
      break;
    }
  }
  // On the river: the back end of the gangway lies on the land, the house stands in the water and looks across it.
  const R = H(11, 12, 13, 14, 15, 16, 17, 18, 19, 20), homes = [];
  for (let k = 0; k < 60000 && homes.length < 50; k++) {
    const x = (d() - .5) * 4700, z = (d() - .5) * 4700, w = sample(water, x, z);
    if (w < 0 || w > 6 || Math.hypot(x - LAKE.x, z - LAKE.z) < LAKE.a + 60) continue;
    const gx = sample(water, x + 5, z) - sample(water, x - 5, z), gz = sample(water, x, z + 5) - sample(water, x, z - 5), gl = Math.hypot(gx, gz);
    if (gl < 6) continue;
    const s = (w - .6) / (gl / 10), px = x - gx / gl * s, pz = z - gz / gl * s, yaw = Math.atan2(-gx, -gz), c = Math.cos(yaw), t = Math.sin(yaw), P = (a, b) => [px + a * c + b * t, pz - a * t + b * c], W = (a, b) => sample(water, ...P(a, b));
    if ([-7, 0, 7].some((a) => Math.abs(W(a, -13) - 13.6) > 1.6 || W(a, 6) > -4 || W(a, 24) > -14)) continue;                  // a straight bank and open water in front
    if (homes.some((h) => Math.hypot(h.x - px, h.z - pz) < 21) || piers.some((h) => Math.hypot(h.x - px, h.z - pz) < 20) || (homes.length > 24 && !homes.some((h) => Math.hypot(h.x - px, h.z - pz) < 60) && d() < .8)) continue;
    const m = R.map((n) => [n, (used[n] ?? 0) + d() * 1.5]).sort((a, b) => a[1] - b[1])[0][0], p = box(m, px, pz, yaw, .5);
    if (!corners(p).every(([a, b]) => sample(roadD, a, b) > 5) || bridges.some((e) => e.pts.some(([a, b]) => Math.hypot(a - px, b - pz) < 24))) continue;
    const near = [...around(px, pz)], trees = near.filter((q) => inside(p, q.x, q.z, 1));
    if (trees.some((q) => !['bush', 'banana', 'coconut', 'mango', 'raintree', 'haystack'].includes(q.m)) || trees.length > 7 || near.some((q) => BIG.includes(A.models[q.m].kind) && !apart(p, box(q.m, q.x, q.z, q.yaw)))) continue;
    for (const q of trees) { const side = (q.x - p.x) * c - (q.z - p.z) * t < 0 ? -1 : 1, a = (q.x - p.x) * t + (q.z - p.z) * c, u = side * (p.a + 1.2 + d() * 2.5); q.was = { m: q.m, x: q.x, z: q.z }; q.x = p.x + u * c + a * t; q.z = p.z - u * t + a * c; q.y = landY(q.x, q.z) - .05; file(q); }      // make room
    used[m] = (used[m] ?? 0) + 1;
    const o = put(m, px, pz, yaw); file(o); homes.push(o);
  }
}
// ---------------------------------------------------------------- the props of tools/things.py out of doors. They stand in groups that tell what goes on there.
// Own dice and the end of the list: nothing that was placed before moves, and saved games still fit.
export const camps = [];
{
  const d = rng(4711), near = new Map(), NC = 8, key = (x, z) => Math.floor(x / NC) * 4096 + Math.floor(z / NC), reachOf = (m) => { const q = A.models[m]; return q.radius || Math.min(1.2, Math.hypot(q.size[0], q.size[1]) * .4); };
  const file = (o, R) => { for (let X = Math.floor((o.x - R) / NC); X <= Math.floor((o.x + R) / NC); X++) for (let Z = Math.floor((o.z - R) / NC); Z <= Math.floor((o.z + R) / NC); Z++) { const k = X * 4096 + Z; if (!near.has(k)) near.set(k, []); near.get(k).push(o); } };
  const big = (o) => ['building', 'temple', 'ruin'].includes(A.models[o.m].kind);
  for (const o of items) if (!['rail', 'bridge', 'bridgepier', 'lotus', 'egret'].includes(o.m)) file(o, big(o) ? Math.hypot(...S(o.m).slice(0, 2)) / 2 + 1.5 : 2);
  /** Free for a prop of radius q: not in a wall, not in another thing, off the road and out of the water, 1.5 m clear in front of buildings when `door`. */
  const clear = (x, z, q, road = .5, wet = 3) => {
    if (Math.abs(x) > 2440 || Math.abs(z) > 2440 || sample(roadD, x, z) < road || sample(water, x, z) < wet || Math.abs(x - RAIL_X) < 5) return false;
    for (const o of near.get(key(x, z)) ?? []) {
      if (big(o)) { const m = A.models[o.m], c = Math.cos(o.yaw), t = Math.sin(o.yaw), a = x - o.x, b = z - o.z, u = a * c - b * t, v = a * t + b * c; if (u > m.min[0] - q && u < m.max[0] + q && v > m.min[2] - q && v < m.max[2] + q) return false; }
      else if (Math.hypot(o.x - x, o.z - z) < q + reachOf(o.m) * (o.s ?? 1)) return false;
    }
    return !show.some(([, a, b]) => Math.hypot(a - x, b - z) < 3 + q) && !parked.some(([a, b]) => Math.abs(a - x) < 4 && Math.abs(b - z) < 4 && Math.hypot(a - x, b - z) < 2.2 + q);
  };
  const add = (m, x, z, yaw = 0, y, { road, wet, tight } = {}) => { const q = reachOf(m); if (!clear(x, z, tight ? q * .6 : q + .08, road, wet)) return null; const o = put(m, x, z, yaw, undefined, y ?? landY(x, z) - .01); file(o, 2); return o; };
  /** A group round a point; places are [model, right, forward, yaw] in the frame of the group. */
  const group = (x, z, yaw, L, y, opt) => { const c = Math.cos(yaw), t = Math.sin(yaw); return L.map(([m, a, b, w = 0]) => add(m, x + a * c + b * t, z - a * t + b * c, yaw + w + (d() - .5) * .3, y, opt)); };
  const pick = (L) => L[Math.floor(d() * L.length)], PAVED = LAND + .17;

  // spirit houses that ended up inside a neighbour's walls move to another corner of their own yard
  for (const o of items) if (o.m === 'spirithouse') {
    const inWall = (x, z) => (near.get(key(x, z)) ?? []).some((q) => { if (!big(q)) return false; const m = A.models[q.m], c = Math.cos(q.yaw), t = Math.sin(q.yaw), a = x - q.x, b = z - q.z, u = a * c - b * t, v = a * t + b * c; return u > m.min[0] - .6 && u < m.max[0] + .6 && v > m.min[2] - .6 && v < m.max[2] + .6; });
    if (!inWall(o.x, o.z)) continue;
    const c = Math.cos(o.yaw), t = Math.sin(o.yaw), hx = o.x - 6.5 * c - 6 * t, hz = o.z + 6.5 * t - 6 * c;
    const at = [[-6.5, 6], [7.5, 2], [-7.5, 2], [7.5, -3], [-7.5, -3], [7, -8], [-7, -8], [0, 9.5], [0, -9.5]].map(([a, b]) => [hx + a * c + b * t, hz - a * t + b * c]).find(([x, z]) => !inWall(x, z) && sample(roadD, x, z) > 1);
    if (at) { [o.x, o.z] = at; file(o, 2); }
  }

  // pavements: letter boxes, bus stops, bicycles; now and then a hole in the road with everything that belongs to it
  for (const e of edges) {
    if (e.cls !== 'main') continue;
    for (let s = 16 + d() * 8, k = 0; s < e.L - 16; s += 9 + d() * 10, k++) {
      if (lift(e, s) > .05) continue;
      const [x, z, dx, dz] = along(e, s), sd = d() < .5 ? 1 : -1, nx = -dz * sd, nz = dx * sd, yaw = Math.atan2(-nx, -nz), at = (o, a = 0) => [x + nx * (e.w / 2 + o) + dx * a, z + nz * (e.w / 2 + o) + dz * a], q = d(), town = density(x, z) > .4;
      if (!town && q > .4) continue;
      const P = (m, o, a = 0, w = 0) => add(m, ...at(o, a), yaw + w, PAVED, { road: .2 });
      if (q < .10) P('postbox', 2.6);
      else if (q < .17) P('hydrant', .6);
      else if (q < .26) P('cabinet', 2.9);
      else if (q < .33) { if (P('busshelter', 2.3)) { P('bussign', .5, 3); P('bin', 2.6, -3); } }
      else if (q < .45) for (let i = 0, n = 1 + d() * 3; i < n; i++) P(d() < .7 ? 'bicycle' : 'scooter', 1.3, i * .95, (d() - .5) * .25);
      else if (q < .55) for (const i of [-1, 0, 1]) P('bollard', .5, i * 1.5);
      else if (q < .68) { P('bougain_pot', 2.8, -1.1); P('bougain_pot', 2.8, 1.1); }
      else if (q < .74) { P('scooter', 1.4, 0, .2); P('redstool', 2.7, 1.2); }
      else if (q < .80) { P('barrier', 1.2); P('cone', .5, 1.6); P('cone', .5, -1.6); P('wheelbarrow', 2.5, .4, 1); }
      else if (q < .86) { P('shoulderpole', 1.8); P('redstool', 2.6, .3); P('mangoes', 1.2, 1.3); }
      else if (q < .90) P('tuk_old', 1.7, 0, Math.PI / 2);
      if (k % 5 === 2) { const o = put('manhole', x + nx * e.w * .22, z + nz * e.w * .22, yaw, undefined, LAND + .035); file(o, 1); }
    }
  }
  // food carts: parasol, stools, charcoal grill, ice box
  for (const o of stalls) {
    const y = PAVED, side = d() < .5 ? 1 : -1, yaw = o.yaw, c = Math.cos(yaw), t = Math.sin(yaw), x0 = o.x, z0 = o.z;
    const at = (a, b) => [o.x + a * c + b * t, o.z - a * t + b * c], room = (s) => clear(...at(s * 2.3, .3), .95, .15) && [[2.7, 1], [2.7, -.5], [1.8, 1]].every(([a, b]) => sample(roadD, ...at(s * a, b)) > .6), pick1 = () => (sample(roadD, o.x, o.z) < .6 ? 0 : room(side) ? side : room(-side) ? -side : 0);
    let s = pick1();
    // no room for a table, or at a corner: the cart moves along its pavement to the nearest free place, every one has its table
    for (let k = 1; !s && k <= 60; k++) {
      const a = (k % 2 ? 1 : -1) * Math.ceil(k / 2) * 1.5, x = x0 + a * c, z = z0 - a * t, w = sample(roadD, x, z);
      if (w < 2 || w > 3.6 || stalls.some((q) => q !== o && Math.hypot(q.x - x, q.z - z) < 7)) continue;
      o.x = -9e3; if (!clear(x, z, .95, .15)) { o.x = x0; continue; }
      o.x = x; o.z = z; s = pick1(); if (s) { o.was = { m: o.m, x: x0, z: z0 }; file(o, 2); } else { o.x = x0; o.z = z0; }
    }
    o.y = y;
    if (!s) { group(o.x, o.z, o.yaw, [['umbrella', side * 2.2, .5], ['cooler', -side * 1.5, .1]], y, { road: .15 }); continue; }
    // a table under the parasol with three stools: here the guests are served, see eat.js
    const set = (m, a, b, w = 0) => { const q = put(m, ...at(a, b), o.yaw + w, undefined, y); file(q, 2); return q; };
    o.set = { side: s, table: set('woodtable', s * 2.25, .25), stools: [set('redstool', s * 1.95, .93), set('redstool', s * 2.6, .93), set('redstool', s * 2.25, -.43)] };
    set('umbrella', s * 2.25, .25);
    group(o.x, o.z, o.yaw, [['cooler', -s * 1.5, .1], [pick(['grill', 'pinecrate', 'ricesack']), -s * 2.4, .1]], y, { road: .15 });
  }
  // yards
  const home = { thai: ['dragonjar', 'dragonjar', 'firewood', 'fern', 'fishtrap', 'bicycle', 'rattanchair', 'reedmat', 'shoulderpole', 'stump'], modern: ['bin', 'bougain_pot', 'bougain_pot', 'scooter', 'bicycle', 'fern', 'campchair', 'cooler'], woodhouse: ['dragonjar', 'scooter', 'bicycle', 'firewood', 'bigtyre', 'wheelbarrow', 'bin', 'fern', 'stump', 'grill'] };
  for (const o of [...items]) {
    const m = A.models[o.m], c = Math.cos(o.yaw), t = Math.sin(o.yaw), W = m.max[0], D = m.max[2];
    const by = (k, a, b, w = 0) => add(k, o.x + a * c + b * t, o.z - a * t + b * c, o.yaw + w, undefined, { road: .8 });
    const yard = home[o.m] ?? (isHouse(o.m) && !m.river ? home[m.house > 30 && m.house !== 45 ? 'modern' : m.house > 20 ? 'woodhouse' : 'thai'] : null);
    if (yard) {
      const s = d() < .5 ? 1 : -1;
      if (d() < .75) for (let i = 0, n = 2 + d() * 3; i < n; i++) by(pick(yard), s * (W + .75), D - 1 - i * 1.35 - d() * .4, -s * Math.PI / 2 + (d() - .5) * .5);
      if (d() < .35) for (const i of [-2, -1, 1, 2]) by('fence', i * 2.6, D + 2.6);
    } else if (['warehouse', 'den', 'mill'].includes(o.m)) {
      const s = d() < .5 ? 1 : -1;
      for (let i = 0; i < 7; i++) by(pick(['pallet', 'drum', 'drum', 'ibc', 'cabledrum', 'crate', 'bigtyre', 'generator', 'palletjack']), s * (4.4 + i * 1.5), D + 1 + d() * .5, d() * 6);
      by('forklift', -s * 6, D + 2.6, .5);
    } else if (o.m === 'gas') { by('extinguisher', W + .4, 2); by('bigtyre', -W - .8, -3); by('drum', -W - .8, -1.8); by('drum', -W - .8, -1); by('trolleyjack', -W - .8, .4); }
    else if (['school', 'policestation', 'station'].includes(o.m)) {
      for (const s of [-1, 1]) { for (let i = 0; i < 5; i++) by('fence', s * (4.4 + i * 2.58), D + 3.2); by('bougain_pot', s * 2.8, D + 1.2); by('cone', s * 3, D + 4); }
      by('bicycle', W + .8, 1); by('bicycle', W + .8, 2); by('postbox', -W - .7, D - 1);
    } else if (o.m === 'office') { for (const s of [-1, 1]) { by('bougain_pot', s * 6, D + .8); by('bollard', s * 3, D + 2); by('bollard', s * 4.6, D + 2); } by('extinguisher', W + .3, 2); }
    else if (o.m === 'store') { by('scooter', 5, D + 1, .2); by('bin', -6.6, D + .7); by('cooler', 6.4, D + .6); }
    else if (['ubosot', 'bophit'].includes(o.m)) for (const s of [-1, 1]) { by('bougain_pot', W + 1, s * 3); by('dragonjar', W + 1, s * 5); by('bench', W + 2.4, s * 8, -Math.PI / 2); }
    else if (['chedi', 'prang', 'wihan'].includes(o.m) && d() < .6) { by('bench', W + 2.5, D - 4, -Math.PI / 2); by('bin', W + 2.5, D - 6.2); }
    else if (o.m === 'spirithouse' && d() < .7) { by('bougain_pot', 1.1, .2); }
    else if (o.m === 'hut') group(o.x, o.z, o.yaw, [['wheelbarrow', W + 1.2, 3, .7], ['fishtrap', W + .9, 1.4, 1], ['firewood', -W - .8, 0, 1.5], ['firewood', -W - .8, -.9, 1.6], ['stump', -W - 1.4, 2], ['shoulderpole', 2.6, D + 1.6, .3], ['ricesack', -2.4, D + 1], ['bicycle', W + 1, -1.4, .2], ['grill', -W - 1.4, 3.6, 1.2]]);
    else if (o.m === 'farmstand') group(o.x, o.z, o.yaw, [['umbrella', W + 1.6, 1], ['redstool', W + 1.2, 1.6], ['redstool', W + 2.1, .5], ['pinecrate', -W - .6, .8], ['pinecrate', -W - .6, 1.5], ['scale', -W - .6, .1], ['cooler', W + .7, -.4]]);
  }
  // the river side: a longtail boat and a mooring post at every pier, a lifebuoy, fish traps and rope on the deck
  piers.forEach((p, i) => {
    const c = Math.cos(p.yaw), t = Math.sin(p.yaw), P = (m, a, b, y, w = 0) => { const o = put(m, p.x + a * c + b * t, p.z - a * t + b * c, p.yaw + w, undefined, y); file(o, 2); return o; }, s = i % 2 ? 1 : -1;
    P('mooring', s * 1.75, -2.2, .95); P('lifebuoy', s * 1.75, -2.04, 1.6);
    P('longtail', s * 3.1, -1.4, -.12, .06 * s);
    if (i % 3 !== 1) { P('fishtrap', -s * 1.1, 1.6, 1.55, 1.2); P('ropebundle', -s * 1.15, .4, 1.55, 1.4); }
  });
  // camps: on the banks, at the lake, by the fields
  for (let k = 0; k < 6000 && camps.length < 14; k++) {
    const x = (d() - .5) * 4600, z = (d() - .5) * 4600, w = sample(water, x, z);
    if (w < 9 || w > 26 || sample(roadD, x, z) < 14 || camps.some((q) => Math.hypot(q.x - x, q.z - z) < 260)) continue;
    if (![[0, 0], [2.6, 0], [-2.6, 0], [0, 2.6], [0, -2.6]].every(([a, b]) => clear(x + a, z + b, 1.2))) continue;
    camps.push({ x, z });
    group(x, z, d() * 6.28, [['campfire', 0, 1.2], ['tent', -.2, -2.4], ['campchair', -1.5, 1.6, 1.9], ['campchair', 1.4, 1.9, -2.2], ['backpack', 1.35, -1.9, .5], ['bedroll', 1.5, -1.15], ['firewood', -1.6, .2, .4], ['stump', 1.9, .6], ['cooler', -2.0, -1.1], ['kettle', .75, 1.0], ['campstove', 1.0, 2.75], ['lantern', -.95, -.95], ['canteen', -.85, 2.35], ['firstaid', 2.1, -2.4], ['flashlight', -.9, .55], ['binoculars', 1.15, 1.3], ['compass', .75, 1.75], ['ropebundle', -1.9, 2.6], ['fern', 2.8, -.6]], undefined, { tight: true });
  }

  // A second round with its own dice: things on all four sides of every building, never in front of a door that leads outside.
  {
    const d = rng(6130), pick = (L) => L[Math.floor(d() * L.length)], exits = new Map(), T = (t) => t.split(' ');
    const POTS = T('bougain_pot palmpot plantstand fern dragonjar'), KIT = {
      thai: T('dragonjar dragonjar plantstand laundryrack firewood fishtrap basketstack bench woodstool palmpot shoulderpole ricesack campchair bicycle stump grill'),
      modern: T('bougain_pot palmpot plantstand laundryrack scooter bicycle bin cooler bench campchair wheelbarrow stepladder fern grill'),
      woodhouse: T('dragonjar plantstand laundryrack bigtyre basketstack bench drum crate woodstool palmpot firewood cooler bicycle grill redstool'),
      shop: T('crate drum bin plantstand laundryrack cooler pinecrate bougain_pot scooter palmpot ricesack stepladder redstool cabledrum pallet'),
      work: T('drum pallet crate cabledrum bigtyre ibc generator wheelbarrow bin toolcabinet stepladder extinguisher cone'),
      civic: T('bougain_pot bench bin plantstand palmpot bicycle fern cone postbox bougain_pot'),
      holy: T('bougain_pot dragonjar bench palmpot plantstand fern bin'),
      farm: T('firewood ricesack fishtrap basketstack dragonjar wheelbarrow stump shoulderpole laundryrack plantstand grill crate bicycle'),
    };
    const kind = (o, m) => home[o.m] ? o.m : m.river ? null : isHouse(o.m) ? (m.house > 30 && m.house !== 45 ? 'modern' : m.house > 20 ? 'woodhouse' : 'thai') : /^shop|^store|^gunshop/.test(o.m) ? 'shop' : ['warehouse', 'den', 'mill', 'gas'].includes(o.m) ? 'work' : ['office', 'school', 'policestation', 'station', 'market'].includes(o.m) ? 'civic' : ['ubosot', 'bophit', 'sala', 'chedi', 'chedi_white', 'prang', 'prang_b', 'wihan'].includes(o.m) ? 'holy' : ['hut', 'barn', 'farmstand'].includes(o.m) ? 'farm' : null;
    /** Doors near the outer walls: [x, z, half width]. */
    const doorways = (k) => { if (!exits.has(k)) exits.set(k, (A.models[k].doors ?? []).filter((q) => q[8] < 3 && q[2] < 3).map((q) => [q[1] + Math.cos(q[4]) * q[5] / 2, q[3] - Math.sin(q[4]) * q[5] / 2, q[5] / 2])); return exits.get(k); };
    const ruin = ['chedi', 'chedi_white', 'prang', 'prang_b', 'wihan'];
    for (const o of [...items]) {
      const m = A.models[o.m];
      if (!big(o)) continue;
      const K = kind(o, m);
      if (!K) continue;
      const c = Math.cos(o.yaw), t = Math.sin(o.yaw), E = doorways(o.m), old = ruin.includes(o.m);
      for (const side of [0, 1, 2, 3]) {
        const along = side % 2 ? m.max[2] - m.min[2] : m.max[0] - m.min[0], n = Math.min(old ? 2 : 7, Math.round(along / (old ? 12 : 3.1) * (.55 + .7 * d()))), L = d() < .3 ? POTS : KIT[K];
        for (let i = 0; i < n; i++) {
          const k = pick(L), q = reachOf(k), f = (i + .2 + .6 * d()) / n * along, e = q + .14 + d() * .25, w = (d() - .5) * .35;
          const [a, b, y] = side === 0 ? [m.min[0] + f, m.max[2] + e, 0] : side === 1 ? [m.max[0] + e, m.min[2] + f, Math.PI / 2] : side === 2 ? [m.min[0] + f, m.min[2] - e, Math.PI] : [m.min[0] - e, m.min[2] + f, -Math.PI / 2];
          if (E.some(([u, v, h]) => (side % 2 ? Math.abs(b - v) : Math.abs(a - u)) < h + q + .35)) continue;                           // the way out
          if (!side && Math.abs(a) < 1.1 + q && !E.length) continue;
          const X = o.x + a * c + b * t, Z = o.z - a * t + b * c;
          add(k, X, Z, o.yaw + y + w, undefined, { road: 3.5 });
        }
      }
    }
  }
}
// The farms of the neighbours come last of all, so that the numbers of everything else stay the same. Trees that stand where the beds and the house go move to the back of the land.
for (let k = 1; k < steads.length; k++) {
  const s = steads[k], hw = farm.w / 2 + 4, hd = farm.d / 2 + 4, H = (x, z) => landY(x, z), old = new Map(items.filter((o) => Math.abs(o.x - s.x) < hw + 12 && Math.abs(o.z - s.z) < hd + 12).map((o) => [o, H(o.x, o.z)]));
  for (let j = 0; j < GN; j++) for (let i = 0; i < GN; i++) { const q = Math.max(Math.abs(G0 + i * GRID - s.x) - hw, Math.abs(G0 + j * GRID - s.z) - hd); if (q < 12 && roadD[j * GN + i] > 0) HN[j * GN + i] = lerp(LAND, HN[j * GN + i], smooth(0, 12, q)); }
  let n = 0;
  for (const [o, y] of old) {
    if (A.models[o.m].kind === 'tree' && o.z > s.z - 52 && ((o.x > s.x - 62 && o.x < s.x + 28 && o.z < s.z + 50) || (Math.abs(o.x - s.x + 4) < 6 && o.z > s.z && o.z < s.z + 50 + s.gap))) { o.was ??= { m: o.m, x: o.x, z: o.z }; o.x = s.x - 58 + (n % 9) * 13 + Math.floor(n / 9) * 6; o.z = s.z - 41 + (n % 2) * 4; n++; }
    o.y += H(o.x, o.z) - y;
  }
  const at = (m, x, z, yaw = 0, c) => put(m, s.x + x, s.z + z, yaw, c, landY(s.x + x, s.z + z) - .02);
  s.home = put('hut', s.x - 44, s.z + 26); s.home.lm = `farm${k}`;
  for (const [m, x, z, yaw] of [['barn', -22, 27, 0], ['board', 9, 43, 0], ['pump', -54, 6, 0], ['scarecrow', -28, -3, .3], ['scarecrow', 4, -17, -.4]]) put(m, s.x + x, s.z + z, yaw).lm = `farm${k}`;
  for (const [m, x, z, yaw] of [['buffalo', 47, 14, .6 + k], ['buffalo_lie', 42, -2, 2.1 * k], ['haystack', 36, 8, k], ['dragonjar', -50.5, 31.5, 0], ['dragonjar', -51.6, 30.4, 1], ['firewood', -37, 26, 1.57], ['plantstand', -49.5, 21, -1.57], ['basketstack', -28.6, 34.6, .4], ['wheelbarrow', -15.4, 34.5, 2.2], ['ricesack', -14.8, 32.8, .5]]) at(m, x, z, yaw);
  for (const [m, x, z, q] of [['mango', -60, 40, 1], ['raintree', 54, 34, .9], ['banana', -60, 12, 1], ['banana', -57, 34, .9], ['coconut', 30, 38, 1], ['bougainvillea', -33, 41, .7]]) { const o = at(m, x, z, (x * 7 + k) % 6, [.95, 1, .9]); o.s = q; }
}
// The yards of the hens, after everything else for the same reason. What stood there goes to the back of it.
for (const [k, s] of steads.entries()) {
  const X = s.x + pen.x, Z = s.z + pen.z, W = pen.w / 2, D = pen.d / 2; let n = 0;
  for (const o of items) if (Math.abs(o.x - X) < W + 2.4 && Math.abs(o.z - Z) < D + 2.4) { o.was ??= { m: o.m, x: o.x, z: o.z }; o.x = s.x + 32 + n * 5; o.z = s.z - 9 - (n++ % 2) * 4; o.y = landY(o.x, o.z) - .03; }
  const set = (m, x, z, yaw = 0) => { const o = put(m, X + x, Z + z, yaw); o.lm = `farm${k}`; o.pen = k; };
  for (let i = 0; i < 10; i++) { const x = (i - 4.5) * 1.5; set('henfence', x, -D); if (i !== 5 && i !== 6) set('henfence', x, D); if (i < 8) for (const q of [-1, 1]) set('henfence', q * W, (i - 3.5) * 1.5, Math.PI / 2); }
  for (const [m, x, z] of [['henfeeder', -2.6, -1.2], ['henwater', 3.2, -.6], ['nestbox', -5.6, -4.9], ['nestbox', -4.6, -4.9], ['nestbox', -3.6, -4.9], ['henroost', 3.6, -4.2], ['hencrate', 5.4, 4.6]]) set(m, x, z);
}
steads[0].home = items.find((o) => o.lm === 'farm' && o.m === 'hut');
export const inIsland = inRing;
export const isBuilding = (m) => ['building', 'temple', 'ruin'].includes(A.models[m].kind);
export function place(x, z) {
  for (const l of landmarks) if (Math.abs(x - l.x) < l.w / 2 + 20 && Math.abs(z - l.z) < l.d / 2 + 20) return l.name;
  if (sample(water, x, z) < 0) return x > 900 && z < 700 ? 'แม่น้ำป่าสัก' : z < -430 && x > -1500 ? 'คลองเมือง' : Math.hypot(x - LAKE.x, z - LAKE.z) < 150 ? 'บึงพระราม' : 'แม่น้ำเจ้าพระยา';
  if (Math.hypot(x - farm.x, z - farm.z) < 420) return 'ทุ่งนาบ้านเรา';
  if (inRing(x, z)) return x > 180 ? 'ย่านตัวเมืองเก่า' : x > -500 ? 'อุทยานประวัติศาสตร์' : 'ฝั่งตะวันตกของเกาะเมือง';
  return z < -500 ? 'ทุ่งนาทางเหนือ' : z > 900 ? 'ฝั่งใต้นอกเกาะเมือง' : x > 1000 ? 'ย่านสถานีรถไฟ' : 'ทุ่งนาฝั่งตะวันตก';
}
export { hash2 };
