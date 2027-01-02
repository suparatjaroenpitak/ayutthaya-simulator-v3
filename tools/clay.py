"""Clay: round and living shapes sculpted as one piece instead of put together from tubes.
The way of the sculpting skills (blender-mastery 05-sculpting, image-to-sculpt, blender-sculpting), written anew for this project:
1. lumps are pressed together into one exact-enough distance field, big forms first (ball, limb, slab), with soft seams;
2. strokes raise or dent the skin: muscle, rib, fold, crease (strip), then uneven breakup in two sizes (rough);
3. the field is meshed at an even voxel, thinned to the wanted number of triangles and laid back on the field;
4. the normals come from the field itself, also on the thin far levels: a phone sees the folds of the full sculpt.
Metres, Z up, front = -Y."""
import bmesh
import numpy as np
from im3d import geo


def _v(p):
    return np.asarray(p, float)


def _rot(ax, deg):
    a, (c, s) = np.radians(deg), (np.cos(np.radians(deg)), np.sin(np.radians(deg)))  # noqa: F841
    return np.array({"X": [[1, 0, 0], [0, c, -s], [0, s, c]], "Y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "Z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[ax])


def spline(P, n=6):
    """Smooth way through the points; further columns (radii) run along."""
    P = _v(P)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for t in np.arange(n) / n:
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])


