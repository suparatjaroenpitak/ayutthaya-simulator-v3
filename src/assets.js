// Loads the packs made by tools/*.py and builds the one material that everything in the city shares.
import * as THREE from 'three';
import { prepare } from './grip.js';

export const U = { uNight: { value: 0 }, uIn: { value: 0 }, uTime: { value: 0 }, uC: { value: null }, uN: { value: null }, uBones: { value: null }, uP: { value: null }, uMetal: { value: [] }, uRel: { value: [] }, uTile: { value: [] }, uPom: { value: 0 }, uWet: { value: 0 }, uDith: { value: -1 }, uAge: { value: 1 }, uNoise: { value: null } };
{ const d = new Uint8Array(65536); let s = 7; for (let i = 0; i < d.length; i++) { s = (s * 1103515245 + 12345) & 0x7fffffff; d[i] = s >> 16; } const t = U.uNoise.value = new THREE.DataTexture(d, 256, 256, THREE.RedFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; }
export const A = { layers: [], L: {}, models: {}, clips: {}, geo: {}, ultra: false };
const base = import.meta.env?.BASE_URL ?? './';
// A second output for the screen-space passes: view normal (octahedral), roughness, reflectance. Transparent things leave it alone.
THREE.ShaderChunk.logdepthbuf_pars_fragment += `
layout(location = 1) out highp vec4 gInfo;
vec2 octa(vec3 n){ n /= abs(n.x) + abs(n.y) + abs(n.z); return n.z >= 0. ? n.xy : (1. - abs(n.yx)) * vec2(n.x >= 0. ? 1. : -1., n.y >= 0. ? 1. : -1.); }
`;
THREE.ShaderChunk.tonemapping_fragment += `
gInfo = vec4(0.);
#if defined(STANDARD) && defined(OPAQUE)
gInfo = vec4(octa(normal), material.roughness, max(.04, metalnessFactor));
#endif
`;
// Air instead of a grey veil: thin haze that lies low, layers the distance, and glows towards the sun.
THREE.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\nvarying vec3 vFogV;\n#endif';
THREE.ShaderChunk.fog_vertex = '#ifdef USE_FOG\nvFogV = mvPosition.xyz;\n#endif';
THREE.ShaderChunk.fog_pars_fragment = '#ifdef USE_FOG\nuniform vec3 fogColor; varying vec3 vFogV; uniform float fogDensity;\n#endif';
THREE.ShaderChunk.fog_fragment = `#ifdef USE_FOG
{ float fd = length(vFogV), fy = dot(vFogV, viewMatrix[1].xyz) / 70.; vec3 fc = fogColor;
  float fo = fogDensity * max(0., fd - 30.) * exp(-max(0., cameraPosition.y - 2.) / 70.) * (abs(fy) < .01 ? 1. : (1. - exp(-fy)) / fy);
#if defined(STANDARD) && NUM_DIR_LIGHTS > 0
  fc += directionalLights[0].color * .07 * pow(max(0., dot(vFogV / max(fd, .001), directionalLights[0].direction)), 7.);
#endif
  gl_FragColor.rgb = mix(gl_FragColor.rgb, fc, 1. - exp(-fo)); }
#endif`;
/** Value noise and slow cloud shadows, shared by the ground and everything that stands on it. */
export const NOISE = `
uniform sampler2D uNoise;
float vn(vec2 p){ vec2 i = floor(p), f = p - i; return textureLod(uNoise, (i + f * f * (3. - 2. * f) + .5) / 256., 0.).r; }      // one read instead of four hashes
float clouds(vec2 p, float t){ return mix(.58, 1.06, smoothstep(.30, .56, vn(p * .0062 + t * vec2(.012, .007)))); }`;
const VER = typeof __ASSETS__ === 'undefined' ? {} : __ASSETS__;      // code of the content of every file, see vite.config: files of two versions never mix
export const url = (p) => base + 'assets/' + p + (VER[p] ? '?v=' + VER[p] : '');

async function get(p, kind, onBytes) {
  const r = await fetch(url(p));
  if (!r.ok) throw new Error(`โหลด ${p} ไม่ได้ (${r.status})`);
  let d = await r[kind]();
  if (p.endsWith('.pack')) {                                      // gzip; some servers already unpack it on the way
    const b = new Uint8Array(d, 0, 2);
    if (b[0] === 0x1f && b[1] === 0x8b) d = await new Response(new Blob([d]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  }
  onBytes?.(p);
  return d;
}

export const text = (p) => get(p, 'text'), bytes = (p) => get(p, 'arrayBuffer');

async function textureArray(names, suffix, srgb, onStep, N = 512, dir = 'tex', height = false, sheet = false) {      // sheet: the pictures of the people, nothing repeats
  const data = new Uint8Array(N * N * 4 * names.length);
  const cv = document.createElement('canvas');
  cv.width = cv.height = N;
  const cx = cv.getContext('2d', { willReadFrequently: true });
  const ims = await Promise.all(names.map((n) => get(`${dir}/${n}_${suffix}.webp`, 'blob', onStep).then((b) => createImageBitmap(b, { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))));
  const hs = height ? await Promise.all(names.map((n) => get(`${dir}/${n}_h.webp`, 'blob', onStep).then((b) => createImageBitmap(b)))) : null;
  ims.forEach((im, i) => {
    cx.setTransform(1, 0, 0, sheet ? 1 : -1, 0, sheet ? 0 : N);              // v = 1 is the top of the picture
    cx.clearRect(0, 0, N, N);
    cx.drawImage(im, 0, 0, N, N);
    im.close();
    const d = cx.getImageData(0, 0, N, N).data, sum = [0, 0, 0, 0];
    // a canvas forgets the colour of clear texels; give them the average leaf colour or leaves get black rims
    for (let k = 0; k < d.length; k += 4) if (d[k + 3] > 200) { sum[0] += d[k]; sum[1] += d[k + 1]; sum[2] += d[k + 2]; sum[3]++; }
    if (sum[3] && sum[3] < N * N) for (let k = 0; k < d.length; k += 4) if (d[k + 3] < 40) for (let c = 0; c < 3; c++) d[k + c] = sum[c] / sum[3];
    data.set(d, i * N * N * 4);
    if (hs) { cx.drawImage(hs[i], 0, 0, N, N); hs[i].close(); const h = cx.getImageData(0, 0, N, N).data; for (let k = 0, o = i * N * N * 4 + 3; k < h.length; k += 4, o += 4) data[o] = h[k]; }   // height rides in alpha
  });
  if (hs && !sheet) {                                // a small copy of the heights stays here for the modelled relief (fine.js); rows start at v = 0 like the texture
    const H = A.heights = new Uint8Array(names.length * 65536), k = N / 256;
    for (let i = 0; i < names.length; i++) for (let y = 0; y < 256; y++) for (let x = 0; x < 256; x++) H[i * 65536 + y * 256 + x] = data[(i * N * N + y * k * N + x * k) * 4 + 3];
  }
  const t = new THREE.DataArrayTexture(data, N, N, names.length);
  t.wrapS = t.wrapT = sheet ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = N > 512 ? 12 : N < 512 ? 2 : 4;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  t.onUpdate = () => { t.image.data = null; };       // the GPU has it now
  return t;
}

/** The painted pictures of the sixteen people: colour, and in alpha the relief (of hair: how dense it is). */
const portraits = (L, N, step) => textureArray(L.map((k) => 'p_' + k), 'c', true, step, N, N > 512 ? 'texu' : 'tex', true, true);

/** part = [first vertex, vertices, first index, indices]: only this piece of the pack, for one model. keep: the arrays are read again later. */
function packGeometry(info, buf, skinned, part, keep) {
  if (part) {
    const [v, nv, i, ni] = part, a = new Uint8Array(nv * 32 + ni * 4), end = info.vertices * 32;
    a.set(new Uint8Array(buf, v * 32, nv * 32)); a.set(new Uint8Array(buf, end + i * 4, ni * 4), nv * 32);
    return Object.assign(packGeometry({ vertices: nv, indices: ni }, a.buffer, false, null, keep), { v, i });
  }
  const STR = 32, nv = info.vertices, ni = info.indices;
  // one GPU buffer would be enough; three keeps one per typed view, so the small ones are copied out compactly
  const small = new Uint8Array(nv * 12);
  const all = new Uint8Array(buf, 0, nv * STR);
  for (let i = 0; i < nv; i++) small.set(all.subarray(i * STR + 20, i * STR + 32), i * 12);
  const pos = new Float32Array(nv * 5), src = new Float32Array(buf, 0, nv * 8);
  for (let i = 0; i < nv; i++) for (let k = 0; k < 5; k++) pos[i * 5 + k] = src[i * 8 + k];
  const P = new THREE.InterleavedBuffer(pos, 5), B = new THREE.InterleavedBuffer(small, 12), Bi = new THREE.InterleavedBuffer(new Int8Array(small.buffer), 12);
  if (!keep) for (const q of [P, B, Bi]) q.onUpload(function () { this.array = new this.array.constructor(0); });          // the GPU has it now
  const at = {
    position: new THREE.InterleavedBufferAttribute(P, 3, 0), uv: new THREE.InterleavedBufferAttribute(P, 2, 3),
    normal: new THREE.InterleavedBufferAttribute(Bi, 3, 0, true), aAO: new THREE.InterleavedBufferAttribute(Bi, 1, 3, true),
    aCol: new THREE.InterleavedBufferAttribute(B, 3, 4, true), aLay: new THREE.InterleavedBufferAttribute(B, 3, 8, false),
  };
  const idx = new Uint32Array(buf.slice(nv * STR, nv * STR + ni * 4));
  if (skinned) {
    const w = new THREE.InterleavedBuffer(new Uint8Array(buf.slice(nv * STR + ni * 4)), 8);
    at.aBone = new THREE.InterleavedBufferAttribute(w, 4, 0, false);
    at.aWeight = new THREE.InterleavedBufferAttribute(w, 4, 4, true);
  }
  return { at, idx, v: 0, i: 0 };
}

const LEAVES = new Set();                         // numbers of the layers with holes in them
/** Geometry of one [firstVertex, vertices, firstIndex, indices] range (own index, shared vertices). */
export function rangeGeometry(pack, ranges, bounds) {
  const n = ranges.reduce((s, r) => s + r[3], 0), ix = new Uint32Array(n);
  let o = 0;
  for (const [v0, , i0, c] of ranges) for (let i = 0; i < c; i++) ix[o++] = pack.idx[i0 - pack.i + i] + v0 - pack.v;
  const g = new THREE.BufferGeometry(), la = pack.at.aLay.data.array;
  if (la.length) { let leaf = false; for (let i = 0; i < n && !leaf; i += 3) leaf = LEAVES.has(la[ix[i] * 12 + 8]); g.userData.solid = !leaf; }
  for (const k in pack.at) g.setAttribute(k, pack.at[k]);
  g.setIndex(new THREE.BufferAttribute(ix, 1));
  g.boundingSphere = bounds ?? new THREE.Sphere(new THREE.Vector3(), 1e6);
  return g;
}

const packs = ['buildings', 'props', 'things', 'trees', 'vehicles', 'farm', 'people'];
const LATE = ['arms', 'houses'];                                  // the thirty guns and the fifty houses: their list at the start, their geometry while the menu is open
const WOODK = 3;                                 // the grain of the wood texture is that much finer than its tile says
export const REL = { RuinBrick: .035, BrickNew: .018, Paving: .012, OldStucco: .014, Concrete: .005, Soil: .06, Wood: .008, PaintedWood: .005, Bark: .035, Straw: .02, RoofTile: .025, Asphalt: .008 };

/** Which piece of a pack belongs to which model: they follow each other. */
function pieces(info) {
  const L = Object.keys(info.models).map((k) => { const m = info.models[k]; return [k, m.lod[0][0], m.lod[0][2]]; }).sort((a, b) => a[1] - b[1]);
  return L.map(([k, v, i], n) => [k, [v, (L[n + 1]?.[1] ?? info.vertices) - v, i, (L[n + 1]?.[2] ?? info.indices) - i]]);
}
const breathe = (t) => (performance.now() - t.t > 8 ? new Promise((r) => setTimeout(() => { t.t = performance.now(); r(); }, 0)) : null);

function unpack(info, buf, skinned, only, part) {
  const pack = packGeometry(info, buf, skinned, part);
  for (const k of only ? [only] : Object.keys(info.models)) {
    const m = info.models[k];
    m.pack = pack;
    m.reach = Math.max(m.size?.[0] ?? 1, m.size?.[1] ?? 1) / 2;
    m.id = k;
    m.geo = Object.assign(m.lod.map((r) => (r[3] ? rangeGeometry(pack, [r]) : null)), m.geo?.h ? { h: m.geo.h } : {});
    m.hold?.forEach((r, i) => { m.geo['x' + i] = rangeGeometry(pack, [r]); });         // what a person carries
    if (m.pane) m.geo.pane = rangeGeometry(pack, [m.pane]);          // clear glass
    if (m.in) m.geo.in = rangeGeometry(pack, [m.in]);                // furniture and stairs, drawn only near the building
    m.wait = false;
    A.models[k] = m;
  }
}
async function later(p, info) {
  for (let i = 0; i < 6; i++) try {
    const buf = await get(p + '.pack', 'arrayBuffer'), t = { t: performance.now() };
    for (const [k, part] of pieces(info)) { unpack(info, buf, false, k, part); await breathe(t); }                      // a buffer per house: only the kinds that are near go to the graphics card
    return true;
  } catch (e) { console.warn(e); await new Promise((r) => setTimeout(r, 1500 * 2 ** i)); }
  return false;
}

/** The light set of phones (tools/lean.mjs): fewer triangles on the same points, and the far level from which whole blocks are made. */
async function loadLean(step) {
  const info = await get('lean.json', 'json', step), buf = await get('lean.pack', 'arrayBuffer', step), nv = info.vertices;
  A.lean = { info, ix: new Uint16Array(buf, nv * 32, info.indices), pos: new Float32Array(buf, 0, nv * 8), b: new Uint8Array(buf, 0, nv * 32), i8: new Int8Array(buf, 0, nv * 32) };
}

/** Geometry of a model in the light set, or null where the normal one is light enough. */
export function light(m, l) {
  const q = A.lean?.info.models[m.id], e = q && (l === 'in' ? q.in : l[0] === 'x' ? q.hold?.[l[1]] : q.lod[l]);
  if (!e) return null;
  const g = rangeGeometry({ at: m.pack.at, idx: A.lean.ix, v: m.pack.v, i: 0 }, [[e[2], 0, e[0], e[1]]]);
  g.userData.solid = !!m.geo[l]?.userData.solid;
  return g;
}

export async function loadAll(progress, small = false, lean = false) {
  const L = await get('layers.json', 'json');
  A.layers = L;
  L.forEach((l, i) => { A.L[l.name] = i; if (['Leaf', 'Palm', 'Grass', 'Flower', 'Blade'].includes(l.name)) LEAVES.add(i); });
  let done = 0;
  const N = small ? 256 : 512, total = L.length * 2 + packs.length * 2 + LATE.length + 1 + (lean ? 2 : 0);
  const step = () => progress?.(++done / total);
  const [c, n, clips, ...ps] = await Promise.all([
    textureArray(L.map((l) => l.name), 'c', true, step, N), textureArray(L.map((l) => l.name), 'n', false, step, N), get('clips.pack', 'arrayBuffer', step),
    ...packs.map(async (p) => [p, await get(p + '.json', 'json', step), await get(p + '.pack', 'arrayBuffer', step)]), lean ? loadLean(step) : null,
  ]);
  ps.pop();
  A.held = get('hold.json', 'json').then((h) => { A.hold = h; for (const k in h) for (const q of h[k].g ?? []) h[k].s.push([q[4], 1, q[5], 1]); return true; }, (e) => { console.warn(e); return false; });      // what holds what in a building: needed when one breaks
  A.late = A.held;
  A.seats = {}; get('seats.json', 'json').then((s) => { A.seats = s; }, (e) => console.warn(e));      // chairs, sofas and beds that are part of a building, see tools/seats.py
  A.texN = N;
  U.uC.value = c;
  U.uN.value = n;
  for (const p of LATE) { const info = await get(p + '.json', 'json', step); for (const k in info.models) { const m = A.models[k] = info.models[k]; m.reach = Math.max(m.size[0], m.size[1]) / 2; m.id = k; m.geo = {}; m.wait = true; } A.late = Promise.all([A.late ?? true, later(p, info)]).then((r) => r.every(Boolean)); }
  U.uMetal.value = L.map((l) => l.metal);
  U.uRel.value = L.map((l) => REL[l.name] ?? 0);
  U.uTile.value = L.map((l) => l.name === 'Wood' ? l.tile / WOODK : l.tile);
  for (const [p, info, buf] of ps) {
    unpack(info, buf, p === 'people');
    if (p === 'people') {
      A.clips = info.clips;
      A.bones = info.bones;
      A.joints = info.joints;
      const b = prepare(info, clips);
      A.boneData = b.data;
      A.frames = info.frames;
      A.extra = info.extra;
      A.people = Object.keys(info.models);
      U.uP.value = await portraits(A.people, 512);
      const t = new THREE.DataTexture(A.boneData, b.width, b.height, THREE.RGBAFormat, THREE.FloatType);
      t.needsUpdate = true;
      U.uBones.value = t;
      A.boneW = b.width;
    }
  }
}

/** The dense level of the models: all of them, or only the small sets (people, props). */
export const SMALL = ['people', 'props'], ALL = [...packs, ...LATE];
const fine = {};
export async function loadDense(names, step) {
  await Promise.all(names.map((p) => fine[p] ??= densePack(p, step).catch((e) => { delete fine[p]; throw e; })));
}
async function densePack(p, step) {
  const ps = [[p, ...await Promise.all([get(`u_${p}.json`, 'json', step), get(`u_${p}.pack`, 'arrayBuffer', step)])]];
  for (const [p, info, buf] of ps) {
    const split = LATE.includes(p) ? new Map(pieces(info)) : null, all = split ? null : packGeometry(info, buf, p === 'people', null, true), t = { t: performance.now() };
    if (split) await A.late;
    for (const k in info.models) {
      const m = A.models[k], e = info.models[k];
      if (!m) continue;
      const pack = all ?? packGeometry(info, buf, false, split.get(k), true);
      if (split) await breathe(t);
      m.geo.h = rangeGeometry(pack, [e.lod[0]]); m.set = p;
      m.hd = { pack, chunks: e.chunks, lod: e.lod[0] };             // same chunk numbers as the base model
      if (p === 'people') { if (e.hold[0]) m.geo.xh = rangeGeometry(pack, [e.hold[0]]); }
    }
  }
}

/** The ultra level of phones: what is met close by and is small enough for the memory of the device (GB, as far as the browser tells). Houses keep their normal level. */
export const mobileSet = (mem) => (mem >= 8 ? [...SMALL, 'vehicles', 'trees', 'farm', 'things', 'arms'] : mem >= 6 ? [...SMALL, 'vehicles', 'trees'] : SMALL);

/** Puts new textures on the graphics card and looks whether they really are there. A card without room for them raises an error or hands out black
    pictures; then they are given back and this throws, and the game keeps the ones it has. */
function arrive(...L) {
  const R = A.R, gl = R?.getContext();
  if (!gl) return;
  for (let i = 0; i < 9 && gl.getError(); i++);
  let bad = gl.isContextLost();
  const old = gl.getParameter(gl.READ_FRAMEBUFFER_BINDING), fb = gl.createFramebuffer(), px = new Uint8Array(1024);
  for (const t of L) {
    if (bad) break;
    const { width: w, depth } = t.image;
    R.initTexture(t);
    if (gl.getError()) { bad = true; break; }
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, fb);
    for (const z of [0, depth >> 1, depth - 1]) {
      gl.framebufferTextureLayer(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, R.properties.get(t).__webglTexture, 0, z);
      if (gl.checkFramebufferStatus(gl.READ_FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) continue;
      gl.readPixels(w >> 1, w >> 1, 16, 16, gl.RGBA, gl.UNSIGNED_BYTE, px);
      if (!px.some(Boolean)) bad = true;
    }
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, old);
  }
  gl.deleteFramebuffer(fb);
  if (bad || gl.getError()) { for (const t of L) t.dispose(); throw new Error('no room on the graphics card for the textures'); }
}

/** From the 256 px textures of the lowest level to those of 512 px. */
export async function sharper() {
  if (A.texN >= 512) return;
  const L = A.layers.map((l) => l.name), [c, n] = await Promise.all([textureArray(L, 'c', true), textureArray(L, 'n', false)]);
  if (A.ultra) { c.dispose(); n.dispose(); return; }
  arrive(c, n);
  for (const [k, t] of [['uC', c], ['uN', n]]) { U[k].value.dispose(); U[k].value = t; }
  A.texN = 512;
}

/** A phone leaves the full ultra level: its textures and the dense models it cannot carry go. Gives the names of the models that lost theirs. */
export async function dropUltra(keep) {
  if (!A.ultra) return [];
  if (A.ultra === 'phone') { A.ultra = false; return []; }        // it has nothing that the other levels could not carry
  A.ultra = false; A.texN = 0;
  try { await sharper(); const p = await portraits(A.people, 512); U.uP.value.dispose(); U.uP.value = p; } catch (e) { A.ultra = true; throw e; }
  const L = Object.values(A.models).filter((m) => m.set && !keep.includes(m.set));
  for (const m of L) { delete fine[m.set]; delete m.geo.h; delete m.geo.x; m.hd = m.set = undefined; }
  return L.map((m) => m.id);
}

/** The ultra set: 1024 px textures with height, and the dense level of every model. About 60 MB, once.
    phone: names of the dense sets its memory can hold. Its textures stay at 512 px: those of 1024 px take almost half a gigabyte on the graphics card. */
export async function loadUltra(progress, phone) {
  if (A.ultra) return;
  if (phone) {
    let i = 0;
    await loadDense(phone, () => progress?.(Math.min(1, ++i / phone.length / 2)));
    await sharper();
    A.ultra = 'phone';
    return;
  }
  const L = A.layers.map((l) => l.name), total = (L.length * 3 + A.people.length * 2) + ALL.length * 2;
  let done = 0;
  const step = () => progress?.(++done / total);
  const [c, n, p] = await Promise.all([textureArray(L, 'c', true, step, 1024, 'texu'), textureArray(L, 'n', false, step, 1024, 'texu', true), portraits(A.people, 1024, step), loadDense(ALL, step)]);
  arrive(c, n, p);
  for (const [k, t] of [['uC', c], ['uN', n], ['uP', p]]) { U[k].value.dispose(); U[k].value = t; }
  U.uPom.value = 1;
  A.ultra = true;
}

// ------------------------------------------------------------------ the light shading of phones
/** on: phones shade with plain diffuse light, one shadow sample and a painted sky instead of the full physical set. Changed by World.setLean. */
export const LITE = { on: false, top: { value: new THREE.Color() }, hor: { value: new THREE.Color() }, env: { value: .5 } };
const LBODY = /* glsl */`
#undef RE_Direct
#undef RE_IndirectDiffuse
#undef RE_IndirectSpecular
#define RE_Direct RE_DirectL
#define RE_IndirectDiffuse RE_IndirectL
#define RE_IndirectSpecular RE_ShineL
uniform vec3 uTopL, uHorL; uniform float uEnvL;
vec3 skyL(float y){ return y < 0. ? uHorL * mix(1., .25, min(1., -y * 5.)) : mix(uHorL, uTopL, sqrt(y) * .8); }
void RE_DirectL(const in IncidentLight L, const in vec3 p, const in vec3 n, const in vec3 v, const in vec3 cn, const in PhysicalMaterial m, inout ReflectedLight r){
  vec3 e = saturate(dot(n, L.direction)) * L.color; r.directDiffuse += e * RECIPROCAL_PI * m.diffuseContribution;
  if (m.roughness < .5) { float g = 2. / (m.roughness * m.roughness + .004); r.directSpecular += e * m.specularColorBlended * min(8., g * .04) * pow(saturate(dot(n, normalize(L.direction + v))), min(g * 4., 400.)); }
}
void RE_IndirectL(const in vec3 e, const in vec3 p, const in vec3 n, const in vec3 v, const in vec3 cn, const in PhysicalMaterial m, inout ReflectedLight r){ r.indirectDiffuse += e * RECIPROCAL_PI * m.diffuseContribution; }
void RE_ShineL(const in vec3 s, const in vec3 cs, const in vec3 p, const in vec3 n, const in vec3 v, const in vec3 cn, const in PhysicalMaterial m, inout ReflectedLight r){
  float f = 1. - saturate(dot(n, v)); f *= f; f *= f; r.indirectSpecular += s * mix(m.specularColorBlended, vec3(1.), f * saturate(1. - m.roughness)); }`;
const chunk = (k, L) => L.reduce((t, [a, b]) => { if (typeof a === 'string' ? !t.includes(a) : !a.test(t)) console.warn('three.js has changed:', k); return t.replace(a, b); }, THREE.ShaderChunk[k]);
/** Swaps the costly parts of a standard material's shader. */
export function lighten(s) {
  s.uniforms.uTopL = LITE.top; s.uniforms.uHorL = LITE.hor; s.uniforms.uEnvL = LITE.env;
  s.fragmentShader = s.fragmentShader
    .replace('c2 = vn(vWorld.zy * 2.3 + 5.);', 'c2 = .5;')
    .replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>' + LBODY)
    .replace('#include <lights_physical_fragment>', `PhysicalMaterial material; material.diffuseColor = diffuseColor.rgb; material.diffuseContribution = diffuseColor.rgb * (1. - metalnessFactor); material.metalness = metalnessFactor;
      material.roughness = max(roughnessFactor, .045); material.specularColor = vec3(.04); material.specularColorBlended = mix(vec3(.04), diffuseColor.rgb, metalnessFactor); material.specularF90 = 1.;`)
    .replace('#include <lights_fragment_begin>', chunk('lights_fragment_begin', [[/material\.dfg = textureLod[^;]*;/, 'material.dfg = vec2(.95, .02);'], [/material\.multiScatteringCompensation = [^;]*;/, '']]))
    .replace('#include <lights_fragment_maps>', `{ float up = inverseTransformDirection(geometryNormal, viewMatrix).y; irradiance += PI * uEnvL * mix(uHorL, uTopL, .22 + .26 * up);
      if (material.roughness < .6) { vec3 rf = inverseTransformDirection(reflect(-geometryViewDir, geometryNormal), viewMatrix); radiance += uEnvL * smoothstep(.6, .4, material.roughness) * skyL(rf.y); } }`)
    .replace('#include <shadowmap_pars_fragment>', chunk('shadowmap_pars_fragment', [[/shadow = \(\s*texture\( shadowMap, vec3\( shadowCoord\.xy \+ vogelDiskSample\( 0, 5, phi \)[^;]*;/, 'shadow = texture(shadowMap, shadowCoord.xyz);'], [/float phi = interleavedGradientNoise\( gl_FragCoord\.xy \) \* PI2;/, '']]));
}

// ------------------------------------------------------------------ the shared material
const VHEAD = (skin) => /* glsl */`
attribute vec3 aCol; attribute vec3 aLay; attribute float aAO;
varying vec2 vUvA; varying vec3 vTint; varying float vAO; varying vec3 vWorld; flat varying float vLayer; flat varying float vFlag; flat varying float vSeed;
${skin ? 'varying vec3 vBody; flat varying float vWound; flat varying vec4 vPic; flat varying float vMean; flat varying float vSlot;' : ''}
uniform float uTime; uniform float uLeaf;
${skin ? `attribute vec4 aBone; attribute vec4 aWeight; attribute vec4 iAnim; attribute vec3 iCs; uniform highp sampler2D uBones;
mat4 boneAt(float b, float f){ int x = int(b + .5) * 3, y = int(f + .5); return mat4(texelFetch(uBones, ivec2(x, y), 0), texelFetch(uBones, ivec2(x + 1, y), 0), texelFetch(uBones, ivec2(x + 2, y), 0), vec4(0., 0., 0., 1.)); }
vec3 unpackCol(float c){ vec3 q = floor(mod(vec3(c / 65536., c / 256., c), 256.)) / 255.; return q * q; }
mat4 skinAt(float f){ return boneAt(aBone.x, f) * aWeight.x + boneAt(aBone.y, f) * aWeight.y + boneAt(aBone.z, f) * aWeight.z + boneAt(aBone.w, f) * aWeight.w; }
` : ''}`;
const SKIN = `mat4 skM = transpose(iAnim.z > .999 ? skinAt(iAnim.y) : iAnim.z < .001 ? skinAt(iAnim.x) : skinAt(iAnim.x) * (1. - iAnim.z) + skinAt(iAnim.y) * iAnim.z);`;
const VPOS = (skin) => /* glsl */`
#include <begin_vertex>
vLayer = aLay.x; vFlag = mod(aLay.y, 8.) + (aLay.y > 15.5 ? 8. : 0.); vAO = aAO; vUvA = uv * (abs(aLay.x - ${A.L.Wood}.) < .5 ? ${WOODK}. : 1.); vTint = aCol * (mod(aLay.y, 16.) > 7.5 ? 4. : 1.);      // 16 = old and used (8 in vFlag), 8 = brighter than its texture
${skin ? `vPic = vec4(mod(aLay.y, 16.), step(47.5, aLay.y), aCol.rg * 24.); vMean = aCol.b; vSlot = aLay.z; vFlag = 0.; vTint = vec3(1.);
vBody = position; vWound = iAnim.w; transformed = (skM * vec4(transformed, 1.)).xyz;
if (aLay.z > .5) vTint *= aLay.z < 1.5 ? iC1() : unpackCol(aLay.z < 2.5 ? iCs.x : aLay.z < 3.5 ? iCs.y : iCs.z);` : `
#ifdef USE_INSTANCING_COLOR
if (mod(vFlag, 2.) > .5) vTint *= instanceColor;
#endif`}
vec3 wp0 = transformed;
#ifdef USE_INSTANCING
vSeed = fract(dot(instanceMatrix[3].xz, vec2(.137, .311)));
#else
vSeed = .3;
#endif
if (uLeaf > .5 && aLay.x >= ${'LEAF0'}. && aLay.x <= ${'LEAF1'}.) {
  float ph = uTime * 1.6 + vSeed * 40. + transformed.x * .5 + transformed.y * .3;
  transformed += vec3(sin(ph), .3 * sin(ph * 1.7), cos(ph * .8)) * .018 * min(position.y, 9.) * (.6 + .4 * sin(uTime * .31 + vSeed * 9.));
}
vec4 wpA = vec4(transformed, 1.);
#ifdef USE_INSTANCING
wpA = instanceMatrix * wpA;
#endif
vWorld = (modelMatrix * wpA).xyz;`;
const FHEAD = /* glsl */`
uniform highp sampler2DArray uC; uniform highp sampler2DArray uN; uniform float uMetal[NL]; uniform float uRel[NL]; uniform float uTile[NL]; uniform float uNight, uIn, uPom, uWet, uDith;
// Leaves far away: the averaged alpha would turn them into solid plates, so the edge is scattered (and smoothed again by the temporal pass)
float cut(vec2 uv){ float k = clamp(log2(max(1., length(fwidth(uv)) * (512. + 512. * uPom))) * .4, 0., 1.); return mix(.42, uDith < 0. ? .54 : .14 + .52 * fract(52.9829189 * fract(dot(gl_FragCoord.xy + uDith, vec2(.06711056, .00583715)))), k); }
varying vec2 vUvA; varying vec3 vTint; varying float vAO; varying vec3 vWorld; flat varying float vLayer; flat varying float vFlag; flat varying float vSeed;
float h21(vec2 p){ p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }`;

function leafRange(s) {
  const k = [A.L.Leaf, A.L.Palm, A.L.Grass, A.L.Flower, A.L.Blade];
  return s.replace('aLay.x >= LEAF0. && aLay.x <= LEAF1.', '(' + k.map((i) => `abs(aLay.x - ${i}.) < .5`).join(' || ') + ')').replaceAll('iC1()', 'instanceColor');
}

/** solid: for models without a single leaf. Nothing is cut out of them, so the graphics card can skip what is hidden. */
export function cityMaterial({ skin = false, depth = false, glass = false, clear = false, solid = false } = {}) {
  const m = depth ? new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }) : new THREE.MeshStandardMaterial({ roughness: 1, metalness: 1 });
  m.side = THREE.DoubleSide;
  if (glass) { m.transparent = true; m.depthWrite = false; }
  if (depth) m.alphaTest = .4;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { uC: U.uC, uN: U.uN, uMetal: U.uMetal, uNight: U.uNight, uIn: U.uIn, uRel: U.uRel, uTile: U.uTile, uPom: U.uPom, uDith: U.uDith, uWet: U.uWet, uTime: U.uTime, uAge: U.uAge, uNoise: U.uNoise, uBones: U.uBones, uP: U.uP, uLeaf: { value: skin ? 0 : 1 } });
    s.defines = { ...(s.defines ?? {}), NL: A.layers.length };
    const D = `#define NL ${A.layers.length}\n`;
    let v = s.vertexShader.replace('#include <common>', '#include <common>\n' + VHEAD(skin)).replace('#include <begin_vertex>', leafRange(VPOS(skin)));
    if (skin) {
      v = depth ? v.replace('#include <begin_vertex>', SKIN + '\n#include <begin_vertex>') : v.replace('#include <beginnormal_vertex>', SKIN + '\n#include <beginnormal_vertex>\nobjectNormal = mat3(skM) * objectNormal;');
    }
    s.vertexShader = v;
    let f = s.fragmentShader.replace('#include <common>', D + '#include <common>\n' + FHEAD + NOISE + '\nuniform float uAge, uTime;' + (skin ? '\nvarying vec3 vBody; flat varying float vWound; flat varying vec4 vPic; flat varying float vMean; flat varying float vSlot; uniform highp sampler2DArray uP;\nbool bald(float a){ return vPic.y > .5 && a < mix(.47, .36, clamp(log2(max(1., length(fwidth(vUvA)) * 1024.)) * .4, 0., 1.)); }' : ''));
    const is = (...L) => '(' + L.map((k) => `abs(vLayer - ${A.L[k]}.) < .5`).join(' || ') + ')';
    const isLeaf = solid ? 'false' : '(' + ['Leaf', 'Palm', 'Grass', 'Flower', 'Blade'].map((k) => `abs(vLayer - ${A.L[k]}.) < .5`).join(' || ') + ')';
    if (depth) {
      f = f.replace('#include <map_fragment>', skin ? 'if (vPic.y > .5 && bald(texture(uP, vec3(vUvA, vPic.x)).a)) discard;' : `if (${isLeaf} && texture(uC, vec3(vUvA, vLayer)).a < cut(vUvA)) discard;`.replace(/^if \(false.*$/, ''));
    } else {
      f = f.replace('#include <color_fragment>', '').replace('#include <map_fragment>', /* glsl */`
        bool leaf = ${isLeaf}; float smoothF = 0.;
        vec2 uvA = vUvA, gx = dFdx(vUvA), gy = dFdy(vUvA);
        ${skin ? 'vec4 pc = texture(uP, vec3(vUvA, vPic.x)); if (bald(pc.a)) discard; uvA *= vPic.zw; gx *= vPic.zw; gy *= vPic.zw;' : ''}
        float rel = uRel[int(vLayer + .5)] * uPom;
        if (rel > 0. && vViewPosition.z < 16.) {                    // relief mapping: walk the eye ray through the height map
          vec3 N0 = normalize(vNormal); if (!gl_FrontFacing) N0 = -N0;
          vec3 q0 = dFdx(-vViewPosition), q1 = dFdy(-vViewPosition), a1 = cross(q1, N0), a0 = cross(N0, q0);
          vec3 T = a1 * gx.x + a0 * gy.x, Bt = a1 * gx.y + a0 * gy.y; float dt = max(dot(T, T), dot(Bt, Bt)), sc = dt == 0. ? 0. : inversesqrt(dt);
          vec3 V = normalize(vViewPosition), Vt = vec3(dot(V, T * sc), dot(V, Bt * sc), max(.18, dot(V, N0)));
          vec2 dir = -Vt.xy / Vt.z * rel / uTile[int(vLayer + .5)] * smoothstep(16., 9., vViewPosition.z);
          float n = mix(18., 7., Vt.z), st = 1. / n, h = 1., p = 1., ph = 1., pp = 1.;
          for (int i = 0; i < 18; i++) { float tx = textureGrad(uN, vec3(uvA + dir * (1. - h), vLayer), gx, gy).a; p = tx; if (p >= h) break; pp = p; ph = h; h -= st; }
          float w = clamp((ph - pp) / max(1e-4, (ph - pp) + (p - h)), 0., 1.); uvA += dir * (1. - mix(ph, h, w));
        }
        vec4 tc = textureGrad(uC, vec3(uvA, vLayer), gx, gy);
        ${solid ? '' : 'if (leaf && tc.a < cut(vUvA)) discard;'}
        bool gloss = mod(vFlag, 8.) > 3.5;                                      // polished car paint: no scratches, sharp reflections
        if (gloss) tc.rgb = vec3(.88);
        diffuseColor.rgb = tc.rgb * vTint;
        ${skin ? `{ float weave = tc.g / max(.03, textureLod(uC, vec3(.5, .5, vLayer), 10.).g), pl = dot(pc.rgb, vec3(.3, .6, .1));      // the picture of the person, the threads of the cloth on top
          diffuseColor.rgb = pc.rgb * mix(1., clamp(weave, .5, 1.6), vPic.y > .5 ? 0. : .45);
          if (min(vTint.r, min(vTint.g, vTint.b)) < .995) diffuseColor.rgb = vSlot > 2.5 ? diffuseColor.rgb * vTint : vTint * mix(vec3(pl), diffuseColor.rgb, .18) / max(vMean, .01);      // other clothes, the same folds
          if (vPic.y < .5 && vSlot < 2.5) {                          // worn clothes: washed out, dust on the knees and the shoes, dry mud at the hem
            float cl = dot(diffuseColor.rgb, vec3(.3, .6, .1)), du = vn(vBody.xy * 9. + vBody.z * 5.) * .6 + vn(vBody.zy * 31. + vBody.x * 17.) * .4, lo = 1. - smoothstep(.02, .62, vBody.y);
            diffuseColor.rgb = mix(vec3(cl) * vec3(1.06, 1., .90), diffuseColor.rgb, .80) * (.90 + .24 * du);
            diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.24, .17, .105), smoothstep(.42, .86, du * .75 + lo * .42) * (.14 + .36 * lo));
          }
        }
        if (vWound > .02) {                                          // blood on the clothes, most of it on the chest
          vec2 bq = vBody.xy * 11. + vBody.z * 6., bi = floor(bq), bf = smoothstep(0., 1., fract(bq));
          float bn = mix(mix(h21(bi), h21(bi + vec2(1., 0.)), bf.x), mix(h21(bi + vec2(0., 1.)), h21(bi + 1.), bf.x), bf.y) + .3 * (1. - min(1., abs(vBody.y - 1.2) * 1.8 + abs(vBody.x) * 1.4));
          float bk = 1.06 - .5 * vWound; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.15, .005, .004), .92 * smoothstep(bk, bk + .07, bn));
        }` : ''}
        vec3 tn = textureGrad(uN, vec3(uvA, vLayer), gx, gy).xyz;
        float puddle = smoothstep(.50, .82, .62 * vn(vWorld.xz * .23 + 9.) + .30 * vn(vWorld.xz * .9) + .16 * vn(vWorld.xz * 3.1) + .30 * (.5 - tn.z));
        float wetK = uWet > .01 && !leaf ? uWet * smoothstep(.55, .95, inverseTransformDirection(normalize(vNormal), viewMatrix).y) * vAO : 0.;
        diffuseColor.rgb *= 1. - .42 * wetK;
        ${skin ? '' : `vec3 wNor = inverseTransformDirection(normalize(vNormal), viewMatrix); if (!gl_FrontFacing) wNor = -wNor;
        bool pane = abs(vLayer - ${A.L.Window}.) < .5 && dot(tc.rgb, vec3(.33)) < .22;             // glass shows the sky, it is not a black hole
        if (pane) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.42, .47, .52), .8 * (1. - uIn));
        if (uAge > 0. && vViewPosition.z < 160.) {
          bool wallM = ${['Concrete', 'Plaster', 'OldStucco', 'BrickNew', 'RuinBrick'].map((k) => `abs(vLayer - ${A.L[k]}.) < .5`).join(' || ')};
          float far = 1. - smoothstep(90., 160., vViewPosition.z), out1 = far * (1. - uIn);
          if (abs(vLayer - ${A.L.RuinBrick}.) < .5) { float gb = dot(diffuseColor.rgb, vec3(.3, .6, .1)); diffuseColor.rgb = mix(vec3(gb), diffuseColor.rgb, .70) * vec3(1.10, 1.03, .94); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.10, .105, .06), .45 * out1 * smoothstep(.5, .85, vn(vWorld.xz * .5 + vWorld.y * .9))); }   // sun-bleached, with moss
          if (wallM && uIn > .01 && abs(wNor.y) < .5) { float gi = dot(diffuseColor.rgb, vec3(.33)); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb / max(gi, .02) * mix(gi, .42, .7), .75 * uIn); }     // indoor walls are painted, not weathered
          if (wallM) {                                                                  // age: patches, damp foot, rain streaks, dust on top
            float al = dot(vWorld.xz, normalize(vec2(-wNor.z, wNor.x) + 1e-4)), gy = vWorld.y - 2.2, side = 1. - smoothstep(.35, .7, abs(wNor.y));
            float n1 = vn(vec2(al, vWorld.y) * .31), n2 = vn(vec2(al * 1.7, vWorld.y * .16 + 7.)) * (.45 + .75 * vn(vec2(al * .37 + 11., vWorld.y * .09))), n3 = vn(vec2(al, vWorld.y) * 1.9 + 3.);
            diffuseColor.rgb *= mix(1., .80 + .36 * n1, side * far);
            float damp = side * out1 * smoothstep(.35 + 1.5 * n1, 0., gy) * (.55 + .45 * n3), run = side * out1 * smoothstep(.42, .80, n2 * .85 + n3 * .22);
            diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(.62, .55, .43), damp * .75);
            diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(.74, .66, .53), run * .50);
            diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.27, .24, .18), smoothstep(.75, .95, wNor.y) * out1 * n1 * .4);
            if (uIn > 0. && wNor.y < -.8) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.60, .59, .56) * (.85 + .15 * n1), .7 * uIn);        // a painted ceiling
            if (uIn > 0. && abs(vLayer - ${A.L.Concrete}.) < .5 && wNor.y > .9) {                    // indoors a cement floor is terrazzo tiles: chips, joints, no repeated stains
              vec2 tq = vWorld.xz / .6, tg = abs(fract(tq) - .5), tw = fwidth(tq); float chip = vn(vWorld.xz * 61.), tile = h21(floor(tq)), fine = 1. - smoothstep(4., 14., vViewPosition.z);
              vec3 tz = vec3(.47, .43, .37) * (.93 + .1 * tile + .08 * (n1 - .5)); tz = mix(tz, mix(vec3(.24, .17, .13), vec3(.66, .63, .57), step(.5, vn(vWorld.xz * 61. + 40.))), smoothstep(.66, .74, chip) * .6 * fine);
              tz *= 1. - .35 * smoothstep(.5 - .008 - tw.x, .5 - .008, max(tg.x, tg.y)) * (1. - smoothstep(8., 26., vViewPosition.z)); diffuseColor.rgb = mix(diffuseColor.rgb, tz, .92 * uIn); smoothF = uIn;
            }
          } else if (uIn > 0. && abs(vLayer - ${A.L.PaintedWood}.) < .5 && abs(wNor.y) < .5) {        // board walls indoors: paler, or the whole room turns orange
            float gi = dot(diffuseColor.rgb, vec3(.3, .6, .1)); diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(gi), diffuseColor.rgb, .62) * mix(1., .30 / max(gi, .06), .45), .8 * uIn);
          } else if (abs(vLayer - ${A.L.Asphalt}.) < .5) {                                // worn, dusty and patched road
            if (wNor.y > .9 && vViewPosition.z < 70.) {                                 // wheel tracks, mended holes, cracks, covers: u runs across the road, v along it, 4 m a unit
              vec2 rq = vUvA * 4.; float near = 1. - smoothstep(35., 70., vViewPosition.z), lane = (fract(abs(rq.x) / 3.3) - .5) * 3.3, tr = exp(-pow((abs(lane) - .78) / .30, 2.)), wob = vn(rq * vec2(.9, .12));
              diffuseColor.rgb *= 1. - .30 * near * tr * (.45 + .8 * wob); tn.z = mix(tn.z, tn.z * .8, tr * near * .6);
              vec2 pc2 = vec2(rq.x / 2.3 + 40., rq.y / 7.5), pi2 = floor(pc2), pf2 = abs(fract(pc2 + .012 * vn(rq * 5.)) - .5); float mend = step(.80, h21(pi2)) * smoothstep(.47, .462, pf2.x) * smoothstep(.43, .427, pf2.y);
              diffuseColor.rgb *= 1. - .30 * mend * near;
              float nc = vViewPosition.z < 26. ? 1. - smoothstep(14., 26., vViewPosition.z) : 0.;
              if (nc > 0.) { float rd = abs(vn(rq * .85 + 3.) - .5) + .30 * abs(vn(rq * 3.7) - .5), cr = (1. - smoothstep(.012, .040, rd)) * smoothstep(.38, .56, vn(rq * .21 + 17.)) * (1. - mend); diffuseColor.rgb *= 1. - .68 * cr * nc; }
              vec2 mc = vec2(abs(rq.x) - 1.7, mod(rq.y, 46.) - 23.); float mr = length(mc); if (mr < .42 && h21(vec2(floor(rq.y / 46.), step(0., rq.x))) > .45) { float ring = smoothstep(.42, .40, mr), bar = step(.5, fract(mc.x * 9.)) * step(.5, fract(mc.y * 9.)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.085, .08, .075) * (.8 + .5 * bar * step(mr, .34)) * (1. - .5 * step(.345, mr) * step(mr, .36)), ring * near); tn.z = mix(tn.z, .5, ring); }
            }
            float n1 = vn(vWorld.xz * .13), n2 = vn(vWorld.xz * .9 + 5.); diffuseColor.rgb *= mix(1.3, 1.22 + .75 * n1 * n1 + .22 * (n2 - .5), far); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.21, .185, .15), .28 * smoothstep(.5, .9, n1) * far);
          } else if (abs(vLayer - ${A.L.Paving}.) < .5) diffuseColor.rgb *= mix(1., .74 + .42 * vn(vWorld.xz * .55), out1);
        }
        if (vFlag > 7.5 && !leaf && !pane && uAge > 0. && vViewPosition.z < 60.) {       // used things: grime in the corners, worn edges, rust, grain. Sizes in metres along the surface, so it stays on a thing that moves
          vec2 wq = vUvA * uTile[int(vLayer + .5)] + vSeed * 13.; float near = 1. - smoothstep(30., 60., vViewPosition.z), close = 1. - smoothstep(5., 14., vViewPosition.z);
          float w0 = vn(wq * .9), w1 = vn(wq * 5.3 + 7.), w2 = close > 0. ? mix(.5, vn(wq * 41.), close) : .5, hole = 1. - smoothstep(.45, 1., vAO), lum = dot(diffuseColor.rgb, vec3(.3, .6, .1));
          float edge = close > 0. ? close * smoothstep(50., 220., length(fwidth(vNormal)) / max(1e-5, length(fwidth(vViewPosition)))) : 0.;
          bool mtl = ${is('PaintedMetal', 'Steel', 'Corrugated')}, wd = ${is('Wood', 'PaintedWood', 'Shutter')}, roof = ${is('RoofTile', 'Straw', 'Corrugated')};
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(lum), .03 + .07 * w0) * mix(1., .74 + .30 * w0 + .24 * w1, near);
          if (wd) { float gr = vn(wq * vec2(46., 2.1)), g2 = vn(wq * vec2(13., .7) + 3.); diffuseColor.rgb *= 1. + near * (.20 * (g2 - .5) + .26 * (gr - .5) * close); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.26, .215, .165), near * .5 * smoothstep(.66, .84, g2 * .6 + w1 * .3 + .25 * edge + .12 * gr)); }
          if (roof) { float st = vn(wq * vec2(7., .8) + 5.), s2 = vn(wq * vec2(23., 1.9)); diffuseColor.rgb *= 1. + near * (.55 * (st - .5) + .35 * (s2 - .5)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.085, .08, .055), near * .45 * smoothstep(.55, .85, w0 * .6 + st * .45)); }
          diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(.42, .36, .29) + vec3(.012, .009, .006), near * clamp(.75 * hole + .55 * smoothstep(.56, .86, w1 * .55 + w0 * .35 + w2 * .1), 0., .85));
          if (mtl) {
            float ch = smoothstep(.70, .76, vn(wq * 15. + 3.) * .44 + w2 * .38 + .22 * edge + .10 * hole), shine = step(.5, edge) * step(hole, .5);
            diffuseColor.rgb = mix(diffuseColor.rgb, mix(vec3(.115, .042, .018), vec3(.30, .135, .055), w2), ch * near * (1. - .75 * shine)); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.34, .33, .32), ch * near * .6 * shine); tn.z = mix(tn.z, .78, ch * near);
          } else if (!wd && !roof) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(lum * 1.15 + .05), .34 * close * smoothstep(.60, .76, w1 * .35 + w2 * .45 + .22 * edge));
        }
        if (leaf && abs(vLayer - ${A.L.Grass}.) > .5 && abs(vLayer - ${A.L.Blade}.) > .5) { float cl = vn(vWorld.xz * .9 + vWorld.y * 1.7), c2 = vn(vWorld.zy * 2.3 + 5.); diffuseColor.rgb *= mix(vec3(.80, .90, .78), vec3(1.16, 1.07, .84), vSeed) * (.62 + .42 * cl + .30 * c2); }      // no two trees alike, clumps of leaves in the crown
        if (abs(vLayer - ${A.L.Blade}.) < .5) diffuseColor.rgb *= mix(vec3(1.22, 1.02, .66), vec3(.72, .84, .66), vn(vWorld.xz * .06)) * (.82 + .3 * vn(vWorld.xz * .7));`}`)
        .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = clamp(mix(gloss ? .13 : tn.z, mix(.38, .05, puddle), wetK * .95), .05, 1.); roughnessFactor = mix(roughnessFactor, .42, smoothF);')
        .replace('#include <metalnessmap_fragment>', `float metalnessFactor = uMetal[int(vLayer + .5)]; ${skin ? '' : 'if (pane && uIn < .5) { metalnessFactor = .45; roughnessFactor = .09; }'}`)
        .replace('#include <normal_fragment_begin>', /* glsl */`
          vec3 normal = normalize(vNormal);
          if (!gl_FrontFacing && !leaf) normal = -normal;
          vec3 nonPerturbedNormal = normal;`)
        .replace('#include <normal_fragment_maps>', /* glsl */`
          if (!leaf) {
            vec3 q0 = dFdx(-vViewPosition), q1 = dFdy(-vViewPosition); vec2 s0 = gx, s1 = gy;
            vec3 q1p = cross(q1, normal), q0p = cross(normal, q0);
            vec3 T = q1p * s0.x + q0p * s1.x, Bt = q1p * s0.y + q0p * s1.y;
            float dt = max(dot(T, T), dot(Bt, Bt)), sc = dt == 0. ? 0. : inversesqrt(dt);
            vec2 nm = (tn.xy * 2. - 1.) * (gloss ? .06 : 1. + .25 * uPom) * (1. - wetK * mix(.55, .97, puddle)) * (1. - .9 * smoothF) * (1. - smoothstep(25., 90., vViewPosition.z));
            normal = normalize(T * sc * nm.x + Bt * sc * nm.y + normal * sqrt(max(.05, 1. - dot(nm, nm))));
            ${skin ? `if (vPic.y < .5 && vViewPosition.z < 14.) {                  // seams, folds, pores and wrinkles of the picture
              float dd = dot(q0, cross(q1, normal)); vec2 dh = vec2(dFdx(pc.a), dFdy(pc.a)) * .013 * smoothstep(14., 8., vViewPosition.z);
              normal = normalize(abs(dd) * normal - sign(dd) * (dh.x * cross(q1, normal) + dh.y * cross(normal, q0)));
            }` : ''}
          }`)
        .replace('#include <emissivemap_fragment>', /* glsl */`
          if (mod(floor(vFlag * .5), 2.) > .5) {
            float on = 1.;
            if (abs(vLayer - ${A.L.Window}.) < .5) on = step(.52, h21(floor(vWorld.xz * .4 + vSeed * 7.) + floor(vWorld.y / 3.2) * 3.1)) * .55;
            vec3 warm = abs(vLayer - ${A.L.Window}.) < .5 ? vec3(1., .72, .38) * (.25 + tc.rgb) : diffuseColor.rgb;
            if (on > .5 && uIn > uNight) warm = mix(vec3(.8, .92, 1.) * (.3 + tc.rgb), diffuseColor.rgb, step(.9, on));   // seen from inside by day: daylight in the panes
            totalEmissiveRadiance += warm * max(on * uNight, uIn * (abs(vLayer - ${A.L.Window}.) < .5 ? .5 * (1. - uNight) : .8)) * 1.9;
          }
          ${skin ? '' : `if (pane && uIn < .5) {                                      // the sky in the glass, a little different in every pane
            vec3 pv = normalize(vViewPosition), pr = inverseTransformDirection(reflect(-pv, normal), viewMatrix); float pf = pow(1. - clamp(dot(pv, normal), 0., 1.), 4.), pn = h21(floor(vWorld.xz * .7) + floor(vWorld.y / 1.6) * 3.7);
            totalEmissiveRadiance += fogColor * (.13 + .10 * pn + .55 * pf) * smoothstep(-.35, .25, pr.y + .25 * vn(pr.xz * 5. + vWorld.y * .4));
          }`}`)
        .replace('#include <lights_physical_fragment>', /* glsl */`#include <lights_physical_fragment>
          { float dull = leaf ? 1. : smoothstep(.35, .75, roughnessFactor) * (1. - metalnessFactor); material.specularF90 = mix(1., .12, dull); }   // rough things do not glare against the sun`)
        .replace('#include <aomap_fragment>', /* glsl */`
          float aoV = clamp(vAO, 0., 1.);
          reflectedLight.indirectDiffuse *= aoV; reflectedLight.indirectSpecular *= aoV * aoV;
          reflectedLight.directDiffuse *= mix(.62, 1., aoV);
          #if NUM_DIR_LIGHTS > 0
          reflectedLight.directDiffuse *= mix(clouds(vWorld.xz, uTime), 1., uNight);
          if (leaf) reflectedLight.directDiffuse += diffuseColor.rgb * directionalLights[0].color * .075 * pow(max(0., dot(normalize(-vViewPosition), directionalLights[0].direction)), 3.) * aoV;   // the sun shines through leaves
          #endif
          if (leaf) reflectedLight.indirectDiffuse += diffuseColor.rgb * .12 * (1. - uNight);
          ${skin ? '#if NUM_DIR_LIGHTS > 0\n if (vPic.y > .5) { float nl = dot(normal, directionalLights[0].direction); reflectedLight.directDiffuse += diffuseColor.rgb * directionalLights[0].color * vec3(.085, .028, .014) * (max(0., (nl + .45) / 1.45) - max(0., nl)) * aoV; }\n#endif' : ''}`);
      // car windows: dark tint, but reflections stay at full strength
      if (glass) f = f.replace('#include <opaque_fragment>', /* glsl */`
          vec3 sp = reflectedLight.directSpecular + reflectedLight.indirectSpecular; float gF = pow(1. - clamp(abs(dot(normalize(vViewPosition), normal)), 0., 1.), 3.), g0 = ${clear ? '.05 + .30 * gF' : '.24 + .30 * gF'}, gA = clamp(g0 + max(sp.r, max(sp.g, sp.b)), g0, .97);
          outgoingLight = (sp + (reflectedLight.directDiffuse + reflectedLight.indirectDiffuse) * g0) / gA; diffuseColor.a = gA;
          #include <opaque_fragment>`);
    }
    if (LITE.on && !depth) {
      const cut = (a, b) => { if (typeof a === 'string' ? !f.includes(a) : !a.test(f)) console.warn('light shading: nothing to change', a.slice(0, 40)); f = f.replace(a, b); };
      cut(/float rel = uRel[^]*?uvA \+= dir \* \(1\. - mix\(ph, h, w\)\);\s*\}/, '');                                   // no relief
      cut('vec4 tc = textureGrad(uC, vec3(uvA, vLayer), gx, gy);', 'vec4 tc = texture(uC, vec3(uvA, vLayer));');
      cut('vec3 tn = textureGrad(uN, vec3(uvA, vLayer), gx, gy).xyz;', 'vec3 tn = texture(uN, vec3(uvA, vLayer)).xyz;');
      cut(/float puddle = [^;]*;/, 'float puddle = 0.; if (uWet > .01) puddle = smoothstep(.50, .82, .62 * vn(vWorld.xz * .23 + 9.) + .30 * vn(vWorld.xz * .9) + .15);');
    }
    s.fragmentShader = f;
    if (!depth) { A.farLight?.(s, 'vWorld'); if (LITE.on) lighten(s); }
  };
  m.customProgramCacheKey = () => `city-${skin}-${depth}-${glass}-${clear}-${solid}-${LITE.on}`;
  return m;
}

