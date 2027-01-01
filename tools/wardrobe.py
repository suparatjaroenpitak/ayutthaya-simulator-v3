"""Bodies, faces, hair, clothes, shoes and bags for folk.py. Everything returns lists of Part."""
import numpy as np
from scipy import ndimage
from folk import (C0, FACE, PI, Head, Part, ball, blossom, box, chain, dirt, drape, fbm, folds, frond, hand_parts, hx, lathe, lay, leafy, limb, mix, n3, only, over, pakama, plain, pw,  # noqa: F401
                  ridge, rope, rotm, scatter, seam, skinpaint, spire, st2, step, stripes, sweep, through, tube, unit, w_arm, w_dress, w_foot, w_head, w_hips, w_leg, w_torso, weave)

AY, AZ = -.0107, 1.4047                          # the line of the arms in the T-pose
SIDES = (("l", 1), ("r", -1))
gs = lambda x, s: np.exp(-(x / s) ** 2)         # noqa: E731


def rigid(fn, c):
    """All of a stiff thing moves like the place c."""
    def w(P):
        return np.repeat(fn(np.array([c], float)), len(P), 0)
    return w


NAMES = "farmer mechanic islander auntie rider scout biker boss bruiser runner ranger medic officer diver climber".split()


def hull(x, y, a):
    """Cloth does not follow hollows: the convex outline of a ring, again as distances for the directions a."""
    from scipy.spatial import ConvexHull
    P = np.stack([x, y], 1)
    H = P[ConvexHull(P).vertices]
    H = np.vstack([H, H[:1]])
    d = np.stack([np.cos(a), np.sin(a)], 1)
    r = np.zeros(len(a))
    for p, q in zip(H, H[1:]):
        e = q - p
        k = d[:, 0] * e[1] - d[:, 1] * e[0]
        t = (p[0] * e[1] - p[1] * e[0]) / np.where(np.abs(k) < 1e-9, 1e-9, k)
        u = (p[0] * d[:, 1] - p[1] * d[:, 0]) / np.where(np.abs(k) < 1e-9, 1e-9, k)
        r = np.where((t > 0) & (u >= -1e-6) & (u <= 1 + 1e-6), np.maximum(r, t), r)
    return r