def noise(p, seed=0):
    """Smooth value noise, -1..1."""
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    def h(x, y, z):
        n = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791) ^ (seed * 2654435)
        n = (n ^ (n >> 13)) * 1274126177 & 0x7fffffff
        return ((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = np.abs(1 - a - f[:, 0]) * np.abs(1 - b - f[:, 1]) * np.abs(1 - c - f[:, 2])
                r = r + w * h(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c)
    return r


def near(lo, hi, f, off=None, k=0.):
    """f only where it matters: further away from its box a lump counts with the distance to the box, a stroke not at all."""
    lo, hi = _v(lo), _v(hi)

    def g(p):
        d = np.linalg.norm(np.maximum(np.maximum(lo - p, p - hi), 0), axis=1)
        m = d <= (k + .04 if off is None else 0)
        out = d + .0 if off is None else np.full(len(p), off)
        if m.any():
            out[m] = f(p[m])
        return out
    return g


class Clay:
    def __init__(s):
        s.ops = []

    # -- lumps: k = softness of the seam in metres; cut=True takes the lump away
    def add(s, f, k=.05, cut=False):
        s.ops.append(("cut" if cut else "add", f, k))
        return s

    def ball(s, c, r, k=.05, rot=(), cut=False, both=False):
        c, r, M = _v(c), _v(r) * np.ones(3), np.eye(3)
        for ax, d in rot:
            M = _rot(ax, d) @ M

        def f(p):
            q = (p - c) @ M
            a, b = np.linalg.norm(q / r, axis=1), np.linalg.norm(q / r ** 2, axis=1)
            return a * (a - 1) / np.maximum(b, 1e-9)
        s.add(near(c - r.max(), c + r.max(), f, k=k), k, cut)
        return s.ball(c * (-1, 1, 1), r, k, [(ax, d if ax == "X" else -d) for ax, d in rot], cut) if both else s

    def limb(s, P, k=.05, flat=1., n=5, both=False, cut=False):
        """P: (x, y, z, radius) along a limb. flat < 1: thinner across X."""
        Q = spline(P, n) if len(P) > 2 else _v(P)

        def f(p):
            d = np.full(len(p), 1e9)
            for a, b in zip(Q, Q[1:]):
                e = b[:3] - a[:3]
                w = p - a[:3]
                t = np.clip(w @ e / max(e @ e, 1e-12), 0, 1)
                w = w - t[:, None] * e
                w[:, 0] /= flat
                d = np.minimum(d, np.linalg.norm(w, axis=1) - (a[3] + (b[3] - a[3]) * t))
            return d * min(1, flat ** .5)
        s.add(near(Q[:, :3].min(0) - Q[:, 3].max() * max(1, flat), Q[:, :3].max(0) + Q[:, 3].max() * max(1, flat), f, k=k), k, cut)
        return s.limb(_v(P) * (-1, 1, 1, 1), k, flat, n, cut=cut) if both else s

    def slab(s, c, h, r=.01, k=.03, rot=(), cut=False):
        """Box of half sizes h with round edges r."""
        c, h, M = _v(c), _v(h), np.eye(3)
        for ax, d in rot:
            M = _rot(ax, d) @ M

        def f(p):
            q = np.abs((p - c) @ M) - h + r
            return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
        return s.add(f, k, cut)

    # -- strokes on the skin
    def strip(s, P, w, h, n=6, both=False):
        """A stroke along the points: h > 0 raises a strip of clay, h < 0 presses a crease; it fades out at both ends."""
        Q = spline(P, n) if len(P) > 2 else _v(P)
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q[:, :3], axis=0), axis=1))]

        def f(p):
            d, up, lo = np.full(len(p), 1e9), 0, 1e-300
            for i, (a, b) in enumerate(zip(Q, Q[1:])):
                e = b[:3] - a[:3]
                t = np.clip((p - a[:3]) @ e / max(e @ e, 1e-12), 0, 1)
                q = np.linalg.norm(p - a[:3] - t[:, None] * e, axis=1)
                d, g = np.minimum(d, q), np.exp(-3 * (q / w) ** 2)                          # no jump where the nearest piece changes
                up, lo = up + g * np.sin(np.pi * (L[i] + t * (L[i + 1] - L[i])) / L[-1]), lo + g
            return -h * 1.15 * np.exp(-(d / w) ** 2) * up / lo
        s.ops.append(("skin", near(Q[:, :3].min(0) - 2.6 * w, Q[:, :3].max(0) + 2.6 * w, f, 0.), 0))
        return s.strip(_v(P) * (-1, 1, 1), w, h, n) if both else s

    def rough(s, size, h, seed=1, stretch=(1, 1, 1), where=None):
        q = _v(stretch) / size
        s.ops.append(("skin", lambda p: h * noise(p * q + 31.7, seed) * (1 if where is None else where(p)), 0))
        return s

    def skin(s, f):
        s.ops.append(("skin", f, 0))
        return s

    def __call__(s, p):
        p = np.asarray(p, float)
        d = np.full(len(p), 1e3)
        for op, f, k in s.ops:
            e = f(p)
            if op == "skin":
                d = d + np.where(np.abs(d) < .3, e, 0)
                continue
            if op == "cut":
                d, e = -d, e
            h = np.maximum(k - np.abs(d - e), 0) / max(k, 1e-9)
            d = np.minimum(d, e) - h * h * k / 4
            d = -d if op == "cut" else d
        return d

    def normal(s, p, e=.004):
        g = np.stack([s(p + e * u) - s(p - e * u) for u in np.eye(3)], 1)
        return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)

    def onto(s, p, n=4, most=.03):
        for _ in range(n):
            p = p - s.normal(p) * np.clip(s(p), -most, most)[:, None]
        return p

    def mesh(s, lo, hi, voxel):
        """Surface nets: one point in every cell that the skin crosses, one quad across every crossed edge. Only blocks near the skin are measured."""
        lo, B = _v(lo) - 2 * voxel, 6
        nb = np.ceil((_v(hi) + 2 * voxel - lo) / voxel / B).astype(int)
        N = nb * B + 1
        c = (np.stack(np.meshgrid(*[np.arange(q) for q in nb], indexing="ij"), -1).reshape(-1, 3) + .5) * B * voxel + lo
        near = (np.abs(s(c)) < B * voxel * 1.25).reshape(nb)
        fine = np.zeros(N, bool)
        for i, j, k in np.argwhere(near):
            fine[i * B:i * B + B + 1, j * B:j * B + B + 1, k * B:k * B + B + 1] = True
        D, at = np.full(N, 1e3), np.argwhere(fine)
        D[fine] = s(at * voxel + lo)
        ok = fine[:-1, :-1, :-1].copy()
        S, W, C = 0, np.zeros(N - 1), np.zeros((*(N - 1), 3))
        cor = [(a, b, c_) for a in (0, 1) for b in (0, 1) for c_ in (0, 1)]
        V = {q: D[q[0]:N[0] - 1 + q[0], q[1]:N[1] - 1 + q[1], q[2]:N[2] - 1 + q[2]] for q in cor}
        for q in cor:
            ok &= V[q] < 999
            S = S + (V[q] < 0)
        ok &= (S > 0) & (S < 8)
        for q in cor:
            for ax in range(3):
                if q[ax]:
                    continue
                r = tuple(v + (i == ax) for i, v in enumerate(q))
                x = ok & ((V[q] < 0) != (V[r] < 0))
                t = V[q][x] / (V[q][x] - V[r][x])
                o = np.tile(_v(q), (len(t), 1))
                o[:, ax] += t
                C[x] += o
                W[x] += 1
        no = np.full(ok.shape, -1)
        no[ok] = np.arange(ok.sum())
        P = (np.argwhere(ok) + C[ok] / W[ok][:, None]) * voxel + lo
        F = []
        for ax in range(3):
            u, v = (ax + 1) % 3, (ax + 2) % 3
            a, b = D.take(range(N[ax] - 1), ax), D.take(range(1, N[ax]), ax)
            x = np.argwhere(((a < 0) != (b < 0)) & (a < 999) & (b < 999))
            x = x[(x[:, u] > 0) & (x[:, v] > 0) & (x[:, u] < N[u] - 1) & (x[:, v] < N[v] - 1)]
            eu, ev = np.eye(3, dtype=int)[[u, v]]
            q = np.stack([no[tuple((x - o).T)] for o in (eu + ev, ev, 0 * eu, eu)], 1)
            turn = a[tuple(x.T)] > 0
            q[turn] = q[turn][:, ::-1]
            F.append(q[(q >= 0).all(1)])
        return s.onto(P, 2, voxel), np.vstack(F)

    def geos(s, lo, hi, voxel, tris, mat, dye=None):
        """-> [part]. dye(points) -> how much of the colour stays, per point (linear; 1 = all of it)."""
        import pack
        P, F = s.mesh(lo, hi, voxel)
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in P]
        for f in F:
            if len(set(f)) == 4:
                try:
                    bm.faces.new([vs[i] for i in f])
                except ValueError:
                    pass
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        if len(bm.faces) > tris:
            pack.decimate(bm, tris / len(bm.faces), False)
        bm.verts.ensure_lookup_table()
        q = s.onto(np.array([v.co for v in bm.verts]), 3, voxel)
        for v, c in zip(bm.verts, q):
            v.co = c
        bm.faces.ensure_lookup_table()
        g = geo.Geo(bm, mat)
        e = max(.003, .30 * (sum(f.calc_area() for f in bm.faces) / len(bm.faces)) ** .5)      # few triangles: each corner speaks for the skin around it
        g.smooth, g.field = 80, lambda p: s.normal(p, e)
        if dye:
            g.dye = dye
        return [g]


