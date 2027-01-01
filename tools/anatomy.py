"""Real human anatomy for the people: the CC0 base mesh of MakeHuman (the same one the skeleton of the skill comes from), morphed by age, sex,
weight and muscle, the face fitted to the landmarks of a picture, and the whole put into the T-pose of the game skeleton.

    python tools/anatomy.py compile MAKEHUMAN_DATA      tools/data/human.npz   (base mesh, weights, the morphs that are used; CC0)
tools/data/faces.npz holds the heads cut out of the reference sheets, the 468 landmarks that MediaPipe finds in each, and where those landmarks lie on
the base mesh (made once, by hand)."""
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy import ndimage

DATA = Path(__file__).parent / "data"
MACRO = [f"macrodetails/asian-{g}-{a}" for g in ("male", "female") for a in ("young", "old")] + [
    f"macrodetails/universal-{g}-{a}-{m}muscle-{w}weight" for g in ("male", "female") for a in ("young", "old") for m in ("min", "average", "max") for w in ("min", "average", "max")]
DETAIL = ["head/head-fat-incr", "head/head-fat-decr", "head/head-age-incr", "head/head-square", "head/head-oval", "neck/neck-double-incr", "stomach/stomach-tone-decr", "stomach/stomach-pregnant-incr", "torso/torso-vshape-incr", "torso/torso-muscle-pectoral-incr",
          "nose/nose-scale-depth-decr", "chin/chin-prominent-incr", "buttocks/buttocks-volume-incr"]


# sex (0 = man), age (0 young .. 1 old), weight and muscle (-1 .. 1), details
WHO = {
    "farmer": (0, .95, -.65, -.1, {}), "mechanic": (1, .05, -.35, .55, {}), "islander": (0, .25, .62, .55, {"head/head-fat-incr": .3}), "auntie": (1, .60, .72, -.1, {"head/head-fat-incr": .5}),
    "rider": (0, 0, -.60, -.15, {}), "scout": (0, .35, -.60, .25, {}), "biker": (1, 0, -.40, .15, {}), "boss": (0, .60, .66, .1, {"head/head-fat-incr": .5, "stomach/stomach-pregnant-incr": .35}),
    "bruiser": (0, .2, .45, 1., {"head/head-fat-incr": .2, "neck/neck-double-incr": .2}), "runner": (1, 0, -.65, .0, {}), "ranger": (0, .45, -.30, .25, {}), "medic": (1, .05, -.30, .05, {}),
    "officer": (0, .15, 0., .55, {"torso/torso-vshape-incr": .3}), "diver": (0, 0, -.10, .80, {"torso/torso-vshape-incr": .4}), "climber": (1, .05, -.25, .35, {}), "grandma": (1, 1., .35, -.4, {}),
}


def conv(v):
    return np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1)