class Body:
    def __init__(s, f=False, sh=1., chest=1., waist=1., belly=0., hip=1., arm=1., leg=1., muscle=.5, tone="#a8714a", thin=None, neck=1., seed=0, bust=1., cinch=0, who=None):
        who = who or NAMES[seed - 1]
        from portrait import human
        s.human = human(who)
        if s.human.photo:
            tone = "#%02x%02x%02x" % tuple(int(x) for x in np.clip(s.human.photo.tone * 255, 0, 255))
        s.cinch = cinch
        s.f, s.armk, s.legk, s.muscle, s.tone, s.seed, s.neck = f, arm, leg, muscle, tone, seed, neck
        s.thin = thin or (.9 if f else 1.)
        z = np.array([.84, .90, .96, 1.02, 1.08, 1.14, 1.20, 1.27, 1.33, 1.385, 1.42, 1.447, 1.470, 1.495])
        if f:
            w = np.array([.356, .356, .330, .292, .268, .270, .290, .312, .330, .340, .312, .262, .190, .100])
            d = np.array([.235, .238, .222, .198, .186, .190, .208, .222, .212, .192, .172, .152, .136, .104])
        else:
            w = np.array([.346, .346, .330, .314, .302, .308, .326, .348, .368, .374, .342, .286, .206, .112])
            d = np.array([.222, .230, .224, .212, .208, .214, .226, .238, .234, .208, .184, .162, .142, .110])
        up, wa, hi = np.clip((z - 1.16) / .1, 0, 1), np.exp(-((z - 1.07) / .09) ** 2), np.clip((1.04 - z) / .08, 0, 1)
        nk = np.clip((z - 1.40) / .04, 0, 1)
        w = w * (1 + (sh - 1) * up * (1 - nk) + (waist - 1) * wa + (hip - 1) * hi)
        be = np.exp(-((z - 1.055) / .12) ** 2) * belly
        d = d * (1 + (chest - 1) * up * (1 - nk) + (waist - 1) * .8 * wa + (hip - 1) * .8 * hi) + .11 * be
        w = w + .07 * be
        y = .020 - .034 * be
        s.z, s.w, s.d, s.y, s.bust = z, w, d, y, bust
        Z = np.linspace(z[0], z[-1], 400)
        v = np.interp(Z, z, np.linspace(0, 1, len(z)))
        s.Z, s.T = Z, through(np.stack([w, d, y], 1), v)
        k = arm
        m = .9 + .2 * muscle
        s.ax = np.array([.128, .165, .205, .255, .315, .375, .425, .455, .50, .55, .62, .69, .735])
        s.ah = np.array([.100 * m, .108 * m, .112 * m, .104 * m, .100 * m, .088, .077, .076, .080 * m, .074 * m, .057, .042, .037]) * k
        s.ad = np.array([.110 * m, .122 * m, .123 * m, .112 * m, .109 * m, .094, .080, .081, .087 * m, .080 * m, .063, .053, .055]) * k
        s.ah[-2:], s.ad[-2:] = s.ah[-2:] / k * (.5 + .5 * k), s.ad[-2:] / k * (.5 + .5 * k)
        s.ao = np.array([.020, .010, .003, 0, 0, 0, 0, 0, -.002, -.001, 0, 0, 0])
        L = leg
        s.lz = np.array([.07, .10, .16, .24, .34, .44, .49, .53, .62, .78, .90, .965])
        s.lx = np.array([.114, .114, .113, .112, .111, .110, .109, .109, .108, .105, .095, .085]) * (1 + (hip - 1) * .6)
        s.ly = np.array([.012, .012, .012, .012, .008, -.012, -.022, -.018, -.005, .010, .018, .020])
        s.lw = np.array([.066, .068, .074, .094, .114, .108, .117, .122, .140, .164, .166 * hip, .155 * hip]) * (.5 + .5 * L)
        s.ld = np.array([.084, .086, .090, .110, .132, .122, .130, .134, .160, .190, .224 * hip, .222 * hip]) * (.5 + .5 * L)
        s.P = []
        s._measure()

    def _measure(s):
        """The radii of the drawn body are replaced by those of the human: what clothes and skin are laid on."""
        h, n = s.human, 2.35
        s.gz, s.ga = np.linspace(.78, 1.50, 73), np.linspace(-PI, PI, 97)
        a, z = np.meshgrid(s.ga, s.gz)
        dx, dy = pw(np.sin(a), n) * 1.38, -pw(np.cos(a), n)
        l = np.hypot(dx, dy)  # noqa: E741
        D = np.stack([dx / l, dy / l, 0 * l], -1)
        fb = np.array([[h.rays(np.array([0., .01, q]), np.array([0., g, 0.])) for g in (-1., 1.)] for q in s.gz])
        fb = np.where(np.isfinite(fb), fb, .09)
        s.cy = ndimage.gaussian_filter1d(.01 + (fb[:, 1] - fb[:, 0]) / 2, 3)
        O = np.stack([0 * z, np.interp(z, s.gz, s.cy), z], -1)
        r = h.rays(O, D, .5)
        sh = np.interp(z, [1.30, 1.36, 1.41, 1.44, 1.50], [.30, .186, .168, .155, .14])
        lim = sh / np.maximum(np.abs(D[..., 0]), 1e-3)
        r = np.where(np.isfinite(r), r, lim)
        r = np.minimum(r, lim)
        r = ndimage.gaussian_filter(np.minimum(r, .35), (1., 1.), mode=("nearest", "wrap"))
        r[:, -1] = r[:, 0]
        s.gr, s.gd = r, D
        c = np.array([hull(q * d[:, 0], q * d[:, 1], np.arctan2(d[:, 1], d[:, 0])) for q, d in zip(r, D)])
        c = np.maximum(c, r)
        for i in range(len(c) - 2, -1, -1):                              # cloth falls from what stands out
            c[i] = np.maximum(c[i], c[i + 1] - .55 * (s.gz[1] - s.gz[0]) * np.clip((1.34 - s.gz[i]) / .04, 0, 1) - .2 * np.clip((s.gz[i] - 1.34) / .04, 0, 1))
        top = np.clip((s.gz - 1.385) / .03, 0, 1)[:, None]
        c = c * (1 - top) + r * top
        s.gc = ndimage.gaussian_filter(c, (1.2, 1.2), mode=("nearest", "wrap"))
        s.gc[:, -1] = s.gc[:, 0]
        # arms: rings round the axis
        s.axx, s.aa = np.linspace(.10, .735, 70), np.linspace(-PI, PI, 41)
        x, b = np.meshgrid(s.axx, s.aa, indexing="ij")
        s.acy, s.acz = np.full(70, AY), np.full(70, AZ - .005)
        D = np.stack([0 * b, -np.cos(b), np.sin(b)], -1)
        for _ in range(2):                                               # the axis moves to the middle of the arm
            r = h.rays(np.stack([x, s.acy[:, None] + 0 * b, s.acz[:, None] + 0 * b], -1), D, .12)
            r = np.where(np.isfinite(r), r, .06)
            X = (D * r[..., None])[:, :-1].mean(1)
            k = np.clip((s.axx - .2) / .06, 0, 1)
            s.acy, s.acz = s.acy + X[:, 1] * k, s.acz + X[:, 2] * k
        q = np.interp(s.axx, [.10, .15, .20, .26], [.062, .066, .085, .12])
        s.ar = ndimage.gaussian_filter(np.minimum(r, q[:, None]), (.8, .8), mode=("nearest", "wrap"))
        s.ar[:, -1] = s.ar[:, 0]
        s.acy, s.acz = ndimage.gaussian_filter1d(s.acy, 2), ndimage.gaussian_filter1d(s.acz, 2)
        # legs: rings round the axis, closed in the middle of the body
        s.lzz, s.la = np.linspace(.055, 1.03, 100), np.linspace(-PI, PI, 49)
        s.lcx, s.lcy = np.interp(s.lzz, s.lz, s.lx), np.interp(s.lzz, s.lz, s.ly)
        z, b = np.meshgrid(s.lzz, s.la, indexing="ij")
        D = np.stack([np.sin(b), -np.cos(b), 0 * b], -1)
        for _ in range(2):
            r = h.rays(np.stack([s.lcx[:, None] + 0 * b, s.lcy[:, None] + 0 * b, z], -1), D, .3)
            lim = np.where(D[..., 0] < -1e-3, s.lcx[:, None] / np.maximum(-D[..., 0], 1e-3), 9)
            r = np.minimum(np.where(np.isfinite(r), r, .1), lim)
            X = (D * r[..., None])[:, :-1].mean(1)
            s.lcx, s.lcy = np.maximum(ndimage.gaussian_filter1d(s.lcx + X[:, 0] * (s.lzz < .8), 2), .06), ndimage.gaussian_filter1d(s.lcy + X[:, 1], 2)
        s.lr = ndimage.gaussian_filter(r, (.9, .9), mode=("nearest", "wrap"))
        s.lr[:, -1] = s.lr[:, 0]
        # what strings, belts and things ask for: widths
        s.ax, s.lz = s.axx, s.lzz
        s.ah, s.ad = s.ar[:, 10] + s.ar[:, 30], s.ar[:, 20] + s.ar[:, 0]
        s.ao = s.acy - AY

    @staticmethod
    def _grid(R, i, j):
        i, j = np.broadcast_arrays(i, j)
        return ndimage.map_coordinates(R, np.stack([i, j]).reshape(2, -1), order=1, mode="nearest").reshape(i.shape)

    def surf(s, a, z, off=0.):
        a, z = np.broadcast_arrays(np.asarray(a, float), np.asarray(z, float))
        a = (a + PI) % (2 * PI) - PI + (a == PI) * 2 * PI
        i, j = (z - s.gz[0]) / (s.gz[1] - s.gz[0]), (a + PI) / (2 * PI) * (len(s.ga) - 1)
        off = np.asarray(off, float)
        k = np.clip((off - .004) / .010, 0, 1)
        r = s._grid(s.gr, i, j) * (1 - k) + s._grid(s.gc, i, j) * k + off
        dx, dy = pw(np.sin(a), 2.35) * 1.38, -pw(np.cos(a), 2.35)
        l = np.hypot(dx, dy)  # noqa: E741
        return np.stack([r * dx / l, np.interp(z, s.gz, s.cy) + r * dy / l, z + 0 * r], -1)

    def arms(s, x, a, off, g):
        x, a = np.broadcast_arrays(np.asarray(x, float), np.asarray(a, float))
        b = (a + PI) % (2 * PI) - PI + (a == PI) * 2 * PI
        r = s._grid(s.ar, (x - s.axx[0]) / (s.axx[1] - s.axx[0]), (b + PI) / (2 * PI) * (len(s.aa) - 1)) + off
        return np.stack([g * x + 0 * r, np.interp(x, s.axx, s.acy) - r * np.cos(a), np.interp(x, s.axx, s.acz) + r * np.sin(a)], -1)

    def legs(s, z, a, off, g):
        z, a = np.broadcast_arrays(np.asarray(z, float), np.asarray(a, float))
        b = (a + PI) % (2 * PI) - PI + (a == PI) * 2 * PI
        r = s._grid(s.lr, (z - s.lzz[0]) / (s.lzz[1] - s.lzz[0]), (b + PI) / (2 * PI) * (len(s.la) - 1)) + off
        return np.stack([g * (np.interp(z, s.lzz, s.lcx) + r * np.sin(a)), np.interp(z, s.lzz, s.lcy) - r * np.cos(a), z + 0 * r], -1)

    def head(s):
        from portrait import Skull
        return Skull(s.human)

    # surfaces ----------------------------------------------------
    def nrm(s, a, z, off=0.):
        e = 2e-3
        return -unit(np.cross(s.surf(a + e, z, off) - s.surf(a - e, z, off), s.surf(a, z - e, off) - s.surf(a, z + e, off)))

    def add(s, *p):
        for q in p:
            s.P += q if isinstance(q, list) else [q]
        return s

    def _trunk(s):
        z, a = np.meshgrid(np.linspace(.84, 1.495, 50), np.linspace(-PI, PI, 49))
        k, b = np.meshgrid(np.linspace(.60, .96, 24), np.linspace(-PI, PI, 29))
        return [s.surf(a, z, .003), *[s.legs(k, b, .020, g) for _, g in SIDES]]

    # body ----------------------------------------------------
    def torso(s, paint, z0=.90, z1=1.49, off=0., open_=None, lay_="Fabric", slot=1, res=(72, 64), w=w_torso, den=1., lift=1., flare=0., lv=0, low=.36, hang=0., offz=None, sim=True):
        """Body or shirt between two heights. open_(z) = half angle of the opening in front."""
        def f(u, v):
            z = z0 + (z1 - z0) * v
            o = off + flare * (1 - v) ** 3 + (offz(z) if offz else 0) - (.016 if off < .012 else .008) * step(1.470, 1.488, z)
            ng = gs((u - .5) * 2 * PI, .62) if open_ is None else 0
            o = o - (off + .012) * ng * step(1.445, 1.474, z)                          # the throat comes out of it, no shelf
            if open_ is None:
                return s.surf((u - .5) * 2 * PI, z, o)
            k = open_(z)
            a = k + u * (2 * PI - 2 * k)
            e = np.minimum(u, 1 - u)
            o = o + hang * np.exp(-(e / .07) ** 2) * (1 - v) - (off + .002) * np.exp(-(e / .006) ** 2) * .5
            return s.surf(a, z, o)
        q = Part(f, res, None or paint, w, lay_, slot, den, wrap=open_ is None, low=low, far=.17, lift=lift, lv=lv)
        if lay_ == "Fabric" and off > .005 and sim:
            tucked = z0 >= .895
            q.sim = {"pins": lambda u, v: np.minimum(1, np.maximum(1 - step(.60, .80, 1 - v), (1 - step(.10, .18, v)) * (1 if tucked else 0)) * 1. + (gs(z0 + (z1 - z0) * v - s.cinch, .030) if s.cinch else 0) + (0 if open_ is None else .5 * step(.03, .0, np.minimum(u, 1 - u)) * (v > .3))), "res": (84, 76), "grow": .075 if tucked else .05, "col": s._trunk, "kind": "mid"}
        return q

    def neckpart(s, paint):
        h = s.human
        Z, A = np.linspace(1.42, 1.556, 15), np.linspace(-PI, PI, 41)
        from portrait import lift, UP
        z, a = np.meshgrid(Z, A, indexing="ij")
        o = np.stack([0 * z, np.interp(z, [1.42, 1.50, 1.56], [.020, .006, -.012]), z], -1)
        D = np.stack([np.sin(a), -np.cos(a), 0 * a], -1)
        r = np.full(a.shape, .07)
        for i in range(len(Z)):
            r[i] = h.rays(o[i], D[i], .25)
        r = np.where(np.isfinite(r), r, .065)
        r = np.minimum(r, np.interp(z, [1.42, 1.46, 1.49, 1.51], [.12, .11, .088, .086]))
        r = r - .0018 * np.clip((z - 1.50) / .01, 0, 1) - .012 * np.clip((1.452 - z) / .025, 0, 1)
        o = lift(o + D * r[..., None])

        def nf(u, v):
            return np.stack([s._grid(o[..., i], np.asarray(v) * (len(Z) - 1), np.asarray(u) * (len(A) - 1)) for i in range(3)], -1)
        return Part(nf, (40, 18), paint, w_head, "Skin", 3, 1.2, keys=5, far=.18)

    def arm(s, paint, x0=.128, x1=.722, sides=SIDES):
        o = []
        for sd, g in sides:
            p = paint(sd) if getattr(paint, "sided", False) else paint
            o.append(Part(lambda u, v, g=g: s.arms(x0 + (x1 - x0) * v, (u - .5) * 2 * PI, 0., g), (36, 44), p, w_arm(sd), "Skin", 3, 1., low=.36, far=.17))
        return o

    def hands(s, **k):
        from portrait import hand
        return hand(s.human, s.tone, seed=s.seed, **k)

    def sleeve(s, paint, x1, off=.010, flare=0., roll=0., x0=.128, slot=1, lay_="Fabric", inside=True, sides=SIDES, cap=0.):
        """roll = thickness of a turned-up cuff."""
        o = []
        for sd, g in sides:
            def f(u, v, g=g):
                k = np.clip(v / .94, 0, 1)
                x = x0 + (x1 - x0) * k
                q = off * (.45 + .55 * step(.17, .27, x)) + flare * k ** 2 + cap * gs(x - .19, .05)
                if roll:
                    q = q + roll * step(x1 - .052, x1 - .046, x) * (1 - .35 * np.abs((x - x1 + .024) / .024) ** 3)
                m = np.clip((v - .94) / .06, 0, 1)
                q = q * (1 - m) - .004 * m
                return s.arms(x - .018 * m, (u - .5) * 2 * PI, q, g)
            p = Part(f, (40, 40), paint, w_arm(sd), lay_, slot, 1., low=.36, far=.17)
            if lay_ == "Fabric" and x1 - x0 > .15 and off > .007:
                p.sim = {"pins": lambda u, v: np.maximum(1 - step(.10, .24, v), step(.84, .93, v) * (1. if roll or x1 > .5 else .35)), "res": (52, 60), "grow": .06, "gravity": (g * 9.8, 0, 0), "col": lambda g=g: [s.arms(*np.meshgrid(np.linspace(.10, .74, 40), np.linspace(-PI, PI, 25))[::1], .002, g)]}
            o.append(p)
        return o

    def trousers(s, paint, z1=.085, off=.012, loose=0., cuff=.0, top=.965, slot=2, lay_="Fabric", fray=0., waist=True, belt=None, taper=0., res=(48, 84), ankle=.0, grow=.10):
        """z1 = lower end; loose = extra width of the legs; cuff > 0 gathers it at the ankle."""
        o = []
        for sd, g in SIDES:
            def f(u, v, g=g):
                k = np.clip(v / .96, 0, 1)
                z = top + (z1 - top) * k
                a = (u - .5) * 2 * PI
                q = off + loose * step(.90, .60, z) * (1 - taper * step(.5, z1, z)) + ankle * gs(z - z1 - .07, .05) - cuff * step(z1 + .035, z1 + .015, z)
                inner = np.clip(-np.sin(a), 0, 1) * step(.60, .80, z)
                q = q * (1 - .75 * inner)
                m = np.clip((v - .96) / .04, 0, 1)
                q = q * (1 - m) - .006 * m
                if fray:
                    z = z + fray * (n3(st2(a * .10 + (3 if g > 0 else 0), 0 * a), 70, 9) - .5) * step(.90, 1, v)
                return s.legs(z + .02 * m, a, q, g)
            p = Part(f, res, paint, w_leg(sd), lay_, slot, 1., low=.36, far=.16)
            if lay_ == "Fabric":
                p.sim = {"pins": lambda u, v: np.maximum(1 - step(.10, .20, v), step(.90, .955, v) * (1 if cuff or z1 < .25 else .25)), "res": (64, 110), "grow": grow if cuff or z1 < .25 else .05, "col": lambda g=g: [s.legs(*np.meshgrid(np.linspace(.97, max(.05, z1 - .06), 60), np.linspace(-PI, PI, 29)), .003, g)]}
            o.append(p)
        if waist and False:
            o.append(Part(lambda u, v: s._seat(u, v, off), (56, 18), paint, lambda P: chain(P, [("pelvis", .90), ("spine_02", 1.03)], .06), lay_, slot, 1., low=.40, far=.2, lift=.7))
        return o

    def _seat(s, u, v, off):
        z = .790 + .202 * v
        a = (u - .5) * 2 * PI
        k = step(.05, .62, v)
        P = s.surf(a, z, off * .75)
        P[..., 0] *= .24 + .76 * k
        P[..., 1] = .02 + (P[..., 1] - .02) * (.74 + .26 * k)
        return P

    def belt(s, c="#3a2a1e", z=.972, h=.036, off=.022, buckle="#b9b3a4", lay_="Leather", holes=True):
        def paint(q):
            t = np.abs(q.v - .5) * 2
            col = hx(c) * (.8 + .4 * fbm(q.P, 40, 3, 3))[..., None]
            d = np.abs(t - .74) * h / 2
            r, m = seam(d, .0007, .0008)
            return mix(col, hx(c) * 1.7, m * 0 + step(.0011, .0005, d) * stripes(q.s, .006, .6, .1) * .6), .0012 * step(1, .9, t) + r
        o = [Part(lambda u, v: s.surf((u - .5) * 2 * PI, z + h * (v - .5), off + .0035 * (1 - np.abs(2 * v - 1) ** 6)), (64, 6), paint, rigid(w_torso, (0, 0, .93)), lay_, 0, .8, low=.36, far=.2)]
        if buckle:
            y = s.surf(np.array(0.), np.array(z), off + .006)[1]
            o += [Part(sweep([(-.022, y, z - .020), (.022, y, z - .020), (.022, y, z + .020), (-.022, y, z + .020)], .0030, .0026, up=(0, -1, 0), closed=True), (8, 28), plain(buckle), only("pelvis"), "Steel", 0, .8, low=.5, lv=1),
                  Part(box((0, y + .001, z), (.006, .005, .036), .002), (8, 4), plain(buckle), only("pelvis"), "Steel", 0, .8, lv=1)]
        return o

    # things on the body ----------------------------------------------------
    def at(s, k, off):
        """('f' | 'b', x, z) front or back, ('t', x) top of the shoulder, ('s', side, z) -> place, normal"""
        if k[0] == "t":
            x = k[1]
            r = s.human.rays(np.array([x, .012, 1.30]), np.array([0., 0., 1.]), .4)
            z = 1.30 + (float(r) if np.isfinite(r) else .15)
            n = unit(np.array([np.sign(x) * .35, 0, 1]))
            return np.array([x, .012, z]) + n * (off + .004), n
        z = k[2]
        if k[0] == "s":
            a = k[1] * PI / 2
        else:
            A = np.linspace(-PI / 2, PI / 2, 181) + (PI if k[0] == "b" else 0)
            X = s.surf(A, z, off)[:, 0]
            i = np.argsort(X)
            a = A[i][np.argmin(np.abs(X[i] - k[1]))]
        return s.surf(np.array(a), np.array(z), off), s.nrm(np.array(a), np.array(z), off)

    def strap(s, way, w=.04, th=.003, off=.018, paint=None, lay_="Leather", slot=0, fn=w_torso, res=40, n=5, lv=0, closed=False):
        L = [s.at(k, off) for k in way]
        P, N = np.array([p for p, _ in L]), np.array([n for _, n in L])
        shape = lambda P, N: sweep(P, w / 2, th / 2, n=n, ups=N, closed=closed)  # noqa: E731
        q = Part(shape(P, N), (16, res), paint or plain("#5a4630"), fn, lay_, slot, .8, low=.40, far=.22, lv=lv)
        if len(way) > 2 and not closed:
            q.way = P, N, shape, th / 2 + .0035
        return q

    def sash(s, col=("#a8362f", "#ecdcc0"), z=.985, x=.085, tail=.27, off=.022, knot=True, h=.075, back=False):
        """A checked loincloth tied round the waist, the knot at x, its ends hanging down."""
        pk = lambda q: (pakama(q, *col) * (.80 + .3 * fbm(q.P, 40, 2, 3))[..., None], folds(q, .0050, 40, 3, 4) * .8)  # noqa: E731
        sd = np.sign(x) or 1
        o = [Part(lambda u, v: s.surf((u - .5) * 2 * PI, z + h * (v - .5) - .014 * np.cos((u - .5) * 2 * PI - sd * .9), off + .010 * np.sqrt(np.clip(1 - (2 * v - 1) ** 2, 0, 1)) + .004 * np.sin(v * 15)), (72, 14), pk, rigid(w_torso, (0, 0, .97)), "Fabric", 0, 1., low=.4, far=.22)]
        if knot:
            p, n = s.at(("f", x, z - .008), off + .012)
            o.append(Part(ball(p, (.030, .020, .026)), (24, 14), pk, rigid(w_torso, (0, 0, .97)), "Fabric", 0, 1., low=.4, lv=1))
            for i, (dx, l) in enumerate(((.012, tail), (-.022, tail * .82))):
                def f(u, v, dx=dx, l=l, i=i):  # noqa: E741
                    zz = p[2] - .01 - l * v
                    wd = .022 + .030 * np.sqrt(v)
                    k = (u - .5) * 2
                    X = p[0] + dx * (1 + 2 * v) + sd * .015 * v + k * wd
                    Y = p[1] - .004 + .016 * i - .020 * v + .009 * np.sin(k * 5.5 + i) * np.sqrt(v) + (.012 * np.maximum(0, zz - .9))
                    return np.stack([X, Y, zz + .006 * k * v], -1)

                def pt(q):
                    c, r = pakama(q, *col, s=q.s, t=q.t), drape(q, .0035, 60, 3, i)
                    fr = step(.90, .915, q.v)
                    c = mix(c * (.8 + .3 * fbm(q.P, 40, 2, 3))[..., None], c * .35, fr * stripes(q.s, .007, .35, .1))
                    return c, r + .002 * fr * stripes(q.s, .007, .6, .2)
                o.append(Part(f, (14, 24), pt, w_hips, "Fabric", 0, 1., wrap=False, hint=(0, -1, 0), low=.36, far=.2))
        return o

    def collar(s, paint, op=.30, tip=.050, lift=0., slot=1, lay_="Fabric", big=0., off=.006):
        def f(u, v):
            a = op + u * (2 * PI - 2 * op)
            fr = np.clip(np.cos(a), 0, 1)
            k = np.array([[.000, 1.452], [.002, 1.474], [.006, 1.488], [.014, 1.488], [.030 + big, 1.470], [.040 + big, 1.452]])
            r, z = np.moveaxis(through(k, v), -1, 0)
            m = np.clip((v - .5) * 2, 0, 1)
            e = np.minimum(u, 1 - u)
            tp = np.exp(-(e / .09) ** 2)
            z = z + .016 + lift - .030 * fr ** 1.5 - tip * m * tp
            r = r + off + .005 * m + .008 * m * tp
            w, d = .0655 * s.neck, .066
            return np.stack([(w + r) * np.sin(a), .014 - (d + r) * np.cos(a) - .006 * fr * m, z], -1)

        def edged(q):
            c, h = paint(q)
            e = np.minimum((1 - q.v) * 1.0 * np.ptp(q.t), np.minimum(q.u, 1 - q.u) * np.ptp(q.s)) * (q.v > .5) + (q.v <= .5)
            c = c * (1 - .45 * step(.0045, .0005, e) - .35 * step(.06, .0, np.abs(q.v - .52)))[..., None]
            return mix(c, c * 1.5, step(.0012, .0004, np.abs(e - .0065)) * .5), h
        return Part(f, (48, 16), edged, w_torso, lay_, slot, 1., wrap=False, low=.4, far=.2, lift=.3)

    def necklace(s, drop=1.36, c="#1b1714", pend="#8f8a7c", r=.0019, shape="tag", off=.008, lay_="Leather", beads=0.):
        k = (1.455 - drop)
        pts = [s.at(w, off)[0] for w in (("f", .0, drop), ("f", .030, drop + k * .30), ("f", .050, drop + k * .66), ("f", .064, drop + k * .95), ("f", .070, 1.480), ("b", .066, 1.486), ("b", .035, 1.492), ("b", 0, 1.494))]
        pts = [np.array(p, float) for p in pts]
        P = pts + [p * [-1, 1, 1] for p in pts[-2:0:-1]]
        tp = (lambda v: 1 + .25 * np.sin(v * 2 * PI * beads)) if beads else None
        o = [Part(sweep(P, r, closed=True, taper=tp), (6, 90 if beads else 48), rope(c, .008) if not beads else plain(c), w_torso, lay_, 0, .6, lv=1, low=.5)]
        p = pts[0] + [0, -.003, -.014]
        if shape == "tag":                                               # a plain metal plate
            o.append(Part(box(p, (.016, .004, .024), .004), (16, 6), plain(pend), rigid(w_torso, p), "Steel", 0, 1.2, lv=1))
        elif shape == "disc":
            o.append(Part(lathe([(0, -.002), (.010, -.002), (.0115, 0), (.010, .002), (0, .002)], p, rotm("X", 90)), (20, 4), plain(pend), rigid(w_torso, p), "Gold", 0, 1.2, lv=1))
        return o

    def watch(s, sd="l", c="#17181a", face="#2b3034", x=.690):
        g = 1 if sd == "l" else -1
        h, d = np.interp(x, s.ax, s.ah), np.interp(x, s.ax, s.ad)
        AY, AZ = float(np.interp(x, s.axx, s.acy)), float(np.interp(x, s.axx, s.acz)) + .005          # the middle of this wrist
        w = rigid(w_arm(sd), (g * x, 0, 0))
        band = Part(lambda u, v: np.stack([g * (x + .020 * (v - .5)), AY - (d / 2 + .0035) * np.cos((u - .5) * 2 * PI), AZ - .005 + (h / 2 + .0035) * np.sin((u - .5) * 2 * PI)], -1), (28, 2), plain(c), w, "Rubber", 0, .8, lv=1, low=.5)

        def dial(q):
            r = np.hypot(q.P[..., 0] - g * x, q.P[..., 1] - AY)
            col = mix(np.broadcast_to(hx(c) * 1.6, q.P.shape), hx(face), step(.0145, .0138, r))
            return mix(col, hx("#d8dde0"), step(.0009, .0005, np.abs(r - .012)) * .8 + step(.0011, .0006, np.abs(q.P[..., 1] - AY)) * (r < .010) * (g * (q.P[..., 0] - g * x) < 0)), .0
        return [band, Part(lathe([(0, 0), (.0165, 0), (.0180, .004), (.0175, .009), (.0150, .0105), (0, .0105)], (g * x, AY, AZ - .005 + h / 2 + .001)), (28, 5), dial, w, "Steel", 0, 1.6, lv=1, low=.6)]

    def bangles(s, sd, L, lay_="Leather"):
        """L = [(x, thickness, colour)]"""
        g = 1 if sd == "l" else -1
        o = []
        for x, r, c in L:
            h, d = np.interp(x, s.ax, s.ah) / 2 + r, np.interp(x, s.ax, s.ad) / 2 + r
            a = np.arange(10) * 2 * PI / 10
            AY, AZ = float(np.interp(x, s.axx, s.acy)), float(np.interp(x, s.axx, s.acz)) + .005          # the middle of this wrist
            o.append(Part(sweep(np.stack([g * (x + .004 * np.sin(a * 1)), AY - d * np.cos(a), AZ - .005 + h * np.sin(a)], -1), r, closed=True, up=(1, 0, 0)), (8, 28), rope(c, .007) if lay_ != "Gold" else plain(c), rigid(w_arm(sd), (g * x, 0, 0)), lay_, 0, .7, lv=1, low=.5))
        return o

    def bag(s, c, size, paint, bev=.02, puff=.01, rot=None, fn=w_torso, lay_="Fabric", res=(36, 12), lv=0, slot=0):
        return Part(box(c, size, bev, rot, puff), res, paint, rigid(fn, c), lay_, slot, .9, low=.44, far=.3, lv=lv)


