// Draws the static city: ground, roads, water, sky and all placed items (instanced, three detail levels, culled by 125 m cells).
import * as THREE from 'three';
import { Fine } from './fine.js';
import { begin as handsFree } from './grip.js';
import { A, Batch, LITE, NOISE, U, cityMaterial, light, lighten } from './assets.js';
import * as M from './map.js';
import { FarShadow, LampMap, farLight } from './light.js';
import { clamp, hash2, lerp, noise2, smooth } from './util.js';

const HI = { tree: 1.25, building: 1.3, temple: 2, ruin: 1.6, plant: .8 };           // ultra level: farther for the big things
const WHITE = new THREE.Color(1, 1, 1);
// what lies nearer is drawn first, then roads, ground, water and sky: what is hidden costs nothing
const ORDER = { h: 0, x: 0, 0: 0, in: .15, 1: .1, 2: .2, 3: .3 };
const CS = 125, CN = 40;                                       // cells
export const cellOf = (x, z) => clamp(Math.floor((z + 2500) / CS), 0, CN - 1) * CN + clamp(Math.floor((x + 2500) / CS), 0, CN - 1);
const FAR = { crop: [22, 60, 170], tool: [18, 45, 80], building: [95, 300, 2600], temple: [190, 600, 4500], ruin: [150, 480, 4500], tree: [55, 170, 1150], plant: [40, 80, 130], pole: [70, 170, 420], prop: [50, 100, 190], small: [16, 30, 55], prop0: [120, 400, 900] };
// phones: nearer changes of the level, the city beyond BLOCK metres in whole blocks, its end in the haze
const LEAN = { crop: [14, 40, 110], tool: [9, 22, 40], building: [28, 70, 900], temple: [70, 220, 3000], ruin: [60, 180, 3000], tree: [30, 80, 900], plant: [20, 45, 90], pole: [25, 70, 240], prop: [14, 34, 90], small: [9, 18, 34], prop0: [60, 200, 700] }, BLOCK = 130, END = 900, KEEP = 230;

const T16 = new Array(16), low = (m, k) => { for (let i = 0; i < 16; i++) T16[i] = m[i]; T16[4] *= k; T16[5] *= k; T16[6] *= k; return T16; };

/** Collects quads in the vertex format of the city material. */
class Quads {
  constructor() { this.p = []; this.u = []; this.n = []; this.c = []; this.l = []; this.i = []; this.j = []; }

  quad(P, uv, layer, tint = [1, 1, 1], nr = [0, 1, 0], flag = 0) {
    const o = this.p.length / 3;
    for (let k = 0; k < 4; k++) { this.p.push(...P[k]); this.u.push(...uv[k]); this.n.push(...nr); this.c.push(...tint); this.l.push(layer, flag, 0); }
    const [a, b, c] = [P[0], P[1], P[2]].map((v) => new THREE.Vector3(...v)), f = b.sub(a).cross(c.sub(a)).dot(new THREE.Vector3(...nr)) >= 0;
    (layer === A.L.PaintedMetal || nr[1] !== 1 ? this.j : this.i).push(...(f ? [o, o + 1, o + 2, o, o + 2, o + 3] : [o, o + 2, o + 1, o, o + 3, o + 2]));      // front faces look along nr
  }

  mesh(mat) {
    const g = new THREE.BufferGeometry(), f = (k, a, s, T = Float32Array) => g.setAttribute(k, new THREE.BufferAttribute(new T(a), s));
    f('position', this.p, 3); f('uv', this.u, 2); f('normal', this.n, 3); f('aCol', this.c, 3); f('aLay', this.l, 3);
    g.setAttribute('aAO', new THREE.BufferAttribute(new Float32Array(this.p.length / 3).fill(1), 1));
    g.setIndex([...this.i, ...this.j]);                          // lines and kerbs last: far away they are left out
    g.userData.n = this.i.length;
    g.computeBoundingSphere();
    const m = new THREE.Mesh(g, mat);
    m.receiveShadow = true;
    m.matrixAutoUpdate = false;
    return m;
  }
}

export class World {
  constructor(scene, renderer) {
    this.scene = scene; A.farLight = farLight;
    // thousands of things that never move themselves: their places are worked out once, not in every picture
    this.still = new THREE.Group(); this.still.updateMatrixWorld = () => {}; scene.add(this.still);
    this.renderer = renderer;
    this.detail = 1;
    this.thrift = 1;                                            // < 1: the finer levels reach less far (pace.js)
    this.cull = true;
    this.rain = 0;
    this.mat = cityMaterial(); this.bare = cityMaterial({ solid: true });
    this.glassMat = cityMaterial({ glass: true });
    this.clearMat = cityMaterial({ glass: true, clear: true });
    this.fine = new Fine(this);
    this.lush = false;                                          // the ultra lawn
    this.lean = false; this.reachK = 1; this.blocks = 0;          // phones: see setLean()
    this.xr = 0;                                                // > 0: metres in which the finest level is drawn (fine.js)
    this.hi = 0;                                                // > 0: metres in which the ultra level is drawn
    this.depth = cityMaterial({ depth: true }); this.bareDepth = cityMaterial({ depth: true, solid: true });
    this.skinMat = cityMaterial({ skin: true });
    this.skinDepth = cityMaterial({ skin: true, depth: true });
    this.dyn = {};
    this.sky();
    this.ground();
    this.roads();
    this.items();
    this.far = new FarShadow(this); this.lamps = new LampMap(this);
  }

