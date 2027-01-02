"""The hens of the farm: five breeds, a chick, and what stands in their yard, modelled from five reference pictures with the im3d kits
(image-to-3d-model, realistic-hard-surface) and single modelled feathers.
Metres, Z up, front = -Y. A hen is built whole (seen from some way off) and in parts that the game moves: body, neck, head, wing, and one leg that all breeds share.
Every part has its joint at the origin; PIVOT says where that joint sits on the hen."""
import math
import bpy  # noqa: F401  (first: makes bmesh importable)
import bmesh
import numpy as np
from im3d import geo as g0
import things as T
import ultra
from things import bolts, bx, mv, n, rod, rope

PI, sin, cos = math.pi, math.sin, math.cos
PIVOT = {"n": (0, -.085, .290), "h": (0, -.188, .392), "w": (.096, -.098, .286), "l": (.043, .002, .150)}      # the same numbers stand in src/hens.js
FE = "Feather#"


def hx(c):
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float)


def dye(c, r, k=.07):
    """The same colour, a little lighter or darker, in few steps: every colour is a mesh of its own."""
    q = np.clip(hx(c) * (1 + k * r.integers(-1, 2)), 0, 255)
    return "%02x%02x%02x" % tuple(int(v) for v in q)


# ---------------------------------------------------------------- feathers

class Coat:
    """Feathers, each a curved vane of a few quads. bands = [(how far along, colour)]: bars, dark centres and light tips are modelled, not painted."""
    def __init__(s):
        s.c = {}

    def add(s, p, d, nr, L, W, bands, lift=.10, curl=.10, tip=.35, back=False, cup=.10):
        p, d, nr = (np.asarray(v, float) for v in (p, d, nr))
        nr = nr / np.linalg.norm(nr)
        d = d - nr * (d @ nr)
        d = d / (np.linalg.norm(d) + 1e-9)
        x = np.cross(d, nr)
        P = [(0, .45), (.3, .95), (.62, 1.), (.86, .78), (1, tip)]
        t = sorted({q for q, _ in P} | {q for q, _ in bands if q < 1})
        if not T.hd() and len(bands) < 3:
            t = [0, .4, .8, 1]
        K = (-1, 0, 1) if T.hd() else (-1, 1)
        R = [[p + d * L * u + nr * L * (.03 + lift * u - curl * u * u) + x * k * W / 2 * np.interp(u, *zip(*P)) - nr * abs(k) * W * cup for k in K] for u in t]
        for i in range(len(t) - 1):
            m = (t[i] + t[i + 1]) / 2
            V, F, U = s.c.setdefault(next(c for q, c in bands if m <= q + 1e-9), ([], [], []))
            for j in range(len(K) - 1):
                o = len(V)
                V += [R[i][j], R[i][j + 1], R[i + 1][j + 1], R[i + 1][j]]
                u0, u1 = .5 + K[j] * .48, .5 + K[j + 1] * .48
                q = [(u0, t[i]), (u1, t[i]), (u1, t[i + 1]), (u0, t[i + 1])]
                F.append((o, o + 1, o + 2, o + 3))
                U.append(q)
                if back:
                    F.append((o + 3, o + 2, o + 1, o))
                    U.append(q[::-1])

    def done(s, smooth=75):
        out = []
        for c, (V, F, U) in s.c.items():
            one = [(f, u) for f, u in zip(F, U) if f[0] < f[1]]
            two = [(f, u) for f, u in zip(F, U) if f[0] > f[1]]
            for L in (one, two):                                           # the two sides of a vane cannot share points
                if L:
                    used = sorted({i for f, _ in L for i in f})
                    at = {v: i for i, v in enumerate(used)}
                    g = ultra.mesh([tuple(V[i]) for i in used], [tuple(at[i] for i in f) for f, _ in L], [u for _, u in L], FE + c, uvraw=True, fine=True, smooth=smooth)
                    bmesh.ops.remove_doubles(g.bm, verts=g.bm.verts[:], dist=1e-5)
                    out.append(g)
        return out


class Tube:
    """A body of ellipses along a line: sections (y, z, width, height). at(u, v): a point, the way outwards and the way to the end."""
    def __init__(s, sec, k=7):
        S = np.array(sec, float)
        t, q = np.linspace(0, 1, len(S)), np.linspace(0, 1, (len(S) - 1) * k + 1)
        D = np.gradient(S, t, axis=0)
        i = np.clip(np.searchsorted(t, q, "right") - 1, 0, len(S) - 2)
        h, w = t[1] - t[0], ((q - t[i]) / (t[1] - t[0]))[:, None]
        s.S = (2 * w ** 3 - 3 * w ** 2 + 1) * S[i] + (w ** 3 - 2 * w ** 2 + w) * h * D[i] + (-2 * w ** 3 + 3 * w ** 2) * S[i + 1] + (w ** 3 - w ** 2) * h * D[i + 1]
        s.S[:, 2:] = np.maximum(s.S[:, 2:], .004)
        s.q, s.lean = q, 0

    def sec(s, v):
        return np.array([np.interp(v, s.q, s.S[:, i]) for i in range(4)])

    def point(s, a, v):
        """a: 0 = top, pi/2 = left side (+x), pi = below."""
        y, z, w, h = s.sec(v)
        y1, z1, *_ = s.sec(min(1, v + .01)) - s.sec(max(0, v - .01))
        t = np.array([0, y1, z1]) / (math.hypot(y1, z1) + 1e-9)
        up = np.array([0, -t[2], t[1]]) * (1 if t[1] >= 0 else -1)
        return np.array([0, y, z]) + np.array([1, 0, 0]) * w / 2 * sin(a) + up * h / 2 * cos(a)

    def at(s, a, v):
        p, e = s.point(a, v), 1e-3
        du, dv = s.point(a + e, v) - p, (s.point(a, min(1, v + .01)) - s.point(a, max(0, v - .01)))
        nr = np.cross(dv, du)
        y, z, *_ = s.sec(v)
        nr = nr * (1 if nr @ (p - np.array([0, y, z])) >= 0 else -1)
        return p, nr / (np.linalg.norm(nr) + 1e-12), dv / (np.linalg.norm(dv) + 1e-12)

    def skin(s, mat, rings, seg, v0=0., v1=1.):
        g = g0.loft([[tuple(s.point(2 * PI * i / seg, v)) for i in range(seg)] for v in np.linspace(v0, v1, rings)], mat)
        g.smooth = 80
        return g


BODY = [(-.184, .262, .02, .03), (-.176, .260, .088, .104), (-.146, .252, .146, .172), (-.095, .241, .184, .222), (-.030, .236, .198, .240), (.035, .242, .186, .230), (.085, .258, .150, .196), (.125, .286, .098, .140), (.150, .312, .056, .086), (.160, .322, .02, .03)]
NECK = [(-.060, .232, .120, .120), (-.082, .262, .152, .164), (-.108, .298, .136, .146), (-.134, .330, .108, .114), (-.158, .358, .080, .086), (-.178, .384, .060, .066), (-.192, .402, .050, .054), (-.200, .414, .020, .022)]
LEAN = [(-.178, .268, .02, .03), (-.168, .266, .080, .100), (-.138, .258, .132, .162), (-.090, .247, .162, .204), (-.030, .242, .172, .214), (.035, .248, .158, .202), (.085, .264, .124, .168), (.125, .290, .078, .118), (.150, .314, .044, .070), (.160, .322, .016, .03)]

