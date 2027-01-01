"""Measures the colours of the models against the reference pictures. For every model: the picture, a picture of the game from the same camera
(fit.json + PNG), and which material every pixel shows (from packs that were built with IM3D_IDS=1). Writes tools/data/scan.json, which pack.py
applies. python tools/scan_colour.py FITFOLDER SHOTFOLDER set,set [names]   (run twice: the light of the game is not linear)"""
import json
import sys
from pathlib import Path
import cv2
import numpy as np
import paths

FIT, SHOTS, SETS = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3].split(",")
ONLY = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None
sys.argv[1:] = [str(paths.OUT)]
sys.path.insert(0, str(FIT))
import fit  # noqa: E402

OUTF = Path(__file__).parent / "data/scan.json"
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)                       # noqa: E731
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)  # noqa: E731
SKIP = {"dragonjar", "waterfilter", "bougain_pot", "leafpacket", "campstove"}         # ornament or leaves that do not lie on those of the picture: coloured by hand
KEEP = ("Glass", "Window", "Sign", "Gold")


def materials(part):
    out = {}
    for k in range(4):
        out |= json.loads((paths.WORK / f"ids_{part}_{k}.json").read_text())
    return out


def look(part, name, e, F, mats):
    """-> [(material, share of the picture, colour in the picture, colour in the game)], linear"""
    import gzip
    if part not in look.packs:
        j = json.loads((paths.WORK / f"{part}_ids.json").read_text())
        b = gzip.decompress((paths.WORK / f"{part}_ids.pack").read_bytes())
        look.packs[part] = (j, np.frombuffer(b, np.float32, j["vertices"] * 8).reshape(-1, 8)[:, :3], np.frombuffer(b, np.uint8, j["vertices"] * 32).reshape(-1, 32)[:, 28:32], np.frombuffer(b, np.uint32, j["indices"], j["vertices"] * 32))
    j, P, L, I = look.packs[part]
    m = j["models"][name]
    T, M = [], []
    for r, glass in [(m["lod"][0], 0)] + ([(m["pane"], 1)] if "pane" in m else []):
        ix = I[r[2]:r[2] + r[3]] + r[0]
        T.append(P[ix].reshape(-1, 3, 3))
        M.append(np.where(glass, 254, L[ix[::3], 3]).astype(int))
    T, M = np.concatenate(T), np.concatenate(M)
    a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) + 1e-12
    R = np.random.default_rng(1)
    i = R.choice(len(T), 900000, p=a / a.sum())
    u = R.random((len(i), 2))
    f = u.sum(1) > 1
    u[f] = 1 - u[f]
    X = T[i, 0] + (T[i, 1] - T[i, 0]) * u[:, :1] + (T[i, 2] - T[i, 0]) * u[:, 1:] - F["c"]
    c, s, q, r = np.cos(F["yaw"]), np.sin(F["yaw"]), np.cos(F["pitch"]), np.sin(F["pitch"])
    depth = F["dist"] - X @ np.array([s * q, r, c * q])
    t = np.tan(np.arcsin(min(.95, F["R"] * 1.02 / F["dist"])))
    px = (fit.view(X, F["yaw"], F["pitch"], F["dist"]) * [1, -1] / t + 1) * 128          # picture of 256
    lo, hi = np.percentile(px, .02, axis=0), np.percentile(px, 99.98, axis=0)
    k = px.astype(int)
    ok = ((k >= 0) & (k < 256)).all(1)
    k, d, mm = k[ok], depth[ok], M[i][ok]
    o = np.lexsort((-d,))
    ids = np.full((256, 256), -1)
    ids[k[o, 1], k[o, 0]] = mm[o]
    g = cv2.imread(str(SHOTS / f"{name}.png"))
    g = cv2.resize(g, (256, 256), interpolation=cv2.INTER_AREA).astype(np.float32)
    p = cv2.imread(str(FIT / f"ref/{name}.png"), -1)
    al = p[..., 3]
    ys, xs = np.nonzero(al)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    sc = np.sqrt((box[2] - box[0]) * (box[3] - box[1]) / np.prod(hi - lo))
    c0, c1 = (lo + hi) / 2, np.array([(box[0] + box[2]) / 2, (box[1] + box[3]) / 2])
    W = np.float32([[1 / sc, 0, c0[0] - c1[0] / sc], [0, 1 / sc, c0[1] - c1[1] / sc]])
    ref = cv2.warpAffine(p[..., :3], W, (256, 256), flags=cv2.INTER_AREA).astype(np.float32)
    ra = cv2.warpAffine(cv2.erode(al, np.ones((3, 3))), W, (256, 256))
    out, whole = [], (ids >= 0).sum()
    for v in np.unique(ids[ids >= 0]):
        if v >= len(mats) or v == 254:
            continue
        a = (ids == v).astype(np.uint8)
        w = cv2.erode(a, np.ones((3, 3))) if a.sum() > 700 else a
        w = (w > 0) & (ra > 200)
        if w.sum() < 60 or a.sum() < .012 * whole:
            continue
        A, B = lin(ref[w][:, ::-1] / 255), lin(g[w][:, ::-1] / 255)
        f = lambda q: np.exp(np.mean(np.log(np.sort(q + .004, 0)[int(len(q) * .25):max(1, int(len(q) * .8))]), 0))  # noqa: E731
        lum = A @ [.3, .6, .1]
        out.append((mats[v], a.sum() / whole, f(A), f(B), float(np.quantile(lum, .8) / (np.quantile(lum, .2) + .01))))
    return out


