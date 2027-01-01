// Development page: fixed camera, no game. look.html?x=&y=&z=&tx=&ty=&tz=&h=
import * as THREE from 'three';
import { A, U, loadAll } from './assets.js';
const q = Object.fromEntries(new URLSearchParams(location.search)), f = (k, d) => (k in q ? +q[k] : d);
const t0 = performance.now(), R = new THREE.WebGLRenderer({ canvas: document.querySelector('canvas'), antialias: true });
R.toneMapping = THREE.ACESFilmicToneMapping; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.setSize(innerWidth, innerHeight, false);
await loadAll();
const t1 = performance.now(), { World } = await import('./world.js'), M = await import('./map.js');
const t2 = performance.now(), s = new THREE.Scene(), w = new World(s, R), c = new THREE.PerspectiveCamera(f('fov', 60), innerWidth / innerHeight, .25, 5000);
window.look = (o) => { Object.assign(q, o); c.position.set(f('x', 0), f('y', 60), f('z', 200)); c.lookAt(f('tx', 0), f('ty', 5), f('tz', 0)); c.updateMatrixWorld(); U.uTime.value = 3; w.setShadow(f('sh', 90)); w.time(f('h', 9.5), new THREE.Vector3(f('tx', 0), 2, f('tz', 0))); w.begin(c); window.extra?.(w); w.finish(); R.render(s, c); return { calls: R.info.render.calls, tris: R.info.render.triangles, seen: w.seen }; };
Object.assign(window, { A, M, w, THREE, renderer: R, camera: c, ready: { load: t1 - t0, map: t2 - t1, world: performance.now() - t2, items: M.items.length, edges: M.edges.length, buildings: M.items.filter((o) => M.isBuilding(o.m)).length } });
