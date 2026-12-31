// Draws the static city: ground, roads, water, sky and all placed items (instanced, three detail levels, culled by 125 m cells).
import * as THREE from 'three';
import { Fine } from './fine.js';
import { A, Batch, NOISE, U, cityMaterial } from './assets.js';
import * as M from './map.js';
import { clamp, hash2, lerp, noise2, smooth } from './util.js';

const HI = { tree: 1.25, building: 1.3, temple: 2, ruin: 1.6, plant: .8 };           // ultra level: farther for the big things
const CS = 125, CN = 40;                                       // cells
export const cellOf = (x, z) => clamp(Math.floor((z + 2500) / CS), 0, CN - 1) * CN + clamp(Math.floor((x + 2500) / CS), 0, CN - 1);
const FAR = { crop: [22, 60, 170], tool: [18, 45, 80], building: [95, 300, 2600], temple: [190, 600, 4500], ruin: [150, 480, 4500], tree: [55, 170, 1150], plant: [40, 80, 130], pole: [70, 170, 420], prop: [50, 100, 190], small: [16, 30, 55], prop0: [120, 400, 900] };

const T16 = new Array(16), low = (m, k) => { for (let i = 0; i < 16; i++) T16[i] = m[i]; T16[4] *= k; T16[5] *= k; T16[6] *= k; return T16; };

/** Collects quads in the vertex format of the city material. */
class Quads {
  constructor() { this.p = []; this.u = []; this.n = []; this.c = []; this.l = []; this.i = []; }

  quad(P, uv, layer, tint = [1, 1, 1], nr = [0, 1, 0], flag = 0) {
    const o = this.p.length / 3;
    for (let k = 0; k < 4; k++) { this.p.push(...P[k]); this.u.push(...uv[k]); this.n.push(...nr); this.c.push(...tint); this.l.push(layer, flag, 0); }
    const [a, b, c] = [P[0], P[1], P[2]].map((v) => new THREE.Vector3(...v)), f = b.sub(a).cross(c.sub(a)).dot(new THREE.Vector3(...nr)) >= 0;
    this.i.push(...(f ? [o, o + 1, o + 2, o, o + 2, o + 3] : [o, o + 2, o + 1, o, o + 3, o + 2]));      // front faces look along nr
  }

  mesh(mat) {
    const g = new THREE.BufferGeometry(), f = (k, a, s, T = Float32Array) => g.setAttribute(k, new THREE.BufferAttribute(new T(a), s));
    f('position', this.p, 3); f('uv', this.u, 2); f('normal', this.n, 3); f('aCol', this.c, 3); f('aLay', this.l, 3);
    g.setAttribute('aAO', new THREE.BufferAttribute(new Float32Array(this.p.length / 3).fill(1), 1));
    g.setIndex(this.i);
    g.computeBoundingSphere();
    const m = new THREE.Mesh(g, mat);
    m.receiveShadow = true;
    m.matrixAutoUpdate = false;
    return m;
  }
}