def soft(d, w):
    """1 where d < 0, 0 where d > w, soft between."""
    t = np.clip(d / w, 0, 1)
    return 1 - t * t * (3 - 2 * t)


# ---------------------------------------------------------------- the models

HIDE = "Leather#d8d0cc"


def buffalo(hd, lie=False):
    """Thai swamp buffalo: deep barrel, spine ridge over the withers, hip bones, short strong legs, pale stockings and throat stripe, flat crescent horns."""
    dz = -.50 if lie else 0.
    c = Clay()
    z = lambda v: v + dz  # noqa: E731
    # big forms
    c.ball((0, -.02, z(.93)), (.40, .80, .415), .12).ball((0, -.58, z(.96)), (.335, .42, .41), .14).ball((0, .62, z(1.0)), (.34, .44, .36), .14)
    c.ball((0, .10, z(.80)), (.385, .62, .32), .12)                                            # belly
    c.limb([(0, -.95, z(1.22), .05), (0, -.55, z(1.33), .07), (0, 0, z(1.27), .06), (0, .5, z(1.29), .07), (0, .92, z(1.13), .05)], .16)          # spine
    c.ball((.21, .52, z(1.24)), (.10, .12, .07), .10, both=True).ball((.15, .93, z(1.06)), (.08, .10, .09), .10, both=True)          # hip bones, pin bones
    c.ball((.25, -.62, z(.95)), (.13, .25, .33), .12, [("X", -14)], both=True)                  # shoulders
    c.ball((.23, .66, z(.90)), (.15, .29, .32), .12, [("X", 12)], both=True)                    # thighs
    # neck and head
    if lie:
        N, hy, hz, pitch = [(0, -.78, z(1.10), .29), (0, -1.03, z(1.17), .210), (0, -1.25, z(1.24), .158)], -1.38, z(1.24), 26
    else:
        N, hy, hz, pitch = [(0, -.78, 1.06, .30), (0, -1.04, .98, .215), (0, -1.26, .90, .160)], -1.36, .82, 50
    c.limb(N, .14, .78)
    c.limb([(0, -.86, z(.76), .07), (0, N[1][1], N[1][2] - .20, .055), (0, N[2][1] + .02, N[2][2] - .13, .05)], .12, .55)          # dewlap
    M = _rot("X", pitch)
    H = lambda x, y, w: tuple(M @ _v((x, y, w)) + (0, hy, hz))  # noqa: E731   the head lies along -Y, its crown up
    L = lambda P: [(*H(*p[:3]), p[3]) for p in P]  # noqa: E731
    c.limb(L([(0, .07, .03, .140), (0, -.10, .03, .142), (0, -.28, .0, .104), (0, -.42, -.025, .100), (0, -.475, -.03, .098)]), .05, 1.06)
    c.limb(L([(0, .03, -.12, .085), (0, -.20, -.115, .070), (0, -.42, -.090, .062)]), .05, 1.1)        # jaw
    c.ball(H(0, .06, .095), (.125, .09, .06), .06, [("X", pitch)])                             # poll between the horns
    c.ball(H(.118, -.085, .075), (.036, .060, .034), .04, [("X", pitch)], both=True)           # brows
    c.ball(H(.105, .02, -.055), (.055, .12, .105), .05, [("X", pitch)], both=True)                 # cheeks
    c.ball(H(.064, -.50, .015), (.050, .050, .048), .04, [("X", pitch)], both=True)               # wings of the nose
    c.ball(H(.064, -.558, .018), (.022, .030, .020), .012, [("X", pitch)], cut=True, both=True)          # nostrils
    c.strip([H(.118, -.32, -.085), H(.100, -.47, -.080), H(0, -.575, -.078)], .012, -.020, both=True)          # mouth
    c.strip([H(.06, -.12, .125), H(.045, -.28, .085), H(.04, -.40, .055)], .03, .007, both=True)          # bridge of the nose
    c.limb(L([(.10, .065, .03, .035), (.19, .10, .0, .058), (.29, .13, -.05, .046), (.345, .14, -.085, .018)]), .03, 1, both=True)          # ears
    c.ball(H(.235, .075, -.015), (.095, .035, .032), .02, [("X", pitch), ("Y", 24)], cut=True, both=True)          # their hollow
    # legs
    R_ = [] if hd else None  # noqa: F841
    if lie:
        F_ = [(.24, -.62, .36, .135), (.30, -.86, .15, .085), (.31, -.97, .105, .075), (.27, -.76, .062, .05), (.24, -.60, .055, .046), (.235, -.50, .055, .052)]
        B_ = [(.27, .66, .34, .17), (.40, .34, .16, .105), (.43, .44, .085, .07), (.45, .66, .07, .052), (.43, .36, .055, .044), (.42, .22, .055, .05)]
    else:
        F_ = [(.20, -.66, .78, .135), (.205, -.68, .56, .088), (.205, -.685, .42, .070), (.205, -.675, .26, .050), (.205, -.685, .13, .056), (.205, -.705, .075, .058)]
        B_ = [(.20, .64, .80, .17), (.21, .60, .62, .115), (.21, .745, .44, .066), (.21, .725, .26, .050), (.21, .70, .13, .056), (.21, .675, .075, .058)]
    for P in (F_, B_):
        c.limb(P, .08, both=True)
        q = _v(P[2])
        if not lie:
            c.ball(q[:3] + (0, -.02 if P is F_ else .035, .01), (.058, .055, .068), .04, both=True)          # knee, hock
            x, y = P[-1][0], P[-1][1]
            c.limb([(x, y - .005, .085, .060), (x, y - .025, .035, .074)], .02, .92, both=True)           # hoof
            c.slab((x, y - .09, .03), (.0055, .06, .07), .003, .008, cut=True).slab((-x, y - .09, .03), (.0055, .06, .07), .003, .008, cut=True)
            c.ball((x + .035, y + .065, .11), (.016, .018, .024), .012, both=True).ball((x - .035, y + .065, .11), (.016, .018, .024), .012, both=True)
        else:
            x, y = P[-1][0], P[-1][1]
            c.limb([(x, y, .055, .052), (x, y + (.085 if P is F_ else -.085), .052, .060)], .02, both=True)
    if not lie:
        c.slab((0, 0, -.1), (2, 3, .1), .001, .004, cut=True)                                  # stands flat
    c.limb([(0, 1.02, z(1.10), .045), (0, 1.11, z(.98), .030), (.02, 1.13, z(.72), .020), (.03, 1.10, z(.50) if not lie else .18, .018)], .04, both=False)
    c.ball((.03, 1.09, z(.42) if not lie else .13), (.032, .036, .10 if not lie else .07), .03)
    # skin: ribs, folds of the neck, flank, shoulder line
    for i in range(7):
        y = -.34 + i * .125
        c.strip([(.20, y + .02, z(1.24)), (.37, y + .03, z(1.02)), (.37, y - .02, z(.72))], .030, .0085 + .003 * (i > 2), both=True)
    for i in range(5):
        t = .18 + i * .17
        a = _v(N[0]) * (1 - t) + _v(N[2]) * t
        c.strip([(.07, a[1] + .05, a[2] + .22 - .1 * t), (.24 - .09 * t, a[1] - .02, a[2] + .02), (.10, a[1] - .05, a[2] - .24 + .1 * t)], .016, -.011, both=True)
    c.strip([(.30, .36, z(1.16)), (.37, .34, z(.94)), (.30, .42, z(.68))], .07, -.030, both=True)          # flank hollow
    c.strip([(.22, -.38, z(1.22)), (.37, -.36, z(.98)), (.33, -.42, z(.70))], .035, -.014, both=True)          # behind the shoulder
    c.strip([(.30, -.60, z(1.20)), (.385, -.66, z(.98)), (.34, -.70, z(.80))], .04, .010, both=True)          # shoulder blade
    c.strip([(.30, .50, z(1.10)), (.39, .58, z(.92)), (.33, .52, z(.72))], .03, -.010, both=True)
    c.rough(.16, .010, 3).rough(.045, .0035, 5, (1, .5, 1))
    # horns: a flat crescent out of the poll, out, back and in again; ridged to half its length
    h = Clay()
    W = [(.09, .075, .10, .052), (.24, .13, .115, .050), (.42, .25, .13, .044), (.53, .44, .17, .036), (.53, .64, .23, .026), (.45, .80, .29, .012)]
    X = H
    if not lie:
        Q = [(*H(*(p[:3] * _v((1, .72, 1)) + (0, 0, 0))), p[3]) for p in map(_v, W)]
        Q = [(x, y, v + .10 * i / 5 * i, r) for i, (x, y, v, r) in enumerate(Q)] if False else [(a[0], hy + .03 + a[1] * .95, hz + .085 + a[2] * .85 - .05, a[3]) for a in W]
    else:
        Q = [(*X(*p[:3]), p[3]) for p in W]
    h.limb(Q, .02, n=8, both=True)
    S_ = spline(Q, 8)
    for i in range(3, 27, 2):
        a = S_[i][:3]
        d = S_[i + 1][:3] - a
        u = np.cross(d, (0, 0, 1.))
        u = u / np.linalg.norm(u) * S_[i][3]
        h.strip([a - u * 1.1 + (0, 0, .7 * S_[i][3]), a + (0, 0, 1.05 * S_[i][3]), a + u * 1.1 + (0, 0, .7 * S_[i][3])], .0065, -.0045 * (1 - i / 34), 3, both=True)

    mz = _v(H(0, -.53, -.02))

    def dye(p):
        """Slate hide; dusty back; dark muzzle, hooves and tassel; pale stockings and two pale stripes across the throat."""
        x, y, v = p.T
        t = .62 + .10 * noise(p * 5, 2) + .10 * soft(z(1.15) - v, .25) - .10 * soft(v - z(.62), .2)
        pale = np.zeros(len(p))
        if not lie:
            pale = soft(v - .30 - .05 * noise(p * 14, 3), .16) * soft(.09 - np.abs(x), .03) * soft(y - .95, .05)
        for a, w in ((.34, .035), (.70, .030)):
            q = _v(N[0]) * (1 - a) + _v(N[2]) * a
            pale = np.maximum(pale, soft(np.abs(y - q[1] - .55 * np.abs(x)) - w, .03) * soft(v - q[2] + .10, .05) * soft(y + .78, .05) * soft(z(.55) - v, .05))
        t = t + (1.45 - t) * pale
        dark = np.maximum(soft(np.linalg.norm(p - mz, axis=1) - .075, .06), soft(v - (.06 if not lie else -1), .02))
        dark = np.maximum(dark, soft(1.05 - y, .02) * soft(v - (z(.52) if not lie else .17), .04))
        t = t * (1 - dark) + .22 * dark
        return np.stack([t, t * (.965 + .03 * pale), t * (.92 + .05 * pale)], 1)
    lo, hi = (-.62, -2.1, -.02), (.62, 1.25, 1.55)
    o = c.geos(lo, hi, .0095 if hd else .016, 42000 if hd else 3400, HIDE, dye)
    o += h.geos((-.68, -1.7, 0), (.68, -.3, 1.6), .006 if hd else .009, 9000 if hd else 460, "Plastic#6b6258")
    for s in (-1, 1):
        e = geo.sphere(.024, 16 if hd else 8, 10 if hd else 6, "Plastic#0c0a0a").move(*H(s * .143, -.115, .035))
        e.smooth = 80
        o.append(e)
    return o


