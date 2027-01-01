"""How the two hands hold every gun: each finger closes until it touches the real shape of the model. -> src/grips.json
Needs the built packs (make_world.py arms, props). `grips.py name ...` does only some and prints them."""
import gzip
import json
import math
import sys
from multiprocessing import Pool
import paths
import bpy  # noqa: F401
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.optimize import minimize
import hands as H

OLD = {"pistol": (.0535, -.002), "shotgun": (-.0655, -.002), "rifle": (.0345, .002)}          # triggers of the three plain guns (forwards, up)
SHORT = {"pistol", "m1911", "m17", "nagant", "tt33", "makarov"}
STOCK = {"shotgun": 32, "m1carbine": 34, "garand": 34, "bar": 34, "m14": 34, "m24": 42, "mosin": 32, "svt40": 34, "sks": 34, "ppd40": 34, "ppsh41": 34, "dp27": 36, "svd": 26}      # the neck of the stock is the grip: slope of the hand
DEEP = {"bar": .12, "pkm": .11, "m107": .11, "dp27": .12}
FORE = {"thompson": (.266, -.005), "m3": (.235, -.085), "m107": (.235, -.045), "pps43": (.252, -.080)}
PLACE = {"shotgun": (.305, 0), "ak47": (.264, 0), "ak74": (.272, 0)}         # what the left hand takes when it is not the wood under the barrel


def load():
    o = {}
    for part in ("arms", "props"):
        m = json.loads((paths.OUT / f"{part}.json").read_text())
        b = gzip.decompress((paths.OUT / f"{part}.pack").read_bytes())
        P = np.frombuffer(b, np.float32, m["vertices"] * 8).reshape(-1, 8)[:, :3]
        I = np.frombuffer(b, np.uint32, m["indices"], m["vertices"] * 32)
        for k, e in m["models"].items():
            if "trig" in e or k in OLD:
                v, nv, i, ni = e["lod"][0]
                p = P[v:v + nv].astype(float)
                o[k] = (np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1), I[i:i + ni].reshape(-1, 3).astype(int) - (v if I[i:i + ni].min() >= v else 0), e.get("trig") or OLD[k], e.get("up", .05))
    return o


class Body:
    """Signed distance to the gun (and to balls of the other hand)."""
    def __init__(s, V, F):
        F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        s.t = BVHTree.FromPolygons([Vector(v) for v in V], F.tolist())
        s.b = []

    def d(s, p):
        q, n, _, d = s.t.find_nearest(Vector(p))
        r = d if (Vector(p) - q).dot(n) >= 0 or d > .03 else -d
        return min([r, *(float(np.linalg.norm(p - c)) - k for c, k in s.b)])


def frame(F, P, s):
    """Rotation that lays the fingers of the resting hand along F and its palm towards P."""
    F = np.array(F, float) / np.linalg.norm(F)
    P = np.array(P, float)
    P -= F * (P @ F)
    P /= np.linalg.norm(P)
    a = np.array([1. if s == "l" else -1, 0, 0])
    b = np.array([0, 0, -1.])
    return np.stack([F, P, np.cross(F, P)], 1) @ np.stack([a, b, np.cross(a, b)], 1).T


def slide(B, s, R, t, d, way=.12, skin=.0015):
    """Move the hand along d until the palm lies on the gun."""
    L = [(R @ p, r) for p, r in H.palm(s)]
    hit = lambda u: min(B.d(p + t + d * u) - r for p, r in L) < -skin               # noqa: E731
    u, st = 0, .002
    while u < way and not hit(u):
        u += st
    for _ in range(4):
        st /= 2
        u += -st if hit(u) else st
    return t + d * (u - st), u < way


def curl(B, s, f, R, t, pad=.0012, spread=0., lim=(1.5, 1.75, 1.15)):
    """Close one finger joint by joint until it lies on something."""
    a, free = np.array([.0, .0, .0]), [True] * 3
    V = lambda a: [H.flex(s, a[0]) + np.array([0, 0, spread]), H.flex(s, a[1]), H.flex(s, a[2])]     # noqa: E731
    gap = lambda a: {i: min(B.d(R @ p + t) - r for j, p, r in H.points(f, s, V(a)) if j == i) for i in range(3)}  # noqa: E731
    g = gap(a)
    while min(g.values()) < -pad and a[0] > -.35:              # open a little more first
        a[0] -= .05
        g = gap(a)
    for _ in range(90):
        if not any(free):
            break
        b = a + np.array([.040, .046, .030]) * free
        b = np.minimum(b, lim)
        g = gap(b)
        k = [i for i in range(3) if g[i] < -pad]
        if k:
            for i in range(max(k) + 1):
                free[i] = False
            continue
        if np.allclose(a, b):
            break
        a = b
    return V(a)


