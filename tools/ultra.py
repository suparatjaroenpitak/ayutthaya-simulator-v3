"""The ultra detail level: the same models built again with modelled detail instead of painted detail.
install(ns, True) swaps the building blocks of make_world.py (box, wall, roof slope, ruin ring, tree crown, wheel ...) for the
versions below, so every building keeps its plan, its size and its fracture pattern and only gets richer geometry:
rounded edges, real roof tiles, window frames and mullions, roller-shutter slats, eroded brick, branches, single leaf blades."""
import math
import bmesh
import numpy as np
from mathutils import Vector, noise
from im3d import geo
import architecture_kit as ak
import hard_surface_kit as hk
import interiors as it

FINE = {"props": 2.6, "things": 2.6, "trees": 4, "farm": 3.4}   # the small sets can afford rounder parts
RH = np.random.default_rng(99)          # extra detail has its own dice: the base model must break in the same places


class Rich:
    """im3d.geo with more segments and never a razor edge."""
    curvy = False

    def __init__(s, k):
        s.k = k

    def __getattr__(s, n):
        return getattr(geo, n)

    def box(s, sx, sy, sz, bevel=0, segs=1, mat="Default", base=False):
        m = min(sx, sy, sz)
        return geo.box(sx, sy, sz, max(bevel, min(.018, m * .22)) if m > .024 else 0, 2 if bevel > .02 else 1, mat, base)

    def prism(s, pts, depth, bevel=0, segs=1, mat="Default", holes=()):
        return geo.prism(pts, depth, max(bevel, min(.02, depth * .2)), 1, mat, holes)

    def cylinder(s, r, h, segs=24, bevel=0, bsegs=1, mat="Default", r_top=None):
        return geo.cylinder(r, h, max(10, int(segs * s.k)), max(bevel, min(.012, r * .15, h * .2)), 1, mat, r_top)

    def lathe(s, prof, segs=32, mat="Default", closed=False):
        return geo.lathe(prof, int(segs * s.k), mat, closed)

    def sphere(s, r, segs=24, rings=12, mat="Default", sz=1.0):
        return geo.sphere(r, int(segs * 1.6), int(rings * 1.6), mat, sz)

    def pipe(s, a, b, h, segs=24, bevel=0, mat="Default"):
        return geo.pipe(a, b, h, int(segs * s.k), max(bevel, .003), mat)

    def sweep(s, path, radius=.01, segs=12, mat="Default", section=None, closed=False, taper=None):
        p = path if len(path) < 3 or closed or radius < .02 else smooth_path(path, 3)
        return geo.sweep(p, radius, max(5, int(segs * min(s.k, .6 + radius * 40))), mat, section, closed, taper)

    def superellipse(s, cx, cz, w, h, n=4.0, segs=32, y=0.0):
        return geo.superellipse(cx, cz, w, h, n, int(segs * 2), y)

    def sheet(s, fn, nu, nv, t, mat="Default"):
        return geo.sheet(fn, nu * 3, nv * 3, t, mat)

    def rounded_profile(s, pts, radius=.003, segs=2):
        return geo.rounded_profile(pts, radius, 1)

    def loft(s, sec, mat="Default", caps=True, bevel=0.0):
        if s.curvy and len(sec) > 3:                              # bodywork: join the sections by curves
            q = np.array([smooth_path([x[i] for x in sec], 4) for i in range(len(sec[0]))])
            sec = [[tuple(p) for p in q[:, j]] for j in range(q.shape[1])]
        return geo.loft(sec, mat, caps, bevel)


def smooth_path(P, k):
    """Catmull-Rom through the points."""
    P = [np.array(p, float) for p in P]
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for j in range(k):
            t = j / k
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return [*out, tuple(P[-1])]


def mesh(V, F, UV, mat, **k):
    """Free mesh: vertices, faces (index lists) and one uv per face corner, in metres."""
    bm = bmesh.new()
    lay = bm.loops.layers.uv.new(geo.UV)
    vs = [bm.verts.new(v) for v in V]
    for f, u in zip(F, UV):
        q = bm.faces.new([vs[i] for i in f])
        for lp, w in zip(q.loops, u):
            lp[lay].uv = w
    g = geo.Geo(bm, mat, None, True)
    for a, b in k.items():
        setattr(g, a, b)
    return g


# ---------------------------------------------------------------- roofs

