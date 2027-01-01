import { tessellate } from './tess.js';
let set = null;
onmessage = ({ data: d }) => {
  if (d.relief) { set = d; return; }
  try { const r = tessellate(d, set.relief, set.heights, set.leaf, d.budget); postMessage({ id: d.id, ...r }, [r.pos.buffer, r.small.buffer, r.idx.buffer, ...(r.skin ? [r.skin.buffer] : [])]); } catch (e) { postMessage({ id: d.id, error: String(e) }); }
};