def follow(f, names):
    """A finger that met nothing bends like the one next to it."""
    size = lambda v: float(sum(np.linalg.norm(a) for a in v))                 # noqa: E731
    for a, b in zip(names, names[1:]):
        if size(f[b]) > 3.9:
            k = max(size(f[a]) + .3, 1.2) / size(f[b])
            f[b] = [v * k for v in f[b]]


def reach(B, s, f, R, t, goal, keep, x0, lo, hi, it=420):
    """Put the pad of a finger on a point: bends within limits, without going through the gun."""
    def V(x):
        if f == "thumb":
            return [np.array([x[0], x[1] * (1 if s == "l" else -1), x[2] * (1 if s == "l" else -1)]), H.thumbflex(s, x[3]), H.thumbflex(s, x[4])]
        return [H.flex(s, x[1]) + np.array([0, 0, x[0]]), H.flex(s, x[2]), H.flex(s, x[3])]

    def cost(x):
        x_ = np.clip(x, lo, hi)
        P = H.points(f, s, V(x_))
        tip = R @ (P[-1][1] * .65 + P[-2][1] * .35) + t
        c = 3e4 * float(((tip - goal) ** 2).sum()) + .25 * float(((x_ - keep) ** 2).sum()) + 40 * float(((x - x_) ** 2).sum())
        for _, p, r in P:
            c += 9e4 * min(0, B.d(R @ p + t) - r + .0012) ** 2
        return c
    best = min((minimize(cost, q, method="Nelder-Mead", options={"maxiter": it, "xatol": 2e-3, "fatol": 1e-4}) for q in x0), key=lambda r: r.fun)
    x = np.clip(best.x, lo, hi)
    P = H.points(f, s, V(x))
    return V(x), float(np.linalg.norm(R @ (P[-1][1] * .65 + P[-2][1] * .35) + t - goal)), min(B.d(R @ p + t) - r for _, p, r in P)


IDX = (np.array([0, .5, .8, .4]), [np.array([0, .3, .6, .3]), np.array([0, .9, .9, .5]), np.array([.1, .1, 1.1, .6])], np.array([-.35, -.3, 0, 0]), np.array([.35, 1.4, 1.7, 1.1]))
THB = (np.array([.5, 0, 0, .2, .2]), [np.array([.5, 0, 0, .1, .1]), np.array([1.1, -.4, .2, .3, .2]), np.array([1.3, .3, -.3, .1, .1])], np.array([-.5, -1.1, -1., -.35, -.35]), np.array([1.7, .9, 1., .9, 1.2]))