def tiles(L, run, rise, mat, sag, t, budget=6500):
    """Every tile course is a scalloped strip that lies on the one below; a slab carries them."""
    S = math.hypot(run, rise)
    w = .24
    budget = min(budget, 700 + L * S * 75)
    while (L / w) * (S / (w * 1.25)) * 16 > budget:
        w *= 1.12
    nx, ny, q = max(2, round(L / w)), max(2, round(S / (w * 1.25))), 4
    no = Vector((0, -rise, run)).normalized()
    amp, lap = w * .16, w * .13
    V, F, U = [], [], []
    at = lambda s: (-run * s, -rise * s - sag * math.sin(math.pi * s))  # noqa: E731  s: 0 ridge .. 1 eaves
    n = nx * q + 1
    for c in range(ny):
        s0, s1 = c / ny, min(1.012, (c + 1.12) / ny)
        o = len(V)
        for row, (s, k) in enumerate(((s0, .25), (s1, 1), (s1, 0))):
            y, z = at(s)
            for i in range(n):
                g = (i / q + (c % 2) * .5) % 1
                h = lap * k + (amp * math.sin(math.pi * g) ** .7 if row < 2 else amp * .75 * math.sin(math.pi * g) ** .7 - .004)
                V.append((L * (i / (n - 1) - .5), y + no.y * h, z + no.z * h + (-.02 * math.sin(math.pi * g) if row else 0)))
        for row in range(2):
            for i in range(n - 1):
                a, b = o + row * n + i, o + (row + 1) * n + i
                F.append((a, b, b + 1, a + 1))
                j = RH.integers(0, 7) * .13 if i % q == 0 else j  # noqa: F821
                U.append([(V[k][0] + j, s0 * S * 1.0 + (0 if k < o + n else w * 1.3) + j) for k in F[-1]])
    name = mat.replace("RoofTile", "Clay")
    top = mesh(V, F, U, name, smooth=62, fine=True)
    slab = geo.sheet(lambda u, v: (L * (u - .5), -run * (1 - v), -rise * (1 - v) - sag * math.sin(math.pi * v)), 1, 6 if sag else 1, t * .8, "Wood").nocol()
    return [top, slab]


def slope(L, run, rise, mat="RoofTile#b5532f!", sag=0, t=.12, n=5):
    name = mat.split("#")[0].rstrip("!*")
    if name == "RoofTile":
        return Many(tiles(L, run, rise, mat, sag, t))
    if name == "Corrugated":                                                       # 13 waves a metre, in step with the texture
        k = max(4, round(L * 13) * 3)
        no = Vector((0, -rise, run)).normalized()
        g = geo.sheet(lambda u, v: (L * (u - .5), -run * (1 - v) + no.y * .011 * math.sin(L * (u - .5) * 26 * math.pi), -rise * (1 - v) + no.z * .011 * math.sin(L * (u - .5) * 26 * math.pi)), k, 1, .004, mat).nocol()
        g.smooth, g.fine = 80, False
        bat = [geo.box(L - .1, .05, .06, .008, 1, "Wood").move(0, -run * q, -rise * q - .06) for q in (.12, .5, .9)]
        return Many([g, *bat])
    k = max(8, int(L * 4))                                                          # cloth: sag between ribs and a scalloped front
    g = geo.sheet(lambda u, v: (L * (u - .5), -run * (1 - v), -rise * (1 - v) - .035 * L ** .5 * math.sin(math.pi * v) * (.7 + .3 * math.cos(u * 2 * math.pi * max(1, round(L))))), k, 5, .012, mat).nocol()
    m = max(4, round(L / .28))
    front = geo.sheet(lambda u, v: (L * (u - .5), -run - .015 * math.sin(u * 40), -rise - .02 - (1 - v) * (.12 + .06 * abs(math.sin(u * m * math.pi)))), m * 4, 1, .008, mat).nocol()
    g.smooth = front.smooth = 80
    g.fine = front.fine = True
    return Many([g, front, geo.cylinder(.022, L, 10, .003, 1, "Steel").rot("Y", 90).move(-L / 2, -run, -rise - .02)])


class Many(list):
    """Several parts that make_world.py may move and turn like one."""
    def _all(s, f, *a, **k):
        for g in s:
            getattr(g, f)(*a, **k)
        return s

    def move(s, *a, **k): return s._all("move", *a, **k)          # noqa: E704
    def rot(s, *a, **k): return s._all("rot", *a, **k)            # noqa: E704
    def scale(s, *a, **k): return s._all("scale", *a, **k)        # noqa: E704
    def nocol(s): return s                                        # noqa: E704


