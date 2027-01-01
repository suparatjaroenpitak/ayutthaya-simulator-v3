"""One hundred and thirty props of Ayutthaya's streets, markets, homes, workshops and camp sites, modelled from five reference sheets with the im3d kits.
Every function builds one prop at the origin (metres, Z up, front = -Y, standing on z = 0 unless noted). The same function gives the
light version and the ultra version: n(a, b) picks the segment count, HD adds what can only be seen from close by.
CATALOG at the end lists the number on the sheet, the name of the model, its Thai title and its game data."""
import math
import numpy as np
from im3d import geo as g0
import architecture_kit as ak
import hard_surface_kit as hk
import ultra

NS = {}                                          # namespace of make_world.py: geo, HD and the dice change with the detail level
PI, sin, cos = math.pi, math.sin, math.cos


class _Geo:
    def __getattr__(s, k):
        return getattr(NS["geo"], k)


G = _Geo()
hd = lambda: NS["HD"]                                                        # noqa: E731
n = lambda a, b: b if NS["HD"] else a                                         # noqa: E731
rnd = lambda *a: NS["R"].uniform(*a)                                          # noqa: E731
PM, PL, WD, PW, ST, RB, FB = ("PaintedMetal#", "Plastic#", "Wood#", "PaintedWood#", "Steel", "Rubber", "Fabric#")
IRON, BRASS, DARK = "Steel#5a5651", "Gold#c9a25a", "PaintedMetal#24272a"


# ---------------------------------------------------------------- small vocabulary

def flat(g):
    return [] if g is None else [g] if isinstance(g, g0.Geo) else [x for k in g for x in flat(k)]


def mv(gs, x=0, y=0, z=0, r=0, rx=0, ry=0, s=1):
    """Turn (X, Y, then Z), scale and move a group of parts."""
    out = flat(gs)
    for g in out:
        if s != 1:
            g.scale(s, s, s)
        if rx:
            g.rot("X", rx)
        if ry:
            g.rot("Y", ry)
        if r:
            g.rot("Z", r)
        g.move(x, y, z)
    return out


def cp(gs):
    return [g.copy() for g in flat(gs)]


def bx(x, y, z, w, d, h, m, bv=0):
    """Box standing on z."""
    return G.box(w, d, h, bv, 1, m, True).move(x, y, z)


def cyl(r, h, x=0, y=0, z=0, m=ST, s=12, rt=None, ax="Z", bv=0):
    """Cylinder from (x, y, z) along +Z, +X or +Y."""
    g = G.cylinder(r, h, s, bv, 1, m, rt)
    if ax == "X":
        g.rot("Y", 90)
    elif ax == "Y":
        g.rot("X", -90)
    return g.move(x, y, z)


def lat(prof, m, s=14, closed=False):
    return G.lathe(prof, s, m, closed)


def rod(p, r, m, s=5, closed=False, taper=None, sec=None):
    return G.sweep(p, r, s, m, sec, closed, taper)


def ring(R, r, m, z=0, k=14, s=4, ax="Z"):
    """Torus round the axis."""
    k = n(k, k * 2)
    g = g0.lathe([(R + r * cos(a), r * sin(a)) for a in np.arange(n(s, s + 4)) * 2 * PI / n(s, s + 4)], k, m, True)
    if ax == "X":
        g.rot("Y", 90)
    elif ax == "Y":
        g.rot("X", 90)
    return g.move(0, 0, z)


def arc(c, r, a0, a1, k=6, plane="xz", ry=None):
    """Points of an arc in degrees; plane names the two axes, the third stays at c."""
    k, ry = n(k, k * 3), r if ry is None else ry
    i, j = "xyz".index(plane[0]), "xyz".index(plane[1])
    out = []
    for q in range(k + 1):
        a, p = math.radians(a0 + (a1 - a0) * q / k), [*c]
        p[i] += r * cos(a)
        p[j] += ry * sin(a)
        out.append(tuple(p))
    return out


def poly(pts, t, m, bv=0, y=0):
    """Flat shape of (x, z) points, thickness t along Y."""
    return G.prism(pts, t, bv, 1, m).move(0, y, 0)


def oval(cx, cz, a, b, k=10):
    k = n(k, k * 2)
    return [(cx + a * cos(2 * PI * i / k), cz + b * sin(2 * PI * i / k)) for i in range(k)]


def petal(L, w, m, t=.002, tip=.75, k=5):
    """Pointed petal in the XZ plane, foot at the origin, growing to +Z."""
    k = n(k, k * 2)
    f = [(w / 2 * sin(PI * (i / k) ** tip) ** .9, L * i / k) for i in range(1, k)]
    return poly([(0, 0), *f, (0, L), *[(-x, z) for x, z in reversed(f)]], t, m)


def flower(r, m, c="Plastic#e8c23a", k=5, w=.8, t=.002):
    """Painted five-petal flower, flat in XZ."""
    return [petal(r, r * w, m, t, .55).rot("Y", 360 / k * i) for i in range(k)] + [poly(oval(0, 0, r * .2, r * .2, 8), t * 2, c)]


def lotus(r, m, c, k=3, t=.002):
    """Lotus seen from the side, flat in XZ."""
    o = []
    for i, j in enumerate([a for q in range(k, 0, -1) for a in (-q, q)] + [0]):
        a = petal(r * (1 - .05 * abs(j)), r * .42, m, t * (1 + .5 * (k - abs(j))), .8)
        b = petal(r * .8 * (1 - .05 * abs(j)), r * .25, c, t * (1.6 + .5 * (k - abs(j))), .8).move(0, 0, r * .05) if hd() else None
        o += [g.rot("Y", j * 80 / k) for g in flat([a, b])]
    return o


def wrap(gs, rf):
    """Bend parts drawn flat in XZ (outside = -Y) round a pot whose radius at height z is rf(z)."""
    out = flat(gs)
    for g in out:
        for v in g.bm.verts:
            x, y, z = v.co
            R = rf(z)
            a = x / R
            v.co = ((R - y) * sin(a), -(R - y) * cos(a), z)
        g.bm.normal_update()
    return out


def rad(prof):
    """Radius as a function of height of a lathe profile."""
    p = sorted((z, r) for r, z in prof if r > 0)
    return lambda z: float(np.interp(z, [a for a, _ in p], [b for _, b in p]))


STROKES = {"0": "abcdefa", "1": "bc", "2": "abged", "3": "abgcd ", "4": "fgbc", "5": "afgcd", "6": "afedcg", "7": "abc", "8": "abcdefg", "9": "gfabcd"}
SEG7 = {"a": ((0, 2), (1, 2)), "b": ((1, 2), (1, 1)), "c": ((1, 1), (1, 0)), "d": ((0, 0), (1, 0)), "e": ((0, 1), (0, 0)), "f": ((0, 2), (0, 1)), "g": ((0, 1), (1, 1))}
LETTER = {"N": [(0, 0), (0, 2), (1, 0), (1, 2)], "E": [(1, 0), (0, 0), (0, 2), (1, 2), (.8, 2), (0, 2), (0, 1), (.8, 1)], "S": [(0, 0), (1, 0), (1, 1), (0, 1), (0, 2), (1, 2)], "W": [(0, 2), (.25, 0), (.5, 1.2), (.75, 0), (1, 2)],
          "M": [(0, 0), (0, 2), (.5, .8), (1, 2), (1, 0)], "K": [(0, 0), (0, 2), (0, 1), (1, 2), (0, 1), (1, 0)], "G": [(1, 2), (0, 2), (0, 0), (1, 0), (1, 1), (.5, 1)]}


def text(s, h, m, x=0, z=0, y=0, t=.0006):
    """Raised numbers and letters on a plate that faces -Y, centred on (x, z). Only on the dense levels."""
    if not hd():
        return []
    o, w, adv = [], h * .5, h * .72
    x0 = x - (len(s) * adv - (adv - w)) / 2
    for i, c in enumerate(s):
        L = [SEG7[k] for k in dict.fromkeys(STROKES[c].strip())] if c in STROKES else list(zip(LETTER[c], LETTER[c][1:])) if c in LETTER else []
        for a, b in L:
            p, q = (np.array((x0 + i * adv + a[0] * w, z - h / 2 + a[1] * h / 2)), np.array((x0 + i * adv + b[0] * w, z - h / 2 + b[1] * h / 2)))
            d = q - p
            u = d / np.linalg.norm(d) * h * .07
            v = np.array((-u[1], u[0]))
            o.append(g0.prism([tuple(p - u - v), tuple(q + u - v), tuple(q + u + v), tuple(p - u + v)], t, 0, 1, m).move(0, y, 0))
    return o