def egret(hd):
    """White egret that stands in the paddy: S-shaped neck, folded wings with their feather edges, bent knees, long toes."""
    w, k_, y_ = "Plastic#f7f6f1", "Plastic#1e1e1c", "Plastic#e2a81f"
    c = Clay()
    c.ball((0, .02, .435), (.056, .150, .068), .03, [("X", -20)]).ball((0, -.085, .465), (.040, .065, .058), .04)
    c.limb([(0, -.115, .475, .036), (0, -.165, .515, .024), (0, -.165, .575, .0165), (0, -.125, .635, .0145), (0, -.120, .695, .0145), (0, -.155, .745, .0165), (0, -.19, .768, .019)], .03)
    c.ball((0, -.205, .770), (.0205, .037, .0205), .015, [("X", 6)])
    c.ball((.046, .055, .432), (.021, .175, .052), .012, [("X", -24), ("Z", -4)], both=True)           # wings
    c.limb([(0, .12, .385, .026), (0, .20, .345, .018), (0, .265, .318, .007)], .03, 1.5)
    for i in range(4 if hd else 0):
        c.strip([(.062 - .004 * i, .00 + .035 * i, .475 - .022 * i), (.060, .09 + .02 * i, .425 - .016 * i), (.040, .185 + .008 * i, .365 - .010 * i)], .0080, -.0022, both=True)
    c.strip([(.020, -.13, .44), (.012, -.145, .40), (0, -.135, .365)], .012, .005, both=True)          # plumes of the breast
    c.limb([(.026, .01, .385, .022), (.027, .0, .335, .011)], .02, both=True)                 # thighs
    o = c.geos((-.09, -.28, .28), (.09, .30, .81), .0032 if hd else .0055, 9000 if hd else 620, w)
    sg = 8 if hd else 4
    for s in (-1, 1):
        x = s * .027
        g = [geo.sweep([(x, 0, .345), (x, .016, .19), (x, .018, .175), (x, -.002, .012)], .0052, sg, k_, taper=lambda t: 1.15 - .35 * t + .45 * np.exp(-((t - .5) / .05) ** 2))]
        g += [geo.sweep([(x, 0, .008), (x + .045 * np.sin(a), -.045 * np.cos(a), .009), (x + .075 * np.sin(a), -.075 * np.cos(a), .003)], .0036, 4, k_, taper=lambda t: 1 - .55 * t) for a in (-.5, 0, .5, 3.14)]
        g += [geo.sphere(.0042, 8 if hd else 5, 6 if hd else 4, "Plastic#1a1408").move(s * .0185, -.222, .776)]
        o += g
    o.append(geo.sweep([(0, -.232, .771), (0, -.28, .766), (0, -.335, .755)], .0095, 8 if hd else 5, y_, taper=lambda t: 1 - .86 * t))
    for g in o:
        g.smooth = 80
    return o