# ---------------------------------------------------------------- walls

def wall(ns):
    B, fit_uv = ns["B"], ns["fit_uv"]
    box = lambda x, y, z, w, d, h, m, bv=.012: geo.box(w, d, h, min(bv, .3 * min(w, d, h)), 1, m, base=True).move(x, y, z).nocol()  # noqa: E731

    def fn(L, H, t, ops, mat, trim="Plaster", frame="PaintedMetal#6b6f73", win="Window*"):
        out = [geo.panel(L, H, t, [o[1:] for o in ops], .006, 1, mat)]
        if L > 3 and "Corrugated" not in mat:
            out += [box(L / 2, -t / 2 - .02, 0, L, .05, .22, trim), box(L / 2, -t / 2 - .03, H - .14, L, .07, .12, trim, .02)]
        if "Wood" in mat:                                                            # lapped boards
            cuts = sorted({0, L, *[v for o in ops for v in (o[1], o[1] + o[3])]})
            for a, b in zip(cuts, cuts[1:]):
                op = [o for o in ops if o[1] < (a + b) / 2 < o[1] + o[3]]
                for i in range(int(H / .2)):
                    z = i * .2
                    if b - a > .08 and not any(o[2] - .1 < z + .1 < o[2] + o[4] + .05 for o in op):
                        out.append(geo.prism([(0, 0), (.026, 0), (.008, .205), (0, .205)], b - a, .002, 1, mat).rot("Z", -90).move((a + b) / 2, -t / 2, z).nocol())
        for k, x, z, w, h in ops:
            c, y = x + w / 2, -t / 2
            if k == "w":
                out += [fit_uv(B(c, .03, z, w, .03, h, win))]
                out += [box(x + s, y - .015, z - .05, .09, .06, h + .1, trim) for s in (-.045, w + .045)]
                out += [box(c, y - .015, z + h, w + .2, .07, .10, trim, .02), box(c, y - .03, z + h + .1, w + .28, .12, .04, trim, .015), box(c, y - .06, z - .08, w + .26, .2, .08, trim, .02)]
                n = 2 if w < 1.7 else 3
                out += [box(x + w * i / n, 0, z, .055, .07, h, frame) for i in range(n + 1)] + [box(c, 0, z + q, w, .07, .055, frame) for q in (0, h * .68, h - .055)]
                if w <= 1.45 and "Wood" in frame + trim:                             # open shutters beside the window
                    for s in (-1, 1):
                        out += [g.move(c + s * (w / 2 + .09) + (0 if s > 0 else 0), y - .05, z).nocol() for g in ak.shutter_leaf(w / 2 - .02, h, .035, "PaintedWood#7a4a2a", "Steel", 7, s) if g.mat != "Steel"]
                elif h > 1.1 and w < 1.7:                                            # iron bars
                    out += [geo.cylinder(.009, h, 6, 0, 1, "Steel").move(x + w * (i + .5) / 6, y - .01, z).nocol() for i in range(6)]
            elif k in "dsg":
                out += it.opening(k, x, z, w, h, t, trim if k == "d" and "Wood" in trim else frame, ns["far"])
                if k == "d":
                    out += [box(x + q, y - .01, z, .1, .06, h, trim if "Wood" in trim else frame) for q in (-.03, w + .03)] + [box(c, y - .01, z + h, w + .2, .08, .1, trim if "Wood" in trim else frame), box(c, y - .12, z, w + .2, .3, .05, "Concrete")]
                elif k == "s":
                    out += [geo.cylinder(.13, w, 14, .004, 1, "PaintedMetal#c3c8ca").rot("Y", 90).move(x, .12, z + h - .16).nocol()]
        return out
    return fn


# ---------------------------------------------------------------- ruins

