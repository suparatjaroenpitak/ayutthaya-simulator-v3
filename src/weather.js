// Rain: some days get a shower or two. It wets the ground (shader) and waters the fields.
import * as THREE from 'three';
import { U } from './assets.js';
import { damp, hash2, smooth } from './util.js';

export const shower = (day, h) => { if (day < 2) return 0; let r = 0; for (let i = 0; i < 2; i++) if (hash2(day * 3 + i, 71) < .3) { const a = 9 + hash2(day, 13 + i) * 11, l = 1.2 + 2 * hash2(day, 29 + i); r = Math.max(r, smooth(a, a + .3, h) * smooth(a + l, a + l - .4, h)); } return r; };

export class Weather {
  constructor(g) {
    this.g = g; this.rain = 0;
    const N = 2600, P = new Float32Array(N * 6), E = new Float32Array(N * 2), B = 34;
    for (let i = 0; i < N; i++) { const p = [Math.random() * B, Math.random() * B, Math.random() * B]; P.set(p, i * 6); P.set(p, i * 6 + 3); E[i * 2 + 1] = 1; }
    const q = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(P, 3)).setAttribute('aE', new THREE.BufferAttribute(E, 1));
    this.u = { uT: U.uTime, uC: { value: new THREE.Vector3() }, uA: { value: 0 }, uL: { value: 1 } };
    this.m = new THREE.LineSegments(q, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: this.u,
      vertexShader: `attribute float aE; uniform float uT; uniform vec3 uC; varying float vA; void main(){ vec3 v = vec3(1.2, -17., .5), p = mod(position + v * uT - uC, ${B}.) - ${B / 2}. + uC; float d = length(p - uC); vA = smoothstep(17., 6., d) * smoothstep(.6, 2., d) * (1. - .8 * aE); p -= v * .035 * aE; gl_Position = projectionMatrix * viewMatrix * vec4(p, 1.); }`,
      fragmentShader: `#include <logdepthbuf_pars_fragment>
        varying float vA; uniform float uA, uL; void main(){ gl_FragColor = vec4(vec3(.75, .8, .88) * uL, vA * uA * .42);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }` }));
    this.m.frustumCulled = false; this.m.renderOrder = 6;
    g.scene.add(this.m);
  }

  update(dt) {
    const w = shower(this.g.day, this.g.hour);
    if (w > .5 && !this.said) { this.said = true; this.g.ui.toast('ฝนตกแล้ว แปลงนาได้น้ำโดยไม่ต้องรด'); }
    if (w < .1) this.said = false;
    this.rain = damp(this.rain, this.force ?? w, .6, dt);
    if (this.rain < .003) this.rain = 0;
    this.wet = Math.min(1, Math.max(this.rain, (this.wet ?? 0) - dt * .012));
  }

  draw(cam) { this.m.visible = this.rain > .01 && !this.g.hall; this.u.uC.value.copy(cam.position); this.u.uA.value = this.rain; this.u.uL.value = 1 - .7 * U.uNight.value; U.uWet.value = this.wet ?? 0; this.g.world.rain = this.rain; }
}
