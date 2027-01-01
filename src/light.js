// Light that reaches farther than one shadow map and one lamp, and the tone curve of the picture.
//  - FarShadow: a second, coarse shadow map round the player (the cached clipmap of the skill threejs-shadow-systems). It is drawn anew only
//    when the player has gone some way or the sun has moved, a few models per picture, and shown when it is complete.
//  - LampMap: all street lamps and shop fronts round the player as one small picture seen from above. One texture read lights everything.
//  - the tone curve: contrast before the curve, AgX + ACES, more colour only as far as it fits (skill threejs-exposure-color-grading).
import * as THREE from 'three';
import * as M from './map.js';
import { A, cityMaterial, light } from './assets.js';
import { hash2 } from './util.js';

const v = (x) => ({ value: x });
export const LU = { uFarS: v(null), uFarM: v(new THREE.Matrix4()), uFarD: v(new THREE.Vector3(0, 1, 0)), uFarOn: v(0), uLamp: v(null), uLampO: v(new THREE.Vector2()), uLampK: v(0) };

const LR = 128, LN = 128;                                      // metres to each side, pixels
const PARS = (p) => /* glsl */`
uniform highp sampler2DShadow uFarS; uniform mat4 uFarM; uniform vec3 uFarD; uniform float uFarOn, uLampK; uniform sampler2D uLamp; uniform vec2 uLampO;
float farShadow(){ vec3 q = (uFarM * vec4(${p} + uFarD, 1.)).xyz; vec2 e = abs(q.xy - .5); float r = max(e.x, e.y); return r > .499 || q.z > 1. ? 1. : mix(textureLod(uFarS, q, 0.), 1., smoothstep(.43, .495, r)); }
vec3 lampLight(float up){ if (uLampK <= 0.) return vec3(0.); vec2 q = (${p}.xz - uLampO) / ${LR * 2}. + .5; vec2 e = abs(q - .5); float r = max(e.x, e.y); if (r > .5) return vec3(0.);
  vec3 c = textureLod(uLamp, q, 0.).rgb; return c * c * uLampK * (.38 + .62 * max(up, 0.)) * (1. - smoothstep(3.4, 8.5, ${p}.y - ${M.LAND.toFixed(2)})) * smoothstep(.5, .42, r); }
#include <shadowmap_pars_fragment>`;

/** Adds the far shadow and the lamp light to a shader of a standard material. p: name of its varying with the place in the world. Call before lighten(). */
export function farLight(s, p) {
  Object.assign(s.uniforms, LU);
  s.fragmentShader = s.fragmentShader.replace('#include <shadowmap_pars_fragment>', '#define FAR_SHADOW\n' + PARS(p)).replace('vec3 totalDiffuse = reflectedLight', /* glsl */`
    reflectedLight.indirectDiffuse += material.diffuseContribution * lampLight(inverseTransformDirection(normal, viewMatrix).y);
    vec3 totalDiffuse = reflectedLight`);
}
{ const k = 'return mix( 1.0, shadow, shadowIntensity );', t = THREE.ShaderChunk.shadowmap_pars_fragment;
  if (!t.includes(k)) console.warn('three.js has changed: no far shadows');
  THREE.ShaderChunk.shadowmap_pars_fragment = t.replace(k, `
#ifdef FAR_SHADOW
			{ vec2 fe = abs( shadowCoord.xy - .5 ); float fk = smoothstep( .44, .497, max( fe.x, fe.y ) ); if ( fk > 0. && uFarOn > 0. ) shadow = mix( shadow, farShadow(), fk ); }
#endif
			${k}`); }

// ---------------------------------------------------------------- tone curve
THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace('vec3 CustomToneMapping( vec3 color ) { return color; }', /* glsl */`
vec3 CustomToneMapping( vec3 color ) {
  float l = max( 1e-5, dot( color, vec3( .2126, .7152, .0722 ) ) * toneMappingExposure );
  color *= clamp( pow( l / .20, .26 ), .38, 1.6 );                                        // contrast belongs in front of the curve: nothing is crushed
  vec3 c = mix( ACESFilmicToneMapping( color ), AgXToneMapping( color * 1.2 ), .30 );        // AgX keeps the hue of bright things, ACES the punch
  float g = dot( c, vec3( .2126, .7152, .0722 ) ); vec3 d = c - g, u = ( 1. - g ) / max( d, vec3( 1e-5 ) ), w = g / max( - d, vec3( 1e-5 ) );
  float m = min( min( min( u.x, u.y ), u.z ), min( min( w.x, w.y ), w.z ) );
  return clamp( g + d * min( 1.16, max( 1., m ) ), 0., 1. );
}`);

