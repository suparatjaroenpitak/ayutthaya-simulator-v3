"""One hundred and thirty props of Ayutthaya's streets, markets, homes, workshops and camp sites, modelled from five reference sheets with the im3d kits.
Every function builds one prop at the origin (metres, Z up, front = -Y, standing on z = 0 unless noted). The same function gives the
light version and the ultra version: n(a, b) picks the segment count, HD adds what can only be seen from close by.
CATALOG at the end lists the number on the sheet, the name of the model, its Thai title and its game data."""
import json
import math
from pathlib import Path
import numpy as np
from im3d import geo as g0
import architecture_kit as ak
import hard_surface_kit as hk
import ultra

NS = {}                                          # namespace of make_world.py: geo, HD and the dice change with the detail level
PI, sin, cos = math.pi, math.sin, math.cos


ART = json.loads((Path(__file__).parent / "data/art.json").read_text())       # ornament scanned from the reference pictures


class _Geo:
    def __getattr__(s, k):
        return getattr(NS["geo"], k)


G = _Geo()
hd = lambda: NS["HD"]                                                        # noqa: E731
n = lambda a, b: b if NS["HD"] else a                                         # noqa: E731
rnd = lambda *a: NS["R"].uniform(*a)                                          # noqa: E731
PM, PL, WD, PW, ST, RB, FB = ("PaintedMetal#", "Plastic#", "Wood#", "PaintedWood#", "Steel", "Rubber#37383a", "Fabric#")
IRON, BRASS, DARK = "Steel#5a5651", "Steel#c9a25a", "PaintedMetal#24272a"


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
                s.F.append((j, j + 3, j + 4, j + 1))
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


def art(name, m, t=.002, cell=0, flip=False, pick=None, s=1):
    """Ornament that was scanned from the reference picture (tools/trace_art.py), flat in XZ, front = -Y. cell = cut into squares, so it can be wrapped."""
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    V, F = [], []
    for L in ART[name]["hi" if hd() else "lo"]:
        if pick and not pick(*np.mean(L[0], 0)):
            continue
        L = [[((-x if flip else x) * s, y * s) for x, y in q] for q in L]
        P, b = [p for q in L for p in q], len(V)
        V += [(x, -t, z) for x, z in P] + [(x, 0, z) for x, z in P]
        for f in tessellate_polygon([[Vector((x, z, 0)) for x, z in q] for q in L]):
            a, c, e = (P[i] for i in f)
            w = (c[0] - a[0]) * (e[1] - a[1]) - (c[1] - a[1]) * (e[0] - a[0])
            if abs(w) > 1e-10:
                F.append([b + i for i in (f if w > 0 else f[::-1])])
        i0 = 0
        for q in L:
            k, ar = len(q), sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(q, q[1:] + q[:1]))
            cw = (ar < 0) != (i0 > 0)
            if hd() or k > 7:
                for i in range(k):
                    u, v = b + i0 + i, b + i0 + (i + 1) % k
                    f = [u, u + len(P), v + len(P), v]
                    F.append(f[::-1] if cw else f)
            i0 += k
    g = ultra.mesh(V, F, [[(V[i][0], V[i][2]) for i in f] for f in F], m)
    if cell:
        import bmesh
        for ax in (0, 2):
            q = [v.co[ax] for v in g.bm.verts]
            for c in np.arange(math.ceil(min(q) / cell) * cell, max(q), cell):
                co, no = [0, 0, 0], [0, 0, 0]
                co[ax], no[ax] = float(c), 1
                bmesh.ops.bisect_plane(g.bm, geom=g.bm.verts[:] + g.bm.edges[:] + g.bm.faces[:], plane_co=co, plane_no=no)
    g.smooth = 25
    return g


def frame(pts, z0, z1, a0, a1, m, t, back=0.):
    """Side wall of a stool or a frame: shape of (x, z) points, leaning from half width a0 at z0 to a1 at z1; x is given as a share of that width."""
    w = lambda z: a0 + (a1 - a0) * (z - z0) / (z1 - z0)  # noqa: E731
    g = poly([(x, z) for x, z in pts], t, m)
    for v in g.bm.verts:
        v.co = (v.co.x * w(v.co.z), v.co.y - w(v.co.z) * (1 - back) + t / 2, v.co.z)
    g.bm.normal_update()
    return g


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
    c, y, R = "Concrete#b9b2a4", PM + "e0a81c", .16
    p = [(0, 0), (R, 0), *[(R, z) for z in np.linspace(.02, .63, n(5, 14))], *[(R * cos(a), .63 + .15 * sin(a)) for a in np.linspace(.2, PI / 2 - .05, n(5, 12))], (0, .78)]
    return [lat(p, c, 24)] + [lat([(R - .004, a), (R + .0025, a + .001), (R + .0025, a + .094), (R - .004, a + .095)], y, 22, True) for a in (.34, .51)]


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
    m, o = PM + "a8281f", []
    o += [lat([(0, 0), (.18, 0), (.18, .04), (.172, .046), (.13, .046), (.126, .07), (.112, .085), (.108, .1), (.108, .33), (.122, .34), (.126, .352), (.122, .364), (.108, .372), (.108, .54), (.118, .555), (.145, .558), (.15, .566), (.15, .586), (.145, .592), (.15, .598), (.15, .618), (.142, .626), (.126, .63), (.12, .66), (.1, .7), (.07, .73), (.034, .745), (.034, .758), (0, .76)], m, 26)]
    o += [cyl(.022, .04, z=.757, m=m, s=5), *bolts([(.153 * cos(a), .153 * sin(a), .046) for a in np.arange(8) * PI / 4 + .2], .015, .7, "Steel#8a4a3a"), *bolts([(.133 * cos(a), .133 * sin(a), .626) for a in np.arange(8) * PI / 4 + .2], .012, .8, m)]
    def nozzle(R_, L):
        q = [cyl(R_, L, m=m, s=18), lat([(0, L), (R_ * 1.28, L), (R_ * 1.3, L + .006), (R_ * 1.3, L + .03), (R_ * 1.15, L + .034), (R_ * 1.15, L + .06), (R_ * .8, L + .068), (R_ * .4, L + .07), (0, L + .07)], m, 20), cyl(R_ * .33, .03, z=L + .068, m=m, s=5), ring(R_ * 1.02, .006, "Steel#3a2f2c", L - .006, 20)]
        return q + [bx(R_ * 1.3 * cos(a), R_ * 1.3 * sin(a), L + .006, .012, .012, .024, m) for a in np.arange(4) * PI / 2 + .78]
    for s in (-1, 1):
        o += mv(nozzle(.052, .09), s * .09, 0, .45, ry=90 * s)
        P = [(s * (.235 - .075 * (i / 8) ** 1.2), -.045 - .05 * sin(PI * i / 8), .4 - .17 * sin(PI * min(1, i / 8 * 1.02)) ** .7 + .0 * i) for i in range(9)]
        K_ = n(9, 18)
        for i in range(K_):
            t = i / (K_ - 1) * 7.99
            a, b, f = P[int(t)], P[min(8, int(t) + 1)], t % 1
            g = ring(.0105, .0032, "Steel#5a4236", 0, n(6, 10), n(3, 5), "XY"[i % 2])
            o.append(g.scale(1, 1, 1.35).move(*[a[k] + (b[k] - a[k]) * f for k in range(3)]))
    return o


def manhole():
    m, p = "PaintedMetal#5c5048", "PaintedMetal#a98468"
    o = [lat([(0, 0), (.36, 0), (.36, .03), (.352, .036), (.325, .036), (.322, .03), (.315, .03), (.312, .035), (.298, .035), (.294, .029), (0, .029)], m, 36)]
    o += [lat([(a, .03), (a + .003, .0385), (b - .003, .0385), (b, .03)], p, 36, True) for a, b in ((.3, .311), (.328, .35))]
    o += mv(art("lotuslid", p, .0065), 0, 0, .029, rx=-90)
    for a in (0, 90, 180, 270):
        o += mv([bx(0, .262, .029, .13, .05, .007, p, .003), bx(0, .262, .0365, .088, .022, .002, PL + "0c0b0a")], r=a)
    return o + [bx(.3605, 0, .004, .004, .003, .028, p).rot("Z", 360 / n(18, 40) * i) for i in range(n(18, 40))]


