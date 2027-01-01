"""Heads, hands and feet of the people: the human of anatomy.py painted with what the reference picture shows (image-reference-analyzer, texture-workflow).
The picture is projected through the 468 landmarks; its light is taken out, the side that is turned away comes from the other half, and pores are added."""
import io

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

import anatomy
import hands
from folk import C0, PI, Head, Part, Skin, ball, fbm, gs_ as gs, hx, mix, n3, only, plain, skinpaint, step, sweep, unit

UP, LO, HI = .0165, 1.495, 1.555                  # the head is built a little higher (hats and hair were drawn for that) and comes down again at the end
MARKS = dict(cheek=(50, 280, 205, 425, 117, 346, 36, 266), top=10, chin=152)


def lift(P, k=1):
    """k = 1: where the head is drawn, k = -1: back to the skeleton."""
    P = np.array(P, float)
    a = np.clip((P[..., 2] - LO) / (HI - LO + (UP if k < 0 else 0)), 0, 1)
    P[..., 2] += k * UP * a * a * (3 - 2 * a) * (np.abs(P[..., 0]) < .6)
    return P


_H = {}


def human(name):
    if name not in _H:
        h = _H[name] = anatomy.Human(name, hands.T, hands.EXTRA)
        h.V = lift(h.V)
        h.eye = {k: (lift(c), r) for k, (c, r) in h.eye.items()}
        if h.lm is not None:
            h.lm = lift(h.lm)
        h.photo = Photo(h) if h.lm is not None else None
    return _H[name]


class Photo:
    def __init__(s, h):
        from PIL import Image
        f = np.load(anatomy.DATA / "faces.npz")
        n = {"grandma": "auntie"}.get(h.name, h.name)
        s.im = np.asarray(Image.open(io.BytesIO(f[n].tobytes())).convert("RGB"), np.float32) / 255
        lm = f[n + "_lm"][:468]
        q = np.stack([lm[:, 0], lm[:, 2], -lm[:, 1]], 1)
        _, R, _ = anatomy.umeyama(q, h.lm)
        s.view = R @ np.array([0, -1., 0])
        s.h, s.px, s.tree = h, lm[:, :2].astype(float), cKDTree(h.lm)
        from scipy.interpolate import RBFInterpolator
        s.map = RBFInterpolator(h.lm + np.random.default_rng(2).normal(0, 1e-7, h.lm.shape), s.px, kernel="linear", smoothing=1e-7, neighbors=40)
        c = np.concatenate([s.take(s.px[i] + np.stack(np.meshgrid([-6, 0, 6], [-6, 0, 6]), -1).reshape(-1, 2)) for i in MARKS["cheek"]])
        s.tone = np.median(c, 0)

    def take(s, p):
        return np.stack([ndimage.map_coordinates(s.im[..., i], [p[..., 1], p[..., 0]], order=1, mode="nearest") for i in range(3)], -1)

    def at(s, P, N):
        """Colour of the picture for places on the head and how far to trust it."""
        sh = P.shape[:-1]
        P, N = P.reshape(-1, 3), N.reshape(-1, 3)
        d, _ = s.tree.query(P)
        f = np.clip((N @ s.view - .12) / .5, 0, 1) ** 1.5 * step(.017, .006, d)
        k = f > .002
        C = np.zeros_like(P)
        if k.any():
            C[k] = s.take(s.map(P[k]))
        return C.reshape(*sh, 3), f.reshape(sh)


