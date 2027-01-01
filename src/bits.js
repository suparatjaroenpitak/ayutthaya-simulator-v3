// Cuts a text with tags and {values} into the pieces that are translated one by one. Used while building (lang.plugin.js) and in the game (lang.js).
export const TH = /[\u0e00-\u0e7f]/;

/** q = the fixed parts of a template, the values stand between them. make(key) gives the other text; without it only the keys are collected.
    The result is a list of strings and of numbers (which value stands there). */
export function bits(q, make = (k) => k) {
  const keys = [], out = [], put = (s, map) => { for (const e of s.split(/(\{\d+\})/)) if (/^\{\d+\}$/.test(e)) { const n = +e.slice(1, -1); out.push(map ? map[n] : n); } else if (e) typeof out.at(-1) === 'string' ? out[out.length - 1] += e : out.push(e); };
  const text = (s) => {
    if (!TH.test(s)) { put(s); return; }
    const [, a, t, b] = /^(\s*)([^]*?)(\s*)$/.exec(s), map = [], k = t.replace(/\{(\d+)\}/g, (_, n) => `{${map.push(+n) - 1}}`);      // values are numbered anew in every piece
    keys.push(k); put(a); put(make(k), map); put(b);
  };
  for (const s of q.map((e, i) => (i ? `{${i - 1}}` : '') + e).join('').split(/(<[^>]*>)/)) {
    if (!/^<[^]*>$/.test(s) || !TH.test(s)) text(s);
    else for (const e of s.split(/("[^"]*")/)) if (TH.test(e)) { put('"'); text(e.slice(1, -1)); put('"'); } else put(e);
  }
  return { keys, out };
}
