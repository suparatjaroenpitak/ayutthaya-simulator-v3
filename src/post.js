// Picture pipeline of the high and ultra levels. Everything is computed by the game itself, on any graphics card:
//   scene (colour + normals + depth, jittered, at a lower resolution)
//   -> screen-space ray tracing: ambient occlusion, one light bounce, contact shadows   -> denoise
//   -> screen-space ray traced reflections -> light shafts
//   -> temporal upscaling to the full resolution (the idea of FSR 2 / DLSS, without their code) -> bloom -> sharpening + tone curve
import * as THREE from 'three';
import { U } from './assets.js';

const VS = 'out vec2 vUv; void main(){ vUv = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(vUv * 2. - 1., 0., 1.); }';
const COMMON = /* glsl */`
precision highp float; precision highp sampler2D;
in vec2 vUv;
uniform sampler2D tDepth, tInfo, tColor; uniform mat4 uProj, uInv; uniform vec2 uRes; uniform float uFrame;
vec3 unocta(vec2 e){ vec3 n = vec3(e, 1. - abs(e.x) - abs(e.y)); if (n.z < 0.) n.xy = (1. - abs(n.yx)) * vec2(n.x >= 0. ? 1. : -1., n.y >= 0. ? 1. : -1.); return normalize(n); }
vec3 viewPos(vec2 uv, float d){ vec4 p = uInv * vec4(vec3(uv, d) * 2. - 1., 1.); return p.xyz / p.w; }
float linZ(float d){ return uProj[3][2] / (d * 2. - 1. + uProj[2][2]); }          // positive distance in front of the camera
vec3 toUv(vec3 p){ vec4 q = uProj * vec4(p, 1.); return vec3(q.xy / q.w * .5 + .5, q.w); }
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(.06711056, .00583715)))); }
vec3 ok(vec3 c){ return c.r < 6e4 && c.g < 6e4 && c.b < 6e4 && c.r > -6e4 && c.g > -6e4 && c.b > -6e4 ? c : vec3(0.); }   // one broken pixel must never reach its neighbours or the next picture
float dither(float k){ return fract(ign(gl_FragCoord.xy + k * 17.31) + uFrame * .61803399); }
`;
const TRACE = COMMON + /* glsl */`
layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1;
uniform vec3 uSun; uniform int uRays; uniform float uSunK;
void main(){
  float d = textureLod(tDepth, vUv, 0.).r; o0 = vec4(0., 0., 0., 1.); o1 = vec4(1.);
  if (d >= .99999) return;
  vec3 p = viewPos(vUv, d); vec4 inf = textureLod(tInfo, vUv, 0.); float dist = -p.z;
  o1.y = dist;
  if (dist > 170.) return;
  vec3 n = inf.a > 0. ? unocta(inf.xy) : normalize(cross(dFdx(p), dFdy(p)));
  p += n * (.012 + dist * .0022);
  vec3 up = abs(n.z) < .9 ? vec3(0., 0., 1.) : vec3(1., 0., 0.), t = normalize(cross(up, n)), b = cross(n, t);
  float R = mix(1.7, 5., smoothstep(4., 60., dist)), occ = 0.; vec3 gi = vec3(0.);
  for (int r = 0; r < uRays; r++) {
    float a = 6.2831853 * dither(float(r) * 3.1 + 1.), u = fract(dither(float(r) * 5.7 + 2.) + float(r) * .754877), s = sqrt(u);
    vec3 dir = t * (cos(a) * s) + b * (sin(a) * s) + n * sqrt(1. - u);
    float j = dither(float(r) + 9.);
    for (int i = 0; i < 9; i++) {
      float k = (float(i) + j + .15) / 9.; k *= k; vec3 q = p + dir * R * k, uv = toUv(q);
      if (uv.x < 0. || uv.x > 1. || uv.y < 0. || uv.y > 1. || uv.z < .05) break;
      float dz = uv.z - linZ(textureLod(tDepth, uv.xy, 0.).r);
      if (dz > .01 + dist * .001 && dz < .35 + R * k * .6) {
        float f = 1. - k; occ += .35 + .65 * f;
        vec3 c = ok(textureLod(tColor, uv.xy, 0.).rgb); gi += min(c, vec3(4.)) * (.35 + .65 * f);
        break;
      }
    }
  }
  float fade = 1. - smoothstep(90., 170., dist);
  o0 = vec4(gi / float(uRays) * fade, 1. - occ / float(uRays) * fade);
  if (uSunK > 0. && dot(n, uSun) > .02 && dist < 70.) {                 // small shadows that the shadow map is too coarse for
    float len = .28 + dist * .02, j = dither(33.);
    for (int i = 0; i < 12; i++) {
      vec3 q = p + uSun * len * (float(i) + j) / 12., uv = toUv(q);
      if (uv.x < 0. || uv.x > 1. || uv.y < 0. || uv.y > 1.) break;
      float dz = uv.z - linZ(textureLod(tDepth, uv.xy, 0.).r);
      if (dz > .012 + dist * .0015 && dz < .22 + dist * .01) { o1.x = smoothstep(0., 1., (float(i) + j) / 12.) * .55 + smoothstep(45., 70., dist) * .45; break; }
    }
  }
}`;
const BLUR = COMMON + /* glsl */`
layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1; uniform sampler2D tA, tB; uniform vec2 uStep;
void main(){
  vec4 b0 = textureLod(tB, vUv, 0.); float z = b0.y; vec4 s = textureLod(tA, vUv, 0.) * .3; float w = .3, c = b0.x * .3;
  vec3 n = unocta(textureLod(tInfo, vUv, 0.).xy);
  for (int i = -2; i <= 2; i++) for (int j = -2; j <= 2; j++) {
    if (i == 0 && j == 0) continue;
    vec2 u = vUv + vec2(i, j) * uStep; vec4 b = textureLod(tB, u, 0.);
    float k = exp(-float(i * i + j * j) * .28) * exp(-abs(b.y - z) / (.03 + z * .02)) * pow(max(0., dot(n, unocta(textureLod(tInfo, u, 0.).xy))), 8.);
    s += textureLod(tA, u, 0.) * k; c += b.x * k; w += k;
  }
  o0 = s / w; o1 = vec4(c / w, z, 0., 1.);
}`;
const COMPOSE = COMMON + /* glsl */`
out vec4 o0; uniform sampler2D tA, tB; uniform float uSunK, uAO;
void main(){
  vec4 c = textureLod(tColor, vUv, 0.); c.rgb = ok(c.rgb); float d = textureLod(tDepth, vUv, 0.).r; o0 = vec4(c.rgb, 1.);
  if (d >= .99999) return;
  float z = linZ(d), w = 0.; vec4 a = vec4(0.); float s = 0.; vec2 px = 1. / vec2(textureSize(tA, 0));
  for (int i = 0; i < 4; i++) { vec2 u = vUv + (vec2(i & 1, i >> 1) - .5) * px; vec2 b = textureLod(tB, u, 0.).xy; float k = 1. / (.02 + abs(b.y - z) / z * 20.); a += textureLod(tA, u, 0.) * k; s += b.x * k; w += k; }
  a /= w; s /= w;
  float ao = mix(1., pow(clamp(a.a, 0., 1.), 1.35), uAO), lum = dot(c.rgb, vec3(.21, .72, .07));
  vec3 alb = c.rgb / max(lum, .05);                                      // tint of the surface, for the bounced light
  o0.rgb = c.rgb * ao * mix(1., mix(.42, 1., s), uSunK) + min(alb, vec3(1.8)) * a.rgb * .30 * (1. - .5 * lum / (1. + lum));
}`;
const SSR = COMMON + /* glsl */`
out vec4 o0; uniform int uSteps;
void main(){
  vec4 c = textureLod(tColor, vUv, 0.); o0 = c; vec4 inf = textureLod(tInfo, vUv, 0.); float d = textureLod(tDepth, vUv, 0.).r;
  if (inf.a <= 0. || inf.b > .5 || d >= .99999) return;
  vec3 p = viewPos(vUv, d), n = unocta(inf.xy), v = normalize(p); float dist = -p.z, rough = inf.b;
  if (dist > 420.) return;
  float a = 6.2831853 * dither(4.), s = rough * rough * .55 * sqrt(dither(8.));
  vec3 r = normalize(reflect(v, n) + (abs(n.y) < .9 ? cross(n, vec3(0., 1., 0.)) : vec3(1., 0., 0.)) * cos(a) * s + vec3(0., 1., 0.) * sin(a) * s * .8);
  float nv = clamp(-dot(n, v), 0., 1.), f = inf.a + (1. - inf.a) * pow(1. - nv, 5.); f *= pow(1. - rough / .5, .7);
  if (f < .012 || dot(r, n) <= 0.) return;
  p += n * (.02 + dist * .002);
  float t = 0., st = .08 + dist * .012, j = dither(21.), last = 0.; bool hit = false; vec3 uv = vec3(0.);
  for (int i = 0; i < uSteps; i++) {
    last = t; t += st * (i == 0 ? j + .2 : 1.); st *= 1.13; uv = toUv(p + r * t);
    if (uv.x < 0. || uv.x > 1. || uv.y < 0. || uv.y > 1. || uv.z < .1) break;
    float dz = uv.z - linZ(textureLod(tDepth, uv.xy, 0.).r);
    if (dz > 0. && dz < st * 1.6 + .25) { hit = true; break; }
  }
  if (!hit) return;
  float lo = last, hi = t;
  for (int i = 0; i < 6; i++) { float m = (lo + hi) * .5; uv = toUv(p + r * m); if (uv.z > linZ(textureLod(tDepth, uv.xy, 0.).r)) hi = m; else lo = m; }
  if (textureLod(tDepth, uv.xy, 0.).r >= .99999) return;
  vec2 e = smoothstep(vec2(0.), vec2(.09), uv.xy) * (1. - smoothstep(vec2(.91), vec2(1.), uv.xy));
  float k = f * e.x * e.y * (1. - smoothstep(.55, .95, dot(r, -v))) * (1. - smoothstep(300., 420., dist));
  vec3 h = ok(textureLod(tColor, uv.xy, 0.).rgb), tint = mix(vec3(1.), c.rgb / max(max(c.r, max(c.g, c.b)), .05), smoothstep(.2, .8, inf.a));
  o0.rgb = mix(c.rgb, min(h, vec3(12.)) * tint, clamp(k, 0., .97));
}`;
const SHAFT = COMMON + /* glsl */`
out vec4 o0; uniform vec2 uSunUv;
void main(){ vec2 s = (uSunUv - vUv) / 26. * .9, u = vUv + s * ign(gl_FragCoord.xy + uFrame * 3.); float a = 0.; for (int i = 0; i < 26; i++) { if (textureLod(tDepth, u, 0.).r >= .99999) a += 1. - float(i) / 40.; u += s; } vec2 d = vUv - uSunUv; d.x *= uRes.x / uRes.y; o0 = vec4(a / 18. * exp(-dot(d, d) * 3.2), 0., 0., 1.); }`;
const TAA = COMMON + /* glsl */`
out vec4 o0; uniform sampler2D tHist, tShaft; uniform mat4 uPrev, uCamW; uniform vec2 uJit, uOut; uniform float uReset, uShaftK, uMean; uniform vec3 uSunC;
vec3 yc(vec3 c){ return vec3(dot(c, vec3(.25, .5, .25)), dot(c, vec3(.5, 0., -.5)), dot(c, vec3(-.25, .5, -.25))); }
vec3 rg(vec3 c){ float t = c.x - c.z; return vec3(t + c.y, c.x + c.z, t - c.y); }
vec3 tm(vec3 c){ return c / (1. + max(c.r, max(c.g, c.b))); }
vec3 itm(vec3 c){ return c / max(1e-3, 1. - max(c.r, max(c.g, c.b))); }
vec3 hist(vec2 uv){                                                       // sharp (Catmull-Rom) history lookup with 5 reads
  vec2 p = uv * uOut, c = floor(p - .5) + .5, f = p - c, w0 = f * (-.5 + f * (1. - .5 * f)), w1 = 1. + f * f * (-2.5 + 1.5 * f), w2 = f * (.5 + f * (2. - 1.5 * f)), w3 = f * f * (-.5 + .5 * f), w12 = w1 + w2;
  vec2 a = (c - 1.) / uOut, b = (c + w2 / w12) / uOut, d = (c + 2.) / uOut;
  vec4 s = vec4(textureLod(tHist, vec2(b.x, a.y), 0.).rgb, 1.) * w12.x * w0.y + vec4(textureLod(tHist, vec2(a.x, b.y), 0.).rgb, 1.) * w0.x * w12.y + vec4(textureLod(tHist, b, 0.).rgb, 1.) * w12.x * w12.y + vec4(textureLod(tHist, vec2(d.x, b.y), 0.).rgb, 1.) * w3.x * w12.y + vec4(textureLod(tHist, vec2(b.x, d.y), 0.).rgb, 1.) * w12.x * w3.y;
  return max(vec3(0.), ok(s.rgb / s.a));
}
void main(){
  vec2 q = vUv * uRes, base = floor(q); vec3 m1 = vec3(0.), m2 = vec3(0.), cur = vec3(0.); float w = 0., best = 1., close = 0.; vec2 bu = vUv;
  for (int i = -1; i <= 1; i++) for (int j = -1; j <= 1; j++) {
    ivec2 t = clamp(ivec2(base) + ivec2(i, j), ivec2(0), ivec2(uRes) - 1); vec3 c = yc(tm(ok(texelFetch(tColor, t, 0).rgb))); float d = texelFetch(tDepth, t, 0).r;
    vec2 o = vec2(t) + .5 - uJit - q; float k = exp(-dot(o, o) * 2.6);     // where this sample really was
    cur += c * k; w += k; m1 += c; m2 += c * c; close = max(close, k);
    if (d < best) { best = d; bu = (vec2(t) + .5) / uRes; }
  }
  cur /= w; m1 /= 9.; m2 = sqrt(max(vec3(0.), m2 / 9. - m1 * m1));
  vec3 vp = viewPos(bu, best); vec4 pw = uPrev * (uCamW * vec4(vp, 1.)); vec2 pu = pw.xy / pw.w * .5 + .5 + (vUv - bu); vec3 c = cur;
  if (uReset < .5 && pu.x > 0. && pu.x < 1. && pu.y > 0. && pu.y < 1.) {
    float mv = length((pu - vUv) * uOut); vec3 h = yc(tm(hist(pu))), g = m2 * mix(1.6, 1., clamp(mv / 12., 0., 1.)) + .002, e = (h - m1) / g; float x = max(abs(e.x), max(abs(e.y), abs(e.z)));
    if (x > 1.) h = m1 + (h - m1) / x;
    float a = mix(.035, .13, close) + .10 * clamp(mv / 30., 0., 1.);
    c = mix(h, cur, a);
  }
  if (uMean > 0.) c = uMean < 1. ? mix(yc(tm(textureLod(tHist, vUv, 0.).rgb)), cur, uMean) : cur;      // films: the plain mean of some pictures of one moment
  o0 = vec4(itm(clamp(rg(c), 0., .999)), 1.);
}`;
const DOWN = COMMON + /* glsl */`
out vec4 o0; uniform vec2 uPx; uniform float uFirst;
void main(){ vec3 s = textureLod(tColor, vUv, 0.).rgb * .25; for (int i = 0; i < 4; i++) { vec2 o = (vec2(i & 1, i >> 1) * 2. - 1.) * uPx; s += textureLod(tColor, vUv + o, 0.).rgb * .1875; } if (uFirst > .5) { s = min(s, vec3(14.)); float l = max(s.r, max(s.g, s.b)); s *= smoothstep(.75, 2.6, l); } o0 = vec4(s, 1.); }`;
const UP = COMMON + /* glsl */`
out vec4 o0; uniform vec2 uPx; void main(){ vec3 s = textureLod(tColor, vUv, 0.).rgb * .25; for (int i = 0; i < 4; i++) { vec2 a = vec2(i & 1, i >> 1) * 2. - 1.; s += textureLod(tColor, vUv + a * uPx, 0.).rgb * .125; s += textureLod(tColor, vUv + (i < 2 ? vec2(a.x, 0.) : vec2(0., a.x)) * uPx * 1.4, 0.).rgb * .0625; } o0 = vec4(s, 1.); }`;
const FINAL = /* glsl */`
precision highp float; in vec2 vUv; uniform sampler2D tColor, tBloom, tShaft; uniform vec2 uPx; uniform float uBloom, uSharp, uShaftK, uFrame; uniform vec3 uSunC;
vec3 g(vec2 o){ return toneMapping(max(vec3(0.), textureLod(tColor, vUv + o * uPx, 0.).rgb + textureLod(tBloom, vUv, 0.).rgb * uBloom + uSunC * textureLod(tShaft, vUv, 0.).r * uShaftK)); }
void main(){
  vec3 e = g(vec2(0.));
  if (uSharp > 0.) {                                                      // contrast-adaptive sharpening
    vec3 b = g(vec2(0., -1.)), d = g(vec2(-1., 0.)), f = g(vec2(1., 0.)), h = g(vec2(0., 1.)), mn = min(min(b, d), min(f, h)), mx = max(max(b, d), max(f, h));
    vec3 hi = mn / max(4. * mx, vec3(1e-3)), lo = (1. - mx) / min(4. * mn - 4., vec3(-1e-3)); vec3 l = max(-hi, lo); float k = clamp(max(l.r, max(l.g, l.b)), -.1875, 0.) * uSharp;
    e = clamp((e + k * (b + d + f + h)) / (1. + 4. * k), 0., 1.);
  }
  e = mix(vec3(dot(e, vec3(.21, .72, .07))), e, 1.12); e = clamp(mix(e, e * e * (3. - 2. * e), .22), 0., 1.);
  vec2 v = vUv - .5; e *= 1. - dot(v, v) * .28;
  gl_FragColor = sRGBTransferOETF(vec4(e, 1.));
  gl_FragColor.rgb += (fract(52.9829189 * fract(dot(gl_FragCoord.xy + mod(uFrame, 64.) * 5.6, vec2(.06711056, .00583715)))) - .5) / 255.;
}`;