  // ---------------------------------------------------------------- sky, light, water
  sky() {
    const s = this.scene;
    this.skyU = { sun: { value: new THREE.Vector3(0, 1, 0) }, top: { value: new THREE.Color() }, hor: { value: new THREE.Color() }, glow: { value: new THREE.Color() }, uTime: U.uTime, night: U.uNight };
    const m = new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, fog: false, uniforms: this.skyU,
      vertexShader: 'varying vec3 d; void main(){ d = position; gl_Position = projectionMatrix * vec4(mat3(modelViewMatrix) * position, 1.); gl_Position.z = gl_Position.w * .99999; }',
      fragmentShader: `#include <logdepthbuf_pars_fragment>
        varying vec3 d; uniform vec3 sun, top, hor, glow; uniform float uTime, night;
        float h(vec2 p){ p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
        float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + 1.), f.x), f.y); }
        float fbm(vec2 p){ float a = .5, s = 0.; for (int i = 0; i < 5; i++) { s += a * n(p); p = p * 2.03 + 7.1; a *= .5; } return s; }
        void main(){ vec3 v = normalize(d); float y = max(v.y, 0.), sd = max(dot(v, sun), 0.);
          vec3 c = mix(hor, top, pow(y, .48)) + vec3(-.05, .16, -.10) * max(0., hor.r - hor.b) * y * (1. - y) * 3.;      // orange to blue goes through pale gold, not through purple
          c += glow * (pow(sd, 6.) * .35 + pow(sd, 60.) * .6);
          c += vec3(1., .93, .8) * smoothstep(.99955, .9998, sd) * 9. * (1. - night);
          if (v.y > .02) { vec2 q = v.xz / (v.y + .12) * 1.25 + uTime * .004; float f0 = fbm(q), k = smoothstep(.47, .80, f0) * smoothstep(.02, .22, v.y);
            vec2 tow = normalize(sun.xz / (max(sun.y, 0.) + .12) * 1.25 + uTime * .004 - q + 1e-4) * .16; float f1 = fbm(q + tow), lit = clamp(.5 + (f0 - f1) * 3.4, 0., 1.), thin = 1. - smoothstep(.2, .9, k);      // less cloud towards the sun: this side is lit
            vec3 cs = mix(hor * .62 + top * .22, vec3(.03, .035, .05), night), cl = mix(vec3(1.18, 1.13, 1.05) * (.35 + .75 * clamp(sun.y * 3., 0., 1.)) + glow * .8, vec3(.16, .18, .24), night);
            vec3 cc = mix(cs, cl, lit * .85 + .15 * thin) + glow * pow(sd, 10.) * thin * 1.3; c = mix(c, cc, k * .93); }
          if (night > .3) { vec2 g0 = v.xz / (v.y + .3) * 210., g = floor(g0); c += step(.9955, h(g)) * h(g + 3.) * 1.3 * smoothstep(.34, .08, length(fract(g0) - .5)) * smoothstep(.05, .3, v.y) * (night - .3); float md = dot(v, normalize(vec3(-sun.x, max(.35, -sun.y), -sun.z))); c += vec3(.95, .96, 1.) * smoothstep(.9994, .9996, md) * night; }
          gl_FragColor = vec4(c, 1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), m);
    this.dome.frustumCulled = false;
    this.dome.renderOrder = 1;                                   // after the city: only where nothing covers it
    s.add(this.dome);
    s.fog = new THREE.FogExp2(0xffffff, .00042);
    this.sun = new THREE.DirectionalLight(0xffffff, 3);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.bias = -.0004;
    this.sun.shadow.normalBias = .06;
    this.setShadow(75);
    this.hemi = new THREE.HemisphereLight(0xffffff, 0x777777, 1);
    s.add(this.sun, this.sun.target, this.hemi);
    this.pm = new THREE.PMREMGenerator(this.renderer);
    this.envScene = new THREE.Scene();
    this.envHour = -99;
    // water
    const sb = new Uint8Array(M.GN * M.GN); for (let i = 0; i < sb.length; i++) sb[i] = clamp(-M.water[i] / 20, 0, 1) * 255;
    const shore = new THREE.DataTexture(sb, M.GN, M.GN, THREE.RedFormat); shore.minFilter = shore.magFilter = THREE.LinearFilter; shore.unpackAlignment = 1; shore.needsUpdate = true;
    const w = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .07, metalness: 0 });
    w.customProgramCacheKey = () => 'water' + LITE.on;
    w.onBeforeCompile = (sh) => {
      sh.uniforms.uTime = U.uTime; sh.uniforms.tShore = { value: shore }; sh.uniforms.uNight = U.uNight; sh.uniforms.uNoise = U.uNoise;
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvW = (modelMatrix * vec4(position, 1.)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
        varying vec3 vW; uniform float uTime, uNight; uniform sampler2D tShore;${NOISE}
        float hh(vec2 p){ p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
        float wn(vec2 p){ return vn(p); }
        float wave(vec2 p){ return wn(p * .22 + uTime * vec2(.10, .22)) * 1.4 + wn(p * .7 - uTime * vec2(.31, .18)) * .55 + wn(p * 2.1 + uTime * .7) * .16; }`)
        .replace('#include <normal_fragment_maps>', `float dd = smoothstep(420., 8., length(vViewPosition)); vec2 e = vec2(.18, 0.); float w0 = wave(vW.xz);
          vec3 nn = normalize(vec3((w0 - wave(vW.xz + e.xy)) * .55 * dd, 1., (w0 - wave(vW.xz + e.yx)) * .55 * dd)); normal = normalize((viewMatrix * vec4(nn, 0.)).xyz);`)
        .replace('#include <map_fragment>', `float dp = texture2D(tShore, ((vW.xz + 2560.) / ${M.GRID}. + .5) / ${M.GN}.).r;            // 0 at the bank, 1 from 20 m out
          diffuseColor.rgb = mix(vec3(.20, .165, .085), vec3(.030, .050, .038), smoothstep(.02, .75, dp)) * (.8 + .4 * wn(vW.xz * .02));
          float lap = wn(vW.xz * 1.3 + uTime * vec2(.25, .1)) + .6 * wn(vW.xz * 4.1 - uTime * .3); float foam = smoothstep(.10, .0, dp + .035 * sin(uTime * .8 + vW.x * .2)) * smoothstep(.75, 1.15, lap);
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.55, .54, .48), foam * .55);`);
      farLight(sh, 'vW');
      if (LITE.on) { sh.fragmentShader = sh.fragmentShader.replace(' + wn(p * 2.1 + uTime * .7) * .16; }', '; }').replace('float lap = wn(vW.xz * 1.3 + uTime * vec2(.25, .1)) + .6 * wn(vW.xz * 4.1 - uTime * .3);', 'float lap = dp > .2 ? 0. : wn(vW.xz * 1.3 + uTime * vec2(.25, .1)) + .6 * wn(vW.xz * 4.1 - uTime * .3);'); lighten(sh); }
    };
    this.water = new THREE.Mesh(new THREE.PlaneGeometry(5600, 5600).rotateX(-Math.PI / 2), w);
    this.water.receiveShadow = true; this.water.renderOrder = .7;
    s.add(this.water);
  }

  setShadow(r) {
    const c = this.sun.shadow.camera;
    c.left = c.bottom = -r; c.right = c.top = r; c.near = 1; c.far = 420;
    c.updateProjectionMatrix();
    this.shR = r;
  }

  /** hour 0..24 */
  time(h, focus) {
    const a = (h - 6) / 12 * Math.PI, sunY = Math.sin(a), day = smooth(-.10, .22, sunY), dusk = smooth(-.16, .04, sunY) * (1 - smooth(.10, .42, sunY));
    const dir = this.skyU.sun.value.set(Math.cos(a) * .92, sunY, .36).normalize();
    U.uNight.value = 1 - day;
    const mix = (o, n, d, k) => o.setRGB(lerp(lerp(n[0], d[0], day), k[0], dusk), lerp(lerp(n[1], d[1], day), k[1], dusk), lerp(lerp(n[2], d[2], day), k[2], dusk));
    mix(this.skyU.top.value, [.006, .011, .032], [.085, .235, .60], [.080, .190, .36]);
    mix(this.skyU.hor.value, [.022, .030, .058], [.50, .62, .74], [.86, .55, .30]);
    mix(this.skyU.glow.value, [0, 0, 0], [.55, .50, .40], [1.1, .48, .15]);
    const rn = this.rain;
    if (rn > 0) for (const [k, v] of [['top', [.17, .20, .24]], ['hor', [.33, .36, .40]], ['glow', [0, 0, 0]]]) { const c = this.skyU[k].value, f = .12 + .88 * day; c.lerp(new THREE.Color(v[0] * f, v[1] * f, v[2] * f), rn * .92); }
    const mist = smooth(5, 6.2, h) * (1 - smooth(6.8, 9, h));
    this.scene.fog.density = (this.lean ? .00115 : .00062) + .0014 * mist + .0024 * rn + .0004 * (1 - day);
    this.scene.fog.color.copy(this.skyU.hor.value);
    const L = this.sun, night = sunY < -.06;
    L.color.setRGB(1, lerp(.58, .91, smooth(.05, .62, sunY)), lerp(.30, .76, smooth(.05, .62, sunY)));
    L.intensity = night ? .75 : 4.7 * smooth(-.06, .22, sunY);
    if (night) L.color.setRGB(.55, .68, 1);
    L.intensity *= 1 - .86 * rn;
    const d = night ? dir.clone().multiplyScalar(-1) : dir.clone();
    d.y = Math.max(d.y, .16);
    d.normalize();
    { const l = Math.hypot(d.x, d.z) || 1e-6, rx = d.z / l, rz = -d.x / l; this.sunL = { x: focus.x, y: focus.y, z: focus.z, rx, rz, ux: d.y * rz, uy: d.z * rx - d.x * rz, uz: -d.y * rx, cot: l / d.y }; }
    const tx = this.shR * 2 / L.shadow.mapSize.x, fx = Math.round(focus.x / tx) * tx, fz = Math.round(focus.z / tx) * tx;
    L.target.position.set(fx, focus.y, fz);
    L.position.set(fx, focus.y, fz).addScaledVector(d, 200);
    this.far.update(this.renderer, focus, d); this.lamps.update(focus, U.uNight.value);
    this.hemi.color.setRGB(lerp(.34, .70, day), lerp(.42, .83, day), lerp(.66, 1, day));
    const up = 1 + 1.3 * U.uIn.value; this.hemi.groundColor.setRGB(lerp(.24, .46, day) * up, lerp(.22, .41, day) * up, lerp(.24, .33, day) * up);
    this.hemi.intensity = lerp(1.15, .74, day) * (1 + 1.1 * U.uIn.value);
    if (Math.abs(h - this.envHour) + Math.abs(rn - (this.envRain ?? 0)) * 2 > (h > 9 && h < 15 ? 1.2 : h > 20.5 || h < 3.5 ? 2 : .4)) {                   // a new reflection of the sky costs a moment: only when it has changed
      this.envHour = h; this.envRain = rn;
      const p = this.dome.parent;
      this.envScene.add(this.dome);
      const rt = this.pm.fromScene(this.envScene, 0, .1, 10, { size: this.lean ? 64 : 256 });
      p.add(this.dome);
      this.scene.environment = rt.texture;
      this.env?.dispose();
      this.env = rt;
    }
    this.scene.environmentIntensity = LITE.env.value = lerp(.5, .55, day); LITE.top.value.copy(this.skyU.top.value).lerp(WHITE, .22 * day); LITE.hor.value.copy(this.skyU.hor.value);
    const E = this.light ??= { sun: new THREE.Vector3(), color: new THREE.Color() };       // for the screen-space passes
    E.sun.copy(d); E.direct = clamp(L.intensity / 2.4, 0, 1); E.color.copy(L.color).multiplyScalar(L.intensity / 3.6); E.shafts = night ? 0 : .10 + .22 * dusk;
  }

  // ---------------------------------------------------------------- ground
  ground() {
    const m = this.soil = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 });
    m.customProgramCacheKey = () => 'soil' + LITE.on;
    const K = ['GGrass', 'GDirt', 'GPaddy', 'Paving'].map((k) => A.L[k]);
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, { uC: U.uC, uN: U.uN, uTime: U.uTime, uNight: U.uNight, uNoise: U.uNoise });
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aMix; varying vec4 vMix; varying vec3 vW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvMix = aMix; vW = position;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
        uniform highp sampler2DArray uC; uniform highp sampler2DArray uN; varying vec4 vMix; varying vec3 vW; uniform float uTime, uNight;${NOISE}
        float hh(vec2 p){ p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
        float wn(vec2 p){ return vn(p); }`)
        .replace('#include <map_fragment>', `
        vec2 q = vW.xz; float cam = length(vViewPosition);
        vec4 mx = vMix * (.6 + .8 * vec4(wn(q * .9), wn(q * .9 + 9.), .5, wn(q * .5 + 4.))); mx = pow(max(mx, 0.), vec4(1.6)); mx /= max(.001, dot(mx, vec4(1.)));
        vec3 g = texture(uC, vec3(q / 2.9, ${K[0]}.)).rgb; g = mix(g, texture(uC, vec3(q / 23., ${K[0]}.)).rgb, .45) * mix(vec3(1.12, 1.08, .9), vec3(.82, .95, .8), wn(q * .012));
        vec2 cellp = q / 74., ci = floor(cellp), cf = abs(fract(cellp) - .5); float hue = hh(ci);
        vec3 pd = texture(uC, vec3((hue > .5 ? q.yx : q) / 5., ${K[2]}.)).rgb * mix(vec3(.72, .92, .7), vec3(1.45, 1.2, .72), smoothstep(.35, .9, hue));
        float bund = smoothstep(.482, .492, max(cf.x, cf.y)); pd = mix(pd, g * .9, bund);
        vec3 c = g * mx.x + texture(uC, vec3(q / 3.3, ${K[1]}.)).rgb * mx.y + pd * mx.z + texture(uC, vec3(q / 2.4, ${K[3]}.)).rgb * mx.w;
        c *= .82 + .36 * wn(q * .05); if (vW.y < 1.) c = mix(c, vec3(.20, .17, .11), smoothstep(1.1, -.4, vW.y) * .8);
        float dry = wn(q * .031 + 3.), tuft = wn(q * .42); c = mix(c, c * vec3(1.26, 1.10, .78), mx.x * smoothstep(.42, .8, dry) * .75); c *= mix(1., .74 + .5 * tuft, (mx.x + mx.y * .5) * (1. - smoothstep(60., 220., cam)));
        diffuseColor.rgb = c;`)
        .replace('#include <normal_fragment_maps>', `float nk = 1. - smoothstep(18., 60., length(vViewPosition));
          if (nk > 0.) { float ly = mx.w > .5 ? ${K[3]}. : mx.y > .5 ? ${K[1]}. : ${K[0]}.; vec2 gn = texture(uN, vec3(vW.xz / (mx.w > .5 ? 2.4 : mx.y > .5 ? 3.3 : 2.9), ly)).xy * 2. - 1.; normal = normalize(normal + (viewMatrix * vec4(gn.x, 0., gn.y, 0.)).xyz * (mx.x > .5 ? .30 : .75) * nk); }`)
        .replace('#include <aomap_fragment>', 'reflectedLight.directDiffuse *= mix(clouds(vW.xz, uTime), 1., uNight);');
      farLight(s, 'vW');
      if (LITE.on) lighten(s);
    };
    const S = 32, nc = (M.GN - 1) / S, H = M.heightField;
    this.chunks = [];
    const index = (st) => { const ix = []; for (let j = 0; j < S; j += st) for (let i = 0; i < S; i += st) { const o = j * (S + 1) + i, b = o + st, c = o + st * (S + 1), d = c + st; ix.push(o, c, b, b, c, d); } return new THREE.BufferAttribute(new Uint16Array(ix), 1); };
    const ix = [index(1), index(2), index(4)];
    for (let cj = 0; cj < nc; cj++) for (let ci = 0; ci < nc; ci++) {
      const n = (S + 1) ** 2, P = new Float32Array(n * 3), N = new Float32Array(n * 3), X = new Float32Array(n * 4);
      let o = 0;
      for (let j = 0; j <= S; j++) for (let i = 0; i <= S; i++, o++) {
        const gi = ci * S + i, gj = cj * S + j, k = gj * M.GN + gi, x = -2560 + gi * M.GRID, z = -2560 + gj * M.GRID;
        P[o * 3] = x; P[o * 3 + 1] = H[k]; P[o * 3 + 2] = z;
        const hx = H[gj * M.GN + Math.min(gi + 1, M.GN - 1)] - H[gj * M.GN + Math.max(gi - 1, 0)], hz = H[Math.min(gj + 1, M.GN - 1) * M.GN + gi] - H[Math.max(gj - 1, 0) * M.GN + gi], l = Math.hypot(hx, 16, hz);
        N[o * 3] = -hx / l; N[o * 3 + 1] = 16 / l; N[o * 3 + 2] = -hz / l;
        X.set(M.groundMix(x, z), o * 4);
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(P, 3));
      g.setAttribute('normal', new THREE.BufferAttribute(N, 3));
      g.setAttribute('aMix', new THREE.BufferAttribute(X, 4));
      g.setIndex(ix[0]);
      g.computeBoundingSphere();
      const q = new THREE.Mesh(g, m);
      q.receiveShadow = true;
      q.matrixAutoUpdate = false;
      q.userData.ix = ix; q.renderOrder = .6;
      this.still.add(q);
      this.chunks.push(q);
    }
  }

  roads() {
    const T = 256, cells = new Map(), at = (x, z) => { const k = Math.floor(x / T) + ',' + Math.floor(z / T); if (!cells.has(k)) cells.set(k, new Quads()); return cells.get(k); };
    const As = A.L.Asphalt, Pv = A.L.Paving, Co = A.L.Concrete, Pl = A.L.PaintedMetal;
    const Y = M.LAND;
    const strip = (e, s0, s1, o0, o1, dy, layer, tint, ut, step = 8) => {
      const n = Math.max(1, Math.ceil((s1 - s0) / step));
      for (let i = 0; i < n; i++) {
        const P = [], uv = [];
        for (const [s, side] of [[s0 + (s1 - s0) * i / n, 0], [s0 + (s1 - s0) * i / n, 1], [s0 + (s1 - s0) * (i + 1) / n, 1], [s0 + (s1 - s0) * (i + 1) / n, 0]]) {
          const a = M.along(e, clamp(s - .5, 0, e.L)), b = M.along(e, clamp(s + .5, 0, e.L)), p = M.along(e, s);
          let dx = a[2] + b[2], dz = a[3] + b[3]; const l = Math.hypot(dx, dz) || 1; dx /= l; dz /= l;
          const o = side ? o1 : o0;
          P.push([p[0] + dz * o, Y + dy + M.lift(e, s), p[1] - dx * o]); uv.push([o / ut, s / ut]);
        }
        at(P[0][0], P[0][2]).quad(P, uv, layer, tint);
      }
    };
    for (const e of M.edges) {
      const dy = .05 + (e.id % 5) * .007, w = e.w / 2;
      if (e.cls === 'soi') { strip(e, 0, e.L, -w, w, .035, Co, [.8, .8, .8], 3, 20); continue; }
      strip(e, 0, e.L, -w, w, dy, As, e.cls === 'out' ? [1.1, 1.08, 1.04] : [1, 1, 1], 4);
      const a = 13, b = e.L - 13;
      if (b > a) {
        for (let s = a; s < b; s += 9) strip(e, s, Math.min(b, s + 3.4), -.07, .07, dy + .014, Pl, [.95, .78, .22], 2);
        for (const o of [-(w - 1), w - 1]) strip(e, a, b, o - .06, o + .06, dy + .014, Pl, [.85, .85, .85], 2);
        for (const [s, sg] of [[a - 1.6, 1], [b + 1.6, -1]]) if ((M.nodes[sg > 0 ? e.a : e.b].light)) { strip(e, s - .2, s + .2, sg > 0 ? -w + 1 : 0, sg > 0 ? 0 : w - 1, dy + .014, Pl, [.85, .85, .85], 2); for (let o = -w + 1.2; o < w - 1.2; o += 1) strip(e, s - sg * 3.6 - 1.1, s - sg * 3.6 + 1.1, o, o + .5, dy + .014, Pl, [.85, .85, .85], 2); }
      }
      if (e.cls === 'main') for (const sd of [-1, 1]) {
        const o = [w, w + 3.4].map((v) => v * sd), s0 = 9.5, s1 = e.L - 9.5;
        if (s1 <= s0) continue;
        strip(e, s0, s1, Math.min(...o), Math.max(...o), .17, Pv, [1, 1, 1], 2.4);
        const n = Math.ceil((s1 - s0) / 8);                     // kerb
        for (let i = 0; i < n; i++) { const p = M.along(e, s0 + (s1 - s0) * i / n), q = M.along(e, s0 + (s1 - s0) * (i + 1) / n), f = (t, y) => [t[0] + t[3] * w * sd, Y + y + M.lift(e, s0), t[1] - t[2] * w * sd]; if (M.lift(e, s0 + (s1 - s0) * i / n) < .05) at(p[0], p[1]).quad([f(p, .02), f(q, .02), f(q, .17), f(p, .17)], [[0, 0], [2, 0], [2, .1], [0, .1]], Co, i % 2 ? [.95, .95, .95] : [.75, .2, .15], [-p[3] * sd, 0, p[2] * sd]); }
      }
    }
    for (const n of M.nodes) { const R = 7.6, q = at(n.x, n.z); for (let i = 0; i < 6; i++) { const f = (k) => { const a = k / 12 * Math.PI * 2; return [n.x + Math.cos(a) * R, Y + .045, n.z - Math.sin(a) * R]; }, P = [[n.x, Y + .045, n.z], f(2 * i), f(2 * i + 1), f(2 * i + 2)]; q.quad(P, P.map((p) => [p[0] / 4, p[2] / 4]), As); } }
    for (const [x, z, w, d, yaw, k] of M.paved) { const c = Math.cos(yaw), s = Math.sin(yaw), y = Y + .022 + hash2(x, z) * .008, P = [[-1, 1], [1, 1], [1, -1], [-1, -1]].map(([a, b]) => { const u = a * w / 2, v = b * d / 2; return [x + u * c + v * s, y, z - u * s + v * c]; }); at(x, z).quad(P, [[0, 0], [w / 2.8, 0], [w / 2.8, d / 2.8], [0, d / 2.8]], k ? Co : hash2(x, z) < .5 ? Pv : A.L.GDirt, k ? [.92, .92, .92] : [1, 1, 1]); }
    this.roadMeshes = [...cells.values()].map((q) => { const m = q.mesh(this.bare); m.renderOrder = .5; this.still.add(m); return m; });
    // power lines
    const by = new Map(), S = this.spans = [];
    for (const o of M.items) if (o.m === 'powerpole') { if (!by.has(o.line)) by.set(o.line, []); by.get(o.line).push(o); }
    for (const v of by.values()) for (let i = 1; i < v.length; i++) if (Math.hypot(v[i - 1].x - v[i].x, v[i - 1].z - v[i].z) <= 95) S.push([v[i - 1], v[i]]);
    const g = this.wire = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(new Float32Array(S.length * 144), 3));
    this.wires();
    const lm = new THREE.LineBasicMaterial({ color: 0x18191a, transparent: true, opacity: .8, depthWrite: false });
    lm.onBeforeCompile = (q) => { q.vertexShader = q.vertexShader.replace('#include <common>', '#include <common>\nvarying float vD;').replace('#include <fog_vertex>', '#include <fog_vertex>\nvD = -mvPosition.z;'); q.fragmentShader = q.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vD;').replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.a *= 1. - smoothstep(40., 260., vD);'); };
    this.scene.add(new THREE.LineSegments(g, lm));
  }

  /** The cables between the power poles, or only those of one pole. Where a pole has been knocked over they hang down from the next one and lie on the ground. */
  wires(only) {
    const P = this.wire.attributes.position, L = P.array, Y = M.LAND;
    this.spans.forEach(([a, b], n) => {
      if (only && a !== only && b !== only) return;
      let o = n * 144;
      const len = Math.hypot(a.x - b.x, a.z - b.z), y = (t) => { if (!a.gone && !b.gone) return Y + 9.6 - 4.4 * t * (1 - t); const q = a.gone && b.gone ? 99 : (a.gone ? 1 - t : t) * len; return Y + .07 + 9.53 * Math.max(0, 1 - q / 5.5) ** 1.6; };
      for (const k of [-1.2, -.6, .6, 1.2]) for (let j = 0; j < 6; j++) for (const i of [j, j + 1]) {
        const t = a.gone === b.gone || (!a.gone && !b.gone) ? i / 6 : a.gone ? 1 - (i / 6) ** 2.2 : (i / 6) ** 2.2;        // more points where the cable bends
        L[o++] = lerp(a.x + Math.cos(a.yaw) * k, b.x + Math.cos(b.yaw) * k, t); L[o++] = y(t); L[o++] = lerp(a.z - Math.sin(a.yaw) * k, b.z - Math.sin(b.yaw) * k, t);
      }
    });
    P.needsUpdate = true;
  }

  // ---------------------------------------------------------------- items
  items() {
    this.batches = {};
    this.cells = Array.from({ length: CN * CN }, (_, i) => ({ t: new Map(), box: new THREE.Box3(), x: -2500 + (i % CN + .5) * CS, z: -2500 + ((i / CN | 0) + .5) * CS, top: 4 }));
    this.solid = this.cells.map(() => []);                       // buildings, damaged ones included
    this.posts = this.cells.map(() => []);                       // trees, poles, furniture
    for (const o of M.items) { this.insert(o); const c = cellOf(o.x, o.z), m = A.models[o.m]; if (M.isBuilding(o.m)) this.solid[c].push(o); else if (m.radius) this.posts[c].push(o); }
    for (const c of this.cells) c.box.set(new THREE.Vector3(c.x - CS / 2 - 24, -6, c.z - CS / 2 - 24), new THREE.Vector3(c.x + CS / 2 + 24, c.top + 6, c.z + CS / 2 + 24));
    this.fr = new THREE.Frustum();
    this.pv = new THREE.Matrix4();
  }

  matrixOf(o) {
    const s = o.s ?? 1, c = Math.cos(o.yaw), t = Math.sin(o.yaw), w = o.wide ?? 1;
    if (!o.pitch) return [c * s * w, 0, -t * s * w, 0, 0, s, 0, 0, t * s, 0, c * s, 0, o.x, o.y, o.z, 1];
    const cp = Math.cos(o.pitch), sp = Math.sin(o.pitch);
    return [c * w, 0, -t * w, 0, t * sp, cp, c * sp, 0, t * cp, -sp, c * cp, 0, o.x, o.y, o.z, 1];
  }

  insert(o) {
    const c = this.cells[cellOf(o.x, o.z)];
    o.mx = this.matrixOf(o);
    c.top = Math.max(c.top, o.y + A.models[o.m].max[1]);
    if (!c.t.has(o.m)) c.t.set(o.m, { list: [], M: null, C: null });
    const g = c.t.get(o.m);
    g.list.push(o);
    if (this.far && A.models[o.m].size[2] > 4.5) this.far.miss = performance.now() + 600;
    g.M = g.S = null; c.old = true;
    const m = A.models[o.m], z = o.s ?? 1;
    o.br = m.reach * z + (o.pitch ? m.max[1] * z : 0); o.bh = m.max[1] * z;      // how wide and how high
    this.cg?.clear();
  }

  /** A new building while the game runs. */
  add(o) { this.insert(o); this.solid[cellOf(o.x, o.z)].push(o); this.nb?.clear(); this.cg?.clear(); this.gc?.clear(); this.lc?.clear(); }

  remove(o) {
    const c = this.cells[cellOf(o.x, o.z)], g = c.t.get(o.m), i = g ? g.list.indexOf(o) : -1;
    if (i >= 0) { g.list.splice(i, 1); g.M = g.S = null; c.old = true; }
    if (o.m === 'lamp') this.lamps.at = null; else if (A.models[o.m].size[2] > 4.5) this.far.miss = performance.now() + 600;      // its far shadow and its light go with it
  }

  batch(m, l, only) {
    const c = A.models[m].bt?.[only ? 1 : 0][l];
    if (c) return c;
    if (A.models[m].wait) return null;                          // its geometry is still on the way
    if (l === 'x' && !A.models[m].geo.x) l = 'h';
    const k = m + l + (only ? '~' : '');
    if (!(k in this.batches)) { const g = (this.lean && l !== 'h' && l !== 'x' && light(A.models[m], l)) || A.models[m].geo[l], pane = A.models[m].kind === 'glass' || l === 'pane'; this.batches[k] = g ? new Batch(this.still, g, l === 'pane' ? this.clearMat : pane ? this.glassMat : g.userData.solid ? this.bare : this.mat, g.userData.solid ? this.bareDepth : this.depth, { cast: l !== 2 && l !== 3 && l !== 'in' && !pane && !/^(grass\d|lawn)$/.test(m), cap: 16, only }) : l === 'h' ? this.batch(m, 0, only) : null; if (g && !pane) this.batches[k].mesh.renderOrder = ORDER[l] ?? 0; }
    const b = this.batches[k];
    if (b) (A.models[m].bt ??= [{}, {}])[only ? 1 : 0][l] = b;                 // found again without putting names together
    return b;
  }

  /** The same for the city: only a few models may go to the graphics card in one frame, another level stands in until then. */
  soon(m, l, only) {
    if (l === 'x' && !A.models[m].geo.x) l = 'h';
    const c = A.models[m].bt?.[only ? 1 : 0][l];
    if (c) return c;
    const k = m + l + (only ? '~' : '');
    if (k in this.batches) return this.batches[k];
    if (this.budget-- > 0) return this.batch(m, l, only);
    if (!only && typeof l === 'number') for (const n of [l + 1, l - 1, l + 2]) { const b = this.batches[m + n]; if (b) return b; }
    if (l === 'h') return this.batches[m + 0] ?? null;
    return null;
  }

  person(m, l) { if (l === 'h' && !A.models[m].geo.h) l = 0; if (l === 'xh' && !A.models[m].geo.xh) l = 'x0'; const k = '#' + m + l; if (!(k in this.batches)) this.batches[k] = new Batch(this.still, (this.lean && l !== 'h' && l !== 'xh' && l !== 'x' && light(A.models[m], l)) || A.models[m].geo[l], this.skinMat, this.skinDepth, { skin: true, cast: l !== 1 && l !== 'x1', cap: 16 }); return this.batches[k]; }

  /** The dense level, or the finest one when the camera is close enough. */
  near1(m, d, k = 1) { return d < this.xr * k * this.thrift ? this.fine.level(m) : 'h'; }

  /** Something small in a hand or on a wall, d metres away. */
  hand(m, d = 0) { const g = A.models[m].geo; return this.batch(m, this.hi && g.h && d < 7 ? this.near1(m, d) : d < (this.hi ? 12 : 2.6) ? 0 : d < 11 ? 1 : 2); }

  /** Phones: the light set on or off. Every list of copies is made anew, and the blocks go. */
  setLean(on, lite = on) {
    on = !!(on && A.lean); lite = !!lite;
    if (LITE.on !== lite) { LITE.on = lite; for (const m of [this.mat, this.bare, this.glassMat, this.clearMat, this.skinMat, this.soil, this.water.material]) m.needsUpdate = true; }
    if (!!this.lean === on) return;
    this.lean = on; this.envHour = -99; this.ex = undefined;
    for (const m in A.models) A.models[m].bt = undefined;
    for (const k in this.batches) this.lose(k);
    for (const c of this.cells) this.unblock(c);
    for (const q of this.roadMeshes) { q.visible = true; q.geometry.setDrawRange(0, Infinity); }
    for (const q of this.chunks) q.visible = true;
  }

  unblock(c) { if (!c.far) return; this.still.remove(c.far); c.far.geometry.dispose(); c.far = null; this.blocks--; }

  /** All houses and trees of one cell, far away, as one piece that the graphics card keeps: nothing to sort and nothing to send in every picture. */
  block(c) {
    if (c.far && !c.old) return c.far;
    if (this.make-- <= 0) return c.far ?? null;
    this.unblock(c); c.old = false;
    const L = A.lean, S = L.info.models, P = L.pos; let n = 0;
    for (const [m, g] of c.t) n += (S[m]?.far?.[1] ?? 0) * g.list.length;
    const pos = new Float32Array(n * 5), b = new Uint8Array(n * 12), s8 = new Int8Array(b.buffer);
    let o = 0;
    for (const [m, g] of c.t) {
      const f = S[m]?.far; if (!f) continue;
      for (const it of g.list) {
        const t = it.mx, k = 1 / (Math.hypot(t[4], t[5], t[6]) || 1), q = it.c;
        for (let v = f[0]; v < f[0] + f[1]; v++, o++) {
          const a = v * 8, x = P[a], y = P[a + 1], z = P[a + 2], d = o * 5, e = v * 32 + 20, h = o * 12, nx = L.i8[e], ny = L.i8[e + 1], nz = L.i8[e + 2];
          pos[d] = t[0] * x + t[4] * y + t[8] * z + t[12] - c.x; pos[d + 1] = t[1] * x + t[5] * y + t[9] * z + t[13]; pos[d + 2] = t[2] * x + t[6] * y + t[10] * z + t[14] - c.z; pos[d + 3] = P[a + 3]; pos[d + 4] = P[a + 4];
          s8[h] = (t[0] * nx + t[4] * ny + t[8] * nz) * k * .98; s8[h + 1] = (t[1] * nx + t[5] * ny + t[9] * nz) * k * .98; s8[h + 2] = (t[2] * nx + t[6] * ny + t[10] * nz) * k * .98; s8[h + 3] = L.i8[e + 3];
          const w = q && L.b[e + 9] & 1; for (let i = 0; i < 3; i++) b[h + 4 + i] = Math.min(255, L.b[e + 4 + i] * (w ? q[i] : 1));
          b[h + 8] = L.b[e + 8]; b[h + 9] = L.b[e + 9]; b[h + 10] = L.b[e + 10];
        }
      }
    }
    const g = new THREE.BufferGeometry(), I = new THREE.InterleavedBuffer(pos, 5), B = new THREE.InterleavedBuffer(b, 12), N = new THREE.InterleavedBuffer(s8, 12), A1 = (k, B, n, o, norm) => g.setAttribute(k, new THREE.InterleavedBufferAttribute(B, n, o, norm));
    for (const q of [I, B, N]) q.onUpload(function () { this.array = new this.array.constructor(0); });
    A1('position', I, 3, 0); A1('uv', I, 2, 3); A1('normal', N, 3, 0, true); A1('aAO', N, 1, 3, true); A1('aCol', B, 3, 4, true); A1('aLay', B, 3, 8, false);
    g.setDrawRange(0, n); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, c.top / 2, 0), CS * .9 + c.top);
    const q = c.far = new THREE.Mesh(g, this.mat); q.renderOrder = .4; q.position.set(c.x, 0, c.z); q.updateMatrix(); q.updateMatrixWorld(true); q.matrixAutoUpdate = false; q.frustumCulled = false; q.visible = false;
    this.blocks = (this.blocks ?? 0) + 1;
    this.still.add(q);
    return q;
  }

  forget(k) { for (const m in A.models) A.models[m].bt = undefined; for (const q of [k, k + '~']) this.lose(q); }

  /** The points of a pack are shared by all its models, and most exist only on the graphics card: those must stay there, or every model of the pack is gone. */
  lose(k) {
    const b = this.batches[k]; delete this.batches[k];
    if (!b) return;
    const g = b.mesh.geometry; this.still.remove(b.mesh); b.mesh.dispose();
    for (const n in b.geo.attributes) if (!(b.geo.attributes[n].data ?? b.geo.attributes[n]).array.length) g.deleteAttribute(n);
    g.dispose();
  }

  /** Can the camera see a ball here? */
  sees(x, y, z, r) {
    if (!this.cull) return true;
    for (const p of this.fr.planes) if (p.normal.x * x + p.normal.y * y + p.normal.z * z + p.constant < -r) return false;
    return true;
  }

  /** Can something r wide and h high throw a shadow into the part of the world that has shadows? */
  shades(x, y, z, r, h) {
    if (!this.cull) return true;
    const L = this.sunL, R = this.shR; if (!L) return true;
    const dx = x - L.x, dy = y + h / 2 - L.y, dz = z - L.z, q = r + h / 2 + R + 2;
    if (Math.abs(dx * L.rx + dz * L.rz) > q || Math.abs(dx * L.ux + dy * L.uy + dz * L.uz) > q) return false;
    const far = R * 1.45 + r + h * L.cot + 4;
    return dx * dx + dz * dz < far * far;
  }

  /** Start of a frame: fill all batches with what the camera can see. Moving things are pushed by their owners, then finish(). */
  begin(camera) {
    this.eye = camera.position;
    this.fine.tick();
    handsFree();
    for (const k in this.batches) this.batches[k]?.begin();
    this.fr.setFromProjectionMatrix(this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const cx = camera.position.x, cz = camera.position.z, D = this.detail, LE = this.lean, E = LE ? this.reachK * this.thrift : D * (D < .7 ? .55 : 1) * this.thrift, D2 = LE ? 1 : D, T = LE ? LEAN : FAR, hi = this.hi * this.thrift;                  // phones change to the lighter levels sooner, but see as far
    const P = this.pl ??= new Float64Array(24), cull = this.cull && !!this.sunL, L = this.sunL ?? { x: 0, y: 0, z: 0, rx: 0, rz: 0, ux: 0, uy: 0, uz: 0, cot: 0 }, SX = L.x, SY = L.y, SZ = L.z, RX = L.rx, RZ = L.rz, UX = L.ux, UY = L.uy, UZ = L.uz, CT = L.cot, SR = this.shR + 2, FR = this.shR * 1.45 + 4;
    this.fr.planes.forEach((p, i) => { P[i * 4] = p.normal.x; P[i * 4 + 1] = p.normal.y; P[i * 4 + 2] = p.normal.z; P[i * 4 + 3] = p.constant; });
    this.seen = 0; this.make = this.ex !== undefined && Math.hypot(cx - this.ex, cz - this.ez) < 30 ? 1 : 1e9;
    this.budget = this.ex !== undefined && Math.hypot(cx - this.ex, cz - this.ez) < 30 ? 3 : 1e9; this.ex = cx; this.ez = cz;      // after a jump everything at once
    for (const c of this.cells) {
      const d = Math.max(0, Math.hypot(Math.max(0, Math.abs(c.x - cx) - CS / 2), Math.max(0, Math.abs(c.z - cz) - CS / 2)));
      if (LE && c.far) c.far.visible = false;
      if (LE && this.make > 1e8 && d < END) this.block(c);       // after a jump all round, so that turning the head costs nothing
      if (d > 60 && !this.fr.intersectsBox(c.box)) continue;
      const far = LE && d > BLOCK && d < END ? this.block(c) : null;
      if (far) far.visible = true;
      for (const [m, g] of c.t) {
        const F = T[A.models[m].kind], n = g.list.length;
        if (!n || d > F[2] * D2 || (far && A.lean.info.models[m]?.far)) continue;
        const k = d > F[1] * E ? (d > F[1] * E * 1.6 && A.models[m].geo[3] ? 3 : 2) : -1;
        if (k > 0) {
          const b = this.soon(m, k);
          if (!b) continue;
          if (!g.M) { g.M = new Float32Array(n * 16); g.C = new Float32Array(n * 3).fill(1); g.list.forEach((o, i) => { g.M.set(o.mx, i * 16); if (o.c) g.C.set(o.c, i * 3); }); }
          b.many(g.M, g.C, n);
          this.seen += n;
          continue;
        }
        // this loop meets thousands of things in every picture: numbers lie in one list, nothing is created here
        const Q = g.S ??= this.sizes(g.list), md = A.models[m], K = md.geo, hk = hi * (HI[md.kind] ?? 1), F0 = F[0] * E, F1 = F[1] * E, F2 = F[2] * D2, inn = 9 + 13 * D, pan = 8 + 14 * D, slo = 24 * D;
        for (let i = 0, a = 0; i < n; i++, a += 8) {
          const x = Q[a], y = Q[a + 1], z = Q[a + 2], ex = x - cx, ez = z - cz, q = Math.sqrt(ex * ex + ez * ez);
          if (q > F2) continue;
          let vis = true, sun = true;
          if (cull) {
            const r = Q[a + 3];
            for (let p = 0; p < 24; p += 4) if (P[p] * x + P[p + 1] * y + P[p + 2] * z + P[p + 3] < -r) { vis = false; break; }
            const sx = x - SX, sy = y - SY, sz = z - SZ, sr = Q[a + 4], v = sx * RX + sz * RZ, w = sx * UX + sy * UY + sz * UZ, far = Q[a + 5] + FR + Q[a + 6] * CT;
            sun = v < sr + SR && v > -sr - SR && w < sr + SR && w > -sr - SR && sx * sx + sz * sz < far * far;
            if (!vis && !sun) continue;
          }
          const o = g.list[i], e = q - Q[a + 7];
          let l = e < hk ? this.near1(m, e, HI[md.kind] ?? 1) : q < F0 ? 0 : q < F1 ? 1 : 2;
          if (!vis) { if (l === 'h' || l === 'x') l = 0; if (l !== 2) this.soon(m, l, true)?.push(o.mx, o.c); continue; }          // behind the camera, but its shadow may lie in front
          this.soon(m, l)?.push(o.mx, o.c, !sun);
          const fine = l === 0 || l === 'h' || l === 'x';
          if (fine && !K.h && K.in && e < inn) this.soon(m, 'in')?.push(o.mx, o.c);
          if (K.pane && e < pan) this.soon(m, 'pane')?.push(o.mx, o.c);
          if (md.doors && fine && !md.wait) this.doors?.draw(o, Math.max(0, e), D, !sun);
          if (md.slots && e < slo) this.slots(o, camera.position, D);
          this.seen++;
        }
      }
    }
    this.grass(cx, cz, D);
    if (this.lush) this.lawn(cx, cz);
    for (const q of this.chunks) { const s = q.geometry.boundingSphere, d = Math.hypot(s.center.x - cx, s.center.z - cz); if (LE) { q.visible = d < 1500; q.geometry.setIndex(q.userData.ix[d < 170 ? 0 : d < 480 ? 1 : 2]); } else q.geometry.setIndex(q.userData.ix[d < 520 ? 0 : 1]); }
    if (LE) { for (const q of this.roadMeshes) { const s = q.geometry.boundingSphere, d = Math.hypot(s.center.x - cx, s.center.z - cz) - s.radius; q.visible = d < 1000; q.geometry.setDrawRange(0, d < 45 ? Infinity : q.geometry.userData.n); } if (this.blocks > KEEP) this.sweep(cx, cz); }
    this.dome.position.copy(camera.position);
  }

  /** The memory of a phone is small: blocks that are far away go. */
  sweep(x, z) { this.cells.filter((c) => c.far).sort((a, b) => Math.hypot(b.x - x, b.z - z) - Math.hypot(a.x - x, a.z - z)).slice(0, 30).forEach((c) => this.unblock(c)); }

  /** Middle, size for the camera, size for the sun, width, height and reach of the things in a list. */
  sizes(L) { const S = new Float32Array(L.length * 8); L.forEach((o, i) => { const h = o.bh / 2; S.set([o.x, o.y + h, o.z, o.br * 1.42 + h + .5, o.br * 1.42 + h, o.br * 1.42, o.bh, A.models[o.m].reach * (o.s ?? 1)], i * 8); }); return S; }

  /** Where the props of a building stand. */
  stood(o) {
    if (o.sl?.m === o.m && (o.sl.all || !A.hold)) return o.sl;
    const L = o.sl = Object.assign( A.models[o.m].slots.map(([m, x, y, z, yaw, s]) => {
      const a = Math.cos(o.yaw), b = Math.sin(o.yaw), q = A.models[m], w = { m, x: o.x + x * a + z * b, y: o.y + y, z: o.z - x * b + z * a, yaw: o.yaw + yaw, s, p: [x, y, z], r: Math.hypot(...q.size) / 2 };
      w.mx = this.matrixOf(w); return w;
    }), { m: o.m, all: !!A.hold });
    // the rods of lamps that hang from a high roof
    const a = Math.cos(o.yaw), b = Math.sin(o.yaw);
    for (const [x, y0, y1, z] of A.hold?.[o.m]?.g ?? []) { const h = y1 - y0, w = { m: 'leaf_iron', c: [.12, .11, .1], x: o.x + x * a + z * b, y: o.y + y0, z: o.z - x * b + z * a, r: h / 2 }; w.mx = [.03 * a, 0, -.03 * b, 0, 0, h / 2, 0, 0, .45 * b, 0, .45 * a, 0, w.x - .015 * a, w.y, w.z + .015 * b, 1]; L.push(w); }
    return L;
  }

  /** The props that stand in a building. live = which of them still do. */
  slots(o, c, D, live) {
    const L = this.stood(o);
    for (let i = 0; i < L.length; i++) {
      const w = L[i];
      if (live && !live[i]) continue;
      const q = Math.hypot(w.x - c.x, w.y - c.y, w.z - c.z);
      if (q > (9 + 17 * w.r) * D || !this.sees(w.x, w.y + w.r, w.z, w.r * 2 + 1.5)) continue;
      const g = A.models[w.m].geo;
      this.soon(w.m, g.h && q < (2.5 + 4 * w.r) * Math.min(1, D) ? 'h' : q < (5 + 7 * w.r) * D ? 0 : this.lean || q < (7 + 12 * w.r) * D ? 1 : 2)?.push(w.mx, w.c);
      if (g.pane) this.soon(w.m, 'pane')?.push(w.mx);
    }
  }

  grass(cx, cz, D) {
    const R = this.lush ? 74 : Math.min(62, 46 * D), S = D < .9 || this.lean ? 2.1 : D > 1.3 ? 1.05 : 1.3, i0 = Math.floor((cx - R) / S), i1 = Math.floor((cx + R) / S), j0 = Math.floor((cz - R) / S), j1 = Math.floor((cz + R) / S);
    this.gc ??= new Map();
    if (this.gc.size > 24000 || this.gS !== S) { this.gc.clear(); this.gS = S; }
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) {
      const k = j * 8192 + i;
      let g = this.gc.get(k);
      if (g === undefined) {
        g = null;
        const x = (i + hash2(i, j)) * S, z = (j + hash2(i + 99, j)) * S, w = M.sample(M.water, x, z);
        if (w > -1.6 && w < 3.4 && S < 2 && noise2(x / 11, z / 11) > .42 && M.sample(M.roadD, x, z) > 5 && this.openGround(x, z)) { const s = 1.1 + .9 * hash2(j, i), a = hash2(i + 5, j) * 6.28, c = Math.cos(a) * s * .7, t = Math.sin(a) * s * .7; g = { f: 1, m: [c, 0, -t, 0, 0, s, 0, 0, t, 0, c, 0, x, M.landY(x, z) - .05, z, 1], x, z }; } else      // reeds along the bank
        if (w > 3 && M.sample(M.roadD, x, z) > 4.2 && !M.farmBed(x, z) && !(Math.abs(x - M.yard.x) < 22.8 && Math.abs(z - M.yard.z) < 12.8)) {
          const mx = M.groundMix(x, z), f = mx[2] > .5;
          if (hash2(i, j + 77) < (f ? 1 : mx[0] * (S > 2 ? .35 + .9 * noise2(x / 9, z / 9) : (D > 1.3 ? .30 : .16) + 1.3 * smooth(.26, .64, noise2(x / 7, z / 7)))) && this.openGround(x, z)) { const s = f ? .95 + .4 * hash2(j, i) : S > 2 ? .45 + .7 * hash2(j, i) : .30 + .55 * hash2(j, i) ** 2 + .35 * noise2(x / 7, z / 7), a = hash2(i + 5, j) * 6.28, c = Math.cos(a) * s, t = Math.sin(a) * s; g = { f, m: [c, 0, -t, 0, 0, s, 0, 0, t, 0, c, 0, x, M.landY(x, z) - .05, z, 1], x, z }; }
        }
        this.gc.set(k, g);
      }
      if (!g) continue;
      const q = Math.hypot(g.x - cx, g.z - cz);
      if (q < R && this.sees(g.x, g.m[13] + .8, g.z, 1.8)) this.batch(g.f ? 'grass1' : 'grass0', q < (this.lush ? 16 : 0) ? 'h' : q < R * .4 ? 0 : 1).push(q > R * .78 ? low(g.m, 1 - .9 * (q / R - .78) / .22) : g.m);      // grows out of the ground instead of popping up
    }
  }

  /** Ultra: a carpet of single blades round the camera. */
  lawn(cx, cz) {
    const S = 1.9, R = 23, b = this.batch('lawn', 'h');
    this.lc ??= new Map();
    if (this.lc.size > 6000) this.lc.clear();
    for (let j = Math.floor((cz - R) / S); j <= (cz + R) / S; j++) for (let i = Math.floor((cx - R) / S); i <= (cx + R) / S; i++) {
      const k = j * 8192 + i;
      let g = this.lc.get(k);
      if (g === undefined) {
        const x = (i + .5) * S, z = (j + .5) * S;
        g = null;
        if (M.sample(M.water, x, z) > 4 && M.sample(M.roadD, x, z) > 2.6 && !M.farmBed(x, z) && this.openGround(x, z)) {
          const m = M.groundMix(x, z), f = m[0] + m[2];
          if (f > .3 + .3 * hash2(i, j)) { const a = Math.floor(hash2(i + 3, j) * 4) * Math.PI / 2, c = Math.cos(a), t = Math.sin(a), h = (.45 + f * .7 + .5 * noise2(x / 7, z / 7)) * (m[2] > .5 ? 2.2 : 1), v = .8 + .35 * hash2(j, i); g = { x, z, m: [c, 0, -t, 0, 0, h, 0, 0, t, 0, c, 0, x, M.landY(x, z) - .02, z, 1], c: [v * (1 + .3 * noise2(x / 11, z / 11)), v, v * .8] }; }
        }
        this.lc.set(k, g);
      }
      if (g && Math.hypot(g.x - cx, g.z - cz) < R && this.sees(g.x, g.m[13] + .4, g.z, 2)) b.push(g.m, g.c);
    }
  }

  /** false under buildings */
  openGround(x, z) {
    for (const o of this.near(x, z)) { const m = A.models[o.m], c = Math.cos(o.yaw), s = Math.sin(o.yaw), dx = x - o.x, dz = z - o.z, u = dx * c - dz * s, v = dx * s + dz * c; if (u > m.min[0] - .3 && u < m.max[0] + .3 && v > m.min[2] - .3 && v < m.max[2] + .3) return false; }
    return true;
  }

  /** Buildings whose cell is next to a point. */
  near(x, z) {
    const k = cellOf(x, z);
    this.nb ??= new Map();
    if (!this.nb.has(k)) {
      const L = [], ci = k % CN, cj = k / CN | 0;
      for (let j = Math.max(0, cj - 1); j <= Math.min(CN - 1, cj + 1); j++) for (let i = Math.max(0, ci - 1); i <= Math.min(CN - 1, ci + 1); i++) L.push(...this.solid[j * CN + i]);
      this.nb.set(k, L);
    }
    return this.nb.get(k);
  }

  /** The few buildings within some metres of a point, for feet and wheels. */
  close(x, z) {
    const X = Math.floor(x / 25), Z = Math.floor(z / 25), k = X * 4096 + Z, G = this.cg ??= new Map();
    let L = G.get(k);
    if (!L) {
      if (G.size > 3000) G.clear();
      const cx = (X + .5) * 25, cz = (Z + .5) * 25;
      L = this.near(cx, cz).filter((o) => { const m = A.models[o.m], r = Math.hypot(Math.max(-m.min[0], m.max[0]), Math.max(-m.min[2], m.max[2])) + 17.7 + 5; return (o.x - cx) ** 2 + (o.z - cz) ** 2 < r * r; });
      G.set(k, L);
    }
    return L;
  }

  /** Trees, poles and furniture whose foot is within r. */
  *postsNear(x, z, r) {
    const a = cellOf(x - r, z - r), b = cellOf(x + r, z + r);
    for (let j = a / CN | 0; j <= (b / CN | 0); j++) for (let i = a % CN; i <= b % CN; i++) for (const o of this.posts[j * CN + i]) if (!o.gone) { const q = A.models[o.m].radius * (o.s ?? 1) + r; if ((o.x - x) ** 2 + (o.z - z) ** 2 < q * q) yield o; }
  }

  finish() { for (const k in this.batches) this.batches[k]?.end(); }
}