def refine(g, s, passes=5):
    """Split edges longer than s (metres) until the surface can carry relief."""
    bm = g.bm
    for _ in range(passes):
        ed = [e for e in bm.edges if e.calc_length() > s]
        if not ed or len(bm.faces) > 30000:
            break
        bmesh.ops.subdivide_edges(bm, edges=ed, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    return g


def erode(g, s=.55, amp=.07, course=0):
    """Weathering: broad waves, bites out of the edges and, for brick, the steps of the courses."""
    b = g.bounds()
    S = (b[1] - b[0])
    if S.max() < 1.5:
        s = .3
    refine(g, max(s, S.max() / 45))
    g.bm.normal_update()
    lo = b[0][2]
    mv = []
    for v in g.bm.verts:
        p, n = v.co, v.normal
        d = noise.fractal(p * .45, 1.0, 2.1, 3) * amp + noise.noise(p * 2.3) * amp * .45
        bite = max(0, noise.noise(p * .9 + Vector((7, 3, 1))) - .28)
        sharp = v.calc_shell_factor() if v.link_faces else 1
        d -= bite * amp * 5 * min(1, max(0, sharp - 1.02) * 4)
        if course:
            d += (.5 - (p.z / course) % 1) * .03
        mv.append((v, n * d * (1 if p.z > lo + .1 else .3)))
    for v, d in mv:
        v.co += d
    geo.box_uv(g.bm)
    g.smooth, g.fine = 32, True
    return g


def weeds(P, n, tint="#b8c88a"):
    """Grass tufts and seedlings in the cracks: P = list of (x, y, z)."""
    V, F, U = [], [], []
    for _ in range(n):
        x, y, z = P[RH.integers(len(P))]
        for _ in range(7):
            a, l, o = RH.uniform(0, 6.28), RH.uniform(.18, .55), len(V)
            c, s, w = math.cos(a), math.sin(a), .012
            for k in range(4):
                t = k / 3
                r, h = l * .5 * t ** 1.6, l * t * (1 - .25 * t)
                for q in (-1, 1):
                    V.append((x + c * r - s * w * q * (1 - t * .9), y + s * r + c * w * q * (1 - t * .9), z + h))
            for k in range(3):
                F.append((o + 2 * k, o + 2 * k + 1, o + 2 * k + 3, o + 2 * k + 2))
                U.append([(0, k / 3), (1, k / 3), (1, (k + 1) / 3), (0, (k + 1) / 3)])
    return mesh(V, F, U, "Blade" + tint, uvraw=True, puff=(0, 0, -30), fine=True)


def bricks(P, n, spread, mat="RuinBrick", size=(.32, .16, .09)):
    out = []
    for _ in range(n):
        x, y, z = P[RH.integers(len(P))]
        k = RH.uniform(.7, 1.1)
        out.append(geo.box(size[0] * k, size[1] * k, size[2] * k, .012, 1, mat).rot("Z", RH.uniform(0, 180)).rot("X", RH.normal(0, 9)).move(x + RH.normal(0, spread), y + RH.normal(0, spread), z + size[2] * .45).nocol())
    return out


def petals(w, z, h, mat, n=5):
    """Row of stucco antefixes (kleep khanun) round a redented prang storey of width w."""
    out = []
    for a in range(4):
        for i in range(n):
            u = (i / (n - 1) - .5) * w * .92
            k = h * (1.15 if i == n // 2 else 1 - .08 * abs(i - n // 2))
            d = w / 2 * (1.0 - .10 * abs(i - n // 2) * 2 / max(1, n // 2) * 1.2)
            b = w * .085
            g = geo.prism([(-b, 0), (b, 0), (b * 1.05, k * .45), (b * .55, k * .8), (0, k), (-b * .55, k * .8), (-b * 1.05, k * .45)], w * .05, .03, 1, mat)
            out.append(g.rot("X", -5).move(u, -d, z).rot("Z", 90 * a).nocol())
    return out


# ---------------------------------------------------------------- plants

def tube(P, r0, r1, seg=8, mat="Bark", k=3):
    return geo.sweep(smooth_path(P, k), r0, seg, mat, taper=lambda t: 1 + (r1 / r0 - 1) * t)


def trunk(h, r, top, flare=1.9):
    """Bole with root flares and bumps."""
    n, m = 26, 14
    rings = []
    for j in range(m + 1):
        t = j / m
        z = -.3 + (h + .3) * t
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = 1 + (flare - 1) * max(0, 1 - t * 4) ** 2 * (.55 + .45 * math.cos(a * 5 + 1)) + .10 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, z * 1.3)))
            q = r * (1.25 - .55 * t) * k
            ring.append((top[0] * t * t + q * math.cos(a), top[1] * t * t + q * math.sin(a), z))
        rings.append(ring)
    g = geo.loft(rings, "Bark")
    g.smooth = 80
    return g


def leaves(c, r, n, size, tint):
    """Single folded leaves in sprays all over an uneven crown."""
    V, F, U = [], [], []
    for _ in range(n):
        d = RH.normal(0, 1, 3)
        d /= np.linalg.norm(d)
        k = (.80 + .22 * noise.noise(Vector(tuple(d * 2.3 + c)))) * RH.uniform(.72, 1.05)
        at = c + d * r * k * (1, 1, 1 if d[2] > -.2 else .75)
        for _ in range(13):
            p = at + RH.normal(0, .42, 3) * size
            out = d + RH.normal(0, .75, 3) + (0, 0, -.35)                 # leaves hang a little and point outwards
            out /= np.linalg.norm(out)
            s = np.cross(out, (0, 0, 1.)) + RH.normal(0, .3, 3)
            s /= np.linalg.norm(s) + 1e-6
            up, l, o = np.cross(s, out), size * RH.uniform(.32, .55), len(V)  # noqa: E741
            w = l * .24
            V += [tuple(p), tuple(p + out * l * .45 + s * w + up * w * .5), tuple(p + out * l * .5), tuple(p + out * l * .45 - s * w + up * w * .5), tuple(p + out * l - up * l * .12)]
            F += [(o, o + 1, o + 2), (o, o + 2, o + 3), (o + 1, o + 4, o + 2), (o + 2, o + 4, o + 3)]
            U += [((.5, 0), (1, .45), (.5, .5)), ((.5, 0), (.5, .5), (0, .45)), ((1, .45), (.5, 1), (.5, .5)), ((.5, .5), (.5, 1), (0, .45))]
    return mesh(V, F, U, "Blade" + {"": "#8aa868", "#b8d49a": "#7c9a5c", "#d8f0b0": "#9dbb74"}.get(tint, tint), uvraw=True, puff=tuple(c), fine=True)


def crown(ns, c, r, n, size, mat, tint, root, rb):
    """Boughs and twigs inside the crown, small leaf sprays on the outside."""
    c, r = np.array(c, float), np.array(r, float)
    out, tips = [], []
    for i in range(13):
        a, e = i * 2.4 + RH.uniform(-.3, .3), RH.uniform(-.25, .9)
        d = np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)])
        tip = c + d * r * .72
        mid = (np.array(root) + tip) / 2 + RH.normal(0, .06, 3) * r.max() + [0, 0, -.05 * r.max()]
        out.append(tube([root, mid, tip], rb * .55, rb * .12, 7))
        for _ in range(6):
            q = tip + np.clip(RH.normal(0, .22, 3), -.3, .3) * r
            s = mid * .35 + tip * .65
            out.append(tube([s, (s + q) / 2 + RH.normal(0, .04, 3) * r.max(), q], rb * .16, rb * .04, 5, k=2))
            tips.append(q)
    leaf = leaves(c, r, n, size, tint) if mat == "Leaf" else ns["cards0"](c, r, n, size, mat, tint)
    leaf.fine = True
    return out + [leaf]