Y, S2 = "e0ab4e", "77706c"
BREED = [
    dict(name="barred", bar=("2e2d32", "959291"), leg=Y, beak="c38f4c", lobe="c23a3c", comb=1.),
    dict(name="black", body=("1d1b1d", "26231f"), sheen=("17302c", "1c3b38"), neck=("24150f", "a9552a"), tail=("141517", "1a2b2a"), belly=("2a2422", "1d1b1d"), leg=S2, beak="3b322e", lobe="b93236", comb=.85),
    dict(name="buff", body=("cf9652", "d9a566"), neck=("b76a24", "cf8a3c"), tail=("d9ad78", "eed9bb"), belly=("dcb482", "e2c094"), wing=("c98c48", "d8a364"), leg="cf9d84", beak="cfa578", lobe="c05046", comb=.85),
    dict(name="red", body=("8f421d", "9f5127"), neck=("9b4a1f", "cf8f4b"), tail=("8c4522", "efdcc8"), belly=("b97a4e", "a8622f"), wing=("7f3c1c", "99502a"), leg=Y, beak="c99557", lobe="bb3b3a", comb=1.),
    dict(name="white", body=("eeebe6", "f5f3ef"), neck=("f0ede7", "f6f4f0"), tail=("f1eee9", "f8f6f2"), belly=("ece8e2", "f2efea"), wing=("efece7", "f7f5f1"), leg="dfa83d", beak="d6a850", lobe="ece7e2", comb=2.15, lean=True),
]


def bands(b, zone, r):
    """Colours along one feather."""
    if "bar" in b:
        d, l = b["bar"]  # noqa: E741
        k = {"neck": 2, "body": 2, "wing": 3, "tail": 4, "belly": 2}[zone]
        q, o = np.linspace(0, 1, 2 * k + 1)[1:], r.uniform(-.03, .03)
        return [(min(1, t + o * (t < 1)), d if i % 2 == 0 else l) for i, t in enumerate(q)]
    c = b.get(zone, b["body"])
    if zone in ("wing", "body") and "sheen" in b and r.random() < (.75 if zone == "wing" else .18):
        return [(1, dye(b["sheen"][int(r.integers(0, 2))], r))]
    if zone == "neck":
        return [(.38, c[0]), (1, dye(c[1], r))] if b["name"] != "black" else [(.42, c[0]), (1, dye(c[1], r, .12))]
    if zone == "tail":
        return [(.45, c[0]), (1, dye(c[1], r, .03))]
    return [(1, dye(c[int(r.integers(0, 2))], r, .05))]


def base(b, zone):
    return b["bar"][0] if "bar" in b else b.get(zone, b["body"])[0]


def plumage(C, b, tube, zone, rows, L, W, v0, v1, r, a0=0., a1=PI, droop=.25, dens=.78, lift=.10):
    """Rows of feathers on both sides, the front ones over the ones behind."""
    for j in range(rows):
        v = v1 + (v0 - v1) * (j + .5) / rows
        _, _, w, h = tube.sec(v)
        k = max(3, round((a1 - a0) / PI * PI * math.sqrt((w * w + h * h) / 8) / (W * dens)))
        for sd in (-1, 1):
            for i in range(k):
                a = a0 + (a1 - a0) * (i + .5 * (j % 2) + r.uniform(-.15, .15)) / k
                p, nr, d = tube.at(sd * a, min(1, max(0, v + r.uniform(-.25, .25) / rows)))
                C.add(p, d + np.array([r.normal(0, .06), 0, -droop * sin(min(a, PI / 2)) + r.normal(0, .05)]), nr, L * r.uniform(.9, 1.12), W * r.uniform(.92, 1.08), bands(b, zone if a < 2.2 or zone != "body" else "belly", r), lift)


def body(b, r):
    t, C = Tube(LEAN if b.get("lean") else BODY), Coat()
    o = [t.skin(FE + base(b, "body"), n(14, 24), n(14, 26))]
    lo = n(1, 2)
    plumage(C, b, t, "body", 9 * lo, .050 / lo ** .45, .036 / lo ** .6, .02, .97, r)
    # fluff under the tail and the drumsticks
    for k in range(n(26, 90)):
        a, v = r.uniform(1.5, PI) * (1 if k % 2 else -1), r.uniform(.66, .97)
        p, nr, d = t.at(a, v)
        C.add(p, d + (0, .2, -.8), nr + (0, .25, 0), .050, .028, bands(b, "belly", r), .22)
    for s in (-1, 1):
        L = Tube([(.012, .235, .05, .05), (.006, .190, .088, .112), (.002, .160, .070, .090), (.002, .132, .044, .054), (.004, .112, .027, .031)], 4)
        g = L.skin(FE + base(b, "belly"), n(7, 10), n(9, 14))
        o.append(g.move(s * .043, 0, 0))
        for k in range(n(22, 64)):
            a, v = r.uniform(0, 2 * PI), r.uniform(.12, .86)
            p, nr, d = L.at(a, v)
            C.add(p + (s * .043, 0, 0), d, nr, .036, .024, bands(b, "belly", r), .12)
    # the tail: a tent of long feathers, then the coverts over its root
    rt = np.array([0, .112, .300])
    long_ = b.get("lean")
    for k in range(n(8, 13)):
        q = k / (n(8, 13) - 1)
        for s in (-1, 1):
            e = math.radians((80 if long_ else 74) - 56 * q)
            d = np.array([s * (.05 + .34 * q), cos(e), sin(e)])
            C.add(rt + (s * (.005 + .024 * q), .014 * q, .012 - .034 * q), d, (s, .15, .28 - .2 * q), (.185 if long_ else .165) - .030 * q, .050, bands(b, "tail", r), .03, .10 if not long_ else .16, .45, True)
    for k in range(n(30, 84)):
        q, s = r.random(), 1 if k % 2 else -1
        e = math.radians(66 - 52 * q)
        C.add(rt + (s * r.uniform(.006, .042), r.uniform(-.03, .034), r.uniform(-.012, .050) - .040 * q), (s * r.uniform(.05, .45), cos(e), sin(e)), (s * 1., -.1, .45), r.uniform(.075, .115), .038, bands(b, "tail" if not b["name"] == "red" or k % 3 == 0 else "body", r), .06, .12, .4, True)
    return o + C.done()


def neck(b, r):
    t, C = Tube(NECK, 5), Coat()
    o = [t.skin(FE + base(b, "neck"), n(10, 16), n(11, 18))]
    lo = n(1, 2)
    N = Tube([(y, z, w, h) for y, z, w, h in NECK[::-1]], 5)            # hackle falls from the head to the shoulders
    plumage(C, b, N, "neck", 9 * lo, .052 / lo ** .25, .023 / lo ** .5, .10, .90, r, droop=.10, dens=.84, lift=.05)
    return [g.move(*(-np.array(PIVOT["n"]))) for g in o + C.done()]


def comb(k, flop, r):
    """Single comb: a blade with five points; the big one falls over."""
    L, H = .058 * (.8 + .2 * k), .030 * k
    P = [(-.5, -.18), (-.56, .10), (-.50, .36), (-.43, .62), (-.34, .34), (-.27, .48), (-.19, .88), (-.09, .46), (-.02, .58), (.05, 1.), (.15, .52), (.22, .60), (.29, .88), (.37, .44), (.43, .44), (.50, .56), (.52, .22), (.44, -.02), (.2, -.25), (-.2, -.28)]
    g = g0.prism([(x * L, z * H) for x, z in P], .0075, .0016, n(1, 2), "Plastic#b8242a").rot("Z", 90)
    for v in g.bm.verts:
        h = max(0, v.co.z / H)
        v.co.x += (flop * H * .62 * h * h * (1 - .2 * h) + .0016 * sin(v.co.y * 260)) if flop else .0012 * sin(v.co.y * 220) * h
        v.co.z *= 1 - (.12 * h if flop else 0)
        v.co.x *= 1 + .6 * max(0, .4 - h)
    g.smooth = 50
    return g