# ---------------------------------------------------------------- paints of clothes
def cloth(c, fold=.0035, wear=.25, grime=.35, pattern=None, hem=True, joints=(), low=None, seed=0, along=10, around=5, fade="#ffffff", gc="#8a6f4c", extra=None):
    """joints = [(z or x, width, strength)] places where the cloth wrinkles more."""
    b = hx(c)

    def paint(q):
        P = q.P
        col = np.broadcast_to(b, P.shape).copy() if pattern is None else pattern(q)
        n = fbm(P, 11, seed, 4)
        col = col * (.84 + .32 * n)[..., None] * (.90 + .20 * n3(P, 330, seed + 13))[..., None]
        k = np.ones(q.u.shape) * .8
        ax = P[..., 2] if np.ptp(P[..., 2]) >= np.ptp(P[..., 0]) * .9 else np.abs(P[..., 0])
        for p, w, a in joints:
            k = k + a * gs(ax - p, w)
        h = (folds(q, fold * 1.5, along, around, seed) + folds(q, fold * .8, along * 2.3, around * 1.6, seed + 7, .5) + drape(q, fold * .7, 15, 2, seed + 5)) * k
        col = col * (1 - .34 * np.clip(-h / max(fold, 1e-5) - .1, 0, 1))[..., None]
        if q.fold is not None:
            h = h * .22 + .0011 * (ridge(fbm(P, (34, 34, 16), seed + 21, 3)) ** 3 - .25)
            e = np.clip(q.fold / .006, -1, 1)
            col = col * (1 + .06 * np.clip(e, 0, 1) - .22 * np.clip(-e, 0, 1))[..., None]
            col = mix(col, hx(fade), np.clip(e, 0, 1) * wear * .8)
        col = mix(col, hx(fade), (step(.55, .85, fbm(P, (26, 26, 9), seed + 8, 3)) * .5 + np.clip(h / max(fold, 1e-5), 0, 1) * .5) * wear)
        if hem:
            for d in (q.v * 1., 1 - q.v):
                r, m = seam((d * (q.P.shape[0] and 1) - .0) * 1e3, 1, 0)
        if extra:
            col, h = extra(q, col, h)
        if grime:
            col = dirt(q, col, grime, gc, low=low)
        return col, h
    return paint


