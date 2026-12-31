// Smoke, dust, sparks, flashes. One draw call.
import * as THREE from 'three';
const N = 900;
export class Fx {
  constructor(scene) {
    this.p = new Float32Array(N * 3); this.c = new Float32Array(N * 4); this.s = new Float32Array(N); this.o = Array.from({ length: N }, () => ({ t: 1, l: 0 })); this.i = 0;
    const g = this.g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(this.p, 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('aC', new THREE.BufferAttribute(this.c, 4).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute('aS', new THREE.BufferAttribute(this.s, 1).setUsage(THREE.DynamicDrawUsage));
    this.u = { px: { value: 700 }, light: { value: 1 } };
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: this.u,
      vertexShader: 'attribute vec4 aC; attribute float aS; varying vec4 vC; varying float vR; uniform float px; void main(){ vC = aC; vR = fract(position.x * 7.7 + float(gl_VertexID) * .37) * 6.28; vec4 v = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * v; gl_PointSize = aC.a <= 0. ? 0. : min(420., aS * px / max(.4, -v.z)); }',
      fragmentShader: `#include <logdepthbuf_pars_fragment>
        varying vec4 vC; varying float vR; uniform float light;
        float h(vec2 p){ p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); }
        float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + 1.), f.x), f.y); }
        void main(){ vec2 q = gl_PointCoord * 2. - 1.; float r = dot(q, q); if (r > 1.) discard; float a = (1. - r) * (.35 + .9 * n(q * 2.6 + vR * 5.)); float hot = step(1.2, vC.r); gl_FragColor = vec4(vC.rgb * mix(light * (.75 + .25 * -q.y), 1., hot), min(1., a * vC.a));
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }` });
    this.m = new THREE.Points(g, m);
    this.m.frustumCulled = false;
    this.m.renderOrder = 5;
    scene.add(this.m);
    this.flash = new THREE.PointLight(0xffb060, 0, 60, 1.6);
    scene.add(this.flash);
  }

  add(x, y, z, vx, vy, vz, size, grow, life, r, g, b, a, grav = 0, drag = 1.2) { const o = this.o[this.i], i = this.i; this.i = (i + 1) % N; Object.assign(o, { t: 0, l: life, vx, vy, vz, size, grow, a, grav, drag }); this.p.set([x, y, z], i * 3); this.c.set([r, g, b, a], i * 4); this.s[i] = size; }

  dust(x, y, z, s, n) { const R = () => Math.random() - .5; for (let i = 0; i < n; i++) this.add(x + R() * s, y + Math.random() * s * .4, z + R() * s, R() * s * 1.3, .4 + Math.random() * .9, R() * s * 1.3, s * .9, s * 1.1, 2.2 + Math.random() * 2, .52, .47, .40, .34, 0, 1.4); }

  sparks(x, y, z, n) { const R = () => Math.random() - .5; for (let i = 0; i < n; i++) this.add(x, y, z, R() * 7, Math.random() * 5, R() * 7, .07, 0, .5, 3, 1.8, .6, 1, 12, .5); }

  boom(x, y, z, k = 1) {
    const R = () => Math.random() - .5;
    for (let i = 0; i < 26; i++) this.add(x + R(), y + R(), z + R(), R() * 13 * k, R() * 9 * k + 3, R() * 13 * k, 1.6 * k, 5 * k, .35 + Math.random() * .4, 4.5, 1.7, .35, .9, 0, 3);
    for (let i = 0; i < 26; i++) this.add(x + R() * 2, y + R(), z + R() * 2, R() * 6 * k, 1.5 + Math.random() * 4 * k, R() * 6 * k, 2.2 * k, 2.4 * k, 2.5 + Math.random() * 2.5, .10, .095, .09, .6, -.4, 1.2);
    this.dust(x, y, z, 5 * k, 14);
    this.sparks(x, y, z, 24);
    this.flash.position.set(x, y + 1.5, z);
    this.flash.intensity = 900 * k;
  }

  update(dt, light, px) {
    this.u.light.value = light; this.u.px.value = px;
    this.flash.intensity *= Math.exp(-9 * dt);
    let any = false;
    for (let i = 0; i < N; i++) {
      const o = this.o[i];
      if (o.t >= o.l) { if (this.c[i * 4 + 3]) this.c[i * 4 + 3] = 0; continue; }
      any = true;
      o.t += dt;
      const k = Math.exp(-o.drag * dt);
      o.vx *= k; o.vz *= k; o.vy = o.vy * k - o.grav * dt;
      this.p[i * 3] += o.vx * dt; this.p[i * 3 + 1] += o.vy * dt; this.p[i * 3 + 2] += o.vz * dt;
      this.s[i] += o.grow * dt * Math.max(.15, 1 - o.t / o.l);
      this.c[i * 4 + 3] = o.a * Math.min(1, (o.l - o.t) / (o.l * .6)) * Math.min(1, o.t * 12 + .2);
    }
    this.m.visible = any;
    if (any) for (const k of ['position', 'aC', 'aS']) this.g.attributes[k].needsUpdate = true;
  }
}