look.packs = {}
F = json.loads((FIT / "fit.json").read_text())
scan, seen, part_of = json.loads(OUTF.read_text()), {}, {}
for part in SETS:
    ids = materials(part)
    for name, mats in ids.items():
        if name in F and (SHOTS / f"{name}.png").exists() and (not ONLY or name in ONLY):
            part_of[name] = part
            seen[name] = look(part, name, None, F[name], mats)
q = [np.log(a / b) for v in seen.values() for _, w, a, b, _ in v if w > .05]
bias = np.exp(np.median([x @ [.3, .6, .1] for x in q]))
n = 0
err = [float(np.abs(x).mean()) for x in q]
print("pictures brighter than the game by", round(float(bias), 2), "| mean difference", round(float(np.mean(err)), 3))
for name, v in seen.items():
    if name in SKIP:
        continue
    for mat, w, a, b, spread in v:
        base = mat.rstrip("!*^")
        tail = mat[len(base):]
        lay, _, c = (scan.get(name, {}).get(mat, mat).rstrip("!*^")).partition("#")
        if part_of[name] == "vehicles" and lay in ("Steel", "Leather"):       # chrome and seats behind glass: the picture shows the room, not the colour
            continue
        if lay in KEEP or "*" in tail or "!" in tail:
            continue
        old = lin(np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)]) / 255) if c else np.full(3, .5)
        r = a / b / bias ** .5
        hue = lambda t: t / t.sum() - 1 / 3  # noqa: E731
        ha, hb = hue(a), hue(b)
        if np.linalg.norm(ha) > .12 and np.linalg.norm(hb) > .12 and ha @ hb < .35 * np.linalg.norm(ha) * np.linalg.norm(hb):       # another colour altogether: some other part is there in the picture
            continue
        k = .85 * min(1, .45 + w / .08)
        if spread > 9:
            k *= .6
        home = part_of[name] == "houses"                        # a house has plants, people's things and deep shade in front of its walls: smaller steps
        r = np.clip(r, *((.55, 1.4) if home else (.4, 2.4))) ** k
        m = float(r @ [.3, .6, .1])
        new = np.maximum(old * m * np.clip(r / m, *((.86, 1.16) if home else (.72, 1.38))), .006)
        new *= min(1, .78 / new.max())                         # too bright: darker, not paler
        if not c:
            continue
        scan.setdefault(name, {})[mat] = lay + "#" + "".join(f"{int(round(float(x) * 255)):02x}" for x in np.clip(srgb(new), 0, 1)) + tail
        n += 1
OUTF.write_text(json.dumps(scan, indent=0, sort_keys=True))
print(n, "colours set in", len(seen), "models")