def right(name, B, V, trig, up):
    s = "r"
    T, st = np.array([0, -trig[0], trig[1]]), name in STOCK
    k, web = H.joint("index", "01", s), H.joint("thumb", "01", s)
    a0, e0 = STOCK.get(name, 12 if name in SHORT else 8), -18 if not st else -10
    found = []
    # try slopes and turns of the wrist, and take the one where the palm is deepest around the grip and the finger still reaches
    for a_ in (a0 + np.array([-20, -10, 0, 10]) if not st else a0 + np.array([-12, 0, 12])):
        for e_ in (-34, -24, -14, -4):
            for pz in ((0, -.25) if not st else (-.3, -.7, -1.2)):
                a, e = math.radians(a_), math.radians(e_)
                R = frame([math.sin(e) * math.cos(a), -math.cos(e) * math.cos(a), -math.sin(a)], [1, 0, pz], s)
                P = R @ [0, 0, -1]
                for back in (np.arange(.088, .044, -.008) if not st else np.arange(.072, .022, -.008)):
                    for dz in ((-.018, -.008, .002) if not st else (-.01, .002, .016, .030)):
                        q = T + np.array([0, back, dz])
                        t, ok = slide(B, s, R, q - R @ k - P * .10, P, .16)
                        if not ok:
                            continue
                        K_, W_, H_ = R @ k + t, R @ web + t, R @ H.HAND * 0 + R @ (H.HAND * (H.MIR if s == "r" else 1)) + t
                        d = float(np.linalg.norm(K_ - T - [0, 0, 0]))
                        c = abs(K_[0] + .028) + .8 * max(0, -.016 - W_[0]) + 1.5 * max(0, d - (.082 if not st else .062)) + .5 * max(0, (.058 if not st else .040) - d) + .5 * abs(K_[2] - T[2] - .003) + 2.5e-4 * abs(a_ - a0) + 1.5e-4 * abs(e_ - e0) + .3 * max(0, H_[2] - T[2] - (.02 if not st else .06))
                        found.append((c, R, t, back, K_[0], (int(a_), e_, pz, dz)))
    found.sort(key=lambda q: q[0])
    pick, far = [], []
    for q in found:                                                           # the best ones that differ
        if all(np.linalg.norm(q[2] - o[2]) + np.abs(q[1] - o[1]).sum() * .05 > .007 for o in pick):
            pick.append(q)
        if len(pick) == 26:
            break
    size = lambda v: float(sum(np.linalg.norm(a) for a in v))                 # noqa: E731
    for q in pick:
        g = [size(curl(B, s, f, q[1], q[2])) for f in ("middle", "ring", "pinky")]
        far.append((q[0] + .016 * sum(max(0, 1.9 - a) for a in g) + (.006 if not st else .012) * sum(max(0, a - 3.3) for a in g), q))
    far.sort(key=lambda q: q[0])
    near = -.002 if not st else -.005
    goal = T + np.array([near, -.0075, 0])
    _, (_, R, t, back, x, how) = min(((c + (2.5 if not st else 6) * reach(B, s, "index", q[1], q[2], goal, *IDX, it=110)[1], q) for c, q in far[:10 if not st else 26]), key=lambda q: q[0])
    fist = {f: curl(B, s, f, R, t) for f in ("middle", "ring", "pinky")}
    follow(fist, ("middle", "ring", "pinky"))
    fist["pull"], g1, d1 = reach(B, s, "index", R, t, goal, *IDX)
    fist["index"], g0, d0 = reach(B, s, "index", R, t, goal + np.array([-.001, -.006, 0]), *IDX)
    tip = lambda v: H.points("index", s, v)[-1][1]                            # noqa: E731
    if np.linalg.norm(tip(fist["index"]) - tip(fist["pull"])) < .003:         # no room to wait further in front: then a straighter finger
        p0, p1, p2 = fist["pull"]
        fist["index"] = [p0 * .96, p1 * .8 if np.linalg.norm(p1) > .1 else p1 * .2, p2 * .5]
    fist["off"], g2, _ = reach(B, s, "index", R, t, np.array([-.021, T[1] - .028, T[2] + .020]), np.array([0, .1, .15, .1]), IDX[1], IDX[2], IDX[3])
    y, z = (T[1] + .006, T[2] + .024) if name not in STOCK else (T[1] + .045, T[2] - .004)
    side = .05
    while side > .004 and B.d(np.array([side, y, z])) > .0095:
        side -= .001
    fist["thumb"], g3, d3 = reach(B, s, "thumb", R, t, np.array([side, y, z]), *THB)
    print(f"{name:10s} R {how} back {back:.3f} x {x:+.3f} trigger {g1 * 1000:4.1f} mm ({d1 * 1000:+.1f}) rest {g0 * 1000:4.1f} thumb {g3 * 1000:4.1f} ({d3 * 1000:+.1f}) curl", *[round(float(sum(np.linalg.norm(v) for v in fist[f])), 1) for f in ("middle", "ring", "pinky")])
    return R, t, fist


def under(name, V, trig, up, butt):
    """Place under the barrel for the left hand: wood or hand guard, clear of magazine and bipod, within the reach of the arm."""
    best = (9, None, None)
    if name in PLACE:
        return PLACE[name]
    for y in np.arange(trig[0] + .10, butt + .72, .006):
        w = V[(-V[:, 1] > y - .058) & (-V[:, 1] < y + .040)]
        if len(w) < 6:
            continue
        z = min(w[:, 2])
        if z < up - DEEP.get(name, .085) or -V[:, 1].min() < y + .05:
            continue
        c = abs(y - (butt + .50)) + (.05 if z > up - .02 else 0)
        if c < best[0]:
            best = (c, y, z)
    return best[1], best[2]


def dense(V, F, n=.012):
    """More points on the long triangles, for measuring."""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    o = [V]
    for u in np.linspace(0, 1, 13):
        for v in np.linspace(0, 1 - u, 7):
            o.append(A + (B - A) * u + (C - A) * v)
    return np.concatenate(o)