// ---------------------------------------------------------------- the far shadow map
const FARKIND = new Set(['building', 'temple', 'ruin', 'tree']);

export class FarShadow {
  constructor(world) { this.w = world; this.R = 0; this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = false; this.cam = new THREE.OrthographicCamera(); this.pool = {}; this.at = null; this.draws = 0;
    this.mat = [false, true].map((solid) => cityMaterial({ depth: true, solid })); }      // its own: a material used in two scenes gets new shaders whenever the lights change

  size(R, N) {
    if (this.R === R && this.N === N) return;
    this.R = R; this.N = N; this.dispose();
    if (!R) return;
    this.t = [0, 1].map(() => { const t = new THREE.WebGLRenderTarget(N, N, { depthBuffer: true, generateMipmaps: false }); t.depthTexture = new THREE.DepthTexture(N, N, THREE.UnsignedIntType); t.depthTexture.minFilter = t.depthTexture.magFilter = THREE.LinearFilter; t.depthTexture.compareFunction = THREE.LessEqualCompare; return t; });
    LU.uFarS.value = this.t[0].depthTexture;
  }

  dispose() { for (const t of this.t ?? []) { t.depthTexture.dispose(); t.dispose(); } for (const k in this.pool) this.pool[k].dispose(); this.t = null; this.pool = {}; this.at = this.job = null; LU.uFarOn.value = 0; }

  /** p: middle, d: direction to the light */
  update(R, p, d) {
    if (!this.R) return;
    const far = this.at ? Math.hypot(p.x - this.at.x, p.z - this.at.z) : 1e9, now = far > this.R * .5;
    if (now) this.job = null;
    if (!this.job && (now || far > this.R * .13 || d.dot(this.at.d) < .99985 || (this.miss && performance.now() > this.miss))) this.plan(p, d);
    if (this.job) this.draw(R, now ? 1e9 : this.w.lean ? 5 : 12);
  }

  plan(p, d) {
    const w = this.w, R = this.R, L = new Map(), e = Math.hypot(d.x, d.z) / Math.max(.16, d.y) * 40;
    this.miss = 0;
    for (const c of w.cells) {
      if (Math.abs(c.x - p.x) > R + 63 + e || Math.abs(c.z - p.z) > R + 63 + e) continue;
      for (const [m, g] of c.t) { const q = A.models[m]; if (!FARKIND.has(q.kind) || q.size[2] < 4.5 || !g.list.length) continue; if (q.wait) { this.miss = performance.now() + 4000; continue; } if (!L.has(m)) L.set(m, []); L.get(m).push(g.list); }
    }
    const K = this.cam, at = { x: p.x, z: p.z, d: d.clone() };
    K.left = K.bottom = -R; K.right = K.top = R; K.near = 1; K.far = 1500; K.updateProjectionMatrix();
    K.up.set(0, 1, 0); K.position.set(p.x, M.LAND, p.z).addScaledVector(d, 750); K.lookAt(p.x, M.LAND, p.z); K.updateMatrixWorld();
    this.job = { at, L: [...L], i: 0, m: new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(K.projectionMatrix).multiply(K.matrixWorldInverse) };
  }