def head(b, r):
    red, o = "Leather#c23a3c", []
    k = b["comb"]
    S = Tube([(-.176, .398, .030, .034), (-.188, .397, .050, .054), (-.205, .394, .054, .060), (-.222, .388, .044, .050), (-.236, .380, .026, .030), (-.243, .376, .012, .014)], 4)
    o.append(S.skin(FE + base(b, "neck"), n(9, 16), n(10, 18)))
    C = Coat()
    for i in range(n(22, 90)):
        a = r.uniform(0, 1.25) * (1 if i % 2 else -1)
        p, nr, d = S.at(a, r.uniform(.08, .58))
        C.add(p, -d, nr, .015, .010, bands(b, "neck", r)[-1:] if "bar" not in b else bands(b, "neck", r), .02)
    o += C.done()
    for s in (-1, 1):
        q = g0.sphere(1, n(10, 20), n(7, 12), red).scale(.0085, .0225, .0205).rot("Z", s * 10).move(s * .0205, -.212, .391)      # bare face
        o += [q, g0.sphere(1, n(8, 14), n(6, 10), "Leather#" + b["lobe"]).scale(.0055, .0078 * (1.5 if b.get("lean") else 1), .0095 * (1.5 if b.get("lean") else 1)).move(s * (.0305 if b.get("lean") else .0280), -.199, .380)]
        o += [g0.sphere(.0066, n(9, 16), n(6, 12), "Plastic#d08a2a").scale(.62, 1, 1).move(s * .0278, -.215, .3965), g0.sphere(.0040, n(8, 14), n(5, 10), "Plastic#0b0908").scale(.5, 1, 1).move(s * .0312, -.2155, .3967)]
        if T.hd():
            o += [g0.sweep([(s * .0290, -.215 + .0074 * cos(a), .3965 + .0070 * sin(a)) for a in np.linspace(0, 2 * PI, 17)[:-1]], .0012, 6, "Leather#a82c30", closed=True), g0.sphere(.0009, 6, 4, "Plastic#ffffff").move(s * .0330, -.2170, .3986)]
        w = g0.sphere(1, n(9, 16), n(7, 12), "Leather#c4262b").scale(.0052, .0125 * (.8 + .2 * k), .0195 * (.75 + .25 * k)).rot("Y", s * 8).move(s * .0105, -.222, .3585 - .005 * (k - 1))      # wattles
        for v in w.bm.verts:
            v.co.y += .18 * (v.co.z - .36) * -1 if v.co.z < .36 else 0
        o.append(w)
    bk = "Plastic#" + b["beak"]
    U = g0.loft([g0.superellipse(0, z, w, h, 2.2, n(8, 14), y=y) for y, w, h, z in ((-.228, .0200, .0160, .3835), (-.240, .0165, .0140, .3820), (-.252, .0105, .0105, .3780), (-.2600, .0045, .0070, .3735), (-.2625, .0012, .0030, .3705))], bk)
    D = g0.loft([g0.superellipse(0, z, w, h, 2.2, n(8, 12), y=y) for y, w, h, z in ((-.226, .0160, .0080, .3730), (-.240, .0120, .0065, .3715), (-.2535, .0040, .0036, .3705))], "Plastic#" + dye(b["beak"], np.random.default_rng(1), 0))
    for g in (U, D):
        g.smooth = 70
    o += [U, D]
    if T.hd():
        o += [g0.sphere(.0014, 6, 4, "Plastic#3a2a1c").scale(.5, 1.6, .8).move(s * .0078, -.2395, .3845) for s in (-1, 1)]
    o.append(comb(k, .85 if b.get("lean") else 0, r).move(0, -.212 + (.004 if k > 1.2 else 0), .4185))
    for g in o:
        if not hasattr(g, "smooth"):
            g.smooth = 70
    return [g.move(*(-np.array(PIVOT["h"]))) for g in o]


def wing(b, r):
    """Folded wing, the same on both faces, so that one model serves left and right. Lies in the plane x = 0, shoulder at the origin, tip to the back."""
    o, C = [], Coat()
    sh = g0.sphere(1, n(12, 20), n(8, 14), FE + base(b, "wing")).scale(.010, .066, .040).rot("X", -14).move(0, .066, -.042)
    sh.smooth = 80
    o.append(sh)
    for s in (-1, 1):
        for k in range(n(6, 9)):                                           # flight feathers
            q = k / (n(6, 9) - 1)
            e = math.radians(-26 + 22 * q)
            C.add((s * (.0135 - .005 * q), .055 + .030 * q, -.070 + .046 * q), (-s * .05, cos(e), sin(e)), (s, 0, 0), .135 - .022 * q, .030, bands(b, "wing", r), .03, .07, .5)
        for row in range(n(4, 7)):                                         # coverts, the front rows on top
            q = 1 - row / (n(4, 7) - 1)
            m = n(5, 8)
            for i in range(m):
                z = (i + .5 * (row % 2)) / (m - .5)
                y = -.022 + .104 * q + .016 * sin(PI * z)
                C.add((s * (.0105 + .0050 * sin(PI * z) + .003 * (1 - q)), y, .006 - .020 * q - .074 * z), (-s * .04, 1, -.34 + .2 * (1 - z)), (s, 0, .35 - .7 * z), .056 - .012 * (1 - q), .029 if not T.hd() else .022, bands(b, "wing", r), .08)
    return o + C.done()


def leg():
    """Shank and toes, white: every hen gives them her own colour. The joint sits in the drumstick."""
    m, o = "Plastic#ffffff!", []
    dz = -PIVOT["l"][2]
    f = lambda q: [(x, y, z + dz) for x, y, z in q]  # noqa: E731
    o.append(g0.sweep(f([(0, .002, .150), (0, .004, .112), (0, .010, .100), (0, .006, .060), (0, .001, .020), (0, -.002, .008)]), .0085, n(7, 12), m, taper=lambda t: 1.25 - .55 * min(1, t * 3) + .28 * max(0, t - .8) * 5))
    for a, L, r in ((0, .062, .0062), (-33, .050, .0056), (33, .050, .0056), (168, .026, .0050)):
        c, s = sin(math.radians(a)), -cos(math.radians(a))
        o.append(g0.sweep(f([(c * L * t, s * L * t, .0085 + .006 * sin(PI * min(1, t * 1.25)) * (1 - t) - .002 * t) for t in np.linspace(0, 1, n(5, 9))]), r, n(6, 10), m, taper=lambda t: 1.15 - .45 * t + .12 * sin(t * PI * 6)))
        o.append(g0.sweep(f([(c * (L + .001), s * (L + .001), .0065), (c * (L + .008), s * (L + .008), .0055), (c * (L + .013), s * (L + .013), .0015)]), .0032, n(5, 8), "Plastic#d9c3a4", taper=lambda t: 1 - .8 * t))
        if T.hd():
            o += [g0.cylinder(r * .98, .0016, 10, .0005, 1, m, r_top=r * .86).rot("X", 90).rot("Z", a).move(c * L * t, s * L * t, .0095 + dz + .005 * sin(PI * t)) for t in np.linspace(.15, .9, 7)]
    if T.hd():                                                             # scales down the front of the shank
        o += [g0.sphere(1, 8, 5, m).scale(.0066, .0026, .0042).move(0, -.0020 + .006 * (.5 - abs(k / 11 - .5)), .020 + .0068 * k + dz) for k in range(12)]
    for g in o:
        g.smooth = 60
    return o


def put(gs, k, sd=1):
    x, y, z = PIVOT[k]
    return mv(gs, x * sd, y, z)


