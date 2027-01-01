// The game is written in Thai. This goes through every source file while it is built and wraps each Thai text in a call to src/lang.js,
// which gives back the English text from src/en.js when the player has chosen English. A text without a translation is reported.
import { parseAst } from 'vite';
import { bits, TH } from './src/bits.js';
import EN from './src/en.js';

/** All Thai texts of a file: [from, to, template?, [keys]] */
export function texts(code) {
  const L = [], walk = (n, p) => {
    if (!n || typeof n !== 'object') return;
    if (Array.isArray(n)) { for (const q of n) walk(q, p); return; }
    if (n.type === 'Literal' && typeof n.value === 'string' && TH.test(n.value) && !(p?.type === 'Property' && p.key === n && !p.computed)) L.push([n.start, n.end, false, bits([n.value]).keys]);
    if (n.type === 'TemplateLiteral' && p?.type !== 'TaggedTemplateExpression' && n.quasis.some((q) => TH.test(q.value.cooked))) L.push([n.start, n.end, true, bits(n.quasis.map((q) => q.value.cooked)).keys]);
    for (const k in n) if (k !== 'type' && k !== 'start' && k !== 'end') walk(n[k], n.type ? n : p);
  };
  walk(parseAst(code).body);
  return L;
}

export default function lang() {
  const missing = new Set();
  return {
    name: 'two-languages', enforce: 'pre',
    transform(code, id) {
      id = id.split('?')[0].replaceAll('\\', '/');
      if (!/\/src\/[^/]+\.js$/.test(id) || /\/(en|lang|bits)\.js$/.test(id) || !TH.test(code)) return null;
      const L = texts(code); if (!L.length) return null;
      const put = []; for (const [a, b, t, keys] of L) { put.push([a, t ? '__L' : '__S('], [b, t ? '' : ')']); for (const k of keys) if (!(k in EN)) missing.add(k); }
      let out = '', at = 0; for (const [i, s] of put.sort((x, y) => x[0] - y[0])) { out += code.slice(at, i) + s; at = i; }
      return { code: `import { __S, __L } from './lang.js'; ${out}${code.slice(at)}`, map: null };
    },
    buildEnd() { if (missing.size) this.warn(`no English text for ${missing.size}:\n` + [...missing].map((k) => JSON.stringify(k)).join('\n')); },
  };
}