  draw(R, n) {
    const J = this.job, t = this.t[1], old = R.getRenderTarget(), auto = R.autoClear, S = this.scene, w = this.w;
    R.setRenderTarget(t); R.autoClear = false;
    if (!J.i) R.clear();
    S.clear();
    for (; n > 0 && J.i < J.L.length; n--, J.i++) {
      const [m, lists] = J.L[J.i], md = A.models[m], g = (w.lean && (light(md, 3) || light(md, 2))) || md.geo[3] || md.geo[2] || md.geo[1] || md.geo[0], k = lists.reduce((s, l) => s + l.length, 0);
      if (!g) continue;
      let q = this.pool[m];
      if (!q || q.geometry !== g || q.instanceMatrix.count < k) { q?.dispose(); q = this.pool[m] = new THREE.InstancedMesh(g, this.mat[+!!g.userData.solid], Math.ceil(k * 1.4)); q.frustumCulled = false; }
      let o = 0; for (const l of lists) for (const it of l) q.instanceMatrix.array.set(it.mx, o++ * 16);
      q.count = k; q.instanceMatrix.needsUpdate = true; S.add(q);
    }
    if (S.children.length) R.render(S, this.cam);
    R.setRenderTarget(old); R.autoClear = auto;
    if (J.i < J.L.length) return;
    this.t.reverse(); this.at = J.at; this.job = null; this.draws++;
    LU.uFarS.value = this.t[0].depthTexture; LU.uFarM.value.copy(J.m); LU.uFarD.value.copy(J.at.d).multiplyScalar(Math.max(.9, this.R / this.N * 2.4)); LU.uFarOn.value = 1;
  }
}

// ---------------------------------------------------------------- lamps
const FRONT = { shop3: 1, shop4: 1, shopwood: .9, store: 1.1, market: 1, gas: 1.5, station: 1.2, gunshop: .8, policestation: .9, office: .8 }, TONE = [[1, .86, .66], [1, .62, .72], [.78, .92, 1], [1, .78, .48]];

export class LampMap {
  constructor(world) {
    this.w = world; this.d = new Uint8Array(LN * LN * 4); this.f = new Float32Array(LN * LN * 3);
    const t = this.t = LU.uLamp.value = new THREE.DataTexture(this.d, LN, LN); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true;
  }

  update(p, night, k = 4.5) {
    LU.uLampK.value = night > .25 ? k * Math.min(1, (night - .25) * 2) : 0;
    if (!LU.uLampK.value || (this.at && Math.hypot(p.x - this.at[0], p.z - this.at[1]) < 22)) return;
    const S = LR * 2 / LN, x0 = Math.round(p.x / S) * S, z0 = Math.round(p.z / S) * S, F = this.f.fill(0), D = this.d;
    const dot = (x, z, h, c, k) => { const R = h * 4, i0 = Math.max(0, Math.floor((x - R - x0 + LR) / S)), i1 = Math.min(LN - 1, (x + R - x0 + LR) / S), j0 = Math.max(0, Math.floor((z - R - z0 + LR) / S)), j1 = Math.min(LN - 1, (z + R - z0 + LR) / S);
      for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) { const a = (i + .5) * S - LR + x0 - x, b = (j + .5) * S - LR + z0 - z, r = a * a + b * b, e = 1 - r / (R * R); if (e <= 0) continue; const q = k * e * (h * h / (h * h + r)) ** 1.5, o = (j * LN + i) * 3; F[o] += q * c[0]; F[o + 1] += q * c[1]; F[o + 2] += q * c[2]; } };
    for (const o of this.w.postsNear(x0, z0, LR * 1.3)) if (o.m === 'lamp') dot(o.x + Math.sin(o.yaw) * 1.5, o.z + Math.cos(o.yaw) * 1.5, 6, [1, .74, .44], .85);
    for (const c of this.w.cells) if (Math.abs(c.x - x0) < LR + 63 && Math.abs(c.z - z0) < LR + 63) for (const [m, g] of c.t) { const w = FRONT[m]; if (w) { const e = A.models[m].max[2] + 1; for (const o of g.list) dot(o.x + Math.sin(o.yaw) * e, o.z + Math.cos(o.yaw) * e, 3.4, TONE[Math.floor(hash2(o.x, o.z) * 4)], w * .8); } }
    for (let i = 0; i < LN * LN; i++) for (let c = 0; c < 3; c++) D[i * 4 + c] = Math.min(255, Math.sqrt(F[i * 3 + c] / 1.6) * 255);
    this.t.needsUpdate = true; this.at = [x0, z0]; LU.uLampO.value.set(x0, z0);
  }
}
