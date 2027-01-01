// Brings the Unreal project up to the game: node tools/unreal.mjs (npm run unreal builds first).
// output/unreal/Web is the built game itself, Setup/ holds what the editor makes its meshes and textures from. --check only tells whether both are the same.
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..'), at = (...p) => join(root, ...p), check = process.argv.includes('--check');
const dist = at('dist'), web = at('output/unreal/Web'), setup = at('output/unreal/Setup');
const files = (d) => (existsSync(d) ? readdirSync(d, { recursive: true, withFileTypes: true }).filter((f) => f.isFile()).map((f) => relative(d, join(f.parentPath, f.name)).split(sep).join('/')).sort() : []);
const same = (a, b) => existsSync(b) && statSync(a).size === statSync(b).size && readFileSync(a).equals(readFileSync(b));
const bad = [], put = (p, text) => { if (existsSync(p) && readFileSync(p, 'utf8') === text) return; if (check) bad.push(relative(root, p)); else { mkdirSync(dirname(p), { recursive: true }); writeFileSync(p, text); } };

if (!existsSync(join(dist, 'index.html'))) { console.error('npm run build first'); process.exit(1); }
const want = new Set(files(dist));
let n = 0;
for (const f of files(web)) if (!want.has(f)) { if (check) bad.push('Web/' + f); else rmSync(join(web, f)); }
for (const f of want) if (!same(join(dist, f), join(web, f))) { if (check) bad.push('Web/' + f); else { mkdirSync(dirname(join(web, f)), { recursive: true }); copyFileSync(join(dist, f), join(web, f)); n++; } }

// which points and triangles of the packs make which mesh
const json = (p) => JSON.parse(readFileSync(at('public/assets', p), 'utf8')), L = ['# name kind pack points corners, then first point, points, first corner, corners for every part'];
for (const p of ['buildings', 'houses', 'props', 'things', 'trees', 'vehicles', 'farm', 'arms', 'people']) {
  const b = json(p + '.json'), u = json(`u_${p}.json`), add = (name, kind, pack, info, ...r) => { if (r.some((q) => q[3])) L.push([name, kind, pack, info.vertices, info.indices, ...r.filter((q) => q[3]).flat()].join(' ')); };
  for (const k in b.models) {
    const m = b.models[k], d = u.models[k], kind = p === 'people' ? 'person' : m.kind === 'glass' ? 'glass' : 'solid';
    if (d) add(k, kind, 'u_' + p, u, d.lod[0]); else add(k, kind, p, b, m.lod[0], ...(m.in ? [m.in] : []));
    if (m.pane) add(k + '__pane', 'glass', p, b, m.pane);
    if (p !== 'people') continue;
    m.lod.forEach((r, i) => add(`${k}~${i + 1}`, kind, p, b, r));                                // lighter people further away: Nanite does not bend
    if (d.hold[0]?.[3]) add(k + '__hold', kind, 'u_' + p, u, d.hold[0]);
    m.hold.forEach((r, i) => add(`${k}__hold~${i + 1}`, kind, p, b, r));
  }
}
put(join(setup, 'models.txt'), L.join('\n') + '\n');
const people = json('people.json'), layers = json('layers.json');
put(join(setup, 'layers.txt'), layers.map((l) => `${l.name} ${l.tile} ${l.metal}`).join('\n') + '\n');
put(join(setup, 'people.txt'), Object.keys(people.models).join('\n') + '\n');

// the meshes in the editor are made again when this changes
const code = (L) => { const h = createHash('sha256'); for (const f of L) h.update(f.split('/').pop()).update(readFileSync(f)); return h.digest('hex').slice(0, 16); };
const A = at('public/assets'), tex = files(join(A, 'texu')).filter((f) => f.endsWith('.webp')).map((f) => join(A, 'texu', f)), pics = code([...tex, join(A, 'layers.json'), at('tools/unreal_pictures.py')]), now = join(setup, 'Textures/version.txt');
if (!existsSync(now) || readFileSync(now, 'utf8').trim() !== pics) { if (check) bad.push('Setup/Textures'); else { execFileSync('python3', [at('tools/unreal_pictures.py')], { stdio: 'inherit' }); writeFileSync(now, pics + '\n'); } }
const sets = {}; for (const l of L.slice(1)) sets[l.split(' ')[2]] = true;
put(join(setup, 'version.txt'), `textures ${pics}\n` + Object.keys(sets).sort().map((p) => `${p} ${code([join(A, p + '.pack'), join(A, p + '.json')])}`).join('\n') + '\n');

if (bad.length) { console.error(`output/unreal is behind the game (npm run unreal):\n  ${bad.slice(0, 20).join('\n  ')}${bad.length > 20 ? `\n  … ${bad.length} files` : ''}`); process.exit(1); }
console.log(check ? 'output/unreal is the same as the game' : `output/unreal: ${want.size} files, ${n} new, ${L.length - 1} meshes`);