def sack(hd, tint="#efe6cf"):
    """Full rice sack, tied at the neck: weight has sunk down, cloth runs in folds from the string, ears of the seam stick out below."""
    c = Clay()
    c.slab((0, 0, .175), (.245, .165, .172), .13, .05).ball((0, 0, .40), (.225, .155, .20), .12).ball((0, 0, .24), (.262, .190, .19), .08)
    c.limb([(-.07, 0, .575, .040), (.07, 0, .575, .040)], .10)
    c.limb([(-.155, 0, .70, .016), (-.07, .008, .685, .020), (.07, -.008, .69, .020), (.155, 0, .705, .016)], .05, n=4).slab((0, 0, .64), (.095, .030, .05), .025, .03)
    c.ball((.225, 0, .035), (.055, .05, .04), .05, both=True)
    for i in range(22 if hd else 11):
        a = i * 2 * np.pi / (22 if hd else 11) + .2 * np.sin(i * 5)
        x, y, L = np.cos(a), np.sin(a), .30 - .07 * ((i * 7) % 4)
        c.strip([(.085 * x, .038 * y, .605), (.15 * x, .09 * y, .56), (.235 * x, .165 * y, .56 - L * .45), (.262 * x, .188 * y, .56 - L)], .016 if hd else .024, -.012 if hd else -.015)
        c.strip([(.10 * x, .036 * y, .625), (.15 * x, .032 * y, .715)], .010, -.007)
    for a, z0, z1 in ((-.5, .18, .12), (.9, .15, .20), (2.3, .22, .13), (3.9, .14, .19), (5.1, .2, .15)):          # creases where it sags
        c.strip([(.25 * np.cos(a - .35), .18 * np.sin(a - .35), z0), (.27 * np.cos(a), .195 * np.sin(a), (z0 + z1) / 2 - .02), (.25 * np.cos(a + .35), .18 * np.sin(a + .35), z1)], .018, -.010)
    c.rough(.11, .012, 2).rough(.035, .004, 6)
    c.slab((0, 0, -.1), (1, 1, .1), .001, .01, cut=True)
    o = c.geos((-.32, -.25, -.01), (.32, .25, .78), .0055 if hd else .011, 11000 if hd else 620, "Fabric" + tint)
    o.append(geo.sweep([(.108 * np.cos(a), .050 * np.sin(a), .622 + .004 * np.sin(3 * a)) for a in np.arange(12) * np.pi / 6], .008, 6 if hd else 4, "Fabric#a8763f", closed=True))
    o[-1].smooth = 80
    return o


