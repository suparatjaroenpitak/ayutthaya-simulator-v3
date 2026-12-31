"""Bodywork kit for tools/cars.py: one continuous panel round the car (front, side, rear) with a profile of its own on each side,
a crowned bonnet/boot surface, a greenhouse with real window openings, and parts that follow the bodywork (lamps, grilles, seams).
Metres, Z up, front = -Y. q = detail: 0 far, 1 middle, 2 near, 3 ultra."""
import math
import bmesh
import numpy as np
from im3d import geo

PT, DK, BK, CH, RB = "PaintedMetal!", "Plastic#0c0d0f", "Plastic#1c1e21", "Steel#f2f4f7", "Rubber"
LAMP, DRL, AMB, RED, HOUSE = "PaintedMetal#e9eef2*", "PaintedMetal#ffffff*", "PaintedMetal#ff8a14*", "PaintedMetal#c3131a*", "PaintedMetal#23272c"


def pch(P):
    """Smooth curve through the points that never overshoots them."""
    x, y = np.array(P, float).T
    n = len(x)
    if n == 1:
        return lambda t: float(y[0])
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    m = np.zeros(n)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            a, b = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (a + b) / (a / d[i - 1] + b / d[i])

    def f(t):
        t = min(max(t, x[0]), x[-1])
        i = min(max(int(np.searchsorted(x, t, "right")) - 1, 0), n - 2)
        s = (t - x[i]) / h[i]
        return float((1 + 2 * s) * (1 - s) ** 2 * y[i] + s * (1 - s) ** 2 * h[i] * m[i] + s * s * (3 - 2 * s) * y[i + 1] + s * s * (s - 1) * h[i] * m[i + 1])
    return f


def newell(p):
    p = np.asarray(p)
    return np.cross(p, np.roll(p, -1, 0)).sum(0)


def skin(polys, mat, out, smooth=42):
    """Open surface from polygons; `out` = direction (or function of the centre) the faces must look to."""
    bm = bmesh.new()
    key = {}

    def v(p):
        k = tuple(round(float(c), 4) for c in p)
        if k not in key:
            key[k] = bm.verts.new(k)
        return key[k]
    for p in polys:
        q = []
        for w in map(v, p):
            if w not in q:
                q.append(w)
        if len(q) < 3:
            continue
        n = newell([w.co for w in q])
        if np.linalg.norm(n) < 1e-9:
            continue
        if n @ np.asarray(out(np.mean(p, 0)) if callable(out) else out) < 0:
            q.reverse()
        if not bm.faces.get(q):
            try:
                bm.faces.new(q)
            except ValueError:
                pass
    if not bm.faces:
        return None
    bm.normal_update()
    g = geo.Geo(bm, mat)
    g.smooth = smooth
    return g


def cells(G):
    return [[G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]] for i in range(len(G) - 1) for j in range(len(G[0]) - 1)]


def carve(polys, fs):
    """Remove the region where every f(point) < 0."""
    out = []
    for p in polys:
        V = [[f(c) for c in p] for f in fs]
        if any(min(v) >= -1e-6 for v in V):
            out.append(p)
            continue
        for f in fs:
            keep, rest = [], []
            v = [f(c) for c in p]
            for i, (a, va) in enumerate(zip(p, v)):
                b, vb = p[(i + 1) % len(p)], v[(i + 1) % len(p)]
                (keep if va >= 0 else rest).append(a)
                if (va >= 0) != (vb >= 0):
                    lo, hi = 0., 1.
                    for _ in range(14):
                        m = (lo + hi) / 2
                        if (f(np.asarray(a) + (np.asarray(b) - a) * m) >= 0) == (va >= 0):
                            lo = m
                        else:
                            hi = m
                    c = np.asarray(a) + (np.asarray(b) - a) * lo
                    keep.append(c)
                    rest.append(c)
            if len(keep) > 2:
                out.append(keep)
            p = rest
            if len(p) < 3:
                break
    return out