def frond(L, w, seg, droop, up, n, tint, rib="Blade#c9c98a"):
    """Palm frond along +X with single leaflets."""
    pts, p, e = [np.zeros(3)], np.zeros(3), up
    for _ in range(seg):
        p = p + L / seg * np.array([math.cos(e), 0, math.sin(e)])
        e -= droop / seg
        pts.append(p)
    pts = np.array(pts)
    V, F, U = [], [], []
    for i in range(n):
        t = .1 + .88 * i / (n - 1)
        q = t * seg
        j = min(seg - 1, int(q))
        o = pts[j] + (pts[j + 1] - pts[j]) * (q - j)
        ax = (pts[j + 1] - pts[j]) / np.linalg.norm(pts[j + 1] - pts[j])
        nz = np.cross(ax, [0, 1, 0])
        l = w * math.sin(math.pi * (t * .82 + .14)) ** .7 * RH.uniform(.9, 1.1)  # noqa: E741
        b = min(.035, L / n * .55)
        for s in (-1, 1):
            d = np.array([0, s, 0]) * .82 + ax * (.55 - .1 * t) - nz * -.0
            d = d / np.linalg.norm(d)
            k = len(V)
            hang = np.array([0, 0, -1.])
            for f, wd in ((0, .6), (.3, 1), (.65, .85), (1, .08)):
                m = o + d * l * f + hang * l * (.12 + .3 * t) * f * f
                V += [tuple(m - ax * b * wd), tuple(m + ax * b * wd)]
            for h in (0, 2, 4):
                F.append((k + h, k + h + 1, k + h + 3, k + h + 2))
                U.append([(0, h / 6), (1, h / 6), (1, (h + 2) / 6), (0, (h + 2) / 6)])
    return V, F, U, geo.sweep([tuple(q) for q in pts], .035 * (L / 4) ** .5, 6, rib, taper=lambda t: 1 - .85 * t)


