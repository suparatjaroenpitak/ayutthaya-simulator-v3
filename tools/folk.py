"""People as parametric surfaces: every part is a function S(u, v) with its own rectangle in the picture of the character, so that all levels of
detail share one painting (colour + relief), which is computed texel by texel from the place on the body. Blender axes: -Y = front, Z = up, +X = left.
Pure numpy (geometry: mesh-first-modeling, skeleton: character-tpose-rigging). Used by cast.py (who wears what) and make_people.py (packs)."""
import math
import numpy as np
from scipy import ndimage
import hands

PI = math.pi
RNG = np.random.default_rng(11)
_V = ndimage.gaussian_filter(RNG.random((64, 64, 64)), .55, mode="wrap")
_V = ((_V - _V.mean()) / _V.std() * .2 + .5).clip(0, 1).astype(np.float32)
BONES = []                                       # set by make_people


def hx(c):
    c = c.lstrip("#")
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float) / 255


def n3(P, f, seed=0):
    """Value noise 0..1 of points, f per metre (one number or one per axis)."""
    q = np.moveaxis(np.asarray(P, float) * np.asarray(f, float) + seed * 7.31, -1, 0)
    i = np.floor(q)
    t = q - i
    return ndimage.map_coordinates(_V, i + t * t * (3 - 2 * t), order=1, mode="grid-wrap")


def fbm(P, f, seed=0, o=4):
    return sum(n3(P, np.asarray(f, float) * 2 ** i, seed + i) * .5 ** i for i in range(o)) / sum(.5 ** i for i in range(o))


def st2(s, t):
    return np.stack([s, t, np.zeros_like(s)], -1)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, k):
    k = np.asarray(k)
    return a + (b - a) * (k[..., None] if k.ndim and np.ndim(b) else k)


def ridge(x):
    return 1 - np.abs(2 * x - 1)


def unit(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


# ---------------------------------------------------------------- curves through rows
def through(R, v, sharp=False):
    """Rows R (n, k) at v = 0..1, rounded but never beyond two neighbours."""
    R = np.asarray(R, float)
    n = len(R) - 1
    x = np.clip(np.asarray(v, float), 0, 1) * n
    i = np.minimum(x.astype(int), n - 1)
    t = (x - i)[..., None]
    b, c = R[i], R[i + 1]
    if sharp or n < 2:
        return b + (c - b) * t
    a, d = R[np.maximum(i - 1, 0)], R[np.minimum(i + 2, n)]
    o = .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
    return np.clip(o, np.minimum(b, c), np.maximum(b, c))


def spline(R, v):
    """Free curve (may swing out between its points)."""
    R = np.asarray(R, float)
    n = len(R) - 1
    x = np.clip(np.asarray(v, float), 0, 1) * n
    i = np.minimum(x.astype(int), n - 1)
    t = (x - i)[..., None]
    a, b, c, d = R[np.maximum(i - 1, 0)], R[i], R[i + 1], R[np.minimum(i + 2, n)]
    return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)


def pw(x, n):
    return np.sign(x) * np.abs(x) ** (2 / n)


# ---------------------------------------------------------------- a part
class Q:
    """What a painter gets: u, v, a = angle (0 = front), P = place, s, t = metres around (0 = front) and along."""


class Part:
    def __init__(s, f, res, paint, w, layer="Fabric", slot=0, den=1., wrap=True, lv=0, keys=None, share=None, hint=None, low=.36, far=.16, lift=1.):
        s.fold = None
        s.f, s.res, s.paint, s.w, s.layer, s.slot, s.den, s.wrap, s.lv, s.keys, s.share, s.hint, s.low, s.far, s.lift = f, res, paint, w, layer, slot, den, wrap, lv, keys, share, hint, low, far, lift
        s.redo(f)

    def redo(s, f):
        s.f = f
        V = np.linspace(0, 1, 65)
        U = np.linspace(0, 1, 33)
        G = f(*np.meshgrid(U, V))
        d = np.linalg.norm(np.diff(G, axis=0), axis=-1).max(1) * .5 + np.linalg.norm(np.diff(G, axis=0), axis=-1).mean(1) * .5
        s.len = max(float(d.sum()), 1e-4)
        s.arc = np.concatenate([[0], np.cumsum(d + s.len * .002)])
        s.arc /= s.arc[-1]
        s.V = V
        c = np.linalg.norm(np.diff(G, axis=1), axis=-1).sum(1)
        s.cir = max(float(np.quantile(c, .8)), 1e-4)

    def q(s, u, v):
        q = Q()
        q.u, q.v, q.P = u, v, s.f(u, v)
        q.a = (u - .5) * 2 * PI
        q.fold = s.fold(u, v) if s.fold else None
        q.s, q.t = (u - .5) * s.cir, np.interp(v, s.V, s.arc) * s.len
        st = getattr(s.f, "st", None)
        if st:
            q.s, q.t = st(u, v)
        return q

    def grid(s, level):
        """level: 2 = ultra, 1 = near, 0 = far -> P, N, uv (in the own rectangle) as grids"""
        nu, nv = s.res
        k = (s.far, s.low, 1)[level] * FACT[level]
        nu = max(4 if s.wrap else 1, round(nu * k))
        nv = max(1, round(nv * k))
        if s.wrap and nu > 6:
            nu += nu % 2
        if s.keys and nv < s.keys * 1.5:                       # few rows: take the rows that matter most
            R = np.linspace(0, 1, s.keys + 1)
            G = s.f(*np.meshgrid(np.linspace(0, 1, 9), R))
            keep = [0, s.keys]
            want = min(s.keys, max(nv, 2))
            while len(keep) < want + 1:
                best, at = 0, None
                for a, b in zip(keep, keep[1:]):
                    for m in range(a + 1, b):
                        e = np.linalg.norm(G[m] - G[a] - (G[b] - G[a]) * (m - a) / (b - a), axis=-1).max()
                        if e > best:
                            best, at = e, m
                if at is None or best < 2e-4:
                    break
                keep = sorted([*keep, at])
            vs = R[keep]
        else:
            vs = np.linspace(0, 1, nv + 1)
            if s.keys:
                r = np.linspace(0, 1, s.keys + 1)
                for x in r:
                    vs[np.argmin(np.abs(vs - x))] = x
                vs = np.unique(vs)
        us = np.linspace(0, 1, nu + 1)
        U, V = np.meshgrid(us, vs)
        q = s.q(U, V)
        P = q.P
        N = normals(P, s.wrap, s.hint)
        if level and s.lift:
            h = s.paint(q)[1]
            if np.ndim(h):
                h = ndimage.gaussian_filter(h, .8, mode=("nearest", "wrap" if s.wrap else "nearest"))
                P = P + N * (h * (1, .6, 1)[level] * s.lift)[..., None]
                if s.wrap:
                    P[:, -1] = P[:, 0]
                N = normals(P, s.wrap, s.hint)
        return P, N, np.stack([U, np.interp(V, s.V, s.arc)], -1), V


def gs_(x, w):
    return np.exp(-(x / w) ** 2)