def rope(path, r, m="Straw#d9b98a", closed=False, turns=None):
    """Rope: a plain round on the light level, three laid strands on the dense one."""
    if not hd():
        return [rod(path, r, m, 5, closed)]
    P = np.array(path, float)
    if closed:
        P = np.vstack([P, P[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    k = min(420, max(8, int(s[-1] / (r * 1.6))))
    t = np.linspace(0, s[-1], k + 1)
    Q = np.stack([np.interp(t, s, P[:, i]) for i in range(3)], 1)
    T = np.gradient(Q, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    a = np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0))
    A = []
    for q in T:
        a = a - q * (a @ q)
        a /= np.linalg.norm(a) + 1e-9
        A.append(a.copy())
    A = np.array(A)
    Bn = np.cross(T, A)
    w = 2 * PI * round(s[-1] / (r * 8)) / s[-1]
    out = []
    for j in range(3):
        f = t * w + j * 2 * PI / 3
        S = Q + r * .52 * (A * np.cos(f)[:, None] + Bn * np.sin(f)[:, None])
        out.append(g0.sweep([tuple(q) for q in (S[:-1] if closed else S)], r * .56, 6, m, None, closed))
    return out


def basket(prof, m="Straw#c99a55", ribs=14, rings=6, r=.004, lining=True, m2=None):
    """Woven wall on a lathe profile: upright ribs, bands that go over and under them, thin lining behind."""
    f, z0, z1 = rad(prof), min(z for _, z in prof), max(z for _, z in prof)
    ribs, rings = n(ribs, ribs * 2), n(rings, rings * 3)
    o = [lat([(f(z) - r * 1.2, z) for z in np.linspace(z0, z1, n(5, 9))], m2 or m, n(ribs, ribs // 2))] if lining else []
    for i in range(ribs):
        a = 2 * PI * i / ribs
        o.append(g0.sweep([(f(z) * cos(a), f(z) * sin(a), z) for z in np.linspace(z0, z1, n(5, 10))], r, n(3, 5), m))
    for j in range(rings):
        z, k = z0 + (z1 - z0) * (j + .5) / rings, n(ribs, ribs * 2)
        o.append(g0.sweep([((f(z) + r * (1.0 if not hd() else 1.5 * cos(PI * q + PI * j))) * cos(2 * PI * q / k), (f(z) + r * (1.0 if not hd() else 1.5 * cos(PI * q + PI * j))) * sin(2 * PI * q / k), z) for q in range(k)], r * .9, n(3, 5), m, None, True))
    return o


class Leaves:
    """Many modelled leaves in one mesh."""
    def __init__(s):
        s.V, s.F, s.U = [], [], []

    def add(s, o, yaw, pitch, L, w, droop=.6, seg=5, fold=.25, wave=0, tip=.7):
        """Leaf from o: heading yaw (degrees), first rising by pitch, then bending down by droop (radians)."""
        c, t = cos(math.radians(yaw)), sin(math.radians(yaw))
        a, x, z, b = math.radians(pitch), 0., 0., len(s.V)
        for i in range(seg + 1):
            v = i / seg
            q = w / 2 * max(.04, sin(PI * min(1, v ** tip)) ** .8)
            for k in (-1, 0, 1):
                y, h = k * q, z + (abs(k) * fold * q) + (wave * w * sin(v * 26 + k) * abs(k))
                s.V.append((o[0] + x * c - y * t, o[1] + x * t + y * c, o[2] + h))
                s.U.append((.1 * k, v * L))
            x += L / seg * cos(a)
            z += L / seg * sin(a)
            a -= droop / seg
        for i in range(seg):
            for k in (0, 1):
                j = b + i * 3 + k
                s.F.append((j, j + 1, j + 4, j + 3))
        return s

    def done(s, m):
        return ultra.mesh(s.V, s.F, [[s.U[i] for i in f] for f in s.F], m, smooth=70)


def bolts(pts, r, h=.6, m=ST):
    """Hexagon heads standing on z."""
    return [g.move(*p) for p in pts for g in ([g0.cylinder(r, r * h, 6, 0, 1, m)] if not hd() else hk.bolt(r, r * h, m, True))]


def wheel(r, w, m=RB, hub=ST, s=14, spokes=0, rimr=.62):
    """Small wheel, axis X."""
    p = [(r * rimr, -w / 2), (r * .93, -w / 2), (r, -w * .28), (r, w * .28), (r * .93, w / 2), (r * rimr, w / 2)]
    o = [lat(p, m, s, True).rot("Y", 90)]
    if spokes:
        return o + [lat([(r * rimr * .9, -w * .4), (r * rimr * 1.02, -w * .4), (r * rimr * 1.02, w * .4), (r * rimr * .9, w * .4)], hub, s, True).rot("Y", 90), cyl(r * .13, w * 1.2, -w * .6, 0, 0, hub, 8, ax="X")] + \
            [rod([(.3 * w * (1 if i % 2 else -1), r * .1 * cos(2 * PI * i / spokes), r * .1 * sin(2 * PI * i / spokes)), (0, r * rimr * .95 * cos(2 * PI * (i + .5) / spokes), r * rimr * .95 * sin(2 * PI * (i + .5) / spokes))], r * .006 + .0008, ST, n(3, 5)) for i in range(spokes)]
    return o + [lat([(0, -w * .36), (r * .2, -w * .42), (r * .26, -w * .2), (r * rimr * 1.02, -w * .3), (r * rimr * 1.02, w * .3), (r * .26, w * .2), (r * .2, w * .42), (0, w * .36)], hub, s).rot("Y", 90)]


def caster(r, x, y, z, a=0, m=ST):
    """Castor below a point."""
    if hd():
        f, w, _ = hk.caster(r, r * .5, r * 1.5, m, RB)
        return mv([f, w], x, y, z, a)
    return mv([bx(0, 0, -.012, r * 1.4, r * 1.4, .012, m), *[bx(q * r * .36, r * .3, -r * 1.5, .004, r * .7, r * 1.45, m) for q in (-1, 1)], *mv(wheel(r, r * .5, s=10), 0, r * .5, -r * 1.25)], x, y, z, a)


# ---------------------------------------------------------------- 001-020 streets

def bench():
    gr, w = PM + "2f6b45", WD + "8a5230"
    o = []
    for i in range(5):                                           # seat slats, then the back
        o.append(bx(0, -.24 + i * .1, .43 + .006 * abs(i - 2), 1.66, .075, .03, w, .006))
    for i in range(6):
        o += mv(bx(0, 0, 0, 1.66, .028, .062, w, .006), 0, .245 + .021 * i, .51 + i * .077, rx=-15)
    for x in (-.8, .8):
        fr = lambda p, r=.021: rod([(x, a, b) for a, b in p], r, gr, n(5, 8))  # noqa: E731,B023
        sp = lambda c, r0, a0, tr, sg=1: [(c[0] + r0 * (1 - .75 * i / 14) * cos(a0 + sg * tr * i / 14 * 2 * PI), c[1] + r0 * (1 - .75 * i / 14) * sin(a0 + sg * tr * i / 14 * 2 * PI)) for i in range(0, 15, n(2, 1))]  # noqa: E731
        o += [fr([(-.33, .02), (-.29, .14), (-.24, .28), (-.27, .42)], .026), fr([(.36, .02), (.3, .16), (.22, .3), (.24, .44), (.3, .68), (.37, .92), (.41, .95), (.45, .92), (.43, .88)], .025), fr([(-.28, .42), (0, .4), (.24, .43)], .022)]
        o += [fr([(.3, .7), (.1, .69), (-.14, .67), (-.29, .64), (-.33, .57), (-.29, .52), (-.24, .55)], .027), fr([(-.26, .43), (-.2, .52), (-.25, .6)], .018)]
        o += [fr(sp((-.09, .54), .1, 0, 1.4), .012), fr(sp((.12, .55), .09, PI, 1.4, -1), .012), fr(sp((-.13, .29), .1, .8, 1.4), .013), fr(sp((.12, .29), .1, 2.2, 1.4, -1), .013), fr([(-.28, .16), (0, .22), (.29, .16)], .015)]
        o += [bx(x, y, 0, .1, .12, .03, gr, .006) for y in (-.34, .37)] + bolts([(x, y, .03) for y in (-.37, .4)], .012)
    if hd():
        o += [g for x in (-.7, 0, .7) for i in range(5) for g in mv(hk.bolt(.007, .004, ST), x, -.24 + i * .1, .46 + .006 * abs(i - 2))]
        o += [bx(0, -.04, .405, .05, .45, .025, gr), *[bx(s * .4, -.04, .405, .035, .45, .022, gr) for s in (-1, 1)], *mv(bx(0, 0, 0, .05, .02, .46, gr), 0, .275, .5, rx=-15)]
    return o


def streetlamp():
    s = "Steel#a9b0b3"
    o = [bx(0, 0, 0, .42, .42, .03, s), lat([(0, .03), (.13, .03), (.12, 1.55), (.085, 1.6), (0, 1.6)], PM + "e9e9e4", 12), *[lat([(.128 - .006 * i, .3 + .42 * i), (.131 - .006 * i, .3 + .42 * i), (.127 - .006 * i, .5 + .42 * i), (.124 - .006 * i, .5 + .42 * i)], PM + "1d2022", 12, True) for i in range(3)]]
    o += [cyl(.075, 4.7, 0, 0, 1.55, s, 9, .055), rod([(0, 0, 6.2), *arc((0, -1.45, 6.25), 1.45, 0, 88, 6, "yz"), (0, -1.75, 7.72)], .05, s, 7)]
    o += [G.loft([[(p, y, q) for p, _, q in g0.superellipse(0, z, w, h, 3, n(8, 20))] for y, w, h, z in ((-1.68, .1, .09, 7.72), (-1.8, .2, .15, 7.72), (-2.1, .32, .19, 7.72), (-2.45, .27, .15, 7.7), (-2.56, .12, .08, 7.69))], "PaintedMetal#a7adaf")]
    o += [G.sphere(1, 10, 6, "PaintedMetal#fff2cf*").scale(.12, .3, .05).move(0, -2.15, 7.63)] + bolts([(a * .16, b * .16, .03) for a in (-1, 1) for b in (-1, 1)], .025)
    return o + ([ring(.075, .012, s, 1.62), ring(.06, .01, s, 6.2), *hk.bolt(.012, .01, s)] if hd() else [])


def postbox():
    r, c = PM + "b5211f", PM + "ece4d0"
    o = [bx(0, 0, 0, .6, .52, .2, PM + "2a2827", .015), bx(0, 0, .2, .5, .42, 1.0, r, .01), bx(0, 0, 1.2, .56, .48, .05, r, .01)]
    o += [g0.loft([[(-w, -d, z), (w, -d, z), (w, d, z), (-w, d, z)] for z, w, d in ((1.25, .3, .26), (1.28, .3, .26), (1.42, .05, .04), (1.44, .035, .03))], r)]
    o += [bx(0, -.215, 1.05, .28, .03, .1, c, .008), bx(0, -.232, 1.085, .2, .01, .022, PL + "151515"), *mv(bx(0, 0, 0, .27, .05, .01, c), 0, -.24, 1.12, rx=25), bx(0, -.214, .28, .38, .014, .68, r, .004)]
    # winged emblem of the post, as a simple relief
    e = []
    for s in (-1, 1):
        for i in range(n(3, 5)):
            e.append(petal(.1 - .012 * i, .028, c, .006).rot("Y", s * (42 + i * 17)).move(s * .008, 0, .03 - .012 * i))
        e.append(petal(.06, .02, c, .006).rot("Y", s * 155).move(s * .01, 0, -.01))
    e += [poly([(-.02, .05), (-.012, -.03), (0, -.05), (.012, -.03), (.02, .05), (0, .065)], .01, c), poly(oval(0, .08, .014, .016), .01, c), petal(.05, .016, c, .008).move(0, 0, .085), *[petal(.07, .02, c, .006).rot("Y", 180 + 14 * q).move(0, 0, -.03) for q in (-1, 0, 1)]]
    o += mv(e, 0, -.224, .77) + [cyl(.016, .018, .14, -.238, .56, ST, 10, ax="Y"), cyl(.01, .024, .14, -.24, .56, "Steel#6a6a6a", 6, ax="Y")]
    return o + ([mv(hk.hinge(.07, .007, .03), -.19, -.224, z) for z in (.36, .8)] + [text("13", .035, c, 0, 1.225, -.241)] if hd() else [])


def wheeliebin():
    c = PL + "2f7d4a"
    s = lambda z, w, d: [(x, y, z) for x, _, y in g0.superellipse(0, 0, w, d, 7, n(16, 36))]  # noqa: E731
    o = [g0.loft([s(0, .4, .46), s(.02, .44, .5), s(.88, .56, .66), s(.9, .56, .66)], c), g0.loft([s(.86, .6, .7), s(.92, .61, .71), s(.92, .56, .66), s(.86, .56, .66)], c), g0.loft([s(.925, .6, .72), s(.955, .6, .72), s(.995, .5, .62), s(1.0, .44, .56)], c)]
    o += [bx(.0, -.36, .95, .24, .035, .03, c, .006), rod([(-.22, .36, .9), (-.22, .42, .93), (.22, .42, .93), (.22, .36, .9)], .014, c)]
    for x in (-.3, .3):
        o += mv(wheel(.1, .05, hub=PL + "3a3d3f"), x, .29, .1)
    o += [cyl(.012, .6, -.3, .29, .1, ST, 6, ax="X"), bx(0, .27, .08, .42, .08, .1, c)]
    o += [bx(x, y, .78, .02 if a else .03, .03 if a else .02, .1, c) for x, y, a in [(-.2 + .1 * i, s * .335, 0) for i in range(5) for s in (-1, 1)] + [(s * .285, -.24 + .12 * i, 1) for i in range(5) for s in (-1, 1)]]
    return o + ([rod([(q * .16, -.28 - .02, 1.0), (q * .16, -.3, 1.03), (q * .16, .2, 1.03), (q * .16, .22, 1.0)], .01, c, 6) for q in (-1, 1)] if hd() else [])


def bussign():
    w, b = PM + "eef0ee", PM + "1257a5"
    o = [cyl(.17, .025, m="Steel", s=16), cyl(.045, .1, z=.025, s=12), cyl(.032, 2.0, z=.02, s=10), *bolts([(.13 * cos(a), .13 * sin(a), .025) for a in np.arange(4) * PI / 2 + .8], .014)]
    o += [cyl(.36, .025, 0, -.06, 2.3, w, 24, ax="Y"), cyl(.33, .008, 0, -.066, 2.3, b, 24, ax="Y"), ring(.355, .012, w, 0, 24, ax="Y").move(0, -.055, 2.3), cyl(.362, .006, 0, -.033, 2.3, ST, 24, ax="Y")]
    o += mv([poly([(-.2, -.1), (.2, -.1), (.215, .02), (.19, .12), (-.21, .12), (-.21, -.02)], .006, w), bx(0, 0, .13, .37, .006, .02, w), *[poly([(x, .0), (x + .075, .0), (x + .07, .085), (x + .005, .085)], .008, b) for x in (-.19, -.105, -.02, .065)], *[poly(oval(x, -.1, .042, .042, 12), .008, b) for x in (-.12, .12)], *[poly(oval(x, -.1, .03, .03, 12), .011, w) for x in (-.12, .12)]], 0, -.068, 2.3)
    return o + bolts([], .01) + [cyl(.012, .01, 0, -.076, 2.3 + q, ST, 6, ax="Y") for q in (-.26, .26)] + [bx(0, -.03, 2.3 + q, .1, .05, .03, ST) for q in (-.2, .2)]


def busshelter():
    t, r, c = PM + "3f9d94", "Steel#8a6a52", "Concrete"
    o = [bx(x, y, 0, .24, .24, .75, c, .02) for x in (-1.75, 1.75) for y in (-.5, .5)] + [bx(x, y, .75, .11, .11, 1.75, t) for x in (-1.75, 1.75) for y in (-.5, .5)]
    o += [bx(0, y, 2.42, 3.7, .09, .1, t) for y in (-.5, .5)] + [bx(x, 0, 2.42, .09, 1.1, .08, t) for x in (-1.75, 1.75)]
    for x in (-1.75, 1.75):
        o += [rod([(x, *q[1:]) for q in arc((x, 0, 2.32), .98, 18, 162, 6, "yz", .62)], .035, t), rod([(x, -.5, 2.0), (x, -.88, 2.5)], .03, t), rod([(x, .5, 2.0), (x, .88, 2.5)], .03, t), rod([(x * .97, -.5, 2.0), (x * .8, -.5, 2.42)], .025, t)]
    k = n(24, 180)
    def roof(u, v):
        a, q = PI * (.1 + .8 * v), .02 * sin(u * 24 * PI) if hd() else .012 * (1 if round(u * k) % 2 else -1)
        return 4.3 * (u - .5), -(1.02 + q) * cos(a), 2.36 + (.66 + q) * sin(a)
    f = g0.sheet(roof, k, n(6, 16), .006, "Corrugated#63c4bb")
    f.smooth = 80
    o += [f, bx(0, .52, 1.05, 3.3, .05, 1.15, t)] + [bx(x, .48, 1.12, 1.0, .03, 1.0, PW + "4aa79d", .004) for x in (-1.08, 0, 1.08)]
    o += [mv(bx(0, 0, 0, w, .006, h, "Fabric#" + q), x, .455, z, ry=a) for x, z, w, h, q, a in ((1.0, 1.35, .32, .45, "efe6cc", 2), (1.32, 1.5, .22, .3, "e4d6b0", -3), (-.1, 1.4, .3, .42, "efe6cc", 0), (.25, 1.55, .2, .28, "d9c49a", 4))]
    o += [bx(0, .12, .42, 3.1, .5, .09, c, .015), *mv(bx(0, 0, 0, 3.1, .08, .38, "Concrete#a9bccb", .015), 0, .34, .5, rx=-8), *[bx(x, .12, 0, .3, .42, .42, c, .01) for x in (-1.3, 0, 1.3)]]
    return o + ([cyl(.012, .012, x, -.055 + .5, z, ST, 6, ax="Y") for x in (-1.5, -.65, -.42, .42, .65, 1.5) for z in (1.16, 2.06)] if hd() else [])


def spokewheel(R, m=RB, k=20, w=.032):
    return [ring(R - w / 2, w / 2, m, 0, 22, 6, "X"), ring(R - w * 1.3, w * .32, "Steel#cfd3d4", 0, 22, 4, "X"), cyl(.022, .09, -.045, 0, 0, ST, 8, ax="X")] + \
        [rod([(.03 * (1 if i % 2 else -1), .015 * cos(a), .015 * sin(a)), (0, (R - w * 1.2) * cos(a + .25 * (1 if i % 4 < 2 else -1)), (R - w * 1.2) * sin(a + .25 * (1 if i % 4 < 2 else -1)))], .0013, "Steel#dfe2e2", n(3, 4)) for i in range(n(k // 2, k + 12)) for a in (2 * PI * i / n(k // 2, k + 12),)]


def bicycle():
    m, b, ch = PM + "a9c9a4", PL + "24211f", "Steel#d5d8d8"
    R, f, r = .33, (-.52, .33), (.50, .33)
    P = lambda *q: [(0, a, z) for a, z in q]  # noqa: E731
    hd_, bb, st = (-.36, .80), (.06, .29), (.2, .74)
    o = mv(spokewheel(R), 0, f[0], f[1]) + mv(spokewheel(R), 0, r[0], r[1])
    o += [rod(P(hd_, (-.25, .52), (-.08, .36), bb), .019, m), rod(P((-.345, .73), (-.2, .46), (.02, .37), (.09, .37)), .015, m), rod(P(bb, st), .017, m), rod(P((-.385, .88), (-.355, .7)), .024, m, 8)]
    for s in (-1, 1):
        o += [rod([(s * .05, r[0], r[1]), (s * .03, .16, .3)], .009, m), rod([(s * .05, r[0], r[1]), (s * .02, .19, .7)], .008, m), rod([(s * .035, -.36, .7), (s * .05, -.43, .55), (s * .052, f[0], f[1])], .011, m)]
        o += [rod([(s * .06, r[0], r[1]), (s * .07, .56, .72)], .005, ch), rod([(s * .07, .2, .72), (s * .07, .72, .73)], .006, ch), rod([(s * .02, -.4, 1.0), (s * .14, -.45, 1.04), (s * .26, -.38, 1.05), (s * .28, -.22, 1.03)], .011, ch), rod([(s * .28, -.27, 1.035), (s * .285, -.16, 1.025)], .017, b, 7)]
        o += [mv([bx(s * .1, 0, -.01, .09, .06, .02, b)], 0, .06 + s * .16, .29 - s * .06), rod([(s * .045, .06, .29), (s * .05, .06 + s * .16, .29 - s * .06)], .009, ch)]
    o += [rod(P((-.385, .88), (-.4, 1.0)), .013, ch), rod(P(st, (.215, .84)), .012, ch), cyl(.1, .006, .03, .06, .29, ch, 18, ax="X"), bx(.05, .29, .285, .012, .5, .06, m, .004), cyl(.035, .02, .02, r[0], r[1], ST, 10, ax="X")]
    o += [G.loft([[(x, y, z) for x, _, z in g0.superellipse(0, zc, w, h, 2.5, n(8, 16))] for y, w, h, zc in ((.03, .03, .03, .87), (.1, .07, .05, .875), (.2, .15, .07, .875), (.28, .2, .08, .88), (.33, .14, .05, .885))], "Leather#2a2623")]
    for c, a0, a1 in ((f, -10, 150), (r, 0, 165)):                 # mudguards
        o.append(rod([(0, *q[1:]) for q in arc((0, *c), R + .02, a0, a1, 8, "yz")], .02, m, sec=[(-.028, -.003), (.028, -.003), (.022, .006), (-.022, .006)]))
    o += [rod([(x, .22 + .5 * i / 4, .733), (-x, .22 + .5 * i / 4, .733)], .004, ch) for i in range(5) for x in (.07,)] + [rod([(-.03, .4, .3), (-.13, .46, .01)], .009, ch), rod([(.0, .45, .3), (-.03, .4, .3)], .009, ch)]
    # wire basket on the handlebar
    bk = lambda x, y, z: (x * (.15 + .05 * z / .24), -.56 + y * (.1 + .03 * z / .24), .8 + z)  # noqa: E731
    P4 = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    k = n(5, 11)
    o += [rod([bk(*p, z) for p in P4], .003 if z not in (0, .24) else .006, ch, n(3, 5), True) for z in np.linspace(0, .24, n(5, 9))]
    o += [rod([bk(a[0] + (b[0] - a[0]) * i / k, a[1] + (b[1] - a[1]) * i / k, z) for z in (0, .24)], .002, ch, n(3, 4)) for a, b in zip(P4, P4[1:] + P4[:1]) for i in range(k)] + [rod([bk(-1 + 2 * i / k, y, 0) for y in (-1, 1)], .002, ch, n(3, 4)) for i in range(k + 1)]
    return o + [cyl(.03, .03, 0, -.62, .74, "Glass#fff4d8", 10, ax="Y")]


def scooter():
    m, b, ch = PM + "b3201f", "Leather#24211f", "Steel#d5d8d8"
    f, r, R = -.64, .60, .215
    o = [g for y in (f, r) for g in mv(hk.tyre(R, .1, .125, n(0, 26), segs=n(16, 48)) + [lat([(0, -.03), (.05, -.035), (.06, -.02), (.12, -.035), (.13, 0), (.12, .035), (.06, .02), (.05, .035), (0, .03)], "Steel#c9ccca", 16).rot("Y", 90)], 0, y, R)]
    L = lambda S, q=3: G.loft([[(x, y, z) for x, _, z in g0.superellipse(0, zc, w, h, q, n(12, 32))] for y, w, h, zc in S], m)  # noqa: E731
    o += [L(((.14, .2, .24, .52), (.2, .34, .36, .51), (.45, .44, .42, .47), (.7, .4, .36, .46), (.88, .24, .22, .48), (.94, .1, .1, .5)), 2.6)]                      # rear body
    o += [L(((-.92, .06, .06, .34), (-.88, .16, .16, .37), (-.7, .21, .22, .42), (-.52, .18, .2, .42), (-.42, .08, .1, .4)), 2.4)]                                    # front mudguard
    o += [G.sheet(lambda u, v: ((u - .5) * (.46 - .12 * v) * (1 - .25 * (1 - v) ** 3), -.34 - .13 * v + .16 * abs(2 * u - 1) ** 2.2, .24 + .66 * v), n(8, 12), n(6, 10), .012, m)]                      # leg shield
    o += [bx(0, -.09, .22, .36, .5, .04, m, .01), *[bx(-.12 + .06 * i, -.08, .262, .025, .42, .008, RB) for i in range(5)], bx(0, -.475, .42, .1, .05, .34, m, .015), cyl(.055, .02, 0, -.51, .72, DARK, 10, ax="Y")]
    o += [rod([(0, -.42, .84), (0, -.38, .98)], .035, m), *mv([L(((-.12, .1, .1, 0), (-.08, .19, .17, 0), (.02, .2, .16, 0), (.1, .09, .08, 0)), 2.4)], 0, -.41, 1.0)]
    o += [cyl(.075, .03, 0, -.55, 1.0, ch, 14, ax="Y"), G.sphere(.068, 10, 6, "Window*").scale(1, .35, 1).move(0, -.55, 1.0)]
    for s in (-1, 1):
        o += [rod([(s * .08, -.39, 1.0), (s * .2, -.37, 1.01)], .017, m), rod([(s * .2, -.37, 1.01), (s * .32, -.35, 1.015)], .02, RB, 7), rod([(s * .17, -.43, 1.0), (s * .3, -.44, 1.0)], .005, ch), rod([(s * .14, -.38, 1.02), (s * .2, -.36, 1.17), (s * .24, -.37, 1.25)], .006, ch), cyl(.065, .018, s * .25, -.375, 1.29, ch, 12, ax="Y"), cyl(.058, .004, s * .25, -.357, 1.29, "Window", 12, ax="Y")]
        o += [G.sphere(.02, 8, 5, PL + "e8871b").move(s * .33, -.35, 1.015), rod([(s * .075, f, R), (s * .075, f + .1, .4)], .018, ch)]
        o += [G.sphere(1, 12, 8, m).scale(.07, .27, .16).move(s * .2, .56, .47)] + ([rod([(s * .268, .56 + .24 * cos(a), .47 + .13 * sin(a)) for a in np.linspace(0, 2 * PI, 28)[:-1]], .004, ch, 5, True)] if hd() else [])
    o += [G.loft([[(x, y, z) for x, _, z in g0.superellipse(0, zc, w, h, 3.4, n(10, 24))] for y, w, h, zc in ((.1, .14, .06, .75), (.16, .25, .11, .76), (.42, .27, .12, .765), (.46, .27, .1, .78), (.5, .27, .14, .79), (.78, .24, .13, .8), (.84, .14, .06, .8))], b)]
    o += [rod([(.12, .1, .7), (.13, .5, .72), (.0, .84, .74), (-.13, .5, .72), (-.12, .1, .7)], .008, ch), bx(0, .945, .45, .09, .02, .06, PL + "d9341c*", .006), bx(0, .93, .3, .2, .012, .14, PM + "ece7d8"), rod([(.02, .3, .26), (.12, .33, .01)], .011, DARK), rod([(-.02, .3, .26), (-.12, .33, .01)], .011, DARK), bx(.0, .4, .2, .2, .3, .14, "Steel#77797a", .02), rod([(.13, .3, .2), (.15, .6, .17), (.15, .86, .2)], .03, "Steel#8a8580", 7)]
    return o + (text("25", .06, PM + "2a2827", 0, .37, 0) and mv(text("425", .07, PM + "2a2827"), 0, .938, .37, 180) if hd() else [])


def cone():
    o, w = PL + "e8541b", PL + "f2efe6"
    s = lambda z, a: [(x, y, z) for x, _, y in g0.superellipse(0, 0, a, a, 6, n(16, 40))]  # noqa: E731
    r = lambda z: .155 - .125 * (z - .05) / .65  # noqa: E731
    q = [g0.loft([s(0, .4), s(.03, .4), s(.05, .33)], o), lat([(0, .045), (r(.05) + .012, .045), (r(.07), .075), (r(.7), .7), (r(.7) - .008, .706), (r(.7) - .012, .69), (0, .6)], o, 16)]
    return q + [lat([(r(a) + .001, a), (r(a) + .004, a), (r(b) + .004, b), (r(b) + .001, b)], w, 16, True) for a, b in ((.29, .4), (.5, .59))]


def crowdbarrier():
    r, w = PM + "c4231f", PM + "f0eee8"
    def striped(p, rr, k):
        P = np.array(p, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        at = lambda t: tuple(float(np.interp(t, s, P[:, i])) for i in range(3))  # noqa: E731
        out = []
        for i in range(k):
            a, b = s[-1] * i / k, s[-1] * (i + 1) / k
            out.append(rod([at(a), *[tuple(P[j]) for j in range(len(P)) if a + 1e-4 < s[j] < b - 1e-4], at(b)], rr, w if i % 2 else r, n(6, 10)))
        return out
    fr = [(-1.0, 0, .2), (-1.0, 0, .85), *arc((-.85, 0, .87), .15, 180, 90, 3), (.85, 0, 1.02), *arc((.85, 0, .87), .15, 90, 0, 3), (1.0, 0, .2)]
    o = striped(fr, .021, 15) + striped([(-1, 0, .3), (1, 0, .3)], .018, 9)
    for i in range(7):
        x = -.75 + .25 * i
        o += striped([(x, 0, .3), (x, 0, 1.01)], .011, 4)
    for x in (-1, 1):
        o += [bx(x, 0, .14, .06, .56, .04, r), *[rod([(x, y * .24, .18), (x, 0, .42)], .015, r) for y in (-1, 1)], *[g for y in (-.24, .24) for g in caster(.05, x, y, .14)]]
    return o


def bollard():
    c, y, R = "Concrete#cfc9bd", PM + "e9b51f", .16
    p = [(0, 0), (R, 0), (R, .62), *[(R * cos(a), .62 + R * sin(a)) for a in np.linspace(.2, PI / 2 - .05, n(5, 12))], (0, .62 + R)]
    g = lat(p, c, 20)
    return [ultra.erode(g, .035, .003, .3) if hd() else g] + [lat([(R + .001, a), (R + .004, a), (R + .004, a + .09), (R + .001, a + .09)], y, 20, True) for a in (.36, .54)]


def trafficlight():
    d, o = PM + "2b3033", [bx(0, 0, 0, .42, .42, .03, PM + "2b3033")]
    o += [cyl(.1, .9, z=.03, m=d, s=12), cyl(.085, 4.95, z=.9, m=d, s=12), cyl(.1, .1, z=5.8, m=d, s=12), ring(.1, .014, d, .95), *bolts([(a * .16, b * .16, .03) for a in (-1, 1) for b in (-1, 1)], .028)]
    o += [bx(0, -.2, 4.5, .4, .2, 1.24, PM + "1c1f22", .03), *[bx(0, -.1, z, .16, .16, .08, d) for z in (4.7, 5.45)]]
    for i, c in enumerate(("1fae4b", "e8a21a", "d9261c")):
        z = 4.72 + .4 * i
        o += [G.sphere(.145, 14, 6, f"PaintedMetal#{c}*").scale(1, .35, 1).move(0, -.3, z), ring(.155, .014, d, 0, 18, 4, "Y").move(0, -.3, z)]
        o.append(g0.sheet(lambda u, v, z=z: (.165 * cos(PI * (1.12 * u - .06)), -.3 - (.2 - .1 * abs(2 * u - 1) ** 2) * v, z + .165 * sin(PI * (1.12 * u - .06))), n(9, 28), 1, .006, d))
    return o


def powerpole():
    c, br, o = "Concrete", PL + "6b3524", []
    o.append(g0.loft([[(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)] for z, a, b in ((0, .19, .14), (9.95, .11, .095), (10, .09, .08))], c))
    o += [bx(0, -.14, 9.18, 2.6, .1, .13, "Steel#8d9296"), bx(0, .14, 9.18, 2.6, .1, .13, "Steel#8d9296"), bx(0, -.14, 8.1, 1.7, .1, .12, "Steel#8d9296")]
    o += [rod([(s * .85, -.14, 9.2), (0, -.13, 8.55)], .025, "Steel#8d9296") for s in (-1, 1)] + [rod([(s * .5, -.14, 8.12), (0, -.13, 7.7)], .02, "Steel#8d9296") for s in (-1, 1)]
    ins = [(0, 0), (.045, 0), (.045, .04), (.085, .055), (.05, .085), (.08, .105), (.05, .135), (.07, .155), (.045, .185), (.05, .24), (0, .25)]
    o += [lat(ins, br, 10).move(x, 0, 9.33) for x in (-1.2, -.6, .6, 1.2)] + [cyl(.012, .2, x, 0, 9.16) for x in (-1.2, -.6, .6, 1.2)] + [lat(ins, br, 9).scale(.7, .7, .7).move(x, -.14, 8.22) for x in (-.7, .7)]
    o += [ring(.3 + .012 * i, .013, RB, 0, 16, 4, "Y").move(-.12 + .01 * i, -.19 - .02 * (i % 3), 6.6) for i in range(n(2, 7))] + [lat([(.18, z), (.2, z), (.2, z + .06), (.18, z + .06)], ST, 8, True) for z in (6.86, 5.4)]
    o += [rod([(x, 0, 9.55), (x * .7, -.12, 9.0), (.12, -.16, 8.3), (.1, -.17, 7.2 - .2 * i), (-.05, -.19, 6.95)], .012, RB, n(3, 6)) for i, x in enumerate((-.6, .6, 1.2))]
    return o + ([cyl(.02, .3, 0, -.15, z, ST, 6, ax="Y") for z in np.arange(1.2, 5, .6)] if hd() else [])


def cabinet():
    m, o = PM + "a9b2b6", [bx(0, 0, 0, 1.08, .5, .16, "Concrete", .015), bx(0, .01, .16, 1.0, .4, 1.05, PM + "a9b2b6", .008), bx(0, 0, 1.21, 1.08, .48, .04, PM + "b7bfc2", .008)]
    o += [poly([(-.24, 0), (.24, 0), (.03, .07), (-.03, .07)], 1.08, PM + "b7bfc2").rot("Z", 90).move(0, 0, 1.25)]
    for s in (-1, 1):
        o.append(bx(s * .247, -.2, .2, .48, .02, .98, m, .004))
        for i in range(4):
            o += mv(bx(0, 0, 0, .28, .022, .012, m), s * .25, -.214, .93 + .05 * i, rx=-30)
        o += [cyl(.012, .09, s * .487, -.212, z, ST, 8) for z in (.28, .98)]
    o += [bx(.03, -.217, .6, .03, .012, .13, ST), rod([(.03, -.225, .7), (.03, -.255, .69), (.03, -.255, .62)], .008, ST), poly([(-.045, 0), (.045, 0), (0, .08)], .004, PM + "e9b51f", 0, -.213).move(-.25, 0, .72)]
    return o + ([g for s in (-1, 1) for x in (.08, .42) for g in mv(hk.bolt(.007, .004), s * x, -.211, .23, rx=90)] if hd() else [])


def hydrant():
    m, o = PM + "b8231f", []
    o += [lat([(0, 0), (.17, 0), (.17, .035), (.115, .04), (.1, .07), (.1, .44), (.13, .45), (.13, .48), (.105, .49), (.11, .56), (.14, .57), (.14, .6), (.12, .61), (.112, .67), (.08, .73), (.03, .765), (.03, .78), (0, .78)], m, 18)]
    o += [cyl(.028, .035, z=.78, m=m, s=5), *bolts([(.145 * cos(a), .145 * sin(a), .035) for a in np.arange(8) * PI / 4], .012, m=m), *bolts([(.127 * cos(a), .127 * sin(a), .6) for a in np.arange(8) * PI / 4], .008, m=m)]
    for s in (-1, 1):
        o += mv([cyl(.06, .1, m=m, s=14), cyl(.075, .05, z=.09, m=m, s=8), cyl(.055, .03, z=.14, m=m, s=12), cyl(.022, .03, z=.17, m=m, s=5)], s * .08, 0, .38, ry=90 * s)
        P = [(s * (.22 - .02 * i), -.05 - .03 * sin(PI * i / 6), .33 - .14 * sin(PI * i / 6) ** .7 + .02 * i / 6) for i in range(7)]
        if hd():
            for i in range(16):
                t = i / 15 * 5.99
                a, b, f = P[int(t)], P[min(6, int(t) + 1)], t % 1
                o += [g.move(*[a[k] + (b[k] - a[k]) * f for k in range(3)]) for g in flat(ring(.011, .003, ST, 0, 6, 4, "XY"[i % 2]))]
        else:
            o.append(rod(P, .006, ST, 4))
    return o + mv([cyl(.07, .08, m=m, s=14), cyl(.085, .05, z=.07, m=m, s=8), cyl(.025, .03, z=.12, m=m, s=5)], 0, -.08, .34, rx=90)


def manhole():
    m, p = "Steel#5d4f47", "Steel#8a7263"
    o = [cyl(.36, .03, m=m, s=32), *mv(ring(.345, .012, m, 0, 32), z=.03), *mv(ring(.29, .006, p, 0, 32), z=.03)]
    q = lotus(.12, p, m, 3, .004) + mv(lotus(.09, p, m, 2, .004), 0, 0, -.2) + [bx(0, 0, -.12, .012, .008, .12, p)]
    for s in (-1, 1):
        for a, r, x, z in ((25, .09, .1, -.02), (70, .1, .08, -.12), (110, .08, .1, -.1)):
            q += [petal(r, .04, p, .006).rot("Y", s * a).move(s * x, 0, z)]
        q += [rod([(s * (.13 + .055 * (1 - i / 12) * cos(i * .75)), 0, .06 + .055 * (1 - i / 12) * sin(i * .75)) for i in range(n(8, 12))], .007, p, 4), rod([(s * (.17 + .045 * (1 - i / 12) * cos(i * .75 + 2)), 0, -.05 + .045 * (1 - i / 12) * sin(i * .75 + 2)) for i in range(n(8, 12))], .006, p, 4), rod([(s * .02, 0, -.2), (s * .12, 0, -.17), (s * .2, 0, -.1), (s * .21, 0, .02)], .006, p, 4)]
    o += mv(q, 0, 0, .031, rx=-90) + [bx(a, b, .029, w, d, .003, PL + "141414") for a, b, w, d in ((0, .31, .07, .02), (0, -.31, .07, .02), (.31, 0, .02, .07), (-.31, 0, .02, .07))]
    return o


def bougainvillea():
    pot = [(0, 0), (.17, 0), (.24, .14), (.27, .3), (.25, .36), (.29, .37), (.29, .42), (.25, .42), (.23, .36), (0, .35)]
    o = [lat(pot, "Clay#b5623a", 16), cyl(.23, .02, z=.35, m="Soil", s=14)]
    L, F, C, W, k = Leaves(), Leaves(), Leaves(), [], n(12, 22)
    for i in range(k):
        a, e = i * 2.4, rnd(.35, 1.1)
        p = [np.array((0, 0, .36)), None, None]
        d = np.array((cos(a) * cos(e), sin(a) * cos(e), sin(e)))
        l = rnd(.45, .68)  # noqa: E741
        P = [np.array((.03 * cos(a), .03 * sin(a), .36)) + d * l * t - np.array((0, 0, .12 * t * t * cos(e))) for t in (0, .35, .7, 1)]
        W.append(rod([tuple(q) for q in P], .008, "Bark", 4, taper=lambda t: 1 - .7 * t))
        for t in np.linspace(.35, 1, n(4, 10)):
            q = P[0] + (P[3] - P[0]) * t
            for _ in range(n(2, 4)):
                L.add(q + rnd(-.03, .03, 3), rnd(0, 360), rnd(-20, 50), rnd(.05, .08), .045, .5, n(2, 4))
            if t > .5:
                for _ in range(n(1, 3)):
                    c = q + rnd(-.06, .06, 3)
                    y = rnd(0, 360)
                    for j in range(3):
                        F.add(c, y + 120 * j, rnd(25, 55), n(.055, .045), n(.05, .04), -.5, n(2, 4), .3)
                    if hd():
                        for j in range(2):
                            C.add(c, y + 60 + 180 * j, 70, .02, .006, 0, 2)
    return o + W + [L.done("Blade#5f9a3f"), F.done("Blade#ff3f9a")] + ([C.done("Blade#fff6d0")] if hd() else [])


def fence():
    s, g, au, o = "Plaster#e3d8c2", PM + "1f6b45", "Gold", [bx(0, 0, 0, 2.2, .24, .1, "Concrete")]
    for x in (-1.1, 1.1):
        o += [bx(x, 0, 0, .34, .34, .22, s, .012), bx(x, 0, .22, .27, .27, .75, s, .012), bx(x, 0, .97, .36, .36, .06, s, .012), bx(x, 0, 1.03, .3, .3, .05, s, .01), lat([(0, 1.08), (.09, 1.08), (.05, 1.11), (.09, 1.14), (.1, 1.2), (.06, 1.26), (.03, 1.28), (.035, 1.31), (.012, 1.36), (0, 1.42)], au, 14).move(x)]
        if hd():
            o += [bx(x, y, .3, .19, .012, .58, s, .004) for y in (-.137, .137)]
    o += [bx(0, 0, z, 1.96, .05, .05, g) for z in (.16, .27, .92, .82)]
    k = 8
    for i in range(k + 1):
        x = -.92 + 1.84 * i / k
        o += [rod([(x, 0, .3), (x, 0, .7)], .012, g, 6), G.sphere(.024, 8, 5, au).move(x, 0, .5), G.sphere(.02, 8, 5, au).move(x, 0, .22), G.sphere(.018, 8, 5, au).move(x, 0, .34)]
        if i < k:
            o.append(rod(arc((x + .92 / k, 0, .7), .92 / k, 0, 180, 5), .011, g, 5))
            o.append(rod(arc((x + .92 / k, 0, .87), .03, 0, 360, 5)[:-1], .006, au, 4, True))
    return o


def spirithouse():
    w, au, red = "Plaster#f3ecdc", "Gold", "RoofTile#a83c22"
    o = [bx(0, 0, 0, .74, .74, .1, w, .01), bx(0, 0, .1, .6, .6, .1, w, .01), bx(0, 0, .2, .5, .5, .05, w, .01)]
    o += [g0.loft([[(-a, -a, z), (a, -a, z), (a, a, z), (-a, a, z)] for z, a in ((.25, .2), (.9, .145), (.94, .16))], w), bx(0, 0, .94, .4, .4, .05, w, .01), bx(0, 0, .99, .56, .56, .05, w, .012), bx(0, 0, 1.04, .8, .8, .06, w, .012), bx(0, 0, 1.095, .7, .7, .02, au)]
    for r in (0, 90, 180, 270):
        o += mv([petal(.16, .1, au, .008).move(0, 0, 0), *[petal(.1, .05, au, .008).rot("Y", s * 60) for s in (-1, 1)], *[petal(.09, .05, au, .008).rot("Y", s * 130) for s in (-1, 1)]], *((lambda a: (.178 * sin(a), -.178 * cos(a)))(math.radians(r))), .55, r)
    z = 1.115
    o += [bx(0, .0, z, .46, .38, .04, w), bx(0, .12, z + .04, .4, .02, .34, "PaintedWood#a83c22"), *[bx(s * .19, .03, z + .04, .02, .2, .34, "PaintedWood#c9a24a") for s in (-1, 1)], *[cyl(.014, .36, x, -.15, z + .04, au, 7) for x in (-.19, -.07, .07, .19)], bx(0, -.0, z + .39, .5, .42, .03, au)]
    def roof(W, D, h, z, y=0):
        fn = lambda u, v: (W * (u - .5), -D / 2 * (1 - v), -h * (1 - v) - .02 * sin(PI * v) + (.004 * abs(sin(v * 9 * PI)) if hd() else 0))  # noqa: E731
        q = [g for a in (0, 180) for g in mv(G.sheet(fn, n(2, 10), n(4, 14), .014, red), r=a)] + [bx(0, 0, -.012, W + .02, .02, .03, au)]
        for s in (-1, 1):
            q += [rod([(s * W / 2, -D / 2 * 1.08, -h * .98), (s * W / 2, -D / 2, -h), (s * W / 2, -D / 4, -h / 2 - .03), (s * W / 2, 0, 0), (s * W / 2, D / 4, -h / 2 - .03), (s * W / 2, D / 2, -h), (s * W / 2, D / 2 * 1.08, -h * .98)], .011, au, 5), poly([(-D / 2 * .86, -h * .93), (D / 2 * .86, -h * .93), (0, -.05)], .01, au).rot("Z", 90).move(s * (W / 2 - .03))]
            q += [rod([(s * W / 2, 0, 0), (s * (W / 2 + .02), 0, .05), (s * (W / 2 + .005), 0, .1)], .009, au, 5, taper=lambda t: 1 - .8 * t)]
            if hd():
                q += [petal(.045, .018, au, .006).rot("Z", 90).rot("X", e * 30).move(s * W / 2, e * D / 2 * t, -h * t + .005) for e in (-1, 1) for t in (.2, .36, .52, .68, .84)]
        return mv(q, 0, y, z)
    o += roof(.74, .62, .24, z + .66) + roof(.5, .5, .24, z + .75) + mv(roof(.52, .36, .2, 0), 0, -.12, z + .64, 90)
    o += [lat([(0, 0), (.05, 0), (.035, .04), (.045, .07), (.02, .13), (.024, .16), (.008, .24), (0, .34)], au, 10).move(0, 0, z + .74)]
    o += [lat([(0, 0), (.03, 0), (.02, .03), (.03, .06), (.008, .12), (0, .15)], au, 8).move(a * .35, b * .35, 1.1) for a in (-1, 1) for b in (-1, 1)]
    k = n(17, 25)
    for i in range(k):                                           # marigold garland
        t = i / (k - 1) * 2 - 1
        p = (t * .2, -.4 - .02 * (1 - t * t), 1.16 - .42 * (1 - abs(t) ** 2.2))
        o.append(G.sphere(.032, n(6, 9), n(4, 7), "Clay#ff9a1f").move(*p))
        if hd():
            o += [petal(.02, .014, "Clay#ffae3a", .003).rot("X", 70).rot("Z", 40 * j).move(p[0], p[1], p[2] + .012) for j in range(9)]
    return o + [G.sphere(.02, 6, 4, "Clay#ff7a1f").move(0, -.42, .69 - .03 * i) for i in range(3)] + [lat([(0, 0), (.025, 0), (.03, .04), (.012, .05), (0, .05)], "Clay#e8e0d0", 8).move(x, -.3, 1.115) for x in (-.14, .14)]


def tuktuk():
    """The three-wheeler of tools/cars.py in the colours of the sheet: blue body, yellow lining, black seats, with its wheels on."""
    import cars
    q = n(1, 2)
    o = flat(cars.tuktuk(q))
    for x, y in ((0, -1.2), (-.6, .97), (.6, .97)):
        w = flat(cars.wheel(q, *cars.WHEELS["w_tuk"]))
        o += mv(w, x, y, .29, 180 if x < 0 else 0)
    new = {"PaintedMetal#b3151b": "PaintedMetal#f0b81c", "Leather#a8161e": "Leather#26262a", cars.PT: "PaintedMetal#2456a8"}
    for g in o:
        g.mat = new.get(g.mat, g.mat)
    return o


# ---------------------------------------------------------------- 021-040 market and kitchen

def bowl(r, h, m="Clay#f2ede0", s=12):
    return lat([(0, 0), (r * .45, 0), (r * .45, h * .12), (r * .8, h * .45), (r, h), (r * .94, h), (r * .74, h * .5), (0, h * .2)], m, s)


def bottle(c, h=.2, r=.03, cap="PaintedMetal#c4161c"):
    return [lat([(0, 0), (r, 0), (r, h * .6), (r * .4, h * .78), (r * .4, h * .95), (0, h * .95)], c, 9), cyl(r * .48, h * .08, z=h * .93, m=cap, s=8)]


def noodlecart(cloth="Fabric#2f6fb5", body="PaintedMetal#2f69a8", snack=False):
    s, o = "Steel#b9bdbd", []
    o += [bx(0, 0, .52, 1.7, .8, .04, s), bx(0, 0, .98, 1.8, .9, .035, s, .006), bx(0, -.4, .56, 1.68, .02, .42, body), bx(0, .4, .56, 1.68, .02, .42, body), *[bx(q * .84, 0, .56, .02, .8, .42, body) for q in (-1, 1)]]
    o += [bx(x, -.415, .56, .035, .02, .42, s) for x in (-.83, -.28, .28, .83)] + [bx(0, -.415, z, 1.7, .02, .03, s) for z in (.56, .95)]
    o += [rod([(x, y, .56), (x, y, 2.05)], .018, s, 6) for x in (-.82, .82) for y in (-.4, .4)] + [rod([(-.85, y, .9), (-1.08, y, .92)], .015, s, 6) for y in (-.36, .36)] + [rod([(-1.08, -.38, .92), (-1.08, .38, .92)], .018, s, 6)]
    # scalloped canopy
    k = n(16, 72)
    f = g0.sheet(lambda u, v: (2.1 * (u - .5), 1.24 * (v - .5), 2.05 + .24 * (1 - (2 * v - 1) ** 2) ** .8 + (.012 * cos(u * 12 * PI) if hd() else 0)), n(6, 40), n(6, 14), .012, cloth)
    f.smooth = 80
    o.append(f)
    for y, x0, x1, ax in ((-.62, -1.05, 1.05, 0), (.62, -1.05, 1.05, 0), (-1.05, -.62, .62, 1), (1.05, -.62, .62, 1)):
        q = g0.sheet(lambda u, v, y=y, x0=x0, x1=x1: (x0 + (x1 - x0) * u, y, 2.055 - (1 - v) * (.07 + .05 * abs(sin(u * PI * round((x1 - x0) / .21))))), k if not ax else k // 2, 1, .008, cloth)
        q.smooth = 80
        o.append(q.rot("Z", -90) if ax else q)
    # wheels: two spoked ones and a castor
    for x in (-.93, .93):
        o += mv(spokewheel(.34, k=16, w=.045), 0, 0, 0)[0:0] + mv(spokewheel(.34, k=16, w=.045), x, .12, .34)
    o += [rod([(-.93, .12, .34), (.93, .12, .34)], .02, IRON, 6), *mv(wheel(.12, .05, hub=ST), 0, -.3, .12), rod([(.035, -.3, .12), (.035, -.32, .5)], .012, IRON), rod([(-.035, -.3, .12), (-.035, -.32, .5)], .012, IRON)]
    z = 1.015
    # glass case with noodles and vegetables
    o += [bx(-.12, 0, z, .8, .5, .02, s), *[bx(-.12 + a * .4, b * .25, z, .02, .02, .62, s) for a in (-1, 1) for b in (-1, 1)], bx(-.12, 0, z + .62, .84, .54, .02, s), bx(-.12, 0, z + .32, .78, .46, .008, "Glass#dff0f2")]
    o += [bx(-.12, -.25, z + .02, .78, .006, .28, "Glass#e8f4f4"), bx(-.12, -.25, z + .34, .78, .006, .28, "Glass#e8f4f4"), *[bx(-.12 + a * .4, 0, z + .02, .006, .48, .6, "Glass#e8f4f4") for a in (-1, 1)]]
    if snack:                                                     # sweets and roti instead of noodles
        o += [cyl(.09, .012, -.36 + .2 * i, .02 + .1 * (j % 2), z + .02 + .014 * j, "Clay#e9c07a", 12) for i in range(3) for j in range(n(4, 9))] + [G.sphere(.045, 8, 5, c, .8).move(-.4 + .115 * i, -.1 + .13 * j, z + .37) for i in range(6) for j, c in enumerate(("Clay#ffb52e", "Plastic#e77fb0", "Plastic#7aa83a"))]
        o += [cyl(.24, .04, .56, 0, z, IRON, 18), cyl(.17, .012, .56, 0, z + .04, "Clay#f0cf8a", 14)] + mv(bottle("Plastic#f2e2b0", .2, .035), -.66, -.2, z) + mv(bottle("Plastic#6a3a22", .2, .035), -.66, -.05, z) + mv([bowl(.1, .1)], -.68, .18, z)
    else:
        for i in range(n(9, 26)):
            x = -.42 + .3 * i / n(9, 26)
            o.append(rod([(x, .05, z + .58), (x + rnd(-.01, .01), .04, z + .45), (x + rnd(-.02, .02), .05, z + .36)], .006, "Clay#f3e3a8", n(3, 5)))
        o += [G.sphere(rnd(.05, .075), 8, 5, c, .6).move(-.4 + .1 * i, rnd(-.12, .12), z + .07) for i, c in enumerate(("Leaf#7fae5a", "Clay#f3e3a8", "Leaf#7fae5a", "Clay#f3e3a8", "Clay#e8a25a", "Leaf#8fbf5a"))]
        o += [rod([(-.42 + rnd(0, .6), rnd(-.18, .18), z + .05), (-.42 + rnd(0, .6), rnd(-.18, .18), z + .12), (-.42 + rnd(0, .6), rnd(-.18, .18), z + .06)], .004, "Clay#f6eabc", 4) for _ in range(n(0, 70))]
        o += mv(stockpot(), -.66, .05, z, s=.62)
        o += [bowl(.075, .055).move(.42, -.12, z + .012 * i) for i in range(n(5, 9))] + [bowl(.075, .055).move(.6, -.14, z + .055 * i) for i in range(3)] + mv(flower(.02, "Plastic#c9302c", t=.001), .6, -.217, z + .14)
        o += mv(bottle("Glass#a8331c", .2), .74, .12, z) + mv(bottle("Glass#c98a2a", .22), .66, .14, z) + mv(bottle("Glass#5a2f1a", .19), .74, .24, z) + [cyl(.045, .11, .5, .2, z, "Clay#d9b98a", 10)]
        o += [rod([(.5 + rnd(-.02, .02), .2 + rnd(-.02, .02), z + .02), (.5 + rnd(-.05, .05), .2 + rnd(-.05, .05), z + .25)], .003, "Wood#d9a46a", 4) for _ in range(n(4, 14))]
    f = g0.sheet(lambda u, v: (.62 + .2 * u, -.47 - .012 * sin(u * 9), .66 + .3 * v), n(3, 12), 2, .006, "Fabric#c94a4a")
    return o + [f] + ([bx(.62 + .04 * i, -.478, .67, .012, .004, .28, "Fabric#f4eeee") for i in range(1, 5)] if hd() else [])


def stripes(fn, k, ms, nu, nv, t):
    """Sheet cut into k gores of changing colour."""
    out = []
    for i in range(k):
        g = g0.sheet(lambda u, v, i=i: fn((i + u) / k, v), nu, nv, t, ms[i % len(ms)])
        g.smooth = 60
        out.append(g)
    return out


def umbrella():
    fn = lambda u, v: ((.04 + 1.16 * (1 - v)) * (1 - .02 * sin(8 * PI * (u * 2 % 1)) * (1 - v)) * cos(2 * PI * u), (.04 + 1.16 * (1 - v)) * sin(2 * PI * u), 2.32 - .52 * (1 - v) ** 1.25)  # noqa: E731
    val = lambda u, v: (1.2 * cos(2 * PI * u), 1.2 * sin(2 * PI * u), 1.8 - (1 - v) * (.08 + .06 * abs(sin(u * 16 * PI)) ** .6))  # noqa: E731
    ms = ("Fabric#c4292a", "Fabric#f0e4c8")
    o = stripes(fn, 16, ms, n(1, 5), n(3, 10), .008) + stripes(val, 16, ms, n(3, 12), 1, .006)
    o += [cyl(.025, 1.0, z=.2, m="Steel#8a7a70", s=9), cyl(.02, 1.15, z=1.15, m="Steel#8a7a70", s=9), lat([(0, 2.31), (.045, 2.31), (.03, 2.36), (0, 2.4)], "Wood#8a5230", 10), lat([(0, 0), (.24, 0), (.24, .03), (.2, .2), (.06, .22), (0, .22)], "Concrete", 16), cyl(.035, .06, z=1.15, m=ST, s=8)]
    return o + [rod([(.02 * cos(a), .02 * sin(a), 1.62), (.6 * cos(a), .6 * sin(a), 2.09)], .006, IRON, 4) for a in np.arange(8) * PI / 4] + ([rod([tuple(np.array(fn(i / 8, v)) - (0, 0, .012)) for v in np.linspace(0, 1, 8)], .005, IRON, 4) for i in range(8)] if hd() else [])


def scale():
    m, o = PM + "7fb087", []
    q = lambda z, w, d: [(x, y, z) for x, _, y in g0.superellipse(0, 0, w, d, 6, n(14, 32))]  # noqa: E731
    o += [g0.loft([q(0, .3, .26), q(.02, .31, .27), q(.03, .27, .23), q(.05, .25, .21), q(.27, .19, .15), q(.29, .2, .16), q(.31, .18, .14)], m)]
    o += mv([cyl(.108, .04, 0, 0, 0, "Steel#c9ccca", 24, ax="Y"), cyl(.1, .004, 0, -.003, 0, PM + "f2ecd8", 24, ax="Y"), ring(.105, .006, "Steel#c9ccca", 0, 24, 4, "Y")], 0, -.135, .155)
    d = [bx(0, -.0035, .082, .0025 if i % 5 else .004, .001, .006 if i % 5 else .011, PL + "1c1c1c").rot("Y", 360 / n(15, 75) * i * 1.0) for i in range(n(15, 75))]
    d += [g for i in range(16) for g in text(str(i), .013, PL + "1c1c1c", .067 * sin(2 * PI * i / 16), .067 * cos(2 * PI * i / 16), -.0045)] + [petal(.075, .008, PL + "b3201f", .0015).move(0, -.006, 0), cyl(.012, .006, 0, -.009, 0, PL + "b3201f", 10, ax="Y")]
    d += mv(lotus(.03, PM + "3b8b5a", PM + "e9b51f", 2, .001), 0, -.0045, -.055)
    o += mv(d, 0, -.135, .155) + [cyl(.012, .05, s * .05, 0, .3, IRON, 6) for s in (-1, 1)] + [bx(0, 0, .335, .14, .1, .014, m), lat([(0, .355), (.07, .356), (.15, .39), (.17, .42), (.174, .42), (.176, .412), (.154, .382), (.07, .347), (0, .346)], "Steel#c9ccca", 20)]
    return o


def cooler():
    r, w = PL + "c4231f", PL + "f0ece2"
    s = lambda z, a, b: [(x, y, z) for x, _, y in g0.superellipse(0, 0, a, b, 9, n(16, 40))]  # noqa: E731
    o = [g0.loft([s(0, .56, .4), s(.02, .59, .43), s(.34, .64, .47), s(.36, .64, .47)], r), g0.loft([s(.34, .67, .5), s(.375, .67, .5)], r), g0.loft([s(.377, .67, .5), s(.42, .66, .49), s(.435, .63, .46)], w), g0.loft([s(.43, .5, .34), s(.443, .49, .33)], w)]
    for x in (-.18, .18):
        o += [bx(x, -.25, .34, .06, .02, .07, w, .005), bx(x, -.262, .345, .035, .01, .035, w, .003)]
    return o + [bx(x, -.224, .05, .012, .012, .27, r) for x in (-.22, -.1, .1, .22)] + [bx(e * .3, 0, .22, .04, .16, .03, r, .008) for e in (-1, 1)]


def mango_fruit(L=.15):
    return lat([(0, -L * .5), (L * .16, -L * .47), (L * .29, -L * .3), (L * .33, -L * .02), (L * .27, L * .25), (L * .13, L * .44), (0, L * .5)], "Clay#ffc02e", n(9, 16))


def mangoes():
    b = "Straw#c9924e"
    o = [lat([(0, 0), (.26, 0), (.3, .02), (.32, .075), (.31, .078), (.29, .03), (.25, .012), (0, .012)], b, 20), ring(.317, .01, "Straw#d9a868", .075, 22), ring(.318, .008, b, .05, 22)]
    o += [rod(arc((0, 0, .062), .022, 0, 360, 4, "xz")[:-1], .003, "Straw#efd9a8", 4, True).rot("Z", 90).move(.317, 0, 0).rot("Z", 360 / n(12, 24) * i) for i in range(n(12, 24))]
    for i in range(7):
        o.append(mv(mango_fruit(), .19 * cos(i * .9), .19 * sin(i * .9), .066, rnd(0, 360), 80 + rnd(-8, 8)))
    o += [mv(mango_fruit(), .08 * cos(i * 2.1 + .4), .085 * sin(i * 2.1 + .4), .125 + .01 * (i % 2), rnd(0, 360), 78) for i in range(4)]
    L = Leaves()
    for a, p in ((150, 25), (40, 15), (-60, -5)):
        L.add((.03 * cos(a), .03, .17), a, p, .17, .045, .5, n(4, 9), .3)
    return o + [L.done("Blade#3f7f35")]


def shoulderpole():
    w, r = "Wood#b07a42", "Straw#c99a5a"
    o = [rod([(-.75, 0, .93), (-.4, 0, .98), (0, 0, 1.0), (.4, 0, .98), (.75, 0, .93)], .018, w, 7)] + ([ring(.02, .003, w, 0, 10, 4, "X").move(x, 0, .985 - .05 * abs(x) ** 2) for x in (-.5, -.2, .1, .35)] if hd() else [])
    for s in (-1, 1):
        p = [(0, 0), (.13, 0), (.155, .06), (.18, .2), (.19, .22)]
        o += mv(basket(p, "Straw#c18a48", 14, 6, .0045), s * .62, 0, .02) + mv([ring(.19, .01, "Straw#b07838", .22, 18), cyl(.125, .01, z=.0, m="Straw#a87038", s=14)], s * .62, 0, .02)
        o += [x for a in (.8, 2.4, 3.9, 5.5) for x in rope([(s * .62 + .19 * cos(a), .19 * sin(a), .24), (s * .62 + .02 * cos(a), .02 * sin(a), .9)], .006, r)]
        o += [ring(.028, .007, r, 0, 10, 4, "X").move(s * .62 + d, 0, .94) for d in (-.014, 0, .014)]
    return o


def pine_fruit(h=.2, r=.055):
    """Pineapple with scales and a crown of leaves; stands on z = 0."""
    f = lambda t: r * (1 - abs(2 * t - 1) ** 2.6 * .45)  # noqa: E731
    o = [lat([(0, 0), *[(f(t), h * t) for t in np.linspace(.02, .98, n(5, 10))], (0, h)], "Clay#d98f2b", n(9, 18))]
    if hd():
        for j in range(8):
            for i in range(9):
                t, a = (j + .5) / 8, 2 * PI * (i + .5 * (j % 2)) / 9
                o.append(g0.cylinder(.019, .009, 4, 0, 1, "Clay#e8a63c", .004).rot("Y", 90).move(f(t) - .002, 0, h * t).rot("Z", math.degrees(a)))
    L = Leaves()
    for i in range(n(9, 26)):
        q = i / n(9, 26)
        L.add((0, 0, h * .97), i * 137.5, 25 + 60 * q, .1 + .06 * q, .02, .7 - 1.0 * q, n(3, 5), .5, tip=.45)
    return o + [L.done("Blade#5f9a55")]


def crate_wall(w, h, m, k):
    """Slotted side of a plastic crate in XZ, centred on x, z 0..h."""
    o = [bx(0, 0, z, w, .012, t, m) for z, t in ((0, .035), (h * .5 - .01, .02), (h - .045, .045))]
    return o + [bx(-w / 2 + w * i / k, 0, 0, .012, .012, h, m) for i in range(k + 1)] + ([bx(0, -.009, z, w, .01, .01, m) for z in (.03, h - .04, h - .008)] if hd() else [])


def pinecrate():
    m = PL + "1f8a5f"
    o = [bx(0, 0, 0, .56, .38, .015, m), *mv(crate_wall(.58, .28, m, n(9, 20)), 0, -.2), *mv(crate_wall(.58, .28, m, n(9, 20)), 0, .2, r=180), *mv(crate_wall(.39, .28, m, n(6, 13)), .29, 0, r=90), *mv(crate_wall(.39, .28, m, n(6, 13)), -.29, 0, r=-90)]
    o += [bx(0, s * .205, .265, .62, .03, .018, m) for s in (-1, 1)] + [bx(s * .3, 0, .265, .03, .43, .018, m) for s in (-1, 1)]
    for i in range(6):
        o += mv(pine_fruit(.2, .068), -.185 + .185 * (i % 3), -.095 + .19 * (i // 3), .16 + .02 * (i % 2), rnd(0, 360), rnd(-8, 8), rnd(-8, 8))
    return o + [bx(0, 0, .12, .54, .36, .02, "Leaf#5f8a45")]


def bananas():
    o = [rod([(0, 0, .12), (.01, 0, .3), (0, .01, .5)], .032, "Blade#8fae4a", 9, taper=lambda t: .8 + .35 * t), cyl(.036, .012, 0, .01, .495, "Wood#c9b58a", 10)]
    k = n(6, 11)
    for j in range(5):
        for i in range(k):
            a, z, L = 2 * PI * (i + .5 * (j % 2)) / k + .1 * j, .4 - .068 * j, .155 - .008 * abs(j - 1)
            P = [(.025 + L * .95 * sin(t * 1.5) * .8, 0, z - .02 - .05 * t * t + .075 * t * (1 - j * .28)) for t in np.linspace(0, 1.35, n(4, 7))]
            g = rod(P, .021, "Plastic#c3b53a" if (i + j) % 3 else "Plastic#a9b03c", n(5, 7), taper=lambda t: .45 + .62 * sin(PI * min(1, t * 1.02)) ** .6)
            o.append(g.rot("Z", math.degrees(a)))
            if hd():
                o.append(g0.cylinder(.006, .012, 6, 0, 1, "Bark#5a4030").rot("Y", 90).move(P[-1][0] - .002, 0, P[-1][2]).rot("Z", math.degrees(a)))
    return mv(o, 0, 0, -.02)


def coals(w, d, z, k, glow=.35, r=.028):
    o = []
    for i in range(k):
        x, y = rnd(-w / 2, w / 2), rnd(-d / 2, d / 2)
        q = G.sphere(rnd(r * .7, r * 1.2), 6, 4, "PaintedMetal#ff6a1f*" if rnd(0, 1) < glow else "Clay#4a4541" if rnd(0, 1) < .6 else "Clay#a8a29a", .7).move(x, y, z)
        o.append(ultra.erode(q, .02, .008) if hd() else q)
    return o


def grill():
    m = "Steel#6a5a4e"
    o = [bx(0, 0, .6, .96, .3, .015, m), *[bx(0, s * .15, .6, .98, .015, .2, m) for s in (-1, 1)], *[bx(s * .49, 0, .6, .015, .31, .2, m) for s in (-1, 1)], *[bx(0, s * .155, .79, 1.02, .03, .015, m) for s in (-1, 1)]]
    o += coals(.88, .22, .69, n(26, 70)) + [bx(0, 0, .655, .94, .27, .01, "Clay#3a3431")]
    o += [rod([(-.49 + .98 * (i + .5) / n(14, 28), -.15, .81), (-.49 + .98 * (i + .5) / n(14, 28), .15, .81)], .0035, IRON, 4) for i in range(n(14, 28))] + [rod([(-.5, y, .806), (.5, y, .806)], .005, IRON, 4) for y in (-.13, 0, .13)]
    o += [rod([(a * .43, b * .12, .62), (a * .47, b * .2, .0)], .015, m, 6) for a in (-1, 1) for b in (-1, 1)] + [rod([(a * .465, -.19, .09), (a * .465, .19, .09)], .01, m) for a in (-1, 1)] + [rod([(-.46, 0, .09), (.46, 0, .09)], .01, m)]
    return o + [rod([(s * .5, -.08, .74), (s * .58, -.08, .76), (s * .58, .08, .76), (s * .5, .08, .74)], .009, m) for s in (-1, 1)] + ([cyl(.022, .02, a * .47, b * .2, 0, RB, 8) for a in (-1, 1) for b in (-1, 1)] if hd() else [])


def wok():
    m = "Steel#4a4643"
    p = [(.24 * sin(a), .24 - .24 * cos(a)) for a in np.linspace(.0, 1.05, n(6, 12))]
    s = .235 / p[-1][0]
    p = [(r * s, z * .95) for r, z in p]
    o = [lat([*p, (p[-1][0] + .006, p[-1][1] + .002), *[(r + .004, z - .005) for r, z in p[::-1][:-1]], (0, -.005)], m, 22), ring(.238, .004, "Steel#6a645e", p[-1][1], 24)]
    return mv(o + [rod([(e * .215, -.05, .1), (e * .26, -.045, .125), (e * .275, 0, .135), (e * .26, .045, .125), (e * .215, .05, .1)], .007, m, 6) for e in (-1, 1)] + ([G.sphere(.007, 7, 4, ST, .6).move(e * .219, y, .105) for e in (-1, 1) for y in (-.05, .05)] if hd() else []), 0, 0, .005)


def steamer():
    w, d = "Wood#d9a868", "Straw#cf9c58"
    o = []
    for i in range(3):
        o += [lat([(.148, .075 * i), (.155, .075 * i), (.155, .075 * i + .07), (.148, .075 * i + .07)], w, 24, True), ring(.156, .004, d, .075 * i + .066, 24), ring(.156, .003, d, .075 * i + .006, 24)]
        o += [bx(.02, -.157, .075 * i + .004, .07, .006, .062, w, .002), rod([(.03, -.162, .075 * i + .02), (.05, -.166, .075 * i + .036), (.03, -.162, .075 * i + .052)], .004, "Straw#8a5a2a", 4)]
    f = lambda r: .225 + .045 * (1 - (r / .15) ** 2)  # noqa: E731
    o.append(lat([(0, f(0) - .004), *[(r, f(r) - .004) for r in np.linspace(.03, .15, 5)], (.156, .22), (.15, .215), (0, .215)], d, 24))
    k = n(7, 17)
    for q in (0, 1):                                             # crossing bands of the lid
        for i in range(k):
            x = -.14 + .28 * i / (k - 1)
            L = math.sqrt(max(0, .15 ** 2 - x * x))
            if L > .02:
                o.append(rod([((a, b)[q], (b, a)[q], f(math.hypot(a, b)) + (.0025 * cos(PI * (j + i + q)) if hd() else 0)) for j, b in enumerate(np.linspace(-L, L, n(5, 18))) for a in (x,)], .003, w, 4, sec=[(-.0075, -.0012), (.0075, -.0012), (.0075, .0012), (-.0075, .0012)]))
    return o + rope([(-.04, 0, .27), (-.03, 0, .3), (0, 0, .315), (.03, 0, .3), (.04, 0, .27)], .008, "Straw#b5803e")


def stockpot():
    m = "Steel#cdd0d0"
    o = [lat([(0, 0), (.15, 0), (.158, .008), (.158, .28), (.164, .284), (.164, .29), (.15, .29), (0, .285)], m, 24), lat([(.166, .29), (.166, .296), (.15, .302), (.1, .32), (.04, .328), (0, .329), (0, .3)], m, 24)]
    o += [rod([(e * .155, -.045, .225), (e * .2, -.04, .235), (e * .205, 0, .238), (e * .2, .04, .235), (e * .155, .045, .225)], .008, m, 6) for e in (-1, 1)] + [rod([(-.045, 0, .322), (-.04, 0, .358), (0, 0, .364), (.04, 0, .358), (.045, 0, .322)], .008, m, 6)]
    return o + ([ring(.159, .0015, m, z, 28) for z in (.02, .27)] if hd() else [])


def mortar():
    c, w = "Clay#a34a30", "Wood#b9824a"
    o = [lat([(0, 0), (.085, 0), (.088, .02), (.07, .05), (.075, .08), (.115, .17), (.128, .215), (.138, .235), (.135, .25), (.118, .252), (.105, .23), (.09, .15), (0, .09)], c, 20)]
    return o + mv(lat([(0, 0), (.028, .005), (.034, .04), (.026, .1), (.024, .2), (.03, .28), (.028, .3), (0, .305)], w, 12), .0, .01, .105, 0, -10, 24)


def coconutrabbit():
    w, r, l, o = PW + "e6d6b4", PM + "c4342c", PM + "4f7f45", []  # noqa: E741
    side = [(-.16, .02), (-.05, .02), (-.03, .14), (.02, .17), (.2, .17), (.25, .14), (.27, .02), (.36, .02), (.37, .2), (.36, .26), (.06, .27), (-.08, .3), (-.17, .24), (-.18, .12)]
    o.append(mv(G.prism([(-a, b) for a, b in side], .13, .02, 2, w), r=90))   # x of the outline runs towards the back
    o = [g.rot("Z", 180) for g in flat(o)]
    H = G.loft([[(x, y, z) for x, _, z in g0.superellipse(0, zc, a, b, 2.4, n(10, 24))] for y, a, b, zc in ((-.36, .05, .05, .335), (-.345, .075, .08, .34), (-.28, .115, .13, .355), (-.2, .13, .16, .36), (-.13, .12, .14, .345), (-.08, .08, .08, .31))], w)
    o.append(H)
    for s in (-1, 1):
        ear = G.loft([[(x, y, z) for x, _, y in g0.superellipse(s * (.04 + .02 * q), yc, a, .03 * (1 - q * .5), 2.4, n(8, 16))] for q, z, a, yc in ((0, .41, .04, -.18), (.3, .47, .065, -.16), (.7, .54, .055, -.12), (1, .6, .015, -.08))], w)
        o += [ear, G.sphere(1, 10, 6, PL + "15100d").scale(.008, .018, .02).move(s * .062, -.265, .385), G.sphere(1, 8, 5, PL + "f4f0e4").scale(.004, .005, .006).move(s * .068, -.272, .392)]
        q = mv(flower(.042, r, t=.004), 0, 0, 0) + mv(flower(.03, r, t=.004), -.1, 0, -.02) + [petal(.045, .02, l, .004).rot("Y", a).move(x, 0, z) for x, z, a in ((.045, -.01, 110), (.04, .02, 60), (-.05, .02, -20), (-.05, -.03, 200), (-.13, -.04, 250))]
        o += mv(q, s * .068, .06, .215, 90 * s)
    o += [bx(0, -.0, .27, .15, .2, .02, "Wood#8a5a34", .006), bx(0, .27, .262, .12, .16, .012, w)]
    o += [g0.sheet(lambda u, v: (.05 * cos(PI * u), .2 + .13 * v, .275 + .055 * sin(PI * u)), n(8, 20), 1, .003, "Steel#a9adad")]
    o += [g0.cylinder(.005, .008, n(4, 6), 0, 1, "Steel#c9ccca", .001).rot("Y", 90 - math.degrees(a)).move(.051 * cos(a), .215 + .1 * j / n(4, 8), .275 + .056 * sin(a)) for j in range(n(5, 9)) for a in np.linspace(.3, PI - .3, n(5, 9))]
    return o + ([rod([(s * .045, -.35, .345), (s * .02, -.365, .325), (0, -.366, .33)], .002, PL + "3a2a20", 4) for s in (-1, 1)] if hd() else [])


def teajar():
    g, t, br = "Glass#e8f2f0", "Plastic#f07a22", BRASS
    k = 14
    f = lambda z: .118 * (1 - .22 * (abs(z - .13) / .13) ** 5)  # noqa: E731
    prof = [(0, .02), *[(f(z) - .006, z) for z in np.linspace(.02, .2, n(5, 10))], (0, .2)]
    o = [lat(prof, t, 20), lat([(0, 0), (.1, 0), (.112, .014), (0, .018)], g, 20)]
    o += [rod([(f(z) * cos(a), f(z) * sin(a), z) for z in np.linspace(.015, .24, n(4, 9))], .009, t if 1 else g, n(3, 6)) for a in np.arange(k) * 2 * PI / k]
    o += [lat([(f(.2), .2), (f(.24) + .004, .24), (.088, .262), (.086, .285), (.081, .285), (.083, .26), (f(.24), .236), (f(.2) - .004, .2)], g, 20, True), lat([(0, .285), (.09, .285), (.092, .295), (.06, .315), (.018, .322), (.014, .335), (.026, .35), (.026, .366), (.014, .378), (0, .38)], g, 18)]
    o += [mv(G.box(.03, .03, .03, .005, 1, "Glass#ffd9b0"), rnd(-.065, .065), rnd(-.065, .065), .205, rnd(0, 90), rnd(-30, 30)) for _ in range(n(7, 16))]
    return o + tap(br, -.112, .055)


def tap(m, y, z, s=1.):
    return mv([cyl(.011, .05, 0, 0, 0, m, 10, ax="Y").move(0, -.05, 0), cyl(.017, .008, 0, -.012, 0, m, 10, ax="Y"), lat([(0, -.045), (.009, -.045), (.011, -.02), (.014, .012), (.008, .02), (.006, .035), (0, .035)], m, 10).move(0, -.05, 0), bx(0, -.05, .034, .045, .009, .009, m, .003), *[G.sphere(.007, 8, 5, m).move(e * .023, -.05, .038) for e in (-1, 1)]], 0, y, z, s=s)


def leafpacket():
    m, t = "Blade#2f7a35", "Straw#efd9a0"
    a, h = .075, .115
    B4 = [(-a, -a * .8, 0), (a, -a * .8, 0), (a * .95, a * .8, 0), (-a * .95, a * .8, 0)]
    top = np.array((.0, 0, h))
    o = []
    for i in range(4):
        p, q = np.array(B4[i]), np.array(B4[(i + 1) % 4])
        no = np.cross(q - p, top - p)
        no /= np.linalg.norm(no)
        g = g0.sheet(lambda u, v, p=p, q=q, no=no: tuple((p + (q - p) * u) * (1 - v) + top * v + no * (.006 * sin(PI * u) * (1 - v) + .0008 * sin(u * 60) * (1 if hd() else 0) * (1 - v))), n(4, 26), n(3, 8), .002, m)
        g.smooth = 60
        o.append(g)
    o += [G.box(a * 2, a * 1.6, .004, 0, 1, m, True)]
    k = lambda x, y, z: tuple(np.array((x, y, z)) * 1.0)  # noqa: E731
    f = lambda t, s=1: a * (1 - t) + .004  # noqa: E731
    z = .055
    o += [rod([k(-f(z / h), -f(z / h) * .8, z), k(f(z / h), -f(z / h) * .8, z), k(f(z / h), f(z / h) * .8, z), k(-f(z / h), f(z / h) * .8, z)], .003, t, 4, True)]
    y = lambda q: -(a * .8 * (1 - q / h)) - .007  # noqa: E731
    o += [rod([k(x0, y(z0), z0), k(0, y(z) - .003, z), k(x1, y(z1), z1)], .0028, t, 4) for x0, z0, x1, z1 in ((-.012, .09, .02, .008), (-.045, .062, .055, .04), (-.02, .098, .035, .02))]
    return o + [G.sphere(.007, 8, 5, t).move(0, y(z) - .005, z)] + ([petal(.05, .016, m, .0015).rot("Y", 100 * e).move(0, -a * .8 - .004, .01) for e in (-1, 1)] if hd() else [])


def redstool(c="c4231f"):
    m = PL + c
    s = lambda z, w: [(x, y, z) for x, _, y in g0.superellipse(0, 0, w, w, 8, n(16, 36))]  # noqa: E731
    o = [g0.loft([s(.4, .3), s(.425, .3), s(.445, .27), s(.45, .24)], m)]
    for a in (0, 90, 180, 270):
        q = [poly([(-.18, 0), (-.125, 0), (-.1, .2), (-.075, .245), (.075, .245), (.1, .2), (.125, 0), (.18, 0), (.143, .41), (-.143, .41)], .012, m), bx(0, 0, .12, .25, .012, .035, m), *[bx(e * .165, -.006, 0, .05, .03, .012, m) for e in (-1, 1)]]
        o += mv(mv(q, rx=-6.2), 0, -.182, 0, a)
    return o + [bx(.055 * (1 if i % 2 else .8), 0, .449, .06, .012, .004, m).rot("Z", 45 * i) for i in range(8)] + [ring(.02, .004, m, .45, 10)]


def iceshaver():
    p, r, i = PM + "e78aa8", PM + "a83a35", "Steel#8d9194"
    o = [bx(0, 0, 0, .3, .28, .02, p, .005), bx(0, 0, .03, .26, .24, .012, p), *[bx(a * .13, b * .12, 0, .04, .04, .02, DARK) for a in (-1, 1) for b in (-1, 1)]]
    for a in (-1, 1):
        for b in (-1, 1):
            o.append(rod([(a * .135, b * .12, .02), (a * .115, b * .09, .28), (a * .11, b * .06, .5)], .013, p, 6))
        for q in range(n(2, 5)):
            o += mv(ring(.022, .004, p, 0, 10, 4, "X"), a * .112, 0, .3 + .19 * q / n(2, 5))
        o += [rod([(a * .113, -.08, .28), (a * .113, .08, .28)], .008, p), rod([(a * .112, -.07, .3), (a * .112, .06, .48)], .005, p), rod([(a * .112, .07, .3), (a * .112, -.06, .48)], .005, p)]
    o += [bx(0, 0, .24, .24, .2, .014, p), bx(0, 0, .48, .26, .16, .03, p, .008), g0.loft([[(-.11, y, .48), (.11, y, .48), (.09, y, .56), (.05, y, .6), (-.05, y, .6), (-.09, y, .56)] for y in (-.07, .07)], p)]
    o += [cyl(.036, .004, 0, -.075, .535, PM + "f2ece0", 16, ax="Y").move(0, -.004, 0), *mv(lotus(.03, PM + "2f6fb5", PM + "c4342c", 2, .001), 0, -.081, .515)]
    o += [cyl(.014, .34, z=.4, m=i, s=10), *([ring(.015, .003, i, .6 + .012 * q, 10) for q in range(8)] if hd() else []), cyl(.045, .05, z=.36, m=i, s=14), ring(.075, .009, r, .74, 18), *[rod([(0, 0, .73), (.075 * cos(a), .075 * sin(a), .74)], .006, r, 4) for a in np.arange(4) * PI / 2]]
    o += [*mv([ring(.13, .011, r, 0, 22, 5, "X"), *[rod([(0, 0, 0), (0, .13 * cos(a), .13 * sin(a))], .007, r, 4) for a in np.arange(5) * 2 * PI / 5], cyl(.022, .04, -.02, 0, 0, i, 10, ax="X"), cyl(.007, .05, 0, -.09, -.09, i, 6, ax="X"), lat([(0, 0), (.014, .004), (.02, .04), (.016, .08), (0, .085)], "Wood#8a5230", 10).rot("Y", 90).move(.045, -.09, -.09)], .17, 0, .48), rod([(.05, 0, .48), (.17, 0, .48)], .012, i, 8)]
    ice = lambda R_, z, k: [lat([(0, z), (R_, z), (R_ * .8, z + R_ * .35), (R_ * .3, z + R_ * .7), (0, z + R_ * .75)], "Glass#f4fafc", 14)] + [mv(G.box(.016, .016, .016, 0, 1, "Glass#f8fcfe"), R_ * .7 * cos(q) * rnd(0, 1), R_ * .7 * sin(q) * rnd(0, 1), z + R_ * .5, q * 50, 30) for q in range(k)]  # noqa: E731
    return o + ice(.075, .255, n(6, 24)) + ice(.09, .075, n(6, 24)) + [lat([(0, .042), (.07, .042), (.11, .085), (.115, .085), (.075, .036), (0, .036)], "Steel#c9ccca", 18)]


def ricesack():
    f = "Fabric#c69a62"
    s = lambda z, w, d, k=3: [(x * (1 + .03 * sin(9 * i / n(20, 48) * 2 * PI)), y, z) for i, (x, _, y) in enumerate(g0.superellipse(0, 0, w, d, k, n(20, 48)))]  # noqa: E731
    o = [g0.loft([s(0, .46, .34), s(.02, .52, .4), s(.15, .54, .42), s(.35, .5, .4), s(.5, .42, .34), s(.53, .44, .36), s(.56, .47, .39), s(.6, .47, .39), s(.63, .43, .35), s(.61, .38, .3), s(.56, .36, .28)], f)]
    o[0].smooth = 70
    o.append(lat([(0, .55), (.18, .56), (.14, .62), (.06, .66), (0, .67)], "Clay#f6f0dc", 16).scale(1, .78, 1))
    if hd():
        for _ in range(260):
            a, r = rnd(0, 6.28), .175 * rnd(0, 1) ** .5
            o.append(g0.sphere(.0045, 5, 4, "Clay#fffaf0", 2.4).rot("X", 90).rot("Z", rnd(0, 180)).move(r * cos(a), r * sin(a) * .78, .67 - .62 * r ** 1.35 * 1.0 + .002))
    for y in (-1, 1):
        for x in (-.05, .0):
            o.append(g0.sheet(lambda u, v, x=x, y=y: (x + .03 * u, y * (float(np.interp(v * .5, [0, .02, .15, .35, .5], [.17, .2, .21, .2, .17])) + .002) * (1 if 1 else 0), v * .5), 1, n(6, 14), .003, "Fabric#4f7f68"))
    return o


def fishtrap():
    m, d = "Straw#b5803e", "Straw#8a5a2a"
    p = [(.085, 0), (.095, .03), (.13, .12), (.17, .24), (.19, .38), (.175, .5), (.12, .6), (.03, .67)]
    f = rad(p)
    o = []
    for i in range(n(18, 40)):
        a = 2 * PI * i / n(18, 40)
        o.append(g0.sweep([(f(z) * cos(a), f(z) * sin(a), z) for z in np.linspace(0, .67, n(6, 14))], .0045, n(3, 5), m))
    o += [ring(f(z) + .003, .005, d if i % 3 else "Straw#7f9a5a", z, 24) for i, z in enumerate(np.linspace(.0, .62, n(8, 22)))] + [ring(.09, .011, d, .0, 18), ring(.09, .01, m, .025, 18), G.sphere(.028, 8, 5, d).move(0, 0, .67)]
    o += [g0.sweep([(.08 * cos(a), .08 * sin(a), .01), (.05 * cos(a + .4), .05 * sin(a + .4), .16), (.02 * cos(a + .8), .02 * sin(a + .8), .28)], .003, 3, m) for a in np.arange(n(9, 20)) * 2 * PI / n(9, 20)]     # the funnel fish cannot swim back through
    return mv(o, 0, -.33, .19, 0, -90 + 0)


# ---------------------------------------------------------------- 041-060 at home

def rattanchair():
    m, l, o = "Wood#c98d42", "Straw#dfb56a", []  # noqa: E741
    r = lambda p, a=.014: rod(p, a, m, n(5, 9))  # noqa: E731
    sx, seat = .29, .36
    for s in (-1, 1):
        o += [r([(s * .27, -.27, 0), (s * .27, -.26, .2), (s * .27, -.27, seat)], .018), r([(s * .25, .27, 0), (s * .25, .25, seat), (s * .24, .33, .7)], .018)]
        for d in (0, .03):                                       # double arm hoops from the front leg over to the back
            o.append(r([(s * (.29 + d), -.27, .3), (s * (.31 + d), -.3, .5), (s * (.32 + d), -.2, .62), (s * (.32 + d), 0, .64), (s * (.3 + d), .2, .66 + d), (s * .25, .34, .74 + d)], .013))
        o += [r([(s * .27, -.27, .06), (s * .2, -.27, .17), (s * .08, -.27, .27), (0, -.27, .29)], .011), r([(s * .27, -.25, .05), (s * .265, -.12, .2), (s * .26, 0, .27), (s * .255, .12, .2), (s * .25, .25, .05)], .011)]
    o += [r([(-.29, -.28, z), (.29, -.28, z)], .015) for z in (seat - .05, seat)] + [r([(s * .28, -.28, seat), (s * .26, .27, seat)], .015) for s in (-1, 1)] + [r([(-.26, .27, seat), (.26, .27, seat)], .015), r([(-.26, 0, .13), (.26, 0, .13)], .011), r([(0, -.26, .13), (0, .26, .13)], .011)]
    back = lambda q, w=1: (.27 * w * cos(q), .3 + .1 * sin(q) * w, seat + .06 + .5 * w * sin(q))  # noqa: E731
    o += [r([back(q, w) for q in np.linspace(-.05, PI + .05, n(9, 20))], .013) for w in (1, 1.07, .72)]
    for i in range(n(9, 15)):
        x = -.23 + .46 * i / n(8, 14)
        h = .5 * math.sqrt(max(.02, 1 - (x / .27) ** 2))
        o.append(r([(x * .92, .29, seat), (x, .3 + .1 * h * 2 * .9, seat + .06 + h)], .006))
    f = "Fabric#24406e"
    s = lambda z, w, d: [(x, y - .01, z) for x, _, y in g0.superellipse(0, 0, w, d, 5, n(16, 40))]  # noqa: E731
    o.append(g0.loft([s(.37, .46, .44), s(.385, .53, .51), s(.43, .54, .52), s(.465, .52, .5), s(.48, .4, .38)], f))
    o += [bx(rnd(-.22, .22), -.22 + .055 * i, .4775 if abs(i - 4) < 3 else .4735, rnd(.05, .12), .006, .003, "Fabric#dfe6ee") for i in range(n(5, 9)) for _ in range(n(1, 3))]
    if hd():
        for s_ in (-1, 1):                                       # cane binding at the joints
            for p in ((s_ * .27, -.268, .28), (s_ * .27, -.268, .1), (s_ * .25, .262, .1), (s_ * .27, -.27, seat - .02)):
                o += [mv(ring(.02, .0035, l, 0, 9, 4), p[0], p[1], p[2] + .007 * k) for k in range(5)]
    return o


def turnedleg(h, m, r=.035):
    p = [(0, 0), (.45, 0), (.6, .03), (.75, .07), (.5, .1), (.72, .13), (.5, .16), (.62, .3), (.95, .46), (1.05, .52), (.7, .55), (1.05, .58), (.7, .61), (1.0, .68), (.72, .75), (.95, .78), (.95, .8), (0, .8)]
    return [lat([(a * r, b * h) for a, b in p], m, 12), bx(0, 0, h * .79, r * 2, r * 2, h * .21, m, .003)]


def woodtable():
    m = "Wood#7a3a20"
    s = [(x, y) for x, _, y in g0.superellipse(0, 0, 1.15, .68, 14, n(16, 44))]
    o = [g0.loft([[(x * k, y * k, z) for x, y in s] for z, k in ((.7, .985), (.71, 1), (.728, 1), (.738, .985))], m)]
    o += [bx(0, a * .27, .6, 1.0, .025, .1, m, .002) for a in (-1, 1)] + [bx(a * .5, 0, .6, .025, .52, .1, m, .002) for a in (-1, 1)]
    return o + [g for a in (-1, 1) for b in (-1, 1) for g in mv(turnedleg(.7, m), a * .5, b * .27)]


def cup(r, h, m="Clay#eef0ee", band="PaintedMetal#3a6fb0"):
    return [lat([(0, 0), (r * .55, 0), (r * .6, h * .12), (r * .9, h * .5), (r, h), (r * .92, h), (r * .8, h * .5), (0, h * .15)], m, 12), lat([(r * .93, h * .55), (r * .955, h * .55), (r * .99, h * .78), (r * .965, h * .78)], band, 12, True)]


def glasscabinet():
    m, o = "Wood#5f2a1c", []
    W, D, H = .9, .4, 1.75
    o += [bx(0, .19, .1, W, .02, H - .15, m), *[bx(s * (W / 2 - .015), 0, .1, .03, D, H - .15, m, .003) for s in (-1, 1)], bx(0, 0, .1, W, D, .03, m), bx(0, 0, .42, W, D, .025, m), bx(0, -.01, H - .06, W + .08, D + .06, .05, m, .008), bx(0, -.005, H - .1, W + .03, D + .03, .04, m, .008)]
    o += [bx(0, -.19, .05, W + .02, .03, .08, m, .004), *[bx(a * (W / 2 - .04), b * .16, 0, .08, .07, .12, m, .008) for a in (-1, 1) for b in (-1, 1)]]
    for s in (-1, 1):
        o += [bx(s * .217, -.203, .14, .41, .02, .24, m, .004), *mv(ring(.03, .008, BRASS, 0, 10, 4, "Y"), s * .217, -.22, .27)]                     # drawer with cup handle
        x0 = s * .218
        o += [bx(x0 + e * .19, -.2, .45, .045, .025, 1.18, m, .003) for e in (-1, 1)] + [bx(x0, -.2, z, .42, .025, .045, m, .003) for z in (.45, 1.585)] + [bx(x0, -.2, .49, .34, .004, 1.1, "Glass#e4eef0"), cyl(.01, .02, s * .035, -.235, 1.05, BRASS, 8, ax="Y"), bx(s * .035, -.215, 1.0, .018, .004, .1, BRASS)]
    for j, z in enumerate((.445, .74, 1.03, 1.32)):
        o += [bx(0, 0, z - .012, W - .06, D - .06, .012, m)] if j else []
        for i in range(n(4, 6)):
            x, k = -.34 + .68 * i / (n(4, 6) - 1), (i * 2 + j) % 4
            y = .0 + .06 * (i % 2)
            if k == 0:
                o += [lat([(0, 0), (.05, 0), (.075, .012), (0, .008)], "Clay#eef0ee", 14).move(x, y, z + .011 * q) for q in range(n(4, 7))]
            elif k == 1:
                o += [g for q in range(2) for g in mv(cup(.05, .05), x, y, z + .035 * q)]
            elif k == 2:
                o += [lat([(0, 0), (.024, 0), (.03, .1), (.027, .1), (.022, .006), (0, .006)], "Glass#e8f2f4", 10).move(x + e * .035, y, z) for e in (-1, 1)]
            else:
                o += mv(cup(.065, .06, band="PaintedMetal#c4342c"), x, y, z) + [lat([(0, .06), (.05, .06), (.03, .085), (.01, .09), (.012, .1), (0, .102)], "Clay#eef0ee", 12).move(x, y, z)]
    return o


def tablefan():
    m, s, o = PM + "8fc2a0", "Steel#cfd3cf", []
    o += [lat([(0, 0), (.13, 0), (.135, .012), (.12, .03), (.07, .045), (.035, .07), (.022, .12), (.02, .24), (.024, .25), (0, .25)], m, 20)]
    c = (0, .0, .4)
    h = [rod([(0, .03, .24), (0, .03, .33)], .014, m, 7), lat([(0, -.02), (.045, -.02), (.055, .01), (.05, .08), (.025, .11), (0, .112)], m, 14).rot("X", -90).move(0, .02, 0.4)]
    o += h + [lat([(0, 0), (.03, .002), (.032, .02), (0, .02)], BRASS, 14).rot("X", 90).move(0, -.055, .4)]
    def bl(u, v):
        r = .03 + .115 * v
        a = (u - .5) * (1.05 * sin(PI * (.2 + .72 * v)))
        return r * sin(a), -.03 + .03 * (u - .5) * 2, r * cos(a)
    o += [g0.sheet(bl, n(3, 8), n(3, 8), .003, m).rot("Y", 90 * i + 20).move(0, 0, .4) for i in range(4)]
    for y, k in ((-.07, 1), (.03, 1)):                            # wire cage
        o += [g.move(0, y * (1 - .55 * (R_ / .17) ** 2) if y < 0 else y * (1 - .8 * (R_ / .17) ** 2) + .0, .4) for R_ in ((.06, .12) if not hd() else (.05, .08, .11, .14)) for g in [ring(R_, .0012, s, 0, 22, 3, "Y")]]
        for i in range(n(12, 40)):
            a = 2 * PI * i / n(12, 40)
            o.append(rod([(q * sin(a), y * (1 - (.55 if y < 0 else .8) * (q / .17) ** 2), .4 + q * cos(a)) for q in np.linspace(.03, .17, n(3, 6))], .0011, s, 3))
    return o + [ring(.17, .004, s, 0, 26, 4, "Y").move(0, -.012, .4), G.sphere(.008, 7, 5, ST).move(0, .03, .27), cyl(.008, .03, .05, .05, .43, ST, 7, ax="X")]


def retrotv():
    c, d, o = PL + "d9c49a", PL + "2a2826", []
    se = lambda y, w, h, k=9: [(x, y, z) for x, _, z in g0.superellipse(0, .29, w, h, k, n(20, 48))]  # noqa: E731
    o += [g0.loft([se(-.2, .58, .42), se(-.18, .6, .44), se(.08, .6, .44), se(.18, .5, .36), se(.21, .46, .32)], c)]
    o += [g0.loft([[(x - .08, y, z + .29) for x, _, z in g0.superellipse(0, 0, w, h, 6, n(18, 44))] for y, w, h in ((-.204, .42, .37), (-.214, .41, .36), (-.208, .36, .31))], d)]
    q = lambda u, v: (-.08 + .175 * (2 * u - 1) * (1 - .05 * (2 * v - 1) ** 2), -.213 - .014 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2), .29 + .15 * (2 * v - 1) * (1 - .05 * (2 * u - 1) ** 2))  # noqa: E731
    o += [g0.sheet(q, n(5, 16), n(4, 14), .003, "Window#8fa39a")]
    o += [bx(.215, -.203, .11, .125, .01, .37, PL + "c9b083"), cyl(.042, .014, .215, -.216, .4, ST, 18, ax="Y"), cyl(.026, .022, .215, -.232, .4, d, 14, ax="Y"), bx(.215, -.238, .375, .008, .012, .05, PL + "d8d4c8")] + [bx(.215, -.21, .13 + .016 * i, .095, .008, .007, d) for i in range(n(7, 12))]
    o += [rod([(a * .2, b * .12, .08), (a * .23, b * .13, 0)], .018, d, 7, taper=lambda t: 1 - .4 * t) for a in (-1, 1) for b in (-1, 1)]
    o += [G.sphere(.03, 12, 6, ST, .7).move(0, .02, .515)] + [g for s in (-1, 1) for g in (rod([(s * .01, .02, .52), (s * .24, .03, .76)], .003, "Steel#cfd3d4", 5), G.sphere(.006, 6, 4, ST).move(s * .24, .03, .762))]
    return o + ([bx(.302, -.06 + .022 * i, .3, .006, .008, .1, d) for i in range(8)] if hd() else [])


def radio():
    w, c, d, o = "Wood#7a3a20", PL + "dcc48c", PL + "1c1b1a", []
    se = lambda y, a, b: [(x, y, z) for x, _, z in g0.superellipse(0, .105, a, b, 7, n(18, 44))]  # noqa: E731
    o += [g0.loft([se(-.055, .35, .19), se(-.045, .36, .2), se(.045, .36, .2), se(.055, .35, .19)], w), bx(0, -.06, .02, .335, .012, .17, c, .004), bx(-.01, -.068, .135, .3, .006, .042, d)]
    o += [bx(-.055, -.07, .034 + .0085 * i, .2, .006, .0045, PL + "b99d62") for i in range(n(7, 11))]
    o += [cyl(.03, .02, .105, -.086, .083, c, 18, ax="Y"), cyl(.022, .004, .105, -.09, .083, BRASS, 16, ax="Y")] + mv([bx(-.1 + .02 * i, 0, 0, .0015, .001, .006 if i % 2 else .01, PM + "e8e0c8") for i in range(11)], 0, -.0715, .143) + mv(text("88 92 96 100", .012, PM + "e8e0c8", .02, .166), 0, -.0715, 0) + mv(text("MW", .012, PM + "e8e0c8", -.13, .16), 0, -.0715, 0) + [bx(.03, -.072, .137, .002, .001, .036, PL + "d9341c")]
    o += [rod([(-.15, 0, .2), (-.14, 0, .245), (0, 0, .258), (.14, 0, .245), (.15, 0, .2)], .011, "Leather#5a2f1c", 6, sec=[(-.014, -.006), (.014, -.006), (.014, .006), (-.014, .006)])] + [bx(s * .15, 0, .195, .02, .035, .03, BRASS, .003) for s in (-1, 1)]
    return o + [cyl(.01, .012, a * .14, b * .035, 0, d, 7) for a in (-1, 1) for b in (-1, 1)]


def telephone():
    r, o = PL + "a81c22", []
    s = lambda z, w, d, y=0: [(x, y + q, z) for x, _, q in g0.superellipse(0, 0, w, d, 6, n(18, 44))]  # noqa: E731
    o += [g0.loft([s(.008, .2, .21), s(.014, .21, .22), s(.03, .205, .215), s(.07, .17, .15, .03), s(.105, .14, .08, .055), s(.112, .13, .07, .057)], r), *[cyl(.01, .008, a * .08, b * .08, 0, RB, 7) for a in (-1, 1) for b in (-1, 1)]]
    dial = [cyl(.058, .008, m=PM + "d8cfae", s=24), cyl(.052, .003, z=.008, m=PM + "efe8d0", s=24)] + [ring(.0095, .0022, PM + "b8ae8c", 0, 9, 4).move(.04 * cos(a), .04 * sin(a), .012) for a in np.linspace(-.7, 4.2, 10)] + [cyl(.007, .001, .04 * cos(a), .04 * sin(a), .011, PL + "2a2826", 8) for a in np.linspace(-.7, 4.2, 10)] + [cyl(.024, .004, z=.011, m=PL + "3a2f2c", s=14), rod([(.045, -.02, .014), (.06, -.03, .014)], .002, ST, 4)]
    if hd():
        dial += [mv(text(str((i + 1) % 10), .009, PL + "1c1c1c"), .04 * cos(a), .04 * sin(a), .0125, rx=-90) for i, a in enumerate(np.linspace(-.7, 4.2, 10))]
    o += mv(dial, 0, -.045, .062, rx=40)
    o += [bx(e * .045, .055, .1, .025, .05, .03, r, .006) for e in (-1, 1)]
    o += [rod([(-.085, .055, .15), (-.05, .055, .163), (0, .055, .167), (.05, .055, .163), (.085, .055, .15)], .015, r, 9)] + [lat([(0, -.022), (.03, -.02), (.034, 0), (.024, .02), (0, .026)], r, 14).move(e * .095, .055, .143) for e in (-1, 1)]
    k = n(26, 160)
    P = lambda t: np.array((-.115 - .035 * sin(PI * t), .05 - .02 * t, .13 - .115 * t + .03 * sin(PI * t) ** 2 * t))  # noqa: E731
    o += [rod([tuple(P(i / k) + np.array((0, .009 * cos(i * 2.2 if not hd() else i * .85), .009 * sin(i * 2.2 if not hd() else i * .85)))) for i in range(k + 1)], .0028, r, n(3, 5))]
    return o


def wallclock():
    """Hangs on a wall: the back is y = 0, z = 0 is the middle of the dial."""
    g, w, d = PM + "8fc2a0", PM + "f2ecda", PL + "1a1a1a"
    o = [cyl(.15, .03, 0, -.03, 0, w, 32, ax="Y"), lat([(.15, 0), (.17, 0), (.172, .025), (.16, .042), (.146, .036), (.146, .028), (.15, .02)], g, 32, True).rot("X", 90), ring(.012, .003, BRASS, 0, 10, 4, "Y").move(0, -.015, .182)]
    t = [bx(0, 0, .136, .0035 if i % 5 == 0 else .0015, .001, .008, d).rot("Y", 6 * i) for i in range(0, 60, n(5, 1))]
    t += [g for i in range(1, 13) for g in text(str(i), .024, d, .112 * sin(PI * i / 6), .112 * cos(PI * i / 6))]
    t += [bx(0, -.001, -.02, .007, .001, .095, d).rot("Y", 304), bx(0, -.002, -.022, .005, .001, .142, d).rot("Y", 54), cyl(.008, .006, 0, -.006, 0, BRASS, 10, ax="Y")]
    return o + mv(t, 0, -.0312, 0)


def ricecooker():
    c, d, o = PM + "f0ead8", PL + "2a2826", []
    p = [(0, .02), (.12, .02), (.132, .03), (.138, .06), (.138, .18), (.132, .19), (0, .19)]
    o += [lat(p, c, 24), lat([(0, .19), (.142, .19), (.146, .196), (.138, .206), (.1, .226), (.04, .236), (0, .237)], "Steel#d0d3d3", 24), lat([(0, .236), (.018, .238), (.015, .25), (.034, .256), (.034, .266), (0, .27)], d, 14)]
    o += [rod([(e * .135, -.035, .165), (e * .172, -.03, .168), (e * .175, 0, .169), (e * .172, .03, .168), (e * .135, .035, .165)], .009, d, 7) for e in (-1, 1)] + [cyl(.014, .025, .1 * cos(a), .1 * sin(a), 0, d, 8) for a in (.8, 2.35, 3.95, 5.5)]
    o += [bx(0, -.14, .03, .05, .02, .062, d, .004), bx(0, -.153, .045, .02, .012, .012, PL + "e4dfd0", .002), bx(0, -.151, .076, .016, .002, .004, PL + "ff3a1f*")]
    f = rad(p)
    for a in (-52, 52, 180):
        q = mv(flower(.026, PL + "d9384a", t=.0012), 0, 0, .12) + mv(flower(.014, PL + "e8707a", t=.0012), .03, 0, .148) + [petal(.026, .013, PM + "4f8f4a", .001).rot("Y", b).move(x, 0, z) for x, z, b in ((.02, .1, 120), (-.022, .13, -60), (-.02, .1, -120), (.012, .15, 20))]
        o += mv(wrap(q, f), r=a)
    return o


def tiffin():
    g, s, o = PM + "a9cf8f", "Steel#9a9d9b", []
    for i in range(3):
        z = .012 + .062 * i
        o += [lat([(0, z), (.07, z), (.075, z + .006), (.075, z + .056), (.079, z + .058), (.079, z + .062), (0, z + .062)], g, 22), ring(.0785, .002, PM + "5a5044", z + .06, 22)]
    o += [lat([(0, .198), (.079, .198), (.079, .206), (.068, .222), (.03, .234), (0, .236)], g, 22), lat([(0, 0), (.076, 0), (.077, .012), (0, .012)], g, 20)]
    for e in (-1, 1):
        o += [bx(e * .083, 0, .01, .005, .014, .23, s), *[bx(e * .083, 0, z, .012, .022, .01, s) for z in (.05, .115, .178)], rod([(e * .083, 0, .235), (e * .07, 0, .262), (e * .056, 0, .275), (e * .062, 0, .3), (e * .055, 0, .318)], .004, s, 6)]
    return o + [cyl(.01, .11, -.055, 0, .318, PL + "2a2826", 10, ax="X", bv=.002)]


def waterfilter():
    b, w = "Clay#2f55a0", "Clay#dfe6f0"
    p = [(0, 0), (.15, 0), (.155, .01), (.15, .03), (.132, .09), (.13, .11), (.135, .13), (.138, .38), (.146, .39), (.146, .4), (0, .4)]
    o = [lat(p, b, 28), lat([(0, .4), (.15, .4), (.152, .41), (.12, .432), (.06, .45), (.02, .458), (.017, .468), (.026, .48), (.02, .498), (0, .502)], b, 26)] + [ring(r + .0005, .0016, w, z, 30) for r, z in ((.151, .025), (.1325, .1), (.138, .37), (.15, .41))]
    q = mv(lotus(.075, w, b, 3, .0012), .02, 0, .24) + mv(lotus(.05, w, b, 2, .0012), -.07, 0, .21) + [rod([(.02, 0, .24), (.018, 0, .19), (.03, 0, .15)], .0015, w, 4), rod([(-.07, 0, .21), (-.066, 0, .18), (-.05, 0, .15)], .0015, w, 4)]
    return o + wrap(q, rad(p)) + tap(BRASS, -.128, .15, 1.25)


def dragonjar():
    c, au = "Clay#5a3422", "Clay#e0962e"
    p = [(0, 0), (.24, 0), (.26, .02), (.33, .2), (.385, .42), (.39, .55), (.36, .68), (.28, .77), (.26, .79), (.285, .81), (.3, .835), (.285, .855), (.25, .85), (.23, .8), (0, .78)]
    f = rad(p[1:11])
    o = [lat(p, c, 30)] + [ring(f(z), .005, au, z, 32) for z in (.13, .16, .7)]
    k = n(34, 90)
    P = lambda t: (-.62 + 1.5 * t, 0, .46 + .1 * sin(t * 9.5) + .04 * cos(t * 4))  # noqa: E731
    q = [rod([P(i / k) for i in range(k + 1)], .034, au, 6, sec=[(-.034, -.002), (.034, -.002), (.034, .003), (0, .007), (-.034, .003)], taper=lambda t: min(1, .55 + 4 * t) * (1 - .8 * max(0, t - .35) / .65))]
    if hd():
        for i in range(70):                                      # scales and the spine
            t = .03 + .9 * i / 70
            a, b = np.array(P(t)), np.array(P(t + .01))
            ang = math.degrees(math.atan2(b[2] - a[2], b[0] - a[0]))
            s = 1 - .8 * max(0, t - .35) / .65
            q += [petal(.022 * s + .006, .016, c, .001).rot("Y", 90 - ang).move(a[0], -.0075, a[2]), petal(.03 * s + .008, .014, au, .004).rot("Y", -ang - 20).move(a[0] - .034 * s * -sin(math.radians(ang)) * -1, 0, a[2] + .03 * s)]
    x, _, z = P(0)
    q += mv([poly([(-.12, -.02), (-.1, .015), (-.04, .045), (.02, .05), (.05, .02), (.04, -.02), (-.03, -.012), (-.08, -.03)], .008, au), poly([(-.09, -.045), (0, -.03), (.03, -.02), (-.01, -.05), (-.06, -.062)], .007, au), poly(oval(-.03, .022, .008, .008, 8), .013, c), *[rod([(x0, 0, .045), (x0 + .05, 0, .09 + d), (x0 + .11, 0, .1 + d)], .005, au, 4, taper=lambda t: 1 - .7 * t) for x0, d in ((-.01, 0), (.01, -.02))], rod([(-.11, 0, .0), (-.15, 0, .03), (-.17, 0, .0), (-.2, 0, .02)], .003, au, 4)], x, 0, z + .005)
    for t, e in ((.16, -1), (.3, 1), (.52, -1), (.68, 1)):         # legs with claws
        a = P(t)
        q += [rod([a, (a[0] + .05, 0, a[2] - .06), (a[0] + .02, 0, a[2] - .11)], .012, au, 4)] + [rod([(a[0] + .02, 0, a[2] - .11), (a[0] + .02 + .03 * j, 0, a[2] - .14)], .005, au, 4, taper=lambda t: 1 - .6 * t) for j in (-1, 0, 1)]
    for cx, cz in ((-.8, .3), (-.3, .28), (.25, .6), (.75, .27), (-.95, .55), (1.0, .55)):          # clouds
        q += [rod([(cx + (.045 - .004 * i) * cos(i * .7) + d, 0, cz + (.03 - .0025 * i) * sin(i * .7)) for i in range(10)], .006, au, 4) for d in (0, .08)] + [rod([(cx - .06, 0, cz - .035), (cx + .14, 0, cz - .035)], .005, au, 4)]
    return o + wrap(q, f)


def sewingmachine():
    w, i, au, o = "Wood#6a3420", "Steel#34302e", "Gold", []
    o += [bx(0, 0, .72, .95, .42, .03, w, .006), bx(-.485, 0, .47, .02, .4, .26, w, .004)]
    for s in (-1, 1):
        o += [bx(s * .37, -.0, .45 if s < 0 else .52, .2, .36, .27 if s < 0 else .2, w, .004)]
        o += [g for z in ((.46, .59) if s < 0 else (.53, .625)) for g in (bx(s * .37, -.185, z, .18, .012, .115 if s < 0 else .085, "Wood#7a4028", .003), ring(.014, .003, BRASS, 0, 9, 4, "Y").move(s * .37, -.197, z + .05), cyl(.008, .012, s * .37, -.2, z + .062, BRASS, 7, ax="Y"))]
    # iron stand: curved frames left and right with scrolls, cross brace, treadle, big wheel
    for s in (-1, 1):
        x = s * .27
        f = lambda p, r=.011: rod([(x, a, b) for a, b in p], r, i, n(5, 7))  # noqa: E731,B023
        o += [f([(-.15, .72), (-.13, .55), (-.1, .4), (-.13, .22), (-.2, .05)], .014), f([(.15, .72), (.13, .55), (.1, .4), (.13, .22), (.2, .05)], .014), f([(-.1, .4), (.1, .4)]), f([(-.14, .62), (.14, .62)]), f([(-.14, .2), (.14, .2)]), f([(-.12, .6), (0, .5), (.12, .6)], .008), f([(-.12, .22), (0, .36), (.12, .22)], .008)]
        o += [ring(r, .007, i, 0, 14, 4, "X").move(x, y, z) for r, y, z in ((.04, 0, .56), (.035, 0, .3), (.028, -.065, .48), (.028, .065, .48), (.028, -.07, .28), (.028, .07, .28))]
        o += [g for y in (-.2, .2) for g in (cyl(.022, .02, x - .01, y, .024, i, 10, ax="X"), bx(x, y, .035, .025, .05, .02, i))]
    o += [rod([(-.27, .1, .45), (0, .12, .38), (.27, .1, .45)], .011, i), rod([(-.27, .1, .3), (0, .12, .37), (.27, .1, .3)], .011, i), bx(0, .115, .41, .26, .012, .06, i, .003)] + ([mv(text("NSN", .035, au), 0, .108, .44)] if hd() else [])
    o += [bx(0, -.02, .1, .3, .012, .012, i), *[bx(-.13 + .26 * k / n(5, 11), -.02, .1, .008, .2, .01, i) for k in range(n(6, 12))], *[bx(0, -.115 + .19 * k / 4, .1, .27, .008, .01, i) for k in range(5)]]
    o += [*mv([ring(.145, .01, i, 0, 22, 5, "X"), *[rod([(0, 0, 0), (0, .145 * cos(a), .145 * sin(a))], .005, i, 4) for a in np.arange(6) * PI / 3]], .235, .02, .27), rod([(.235, .165, .28), (.235, .1, .74), (.235, .06, .85)], .003, "Leather#6a4a2a", 4)]
    # the machine head: black with gold ornaments
    k, z = "PaintedMetal#141416", .75
    o += [bx(.02, 0, z, .36, .16, .025, k, .006)]
    o += [g0.loft([[(x, y, zz) for x, _, y in g0.superellipse(.15, 0, w0, d, 3, n(12, 26))] for zz, w0, d in ((z + .02, .1, .12), (z + .06, .075, .08), (z + .14, .07, .07), (z + .2, .085, .075), (z + .235, .05, .05))], k)]
    o += [g0.loft([[(x, y, zz + z) for _, y, zz in [(0, a, b) for a, _, b in g0.superellipse(0, zc, d, h, 2.8, n(12, 26))]] for x, d, h, zc in ((.17, .07, .08, .195), (.05, .055, .06, .195), (-.06, .055, .055, .19), (-.1, .06, .085, .18), (-.13, .055, .08, .18))], k)]
    o += [cyl(.005, .13, -.115, 0, z + .03, ST, 6), bx(-.115, 0, z + .03, .02, .03, .006, ST), cyl(.004, .05, -.115, -.0, z + .22, ST, 5), cyl(.004, .05, .1, 0, z + .23, ST, 5), *mv([ring(.055, .008, ST, 0, 18, 5, "X"), *[rod([(0, 0, 0), (0, .055 * cos(a), .055 * sin(a))], .004, ST, 4) for a in np.arange(3) * 2 * PI / 3]], .215, 0, z + .19), cyl(.012, .06, .16, 0, z + .19, ST, 8, ax="X")]
    o += [g for x0, r in ((.02, .012), (-.03, .009), (.07, .009)) for g in mv(flower(r, au, au, 5, .8, .001), x0, -.029, z + .195)] + mv(flower(.016, au, au, 6, .7, .001), .15, -.04, z + .1)
    return o


def retrofridge():
    m, o = PM + "9fcaa4", []
    se = lambda y, w, h, k=7: [(x, y, z) for x, _, z in g0.superellipse(0, .72, w, h, k, n(24, 56))]  # noqa: E731
    o += [g0.loft([se(-.2, .66, 1.26), se(-.19, .68, 1.28), se(.28, .68, 1.28), se(.3, .64, 1.24)], m), g0.loft([se(-.21, .64, 1.24), se(-.215, .65, 1.25), se(-.27, .64, 1.24), se(-.295, .58, 1.18), se(-.3, .5, 1.1)], m)]
    o += [bx(0, -.203, .1, .62, .01, 1.22, PL + "e4e4da")] + [cyl(.03, .1, a * .25, b * .2, 0, m, 9) for a in (-1, 1) for b in (-1, 1)]
    o += [bx(-.24, -.315, .82, .05, .03, .08, ST, .01), G.loft([[(x, y, z) for y, z in [(a - .335, b + .86) for a, _, b in g0.superellipse(0, 0, d, h, 2.4, 10)]] for x, d, h in ((-.25, .02, .03), (-.2, .025, .032), (-.1, .02, .026), (-.07, .012, .014))], ST)]
    return o + [bx(.335, -.215, z, .03, .05, .08, ST, .006) for z in (.3, 1.1)] + ([mv(text("SEGN", .035, "Steel#d9dcdc"), .14, -.302, 1.2)] if hd() else [])


def cashregister():
    c, d, o = PM + "e4d6b0", PL + "2a2826", []
    side = [(-.2, .02), (.2, .02), (.2, .3), (.12, .4), (.02, .4), (-.03, .33), (-.12, .26), (-.18, .16), (-.2, .15)]
    o += [G.prism(side, .38, .008, 2, c).rot("Z", 90)]
    o += [bx(0, -.202, .03, .35, .015, .1, c, .005), cyl(.014, .008, 0, -.214, .085, ST, 12, ax="Y"), bx(0, -.0, .39, .3, .14, .1, c, .012), bx(.03, -.075, .41, .16, .01, .06, d)] + mv(text("000", .035, PM + "f2f0e4", .03, .44), 0, -.081, 0) + [bx(-.02 + .05 * i, -.082, .415, .003, .003, .05, ST) for i in range(3)]
    for j in range(4):
        t = j / 3
        y, z = -.155 + .11 * t, .2 + .115 * t
        for i in range(8):
            x, q = -.14 + .036 * i, "c4231f" if i > 6 else "f0e8d0"
            o += [cyl(.004, .025, x, y, z, ST, 5).move(0, 0, 0), cyl(.0125, .008, x, y - .003, z + .022, PL + q, 10), *([cyl(.009, .001, x, y - .003, z + .03, PL + "2a2826", 10)] if hd() else [])]
    o += [cyl(.022, .03, .19, .06, .24, ST, 10, ax="X"), rod([(.21, .06, .24), (.225, .06, .2), (.225, .02, .16)], .007, ST), cyl(.013, .07, .225, .02, .16, d, 9, ax="X")]
    return o + [cyl(.02, .02, a * .15, b * .16, 0, RB, 8) for a in (-1, 1) for b in (-1, 1)]


def tin(w, d, h, c, lid):
    return [bx(0, 0, 0, w, d, h * .8, PM + c, .004), bx(0, 0, h * .78, w + .006, d + .006, h * .22, PM + lid, .004), bx(0, -d / 2 - .001, h * .15, w * .7, .002, h * .45, PM + "f0dfa0")]


def sweetjar(c, r=.06, h=.17):
    o = [lat([(0, 0), (r * .9, 0), (r, r * .2), (r, h * .7), (r * .7, h * .84), (r * .7, h * .9), (0, h * .9)], "Glass#e8f0ec", 14), cyl(r * .78, h * .12, z=h * .9, m=PM + "c4342c", s=14)]
    return o + [G.sphere(r * .2, 6, 4, PL + c[i % len(c)]).move(r * .62 * cos(i * 2.4) * (i % 3) / 2, r * .62 * sin(i * 2.4) * (i % 3) / 2, r * .22 + r * .25 * (i // 5)) for i in range(n(14, 34))]


def displaycase():
    m, o = "Wood#6a3020", []
    W, D = 1.25, .42
    o += [bx(0, 0, .1, W, D, .1, m, .004), *[bx(a * (W / 2 - .03), b * (D / 2 - .03), 0, .06, .06, .9, m, .005) for a in (-1, 1) for b in (-1, 1)], *[bx(0, b * (D / 2 - .02), .86, W, .04, .04, m, .004) for b in (-1, 1)], *[bx(a * (W / 2 - .02), 0, .86, .04, D, .04, m, .004) for a in (-1, 1)]]
    o += [bx(0, -D / 2 + .015, .2, .05, .02, .67, m), bx(0, D / 2 - .01, .2, W - .1, .012, .67, m), bx(0, 0, .885, W - .06, D - .06, .008, "Glass#e4eef0"), bx(0, .02, .52, W - .08, D - .09, .008, "Glass#cfe4ea")]
    o += [bx(a * W / 4, -D / 2 + .012, .2, W / 2 - .06, .005, .66, "Glass#e4eef0") for a in (-1, 1)] + [bx(a * (W / 2 - .008), 0, .2, .005, D - .1, .66, "Glass#e4eef0") for a in (-1, 1)] + [G.sphere(.012, 8, 5, BRASS).move(.06, -D / 2 - .005, .52)]
    o += mv(sweetjar(("e8b52c", "d9482b", "59a14f"), .075, .22), -.48, -.02, .2) + mv(sweetjar(("e04a6a", "f08aa0", "c42a4a"), .08, .24), -.29, -.03, .2) + mv(sweetjar(("c4231f", "8a1a1a"), .05, .16), .12, 0, .53)
    for x, z, w, h, c, l in ((-.08, .2, .16, .13, "5f97a8", "3f6f86"), (.16, .2, .2, .1, "e0c27a", "c9a24a"), (.16, .3, .18, .08, "8fb0b8", "c9a24a"), (.42, .2, .22, .13, "6f97b0", "3a5f86"), (.42, .33, .2, .1, "e4cf96", "c9a24a"),  # noqa: E741
                             (-.5, .53, .14, .12, "c4342c", "e0b23a"), (-.33, .53, .12, .15, "3b7a5a", "e0b23a"), (-.12, .53, .22, .14, "3f7f6a", "a3342a"), (.32, .53, .18, .12, "c9482f", "e0b23a"), (.5, .53, .12, .1, "d9a03a", "8a3a2a")):
        o += mv(tin(w, .16, h, c, l), x, .02, z)
    return o


def trianglecushion():
    a, b, au, w, o = "Fabric#8a2438", "Fabric#2a2a50", "Fabric#d9862e", "Fabric#ecdcb4", []
    L, r = .62, .055
    rows = [(4, 0), (3, 1), (2, 2), (1, 3)]
    for k, j in rows:                                             # rolls stacked to a prism, seen from the end as triangles
        for i in range(k):
            y, z = (i - (k - 1) / 2) * r * 2, r + j * r * 1.72
            if 0 < i < k - 1 and j == 0 and not hd():
                continue
            seg = [(-L / 2, -.2, a), (-.2, -.175, au), (-.175, -.09, a), (-.09, -.075, au), (-.075, .075, b), (.075, .09, au), (.09, .175, a), (.175, .2, au), (.2, L / 2, a)]
            for x0, x1, m in seg:
                o.append(lat([(0, x0), (r * (.82 if x0 == -L / 2 else 1), x0), (r, x0 + .012), (r, x1 - .012), (r * (.82 if x1 == L / 2 else 1), x1), (0, x1)], m, 12).rot("Y", 90).move(0, y, z))
            if hd():
                o += [mv(poly([(-.022, 0), (0, .016), (.022, 0), (0, -.016)], .003, au if q % 2 else "Fabric#c94a4a"), x, y - r * cos(t) - .0, z + r * sin(t), rx=-math.degrees(t)) for q, x in enumerate((-.045, 0, .045)) for t in (0, .75, 1.5)]
            for e in (-1, 1):
                o.append(mv(poly([(-r * .75, -r * .5), (r * .75, -r * .5), (0, r * .75)], .006, w, 0), e * (L / 2 + .002), y, z, 90))
    return o


def rolledmat():
    s, r, o = "Straw#dcc084", "Fabric#b8283c", []
    W, L = .9, 1.5
    f = lambda u, v: ((u - .5) * W, -L * .5 + L * v, .006 + (.0025 * abs(sin(v * L * 60)) if hd() else 0))  # noqa: E731
    o += [g0.sheet(f, n(2, 40), n(4, 180), .005, s), *[bx(e * W / 2, 0, .002, .03, L, .01, r) for e in (-1, 1)], bx(0, -L / 2, .002, W + .03, .03, .01, r)]
    k = n(26, 90)
    P = lambda t: (.085 * (1 - .72 * t), 2 * PI * 3.2 * t)  # noqa: E731
    sp = [(L / 2 + P(i / k)[0] * sin(P(i / k)[1]) * 1, .09 - P(i / k)[0] * cos(P(i / k)[1])) for i in range(k + 1)]
    for x0, x1, m in ((-W / 2 - .014, -W / 2 + .016, r), (-W / 2 + .016, W / 2 - .016, s), (W / 2 - .016, W / 2 + .014, r)):
        o.append(g0.sheet(lambda u, v, x0=x0, x1=x1: (x0 + (x1 - x0) * u, *sp[round(v * k)]), 1, k, .006, m))
    return o


def bamboolamp():
    """Hangs from the ceiling at z = 0."""
    p = [(.225, -.62), (.222, -.52), (.2, -.42), (.15, -.34), (.07, -.3)]
    o = [rod([(0, 0, 0), (0, 0, -.22)], .005, RB), lat([(0, -.3), (.045, -.3), (.05, -.27), (.028, -.25), (.024, -.215), (0, -.21)], "PaintedMetal#5a4636", 12), G.sphere(.045, 12, 8, "PaintedMetal#ffdf9a*", 1.25).move(0, 0, -.41)]
    o += basket(p, "Straw#d9a24a*", 18, 7, .005, False) + [ring(.226, .012, "Straw#b5803e", -.615, 24), ring(.224, .008, "Straw#b5803e", -.57, 24), lat([(.2, -.47), (.21, -.47), (.225, -.59), (.215, -.59)], "Straw#e8b45a*", 20, True)]
    return o


def windowshutters():
    """Old shutters in their frame, back at y = 0, standing on the sill."""
    f, t = "Wood#7a4a34", PW + "5fa79a"
    o = [bx(s * .5, -.04, 0, .08, .09, 1.3, f, .004) for s in (-1, 1)] + [bx(0, -.04, z, 1.08, .09, .08, f, .004) for z in (0, 1.22)]
    for s in (-1, 1):
        x = s * .228
        o += [bx(x + e * .19, -.05, .09, .065, .035, 1.12, t, .003) for e in (-1, 1)] + [bx(x, -.05, z, .32, .035, .08, t, .003) for z in (.09, .55, 1.13)] + [bx(x, -.045, .17, .31, .012, .38, t), bx(x, -.054, .2, .24, .012, .32, t, .004)]
        k = n(7, 11)
        o += mv(sum([mv(bx(0, 0, 0, .32, .034, .007, t), 0, 0, .65 + .47 * i / k, rx=-38) for i in range(k)], []), x, -.05)
        o += [g for z in (.25, 1.0) for g in (cyl(.007, .07, s * .455, -.075, z, ST, 7),)] + [bx(s * .445, -.07, z, .05, .005, .03, ST) for z in (.27, 1.02)]
    return o + [bx(.0, -.075, .55, .012, .012, .12, ST), ring(.014, .003, ST, 0, 9, 4, "Y").move(.05, -.075, .6)]


# ---------------------------------------------------------------- 061-080 workshop and warehouse

def forklift():
    y, k, o = PM + "e2aa1c", PM + "26282a", []
    for a in (-1, 1):
        o += [g for yy, r, w in ((-.62, .3, .22), (.62, .25, .18)) for g in mv(hk.tyre(r, w, r * .58, n(0, 22), segs=n(16, 44)) + [lat([(0, -w * .3), (r * .3, -w * .32), (r * .34, -w * .1), (r * .6, -w * .35), (r * .6, w * .35), (r * .34, w * .1), (r * .3, w * .32), (0, w * .3)], y, 16).rot("Y", 90)], a * .46, yy, r)]
    sh = lambda pts, w, m, b=.03: G.prism([(yy, z) for yy, z in pts], w, b, 2, m).rot("Z", 90)  # noqa: E731
    o += [sh([(-.5, .28), (.95, .28), (1.0, .5), (.98, .85), (.8, .95), (.1, .95), (0, .62), (-.35, .6), (-.5, .5)], .72, y), sh([(.35, .36), (1.02, .36), (1.08, .55), (1.04, .88), (.9, .95), (.35, .95)], .96, y, .05), sh([(-.46, .55), (-.2, .55), (-.2, .95), (-.36, .98), (-.46, .9)], .74, k)]
    o += [bx(0, .1, .3, .94, .5, .06, k), bx(0, .42, .95, .5, .5, .1, k, .02), G.loft([[(x, yy, z) for x, _, yy in g0.superellipse(0, .38, w, d, 4, n(12, 28))] for z, w, d in ((1.04, .44, .44), (1.1, .5, .5), (1.16, .46, .46))], "Leather#1f1f20"), *mv(G.box(.46, .1, .46, .04, 2, "Leather#1f1f20", True), 0, .6, 1.14, rx=-8)]
    for a in (-1, 1):                                            # overhead guard
        o += [rod([(a * .4, -.38, .9), (a * .42, -.16, 1.9), (a * .42, -.05, 2.03), (a * .42, .75, 2.03), (a * .42, .92, 1.9), (a * .44, 1.0, .9)], .032, k, 7)]
    o += [bx(0, -.08 + .17 * i, 2.02, .84, .035, .03, k) for i in range(6)] + [cyl(.045, .08, .3, .85, 2.05, PL + "ff7a1a*", 12), cyl(.05, .02, .3, .85, 2.04, k, 12)]
    o += [rod([(0, -.28, .95), (0, -.12, 1.25)], .02, k), *mv([ring(.15, .013, RB, 0, 20, 5), cyl(.03, .02, z=-.01, m=k), *[rod([(0, 0, 0), (.15 * cos(t), .15 * sin(t), 0)], .009, k) for t in (.5, 2.6, 4.7)]], 0, -.1, 1.27, rx=30)] + [rod([(.2 + .05 * i, -.28, .95), (.21 + .05 * i, -.24, 1.15)], .008, ST, 5) for i in range(3)]
    # mast, chains, carriage, load guard and forks
    for a in (-1, 1):
        o += [bx(a * .33, -.82, .1, .07, .12, 1.95, k), bx(a * .25, -.8, .16, .05, .09, 1.95, "Steel#4a4c4e"), cyl(.035, 1.5, a * .15, -.78, .2, k, 10), cyl(.022, .4, a * .15, -.78, 1.6, ST, 8), bx(a * .08, -.86, .3, .025, .012, 1.6, "Steel#77706a")]
        o += [bx(a * .24, -.93, .1, .1, .045, .62, "Steel#6a625a", .006), g0.loft([[(a * .24 + w * e, -.91 - q, z + h * f) for e, f in ((-1, 0), (1, 0), (1, 1), (-1, 1))] for q, w, z, h in ((0, .05, .06, .045), (.6, .05, .06, .04), (1.0, .045, .06, .022), (1.08, .03, .06, .01))], "Steel#6a625a")]
    o += [bx(0, -.82, z, .74, .1, .09, k) for z in (.12, 1.1, 1.96)] + [bx(0, -.9, z, .95, .04, .09, k) for z in (.2, .55)] + [bx(0, -.9, z, .95, .03, .035, k) for z in (.72, 1.12)] + [bx(-.46 + .92 * i / 8, -.9, .2, .025, .025, .95, k) for i in range(9)]
    return o + ([bx(a * .49, .72, .55 + .05 * i, .01, .25, .02, k) for a in (-1, 1) for i in range(4)] + mv(text("25", .16, k), .0, 1.075, .68, 180) + bolts([(a * .33, -.82, 2.05) for a in (-1, 1)], .014) if hd() else [])


def palletjack():
    r, k, o = PM + "d2521f", PM + "24272a", []
    for a in (-1, 1):
        o += [G.loft([[(a * .19 + x, y, z + .075) for x, _, z in g0.superellipse(0, 0, w, h, 8, n(8, 20))] for y, w, h in ((-.8, .1, .03), (-.76, .15, .05), (-.6, .16, .055), (.3, .16, .06))], r), bx(a * .19, -.6, .101, .07, .13, .003, PL + "141414")]
        o += [g for y in (-.64, -.56) for g in mv(wheel(.04, .07, PL + "2a2826"), a * .19, y, .04)] + mv(wheel(.085, .045, RB), a * .07, .52, .085)
    o += [bx(0, .3, .05, .54, .12, .1, r, .01), g0.loft([[(-w, y0, z), (w, y0, z), (w, y1, z), (-w, y1, z)] for z, w, y0, y1 in ((.13, .24, .24, .42), (.2, .2, .27, .43), (.42, .09, .36, .45), (.44, .08, .38, .45))], r)]
    o += [cyl(.035, .3, 0, .52, .1, "Steel", 12), cyl(.05, .06, 0, .52, .17, k, 12), bx(0, .5, .36, .12, .12, .08, k, .01), rod([(0, .53, .4), (0, .62, 1.02)], .022, k, 8), rod([(0, .62, 1.0), (.09, .63, 1.1), (.13, .64, 1.2), (.09, .65, 1.26), (-.09, .65, 1.26), (-.13, .64, 1.2), (-.09, .63, 1.1)], .014, k, 7, True), rod([(.03, .62, 1.12), (.03, .635, 1.2)], .006, ST)]
    return o


def pallet():
    w, o = "Wood#b88a5a", []
    o += [bx(-.6 + .15 / 2 + i * (1.05 / 6), 0, .117, .12, 1.0, .022, w, .002) for i in range(7)] + [bx(0, y, .095, 1.2, .1, .022, w, .002) for y in (-.45, 0, .45)]
    o += [bx(x, y, .022, .12, .1, .073, w, .003) for x in (-.54, 0, .54) for y in (-.45, 0, .45)] + [bx(x, 0, 0, .12, 1.0, .022, w, .002) for x in (-.54, 0, .54)]
    return o + ([cyl(.004, .002, -.6 + .075 + i * .175 + e * .03, y, .139, ST, 6) for i in range(7) for y in (-.45, 0, .45) for e in (-1, 1)] if hd() else [])


def crate():
    w, d, m, o, s = "Wood#a87a4a", "Wood#c09a68", "Steel#4a4c4e", [bx(0, 0, .06, .84, .84, .8, "Wood#8a5f38")], .9
    o += [bx(x, 0, 0, .12, .84, .06, w) for x in (-.33, 0, .33)]
    faces = [(0, "Z", 0), (0, "Z", 90), (0, "Z", 180), (0, "Z", 270)]
    for _, _, r in faces:
        q = [bx(-.42 + .84 * (i + .5) / 8, -.425, .08, .098, .012, .78, w, .002) for i in range(8)] if hd() else []
        q += [bx(0, -.437, z, s, .025, .095, d, .003) for z in (.05, .78)] + [bx(e * .4, -.437, .05, .095, .025, .82, d, .003) for e in (-1, 1)]
        q += [mv(bx(0, 0, 0, .09, .022, .92, d, .003), -.32, -.436, .14, ry=0) for _ in ()] + mv(G.box(.95, .022, .09, .003, 1, d), 0, -.436, .46, ry=-46)
        for e in (-1, 1):
            for z in (.05, .775):
                q += [bx(e * .4, -.452, z, .11, .004, .1, m, .001)] + [cyl(.008, .006, e * .4 + a * .03, -.458, z + .05 + b * .03, ST, 6, ax="Y") for a in (-1, 1) for b in ((-1, 1) if hd() else (0,))]
        o += mv(q, r=r)
    return o + [bx(-.42 + .84 * (i + .5) / 6, 0, .86, .132, .88, .02, w, .002) for i in range(6)] + [bx(0, e * .4, .875, .9, .095, .025, d, .003) for e in (-1, 1)] + [bx(e * .4, 0, .875, .095, .72, .025, d, .003) for e in (-1, 1)] + [bx(a * .4, b * .4, .897, .11, .11, .004, m) for a in (-1, 1) for b in (-1, 1)]


def drum(c="2456a0"):
    m, R = PM + c, .29
    p = [(0, .02), (R - .015, .02), (R - .005, 0), (R + .006, .004), (R, .03), (R, .28), (R + .012, .295), (R, .31), (R, .57), (R + .012, .585), (R, .6), (R, .85), (R + .006, .876), (R - .005, .88), (R - .015, .86), (0, .86)]
    return [lat(p, m, 24), cyl(.035, .02, .17, .05, .86, BRASS, n(8, 12)), cyl(.022, .02, -.18, -.06, .86, BRASS, n(8, 12))] + ([bx(0, 0, .88, .05, .008, .006, BRASS).move(.17, .05), ring(.2, .004, m, .86, 30)] if hd() else [])


def ibctank():
    w, s, k, o = PL + "eceae0", "Steel#a9b0b3", PL + "2a2c2e", []
    q = lambda z, a, b: [(x, y, z) for x, _, y in g0.superellipse(0, 0, a, b, 9, n(18, 44))]  # noqa: E731
    o += [g0.loft([q(.15, .88, 1.06), q(.18, .94, 1.12), q(1.06, .94, 1.12), q(1.1, .88, 1.06)], w), cyl(.09, .05, z=1.09, m=PL + "c4231f", s=16), cyl(.1, .02, z=1.09, m=w, s=16)]
    o += [bx(0, y, .1, 1.0, .1, .04, k) for y in (-.53, 0, .53)] + [bx(x, y, 0, .14, .14, .1, k, .006) for x in (-.42, 0, .42) for y in (-.52, 0, .52)] + [bx(0, 0, .125, 1.0, 1.18, .025, k)]
    P = [(-.49, -.58), (.49, -.58), (.49, .58), (-.49, .58)]
    o += [rod([(x, y, z) for x, y in P], .012, s, n(4, 7), True) for z in (.17, .38, .59, .8, 1.0, 1.13)]
    o += [rod([(x + .012 * (x > .48) - .012 * (x < -.48), y - .012 * (y < -.5) + .012 * (y > .5), z) for z in (.15, 1.13)], .011, s, n(4, 7)) for x, y in [(-.49 + .98 * i / 5, e * .58) for i in range(6) for e in (-1, 1)] + [(e * .49, -.58 + 1.16 * i / 6) for i in range(1, 6) for e in (-1, 1)]]
    o += [rod([(x, -.58, 1.13), (x, .58, 1.13)], .011, s, n(4, 7)) for x in (-.22, .22)]
    return o + [cyl(.045, .1, 0, -.64, .24, w, 14, ax="Y"), cyl(.055, .03, 0, -.67, .24, w, 14, ax="Y"), cyl(.016, .05, 0, -.61, .28, PL + "2456a8", 8), bx(.03, -.61, .33, .13, .025, .018, PL + "2456a8", .004), bx(.3, -.6, .62, .22, .004, .16, "Steel#d5d8d8")]


def cabledrum():
    w, k, o = "Wood#b5854e", RB, []
    for e in (-1, 1):
        o += [cyl(.45, .045, e * .26 - .0225, 0, .45, w, 28, ax="X"), cyl(.1, .008, e * .285 - .004, 0, .45, "Steel#8a8580", 16, ax="X"), cyl(.05, .012, e * .288 - .006, 0, .45, PL + "141414", 14, ax="X")]
        o += [cyl(.014, .014, e * .29 - .007, .17 * cos(a), .45 + .17 * sin(a), ST, 6, ax="X") for a in np.arange(6) * PI / 3] + [bx(e * .284, y, .45 - .43 * math.sqrt(1 - (y / .45) ** 2), .0015, .005, .86 * math.sqrt(1 - (y / .45) ** 2), "Wood#5a3a20") for y in np.linspace(-.36, .36, 9)]
    o += [cyl(.3, .47, -.235, 0, .45, k, 24, ax="X")]
    return o + [ring(.305, .012, k, 0, 28, 5, "X").move(-.225 + .45 * i / n(9, 19), 0, .45) for i in range(n(10, 20))]


def bigtyre():
    r, w, o = .55, .34, []
    o += mv([lat([(.3, -.13), (.33, -.16), (.42, -.175), (.5, -.165), (.525, -.13), (.53, 0), (.525, .13), (.5, .165), (.42, .175), (.33, .16), (.3, .13), (.32, .1), (.36, .13), (.46, .13), (.48, 0), (.46, -.13), (.36, -.13), (.32, -.1)], RB, 32, True).rot("Y", 90)], 0, 0, r)
    k = n(16, 22)
    for i in range(k):
        for s in (-1, 1):
            a = 360 / k * (i + (.5 if s > 0 else 0))
            q = [G.box(.12, .1, .05, .008, 1, RB).rot("Z", 25 * s).move(s * .075, 0, .53), G.box(.05, .085, .07, .008, 1, RB).move(s * .155, 0, .505)]
            o += [g.rot("X", a).move(0, 0, r) for g in q]
    return o + ([ring(R, .003, RB, 0, 40, 5, "X").move(e * .176, 0, r) for R in (.36, .44) for e in (-1, 1)] if hd() else [])


def toolcabinet():
    r, o = PM + "c4231f", []
    o += [bx(0, .01, .14, .7, .42, .78, r, .006), bx(0, 0, .92, .74, .46, .03, r, .006), bx(0, 0, .945, .68, .4, .006, RB)]
    z = .16
    for h in (.2, .12, .12, .1, .09, .08):
        o += [bx(0, -.208, z, .64, .02, h - .012, r, .003), bx(0, -.226, z + h - .035, .6, .018, .016, "Steel#dfe2e2", .003)]
        z += h
    o += [cyl(.012, .01, 0, -.222, .905, ST, 10, ax="Y"), rod([(-.37, -.14, .84), (-.43, -.14, .84), (-.43, .16, .84), (-.37, .16, .84)], .013, "Steel#dfe2e2", 7)]
    return o + [g for a in (-1, 1) for b in (-1, 1) for g in caster(.05, a * .29, b * .16, .14, 30 * a)]


def workbench():
    w, d, o = "Wood#a87a44", "Wood#8f6236", []
    o += [bx(0, -.26 + .13 * i, .78, 1.6, .125, .08, w, .005) for i in range(5)] + [bx(0, e * .26, .66, 1.44, .05, .12, d, .004) for e in (-1, 1)] + [bx(e * .7, 0, .66, .05, .5, .12, d, .004) for e in (-1, 1)]
    o += [bx(a * .68, b * .25, 0, .1, .1, .78, d, .005) for a in (-1, 1) for b in (-1, 1)] + [bx(0, e * .25, .2, 1.3, .045, .09, d, .004) for e in (-1, 1)] + [bx(-.56 + .16 * i, 0, .29, .15, .56, .025, w, .003) for i in range(8)]
    return o + [cyl(.014, .012, a * .68 + e * .025, -.31, z, ST, 6, ax="Y") for a in (-1, 1) for e, z in ((-1, .69), (1, .75))] + [cyl(.014, .012, a * .68, -.31, .245, ST, 6, ax="Y") for a in (-1, 1)]


def drillpress():
    """Bench drill, base on the bench top."""
    m, s, k, o = PM + "3f6f5f", "Steel#a9adad", PM + "24272a", []
    o += [bx(0, .02, 0, .3, .42, .045, m, .01), bx(0, -.06, .045, .24, .2, .015, "Steel#77706a", .003), cyl(.06, .05, 0, .14, .045, m, 16), cyl(.032, .75, 0, .14, .05, s, 16)]
    o += [bx(0, -.06, .3, .24, .22, .025, "Steel#77706a", .004), bx(0, .06, .27, .06, .16, .04, m, .008), cyl(.05, .08, 0, .14, .25, m, 14)] + [bx(x, -.06, .3255, .012, .14, .001, PL + "141414") for x in (-.06, .06)]
    o += [G.loft([[(x, y, z) for x, _, z in g0.superellipse(0, zc, w, h, 5, n(14, 34))] for y, w, h, zc in ((-.17, .14, .16, .76), (-.15, .17, .2, .76), (.1, .17, .2, .76), (.2, .14, .18, .76), (.22, .1, .14, .76))], m), G.loft([[(x, y, z) for x, _, z in g0.superellipse(0, zc, w, h, 5, n(14, 34))] for y, w, h, zc in ((-.19, .16, .05, .885), (-.17, .2, .075, .885), (.24, .2, .075, .885), (.26, .16, .05, .885))], m)]
    o += [cyl(.035, .06, 0, -.09, .6, m, 14), cyl(.018, .06, 0, -.09, .55, s, 12), cyl(.022, .04, 0, -.09, .515, k, 12, .024), cyl(.004, .08, 0, -.09, .435, s, 6)] + [cyl(.055, .16, .0, .26, .68, m, 14)]
    o += [cyl(.03, .05, .085, -.09, .72, s, 12, ax="X")] + [g for a in (.4, 2.5, 4.6) for g in (rod([(.12, -.09, .72), (.13, -.09 + .16 * cos(a), .72 + .16 * sin(a))], .006, s, 6), G.sphere(.013, 9, 6, k).move(.13, -.09 + .16 * cos(a), .72 + .16 * sin(a)))]
    return o + [bx(-.055, -.178, .74, .05, .012, .08, k, .003), bx(-.055, -.186, .782, .03, .008, .026, PL + "2f9a4a", .002), bx(-.055, -.186, .748, .03, .008, .026, PL + "d9341c", .002)] + ([bx(.0, .26 + .057 * cos(a), .7, .004, .004, .12, m).move(.057 * sin(a), 0, 0) for a in np.arange(14) * 2 * PI / 14] if hd() else [])


def compressor():
    y, s, k, o = PM + "dba21c", "Steel#8d9194", PM + "24272a", []
    o += mv([lat([(0, -.55), (.1, -.545), (.17, -.51), (.2, -.45), (.205, -.44), (.205, .44), (.2, .45), (.17, .51), (.1, .545), (0, .55)], y, 24).rot("Y", 90)], 0, 0, .34)
    o += [bx(.06, 0, .54, .7, .24, .02, y), *[bx(x, e * .1, .5, .05, .02, .06, y) for x in (-.24, .36) for e in (-1, 1)], ring(.206, .003, y, 0, 26, 4, "X").move(-.44, 0, .34), ring(.206, .003, y, 0, 26, 4, "X").move(.44, 0, .34)]
    o += [bx(-.12, 0, .56, .16, .16, .12, "Steel#b9bdbd", .02), bx(-.12, 0, .68, .13, .13, .15, s, .01), *[bx(-.12, 0, .69 + .15 * i / n(6, 11), .17, .17, .008, s) for i in range(n(6, 11))], bx(-.12, 0, .83, .15, .15, .04, k, .01), cyl(.04, .06, -.12, -.06, .87, k, 12)]
    o += [cyl(.09, .26, .16, -.02, .66, k, 16, ax="X"), *[bx(.29, -.02 + .092 * cos(a), .66 + .092 * sin(a) - .004, .22, .008, .008, k) for a in np.arange(n(8, 16)) * 2 * PI / n(8, 16)], bx(.3, -.12, .7, .1, .05, .07, k, .006), bx(.28, 0, .56, .16, .14, .02, k)]
    # belt guard of wire mesh behind the pump
    o += [rod([(-.22, .15, .62), (-.22, .15, .84), (-.12, .15, .92), (.2, .15, .84), (.3, .15, .74), (.3, .15, .6)], .008, k), *[rod([(-.21 + .5 * i / n(8, 20), .15, .6), (-.21 + .5 * i / n(8, 20), .15, .9 - .16 * max(0, i / n(8, 20) - .2))], .002, k, 3) for i in range(n(8, 20) + 1)], *[rod([(-.22, .15, .62 + .05 * i), (.29 if i < 4 else .1, .15, .62 + .05 * i)], .002, k, 3) for i in range(6)], ring(.11, .01, "Steel", 0, 18, 4, "Y").move(-.12, .12, .74)]
    o += [rod([(-.12, -.06, .9), (-.3, -.1, .88), (-.38, -.08, .7), (-.38, 0, .54)], .008, "Gold#d9a05a"), rod([(-.4, -.04, .52), (-.4, -.04, .66)], .01, s), cyl(.03, .018, -.4, -.075, .68, s, 14, ax="Y"), cyl(.025, .003, -.4, -.078, .68, PM + "f2f0e4", 14, ax="Y"), cyl(.03, .018, -.32, -.075, .62, s, 14, ax="Y"), cyl(.025, .003, -.32, -.078, .62, PM + "f2f0e4", 14, ax="Y"), bx(-.4, 0, .66, .05, .06, .1, PL + "c4231f", .006)]
    for e in (-1, 1):
        o += mv(hk.tyre(.13, .055, .08, n(0, 20), segs=n(14, 36)) + [lat([(0, -.018), (.03, -.02), (.035, -.008), (.08, -.014), (.08, .014), (.035, .008), (.03, .02), (0, .018)], "Steel#b9bdbd", 14).rot("Y", 90)], 0, 0, 0, 90) and mv(hk.tyre(.13, .055, .08, n(0, 20), segs=n(14, 36)) + [lat([(0, -.02), (.08, -.016), (.08, .016), (0, .02)], "Steel#b9bdbd", 14).rot("Y", 90)], .36, e * .22, .13, 90)
        o += [rod([(-.36, e * .06, .16), (-.38, e * .14, .02)], .014, y, 6), cyl(.025, .03, -.38, e * .14, 0, RB, 9), rod([(.42, e * .13, .46), (.6, e * .13, .62), (.66, e * .13, .88)], .013, y, 7)]
    return o + [rod([(.66, -.13, .88), (.7, -.12, .92), (.7, .12, .92), (.66, .13, .88)], .015, y, 7), cyl(.012, .46, .36, -.23, .13, ST, 7, ax="Y")]


def vise():
    m, s, o = PM + "2f6f4f", "Steel#a9a39a", []
    o += [cyl(.09, .025, 0, 0, 0, m, 20), *[g for a in (.5, 2.6, 4.7) for g in (cyl(.03, .02, .1 * cos(a), .1 * sin(a), 0, m, 10), cyl(.01, .012, .1 * cos(a), .1 * sin(a), .02, s, 6))], cyl(.07, .02, 0, 0, .025, m, 18)]
    pr = lambda pts, w, b=.008: G.prism(pts, w, b, 2, m).rot("Z", 90)  # noqa: E731
    o += [pr([(-.05, .04), (.055, .04), (.05, .09), (.17, .1), (.17, .15), (.03, .155), (.02, .185), (-.03, .185), (-.035, .1)], .1), pr([(-.16, .09), (-.06, .09), (-.055, .185), (-.1, .188), (-.15, .165), (-.17, .13)], .11, .012), bx(0, -.06, .1, .06, .16, .045, m, .004)]
    o += [bx(0, y, .16, .13, .016, .036, "Steel#6a645e", .002) for y in (-.057, -.036)] + [bx(0, y, .188, .11, .04, .006, s, .002) for y in (-.08, .0)] + ([bx(-.06 + .01 * i, -.0485, .162, .002, .002, .032, PL + "2a2826") for i in range(13)] if hd() else [])
    o += [cyl(.012, .1, 0, -.27, .125, s, 10, ax="Y"), cyl(.02, .04, 0, -.24, .125, s, 14, ax="Y")] + mv([cyl(.008, .24, -.12, 0, 0, s, 9, ax="X"), *[G.sphere(.016, 12, 8, s).move(e * .125, 0, 0) for e in (-1, 1)]], 0, -.225, .125, ry=50)
    return o


def cordlessdrill():
    b, k, r, o = PL + "2f4f7a", PL + "202224", PL + "d9341c", []
    se = lambda y, w, h, z: [(x, y, zz) for x, _, zz in g0.superellipse(0, z, w, h, 3.2, n(14, 32))]  # noqa: E731
    o += [g0.loft([se(-.045, .05, .055, .2), se(-.04, .056, .06, .2), se(.04, .06, .066, .2), se(.09, .058, .064, .2), se(.1, .045, .05, .2)], b)]
    o += mv([cyl(.026, .03, m=k, s=18), cyl(.027, .008, z=.03, m=PL + "3a3d40", s=18), cyl(.022, .035, z=.038, m=k, s=16), cyl(.02, .02, z=.073, m=k, s=16, rt=.01), cyl(.009, .012, z=.093, m=ST, s=8), cyl(.003, .04, z=.1, m=ST, s=6)], 0, -.045, .2, rx=90)
    o += [g0.loft([[(x, y + yc, z) for x, _, y in g0.superellipse(0, 0, w, d, 3, n(12, 28))] for z, w, d, yc in ((.055, .034, .046, .062), (.1, .036, .044, .055), (.15, .036, .045, .046), (.18, .042, .06, .04))], k)]
    o += [bx(0, .05, 0, .075, .12, .04, k, .008), bx(0, .05, .038, .07, .11, .022, b, .006), bx(0, -.012, .024, .045, .004, .02, r, .001), bx(0, .012, .15, .014, .02, .03, r, .003), bx(0, .0, .232, .02, .04, .006, r, .002), bx(0, .01, .172, .05, .012, .008, r)]
    return o + ([bx(e * .029, .06 + .008 * i, .185, .003, .004, .03, k) for e in (-1, 1) for i in range(5)] + [ring(.0265, .0008, k, 0, 20, 4, "Y").move(0, -.05 - .004 * i, .2) for i in range(6)] if hd() else [])


def stepladder():
    a, b, o = "Steel#d5d8d8", PL + "2456a8", []
    H = 1.5
    for s in (-1, 1):
        o += [g0.loft([[(s * (.26 - .1 * z / H) + x, -.42 * (1 - z / H) - .02 + y, z) for x, y in ((-.012, -.035), (.012, -.035), (.012, .035), (-.012, .035))] for z in (0, H)], a), g0.loft([[(s * (.25 - .1 * z / H) + x, .42 * (1 - z / H) + .06 + y, z) for x, y in ((-.01, -.02), (.01, -.02), (.01, .02), (-.01, .02))] for z in (0, H)], a)]
        o += [bx(s * .26, -.44, 0, .04, .09, .05, b, .006), bx(s * .25, .48, 0, .036, .06, .05, b, .006), rod([(s * .222, -.28, .55), (s * .215, .31, .55)], .005, a)]
    for i in range(1, 5):
        z = i * .29
        w = 2 * (.26 - .1 * z / H)
        o += [bx(0, -.42 * (1 - z / H) - .02, z, w, .085, .022, a, .003)] + ([bx(0, -.42 * (1 - z / H) - .05 + .012 * k, z + .022, w * .96, .004, .002, a) for k in range(6)] if hd() else [])
        if i in (1, 3):
            o += [rod([(-.25 + .1 * z / H, .42 * (1 - z / H) + .06, z), (.25 - .1 * z / H, .42 * (1 - z / H) + .06, z)], .009, a)]
    return o + [bx(0, .02, H - .01, .36, .2, .03, a, .005), *[bx(s * .17, .02, H - .03, .05, .21, .06, b, .008) for s in (-1, 1)]]


def hardhat():
    y, o = PL + "f0b81c", []
    def sh(u, v):
        a, t = 2 * PI * u, v * PI / 2
        return .108 * cos(a) * cos(t) ** .8, .137 * sin(a) * cos(t) ** .8, .02 + .14 * sin(t) ** .95
    k = n(20, 48)
    o += [g0.sheet(sh, k, n(6, 14), .003, y), lat([(.1, .02), (.128, .014), (.128, .018), (.1, .026)], y, k, True).scale(1, 1.24, 1)]
    o += [g0.sheet(lambda u, v: ((.1 + .035 * v) * cos(PI * (1.18 + .64 * u)), (.125 + .075 * v * sin(PI * u) ** .5) * sin(PI * (1.18 + .64 * u)), .022 - .012 * v), n(8, 20), n(2, 5), .003, y)]
    o += [rod([(x * abs(cos(t)) ** .1, .137 * cos(t), .022 + .144 * sin(t) * (1 - 25 * x * x)) for t in np.linspace(.25, PI - .25, n(8, 20))], .009 if not x else .005, y, 5, sec=[(-.013, -.003), (.013, -.003), (.009, .005), (-.009, .005)]) for x in (0, -.04, .04)]
    return o + [bx(s * .112, .02, .03, .012, .035, .02, y, .003) for s in (-1, 1)] + [ring(.1, .006, PL + "2a2826", .018, 20).scale(1, 1.22, 1)]


def trolleyjack():
    r, k, o = PM + "b8231f", PM + "24272a", []
    for s in (-1, 1):
        o += [G.prism([(-.3, .05), (.24, .04), (.3, .08), (.3, .16), (.18, .17), (-.05, .13), (-.3, .1)], .012, .002, 1, r).rot("Z", 90).move(s * .09, 0, 0), *mv(wheel(.05, .04, "Steel#5a5651", ST), s * .12, -.28, .05), *caster(.035, s * .12, .26, .095, 0)]
        o += [cyl(.012, .012, s * .1 - .006, y, z, ST, 6, ax="X") for y, z in ((-.18, .09), (.0, .1), (.2, .12))]
    o += [bx(0, .24, .09, .3, .1, .014, r), g0.loft([[(x, y, z) for x, z in ((-w, z0), (w, z0), (w, z1), (-w, z1))] for y, w, z0, z1 in ((-.3, .05, .1, .14), (-.1, .06, .1, .16), (.12, .05, .07, .15))], r), cyl(.05, .02, 0, -.29, .14, k, 14), cyl(.055, .02, 0, -.29, .16, RB, n(8, 16)), cyl(.04, .24, 0, -.02, .09, ST, 12, ax="Y"), bx(0, -.02, .165, .08, .1, .003, PM + "e8d49a")]
    o += [bx(0, .2, .14, .09, .08, .07, r, .01), rod([(0, .22, .18), (0, .36, .4)], .02, r, 8), rod([(0, .36, .4), (0, .58, .76)], .014, k, 8), rod([(0, .55, .71), (0, .64, .86)], .02, RB, 8)]
    return o


def generator():
    r, k, s, o = PM + "b8231f", PM + "24272a", "Steel#8d9194", []
    W, D, H = .3, .21, .5
    for y in (-D, D):
        o.append(rod([(-W, y, .06), (-W, y, H - .06), (-W + .06, y, H), (W - .06, y, H), (W, y, H - .06), (W, y, .06), (W - .05, y, .02), (-W + .05, y, .02)], .015, k, 8, True))
    o += [rod([(x, -D, z), (x, D, z)], .014, k, 7) for x, z in ((-W, H - .08), (W, H - .08), (-W, .08), (W, .08), (-.15, .025), (.15, .025))]
    q = lambda z, a, b: [(x, y, z) for x, _, y in g0.superellipse(0, 0, a, b, 6, n(16, 40))]  # noqa: E731
    o += [g0.loft([q(.33, .46, .34), q(.35, .52, .39), q(.42, .52, .39), q(.45, .44, .33), q(.46, .36, .26)], r), cyl(.04, .025, .02, 0, .455, k, 14), bx(.12, -.05, .06, .3, .26, .26, k, .01), bx(.12, -.192, .16, .32, .02, .15, k, .004)]
    o += [*[g for x in (.13, .22) for g in (cyl(.032, .012, x, -.212, .25, PL + "2f7fd0", 16, ax="Y"), cyl(.024, .003, x, -.215, .25, PL + "1c5a9a", 14, ax="Y"), *[cyl(.004, .002, x + e * .009, -.216, .25, PL + "101010", 6, ax="Y") for e in (-1, 1)])], bx(.02, -.206, .22, .03, .008, .04, PL + "c4231f", .002), cyl(.016, .006, .05, -.208, .19, ST, 10, ax="Y"), bx(.17, -.204, .175, .16, .004, .02, "Steel#d5d8d8")]
    o += [cyl(.1, .12, -.16, -.17, .17, s, 18, ax="Y"), cyl(.095, .03, -.16, -.2, .17, r, 20, ax="Y"), *[mv(bx(0, 0, .03, .008, .004, .05, PL + "2a2826"), -.16, -.202, .17, ry=a) for a in range(0, 360, n(45, 20))], cyl(.025, .01, -.16, -.21, .17, k, 12, ax="Y"), bx(-.17, .02, .24, .12, .2, .08, s, .01), bx(-.24, -.12, .22, .06, .1, .12, k, .01)]
    return o + ([bx(-.17, .02, .245 + .012 * i, .16, .22, .004, s) for i in range(7)] if hd() else [])


def wheelbarrow():
    m, k, o = PM + "d2621f", "Steel#5a4a42", []
    q = lambda z, w, y0, y1: [(-w, y0, z), (w, y0, z), (w, y1, z), (-w, y1, z)]  # noqa: E731
    def tray(u, v):
        a = 2 * PI * u
        c, s = cos(a), sin(a)
        e = lambda t: math.copysign(abs(t) ** .35, t)  # noqa: E731
        w, l0 = .17 + .17 * v, .22 + .24 * v
        return w * e(c), .02 - .06 * v + l0 * e(s) * (1.1 if s < 0 else .9), .34 + .27 * v + .05 * v * (s < 0) * abs(s)
    g = g0.sheet(tray, n(24, 60), n(3, 8), .006, m)
    g.smooth = 50
    o += [g, bx(0, .02, .335, .32, .4, .01, m), g0.sweep([tuple(np.array(tray(i / n(24, 60), 1.0)) + (0, 0, .004)) for i in range(n(24, 60))], .011, n(4, 7), m, None, True)]
    o += mv(hk.tyre(.19, .09, .1, n(0, 22), segs=n(16, 44)) + [lat([(0, -.03), (.03, -.032), (.04, -.01), (.1, -.022), (.1, .022), (.04, .01), (.03, .032), (0, .03)], PM + "b8231f", 16).rot("Y", 90)], 0, -.46, .19)
    for s in (-1, 1):
        o += [rod([(s * .06, -.46, .19), (s * .12, -.2, .31), (s * .21, .2, .35), (s * .27, .55, .55), (s * .28, .78, .66)], .016, k, 7), rod([(s * .28, .72, .635), (s * .285, .88, .7)], .021, RB, 8), rod([(s * .2, .16, .34), (s * .22, .3, .02), (s * .2, .36, .0), (s * .22, .46, .46)], .014, k, 7), rod([(s * .06, -.46, .19), (s * .1, -.3, .42)], .009, k, 5)]
    return o + [rod([(-.21, .3, .12), (.21, .3, .12)], .01, k), cyl(.012, .15, -.075, -.46, .19, ST, 8, ax="X")]


def extinguisher():
    r, k, s, o = PM + "c4201c", PL + "202224", "Steel#cfd3d4", []
    o += [lat([(0, 0), (.07, 0), (.075, .01), (.075, .4), (.068, .44), (.04, .475), (.025, .485), (.025, .5), (0, .5)], r, 22), cyl(.022, .03, z=.498, m=s, s=12), bx(0, 0, .525, .03, .06, .03, s, .004)]
    o += [mv(bx(0, 0, 0, .022, .15, .008, r, .002), 0, -.07, .55, rx=8), mv(bx(0, 0, 0, .022, .16, .008, r, .002), 0, -.075, .575, rx=-14), cyl(.018, .014, .022, 0, .535, s, 12, ax="X"), cyl(.014, .002, .036, 0, .535, PM + "f2f0e4", 12, ax="X"), ring(.012, .002, ST, 0, 9, 4, "X").move(-.02, -.02, .55)]
    o += [rod([(0, .02, .54), (0, .08, .56), (0, .12, .5), (0, .125, .36), (0, .115, .22), (0, .11, .16)], .012, k, 8), cyl(.014, .1, 0, .11, .07, k, 10, .02), lat([(.0755, .24), (.079, .24), (.079, .262), (.0755, .262)], s, 22, True)]
    f = lambda z: .0755  # noqa: E731
    lb = [bx(-.04 + .02 * i, 0, .29, .021, .0012, .12, PM + "f0ece0") for i in range(5)] + [bx(-.03 + .02 * i, -.0008, .375, .018, .001, .025, PM + "c4201c") for i in range(4)] + [bx(0, -.0008, .3 + .015 * i, .07, .0008, .004, PL + "4a4a4a") for i in range(n(2, 4))]
    return o + wrap(lb, f)


# ---------------------------------------------------------------- 081-100 camp and river

def tent():
    g_, y, k, o = "Fabric#5b6b3f", "Fabric#d9942e", "Fabric#2a2c30", []
    A, H = 1.15, 1.25
    def dome(a, t):
        """Point over the square floor: a = angle, t = 0 ground .. 1 top."""
        c, s = cos(a), sin(a)
        q = max(abs(c), abs(s))
        r = (1 - t ** 2.1) * (1 / q) ** (1 - .75 * t)
        return A * r * c * .98, A * r * s * .98, H * sin(PI / 2 * t ** .9)
    f0 = -PI / 2
    def door(a, t):
        return abs((a - f0 + PI) % (2 * PI) - PI) < .5 * (1 - t / .74)
    def skin(a0, a1, t0, t1, m, nu, nv, off=0., cut=True):
        V, F, U = [], [], []
        for j in range(nv + 1):
            t = t0 + (t1 - t0) * j / nv
            for i in range(nu + 1):
                e = 0 if not cut else .5 * max(0, 1 - t / .74)
                a = a0 + e + (a1 - a0 - 2 * e) * i / nu
                p = np.array(dome(a, t))
                p *= 1 + off
                V.append((p[0] + (.0 if not hd() else .006 * sin(t * 40 + a * 9)), p[1], p[2]))
                U.append((a * A, t * H))
        for j in range(nv):
            for i in range(nu):
                b = j * (nu + 1) + i
                F.append((b, b + 1, b + nu + 2, b + nu + 1))
        return ultra.mesh(V, F, [[U[i] for i in f] for f in F], m, smooth=60)
    nu = n(28, 96)
    o += [skin(f0, f0 + 2 * PI, .16, 1, g_, nu, n(7, 24)), skin(f0, f0 + 2 * PI, .03, .16, y, nu, n(1, 3)), skin(f0, f0 + 2 * PI, 0, .05, k, nu, 1, .004), skin(f0, f0 + 2 * PI, .16, .99, "Fabric#4a5636", n(16, 48), n(5, 14), -.02)]
    o += [bx(0, 0, .005, 2 * A * .96, 2 * A * .96, .012, k)]
    for s in (-1, 1):                                             # rolled-back door flaps and poles
        o.append(g0.sheet(lambda u, v, s=s: tuple(np.array(dome(f0 + s * (.5 * (1 - .72 * v / .74) + .03 - .14 * u * (1 - v)), .02 + .7 * v)) * (1.012 + .02 * sin(u * PI))), n(3, 8), n(5, 16), .006, y))
        o.append(rod([tuple(np.array(dome(f0 + s * .52 * (1 - t / .74), t)) * 1.01) for t in np.linspace(0, .73, n(6, 16))], .012, PL + "3a3d30", 4))
    for q in range(4):
        a = PI / 4 + q * PI / 2
        o += [rod([tuple(np.array(dome(a, t)) * 1.015) for t in np.linspace(0, 1, n(7, 20))], .008, "Straw#a8804a", 5)] + [cyl(.012, .06, A * 1.02 * (1 if cos(a) > 0 else -1), A * 1.02 * (1 if sin(a) > 0 else -1), 0, BRASS, 6)]
    o += [g0.sheet(lambda u, v: tuple(np.array(dome(f0 - .55 + 1.1 * u, .74 + .26 * v)) * (1.03 + .05 * (1 - v)) + np.array((0, 0, .02))), n(5, 14), n(3, 8), .005, y if 0 else g_), g0.sheet(lambda u, v: tuple(np.array(dome(PI - .4 + .8 * u, .72 + .2 * v)) * 1.03), 4, 3, .005, y)]
    return o


def campchair():
    f, k, w, o = "Fabric#2a3a5e", PM + "24272a", "Wood#c08a4e", []
    r = lambda p, a=.013: rod(p, a, k, n(5, 9))  # noqa: E731
    for s in (-1, 1):
        o += [r([(s * .28, -.26, 0), (s * .27, -.25, .6)]), r([(s * .28, .26, 0), (s * .27, .24, .6)]), r([(s * .24, .24, .36), (s * .23, .36, .95)]), r([(s * .28, -.26, .03), (s * .26, .24, .4)], .01), r([(s * .28, .26, .03), (s * .26, -.24, .4)], .01), bx(s * .28, .0, .605, .055, .52, .022, w, .006)]
        o += [cyl(.024, .03, s * .28, y, 0, RB, 9) for y in (-.26, .26)] + [bx(s * .285, .1, .28, .012, .2, .3, f, .004)]
    o += [r([(-.28, y, .03), (.27, y, .38)], .01) for y in (-.26, .26)] + [r([(.28, y, .03), (-.27, y, .38)], .01) for y in (-.26, .26)]
    o += [g0.sheet(lambda u, v: (.5 * (u - .5), -.28 + .53 * v, .41 - .03 * sin(PI * u) - .02 * v), n(5, 14), n(4, 12), .012, f), g0.sheet(lambda u, v: (.47 * (u - .5), .24 + .12 * v + .025 * sin(PI * u), .37 + .6 * v), n(5, 14), n(4, 14), .012, f)]
    return o + [rod([(-.235, .36, .955), (-.1, .375, .975), (.1, .375, .975), (.235, .36, .955)], .012, "Fabric#b09868", 5), rod([(-.25, -.285, .4), (0, -.285, .375), (.25, -.285, .4)], .01, "Fabric#b09868", 5)] + ([bx(0, .28 + .02 * i, .5 + .1 * i, .42, .006, .004, "Fabric#1c2844") for i in range(4)] if hd() else [])


def backpack():
    c, d, st, o = "Fabric#d9622a", "Fabric#c2521f", "Fabric#7a7a58", []
    s = lambda z, w, e, y=0., k=4: [(x, yy + y, z) for x, _, yy in g0.superellipse(0, 0, w, e, k, n(16, 40))]  # noqa: E731
    o += [g0.loft([s(0, .26, .16), s(.02, .32, .22), s(.18, .33, .23), s(.42, .31, .22), s(.55, .28, .2), s(.58, .27, .19)], c), g0.loft([s(.555, .28, .2), s(.57, .3, .23, -.01), s(.63, .29, .22, -.01), s(.68, .22, .17), s(.695, .12, .1)], c)]
    o += [g0.loft([s(.05, .22, .05, -.13), s(.07, .25, .08, -.135), s(.17, .25, .08, -.135), s(.2, .2, .05, -.125)], d), g0.loft([s(.27, .18, .03, -.125), s(.29, .2, .055, -.13), s(.45, .19, .05, -.125), s(.48, .15, .03, -.12)], d)]
    o += [g0.loft([[(x + e * .185, y, z) for x, y, z in s(z, w, dd, 0, 3)] for z, w, dd in ((.05, .06, .1), (.07, .09, .15), (.2, .09, .15), (.23, .05, .1))], d) for e in (-1, 1)]
    for x in (-.075, .075):
        o += [rod([(x, -.12, .02), (x, -.178, .1), (x, -.17, .19), (x, -.13, .24), (x, -.155, .3), (x, -.15, .44), (x, -.115, .54), (x, -.13, .63), (x, -.06, .7), (x, .06, .7)], .005, st, 4, sec=[(-.011, -.002), (.011, -.002), (.011, .003), (-.011, .003)]), bx(x, -.183, .13, .034, .01, .03, PL + "2a2826", .002), bx(x, -.158, .5, .034, .01, .03, PL + "2a2826", .002), rod([(x, -.14, .0), (x + .01, -.16, -.0 + .004)], .008, st, 4)]
        o += [rod([(x * 1.1, .1, .6), (x * 1.3, .17, .52), (x * 1.4, .19, .36), (x * 1.3, .15, .2), (x * 1.2, .1, .1)], .012, PL + "24262a", 6, sec=[(-.026, -.007), (.026, -.007), (.026, .007), (-.026, .007)])]
    o += [rod([(-.165, -.06, z), (-.11, -.135, z), (.11, -.135, z), (.165, -.06, z)], .004, st, 4, sec=[(-.002, -.009), (.003, -.009), (.003, .009), (-.002, .009)]) for z in (.245, .5)] + [rod([(-.15, .1, .06), (-.24, .16, .05), (-.2, .26, .05)], .012, PL + "24262a", 6, sec=[(-.007, -.03), (.007, -.03), (.007, .03), (-.007, .03)]), rod([(.15, .1, .06), (.24, .16, .05), (.2, .26, .05)], .012, PL + "24262a", 6, sec=[(-.007, -.03), (.007, -.03), (.007, .03), (-.007, .03)])]
    return o + [rod([(-.08, -.158, .42), (.08, -.158, .42)], .003, "Steel", 4), rod([(-.1, -.178, .18), (.1, -.178, .18)], .003, "Steel", 4), rod([(-.03, .08, .69), (0, .1, .73), (.03, .08, .69)], .006, st, 5)]


def bedroll():
    f, l, o = "Fabric#6f8f5a", "Leather#5a3320", []  # noqa: E741
    k = n(40, 130)
    P = lambda t: (.12 * (1 - .8 * t), 2 * PI * 3.4 * t - 1.2)  # noqa: E731
    sp = [(P(i / k)[0] * cos(P(i / k)[1]), .125 + P(i / k)[0] * sin(P(i / k)[1])) for i in range(k + 1)]
    pf = lambda u: 1 - .03 * abs(sin(u * 3 * PI)) ** .4 if hd() else 1  # noqa: E731
    g = g0.sheet(lambda u, v: (.56 * (u - .5), sp[round(v * k)][0] * (.97 + .03 * sin(PI * u) ** .3) * pf(u), .125 + (sp[round(v * k)][1] - .125) * (.97 + .03 * sin(PI * u) ** .3) * pf(u)), n(4, 24), k, .02, f)
    g.smooth = 70
    o += [g, cyl(.1, .5, -.25, 0, .125, "Fabric#5f7f4c", 14, ax="X")]
    for x in (-.13, .13):
        o += [lat([(.1255, x - .018), (.131, x - .018), (.131, x + .018), (.1255, x + .018)], l, 24, True).rot("Y", 90).move(0, 0, .125), *mv([bx(0, 0, -.02, .05, .006, .04, BRASS, .001), bx(0, -.004, -.013, .034, .004, .026, l), bx(0, -.01, -.09, .03, .006, .1, l, .001)], x, -.118, .175, rx=-24)]
    return o


def lantern():
    g_, o = PM + "3f6650", []
    o += [lat([(0, 0), (.075, 0), (.08, .01), (.078, .03), (.06, .055), (.045, .065), (.045, .08), (0, .08)], g_, 20), cyl(.013, .02, 0, -.09, .045, BRASS, 10, ax="Y"), rod([(0, -.08, .05), (.02, -.1, .05)], .003, BRASS, 5), cyl(.03, .025, z=.08, m=BRASS, s=14)]
    o += [lat([(.032, .095), (.046, .12), (.052, .15), (.046, .185), (.034, .215)], "Glass#fff2dc", 18), lat([(0, .1), (.012, .11), (.015, .13), (.006, .16), (0, .175)], "PaintedMetal#ffc04a*", 9)]
    o += [lat([(0, .212), (.045, .212), (.05, .225), (.04, .235), (.042, .26), (.034, .27), (.034, .285), (0, .285)], g_, 18), lat([(0, .285), (.026, .285), (.026, .305), (.045, .31), (.04, .318), (.015, .328), (0, .33)], g_, 16), ring(.012, .0025, ST, 0, 10, 4, "Y").move(0, 0, .338)]
    o += [cyl(.004, .002, .034 * cos(a), .034 * sin(a), .277, PL + "101010", 6) for a in np.arange(8) * PI / 4] if hd() else []
    for s in (-1, 1):
        o += [rod([(s * .035, 0, .25), (s * .075, 0, .255), (s * .09, 0, .23), (s * .088, 0, .1), (s * .075, 0, .06), (s * .06, 0, .045)], .011, g_, 8), rod([(s * .05, -.03, .12), (0, -.056, .152), (-s * .05, -.03, .185)], .002, ST, 4), rod([(s * .05, .03, .12), (0, .056, .152), (-s * .05, .03, .185)], .002, ST, 4)]
    return o + [ring(.054, .002, ST, .152, 20), rod([(-.09, 0, .22), (-.1, 0, .3), (-.06, 0, .38), (0, 0, .4), (.06, 0, .38), (.1, 0, .3), (.09, 0, .22)], .0025, ST, 5)]


def flashlight():
    k, o = PM + "24262a", []
    o += [lat([(0, 0), (.0, .004), (.034, .02), (.036, 0), (.041, 0), (.043, .006), (.043, .03), (.038, .036)], BRASS, 22), lat([(0, .012), (.033, .008), (0, .011)], "Glass#fff2cf*", 20), lat([(.038, .034), (.036, .07), (.024, .1), (.022, .11), (.022, .215), (.025, .218), (.025, .222)], k, 20), lat([(.0245, .218), (.026, .22), (.026, .24), (.02, .246), (0, .246)], BRASS, 20), bx(0, .036, .075, .02, .01, .03, k, .003), cyl(.007, .008, 0, .04, .09, PL + "3a3d40", 9, ax="Y")]
    if hd():
        o += [G.box(.003, .003, .003, 0, 1, k).rot("Y", 45).move(0, .0222, .118 + .006 * j).rot("Z", 360 / 26 * (i + .5 * (j % 2))) for j in range(16) for i in range(26)]
    o = mv(o, 0, -.12, .043, rx=-90)
    return mv(o + rope([(.0, .125, .043), (.03, .15, .01), (.08, .12, .006), (.11, .04, .006), (.09, .02, .006), (.05, .1, .006), (.01, .13, .03)], .0035, "Fabric#4f5a35"), r=0)


def binoculars():
    k, b, o = "Leather#1f2022", BRASS, []
    for s in (-1, 1):
        q = [lat([(0, .006), (.026, .004), (.026, 0), (.031, 0), (.032, .004), (.031, .02), (.028, .03), (.027, .075), (.022, .085)], PM + "202224", 22), lat([(.0275, .028), (.029, .03), (.0285, .072), (.027, .074)], k, 22, True), cyl(.026, .001, z=.006, m="Glass#2f7a66", s=20), ring(.031, .0014, b, .002, 24), ring(.0285, .0012, b, .028, 24)]
        q += [bx(-s * .006, 0, .08, .046, .036, .02, PM + "202224", .008), *mv([lat([(.014, .1), (.015, .1), (.015, .125), (.018, .127), (.018, .142), (.014, .144), (0, .142)], PM + "202224", 18), ring(.0155, .001, b, .126, 18)], -s * .008)]
        o += mv(q, s * .04)
    o += [cyl(.009, .07, z=.03, m=PM + "202224", s=14), lat([(0, .068), (.012, .068), (.012, .09), (0, .09)], PL + "2a2a2a", 16), bx(0, 0, .04, .034, .014, .012, PM + "202224", .003), bx(0, 0, .085, .05, .016, .01, PM + "202224", .003), cyl(.006, .003, z=.028, m=b, s=10)]
    if hd():
        o += [bx(.0122 * cos(a), .0122 * sin(a), .07, .0012, .0012, .018, PL + "2a2a2a") for a in np.arange(24) * 2 * PI / 24]
    return mv(o, 0, -.07, .032, rx=-90)


def compass():
    b, w, k, o = BRASS, PM + "e4d4ae", PL + "1c1a18", []
    o += [lat([(0, 0), (.036, 0), (.04, .004), (.04, .016), (.037, .018), (.035, .013), (0, .013)], b, 28), cyl(.0345, .001, z=.0125, m=w, s=28)]
    d = [bx(0, 0, .03 if i % 3 else .0285, .0006, .0004, .003 if i % 3 else .0045, k).rot("Y", 360 / n(24, 72) * i) for i in range(n(24, 72))]
    for i in range(8):
        L = .021 if i % 2 == 0 else .014
        d += [poly([(-.003 if e < 0 else 0, .003), (0 if e < 0 else .003, .003), (0, L)], .0004, k if e < 0 else BRASS).rot("Y", 45 * i) for e in (-1, 1)]
    d += [g for c, x, z in (("N", 0, .0255), ("E", .0255, 0), ("S", 0, -.0255), ("W", -.0255, 0)) for g in text(c, .005, k, x, z, 0, .0003)]
    o += mv(d, 0, 0, .0138, rx=-90) + mv([petal(.028, .005, PM + "c4231f", .0006), petal(.028, .005, k, .0006).rot("Y", 180), cyl(.003, .0015, 0, -.001, 0, b, 10, ax="Y")], 0, 0, .0152, -40, -90) + [lat([(0, .0172), (.0355, .0172), (.0355, .0178), (0, .018)], "Glass#eef4f0", 24)]
    o += mv([lat([(0, 0), (.036, 0), (.04, .003), (.04, .008), (.037, .009), (.0355, .004), (0, .003)], b, 28)] + ([ring(r, .0004, b, .0035, 26) for r in (.01, .017, .024, .031)] if hd() else []) + [cyl(.0025, .02, -.01, -.0415, .002, b, 8, ax="X")], 0, .053, .056, 0, 68) + [cyl(.0025, .024, -.012, .041, .016, b, 8, ax="X")]
    return o + [cyl(.005, .008, 0, -.048, .009, b, 10, ax="Y"), ring(.011, .0018, b, .002, 18).move(0, -.06, 0)]


def kettle():
    e, k, o = PM + "2f5590", "Wood#9a5f34", []
    p = [(0, 0), (.095, 0), (.1, .008), (.098, .05), (.088, .09), (.065, .115), (.058, .12), (0, .12)]
    o += [lat(p, e, 24), lat([(0, .12), (.06, .12), (.062, .126), (.045, .142), (.015, .15), (0, .151)], e, 22), lat([(0, .15), (.008, .15), (.007, .158), (.016, .164), (.012, .176), (0, .178)], PL + "202020", 12), ring(.1, .002, PM + "2a2420", .006, 26), ring(.0615, .002, PM + "2a2420", .123, 24)]
    o += [G.sweep([(-.08, 0, .04), (-.115, 0, .055), (-.135, 0, .1), (-.16, 0, .13)], .02, n(9, 14), e, taper=lambda t: 1.15 - .5 * t), ring(.0125, .0022, PM + "2a2420", 0, 12, 4).rot("Y", -40).move(-.161, 0, .131)]
    o += [rod([(s * .082, 0, .1), (s * .1, 0, .15), (s * .095, 0, .2), (s * .06, 0, .235)], .004, IRON, 6) for s in (-1, 1)] + [cyl(.012, .12, -.06, 0, .236, k, 12, ax="X", bv=.003)]
    f = rad(p)
    o += [G.sphere(rnd(.0012, .003), 5, 3, PM + "f0f2f4", .5).rot("X", 90).move(0, -f(z) - .0002, z).rot("Z", a) for a, z in ((rnd(0, 360), rnd(.012, .11)) for _ in range(n(26, 220)))]
    return o


def campstove():
    s, o = "Steel#b5b8b8", []
    for i in range(5):                                            # folding windscreen of five leaves
        a = math.radians(20 + 35 * i)
        a2 = math.radians(55 + 35 * i)
        p, q = np.array((.17 * cos(a), .13 * sin(a) + .02)), np.array((.17 * cos(a2), .13 * sin(a2) + .02))
        o.append(g0.loft([[(*(p + (q - p) * t + d), z) for t, d in ((0.02, 0), (.98, 0), (.98, .0015), (.02, .0015))] for z in (0, .17)], s))
        o += [cyl(.002, .17, p[0], p[1], 0, ST, 6)]
    o += [lat([(0, .02), (.02, .02), (.022, .03), (.012, .035), (.012, .06), (.02, .065), (.022, .075), (.03, .08), (.036, .09), (.036, .098), (0, .106)], BRASS, 18), cyl(.022, .02, z=0, m=s, s=16), cyl(.028, .008, z=.045, m=s, s=14)]
    o += [cyl(.0016, .004, .024 * cos(a), .024 * sin(a), .1, PL + "101010", 5) for a in np.arange(n(8, 16)) * 2 * PI / n(8, 16)]
    leg = [(.02, .045), (.07, .045), (.095, .0), (.11, .0), (.09, .06), (.092, .118), (.03, .118), (.03, .11), (.07, .108), (.07, .065), (.02, .06)]
    o += [G.prism(leg, .003, 0, 1, s).rot("Z", a) for a in (-100, 20, 140)] + ([bx(.035 + .008 * i, 0, .117, .004, .003, .004, s).rot("Z", a) for i in range(7) for a in (-100, 20, 140)] if hd() else [])
    return o + [cyl(.004, .05, .02, -.02, .035, BRASS, 7, ax="X"), cyl(.012, .022, .068, -.02, .035, PL + "e8501f", 10, ax="X")]


def canteen():
    g_, f, k, o = PL + "4f5a35", "Fabric#a8905a", PL + "24281c", []
    s = lambda z, w, d: [(x, y, z) for x, _, y in g0.superellipse(0, 0, w, d, 2.6, n(16, 40))]  # noqa: E731
    o += [g0.loft([s(.005, .13, .06), s(.03, .15, .075), s(.14, .15, .075), s(.17, .12, .06), s(.185, .05, .045), s(.2, .045, .042)], g_), g0.loft([s(0, .13, .065), s(.01, .15, .08), s(.03, .16, .086), s(.13, .162, .088), s(.133, .15, .078)], f)]
    o += [cyl(.028, .03, z=.2, m=k, s=n(10, 24)), cyl(.03, .008, z=.196, m=g_, s=18), rod([(0, .02, .2), (.04, .03, .21), (.055, .02, .19), (.04, 0, .17)], .004, g_, 5)]
    for e in (-1, 1):
        o += [g0.sheet(lambda u, v, e=e: (e * (.015 + .055 * u), -.045 + .012 * v - .002 * u, .12 + .055 * v * (1 - .6 * abs(2 * u - 1) ** 3)), n(4, 10), n(3, 8), .003, f), cyl(.007, .003, e * .042, -.05, .135, PL + "24262a", 10, ax="Y")]
        o += [bx(e * .035, -.0445, .005, .018, .003, .12, "Fabric#5a5a35", .001)]
    return o + ([bx(.0288 * cos(a), .0288 * sin(a), .203, .002, .002, .024, k) for a in np.arange(20) * PI / 10] if hd() else [])


def firstaid():
    r, w, k, o = "Fabric#a3262a", "Fabric#ece6d8", PL + "2a2222", []
    se = lambda y, a, b: [(x, y, z + .1) for x, _, z in g0.superellipse(0, 0, a, b, 5, n(18, 44))]  # noqa: E731
    o += [g0.loft([se(-.055, .27, .18), se(-.045, .29, .2), se(.045, .29, .2), se(.055, .27, .18)], r)]
    o += [rod([(x, y, z) for x, y, z in se(yy, .294, .204)], .0035, k, 4, True) for yy in (-.042, .042)] + [rod([(x, 0, z) for x, _, z in se(0, .292, .202)], .002, ST, 4, True)]
    o += [bx(0, -.058, .055, .034, .004, .09, w, .001), bx(0, -.058, .083, .09, .004, .034, w, .001)]
    o += [rod([(-.06, 0, .2), (-.05, 0, .235), (0, 0, .245), (.05, 0, .235), (.06, 0, .2)], .008, r, 6, sec=[(-.012, -.005), (.012, -.005), (.012, .005), (-.012, .005)])] + [bx(x, -.05, .185, .008, .006, .022, ST, .001) for x in (.03, .045)] + [bx(e * .146, 0, z, .004, .06, .018, "Fabric#c9b68a") for e in (-1, 1) for z in (.05, .09)]
    return o


def ropebundle():
    m, o = "Straw#dcae3a", []
    k = n(16, 40)
    for i in range(n(6, 11)):
        a, b = .2 - .009 * i, .075 - .005 * i
        o += rope([(a * cos(t) * (1 + .15 * cos(t) ** 2), b * sin(t) * (.55 + .6 * abs(cos(t))), .02 + .011 * (i % 4) + .01 * abs(cos(t)) * (i % 3)) for t in np.arange(k) * 2 * PI / k], .0085, m if i % 3 else "Straw#c99a2e", True)
    for i in range(n(6, 9)):
        o += rope([(-.034 + .0085 * i + .004 * sin(t), .05 * cos(t), .036 + .036 * sin(t)) for t in np.arange(n(10, 24)) * 2 * PI / n(10, 24)], .0085, m, True)
    return o


def firewood():
    o = []
    P = [(-.17, .06), (-.06, .055), (.05, .06), (.16, .055), (-.12, .15), (0, .16), (.11, .15), (-.05, .245), (.07, .24)]
    for i, (y, z) in enumerate(P):
        q = [(.062 * cos(a), .062 * sin(a)) for a in np.linspace(0, PI, n(5, 12))] if i % 3 else [(.06 * cos(a), .06 * sin(a)) for a in np.arange(n(8, 16)) * 2 * PI / n(8, 16)]
        c = np.mean(q, 0)
        L, tw = .52 + rnd(-.03, .03), rnd(0, 360)
        g = g0.loft([[(x, (p[0] - c[0]) * s, (p[1] - c[1]) * s) for p in q] for x, s in ((-L / 2, 1), (-L / 6, 1.03), (L / 6, .98), (L / 2, 1.0))], "Bark#8a6a4e")
        if hd():
            g = ultra.erode(g, .03, .006, .5)
        o += mv([g, g0.loft([[(x, (p[0] - c[0]) * .93, (p[1] - c[1]) * .93) for p in q] for x in (-L / 2 - .003, L / 2 + .003)], "Wood#e0b57a")], 0, y, z, 0, tw)
    for x in (-.1,):
        o += rope([(x, .26 * cos(a) * .92, .15 + .165 * sin(a)) for a in np.arange(n(12, 40)) * 2 * PI / n(12, 40)], .009, "Straw#d9b98a", True)
    return mv(o, z=.02) + rope([(-.24, 0, .315), (0, .02, .325), (.12, -.05, .31), (.14, -.2, .2), (.1, -.25, .1)], .009, "Straw#d9b98a") + [G.sphere(.022, 9, 6, "Straw#d9b98a").move(-.1, 0, .322)]


def stump():
    k = n(30, 110)
    def f(u, v):
        a = 2 * PI * u
        root = max(0, cos(a * 3.5 + .6 * sin(a))) ** 2 * (1 - v) ** 3.2
        r = .27 + .07 * (1 - v) ** 2 + .24 * root + (.012 * sin(a * 23 + 2 * v) + .006 * sin(a * 47) if hd() else .008 * sin(a * 11))
        return r * cos(a), r * sin(a), .42 * v
    g = g0.sheet(f, k, n(5, 18), .01, "Bark#7a5f48")
    g.smooth = 45
    o = [g, cyl(.285, .02, z=.4, m="Wood#d9ac72", s=n(24, 48))] + [ring(r, .0025, "Wood#a87a48", .42, 24) for r in ((.08, .16, .24) if not hd() else np.linspace(.03, .27, 13))]
    o += [bx(0, .14, .418, .003, .24, .003, "Wood#5a3a22").rot("Z", a) for a in (10, 130, 255)]
    M = [ultra.erode(G.sphere(rnd(.03, .07), 8, 5, "GGrass#7f9a3f", .5), .03, .015) if hd() else G.sphere(rnd(.03, .07), 7, 4, "GGrass#7f9a3f", .5) for _ in range(n(7, 16))]
    for i, g in enumerate(M):
        u, v = rnd(0, 1), rnd(.03, .5)
        p = f(u, v)
        o.append(g.move(p[0] * .97, p[1] * .97, p[2]))
    return o


def stone(r, m, sx=1.2, sy=.9, sz=.72):
    g = G.sphere(r, 10, 7, m).scale(sx, sy, sz)
    for v in g.bm.verts:
        q = v.co
        v.co *= 1 + .1 * sin(q.x * 23 / r * .1 + r * 90) * cos(q.y * 19 / r * .1 + r * 40)
    return ultra.erode(g, .03, .004) if hd() else g


def campfire():
    o = [cyl(.33, .02, m="Clay#3a3431", s=20)] + coals(.42, .42, .035, n(40, 120), .45, .035)
    for i in range(10):
        a = 2 * PI * i / 10
        o.append(mv(stone(rnd(.085, .105), ("Concrete#8a8a88", "Concrete#a39a8c", "Concrete#77787a")[i % 3]), .4 * cos(a), .4 * sin(a), .055, math.degrees(a) + 90))
    for a, y, z, t in ((25, .06, .1, 6), (-30, -.08, .1, -5), (80, 0, .15, 10)):
        g = cyl(.05, .42, -.21, 0, 0, "Bark#4a3a30", 10, ax="X")
        o += mv([ultra.erode(g, .03, .006, .5) if hd() else g, cyl(.044, .425, -.2125, 0, 0, "Wood#a87a4a", 10, ax="X")], 0, y, z, a, 0, t)
    o += [lat([(0, 0), (.035, .02), (.045, .07), (.02, .15), (0, .22)], c, 8).scale(1, .6, h).move(x, y, .08) for x, y, h, c in ((0, 0, 1.2, "PaintedMetal#ff9a2a*"), (.08, .05, .8, "PaintedMetal#ff7a1a*"), (-.08, -.03, .9, "PaintedMetal#ffb63a*"))]
    return o


def longtail():
    w, d, t, o = "Wood#8a4a2a", "Wood#a5683e", PM + "3f6f66", []
    S = [(-2.9, .05, .5, 1.12), (-2.6, .22, .32, .9), (-2.1, .5, .16, .68), (-1.4, .8, .06, .54), (-.4, 1.0, 0, .47), (.6, 1.02, 0, .46), (1.6, .86, .04, .5), (2.3, .58, .14, .6), (2.75, .3, .3, .74), (2.95, .1, .46, .86)]   # y, width, keel, gunwale
    Y = np.linspace(-2.9, 2.95, n(14, 44))
    f = [np.interp(Y, [s[0] for s in S], [s[i] for s in S]) for i in (1, 2, 3)]
    def hull(k):
        q = []
        for y, b, z0, z1 in zip(Y, *f):
            q.append([(e * b / 2 * k * h, y, z0 + (z1 - z0) * v + (.03 if k < 1 else 0) * (1 - v)) for e, h, v in ((-1, 1, 1), (-1, .93, .55), (-1, .72, .2), (-1, .3, .0), (1, .3, .0), (1, .72, .2), (1, .93, .55), (1, 1, 1))])
        return q
    A, B_ = hull(1), hull(.93)
    V, F = [p for r in A for p in r] + [p for r in B_ for p in r], []
    m, N = 8, len(Y) * 8
    lay = [[], []]
    for i in range(len(Y) - 1):
        for j in range(7):
            a = i * m + j
            lay[0 if 1 < j < 5 else 1].append((a, a + 1, a + m + 1, a + m))
            lay[1].append((N + a, N + a + m, N + a + m + 1, N + a + 1))
    for q, mat in zip(lay, (t, w)):
        o.append(ultra.mesh(V, q, [[(V[i][1], V[i][0] + V[i][2]) for i in p] for p in q], mat, smooth=50))
        g = o[-1]
        import bmesh
        bmesh.ops.delete(g.bm, geom=[v for v in g.bm.verts if not v.link_faces], context="VERTS")
    for e in (-1, 1):
        o += [G.sweep([(e * b / 2, y, z) for y, b, z in zip(Y, f[0], f[2])], .03, 5, d, [(-.035, -.02), (.02, -.02), (.02, .02), (-.035, .02)]), G.sweep([(e * b / 2 * 1.005, y, z - .09) for y, b, z in zip(Y, f[0], f[2])], .012, 4, PM + "c4352a")]
    at = lambda y: [float(np.interp(y, [s[0] for s in S], [s[i] for s in S])) for i in (1, 2, 3)]  # noqa: E731
    for y in (-1.5, -.7, .1, .9, 1.7):
        b, _, z = at(y)
        o += [bx(0, y, z - .14, b * .93, .24, .03, d, .004)]
    o += [G.sweep([(e * b / 2 * .93 * h, y, z0 + (z1 - z0) * v + .035) for e, h, v in ((-1, .98, .95), (-1, .72, .2), (-1, .3, 0), (1, .3, 0), (1, .72, .2), (1, .98, .95))], .016, 4, d) for y in np.linspace(-2.1, 2.2, n(5, 11)) for b, z0, z1 in (at(y),)] + [bx(x, .05, .06, .11, 3.2, .015, d) for x in (-.24, -.12, 0, .12, .24)]
    o += [bx(0, -2.25, .665, .34, .5, .02, d), bx(0, 2.35, .6, .36, .5, .02, d)]
    o += [g0.loft([[(-a, y - .05, z), (a, y - .05, z), (a, y + .05, z), (-a, y + .05, z)] for y, z, a in ((-2.8, .85, .05), (-3.0, 1.25, .075), (-3.12, 1.62, .1), (-3.14, 1.68, .1))], w), g0.loft([[(-a, y - .04, z), (a, y - .04, z), (a, y + .04, z), (-a, y + .04, z)] for y, z, a in ((2.9, .75, .05), (3.08, 1.0, .05), (3.12, 1.08, .06))], w)]
    for i, c in enumerate(("c4231f", "f0a81c", "d9341c", "e8c23a", "e86a2a")):       # sashes for the guardian spirit of the prow
        o.append(ring(.115, .02, "Fabric#" + c, 0, 14, 5).scale(1, .8, 1).rot("X", -20).move(0, -2.98, 1.24 + .035 * (i - 2)))
        o.append(g0.sheet(lambda u, v, i=i: (-.02 * i + .04 + (.05 + .03 * (1 - v)) * (u - .5) * 1.6 + .02 * sin(v * 7 + i), -3.1 - .02 * i - .02 * sin(u * 9 + v * 4), 1.2 - (.62 - .06 * i) * (1 - v)), n(3, 10), n(4, 14), .005, "Fabric#" + c))
    return o


def lifebuoy():
    """Hangs on a wall: back at y = 0, z = 0 is the centre."""
    o_, w, o = PL + "e8541b", PL + "f0ece0", []
    k = n(6, 14)
    for i in range(8):
        a0, a1 = [(22.5 + 45 * i - (28 if i % 2 == 0 else 17), 22.5 + 45 * i + (28 if i % 2 == 0 else 17))][0]
        g = rod([(.27 * cos(math.radians(a)), -.06, .27 * sin(math.radians(a))) for a in np.linspace(a0, a1, k)], .062 if i % 2 == 0 else .064, w if i % 2 else o_, n(9, 18), sec=[(.066 * cos(t), .055 * sin(t)) for t in np.arange(n(10, 20)) * 2 * PI / n(10, 20)] if i % 2 else [(.064 * cos(t), .053 * sin(t)) for t in np.arange(n(10, 20)) * 2 * PI / n(10, 20)])
        o.append(g)
    P = [((.35 + .035 * abs(sin(2 * a - PI / 4 * 0)) ** .8) * cos(a), -.06, (.35 + .035 * abs(sin(2 * a)) ** .8) * sin(a)) for a in np.arange(n(24, 60)) * 2 * PI / n(24, 60)]
    return o + rope(P, .009, "Straw#d9c49a", True) + [ring(.07, .009, "Straw#d9c49a", 0, 12, 4, "Y").scale(.35, 1, 1).rot("Y", 0).move(.33, -.06, 0).rot("Y", 90 * i) for i in range(4)]


def mooringpost():
    w, r = "Bark#8a7460", "Straw#c9a870"
    k = n(16, 60)
    g = g0.sheet(lambda u, v: ((.125 + (.006 * sin(u * 2 * PI * 19) + .004 * sin(u * 2 * PI * 7 + v * 3) if hd() else 0)) * cos(2 * PI * u), (.125 + (.006 * sin(u * 2 * PI * 19) if hd() else 0)) * sin(2 * PI * u), -1.2 + 2.1 * v), k, n(2, 8), .01, w)
    g.smooth = 50
    o = [g, cyl(.122, .02, z=.885, m="Wood#a8896a", s=20)] + [ring(q, .002, "Wood#6a5038", .906, 18) for q in ((.05, .09) if not hd() else (.02, .04, .06, .08, .1))]
    for i in range(4):
        o += rope([(.145 * cos(a), .145 * sin(a), .62 + .034 * i + .01 * sin(a + i)) for a in np.arange(n(14, 36)) * 2 * PI / n(14, 36)], .017, r, True)
    o += rope([(.1, -.12, .7), (.18, -.13, .74), (.24, -.12, .6), (.24, -.11, .4), (.2, -.12, .32), (.17, -.13, .4), (.17, -.14, .6), (.12, -.14, .68)], .017, r)
    return o + [cyl(.022, .02, .05, -.142, .5, "Steel#8a5a40", 6, ax="Y")] + [G.sphere(.05, 7, 4, "GGrass#7f9a3f", .5).move(.115 * cos(a), .115 * sin(a), z) for a, z in ((.8, .05), (2.2, .02), (4.0, .12), (5.2, .04))]


def fern():
    L, o = Leaves(), []
    k = n(16, 30)
    for i in range(k):
        q = i / k
        L.add((.03 * cos(i * 2.4), .03 * sin(i * 2.4), .1), i * 137.5, 40 + 42 * q, .62 - .12 * q + rnd(-.05, .05), .13 - .03 * q, 1.35 - .8 * q, n(5, 14), .35, n(0, .035), .8)
    o += [L.done("Blade#7fc04a"), G.sphere(.07, 8, 5, "Bark#6a4a34", .9).move(0, 0, .07)]
    for i in range(n(14, 60)):
        a, r = i * 2.4, rnd(.08, .15)
        o.append(rod([(.05 * cos(a), .05 * sin(a), .09), (r * .8 * cos(a + .3), r * .8 * sin(a + .3), .06), (r * cos(a), r * sin(a), .004)], .004, "Bark#6a4a34", 3))
    return o


# ---------------------------------------------------------------- 101-130: small things that fill homes, shops and offices
# Things for the wall have their back at y = 0 and hang with z = 0 at their lower edge.

def _frame(w, h, c, back, t=.022):
    f = .035
    o = [bx(0, -.008, .01, w - .02, .008, h - .02, back)]
    o += [bx(s * (w / 2 - f / 2), -t / 2, 0, f, t, h, c, n(0, .004)) for s in (-1, 1)] + [bx(0, -t / 2, z, w - 2 * f, t, f, c, n(0, .004)) for z in (0, h - f)]
    return o + ([bx(0, -.0125, f, w - 2 * f, .001, .006, BRASS)] if hd() else [])


def picchedi():
    """Painting: three chedis at sunset."""
    o, y = _frame(.62, .46, "Wood#6a4428", PM + "f0b878"), -.013
    o += [bx(0, y, .036, .54, .002, .09, PM + "7d8a4a"), poly(oval(.13, .3, .045, .045, 12), .002, PM + "f7e2a8", y=y)]
    for x, k in ((-.15, .75), (0, 1.), (.16, .65)):
        p = [(-.075, 0), (.075, 0), (.07, .05), (.055, .06), (.05, .11), (.025, .14), (.012, .17), (.003, .27), (-.003, .27), (-.012, .17), (-.025, .14), (-.05, .11), (-.055, .06), (-.07, .05)]
        o.append(poly([(x + a * k, .1 + b * k) for a, b in p], .003, PM + "9a5a38", y=y - .002))
    return o


def picriver():
    """Painting: a boat on the river."""
    o, y = _frame(.7, .42, "Gold#b8935a", PM + "a9cfe0"), -.013
    o += [bx(0, y, .036, .63, .002, .15, PM + "4f8f9a"), poly([(-.31, .186), (-.2, .23), (-.05, .2), (.1, .24), (.31, .186)], .002, PM + "5f8a4a", y=y - .001)]
    o += [poly([(-.13, .12), (-.09, .09), (.09, .09), (.14, .13)], .003, "Wood#6a3a20", y=y - .003), poly([(-.05, .12), (.05, .12), (.035, .16), (-.035, .16)], .003, "Straw#c9a565", y=y - .003)]
    return o + [bx(-.2 + .13 * i, y - .002, .055 + .02 * (i % 2), .08, .001, .004, PM + "cfe4e8") for i in range(4)]


def picflower():
    """Print of lotus flowers."""
    o, y = _frame(.4, .54, PW + "2f3a34", PM + "efe8d4"), -.013
    for x, z, k in ((-.05, .33, 1.), (.07, .24, .75)):
        o += [rod([(x * .3, y, .07), (x, y, z)], .004, PM + "5a7f45", 4)]
        for a in (-52, -26, 0, 26, 52):
            q = math.radians(a)
            o.append(poly([(x, z), (x + k * (.05 * sin(q) - .018 * cos(q)), z + k * (.05 * cos(q) + .018 * sin(q))), (x + k * .1 * sin(q), z + k * .1 * cos(q)), (x + k * (.05 * sin(q) + .018 * cos(q)), z + k * (.05 * cos(q) - .018 * sin(q)))], .003, PM + ("e58fa8" if a % 52 else "f2b5c4"), y=y - .002))
    return o + [poly(oval(.02, .09, .12, .03, 12), .003, PM + "4f7a48", y=y - .003)]


def calendar():
    o = [bx(0, -.004, 0, .34, .006, .5, PM + "f6f2e6"), bx(0, -.008, .3, .3, .002, .17, PM + "5f9a86"), bx(0, -.009, .49, .35, .014, .018, PM + "a83a35"), ring(.012, .002, ST, .525, 10, 4, "Y")]
    o += [poly([(-.13, .31), (-.05, .4), (.02, .33), (.08, .38), (.14, .31)], .002, PM + "3f6f52", y=-.01)]
    for r in range(5):
        for c in range(7):
            m = PL + ("c4231f" if c == 0 else "2a2a2a")
            o += text(str((r * 7 + c) % 30 + 1), .022, m, -.126 + .042 * c, .235 - .045 * r) if hd() else [bx(-.126 + .042 * c, -.0075, .225 - .045 * r, .018, .001, .018, m)]
    return mv(o, 0, -.001, 0)


def wallshelf():
    """Plank on brackets with jars and a small plant."""
    w = "Wood#8a5a34"
    o = [bx(0, -.1, .16, .8, .19, .024, w, n(0, .004))] + [poly([(0, 0), (-.15, .16), (0, .16)], .02, w).rot("Z", 90).move(x, 0, 0) for x in (-.3, .3)]
    for i, (x, c, h) in enumerate(((-.31, "c9762c", .13), (-.2, "7a9a4a", .1), (-.09, "b0432f", .15), (.03, "d9c08a", .11))):
        o += [lat([(0, 0), (.042, 0), (.045, .01), (.045, h - .02), (.036, h), (0, h)], PL + c, 14).move(x, -.1, .184), cyl(.037, .016, x, -.1, .184 + h, PM + "d9b24a", 14)]
    L = Leaves()
    for i in range(n(8, 18)):
        L.add((.25, -.1, .27), i * 137.5, 30 + 5 * (i % 7), .16, .05, 1.2, n(2, 6), .4, 0, .9)
    return o + [lat([(0, 0), (.05, 0), (.065, .09), (.058, .09), (.045, .02), (0, .02)], "Clay#b0623a", 14).move(.25, -.1, .184), L.done("Blade#6fae4a")]


def mirror():
    m = "Wood#7a4a2c"
    e = lambda a, b: oval(0, .3, a, b, 18)                                      # noqa: E731
    return [poly(e(.2, .3), .024, m, n(0, .004), -.012), poly(e(.172, .272), .004, "Steel#e4ecef", 0, -.026)] + [ring(.012, .003, BRASS, .612, 10, 4, "Y").move(0, -.01, 0)]


def ngophat():
    """Palm-leaf hats of the farmers on a peg."""
    o = [cyl(.012, .09, 0, -.09, .3, "Wood#6a4428", 8, ax="Y")]
    for i, (c, y) in enumerate((("d9b878", -.03), ("c9a45e", -.075))):
        p = [(.0, .1), (.085, .1), (.095, .055), (.14, .045), (.23, 0), (.236, .004), (.145, .058), (.1, .068), (.09, .112), (0, .112)]
        o += [lat(p, "Straw#" + c, 22).rot("X", 90).move(.05 * i, y + .02, .235 - .02 * i), ring(.093, .005, FB + ("a83a35", "3a5f8a")[i], 0, 18, 4, "Y").move(.05 * i, y - .045, .235 - .02 * i)]
    return o


def wallfan():
    c, d = PL + "e6ece4", PL + "4f7f8a"
    o = [bx(0, -.03, 0, .12, .06, .2, c, .006), cyl(.03, .14, 0, -.2, .15, c, 10, ax="Y"), cyl(.055, .1, 0, -.27, .24, c, 14, ax="Y")]
    o += [ring(r, .004, ST, 0, 20, 4, "Y").move(0, y, .24) for r, y in ((.2, -.3), (.2, -.36), (.12, -.385), (.05, -.39))]
    o += [rod([(.05 * cos(a), -.39, .24 + .05 * sin(a)), (.13 * cos(a), -.383, .24 + .13 * sin(a)), (.2 * cos(a), -.36, .24 + .2 * sin(a)), (.2 * cos(a), -.3, .24 + .2 * sin(a))], .0025, ST, 3) for a in np.linspace(0, 2 * PI, n(12, 32), endpoint=False)]
    for a in (0, 120, 240):
        o.append(poly([(-.02, .02), (.03, .02), (.075, .15), (.02, .18), (-.045, .14)], .005, d).rot("Z", 14).rot("Y", a).move(0, -.33, .24))
    return o + [cyl(.03, .03, 0, -.35, .24, d, 12, ax="Y"), rod([(.03, -.02, 0), (.03, -.03, -.16)], .002, PL + "f0f0f0", 4)]


def clothesrail():
    """Shirts and a bag on a row of hooks."""
    o = [bx(0, -.012, .74, .9, .022, .07, "Wood#7a5232", n(0, .004))]
    for i, (c, k) in enumerate((("8fb3cf", 0), ("e4dcc8", 0), ("b0523f", 1), ("5f7f5a", 0))):
        x = -.33 + .22 * i
        o.append(rod([(x, -.02, .77), (x, -.06, .75), (x, -.07, .78)], .006, BRASS, 5))
        if k:
            o += [poly([(x - .11, .3), (x + .11, .3), (x + .095, .55), (x - .095, .55)], .07, FB + c, n(0, .012), -.05), rod([(x - .07, -.05, .54), (x, -.05, .77), (x + .07, -.05, .54)], .007, FB + c, 5)]
        else:
            o.append(poly([(x - .1, .12), (x + .1, .12), (x + .105, .55), (x + .15, .42), (x + .19, .46), (x + .1, .7), (x + .03, .745), (x - .03, .745), (x - .1, .7), (x - .19, .46), (x - .15, .42), (x - .105, .55)], .035, FB + c, n(0, .01), -.045))
            o += [bx(x, -.066, .2 + .1 * j, .008, .004, .008, PL + "f4f0e4") for j in range(5)]
    return o


def noticeboard():
    o = _frame(.9, .62, "Wood#7a5232", "Straw#b98a56")
    for i, (x, z, w, h, c, r) in enumerate(((-.3, .33, .18, .22, "f7f4ea", 3), (-.08, .36, .15, .19, "f2df8a", -4), (.14, .31, .2, .25, "f7f4ea", 2), (.33, .38, .13, .16, "a9cfe0", -3), (-.27, .07, .2, .2, "f0b8a8", -2), (.0, .08, .21, .2, "f7f4ea", 1), (.28, .06, .18, .24, "dfe9c8", 4))):
        o.append(mv([bx(0, 0, 0, w, .002, h, PM + c), cyl(.008, .012, 0, -.012, h - .02, PL + ("c4231f", "2f6fb5")[i % 2], 8, ax="Y"), *[bx(-.01, -.0015, h - .05 - .025 * j, w * (.75 - .2 * (j % 2)), .001, .006, PL + "5a5a5a") for j in range(n(4, 5))]], x, -.014, z, ry=r))
    return flat(o)


def menuboard():
    """Blackboard of a food shop with prices."""
    o = _frame(.6, .8, "Wood#5f3b20", PW + "26332c")
    for i in range(6):
        o += [bx(-.08, -.0135, .6 - .1 * i, .28 - .06 * (i % 3), .001, .024, PM + ("f4f0dc", "f2d36a")[i % 2]), *text(str(40 + 5 * i), .04, PM + "f4f0dc", .2, .612 - .1 * i)]
    return o + [bx(0, -.0135, .69, .36, .001, .045, PM + "f0a08a")]


def platerack():
    """Wall rack with plates, cups below."""
    w, o = "Wood#8a5a34", []
    o += [bx(s * .36, -.07, 0, .02, .14, .5, w) for s in (-1, 1)] + [bx(0, -.07, z, .7, .14, .018, w) for z in (.1, .32)] + [bx(0, -.135, z, .7, .01, .02, w) for z in (.17, .39)]
    for j, z in enumerate((.118, .338)):
        for i in range(4):
            o.append(lat([(0, 0), (.05, 0), (.085, .014), (.083, .018), (.05, .006), (0, .006)], PM + ("f2eee0", "a9c8d8", "e8c9a0")[(i + j) % 3], 18).rot("X", 78).move(-.26 + .175 * i, -.055, z + .085))
    for i in range(5):
        x = -.26 + .13 * i
        o += [rod([(x, -.07, .1), (x, -.07, .075), (x + .012, -.07, .07)], .003, ST, 4), lat([(0, 0), (.028, 0), (.036, .06), (.032, .06), (.025, .005), (0, .005)], PM + ("6f9fb0", "e4dcc8", "c9762c")[i % 3], 12).move(x, -.07, .01)]
    return o


def broomset():
    """Broom, bucket and mop."""
    g, o = "Wood#c9a565", []
    o += [rod([(-.14, .04, .24), (-.12, .13, 1.3)], .012, g, 6), G.sphere(.05, 8, 5, FB + "a83a35").move(-.14, .04, .28)]
    for i in range(n(14, 40)):
        a = (i / n(13, 39) - .5) * 1.5
        o.append(rod([(-.14 + .03 * a, .035, .27), (-.14 + .12 * a, .02 + .02 * (i % 3), .02)], .004, "Straw#c2a05a", 3))
    b = PL + "2f7fb5"
    o += [lat([(0, 0), (.1, 0), (.14, .25), (.15, .25), (.15, .262), (.134, .262), (.096, .01), (0, .01)], b, 20).move(.14, -.06, 0), rod([(.0, -.06, .25), (.05, -.06, .14), (.14, -.09, .1), (.23, -.06, .14), (.28, -.06, .25)], .004, ST, 5)]
    o += [rod([(.16, -.03, .1), (.1, .13, 1.2)], .011, PM + "5f9a86", 6)] + [rod([(.16, -.03, .24), (.16 + .1 * cos(a), -.03 + .1 * sin(a), .24), (.16 + .13 * cos(a), -.03 + .13 * sin(a), .17)], .007, FB + "ded8c8", 4) for a in np.linspace(0, 2 * PI, n(8, 16), endpoint=False)]
    return o


def sandals():
    """Three pairs left at the door."""
    o = []
    for i, (x, c, r) in enumerate(((-.27, "2f6fb5", 4), (0, "a83a35", -5), (.27, "3a3a3a", 9))):
        for s in (-1, 1):
            p = [(px * .043 * (1 if py > 0 else .8), py * .13) for px, py in ((cos(a), sin(a)) for a in np.linspace(0, 2 * PI, n(10, 20), endpoint=False))]
            o.append(mv([G.prism([(a, b) for a, b in p], .02, 0, 1, PL + c).rot("X", 90).move(0, 0, .01), rod([(-.036, -.01, .02), (-.02, .03, .045), (0, .075, .02)], .006, PL + "e8e4d8", 5), rod([(.036, -.01, .02), (.02, .03, .045), (0, .075, .02)], .006, PL + "e8e4d8", 5)], x + s * .055, .015 * s, 0, r + 4 * s))
    return flat(o)


def plantstand():
    """Three pots on a stepped wooden stand."""
    w, o, L, L2 = "Wood#8a5a34", [], Leaves(), Leaves()
    for i, z in enumerate((.18, .42, .66)):
        y = -.17 + .17 * i
        o += [bx(0, y + (j - 1) * .05, z, .8, .044, .02, w) for j in range(3)] + [bx(s * .36, y, 0, .035, .035, z, w) for s in (-1, 1)]
        for k, x in enumerate((-.24, .02, .27) if i != 2 else (-.14, .18)):
            c = ("b0623a", "e0d8c4", "4f7f8a")[(i + k) % 3]
            o.append(lat([(0, 0), (.055, 0), (.075, .11), (.082, .11), (.082, .125), (.068, .125), (.05, .02), (0, .02)], ("Clay#" if c[0] == "b" else PM) + c, 14).move(x, y, z + .02))
            for q in range(n(9, 20)):
                (L if (i + k) % 2 else L2).add((x, y, z + .13), q * 137.5, 25 + 8 * (q % 8), .22 + .03 * (q % 3), .035 if (i + k) % 2 else .06, 1.1, n(3, 7), .4, 0, .9)
    return o + [L.done("Blade#7fb04a"), L2.done("Blade#4f8f4a")]


def laundryrack():
    """Folding rack with washing."""
    o = [rod([(x, s * .24, 0), (x, -s * .2, .9)], .009, ST, 6) for x in (-.55, .55) for s in (-1, 1)] + [rod([(-.55, y, z), (.55, y, z)], .007, ST, 6) for y, z in ((-.2, .9), (.2, .9), (0, .9), (.02, .45))]
    for i, (x, y, w, h, c) in enumerate(((-.36, -.2, .3, .5, "a9c8dc"), (.02, -.2, .34, .62, "e8dcc4"), (.37, -.2, .26, .44, "d98a78"), (-.3, .2, .4, .6, "8fae8a"), (.22, .2, .5, .5, "d9c27a"))):
        for s in (-1, 1):
            o.append(G.sheet(lambda u, v: (x + w * (u - .5), y + s * (.012 + .02 * (1 - v)) + .008 * sin(u * 11 + i), .9 + .012 - h * (1 - v) * (1 if s < 0 else .6)), n(4, 12), n(2, 6), .006, FB + c))
    return o


def bookshelf():
    w, o = "Wood#7a5232", []
    o += [bx(s * .43, 0, 0, .025, .28, 1.5, w) for s in (-1, 1)] + [bx(0, 0, z, .85, .27, .022, w) for z in (.05, .42, .79, 1.14, 1.478)] + [bx(0, .134, .05, .85, .01, 1.43, w)]
    cs = ("a83a35", "2f5f8a", "4f7a48", "c9a24a", "6a4a7a", "d9d0ba", "7a4a2c")
    for j, z in enumerate((.072, .442, .812, 1.162)):
        x, i = -.4, 0
        while x < (.1 if j == 2 else .22 if j == 3 else .34):
            t, h = .025 + .012 * ((i * 7 + j) % 4), .2 + .02 * ((i * 5 + j * 3) % 4)
            o.append(bx(x + t / 2, -.01, z, t - .003, .17, h, PM + cs[(i * 3 + j) % 7]))
            x, i = x + t, i + 1
    o += [lat([(0, 0), (.05, 0), (.075, .08), (.03, .15), (.04, .18), (.03, .18), (0, .02)], PM + "5f8f9a", 14).move(.26, -.02, .812), bx(.31, -.01, 1.162, .13, .17, .05, PM + "e4dcc8"), bx(.31, -.01, 1.212, .11, .15, .04, PM + "a83a35")]
    return o


def nightstand():
    """Bedside table with a lamp and an alarm clock."""
    w = "Wood#8a5a34"
    o = [bx(0, 0, .12, .46, .38, .4, w, n(0, .005)), bx(0, 0, .52, .5, .42, .025, w, n(0, .006))] + [bx(a * .19, b * .15, 0, .04, .04, .12, w) for a in (-1, 1) for b in (-1, 1)]
    o += [g for z in (.15, .33) for g in (bx(0, -.193, z, .4, .012, .16, "Wood#9c6a40", n(0, .003)), G.sphere(.013, 8, 5, BRASS).move(0, -.206, z + .08))]
    o += [lat([(0, 0), (.06, 0), (.06, .015), (.02, .03), (.035, .1), (.012, .16), (.012, .22), (0, .22)], PM + "5f8f9a", 14).move(-.1, .04, .545), lat([(.1, 0), (.065, .15), (.062, .15), (.096, 0)], FB + "f2dcae*", 18, True).move(-.1, .04, .7)]
    return o + [cyl(.045, .035, .12, -.08, .6, PM + "c4231f", 16, ax="Y"), cyl(.038, .003, .12, -.083, .6, PM + "f4f0e0", 16, ax="Y"), *[G.sphere(.016, 8, 5, BRASS).move(.12 + s * .03, -.06, .648) for s in (-1, 1)], *[cyl(.005, .02, .12 + s * .025, -.06, .545, ST, 5) for s in (-1, 1)]]


def standfan():
    c, d = PL + "e8e4d4", PL + "3f7f9a"
    o = [lat([(0, 0), (.19, 0), (.19, .02), (.06, .045), (.025, .06), (0, .06)], c, 22), cyl(.013, .85, z=.05, m=ST, s=8), bx(0, -.03, .5, .07, .05, .16, c, .006), cyl(.06, .14, 0, -.02, 1.05, c, 14, ax="Y")]
    o += [ring(r, .005, ST, 0, 24, 4, "Y").move(0, y, 1.05) for r, y in ((.225, -.06), (.225, -.11), (.14, -.14), (.05, -.15))]
    o += [rod([(.05 * cos(a), -.15, 1.05 + .05 * sin(a)), (.15 * cos(a), -.137, 1.05 + .15 * sin(a)), (.225 * cos(a), -.11, 1.05 + .225 * sin(a)), (.225 * cos(a), -.06, 1.05 + .225 * sin(a)), (.06 * cos(a), -.03, 1.05 + .06 * sin(a))], .0025, ST, 3) for a in np.linspace(0, 2 * PI, n(14, 40), endpoint=False)]
    for a in (0, 120, 240):
        o.append(poly([(-.02, .02), (.03, .02), (.085, .17), (.02, .2), (-.05, .16)], .005, d).rot("Z", 14).rot("Y", a).move(0, -.085, 1.05))
    return o + [cyl(.032, .03, 0, -.115, 1.05, d, 12, ax="Y")] + [bx(-.02 + .02 * i, -.058, .6, .012, .012, .016, PL + "c4231f" if i == 0 else d) for i in range(3)]


def palmpot():
    """Indoor palm in a glazed pot."""
    o, L = [lat([(0, 0), (.13, 0), (.2, .2), (.19, .34), (.21, .36), (.21, .38), (.17, .38), (.16, .3), (0, .3)], PM + "3f6f7a", 22), cyl(.16, .01, z=.31, m="Soil", s=14)], Leaves()
    for i in range(n(7, 9)):
        a, h = i * 2.4, .85 + .12 * (i % 4)
        p = [(.03 * cos(a), .03 * sin(a), .3), (.09 * cos(a), .09 * sin(a), h * .8), (.22 * cos(a), .22 * sin(a), h + .12), (.36 * cos(a), .36 * sin(a), h + .06)]
        o.append(rod(p, .007, "Bark#7a9a4a", 4))
        for k in range(n(7, 16)):
            t = k / n(6, 15)
            q = [p[1][j] + (p[3][j] - p[1][j]) * t + (.09 * sin(PI * t) if j == 2 else 0) for j in range(3)]
            for s in (-1, 1):
                L.add(tuple(q), math.degrees(a) + s * 62, 18, .24 - .1 * t, .03, .8, n(2, 5), .4, 0, .9)
    return o + [L.done("Blade#5f9a45")]


def basketstack():
    """Woven baskets, one full of eggs."""
    o, p = [], [(0, 0), (.15, 0), (.2, .16), (.21, .16), (.21, .185), (.19, .185), (.14, .015), (0, .015)]
    for x, y, k, c in ((-.2, 0, 1., "c9a05a"), (.2, .02, .9, "b8894a")):
        o += [lat(p, "Straw#" + c, 18).scale(k, k, k).move(x, y, 0), *[ring((.16 + .05 * j / 4) * k, .005, "Straw#a87a3e", (.03 + .036 * j) * k, 18).move(x, y, 0) for j in range(n(3, 5))]]
    o += [lat(p, "Straw#d2ae6a", 18).move(-.2, 0, .1)]
    for i in range(n(9, 16)):
        a, r = i * 2.4, .035 * math.sqrt(i)
        o.append(G.sphere(.026, 8, 6, PM + ("e8cba4", "f2e4cc")[i % 2], 1.3).move(-.2 + r * cos(a), r * sin(a), .24 + .012 * (i % 2)))
    return o + [G.sphere(.055, 10, 7, "Clay#" + ("d9862c", "b0432f")[i % 2]).move(.2 + .08 * cos(i * 1.6), .02 + .08 * sin(i * 1.6), .16) for i in range(4)]


def woodstool():
    w = "Wood#9c6a40"
    return [lat([(0, .41), (.16, .41), (.17, .42), (.17, .44), (.155, .45), (0, .45)], w, 22)] + [rod([(.16 * cos(a), .16 * sin(a), 0), (.1 * cos(a), .1 * sin(a), .42)], .017, w, 7, taper=None) for a in np.arange(4) * PI / 2 + PI / 4] + [rod([(.135 * cos(a), .135 * sin(a), .17), (.135 * cos(a + PI / 2), .135 * sin(a + PI / 2), .17)], .01, w, 6) for a in np.arange(4) * PI / 2 + PI / 4]


def bookstack():
    o, z = [], 0
    for i, (w, d, h, c, r) in enumerate(((.26, .19, .035, "2f5f8a", 4), (.24, .18, .028, "a83a35", -7), (.21, .15, .04, "4f7a48", 10), (.18, .13, .022, "d9b24a", -3))):
        o += mv([bx(0, 0, 0, w, d, .004, PM + c), bx(0, 0, h - .004, w, d, .004, PM + c), bx(-w / 2 + .003, 0, 0, .006, d, h, PM + c), bx(.004, 0, .004, w - .012, d - .012, h - .008, PM + "f0ead8")], 0, 0, z, r)
        z += h
    return o


def flowervase():
    o, L = [lat([(0, 0), (.04, 0), (.065, .07), (.05, .13), (.025, .17), (.035, .2), (.029, .2), (.02, .17), (0, .02)], PM + "3f7f9a", 20)], Leaves()
    for i in range(n(7, 11)):
        a, r, h = i * 2.4, .035 + .012 * (i % 4), .34 + .035 * (i % 3)
        p = (r * 1.8 * cos(a), r * 1.8 * sin(a), h)
        o += [rod([(0, 0, .17), (r * .7 * cos(a), r * .7 * sin(a), .27), p], .0025, PM + "5a8a45", 3), G.sphere(.012, 7, 5, PM + "e8b52c").move(*p)]
        o += [g for k in range(5) for g in [G.sphere(.017, 6, 4, PM + ("e8728f", "f4f0e4", "e89a3a")[i % 3], .5).move(p[0] + .02 * cos(k * 1.257), p[1] + .02 * sin(k * 1.257), p[2])]]
        L.add((0, 0, .18), math.degrees(a) + 40, 55, .15, .03, .8, n(2, 5), .4, 0, .9)
    return o + [L.done("Blade#5f9a45")]


def mealset():
    """Rice, curry, fried egg and a glass on a tray."""
    o = [lat([(0, 0), (.2, 0), (.215, .018), (.209, .018), (.196, .006), (0, .006)], PM + "c9402f", 28)]
    bowl = lambda x, y, r, c, f: [lat([(0, 0), (r * .5, 0), (r, .045), (r * .94, .045), (r * .5, .008), (0, .008)], PM + c, 18).move(x, y, .007), cyl(r * .85, .004, x, y, .042, PL + f, 16)]  # noqa: E731
    o += [lat([(0, 0), (.06, 0), (.09, .012), (.088, .016), (.055, .006), (0, .006)], PM + "f2eee0", 22).move(-.06, -.06, .007), G.sphere(.055, 12, 7, PM + "fbf8ee", .55).move(-.07, -.055, .02), poly(oval(0, 0, .035, .03, 12), .004, PM + "fdfbf2").rot("X", 90).move(-.055, -.06, .053), G.sphere(.013, 8, 5, PM + "f0a020", .6).move(-.055, -.06, .056)]
    o += bowl(.09, -.03, .058, "a9c8d8", "c9642a") + bowl(.0, .1, .052, "f2eee0", "7f9a3a")
    return o + [cyl(.026, .085, -.12, .08, .007, "Glass#d9a05a", 12, .031), rod([(.1, -.13, .012), (-.02, -.15, .012)], .004, ST, 5), G.sphere(.016, 8, 5, ST, .4).move(.11, -.128, .014)]


def teaset():
    w, b = PM + "f2eee0", PM + "2f5f9a"
    o = [lat([(0, 0), (.17, 0), (.18, .014), (.172, .014), (0, .005)], "Wood#7a4a2c", 24), lat([(0, 0), (.04, 0), (.065, .045), (.05, .09), (.026, .1), (0, .1)], w, 20).move(0, .03, .008), lat([(0, 0), (.027, 0), (.02, .014), (.006, .018), (.009, .03), (0, .034)], w, 14).move(0, .03, .106), ring(.056, .003, b, .07, 20).move(0, .03, 0)]
    o += [rod([(.055, .03, .045), (.09, .03, .06), (.105, .03, .1)], .009, w, 8), rod([(-.052, .03, .085), (-.095, .03, .08), (-.09, .03, .04), (-.058, .03, .035)], .005, w, 6)]
    for a in (-2.5, -1.57, -.6):
        x, y = .115 * cos(a), .115 * sin(a)
        o += [lat([(0, 0), (.015, 0), (.027, .035), (.024, .035), (.013, .005), (0, .005)], w, 14).move(x, y, .012), cyl(.021, .002, x, y, .036, PL + "b0742c", 12), ring(.0265, .0015, b, .04, 14).move(x, y, 0)]
    return o


def bottles():
    """Fish sauce, chilli and soy in a wire caddy."""
    o = [bx(0, 0, .008, .26, .12, .006, ST), *[rod([(s * .13, -.06, .012), (s * .13, -.06, .09), (s * .13, .06, .09), (s * .13, .06, .012)], .003, ST, 4) for s in (-1, 1)], *[rod([(-.13, y, .09), (.13, y, .09)], .003, ST, 4) for y in (-.06, .06)], rod([(0, -.0, .012), (0, 0, .27), (.03, 0, .29), (0, 0, .31), (-.03, 0, .29), (0, 0, .27)], .004, ST, 5)]
    o += [bx(a * .12, b * .05, 0, .012, .012, .008, RB) for a in (-1, 1) for b in (-1, 1)]
    for x, y, c, k in ((-.085, -.02, "6a2f14", "c4231f"), (.085, -.02, "b0432f", "4f8f4a"), (-.045, .025, "2a1a14", "e8b52c"), (.045, .025, "d9b24a", "2f6fb5")):
        o += [lat([(0, 0), (.026, 0), (.027, .01), (.027, .12), (.011, .155), (.011, .19), (0, .19)], "Glass#" + c, 14).move(x, y, .014), cyl(.013, .016, x, y, .203, PL + k, 10), cyl(.022, .1, x, y, .02, PL + c, 12), cyl(.0275, .055, x, y, .055, PM + "f2e8c8", 14)]
    return o


def typewriter():
    c, d = PM + "3f6f62", PL + "e8e4d4"
    o = [G.prism([(-.16, 0), (.15, 0), (.15, .1), (.02, .1), (-.16, .035)], .33, n(0, .006), 1, c).rot("Z", 90), cyl(.02, .4, -.2, .1, .125, RB, 14, ax="X"), *[cyl(.024, .02, s * .21 - .01, .1, .125, PL + "1c1c1c", 12, ax="X") for s in (-1, 1)], bx(0, .12, .1, .22, .003, .2, PM + "f7f4ea")]
    for r in range(4):
        for i in range(10):
            o.append(cyl(.0095, .008, -.125 + .0275 * i + .006 * r, -.135 + .033 * r, .043 + .012 * r, d, n(6, 12)))
    return o + [bx(0, -.16, .03, .17, .014, .012, d)] + ([bx(-.02 * (i % 2), .118, .16 + .018 * i, .16, .001, .003, PL + "3a3a3a") for i in range(7)])


def fruitbowl():
    o = [lat([(0, 0), (.06, 0), (.06, .015), (.1, .03), (.17, .085), (.164, .087), (.09, .036), (0, .025)], "Wood#8a5a34", 22)]
    for i, (x, y, z, r, c) in enumerate(((-.07, .02, .085, .042, "d9402f"), (.03, .07, .085, .042, "e89a2c"), (.07, -.02, .085, .044, "8fae3a"), (-.02, -.06, .085, .042, "e89a2c"), (0, .005, .135, .045, "c4302f"))):
        o += [G.sphere(r, n(10, 20), n(7, 12), PL + c, .93).move(x, y, z), cyl(.003, .016, x, y, z + r * .86, "Bark#5a3a20", 5)]
    b = [(.11 * cos(a), -.1 + .0 * a, .1 + .1 * sin(a)) for a in np.linspace(-.5, 1.9, n(6, 14))]
    return o + [rod([(p[0], p[1] + .02 * k, p[2]) for p in b], .017, PL + "e8c42c", 7) for k in (0, 1.6)]


def deskfiles():
    """Letter trays with papers, a cup of pens."""
    o = []
    for z in (0, .075):
        o += [bx(0, 0, z, .25, .33, .004, PM + "3a4045"), *[bx(s * .123, 0, z, .004, .33, .045, PM + "3a4045") for s in (-1, 1)], bx(0, .163, z, .25, .004, .045, PM + "3a4045"), bx(.004, -.004, z + .004, .21, .297, .022, PM + "f4f0e2").rot("Z", 1.5)]
    o += [bx(s * .12, y, .045, .005, .005, .034, ST) for s in (-1, 1) for y in (-.14, .15)] + [bx(0, -.02, .101, .2, .28, .003, PM + "e8c98a").rot("Z", -5)]
    o += [lat([(0, 0), (.036, 0), (.036, .095), (.032, .095), (.032, .005), (0, .005)], PL + "2f5f8a", 14).move(.2, .08, 0)]
    return o + [rod([(.2 + .01 * cos(a), .08 + .01 * sin(a), .01), (.2 + .03 * cos(a), .08 + .03 * sin(a), .16)], .0035, PL + c, 5) for a, c in ((0, "c4231f"), (1.5, "2a2a2a"), (3, "e8b52c"), (4.5, "2f6fb5"))]


# ---------------------------------------------------------------- the list: number on the sheet, model, title, builder, radius for people and cars (0 = none), mass, stands in rooms as an obstacle

CATALOG = [
    (1, "bench", "ม้านั่งเหล็กหล่อ", bench, .7, 45, 0), (2, "lamp", "เสาไฟถนน", streetlamp, .25, 140, 0), (3, "postbox", "ตู้ไปรษณีย์", postbox, .34, 90, 1), (4, "bin", "ถังขยะมีล้อ", wheeliebin, .36, 14, 1),
    (5, "bussign", "ป้ายรถเมล์", bussign, .15, 40, 0), (6, "busshelter", "ศาลารอรถเมล์", busshelter, 1.7, 700, 0), (7, "bicycle", "จักรยานแม่บ้าน", bicycle, .5, 16, 0), (8, "scooter", "สกูตเตอร์คลาสสิก", scooter, .5, 95, 1),
    (9, "cone", "กรวยจราจร", cone, .2, 4, 0), (10, "barrier", "แผงเหล็กกั้น", crowdbarrier, .9, 30, 0), (11, "bollard", "เสากันรถ", bollard, .18, 220, 0), (12, "trafficlight", "ไฟจราจร", trafficlight, .25, 160, 0),
    (13, "powerpole", "เสาไฟฟ้า", powerpole, .28, 500, 0), (14, "cabinet", "ตู้ไฟฟ้า", cabinet, .55, 260, 1), (15, "hydrant", "หัวดับเพลิง", hydrant, .22, 130, 0), (16, "manhole", "ฝาท่อลายบัว", manhole, 0, 60, 0),
    (17, "bougain_pot", "เฟื่องฟ้าในกระถาง", bougainvillea, .32, 35, 1), (18, "fence", "รั้วหัวเสาทอง", fence, 1.0, 420, 0), (19, "spirithouse", "ศาลพระภูมิ", spirithouse, .5, 160, 0), (20, "tuk_old", "ตุ๊กตุ๊กจอดพัก", tuktuk, 1.0, 650, 0),
    (21, "cart0", "รถเข็นก๋วยเตี๋ยว", noodlecart, 1.0, 120, 0), (22, "umbrella", "ร่มแม่ค้า", umbrella, .25, 30, 0), (23, "scale", "ตาชั่ง", scale, .18, 8, 0), (24, "cooler", "ลังน้ำแข็ง", cooler, .36, 12, 1),
    (25, "mangoes", "กระด้งมะม่วง", mangoes, 0, 6, 0), (26, "shoulderpole", "หาบสาแหรก", shoulderpole, .5, 8, 0), (27, "pinecrate", "ลังสับปะรด", pinecrate, .34, 20, 0), (28, "bananas", "เครือกล้วย", bananas, 0, 9, 0),
    (29, "grill", "เตาปิ้งถ่าน", grill, .5, 22, 1), (30, "wok", "กระทะเหล็ก", wok, 0, 3, 0), (31, "steamer", "เข่งนึ่ง", steamer, 0, 2, 0), (32, "stockpot", "หม้อสต๊อก", stockpot, 0, 4, 0), (33, "mortar", "ครกดินเผา", mortar, 0, 6, 0),
    (34, "rabbit", "กระต่ายขูดมะพร้าว", coconutrabbit, 0, 5, 0), (35, "teajar", "โหลชาเย็น", teajar, 0, 6, 0), (36, "leafpacket", "ขนมห่อใบตอง", leafpacket, 0, 1, 0), (37, "redstool", "เก้าอี้พลาสติก", redstool, .2, 2, 0),
    (38, "iceshaver", "เครื่องไสน้ำแข็ง", iceshaver, 0, 14, 0), (39, "ricesack", "กระสอบข้าวเปิดปาก", ricesack, .3, 40, 0), (40, "fishtrap", "ไซดักปลา", fishtrap, .24, 3, 0),
    (41, "rattanchair", "เก้าอี้หวาย", rattanchair, .36, 8, 0), (42, "woodtable", "โต๊ะขากลึง", woodtable, .6, 30, 1), (43, "glasscabinet", "ตู้กับข้าว", glasscabinet, .5, 70, 1), (44, "tablefan", "พัดลมตั้งโต๊ะ", tablefan, 0, 5, 0),
    (45, "retrotv", "โทรทัศน์จอตู้", retrotv, 0, 18, 0), (46, "radio", "วิทยุทรานซิสเตอร์", radio, 0, 2, 0), (47, "telephone", "โทรศัพท์แป้นหมุน", telephone, 0, 2, 0), (48, "wallclock", "นาฬิกาแขวน", wallclock, 0, 2, 0),
    (49, "ricecooker", "หม้อหุงข้าว", ricecooker, 0, 3, 0), (50, "tiffin", "ปิ่นโต", tiffin, 0, 2, 0), (51, "waterfilter", "ถังกรองน้ำลายบัว", waterfilter, 0, 12, 0), (52, "dragonjar", "โอ่งมังกร", dragonjar, .4, 90, 1),
    (53, "sewing", "จักรเย็บผ้า", sewingmachine, .5, 45, 1), (54, "retrofridge", "ตู้เย็นโบราณ", retrofridge, .4, 80, 1), (55, "cashregister", "เครื่องคิดเงิน", cashregister, 0, 15, 0), (56, "displaycase", "ตู้ขนมไม้", displaycase, .65, 45, 1),
    (57, "cushion", "หมอนขวาน", trianglecushion, 0, 4, 0), (58, "reedmat", "เสื่อกก", rolledmat, 0, 3, 0), (59, "bamboolamp", "โคมไม้ไผ่", bamboolamp, 0, 2, 0), (60, "shutters", "บานเกล็ดไม้", windowshutters, 0, 25, 0),
    (61, "forklift", "รถโฟล์กลิฟต์", forklift, .95, 2600, 1), (62, "palletjack", "รถลากพาเลต", palletjack, .4, 75, 0), (63, "pallet", "พาเลตไม้", pallet, .6, 22, 0), (64, "crate", "ลังไม้", crate, .55, 30, 1),
    (65, "drum", "ถังน้ำมัน", drum, .32, 40, 1), (66, "ibc", "ถังไอบีซี", ibctank, .65, 400, 1), (67, "cabledrum", "ม้วนสายไฟ", cabledrum, .45, 160, 1), (68, "bigtyre", "ยางรถใหญ่", bigtyre, .4, 60, 1),
    (69, "toolcabinet", "ตู้เครื่องมือ", toolcabinet, .4, 60, 1), (70, "workbench", "โต๊ะช่าง", workbench, .8, 70, 1), (71, "drillpress", "สว่านแท่น", drillpress, 0, 30, 0), (72, "compressor", "ปั๊มลม", compressor, .5, 70, 1),
    (73, "vise", "ปากกาจับงาน", vise, 0, 12, 0), (74, "drill", "สว่านไร้สาย", cordlessdrill, 0, 2, 0), (75, "stepladder", "บันไดพับ", stepladder, .35, 9, 1), (76, "hardhat", "หมวกนิรภัย", hardhat, 0, 1, 0),
    (77, "trolleyjack", "แม่แรงตะเข้", trolleyjack, 0, 28, 0), (78, "generator", "เครื่องปั่นไฟ", generator, .36, 45, 1), (79, "wheelbarrow", "รถเข็นปูน", wheelbarrow, .45, 16, 0), (80, "extinguisher", "ถังดับเพลิง", extinguisher, .12, 9, 0),
    (81, "tent", "เต็นท์โดม", tent, 1.1, 12, 0), (82, "campchair", "เก้าอี้สนาม", campchair, .35, 5, 0), (83, "backpack", "เป้เดินป่า", backpack, .22, 9, 0), (84, "bedroll", "ถุงนอนม้วน", bedroll, 0, 2, 0),
    (85, "lantern", "ตะเกียงรั้ว", lantern, 0, 2, 0), (86, "flashlight", "ไฟฉาย", flashlight, 0, 1, 0), (87, "binoculars", "กล้องส่องทางไกล", binoculars, 0, 1, 0), (88, "compass", "เข็มทิศ", compass, 0, 1, 0),
    (89, "kettle", "กาเคลือบ", kettle, 0, 1, 0), (90, "campstove", "เตาแคมป์", campstove, 0, 1, 0), (91, "canteen", "กระติกน้ำทหาร", canteen, 0, 1, 0), (92, "firstaid", "กระเป๋าปฐมพยาบาล", firstaid, 0, 2, 0),
    (93, "ropebundle", "เชือกมัด", ropebundle, 0, 2, 0), (94, "firewood", "มัดฟืน", firewood, 0, 9, 0), (95, "stump", "ตอไม้", stump, .4, 300, 0), (96, "campfire", "กองไฟ", campfire, .5, 90, 0),
    (97, "longtail", "เรือไม้ผูกผ้าสามสี", longtail, 0, 260, 0), (98, "lifebuoy", "ห่วงชูชีพ", lifebuoy, 0, 3, 0), (99, "mooring", "เสาผูกเรือ", mooringpost, .16, 200, 0), (100, "fern", "เฟินข้าหลวง", fern, 0, 3, 0),
    # 101-130 are not on the sheets: more to fill the rooms with
    (101, "picchedi", "ภาพเจดีย์ยามเย็น", picchedi, 0, 2, 0),
    (102, "picriver", "ภาพเรือในแม่น้ำ", picriver, 0, 2, 0),
    (103, "picflower", "ภาพดอกบัว", picflower, 0, 1, 0),
    (104, "calendar", "ปฏิทินแขวน", calendar, 0, 1, 0),
    (105, "wallshelf", "ชั้นติดผนัง", wallshelf, 0, 5, 0),
    (106, "mirror", "กระจกเงา", mirror, 0, 3, 0),
    (107, "ngophat", "งอบแขวนผนัง", ngophat, 0, 1, 0),
    (108, "wallfan", "พัดลมติดผนัง", wallfan, 0, 4, 0),
    (109, "clothesrail", "ราวแขวนเสื้อ", clothesrail, 0, 4, 0),
    (110, "noticeboard", "กระดานข่าว", noticeboard, 0, 4, 0),
    (111, "menuboard", "กระดานเมนู", menuboard, 0, 3, 0),
    (112, "platerack", "ชั้นคว่ำจาน", platerack, 0, 6, 0),
    (113, "broomset", "ไม้กวาดกับถังน้ำ", broomset, 0, 3, 0),
    (114, "sandals", "รองเท้าแตะ", sandals, 0, 1, 0),
    (115, "plantstand", "ชั้นวางกระถาง", plantstand, 0.45, 14, 1),
    (116, "laundryrack", "ราวตากผ้า", laundryrack, 0.5, 6, 0),
    (117, "bookshelf", "ชั้นหนังสือ", bookshelf, 0.45, 40, 1),
    (118, "nightstand", "ตู้หัวเตียง", nightstand, 0.3, 14, 1),
    (119, "standfan", "พัดลมตั้งพื้น", standfan, 0.22, 5, 0),
    (120, "palmpot", "ปาล์มในกระถาง", palmpot, 0.25, 16, 1),
    (121, "basketstack", "ตะกร้าไข่กับผลไม้", basketstack, 0, 4, 0),
    (122, "woodstool", "เก้าอี้ไม้กลม", woodstool, 0, 4, 0),
    (123, "bookstack", "กองหนังสือ", bookstack, 0, 2, 0),
    (124, "flowervase", "แจกันดอกไม้", flowervase, 0, 1, 0),
    (125, "mealset", "สำรับข้าว", mealset, 0, 1, 0),
    (126, "teaset", "ชุดน้ำชา", teaset, 0, 2, 0),
    (127, "bottles", "พวงเครื่องปรุง", bottles, 0, 2, 0),
    (128, "typewriter", "เครื่องพิมพ์ดีด", typewriter, 0, 9, 0),
    (129, "fruitbowl", "ชามผลไม้", fruitbowl, 0, 2, 0),
    (130, "deskfiles", "ถาดเอกสาร", deskfiles, 0, 2, 0),
]
# These keep their names and places in the set `props`, because the map, the lights and the power lines already know them.
OLD = {"bench", "lamp", "bin", "barrier", "trafficlight", "powerpole", "spirithouse", "cart0", "crate"}


def extent(name):
    """(low corner, high corner) of the light version."""
    if name not in _BOX:
        keep = {k: NS[k] for k in ("geo", "HD", "R")}
        NS.update(geo=g0, HD=False, R=np.random.default_rng(1))
        gs = flat(next(c[3] for c in CATALOG if c[1] == name)())
        b = np.array([g.bounds() for g in gs])
        for g in gs:
            g.bm.free()
        NS.update(keep)
        _BOX[name] = b[:, 0].min(0), b[:, 1].max(0)
    return _BOX[name]


_BOX = {}
AIR = False                                      # set by pack.py: held in the hand, no ground below that darkens it
EXACT = False                                    # set by pack.py while a prop is packed
SOLID = {c[1] for c in CATALOG if c[6]}


def add(P, old):
    for no, name, title, fn, radius, mass, _ in CATALOG:
        if (name in OLD) == old:
            k = {"radius": radius, "mass": mass} if radius else {"mass": mass}
            size = {"lamp": 7, "powerpole": 10, "trafficlight": 5}.get(name) or 1
            kind = "pole" if size > 1 else "prop0" if name == "longtail" else "prop"
            far = 1.4 if size > 1 else float(max(np.subtract(*extent(name)[::-1])))
            if kind == "prop" and far < .9:
                kind = "small"
            P.add(name, fn, kind, l1=(.07 * far, .3), l2=(.2 * far, .15), no=no, title=title, **k)