def hen(b, r):
    """The whole bird with folded wings."""
    o = [body(b, r), put(neck(b, r), "n"), put(head(b, r), "h")]
    for s in (-1, 1):
        o += [mv(mv(wing(b, r), ry=s * 14), PIVOT["w"][0] * s * (.9 if b.get("lean") else 1), *PIVOT["w"][1:])]
        q = leg()
        for g in q:
            g.mat = g.mat.replace("ffffff!", b["leg"])
        o.append(mv(q, s * PIVOT["l"][0], PIVOT["l"][1] + .018 * s, PIVOT["l"][2]))
    return T.flat(o)


def far_hen(b, lv):
    """Few triangles: the outline and the colours; bars go round the body."""
    bar, o, k = "bar" in b, [], (9, 6)[lv]
    t, N = Tube(LEAN if b.get("lean") else BODY), Tube(NECK, 5)
    for tb, z, m in ((t, "body", 11), (N, "neck", 7)):
        if bar and lv == 0:
            o += [tb.skin(FE + b["bar"][i % 2], 2, k, i / m, (i + 1) / m) for i in range(m)]
        else:
            c = "75737a" if bar else b.get(z, b["body"])[1 if z == "neck" else 0]
            o.append(tb.skin(FE + c, (7, 5)[lv], k))
    c, r = ("55545a" if bar else b.get("tail", b["body"])[1]), np.random.default_rng(3)
    C = Coat()
    for i in range((5, 3)[lv]):
        for s in (-1, 1):
            e = math.radians(74 - 13 * i * (1 if lv == 0 else 1.8))
            C.add((s * .014, .11, .30 - .006 * i), (s * .25, cos(e), sin(e)), (s, 0, .2), .16, .060, [(1, c)], 0, .08, .5, True)
    o += C.done()
    o += [g0.sphere(1, 8, 6, FE + base(b, "neck")).scale(.026, .034, .029).move(0, -.207, .392), g0.sphere(1, 7, 5, "Leather#c23a3c").scale(.029, .020, .019).move(0, -.213, .389), g0.loft([g0.superellipse(0, .379, .016, .014, 2, 5, y=-.232), g0.superellipse(0, .372, .002, .003, 2, 5, y=-.262)], "Plastic#" + b["beak"])]
    q = b["comb"]
    o.append(g0.prism([(-.028, 0), (-.030, .018 * q), (-.014, .026 * q), (.004, .032 * q), (.02, .024 * q), (.028, .012 * q), (.02, -.006)], .009, 0, 1, "Leather#c4262b").rot("Z", 90).move(0, -.212, .416))
    o.append(g0.sphere(1, 6, 5, "Leather#c4262b").scale(.014, .012, .019).move(0, -.222, .358))
    for s in (-1, 1):
        o.append(g0.sphere(1, 7, 5, FE + ("4c4b51" if bar else b.get("wing", b.get("sheen", b["body"]))[0])).scale(.016, .100, .050).rot("X", -14).move(s * .084, -.02, .252))
        o.append(g0.sweep([(s * .043, .0, .15), (s * .043, .008, .10), (s * .043, 0, .005)], .010, 4, "Plastic#" + b["leg"]))
        if lv == 0:
            o += [g0.sweep([(s * .043, 0, .010), (s * .043 + .050 * sin(a), -.055 * cos(a), .005)], .006, 3, "Plastic#" + b["leg"]) for a in (-.6, 0, .6)]
    for g in o:
        g.smooth = 80
    return o


def chick():
    """Yellow down, some weeks old: a ball on two legs."""
    r, C, c = np.random.default_rng(5), Coat(), ("f0c64a", "f5d675", "e2ad38")
    t = Tube([(-.036, .052, .012, .018), (-.028, .050, .044, .050), (-.004, .046, .060, .060), (.022, .048, .046, .046), (.040, .054, .010, .014)], 4)
    hd = Tube([(-.010, .066, .020, .024), (-.022, .072, .038, .042), (-.040, .078, .038, .039), (-.056, .078, .022, .024), (-.062, .077, .006, .008)], 4)
    o = [t.skin(FE + c[0], n(8, 14), n(9, 16)), hd.skin(FE + c[0], n(7, 12), n(8, 14))]
    for q, k, v1 in ((t, n(70, 420), .98), (hd, n(34, 220), .66)):
        for _ in range(k):
            p, nr, d = q.at(r.uniform(-PI, PI), r.uniform(.05, v1))
            C.add(p, d + (0, 0, -.3), nr, .011, .0062, [(1, c[int(r.integers(0, 3))])], .22)
    o += C.done()
    o += [g0.loft([g0.superellipse(0, .077, .011, .009, 2, 7, y=-.059), g0.superellipse(0, .0745, .002, .0025, 2, 7, y=-.073)], "Plastic#d98f4a")]
    for s in (-1, 1):
        o += [g0.sphere(.0042, n(7, 12), n(5, 9), "Plastic#0d0a08").move(s * .0162, -.050, .083), g0.sphere(1, 8, 6, FE + c[2]).scale(.007, .021, .013).rot("X", -12).move(s * .029, .006, .048),
              g0.sweep([(s * .014, .002, .028), (s * .014, .006, .016), (s * .014, 0, .003)], .0030, n(5, 8), "Plastic#dd9a52")]
        o += [g0.sweep([(s * .014, 0, .0035), (s * .014 + .018 * sin(a), -.019 * cos(a), .002)], .0020, n(4, 6), "Plastic#dd9a52") for a in (-.6, 0, .6)]
    for g in o:
        g.smooth = 75
    return o


# ---------------------------------------------------------------- the yard

def egg(x=0, y=0, z=0, r=0, lay=0., c="d98f5f", s=1.):
    """Lies with its big end down (lay = 0) or on its side; z = underside."""
    a = np.linspace(0, PI, n(8, 16))
    g = g0.lathe([(0.0225 * sin(t) * (1 - .13 * cos(PI - t)), .0285 - .0285 * cos(t)) for t in a], n(10, 22), "Plastic#" + c)
    g.smooth = 80
    return g.scale(s, s, s).move(0, 0, -.0285 * s).rot("X", lay).rot("Z", r).move(x, y, z + (.0285 if lay < 20 else .0232) * s)


EGGS = ("d98f5f", "e0a073", "cf8351", "e6ad86", "dc9766")


def straw(P, k, rx, ry, h, hole=0., seed=2):
    """A nest: many bent stalks laid round."""
    r, o, c = np.random.default_rng(seed), [], ("Straw#e0b765", "Straw#cf9f4a", "Straw#ecca82")
    for i in range(k):
        a, q = r.uniform(0, 2 * PI), r.uniform(hole, 1) ** .7
        x, y, b, L = rx * q * cos(a), ry * q * sin(a), a + PI / 2 + r.normal(0, .5), r.uniform(.05, .13)
        z = h * (.25 + .75 * q ** 2) * r.uniform(.6, 1.1)
        L = min(L, max(.03, 1.0 * (1.15 - q) * max(rx, ry) + .035))
        o.append(g0.sweep([(P[0] + x - L * cos(b), P[1] + y - L * sin(b), P[2] + z - .006), (P[0] + x, P[1] + y, P[2] + z + r.uniform(0, .012)), (P[0] + x + L * cos(b + .3), P[1] + y + L * sin(b + .3), P[2] + z + r.uniform(-.012, .008))], r.uniform(.0011, .0020), 3, c[i % 3]))
    return o