def straw(at, out, n, L, w, mat, r, hang=.9, puff=(0, 0, .6)):
    """Single straws that stick out of a bundle. at(r) -> point, out(p) -> direction."""
    import ultra
    V, F, U = [], [], []
    for _ in range(n):
        p = _v(at(r))
        d = _v(out(p)) + r.normal(0, .35, 3)
        d /= np.linalg.norm(d)
        s = np.cross(d, r.normal(0, 1, 3))
        s /= np.linalg.norm(s) + 1e-9
        q, o = L * r.uniform(.5, 1.2), len(V)
        V += [tuple(p - s * w), tuple(p + s * w), tuple(p + d * q * .6 + s * w * .8 - _v((0, 0, hang * q * .15))), tuple(p + d * q * .6 - s * w * .8 - _v((0, 0, hang * q * .15))), tuple(p + d * q - _v((0, 0, hang * q * .45)))]
        F += [(o, o + 1, o + 2, o + 3), (o + 3, o + 2, o + 4)]
        U += [((0, 0), (.05, 0), (.05, .3), (0, .3)), ((0, .3), (.05, .3), (.02, .5))]
    return ultra.mesh(V, F, U, mat, fine=True, puff=puff, near=True)


def haystack(hd):
    """Rice straw heaped around a pole and combed down by the rain: sagging courses, a dented foot, a pole with a twist of straw on top."""
    r = np.random.default_rng(5)
    m = "Straw#f3e6c4"
    c = Clay()
    prof = [(1.52, .0), (1.66, .28), (1.64, .62), (1.44, 1.05), (1.12, 1.52), (.72, 1.95), (.34, 2.28), (.10, 2.46)]
    R_, Z_ = np.array(prof).T
    def body(p):
        q = np.hypot(p[:, 0], p[:, 1])
        a = np.arctan2(p[:, 1], p[:, 0])
        k = 1 + .045 * np.sin(2 * a + .6) + .03 * np.sin(5 * a + p[:, 2])
        return (q / k - np.interp(p[:, 2], Z_, R_, 1.52, -.15)) * .72
    c.add(body, .05)
    for i, (z, h) in enumerate(((.55, .06), (1.05, .06), (1.5, .05), (1.92, .04))):              # courses laid over each other
        c.skin(lambda p, z=z, h=h, i=i: (lambda t: -h * np.where(t > 0, np.exp(-t / .22), np.exp(-(t / .035) ** 2)))(p[:, 2] - z - .05 * np.sin(3 * np.arctan2(p[:, 1], p[:, 0]) + i * 2)))
    c.skin(lambda p: .016 * noise(np.stack([np.arctan2(p[:, 1], p[:, 0]) * 9, p[:, 2] * 1.4, 0 * p[:, 0]], 1), 4))          # combed strands
    c.rough(.5, .06, 8).rough(.17, .025, 9)
    c.limb([(0, 0, 2.2, .07), (.01, 0, 2.52, .05)], .2)
    c.slab((0, 0, -.2), (4, 4, .2), .001, .01, cut=True)
    o = c.geos((-1.9, -1.9, -.02), (1.9, 1.9, 2.62), .032 if hd else .065, 16000 if hd else 760, m)
    o.append(geo.cylinder(.035, .55, 10 if hd else 5, .004 if hd else 0, 1, "Wood").move(0, 0, 2.15))

    def at(r):
        a, z = r.uniform(0, 6.283), r.choice([r.uniform(.02, 2.2), .55, 1.05, 1.5, 1.92])
        q = np.interp(z, Z_, R_) + .02
        return c.onto(_v([(q * np.cos(a), q * np.sin(a), z)]), 4, .1)[0]
    o.append(straw(at, lambda p: (p[0] * .55, p[1] * .55, -.75), 1500 if hd else 90, .34, .006 if hd else .016, "Straw#fff3d4", r))
    return o