def left(name, B, V, F, trig, up, rt):
    s = "l"
    butt = float((-V[:, 1]).min())
    if name in SHORT:                                                         # the second hand closes over the fingers of the first
        R0, t0, f0 = rt
        for f in ("middle", "ring", "pinky", "index"):
            B.b += [(R0 @ p + t0, r * .97) for _, p, r in H.points(f, "r", f0[f if f != "index" else "pull"])]
        B.b += [(R0 @ p + t0, r) for p, r in H.palm("r")]
        R = frame([.30, -.93, -.34], [-1, -.12, 0], s)
        P = R @ [0, 0, -1]
        k = H.joint("index", "01", s)
        q = np.array([.0, -trig[0] + .012, trig[1] - .026])
        t, ok = slide(B, s, R, q - R @ k - P * .12, P, .2)
        th = np.array([.022, -trig[0] - .028, trig[1] + .016])
        wrap = curl
    elif name in FORE:
        y, z = FORE[name]
        R = frame([-.10, -.99, -.10], [-1, -.1, 0], s)
        P = R @ [0, 0, -1]
        q = np.array([0, -y - .012, z + .012])
        t, ok = slide(B, s, R, q - R @ H.joint("index", "01", s) - P * .12, P, .2)
        th = np.array([-.004, -y - .03, z + .03])
        wrap = curl
    else:
        y, z = under(name, dense(V, F), trig, up, butt)
        if y is None:
            raise ValueError(name + ": no place for the left hand")
        R = frame([-.80, -.60, .06], [-.10, 0, 1], s)
        P = R @ [0, 0, -1]
        mid = (H.joint("index", "01", s) + H.joint("pinky", "01", s)) / 2 * .55 + H.HAND * .45
        q = np.array([.006, -y, z - (.10 if name not in PLACE else .045)])
        t, ok = slide(B, s, R, q - R @ mid, P, .2)
        th = np.array([.045, -y - .035, z + .030])
        while th[0] > .004 and B.d(th) > .0095:
            th[0] -= .001
        wrap = curl
    if not ok:
        raise ValueError(name + ": the left hand does not touch")
    f = {}
    for i in ("index", "middle", "ring", "pinky"):
        f[i] = wrap(B, s, i, R, t)
        B.b += [(R @ p + t, r * .8) for _, p, r in H.points(i, s, f[i])[3:]] if name in SHORT else []
    follow(f, ("index", "middle", "ring", "pinky"))
    f["thumb"], g, d = reach(B, s, "thumb", R, t, th, *THB)
    print(f"{name:10s} L at {np.round(-(R @ H.HAND + t)[1] - butt, 2)} from the butt, thumb {g * 1000:.1f} ({d * 1000:+.1f}) curl", *[round(float(sum(np.linalg.norm(v) for v in f[i])), 1) for i in ("index", "middle", "ring", "pinky")], "depth", *[round(1000 * min(B.t.find_nearest(Vector(R @ p + t))[3] - r for _, p, r in H.points(i, s, f[i])), 1) for i in ("index", "middle")])
    return R, t, f


C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)                      # to the axes of the game
num = lambda a: [round(float(x), 4) for x in np.ravel(a)]                     # noqa: E731


def out(h, names):
    R, t, f = h
    return {"m": num(np.concatenate([C @ R @ C.T, (C @ t)[:, None]], 1)), **{n: num(np.array(f[n]) @ C.T) for n in names}}


def one(a):
    name, (V, F, trig, up) = a
    B = Body(V, F)
    r = right(name, B, V, trig, up)
    l = left(name, B, V, F, trig, up, r)                                      # noqa: E741
    D = dense(V, F)
    y = -D[:, 1]
    e = D[y < y.min() + .03]
    mag = D[(y > trig[0] + .02) & (y < trig[0] + .17)] if name not in SHORT else D[y < .03]
    low = mag[:, 2].min()
    at = mag[mag[:, 2] < low + .01]
    return name, {"r": out(r, ("thumb", "index", "pull", "off", "middle", "ring", "pinky")), "l": out(l, ("thumb", "index", "middle", "ring", "pinky")), "butt": num([(e[:, 2].min() + e[:, 2].max()) / 2, y.min()]), "mag": num([low, -at[:, 1].mean()]), "up": up, "long": name not in SHORT}


if __name__ == "__main__":
    G = load()
    only = sys.argv[1:] or list(G)
    with Pool(4) as p:
        R = dict(p.map(one, [(k, G[k]) for k in only], 1))
    f = paths.REPO / "src/grips.json"
    old = json.loads(f.read_text()) if f.exists() and sys.argv[1:] else {}
    f.write_text(json.dumps({**old, **{k: R[k] for k in only}}, separators=(",", ":")) + "\n")
    print(len(R), "guns", f.stat().st_size, "bytes")