def poly(P, n):
    """n + 1 points at equal distances along a polyline."""
    P = np.asarray(P, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return np.stack([np.interp(np.linspace(0, s[-1], n + 1), s, P[:, k]) for k in range(P.shape[1])], 1)


def corners(P):
    """[(x, y[, radius])] -> polyline with rounded corners."""
    out = [np.array(P[0][:2], float)]
    for a, b, c in zip(P, P[1:], P[2:]):
        r = b[2] if len(b) > 2 else 0
        a, b, c = (np.array(k[:2], float) for k in (a, b, c))
        u, w = a - b, c - b
        k = min(r, np.linalg.norm(u) * .49, np.linalg.norm(w) * .49)
        if k < 1e-4:
            out.append(b)
            continue
        p, q = b + u / np.linalg.norm(u) * k, b + w / np.linalg.norm(w) * k
        out += [(1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q for t in np.linspace(0, 1, 13)]
    return np.array([*out, np.array(P[-1][:2], float)])


class Body:
    """out: right half of the plan outline, front centre -> rear centre [(x, y, corner radius)]. H: height of the top surface along the
    middle [(y, z)]. sill: lower edge [(y, z)]. side/front/rear: inset of the panel at relative height v [(v, m)], v = 1 is the top edge."""
    def __init__(s, q, out, H, sill, side, front, rear, crown=.04, hump=(), swell=(), arch=(), holes=(), cuts=(), paint=PT):
        s.q, s.arch, s.paint = q, arch, paint
        nu, nv, s.nk = ((15, 5, 2), (26, 7, 4), (56, 12, 10), (150, 26, 26))[q]
        F = poly(corners(out), 3000)
        d = np.gradient(F, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
        k = np.ones(41) / 41
        L = np.linalg.norm(np.diff(F, axis=0), axis=1).sum()
        bend = np.abs(np.gradient(np.convolve(np.pad(a, 20, "edge"), k, "valid"))) * 3000 / L
        w = 1 + .9 * np.minimum(bend, 5) + sum(.7 * (np.abs(F[:, 1] - c[0]) < c[2] * 1.05) * (F[:, 0] > .3) for c in arch)
        c = np.concatenate([[0], np.cumsum(w[1:])])
        ix = np.interp(np.linspace(0, c[-1], nu + 1), c, np.arange(len(F)))
        P = np.stack([np.interp(ix, np.arange(len(F)), F[:, k]) for k in (0, 1)], 1)
        N = np.stack([np.interp(ix, np.arange(len(F)), np.convolve(np.pad(k2, 40, "edge"), np.ones(81) / 81, "valid")) for k2 in (d[:, 1], -d[:, 0])], 1)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        N[0], N[-1] = (0, -1), (0, 1)
        s.y0, s.y1 = F[0, 1], F[-1, 1]
        o = np.argsort(F[:, 1], kind="stable")
        yy, xx = F[o, 1], np.maximum.accumulate(F[o, 0]) if False else F[o, 0]
        s.width = lambda y: float(np.interp(y, yy, xx))
        s.zc, s.zs, cr = pch(H), pch(sill), pch(crown) if hasattr(crown, "__len__") else (lambda y: crown)
        s.hump = hump
        s.H = lambda x, y: s.zc(y) - cr(y) * min(1, abs(x) / max(.2, s.width(y))) ** 2.4 + sum(h[4] * math.exp(-((abs(x) - h[0]) / h[1]) ** 2 - ((y - h[2]) / h[3]) ** 2) for h in s.hump)
        fs, ff, fr = pch(side), pch(front), pch(rear)
        vs = np.linspace(0, 1, nv + 1)
        vs = np.where(vs < .72, vs * .78 / .72, .78 + (vs - .72) * .22 / .28)
        G = np.zeros((nu + 1, nv + 1, 3))
        for i, ((x, y), n) in enumerate(zip(P, N)):
            A = (n[0] ** 2, max(0, -n[1]) ** 2, max(0, n[1]) ** 2)
            ins = lambda v: A[0] * (fs(v) - sum(b[4] * math.exp(-((y - b[0]) / b[1]) ** 2 - ((v - b[2]) / b[3]) ** 2) for b in swell)) + A[1] * ff(v) + A[2] * fr(v)  # noqa: E731,B023
            e = ins(1)
            zt, zb = s.H(max(0, x - n[0] * e), y - n[1] * e), s.zs(y)
            for j, v in enumerate(vs):
                e = ins(v)
                G[i, j] = (max(0, x - n[0] * e), y - n[1] * e, zb + (zt - zb) * v)
        s.G, s.F = G, F
        c = G[:, nv * 2 // 5]
        s.p = np.concatenate([[0], np.cumsum(np.maximum(1e-6, np.linalg.norm(np.diff(c[:, :2], axis=0), axis=1)))])
        s.mid = c
        s.kmax = int(np.argmax(np.abs(N[:, 0])))
        s.N = N
        band = cells(G)
        for yc, zc, ra in arch:
            band = carve(band, [lambda p, yc=yc, zc=zc, ra=ra: math.hypot(p[1] - yc, p[2] - zc) - ra, lambda p, yc=yc: .3 - p[0]])
        for a in cuts:                                           # openings in the side panel: (y0, y1, z0, z1)
            band = carve(band, [lambda p, a=a: a[0] - p[1], lambda p, a=a: p[1] - a[1], lambda p, a=a: a[2] - p[2], lambda p, a=a: p[2] - a[3], lambda p: .3 - p[0]])
        band += [[np.array([-c[0], c[1], c[2]]) for c in p] for p in band]
        T = [[(k * r[-1][0], r[-1][1], s.H(k * r[-1][0], r[-1][1]) if abs(k) < .999 else r[-1][2]) for k in np.linspace(-1, 1, s.nk + 1)] for r in G]
        top = cells(np.array(T))
        for x, a, b in holes:                                    # openings in the top: half width, from y, to y
            top = carve(top, [lambda p, x=x: abs(p[0]) - x, lambda p, a=a: a - p[1], lambda p, b=b: p[1] - b])
        zm = np.mean([G[0, 0, 2], G[0, -1, 2]])
        s.ref = lambda c: (c[0], c[1] - min(max(c[1], s.y0 + .7), s.y1 - .7), c[2] - zm + .02)
        s.geo = [skin(band + top, paint, s.ref)]

    # positions along the panel: front by x, side by y, rear by x (left of the middle: negative in front, beyond the rear centre behind)
    def pf(s, x):
        k = int(np.argmax(np.where(s.mid[:, 1] < (s.y0 + s.y1) / 2, s.mid[:, 0], -1)))
        return math.copysign(float(np.interp(abs(x), np.maximum.accumulate(s.mid[:k + 1, 0]), s.p[:k + 1])), x)

    def ps(s, y):
        return float(np.interp(y, np.maximum.accumulate(s.mid[:, 1]), s.p))

    def pr(s, x):
        k = int(np.argmax(np.where(s.mid[:, 1] > (s.y0 + s.y1) / 2, s.mid[:, 0], -1)))
        p = float(np.interp(-abs(x), np.maximum.accumulate(-s.mid[k:, 0]), s.p[k:]))
        return p if x >= 0 else 2 * s.p[-1] - p

    def fold(s, p):
        return -(2 * s.p[-1] - p) if p > s.p[-1] + 1e-6 else p

    def at(s, p, z):
        p = s.fold(p)
        g, p = (-1 if p < 0 else 1), abs(p)
        i = min(max(int(np.searchsorted(s.p, p, "right")) - 1, 0), len(s.p) - 2)
        t = min(1, (p - s.p[i]) / (s.p[i + 1] - s.p[i]))
        c = s.G[i] * (1 - t) + s.G[i + 1] * t
        z = min(max(z, c[0, 2]), c[-1, 2])
        j = min(max(int(np.searchsorted(c[:, 2], z, "right")) - 1, 0), len(c) - 2)
        u = (z - c[j, 2]) / max(1e-6, c[j + 1, 2] - c[j, 2])
        r = c[j] * (1 - u) + c[j + 1] * u
        return np.array([r[0] * g, r[1], r[2]])

    def nrm(s, p, z, e=.025):
        p = s.fold(p)
        g = 1 if p >= 0 else -1
        q = min(max(abs(p), e), s.p[-1] - e)
        n = np.cross(s.at(g * (q + e), z) - s.at(g * (q - e), z), s.at(g * q, z + e) - s.at(g * q, z - e)) * g
        n = n if n @ np.asarray(s.ref(s.at(p, z))) >= 0 else -n
        n = n / (np.linalg.norm(n) + 1e-9)
        if abs(p) < e or abs(p) > s.p[-1] - e:
            n[0] = 0
        return n

    def lay(s, grid, off, mat, both):
        """A plate that follows the bodywork from a grid of (p, z)."""
        off = (off + (.0045 if off > .0035 else 0)) * (5, 1.8, 1, 1)[s.q]
        N = [[s.nrm(*c) for c in r] for r in grid]
        A = np.array([[s.at(*c) for c in r] for r in grid])
        B = A + np.array(N) * off
        L = cells(B)
        if off > .0035 and s.q:
            C = A - np.array(N) * .004
            for a, b in ((B[0], C[0]), (B[-1], C[-1]), (B[:, 0], C[:, 0]), (B[:, -1], C[:, -1])):
                L += cells(np.array([a, b]))
        m = np.mean(N, (0, 1))
        c = A.mean((0, 1)) - m * .06
        o = [skin(L, mat, lambda p: p - c if off > .0035 else m, 30)]
        if both:
            o += [k.copy().mirror() for k in o if k]
            for a in o:
                if a:
                    a.smooth = 30
        return [k for k in o if k]

    def patch(s, lo, hi, mat, off=.006, both=True, n=None):
        """Plate between a lower and an upper line, both [(p, z)]."""
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        d = (.4, .20, .055, .03)[s.q]
        nu = n or max(1, math.ceil(max(np.abs(np.diff(k, axis=0)).sum() for k in (lo, hi)) / d), (len(lo) - 1) if s.q > 1 else 1)
        nv = max(1, math.ceil(np.abs(lo[:, 1].mean() - hi[:, 1].mean()) / d))
        a, b = poly(lo, nu), poly(hi, nu)
        return s.lay([[a[i] * (1 - j / nv) + b[i] * j / nv for j in range(nv + 1)] for i in range(nu + 1)], off, mat, both)

    def strip(s, P, w, mat, off=.0025, both=True):
        P = np.asarray(P, float)
        n = max(len(P) - 1, math.ceil(np.linalg.norm(np.diff(P, axis=0), axis=1).sum() / (.6, .3, .09, .045)[s.q]))
        P = poly(P, n) if len(P) < 9 else P
        d = np.gradient(P, axis=0)
        d = np.stack([-d[:, 1], d[:, 0]], 1) / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-9) * w / 2
        return s.lay([[a - b, a + b] for a, b in zip(P, d)], off, mat, both)

    def arc(s, a, r, off=0, n=None):
        """(p, z) round a wheel arch."""
        yc, zc, ra = a
        n = n or (6, 9, 16, 34)[s.q]
        z0 = s.zs(yc)
        t0 = math.asin(min(.9, max(-.9, (z0 - zc) / r)))
        return [(s.ps(yc + r * math.cos(t)), zc + r * math.sin(t)) for t in np.linspace(math.pi - t0, t0, n + 1)]

    def arches(s, lip=.03, mat=None, off=.008):
        o = []
        for a in s.arch:
            r = a[2]
            P = s.arc(a, r)
            E = np.array([s.at(*c) for c in P])
            if lip and s.q:
                o += s.strip(s.arc(a, r + lip / 2), lip, mat or s.paint, off)
            if not s.q:
                continue
            D = E - (.34, 0, 0)
            ref = lambda c, a=a: (0, a[0] - c[1], a[1] - c[2])  # noqa: E731
            q = [skin(cells(np.array([E, D])), DK, ref), skin([list(D)], DK, (1, 0, 0))]
            o += q + [k.copy().mirror() for k in q]
        return o

    def round(s, x, z, r, ring=CH, lens=LAMP, out=.05, seg=None, side=False, both=True, mat=None):
        """Round lamp standing on the front."""
        seg = seg or (8, 10, 18, 36)[s.q]
        c = s.at(s.pf(x), z)
        o = [geo.lathe([(0, 0), (r * 1.16, 0), (r * 1.18, out * .8), (r * 1.08, out), (r, out * .9), (0, out * .85)], seg, ring), geo.lathe([(0, out * .7), (r, out * .88), (r * .7, out * 1.12), (0, out * 1.25)], seg, lens)]
        o = [g.rot("X", 90).move(c[0], c[1] + out * .35, z) for g in o]
        return o + ([g.copy().mirror() for g in o] if both else [])


class Green:
    """Cabin above the belt. yb = (screen foot, rear foot), yt = (roof front, roof rear); wb, wt half widths at (front, middle, rear);
    rail: height of the roof edge along y; bow: how far the glass bulges (front foot, front top, rear foot, rear top).
    cols: pillar lines of the side [(bottom t, top t)], kinds between them: g glass, p paint, b black, o open."""
    def __init__(s, q, body, yb, yt, wb, wt, rail, cols, kinds, bow=(.16, .08, .10, .05), crown=.05, v=(.05, .93), bulge=.03, paint=PT, roof=None, top="p", sink=.003,
                 front=(.93, .04, .95), rear=(.9, .1, .93), base=None, holes=()):
        s.q, s.paint, black = q, paint, "PaintedMetal#0b0c0e"
        mats = {"p": paint, "b": black, "c": CH}
        s.body, W0, W1, s.rail = body, pch(list(zip((yb[0], (yb[0] + yb[1]) / 2, yb[1]), wb))), pch(list(zip((yt[0], (yt[0] + yt[1]) / 2, yt[1]), wt))), pch(rail)
        s.W1, s.crown, s.yb, s.yt = W1, crown, yb, yt
        Hb = base or (lambda x, y: body.H(x, y) - sink)
        s.roofz = lambda x, y: s.rail(y) + crown * (1 - min(1, abs(x) / W1(y)) ** 2)

        def pt(seg, t, v):
            if seg == "s":
                y0, y1 = yb[0] + bow[0], yb[1] - bow[2]
                ya, yb_ = yt[0] + bow[1], yt[1] - bow[3]
                b, a = (W0(y0 + (y1 - y0) * t), y0 + (y1 - y0) * t), (W1(ya + (yb_ - ya) * t), ya + (yb_ - ya) * t)
            else:
                k = 0 if seg == "f" else 1
                sg = 1 if k == 0 else -1
                b = (t * W0(yb[k] + sg * bow[2 * k]), yb[k] + sg * bow[2 * k] * t ** 2.2)
                a = (t * W1(yt[k] + sg * bow[2 * k + 1]), yt[k] + sg * bow[2 * k + 1] * t ** 2.2)
            z0, z1 = Hb(*b), s.roofz(*a)
            u = 4 * v * (1 - v) * bulge
            x, y = b[0] + (a[0] - b[0]) * v, b[1] + (a[1] - b[1]) * v
            if seg == "s":
                x += u
            else:
                y += u * (-1 if seg == "f" else 1) * .8 * (1 - t ** 8)
                x += u * t ** 6
            return np.array([x, y, z0 + (z1 - z0) * v])
        s.pt = pt
        sub = (1, 1, 2, 5)[q]
        nv = (1, 2, 4, 10)[q]
        s.frame, s.glass = {}, []
        zc = lambda c: (c[0], 0 if yb[0] + .3 < c[1] < yb[1] - .3 else c[1] - (yb[0] + yb[1]) / 2, .15)  # noqa: E731

        def panel(seg, lines, kinds, v0, v1, edge):
            rows = [0, v0, *np.linspace(v0, v1, nv + 1)[1:], *([1] if v1 < 1 else [])]
            for (a, b), k in zip(zip(lines, lines[1:]), kinds):
                n = max(1, round(sub * max(1, (b[0] - a[0]) * (4 if seg == "s" else 5))))
                for i in range(n):
                    f = lambda v, h: (lambda l, r: l + (r - l) * h / n)(a[0] + (a[1] - a[0]) * v, b[0] + (b[1] - b[0]) * v)  # noqa: E731,B023
                    for r0, r1 in zip(rows, rows[1:]):
                        c = [pt(seg, f(r0, i), r0), pt(seg, f(r0, i + 1), r0), pt(seg, f(r1, i + 1), r1), pt(seg, f(r1, i), r1)]
                        glass = k in "go" and r0 >= v0 - 1e-6 and r1 <= v1 + 1e-6
                        if glass and k == "o":
                            continue
                        (s.glass if glass else s.frame.setdefault(mats[edge if k in "go" else k], [])).append(c)
                if k in "go" and q > 1:                          # depth of the opening
                    A, Bb = (lambda v, a=a: a[0] + (a[1] - a[0]) * v), (lambda v, b=b: b[0] + (b[1] - b[0]) * v)
                    ring = [(A(v0) + (Bb(v0) - A(v0)) * h, v0) for h in np.linspace(0, 1, n + 1)] + [(Bb(v), v) for v in np.linspace(v0, v1, nv + 1)[1:]] + [(A(v1) + (Bb(v1) - A(v1)) * h, v1) for h in np.linspace(1, 0, n + 1)[1:]]
                    if seg == "s":                               # (front and rear glass go on across the middle)
                        ring += [(A(v), v) for v in np.linspace(v1, v0, nv + 1)[1:]]
                    m = [np.array([(f2 := pt(seg, t, v)), f2 - np.array(zc(f2)) / np.linalg.norm(zc(f2)) * .035]) for t, v in ring]
                    s.frame.setdefault(black, []).extend(cells(np.array(m)))
        edge = top
        if front:
            panel("f", [(0, 0), (front[0], front[0]), (1, 1)], "g" + ("p" if len(front) < 4 else front[3]), front[1], front[2], edge)
        panel("s", cols, kinds, v[0], v[1], edge)
        if rear:
            panel("r", [(0, 0), (rear[0], rear[0]), (1, 1)], ("g" if len(rear) < 5 else rear[4]) + ("p" if len(rear) < 4 else rear[3]), rear[1], rear[2], edge)
        o = []
        for m, L in s.frame.items():
            o.append(skin(L + [[c * (-1, 1, 1) for c in p] for p in L], m, zc, 34))
        m = {0: 5, 1: 7, 2: 15, 3: 40}[q]
        P = [pt("f", t, 1) for t in np.linspace(0, 1, max(2, m // 4))][:-1] + [pt("s", t, 1) for t in np.linspace(0, 1, m)][:-1] + [pt("r", t, 1) for t in np.linspace(1, 0, max(2, m // 4))]
        nk = (2, 2, 8, 20)[q]
        R = [[(k * c[0], c[1], s.roofz(k * c[0], c[1])) for k in np.linspace(-1, 1, nk + 1)] for c in P]
        top_ = cells(np.array(R))
        for x, a, b in holes:
            top_ = carve(top_, [lambda p, x=x: abs(p[0]) - x, lambda p, a=a: a - p[1], lambda p, b=b: p[1] - b])
        o.append(skin(top_, roof or paint, (0, 0, 1)))
        if q > 1:
            lin = skin([[c - (0, 0, .035) for c in p] for p in top_], "Fabric#8d8a84", (0, 0, -1))
            o.append(lin)
        s.geo = [g for g in o if g]
        L = [[c - np.array(zc(c)) / np.linalg.norm(zc(c)) * .008 for c in p] for p in s.glass]
        s.pane = skin(L + [[c * (-1, 1, 1) for c in p] for p in L], "Glass", zc, 60) if L else None

    def trim(s, t0, t1, v, r=.009, mat=CH, seg="s", n=None):
        """Bright line along a window edge."""
        if s.q < 1:
            return []
        P = [s.pt(seg, t, v) for t in np.linspace(t0, t1, n or (4, 5, 9, 26)[s.q])]
        P = [tuple(p + (.004, 0, 0)) for p in P]
        g = geo.sweep(P, r, (4, 4, 5, 8)[s.q], mat)
        return [g, g.copy().mirror()]