def scarecrow(hd):
    """Old farmer's shirt stuffed with straw on a bamboo cross, a sackcloth head, a palm leaf hat."""
    r = np.random.default_rng(3)
    sh, c = "Fabric#3a6ea5", Clay()
    c.ball((0, 0, 1.16), (.215, .135, .30), .08).slab((0, 0, .90), (.23, .125, .16), .09, .12).ball((0, 0, 1.36), (.20, .10, .10), .08)
    c.limb([(.14, 0, 1.38, .085), (.34, .0, 1.345, .082), (.52, .005, 1.335, .080), (.655, .0, 1.335, .092)], .07, both=True)
    c.ball((.69, 0, 1.335), (.03, .07, .07), .02, cut=True, both=True)
    c.ball((0, 0, .715), (.22, .115, .06), .03, cut=True)
    c.limb([(-.07, -.03, 1.462, .03), (0, -.085, 1.43, .03), (.07, -.03, 1.462, .03), (.06, .05, 1.48, .03), (-.06, .05, 1.48, .03), (-.07, -.03, 1.462, .03)], .03)          # collar
    for s in (-1, 1):
        for i, x in enumerate((.20, .28, .37, .47, .56)):                                         # sleeve rings
            c.strip([(s * x, -.085, 1.40), (s * (x + .03), -.10, 1.34), (s * (x - .01), -.06, 1.27)], .019, -.024 + .003 * i)
        c.strip([(s * .13, -.10, 1.42), (s * .17, -.13, 1.25), (s * .11, -.14, 1.05)], .026, -.030)
        c.strip([(s * .19, -.07, 1.28), (s * .225, -.06, 1.05), (s * .20, -.08, .78)], .028, -.032)
        c.strip([(s * .08, .10, 1.38), (s * .14, .13, 1.15), (s * .10, .12, .80)], .03, -.032)
    for x, a in ((-.13, .03), (-.05, -.02), (.06, .03), (.14, -.02)):                            # the hem hangs in pipes
        c.strip([(x, -.135, 1.02), (x + a, -.14, .88), (x + a * 1.4, -.12, .74)], .022, -.034).strip([(x + .03, .135, 1.02), (x - a, .13, .74)], .022, -.030)
    c.strip([(0, -.15, 1.44), (.006, -.15, 1.1), (0, -.14, .74)], .009, .007)                   # button border
    c.rough(.10, .012, 4)
    o = c.geos((-.75, -.25, .68), (.75, .25, 1.56), .0075 if hd else .014, 16000 if hd else 1300, sh)
    h = Clay()
    h.ball((0, 0, 1.685), (.115, .118, .135), .03).ball((0, -.05, 1.63), (.085, .08, .07), .05).limb([(0, 0, 1.55, .055), (0, 0, 1.50, .075)], .035)
    h.ball((0, -.122, 1.668), (.016, .020, .022), .02)
    for a in np.arange(9) * .7:
        h.strip([(.062 * np.cos(a), .062 * np.sin(a), 1.535), (.10 * np.cos(a), .10 * np.sin(a), 1.61)], .012, -.009)
    h.strip([(-.055, -.10, 1.612), (0, -.125, 1.597), (.055, -.10, 1.614)], .007, -.006).rough(.06, .008, 3)
    o += h.geos((-.16, -.18, 1.44), (.16, .16, 1.86), .005 if hd else .011, 5000 if hd else 420, "Fabric#d8bf8c")
    sg = 10 if hd else 5
    o += [geo.sphere(.014, 8, 6, "Plastic#1a1512", .4).rot("X", 90).move(s * .042, -.108, 1.70) for s in (-1, 1)]
    o += [geo.cylinder(.030, 1.52, sg, 0, 1, "Wood"), geo.cylinder(.024, 1.56, sg, 0, 1, "Wood").rot("Y", 90).move(-.78, 0, 1.35)]
    o += [geo.sweep([(.066 * np.cos(a), .066 * np.sin(a), 1.545) for a in np.arange(10) * np.pi / 5], .008, 5, "Fabric#8c3b2a", closed=True)]
    o += [geo.lathe([(0, .155), (.045, .15), (.13, .095), (.30, .0), (.305, -.012), (.29, -.01), (.12, .078), (0, .12)], 40 if hd else 16, "Straw").move(0, 0, 1.755)]
    k = 90 if hd else 16
    for s in (-1, 1):
        o.append(straw(lambda r, s=s: (s * .65, r.normal(0, .035), 1.335 + r.normal(0, .035)), lambda p, s=s: (s, p[1] * 8, (p[2] - 1.335) * 8), k, .17, .003 if hd else .007, "Straw#f0d898", r))
    o.append(straw(lambda r: (.17 * r.uniform(-1, 1), .07 * r.uniform(-1, 1), .76), lambda p: (p[0] * 3, p[1] * 4, -1), k * 2, .18, .003 if hd else .008, "Straw#f0d898", r))
    o.append(straw(lambda r: (r.normal(0, .05), r.normal(0, .05), 1.47), lambda p: (p[0] * 14, p[1] * 14, .5), k, .10, .003 if hd else .006, "Straw#f0d898", r))
    for g in o:
        g.smooth = 80
    return o