def denim(c, **k):
    k = {"wear": .30, "fade": "#aebccb", "fold": .004, **k}
    base = cloth(c, **k)

    def paint(q):
        col, h = base(q)
        t = n3(st2(q.s * 1., q.t * .25), 420, 4)
        return col * (.86 + .28 * t)[..., None], h
    return paint


def decorate(base, *fs):
    def paint(q):
        col, h = base(q)
        for f in fs:
            col, h = f(q, col, h)
        return col, h
    return paint


def line(d, col, h, thread=None, w=.0011, deep=.0018, two=False):
    """A seam along the zero line of d (metres)."""
    h = h - deep * np.exp(-(d / w) ** 2)
    if thread:
        col = mix(col, hx(thread), step(.0010, .0004, np.abs(d - .004)) * .6)
        if two:
            col = mix(col, hx(thread), step(.0010, .0004, np.abs(d - .008)) * .6)
    return col * (1 - .35 * np.exp(-(d / (w * 1.4)) ** 2))[..., None], h


def placket(x=0., buttons="#e0d8c4", n=6, z0=.98, z1=1.43, w=.016, thread=None):
    def f(q, col, h):
        P = q.P
        fr = P[..., 1] < 0
        col2, h2 = line(P[..., 0] - x - w, col, h, thread)
        col2, h2 = line(-(P[..., 0] - x + w), col2, h2, thread)
        m = fr * (np.abs(P[..., 0] - x) < w * 1.6)
        col, h = mix(col, col2, m), np.where(m, h2, h) + .0012 * fr * step(w, w - .002, np.abs(P[..., 0] - x))
        if buttons:
            zz = np.linspace(z0, z1, n)
            d = np.min([np.hypot(P[..., 0] - x, P[..., 2] - b) for b in zz], axis=0)
            col = mix(col, hx(buttons), fr * step(.0062, .0052, d))
            col = mix(col, hx(buttons) * .3, fr * step(.0016, .0009, np.abs(d - .0022)) * step(.0032, .0026, d))
            h = h + fr * .0016 * step(.0064, .0050, d)
        return col, h
    return f


def pocket(cx, cz, w, h_, flap=.0, thread=None, button=None, front=True, pleat=False, shade=.92):
    """A sewn-on pocket: relief and seams."""
    def f(q, col, h):
        P = q.P
        fr = (P[..., 1] < .0) if front else (P[..., 1] > 0)
        x, z = P[..., 0] - cx, P[..., 2] - cz
        d = np.maximum(np.abs(x) - w / 2, np.abs(z) - h_ / 2)
        d = np.maximum(d, (np.abs(x) + np.abs(np.minimum(z, 0)) - (w / 2 + h_ / 2 - .012)) * .7)
        m = fr * step(.0006, -.0006, d)
        h = h + .0024 * m
        col = mix(col, col * shade, m)
        col = mix(col, hx(thread) if thread else col * 1.35, fr * step(.0010, .0005, np.abs(d + .0045)) * .55)
        col = col * (1 - .45 * fr * np.exp(-((d - .0006) / .0016) ** 2))[..., None]
        if pleat:
            col, h = col * (1 - .3 * m * step(.0015, .0006, np.abs(np.abs(x) - .010)))[..., None], h + .001 * m * step(.010, .008, np.abs(x))
        if flap:
            e = z - (h_ / 2 - flap) + .010 * (1 - np.abs(x) / (w / 2))
            k = m * step(-.0005, .0005, e)
            h = h + .0022 * k
            col = col * (1 - .45 * m * np.exp(-((e + .0012) / .0016) ** 2))[..., None]
            if button:
                b = step(.0060, .0048, np.hypot(x, e - .010))
                col, h = mix(col, hx(button), b * m), h + .0014 * b * m
        return col, h
    return f


def tear(cx, cz, w, h_, skin, front=True):
    """A rip: white threads across the skin."""
    def f(q, col, h):
        P = q.P
        fr = (P[..., 1] < .0) == front
        x, z = P[..., 0] - cx, P[..., 2] - cz
        r = np.hypot(x / w * 2, z / h_ * 2) + .5 * (fbm(P, 90, 5, 3) - .5)
        m = fr * step(1, .88, r)
        rim = fr * np.exp(-((r - 1) / .16) ** 2)
        col = mix(col, hx("#cfd2d0"), rim * .7)
        th = stripes(z + .0015 * np.sin(x * 120), .0062, .40, .15)
        return mix(col, mix(np.broadcast_to(hx(skin) * .75, col.shape), hx("#c9c8c2"), th), m), h - .002 * m * (1 - th) + .001 * rim
    return f


def patchon(cx, cz, w, h_, c, front=True, thread="#d9c9a0"):
    def f(q, col, h):
        P = q.P
        fr = (P[..., 1] < 0) == front
        d = np.maximum(np.abs(P[..., 0] - cx) - w / 2, np.abs(P[..., 2] - cz) - h_ / 2) + .003 * (fbm(P, 60, 3, 2) - .5)
        m = fr * step(.0006, -.0006, d)
        col = mix(col, hx(c) * (.75 + .5 * fbm(P, 50, 6, 3))[..., None], m)
        st = fr * step(.0042, .0032, np.abs(d)) * (stripes(P[..., 0], .0085, .25, .1) * (np.abs(P[..., 2] - cz) > h_ / 2 - .006) + stripes(P[..., 2], .0085, .25, .1) * (np.abs(P[..., 0] - cx) > w / 2 - .006))
        return mix(col, hx(thread), np.clip(st, 0, 1) * .9), h + .0018 * m + .001 * np.clip(st, 0, 1)
    return f