/** Draws any number of copies per frame: begin(), push(...), end(). */
export class Batch {
  constructor(scene, geo, mat, depth, { skin = false, cap = 64, cast = true, only = false } = {}) {      // only: seen by the sun alone
    Object.assign(this, { scene, geo, mat, depth, skin, cast, only, n: 0, near: 0 });
    this.grow(cap);
  }

  /** Room for more copies. The model itself is shared and never copied, so this is cheap in the middle of a drive. */
  grow(cap) {
    const old = this.mesh, buf = (a, s) => { const b = new THREE.InstancedBufferAttribute(new Float32Array(cap * s), s).setUsage(THREE.DynamicDrawUsage); if (a) b.array.set(a.array); return b; };
    this.cap = cap;
    if (old) {
      old.dispatchEvent({ type: 'dispose' });                  // frees the old lists on the GPU, not the model
      old.instanceMatrix = buf(old.instanceMatrix, 16); old.instanceColor = buf(old.instanceColor, 3);
      if (this.skin) for (const [k, s] of [['iAnim', 4], ['iCs', 3]]) old.geometry.setAttribute(k, buf(old.geometry.attributes[k], s));
      return;
    }
    const g = new THREE.BufferGeometry();
    for (const k in this.geo.attributes) g.setAttribute(k, this.geo.attributes[k]);
    g.setIndex(this.geo.index);
    g.boundingSphere = this.geo.boundingSphere;
    const m = this.mesh = new THREE.InstancedMesh(g, this.mat, cap);
    m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.instanceColor = buf(null, 3);
    if (this.skin) for (const [k, s] of [['iAnim', 4], ['iCs', 3]]) g.setAttribute(k, buf(null, s));
    m.frustumCulled = false;
    m.castShadow = this.cast;
    m.receiveShadow = true;
    m.customDepthMaterial = this.depth;
    m.count = 0;
    // the copies that can throw a shadow into the picture come first: the shadow pass stops after them
    m.onBeforeShadow = () => { m.count = this.near; }; m.onAfterShadow = () => { m.count = this.n; };
    if (this.only) { m.onBeforeRender = () => { m.count = 0; }; m.onAfterRender = () => { m.count = this.n; }; }
    this.scene.add(m);
  }