def feeder():
    """Treadle feeder: galvanised lid that slopes to the front, teal side panels, hopper with pellets, lever arms. The step is a model of its own."""
    zn, tl, W, D = "Steel#a7aeb5", "PaintedMetal#1f6a6b", .50, .36
    o = []
    for s in (-1, 1):
        g = g0.prism([(-D / 2, .030), (D / 2, .030), (D / 2, .475), (D / 2 - .03, .485), (-D / 2, .350)], .018, .003, n(1, 2), tl).rot("Z", 90)
        o.append(g.move(s * (W / 2 - .009), 0, 0))
        for y in (-D / 2 + .012, D / 2 - .012):                            # folded edges and feet
            o += [bx(s * (W / 2 - .020), y, .020, .034, .020, .33 if y < 0 else .44, tl, .002), bx(s * (W / 2 - .004), y, 0, .070, .050, .008, tl, .002)]
            o += [g.move(s * (W / 2 + .012), y, .008) for g in bolts([(0, 0, 0)], .007)]
        o += [g.rot("Y", s * 90).move(s * W / 2, y, z) for y, z in ((-D / 2 + .03, .08), (-D / 2 + .03, .24), (D / 2 - .03, .06), (D / 2 - .03, .42)) for g in bolts([(0, 0, 0)], .008)]
    a = math.degrees(math.atan2(.135, D - .03))
    lid = [bx(0, 0, 0, W + .050, D + .075, .006, zn, .002), bx(0, -(D + .075) / 2 + .002, -.018, W + .050, .005, .022, zn), *[bx(s * (W / 2 + .023), 0, -.018, .005, D + .075, .022, zn) for s in (-1, 1)], *bolts([(s * (W / 2 - .035), y, .006) for s in (-1, 1) for y in (-.15, .15)], .010)]
    o.append(mv(lid, 0, -.006, .432, rx=a))
    o.append(bx(0, D / 2 + .012, .470, W + .046, .05, .006, zn, .001))
    o += [mv([bx(0, 0, 0, W - .036, .005, .160, zn, .001)], 0, -.160, .212, rx=-7), bx(0, D / 2 - .012, .05, W - .036, .006, .42, zn), bx(0, -.02, .050, W - .036, .28, .006, zn)]                  # hopper front, back, floor
    o += [bx(0, -.165, .050, W - .036, .006, .105, zn), rod([(-W / 2 + .018, -.165, .155), (W / 2 - .018, -.165, .155)], .0045, zn, n(6, 10))]
    o.append(bx(0, -.115, .085, W - .042, .096, .046, "Clay#a87b40"))
    r = np.random.default_rng(4)
    C = [g0.sphere(1, n(5, 7), n(3, 5), "Clay#" + c).scale(.0052, .0042, .0036).rot("Z", float(r.uniform(0, 180))).move(float(r.uniform(-.225, .225)), float(r.uniform(-.158, -.085)), .131 + float(r.uniform(0, .007))) for k in range(n(110, 620)) for c in (("c99a58", "b98646", "d8ad6c")[k % 3],)]
    o += C
    for s in (-1, 1):                                                      # plates that carry the levers
        o += [bx(s * (W / 2 - .032), -D / 2 - .006, .205, .046, .008, .080, zn, .002), *[g.rot("X", 90).move(s * (W / 2 - .032), -D / 2 - .010, z) for z in (.222, .265) for g in bolts([(0, 0, 0)], .008)]]
    return o


def feeder_step():
    """Ribbed foot plate with its two arms; the joint is where the arms are bolted on (see src/hens.js)."""
    zn, W = "Steel#9aa1a8", .50
    o = [bx(0, -.235, -.178, W - .05, .215, .014, zn, .005)]
    o += [g0.cylinder(.0062, W - .075, n(6, 12), 0, 1, zn).rot("Y", 90).move(-(W - .075) / 2, -.325 + .0185 * k, -.163) for k in range(n(8, 11))]
    for s in (-1, 1):
        x = s * (W / 2 - .018)
        L = [(x, -.004, 0), (x, -.155, -.165)]
        o += [g0.sweep(L, .01, 4, zn, section=[(-.004, -.014), (.004, -.014), (.004, .014), (-.004, .014)]), *[g.rot("Y", s * 90).move(x + s * .004, y, z) for _, y, z in L for g in bolts([(0, 0, 0)], .011)], rod([(x - s * .03, -.155, -.168), (x + s * .004, -.155, -.168)], .007, zn, n(6, 10))]
    return o


def cane(a, b, r, seed=0, c="d98f2c"):
    """Bamboo from a to b: nodes with their ridge, cut ends with a hollow."""
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    d, k, rr = (b - a) / L, max(1, round(L / .22)), np.random.default_rng(seed)
    o = [g0.sweep([tuple(a + d * L * t) for t in np.linspace(0, 1, 2 * k + 1)], r, n(8, 16), "Plastic#" + c, taper=lambda t: 1 - .05 * sin(PI * ((t * k) % 1)))]
    for i in range(k + 1):
        q = min(.985, max(.015, (i + rr.uniform(-.12, .12)) / k))
        p = a + d * L * q
        if 0 < i < k:
            o.append(g0.sweep([tuple(p - d * .006), tuple(p - d * .002), tuple(p + d * .002), tuple(p + d * .006)], r * 1.10, n(8, 16), "Plastic#b06a1e", taper=lambda t: .93 + .1 * sin(PI * t)))
            if T.hd():
                o.append(g0.sweep([tuple(p + d * .007), tuple(p + d * .014)], r * 1.005, 16, "Plastic#e9bd6c"))
    for p, s in ((a, -1), (b, 1)):
        o.append(g0.sweep([tuple(p), tuple(p + d * s * .0012)], r * .86, n(8, 16), "Wood#e3c48a"))
        o.append(g0.sweep([tuple(p), tuple(p + d * s * .0018)], r * .45, n(6, 12), "Wood#7c5526"))
    for g in o:
        g.smooth = 60
    return o


def lashing(p, a, b, r, k=4):
    """Rattan round the crossing of two canes with the directions a and b: turns on both, and a cross over the joint."""
    p, a, b, o, m = np.array(p, float), np.array(a, float), np.array(b, float), [], "Straw#d9a566"
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    w, kk = .0042, n(3, 6)
    for d, e, sh in ((a, b, 1), (a, b, -1), (b, a, 1)):
        u = np.cross(d, e)
        u /= np.linalg.norm(u)
        v = np.cross(d, u)
        for i in range(kk):
            q = p + d * sh * (r * 1.15 + i * w * 1.9 * (6 / kk) * .55)
            o.append(g0.sweep([tuple(q + (u * cos(t) + v * sin(t)) * (r + w * .6)) for t in np.linspace(0, 2 * PI, n(9, 17))[:-1]], w, n(4, 7), m, closed=True))
    u = np.cross(a, b)
    u /= np.linalg.norm(u)
    for s in (-1, 1):
        for i in range(n(2, 4)):
            f = (i - (n(2, 4) - 1) / 2) * w * 1.7
            D, E = (a + b * s) / np.linalg.norm(a + b * s), (a - b * s) / np.linalg.norm(a - b * s)
            o.append(g0.sweep([tuple(p + D * r * 1.9 * t + E * f + u * (r * 2.02 - r * .9 * abs(t) ** 2.2)) for t in np.linspace(-1, 1, n(5, 9))], w, n(4, 7), m))
    return o


