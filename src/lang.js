// Thai or English. The build (lang.plugin.js) sends every Thai text of the source through here.
import EN from './en.js';
import { bits, TH } from './bits.js';

const KEY = 'krungkao-lang', get = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
/** What the player picked; otherwise Thai for browsers in Thai or in Thailand, English for everybody else. */
export const LANG = get() ?? (navigator.languages?.some((l) => /^th/i.test(l)) || Intl.DateTimeFormat().resolvedOptions().timeZone === 'Asia/Bangkok' ? 'th' : 'en');
const on = LANG === 'en', one = new Map(), many = new WeakMap(), of = (k) => EN[k] ?? k;

/** The texts are fixed when the page starts, so a change loads it again. */
export function choose(l) { try { localStorage.setItem(KEY, l); } catch { return; } location.reload(); }

export function __S(s) { if (!on) return s; let t = one.get(s); if (t === undefined) one.set(s, t = bits([s], of).out.join('')); return t; }
export function __L(q, ...v) {
  if (!on) { let s = q[0]; for (let i = 0; i < v.length; i++) s += v[i] + q[i + 1]; return s; }
  let t = many.get(q); if (!t) many.set(q, t = bits(q, of).out);
  let s = ''; for (const e of t) s += typeof e === 'number' ? v[e] : e; return s;
}

document.documentElement.lang = LANG;
if (on) document.title = 'Ayutthaya simulator';
