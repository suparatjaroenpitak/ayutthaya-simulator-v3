export const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const damp = (a, b, k, dt) => lerp(a, b, 1 - Math.exp(-k * dt));
export const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
export function rng(seed) {
  let s = seed >>> 0;
  const f = () => { s = (s + 0x6D2B79F5) >>> 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  f.range = (a, b) => a + (b - a) * f();
  f.pick = (a) => a[Math.floor(f() * a.length)];
  return f;
}
export const hash2 = (x, y) => { let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
export function noise2(x, y) {
  const X = Math.floor(x), Y = Math.floor(y), u = x - X, v = y - Y, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v);
  return lerp(lerp(hash2(X, Y), hash2(X + 1, Y), a), lerp(hash2(X, Y + 1), hash2(X + 1, Y + 1), a), b);
}
export const lin = (hex) => [16, 8, 0].map((s) => { const c = ((hex >> s) & 255) / 255; return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4; });
/** y-rotation + translation matrix as 16 numbers. */
export function mat(x, y, z, yaw = 0, s = 1, sy = s) {
  const c = Math.cos(yaw) * s, t = Math.sin(yaw) * s;
  return [c, 0, -t, 0, 0, sy, 0, 0, t, 0, c, 0, x, y, z, 1];
}
/** What each level switches on: screen-space ray tracing and temporal upscaling can be changed one by one. */
export const NAMES = { low: 'ต่ำ', mid: 'กลาง', mob: 'อัลตรามือถือ', high: 'สูง', ultra: 'อัลตราเต็ม' };
export const LEVEL = { low: { rt: 'off', up: 'off' }, mid: { rt: 'off', up: 'off' }, mob: { rt: 'off', up: 'off' }, high: { rt: 'on', up: 'quality' }, ultra: { rt: 'max', up: 'quality' } };