class Skin(Part):
    """A piece of the human itself: real topology with its own texture coordinates instead of a grid. k = share of the triangles for the levels far, near, ultra."""

    def __init__(s, H, faces, paint, k=(.05, .5, 2), den=1., turn=False, share=None, plug=False, slot=3, layer="Skin", lv=0):
        from scipy.spatial import cKDTree
        s.H, s.paint, s.k, s.den, s.share, s.slot, s.layer, s.lv, s.wrap, s.fold = H, paint, k, den, share, slot, layer, lv, False, None
        F, T = H.F[faces], H.FT[faces]
        u, i = np.unique(np.stack([F.ravel(), T.ravel()], 1), axis=0, return_inverse=True)
        s.F, s.v = [list(map(int, f)) for f in i.reshape(-1, 4)], u[:, 0]
        s.X, s.UV = H.V[u[:, 0]], H.VT[u[:, 1]].copy()
        if turn:
            s.UV = np.stack([1 - s.UV[:, 1], 1 - s.UV[:, 0]], 1)[:, ::1]
        if plug:                                                      # the slit between the lips: closed by a fan a little behind them
            e = {}
            for f in s.F:
                for a, b in zip(f, f[1:] + f[:1]):
                    e[(a, b)] = 1
            nx = {b: a for a, b in e if (b, a) not in e}
            c = (H.V[H.F[H.mouth]].reshape(-1, 3)).mean(0)
            R = [a for a in nx if abs(s.X[a][0]) < .045 and s.X[a][1] < -.10 and abs(s.X[a][2] - plug) < .03]
            if R:
                L, a = [R[0]], nx[R[0]]
                while a != R[0] and a in nx and len(L) < 99:
                    L.append(a)
                    a = nx[a]
                del c
                inn = s.X[L] + [0, .0035, 0]
                n = len(s.X)
                m = s.X[L].mean(0) + [0, .005, 0]
                cz = s.UV[L].mean(0)
                s.X = np.vstack([s.X, inn, m])
                s.UV = np.vstack([s.UV, s.UV[L] * .96 + cz * .04, cz])
                s.v = np.r_[s.v, s.v[L], s.v[L[0]]]
                for j in range(len(L)):
                    b = (j + 1) % len(L)
                    s.F += [[L[j], L[b], n + b, n + j], [n + j, n + b, n + len(L)]]
        lo, hi = s.UV.min(0), s.UV.max(0)
        s.UV = (s.UV - lo) / (hi - lo)
        q = np.array([f[:3] for f in s.F])
        area = lambda P: np.linalg.norm(np.cross(P[q[:, 1]] - P[q[:, 0]], P[q[:, 2]] - P[q[:, 0]]), axis=-1).sum() if P.shape[1] == 3 else np.abs(np.cross(P[q[:, 1]] - P[q[:, 0]], P[q[:, 2]] - P[q[:, 0]])).sum()  # noqa: E731
        m = np.sqrt(area(s.X) / area(np.pad(s.UV * (hi - lo), ((0, 0), (0, 1)))))
        s.cir, s.len = (hi - lo) * m
        s.kd, s.W = cKDTree(s.X), None
        s._l = {}

    def w(s, X):
        from anatomy import game_weights
        W = game_weights(tuple(BONES))[s.v]
        d, i = s.kd.query(X, k=3)
        d = 1 / (d + 1e-5)
        W = np.einsum("vk,vkb->vb", d / d.sum(1, keepdims=True), W[i])
        b = np.argsort(-W, 1)[:, :4]
        o = np.zeros_like(W)
        np.put_along_axis(o, b, np.take_along_axis(W, b, 1), 1)
        return o / o.sum(1, keepdims=True)

    def lod(s, level):
        from anatomy import level as make
        if level not in s._l:
            s._l[level] = make(s.X, s.UV, s.F, s.k[level])
        return s._l[level]

    def raster(s, w, h, pad):
        """Place, normal and mask for every texel."""
        X, UV, F, N = s.lod(2)
        o = np.zeros((h + 2 * pad, w + 2 * pad, 6), np.float32)
        m = np.zeros(o.shape[:2], bool)
        A, B = np.concatenate([X, N], 1), UV * [w, h] + pad - .5
        for f in F:
            p = B[f]
            x0, y0 = np.floor(p.min(0)).astype(int)
            x1, y1 = np.ceil(p.max(0)).astype(int) + 1
            x0, y0 = max(x0, 0), max(y0, 0)
            d = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
            if abs(d) < 1e-9:
                continue
            gx, gy = np.meshgrid(np.arange(x0, min(x1, m.shape[1])), np.arange(y0, min(y1, m.shape[0])))
            b = ((gx - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (gy - p[0, 1])) / d
            c = ((p[1, 0] - p[0, 0]) * (gy - p[0, 1]) - (gx - p[0, 0]) * (p[1, 1] - p[0, 1])) / d
            k = (b >= -.02) & (c >= -.02) & (b + c <= 1.02)
            o[gy[k], gx[k]] = (1 - b[k] - c[k])[:, None] * A[f[0]] + b[k][:, None] * A[f[1]] + c[k][:, None] * A[f[2]]
            m[gy[k], gx[k]] = True
        i = ndimage.distance_transform_edt(~m, return_distances=False, return_indices=True)
        return o[i[0], i[1]], m

    def texels(s, w, h, pad):
        o, _ = s.raster(w, h, pad)
        q = Q()
        q.P, q.N = o[..., :3].astype(float), unit(o[..., 3:].astype(float))
        q.u, q.v = np.meshgrid((np.arange(-pad, w + pad) + .5) / w, (np.arange(-pad, h + pad) + .5) / h)
        q.s, q.t, q.fold = q.u * s.cir, q.v * s.len, None
        q.a = np.arctan2(q.P[..., 0], -q.P[..., 1] - .03)
        return q


def normals(P, wrap, hint=None):
    if wrap and P.shape[1] > 2:
        R = P[:, :-1]
        du = np.roll(R, -1, 1) - np.roll(R, 1, 1)
        du = np.concatenate([du, du[:, :1]], 1)
    else:
        du = np.gradient(P, axis=1)
    dv = np.gradient(P, axis=0) if len(P) > 1 else np.zeros_like(P)
    N = np.cross(du, dv)
    l = np.linalg.norm(N, axis=-1)  # noqa: E741
    bad = l < 1e-9 + .004 * np.median(l)
    N = unit(N)
    N[bad] = 0
    for _ in range(3):                                          # poles: the mean of the next row
        for i in range(len(P)):
            if bad[i].all():
                j = i + 1 if i == 0 or (i + 1 < len(P) and not bad[i + 1].all() and bad[i - 1].all()) else i - 1
                if 0 <= j < len(P) and not bad[j].all():
                    N[i] = unit(N[j].mean(0))
                    bad[i] = False
    N[bad] = (0, 0, 1)
    if hint is not None:
        if np.sum(N * np.asarray(hint, float)) < 0:
            N = -N
    else:
        if np.sum((P - P.mean(1, keepdims=True)) * N) < 0:
            N = -N
    return N


# ---------------------------------------------------------------- shapes: functions of (u, v)
def tube(rows, sharp=False, n=2.3, dent=None):
    """Upright: rows (x, y, z, width, depth[, exponent])."""
    R = np.array([[*r[:5], r[5] if len(r) > 5 else n] for r in rows], float)

    def f(u, v):
        x, y, z, w, d, e = np.moveaxis(through(R, v, sharp), -1, 0)
        a = (u - .5) * 2 * PI
        P = np.stack([x + w / 2 * pw(np.sin(a), e), y - d / 2 * pw(np.cos(a), e), z + 0 * a], -1)
        return dent(P, a) if dent else P
    f.rows, f.k = R, len(R) - 1
    return f


def limb(rows, g=1, sharp=False, n=2.2):
    """Along +-X: rows (x, y, z, height, depth); angle 0 = front, +90 degrees = top."""
    R = np.array([r[:5] for r in rows], float)

    def f(u, v):
        x, y, z, h, d = np.moveaxis(through(R, v, sharp), -1, 0)
        a = (u - .5) * 2 * PI
        return np.stack([g * (x + 0 * a), y - d / 2 * pw(np.cos(a), n), z + h / 2 * pw(np.sin(a), n)], -1)
    f.rows, f.k = R, len(R) - 1
    return f


def sweep(pts, rx, ry=None, up=(0, 0, 1), n=2., taper=None, closed=False, ups=None, twist=0., round_=True):
    """Along a free curve; rx = half width across, ry = half thickness towards `up`; angle 0 = up."""
    pts = np.array(pts, float)
    ry = rx if ry is None else ry
    K = max(24, 6 * len(pts))
    vv = np.linspace(0, 1, K + 1)
    C = spline(np.vstack([pts, pts[:1]]), vv) if closed else spline(pts, vv)
    T = np.gradient(C, axis=0)
    if closed:
        T[0] = T[-1] = C[1] - C[-2]
    T = unit(T)
    if ups is not None:
        Up = through(np.array(ups, float), vv)
    else:
        Up = np.repeat(np.array([up], float), K + 1, 0)
        k = np.abs((T * Up).sum(1)).max()
        if k > .93:                                                   # parallel transport instead of one direction
            u0 = np.cross(T[0], [.31, .9, .2])
            o = [unit(u0)]
            for i in range(1, K + 1):
                w = o[-1] - T[i] * (o[-1] @ T[i])
                o.append(unit(w))
            Up = np.array(o)
    B = unit(np.cross(T, Up))
    W = np.cross(B, T)

    def f(u, v):
        a = (u - .5) * 2 * PI + twist * v
        c, b, w = (np.stack([np.interp(v, vv, X[:, i]) for i in range(3)], -1) for X in (C, B, W))
        k = taper(v) if taper else 1.
        if round_ and not closed:
            k = k * np.sqrt(np.clip(1 - np.clip(1 - np.minimum(v, 1 - v) / .02, 0, 1) ** 2, 0, 1))
        return c + b * (rx * k * pw(np.sin(a), n))[..., None] + w * (ry * k * pw(np.cos(a), n))[..., None]
    f.k = None
    return f


def ball(c, r, e=2., rot=None):
    """Ellipsoid, or with e > 2 a box with round edges; the poles are up and down."""
    c, r = np.array(c, float), np.ones(3) * r

    def f(u, v):
        a, b = (u - .5) * 2 * PI, (v - .5) * PI
        k = pw(np.cos(b), e)
        P = np.stack([k * pw(np.sin(a), e), -k * pw(np.cos(a), e), pw(np.sin(b), e) + 0 * a], -1) * r
        return (P @ np.asarray(rot).T if rot is not None else P) + c
    f.k = None
    return f


def box(c, size, bev=.006, rot=None, puff=0.):
    """Rounded box, its outline seen from the front: angle 0 = bottom middle."""
    c, h = np.array(c, float), np.array(size, float) / 2
    bev = min(bev, *(h * .95))
    rows = np.array([[0, -1], [.5, -1], [.9, -1], [1, -.999], [1, 1], [.9, 1], [.5, 1], [0, 1]], float)

    def f(u, v, flat=False):
        k = through(rows, v, True)
        q = (u * 4) % 4
        i = np.floor(q)
        t = q - i
        # a quarter: round corner (first 40 %), then the straight side
        ang = i * PI / 2 + np.clip(t / .4, 0, 1) * PI / 2
        cx, cz = np.array([1, 1, -1, -1, 1])[i.astype(int)], np.array([-1, 1, 1, -1, -1])[i.astype(int)]
        nx, nz = np.array([1, -1, -1, 1, 1])[i.astype(int)], np.array([1, 1, -1, -1, 1])[i.astype(int)]
        x0, z0 = cx * (h[0] - bev) + bev * np.sin(ang), cz * (h[2] - bev) - bev * np.cos(ang)
        ang1 = (i + 1) * PI / 2
        x1, z1 = nx * (h[0] - bev) + bev * np.sin(ang1), nz * (h[2] - bev) - bev * np.cos(ang1)
        m = np.clip((t - .4) / .6, 0, 1)
        x, z = x0 + (x1 - x0) * m, z0 + (z1 - z0) * m
        kk = k[..., 0]
        e = np.where(kk > .95, 1, np.where(kk > .5, (kk * 1.111 - 0) * (1 - .35 * bev / max(h[0], h[2])), kk))
        y = k[..., 1] * (h[1] + puff * (1 - kk ** 2))
        if flat:
            return x * e, z * e
        P = np.stack([x * e, y, z * e], -1)
        return (P @ np.asarray(rot).T if rot is not None else P) + c
    f.k = 7
    f.st = lambda u, v: f(u, v, True)
    return f


def lathe(prof, c=(0, 0, 0), rot=None, sc=(1, 1, 1), sharp=True):
    """Rows (radius, height) about an axis (Z, turned by rot)."""
    R = np.array(prof, float)

    def f(u, v):
        r, z = np.moveaxis(through(R, v, sharp), -1, 0)
        a = (u - .5) * 2 * PI
        P = np.stack([r * np.sin(a), -r * np.cos(a), z + 0 * a], -1) * np.array(sc, float)
        return (P @ np.asarray(rot).T if rot is not None else P) + np.array(c, float)
    f.k = len(R) - 1
    return f


def over(f, ua, ub, va, vb, off, puff=0., e=6, slope=.0):
    """A piece of cloth on top of the surface f: pocket, belt, stripe. Its edges lie on f."""
    def g(u, v):
        U, V = ua + (ub - ua) * u, va + (vb - va) * v
        d = 2e-3
        P = f(U, V)
        du, dv = f(U + d, V) - f(U - d, V), f(U, np.minimum(V + d, 1)) - f(U, np.maximum(V - d, 0))
        N = unit(np.cross(du, dv))
        c = f(np.zeros(1) + (ua + ub) / 2 + .5, np.zeros(1) + (va + vb) / 2)[0]
        if np.sum((P - c) * N) < 0:
            N = -N
        ru = np.zeros_like(u) if abs(ub - ua) > .999 else np.abs(2 * u - 1) ** e
        k = (1 - ru) * (1 - np.abs(2 * v - 1) ** e)
        return P + N * (off * np.clip(k * 3.5, -.25, 1) + puff * k * (1 + slope * (1 - 2 * v)))[..., None]
    g.k = None
    return g


def rotm(ax, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array({"X": [[1, 0, 0], [0, c, -s], [0, s, c]], "Y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "Z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


# ---------------------------------------------------------------- weights
def _W(P):
    return np.zeros((len(P), len(BONES)))


def chain(P, ks, width=.05):
    v, W = P[:, 2], _W(P)
    for i, (b, c) in enumerate(ks):
        up = np.ones(len(v)) if i == 0 else np.clip((v - (c + ks[i - 1][1]) / 2) / width + .5, 0, 1)
        dn = np.zeros(len(v)) if i == len(ks) - 1 else np.clip((v - (c + ks[i + 1][1]) / 2) / width + .5, 0, 1)
        W[:, BONES.index(b)] += up - dn
    return W


def w_torso(P):
    z = P[:, 2]
    W = chain(P, [("pelvis", .90), ("spine_02", 1.03), ("spine_03", 1.12), ("spine_04", 1.22), ("spine_05", 1.36), ("neck_01", 1.53)], .06)
    a = np.clip((np.abs(P[:, 0]) - .135) / .10, 0, 1) * np.clip((z - 1.24) / .1, 0, 1)
    W *= (1 - a)[:, None]
    for i, sd in enumerate("lr"):
        q = a * ((P[:, 0] > 0) == (i == 0))
        W[:, BONES.index(f"clavicle_{sd}")] += q * .65
        W[:, BONES.index(f"upperarm_{sd}")] += q * .35
    return W


def w_head(P):
    return chain(P, [("spine_05", 1.40), ("neck_01", 1.485), ("neck_02", 1.525), ("head", 1.60)], .04)


def only(b):
    def fn(P):
        W = _W(P)
        W[:, BONES.index(b)] = 1
        return W
    return fn


def blend(v, ks, width):
    width = [width] * len(ks) if not isinstance(width, dict) else [width.get(b, .05) for b, _ in ks]
    W = np.zeros((len(v), len(BONES)))
    st = [np.ones(len(v))] + [np.clip((v - c) / q + .5, 0, 1) for (_, c), q in zip(ks[1:], width[1:])] + [np.zeros(len(v))]
    for i, (b, _) in enumerate(ks):
        W[:, BONES.index(b)] += st[i] - st[i + 1]
    return W


def w_arm(sd):
    return lambda P: blend(np.abs(P[:, 0]), [(f"clavicle_{sd}", None), (f"upperarm_{sd}", .185), (f"lowerarm_{sd}", .448), (f"twist_{sd}", .60), (f"hand_{sd}", .712)], {f"twist_{sd}": .13})


def w_leg(sd):
    return lambda P: blend(-P[:, 2], [("pelvis", None), (f"thigh_{sd}", -.93), (f"calf_{sd}", -.49), (f"foot_{sd}", -.085)], .07)


def w_foot(sd):
    def fn(P):
        W = blend(-P[:, 1], [(f"foot_{sd}", None), (f"ball_{sd}", .125)], .04)
        k = np.clip((P[:, 2] - .10) / .06, 0, 1)[:, None]
        return W * (1 - k) + w_leg(sd)(P) * k
    return fn


def w_dress(P):
    t = np.clip((.90 - P[:, 2]) / .22, 0, 1) * .9
    l = np.clip(P[:, 0] / .14 + .5, 0, 1)  # noqa: E741
    W = _W(P)
    W[:, BONES.index("pelvis")], W[:, BONES.index("thigh_l")], W[:, BONES.index("thigh_r")] = 1 - t, t * l, t * (1 - l)
    return W


def w_hips(P):
    """Things that hang from the belt: the hips, lower down a little of the leg next to them."""
    t = np.clip((.90 - P[:, 2]) / .18, 0, 1) * .75
    W = _W(P)
    W[:, BONES.index("pelvis")] = 1 - t
    for i, sd in enumerate("lr"):
        W[:, BONES.index(f"thigh_{sd}")] = t * ((P[:, 0] > 0) == (i == 0))
    return W


def w_named(fn, sd):
    def w(P):
        W = _W(P)
        for b, a in fn(P * [1 if sd == "l" else -1, 1, 1]).items():
            W[:, BONES.index(f"{b}_{sd}")] += a
        return W
    return w


# ---------------------------------------------------------------- the head: a field of smoothly joined solids, seen from its middle
def _ell(P, c, r):
    r = np.array(r, float)
    q = (P - np.array(c)) / r
    k = np.linalg.norm(q, axis=-1)
    return (k - 1) * k / (np.linalg.norm(q / r, axis=-1) + 1e-9)


def _cap(P, a, b, r0, r1):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    t = np.clip(((P - a) @ d) / (d @ d), 0, 1)
    return np.linalg.norm(P - a - t[..., None] * d, axis=-1) - (r0 + (r1 - r0) * t)


def _smin(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


C0 = np.array([0, -.020, 1.645])
FACE = 1.055                                     # how much wider than first drawn: the sheets show broad faces


class Head:
    def __init__(s, wide=1., jaw=1., chin=0., cheek=1., nose=1., nlen=0., lips=1., eye=1., brow=1., fat=0., old=0., deep=1.):
        s.__dict__.update(wide=wide, jaw=jaw, chin=chin, cheek=cheek, nose=nose, nlen=nlen, lips=lips, eye=eye, brow=brow, fat=fat, old=old, deep=deep)
        n, m = 192, 128
        s.A, s.T = np.linspace(-PI, PI, n + 1), np.linspace(0, PI, m + 1)
        a, t = np.meshgrid(s.A, s.T)
        s.R = s._ray(s.dir(a, t))
        s.R[:, -1] = s.R[:, 0]

    @staticmethod
    def dir(a, t):
        return np.stack([np.sin(t) * np.sin(a), -np.sin(t) * np.cos(a), -np.cos(t)], -1)

    def field(s, P):
        X = P * np.array([1, 1, 1.])
        X = np.stack([np.abs(P[..., 0]) / FACE, P[..., 1], P[..., 2]], -1)
        d = _ell(X, (0, .004, 1.688), (.0735 * s.wide, .094, .080))
        d = _smin(d, _ell(X, (0, -.030, 1.614), (.0555 * s.jaw + .006 * s.fat, .068, .073)), .026)
        d = _smin(d, _ell(X, (.0285 * s.jaw, -.030, 1.583), (.0205 + .008 * s.fat, .040, .024)), .026)        # corner of the jaw
        d = _smin(d, _ell(X, (0, -.080, 1.5525 - s.chin), (.0225 * s.jaw, .018, .0165)), .030)
        d = _smin(d, _ell(X, (.0395 * s.wide, -.062, 1.625), (.0200 + .006 * s.fat, .0255, .0175 + .008 * s.fat)), .024 / s.cheek)
        d = _smin(d, _ell(X, (.021, -.080, 1.6715), (.028, .0185 + .003 * s.brow, .0095)), .012)
        d = _smin(d, _ell(X, (.0315, -.090, 1.6605), (.0165, .0110, .0048)), .005)                          # the fold of the upper lid under the brow
        d = _smin(d, _ell(X, (0, -.084, 1.581), (.027, .017, .017)), .014)
        e = _ell(X, (.0315, -.112, 1.6500), (.0185, .0185 * s.deep, .0105))                                      # the hollows of the eyes
        d = -_smin(-d, e, .008)
        z = s.nlen
        k = s.nose
        d = _smin(d, _cap(X, (0, -.0885, 1.657), (0, -.1085, 1.617 - z), .0070, .0095), .011)
        d = _smin(d, _ell(X, (0, -.1130, 1.6100 - z), (.0125 * k, .0125, .0100)), .007)
        d = _smin(d, _ell(X, (.0142 * k, -.1030, 1.6070 - z), (.0080 * k, .0108, .0082)), .004)
        d = _smin(d, _ell(X, (.0315, -.0835, 1.6505), (.0140, .0140, .0130)), .0025)                         # the eyeball under its lids
        l = s.lips  # noqa: E741
        d = _smin(d, _ell(X, (.007, -.0985, 1.5845), (.0150, .0072 * l, .0050 * l)), .003)
        d = _smin(d, _ell(X, (0, -.0970, 1.5745), (.0175, .0080 * l, .0062 * l)), .003)
        return d

    def _ray(s, D):
        t = np.full(D.shape[:-1], .165)
        for _ in range(46):
            t = np.maximum(t - .75 * np.clip(s.field(C0 + D * t[..., None]), -.02, .03), .02)
        return t

    def r(s, a, t):
        a = (a + PI) % (2 * PI) - PI
        a, t = np.broadcast_arrays(a, t)
        return ndimage.map_coordinates(s.R, np.stack([np.clip(t, 0, PI) / PI * (len(s.T) - 1), (a + PI) / (2 * PI) * (len(s.A) - 1)]).reshape(2, -1), order=1, mode="nearest").reshape(a.shape)

    def at(s, a, t, off=0.):
        """Place on the skin in the direction a (0 = front), t (0 = down, pi = up)."""
        a, t = np.broadcast_arrays(np.asarray(a, float), np.asarray(t, float))
        return C0 + s.dir(a, t) * (s.r(a, t) + off)[..., None]

    def front(s, x, z, off=0.):
        """Place on the face seen from the front."""
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        y = np.full(x.shape, -.17)
        for _ in range(60):
            y = np.minimum(y + .7 * np.clip(s.field(np.stack([x, y, z], -1)), -.01, .03), .05)
        return np.stack([x, y - off, z], -1)

    def skin(s, u, v):
        x = 2 * u - 1
        a = PI * (.50 * x + .50 * x ** 3)
        t = PI * v
        return C0 + s.dir(a, t) * s._fine(a, t)[..., None]

    def _fine(s, a, t):
        D = s.dir(a, t)
        r = s.r(a, t) + .004
        for _ in range(8):
            r = np.maximum(r - .7 * np.clip(s.field(C0 + D * r[..., None]), -.006, .006), .02)
        return r


# ---------------------------------------------------------------- painting
def dirt(q, col, k=.5, c="#8a6f4c", f=9, low=None):
    m = step(.46, .72, fbm(q.P, f, 31, 5)) * k * (.35 + .65 * step(.42, .62, fbm(q.P, f * 7, 37, 3)))
    m = np.maximum(m, k * .9 * step(.74, .80, n3(q.P, 130, 38)) * step(.40, .6, fbm(q.P, f * 1.5, 39, 2)))      # splashes
    if low:
        m = np.clip(m + k * step(low[0], low[1], q.P[..., 2]) * (.35 + .6 * fbm(q.P, 30, 32, 3)), 0, .9)
    return mix(col, hx(c), m * .7)


def skinpaint(tone, seed=0, sheen=.0, tattoo=None, age=0., freckle=.0):
    c = hx(tone)

    def paint(q):
        P = q.P
        n = fbm(P, 22, seed, 4)
        col = mix(c * 1.0, c * np.array([1.05, .93, .88]), step(.35, .75, n) * .6) * (.93 + .14 * fbm(P, 120, seed + 3, 3))[..., None]
        h = (fbm(P, 260, seed + 5, 2) - .5) * .0006 * (1 + 2 * age)
        col = col * (1 - .08 * step(.70, .82, n3(P, 620, seed + 11)) + .05 * (fbm(P, 46, seed + 12, 3) - .5))[..., None]
        col = mix(col, c * [.90, .92, .98], step(.90, .97, ridge(fbm(P, (14, 26, 26), seed + 15, 2))) * .30)      # veins
        if age:
            h = h - .0010 * age * step(.62, .9, ridge(fbm(P, (60, 60, 24), seed + 9, 2)))
        if freckle:
            col = mix(col, c * .62, step(.80, .90, n3(P, 380, seed + 6)) * freckle * .7)
        if tattoo is not None:
            m = tattoo(q)
            col = mix(col, hx("#26323a"), m * .74)
        return col, h
    return paint


def stripes(x, w, duty=.5, soft=.12):
    f = np.abs((x / w) % 1 - .5) * 2
    return step(duty + soft, duty - soft, f)


def pakama(q, a="#a8362f", b="#ecdcc0", s=None, t=None):
    s, t = q.s if s is None else s, q.t if t is None else t
    w = .034
    x, y = stripes(s, w, .46, .05), stripes(t, w, .46, .05)
    x2, y2 = stripes(s + w * .5, w, .12, .05), stripes(t + w * .5, w, .12, .05)
    A, B = hx(a), hx(b)
    c = mix(mix(np.broadcast_to(B, q.P.shape), A, x * .55), A, y * .55)
    return mix(c, A * .55, np.maximum(x2, y2) * .5)


def scatter(s, t, cell, seed, draw, jitter=.55, keep=1.):
    """Motifs on a jittered grid: draw(x, y, r1) -> (mask, colour) for local metres x, y and a random number per motif. Yields from behind to front."""
    i, j = np.floor(s / cell), np.floor(t / cell)
    o = []
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            I, J = i + di, j + dj
            h = lambda k, I=I, J=J: np.modf(np.abs(np.sin(I * 127.1 + J * 311.7 + seed * 17.3 + k * 74.7)) * 43758.5453)[0]  # noqa: E731
            x, y = s - (I + .5 + (h(1) - .5) * jitter) * cell, t - (J + .5 + (h(2) - .5) * jitter) * cell
            a = h(3) * 2 * PI
            c, d = np.cos(a), np.sin(a)
            m, col = draw(x * c + y * d, -x * d + y * c, h(4), x, y)
            o.append((m * (h(5) < keep), col))
    return o


def lay(col, L):
    for m, c in L:
        col = mix(col, c, np.clip(m, 0, 1))
    return col


def blossom(r0, petal, heart, n=5, notch=.0):
    A, H = hx(petal), hx(heart)

    def draw(x, y, k, *_):
        r, a = np.hypot(x, y), np.arctan2(y, x)
        e = r0 * (.62 + .38 * np.abs(np.cos(a * n / 2)) ** .7 - notch * step(.97, 1, np.abs(np.cos(a * n / 2)))) * (.8 + .4 * k)
        m = step(e, e * .93, r)
        c = mix(A * (.80 + .2 * step(0, r0 * .7, r))[..., None], H, step(r0 * .36, r0 * .12, r) + .45 * step(.90, 1., ridge((a * n / (2 * PI) + .5) % 1)) * step(r0 * .8, r0 * .2, r))
        return m, c
    return draw


def frond(l, color, n=9):
    """A palm leaf: a rib with leaflets."""
    A = hx(color)

    def draw(x, y, k, *_):
        L = l * (.75 + .5 * k)
        y = y - x * x / L * .8
        v = x / L + .5
        w = L * .30 * np.sin(np.clip(v, 0, 1) * PI) ** .6
        leaf = stripes(x - np.abs(y) * .8, L / n, .62, .15) * step(w, w * .9, np.abs(y))
        m = np.maximum(leaf, step(.0022, .0010, np.abs(y))) * (v > 0) * (v < 1)
        return m, np.broadcast_to(A, (*x.shape, 3)) * (.85 + .3 * v)[..., None]
    return draw


def leafy(l, color, vein):
    A, B = hx(color), hx(vein)

    def draw(x, y, k, *_):
        L = l * (.7 + .6 * k)
        y = y - x * x / L * .6 + .1 * L
        v = np.clip(x / L + .5, 0, 1)
        w = L * .24 * np.sin(v * PI) ** .75
        m = step(w, w * .9, np.abs(y)) * (np.abs(x) < L / 2)
        r = np.maximum(step(.0026, .0012, np.abs(y)), stripes(x - np.abs(y) * .9, L / 7, .14, .1))
        return m, mix(np.broadcast_to(A, (*x.shape, 3)), B, r * .9)
    return draw


def spire(h, color, line):
    """A bell-shaped tower of Ayutthaya, upright."""
    A, B = hx(color), hx(line)

    def draw(_x, _y, k, x, y):
        v = np.clip(y / h + .5, 0, 1)
        w = h * np.interp(v, [0, .06, .061, .14, .141, .22, .23, .36, .46, .47, .52, .53, .80, 1], [.36, .36, .31, .31, .25, .25, .20, .17, .09, .11, .11, .05, .02, .002])
        m = step(w, w * .93, np.abs(x)) * (np.abs(y) < h / 2)
        return m, mix(np.broadcast_to(A, (*x.shape, 3)), B, np.maximum(stripes(y, h * .075, .2, .1) * .8, step(w * .3, w * .9, x) * .5))
    return draw


def ink(kind, seed=0):
    """Tattoos of the arms: waves and scales, or rows of geometric ornament; never a holy picture. q of a limb: t = along, s = around."""
    def m(q):
        x, y = q.s, q.t
        w = fbm(st2(x, y), 16, seed, 2) - .5
        if kind == "wave":
            f = np.sin((x * 1.5 + y + .05 * np.sin(x * 60) + w * .09) * 190)
            o = step(.45, .8, f) * step(.35, .45, fbm(st2(x, y), 13, seed + 2, 2))
            sc = scatter(x, y, .030, seed, lambda a, b, k, *_: (step(.0016, .0006, np.abs(np.hypot(a, b) - .011)) + step(.0014, .0006, np.abs(np.hypot(a, b) - .006)), np.zeros(3)), .2)
            return np.clip(np.maximum(o, sum(c[0] for c in sc) * .8), 0, 1)
        g = np.zeros_like(x)
        p = .052
        v = (y / p) % 1
        r = np.floor(y / p)
        X = ((x / .046 + .5 * (r % 2)) % 1 - .5) * .046
        Y = (v - .5) * p
        g = np.maximum(g, step(.0018, .0007, np.abs(np.abs(X) + np.abs(Y) * .7 - .0165)))
        g = np.maximum(g, step(.0018, .0007, np.abs(np.abs(X) + np.abs(Y) * .7 - .0100)))
        g = np.maximum(g, step(.0045, .003, np.hypot(X, Y)))
        g = np.maximum(g, step(.012, .010, np.abs(Y)) * 0 + step(.93, .97, np.abs(2 * v - 1)))
        g = np.maximum(g, stripes(x, .0062, .3, .15) * step(.72, .78, np.abs(2 * v - 1)) * step(.93, .88, np.abs(2 * v - 1)))
        return np.clip(g, 0, 1) * (.75 + .25 * n3(q.P, 150, seed))
    return m


def folds(q, amp, along=14, around=5, seed=0, slant=0.):
    """Creases across the piece."""
    a = ridge(n3(st2(q.s * around + slant * q.t * along, q.t * along), 1, seed))
    b = ridge(n3(st2(q.s * around * 2.1 - slant * q.t * along, q.t * along * 1.9 + 4), 1, seed + 1))
    return amp * ((a ** 2.2) * .7 + (b ** 2.4) * .45 - .35)


def drape(q, amp, around=22, along=2.2, seed=0):
    """Hanging folds, along the piece."""
    a = ridge(n3(st2(q.s * around, q.t * along), 1, seed))
    return amp * (a ** 1.8 - .4)


def seam(d, w=.0011, deep=.0016):
    """A line with the distance d: (relief, mask of the thread next to it)."""
    return -deep * np.exp(-(d / w) ** 2), step(.0011, .0005, np.abs(np.abs(d) - .0045))


def plain(c, rough=.0, n=.10, f=14, layer=None):
    c = hx(c) if isinstance(c, str) else c

    def paint(q):
        return c * (1 - n / 2 + n * fbm(q.P, f, 5, 4) * 1.0 + n * .5 * (n3(q.P, 300, 3) - .5))[..., None], (fbm(q.P, 90, 7, 2) - .5) * rough
    return paint


def rope(c, pitch=.018, k=3):
    c = hx(c)

    def paint(q):
        x = (q.t / pitch + q.a / (2 * PI) * 1.0) * 1.0
        g = np.abs(np.sin(PI * x))
        return c * (.50 + .55 * g ** .6)[..., None] * (.85 + .3 * n3(q.P, (400, 400, 400), 2))[..., None], .0022 * (g ** .6 - .6)
    return paint


def weave(c, a=.011, b=.011, dark=.45, deep=.0016):
    """Bamboo strips, over and under."""
    c = hx(c)

    def paint(q):
        x, y = q.s / a, q.t / b
        k = (np.floor(x) + np.floor(y)) % 2
        fx, fy = np.abs(x % 1 - .5) * 2, np.abs(y % 1 - .5) * 2
        g = np.where(k > 0, (1 - fx ** 4) * (1 - .55 * fy ** 2), (1 - fy ** 4) * (1 - .55 * fx ** 2))
        t = n3(st2(np.floor(x) * k + 31, np.floor(y) * (1 - k)), 1.7, 3)
        return (c * (.78 + .44 * t)[..., None]) * (1 - dark + dark * g)[..., None], deep * (g - .5)
    return paint


def plan(parts, N, pad=3):
    """Rectangles for all parts in a picture of N x N: shelves, as large as fits. -> {key: (x, y, w, h)}"""
    K = {}
    for p in parts:
        k = p.share or id(p)
        a = p.cir * p.den, p.len * p.den
        K[k] = (max(a[0], K[k][0]), max(a[1], K[k][1])) if k in K else a

    def pack(sc):
        L = []
        for k, (a, b) in K.items():
            w, h = min(N * .62, max(3, a * sc)), min(N * .62, max(3, b * sc))
            L.append((k, int(round(w)) + 2 * pad, int(round(h)) + 2 * pad))
        L.sort(key=lambda r: -r[2])
        sk, o = [(0, 0, N)], {}                                    # skyline: (x, y, width)
        for k, w, h in L:
            best = None
            for i in range(len(sk)):
                x = sk[i][0]
                if x + w > N:
                    break
                y, j, left = 0, i, w
                while left > 0 and j < len(sk):
                    y = max(y, sk[j][1])
                    left -= sk[j][2]
                    j += 1
                if y + h <= N and (best is None or (y, x) < best[:2]):
                    best = (y, x)
            if best is None:
                return None
            y, x = best
            o[k] = (x + pad, y + pad, w - 2 * pad, h - 2 * pad)
            new = []
            for a, b, c in sk:
                if a < x:
                    new.append((a, b, min(c, x - a)))
                if a + c > x + w:
                    s0 = max(a, x + w)
                    new.append((s0, b, a + c - s0))
            new.append((x, y + h, w))
            sk = sorted(new)
        return o
    lo, hi = 20., 6000.
    for _ in range(18):
        m = math.sqrt(lo * hi)
        if pack(m):
            lo = m
        else:
            hi = m
    return pack(lo), lo


def bake(parts, N, pad=3, over=2):
    """Painted at twice the size, then averaged: clean edges.
    -> picture (N, N, 3) sRGB 0..1, relief (N, N) in metres, {key: rect}, {slot: mean luminance}"""
    R, sc = plan(parts, N, pad)
    N, pad, sc = N * over, pad * over, sc * over
    C, H, done, lum = np.full((N, N, 3), .35, np.float32), np.zeros((N, N), np.float32), set(), {}
    free = np.ones((N, N), bool)
    for p in parts:
        k = p.share or id(p)
        if k in done:
            continue
        done.add(k)
        x, y, w, h = (q * over for q in R[k])
        if isinstance(p, Skin):
            q = p.texels(w, h, pad)
        u = (np.arange(-pad, w + pad) + .5) / w
        t = (np.arange(-pad, h + pad) + .5) / h
        if not isinstance(p, Skin):
            u = u % 1 if p.wrap else np.clip(u, 0, 1)
            v = np.interp(np.clip(t, 0, 1), p.arc, p.V)
            q = p.q(*np.meshgrid(u, v))
        c, d = p.paint(q)
        c = np.broadcast_to(c, q.P.shape).clip(0, 1)
        d = np.broadcast_to(d, q.P.shape[:2]).astype(np.float32)
        px = max(1., sc / 180)
        if not isinstance(p, Skin) and p.wrap:                                            # where all columns meet: no spokes
            rr = np.linalg.norm(np.diff(q.P, axis=1), axis=-1).sum(1)
            kk = np.clip(rr / max(rr.max(), 1e-6) / .30, 0, 1)[:, None]
            kk = kk * kk * (3 - 2 * kk)
            c, d = c * kk[..., None] + c.mean(1, keepdims=True) * (1 - kk[..., None]), (d * kk + d.mean(1, keepdims=True) * (1 - kk)).astype(np.float32)
        if getattr(p, "hair", False):
            d, op = np.zeros_like(d), d
        cav = np.clip((ndimage.gaussian_filter(d, px * 1.6, mode="nearest") - d) / .0022, -.6, 1) + np.clip((ndimage.gaussian_filter(d, px * 5, mode="nearest") - d) / .006, -.5, 1) * .7
        c = c * (1 - .42 * np.clip(cav, 0, 1) + .10 * np.clip(-cav, 0, 1))[..., None]
        C[y - pad:y + h + pad, x - pad:x + w + pad] = c.clip(0, 1)
        H[y - pad:y + h + pad, x - pad:x + w + pad] = op if getattr(p, "hair", False) else d
        free[y - pad:y + h + pad, x - pad:x + w + pad] = False
        L = (np.clip(c, 0, 1) ** 2.2) @ np.array([.3, .6, .1])
        a = lum.setdefault(p.slot, [0, 0])
        a[0] += float(L.sum())
        a[1] += L.size
    i = ndimage.distance_transform_edt(free[::2, ::2], return_distances=False, return_indices=True)     # no foreign colour between the pieces
    i = np.repeat(np.repeat(i, 2, 1), 2, 2) * 2
    C[free], H[free] = C[i[0], i[1]][free], H[i[0], i[1]][free]
    if over > 1:
        n = N // over
        C, H = C.reshape(n, over, n, over, 3).mean((1, 3)), H.reshape(n, over, n, over).mean((1, 3))
    return C, H, R, {k: a / b for k, (a, b) in lum.items()}, sc / over


# ---------------------------------------------------------------- hands
def hand_parts(tone, sd, thin=1., glove=None, wraps=None, seed=0):
    """Palm and fingers; glove = colour of a glove without finger tips, wraps = cloth wound around the palm."""
    g = 1 if sd == "l" else -1
    o = []
    base = skinpaint(tone, seed)
    for i, (kind, rings, w) in enumerate(hands.mesh(72, thin)):
        if kind != "skin":
            continue
        R = np.array(rings, float)
        R = np.concatenate([R, R[:, :1]], 1)
        R[..., 0] *= g
        cap = R.mean(1, keepdims=True) * np.ones_like(R)
        R = np.concatenate([cap[:1], R, cap[-1:]], 0)
        n, m = R.shape[0] - 1, R.shape[1] - 1

        def f(u, v, R=R, n=n, m=m):
            return np.stack([ndimage.map_coordinates(R[..., k], [np.clip(v, 0, 1) * n, np.clip(u, 0, 1) * m], order=1) for k in range(3)], -1)
        palm = len(o) == 0

        def paint(q, palm=palm):
            col, h = base(q)
            N = q.P[..., 2] - 1.400
            if palm:
                col = mix(col, hx(tone) * [1.10, .98, .92], step(.0, -.014, N) * .6)
                h = h - .0008 * step(.5, .9, ridge(n3(q.P, (40, 90, 10), 8))) * step(0, -.01, N) + .0012 * step(.55, .9, ridge((q.P[..., 1] * 48) % 1)) * step(.004, .012, N) * step(.74, .80, np.abs(q.P[..., 0]))
                if glove or wraps:
                    c = hx(glove or wraps)
                    if wraps:
                        k = (q.t / .016 + .35 * np.sin(q.a)) % 1
                        col, h = c * (.72 + .3 * k)[..., None] * (.8 + .3 * fbm(q.P, 60, 4, 3))[..., None], .0018 + .0012 * k
                    else:
                        hole = step(.010, .007, np.abs(np.hypot(np.abs(q.P[..., 0]) - .765, q.P[..., 1] + .012) - 0)) * step(.005, .010, N)
                        col, h = mix(c * (.8 + .4 * fbm(q.P, 90, 4, 3))[..., None], col, hole), .0016 * (1 - hole)
            else:                                                     # knuckles, and a nail on top of the tip
                top = np.cos(q.a)
                v = q.v
                for k in (.44, .68):
                    h = h - .0005 * np.exp(-((v - k) / .018) ** 2) + .0004 * np.exp(-((v - k) / .05) ** 2)
                    col = mix(col, hx(tone) * [1.05, .82, .74], np.exp(-((v - k) / .035) ** 2) * .35)
                up = (q.P[..., 2] - q.P[..., 2].mean(-1, keepdims=True)) if q.P.ndim == 3 else N
                nail = step(.40, .62, up / (np.abs(up).max(-1, keepdims=True) + 1e-9)) * step(.845, .865, v) * step(.985, .965, v)
                col = mix(col, hx("#e8bfa4"), nail * .8)
                h = h + .0004 * nail
                if glove:
                    k = step(.40, .385, v)
                    col, h = mix(col, hx(glove) * (.85 + .3 * fbm(q.P, 90, 4, 2))[..., None], k), h + .0016 * k
                elif wraps:
                    k = step(.20, .18, v)
                    col, h = mix(col, hx(wraps) * .9, k), h + .0012 * k
                del top
            return col, h
        p = Part(f, (22, n * 2), paint, w_named(w, sd), "Skin", 3, 1.5, keys=n, low=.42 if palm else .32, far=.18, lift=.6, share=None if palm else f"fing_{sd}")
        o.append(p)
    return o


# ---------------------------------------------------------------- mesh
FACT = [.72, .74, .62]                             # all resolutions of the levels far, near, ultra


def _parts(L, level):
    return [p for p in L if p.lv <= level and getattr(p, "only", level) == level]


def mesh(L, level, rects, N, tree=None):
    """All parts of a level as one mesh. -> dict p, n, uv (picture), t (metres, for the weave of the material), w, layer, slot, ao, i"""
    o, base = {k: [] for k in ("p", "n", "uv", "t", "w", "layer", "slot", "ao", "i")}, 0
    for p in _parts(L, level):
        if isinstance(p, Skin):
            X, uv, F, M = p.lod(level)
            x, y, w, d = rects[p.share or id(p)]
            for k, v in (("p", X), ("n", M), ("uv", (uv * [w, d] + [x, y]) / N), ("t", uv * [p.cir, p.len]), ("w", p.w(X)), ("slot", np.full(len(X), p.slot)), ("ao", _ao_at(p, tree, X) if tree else np.ones(len(X))), ("i", F + base)):
                o[k].append(v)
            o["layer"] += [p.layer] * len(X)
            base += len(X)
            continue
        P, M, uv, V = p.grid(level)
        h, k = P.shape[:2]
        x, y, w, d = rects[p.share or id(p)]
        q = np.stack([(x + uv[..., 0] * w) / N, (y + uv[..., 1] * d) / N], -1)
        a = np.arange(h * k).reshape(h, k)
        A, B, C, D = a[:-1, :-1].ravel(), a[:-1, 1:].ravel(), a[1:, 1:].ravel(), a[1:, :-1].ravel()
        F = np.concatenate([np.stack([A, B, C], 1), np.stack([A, C, D], 1)])
        X, Y = P.reshape(-1, 3), M.reshape(-1, 3)
        c = np.cross(X[F[:, 1]] - X[F[:, 0]], X[F[:, 2]] - X[F[:, 0]])
        ar = np.linalg.norm(c, axis=1)
        keep = ar > 1e-10
        if np.sum(c * Y[F].mean(1)) < 0:
            F = F[:, ::-1]
        F = F[keep]
        o["p"].append(X)
        o["n"].append(Y)
        o["uv"].append(q.reshape(-1, 2))
        o["t"].append(np.stack([uv[..., 0] * p.cir, uv[..., 1] * p.len], -1).reshape(-1, 2))
        o["w"].append(p.w(X))
        o["layer"] += [p.layer] * len(X)
        o["slot"].append(np.full(len(X), p.slot))
        o["ao"].append(_ao(p, tree, uv, V) if tree else np.ones(len(X)))
        o["i"].append(F + base)
        base += len(X)
    o = {k: (np.concatenate(v) if k != "layer" else np.array(v)) for k, v in o.items()}
    from portrait import lift
    o["p"] = lift(o["p"], -1)
    use = np.unique(o["i"])                                     # drop what no triangle needs
    m = np.zeros(base, int)
    m[use] = np.arange(len(use))
    return {k: (m[v] if k == "i" else v[use]) for k, v in o.items()}


def _ao(p, tree, uv, V):
    """How open every place is: rays on a coarse grid of the part, shared by all levels."""
    from mathutils import Vector
    if not hasattr(p, "ao"):
        a, b = min(12, max(3, p.res[0] // 3)), min(14, max(3, p.res[1] // 2))
        U, W = np.meshgrid(np.linspace(0, 1, a + 1), np.linspace(0, 1, b + 1))
        P = p.f(U, W)
        M = normals(P, p.wrap, p.hint)
        g = np.zeros(U.shape)
        for i in np.ndindex(U.shape):
            n = M[i]
            e = unit(np.cross(n, [.3, .9, .2]))
            R = np.stack([e, np.cross(n, e), n], 1)
            s = 0.
            x = Vector(P[i] + n * .004)
            for d in _DIR:
                r = tree.ray_cast(x, Vector(R @ d), .16)
                s += 1. if r[0] is None else min(1., r[3] / .16) ** .7
            g[i] = s / len(_DIR)
        if p.wrap:
            g[:, 0] = g[:, -1] = (g[:, 0] + g[:, -1]) / 2
        p.ao = ndimage.gaussian_filter(g, .5, mode="nearest")
    a, b = p.ao.shape
    return ndimage.map_coordinates(p.ao, [V.ravel() * (a - 1), uv[..., 0].ravel() * (b - 1)], order=1, mode="nearest").clip(.15, 1)


def _ao_at(p, tree, X):
    """The same for a piece of the human: rays from its base vertices."""
    from mathutils import Vector
    if not hasattr(p, "ao"):
        P, _, _, M = p.lod(1)
        g = np.zeros(len(P))
        for i in range(len(P)):
            n = M[i]
            e = unit(np.cross(n, [.3, .9, .2]))
            R = np.stack([e, np.cross(n, e), n], 1)
            x = Vector(P[i] + n * .003)
            for d in _DIR:
                r = tree.ray_cast(x, Vector(R @ d), .16)
                g[i] += 1. if r[0] is None else min(1., r[3] / .16) ** .7
        from scipy.spatial import cKDTree
        t = cKDTree(P)
        p.ao = t, (g / len(_DIR))[t.query(P, k=6)[1]].mean(1)
    d, i = p.ao[0].query(X, k=3)
    d = 1 / (d + 1e-4)
    return ((p.ao[1][i] * d).sum(1) / d.sum(1)).clip(.15, 1)


def _rays():
    global _DIR
    i = np.arange(20) + .5
    f, t = np.arccos(1 - i / 20), PI * (1 + 5 ** .5) * i
    _DIR = np.stack([np.cos(t) * np.sin(f), np.sin(t) * np.sin(f), np.cos(f)], 1)


_rays()


def tree_of(L):
    from mathutils.bvhtree import BVHTree
    P, F, b = [], [], 0
    for p in _parts(L, 0):
        if isinstance(p, Skin):
            X, _, T, _ = p.lod(1)
            P.append(X)
            F += [tuple(t) for t in (T + b).tolist()]
            b += len(X)
            continue
        X = p.grid(0)[0]
        h, k = X.shape[:2]
        a = np.arange(h * k).reshape(h, k)
        F += (np.stack([a[:-1, :-1].ravel(), a[:-1, 1:].ravel(), a[1:, 1:].ravel(), a[1:, :-1].ravel()], 1) + b).tolist()
        P.append(X.reshape(-1, 3))
        b += h * k
    return BVHTree.FromPolygons(np.concatenate(P).tolist(), F)