const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
export const SCALES = { native: 1, quality: .67, balanced: .58, performance: .5 };

export class Post {
  /** rt: 'off' | 'on' | 'max'; up: 'native' | 'quality' | 'balanced' | 'performance' */
  constructor(R) {
    this.R = R; this.frame = 0; this.rt = 'on'; this.up = 'quality'; this.t = {}; this.reset = 1;
    this.quad = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3)), null);
    this.quad.frustumCulled = false;
    this.cam = new THREE.Camera();
    const v = (x) => ({ value: x }), S = this.S = { tDepth: v(null), tInfo: v(null), tColor: v(null), uProj: v(new THREE.Matrix4()), uInv: v(new THREE.Matrix4()), uRes: v(new THREE.Vector2()), uFrame: v(0), uSun: v(new THREE.Vector3()), uSunK: v(1), uSunC: v(new THREE.Vector3()), uShaftK: v(0) };
    const mk = (fragmentShader, u = {}, o = {}) => new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: VS, fragmentShader, uniforms: { ...S, ...Object.fromEntries(Object.entries(u).map(([k, x]) => [k, v(x)])) }, depthTest: false, depthWrite: false, toneMapped: false, ...o });
    const V2 = () => new THREE.Vector2(), M4 = () => new THREE.Matrix4();
    this.m = {
      trace: mk(TRACE, { uRays: 2 }), blur: mk(BLUR, { tA: null, tB: null, uStep: V2() }), compose: mk(COMPOSE, { tA: null, tB: null, uAO: 1 }), ssr: mk(SSR, { uSteps: 34, tColor: null }), shaft: mk(SHAFT, { uSunUv: V2() }),
      taa: mk(TAA, { tHist: null, tColor: null, uPrev: M4(), uCamW: M4(), uJit: V2(), uOut: V2(), uReset: 1, uMean: 0 }), down: mk(DOWN, { uPx: V2(), uFirst: 0, tColor: null }), up: mk(UP, { uPx: V2(), tColor: null }, { blending: THREE.AdditiveBlending, transparent: true }),
      final: new THREE.ShaderMaterial({ vertexShader: VS.replace('out vec2', 'varying vec2'), fragmentShader: FINAL.replace('in vec2 vUv;', 'varying vec2 vUv;'), uniforms: { ...S, tColor: v(null), tBloom: v(null), tShaft: v(null), uPx: v(V2()), uBloom: v(.09), uSharp: v(.8) }, depthTest: false, depthWrite: false }),
    };
    this.black = new THREE.DataTexture(new Uint8Array(4), 1, 1); this.black.needsUpdate = true;
  }

  target(w, h, count = 1, depth = false, filter = THREE.LinearFilter) {
    const t = new THREE.WebGLRenderTarget(Math.max(1, Math.round(w)), Math.max(1, Math.round(h)), { count, type: THREE.HalfFloatType, format: THREE.RGBAFormat, minFilter: filter, magFilter: filter, depthBuffer: depth, generateMipmaps: false });
    if (depth) { t.depthTexture = new THREE.DepthTexture(t.width, t.height, THREE.UnsignedIntType); t.depthTexture.minFilter = t.depthTexture.magFilter = THREE.NearestFilter; }
    return t;
  }

  /** w, h = pixels of the canvas; k = extra factor of the automatic frame-rate control */
  size(w, h, k = 1) {
    const s = SCALES[this.up] * k, iw = Math.round(w * s), ih = Math.round(h * s), key = [w, h, iw, ih, this.rt].join();
    if (key === this.key) return;
    this.key = key;
    this.dispose();
    const T = this.t, tr = this.rt === 'max' ? 1 : .5;
    T.scene = this.target(iw, ih, 2, true, THREE.NearestFilter);
    T.scene.textures[0].minFilter = T.scene.textures[0].magFilter = THREE.LinearFilter;
    if (this.rt !== 'off') { T.a = this.target(iw * tr, ih * tr, 2, false, THREE.NearestFilter); T.b = this.target(iw * tr, ih * tr, 2, false, THREE.NearestFilter); T.a.textures[0].minFilter = T.a.textures[0].magFilter = T.b.textures[0].minFilter = T.b.textures[0].magFilter = THREE.LinearFilter; T.c1 = this.target(iw, ih); T.c2 = this.target(iw, ih); }
    T.shaft = this.target(iw / 4, ih / 4);
    T.h0 = this.target(w, h); T.h1 = this.target(w, h);
    T.bl = [2, 4, 8, 16, 32].map((q) => this.target(w / q, h / q));
    this.w = w; this.h = h; this.iw = iw; this.ih = ih; this.reset = 1;
  }

  dispose() { U.uDith.value = -1; for (const t of Object.values(this.t).flat()) { t.depthTexture?.dispose(); t.dispose(); } this.t = {}; }

  pass(m, to, u = {}) { for (const k in u) { const q = m.uniforms[k]; if (q.value?.isVector2 && Array.isArray(u[k])) q.value.set(...u[k]); else q.value = u[k]; } this.quad.material = m; this.R.setRenderTarget(to); this.R.render(this.quad, this.cam); }

  /** One moment drawn n times and averaged: smooth edges without the trails that moving things leave in the history. For films (tools/ad). */
  still(scene, cam, env, n) { for (let i = 1; i <= n; i++) { this.m.taa.uniforms.uMean.value = 1 / i; this.render(scene, cam, env, i < n); } this.m.taa.uniforms.uMean.value = 0; }

  render(scene, cam, env, half = false) {
    const R = this.R, T = this.t, S = this.S, m = this.m, f = this.frame++, auto = R.autoClear, n = 1 + f % (this.up === 'native' ? 8 : 24);
    const jx = halton(n, 2) - .5, jy = halton(n, 3) - .5, P = cam.projectionMatrix, keep = [P.elements[8], P.elements[9]];
    const VP = new THREE.Matrix4().multiplyMatrices(P, cam.matrixWorldInverse);
    if (this.last && this.last.distanceTo(cam.position) > 15) this.reset = 1;
    P.elements[8] -= jx * 2 / this.iw; P.elements[9] -= jy * 2 / this.ih;
    cam.projectionMatrixInverse.copy(P).invert();
    U.uDith.value = (f % 32) * 5.588238;
    R.setRenderTarget(T.scene); R.autoClear = true; R.render(scene, cam);
    R.autoClear = false;
    R.shadowMap.autoUpdate = false;
    S.tDepth.value = T.scene.depthTexture; S.tInfo.value = T.scene.textures[1]; S.uProj.value.copy(P); S.uInv.value.copy(cam.projectionMatrixInverse); S.uRes.value.set(this.iw, this.ih); S.uFrame.value = f % 1024;
    S.uSun.value.copy(env.sun).transformDirection(cam.matrixWorldInverse); S.uSunK.value = env.direct; S.uSunC.value.set(env.color.r, env.color.g, env.color.b);
    S.tColor.value = T.scene.textures[0];
    let out = T.scene;
    if (this.rt !== 'off') {
      const max = this.rt === 'max', px = [1 / T.a.width, 1 / T.a.height];
      this.pass(m.trace, T.a, { uRays: max ? 4 : 2 });
      this.pass(m.blur, T.b, { tA: T.a.textures[0], tB: T.a.textures[1], uStep: px });
      this.pass(m.blur, T.a, { tA: T.b.textures[0], tB: T.b.textures[1], uStep: px.map((v) => v * 2.5) });
      this.pass(m.compose, T.c1, { tA: T.a.textures[0], tB: T.a.textures[1] });
      this.pass(m.ssr, T.c2, { tColor: T.c1.texture, uSteps: max ? 52 : 32 });
      out = T.c2;
    }
    const s = S.uSun.value, q = new THREE.Vector3().copy(s).multiplyScalar(100).applyMatrix4(P), sk = s.z < 0 ? env.shafts * THREE.MathUtils.smoothstep(-s.z, .05, .5) : 0;
    S.uShaftK.value = sk;
    if (sk > .001) this.pass(m.shaft, T.shaft, { uSunUv: [q.x * .5 + .5, q.y * .5 + .5] });
    const A = f % 2 ? T.h1 : T.h0, B = f % 2 ? T.h0 : T.h1;
    m.taa.uniforms.uCamW.value.copy(cam.matrixWorld);
    this.pass(m.taa, A, { tColor: out.textures[0], tHist: B.texture, uJit: [-jx, -jy], uOut: [this.w, this.h], uReset: this.reset });
    m.taa.uniforms.uPrev.value.copy(VP);
    this.reset = 0;
    if (!half) {
    let src = A;
    T.bl.forEach((t, i) => { this.pass(m.down, t, { tColor: src.texture, uPx: [1 / src.width, 1 / src.height], uFirst: i ? 0 : 1 }); src = t; });
    for (let i = T.bl.length - 1; i > 0; i--) this.pass(m.up, T.bl[i - 1], { tColor: T.bl[i].texture, uPx: [1 / T.bl[i].width, 1 / T.bl[i].height] });
    this.pass(m.final, null, { tColor: A.texture, tBloom: T.bl[0].texture, tShaft: sk > .001 ? T.shaft.texture : this.black, uPx: [1 / this.w, 1 / this.h], uSharp: this.up === 'native' ? .45 : .85 });
    }
    P.elements[8] = keep[0]; P.elements[9] = keep[1]; cam.projectionMatrixInverse.copy(P).invert();
    (this.last ??= new THREE.Vector3()).copy(cam.position);
    R.autoClear = auto; R.shadowMap.autoUpdate = true;
  }
}