def jeans(c="#54585c", sd_seam=True, pockets=True):
    def f(q, col, h):
        P = q.P
        X = np.abs(P[..., 0])
        fr = P[..., 1] < .0
        a = np.abs(q.a) - PI / 2
        if np.ptp(P[..., 2]) > .25:                                       # a leg: the seams at its sides
            col, h = line(a * .07, col, h, "#a08a60", two=False)
        else:
            col, h = line(np.where(fr, P[..., 0], 1), col, h, "#a08a60")
        if pockets:
            d = np.hypot((X - .150) / 1.0, (P[..., 2] - .965) * .9) - .070
            m = fr * (P[..., 2] > .88)
            c2, h2 = line(d, col, h, "#a08a60", two=True)
            col, h = mix(col, c2, m), np.where(m, h2, h)
        return col, h
    return f


def tank(s, base, skin, neck=1.385, arm=.120, back=1.40, edge=None, scoop=.075, w=.0055):
    """A sleeveless top painted on the body, with a real edge. scoop = half width of the neck opening."""
    def paint(q):
        c1, h1 = base(q)
        c2, h2 = skin(q)
        P = q.P
        X, z = np.abs(P[..., 0]), P[..., 2]
        fr = P[..., 1] < .018
        nz = np.where(fr, neck, back)
        d1 = (np.hypot(X / (scoop * 1.03), np.clip(1.488 - z, 0, 1) / (1.488 - nz)) - 1) * scoop                # > 0 in the cloth outside the round opening
        d2 = arm + .030 * step(1.34, 1.24, z) ** 1. + .25 * np.clip(1.30 - z, 0, 1) - X
        d = np.minimum(d1, d2)
        m = step(-.0018, .0018, d)
        rim = m * step(w * 1.3, w * 1.1, d)
        if edge:
            c1 = mix(c1, hx(edge), rim)
        else:
            c1 = c1 * (1 - .25 * np.exp(-((d - w * 1.2) / .0012) ** 2))[..., None]
        sh = np.exp(-np.clip(-d, 0, 1) / .004) * (1 - m)
        h2 = h2 - .0022 * gs(np.hypot(0, z - (1.433 - .10 * np.clip(.11 - X, 0, 1))), .006) * fr * 0
        # collar bones and breast bone of the bare part
        cb = fr * gs(z - (1.418 + .13 * (X - .03)), .0065) * step(.012, .03, X) * step(.15, .11, X)
        h2 = h2 + .0032 * cb - .0025 * fr * gs(z - (1.404 + .13 * (X - .03)), .009) * step(.02, .05, X)
        c2 = c2 * (1 - .35 * sh)[..., None]
        return mix(c2, c1, m), h1 * m + h2 * (1 - m) + .0022 * m + .0012 * rim
    return paint


# ---------------------------------------------------------------- faces
def face(tone, seed=0, brow="#17110e", browk=1., lips="#a4564a", beard=None, stub=0., old=0., make=0., smut=0., fr=.0, eye=1., tilt=1., smile=0., shade=None, iris="#2a170d", bag=.3):
    """The painted part of the face. stub = shadow of the beard, shade = (Hairline, colour) under the hair."""
    c = hx(tone)
    base = skinpaint(tone, seed, age=old * .5, freckle=fr)

    def paint(q):
        P = q.P
        x, y, z = P[..., 0] / FACE, P[..., 1], P[..., 2]
        X = np.abs(x)
        col, h = base(q)
        F = step(-.045, -.062, y)
        red = gs(X - .043, .020) * gs(z - 1.620, .018) + .8 * gs(X, .014) * gs(z - 1.610, .012) + .5 * gs(X - .078, .010)
        col = mix(col, c * np.array([1.10, .78, .70]), np.clip(red * (.17 + .20 * make), 0, 1))
        col = col * (1 - .16 * F * gs(X - .0315, .020) * gs(z - 1.653, .013))[..., None]
        # the eyes
        z0 = 1.6505
        hw, hu, hl = .0152 * eye, .0062 * eye, .0043 * eye
        E = (X - .0318) / hw
        b = np.clip(1 - E * E, 0, 1)
        ti = .0013 * tilt * E
        zu, zl = z0 + .70 * hu * b ** .62 + ti, z0 - .88 * hl * b ** .8 + ti
        ins = F * (b > 0) * step(-.0003, .0003, np.minimum(zu - z, z - zl))
        r = np.hypot(X - .0315, z - z0 - .0006)
        w = hx("#d6cbbf") * (1 - .35 * step(.0045, 0, zu - z))[..., None]
        w = mix(w, hx("#c98f7c"), step(.75, 1, np.abs(E)) * .6)
        ir = mix(np.broadcast_to(hx(iris), P.shape), hx(iris) * 2.0, step(.0022, .0050, r) * .7)
        ir = mix(ir, hx("#060403"), step(.0027, .0023, r) + step(.0046, .0058, r) * .8)
        w = mix(w, ir, step(.0065, .0060, r))
        gl = np.hypot(x - np.sign(x) * .0315 + .0019, z - z0 - .0027)
        w = mix(w, np.ones(3), step(.0015, .0009, gl))
        col = mix(col, w, ins)
        lid = F * (np.abs(E) < 1.10)
        up = np.abs(z - zu)
        col = mix(col, hx("#120b08"), lid * step(.0017 + .0006 * make + .0006 * np.clip(E, 0, 1), .0007, up) * .95)
        col = mix(col, c * .45, lid * step(.0011, .0004, np.abs(z - zl)) * .55)
        cr = np.abs(z - (zu + .0040 * (1 - .45 * np.abs(E))))
        col = col * (1 - .38 * lid * step(.0014, .0003, cr))[..., None]
        if make:
            col = mix(col, hx("#3a2018"), lid * step(.0065, .0005, z - zu) * (z > zu) * .30 * make)
        h = h + lid * (.0010 * gs(z - zu - .0019, .0016) + .0007 * gs(z - zl + .0016, .0015) - .0010 * step(.0014, .0003, cr)) - .0006 * ins
        col = col * (1 - .20 * (bag + old) * F * gs(z - (z0 - .0105 - .0025 * (1 - E * E)), .0022) * (np.abs(E) < 1.05))[..., None]
        h = h - .0010 * (bag + old) * F * gs(z - (z0 - .0110 - .0025 * (1 - E * E)), .0016) * (np.abs(E) < 1.0)
        # eyebrows
        k = (X - .0130) / .0385
        bz = 1.6680 + .0042 * np.sin(np.clip(k, 0, 1.2) * 2.2) - .0045 * np.clip(k - .62, 0, 1) * 2
        th = .0050 * browk * np.clip(1 - (2 * k - .7) ** 2 * .35, .15, 1) * step(1.06, .75, k)
        ha = n3(np.stack([X * 1 + (z - bz) * .8, z * .25, 0 * z], -1), 900, 4)
        bm = F * (k > -.04) * (k < 1.05) * step(th, th * .45, np.abs(z - bz)) * (.45 + .75 * ha)
        col = mix(col, hx(brow), np.clip(bm, 0, 1) * .93)
        h = h + .0006 * bm
        # nose
        col = mix(col, c * .22, F * gs(X - .0085, .0036) * gs(z - 1.6012, .0021) * (y > -.1225) * .9)
        h = h - .0010 * F * gs(np.hypot((X - .0232) * 1.0, z - 1.6065), .0028)
        # mouth
        M = x / (.0245 + .005 * smile)
        m = np.clip(1 - M * M, 0, 1)
        mz = 1.5797 + (.0032 * smile + .0006) * M * M - .0007 * np.cos(x * 420) * (X < .008)
        lu, ll = .0068 * m ** .8 * (1 - .22 * np.exp(-(x / .0032) ** 2)), .0088 * m ** .6
        L = F * (m > 0) * step(-.0006, .0008, np.minimum(mz + lu - z, z - mz + ll))
        lc = mix(np.broadcast_to(hx(lips), P.shape), hx(lips) * 1.28, gs(z - mz + .0042, .0024)) * (.9 + .2 * n3(P, (600, 200, 120), 3))[..., None]
        col = mix(col, lc, L * (.55 + .35 * make))
        if smile > .6:
            te = F * step(0, .0008, np.minimum(mz + .0016 * m + .0004 - z, z - mz + .0042 * m)) * step(.80, .70, np.abs(M))
            col = mix(col, hx("#efe8dc") * (1 - .25 * stripes(x, .0062, .08, .08))[..., None], te)
            col = mix(col, hx("#3a1512"), F * (np.abs(M) < .96) * np.maximum(step(.0009, .0004, np.abs(z - mz - .0016 * m - .0004)), step(.0009, .0004, np.abs(z - mz + .0043 * m))) * .8)
        else:
            col = mix(col, hx("#35120f"), F * (np.abs(M) < 1.06) * step(.0011, .0003, np.abs(z - mz)) * .85)
            h = h - .0010 * F * (np.abs(M) < 1) * step(.0016, .0003, np.abs(z - mz))
        # folds of age and of a smile
        q1 = np.clip((1.611 - z) / .034, 0, 1)
        nf = F * np.exp(-((X - (.0215 + .0120 * q1 ** .8)) / .0016) ** 2) * (z < 1.611) * (z > 1.577)
        a = .25 + old * .9 + .35 * smile
        h, col = h - .0015 * a * nf, col * (1 - .22 * a * nf)[..., None]
        if old:
            fz = F * step(1.682, 1.690, z) * step(1.730, 1.715, z) * ridge((z * 105 + .5 * n3(P, 40, 6)) % 1) ** 4
            h, col = h - .0011 * old * fz, col * (1 - .20 * old * fz)[..., None]
            cf = step(.050, .056, X) * step(.074, .066, X) * gs(z - 1.650, .012) * ridge(((z - 1.650) / (X - .030) * 3.2) % 1) ** 5
            h, col = h - .0009 * old * cf, col * (1 - .18 * old * cf)[..., None]
        # beard shadow
        if stub:
            j = F * 1. + (1 - F) * step(.0, -.03, y)
            s1 = j * step(1.598, 1.588, z + .25 * np.clip(X - .03, 0, 1)) * np.where(m > 0, step(.0, .0015, np.abs(z - mz) - .0086 * m ** .5), 1)
            s1 = np.maximum(s1, F * step(.030, .024, X) * (z > mz + lu) * step(1.5985, 1.5955, z))
            col = mix(col, hx("#2c2622"), np.clip(s1, 0, 1) * stub * (.35 + .65 * n3(P, 800, 7)))
        if shade:
            k = shade[0](q)
            col = mix(col, hx(shade[1]), np.clip(k, 0, 1) * shade[2] * (.75 + .25 * n3(P, 900, 7)))
        if smut:
            for i, (sx, sz, r0) in enumerate(((.040, 1.612, .016), (-.030, 1.690, .012), (.052, 1.640, .008))):
                col = mix(col, hx("#2e2a28"), F * step(1, .2, np.hypot(x - sx, z - sz) / r0 + 1.1 * (fbm(P, 110, i, 3) - .4)) * smut)
        return col, h
    paint.o = dict(seed=seed, old=old, stub=stub, shade=shade, iris=iris)
    return paint