  attrs(m = this.mesh) {
    const g = m.geometry.attributes;
    return [m.instanceMatrix, m.instanceColor, ...(this.skin ? [g.iAnim, g.iCs] : [])];
  }

  begin() { this.n = this.near = 0; }

  room(k) { if (this.n + k > this.cap) this.grow(Math.max(this.cap * 2, this.n + k)); }

  push(e, c, far = false) {                            // e: 16 numbers, c: colour triple or undefined, far: its shadow cannot be seen
    this.room(1);
    const T = this.mesh.instanceMatrix.array, a = this.mesh.instanceColor.array;
    let i = this.n;
    if (!far) { if (this.near < i) { T.copyWithin(i * 16, this.near * 16, this.near * 16 + 16); a.copyWithin(i * 3, this.near * 3, this.near * 3 + 3); i = this.near; } this.near++; }
    const o = i * 3, t = i * 16;
    for (let k = 0; k < 16; k++) T[t + k] = e[k];
    if (c) { a[o] = c[0]; a[o + 1] = c[1]; a[o + 2] = c[2]; } else a[o] = a[o + 1] = a[o + 2] = 1;
    this.n++;
    return i;
  }

  many(M, C, n) {
    this.room(n);
    this.mesh.instanceMatrix.array.set(M, this.n * 16);
    this.mesh.instanceColor.array.set(C, this.n * 3);
    this.n += n;
  }

  end() {
    this.mesh.count = this.n;
    this.mesh.castShadow = this.cast && this.near > 0;
    this.mesh.visible = this.n > 0;
    if (!this.n) return;
    for (const a of this.attrs()) { if (a.updateRanges.length === 1) a.updateRanges[0].count = this.n * a.itemSize; else { a.clearUpdateRanges(); a.addUpdateRange(0, this.n * a.itemSize); } a.needsUpdate = true; }
  }
}