def face_paint(h, tone, o):
    """o: what the painter of the drawn face was asked for (stub, old, shade ...)."""
    c = hx(tone)
    base = skinpaint(tone, o.get("seed", 0), age=o.get("old", 0) * .5)
    M = np.array([-1, 1, 1])
    z_top = h.lm[MARKS["top"], 2] if h.photo else 1.72

    def paint(q):
        P, N = q.P, q.N
        col, hh = base(q)
        ears = step(.066, .074, np.abs(P[..., 0])) * step(1.69, 1.68, P[..., 2]) * step(1.59, 1.60, P[..., 2])
        col = mix(col, c * [1.08, .84, .78], ears * .55)
        if h.photo:
            A, fa = h.photo.at(P, N)
            B, fb = h.photo.at(P * M, N * M)
            fb = fb * (.10 + .9 * step(.55, .15, fa))                                    # the far half only where the near one sees nothing
            w = fa + fb
            C = (A * fa[..., None] + B * fb[..., None]) / np.maximum(w, 1e-5)[..., None]
            k = np.clip(w / .35, 0, 1)
            lu = C @ np.array([.3, .6, .1])
            t = h.photo.tone @ np.array([.3, .6, .1])
            m = h.lm                                                                       # hair of the head in the picture: dark, outside of the brows
            ax, bx, bz = np.abs(P[..., 0]), np.abs(m[[46, 276], 0]).mean(), m[[105, 334, 52, 282], 2].max()
            out = np.maximum(step(bx - .003, bx + .003, ax) * step(m[[33, 263], 2].mean() - .004, m[[33, 263], 2].mean() + .004, P[..., 2]), step(bz + .004, bz + .009, P[..., 2]))
            bad = out * step(.86, .66, ndimage.gaussian_filter(lu, 2) / t)
            bad = np.clip(ndimage.gaussian_filter(ndimage.maximum_filter(bad, max(3, P.shape[0] // 60)), P.shape[0] / 150) * 1.3, 0, 1)
            k = k * (1 - bad)
            skin = (k > .8) & (lu > t * .7)
            if skin.sum() > 500:                                                          # the light of the studio, as a plane over the normals, goes out
                X = np.c_[np.ones(skin.sum()), N[skin]]
                b = np.linalg.lstsq(X, np.log(np.maximum(lu[skin], .02)), rcond=None)[0]
                lit = np.exp((N - N[skin].mean(0)) @ b[1:] * .6)
                C = C / np.clip(lit, .7, 1.4)[..., None]
                lu = C @ np.array([.3, .6, .1])                                           # large patches of light and colour are evened out, features stay
                px = max(4, P.shape[0] / 11)
                sk = ((k > .3) & (lu > t * .70)).astype(float)
                bl = lambda a: ndimage.gaussian_filter(a, px)  # noqa: E731
                n = bl(sk) + .02
                lo = np.stack([bl(C[..., i] * sk) + .02 * h.photo.tone[i] for i in range(3)], -1) / n[..., None]
                C = C * (np.clip(h.photo.tone / lo, .6, 1.7)) ** .72
            C = C * (c / h.photo.tone)
            lu = C @ np.array([.3, .6, .1])
            tl = c @ np.array([.3, .6, .1])
            hair = step(.74, .52, ndimage.gaussian_filter(lu, 3) / tl) * step(1.680, 1.690, P[..., 2])                # hair over the forehead is modelled, not painted
            side = np.maximum(step(.72, .5, lu / tl) * step(.046, .056, np.abs(P[..., 0])) * step(1.60, 1.62, P[..., 2]), step(.055, .066, np.abs(P[..., 0])) * .8)
            k = k * (1 - np.maximum(hair, side)) * step(z_top + .008, z_top - .008, P[..., 2])
            fine = (fbm(P, 420, 5, 2) - .5)[..., None]
            col = mix(col, C * (1 + .10 * fine), k)
            g = lu / tl
            hh = hh * (1 - .4 * k) + .0011 * np.clip(g - ndimage.gaussian_filter(g, 6), -.35, .25) * k * (1 - step(.55, .35, g))
        if o.get("shade"):
            s = o["shade"]
            m = s[0](q) * step(1.56, 1.575, P[..., 2])
            col = mix(col, hx(s[1]), np.clip(m, 0, 1) * s[2] * (.75 + .25 * n3(P, 900, 7)) * (1 - ears))
        return col, hh
    return paint


def eyeballs(h, iris="#2a170d", gaze=(0, 0)):
    o = []
    for k, (c, r) in h.eye.items():
        def paint(q, c=c, r=r):
            d = (q.P - c) / r
            x, z = d[..., 0] - gaze[0], d[..., 2] - gaze[1]
            a = np.hypot(x, z) + (d[..., 1] > 0) * 2
            w = hx("#cdc0b4") * (1 - .42 * step(.10, .48, d[..., 2]) - .10 * step(-.1, -.4, d[..., 2]))[..., None]
            w = mix(w, hx("#b98774"), step(.55, .9, np.abs(d[..., 0])) * .55)
            i = mix(hx(iris) * 1.0, hx(iris) * 2.3, (step(.14, .30, a) * (.4 + .6 * n3(np.stack([np.arctan2(z, x) * 6, a * 2, 0 * a], -1), 3., 2)))) * (1 - .55 * step(.25, .45, d[..., 2]))[..., None]
            i = mix(i, hx("#050302"), step(.165, .145, a) + step(.335, .395, a) * .75)
            w = mix(w, i, step(.405, .385, a))
            return mix(w, np.ones(3), step(.060, .035, np.hypot(x + .11, z - .13)) * .9), .0
        R = (r * .985,) * 3
        o.append(Part(ball(c, R, rot=np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)), (26, 18), paint, only("head"), "Plastic", 0, 2.2, low=.5, far=.25, share=f"eye_{k}"))
    return o


class Skull(Head):
    """The same questions as the drawn head answers (at, r, front), asked to the human."""

    def __init__(s, h):
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        s.h = h
        n, m = 192, 128
        s.A, s.T = np.linspace(-PI, PI, n + 1), np.linspace(0, PI, m + 1)
        F = h.F[np.r_[h.head, h.body[np.abs(h.V[h.F[h.body]][:, :, 0]).max(1) < .2]]]
        c = h.V[F].mean(1)                                                                # without the ears: the hair lies on the skull
        F = F[~((np.abs(c[:, 0]) > .0735) & (c[:, 2] < 1.700) & (c[:, 2] > 1.585) & (c[:, 1] > -.02))]
        t = BVHTree.FromPolygons(h.V.tolist(), F.tolist())
        D = s.dir(*np.meshgrid(s.A, s.T))
        R = np.full(D.shape[:2], np.nan)
        for i in np.ndindex(R.shape):
            o = t.ray_cast(Vector(C0 + D[i] * .21), Vector(-D[i]), .21)
            if o[0] is not None:
                R[i] = .21 - o[3]
        bad = ~np.isfinite(R)
        R = R[tuple(ndimage.distance_transform_edt(bad, return_distances=False, return_indices=True))]
        for _ in range(30):
            R = np.where(bad, ndimage.gaussian_filter(R, 2, mode=("nearest", "wrap")), R)
        s.R = np.minimum(R, .17)
        s.R[:, -1] = s.R[:, 0]

    def front(s, x, z, off=0.):
        x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float))
        h, v = s.h, None
        v = h.V[np.unique(h.F[h.head])]
        v = v[v[:, 1] < -.03]
        d, i = cKDTree(v[:, [0, 2]]).query(np.stack([x, z], -1), k=4)
        w = 1 / (d + 1e-4)
        y = (v[i, 1] * w).sum(-1) / w.sum(-1)
        return np.stack([x, y - off, z], -1)

    def _fine(s, a, t):
        return s.r(a, t)


def head(h, tone, o, ring=None):
    z = h.V[h.F[h.mouth]].reshape(-1, 3)
    lip = h.lm[13, 2] if h.lm is not None else z[:, 2].mean()
    L = [Skin(h, h.head, face_paint(h, tone, o), (.06, .62, 2), 2.6, turn=True, share=None, plug=float(lip)), *eyeballs(h, o.get("iris", "#2a170d"))]
    if ring:
        for g in (1, -1):
            v = h.V[np.unique(h.F[h.head])]
            e = v[(v[:, 0] * g > .070) & (v[:, 2] < 1.66) & (v[:, 2] > 1.58)]
            p = e[np.argmin(e[:, 2])] + [g * .001, 0, .004]
            a = np.arange(8) * PI / 4
            L.append(Part(sweep(p + np.stack([0 * a, .0065 * np.sin(a), -.0065 + .0065 * np.cos(a)], -1), .0011, closed=True, up=(1, 0, 0)), (6, 18), plain(ring), only("head"), "Gold", 0, .7, lv=1))
    return L


def hand(h, tone, glove=None, wraps=None, seed=0):
    """Both hands; the right one is the mirror of the left in the picture too, unless they differ."""
    c = hx(tone)
    base = skinpaint(tone, seed)
    J = {b: np.array(j) for b, _, j in hands.EXTRA if b.endswith("_l") and "twist" not in b}
    f = h.handf[h.V[h.F[h.handf]][:, :, 0].mean(1) > 0]
    o = []
    for g, fs in ((1, f), (-1, h.handf[h.V[h.F[h.handf]][:, :, 0].mean(1) < 0])):
        def paint(q):
            P = q.P * [1 if np.mean(q.P[..., 0]) > 0 else -1, 1, 1]
            N = q.N
            col, hh = base(q)
            dn = step(.1, -.6, N[..., 2])
            col = mix(col, c * [1.12, .98, .93], dn * .7)                               # the palm is paler
            kn = sum(np.exp(-(np.linalg.norm(P - j, axis=-1) / .0095) ** 2) for b, j in J.items())
            col = mix(col, c * [1.02, .76, .68], np.clip(kn, 0, 1) * (1 - dn) * .55)
            hh = hh + .0005 * np.clip(kn, 0, 1) * (ridged(P) - .5) * (1 - dn)
            col = col * (1 - .16 * step(.55, .9, 1 - np.abs(2 * n3(P, (30, 90, 10), 8) - 1)) * dn)[..., None]
            for n in ("thumb", "index", "middle", "ring", "pinky"):                       # the nails
                a, b = J[f"{n}_02_l"], J[f"{n}_03_l"]
                u = unit(b - a)
                L = {"thumb": .030, "index": .0265, "middle": .0265, "ring": .0265, "pinky": .021}[n]
                d = P - b
                t = d @ u
                up = unit(np.array([.15, .55, 1.]) if n == "thumb" else np.array([0, 0, 1.]))
                up = unit(up - u * (up @ u))
                x = np.linalg.norm(d - t[..., None] * u - (d @ up)[..., None] * up, axis=-1)
                m = step(1.10, .92, np.hypot((t - L * .66) / (L * .34), x / .0062)) * step(.35, .6, N @ up if np.mean(q.P[..., 0]) > 0 else (N * [-1, 1, 1]) @ up)
                col = mix(col, c * .35 + hx("#e5b7a0") * .62, m * .75)
                hh = hh + .0003 * m
            if glove or wraps:
                far = step(.800 if glove else .806, .796 if glove else .802, P[..., 0]) if not glove else np.clip(1 - step(.0, .003, np.max([(P - J[f"{n}_02_l"]) @ unit(J[f"{n}_03_l"] - J[f"{n}_02_l"]) for n in ("index", "middle", "ring", "pinky", "thumb")], 0)), 0, 1)
                cc = hx(glove or wraps)
                k = ((P[..., 0] * .8 + P[..., 1] * .5) / .014) % 1
                if wraps:
                    col = mix(col, cc * (.70 + .32 * k)[..., None] * (.8 + .3 * fbm(P, 60, 4, 3))[..., None], far)
                    hh = mix1(hh, .0018 + .0012 * k, far)
                else:
                    col, hh = mix(col, cc * (.8 + .4 * fbm(P, 90, 4, 3))[..., None], far), mix1(hh, .0016, far)
            return col, hh
        p = Skin(h, fs, paint, (.035, .34, 1), 1.35, share=f"hand{g if (isinstance(wraps, dict)) else ''}")
        o.append(p)
    a, b = o
    if g:                                                                                  # same rectangle: the texture of the other hand is a mirror image
        b.UV = a.UV[cKDTree(a.X * [-1, 1, 1]).query(b.X)[1]] if len(a.X) == len(b.X) else b.UV
    return o


def ridged(P):
    return 1 - np.abs(2 * ((P[..., 0] * 260) % 1) - 1)


def mix1(a, b, k):
    return a * (1 - k) + b * k


def feet(h, tone):
    c = hx(tone)
    sk = skinpaint(tone, 4)
    o = []
    for g in (1, -1):
        fs = h.footf[h.V[h.F[h.footf]][:, :, 0].mean(1) * g > 0]

        def paint(q):
            col, hh = sk(q)
            P = q.P
            col = mix(col, c * [1.06, .84, .76], step(-.10, -.15, P[..., 1]) * .5)
            m = step(-.158, -.166, P[..., 1]) * step(.62, .82, q.N[..., 2])
            return mix(col, hx("#d3a994"), m * .65), hh
        o.append(Skin(h, fs, paint, (.05, .32, 1), 1.0, share="foot"))
    a, b = o
    if len(a.X) == len(b.X):
        b.UV = a.UV[cKDTree(a.X * [-1, 1, 1]).query(b.X)[1]]
    from wardrobe import FX
    for p, g in zip(o, (1, -1)):                                                            # the weight rests on the toes of a sandal: narrow
        k = np.clip((-.02 - p.X[:, 1]) / .07, 0, 1) * np.clip((.075 - p.X[:, 2]) / .03, 0, 1)
        c0 = g * FX
        p.X[:, 0] = c0 + (p.X[:, 0] - c0) * (1 - .16 * k)
    return o