export class World {
  constructor(scene, renderer) {
    this.scene = scene;
    this.renderer = renderer;
    this.detail = 1;
    this.rain = 0;
    this.mat = cityMaterial();
    this.glassMat = cityMaterial({ glass: true });
    this.clearMat = cityMaterial({ glass: true, clear: true });
    this.fine = new Fine(this);
    this.lush = false;                                          // the ultra lawn
    this.xr = 0;                                                // > 0: metres in which the finest level is drawn (fine.js)
    this.hi = 0;                                                // > 0: metres in which the ultra level is drawn
    this.depth = cityMaterial({ depth: true });
    this.skinMat = cityMaterial({ skin: true });
    this.skinDepth = cityMaterial({ skin: true, depth: true });
    this.dyn = {};
    this.sky();
    this.ground();
    this.roads();
    this.items();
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
          vec3 c = mix(hor, top, pow(y, .48)); c += glow * (pow(sd, 6.) * .35 + pow(sd, 60.) * .6);
          c += vec3(1., .93, .8) * smoothstep(.99955, .9998, sd) * 9. * (1. - night);
          if (v.y > .02) { vec2 q = v.xz / (v.y + .12) * 1.25 + uTime * .004; float k = smoothstep(.50, .82, fbm(q)) * smoothstep(.02, .22, v.y);
            vec3 cc = mix(hor * 1.08 + glow * .35, vec3(1.) * (.12 + 1.05 * (1. - night)), .55) * (.80 + .35 * fbm(q * 2.4 + 3.)); c = mix(c, cc, k * .85); }
          if (night > .3) { vec2 g0 = v.xz / (v.y + .3) * 210., g = floor(g0); c += step(.9955, h(g)) * h(g + 3.) * 1.3 * smoothstep(.34, .08, length(fract(g0) - .5)) * smoothstep(.05, .3, v.y) * (night - .3); float md = dot(v, normalize(vec3(-sun.x, max(.35, -sun.y), -sun.z))); c += vec3(.95, .96, 1.) * smoothstep(.9994, .9996, md) * night; }
          gl_FragColor = vec4(c, 1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    });
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), m);
    this.dome.frustumCulled = false;
    this.dome.renderOrder = -1;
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
    };
    this.water = new THREE.Mesh(new THREE.PlaneGeometry(5600, 5600).rotateX(-Math.PI / 2), w);
    this.water.receiveShadow = true;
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
    mix(this.skyU.top.value, [.006, .011, .032], [.085, .235, .60], [.075, .150, .34]);
    mix(this.skyU.hor.value, [.022, .030, .058], [.50, .62, .74], [.84, .47, .23]);
    mix(this.skyU.glow.value, [0, 0, 0], [.55, .50, .40], [1.1, .48, .15]);
    const rn = this.rain;
    if (rn > 0) for (const [k, v] of [['top', [.17, .20, .24]], ['hor', [.33, .36, .40]], ['glow', [0, 0, 0]]]) { const c = this.skyU[k].value, f = .12 + .88 * day; c.lerp(new THREE.Color(v[0] * f, v[1] * f, v[2] * f), rn * .92); }
    const mist = smooth(5, 6.2, h) * (1 - smooth(6.8, 9, h));
    this.scene.fog.density = .00062 + .0014 * mist + .0024 * rn + .0004 * (1 - day);
    this.scene.fog.color.copy(this.skyU.hor.value);
    const L = this.sun, night = sunY < -.06;
    L.color.setRGB(1, lerp(.58, .91, smooth(.05, .62, sunY)), lerp(.30, .76, smooth(.05, .62, sunY)));
    L.intensity = night ? .75 : 4.7 * smooth(-.06, .22, sunY);
    if (night) L.color.setRGB(.55, .68, 1);
    L.intensity *= 1 - .86 * rn;
    const d = night ? dir.clone().multiplyScalar(-1) : dir.clone();
    d.y = Math.max(d.y, .16);
    d.normalize();
    const tx = this.shR * 2 / 2048, fx = Math.round(focus.x / tx) * tx, fz = Math.round(focus.z / tx) * tx;
    L.target.position.set(fx, focus.y, fz);
    L.position.set(fx, focus.y, fz).addScaledVector(d, 200);
    this.hemi.color.setRGB(lerp(.34, .70, day), lerp(.42, .83, day), lerp(.66, 1, day));
    const up = 1 + 1.3 * U.uIn.value; this.hemi.groundColor.setRGB(lerp(.24, .46, day) * up, lerp(.22, .41, day) * up, lerp(.24, .33, day) * up);
    this.hemi.intensity = lerp(1.15, .74, day) * (1 + 1.1 * U.uIn.value);
    if (Math.abs(h - this.envHour) + Math.abs(rn - (this.envRain ?? 0)) * 2 > .4) {
      this.envHour = h; this.envRain = rn;
      const p = this.dome.parent;
      this.envScene.add(this.dome);
      const rt = this.pm.fromScene(this.envScene, 0, .1, 10);
      p.add(this.dome);
      this.scene.environment = rt.texture;
      this.env?.dispose();
      this.env = rt;
    }
    this.scene.environmentIntensity = lerp(.5, .55, day);
    const E = this.light ??= { sun: new THREE.Vector3(), color: new THREE.Color() };       // for the screen-space passes
    E.sun.copy(d); E.direct = clamp(L.intensity / 2.4, 0, 1); E.color.copy(L.color).multiplyScalar(L.intensity / 3.6); E.shafts = night ? 0 : .10 + .22 * dusk;
  }

  // ---------------------------------------------------------------- ground
  ground() {
    const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 });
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
        vec3 g = texture(uC, vec3(q / 5., ${K[0]}.)).rgb; g = mix(g, texture(uC, vec3(q / 23., ${K[0]}.)).rgb, .45) * mix(vec3(1.12, 1.08, .9), vec3(.82, .95, .8), wn(q * .012));
        vec2 cellp = q / 74., ci = floor(cellp), cf = abs(fract(cellp) - .5); float hue = hh(ci);
        vec3 pd = texture(uC, vec3((hue > .5 ? q.yx : q) / 5., ${K[2]}.)).rgb * mix(vec3(.72, .92, .7), vec3(1.45, 1.2, .72), smoothstep(.35, .9, hue));
        float bund = smoothstep(.482, .492, max(cf.x, cf.y)); pd = mix(pd, g * .9, bund);
        vec3 c = g * mx.x + texture(uC, vec3(q / 5., ${K[1]}.)).rgb * mx.y + pd * mx.z + texture(uC, vec3(q / 2.4, ${K[3]}.)).rgb * mx.w;
        c *= .82 + .36 * wn(q * .05); if (vW.y < 1.) c = mix(c, vec3(.20, .17, .11), smoothstep(1.1, -.4, vW.y) * .8);
        float dry = wn(q * .031 + 3.), tuft = wn(q * .42); c = mix(c, c * vec3(1.42, 1.18, .74), mx.x * smoothstep(.42, .8, dry) * .75); c *= mix(1., .74 + .5 * tuft, (mx.x + mx.y * .5) * (1. - smoothstep(60., 220., cam)));
        diffuseColor.rgb = c;`)
        .replace('#include <normal_fragment_maps>', `float nk = 1. - smoothstep(18., 60., length(vViewPosition));
          if (nk > 0.) { float ly = mx.w > .5 ? ${K[3]}. : mx.y > .5 ? ${K[1]}. : ${K[0]}.; vec2 gn = texture(uN, vec3(vW.xz / (mx.w > .5 ? 2.4 : 5.), ly)).xy * 2. - 1.; normal = normalize(normal + (viewMatrix * vec4(gn.x, 0., gn.y, 0.)).xyz * 1.15 * nk); }`)
        .replace('#include <aomap_fragment>', 'reflectedLight.directDiffuse *= mix(clouds(vW.xz, uTime), 1., uNight);');
    };
    const S = 32, nc = (M.GN - 1) / S, H = M.heightField;
    this.chunks = [];
    const index = (st) => { const ix = []; for (let j = 0; j < S; j += st) for (let i = 0; i < S; i += st) { const o = j * (S + 1) + i, b = o + st, c = o + st * (S + 1), d = c + st; ix.push(o, c, b, b, c, d); } return new THREE.BufferAttribute(new Uint16Array(ix), 1); };
    const ix = [index(1), index(2)];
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
      q.userData.ix = ix;
      this.scene.add(q);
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
    this.roadMeshes = [...cells.values()].map((q) => { const m = q.mesh(this.mat); this.scene.add(m); return m; });
    // power lines
    const L = [], by = new Map();
    for (const o of M.items) if (o.m === 'powerpole') { if (!by.has(o.line)) by.set(o.line, []); by.get(o.line).push(o); }
    for (const v of by.values()) for (let i = 1; i < v.length; i++) for (const k of [-1.2, -.6, .6, 1.2]) {
      const a = v[i - 1], b = v[i], f = (o, t) => [o.x + Math.cos(o.yaw) * k, Y + 9.6, o.z - Math.sin(o.yaw) * k, t], A0 = f(a), B0 = f(b);
      if (Math.hypot(a.x - b.x, a.z - b.z) > 95) continue;
      for (let j = 0; j < 6; j++) for (const t of [j / 6, (j + 1) / 6]) L.push(lerp(A0[0], B0[0], t), A0[1] - 1.1 * 4 * t * (1 - t), lerp(A0[2], B0[2], t));
    }
    const g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(L, 3));
    const lm = new THREE.LineBasicMaterial({ color: 0x18191a, transparent: true, opacity: .8, depthWrite: false });
    lm.onBeforeCompile = (q) => { q.vertexShader = q.vertexShader.replace('#include <common>', '#include <common>\nvarying float vD;').replace('#include <fog_vertex>', '#include <fog_vertex>\nvD = -mvPosition.z;'); q.fragmentShader = q.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vD;').replace('#include <opaque_fragment>', '#include <opaque_fragment>\ngl_FragColor.a *= 1. - smoothstep(40., 260., vD);'); };
    this.scene.add(new THREE.LineSegments(g, lm));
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
    g.M = null;
  }

  /** A new building while the game runs. */
  add(o) { this.insert(o); this.solid[cellOf(o.x, o.z)].push(o); this.nb?.clear(); this.gc?.clear(); this.lc?.clear(); }

  remove(o) {
    const g = this.cells[cellOf(o.x, o.z)].t.get(o.m), i = g ? g.list.indexOf(o) : -1;
    if (i >= 0) { g.list.splice(i, 1); g.M = null; }
  }

  batch(m, l) {
    if (A.models[m].wait) return null;                          // its geometry is still on the way
    if (l === 'x' && !A.models[m].geo.x) l = 'h';
    const k = m + l;
    if (!(k in this.batches)) { const g = A.models[m].geo[l], pane = A.models[m].kind === 'glass' || l === 'pane'; this.batches[k] = g ? new Batch(this.scene, g, l === 'pane' ? this.clearMat : pane ? this.glassMat : this.mat, this.depth, { cast: l !== 2 && l !== 3 && l !== 'in' && !pane && !/^(grass\d|lawn)$/.test(m), cap: 16 }) : l === 'h' ? this.batch(m, 0) : null; }
    return this.batches[k];
  }

  person(m, l) { if (l === 'h' && !A.models[m].geo.h) l = 0; const k = '#' + m + l; if (!(k in this.batches)) this.batches[k] = new Batch(this.scene, A.models[m].geo[l], this.skinMat, this.skinDepth, { skin: true, cast: l !== 1, cap: 16 }); return this.batches[k]; }

  /** The dense level, or the finest one when the camera is close enough. */
  near1(m, d, k = 1) { return d < this.xr * k ? this.fine.level(m) : 'h'; }

  forget(k) { const b = this.batches[k]; if (b) { this.scene.remove(b.mesh); b.mesh.dispose(); b.mesh.geometry.dispose(); } delete this.batches[k]; }

  /** Start of a frame: fill all batches with what the camera can see. Moving things are pushed by their owners, then finish(). */
  begin(camera) {
    this.fine.tick();
    for (const k in this.batches) this.batches[k]?.begin();
    this.fr.setFromProjectionMatrix(this.pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const cx = camera.position.x, cz = camera.position.z, D = this.detail, E = D * (D < .7 ? .55 : 1);                  // phones change to the lighter levels sooner, but see as far
    this.seen = 0;
    for (const c of this.cells) {
      const d = Math.max(0, Math.hypot(Math.max(0, Math.abs(c.x - cx) - CS / 2), Math.max(0, Math.abs(c.z - cz) - CS / 2)));
      if (d > 60 && !this.fr.intersectsBox(c.box)) continue;
      for (const [m, g] of c.t) {
        const F = FAR[A.models[m].kind], n = g.list.length;
        if (!n || d > F[2] * D) continue;
        const k = d > F[1] * E ? (d > F[1] * E * 1.6 && A.models[m].geo[3] ? 3 : 2) : -1;
        if (k > 0) {
          const b = this.batch(m, k);
          if (!b) continue;
          if (!g.M) { g.M = new Float32Array(n * 16); g.C = new Float32Array(n * 3).fill(1); g.list.forEach((o, i) => { g.M.set(o.mx, i * 16); if (o.c) g.C.set(o.c, i * 3); }); }
          b.many(g.M, g.C, n);
          this.seen += n;
        } else for (const o of g.list) {
          const q = Math.hypot(o.x - cx, o.z - cz), l = q - A.models[o.m].reach * (o.s ?? 1) < this.hi * (HI[A.models[o.m].kind] ?? 1) ? this.near1(o.m, q - A.models[o.m].reach * (o.s ?? 1), HI[A.models[o.m].kind] ?? 1) : q < F[0] * E ? 0 : q < F[1] * E ? 1 : 2;
          if (q > F[2] * D) continue;
          this.batch(m, l)?.push(o.mx, o.c);
          if ((l === 0 || l === 'h' || l === 'x') && !A.models[o.m].geo.h && A.models[o.m].geo.in && q - A.models[o.m].reach < 9 + 13 * D) this.batch(m, 'in')?.push(o.mx, o.c);
          if (A.models[o.m].geo.pane && q - A.models[o.m].reach < 8 + 14 * D) this.batch(m, 'pane')?.push(o.mx, o.c);
          if (A.models[o.m].doors && (l === 0 || l === 'h' || l === 'x')) this.doors?.draw(o, Math.max(0, q - A.models[o.m].reach), D);
          if (A.models[o.m].slots && q - A.models[o.m].reach < 24 * D) this.slots(o, camera.position, D);
          this.seen++;
        }
      }
    }
    this.grass(cx, cz, D);
    if (this.lush) this.lawn(cx, cz);
    for (const q of this.chunks) { const s = q.geometry.boundingSphere, d = Math.hypot(s.center.x - cx, s.center.z - cz); q.geometry.setIndex(q.userData.ix[d < 520 ? 0 : 1]); }
    this.dome.position.copy(camera.position);
  }

  /** The props that stand in a building. live = chunks that are left of it: what lost its floor or wall is gone. */
  slots(o, c, D, live) {
    const L = o.sl ??= A.models[o.m].slots.map(([m, x, y, z, yaw, s]) => {
      const a = Math.cos(o.yaw), b = Math.sin(o.yaw), q = A.models[m], w = { m, x: o.x + x * a + z * b, y: o.y + y, z: o.z - x * b + z * a, yaw: o.yaw + yaw, s, p: [x, y, z], r: Math.hypot(...q.size) / 2 };
      w.mx = this.matrixOf(w); return w;
    });
    for (const w of L) {
      const q = Math.hypot(w.x - c.x, w.y - c.y, w.z - c.z);
      if (q > (9 + 17 * w.r) * D || (live && !live.some((k) => [0, 1, 2].every((i) => w.p[i] > k.b[i] - .3 && w.p[i] < k.b[i + 3] + .3)))) continue;
      const g = A.models[w.m].geo;
      this.batch(w.m, g.h && q < (2.5 + 4 * w.r) * Math.min(1, D) ? 'h' : q < (5 + 7 * w.r) * D ? 0 : q < (7 + 12 * w.r) * D ? 1 : 2)?.push(w.mx);
      if (g.pane) this.batch(w.m, 'pane').push(w.mx);
    }
  }

  grass(cx, cz, D) {
    const R = this.lush ? 74 : Math.min(62, 46 * D), S = D < .9 ? 2.1 : 1.3, i0 = Math.floor((cx - R) / S), i1 = Math.floor((cx + R) / S), j0 = Math.floor((cz - R) / S), j1 = Math.floor((cz + R) / S);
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
          if (hash2(i, j + 77) < (f ? 1 : mx[0] * (S > 2 ? .35 + .9 * noise2(x / 9, z / 9) : .16 + 1.3 * smooth(.26, .64, noise2(x / 7, z / 7)))) && this.openGround(x, z)) { const s = f ? .95 + .4 * hash2(j, i) : S > 2 ? .45 + .7 * hash2(j, i) : .30 + .55 * hash2(j, i) ** 2 + .35 * noise2(x / 7, z / 7), a = hash2(i + 5, j) * 6.28, c = Math.cos(a) * s, t = Math.sin(a) * s; g = { f, m: [c, 0, -t, 0, 0, s, 0, 0, t, 0, c, 0, x, M.landY(x, z) - .05, z, 1], x, z }; }
        }
        this.gc.set(k, g);
      }
      if (!g) continue;
      const q = Math.hypot(g.x - cx, g.z - cz);
      if (q < R) this.batch(g.f ? 'grass1' : 'grass0', q < (this.lush ? 16 : 0) ? 'h' : q < R * .4 ? 0 : 1).push(q > R * .78 ? low(g.m, 1 - .9 * (q / R - .78) / .22) : g.m);      // grows out of the ground instead of popping up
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
      if (g && Math.hypot(g.x - cx, g.z - cz) < R) b.push(g.m, g.c);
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

  /** Trees, poles and furniture whose foot is within r. */
  *postsNear(x, z, r) {
    const a = cellOf(x - r, z - r), b = cellOf(x + r, z + r);
    for (let j = a / CN | 0; j <= (b / CN | 0); j++) for (let i = a % CN; i <= b % CN; i++) for (const o of this.posts[j * CN + i]) if (!o.gone) { const q = A.models[o.m].radius * (o.s ?? 1) + r; if ((o.x - x) ** 2 + (o.z - z) ** 2 < q * q) yield o; }
  }

  finish() { for (const k in this.batches) this.batches[k]?.end(); }
}