def roost():
    """A-frame of bamboo: four legs, two perches on the front pair, a bar low on each side."""
    o, r, W, H = [], .024, .62, .86
    F, Bk = lambda s, t: np.array([s * W, -.30 + .25 * t, H * t]), lambda s, t: np.array([s * W, .30 - .25 * t, H * t])  # noqa: E731
    for i, s in enumerate((-1, 1)):
        o += cane(F(s, 0), F(s, 1.03), r * 1.08, 10 + i) + cane(Bk(s, 0), Bk(s, 1.03) + (0, .03, 0), r, 20 + i)
        q = .20
        o += cane(F(s, q) + (0, -.03, 0), Bk(s, q) + (0, .03, 0), r * .70, 30 + i)
        for f in (F, Bk):
            o += lashing(f(s, q), f(s, 1) - f(s, 0), (0, 1, 0), r * .92)
        o += rope([tuple((F(s, .985) + Bk(s, .985)) / 2 + np.array((cos(a) * r * 1.2, sin(a) * r * 2.5, .004 * sin(3 * a)))) for a in np.linspace(0, 2 * PI, 17)[:-1]], .0055, "Straw#d9a566", True)
    for j, t in enumerate((.46, .80)):
        y = np.array([0, -r * 1.7, 0])
        o += cane(F(-1.09, t) * (1, 1, 1) + y, F(1.09, t) + y, r * .92, 40 + j)
        for s in (-1, 1):
            o += lashing(F(s, t) + y * .5, F(s, 1) - F(s, 0), (1, 0, 0), r)
    return o


def weave_wall(f, z0, z1, m, r=.0042):
    """Diagonal bands that pass over and under each other on a wall of revolution with radii f(z) -> (rx, ry)."""
    o, k = [], n(18, 30)
    for s in (-1, 1):
        for i in range(k):
            a, P = 2 * PI * i / k, []
            steps = n(9, 22)
            for j in range(steps):
                t = j / (steps - 1)
                z = z0 + (z1 - z0) * t
                rx, ry = f(z)
                b = a + s * t * 1.15
                w = .0036 * s * cos(PI * (t * 1.15 * k / PI) + i * PI) if T.hd() else .0016 * s
                P.append(((rx + w) * cos(b), (ry + w) * sin(b), z))
            o.append(g0.sweep(P, .006, 4, m[i % len(m)], section=[(-.0088, -.0013), (.0088, -.0013), (.0088, .0013), (-.0088, .0013)]))
    return o


def eggbasket(full=True):
    """Oval bamboo basket, diagonal weave, bound rim, tall arched handle, straw and eleven eggs."""
    m, d = ["Straw#b27a35", "Straw#c48d45", "Straw#a06a2c"], "Straw#7a4a1c"
    f = lambda z: ((.128 + .050 * min(1, z / .13) ** .7), (.098 + .040 * min(1, z / .13) ** .7))  # noqa: E731
    o = [g0.loft([[(f(z)[0] * .965 * cos(a), f(z)[1] * .965 * sin(a), z) for a in np.linspace(0, 2 * PI, n(20, 36), endpoint=False)] for z in (.004, .03, .07, .11, .140)], d), *weave_wall(f, .006, .135, m)]
    ell = lambda rx, ry, z, k=n(22, 44): [(rx * cos(a), ry * sin(a), z) for a in np.linspace(0, 2 * PI, k, endpoint=False)]  # noqa: E731
    o += [g0.sweep(ell(.183, .143, z), .0062, n(5, 9), c, closed=True) for z, c in ((.136, m[1]), (.147, m[0]))] + [g0.sweep(ell(.134, .104, .006), .007, n(5, 8), m[2], closed=True)]
    for i in range(n(14, 26)):                                             # binding of the rim
        a = 2 * PI * i / n(14, 26)
        o += [mv([g0.sweep([(.0095 * cos(t), 0, .013 * sin(t)) for t in np.linspace(0, 2 * PI, n(6, 10))[:-1]], .0036, n(4, 6), "Straw#d6a864", closed=True)], .183 * cos(a), .143 * sin(a), .1415, r=math.degrees(a))]
    for dy in (-.007, .007):                                               # two canes make the handle
        o.append(g0.sweep([(.182 * cos(t), dy, .150 + .245 * sin(t) ** .85) for t in np.linspace(0, PI, n(13, 25))], .0072, n(6, 10), "Straw#b9803c"))
    for t0, k in ((PI / 2, n(4, 9)), (.30, n(5, 12)), (PI - .30, n(5, 12))):
        for i in range(k):
            t = t0 + (i - (k - 1) / 2) * .048 * (9 / k) ** .8
            x, z = .182 * cos(t), .150 + .245 * max(0, sin(t)) ** .85
            o.append(mv([g0.sweep([(.0105 * cos(q), .0165 * sin(q), 0) for q in np.linspace(0, 2 * PI, n(7, 12))[:-1]], .0036, n(4, 6), "Straw#dcb271", closed=True)], x, 0, z, ry=90 - math.degrees(t)))
    if full:
        o += [g0.loft([[(rx * cos(a), ry * sin(a), z) for a in np.linspace(0, 2 * PI, n(14, 24), endpoint=False)] for rx, ry, z in ((.15, .115, .08), (.172, .133, .118), (.10, .07, .128), (.02, .02, .130))], "Straw#c79a4c")] + straw((0, 0, .112), n(60, 260), .165, .125, .038, .45)
        r = np.random.default_rng(6)
        for i, (x, y) in enumerate([(-.085, .035), (-.03, .050), (.028, .052), (.083, .035), (-.105, -.018), (-.052, -.002), (.0, .004), (.054, -.002), (.104, -.016), (-.030, -.055), (.030, -.056)]):
            o.append(egg(x, y, .126 + .020 * (1 - (x / .14) ** 2 - (y / .1) ** 2), float(r.uniform(0, 360)), float(r.uniform(8, 32)), EGGS[i % 5]))
    return o


def grainbasket():
    """The same basket with maize and paddy for scattering."""
    r, o = np.random.default_rng(9), eggbasket(False)
    top = lambda x, y: .128 + .022 * max(0, 1 - (x / .165) ** 2 - (y / .125) ** 2)  # noqa: E731
    o.append(g0.loft([[(k * .168 * cos(a), k * .128 * sin(a), top(k * .168 * cos(a), k * .128 * sin(a)) - .003) for a in np.linspace(0, 2 * PI, n(14, 24), endpoint=False)] for k in (1, .8, .55, .3, .05)], "Clay#c99a45"))
    for i in range(n(90, 700)):
        a, q = r.uniform(0, 2 * PI), math.sqrt(r.random())
        x, y = .16 * q * cos(a), .12 * q * sin(a)
        o.append(g0.sphere(1, n(5, 7), n(3, 5), "Plastic#" + ("e3a92c", "d8b66a", "efc04a")[i % 3]).scale(.0050, .0038, .0030).rot("Z", float(r.uniform(0, 180))).move(x, y, top(x, y)))
    return o


