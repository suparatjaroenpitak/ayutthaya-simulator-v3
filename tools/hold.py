"""What holds what: reads the finished packs and finds out which parts of a building really touch. The game uses it when a building breaks,
so that nothing is left hanging in the air.   python tools/hold.py   (after pack.py, houses.py, farm ...)  ->  public/assets/hold.json

A fracture chunk can hold several solids that do not touch each other (a railing and a beam in the same cell). Each of them becomes a node here.
Per model:  r, h   index runs of every node in the normal and in the ultra pack, as [start, count, start, count ...] from the start of its chunk
            b      box of every node, cm       q  points of its hull, cm       m  its surface in voxels, for the weight        c  its chunk
            l      touching pairs: node, node, size of the contact
            p      what a horizontal cut meets: [first plane, cells, cells ...] per node, planes every 1.2 m from .6 m
            w      collision boxes of the building itself and the nodes inside them            t  the same for the roof boxes
            s, d   every prop / door: what carries it, as node, share ... (a prop that stands on another prop: -1 - its number)
            o      collision boxes that belong to props: box, prop
            g      rods for lamps whose own rod ends below the roof: x, bottom, top, z, lamp, roof
            x      small parts that only glass holds: a broken building has no clear glass, so they come down with the first blow"""
import gzip
import json
import sys
from multiprocessing import Pool
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
import paths

H = .08
PLANE, STEP = .6, 1.2
OUT = paths.OUT
OFF = np.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1)])
DIRS = OFF[np.abs(OFF).sum(1) > 0] + np.array([.013, .007, .011])
BIG = np.array([1 << 40, 1 << 20, 1])


def load(name):
    i = json.loads((OUT / f"{name}.json").read_text())
    b = (OUT / f"{name}.pack").read_bytes()
    if b[:2] == b"\x1f\x8b":
        b = gzip.decompress(b)
    n = i["vertices"]
    V = np.frombuffer(b, np.float32, n * 8).reshape(-1, 8)[:, :3]
    return i["models"], V, np.frombuffer(b, np.uint32, i["indices"], n * 32)


def tris(pack, r):
    return pack[1][pack[2][r[2]:r[2] + r[3]].astype(np.int64) + r[0]].reshape(-1, 3, 3)