def palm_crown(h, L, w, droop, count, n, tint, seg=8):
    V, F, U, ribs = [], [], [], []
    for i in range(count):
        a, up = i * 2.39996, .95 - 1.35 * i / count
        v, f, u, rib = frond(L * RH.uniform(.92, 1.06), w, seg, droop, up, n, tint)
        c, s, o = math.cos(a), math.sin(a), len(V)
        V += [(x * c - y * s, x * s + y * c, z + h) for x, y, z in v]
        F += [tuple(k + o for k in q) for q in f]
        U += u
        ribs.append(rib.rot("Z", math.degrees(a)).move(0, 0, h))
    return [mesh(V, F, U, "Blade" + (tint or "#8fb070"), uvraw=True, puff=(0, 0, h - 1.5), fine=True), *ribs]


def big_leaf(L, w, droop, up, tint, seg=12, mat="Blade", split=.0):
    """Banana leaf: a wide blade folded along the midrib, with torn edges."""
    V, F, U, p, e = [], [], [], np.zeros(3), up
    P = [p]
    for _ in range(seg):
        p = p + L / seg * np.array([math.cos(e), 0, math.sin(e)])
        e -= droop / seg
        P.append(p)
    for i, q in enumerate(P):
        t = i / seg
        wd = 0.02 if t < .12 else w * math.sin(math.pi * min(1, (t - .12) / .88 * .93 + .07)) ** .55
        for k in (-1, -.5, 0, .5, 1):
            V.append((q[0], k * wd, q[2] + abs(k) * wd * (.25 - .55 * t) + .02 * math.sin(i * 2.6 + k * 3)))
    for i in range(seg):
        for k in range(4):
            if split and k in (0, 3) and RH.random() < split:
                continue
            a = i * 5 + k
            F.append((a, a + 5, a + 6, a + 1))
            U.append([(k / 4, i / seg), (k / 4, (i + 1) / seg), ((k + 1) / 4, (i + 1) / seg), ((k + 1) / 4, i / seg)])
    return mesh(V, F, U, mat + tint, uvraw=True, fine=True, smooth=80)


def tuft(n, s, tint, h=1.0):
    """Grass as single curved blades."""
    V, F, U = [], [], []
    for _ in range(n):
        a, x, y = RH.uniform(0, 6.28), *RH.normal(0, s * .42, 2)
        c, q, l, w, bend, o = math.cos(a), math.sin(a), s * h * RH.uniform(.55, 1.25), s * .018, RH.uniform(.15, .75), len(V)
        for k in range(4):
            t = k / 3
            r, z = l * bend * t ** 1.8, l * t * (1 - .3 * bend * t)
            for m in (-1, 1):
                V.append((x + c * r - q * w * m * (1.02 - t), y + q * r + c * w * m * (1.02 - t), z))
        for k in range(3):
            F.append((o + 2 * k, o + 2 * k + 1, o + 2 * k + 3, o + 2 * k + 2))
            U.append([(0, k / 3), (1, k / 3), (1, (k + 1) / 3), (0, (k + 1) / 3)])
    return mesh(V, F, U, "Blade" + tint, uvraw=True, puff=(0, 0, -3), fine=True)


def install(ns, on):
    """Swap the building blocks in the namespace of make_world.py."""
    if "_base" not in ns:
        ns["_base"] = {k: ns[k] for k in ("geo", "B", "wall", "slope", "ring", "HD", "cards")}
        ns["cards0"] = ns["cards"]
    b = ns["_base"]
    ns.update(b)
    hk.geo = ak.geo = geo
    if not on:
        return
    ns["HD"] = True
    ns["geo"] = hk.geo = Rich(FINE.get(ns.get("PART"), 2.4))
    ns["B"] = lambda x, y, z, w, d, h, m, bv=0: geo.box(w, d, h, max(bv, min(.02, .22 * min(w, d, h))) if min(w, d, h) > .024 else 0, 2 if bv > .02 else 1, m, base=True).move(x, y, z)
    ns["wall"] = wall(ns)
    ns["slope"] = slope

    def ring(rs, mat, seg=28, jit=0):
        g = geo.lathe(rs, seg if seg <= 8 else seg * 2, mat)
        if seg <= 8 or jit:
            return erode(g, ns.get("FINE", .6), .02 + jit * 1.1, .34 if "Brick" in mat else 0)
        g.smooth = 50
        return g
    ns["ring"] = ring
