import { createHash } from 'node:crypto';
import lang from './lang.plugin.js';
import { readdirSync, readFileSync } from 'node:fs';

// Every asset is asked for with a code made from its content. A model is a .json and a .pack that must fit together:
// without the code a browser may take one from its cache and the other from the new version, and the game does not start.
const dir = new URL('./public/assets/', import.meta.url), version = {};
for (const f of readdirSync(dir, { recursive: true, withFileTypes: true })) if (f.isFile()) { const p = `${f.parentPath}/${f.name}`.replaceAll('\\', '/').replace(/\/+/g, '/'), k = p.slice(p.lastIndexOf('/public/assets/') + 15); version[k] = createHash('sha256').update(readFileSync(p)).digest('hex').slice(0, 8); }

export default { base: './', plugins: [lang()], build: { target: 'es2022', chunkSizeWarningLimit: 4000 }, define: { __ASSETS__: JSON.stringify(version) } };