# ---------------------------------------------------------------- making the data files
def compile_data(src):
    src = Path(src)
    V, VT, F, FT, G, g = [], [], [], [], [], ""
    for l in open(src / "3dobjs/base.obj"):  # noqa: E741
        s = l.split()
        if not s:
            continue
        if s[0] == "v":
            V.append([float(x) for x in s[1:4]])
        elif s[0] == "vt":
            VT.append([float(x) for x in s[1:3]])
        elif s[0] == "g":
            g = s[1]
        elif s[0] == "f":
            c = [x.split("/") for x in s[1:]]
            F.append([int(x[0]) - 1 for x in c])
            FT.append([int(x[1]) - 1 if len(x) > 1 and x[1] else 0 for x in c])
            G.append(g)
    import json
    V = np.array(V, np.float32)
    names, G = np.unique(G, return_inverse=True)
    d = json.load(open(src / "rigs/default.mhskel"))
    J = {k: v for k, v in d["joints"].items()}
    B = [(k, b["parent"] or "", b["head"], b["tail"]) for k, b in d["bones"].items()]
    w = json.load(open(src / "rigs/default_weights.mhw"))["weights"]
    wi = [(i, n, x) for n, (k, *_) in enumerate(B) for i, x in w.get(k, [])]
    o = {"V": V, "VT": np.array(VT, np.float32), "F": np.array(F, np.int32), "FT": np.array(FT, np.int32), "G": G.astype(np.uint8), "names": names, "B": np.array(B), "JK": np.array(list(J)), "JV": np.array([(list(v) * 8)[:8] for v in J.values()], np.int32),
         "WI": np.array([(a, b) for a, b, _ in wi], np.uint16), "WX": np.array([x for *_, x in wi], np.float32)}
    for t in MACRO + DETAIL:
        p = src / "targets" / f"{t}.target"
        L = [l.split() for l in open(p) if l.strip() and l[0] != "#"]
        o["i_" + t] = np.array([int(a[0]) for a in L], np.uint16)
        o["d_" + t] = np.round(np.array([[float(x) for x in a[1:4]] for a in L]) * 2000).astype(np.int16).reshape(-1, 3)
    np.savez_compressed(DATA / "human.npz", **o)
    print("human.npz", (DATA / "human.npz").stat().st_size // 1024, "KB")


# ---------------------------------------------------------------- the human
@lru_cache(None)
def data():
    return dict(np.load(DATA / "human.npz"))


@lru_cache(None)
def skeleton():
    D = data()
    B = [tuple(map(str, b)) for b in D["B"]]
    W = np.zeros((len(D["V"]), len(B)), np.float32)
    W[D["WI"][:, 0], D["WI"][:, 1]] = D["WX"]
    s = W.sum(1, keepdims=True)
    return B, {str(k): v for k, v in zip(D["JK"], D["JV"])}, np.where(s > 0, W / np.maximum(s, 1e-9), 0)


@lru_cache(None)
def group(*names):
    D = data()
    ids = [i for i, n in enumerate(D["names"]) if n in names]
    return np.flatnonzero(np.isin(D["G"], ids))


def tri(x):
    """weights of (min, average, max) for -1 .. 1"""
    return max(0, -x), 1 - abs(x), max(0, x)


def raw(sex, old, weight, muscle, more):
    D = data()
    V = D["V"].astype(float).copy()

    def add(t, w):
        if w > 1e-4:
            V[D["i_" + t]] += D["d_" + t] * (w / 2000)
    for g, a in (("male", 1 - sex), ("female", sex)):
        for y, b in (("young", 1 - old), ("old", old)):
            add(f"macrodetails/asian-{g}-{y}", a * b)
            for m, c in zip(("min", "average", "max"), tri(muscle)):
                for w, e in zip(("min", "average", "max"), tri(weight)):
                    add(f"macrodetails/universal-{g}-{y}-{m}muscle-{w}weight", a * b * c * e)
    for t, w in more.items():
        add(t, w)
    b = np.unique(D["F"][group("body")])
    V[:, 1] -= V[b, 1].min()
    return conv(V * (1.75 / V[b, 1].max()))


def turn(a, b):
    """The smallest rotation from direction a to direction b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), a @ b
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def posed(V, T, EX):
    """From the relaxed pose of the base mesh to the T-pose of the game. T: joints of the skeleton, EX: joints of the fingers as the game bends them."""
    B, JV, W = skeleton()
    J = {k: V[v].mean(0) for k, v in JV.items()}
    H = {k: (J[h], J[t]) for k, _, h, t in B}
    P = {k: p for k, p, *_ in B}
    M = {}                                                          # bone -> (A, h, H): x' = A (x - h) + H
    t = {k: np.array(v, float) for k, v in T.items()}
    e = {b: np.array(j, float) for b, _, j in EX}
    Id = np.eye(3)

    def seg(a, b, A, C, R0=Id):
        """The segment a-b goes to A-C: turned, stretched along itself."""
        R = turn(R0 @ (b - a), C - A) @ R0
        u = (C - A) / np.linalg.norm(C - A)
        k = np.linalg.norm(C - A) / np.linalg.norm(b - a)
        return (Id + (k - 1) * np.outer(u, u)) @ R, a, A, R

    def tip(f, C, x):
        import hands
        d = hands.L[f"{f}_03_end"] - hands.L[f"{f}_03"]
        return d / np.linalg.norm(d) * [x, 1, 1]
    up = [("spine05", "pelvis", "spine_02"), ("spine04", "spine_02", "spine_03"), ("spine03", "spine_03", "spine_04"), ("spine02", "spine_04", "spine_05"), ("spine01", "spine_05", "neck_01"), ("neck01", "neck_01", "neck_02"), ("neck02", "neck_01", "neck_02"), ("neck03", "neck_02", "head")]
    for m, a, c in up:
        h = H[m][0] if m != "neck02" else H["neck01"][0]
        q = H[m][1] if m not in ("neck01",) else H["neck02"][1]
        M[m] = (np.diag([1, 1, (t[c] - t[a])[2] / (q - h)[2]]), h, t[a])
    M["root"] = (Id, H["spine05"][0], t["pelvis"])
    M["head"] = (Id, H["head"][0], t["head"])
    for s, g, x in (("L", "l", 1), ("R", "r", -1)):
        h, E, K = H[f"upperarm01.{s}"][0], H[f"lowerarm01.{s}"][0], H[f"wrist.{s}"][0]
        m = lambda b: t[b] * [x, 1, 1]  # noqa: E731
        M[f"pelvis.{s}"] = M["root"]
        M[f"clavicle.{s}"] = M[f"shoulder01.{s}"] = seg(H[f"clavicle.{s}"][0], h, m("clavicle_l"), m("upperarm_l"))[:3]
        A = seg(h, E, m("upperarm_l"), m("lowerarm_l"))
        L = seg(E, K, m("lowerarm_l"), m("hand_l"), A[3])
        M[f"upperarm01.{s}"] = M[f"upperarm02.{s}"] = A[:3]
        M[f"lowerarm01.{s}"] = M[f"lowerarm02.{s}"] = L[:3]
        k0, k5 = H[f"finger2-1.{s}"][0], H[f"finger5-1.{s}"][0]
        f0, f5, fm = e[f"index_01_{g}"], e[f"pinky_01_{g}"], e[f"middle_01_{g}"]

        def frame(o, a, b, c):
            u = (c - o) / np.linalg.norm(c - o)
            n = np.cross(u, a - b)
            n /= np.linalg.norm(n)
            return np.stack([u, np.cross(n, u), n], 1)
        q = H[f"finger3-1.{s}"][0]
        R = frame(m("hand_l"), f0, f5, fm) @ frame(K, k0, k5, q).T
        kk = np.linalg.norm(fm - m("hand_l")) / np.linalg.norm(q - K)
        hand = (R * kk, K, m("hand_l"))
        for b in [f"wrist.{s}"] + [f"metacarpal{i}.{s}" for i in range(1, 5)]:
            M[b] = hand
        for i, f in enumerate(("thumb", "index", "middle", "ring", "pinky"), 1):
            R1 = R
            for n in (1, 2, 3):
                a, b = H[f"finger{i}-{n}.{s}"]
                C = e[f"{f}_0{n}_{g}"]
                D = e[f"{f}_0{n + 1}_{g}"] if n < 3 else C + tip(f, C, x) * np.linalg.norm(b - a) * kk
                *q, R1 = seg(a, b, C, D, R1)
                M[f"finger{i}-{n}.{s}"] = (q[0] * (.94 if i > 1 else 1), q[1], q[2])
        up5 = np.array([0, 0, .005])                                   # the bones of a hand run through its middle: nearer to the back in the base mesh
        for b in M:
            if b.endswith("." + s) and (b.startswith("finger") or b.startswith("metacarpal") or b.startswith("wrist")):
                M[b] = (M[b][0], M[b][1], M[b][2] + up5)
        A = seg(H[f"upperleg01.{s}"][0], H[f"lowerleg01.{s}"][0], m("thigh_l"), m("calf_l"))
        L = seg(H[f"lowerleg01.{s}"][0], H[f"foot.{s}"][0], m("calf_l"), m("foot_l"))
        M[f"upperleg01.{s}"] = M[f"upperleg02.{s}"] = A[:3]
        M[f"lowerleg01.{s}"] = M[f"lowerleg02.{s}"] = L[:3]
        a, b = H[f"foot.{s}"][0], H[f"toe3-1.{s}"][0]
        w = np.array([x * .17, -1, 0])                            # the feet point forward, a little outwards
        v = (b - a) * [1, 1, 0]
        M[f"foot.{s}"] = (turn(v, w * [1, 1, 0]), a, m("foot_l"))
    A, O = np.zeros((len(B), 3, 3)), np.zeros((len(B), 3))
    for i, (k, *_) in enumerate(B):
        b = k
        while b not in M:
            b = P[b] or "root"
        a, h, c = M[b]
        A[i], O[i] = a, c - a @ h
    X = np.einsum("vb,bij,vj->vi", W, A, V) + W @ O
    return X


# ---------------------------------------------------------------- the face
def umeyama(a, b):
    ma, mb = a.mean(0), b.mean(0)
    A, B = a - ma, b - mb
    U, s, Vt = np.linalg.svd(B.T @ A)
    D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    R = U @ D @ Vt
    c = np.trace(np.diag(s) @ D) / (A * A).sum()
    return c, R, mb - c * R @ ma


@lru_cache(None)
def marks():
    """The 468 landmarks as places on triangles of the base mesh."""
    f = np.load(DATA / "faces.npz")
    return f["tri"], f["bary"]


def fit_face(V, name):
    """Moves the head of V so that its landmarks are those of the picture. -> V, landmarks on the head, landmarks in the crop (pixels)"""
    from scipy.interpolate import RBFInterpolator
    from scipy.spatial import cKDTree
    f = np.load(DATA / "faces.npz")
    T, b = marks()
    mh = (V[T] * b[..., None]).sum(1)
    if name not in f:
        return V, None, None
    ph = f[name + "_lm"][:468]
    q3 = np.stack([ph[:, 0], ph[:, 2], -ph[:, 1]], 1)
    c, R, t = umeyama(q3, mh)
    q = c * q3 @ R.T + t
    mir = cKDTree(mh * [-1, 1, 1]).query(mh)[1]
    qs, ms = (q + q[mir] * [-1, 1, 1]) / 2, (mh + mh[mir] * [-1, 1, 1]) / 2
    d = qs - ms
    d[:, 1] *= .45                                                  # depth is only a guess of the landmark model
    d = np.clip(d, -.016, .016)
    eye = {s: V[np.unique(data()["F"][group(f"helper-{s}-eye")])].mean(0) for s in "lr"}
    keep = np.ones(468, bool)
    for s in "lr":
        keep &= ~((np.abs(ms[:, 0] - eye[s][0]) < .0165) & (np.abs(ms[:, 2] - eye[s][2]) < .0115))
    ec = {s: d[(np.hypot(ms[:, 0] - eye[s][0], ms[:, 2] - eye[s][2]) < .021)].mean(0) * [1, .3, 1] for s in "lr"}
    body = np.unique(data()["F"][group("body")])
    low = body[(V[body, 2] < 1.505) & (V[body, 2] > 1.43) & (np.abs(V[body, 0]) < .1)][::9]
    P = np.vstack([ms[keep], V[low], eye["l"], eye["r"]])
    X = np.vstack([d[keep], V[low] * 0, ec["l"], ec["r"]])
    P = P + np.random.default_rng(1).normal(0, 1e-6, P.shape)
    rbf = RBFInterpolator(P, X, kernel="linear", smoothing=.003)
    o, h = V.copy(), np.flatnonzero((V[:, 2] > 1.49) & (np.abs(V[:, 0]) < .15))
    o[h] += rbf(V[h]) * np.clip((V[h, 2] - 1.50) / .035, 0, 1)[:, None]
    return o, (o[T] * b[..., None]).sum(1), f[name + "_lm"][:468, :2]


class Human:
    """V: all vertices in the T-pose; the parts and the radii that clothes are measured with."""

    def __init__(s, name, T, EX):
        D = data()
        s.name = name
        V = posed(raw(*WHO[name]), T, EX)
        s.V, s.lm, s.px = fit_face(V, {"grandma": "auntie"}.get(name, name))
        s.F, s.FT, s.VT = D["F"], D["FT"], D["VT"].astype(float)
        s.body = group("body")
        isl = islands()
        s.head, s.handf, s.footf, s.mouth = (s.body[isl == k] for k in (1, 2, 3, 4))
        from mathutils.bvhtree import BVHTree
        b = s.F[s.body]
        u, i = np.unique(b, return_inverse=True)
        s.tree = BVHTree.FromPolygons(s.V[u].tolist(), i.reshape(b.shape).tolist())
        s.eye = {}
        for k in "lr":
            e = s.V[np.unique(s.F[group(f"helper-{k}-eye")])]
            s.eye[k] = ((e.min(0) + e.max(0)) / 2, (e.max(0) - e.min(0)).max() / 2)

    def rays(s, O, D, far=.6):
        """Distance to the skin from inside, for arrays of places and directions; nan = nothing."""
        from mathutils import Vector
        O, D = np.broadcast_arrays(O, D)
        r = np.full(O.shape[:-1], np.nan)
        for i in np.ndindex(r.shape):
            h = s.tree.ray_cast(Vector(O[i]), Vector(D[i]), far)
            if h[0] is not None:
                r[i] = h[3]
        return r


@lru_cache(None)
def islands():
    """1 head, 2 hands, 3 feet, 4 inside of the mouth, 5 sockets of the eyes, 0 the rest; per face of the body"""
    D = data()
    FT, F, b = D["FT"], D["F"], group("body")
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    t = FT[b]
    e = np.concatenate([t[:, [0, i]] for i in (1, 2, 3)])
    _, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (len(D["VT"]),) * 2))  # noqa: E741
    l, o = l[t[:, 0]], np.zeros(len(b), int)  # noqa: E741
    V = D["V"]
    for k in np.unique(l):
        m = l == k
        n, c = m.sum(), V[F[b[m]]].mean((0, 1))
        o[m] = 0 if n > 3500 else 1 if n > 2500 else 2 if n > 1400 else 3 if n > 900 else 4 if abs(c[0]) < .05 else 5
    return o


@lru_cache(None)
def game_weights(bones):
    """Weights of the base mesh for the bones of the game."""
    B, _, W = skeleton()
    P = {k: p for k, p, *_ in B}
    o = np.zeros((len(W), len(bones)))
    M = {"root": "pelvis", "pelvis": "pelvis", "spine05": "pelvis", "spine04": "spine_02", "spine03": "spine_03", "spine02": "spine_04", "spine01": "spine_05", "neck01": "neck_01", "neck02": "neck_01", "neck03": "neck_02", "head": "head"}
    N = {"clavicle": "clavicle", "shoulder01": "clavicle", "upperarm01": "upperarm", "upperarm02": "upperarm", "lowerarm01": "lowerarm", "lowerarm02": "twist", "wrist": "hand", "upperleg01": "thigh", "upperleg02": "thigh", "lowerleg01": "calf", "lowerleg02": "calf", "foot": "foot"}
    for i, f in enumerate(("thumb", "index", "middle", "ring", "pinky"), 1):
        N.update({f"finger{i}-{n}": f"{f}_0{n}" for n in (1, 2, 3)})
    for i, (k, *_) in enumerate(B):
        b = k
        while True:
            a, _, s = b.partition(".")
            if a in M and (not s or a == "pelvis"):
                g = M[a]
                break
            if a in N or a.startswith("metacarpal") or a.startswith("toe"):
                g = (N.get(a) or ("hand" if a[0] == "m" else "ball")) + "_" + s.lower()
                break
            b = P[b] or "root"
        o[:, bones.index(g)] += W[:, i]
    return o


def level(X, UV, F, k):
    """k > 1: subdivided (k = 2), k < 1: reduced to that share of the triangles, the texture coordinates follow. -> X, UV, F (corners share a vertex only where the UV agree)"""
    import bpy
    me = bpy.data.meshes.new("h")
    u, inv = np.unique(np.round(X, 6), axis=0, return_inverse=True)
    inv = inv.ravel()
    me.from_pydata(u.tolist(), [], [[int(inv[j]) for j in f] for f in F])
    l = me.uv_layers.new(name="u")  # noqa: E741
    l.data.foreach_set("uv", UV[np.concatenate(F)].astype(np.float32).ravel())
    o = bpy.data.objects.new("h", me)
    bpy.context.scene.collection.objects.link(o)
    if k > 1:
        m = o.modifiers.new("s", "SUBSURF")
        m.levels = m.render_levels = 1
        m.uv_smooth = "PRESERVE_BOUNDARIES"
    elif k < 1:
        m = o.modifiers.new("d", "DECIMATE")
        m.ratio = k
        m.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    e.calc_loop_triangles()
    Y = np.array([v.co for v in e.vertices])
    T = np.array([t.loops for t in e.loop_triangles])
    L = np.array([q.vertex_index for q in e.loops])
    W = np.zeros(len(L) * 2, np.float32)
    e.uv_layers[0].data.foreach_get("uv", W)
    W = W.reshape(-1, 2)
    N = np.zeros_like(Y)
    I = L[T]  # noqa: E741
    c = np.cross(Y[I[:, 1]] - Y[I[:, 0]], Y[I[:, 2]] - Y[I[:, 0]])
    for j in range(3):
        np.add.at(N, I[:, j], c)
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-15
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    _, a, b = np.unique(np.concatenate([L[:, None], np.round(W * 8192).astype(int)], 1), axis=0, return_index=True, return_inverse=True)
    return Y[L[a]], W[a], b.ravel()[T], N[L[a]]


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    if sys.argv[1] == "compile":
        compile_data(sys.argv[2])