def bougainvillea():
    pot = [(0, 0), (.165, 0), (.17, .01), (.225, .14), (.258, .29), (.255, .35), (.285, .36), (.292, .375), (.29, .41), (.28, .42), (.25, .42), (.238, .37), (0, .365)]
    o = [lat(pot, "Clay#a86440", 22), lat([(.256, .332), (.264, .336), (.262, .345), (.254, .35)], "Clay#a86440", 22, True), cyl(.24, .02, z=.355, m="Soil", s=14)]
    L = [Leaves(), Leaves()]
    F, C, W = [Leaves(), Leaves(), Leaves()], Leaves(), []
    k = n(16, 30)
    for i in range(k):
        a, e = i * 2.4, 1.35 - 1.15 * ((i + .5) / k) ** .9
        d = np.array((cos(a) * cos(e), sin(a) * cos(e), sin(e)))
        l = rnd(.4, .56)  # noqa: E741
        P = [np.array((.03 * cos(a), .03 * sin(a), .36)) + d * l * t + np.array((0, 0, .05 * t - .13 * t * t * cos(e))) for t in (0, .35, .7, 1)]
        W.append(rod([tuple(q) for q in P], .008, "Bark", 4, taper=lambda t: 1 - .7 * t))
        for t in np.linspace(.3, 1, n(4, 9)):
            q = P[0] + (P[3] - P[0]) * t
            for _ in range(n(3, 5)):
                L[i % 2].add(q + rnd(-.05, .05, 3), rnd(0, 360), rnd(-25, 45), rnd(.05, .085), rnd(.035, .05), .5, n(2, 4))
            if t > .45:
                for _ in range(n(2, 5) if t > .75 else n(1, 2)):   # three papery bracts round a small white flower
                    c, y = q + rnd(-.075, .075, 3) + d * .03, rnd(0, 360)
                    for j in range(3):
                        F[int(rnd(0, 3))].add(c, y + 120 * j, rnd(20, 60), n(.058, .046), n(.055, .044), -.5, n(2, 4), .3, tip=.8)
                    if hd():
                        for j in range(2):
                            C.add(c, y + 60 + 180 * j, 70, .022, .006, 0, 2)
    return o + W + [L[0].done("Blade#86a84e"), L[1].done("Blade#6c9440")] + [f.done("Blade#" + c) for f, c in zip(F, ("e0489a", "d03888", "ee66ae"))] + ([C.done("Blade#f4ecd0")] if hd() else [])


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
    w, au, red = "Plaster#e4dac4", "Gold#e0b050", "RoofTile#8a3a24"
    o = [bx(0, 0, 0, .74, .74, .1, w, .01), bx(0, 0, .1, .6, .6, .1, w, .01), bx(0, 0, .2, .5, .5, .05, w, .01)]
    o += [g0.loft([[(-a, -a, z), (a, -a, z), (a, a, z), (-a, a, z)] for z, a in ((.25, .2), (.9, .145), (.94, .16))], w), *[g for r in (0, 90, 180, 270) for g in mv([mv(art("gold_leaf", au, .006, s=1.25), 0, -.198, .29, rx=-4.8), mv(art("gold_leaf", au, .006, s=1.1), 0, -.166, .64, rx=-4.8)], r=r)], *[bx(0, 0, z, a, a, h, w, .006) for z, a, h in ((.25, .44, .03), (.28, .42, .02), (.86, .33, .02), (.9, .36, .03))], bx(0, 0, .94, .4, .4, .05, w, .01), bx(0, 0, .99, .56, .56, .05, w, .012), bx(0, 0, 1.04, .8, .8, .06, w, .012), bx(0, 0, 1.095, .7, .7, .02, au)]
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
    s, o, dk = "Steel#a3a6a4", [], "PaintedMetal#6b5a4c"
    # body: sheet metal box in a steel frame, belly to the knee
    o += [bx(0, 0, .46, 1.72, .78, .03, s), bx(0, 0, .98, 1.84, .9, .035, s, .006), bx(0, 0, .96, 1.8, .86, .02, dk)]
    o += [bx(0, e * .39, .49, 1.7, .02, .48, body) for e in (-1, 1)] + [bx(q * .85, 0, .49, .02, .78, .48, body) for q in (-1, 1)]
    o += [bx(x, e * .405, .47, .035, .018, .5, s, .002) for x in (-.84, -.28, .28, .84) for e in (-1, 1)] + [bx(0, e * .405, z, 1.72, .018, .035, s, .002) for z in (.465, .935) for e in (-1, 1)] + [bx(x + .28, -.402, .5, .5, .006, .43, body, .003) for x in (-.84, -.28, .28)]
    o += [rod([(x, y, .5), (x, y, 2.05)], .018, s, 7) for x in (-.84, .84) for y in (-.4, .4)] + [bx(0, e * .4, 2.03, 1.72, .025, .025, s) for e in (-1, 1)] + [bx(e * .84, 0, 2.03, .025, .82, .025, s) for e in (-1, 1)]
    o += [rod([(.88 * e, -.43, 1.0), (1.03 * e, -.43, 1.015), (1.06 * e, -.38, 1.02), (1.06 * e, .38, 1.02), (1.03 * e, .43, 1.015), (.88 * e, .43, 1.0)], .016, s, 7) for e in (-1, 1)]
    # canopy of cloth over hoops with a scalloped valance
    k = n(16, 84)
    sag = lambda u: .018 * (abs(sin(u * 4 * PI)) ** .6) if hd() else 0  # noqa: E731
    f = g0.sheet(lambda u, v: (2.1 * (u - .5), 1.24 * (v - .5), 2.06 + .22 * (1 - (2 * v - 1) ** 2) ** .8 - .018 + sag(u)), n(8, 48), n(6, 14), .01, cloth)
    f.smooth = 80
    o.append(f)
    for y, x0, x1, ax in ((-.62, -1.05, 1.05, 0), (.62, -1.05, 1.05, 0), (-1.05, -.62, .62, 1), (1.05, -.62, .62, 1)):
        nn = round((x1 - x0) / .15)
        q = g0.sheet(lambda u, v, y=y, x0=x0, x1=x1, nn=nn: (x0 + (x1 - x0) * u, y * (1 + .012 * (1 - v)) + (.006 * sin(u * nn * 2 * PI) * (1 - v) if hd() else 0), 2.065 - (1 - v) * (.085 + .045 * abs(sin(u * PI * nn)) ** .7)), k if not ax else k * 5 // 8, n(1, 3), .006, cloth)
        q.smooth = 80
        o.append(q.rot("Z", -90) if ax else q)
    # two big spoked wheels outside the long sides, a castor at each corner of the far end
    R = .385
    for e in (-1, 1):
        o += mv(spokewheel(R, k=18, w=.05), -.34, e * .47, R, 90) + [lat([(0, -.05), (.03, -.05), (.036, -.02), (.036, .02), (.03, .05), (0, .05)], s, 14).rot("X", 90).move(-.34, e * .47, R), *[bx(-.34 + d * .09, e * .415, .3, .03, .012, .18, dk) for d in (-1, 1)]]
        o += mv([*mv(wheel(.085, .035, hub=ST, s=n(12, 20)), 0, 0, .085), *[bx(d * .03, 0, .085, .006, .05, .16, dk) for d in (-1, 1)], bx(0, 0, .24, .075, .07, .012, dk), cyl(.016, .22, 0, 0, .245, dk, 8)], .72, e * .33)
        o += [rod([(-.72, e * .34, .47), (-.74, e * .34, .02)], .016, dk, 6), cyl(.024, .025, -.74, e * .34, 0, RB, 9)]
    o += [rod([(-.34, -.47, R), (-.34, .47, R)], .016, IRON, 7)]
    z = 1.015
    # glass case with two shelves
    gl = "Glass#eef6f4"
    o += [bx(-.12, 0, z, .8, .5, .03, s), *[bx(-.12 + a * .4, b * .25, z, .025, .025, .64, s) for a in (-1, 1) for b in (-1, 1)], bx(-.12, 0, z + .63, .85, .55, .03, s, .004), bx(-.12, 0, z + .34, .78, .46, .006, gl), *[bx(-.12, b * .25, z + .335, .8, .02, .02, s) for b in (-1, 1)]]
    o += [bx(-.12, -.25, z + .03, .78, .004, .6, gl), *[bx(-.12 + a * .4, 0, z + .03, .004, .48, .6, gl) for a in (-1, 1)]]
    if snack:                                                     # sweets and roti instead of noodles
        o += [cyl(.09, .012, -.36 + .2 * i, .02 + .1 * (j % 2), z + .03 + .014 * j, "Plastic#c89a52", n(12, 18)) for i in range(3) for j in range(n(4, 9))] + [G.sphere(.045, 9, 6, c, .8).move(-.4 + .115 * i, -.1 + .13 * j, z + .385) for i in range(6) for j, c in enumerate(("Plastic#d9962e", "Plastic#c86a98", "Plastic#7a9a3a"))]
        o += [cyl(.24, .04, .56, 0, z, IRON, 20), cyl(.17, .012, .56, 0, z + .04, "Plastic#d9b56a", 16)] + mv(bottle("Plastic#e2d2a2", .2, .035), -.66, -.2, z) + mv(bottle("Plastic#6a3a22", .2, .035), -.66, -.05, z) + mv([bowl(.1, .1)], -.68, .18, z)
    else:
        o += [rod([(-.48, .05, z + .6), (.24, .05, z + .6)], .006, s, 5)]
        for i in range(n(16, 44)):                               # noodles hung over a rail, the rest in heaps
            x = -.44 + .3 * i / n(16, 44)
            o.append(rod([(x, .045, z + .603), (x + rnd(-.01, .01), .035, z + .5), (x + rnd(-.02, .02), .04, z + .37 + rnd(0, .03))], .005, "Plastic#e4cf8e", n(3, 5)))
        for cx, w, m, kk in ((-.38, .1, "Plastic#6f9a3e", 46), (-.17, .11, "Plastic#e2cd90", 60), (.06, .1, "Plastic#8aae4e", 46)):
            o.append(G.sphere(w, 10, 6, m, .6).move(cx, -.05, z + .06))
            o += [mv(rod([(-.035, 0, 0), (0, rnd(-.01, .01), .014), (.035, 0, 0)], .0045, m, n(3, 4)), cx + w * .8 * q * cos(a), -.05 + w * .8 * q * sin(a), z + .06 + .055 * math.sqrt(1 - q * q * .8), rnd(0, 180), rnd(-30, 30)) for q, a in ((rnd(0, 1) ** .5, rnd(0, 6.28)) for _ in range(n(8, kk)))]
        o += [G.sphere(rnd(.035, .05), 9, 6, c, .7).move(-.4 + .1 * i, rnd(-.12, .12), z + .375) for i, c in enumerate(("Plastic#7fae5a", "Plastic#c8703a", "Plastic#7fae5a", "Plastic#d9a24a", "Plastic#c8703a", "Plastic#8fbf5a"))]
        o += mv(stockpot(), -.69, -.08, z, s=.72) + mv(stockpot(), .36, .22, z, s=.5)
        for bx0, by, kk in ((.42, -.2, 7), (.6, -.24, 3)):
            o += [bowl(.085 if kk == 3 else .078, .06).move(bx0, by, z + (.045 if kk == 3 else .016) * i) for i in range(n(min(kk, 4), kk))]
        o += mv(flower(.022, "Plastic#b8302a", t=.0012), .6, -.318, z + .125)
        for q, (c, h) in enumerate((("Plastic#8a2a1c", .2), ("Plastic#b8802a", .22), ("Plastic#3f2414", .19), ("Plastic#a8401c", .18))):
            o += mv(bottle(c, h), .7 + .07 * (q % 2), -.1 + .09 * (q // 2), z)
        o += [cyl(.045, .11, .76, .16, z, "Clay#b8946a", 12)] + [rod([(.76 + rnd(-.02, .02), .16 + rnd(-.02, .02), z + .02), (.76 + rnd(-.05, .05), .16 + rnd(-.05, .05), z + .25)], .0035, "Wood#b98650", 4) for _ in range(n(7, 20))]
    f = g0.sheet(lambda u, v: (.66 + .17 * u, -.44 - .008 * sin(u * 9) - .012 * (1 - v), .62 + .36 * v), n(3, 12), 2, .006, "Fabric#e4d8d4")
    return o + [f] + [bx(.675 + .028 * i, -.458, .625, .012, .003, .35, "Fabric#a83a3a") for i in range(6)] + [bx(.745, -.459, .65 + .05 * i, .17, .003, .014, "Fabric#a83a3a") for i in range(7)]


def meals(P):
    """What the food stalls serve: a bowl of boat noodles, rice with basil pork and an egg, rolls with spun sugar, iced tea; what is left of it, and what it is eaten with."""
    cream, line = "Plastic#f4efe2", "PaintedMetal#b8302a"
    dish = lambda: [lat([(0, 0), (.05, 0), (.052, .006), (.10, .014), (.128, .022), (.126, .026), (.09, .019), (0, .012)], cream, n(18, 40)), ring(.119, .0016, line, .0225, 18, 4)]  # noqa: E731
    pot = lambda: [lat([(0, 0), (.042, 0), (.044, .012), (.075, .03), (.094, .066), (.097, .07), (.092, .07), (.071, .034), (.04, .018), (0, .016)], cream, n(20, 44)), ring(.0955, .002, line, .0665, 20, 4), ring(.0865, .0014, line, .049, 20, 4)]  # noqa: E731

    def noodles():
        o = pot() + [cyl(.0875, .003, z=.053, m="Plastic#5a2a14", s=n(20, 40))]
        for i in range(n(18, 70)):                                # strands in loops, half under the soup
            a, r, c = rnd(0, 2 * PI), rnd(.012, .05), (rnd(-.022, .022), rnd(-.022, .022))
            o.append(rod([(c[0] + r * cos(a + t), c[1] + r * .8 * sin(a + t), .0555 + .007 * sin(t * 1.3 + i) + .006 * (i % 3) / 2) for t in np.linspace(0, rnd(1.6, 3.4), n(5, 9))], .0021, "Plastic#eadcb0", n(4, 5)))
        o += [G.sphere(.0135, n(9, 14), n(6, 10), "Plastic#8a6a54", .9).move(.05 * cos(a), .05 * sin(a), .061) for a in (.3, .85, 1.45)]
        o += [bx(0, 0, 0, .034, .02, .004, "Leather#7d4a38", .0015).rot("X", 14).rot("Z", a * 57).move(.052 * cos(a), .052 * sin(a), .058) for a in (2.5, 3.0, 3.5)]
        for i in range(n(12, 34)):
            a, r = rnd(4.0, 6.2), rnd(.01, .062)
            o.append(ring(.0042, .0011, "Plastic#5f9a3e", 0, 6, 3).rot("X", rnd(-40, 40)).move(r * cos(a), r * sin(a), .063))
        for i in range(n(3, 7)):
            a = 4.3 + i * .22
            o.append(g0.sheet(lambda u, v, a=a: (.055 * cos(a) + .016 * (u - .5), .055 * sin(a) + .024 * (v - .5), .064 + .005 * sin(u * 5 + v * 4)), n(3, 6), n(3, 6), .0008, "Fabric#3f7f35"))
        return o + [mv(G.sphere(.0018, 5, 4, "Plastic#c4281c", .6), rnd(-.05, .05), rnd(-.05, .05), .0575) for _ in range(n(6, 26))]

    def rice():
        o = dish() + [lat([(.062, 0), (.06, .014), (.045, .033), (.02, .042), (0, .043)], "Plastic#f6f3e8", n(14, 28)).move(-.032, .01, .016)]
        for _ in range(n(24, 170)):
            a, r = rnd(0, 2 * PI), rnd(0, .06)
            o.append(mv(G.sphere(.0031, 5, 4, "Plastic#fbf9f1", .5), -.032 + r * cos(a), .01 + r * sin(a), .018 + .042 * (1 - (r / .063) ** 2) ** .6))
        o += [mv(G.sphere(rnd(.006, .010), 6, 4, c, .8), .055 + rnd(-.03, .025), rnd(-.045, .05), .02 + rnd(0, .012)) for _ in range(n(14, 40)) for c in ("Leather#7a4a2e",)]
        o += [g0.sheet(lambda u, v, x=x, y=y, k=k: (x + .022 * (u - .5) * cos(k) - .03 * (v - .5) * sin(k), y + .022 * (u - .5) * sin(k) + .03 * (v - .5) * cos(k), .035 + .006 * sin(u * 3 + k)), 3, n(3, 5), .0008, "Fabric#2f6a30") for x, y, k in ((.04, .03, .4), (.07, 0, 1.6), (.045, -.03, 2.7), (.066, .035, 4))]
        o += [mv(rod([(0, 0, 0), (.012, .004, .002), (.022, 0, 0)], .0022, "Plastic#c4281c", 5), .05 + i * .008, -.02 + i * .02, .036) for i in range(3)]
        k = n(18, 40)                                               # the egg with a frilled edge
        return o + [g0.sheet(lambda u, v: (-.035 + v * (.044 + .005 * sin(u * 2 * PI * 5)) * cos(u * 2 * PI), .012 + v * (.044 + .005 * sin(u * 2 * PI * 5)) * sin(u * 2 * PI), .0625 - .012 * v * v), k, 4, .002, "Plastic#fbf7ea"), G.sphere(.0155, n(12, 20), n(7, 12), "Plastic#f0a51e", .7).move(-.03, .012, .063)]

    def roll(x=0, y=0, z=0, c="e9c98e", s="e88fb0"):
        f = [rod([(-.07, 0, 0), (.07, 0, 0)], .0145, "Plastic#" + c, n(9, 16))]
        f += [mv(G.sphere(.0028, 5, 3, "Plastic#a8743a", .5), rnd(-.06, .06), .0135 * cos(a), .0135 * sin(a)) for a in [rnd(.4, 2.7) for _ in range(n(6, 22))]]
        f += [rod([(e * .066, rnd(-.009, .009), rnd(-.009, .009)), (e * rnd(.08, .096), rnd(-.014, .014), rnd(-.012, .014))], .0011, "Fabric#" + s, 3) for e in (-1, 1) for _ in range(n(8, 26))]
        return mv(f, x, y, z)

    def roti():
        return dish() + [g for i, (x, c) in enumerate(((-.034, "e9c98e"), (0, "b9cf8a"), (.034, "e9c98e"))) for g in mv(roll(0, 0, 0, c, ("e88fb0", "f2e6c0", "8fc49a")[i]), 0, x, .034)] + mv(roll(0, 0, 0, "e9c98e", "8fc49a"), 0, .016, .0595) + mv(roll(0, 0, 0, "b9cf8a", "e88fb0"), 0, -.018, .0595)

    def tea():
        o = [lat([(0, 0), (.028, 0), (.0345, .088), (0, .088)], "Plastic#d0722a", n(16, 30)), lat([(.0345, .088), (.0358, .104), (0, .104)], "Plastic#f1dcc0", n(16, 30)), lat([(.0358, .104), (.0372, .12), (.0345, .12), (.0335, .104)], "Plastic#e6eef0", n(16, 30))]
        o += [mv(bx(0, 0, 0, .015, .015, .014, "Plastic#e8f2f5", .002), rnd(-.016, .016), rnd(-.016, .016), .098 + .004 * i, rnd(0, 90), rnd(-20, 20)) for i in range(4)]
        return o + [rod([(.006, 0, .02), (-.028, .004, .165)], .0028, "Plastic#e0524a", 8), rod([(-.028, .004, .165), (-.046, .006, .172)], .0028, "Plastic#e0524a", 8)]

    kw = dict(l1=(.003, .4), l2=(.008, .15))
    P.add("noodles", noodles, "small", title="ก๋วยเตี๋ยวเรือ", **kw)
    P.add("ricedish", rice, "small", title="ข้าวราดผัดกะเพราไข่ดาว", **kw)
    P.add("roti", roti, "small", title="โรตีสายไหม", **kw)
    P.add("icetea", tea, "small", title="ชาเย็น", **kw)
    P.add("bowl_left", lambda: pot() + [cyl(.066, .002, z=.026, m="Plastic#5a2a14", s=n(16, 32))], "small", title="ชามเปล่า", **kw)
    P.add("plate_left", lambda: dish() + [mv(G.sphere(.003, 5, 4, "Plastic#fbf9f1", .5), rnd(-.06, .06), rnd(-.06, .06), .018) for _ in range(n(4, 12))], "small", title="จานเปล่า", **kw)
    # held: the tip at the origin, the rest along +Z
    P.add("chopsticks", lambda: [rod([(s * .0035, 0, 0), (s * .012, 0, .235)], .0024, "Wood#a8713f", n(5, 8), taper=lambda t: .75 + .6 * t) for s in (-1, 1)], "small", title="ตะเกียบ", **kw)
    P.add("spoon", lambda: [lat([(0, 0), (.010, .0015), (.0165, .006), (.0158, .0072), (.0095, .003), (0, .0015)], "Steel#c9ccca", n(12, 22)).scale(1, 1.45, 1), rod([(0, .02, .006), (0, .045, .024), (0, .095, .10), (0, .11, .145)], .003, "Steel#c9ccca", n(5, 8))], "small", title="ช้อน", **kw)
    P.add("bite", lambda: [rod([(x, y, .006), (x * 1.3, y, -.03), (x * 1.1 + .004, y + .003, -.03 - h)], .002, "Plastic#eadcb0", n(4, 5)) for x, y, h in ((-.005, 0, .03), (-.001, .003, .045), (.003, -.002, .036), (.006, .002, .05), (.001, -.004, .026))], "small", title="เส้นก๋วยเตี๋ยว", **kw)
    P.add("rotiroll", lambda: [g.rot("Y", 90).move(0, 0, .06) for g in roll()], "small", title="โรตีหนึ่งม้วน", **kw)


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
    g = lat([(0, -L * .5), (L * .15, -L * .48), (L * .28, -L * .36), (L * .345, -L * .12), (L * .33, L * .12), (L * .24, L * .34), (L * .12, L * .47), (0, L * .5)], "Plastic#dfa21c", n(11, 20))
    for v in g.bm.verts:                                         # a kidney rather than a ball
        v.co.x += .11 * L * cos(v.co.z / L * 2.6) - .05 * L
    g.scale(1, .86, 1)
    g.smooth = 80
    return g


def mangoes():
    b, c, o = "Straw#b98a52", "Straw#a06c38", []
    o += [lat([(0, 0), (.25, 0), (.3, .03), (.318, .075), (.308, .078), (.29, .038), (.245, .012), (0, .012)], b, 26)]
    o += [lat([(.308, .05), (.322, .05), (.33, .09), (.322, .095), (.306, .09)], c, 30, True), ring(.321, .006, b, .094, 30), ring(.318, .006, b, .05, 30)]
    for i in range(n(18, 36)):
        o += mv(rod([(.312, 0, .048), (.33, 0, .06), (.335, 0, .088), (.32, 0, .1), (.303, 0, .09)], .0045, "Straw#dcc294", 4, sec=[(-.006, -.001), (.006, -.001), (.006, .002), (-.006, .002)]), r=360 / n(18, 36) * i)
    for i in range(7):
        a = i * 2 * PI / 7
        o += mv(mango_fruit(.19), .185 * cos(a), .185 * sin(a), .078, math.degrees(a) + 60 + rnd(-35, 35), 84 + rnd(-10, 10))
    o += [g for i in range(3) for g in mv(mango_fruit(.19), .085 * cos(i * 2.1 + .4), .085 * sin(i * 2.1 + .4), .15, rnd(0, 360), 80)]
    o += mv(mango_fruit(.18), 0, .01, .205, 30, 82)
    L = Leaves()
    for a, z, p in ((150, .2, 30), (110, .21, 22), (20, .16, 18), (-50, .1, 5), (200, .09, 2)):
        L.add((.07 * cos(a), .07 * sin(a), z), a, p, .15, .048, .5, n(5, 9), .3)
    return o + [L.done("Blade#567f3c")]


def shoulderpole():
    w, r, c = "Wood#a8794a", "Straw#c4a070", "Straw#a87c48"
    o = [rod([(-.8, 0, .985), (-.66, 0, 1.0), (-.4, 0, 1.03), (0, 0, 1.045), (.4, 0, 1.03), (.66, 0, 1.0), (.8, 0, .985)], .017, w, n(7, 10))] + [ring(.0185, .003, w, 0, 10, 4, "X").move(x, 0, 1.044 - .09 * abs(x) ** 2) for x in (-.5, -.2, .1, .35)]
    for s in (-1, 1):
        p = [(.11, 0), (.128, .02), (.155, .1), (.178, .2), (.186, .27)]
        f, q = rad(p), [lat([(0, 0), (.112, 0), (.112, .008), (0, .008)], c, 14)]
        k, rows = n(14, 24), n(6, 10)
        for i in range(k):                                       # open weave: flat uprights and flat bands that pass over and under
            a = 360 / k * i
            q += mv(rod([(f(z), 0, z) for z in (.0, .06, .13, .2, .27)], .006, c, 4, sec=[(-.0085, -.0015), (.0085, -.0015), (.0085, .0015), (-.0085, .0015)]), r=a)
        for j in range(rows):
            z = .022 + .235 * j / (rows - 1)
            N = k * n(1, 2)
            q.append(rod([((f(z) + .0035 * (-1) ** (i + j if N == k else i // 2 + j)) * cos(2 * PI * (i + .5) / N), (f(z) + .0035 * (-1) ** (i + j if N == k else i // 2 + j)) * sin(2 * PI * (i + .5) / N), z) for i in range(N)], .007, c if j % 3 else "Straw#b98e58", 4, True, sec=[(-.0015, -.0075), (.0015, -.0075), (.0015, .0075), (-.0015, .0075)]))
        q += [ring(.188, .009, "Straw#94683a", .272, 22), ring(.18, .006, "Straw#94683a", .255, 22), ring(.113, .009, "Straw#94683a", .008, 18)]
        for a in (.8, 2.37, 3.94, 5.5):
            q += [rod([(.108 * cos(a), .108 * sin(a), .0), (.16 * cos(a), .16 * sin(a), .1), (.194 * cos(a), .194 * sin(a), .27)], .009, "Straw#94683a", 5)] + rope([(.19 * cos(a), .19 * sin(a), .27), (.1 * cos(a), .1 * sin(a), .62), (.012 * cos(a), .012 * sin(a), .985)], .0055, r)
        o += mv(q, s * .62, 0, .0) + [ring(.024, .007, r, 0, 12, 4, "X").move(s * .62 + d, 0, 1.0) for d in (-.02, -.007, .006, .019)] + [ring(.017, .006, r, .955 - .012 * j, 12).move(s * .62, 0, 0) for j in range(3)]
    return o


def pine_fruit(h=.2, r=.055):
    """Pineapple with scales and a crown of leaves; stands on z = 0."""
    f = lambda t: r * (1 - abs(2 * t - .96) ** 2.6 * .42)  # noqa: E731
    o = [lat([(0, 0), *[(f(t) * .97, h * t) for t in np.linspace(.02, .98, n(6, 10))], (0, h)], "Clay#8a5a24", n(10, 18))]
    nj, ni = n(5, 9), n(7, 11)
    for j in range(nj):                                          # every eye is a raised lozenge with a darker point
        for i in range(ni):
            t, a = (j + .5) / nj, 360 * (i + .5 * (j % 2)) / ni
            w, e = PI * f(t) / ni * 1.0, h / nj * .62
            g = ultra.mesh([(0, -w, 0), (0, 0, -e), (0, w, 0), (0, 0, e), (r * .13, 0, e * .1)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], [[(0, 0), (w, 0), (w, e)]] * 4, "Plastic#" + ("d9992e", "cf8a28", "c9a03a", "b87a24")[(i * 3 + j) % 4])
            o.append(g.move(f(t) * .955, 0, h * t).rot("Z", a))
            if hd():
                o.append(g0.cylinder(.0022, .006, 4, 0, 1, "Clay#6a4420", .0005).rot("Y", 70).move(f(t) * .955 + r * .12, 0, h * t + e * .1).rot("Z", a))
    L = Leaves()
    k = n(16, 40)
    for i in range(k):
        q = i / k
        L.add((.008 * cos(i), .008 * sin(i), h * (.97 + .05 * q)), i * 137.5, 18 + 66 * q, r * (1.5 + 1.0 * sin(PI * min(1, q + .25))), r * .34, .55 - 1.0 * q, n(3, 6), .55, tip=.4)
    return o + [L.done("Blade#8aa88a")]


def crate_wall(w, h, m, k):
    """Slotted side of a plastic crate in XZ, centred on x, z 0..h."""
    o = [bx(0, 0, z, w, .012, t, m) for z, t in ((0, .035), (h * .5 - .01, .02), (h - .045, .045))]
    return o + [bx(-w / 2 + w * i / k, 0, 0, .012, .012, h, m) for i in range(k + 1)] + ([bx(0, -.009, z, w, .01, .01, m) for z in (.03, h - .04, h - .008)] if hd() else [])


def pinecrate():
    m = PL + "2a7f62"
    o = [bx(0, 0, 0, .56, .38, .015, m), *mv(crate_wall(.58, .26, m, n(12, 24)), 0, -.2), *mv(crate_wall(.58, .26, m, n(12, 24)), 0, .2, r=180), *mv(crate_wall(.39, .26, m, n(8, 15)), .29, 0, r=90), *mv(crate_wall(.39, .26, m, n(8, 15)), -.29, 0, r=-90)]
    o += [bx(0, s * .205, .235, .62, .03, .025, m, .003) for s in (-1, 1)] + [bx(s * .3, 0, .235, .03, .43, .025, m, .003) for s in (-1, 1)] + [bx(x, s * .208, 0, .022, .018, .24, m) for s in (-1, 1) for x in (-.285, -.145, 0, .145, .285)] + [bx(s * .303, y, 0, .018, .022, .24, m) for s in (-1, 1) for y in (-.19, 0, .19)] + [bx(0, s * .207, z, .59, .016, .018, m) for s in (-1, 1) for z in (.0, .115)]
    for x, y, z in ((-.19, -.09, .11), (0, -.1, .12), (.19, -.09, .11), (-.1, .09, .13), (.1, .09, .13)):
        o += mv(pine_fruit(.21, .078), x, y, z, rnd(0, 360), rnd(-9, 9), rnd(-9, 9))
    return o + [bx(0, 0, .09, .54, .36, .02, "Leaf#5f8a45")]


def bananas():
    o = [rod([(0, 0, .1), (.008, 0, .3), (0, .008, .5)], .03, "Blade#a4b45a", n(9, 14), taper=lambda t: .7 + .45 * t), cyl(.034, .008, 0, .008, .497, "Wood#c9b58a", 14), ring(.03, .004, "Bark#6a5230", .4, 14)]
    Y = ("Plastic#b9a62c", "Plastic#a9a234", "Plastic#9aa038", "Plastic#c2ab30")
    for j in range(5):
        k = (9, 10, 10, 8, 6)[j]
        for i in range(k):
            a, z = 2 * PI * (i + .5 * (j % 2)) / k + .1 * j, .4 - .062 * j
            L, e = (.16, .165, .16, .145, .12)[j], (.45, .1, -.25, -.65, -1.05)[j]       # tip direction: top hands rise, lower ones hang
            P, q, t = [], np.array((.03, z)), e - .55
            N = n(5, 9)
            for s_ in range(N):
                P.append((float(q[0]), 0, float(q[1])))
                q = q + L / (N - 1) * np.array((cos(t), sin(t)))
                t += 1.0 / (N - 1)
            g = rod(P, .0185, Y[(i * 3 + j) % 4], n(5, 7), taper=lambda t: (.42 + .62 * min(1, t * 3.4)) * (1 - .62 * max(0, (t - .82) / .18) ** 1.6))
            g.smooth = 50
            o.append(g.rot("Z", math.degrees(a)))
            d = np.subtract(P[-1], P[-2])
            o.append(g0.cylinder(.006, .009, 6, 0, 1, "Bark#3a2a1e").rot("Y", 90 - math.degrees(math.atan2(d[2], d[0]))).move(*P[-1]).rot("Z", math.degrees(a)))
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
    m = "Steel#3d332c"
    a1 = 1.18
    p = [(.245 * sin(a) / sin(a1), .15 * (1 - cos(a)) / (1 - cos(a1))) for a in np.linspace(0, a1, n(7, 14))]
    o = [lat([*p, (.25, .152), (.25, .147), *[(r + .003, z - .004) for r, z in p[::-1][1:-1]], (0, -.004)], m, 28)]
    o += [rod(p_, .007, "Steel#4a3a30", n(5, 8)) for e in (-1, 1) for p_ in ([(e * .236, -.05, .135), (e * .25, -.046, .15), (e * .272, -.03, .172), (e * .28, 0, .18), (e * .272, .03, .172), (e * .25, .046, .15), (e * .236, .05, .135)],)]
    o += [G.sphere(.0065, 7, 5, ST, .6).move(e * .232, y, .136) for e in (-1, 1) for y in (-.05, .05)] + [cyl(.16, .0008, z=.058, m="Steel#6a5440", s=24)] * 0
    return mv(o, 0, 0, .005)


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
    w, r, l, o = PW + "d2bd95", PM + "b03a2c", PM + "4a6638", []  # noqa: E741
    k = n(5, 12)
    side = [(-.31, 0), (-.2, 0), (-.185, .09), *[(-.15 + .33 * t, .15 + .05 * sin(PI * t) ** .6) for t in np.linspace(0, 1, k)], (.21, .12), (.225, 0), (.32, 0), (.325, .2), (.36, .225), (.36, .262), (.05, .275), (-.1, .295), (-.19, .32), (-.3, .3), (-.325, .2)]
    o += mv(G.prism([(-a, b) for a, b in side], .13, .012, n(1, 3), w), r=-90)        # the outline runs from the nose (-y) to the back (+y)
    for e in (-1, 1):                                            # flowers from the picture on both flanks
        q = [art("rabbit_flower", r, .0025, pick=lambda x, z: .02 < x < .31 and z > .15), art("rabbit_leaf", l, .0025)]
        o += mv(q, r=90 if e > 0 else 0) if e > 0 else mv([art("rabbit_flower", r, .0025, flip=True, pick=lambda x, z: .02 < x < .31 and z > .15), art("rabbit_leaf", l, .0025, flip=True)], r=-90)
        for g in o[-2:]:
            g.move(e * .065, -.19, .0)
        o += [cyl(.0095, .003, e * .065 - (.003 if e < 0 else 0), -.19 + .127, .229, PM + "d9a03a", 10, ax="X"), cyl(.007, .003, e * .065 - (.003 if e < 0 else 0), -.19 + .037, .227, PM + "d9a03a", 10, ax="X")]
    sec = lambda y, a, b, zc, q=2.3: [(x, y, z) for x, _, z in g0.superellipse(0, zc, a, b, q, n(12, 28))]  # noqa: E731
    o.append(g0.loft([sec(-.452, .03, .03, .305), sec(-.445, .05, .055, .307), sec(-.42, .078, .085, .315), sec(-.37, .1, .12, .335), sec(-.31, .116, .15, .352), sec(-.25, .12, .155, .355), sec(-.2, .108, .14, .345), sec(-.16, .08, .1, .33)], w))
    for s in (-1, 1):                                            # long ears that lean back, pink inside
        ear = lambda m, d, t: g0.loft([[(s * (.034 + .03 * q) + a * cos(u), -.24 + .17 * q + d + t * sin(u), z) for u in np.arange(n(8, 18)) * 2 * PI / n(8, 18)] for q, z, a in ((0, .41, .018), (.25, .46, .036), (.55, .52, .042), (.82, .56, .03), (1, .582, .006))], m)  # noqa: E731,B023
        o += [ear(w, 0, .012), mv(ear(PW + "b98a72", -.008, .008), 0, 0, .008)]
        o += [G.sphere(1, 12, 8, PL + "17110c").scale(.005, .02, .02).move(s * .0575, -.315, .375), G.sphere(1, 12, 8, PW + "6a4c30").scale(.004, .026, .024).move(s * .056, -.314, .374), G.sphere(1, 8, 5, PL + "f4f0e4").scale(.003, .005, .005).move(s * .0625, -.321, .382)]
        o += [rod([(s * .03, -.449, .298), (s * .045, -.42, .283), (s * .052, -.39, .285)], .0022, PL + "4a3020", 4)] + [rod([(s * .047, -.42, .305 - .01 * j), (s * .056, -.385, .31 - .016 * j)], .0009, PL + "4a3020", 3) for j in range(n(0, 3))]
    o += [G.sphere(1, 8, 6, PL + "5a3a2c").scale(.016, .006, .011).move(0, -.451, .316), bx(0, -.005, .283, .15, .21, .018, "Wood#6f4c30", .004), bx(0, .235, .262, .145, .25, .018, "Wood#8a6844", .004)]
    drum_ = lambda u, v: (.06 * cos(PI * u), .135 + .17 * v, .282 + .078 * sin(PI * u))  # noqa: E731
    o += [g0.sheet(drum_, n(8, 22), 1, .003, "Steel#a2a5a3")] + [poly([(.06 * cos(a), .282 + .078 * sin(a)) for a in np.linspace(0, PI, n(8, 20))], .003, "Steel#8a8d8b", 0, y) for y in (.137, .303)] + [rod([(.06 * cos(a), y, .282 + .078 * sin(a)) for a in np.linspace(0, PI, n(8, 20))], .003, "Steel#b9bcba", 4) for y in (.136, .304)]
    k, j0 = n(6, 15), n(7, 13)
    for j in range(k):
        for i in range(j0):
            a = PI * (i + .6 + .4 * (j % 2)) / (j0 + .4)
            if a < PI - .1:
                o.append(g0.cylinder(.0045, .008, n(4, 6), 0, 1, "Steel#6a6c6b" if (i + j) % 2 else "Steel#c4c7c5", .001).rot("Y", 90 - math.degrees(a)).move(.0605 * cos(a), .147 + .146 * j / (k - 1), .2825 + .0785 * sin(a)))
    return mv(o, 0, .04, 0)


def teajar():
    g, t, br, k = "Glass#eef6f4", "Plastic#e8741c", BRASS, 22
    p = [(.118, .012), (.126, .03), (.131, .1), (.133, .18), (.13, .225), (.122, .248), (.098, .27), (.086, .28)]
    f = rad(p)
    flute = lambda u: 1 - .045 * abs(cos(u * k * PI)) ** 1.5  # noqa: E731
    tea = g0.sheet(lambda u, v: ((f(.02 + .18 * v) - .007) * flute(u) * cos(2 * PI * u), (f(.02 + .18 * v) - .007) * flute(u) * sin(2 * PI * u), .02 + .18 * v), n(k * 2, k * 6), n(3, 8), .002, t)
    jar = g0.sheet(lambda u, v: (f(.012 + .262 * v) * (flute(u) if v < .9 else 1) * cos(2 * PI * u), f(.012 + .262 * v) * (flute(u) if v < .9 else 1) * sin(2 * PI * u), .012 + .262 * v), n(k * 2, k * 6), n(6, 14), .003, g)
    o = [tea, jar, cyl(.12, .002, z=.199, m=t, s=n(k, 40)), lat([(0, 0), (.115, 0), (.122, .006), (.118, .014), (0, .016)], g, 24), lat([(.084, .276), (.09, .278), (.09, .292), (.096, .294), (.096, .3), (.08, .3), (.08, .28)], g, 24, True)]
    o += [lat([(0, .3), (.094, .3), (.098, .305), (.09, .316), (.06, .33), (.026, .336), (.018, .342), (.016, .35), (.028, .358), (.032, .368), (.028, .377), (.012, .382), (0, .382)], g, 20)]
    for _ in range(n(9, 20)):
        a, q = rnd(0, 6.28), .1 * rnd(0, 1) ** .5
        o.append(mv(G.box(.034, .03, .03, .006, 1, "Glass#ffe2bd"), q * cos(a), q * sin(a), .204, rnd(0, 90), rnd(-35, 35), rnd(-25, 25)))
    return o + tap(br, -.126, .055, 1.15)


def tap(m, y, z, s=1.):
    return mv([cyl(.011, .05, 0, 0, 0, m, 10, ax="Y").move(0, -.05, 0), cyl(.017, .008, 0, -.012, 0, m, 10, ax="Y"), lat([(0, -.045), (.009, -.045), (.011, -.02), (.014, .012), (.008, .02), (.006, .035), (0, .035)], m, 10).move(0, -.05, 0), bx(0, -.05, .034, .045, .009, .009, m, .003), *[G.sphere(.007, 8, 5, m).move(e * .023, -.05, .038) for e in (-1, 1)]], 0, y, z, s=s)


def leafpacket():
    t, o, a, h = "Straw#e6cf96", [], .078, .116
    G4 = ("Plastic#4a7a2c", "Plastic#3c6a24", "Plastic#578838", "Plastic#437228", "Plastic#355f20")
    top = np.array((0., 0., h))
    for i in range(4):                                           # every side is made of leaf strips that overlap, folded round the foot
        A = [(-a, -a * .85, 0), (a, -a * .85, 0), (a, a * .85, 0), (-a, a * .85, 0)]
        p, q = np.array(A[i]), np.array(A[(i + 1) % 4])
        no = np.cross(q - p, top - p)
        no /= np.linalg.norm(no)
        for j in range(5):
            u0, u1 = j / 5 - .012, (j + 1) / 5 + .012
            def fn(u, v, u0=u0, u1=u1, j=j):
                x = u0 + (u1 - u0) * u
                e = max(0, min(1, x))
                fold = .010 * sin(PI * e) * (1 - v) ** .6 + .0016 * (1 - u) + (.0007 * sin(x * 150) if hd() else 0)
                return tuple((p + (q - p) * e) * (1 - v) + top * v + no * (fold * (1 - v ** 3) + .001))
            g = g0.sheet(fn, n(2, 10), n(4, 10), .0016, G4[(j + i) % 5])
            g.smooth = 50
            o.append(g)
        c = p * .96
        o += [g0.sheet(lambda u, v, c=c, j=j: tuple(np.array((c[0] * (1 - .30 * v), c[1] * (1 - .30 * v), .004 + .034 * v)) + np.array((-c[1], c[0], 0)) / a * (.028 * (u - .5) * (1 - v)) + np.array((c[0], c[1], 0)) * .07 * (1 - v)), n(2, 5), n(2, 5), .0016, G4[j]) for j in (i,)]
    o += [G.box(a * 1.9, a * 1.6, .004, 0, 1, G4[1], True)]
    R_ = lambda z: 1 - z / h  # noqa: E731
    flat_ = [(-.0006, -.005), (.0012, -.005), (.0012, .005), (-.0006, .005)]
    for e in (-1, 1):
        o.append(rod([(-a * R_(.052 + e * .003) * .99 - .001, -a * .85 * R_(.052), .052 + e * .003), (-a * .5, -a * .85 * R_(.05) - .0135, .051 + e * .0025), (0, -a * .85 * R_(.05) - .016, .05 + e * .002), (a * .5, -a * .85 * R_(.05) - .0135, .05 + e * .003), (a * R_(.05) + .001, -a * .85 * R_(.05), .05 + e * .004), (a * R_(.05) + .012, 0, .05), (a * R_(.05), a * .85 * R_(.05) + .001, .05), (0, a * .85 * R_(.05) + .0135, .05), (-a * R_(.05), a * .85 * R_(.05) + .001, .05), (-a * R_(.05) - .012, 0, .05)], .004, t, 4, True, sec=flat_))
    y = lambda z: -a * .85 * R_(z) - .013 * R_(z) ** .5 - .003  # noqa: E731
    for x0, z0, x1, z1 in ((-.014, .088, .012, .012), (-.022, .083, .03, .022), (0, .05, .006, .006)):
        o.append(rod([(x0, y(z0), z0), (x0 * .4, y((z0 + .05) / 2), (z0 + .05) / 2 + .004), (0, y(.05) - .003, .05), (x1 * .6, y((z1 + .05) / 2) - .002, (z1 + .05) / 2), (x1, y(z1) - .002, z1)], .004, t, 4, sec=[(-.005, -.0008), (.005, -.0008), (.005, .001), (-.005, .001)]))
    return o + [G.sphere(.0075, 9, 6, t, .8).move(0, y(.05) - .004, .05)]


def redstool(c="c4231f"):
    m, H = PL + c, .42
    s = lambda z, w: [(x, y, z) for x, _, y in g0.superellipse(0, 0, w, w, 7, n(20, 44))]  # noqa: E731
    o = [g0.loft([s(.405, .3), s(.425, .31), s(.44, .3), s(.448, .275), s(.443, .25), s(.443, .1)], m)]
    k = n(4, 9)
    hole = [(.58 - .2 * (1 - cos(t)), .24 + .09 * sin(t)) for t in np.linspace(0, PI / 2, k)]
    side = [(-1, 0), (-.56, 0), (-.56, .05), *[(-x, z) for x, z in hole], *hole[::-1], (.56, .05), (.56, 0), (1, 0), (1, H), (-1, H)]
    for a in (0, 90, 180, 270):
        q = [frame(side, 0, H, .19, .15, m, .009), rod([(.19 - .012, -.19 + .012, 0), (.15 - .012, -.15 + .012, H)], .013, m, n(6, 9))]
        rim = [(-.56, .0), (-.56, .05), *[(-x, z) for x, z in hole], *hole[::-1], (.56, .05), (.56, 0)]
        w = lambda z: .19 - .04 * z / H  # noqa: E731
        q += [rod([(x * w(z), -w(z) - .001, z) for x, z in rim], .004, m, n(3, 5)), *[bx(e * .15, -.192, 0, .1, .02, .012, m, .002) for e in (-1, 1)], *[bx(e * .192, -.15, 0, .02, .1, .012, m, .002) for e in (1,)]]
        o += mv(q, r=a)
    for i in range(12):                                          # slots in the seat, in a fan
        a = 30 * i + 15
        o += mv(bx(.073 if i % 3 else .085, 0, .4425, .05 if i % 3 else .07, .009, .0015, PL + "3a0d0b"), r=a)
    return o + [cyl(.014, .0015, 0, 0, .4428, PL + "3a0d0b", 12), ring(.02, .003, m, .443, 16)]


def iceshaver():
    p, r, i, o = PM + "d98aa0", PM + "a8403a", "Steel#8d9194", []
    L = lambda z: np.interp(z, [0, .2, .42, .6], [1.0, .84, .76, .7])  # noqa: E731
    X, Y = .145, .12
    at = lambda a, b, z: (a * X * L(z), b * Y * L(z), z)  # noqa: E731
    for a in (-1, 1):
        for b in (-1, 1):                                        # four cast legs, flared at the foot
            o += [rod([at(a, b, z) for z in (.02, .2, .42, .54)], .016, p, 4, sec=[(-.016, -.013), (.016, -.013), (.016, .013), (-.016, .013)]), bx(a * .148, b * .123, 0, .05, .046, .018, DARK, .004), g0.loft([[(a * .146 + x * w, b * .121 + y * w, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w in ((.016, .025), (.03, .025), (.06, .015))], p)]
        # open-work cheeks left and right
        q = [rod([(0, -.07, z), (0, .07, z)], .006, p) for z in (.3, .36, .42)]
        for y in np.linspace(-.05, .05, n(3, 4)):
            for z in (.33, .39):
                q += [ring(.021, .0035, p, 0, 12, 4, "X").move(0, y, z)] + [petal(.02, .012, p, .004).rot("Y", a2).rot("Z", 90).move(0, y, z) for a2 in (45, 135, 225, 315)]
        o += mv(q, a * .112)
    for z, w in ((.03, .97), (.25, .84)):                        # bottom tray frame, shelf
        o += [bx(0, e * Y * w, z, 2 * X * w, .02, .022, p, .003) for e in (-1, 1)] + [bx(e * X * w, 0, z, .02, 2 * Y * w, .022, p, .003) for e in (-1, 1)]
    o += [bx(0, 0, .25, .22, .18, .01, p), bx(0, 0, .03, .25, .2, .008, p)]
    k = n(7, 16)
    arch = [(-.118, .42), (-.1, .42), *[(.085 * -cos(t), .42 + .035 * sin(t)) for t in np.linspace(.1, PI - .1, k)], (.1, .42), (.118, .42), (.112, .55), (.085, .59), (.06, .6), (-.06, .6), (-.085, .59), (-.112, .55)]
    for e in (-1, 1):                                            # arched head with scrolls and the painted plate
        o.append(poly(arch, .014, p, .003, e * .085))
        o += mv([ring(.018, .004, p, 0, 12, 4, "Y").move(s * .082, 0, .5 + dz) for s in (-1, 1) for dz in (-.02, .028)] + [petal(.045, .016, p, .006).rot("Y", s * a2).move(s * .05, 0, .5) for s in (-1, 1) for a2 in (70, 110)], 0, e * .0925)
    o += [bx(0, 0, .585, .15, .17, .018, p, .005), *[bx(s * .104, 0, .43, .012, .16, .14, p, .004) for s in (-1, 1)], cyl(.052, .008, 0, -.1, .525, p, 24, ax="Y"), cyl(.045, .003, 0, -.1025, .525, PM + "efe2cc", 24, ax="Y")]
    o += mv([art("ice_red", PM + "b8382c", .0015), art("ice_blue", PM + "3a84b4", .0018)], 0, -.1025, .525)
    o += [cyl(.014, .42, z=.32, m="Steel#3a3836", s=10), *[ring(.0145, .003, "Steel#3a3836", .6 + .012 * q, 12) for q in range(n(0, 11))], lat([(0, .335), (.05, .335), (.052, .34), (.052, .36), (.02, .368), (.02, .4), (0, .4)], "Steel#b0b3b2", 20), cyl(.03, .02, z=.598, m=p, s=16)]
    w = [ring(.14, .012, "Steel#6e6a68", 0, 28, 6, "X"), ring(.128, .006, r, 0, 28, 4, "X"), *[rod([(0, .02 * cos(a), .02 * sin(a)), (0, .07 * cos(a + .12), .07 * sin(a + .12)), (0, .128 * cos(a), .128 * sin(a))], .009, r, n(4, 7), taper=lambda t: 1.25 - .5 * t) for a in np.arange(5) * 2 * PI / 5 + .3], cyl(.026, .03, -.015, 0, 0, r, 14, ax="X"), cyl(.012, .034, -.017, 0, 0, i, 8, ax="X")]
    w += [cyl(.007, .06, 0, -.06, -.115, i, 7, ax="X"), lat([(0, 0), (.012, .002), (.018, .03), (.02, .06), (.014, .088), (0, .092)], "Wood#8a5230", 12).rot("Y", 90).move(.03, -.06, -.115)]
    o += mv(w, .178, 0, .5) + [cyl(.012, .12, .08, 0, .5, i, 10, ax="X"), cyl(.03, .02, .12, 0, .5, p, 14, ax="X")]
    def ice(R_, z, k):
        q = [lat([(0, z), (R_, z), (R_ * .82, z + R_ * .3), (R_ * .5, z + R_ * .58), (R_ * .15, z + R_ * .72), (0, z + R_ * .74)], "Clay#eef4f6", 16)]
        for _ in range(k):
            a, e = rnd(0, 6.28), rnd(.05, .97)
            q.append(mv(G.box(rnd(.006, .016), .01, rnd(.006, .014), 0, 1, "Clay#ffffff" if rnd(0, 1) < .7 else "Glass#f4fafc"), R_ * e * cos(a), R_ * e * sin(a), z + R_ * .74 * (1 - e ** 1.5), rnd(0, 90), rnd(-60, 60), rnd(-60, 60)))
        return q
    return o + ice(.075, .262, n(16, 130)) + ice(.088, .08, n(16, 160)) + [lat([(0, .044), (.07, .044), (.098, .06), (.108, .088), (.113, .09), (.113, .084), (.102, .056), (.072, .038), (0, .038)], "Steel#b9bcba", 22)]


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
    m, l, o = "Wood#a8753a", "Straw#c89c5c", []  # noqa: E741
    r = lambda p, a=.0165: rod(p, a, m, n(6, 10))  # noqa: E731
    seat = .37
    for s in (-1, 1):
        o += [r([(s * .27, -.27, 0), (s * .265, -.265, seat)], .0195), r([(s * .25, .27, 0), (s * .245, .25, seat), (s * .25, .29, .5)], .0195)]
        for d in (0, .034, .068):                                # three canes side by side: front leg, big hoop, over into the back
            x = .275 + d * .75
            o.append(r([(s * (x + .005), -.275, .1 if d < .05 else .2), (s * (x + .01), -.29, .3), (s * (x + .025), -.335, .45), (s * (x + .03), -.33, .57), (s * (x + .03), -.25, .645 + d * .2), (s * (x + .025), -.1, .655 + d * .4), (s * (x + .01), .08, .65 + d * .8), (s * (x - .01), .23, .71 + d), (s * (x - .045), .33, .8 + d * 1.1)], .015))
        o += [r([(s * .262, -.262, .04), (s * .2, -.27, .17), (s * .1, -.275, .245), (0, -.277, .265)], .012), r([(s * .258, -.24, .05), (s * .258, -.12, .2), (s * .256, 0, .25), (s * .255, .12, .2), (s * .25, .24, .05)], .012)]
        o += [r([(s * .262, -.25, .12), (s * .25, .25, .12)], .0125)]
    o += [r([(-.285, -.28, z), (.285, -.28, z)], .0155) for z in (seat - .07, seat - .03, seat + .01)] + [r([(s * .278, -.28, seat - .01), (s * .262, .27, seat - .01)], .016) for s in (-1, 1)] + [r([(-.25, .27, seat), (.25, .27, seat)], .015), r([(-.25, -.02, .12), (.25, -.02, .12)], .012), r([(-.25, -.26, .12), (.25, -.26, .12)], .012), r([(-.245, .255, .12), (.245, .255, .12)], .012)]
    # the back is a round arch of three canes that curves about the sitter, uprights, two cross bands
    def back(x, z, off=0):
        return (x, .255 + .13 * (z - seat) / .55 - .55 * x * x + off, z)
    for w, h in ((.262, .93), (.290, .962), (.316, .99)):
        o.append(r([back(w * cos(t), seat + .22 + (h - seat - .22) * sin(t)) for t in np.linspace(0, PI, n(12, 26))], .0145))
    for i in range(11):
        x = -.225 + .45 * i / 10
        top = seat + .22 + (.93 - seat - .22) * math.sqrt(max(.02, 1 - (x / .262) ** 2))
        o.append(r([back(x, z) for z in np.linspace(seat, top, n(3, 6))], .0085))
    o += [r([back(x, z, -.012) for x in np.linspace(-.25, .25, n(6, 14))], .0095) for z in (.56, .6, .76, .79)]
    f = "Fabric#26395c"
    sq = lambda z, w, d: [(x, y - .01, z) for x, _, y in g0.superellipse(0, 0, w, d, 5, n(20, 44))]  # noqa: E731
    g = g0.loft([sq(.385, .47, .45), sq(.4, .535, .51), sq(.44, .55, .525), sq(.475, .53, .505), sq(.49, .47, .44), sq(.497, .3, .28)], f)
    g.smooth = 70
    o += [g, rod(sq(.437, .552, .527), .0045, "Fabric#1c2a46", 4, True)]
    for _ in range(n(16, 60)):                                   # ikat dashes
        x, y, h = rnd(-.2, .2), rnd(-.2, .18), rnd(.02, .07)
        o.append(bx(x, y, .4945 - .1 * max(abs(x) - .13, abs(y) - .13, 0) ** 1.3, h, .0035, .0035, "Fabric#aab4c4"))
    J = [(s * .266, -.268, z) for s in (-1, 1) for z in (.12, seat - .05)] + [(s * .25, .26, .12) for s in (-1, 1)] + [(s * .285, -.3, .31) for s in (-1, 1)]
    return o + [mv(ring(.0235, .004, l, 0, n(10, 12), 4), p[0], p[1], p[2] + .0075 * (k - 2)) for p in J for k in range(n(3, 6))]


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
    w, c, d, o = "Wood#6a3a22", PL + "c9a96e", PL + "1c1a18", []
    se = lambda y, a, b, k=8: [(x, y, z) for x, _, z in g0.superellipse(0, .1, a, b, k, n(20, 48))]  # noqa: E731
    o += [g0.loft([se(-.058, .35, .19), se(-.05, .362, .2), se(.05, .362, .2), se(.058, .35, .19)], w)]
    o += [g0.loft([[(x, y, z + .1) for x, _, z in g0.superellipse(0, 0, a, b, 9, n(20, 48))] for y, a, b in ((-.055, .346, .184), (-.0655, .346, .184), (-.0675, .338, .176), (-.0655, .33, .168), (-.062, .33, .168))], c), bx(0, -.0705, .134, .316, .006, .046, d, .004), bx(0, -.0735, .138, .305, .002, .038, PL + "0e0d0c")]
    o += [bx(-.055, -.066, .026, .21, .002, .098, PL + "3a2c1a")] + [bx(-.055, -.069, .0275 + .0098 * i, .21, .007, .0062, PL + "d4b980", .001) for i in range(10)]
    o += [lat([(0, 0), (.036, 0), (.036, .004), (.03, .006), (.029, .018), (.026, .021), (0, .021)], d, 24).rot("X", 90).move(.108, -.066, .085), lat([(0, 0), (.0245, 0), (.023, .002), (0, .002)], BRASS, 22).rot("X", 90).move(.108, -.087, .085), *[mv(bx(.0295, 0, 0, .002, .016, .003, PL + "2c2a28"), .108, -.0775, .085, ry=a) for a in range(0, 360, n(45, 12))], bx(.108, -.07, .027, .03, .005, .011, d, .002), bx(.108, -.0735, .029, .014, .004, .006, c, .001)]
    y = -.0747
    o += mv([bx(-.1 + .012 * i, 0, 0, .0013, .0008, .006 if i % 3 else .01, PM + "e8e0c8") for i in range(20)], 0, y, .143) + mv(text("53 60 70 90 110 130", .011, PM + "e8e0c8", .022, .165), 0, y, 0) + mv(text("MW", .012, PM + "e8e0c8", -.128, .165), 0, y, 0) + [bx(.02, y - .001, .14, .0022, .0012, .034, PL + "e04a1f*")]
    o += [rod([(-.158, 0, .208), (-.15, 0, .242), (-.13, 0, .256), (0, 0, .266), (.13, 0, .256), (.15, 0, .242), (.158, 0, .208)], .011, "Plastic#5a3022", 6, sec=[(-.02, -.006), (.02, -.006), (.022, 0), (.018, .008), (-.018, .008), (-.022, 0)])] + [g for s in (-1, 1) for g in (bx(s * .158, 0, .196, .006, .044, .036, "Steel#8a7a60", .002), cyl(.006, .004, s * .162 - .002, 0, .214, BRASS, 10, ax="X"))]
    return o + [cyl(.01, .012, a * .14, b * .035, -.008, d, 8) for a in (-1, 1) for b in (-1, 1)]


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
    c, d, o = PM + "dcd3bd", PL + "24211f", []
    p = [(0, .018), (.105, .018), (.126, .028), (.136, .05), (.139, .08), (.139, .178), (.134, .188), (0, .188)]
    al = "Steel#c4c6c5"
    o += [lat(p, c, 28), lat([(0, .186), (.146, .186), (.15, .19), (.15, .2), (.143, .205), (.13, .203), (.128, .21), (.124, .22), (.1, .234), (.055, .244), (0, .247)], al, 28), lat([(0, .244), (.034, .246), (.034, .25), (.018, .254), (.016, .262), (.026, .268), (.033, .272), (.032, .28), (0, .284)], d, 18)]
    for e in (-1, 1):
        o += [bx(e * .15, 0, .158, .045, .05, .026, d, .008), bx(e * .172, 0, .15, .018, .07, .022, d, .006)]
    o += [cyl(.016, .026, .1 * cos(a), .1 * sin(a), 0, d, 10, .013) for a in (.8, 2.35, 3.95, 5.5)]
    o += [bx(0, -.14, .035, .054, .02, .082, d, .006), bx(0, -.1505, .045, .036, .004, .03, PL + "0f0e0d", .002), bx(0, -.155, .056, .02, .012, .01, PL + "cdbf9f", .002), bx(0, -.1515, .088, .016, .002, .004, PL + "c83a24*")]
    f, red, gr = rad(p), PL + "c24a50", PM + "5f8a4a"
    for a in (-62, 0, 62, 118, 180, 240):
        x0 = .0
        q = mv([art("hibiscus", red, .0011, n(.03, .015)), art("hibiscus_leaf", gr, .0009, n(.03, .015)), *mv(flower(.006, PL + "e8c86a", "Plastic#e8c86a", 5, .8, .0019), -.0725, 0, .1375), *[mv(petal(.027, .0035, PL + "e0a09a", .0016), -.0725, 0, .1375) for _ in (0,)], *[mv(petal(.026, .0035, PL + "e0a09a", .0016).rot("Y", 72 * i), -.0725, 0, .1375) for i in range(1, 5)]], x0)
        if a == 0:
            continue
        o += mv(wrap(q, f), r=a + 30)
    return o


def tiffin():
    g, s, d, o = PM + "9db98a", "Steel#8a8d8b", "Steel#4a4640", []
    for i in range(3):
        z = .012 + .064 * i
        o += [lat([(0, z), (.069, z), (.075, z + .005), (.0765, z + .014), (.076, z + .05), (.0765, z + .056), (.0805, z + .058), (.081, z + .061), (.0795, z + .064), (0, z + .064)], g, 26), ring(.0808, .0013, d, z + .0605, 26), ring(.0765, .0012, d, z + .004, 26)]
    o += [lat([(0, .204), (.08, .204), (.0805, .208), (.077, .213), (.062, .224), (.046, .2285), (.044, .233), (.02, .235), (0, .235)], g, 26), lat([(0, 0), (.072, 0), (.074, .004), (.074, .012), (0, .012)], g, 24)]
    for e in (-1, 1):
        o += [bx(e * .0845, 0, .006, .004, .016, .215, s, .001), *[bx(e * .0855, 0, z, .011, .024, .013, s, .001) for z in (.045, .11, .172)], *[cyl(.004, .004, e * .089 - .002, 0, z + .0065, d, 7, ax="X") for z in (.045, .11, .172)]]
        o += [rod([(e * .0845, 0, .215), (e * .083, 0, .232), (e * .068, 0, .25), (e * .05, 0, .256), (e * .046, 0, .272), (e * .05, 0, .29), (e * .049, 0, .31)], .004, s, 7), rod([(e * .05, 0, .256), (e * .058, 0, .244), (e * .05, 0, .238)], .0035, s, 6)]
    return o + [lat([(0, -.055), (.0095, -.053), (.0105, -.03), (.0112, 0), (.0105, .03), (.0095, .053), (0, .055)], PL + "24201d", 14).rot("Y", 90).move(0, 0, .312)]


def waterfilter():
    b, w = "Clay#34528c", "Clay#c3c9d4"
    p = [(0, 0), (.15, 0), (.155, .008), (.15, .03), (.136, .075), (.13, .09), (.133, .1), (.137, .13), (.138, .38), (.146, .39), (.146, .4), (0, .4)]
    o = [lat(p, b, 28), lat([(0, .398), (.15, .398), (.154, .404), (.152, .412), (.138, .416), (.125, .428), (.1, .442), (.06, .454), (.022, .459), (.018, .468), (.028, .48), (.026, .494), (.012, .501), (0, .502)], b, 28)]
    o += [ring(r + .0005, .0014, "Clay#b9ab8c", z, 30) for r, z in ((.1505, .03), (.132, .094), (.137, .128), (.1375, .138), (.138, .368), (.138, .376), (.153, .408))]
    return o + wrap([art("waterlily", w, .0012, n(.05, .025)), *mv(art("waterlily", w, .0012, n(.05, .025)), .43)], rad(p)) + tap(BRASS, -.133, .135, 1.3)


def dragonjar():
    c, au = "Clay#4f3527", "Clay#b87a30"
    p = [(0, 0), (.25, 0), (.265, .02), (.3, .12), (.345, .25), (.385, .42), (.392, .54), (.38, .63), (.35, .7), (.3, .76), (.255, .785), (.25, .795), (.27, .805), (.282, .82), (.284, .838), (.272, .852), (.25, .856), (.23, .85), (.222, .83), (.222, .8), (.2, .79), (0, .78)]
    f = rad(p[1:12])
    o = [lat(p, c, 34), lat([(.2495, .8), (.27, .804), (.2835, .82), (.2855, .838), (.273, .8535), (.25, .8575), (.229, .851)], "Clay#8a6238", 34)]
    for z, h in ((.1, .009), (.125, .016), (.155, .016), (.18, .009), (.665, .018), (.7, .012), (.725, .02)):
        k = n(2, 3)
        o.append(lat([(f(z) + .0005, z), *[(f(z + h * q) + .0028, z + h * (.1 + .8 * q)) for q in np.linspace(0, 1, k)], (f(z + h) + .0005, z + h)], au, 34))
    for i, a in enumerate((0, 180)):                             # the dragon and its clouds as they are on the picture, once in front and once behind
        q = wrap([art("dragon", au, .004, n(.07, .035))], f)
        o += mv(q, r=a)
    return o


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
    c, d, o = PM + "cdbf9c", PL + "24211f", []
    # profile runs from the front (-) to the back: money drawer, curved key bank, display head
    arcp = [(-.1 + .135 * (1 - cos(t)), .15 + .2 * sin(t)) for t in np.linspace(.12, PI / 2, n(5, 12))]
    side = [(-.19, .02), (.2, .02), (.2, .36), (.19, .37), *arcp[::-1], (-.1, .15), (-.19, .145)]
    o += mv(G.prism([(-a, b) for a, b in side], .36, .006, n(1, 3), c), r=-90)
    o += [bx(0, -.193, .032, .33, .012, .092, c, .005), bx(0, -.1995, .038, .318, .001, .08, PM + "bcae8a"), lat([(0, 0), (.018, 0), (.016, .006), (.008, .008), (0, .008)], "Steel#8a8272", 16).rot("X", 90).move(0, -.2, .08), bx(0, -.2085, .074, .003, .001, .012, PL + "151311")]
    o += [bx(.02, .1, .345, .29, .15, .13, c, .012), bx(.07, .022, .385, .13, .008, .06, d, .003), bx(.07, .0175, .392, .116, .002, .046, PL + "0c0b0a")] + mv(text("000", .032, PM + "f2ead0", .07, .415), 0, .016, 0) + [bx(.045 + .045 * i, .0155, .392, .002, .002, .046, "Steel#8a8272") for i in range(2)]
    for j in range(4):                                           # four rows of round keys that climb the curved front
        t = .3 + .32 * j
        y, z = -.1 + .135 * (1 - cos(t)), .15 + .2 * sin(t)
        no = np.array((-cos(t) * .2, sin(t) * .135 + .1))
        no /= np.linalg.norm(no)
        o += [bx(0, y - .002, z - .004, .31, .012, .006, d)]
        for i in range(8):
            x = -.14 + .04 * i
            k_ = [cyl(.0045, .03, m="Steel#8a8272", s=6), cyl(.0165, .007, z=.028, m=d, s=n(10, 18)), cyl(.014, .003, z=.034, m=PL + ("a8302a" if i == 7 else "e2d6b2"), s=n(10, 18))]
            if hd() and i < 7:
                k_ += mv(text(str((i + j * 3) % 10), .011, PL + "1c1a18"), 0, -.0, .0372, rx=-90)
            o += mv(k_, x, y, z, rx=math.degrees(math.atan2(-no[0], no[1])))
    o += [cyl(.03, .012, .178, .09, .25, "Steel#8a8272", 18, ax="X"), rod([(.192, .09, .25), (.2, .07, .235), (.202, -.0, .215)], .009, "Steel#9a9284", 7), cyl(.008, .05, .2, -.0, .215, "Steel#9a9284", 7, ax="X"), lat([(0, 0), (.012, .002), (.017, .03), (.014, .06), (0, .064)], d, 12).rot("Y", 90).move(.222, 0, .215)]
    return o + [cyl(.02, .022, a * .15, b * .16, 0, RB, 10) for a in (-1, 1) for b in (-1, 1)]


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
    a, a2, b, au, rd, w, o = "Fabric#6a2434", "Fabric#8a3040", "Fabric#2f3350", "Fabric#b9783a", "Fabric#a84038", "Fabric#d6c29a", []
    L, r = .62, .0565
    f = lambda t: (.93 + .07 * abs(cos(2 * t)) ** .6)  # noqa: E731
    seg = [(-L / 2, -.215, a), (-.215, -.2, au), (-.2, -.17, rd), (-.17, -.158, au), (-.158, -.108, a), (-.108, -.094, au), (-.094, .094, b), (.094, .108, au), (.108, .158, a), (.158, .17, au), (.17, .2, rd), (.2, .215, au), (.215, L / 2, a)]
    for kk, j in ((4, 0), (3, 1), (2, 2), (1, 3)):
        for i in range(kk):
            y, z = (i - (kk - 1) / 2) * r * 2, r + j * r * 1.74
            if not hd() and 0 < i < kk - 1:
                continue
            for x0, x1, m in seg:
                e0, e1 = .8 if x0 == -L / 2 else 1, .8 if x1 == L / 2 else 1
                o.append(lat([(0, x0), (r * e0, x0), (r, x0 + .01), (r, x1 - .01), (r * e1, x1), (0, x1)], m, n(12, 16)).rot("Y", 90).move(0, y, z))
            out = 0 if i == 0 else 180 if i == kk - 1 else None
            if out is None or not hd():
                continue
            D = []                                               # woven diamonds in the dark band, on the side that is seen
            for x in (-.062, 0, .062):
                for s_, m in ((1, rd), (.66, w), (.36, a2)):
                    D += [poly([(x - .027 * s_, 0), (x, .03 * s_), (x + .027 * s_, 0), (x, -.03 * s_)], .0012 + .0008 * (1 - s_), m)]
            D += [poly([(x - .006, z2), (x, z2 + .008), (x + .006, z2), (x, z2 - .008)], .0014, au) for x in (-.088, -.031, .031, .088) for z2 in (-.032, 0, .032)]
            for g in D:
                for v in g.bm.verts:
                    t, R_ = .55 + v.co.z / r, r + .0016 - v.co.y
                    v.co = (v.co.x, -R_ * cos(t), R_ * sin(t))
                g.bm.normal_update()
            o += mv(D, 0, y, z, out)
    rows, h = 4, r * 1.74
    for e in (-1, 1):                                            # ends: plain and dark red triangles in turn, filled to one flat face
        for j in range(rows):
            m_ = rows - j
            for i in range(m_):
                y, z0 = (i - (m_ - 1) / 2) * r * 2, .01 + j * h
                o.append(mv(poly([(-r * .96, 0), (r * .96, 0), (0, h * .97)], .012, w if (i + j) % 2 == 0 or j == 0 else a2, n(0, .003)), e * (L / 2 - .002), y, z0, 90))
                if i < m_ - 1:
                    o.append(mv(poly([(-r * .96, h * .97), (0, .0), (r * .96, h * .97)], .010, a, n(0, .003)), e * (L / 2 - .002), y + r, z0, 90))
    return o


def rolledmat():
    s, s2, r, o = "Straw#c2a06c", "Straw#a98552", "Fabric#8f2a3a", []
    W, L = .9, 1.5
    f = lambda u, v: ((u - .5) * W, -L * .5 + L * v, .006 + (.002 * (sin(v * L * 190) * cos(u * W * 190)) if hd() else 0))  # noqa: E731
    o += [g0.sheet(f, n(2, 70), n(4, 130), .004, s), *[bx(e * W / 2, 0, .002, .03, L, .01, r) for e in (-1, 1)], bx(0, -L / 2, .002, W + .03, .03, .01, r)]
    k = n(26, 90)
    P = lambda t: (.085 * (1 - .8 * t), 2 * PI * 3.4 * t)  # noqa: E731
    sp = [(L / 2 + P(i / k)[0] * sin(P(i / k)[1]), .089 - P(i / k)[0] * cos(P(i / k)[1])) for i in range(k + 1)]
    for x0, x1, m in ((-W / 2 - .014, -W / 2 + .016, r), (-W / 2 + .016, W / 2 - .016, s), (W / 2 - .016, W / 2 + .014, r)):
        o.append(g0.sheet(lambda u, v, x0=x0, x1=x1: (x0 + (x1 - x0) * u, *sp[round(v * k)]), 1, k, .006, m))
    # the woven squares: dark cords across and along, flat and on the roll
    nx, ny = n(12, 22), n(18, 36)
    o += [bx(-W / 2 + W * i / nx, 0, .0108, .0035, L, .0014, s2) for i in range(1, nx)] + [bx(0, -L / 2 + L * i / ny, .0112, W, .0035, .0014, s2) for i in range(1, ny)]
    o += [bx(0, .0875 * sin(a), .088 - .0875 * cos(a) - .0012, W - .02, .0035, .0024, s2) for a in np.linspace(.5, 5.6, n(8, 16))] + [ring(.0865, .0016, s2, 0, 24, 3, "X").move(-W / 2 + W * i / nx, L / 2, .089) for i in range(1, nx)]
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
    w, d, k, o, R = "Wood#a87c48", "Wood#4a3018", "Rubber#1f2022", [], .45
    for e in (-1, 1):
        q = []
        N = n(7, 9)
        for i in range(N):                                       # side boards with gaps, cut to a disc
            y0, y1 = -R + 2 * R * i / N + .002, -R + 2 * R * (i + 1) / N - .002
            ys = np.linspace(y0, y1, n(3, 5))
            h = [math.sqrt(max(1e-5, R * R - y * y)) for y in ys]
            g = G.prism([*[(float(y), -v) for y, v in zip(ys, h)], *[(float(y), v) for y, v in zip(ys[::-1], h[::-1])]], .03, n(0, .003), 1, ("Wood#a87c48", "Wood#b58a54", "Wood#99703f")[(i * 5 + (e > 0)) % 3]).rot("Z", 90)
            q.append(g.move(0, 0, 0))
        q += [cyl(R * .97, .02, -e * .025 - .01, 0, 0, w, 32, ax="X"), lat([(R - .012, -.002), (R + .003, -.001), (R + .003, .016), (R - .012, .017)], d, 36, True).rot("Y", 90 * e)]
        q += [cyl(.105, .006, e * .015 - (.006 if e < 0 else 0), 0, 0, "Steel#6a625a", 24, ax="X"), cyl(.05, .003, e * .0215 - (.003 if e < 0 else 0), 0, 0, PL + "0d0c0b", 20, ax="X"), *mv(ring(.052, .005, "Steel#5a524a", 0, 20, 5, "X"), e * .021)]
        q += [g for a in np.arange(6) * PI / 3 + .3 for g in (cyl(.022, .004, e * .015 - (.004 if e < 0 else 0), .19 * cos(a), .19 * sin(a), "Steel#4a443e", 14, ax="X"), cyl(.013, .012, e * .019 - (.012 if e < 0 else 0), .19 * cos(a), .19 * sin(a), "Steel#6a625a", 6, ax="X"))]
        q += [bx(e * .0152, .33, -.06, .0012, .07, .12, PM + "a8382c")]
        o += mv(q, e * .255, 0, R)
    o.append(cyl(.325, .46, -.23, 0, R, k, 26, ax="X"))
    N = n(12, 15)
    return o + [ring(.332, .0155, k, 0, n(28, 30), n(5, 4), "X").move(-.215 + .43 * i / (N - 1), 0, R) for i in range(N)]


def bigtyre():
    r, w, c, o = .55, .36, "Rubber#2b2c2d", []
    o += mv([lat([(.285, -.11), (.3, -.135), (.33, -.15), (.38, -.172), (.44, -.18), (.49, -.172), (.515, -.15), (.52, 0), (.515, .15), (.49, .172), (.44, .18), (.38, .172), (.33, .15), (.3, .135), (.285, .11), (.31, .1), (.36, .135), (.45, .14), (.47, 0), (.45, -.14), (.36, -.135), (.31, -.1)], c, 40, True).rot("Y", 90)], 0, 0, r)
    k = n(15, 18)
    lug = lambda pts, h: g0.loft([[(x * s, y * s, z) for x, y in pts] for z, s in ((.505, 1.04), (.505 + h * .8, 1.0), (.505 + h, .93))], c)  # noqa: E731
    for i in range(k):                                           # chunky blocks: two rows in the middle, shoulder lugs that run down the side
        for s in (-1, 1):
            a = 360 / k * (i + (.5 if s > 0 else 0))
            q = [lug([(s * .008, -.05), (s * .062, -.072), (s * .1, -.035), (s * .096, .035), (s * .04, .06), (s * .006, .03)][::s], .046), lug([(s * .104, -.052), (s * .168, -.062), (s * .176, .03), (s * .112, .05)][::s], .044)]
            q += [G.box(.014, .085, .075, .004, 1, c).rot("X", 0).move(s * .181, -.014, .478), *[G.box(.008, .03, .05, .002, 1, c).move(s * .184, .012, .43)]]
            o += [g.rot("X", a).move(0, 0, r) for g in q]
    return o + [ring(R, .0035, c, 0, n(32, 44), n(4, 5), "X").move(e * x, 0, r) for R, x in ((.325, .149), (.4, .177)) for e in (-1, 1)]


def toolcabinet():
    r, ch, o = PM + "b3282a", "Steel#c9cccb", []
    o += [bx(0, .01, .14, .74, .42, .78, r, .004), bx(0, 0, .135, .76, .46, .03, r, .004), *[bx(s * .375, -.005, .15, .02, .45, .77, r, .003) for s in (-1, 1)]]
    o += [bx(0, 0, .912, .78, .48, .02, r, .004), bx(0, 0, .932, .73, .43, .002, "Rubber#4a3d3a"), *[bx(0, e * .232, .93, .78, .014, .022, r, .003) for e in (-1, 1)], *[bx(e * .383, 0, .93, .014, .48, .022, r, .003) for e in (-1, 1)]]
    z = .17
    for h in (.2, .135, .1, .1, .085, .085):
        o += [bx(0, -.204, z, .7, .018, h - .01, r, .003), bx(0, -.2, z - .008, .7, .008, .008, PL + "1a0d0c")]
        o += [rod([(-.345, -.222, z + h - .026), (.345, -.222, z + h - .026)], .01, ch, 6, sec=[(-.006, -.01), (.004, -.012), (.009, 0), (.004, .012), (-.006, .01)]), *[bx(s * .346, -.22, z + h - .038, .01, .024, .024, ch, .002) for s in (-1, 1)]]
        z += h
    o += [lat([(0, 0), (.013, 0), (.011, .006), (0, .007)], ch, 14).rot("X", 90).move(0, -.238, .923)]
    o += [rod([(-.38, -.15, .85), (-.43, -.15, .86), (-.445, -.13, .86), (-.445, .13, .86), (-.43, .15, .86), (-.38, .15, .85)], .014, ch, 8)] + [bx(-.386, y, .825, .006, .04, .05, ch, .002) for y in (-.15, .15)]
    return o + [g for a in (-1, 1) for b in (-1, 1) for g in caster(.058, a * .31, b * .17, .14, 25 * a)]


def workbench():
    w, d, o = "Wood#a87a44", "Wood#8f6236", []
    o += [bx(0, -.26 + .13 * i, .78, 1.6, .125, .08, w, .005) for i in range(5)] + [bx(0, e * .26, .66, 1.44, .05, .12, d, .004) for e in (-1, 1)] + [bx(e * .7, 0, .66, .05, .5, .12, d, .004) for e in (-1, 1)]
    o += [bx(a * .68, b * .25, 0, .1, .1, .78, d, .005) for a in (-1, 1) for b in (-1, 1)] + [bx(0, e * .25, .2, 1.3, .045, .09, d, .004) for e in (-1, 1)] + [bx(-.56 + .16 * i, 0, .29, .15, .56, .025, w, .003) for i in range(8)]
    return o + [cyl(.014, .012, a * .68 + e * .025, -.31, z, ST, 6, ax="Y") for a in (-1, 1) for e, z in ((-1, .69), (1, .75))] + [cyl(.014, .012, a * .68, -.31, .245, ST, 6, ax="Y") for a in (-1, 1)]


def drillpress():
    """Bench drill, base on the bench top."""
    m, s, k, u, o = PM + "3a6258", "Steel#a9adad", PM + "202325", "Steel#7d7068", []
    o += [g0.loft([[(x, y + .03, z) for x, _, y in g0.superellipse(0, 0, w, d, 9, n(16, 30))] for z, w, d in ((0, .29, .44), (.03, .29, .44), (.04, .275, .425))], m), bx(0, -.05, .04, .22, .22, .012, u, .002), *[bx(x, -.05, .0522, .014, .15, .0008, PL + "141312") for x in (-.055, .055)]]
    o += [lat([(0, .04), (.07, .04), (.068, .06), (.05, .075), (.048, .11), (0, .11)], m, 20).move(0, .16, 0), cyl(.034, .78, 0, .16, .06, s, 18), rod([(.0, .125, .12), (.0, .125, .56)], .008, s, 4, sec=[(-.009, -.005), (.009, -.005), (.009, .005), (-.009, .005)]), *[bx(0, .1195, .14 + .012 * i, .018, .003, .005, "Steel#6a6c6b") for i in range(n(0, 34))]]
    o += [bx(0, -.05, .345, .25, .22, .02, u, .003), *[bx(x, -.05, .3655, .012, .15, .0008, PL + "141312") for x in (-.06, 0, .06)], bx(0, .06, .315, .07, .17, .032, m, .006), cyl(.052, .085, 0, .16, .29, m, 18), cyl(.022, .04, 0, -.05, .31, m, 12), cyl(.01, .05, .05, .16, .33, s, 8, ax="X"), rod([(.1, .16, .33), (.105, .13, .28)], .006, s, 6), G.sphere(.01, 8, 5, k).move(.105, .127, .275)]
    sec = lambda y, w, h, zc, q=5: [(x, y, z) for x, _, z in g0.superellipse(0, zc, w, h, q, n(16, 34))]  # noqa: E731
    o += [G.loft([sec(-.2, .11, .2, .76), sec(-.185, .135, .225, .76), sec(.1, .14, .225, .76), sec(.19, .12, .2, .76), sec(.2, .1, .18, .76)], m)]
    o += [G.loft([sec(-.225, .13, .05, .9, 7), sec(-.215, .165, .075, .9, 7), sec(.26, .165, .075, .9, 7), sec(.275, .13, .05, .9, 7)], m), G.loft([sec(-.2, .1, .012, .942, 6), sec(-.18, .13, .02, .942, 6), sec(.22, .13, .02, .942, 6), sec(.24, .1, .012, .942, 6)], m), bx(0, .02, .858, .168, .48, .008, k), bx(0, -.226, .9, .03, .006, .018, k, .002)]
    o += [cyl(.036, .05, 0, -.1, .61, m, 18), cyl(.02, .07, 0, -.1, .55, s, 14), lat([(0, .47), (.008, .47), (.017, .49), (.023, .505), (.023, .54), (.019, .552), (0, .552)], "Steel#8a8783", 18).move(0, -.1, 0), cyl(.0045, .075, 0, -.1, .398, "Steel#b9bcba", 7)]
    o += [bx(.0235 * cos(a), -.1 + .0235 * sin(a), .508, .002, .002, .03, "Steel#5a5653") for a in np.arange(n(0, 14)) * 2 * PI / 14]
    # motor behind the column, with fins
    o += [cyl(.062, .17, 0, .27, .68, m, 20), cyl(.05, .02, 0, .27, .665, k, 18), *[bx(.064 * cos(a), .27 + .064 * sin(a), .7, .006, .006, .135, m) for a in np.arange(n(10, 22)) * 2 * PI / n(10, 22)], bx(.05, .27, .73, .06, .06, .05, m, .006)]
    o += [cyl(.034, .03, .07, -.06, .735, s, 18, ax="X"), cyl(.022, .035, .1, -.06, .735, s, 14, ax="X")] + [g for a in (.55, 2.64, 4.74) for g in (rod([(.122, -.06, .735), (.135, -.06 + .155 * cos(a), .735 + .155 * sin(a))], .0065, s, 7), G.sphere(.0155, 10, 7, k).move(.136, -.06 + .165 * cos(a), .735 + .165 * sin(a)))]
    return o + [bx(-.02, -.198, .715, .055, .014, .1, k, .004), bx(-.02, -.207, .768, .034, .008, .03, PL + "3f9a54", .002), bx(-.02, -.207, .727, .034, .008, .03, PL + "c8402c", .002)]


def compressor():
    y, s, k, br, o = PM + "c99526", "Steel#8d9194", PM + "202325", "Steel#b08a4a", []
    Z = .33
    o += mv([lat([(0, -.56), (.07, -.555), (.13, -.535), (.175, -.5), (.2, -.455), (.207, -.43), (.207, .43), (.2, .455), (.175, .5), (.13, .535), (.07, .555), (0, .56)], y, 30).rot("Y", 90)], 0, 0, Z)
    o += [ring(.2085, .004, y, 0, 30, 5, "X").move(x, 0, Z) for x in (-.43, .43)] + [bx(0, 0, .548, .74, .27, .018, y, .003), *[bx(0, e * .13, .52, .74, .012, .045, y, .003) for e in (-1, 1)]] + [rod([(x, -.136, .53), (x, -.15, .5)], .006, y, 4) for x in (-.3, 0, .3)]
    # pump: crank case, finned cylinder, head with filters
    x0 = -.16
    o += [g0.loft([[(x0 + x, q, z) for x, _, q in g0.superellipse(0, 0, w, d, 5, n(14, 28))] for z, w, d in ((.565, .17, .17), (.58, .18, .18), (.66, .17, .17), (.69, .14, .14))], "Steel#a9aaa6"), cyl(.05, .015, x0, -.1, .62, "Steel#9a9b97", 18, ax="Y"), *[cyl(.006, .008, x0 + .04 * cos(a), -.106, .62 + .04 * sin(a), s, 6, ax="Y") for a in np.arange(n(0, 6)) * PI / 3]]
    o += [bx(x0, 0, .69, .11, .11, .15, "Steel#7d8080", .01), *[bx(x0, 0, .697 + .0135 * i, .16, .15, .0055, "Steel#9fa19e", .002) for i in range(n(7, 11))], bx(x0, 0, .845, .15, .14, .035, k, .008), *[bx(x0 + .045 * i, 0, .88, .012, .13, .014, k, .002) for i in (-1, 0, 1)]]
    o += [lat([(0, 0), (.034, 0), (.038, .008), (.038, .05), (.03, .058), (0, .06)], k, 18).rot("X", 90).move(x0 - .03, -.075, .86), lat([(0, 0), (.03, 0), (.034, .008), (.034, .045), (.026, .052), (0, .054)], k, 18).rot("Y", -90).move(x0 - .075, .0, .82)]
    # motor with fins and a fan cover
    o += [cyl(.082, .2, .1, -.02, .67, k, 22, ax="X"), lat([(0, 0), (.088, 0), (.09, .006), (.09, .05), (.075, .06), (.03, .063), (0, .063)], k, 22).rot("Y", 90).move(.3, -.02, .67), *[bx(.2, -.02 + .085 * cos(a), .67 + .085 * sin(a) - .003, .19, .007, .007, k) for a in np.arange(n(10, 24)) * 2 * PI / n(10, 24)], bx(.19, -.1, .7, .09, .055, .06, k, .006), bx(.2, -.02, .566, .17, .15, .03, k, .004), *mv([ring(r, .0025, "Steel#3a3d40", 0, 18, 4, "X") for r in (.03, .05, .07)], .3635, -.02, .67)]
    # belt guard: mesh in a rim
    P = [(-.27, .6), (-.29, .72), (-.27, .84), (-.2, .9), (-.1, .9), (.24, .79), (.29, .73), (.3, .66), (.27, .6)]
    o += [rod([(a, .13, b) for a, b in P], .009, k, 6, True), *mv([ring(.11, .01, k, 0, 22, 5, "Y"), cyl(.024, .03, 0, -.015, 0, k, 10, ax="Y"), *[rod([(0, 0, 0), (.11 * cos(a), 0, .11 * sin(a))], .007, k, 4) for a in np.arange(5) * 2 * PI / 5]], x0, .11, .75)]
    top = lambda x: float(np.interp(x, [p[0] for p in P[1:8]], [p[1] for p in P[1:8]]))  # noqa: E731
    K_ = n(14, 34)
    o += [rod([(x, .14, .6), (x, .14, top(x))], .0016, "Steel#6a6d6f", 3) for x in np.linspace(-.26, .28, K_)] + [rod([(-.28, .14, z), (min(.29, .24 + (.79 - z) * 1.0 if z > .74 else .29) if z < .79 else -.1 + (.9 - z) * 3.1, .14, z)], .0016, "Steel#6a6d6f", 3) for z in np.linspace(.62, .89, n(8, 18))]
    # pipe, pressure switch, gauges
    o += [rod([(x0 - .02, -.05, .885), (-.32, -.05, .87), (-.42, -.05, .84), (-.44, -.05, .76), (-.42, -.03, .64), (-.4, 0, .52)], .008, br, 7), cyl(.012, .1, -.36, -.06, .53, br, 10), cyl(.01, .14, -.45, -.06, .62, br, 8, ax="X"), bx(-.34, -.06, .66, .055, .05, .07, k, .005), lat([(0, 0), (.016, 0), (.016, .03), (.01, .036), (0, .036)], PL + "b8302a", 12).move(-.36, -.06, .735)]
    for x, z in ((-.45, .63), (-.37, .59)):
        o += mv([lat([(0, 0), (.03, 0), (.032, .003), (.032, .016), (.028, .02), (.027, .017), (0, .017)], s, 20), cyl(.027, .001, z=.0172, m=PM + "ece6d8", s=18), bx(0, .006, .018, .0015, .02, .0008, PL + "b8302a")], x, -.08, z, rx=90)
    o += [lat([(0, 0), (.008, 0), (.012, .012), (.008, .02), (0, .02)], br, 8).rot("Y", -90).move(-.5, -.06, .62)]
    for e in (-1, 1):                                            # wheels at the back, feet at the front, push bar
        o += mv(hk.tyre(.135, .06, .08, n(0, 20), segs=n(16, 36)) + [lat([(0, -.026), (.02, -.026), (.022, -.016), (.045, -.01), (.08, -.02), (.08, .02), (.045, .01), (.022, .016), (.02, .026), (0, .026)], "Steel#6a6d6f", 18).rot("Y", 90)], .33, e * .225, .135, 90)
        o += [rod([(-.36, e * .1, .17), (-.37, e * .13, .03)], .02, y, 4, sec=[(-.022, -.006), (.022, -.006), (.022, .006), (-.022, .006)]), lat([(0, 0), (.028, 0), (.03, .01), (.026, .032), (0, .032)], RB, 12).move(-.37, e * .13, 0), rod([(.3, e * .135, .52), (.5, e * .135, .58), (.6, e * .135, .68), (.64, e * .135, .86), (.655, e * .12, .9), (.66, e * .09, .915)], .014, y, 8)]
    return o + [rod([(.66, -.09, .915), (.66, .09, .915)], .0165, "Rubber#1d1e20", 8), cyl(.013, .46, .33, -.23, .135, ST, 8, ax="Y")]


def vise():
    m, s, d, o = PM + "35604a", "Steel#a39a90", "Steel#5f5650", []
    pr = lambda pts, w, b=.006, m_=None: G.prism([(-a, c) for a, c in pts], w, b, n(1, 3), m_ or m).rot("Z", -90)  # noqa: E731
    o += [lat([(0, 0), (.085, 0), (.088, .006), (.086, .018), (.07, .024), (.068, .04), (.055, .05), (0, .05)], m, 26), *[g for a in (.6, 2.55, 3.75, 5.7) for g in (mv([G.prism([(-.026, 0), (.026, 0), (.02, .035), (0, .045), (-.02, .035)], .018, .003, 2, m).rot("X", -90)], .078 * cos(a), .078 * sin(a), .009, math.degrees(a) - 90), cyl(.009, .001, .108 * cos(a), .108 * sin(a), .0182, PL + "151413", 12))]]
    o += [cyl(.011, .022, e * .066, .035, .03, s, 6) for e in (-1, 1)] + [cyl(.017, .004, e * .066, .035, .03, s, 14) for e in (-1, 1)]
    # fixed body: runs back as a square anvil, rises to the jaw
    o += [pr([(-.02, .04), (.06, .04), (.075, .09), (.2, .105), (.2, .16), (.08, .168), (.045, .18), (.035, .2), (-.018, .2), (-.02, .15)], .1, .005), pr([(.1, .158), (.198, .158), (.198, .166), (.1, .166)], .085, .001, s)]
    o += [pr([(-.165, .085), (-.14, .07), (-.06, .07), (-.055, .2), (-.085, .2), (-.12, .192), (-.155, .165), (-.172, .125)], .118, .01), bx(0, -.04, .085, .062, .17, .05, d, .003)]
    for y, e in ((-.058, 1), (-.016, -1)):                       # jaws: steel plates with teeth, wider than the body
        o += [bx(0, y + e * .004, .158, .15, .014, .045, d, .0015), bx(0, y - e * .012, .197, .145, .026, .006, s, .002)]
        o += [G.box(.0045, .0045, .002, 0, 1, s).rot("X", 90).rot("Y", 45).move(-.066 + .0078 * i, y + e * .0118, .165 + .0078 * j) for i in range(n(0, 18)) for j in range(5)]
    o += [lat([(0, 0), (.034, 0), (.036, .006), (.03, .014), (0, .014)], m, 20).rot("X", 90).move(0, -.166, .115), cyl(.014, .05, 0, -.225, .115, s, 14, ax="Y"), lat([(0, -.022), (.022, -.022), (.025, -.016), (.025, .016), (.022, .022), (0, .022)], s, 20).rot("X", 90).move(0, -.24, .115)]
    return o + mv([cyl(.0095, .25, -.125, 0, 0, s, 12, ax="X"), *[G.sphere(.0185, 14, 9, s).move(e * .13, 0, 0) for e in (-1, 1)]], 0, -.24, .115, ry=42)


def cordlessdrill():
    b, k, g_, r, o = PL + "3a5672", PL + "25272a", "Rubber#2c2e31", PL + "c8402c", []
    se = lambda y, w, h, z, q=3.4: [(x, y, zz) for x, _, zz in g0.superellipse(0, z, w, h, q, n(18, 36))]  # noqa: E731
    o += [g0.loft([se(-.048, .058, .066, .2), se(-.042, .066, .076, .2), se(.03, .068, .08, .2), se(.085, .066, .08, .2), se(.105, .056, .07, .2), se(.112, .04, .052, .2)], b)]
    o += [g0.loft([se(-.05, .07, .07, .2, 2), se(-.046, .072, .072, .2, 2), se(-.03, .073, .073, .2, 2), se(-.026, .068, .068, .2, 2)], k), bx(0, .03, .2375, .03, .032, .009, r, .003), bx(0, .05, .236, .05, .09, .005, k, .002)]
    c = [lat([(0, 0), (.031, 0), (.0325, .004), (.0325, .024), (.03, .028), (0, .028)], k, 24), lat([(0, .028), (.03, .028), (.0305, .032), (.0305, .05), (.027, .054), (0, .054)], PL + "303236", 24), lat([(0, .054), (.026, .054), (.0265, .058), (.0265, .078), (.0225, .092), (.014, .102), (0, .102)], k, 22), cyl(.009, .012, z=.1, m=ST, s=10, rt=.006), cyl(.0035, .03, z=.11, m=ST, s=8)]
    if hd():
        c += [bx(R_ * cos(a), R_ * sin(a), z, .0022, .0022, h, k) for R_, z, h in ((.0328, .006, .016), (.0268, .06, .016)) for a in np.arange(26) * 2 * PI / 26] + mv(text("12345", .007, PM + "e8e8e0"), 0, 0, .012)
    o += mv(c, 0, -.044, .2, rx=90)
    grip = ((.05, .05, .066, .078), (.07, .04, .055, .074), (.1, .037, .05, .066), (.135, .038, .05, .056), (.165, .046, .066, .048), (.178, .05, .08, .044))
    o += [g0.loft([[(x, y + yc, z) for x, _, y in g0.superellipse(0, 0, w, d, 2.8, n(16, 30))] for z, w, d, yc in grip], b), g0.loft([[(x, y + yc + .004, z) for x, _, y in g0.superellipse(0, 0, w + .003, d * .86, 2.8, n(16, 30))] for z, w, d, yc in grip[1:5]], g_)]
    o += [mv(bx(0, 0, 0, .0405, .036, .002, k, .0008), 0, .072 - .0023 * i, .08 + .008 * i, rx=-12) for i in range(n(0, 9))]
    bt = lambda z, w, d, m: [(x, y + .07, z) for x, _, y in g0.superellipse(0, 0, w, d, 7, n(20, 40))]  # noqa: E731
    o += [g0.loft([bt(0, .07, .115, 0), bt(.004, .078, .124, 0), bt(.032, .078, .124, 0), bt(.036, .074, .12, 0)], k), g0.loft([bt(.034, .074, .12, 0), bt(.04, .078, .124, 0), bt(.052, .076, .12, 0), bt(.062, .056, .085, 0)], b), bx(0, .0065, .012, .042, .005, .032, r, .003), *[bx(0, .0035, .018 + .006 * i, .03, .002, .002, PL + "8a2a1f") for i in range(4)]]
    o += [g0.loft([[(x, y, z) for x, _, z in g0.superellipse(0, .148, w, h, 3, n(8, 16))] for y, w, h in ((.005, .012, .026), (.01, .016, .034), (.03, .016, .034))], r), *[bx(s * .0335, .0, .172, .004, .022, .008, r, .002) for s in (-1, 1)]]
    return o + [bx(e * .0335, .06 + .0085 * i, .185, .003, .0045, .032, PL + "121314", .001) for e in (-1, 1) for i in range(n(3, 5))]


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
    y, o = PL + "dba01c", []
    H, A, B_ = .145, .112, .14
    prof = lambda v: (cos(v * PI / 2) ** .62, sin(v * PI / 2) ** .9)  # noqa: E731
    def ridge(x):                                                # three raised ribs from the front to the back
        return .012 * math.exp(-(x / .015) ** 6) + .007 * (math.exp(-((x - .036) / .0075) ** 6) + math.exp(-((x + .036) / .0075) ** 6))
    def sh(u, v):
        a = 2 * PI * u
        q, h = prof(v)
        x, yy, z = A * cos(a) * q, B_ * sin(a) * q, .018 + (H - .018) * h
        e = ridge(x) * min(1, max(0, h - .35) * 3)
        return x, yy * (1 + e * 2), z + e
    o.append(g0.sheet(sh, n(36, 96), n(8, 22), .003, y))
    peak = lambda a: max(0, -sin(a)) ** 2.2  # noqa: E731
    def brim(u, v):
        a = 2 * PI * u
        w = .012 + .05 * peak(a)
        return (A - .001 + w * v) * cos(a), (B_ - .001 + w * v) * sin(a), .02 - (.004 + .016 * peak(a)) * v ** 1.4 + .002 * (v > .9)
    o.append(g0.sheet(brim, n(36, 80), n(2, 5), .003, y))
    o.append(rod([brim(i / n(36, 72), 1) for i in range(n(36, 72))], .0028, y, 5, True))
    for s in (-1, 1):
        o += [mv(bx(0, 0, 0, .007, .034, .02, y, .002), s * (A + .001), -.03, .022, s * -3), mv(bx(0, 0, 0, .007, .026, .016, y, .002), s * (A - .002), .045, .022, s * 4)]
    return o + [ring(.1, .006, PL + "2a2826", .014, 24).scale(1, 1.25, 1), rod([(-.06, .125, .015), (0, .15, .006), (.06, .125, .015)], .008, PL + "2a2826", 5, sec=[(-.003, -.01), (.003, -.01), (.003, .01), (-.003, .01)])]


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
    f, e_, k, w, o = "Fabric#2b3650", "Fabric#a08a5e", PM + "24272a", "Wood#9a6c40", []
    r = lambda p, a=.0125: rod(p, a, k, n(6, 9))  # noqa: E731
    for s in (-1, 1):                                            # front posts up to the arms, back posts that lean, crossed legs
        o += [r([(s * .3, -.3, .03), (s * .29, -.28, .6)]), r([(s * .29, .22, .05), (s * .275, .26, .4), (s * .24, .37, .98)]), r([(s * .29, .22, .56), (s * .29, .24, .62)], .01)]
        o += [g0.loft([[(s * .295 + a * W, y, z) for a, z in ((-1, .605), (1, .605), (1, .63), (-1, .63))] for y, W in ((-.33, .022), (-.31, .034), (-.1, .03), (.2, .026), (.28, .02))], w)]
        o += [lat([(0, 0), (.026, 0), (.028, .012), (.02, .045), (0, .045)], "Rubber#1d1e20", 10).move(s * .3, -.3, 0), lat([(0, 0), (.026, 0), (.028, .012), (.02, .045), (0, .045)], "Rubber#1d1e20", 10).move(s * .29, .22, 0), *[G.sphere(.019, 8, 6, k).move(s * .29, y, z) for y, z in ((-.285, .4), (.25, .4), (-.28, .58))]]
        o += [r([(s * .3, -.3, .05), (s * .28, .25, .4)], .0095), r([(s * .29, .22, .05), (s * .285, -.285, .4)], .0095)]
    o += [r([(a * .3, y, .05), (-a * .285, y * .95, .4)], .0105) for a in (-1, 1) for y in (-.3, .24)] + [cyl(.012, .03, 0, y - .015, .225, ST, 8, ax="Y") for y in (-.292, .234)]
    def seat(u, v):
        x = 2 * u - 1
        return .285 * x, -.3 + .54 * v, .425 - .05 * (1 - x * x) * (.5 + .5 * sin(PI * v)) - .03 * v + .02 * (v < .04)
    def back(u, v):
        x = 2 * u - 1
        W = .275 - .035 * v
        return W * x, .235 + .135 * v + .045 * (1 - x * x) * (1 - .55 * v), .375 + .6 * v + .012 * (1 - x ** 4) * (v > .97)
    o += [g0.sheet(seat, n(8, 20), n(6, 16), .012, f), g0.sheet(back, n(8, 20), n(7, 20), .012, f)]
    ed = lambda fn, P, off: rod([tuple(np.array(fn(*p)) + off) for p in P], .0075, e_, 5)  # noqa: E731
    U = np.linspace(0, 1, n(7, 14))
    o += [ed(back, [(u, 1) for u in U], (0, 0, .004)), *[ed(back, [(u, v) for v in U], (0, -.006, 0)) for u in (.0, 1.)], ed(seat, [(u, 0) for u in U], (0, -.004, 0)), *[ed(seat, [(u, v) for v in U], (0, 0, .005)) for u in (0., 1.)]]
    o += [rod([tuple(np.array(back(u, v)) + (0, -.0075, 0)) for u in U], .0016, "Fabric#4a5870", 3) for v in (.33, .66)] + [rod([tuple(np.array(back(u, v)) + (0, -.0075, 0)) for v in U], .0016, "Fabric#4a5870", 3) for u in (.25, .75)] + [rod([tuple(np.array(seat(u, v)) + (0, 0, .0075)) for u in U], .0016, "Fabric#4a5870", 3) for v in (.5,)]
    return o + [bx(.3, .08, .3, .014, .17, .26, "Fabric#232c42", .004), bx(.3, .08, .55, .018, .175, .015, e_, .003)]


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
    g_, f, k, st, o = PL + "4c5236", "Fabric#8f7a52", PL + "2c3022", "Fabric#4f5236", []
    kid = lambda z, w, d, q=2.8: [(x, y + .1 * x * x / .15, z) for x, _, y in g0.superellipse(0, 0, w, d, q, n(22, 44))]  # noqa: E731
    o += [g0.loft([kid(.12, .15, .078), kid(.15, .15, .078), kid(.172, .135, .07), kid(.188, .1, .058), kid(.197, .058, .046), kid(.202, .05, .044), kid(.214, .05, .044)], g_)]
    o += [g0.loft([kid(0, .13, .065), kid(.006, .15, .083), kid(.03, .16, .09), kid(.1, .164, .093), kid(.15, .163, .091), kid(.153, .157, .086), kid(.149, .15, .08)], f), *[rod([(x, y, z) for x, y, z in kid(zz, .1635 + d, .0925 + d)], .002, "Fabric#a8946a", 3, True) for zz, d in ((.148, .0), (.022, -.003))]]
    for e in (-1, 1):                                            # flaps over the shoulders with snap buttons
        def flap(u, v, e=e):
            a = PI * (.06 + .88 * u)
            x = e * (.048 + .036 * (1 - 2 * u) * (1 - .1 * v))
            return x + e * .0, -.0475 - .004 * sin(PI * v) + .1 * x * x / .15 + .018 * (1 - v) ** 2, .182 - .062 * v * (.55 + .45 * sin(a) ** .6) + .004 * sin(a)
        o += [g0.sheet(flap, n(6, 14), n(4, 9), .0035, f), lat([(0, 0), (.0085, 0), (.008, .003), (.004, .0045), (0, .0045)], PL + "1d1f24", 14).rot("X", 90).move(e * .05, -.0495, .135)]
        o += [bx(e * .046, -.0468, .004, .026, .003, .118, st, .001), bx(e * .046, -.0482, .006, .003, .001, .112, "Fabric#3c4028")]
    o += [lat([(0, .212), (.0275, .212), (.0285, .215), (.0285, .221), (.0265, .223), (.0265, .2235), (.03, .225), (.0305, .228), (.0305, .25), (.029, .254), (.02, .256), (0, .256)], k, n(18, 30)), *[bx(.0305 * cos(a), .0305 * sin(a), .227, .0032, .0032, .024, k) for a in np.arange(n(12, 22)) * 2 * PI / n(12, 22)]]
    return o + [rod([(.027, 0, .2205), (.045, 0, .226), (.066, 0, .244), (.078, 0, .238), (.08, 0, .222), (.068, 0, .205), (.05, 0, .2), (.03, 0, .207)], .003, k, 5, sec=[(-.0065, -.0018), (.0065, -.0018), (.0065, .0018), (-.0065, .0018)])]


def firstaid():
    r, w, k, o = "Fabric#a3262a", "Fabric#ece6d8", PL + "2a2222", []
    se = lambda y, a, b: [(x, y, z + .1) for x, _, z in g0.superellipse(0, 0, a, b, 5, n(18, 44))]  # noqa: E731
    o += [g0.loft([se(-.055, .27, .18), se(-.045, .29, .2), se(.045, .29, .2), se(.055, .27, .18)], r)]
    o += [rod([(x, y, z) for x, y, z in se(yy, .294, .204)], .0035, k, 4, True) for yy in (-.042, .042)] + [rod([(x, 0, z) for x, _, z in se(0, .292, .202)], .002, ST, 4, True)]
    o += [bx(0, -.058, .055, .034, .004, .09, w, .001), bx(0, -.058, .083, .09, .004, .034, w, .001)]
    o += [rod([(-.06, 0, .2), (-.05, 0, .235), (0, 0, .245), (.05, 0, .235), (.06, 0, .2)], .008, r, 6, sec=[(-.012, -.005), (.012, -.005), (.012, .005), (-.012, .005)])] + [bx(x, -.05, .185, .008, .006, .022, ST, .001) for x in (.03, .045)] + [bx(e * .146, 0, z, .004, .06, .018, "Fabric#c9b68a") for e in (-1, 1) for z in (.05, .09)]
    return o


def ropebundle():
    y, b, o = "Straw#b98e3c", "Straw#4a6a72", []
    K_ = n(18, 46)
    N = n(7, 9)
    for i in range(N):                                           # loops of a long hank, pinched in the middle
        a, h, lay = .235 - .010 * (i % 5), .078 - .013 * (i % 5), i // 3
        P = [(a * cos(t) * (1 + .03 * sin(i * 2.1)), (h * sin(t) * (.34 + .8 * abs(cos(t)) ** 1.2)) + .006 * sin(i * 1.7), .012 + .021 * lay + .016 * abs(cos(t)) * (1 + .5 * sin(i * 3.1)) * (lay > 0) + .004 * cos(3 * t + i)) for t in np.arange(K_) * 2 * PI / K_]
        o += rope(P, .0095, y if i % 4 != 3 else "Straw#c9a050", True)
        if hd():                                                 # blue flecks of the braid
            for j in range(i % 2, 46, 2):
                p, q = np.array(P[j]), np.array(P[(j + 1) % 46])
                o.append(g0.cylinder(.0022, .012, 4, 0, 1, b).rot("Y", 90).rot("Z", math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) + 28).move(p[0], p[1], p[2] + .0092))
    M_ = n(5, 7)
    for i in range(M_):                                          # wraps across the waist
        x = -.05 + .1 * i / (M_ - 1)
        o += rope([(x + .012 * sin(t), .05 * cos(t), .037 + .041 * sin(t)) for t in np.arange(n(12, 26)) * 2 * PI / n(12, 26)], .0095, y, True)
    return o


def firewood():
    """Split logs in a bundle: flat inner faces, bark outside."""
    o, P = [], [(-.185, .07, 20), (-.065, .062, 190), (.06, .064, 75), (.18, .07, -40), (-.125, .17, 150), (0, .165, 10), (.125, .17, -80), (-.06, .262, 100), (.065, .265, 20)]
    for i, (y, z, tw) in enumerate(P):
        L, R_ = .5 + rnd(-.05, .05), .1 + rnd(-.006, .008)
        a0, a1 = -rnd(.72, .95), rnd(.72, .95)
        k = n(5, 12)
        arcp = [(R_ * cos(a) * (1 + .03 * sin(a * 9 + i)), R_ * sin(a)) for a in np.linspace(a0, a1, k)]
        c = np.array([R_ * .5, 0])
        tip = (.004, .0)
        nx = n(2, 9)
        xs = np.linspace(-L / 2, L / 2, nx)
        V, F, U = [], [], []
        for x in xs:
            for p in arcp:
                j = 1 + (.045 * sin(x * 60 + p[1] * 90 + i) + .03 * sin(x * 23 + p[1] * 210) if hd() else 0)
                V.append((x, (p[0] * j - c[0]), p[1] * j - c[1]))
        for a in range(nx - 1):
            for b in range(k - 1):
                q = a * k + b
                f = (q, q + k, q + k + 1, q + 1)
                F.append(f)
                U.append([(V[v][0], V[v][2]) for v in f])
        g = ultra.mesh(V, F, U, "Bark#6a5644")
        g.smooth = 45
        wd = ("Wood#c49a66", "Wood#b58a58", "Wood#cfa876")[i % 3]
        def split(p, q, wd=wd):
            return g0.sheet(lambda u, v: (-L / 2 + L * u, (p[0] + (q[0] - p[0]) * v) - c[0] + (.004 * sin(u * 31 + v * 9) * sin(PI * v) if hd() else 0), (p[1] + (q[1] - p[1]) * v) - c[1] + (.003 * sin(u * 17 + i) * sin(PI * v) if hd() else 0)), n(1, 16), n(1, 5), .002, wd)
        e = [g, split(tip, arcp[0]), split(arcp[-1], tip)] + [g0.loft([[(x, a - c[0], b - c[1]) for a, b in [tip, *arcp]] for x in (X, X + .001)], ("Wood#c9a06a", "Wood#d4b080")[i % 2]) for X in (-L / 2, L / 2)]
        o += mv(e, 0, 0, 0, 0, tw)
        for h in o[-len(e):]:
            h.move(0, y, z)
    K_, w = n(14, 44), "Straw#b39b72"
    for dx in (-.008, .012):
        o += rope([(.05 + dx + .03 * sin(a), .262 * cos(a) * (.9 + .1 * abs(cos(a))), .165 + .172 * sin(a)) for a in np.arange(K_) * 2 * PI / K_], .0085, w, True)
    o += rope([(.05, 0, .34), (.0, .06, .37), (-.05, .03, .36), (-.02, -.02, .345), (.05, 0, .345), (.1, -.05, .37), (.13, -.01, .36), (.09, .02, .345), (.05, 0, .345)], .0075, w)
    return o + rope([(.05, 0, .345), (.08, -.1, .33), (.1, -.2, .27), (.11, -.262, .17)], .0075, w) + rope([(.05, 0, .345), (-.01, -.09, .335), (-.03, -.18, .29)], .0075, w) + [G.sphere(.019, 9, 6, w).move(.05, 0, .345)]


def stump():
    k = n(40, 150)
    def f(u, v):
        a = 2 * PI * u
        root = max(0, cos(a * 3.5 + .7 * sin(a))) ** 1.6 * (1 - v) ** 2.6
        fl = .010 * sin(a * 23 + 2 * v) + .007 * sin(a * 41 + 3 * sin(v * 3)) + .004 * sin(a * 67) if hd() else .012 * sin(a * 11)
        r = .285 + .05 * (1 - v) ** 2 + .25 * root + fl * (1.5 - .5 * v)
        return r * cos(a), r * sin(a), .42 * v - .0 + .012 * (v > .99) * sin(a * 9)
    g = g0.sheet(f, k, n(6, 22), .01, "Bark#75604a")
    g.smooth = 50
    o = [g, cyl(.283, .02, z=.4, m="Wood#b8905e", s=n(26, 52))] + [ring(r, .0022, "Wood#8a643c", .42, n(20, 36), n(3, 4)) for r in ((.06, .12, .18, .24) if not hd() else np.linspace(.02, .272, 17))]
    o += [bx(0, .14, .4195, .0035, .26, .0015, "Wood#4a3018").rot("Z", a) for a in (10, 95, 150, 255)]
    for _ in range(n(14, 70)):                                   # moss in cushions that lie in the furrows, thicker near the ground
        u, v = rnd(0, 1), rnd(0, .75) ** 1.3
        p = np.array(f(u, v))
        g = G.sphere(rnd(.016, .038), 7, 5, ("GGrass#4c5626", "GGrass#5a6630", "GGrass#3e481e")[int(rnd(0, 3))], rnd(.3, .45))
        g = ultra.erode(g, .010, .009) if hd() else g
        o.append(g.rot("X", 70).rot("Z", math.degrees(2 * PI * u) + 90).move(p[0] * .99, p[1] * .99, p[2] + .01))
    return o


def stone(r, m, sx=1.2, sy=.9, sz=.72):
    g = G.sphere(r, 10, 7, m).scale(sx, sy, sz)
    for v in g.bm.verts:
        q = v.co
        v.co *= 1 + .1 * sin(q.x * 23 / r * .1 + r * 90) * cos(q.y * 19 / r * .1 + r * 40)
    return ultra.erode(g, .03, .004) if hd() else g


def campfire():
    o = [cyl(.34, .018, m="Clay#2e2a27", s=22)] + coals(.44, .44, .035, n(60, 170), .2, .026)
    C = ("Concrete#8f8b82", "Concrete#7d7a73", "Concrete#9c9486", "Concrete#837a6c")
    for i in range(10):                                          # river stones, rounder than they are wide
        a, r = 2 * PI * i / 10 + rnd(-.05, .05), rnd(.092, .112)
        o.append(mv(stone(r, C[(i * 3) % 4], 1.22, .92, .84), .4 * cos(a), .4 * sin(a), r * .68, math.degrees(a) + 90 + rnd(-15, 15), rnd(-8, 8)))
    for a, x, y, z, t, L in ((40, -.03, .03, .12, 16, .36), (-38, .06, .02, .1, -6, .3), (95, -.07, -.05, .07, 4, .26)):       # charred logs, glowing underneath
        g = cyl(.042, L, -L / 2, 0, 0, "Bark#2f2722", 11, ax="X")
        o += mv([ultra.erode(g, .028, .007, .5) if hd() else g, cyl(.036, L + .006, -L / 2 - .003, 0, 0, "Wood#4a382a", 11, ax="X"), bx(0, 0, -.045, L * .6, .03, .012, "PaintedMetal#ff6a1a*")], x, y, z, a, 0, t)
    fl = lambda h, w, m: g0.sheet(lambda u, v: (w * (u - .5) * (1 - v) ** .7 * (1 + .6 * sin(PI * v)) + .018 * sin(v * 5), .012 * sin(v * 7 + u * 2), h * v), n(3, 5), n(4, 9), .002, m)  # noqa: E731
    return o + [mv(fl(h, w, c), x, y, .05, a) for x, y, h, w, a, c in ((0, .02, .16, .09, 20, "PaintedMetal#ff8a24*"), (.05, -.03, .12, .07, 80, "PaintedMetal#ff6a1a*"), (-.06, 0, .13, .07, 140, "PaintedMetal#ffa63a*"), (.0, .07, .1, .06, 50, "PaintedMetal#ff7a1e*"))]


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
    """Bird's nest fern: broad glossy leaves with a strong rib that stand up and bend over."""
    o, k = [], n(18, 30)
    G4, V = ("Blade#a8cc62", "Blade#98c054", "Blade#b6d470", "Blade#8ab24a"), ([], [], [], [])
    L = [Leaves() for _ in G4]
    for i in range(k):
        q = i / k
        W, Ln = .15 - .035 * q, .66 - .2 * q + rnd(-.05, .05)
        L[i % 4].add((.035 * cos(i * 2.4), .035 * sin(i * 2.4), .1), i * 137.5 + rnd(-8, 8), 38 + 46 * q, Ln, W, 1.25 - .75 * q, n(6, 16), .3, n(.03, .05), .72)
    o += [l.done(c) for l, c in zip(L, G4)]  # noqa: E741
    o += [G.sphere(.075, 10, 7, "Bark#5f4430", .9).move(0, 0, .07)]
    for i in range(n(26, 110)):
        a, r, z = i * 2.4, rnd(.06, .17), rnd(.03, .1)
        o.append(rod([(.055 * cos(a), .055 * sin(a), z), (r * .85 * cos(a + .4), r * .85 * sin(a + .4), z * .6 + .015), (r * cos(a + .1), r * sin(a + .1), .003)], rnd(.0022, .0045), "Bark#6b4c34", 3))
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
