// Wounds, kept mild on purpose: a few drops, small stains that fade soon, no pools. Can be switched off in the menu.
import * as THREE from 'three';
import { A } from './assets.js';
import * as M from './map.js';
import { clamp } from './util.js';

const N = 48, MOST = .4, R = () => Math.random() - .5, ONE = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0];

export class Blood {
  constructor(g) {
    this.g = g; this.i = 0; this.s = Array.from({ length: N }, () => ({ t: 1, l: 0 }));
    const q = this.q = new THREE.InstancedBufferGeometry();
    q.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, 0, -1, -1, 0, 1, 1, 0, 1, 1, 0, -1]), 3)); q.setIndex([0, 1, 2, 0, 2, 3]);
    this.P = new Float32Array(N * 4); this.K = new Float32Array(N * 3);
    q.setAttribute('aP', new THREE.InstancedBufferAttribute(this.P, 4).setUsage(THREE.DynamicDrawUsage));
    q.setAttribute('aK', new THREE.InstancedBufferAttribute(this.K, 3).setUsage(THREE.DynamicDrawUsage));
    q.instanceCount = N;
    this.m = new THREE.Mesh(q, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, uniforms: { light: g.fx.u.light },
      vertexShader: 'attribute vec4 aP; attribute vec3 aK; varying vec2 vQ; varying vec3 vK; void main(){ vQ = position.xz; vK = aK; gl_Position = projectionMatrix * viewMatrix * vec4(aP.xyz + position * aP.w, 1.); }',
      fragmentShader: `#include <logdepthbuf_pars_fragment>
        varying vec2 vQ; varying vec3 vK; uniform float light;
        float h(vec2 p){ p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
        float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + 1.), f.x), f.y); }
        void main(){ float r = length(vQ), e = .3 + .5 * n(vQ / max(r, .01) * 1.7 + vK.y * 31.), a = smoothstep(e + .03, e - .03, r);
          a = max(a, smoothstep(.76, .8, n(vQ * 7. + vK.y * 57.)) * step(r, .97)); a *= vK.x; if (a < .02) discard;
          gl_FragColor = vec4(mix(vec3(.17, .004, .004), vec3(.075, .012, .008), vK.z) * light, a * .93);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }` }));
    this.m.frustumCulled = false; this.m.renderOrder = 2; this.m.visible = false;
    g.scene.add(this.m);
  }

  get on() { return this.g.set.blood; }

  /** One stain on the ground that grows from size a to b within some seconds. */
  drop(x, y, z, a, b = a, grow = 1, life = 18) { const o = this.s[this.i]; this.i = (this.i + 1) % N; Object.assign(o, { x, y: y + .025, z, a, b, grow, l: life, t: 0, seed: Math.random() }); return o; }

  /** Somebody is hurt. k 0..1 how badly, d the direction of the blow, at where it landed. */
  hit(q, k, d = { x: 0, z: 0 }, at = null) {
    if (!this.on) return;
    k = clamp(k, .12, 1);
    q.wound = Math.min(MOST, (q.wound ?? 0) + k * .25); q.bleedT = Math.max(q.bleedT ?? 0, 2 + k * 3);
    if (q.car || this.wet(q)) return;
    const x = at?.x ?? q.x, y = at?.y ?? q.y + 1.15, z = at?.z ?? q.z, f = this.g.fx;
    for (let i = 0, n = 2 + k * 2; i < n; i++) f.add(x, y, z, d.x * 2.4 * Math.random() + R() * 1.6, .5 + Math.random() * 1.6, d.z * 2.4 * Math.random() + R() * 1.6, .025 + Math.random() * .025, 0, .4, .22, .005, .004, 1, 9.8, .4);
    f.add(x, y, z, d.x * .8, .1, d.z * .8, .07, .3, .16, .3, .012, .01, .28);
    if (this.g.time > (q.stainT ?? 0)) { q.stainT = this.g.time + .8; const e = .2 + Math.random() * .5; this.drop(q.x + d.x * e + R() * .3, q.y, q.z + d.z * e + R() * .3, .035 + Math.random() * .035); }      // eight pellets leave one stain
  }

  wet(q) { return q.y < .1 && M.sample(M.water, q.x, q.z) < 0; }

  bleed(q, dt) {
    if (!(q.wound > 0)) return;
    const lies = q.clip === 'Fall' || q.clip === 'Lie';
    if (!lies) q.pool = null;
    if (!(q.bleedT > 0)) { if (!lies) q.wound = Math.max(0, q.wound - dt * .008); return; }
    q.bleedT -= dt;
    if (q.car || !this.on || this.wet(q)) return;
    if (q.clip === 'Lie' && !q.pool) { const m = q.held('spine_05', [...ONE, ...A.joints.spine_05, 1]); q.pool = this.drop(m[12], q.y, m[14], .04, .1 + .1 * q.wound, 5, 20); }
    if (!lies && Math.hypot(q.x - (q.dripX ?? 1e9), q.z - (q.dripZ ?? 0)) > 3 && q.wound > .2) { q.dripX = q.x; q.dripZ = q.z; this.drop(q.x + R() * .3, q.y, q.z + R() * .3, .025 + .025 * Math.random()); }
  }

  update(dt) {
    const g = this.g, p = g.player;
    p.wound = Math.min(p.wound ?? 0, (100 - p.hp) / 45, MOST);                          // heals together with the health bar
    if (p.hp < 35 && p.wound > .2) p.bleedT = Math.max(p.bleedT ?? 0, .1);
    for (const q of [p, ...g.crowd.peds, ...g.police.men, ...g.gang.thugs, ...g.online.folk]) this.bleed(q, dt);
    let any = false;
    for (let i = 0; i < N; i++) {
      const o = this.s[i];
      if (o.t >= o.l) { this.K[i * 3] = 0; continue; }
      o.t += dt; any = true;
      this.P.set([o.x, o.y, o.z, o.a + (o.b - o.a) * (1 - (1 - Math.min(1, o.t / o.grow)) ** 2)], i * 4);
      this.K.set([Math.min(1, (o.l - o.t) / 6), o.seed, Math.min(1, o.t / 40)], i * 3);
    }
    this.m.visible = any && this.on;
    if (any) this.q.attributes.aP.needsUpdate = this.q.attributes.aK.needsUpdate = true;
  }
}