def carton(z0=0., eggs=True):
    """Pulp tray, two by three, pale green: cups below, a raised rim, posts between the eggs."""
    m, o, nx, ny, p = "Plaster#93a479", [], 3, 2, .0505
    W, D, k = nx * p + .020, ny * p + .020, n(6, 12)
    H = lambda x, y: (  # noqa: E731
        lambda u, v: .044 - .034 * max(0, 1 - (math.hypot(u, v) / .58) ** 2.6) + .012 * max(0, 1 - math.hypot(abs(u) - .5, abs(v) - .5) / .26))(((x / p + nx / 2) % 1) - .5, ((y / p + ny / 2) % 1) - .5) if abs(x) <= nx * p / 2 and abs(y) <= ny * p / 2 else .044
    nu, nv = nx * k + 2, ny * k + 2
    X = np.concatenate([[-W / 2], np.linspace(-nx * p / 2, nx * p / 2, nx * k + 1), [W / 2]])
    Yy = np.concatenate([[-D / 2], np.linspace(-ny * p / 2, ny * p / 2, ny * k + 1), [D / 2]])
    for s in (1, -1):
        V = [(x, y, H(x, y) - (.0022 if s < 0 else 0)) for y in Yy for x in X]
        F = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i)[::s] for j in range(nv) for i in range(nu)]
        g = ultra.mesh(V, F, [[(V[q][0], V[q][1]) for q in f] for f in F], m, smooth=60)
        o.append(g)
    e = [(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)]
    o += [g0.sweep(g0.fillet_path([(*q, .042) for q in e] + [(*e[0], .042)], .012, 4), .0032, n(4, 8), m)]
    for g in o:
        mv([g], 0, 0, z0)
    for i in range(6 if eggs else 0):
        o.append(egg((i % 3 - 1) * p, (i // 3 - .5) * p, z0 + .012, i * 70, 4, EGGS[i % 5], .98))
    return o


def nestbox():
    """Laying box of planks on four legs, corrugated roof, front board, straw."""
    w1, w2, W, D = "Wood#9a5f3c", "Wood#8a5232", .56, .50
    zt = lambda y: .720 - (.50) * (D / 2 - y) * .62  # noqa: E731
    o = [bx(s * (W / 2 - .025), y, 0, .050, .050, .17, w1, .004) for s in (-1, 1) for y in (-D / 2 + .025, D / 2 - .025)]
    o += [bx(0, 0, .150, W - .01, D - .01, .018, w2)]
    for s in (-1, 1):
        for k in range(4):                                                 # side planks, cut along the slope
            a, b = .150 + .142 * k, .150 + .142 * (k + 1) - .004
            top = lambda y: min(b, zt(y))  # noqa: E731,B023
            Yq = [y for y in np.linspace(-D / 2, D / 2, 13) if zt(y) > a + .01 and y >= -D / 2 + .27 * max(0, (a - .30)) * 1.]
            if len(Yq) > 1:
                P = [(Yq[0], a), (Yq[-1], a)] + [(y, top(y)) for y in Yq[::-1]]
                o.append(g0.prism(P, .018, .002, n(1, 2), (w1, w2)[k % 2]).rot("Z", 90).move(s * (W / 2 - .009), 0, 0))
        o.append(g0.sweep([(s * (W / 2 - .022), -D / 2 + .010, .165), (s * (W / 2 - .022), -D / 2 + .125, .590)], .02, 4, w1, section=[(-.022, -.020), (.022, -.020), (.022, .020), (-.022, .020)]))
        o.append(bx(s * (W / 2 - .022), D / 2 - .03, .165, .034, .034, .53, w2))
        o += [g.rot("Y", s * 90).move(s * W / 2, y, z) for y in (-D / 2 + .03, D / 2 - .03) for z in (.19, .26, .33, .40, .47) if zt(y) > z + .05 for g in (g0.cylinder(.0055, .002, n(6, 10), .0005, 1, "Steel#6d6762"),)]
    o += [bx(0, D / 2 - .009, .150 + .142 * k, W - .036, .018, .138 if k < 3 else .125, (w2, w1)[k % 2], .002) for k in range(4)]
    o += [bx(0, -D / 2 - .010, .138, W + .02, .022, .118, w1, .004), *[g.rot("X", 90).move(s * (W / 2 - .03), -D / 2 - .021, z) for s in (-1, 1) for z in (.165, .228) for g in (g0.cylinder(.0062, .0025, n(6, 12), .0006, 1, "Steel#6d6762"),)], bx(0, -D / 2 + .135, .560, W - .02, .030, .040, w2, .003)]
    a, R = math.atan(.31), []                                              # roof
    nx, L = n(40, 110), D + .16
    fn = lambda u, v: ((W + .12) * (u - .5), (L * (v - .5)) * cos(a), (L * (v - .5)) * sin(a) + .013 * cos(u * 2 * PI * 7.5))  # noqa: E731
    g = g0.sheet(fn, nx, n(2, 8), .0022, "PaintedMetal#4f8f8a")
    g.smooth = 60
    R.append(g)
    R += [g0.cylinder(.008, .004, n(6, 12), .001, 1, "Steel#7a5a44").rot("X", math.degrees(a)).move(x, y * cos(a), y * sin(a) + .014) for x in np.array([-3, -1, 1, 3]) * (W + .12) / 7.5 * .98 for y in (-L / 2 + .035, L / 2 - .035)]
    o += mv(R, 0, -.035, zt(-.035) + .020)
    o += straw((0, -.03, .172), n(120, 520), W / 2 - .05, D / 2 - .05, .085, .38)
    o.append(g0.loft([[(rx * cos(t), ry * sin(t) - .03, z) for t in np.linspace(0, 2 * PI, n(14, 24), endpoint=False)] for rx, ry, z in ((.24, .20, .170), (.24, .20, .215), (.15, .12, .190), (.03, .03, .180))], "Straw#b98b41"))
    return o


def waterer():
    """Tank with a teal screw lid on a galvanised stand, a pipe with two red cups and nipples. The water is a model of its own (its level changes)."""
    st, pv, rd, W = "Steel#9ea3a6", "Plastic#ece8e4", "Plastic#c4231f", .40
    o = []
    for x in (-1, 1):
        for y in (-1, 1):
            o += [bx(x * (W / 2 - .018), y * (W / 2 - .018), .035, .036, .036, .500, st, .003), bx(x * (W / 2 - .018), y * (W / 2 - .018), 0, .044, .044, .040, "Rubber#26272a", .004)]
            o += [g.rot("X", 90 if y < 0 else -90).move(x * (W / 2 - .018), y * W / 2, .515) for g in bolts([(0, 0, 0)], .008)]
    for z in (.500, .120):
        o += [bx(0, y * (W / 2 - .018), z, W - .07, .032, .034, st, .002) for y in (-1, 1)] + [bx(x * (W / 2 - .018), 0, z, .032, W - .07, .034, st, .002) for x in (-1, 1)]
    sec = lambda w, z: [(x, y, z) for x, _, y in g0.superellipse(0, 0, w, w, 7, n(20, 40))]  # noqa: E731
    tank = g0.loft([sec(.30, .538), sec(.355, .542), sec(.368, .560), sec(.372, .650), sec(.372, .750), sec(.366, .772), sec(.340, .786), sec(.16, .792), sec(.140, .796), sec(.140, .806)], "Plastic#d4d9d9")
    tank.smooth = 50
    o += [tank, g0.cylinder(.080, .040, n(20, 40), .004, n(1, 2), "Plastic#17797a").move(0, 0, .803), g0.cylinder(.084, .006, n(20, 40), .001, 1, "Plastic#17797a").move(0, 0, .803)]
    o += [bx(.0805 * cos(a), .0805 * sin(a), .810, .0045, .0045, .027, "Plastic#136a6b") for a in np.linspace(0, 2 * PI, n(20, 44), endpoint=False)]
    yp = -W / 2 - .004
    o += [g0.cylinder(.030, .034, n(12, 22), .003, 1, pv).move(0, 0, .500), g0.sweep(g0.fillet_path([(0, 0, .505), (0, 0, .425), (0, yp, .425)], .035, n(3, 6)), .0165, n(9, 16), pv), g0.cylinder(.0165, .44, n(10, 18), 0, 1, pv).rot("Y", 90).move(-.22, yp, .425)]
    o += [g0.cylinder(.021, .034, n(10, 18), .002, 1, pv).rot("Y", 90).move(x, yp, .425) for x in (-.236, .202, -.045, .012)] + [g0.cylinder(.022, .03, n(10, 18), .002, 1, pv).rot("X", 90).move(0, yp + .035, .425)]
    for x in (-.120, .120):
        o += [bx(x, yp - .002, .404, .036, .046, .042, rd, .004), bx(x, yp - .026, .318, .010, .010, .105, rd, .002), bx(x, yp + .030, .330, .030, .006, .09, rd, .002), g0.cylinder(.008, .030, n(8, 14), .001, 1, "Steel").move(x, yp - .004, .376), g0.cylinder(.0045, .020, n(6, 12), .001, 1, "Steel").move(x, yp - .004, .358), *[g.rot("X", 90).move(x, yp - .024, .424) for g in bolts([(0, 0, 0)], .0055)]]
        cup = g0.lathe([(0, .0), (.020, .002), (.038, .016), (.050, .038), (.053, .046), (.0505, .0465), (.047, .038), (.035, .019), (.018, .007), (0, .006)], n(16, 30), rd).move(x, yp - .006, .296)
        cup.smooth = 50
        o += [cup, g0.cylinder(.040, .003, n(14, 24), 0, 1, "Plastic#8fb0b8").move(x, yp - .006, .3225)]
    return o


def fence():
    """One and a half metres of low bamboo fence: two posts, two rails, split canes."""
    o = cane((-.75, 0, 0), (-.75, 0, 1.0), .030, 1, "c98a34")
    for j, z in enumerate((.24, .74)):
        o += cane((-.79, -.034, z), (.79, -.034, z + .012), .017, 3 + j, "cf9540")
    r = np.random.default_rng(8)
    for i in range(n(9, 9)):
        x = -.62 + .155 * i
        h, l = .84 + float(r.uniform(-.05, .07)), float(r.uniform(-.014, .014))
        o += [g0.sweep([(x, 0, .02), (x + l, .002, h * .5), (x + l * 2, 0, h)], .0135, n(5, 9), f"Plastic#{('c98f3e', 'bd8236', 'd39c4c')[i % 3]}", taper=lambda t: 1 - .1 * t)]
        o += [g0.sweep([(x + l * z + .017 * cos(a), .017 * sin(a) - .012, z + .006 + .010 * cos(a)) for a in np.linspace(0, 2 * PI, n(6, 12))[:-1]], .0035, n(3, 5), "Straw#d9a566", closed=True) for z in (.24, .74)]
    return o


def hencrate():
    """Round-topped bamboo cage, as on the back of a pickup to the market; the hen looks out."""
    o, c = [], "c98f3e"
    W, D, H = .58, .40, .44
    for z in (.02, H * .5, H):
        k = 1 if z < H else .96
        o += [rod([(s * W / 2 * k, -D / 2 * k, z), (s * W / 2 * k, D / 2 * k, z)], .010, "Plastic#" + c, n(5, 8)) for s in (-1, 1)] + [rod([(-W / 2 * k, s * D / 2 * k, z), (W / 2 * k, s * D / 2 * k, z)], .010, "Plastic#" + c, n(5, 8)) for s in (-1, 1)]
    for i in range(10):
        x = -W / 2 + W * i / 9
        o += [g0.sweep([(x, -D / 2, .01), (x * .97, -D / 2 * .96, H), (x * .97, D / 2 * .96, H), (x, D / 2, .01)], .0055, n(4, 6), "Plastic#d6a556")]
    for i in range(1, 7):
        y = -D / 2 + D * i / 7
        o += [rod([(s * W / 2, y, .01), (s * W / 2 * .97, y * .96, H)], .0055, "Plastic#d6a556", n(4, 6)) for s in (-1, 1)] + [rod([(-W / 2, y, .014), (W / 2, y, .014)], .006, "Plastic#b57f34", n(4, 6))]
    o += straw((0, 0, .02), n(24, 90), W / 2 - .05, D / 2 - .05, .02)
    return o


def crated(b):
    r = np.random.default_rng(3)
    q = far_hen(b, 0) if not T.hd() else hen(b, r)
    return hencrate() + mv(q, .02, 0, -.105, r=90, s=1.0)


def eggtrays():
    """What lies on the vehicle: three trays of eggs in a shallow crate."""
    o = [bx(0, 0, 0, .62, .44, .016, "Wood#d9b98a")] + [bx(0, s * .212, z, .62, .016, .07, "Wood#d9b98a", .002) for s in (-1, 1) for z in (.02, .11)] + [bx(s * .302, 0, z, .016, .44, .07, "Wood#d9b98a", .002) for s in (-1, 1) for z in (.02, .11)]
    for x in (-.19, 0, .19):
        for y in (-.10, .10):
            o += mv(carton(), x, y, .016)
    return o


NAMES = {"hen_leg", "chick", "egg", "eggbasket", "eggcarton", "grainbasket", "henfeeder", "henstep", "henroost", "nestbox", "henwater", "henfence", "hencrate", "box_egg", "box_hen", "waterfill"} | {f"hen{i}{k}" for i in range(1, 6) for k in ("", "b", "n", "h", "w")}


def add(P):
    for i, b in enumerate(BREED, 1):
        D = lambda k: np.random.default_rng(i * 10 + k)  # noqa: E731,B023
        P.add(f"hen{i}", lambda: hen(b, D(0)), "tool", lods=lambda: [far_hen(b, 0), far_hen(b, 1)], reach=.3)
        for k, f in (("b", body), ("n", neck), ("h", head), ("w", wing)):
            P.add(f"hen{i}{k}", lambda: f(b, D(1)), "tool", lods=lambda: [[g0.sphere(.01, 4, 3, FE + base(b, "body"))]] * 2, reach=.3)
    P.add("hen_leg", leg, "tool", lods=lambda: [[g0.sphere(.005, 4, 3, "Plastic#ffffff!")]] * 2, reach=.3)
    P.add("chick", chick, "tool", l1=(.006, .4), l2=(.014, .25), reach=.2)
    P.add("egg", lambda: [egg(0, 0, 0, 0, 78)], "tool", l1=(.01, .5), l2=(.01, .3), reach=.2)
    P.add("eggbasket", lambda: eggbasket(), "tool", l1=(.045, .35), l2=(.12, .25), reach=.5)
    P.add("grainbasket", grainbasket, "tool", l1=(.045, .35), l2=(.12, .25), reach=.5)
    P.add("eggcarton", lambda: carton(), "tool", l1=(.02, .5), l2=(.04, .3), reach=.3)
    P.add("henfeeder", feeder, "prop", l1=(.03, .5), l2=(.1, .3), reach=.8, radius=.32, mass=40)
    P.add("henstep", feeder_step, "tool", l1=(.03, .5), l2=(.1, .4), reach=.5)
    P.add("henroost", roost, "prop", l1=(.12, .3), l2=(.3, .25), reach=.8, radius=.5, mass=25)
    P.add("nestbox", nestbox, "prop", l1=(.06, .5), l2=(.15, .3), reach=.8, radius=.36, mass=60)
    P.add("henwater", waterer, "prop", l1=(.03, .5), l2=(.07, .3), reach=.8, radius=.28, mass=45)
    P.add("henfence", fence, "prop", l1=(.05, .45), l2=(.1, .25), reach=1., radius=.55, mass=60)
    P.add("hencrate", hencrate, "prop", l1=(.12, .4), l2=(.3, .4), reach=.6, radius=.3, mass=12)
    P.add("box_egg", eggtrays, "tool", l1=(.05, .25), l2=(.1, .12), reach=.5)
    P.add("box_hen", lambda: crated(BREED[2]), "tool", l1=(.03, .4), l2=(.06, .2), reach=.5)
    # one metre high, the game gives them their height: water in the tank
    P.add("waterfill", [g0.loft([[(x, y, z) for x, _, y in g0.superellipse(0, 0, .3745, .3745, 7, 28)] for z in (0, 1)], "Plastic#a9b9bd")], "tool", lods=lambda: [[g0.box(.374, .374, 1, 0, 1, "Plastic#a9b9bd", True)]] * 2, reach=.3)