def head_parts(H, paint, tone, ears=True, ring=None, res=(120, 92)):
    from portrait import head
    return head(H.h, tone, paint.o, ring)


# ---------------------------------------------------------------- hair
def through_(R, n=24):
    v = np.linspace(0, 1, len(R))
    return np.stack([np.interp(np.linspace(0, 1, n), v, R[:, i]) for i in range(3)], 1) if len(R) > 8 else through(R, np.linspace(0, 1, n))


class Hair:
    """line = height of the hair line for the angles A (0 = front, pi = back)."""
    A = np.array([0, .35, .62, .86, 1.08, 1.26, 1.42, 1.62, 1.85, 2.2, 2.7, PI])

    def __init__(s, H, color, line=None, grey=0., grey_c="#a9a49b", seed=0, streak=None, high=0.):
        s.H, s.c, s.seed, s.L = H, hx(color), seed, []
        s.line = np.array(line or [1.7150, 1.7160, 1.7020, 1.676, 1.648, 1.624, 1.611, 1.666, 1.650, 1.584, 1.560, 1.553]) + high * np.array([1, 1, 1, .8, .5, .2, 0, 0, 0, 0, 0, 0])
        s.grey, s.gc, s.streak, s.rng = grey, hx(grey_c), streak, np.random.default_rng(seed + 5)

    def over(s, P):
        a = np.abs(np.arctan2(P[..., 0], -(P[..., 1] - C0[1])))
        return P[..., 2] - np.interp(a, s.A, s.line)

    def mask(s, soft=.006):
        return lambda q: step(-soft, soft, s.over(q.P) + .006 * (fbm(q.P, 120, 3, 3) - .5))

    def color(s, q, v, k):
        """Strands: k = across (0..1 or more), v = along."""
        t = n3(st2(k, v * 2.5), 1., s.seed) * .6 + .4 * n3(st2(k * 2.3, v * 4), 1., s.seed + 3)
        t2 = n3(st2(k * 2.7 + 9, v * 1.2), 1., s.seed + 1)
        col = s.c * (.70 + 1.15 * t * t2)[..., None]
        if s.grey:
            g = step(.40 - s.grey * .4, .95 - s.grey * .4, n3(st2(k * 1.6 + 40, v * 1.0), 1, 8)) * min(1, s.grey * 1.6)
            col = mix(col, s.gc * (.75 + .4 * t)[..., None], g)
        return col, .0012 * (t - .5) + .0008 * (t2 - .5)

    def cap(s, thick=.007, res=(84, 60), curls=0., buzz=False, lowk=.34, puff=None):
        """The mass of the hair on the skull."""
        H = s.H

        def f(u, v):
            a, t = (u - .5) * 2 * PI, PI * (.22 + .78 * v)
            P = H.at(a, t)
            k = step(-.004, .010, s.over(P))
            o = -.010 + (thick + .010) * k
            if puff:
                o = o + k * puff(a, P[..., 2])
            o = o - .022 * step(-.012, -.040, s.over(P)) * (np.abs(a) < 1.2)
            return P + H.dir(a, t) * o[..., None]

        def paint(q):
            if buzz:
                n = .6 * n3(q.P, (900, 900, 420), 3) + .4 * n3(q.P, 260, 4)
                ed = step(.016, .0, s.over(q.P))
                a = .55 * n3(q.P, (1100, 1100, 500), 8) + .45 * n3(q.P, 520, 9)
                lim = .30 + .34 * step(.022, .002, s.over(q.P) + .010 * (fbm(q.P, 70, 12, 3) - .5))
                return s.c * (.75 + 1.5 * n)[..., None] * (1 + .3 * ed)[..., None], (np.clip((a - lim) * 6 + .5, 0, 1) - .5) * .008
            b = np.arctan2(q.P[..., 0], -(q.P[..., 1] - .03))
            col, h = s.color(q, q.v, b * 75)
            if curls:
                w = fbm(q.P, 85, 5, 2)
                col, h = col * (.45 + 1.0 * ridge(w))[..., None], curls * (ridge(w) - .5)
            return col * .88, h
        p = Part(f, res, paint, only("head"), "Hair" if buzz else "Fabric", 4, 2.2 if buzz else .9, low=lowk, far=.16, lift=0 if buzz else 1)
        p.hair = buzz
        return p

    # a lock: a ribbon that lies on the skull, its strands cut out of the picture (the relief channel of hair is its opacity)
    def lock(s, P, w, th, lv=0, streak=False, fn=None, tip=.25, n=12, grow=.55, solid=False):
        P = np.array(P, float)
        C = np.array([0, .0, np.clip(P[:, 2].mean(), 1.45, 1.70)])
        N = unit(P - C)
        if solid:
            f, res, wrap = sweep(P, w / 2, th / 2 * .72, ups=N, taper=lambda v: np.interp(v, [0, .12, .5, .8, 1], [grow, .9, 1, .8, tip]) * 1.25, n=2.), (8, int(n * 1.6)), True
        else:
            m = len(P) - 1
            T = unit(np.gradient(P, axis=0))
            S = unit(np.cross(T, N))
            tw = s.rng.normal(0, .28)
            S = unit(S * np.cos(tw) + np.cross(T, S) * np.sin(tw))
            G = np.stack([through_(P), through_(S), through_(unit(np.cross(S, T)))])
            sg = np.sign((G[2] * through_(N)).sum())

            def f(u, v):
                k = np.clip(v, 0, 1) * (G.shape[1] - 1)
                p, e, o = (np.stack([ndimage.map_coordinates(g[:, i], [k.ravel()], order=1).reshape(k.shape) for i in range(3)], -1) for g in G)
                x = (u - .5) * 2
                W = w * .74 * np.interp(v, [0, .15, .5, .85, 1], [max(grow, .75), 1, 1.05, 1., max(tip, .6)])
                return p + e * (x * W)[..., None] + sg * o * (-.30 * W * x * x + th * .15)[..., None]
            res, wrap = (3, max(4, min(int(n * .9), 2 * m))), False
        kind = "streak" if streak else f"lock{s.rng.integers(3)}" if not solid else "solid"
        sd = int(kind[-1]) if kind[-1].isdigit() else 0

        def paint(q):
            col, h = s.color(q, q.v * 1.0, q.u * 34 + 3 + sd * 50)
            if streak:
                col = (q.P[..., 2:3] * 0 + hx(s.streak)) * (.55 + .8 * n3(st2(q.u * 12, q.v * 2.5), 1., 3))[..., None]
            col = col * (.62 + .38 * step(.0, .30, q.v))[..., None]
            if solid:
                return col * (.70 + .30 * np.clip(np.cos(q.a), -1, 1))[..., None], h
            x = np.abs(q.u - .5) * 2
            a = .62 * n3(st2(q.u * 30 + sd * 31 + .8 * np.sin(q.v * 3 + sd), q.v * 1.6), 1., 21) + .38 * n3(st2(q.u * 64 + sd * 17, q.v * 2.2), 1., 22)
            th_ = .20 + .34 * x ** 2.2 + .30 * step(.55, 1., q.v) + .12 * step(.12, .0, q.v)
            return col * (.75 + .5 * a)[..., None], (np.clip((a - th_) * 7 + .5, 0, 1) - .5) * .008
        p = Part(f, res, paint, fn or (w_head if P[:, 2].min() < 1.55 else only("head")), "Fabric" if solid else "Hair", 4, 3. if solid else 4.5, wrap=wrap, share=kind, hint=None if solid else unit(N.mean(0)), low=.6 if solid else .8, far=.4 if solid else .5, lv=lv, lift=0)
        p.hair = not solid
        return p

    def finish(s, L, k1=.6, k0=.16):
        """Near and far levels: fewer and wider locks."""
        n = len(L)
        for i, (P, w, th, kw) in enumerate(L):
            s.L.append(s.lock(P, w, th, lv=2, **kw))
            d = unit(np.array(P[len(P) // 2]) - C0)
            for j in range(1 if len(P) > 5 else 0):                              # the finest level has twice as many, next to the first
                r = s.rng
                s.L.append(s.lock(np.array(P, float) + r.normal(0, .0035, 3) + d * r.uniform(-.004, .003) + np.linspace(0, 1, len(P))[:, None] * r.normal(0, .007, 3), w * .8, th, lv=2, **kw))
        for lv, k, g in ((1, k1, 1.3), (0, k0, 2.4)):
            m = max(3, int(n * k)) if k else 0
            for i in range(m):
                P, w, th, kw = L[int(i * n / m)]
                p = s.lock(P, w * g, th * 1.5, n=10, **kw)
                p.only, p.lv = lv, lv
                s.L.append(p)
        return s.L

    def down(s, n, end, off=.010, flare=.0, wave=0., wf=3., w=.017, th=.008, th0=(.60, .97), flick=0., jit=.25, part=None, face=.0, curl=0., rand=.02, skip=None, clear=0.):
        """Locks from the crown downwards: end(|a|, side) = height of their tips."""
        L, r = [], s.rng
        for i in range(n):
            a0 = (i + r.random()) / n * 2 * PI - PI
            if skip and skip(a0):
                continue
            t0 = PI * (th0[0] + (th0[1] - th0[0]) * r.random() ** .8)
            ze = end(a0 if not clear else np.sign(a0 - (part or 0)) * max(abs(a0), clear)) + r.normal(0, rand)
            if s.H.at(a0, np.array(t0))[2] < ze + .012:
                continue
            a1 = a0 + r.normal(0, jit)
            if part is not None:                                              # falls to both sides of a parting
                a1 = a1 + .35 * np.sign(a0 - part) * np.exp(-((a0 - part) / .6) ** 2)
            t = t0
            P, k, m = [], 0, 11
            zs = s.H.at(a0, np.array(t0))[2]
            ph = r.random() * 6
            for j in range(m + 1):
                v = j / m
                z = zs + (ze - zs) * v ** (1.15)
                a = a0 + (a1 - a0) * v
                if clear:                                                     # swept aside, off the face
                    sg = np.sign(a0 - (part or 0))
                    a = sg * max(sg * a, clear * step(1.745, 1.69, z))
                # where the skull has this height
                T = np.linspace(.30 * PI, PI, 60)
                Z = s.H.at(np.full(60, a), T)[:, 2]
                t = np.interp(z, Z, T)
                q = s.H.at(a, np.array(t))
                if z < 1.60:
                    b = np.interp(z, [1.40, 1.50, 1.60], [.082, .070, .082])
                    p0 = s.H.at(a, np.array(np.interp(1.60, Z, T)))
                    rr = np.hypot(p0[0], p0[1] - .005) * .35 + b * .65
                    q = np.array([rr * np.sin(a), .008 - rr * np.cos(a), z])
                d = s.H.dir(a, np.array(t))
                o = off * (.5 + .9 * np.sin(min(1, v * 1.4) * PI / 2)) * (.75 + .5 * r.random()) + flare * v ** 2 + flick * v ** 4
                e = np.array([np.cos(a), np.sin(a), 0])
                wv = wave * np.sin(v * wf * 2 * PI + ph) * v
                q = q + np.array([d[0], d[1], max(d[2], 0) * (1 - v)]) * o + e * wv
                if curl:
                    q = q + curl * (e * np.cos(v * 14 + ph) + np.array([d[0], d[1], .4]) * np.sin(v * 14 + ph))
                P.append(q)
            kw = {}
            if s.streak is not None and face and 0.15 < a0 < .15 + face:
                kw["streak"] = True
            L.append((P, w * (.7 + .6 * r.random()), th, kw))
        return L

    def back_to(s, K, n, f0=-1., w=.015, th=.0035, off=.006, sides=True):
        """Combed from the hair line all round to the knot K."""
        L, r = [], s.rng
        K = np.array(K, float)
        for i in range(n):
            a = (i + .5 * r.random()) / n * 2 * PI - PI
            if abs(a) > 2.6 and K[2] < 1.66:
                continue
            z = np.interp(abs(a), s.A, s.line) + .002
            T = np.linspace(.30 * PI, PI, 60)
            t = np.interp(z, s.H.at(np.full(60, a), T)[:, 2], T)
            p = s.H.at(a, np.array(t), .003)
            P = [p]
            d0, d1 = unit(p - C0), unit(K - C0)
            for v in (.2, .4, .6, .8):
                d = unit(d0 * (1 - v) + d1 * v + np.array([0, 0, .25 * np.sin(v * PI)]))
                aa, tt = np.arctan2(d[0], -d[1]), np.arccos(-d[2])
                P.append(s.H.at(aa, np.array(tt), off * (.8 + .5 * r.random())))
            P.append(K + r.normal(0, .004, 3))
            L.append((P, w * (.8 + .5 * r.random()), th, {"grow": .35, "tip": .7}))
        return L

    def tail(s, K, n, length, spread=.035, wave=.012, out=(0, .07, 0), w=.018, gather=.3):
        L, r = [], s.rng
        for i in range(n):
            a, q = r.random() * 2 * PI, np.sqrt(r.random()) * spread
            l = length * (.75 + .35 * r.random())  # noqa: E741
            ph = r.random() * 6
            P = []
            for v in np.linspace(0, 1, 9):
                x = np.array(K) + np.array(out) * np.sin(min(1, v * 2.2) * PI / 2) + [0, 0, .022 * np.sin(min(1, v * 4) * PI) - l * v ** 1.25]
                k = gather + (1 - gather) * np.sin(min(1, v * 1.5) * PI / 2)
                P.append(x + np.array([np.cos(a) * q * k, np.sin(a) * q * k * .7, 0]) + np.array([np.sin(ph + v * 8), np.cos(ph + v * 7), 0]) * wave * v)
            L.append((P, w * (.7 + .6 * r.random()), .008, {"fn": s._tailw}))
        return L

    @staticmethod
    def _tailw(P):
        W = only("head")(P)
        k = np.clip((1.52 - P[:, 2]) / .14, 0, 1)[:, None] * .75
        return W * (1 - k) + only("spine_05")(P) * k

    def bun(s, K, r0, n, mess=.3):
        L, r = [], s.rng
        for i in range(n):
            ax = unit(r.normal(0, 1, 3) + [0, 0, .4])
            e1 = unit(np.cross(ax, [.3, .2, .9]))
            e2 = np.cross(ax, e1)
            t0, R = r.random() * 6, r0 * (.72 + .30 * r.random())
            P = [np.array(K) + R * (e1 * np.cos(t0 + v * 4.0) + e2 * np.sin(t0 + v * 4.0)) + ax * r0 * .25 * (v - .5) for v in np.linspace(0, 1, 9)]
            if r.random() < mess * .4:
                P[-1] = P[-1] + unit(P[-1] - np.array(K)) * r0 * .8
            L.append((P, r0 * .42, r0 * .22, {"fn": only("head")}))
        return L

    def strands(s, L, w=.0045):
        """Loose single strands: points given one by one."""
        return [(np.array(P, float), w, .003, {"grow": .6, "tip": .1}) for P in L]

    def ball(s, K, r0):
        def paint(q):
            return s.color(q, q.v, q.u * 40)[0] * .7, 0.
        return Part(ball(K, r0), (24, 16), paint, only("head"), "Fabric", 4, .7, low=.5)


def whiskers(H, hair, n, kind, seed=3, size=1.):
    """Moustache or chin beard as small locks on the face."""
    r, L = np.random.default_rng(seed), []
    for i in range(int(n * 1.7)):
        g = 1 if i % 2 else -1
        u = r.random()
        if kind == "mous":                                                     # from under the nose outwards, its tips hang over the corners of the mouth
            x0, z0 = .002 + .020 * u, 1.5922 - .0045 * u - .003 * r.random()
            dx, dz = .0095 + .003 * r.random(), -.0065 - .0055 * u
            q = [(g * (x0 + dx * v), z0 + dz * v ** 1.3) for v in (0, .35, .7, 1)]
            off = (.0012, .0052 * size, .0050 * size, .0020)
            w = .0038
        elif kind == "goat":
            x0, z0 = .019 * (2 * u - 1), 1.5655 - .010 * r.random()
            l = (.022 + .010 * r.random()) * (1 - .6 * (x0 / .019) ** 2)  # noqa: E741
            q = [(x0 * (1 - .35 * v), z0 - l * v) for v in (0, .35, .7, 1)]
            off = (.0010, .0050 * size, .0075 * size, .0060 * size)
            w = .0040
        else:                                                                 # full: cheeks and jaw
            a = (.25 + .95 * u) * g
            x0 = .066 * np.sin(a)
            z0 = 1.560 + .034 * abs(np.sin(a)) ** 3 - .030 * r.random()
            q = [(x0 * (1 - .05 * v), z0 - .016 * v) for v in (0, .35, .7, 1)]
            off = (.0002, .0018 * size, .0022 * size, .0012)
            w = .0038
        P = H.front(np.array([p[0] for p in q]), np.array([p[1] for p in q]), np.array(off))
        L.append((P, w * (.8 + .4 * r.random()), .0026, {"fn": only("head"), "grow": .5}))
    return L


# ---------------------------------------------------------------- feet
def _mirror(f, g):
    def h(u, v):
        P = f(u, v)
        return P if g > 0 else P * [-1, 1, 1]
    return h


FX = .116


def outline(a, z, w=.098, l0=.078, l1=-.190, grow=0.):
    """Shape of a sole seen from above (left foot): a = 0 in front."""
    y = np.where(np.cos(a) > 0, -.055 + (l1 - grow + .055) * np.abs(np.cos(a)) ** .85, -.055 + (l0 + grow + .055) * np.abs(np.cos(a)) ** .75)
    k = np.interp(y, [-.20, -.15, -.11, -.05, .02, .08], [.94, 1.06, 1.05, .86, .74, .76])
    bend = np.interp(y, [-.20, -.12, -.05, .08], [-.010, .001, .004, -.002])
    return np.stack([FX + bend + (w / 2 + grow) * k * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .72, y, z + 0 * a], -1)


def sole(z0, z1, paint, grow=.004, heel=.0, lay_="Rubber"):
    o = []
    for sd, g in SIDES:
        def f(u, v):
            a = (u - .5) * 2 * PI
            k = np.interp(v, [0, .25, .3, .7, .75, 1], [0, .97, 1, 1, .97, .0])
            z = np.interp(v, [0, .25, .32, .68, .75, 1], [z0, z0, z0 + .002, z1 - .002, z1, z1])
            P = outline(a, z, grow=grow)
            c = np.array([FX, -.055, 0])
            P = c * [1, 1, 0] + (P - c * [1, 1, 0]) * np.stack([k, k, np.ones_like(k)], -1)
            P[..., 2] += heel * step(-.03, .03, P[..., 1]) * (v > .5)
            return P
        p = Part(_mirror(f, g), (48, 12), paint, w_foot(sd), lay_, 0, .8, low=.42, far=.25, share="sole")
        p.k = 1
        o.append(p)
    return o


def upper(rows, paint, lay_="Leather", slot=0, share=None, n=2.5, res=(36, 30)):
    """Body of a shoe from heel to toe: rows (y, bottom, top, width)."""
    o = []
    R = np.array(rows, float)
    for sd, g in SIDES:
        def f(u, v):
            y, b, t, w = np.moveaxis(through(R, v), -1, 0)
            a = (u - .5) * 2 * PI
            bend = np.interp(y, [-.20, -.12, -.05, .08], [-.010, .001, .004, -.002])
            return np.stack([FX + bend + w / 2 * pw(np.sin(a), n), y + 0 * a, (b + t) / 2 + (t - b) / 2 * pw(np.cos(a), n)], -1)
        o.append(Part(_mirror(f, g), res, paint, w_foot(sd), lay_, slot, 1.1, low=.38, far=.2, share=share, keys=len(R) - 1))
    return o


SHOE = [(.080, .03, .05, .01), (.076, .016, .095, .045), (.055, .012, .115, .070), (.02, .012, .118, .078), (-.03, .012, .100, .080), (-.08, .012, .078, .090), (-.125, .012, .064, .100), (-.165, .012, .054, .090), (-.186, .016, .042, .062), (-.193, .024, .030, .01)]


def shaft(s, z1, off, paint, lay_="Leather", top=.004, slot=0, flare=0., res=(36, 24), z0=.075):
    """Leg of a boot."""
    o = []
    for sd, g in SIDES:
        def f(u, v, g=g):
            k = np.clip(v / .93, 0, 1)
            z = z0 + (z1 - z0) * k
            m = np.clip((v - .93) / .07, 0, 1)
            return s.legs(z - .015 * m, (u - .5) * 2 * PI, (off + flare * k + top * step(.90, .96, k)) * (1 - m) - .004 * m, g)
        o.append(Part(f, res, paint, w_foot(sd), lay_, slot, 1., low=.38, far=.2))
    return o


def laces(s, z1, off, c, n=7, z0=.10):
    """Zigzag up the shaft and over the instep."""
    o = []
    for sd, g in SIDES:
        P, N = [], []
        for i in range(n * 2):
            t = i / (n * 2 - 1)
            x = (-1 if i % 2 else 1) * .020
            z = .070 + (z1 - .012 - .070) * t
            if z < .115:
                q = np.array([g * (FX + x), -.100 + .075 * (z - .07) / .045, z + .012])
                nn = np.array([0, -.5, .85])
            else:
                q = s.legs(np.array(z), np.array(x / .04), off + .003, g)
                nn = np.array([0, -1, 0.])
            P.append(q)
            N.append(nn)
        o.append(Part(sweep(P, .0024, .0017, ups=N, n=2), (6, n * 8), plain(c), w_foot(sd), "Fabric", 0, .6, lv=1, low=.55, share="lace"))
        for e in (-1, 1):                                                       # the bow
            p = P[-1] + np.array([0, -.004, 0])
            o.append(Part(sweep([p, p + [e * .014, -.006, .006], p + [e * .022, -.006, -.006], p + [e * .008, -.007, -.020]], .0024, .0017), (6, 14), plain(c), w_foot(sd), "Fabric", 0, .6, lv=2, share="lace"))
    return o


def leatherboot(c, dirtc="#7d6446", k=.5, toe=True):
    def paint(q):
        P = q.P
        col = hx(c) * (.70 + .6 * fbm(P, 30, 3, 4))[..., None]
        h = .0014 * (ridge(fbm(P, (18, 30, 60), 5, 3)) - .6)
        if toe:
            d = P[..., 1] + .118 - .2 * (np.abs(P[..., 0]) - FX) ** 2 * 20
            m = P[..., 2] < .10
            col, h2 = line(d, col, h, None, .0012)
            h = np.where(m, h2, h)
        d2 = P[..., 1] + .005 + (P[..., 2] - .05) * .3
        col = col * (1 - .3 * (P[..., 2] < .12) * np.exp(-(d2 / .0016) ** 2))[..., None]
        return dirt(q, col, k, dirtc, low=(.10, .0)), h
    return paint


def boots(s, c="#3a3029", z1=.265, lace="#8b7a5f", k=.55, off=.012, cuff=True):
    p = leatherboot(c, k=k)

    def sh(q):
        col, h = p(q)
        X = q.a
        t = np.abs(X) * .045
        col, h2 = line(t - .026, col, h, None, .0012)
        tongue = step(.018, .014, t)
        col = mix(col, col * .7, tongue)
        ey = step(.0042, .0032, np.hypot(t - .0215, ((q.P[..., 2] + .008) % .0205) - .0102))
        col = mix(col, hx("#a59b88"), ey * (1 - step(.0019, .0013, np.hypot(t - .0215, ((q.P[..., 2] + .008) % .0205) - .0102))))
        return col, h2 - .0015 * tongue
    sl = decorate(plain("#201c19", n=.5), lambda q, c_, h: (dirt(q, c_ * (1 - .5 * stripes(q.s, .014, .4, .1) * (q.P[..., 2] < .018))[..., None], .75, "#7d6446"), h - .003 * stripes(q.s, .014, .4, .1) * (q.P[..., 2] < .018)))
    return [*upper(SHOE, p, share="shoe"), *shaft(s, z1, off, sh), *sole(.0, .026, sl, .006, .0), *laces(s, z1, off, lace)]


def barefoot(s, tone):
    from portrait import feet
    return feet(s.human, tone)


def sandals(s, c="#3b2c22", kind="cross", z=.020):
    o = sole(.0, z, decorate(plain(c, n=.4), lambda q, a, h: (dirt(q, a, .5), h)), .007, lay_="Leather")
    for sd, g in SIDES:
        W = []
        if kind == "cross":
            W = [[(-.050, -.110, .014), (-.030, -.108, .046), (.008, -.098, .060), (.042, -.080, .044), (.055, -.068, .014)], [(-.048, -.072, .014), (-.030, -.090, .044), (.006, -.112, .052), (.044, -.118, .030), (.054, -.118, .014)], [(-.042, .010, .014), (-.036, .0, .065), (0, -.040, .098), (.036, .0, .065), (.042, .010, .014)]]
            b = .012
        elif kind == "slide":
            W = [[(-.054, -.095, .012), (-.040, -.095, .046), (.0, -.092, .066), (.042, -.088, .046), (.056, -.085, .012)]]
            b = .030
        else:                                                              # flip-flop
            W = [[(-.016, -.158, .022), (-.020, -.140, .046), (-.034, -.100, .050), (-.047, -.055, .014)], [(-.016, -.158, .022), (-.008, -.138, .047), (.020, -.100, .050), (.044, -.055, .014)]]
            b = .0065
        for p in W:
            P = np.array(p) + [FX, 0, .004]
            N = unit(P - [FX, -.09, .0])
            o.append(Part(_mirror(sweep(P, b, .0030, ups=N, n=4), g), (10, 18), decorate(plain(c, n=.5), lambda q, a, h: (mix(a, a * 1.6, stripes(q.u, .5, .08, .06) * .5), h)), w_foot(sd), "Leather", 0, .8, low=.5, far=.4, share="strap_" + kind))
    return o


def sneakers(s, c="#20262b", sole_c="#e3dccb", toe="#e3dccb", lace="#efe9dc", high=.145):
    def paint(q):
        P = q.P
        col = hx(c) * (.75 + .5 * fbm(P, 40, 3, 3))[..., None]
        d = -P[..., 1] - .150 + 7 * (np.abs(P[..., 0]) - FX) ** 2
        m = step(-.001, .001, d)
        col = mix(col, hx(toe) * (.85 + .2 * fbm(P, 50, 2, 2))[..., None], m)
        x = np.abs(np.abs(P[..., 0]) - FX)
        ton = step(.020, .018, x) * (P[..., 1] < -.02) * (P[..., 2] > .05) * (1 - m)
        st = step(.001, .0005, np.abs(x - .024)) * (P[..., 1] < -.02) * (1 - m)
        col = mix(mix(col, col * .75, ton), hx(toe), st * stripes(P[..., 1], .005, .6, .1) * .8)
        return dirt(q, col, .35, low=(.07, .0)), .0016 * m - .0012 * ton

    def sh(q):
        col = hx(c) * (.75 + .5 * fbm(q.P, 40, 3, 3))[..., None]
        t = np.abs(q.a) * .045
        star = step(.0145, .0135, np.hypot((np.abs(q.a) - 1.75) * .045, q.P[..., 2] - .108))
        return dirt(q, mix(mix(col, col * .7, step(.020, .018, t)), hx(toe), star * .9), .25), -.0012 * step(.020, .018, t)
    sl = decorate(plain(sole_c, n=.25), lambda q, a, h: (dirt(q, mix(a, hx(c) * 1.2, step(.0012, .0006, np.abs(q.P[..., 2] - .025)) * .9), .55), h))
    o = [*upper(SHOE, paint, "Fabric", share="shoe"), *sole(.0, .030, sl, .005), *laces(s, high, .009, lace, 5)]
    return o + shaft(s, high, .008, sh, "Fabric", .002, z0=.07, res=(36, 14))


def loafers(c="#5a2e1c", gold=True):
    def paint(q):
        P = q.P
        col = hx(c) * (.75 + .5 * fbm(P, 14, 3, 3))[..., None]
        x = P[..., 0] * np.sign(P[..., 0]) - FX
        d = np.hypot(x / .036, (P[..., 1] + .095) / .060) - 1
        top = P[..., 2] > .045
        col, h = line(np.where(top, d * .035, 1), col, np.zeros_like(x), "#8a5636", .0016, .0024)
        mouth = step(0, .1, P[..., 2] - .082) * 0
        return mix(col, hx("#1a0f0a"), mouth), h
    R = [list(r) for r in SHOE]
    for i, t in enumerate((.05, .070, .078, .076, .078, .070, .060, .050, .040, .030)):
        R[i][2] = t
    o = [*upper(R, paint, share="shoe"), *sole(.0, .016, plain("#20140e"), .004, .0, "Leather")]
    if gold:
        for sd, g in SIDES:
            o.append(Part(_mirror(sweep([(FX - .024, -.078, .070), (FX - .008, -.082, .080), (FX + .008, -.082, .080), (FX + .024, -.078, .070)], .0032, .0026), g), (8, 14), plain("#d8b25a"), w_foot(sd), "Gold", 0, .7, lv=1, share="bit"))
    return o