def sample(T, step=H * .7):
    """Points all over the triangles -> points, number of the triangle."""
    e = np.stack([np.linalg.norm(T[:, i] - T[:, i - 1], axis=1) for i in range(3)], 1).max(1)
    n = np.maximum(1, np.ceil(e / step).astype(int))
    P, K = [], []
    for k in np.unique(n):
        ids = np.nonzero(n == k)[0]
        a, b = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij")
        q = a + b <= k
        a, b = a[q] / k, b[q] / k
        for part in np.array_split(ids, max(1, len(ids) * len(a) // 4000000)):
            t = T[part]
            P.append((t[:, None, 0] * (1 - a - b)[None, :, None] + t[:, None, 1] * a[None, :, None] + t[:, None, 2] * b[None, :, None]).reshape(-1, 3).astype(np.float32))
            K.append(np.repeat(part, len(a)))
    return np.concatenate(P), np.concatenate(K)


def vox(P):
    return np.floor(P / H).astype(np.int64)


def key(v):
    return (v + 4096) @ BIG


def contacts(ka, a, kb, b, reach=1):
    """How many cells of a are within reach of a cell of b, per pair. kb sorted."""
    R = []
    off = OFF if reach == 1 else np.array([(x, y, z) for x in range(-reach, reach + 1) for y in range(-reach, reach + 1) for z in range(-reach, reach + 1)])
    for o in off:
        q = ka + o @ BIG
        lo, hi = np.searchsorted(kb, q), np.searchsorted(kb, q, "right")
        n = hi - lo
        i = np.repeat(np.arange(len(q)), n)
        j = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + np.repeat(lo, n)
        R.append(np.stack([i, a[i], b[j]], 1))
    return np.unique(np.concatenate(R), axis=0)                  # cell of a, a, b


def runs(lab, n):
    """label per triangle -> per node [start, count ...] in indices"""
    out = [[] for _ in range(n)]
    if len(lab):
        c = np.nonzero(np.diff(lab))[0] + 1
        s = np.concatenate([[0], c])
        e = np.concatenate([c, [len(lab)]])
        for i, j in zip(s, e):
            if lab[i] >= 0:
                out[lab[i]] += [int(i) * 3, int(j - i) * 3]
    return out


def model(job):
    part, name = job
    e, hd = G[part][0][name], G["u_" + part][0].get(name)
    hull = []
    nodes, N, box, chunk, R1, R2 = [], 0, [], [], [], []
    for ci, c in enumerate(e["chunks"]):
        T = tris(G[part], c)
        if not len(T):
            continue
        P, K = sample(T)
        v = vox(P)
        lo = v.min(0) - 1
        g = np.zeros(v.max(0) - lo + 2, bool)
        g[tuple((v - lo).T)] = True
        L, n = ndimage.label(g, np.ones((3, 3, 3)))
        lab = L[tuple((v - lo).T)] - 1
        t = np.zeros(len(T), int)
        t[K] = lab
        R1 += runs(t, n)
        for k in range(n):
            q = T[t == k].reshape(-1, 3)
            box.append(np.concatenate([q.min(0), q.max(0)]))
            hull.append([round(float(x) * 100) for x in q[np.unique((q @ DIRS.T).argmax(0))].ravel()])
            chunk.append(ci)
        if hd:
            TH = tris(G["u_" + part], hd["chunks"][ci])
            if n == 1 or not len(TH):
                R2 += runs(np.zeros(len(TH), int), n)
            else:
                s = np.random.default_rng(1).permutation(len(P))[:300000]
                R2 += runs(lab[s][cKDTree(P[s]).query(TH.mean(1))[1]], n)
        u = np.unique(np.concatenate([v, lab[:, None] + N], 1), axis=0)
        nodes.append(u)
        N += n
    U = np.concatenate(nodes)
    k, a = key(U[:, :3]), U[:, 3]
    o = np.argsort(k, kind="stable")
    U, k, a = U[o], k[o], a[o]
    box = np.array(box)
    C = contacts(k, a, k, a)
    C = C[C[:, 1] != C[:, 2]]
    pair, num = np.unique(C[:, 1:], axis=0, return_counts=True)
    W = {}
    for (i, j), q in zip(pair, num):
        W[min(i, j), max(i, j)] = W.get((min(i, j), max(i, j)), 0) + int(q)
    mass = np.bincount(a, minlength=N)
    # everything of a whole building is held: a part without any contact is tied to the nearest one
    low = box[:, 1].min() if e.get("river") else 0
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    lone, rods, glass = 0, [], []
    while True:
        I = np.array([*W]).reshape(-1, 2)
        n, comp = connected_components(coo_matrix((np.ones(len(I)), (I[:, 0], I[:, 1])), (N, N)), False)
        ok = np.zeros(n, bool)
        ok[comp[box[:, 1] < low + .32]] = True
        bad = [c for c in range(n) if not ok[c]]
        if not bad:
            break
        c = bad[0]
        own = comp[a] == c
        tree = cKDTree(U[~own, :3])
        d, j = tree.query(U[own, :3])
        m = d.argmin()
        i, j = int(a[own][m]), int(a[~own][j[m]])
        W[min(i, j), max(i, j)] = 3
        small = i if mass[i] < mass[j] else j
        bare = d[m] * H > .2 and mass[small] < 700
        if d[m] * H > .25 and mass[small] < 700:
            q = U[a == small, :3]
            top_ = q[q[:, 1] >= q[:, 1].max() - 1].mean(0).round().astype(int)
            over = U[(np.abs(U[:, 0] - top_[0]) <= 1) & (np.abs(U[:, 2] - top_[2]) <= 1) & (U[:, 1] > q[:, 1].max() + 1) & (a != small)]
            if len(over) and (y1 := over[:, 1].min()) * H - box[small, 4] < 4:
                roof_ = int(over[over[:, 1].argmin(), 3])
                bare = False
                rods.append([round(float(v), 2) for v in ((top_[0] + .5) * H, box[small, 4] - .03, (y1 + .7) * H, (top_[2] + .5) * H)] + [small, roof_])
                if comp[roof_] != c or comp[small] != c:
                    W[min(i, j), max(i, j)] = 0
                W[min(small, roof_), max(small, roof_)] = 3
        if bare:
            glass.append(int(small))
        lone += 1

    # horizontal cuts
    cut = []
    top = box[:, 4].max()
    planes = np.arange(low + PLANE, top - .5, STEP)
    cells = {}
    for n_, y in enumerate(planes):
        m = np.abs(U[:, 1] - int(np.floor(y / H))) <= 1
        q = np.unique(U[m][:, [0, 2, 3]], axis=0)[:, 2]
        cells[n_] = np.bincount(q, minlength=N)
    for i in range(N):
        q = [int(cells[n_][i]) for n_ in cells]
        nz = np.nonzero(q)[0]
        cut.append([int(nz[0]), *q[nz[0]:nz[-1] + 1]] if len(nz) else [])
    # collision boxes: whose are they
    P = (U[:, :3] + .5) * H
    slots = e.get("slots", [])
    sb = []
    for m, x, y, z, yaw, s in slots:
        q = PROPS[m]
        sb.append((m, x, y, z, yaw, s, q))
    SV, SI, SB = [], [], []
    for i, (m, x, y, z, yaw, s, q) in enumerate(sb):
        cs, sn = np.cos(yaw), np.sin(yaw)
        p = np.stack([x + s * (q[:, 0] * cs + q[:, 2] * sn), y + s * q[:, 1], z + s * (-q[:, 0] * sn + q[:, 2] * cs)], 1)
        u = np.unique(vox(p), axis=0)
        SV.append(u)
        SI.append(np.full(len(u), -1 - i))
        SB.append(np.concatenate([p.min(0), p.max(0)]))
    own, wall = [], []
    for bi, b in enumerate(e["col"]):
        b = np.array(b)
        hit = -1
        for i, q in enumerate(SB):
            if (b[:3] > q[:3] - .07).all() and (b[3:] < q[3:] + .07).all() and np.prod(b[3:] - b[:3] + .05) > .2 * np.prod(q[3:] - q[:3]) ** 1 * .2:
                hit = i
                break
        if hit >= 0:
            own += [bi, hit]
            continue
        m = ((P > b[:3] - .06) & (P < b[3:] + .06)).all(1)
        n_ = np.bincount(a[m], minlength=N)
        wall.append([bi, *np.nonzero(n_ > max(2, .01 * n_.sum()))[0].tolist()])
    roof = []
    for bi, b in enumerate(e.get("top", [])):
        b = np.array(b)
        m = ((P > b[:3] - .06) & (P < b[3:] + .06)).all(1)
        roof.append([bi, *np.nonzero(np.bincount(a[m], minlength=N) > 2)[0].tolist()])
    # props
    hold, loose = [], 0
    if slots:
        AV, AI = np.concatenate([U[:, :3], *SV]), np.concatenate([a, *SI])
        ak = key(AV)
        o = np.argsort(ak, kind="stable")
        ak, AI, AV = ak[o], AI[o], AV[o]
        for i, u in enumerate(SV):
            y0 = u[:, 1].min()
            best = None
            foot = u[u[:, 1] <= y0 + 1]
            under = np.concatenate([foot + [0, -d, 0] for d in (0, 1, 2)])
            for q in (under, None):
                if q is None:
                    near = u if len(u) < 6000 else u[::len(u) // 6000 + 1]
                    c = contacts(key(near), np.zeros(len(near), int), ak, AI, 2)
                else:
                    c = contacts(key(np.unique(q, axis=0)), np.zeros(len(np.unique(q, axis=0)), int), ak, AI, 0)
                c = c[c[:, 2] != -1 - i]
                if len(c) >= max(1, .04 * len(foot) if q is not None else 1):
                    best = c
                    break
            if best is None:
                keep = AI != -1 - i
                d, j = cKDTree(AV[keep]).query(u)
                hold.append([int(AI[keep][j[d.argmin()]]), 1])
                loose += 1
                continue
            n_, c_ = np.unique(best[:, 2], return_counts=True)
            o = np.argsort(-c_)[:5]
            hold.append([int(x) for q in zip(n_[o], c_[o]) for x in q])
        # two props may not hold each other: then the lower one looks for the building
        for i in range(len(hold)):
            seen, j = {i}, i
            while hold[j][0] < 0:
                j = -1 - hold[j][0]
                if j in seen:
                    d, q = cKDTree(U[:, :3]).query(SV[j])
                    hold[j] = [int(a[q[d.argmin()]]), 1]
                    break
                seen.add(j)
    # door leaves: frame on the side of the hinge, above and below
    D = []
    tree = cKDTree(U[:, :3] * H + H / 2) if e.get("doors") else None
    groups = {}
    for q in e.get("doors", []):
        groups.setdefault(q[9], []).append(q)
    for L in groups.values():
        pts = []
        for q in L:
            _, x, y, z, yaw, w, h = q[:7]
            t = np.linspace(0, 1, 9)
            rail = np.linspace(0, w, 7)
            pts += [(x, y + h * f, z) for f in t] + [(x + np.cos(yaw) * r, y + h + .05, z - np.sin(yaw) * r) for r in rail] + ([(x + np.cos(yaw) * w, y + h * f, z - np.sin(yaw) * w) for f in t] if q[8] in (1, 2) else [])
        d, j = tree.query(np.array(pts))
        m = d < max(.25, d.min() + .02)
        n_, c_ = np.unique(a[j[m]], return_counts=True)
        o = np.argsort(-c_)[:5]
        D.append([int(x) for q in zip(n_[o], c_[o]) for x in q])
    r = {"n": len(e["chunks"]), "r": R1, "h": R2, "b": [[round(float(x) * 100) for x in q] for q in box], "q": hull, "m": mass.tolist(), "c": chunk, "l": [int(x) for (i, j), q in W.items() if q for x in (i, j, q)], "p": cut, "w": wall, "t": roof, "s": hold, "d": D, "o": own, **({"g": rods} if rods else {}), **({"x": glass} if glass else {})}
    print(f"{name:14s} chunks {len(e['chunks'])} nodes {N} runs {sum(map(len, R1)) // 2} {sum(map(len, R2)) // 2} links {len(W)} tied {lone} rods {len(rods)} loose props {loose}/{len(slots)} prop boxes {len(own) // 2}/{len(e['col'])}", flush=True)
    return name, r


if __name__ == "__main__":
    only = sys.argv[1:]
    parts = [p for p in ("buildings", "houses", "farm") if (OUT / f"u_{p}.json").exists()]
    G = {q: load(q) for p in parts for q in (p, "u_" + p)}
    PROPS = {}
    need = {s[0] for p in parts for e in G[p][0].values() for s in e.get("slots", [])}
    for p in ("props", "things", "farm", "arms", "buildings", "houses"):
        q = G.get(p) or load(p)
        for k in need:
            if k in q[0] and k not in PROPS:
                T = np.concatenate([tris(q, q[0][k]["lod"][0]), *([tris(q, q[0][k]["pane"])] if "pane" in q[0][k] else [])])
                PROPS[k] = sample(T)[0]
    jobs = sorted(((p, k) for p in parts for k, e in G[p][0].items() if e.get("chunks") and (not only or k in only)), key=lambda j: -len(G[j[0]][0][j[1]]["chunks"]))
    with Pool(4) as pool:
        M = dict(pool.imap_unordered(model, jobs, 1))
    if only:                                                     # a few models again, the others stay
        M = {**json.loads((OUT / "hold.json").read_text()), **M}
    (OUT / "hold.json").write_text(json.dumps(dict(sorted(M.items())), separators=(",", ":")))
    print(len(M), "models", round((OUT / "hold.json").stat().st_size / 1e6, 2), "MB,", round(len(gzip.compress((OUT / "hold.json").read_bytes())) / 1e6, 2), "MB packed")