def trunk(hd, top, r, tips, seed=1, roots=6, flute=1.):
    """Bole, root flares and the first boughs in one piece: the boughs grow out of the wood instead of sticking in it. tips: [(x, y, z)]."""
    g = np.random.default_rng(seed)
    c = Clay()
    c.limb([(0, 0, -.35, r * 1.28), (.02 * top, 0, top * .28, r * 1.02), (.04 * top, .01 * top, top * .62, r * .88), (0, 0, top, r * .78)], r * .5)
    for i in range(roots):
        a, L = i * 6.283 / roots + g.uniform(-.3, .3), r * g.uniform(2.1, 3.0)
        x, y = np.cos(a), np.sin(a)
        c.limb([(x * r * .55, y * r * .55, top * .17, r * .30), (x * r * 1.15, y * r * 1.15, top * .05, r * .34), (x * L, y * L, -.06 - r * .25, r * .20)], r * .55)
        c.strip([(x * r * .9, y * r * .9, top * .10), (x * r * 1.02, y * r * 1.02, top * .40), (x * r * .85 + .04 * top, y * r * .85, top * .75)], r * .30, r * .10 * flute)
        b = a + 3.1416 / roots
        c.strip([(np.cos(b) * r * 1.1, np.sin(b) * r * 1.1, 0), (np.cos(b) * r * .95, np.sin(b) * r * .95, top * .45)], r * .18, -r * .10 * flute)
    for i, t in enumerate(tips):
        t = _v(t)
        m = _v((0, 0, top)) * .5 + t * .5 - (0, 0, .10 * np.linalg.norm(t[:2]))
        c.limb([(0, 0, top * .78, r * .66), (*m, r * .42), (*t, r * .12)], r * .55)
    c.ball((0, 0, top * .93), (r * .85, r * .85, top * .12), r * .7)
    for _ in range(3):                                                                          # knots
        a, z = g.uniform(0, 6.283), g.uniform(.3, .75) * top
        c.ball((.9 * r * np.cos(a) + .03 * top, .9 * r * np.sin(a), z), r * .22, r * .3)
    c.rough(r * .9, r * .09, seed, (1, 1, .35)).rough(r * .28, r * .035, seed + 3, (1, 1, .22))
    T = _v([(0, 0, top), *tips])
    lo, hi = np.minimum(T.min(0), -r * 3) - r, np.maximum(T.max(0), r * 3) + r
    lo[2] = -.30
    return c.geos(lo, hi, r * (.14 if hd else .28), 9000 if hd else 420 if r > .2 else 130, "Bark")
