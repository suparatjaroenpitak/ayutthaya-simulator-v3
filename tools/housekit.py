"""Building blocks of the fifty houses in houses.py: walls with real windows and doors that open, tiled hips and Thai gables, stilts,
stairs, railings, plants, and a furnisher that puts furniture along the walls and keeps doors, windows and stairs free.
Metres, Z up, front = -Y. An opening is (kind, c, z, w, h): c = distance of its middle from the middle of the wall, to the right as seen
from outside."""
import math
import numpy as np
from mathutils import Matrix, Vector
from im3d import geo
import architecture_kit as ak
import interiors as it

NS = {}                                          # namespace of make_world.py: B, geo, slope ... change with the detail level


class _N:
    def __getattr__(s, k):
        return NS[k]


N = _N()
GROUP = [0]                                      # number of the last door; the leaves of one door share it
ST = dict(t=.14, trim="PaintedWood#6b4226", fr="PaintedWood#6b4226", sh="8a5a34", door=("panel", "7a4a2a"), shut="louver")


def B(x, y, z, w, d, h, m, bv=0):
    return N.B(x, y, z, w, d, h, m, bv)


def flat(g):
    return it.flat(g)


def at(gs, x=0, y=0, z=0, r=0):
    return [g.rot("Z", r).move(x, y, z) for g in flat(gs)]


def nc(gs):
    return [g.nocol() for g in flat(gs)]


# ---------------------------------------------------------------- doors: one leaf each, drawn and moved by the game

class Door(geo.Geo):
    """Leaf of a door. Hinge edge on the origin, leaf along +X. sg = turning direction that leads indoors.
    mode 0 swings, 1 rolls up, 2 folds together sideways, 3 is a window sash that swings, 4 a shutter that folds back against the wall.
    start = 1: open when the game begins (shops, shutters)."""
    def __init__(s, leaf, w, h, color, sg=1, mode=0, group=0, start=0):
        s.leaf, s.w, s.h, s.color, s.sg, s.mode, s.group, s.mat, s.M, s.start = leaf, w, h, color, sg, mode, group, "Door", Matrix(), start

    def xform(s, m):
        s.M = m @ s.M
        return s

    def move(s, x=0, y=0, z=0):
        return s.xform(Matrix.Translation((x, y, z)))

    def rot(s, axis, deg, at=(0, 0, 0)):
        return s.xform(Matrix.Rotation(math.radians(deg), 4, axis))

    def scale(s, *a):
        return s

    def nocol(s):
        return s

    col = property(lambda s: [])

    def bounds(s):
        p = np.array([s.M @ Vector((x, 0, z)) for x in (0, s.w) for z in (0, s.h)])
        return p.min(0), p.max(0)

    def row(s):
        """[leaf, x, y, z, yaw, width, height, direction, mode, door number, r, g, b, open at the start] in the axes of the game."""
        from pack import mean, srgb_lin
        p, f = s.M.translation, s.M.to_3x3() @ Vector((1, 0, 0))
        base = "PaintedMetal" if s.leaf in ("roller", "gate", "iron") else "PaintedWood"
        c = srgb_lin([int(s.color[i:i + 2], 16) for i in (0, 2, 4)]) / mean(base)
        return [s.leaf, round(p.x, 3), round(p.z, 3), round(-p.y, 3), round(math.atan2(f.y, f.x), 3), round(s.w, 3), round(s.h, 3), s.sg, s.mode, s.group, *(round(float(v), 3) for v in c), s.start]


def leaves():
    """The leaves themselves, 1 m wide and 2 m high; the game stretches and paints them."""
    w, m = 1., "PaintedWood!"
    b = lambda x, z, a, h, t=.045, k=m: N.geo.box(a, t, h, 0, 1, k).move(x + a / 2, 0, z + h / 2)  # noqa: E731
    fr = lambda k=m, f=.1, t=.045: [b(0, 0, f, 2, t, k), b(w - f, 0, f, 2, t, k), b(f, 0, w - 2 * f, .16, t, k), b(f, 1.88, w - 2 * f, .12, t, k)]  # noqa: E731
    knob = lambda x=.93: [b(x - .02, .93, .04, .14, .13, "Steel")]  # noqa: E731
    L = {"panel": [*fr(), b(.1, .86, .8, .12), *[b(.095, z, .81, h, .03) for z, h in ((.15, .72), (.97, .92))], *[b(.2, z, .6, h, .05) for z, h in ((.27, .48), (1.09, .68))], *knob()],
         "plank": [*[b(.004 + i * .1666, 0, .158, 2, .035) for i in range(6)], *[b(.03, z, .94, .12, .075) for z in (.25, 1.6)], *knob()],
         "louver": [*fr(), b(.1, .9, .8, .1), *[b(.1, .2 + .075 * i, .8, .05, .02) for i in range(9)], *[b(.1, 1.04 + .075 * i, .8, .05, .02) for i in range(11)], *knob()],
         "glass": [*fr(f=.07), b(.07, .16, .86, 1.72, .012, "Glass#cfe6ea"), *knob()],
         "grid": [*fr(f=.09), b(.09, .7, .82, .08), b(.1, .16, .8, .54, .03), b(.47, .78, .05, 1.1), *[b(.1, z, .8, .045) for z in (1.12, 1.5)], b(.09, .78, .82, 1.1, .01, "Glass#cfe6ea"), *knob()],
         "bamboo": [b(0, 0, .06, 2, .05), b(.94, 0, .06, 2, .05), *[b(.06, z, .88, .05, .05) for z in (0, .97, 1.95)], b(.05, .05, .9, 1.9, .015, "Straw#c9ad74")],
         "iron": [*[b(x, 0, .04, 2, .035, "PaintedMetal!") for x in (0, .96)], *[b(.04, z, .92, .04, .03, "PaintedMetal!") for z in (0, .95, 1.96)], *[b(.12 + .11 * i, .04, .018, 1.92, .018, "PaintedMetal!") for i in range(8)], b(.86, .9, .1, .18, .07, "PaintedMetal!")],
         "gate": [*[b(.0 + .095 * i, 0, .022, 2, .03, "PaintedMetal!") for i in range(11)], *[N.geo.sweep([(.01 + .19 * i, 0, z), (.19 * i + (.18 if i < 5 else .1), 0, z + .3)], .009, 4, "PaintedMetal!") for i in range(6) for z in (.25, 1.0, 1.6)],
                  *[N.geo.sweep([(.01 + .19 * i, 0, z + .3), (.19 * i + (.18 if i < 5 else .1), 0, z)], .009, 4, "PaintedMetal!") for i in range(6) for z in (.25, 1.0, 1.6)]],
         "slat": [b(0, 0, .05, 2), b(.95, 0, .05, 2), *[b(.05, z, .9, .05) for z in (0, .97, 1.95)], *[b(.06 + .098 * i, .04, .075, 1.92, .03) for i in range(9)]],
         "fold": [*[g for i in range(2) for g in (b(.5 * i + .004, 0, .492, 2, .03), b(.5 * i + .07, .15, .36, .75, .045), b(.5 * i + .07, 1.05, .36, .8, .045))], *knob(.97)],
         "sash": [*fr(f=.06, t=.04), N.fit_uv(b(.05, .1, .9, 1.8, .014, "Window*")), b(.06, 1.2, .88, .05, .03), b(.9, .9, .035, .16, .07, "Steel")],
         "roller": [b(0, .1 * i, 1, .094, .022 + .012 * (i % 2), "PaintedMetal!") for i in range(20)]}
    return {k: nc(v) for k, v in L.items()}


def door(c, z, w, h, t, leaf, color, n=0):
    """The leaves of one door in a wall whose inside is +Y. n = 0: as many as its width asks for."""
    GROUP[0] += 1
    y = t / 2 - .04
    if leaf == "roller":
        return [Door(leaf, w, h, color, 1, 1, GROUP[0]).move(c - w / 2, .02, z)]
    if leaf in ("gate", "fold") or w > 2.3:
        return [Door(leaf, w / 2, h, color, 1, 2, GROUP[0]).move(c - w / 2, 0, z), Door(leaf, w / 2, h, color, 1, 2, GROUP[0]).rot("Z", 180).move(c + w / 2, 0, z)]
    if (n or (2 if w > 1.25 else 1)) == 1:
        return [Door(leaf, w - .1, h - .05, color, 1, 0, GROUP[0]).move(c - w / 2 + .05, y, z)]
    return [Door(leaf, w / 2 - .055, h - .05, color, 1, 0, GROUP[0]).move(c - w / 2 + .05, y, z), Door(leaf, w / 2 - .055, h - .05, color, -1, 0, GROUP[0]).rot("Z", 180).move(c + w / 2 - .05, y, z)]


def leaf(kind, c, z, w, h, t, color, n):
    """Doors of the older buildings, see interiors.opening."""
    GROUP[0] += 1
    if kind == "roller":
        return [Door(kind, w, h - .02, color, 1, 1, GROUP[0], 1).move(c - w / 2, .04, z)]
    lw = (w - .16) / n
    return [Door(kind, lw, h - .06, color, 1, 0, GROUP[0]).move(c - w / 2 + .08, t / 2, z)] + ([Door(kind, lw, h - .06, color, -1, 0, GROUP[0]).rot("Z", 180).move(c + w / 2 - .08, t / 2, z)] if n > 1 else [])


def sash(c, z, w, h, t, color):
    """Glass window that opens outwards: one or two sashes in a wall whose inside is +Y."""
    GROUP[0] += 1
    y = -t / 2 + .03
    if w < .8:
        return [Door("sash", w - .06, h - .06, color, -1, 3, GROUP[0]).move(c - w / 2 + .03, y, z + .03)]
    return [Door("sash", w / 2 - .035, h - .06, color, -1, 3, GROUP[0]).move(c - w / 2 + .03, y, z + .03), Door("sash", w / 2 - .035, h - .06, color, 1, 3, GROUP[0]).rot("Z", 180).move(c + w / 2 - .03, y, z + .03)]


def shutters(c, z, w, h, t, color, kind):
    """Two shutters, folded back when the game begins."""
    GROUP[0] += 1
    k, y = {"planks": "plank"}.get(kind, kind), -t / 2 - .06
    return [Door(k, w / 2 - .01, h, color, -1, 4, GROUP[0], 1).move(c - w / 2, y, z + .02), Door(k, w / 2 - .01, h, color, 1, 4, GROUP[0], 1).rot("Z", 180).move(c + w / 2, y, z + .02)]


# ---------------------------------------------------------------- walls

def shutter(w, h, color, kind="louver"):
    """Window shutter, hinge at x = 0, lying in the XZ plane."""
    m = f"PaintedWood#{color}"
    if N.HD and kind == "louver":
        return nc([g for g in ak.shutter_leaf(w, h, .035, m, "Steel", max(6, int(h / .1)), 1) if g.mat != "Steel"])
    f = .055
    o = [N.geo.box(w, .035, h, 0, 1, m).move(w / 2, 0, h / 2)]
    if kind == "louver":
        o += [N.geo.box(w - 2 * f, .05, h / 2 - 1.5 * f, 0, 1, f"Shutter#{color}").move(w / 2, 0, h / 2 + s * (h / 4 - f * .1)) for s in (-1, 1)]
    elif kind == "panel":
        o += [N.geo.box(w - .13, .05, h / 2 - .1, 0, 1, m).move(w / 2, 0, h / 2 + s * h / 4) for s in (-1, 1)]
    else:
        o += [N.geo.box(w, .055, .06, 0, 1, m).move(w / 2, 0, z) for z in (h * .2, h * .8)]
    return nc(o)


def spandrel(c, z, w, h, t, mat, rise=None, n=8):
    """Turns the top of a square opening into an arch."""
    r = rise or w / 2
    o = []
    for s in (-1, 1):
        p = [(c + s * w / 2, z + h + .001), (c, z + h + .001)] + [(c + s * w / 2 * math.sin(a), z + h - r * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, n + 1)]
        o.append(N.geo.prism(p, t, 0, 1, mat).nocol())
    return o


def wall(L, H, t, ops, mat, S):
    """Wall along X from 0, outside -Y."""
    q = [(k, L / 2 + c, z, w, h, *e) for k, c, z, w, h, *e in ops]
    out = [N.geo.panel(L, H, t, [(c - w / 2, z, w, h) for k, c, z, w, h, *e in q], 0, 1, mat)]
    out[0].far = "box"
    y, tr = -t / 2, S["trim"]
    if N.HD and mat.startswith("PaintedWood") and not S.get("plain"):              # boards: lapped, or upright planks
        cuts = sorted({0, L, *[v for o in q for v in (o[1] - o[3] / 2, o[1] + o[3] / 2)]})
        for a, b in zip(cuts, cuts[1:]):
            op = [o for o in q if o[1] - o[3] / 2 < (a + b) / 2 < o[1] + o[3] / 2]
            if b - a < .08:
                continue
            free, z0 = [], 0
            for o in sorted(op, key=lambda o: o[2]):
                free, z0 = free + [(z0, o[2])], o[2] + o[4]
            for lo, hi in free + [(z0, H)]:
                if hi - lo < .15:
                    continue
                if S.get("planks"):
                    k = max(1, round((b - a) / .2))
                    out += [N.geo.box((b - a) / k - .012, .02, hi - lo, 0, 1, mat).move(a + (b - a) * (i + .5) / k, y - .008, (lo + hi) / 2).nocol() for i in range(k)]
                else:
                    k = max(1, round((hi - lo) / .2))
                    out += [geo.prism([(0, 0), (.026, 0), (.008, (hi - lo) / k), (0, (hi - lo) / k)], b - a, .002, 1, mat).rot("Z", -90).move((a + b) / 2, y, lo + (hi - lo) * i / k).nocol() for i in range(k)]
    elif S.get("ribs"):                                                           # Thai panelled wall: posts and rails
        k = max(2, round(L / 1.1))
        for i in range(k + 1):
            x = L * i / k
            if not any(abs(x - o[1]) < o[3] / 2 + .05 for o in q):
                out.append(B(x, y - .02, 0, .08, .05, H, tr).nocol())
    if S.get("ribs"):
        out += nc([B(L / 2, y - .02, H - .1, L, .06, .1, tr), *[B((a + b) / 2, y - .02, 0, b - a, .06, .1, tr) for a, b in gaps(L, [o for o in q if o[2] < .1])]])
    for k, c, z, w, h, *e in q:
        e = e[0] if e else {}
        fr, sh = e.get("fr", S["fr"]), e.get("sh", S["sh"])
        if k == "d":
            leaf, col = e.get("door", S["door"])
            g = B(c, .02, z, w - .04, .05, h - .03, "PaintedWood#" + col if leaf not in ("glass",) else "Window*")
            g.ghost, g.far = True, "pane"
            out += [g, *door(c, z, w, h, t, leaf, col, e.get("n", 0))]
            if leaf == "roller":
                out += nc([N.geo.cylinder(.13, w, 12, 0, 1, f"PaintedMetal#{col}").rot("Y", 90).move(c - w / 2, .16, z + h - .1)])
            elif w < 2.3:
                out += nc([B(c + s * (w / 2 - .02), 0, z, .08, t + .06, h, fr) for s in (-1, 1)] + [B(c, 0, z + h - .06, w, t + .06, .09, fr)])
        elif k in "wj":                                                            # glass, or fixed louvres
            g = N.fit_uv(B(c, .02, z, w, .03, h, "Window*")) if k == "w" else B(c, 0, z, w, .05, h, f"Shutter#{sh}")
            g.far = "pane"
            if k == "w" and z < 1.4 and w <= 3.2 and not e.get("fix"):
                g.ghost = g.win = True
                out += [g, *sash(c, z, w, h, t, fr.split("#")[1][:6] if "#" in fr else "6b6f73")]
            elif k == "j" and z < 1.4 and w <= 2.4 and not e.get("fix"):                  # louvred shutters, shut when the game begins
                g.ghost = g.win = True
                GROUP[0] += 1
                out += [g, Door("louver", w / 2 - .006, h, sh, -1, 3, GROUP[0]).move(c - w / 2, -t / 2 + .03, z), Door("louver", w / 2 - .006, h, sh, 1, 3, GROUP[0]).rot("Z", 180).move(c + w / 2, -t / 2 + .03, z)]
            else:
                n, m = e.get("n", max(1, round(w / .65))), e.get("m", 2 if h > .9 else 1)
                out += [g] + nc([B(c - w / 2 + w * i / n, -.01, z, .055, .08, h, fr) for i in range(n + 1)] + [B(c, -.01, z + h * i / m - (.05 if i == m else 0), w, .08, .05, fr) for i in range(m + 1)])
        elif k in "ua":                                                            # open window with shutters: two that swing, or one propped up
            g = B(c, .02, z, w, .04, h, "PaintedWood#1d1713")
            g.ghost, g.win, g.far = True, True, "pane"
            out += [g] + nc([B(c + s * w / 2, -.01, z, .07, t + .05, h, fr) for s in (-1, 1)] + [B(c, -.01, z + h - .03, w + .1, t + .05, .07, fr)])
            if k == "u":
                out += shutters(c, z, w, h, t, sh, e.get("shut", S["shut"]))
                n = e.get("open", (22, 14))
                for s in (-1, 1):
                    for g in shutter(w / 2 - .01, h, sh, e.get("shut", S["shut"])):
                        out.append((g if s > 0 else g.rot("Z", 180, (0, 0, 0))).rot("Z", -n[s > 0] * s).move(c + s * (w / 2 + .03), y - .05, z + .02))
                        out[-1].ghost = out[-1].win = True
            else:
                out += [g.rot("X", -e.get("lift", 48)).move(c - w / 2, y - .03, z + h) for g in [g.move(0, 0, -h) for g in shutter(w, h, sh, e.get("shut", S["shut"]))]]
                out += nc([N.geo.sweep([(c + s * w * .4, y, z + .08), (c + s * w * .4, y - h * .66, z + h * .42)], .014, 5, fr) for s in (-1, 1)])
        elif k == "k":                                                             # screen of pierced blocks
            out += screen(c, z, w, h, t, e.get("mat", mat), e.get("cell", .3), e.get("hole"))
        elif k == "A":
            out += spandrel(c, z, w, h, t, mat, e.get("rise"))
        if k in "wuaj" and not e.get("bare"):
            out += nc([B(c, y - .05, z - .08, w + .18, .16, .08, tr), B(c, y - .02, z + h, w + .18, .07, .09, tr)])
            if e.get("vent"):                                                      # fretwork above the window
                out += nc([B(c, y - .005, z + h + .12, w, .03, .24, f"Shutter#{sh}")])
        if e.get("frame"):
            out += nc([B(c + s * (w / 2 + .06), y - .02, z, .12, .07, h, tr) for s in (-1, 1)] + [B(c, y - .02, z + h, w + .24, .07, .13, tr)])
    return out


def gaps(L, q):
    a, out = 0, []
    for o in sorted(q, key=lambda o: o[1]):
        out.append((a, o[1] - o[3] / 2))
        a = o[1] + o[3] / 2
    return [(u, v) for u, v in out + [(a, L)] if v - u > .05]


def screen(c, z, w, h, t, mat, s=.3, hole=None):
    """Blocks laid with gaps; hole = radius of a round opening in the middle."""
    nx, nz, o = max(2, round(w / s)), max(2, round(h / s)), []
    a, b, k = w / nx, h / nz, .22 if not hole else .26
    keep = lambda x, y: not hole or math.hypot(x - c, y - z - h / 2) > hole + .02  # noqa: E731
    for i in range(nx + 1):
        for j in range(nz):
            if keep(c - w / 2 + a * i, z + b * (j + .5)):
                o.append(B(c - w / 2 + a * i, 0, z + b * j, a * k, t * .8, b, mat))
    for j in range(nz + 1):
        for i in range(nx):
            if keep(c - w / 2 + a * (i + .5), z + b * j):
                o.append(B(c - w / 2 + a * (i + .5), 0, z + b * j - b * k / 2, a, t * .8, b * k, mat))
    if hole:
        o.append(N.geo.sweep([(c + hole * math.cos(q), 0, z + h / 2 + hole * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 25)], .07, 5, mat))
    o = nc(o)
    if not hole:
        o[0].col = [geo.corners((c - w / 2, -t / 2, z), (c + w / 2, t / 2, z + h))]
    return o


# ---------------------------------------------------------------- one storey with its rooms

def block(x, y, w, d, h, z, mat, S=None, f=(), b=(), l=(), r=(), rooms=None, floor="Wood", hole=(), busy=(), ceil="PaintedWood#d9c7a4", turn=0, seed=0, walls="fblr"):  # noqa: E741
    """Four walls round (x, y), floor on z, ceiling. rooms = [(share of the width, theme)], from left to right.
    hole: stair wells in the ceiling; busy: rectangles (x0, x1, y0, y1) without furniture, in the frame of the block."""
    S, n0, n1 = {**ST, **(S or {})}, len(it.ROOMS), len(it.KEEP)
    t, X, Y, o = S["t"], w / 2, d / 2, []
    ops = {"f": f, "b": b, "l": l, "r": r}
    m = {k: S.get("mats", {}).get(k, mat) for k in "fblr"}
    for k, L, px, py, a in (("f", w, -X, -Y + t / 2, 0), ("b", w, X, Y - t / 2, 180), ("r", d - 2 * t, X - t / 2, -Y + t, 90), ("l", d - 2 * t, -X + t / 2, Y - t, -90)):
        if k in walls:
            o += at(wall(L, h, t, ops[k], m[k], S), px, py, z, a)
    if floor:
        o.append(B(0, 0, z - .12, w - .02, d - .02, .12, floor))
    if ceil:
        o += it.slab(-X + .02, X - .02, -Y + .02, Y - .02, z + h - .04, .04, ceil, hole)
        for g in o[-1:]:
            g.nocol()
    # where nothing may stand: behind doors, and nothing tall before windows
    free, low = [*busy], []
    for k in "fblr":
        for q in ops[k]:
            c, zz, ww = q[1], q[2], q[3]
            a = {"f": (c, -Y, 0, 1), "b": (-c, Y, 0, -1), "r": (X, c, -1, 0), "l": (-X, -c, 1, 0)}[k]
            u, v, dep = ww / 2 + .12, .0, 1.15 if q[0] in "doA" else .75
            r_ = (a[0] - u, a[0] + u, min(a[1], a[1] + a[3] * dep), max(a[1], a[1] + a[3] * dep)) if k in "fb" else (min(a[0], a[0] + a[2] * dep), max(a[0], a[0] + a[2] * dep), a[1] - u, a[1] + u)
            (free if q[0] in "doA" and zz < .3 else low).append(r_)
    rooms = rooms or [(1, "home")]
    tot, a = sum(q[0] for q in rooms), -X + t
    for i, (share, th, *e) in enumerate(rooms):
        b_ = a + (w - 2 * t) * share / tot
        if i < len(rooms) - 1:
            dy = e[0] if e else -Y + t + .5                         # doorway in the partition, near the front
            o += it.part(b_, -Y + t, d - 2 * t, h - .05, [(dy + Y - t, 1.05)], S.get("inner", "PaintedWood#c9a877" if mat.startswith(("PaintedWood", "Straw", "Bark")) else "Plaster#e9e2d2"), 90, z, frame=S["fr"])
            free.append((b_ - 1.0, b_ + 1.0, dy - .1, dy + 1.15))
        q = (a + (.05 if i else 0), b_ - .05 if i < len(rooms) - 1 else b_, -Y + t, Y - t)
        o += furnish(th, q, z, h, free, low, seed + i * 7 + int(w * 10))
        a = b_
    return shift(o, x, y, turn, n0, n1)


def shift(o, x, y, turn, n0, n1):
    """Move parts together with the room points and free places that were noted since n0, n1."""
    if not (turn or x or y):
        return o
    a = math.radians(turn)
    for L, n in ((it.ROOMS, n0), (it.KEEP, n1)):
        L[n:] = [(x + p[0] * math.cos(a) - p[1] * math.sin(a), y + p[0] * math.sin(a) + p[1] * math.cos(a), *p[2:]) for p in L[n:]]
    return at(o, x, y, 0, turn)


def begin():
    GROUP[0] = 0


def furnish(th, R, z, h, free, low, seed):
    """Furniture along the walls of the room R = (x0, x1, y0, y1): the big pieces of its use, as many as fit."""
    rng = np.random.default_rng(seed + 11)
    x0, x1, y0, y1 = R
    c = ("4f7fb0", "b0624f", "6a8f5a", "8a6aa0", "c98a3a")[seed % 5]
    I = {"home": [(it.sofa(1.7, c), 1.7, .85, 0), (it.tv(1.1), 1.1, .42, 0), (it.kitchen(1.6), 1.6, .62, 0), (it.table(1.1, .7), 1.1, .7, 0), (it.fridge(), .7, .72, 1), (it.wardrobe(1.1, 1.7), 1.1, .58, 1)],
         "live": [(it.sofa(1.8, c), 1.8, .85, 0), (it.tv(1.3), 1.3, .42, 0), (it.table(1.2, .7), 1.2, .7, 0), (it.books(1.1), 1.1, .34, 1), (it.sofa(1.2, c), 1.2, .85, 0)],
         "kitchen": [(it.kitchen(1.8), 1.8, .62, 0), (it.fridge(), .7, .72, 1), (it.table(1.2, .75), 1.2, .75, 0), (it.wardrobe(1.0, 1.8), 1., .58, 1)],
         "bed": [(it.bed(1.4, c), 1.45, 2.06, 0), (it.wardrobe(1.1), 1.1, .58, 1), (it.desk(1.1), 1.1, .64, 0)],
         "thai": [(it.wardrobe(1.3, 1.2), 1.3, .58, 0), (it.bed(1.2, c, True), 1.25, 2.06, 1), (it.table(.9, .6, .4), .9, .6, 0), (it.jar(.6), .5, .5, 0), (it.wardrobe(1.0), 1., .58, 1)],
         "hut": [(it.bed(1.1, c), 1.15, 2.06, 0), (it.table(.8, .5, .4), .8, .5, 0), (it.jar(.5), .45, .45, 0)],
         "barn": [(it.sacks(2, 2, 3), 1.7, 1.2, 1), (it.sacks(3, 1, 4), 2.5, .62, 1), (it.shelf(1.6, 1.6, 2, .5, 3, "Wood"), 1.6, .52, 1), (it.sacks(2, 1, 2), 1.7, .62, 0)],
         "goods": [(it.shelf(1.8, 1.8, seed % 8), 1.8, .4, 1), (it.counter(1.5), 1.6, .65, 0), (it.shelf(1.6, 1.8, 3), 1.6, .4, 1), (it.glasscase(1.3, 1), 1.3, .52, 0), (it.fridge(.8, True), .8, .75, 1)],
         "food": [(it.kitchen(1.7), 1.7, .62, 0), (it.table(.9, .75, .74), .9, .75, 0), (it.fridge(.8, True), .8, .75, 1), (it.table(.9, .75, .74), .9, .75, 0)],
         "terrace": [], "none": []}[th]
    taken, out = [], []
    hit = lambda a, b, e=0.: a[0] < b[1] + e and a[1] > b[0] - e and a[2] < b[3] + e and a[3] > b[2] - e  # noqa: E731
    area = (x1 - x0) * (y1 - y0)
    for gs, w, d, tall in I:
        if sum((q[1] - q[0]) * (q[3] - q[2]) for q in taken) + w * d > .42 * area:
            continue
        best = None
        for r in rng.permutation((0, 90, 180, -90)):
            a, b = (w, d) if r in (0, 180) else (d, w)
            lo, hi = (x0 + a / 2 + .03, x1 - a / 2 - .03) if r in (0, 180) else (y0 + b / 2 + .03, y1 - b / 2 - .03)
            if hi < lo:
                continue
            for u in (lo, hi, *np.arange(lo, hi, .3)):
                cx, cy = (u, y1 - b / 2 - .03 if r == 0 else y0 + b / 2 + .03) if r in (0, 180) else (x0 + a / 2 + .03 if r == 90 else x1 - a / 2 - .03, u)
                q = (cx - a / 2, cx + a / 2, cy - b / 2, cy + b / 2)
                if q[0] < x0 or q[1] > x1 or q[2] < y0 or q[3] > y1 or any(hit(q, v) for v in free) or any(hit(q, v) for v in taken) or (tall and any(hit(q, v) for v in low)):
                    continue
                m = (x1 - x0 - a) if r in (90, -90) else (y1 - y0 - b)              # a way must stay past it
                if m < .85:
                    continue
                if any(((r in (90, -90) and min(q[3], v[3]) > max(q[2], v[2]) - .1 and 0 < max(q[0], v[0]) - min(q[1], v[1]) < .8) or (r in (0, 180) and min(q[1], v[1]) > max(q[0], v[0]) - .1 and 0 < max(q[2], v[2]) - min(q[3], v[3]) < .8)) for v in taken):
                    continue
                best = cx, cy, r, q
                break
            if best:
                break
        if best:
            taken.append(best[3])
            out += it.put(gs, best[0], best[1], z, best[2])
    # rug or mat in the middle, lamp, and the point where the room is freest
    P, m = None, -1
    for u in np.arange(x0 + .45, x1 - .4, .15):
        for v in np.arange(y0 + .45, y1 - .4, .15):
            k = min([u - x0, x1 - u, v - y0, y1 - v] + [max(q[0] - u, u - q[1], q[2] - v, v - q[3]) for q in taken] + [max(q[0] - u, u - q[1], q[2] - v, v - q[3]) + 1.2 for q in free])
            if k > m:
                m, P = k, (u, v)
    if P is None:
        P = ((x0 + x1) / 2, (y0 + y1) / 2)
    if m > .7 and th not in ("barn", "terrace", "none", "goods", "food"):
        out += it.put(it.rug(min(2.2, 1.8 * m), min(1.8, 1.5 * m), c), P[0], P[1], z)
    if th not in ("terrace", "none"):
        out += it.put(it.lamp(h - .04, .8), P[0], P[1], z)
    it.room(P[0], P[1], z, {"live": "home"}.get(th, th if th != "none" else "terrace"))
    return out


def two(x, y, w, d, h, z, mat, S=(None, None), g=None, u=None, rooms=(None, None), floor=("Concrete", "Wood"), turn=0, seed=0, sx=None, part=True):
    """Two storeys with a stair along the back wall. g, u = openings {f, b, l, r} of the ground and upper floor. -> parts, level of the upper floor"""
    t, n0, n1 = {**ST, **(S[0] or {})}["t"], len(it.ROOMS), len(it.KEEP)
    X, Y, rise = w / 2, d / 2, h[0] + .15
    x0 = X - t - .75 if sx is None else sx
    up = it.Flight(x0, Y - t - .02, rise, 90, wall=1, t=.15, w=1.0)
    run, hl = up.run, up.hole
    o = block(0, 0, w, d, h[0], z, mat[0], S[0], **(g or {}), rooms=rooms[0], floor=floor[0], hole=[hl], ceil=None, busy=[(x0 - run - .1, x0 + 1.0, Y - t - 1.15, Y)], seed=seed)
    z2 = z + rise
    o += it.slab(-X + .01, X - .01, -Y + .01, Y - .01, z + h[0], .15, floor[1], [hl])
    o += up.steps(z) + up.guard(z2)
    o += block(0, 0, w, d, h[1], z2, mat[1], S[1], **(u or {}), rooms=rooms[1], floor=None, busy=[(hl[0] - 1.0, hl[1] + .05, hl[2] - .1, Y), (hl[0] - 1.0, hl[0] + .15, hl[2] - 1.4, hl[2])], seed=seed + 3)
    return shift(o, x, y, turn, n0, n1), z2


# ---------------------------------------------------------------- roofs

def plane(a, b, c, d, mat, t=.1):
    """Roof surface with the eaves a-b (left to right from outside) and the upper edge d-c."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    g = geo.sheet(lambda u, v: tuple((a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v), 4 if N.HD else 1, 4 if N.HD else 1, t, mat).nocol()
    eu = (b - a) / np.linalg.norm(b - a)
    n = np.cross(eu, (c + d) / 2 - a)
    ev = np.cross(n / np.linalg.norm(n), eu)
    lay = g.bm.loops.layers.uv[geo.UV]
    for f in g.bm.faces:
        for lp in f.loops:
            p = np.array(lp.vert.co) - a
            lp[lay].uv = (p @ eu, p @ ev)
    return g


def cap(pts, mat, r=.09):
    return N.geo.sweep(pts, r, 6, mat).nocol()


def hip(w, d, rise, z, mat, over=.7, ridge=None, x=0, y=0, turn=0, eave="PaintedWood#5a3a26"):
    """Hipped roof on walls w x d with the plate at z."""
    if d > w + .01:
        return at(hip(d, w, rise, z, mat, over, ridge, eave=eave), x, y, 0, turn + 90)
    X, Y, zz = w / 2 + over, d / 2 + over, z - rise * over / (d / 2)
    k, top = max(.05, X - Y), z + rise
    p = [(-X, -Y, zz), (X, -Y, zz), (X, Y, zz), (-X, Y, zz)]
    A, C = (-k, 0, top), (k, 0, top)
    m = ridge or mat
    o = [plane(p[0], p[1], C, A, mat), plane(p[2], p[3], A, C, mat), plane(p[1], p[2], C, C, mat), plane(p[3], p[0], A, A, mat)]
    o += [cap([p[0], A], m), cap([p[3], A], m), cap([p[1], C], m), cap([p[2], C], m), cap([A, C], m, .11)]
    o += nc([B(0, s * Y, zz - .16, 2 * X, .04, .18, eave) for s in (-1, 1)] + [B(s * X, 0, zz - .16, .04, 2 * Y, .18, eave) for s in (-1, 1)])
    return at(o, x, y, 0, turn)


def skirt(w, d, out, drop, z, mat, inset=.1, x=0, y=0, sides="fblr"):
    """Lean-to roof all round a wall w x d, top edge at z."""
    a, b, c, e = w / 2 - inset, d / 2 - inset, w / 2 + out, d / 2 + out
    P = {"f": ((-c, -e), (c, -e), (a, -b), (-a, -b)), "b": ((c, e), (-c, e), (-a, b), (a, b)), "r": ((c, -e), (c, e), (a, b), (a, -b)), "l": ((-c, e), (-c, -e), (-a, -b), (-a, b))}
    o = [plane(*[(*q, z - (drop if i < 2 else 0)) for i, q in enumerate(P[k])], mat, .08) for k in sides]
    if len(sides) == 4:
        o += [cap([(i * a, j * b, z), (i * c, j * e, z - drop)], mat, .06) for i in (-1, 1) for j in (-1, 1)]
    return at(o, x, y)


def gable(L, W, rise, z, mat, over=.7, x=0, y=0, turn=0, wall_mat=None, ends=None, sag=0, ridge=None, trim=None, vent=None, t=None):
    """Ridge along X over walls L x W with the plate at z; over = eaves, ends = overhang at the gables."""
    ends = over if ends is None else ends
    run = W / 2 + over
    R = rise * run / (W / 2)
    top = z + rise + .06
    LL = L + 2 * ends
    s = {} if t is None else {"t": t}
    o = [N.slope(LL, run, R, mat, sag, **s).move(0, 0, top), N.slope(LL, run, R, mat, sag, **s).rot("Z", 180).move(0, 0, top), B(0, 0, top - .04, LL + .06, .24, .14, ridge or mat).nocol()]
    for s in (-1, 1):
        if wall_mat:
            k = sag * .5
            o.append(N.geo.prism([(-W / 2, 0), (W / 2, 0), (W / 4, rise / 2 - k), (0, rise - .04), (-W / 4, rise / 2 - k)], .1, 0, 1, wall_mat).rot("Z", 90).move(s * (L / 2 - .06), 0, z).nocol())
        if vent:
            o += nc([B(s * (L / 2 + .0), 0, z + rise * .28, .06, W * .26, rise * .3, f"Shutter#{vent}")])
        if trim:
            q = trim
            for e in (-1, 1):
                a, b = (s * LL / 2, 0, top + .03), (s * LL / 2, e * run, top + .03 - R)
                o.append(geo.prism([(0, 0), (e * run, -R), (e * run, -R - .2), (0, -.2)], .05, 0, 1, q).rot("Z", 90).move(a[0], 0, a[2]).nocol())
                del b
    return at(o, x, y, 0, turn)


def thai(L, W, z, mat, rise=None, x=0, y=0, turn=0, wall_mat="PaintedWood#7a3a2a", trim="PaintedWood#5a2616", out=.95, carve=False, fin="both"):
    """Steep Thai roof with concave slopes, bargeboards that end in hooks, finials, and a lower roof all round. Ridge along X."""
    rise = rise or W * .64
    ov, run = .28, W / 2 + .28
    R = rise * run / (W / 2)
    top, LL, sag = z + rise + .3, L + .7, .2 * W / 4
    o = [N.slope(LL, run, R, mat, sag, .1).move(0, 0, top), N.slope(LL, run, R, mat, sag, .1).rot("Z", 180).move(0, 0, top), B(0, 0, top - .05, LL, .2, .13, trim).nocol()]
    o += skirt(L, W, out, out * .52, z + .42, mat)
    for s in (-1, 1):
        if fin != "both" and s != fin:
            continue
        o.append(N.geo.prism([(-W / 2, 0), (W / 2, 0), (W / 4 - sag * .5, rise / 2 - sag * .4), (0, rise - .05), (-W / 4 + sag * .5, rise / 2 - sag * .4)], .08, 0, 1, wall_mat).rot("Z", 90).move(s * (L / 2 - .02), 0, z + .3).nocol())
        n = max(3, int(W / .8))
        o += nc([B(s * (L / 2 + .03), W * (i / n - .5) * .82, z + .4, .04, .05, max(.05, rise * (1 - abs(i / n - .5) * 1.75) - .55), trim) for i in range(1, n)] + [B(s * (L / 2 + .03), 0, z + .34 + rise * q, .05, W * (1 - q) * .8, .06, trim) for q in (.1, .42)])
        if carve:
            o += nc([N.geo.sweep([(s * (L / 2 + .06), q * W * .13 + r * math.cos(a), z + .55 + rise * .22 + abs(q) * -.1 + r * math.sin(a)) for a in np.linspace(0, 6.28, 9)], .018, 4, "PaintedWood#a5603a") for q in (-1.4, -.5, .5, 1.4) for r in (W * .045, W * .075)])
        o += [g.rot("Z", 90).move(s * LL / 2, 0, top + .06) for g in N.ak.bargeboard(run + .05, R, trim, .24, .07, .75)]
        o += [g.rot("Z", 90 * s).move(s * LL / 2, 0, top - .05) for g in N.ak.finial(.8, trim)]
    return at(o, x, y, 0, turn)


def thatch(L, W, rise, z, over=.6, x=0, y=0, turn=0, wall_mat="Straw#a88c5c", mat="Straw#9a7a48"):
    o = gable(L, W, rise, z, mat, over, wall_mat=wall_mat, ridge="Straw#7d6238", t=.2, sag=.08)
    run, R = W / 2 + over, rise * (W / 2 + over) / (W / 2)
    rng = np.random.default_rng(5)
    V, F, U = [], [], []
    for s in (-1, 1):                                              # loose straw along the eaves
        for px in np.linspace(-L / 2 - over, L / 2 + over, int((L + 2 * over) / (.05 if N.HD else .16))):
            k, w = len(V), .04 if N.HD else .11
            V += [(px - w, s * (run - .05), z + rise - R + .06), (px + w, s * (run - .05), z + rise - R + .06), (px + rng.normal(0, .04), s * (run + .05), z + rise - R - rng.uniform(.1, .34))]
            F.append((k, k + 1, k + 2))
            U.append(((0, 0), (.1, 0), (.05, .3)))
    import ultra
    o.append(ultra.mesh(V, F, U, mat, fine=True))
    o += nc([N.geo.sweep([(px, -.35, z + rise - .12), (px + .06, .02, z + rise + .3), (px, .35, z + rise - .12)], .022, 5, "PaintedWood#b08d52") for px in np.arange(-L / 2, L / 2 + .1, 1.1)])
    return at(o, x, y, 0, turn)


# ---------------------------------------------------------------- posts, decks, stairs, railings

def posts(xs, ys, h, mat="PaintedWood#6b4a32", w=.18, foot="Concrete#b9b2a4", z=0, top=.06):
    """Posts under a floor at h; they end inside the floor (top), never level with it."""
    o = [B(x, y, z, w, w, h - top, mat) for x in xs for y in ys]
    return o + ([B(x, y, z, w + .14, w + .14, .34, foot) for x in xs for y in ys] if foot else [])


def span(a, b, step):
    return np.linspace(a, b, max(2, round(abs(b - a) / step) + 1))


def deck(x0, x1, y0, y1, z, mat="PaintedWood#8a6a4c", t=.12, beam=True):
    o = [B((x0 + x1) / 2, (y0 + y1) / 2, z - t, x1 - x0, y1 - y0, t, mat)]
    if N.HD:                                                       # single planks
        n = max(2, int((x1 - x0) / .19))
        o += nc([B(x0 + (x1 - x0) * (i + .5) / n, (y0 + y1) / 2, z - .005, (x1 - x0) / n - .012, y1 - y0 + .03, .018, mat) for i in range(n)])
    if beam:
        o += nc([B((x0 + x1) / 2, y, z - t - .13, x1 - x0, .1, .14, mat) for y in (y0 + .08, y1 - .08)])
    return o


def rail(x0, y0, x1, y1, z, style="bal", mat="PaintedWood#7a5236", h=.85, ends=True):
    L, r = math.hypot(x1 - x0, y1 - y0), math.degrees(math.atan2(y1 - y0, x1 - x0))
    if L < .15:
        return []
    o = []
    if style == "glass":
        o = [B(L / 2, 0, .06, L - .06, .02, h - .1, "Glass#cfe6ea"), B(L / 2, 0, h - .04, L, .05, .04, "Steel"), *[B(x, 0, 0, .04, .04, h, "Steel") for x in span(.02, L - .02, 1.3)]]
    elif style == "stone":
        o = [B(L / 2, 0, 0, L, .2, .1, mat), B(L / 2, 0, h - .1, L, .24, .1, mat), *[B(x, 0, 0, .24, .26, h + .06, mat) for x in span(.12, L - .12, 2.4)]]
        o += [N.geo.lathe([(.05, .1), (.085, .24), (.04, h * .55), (.06, h - .1)], 6, mat, False).move(x, 0, 0) for x in span(.35, L - .35, .24)]
    elif style == "iron":
        o = [B(L / 2, 0, h - .04, L, .05, .04, mat), B(L / 2, 0, .08, L, .03, .03, mat), *[B(x, 0, 0, .018, .018, h, mat) for x in span(.02, L - .02, .13)]]
        o += [N.geo.sweep([(x + .09 * math.cos(a), 0, h * .55 + .13 * math.sin(a)) for a in np.linspace(0, 6.28, 9)], .009, 4, mat) for x in span(.35, L - .35, .45)]
    elif style == "bars":
        o = [*[B(L / 2, 0, q, L, .035, .03, mat) for q in np.linspace(.15, h - .03, 5)], *[B(x, 0, 0, .05, .05, h, mat) for x in span(.03, L - .03, 1.2)]]
    elif style == "x":
        o = [B(L / 2, 0, h - .07, L, .08, .07, mat), B(L / 2, 0, .08, L, .05, .06, mat)]
        k = max(1, round(L / .42))
        for i in range(k):
            a, b = L * i / k, L * (i + 1) / k
            o += [N.geo.sweep([(a, 0, .12), (b, 0, h - .07)], .022, 4, mat), N.geo.sweep([(b, 0, .12), (a, 0, h - .07)], .022, 4, mat)]
        o += [B(x, 0, 0, .09, .09, h + .08, mat) for x in span(.045, L - .045, 1.8)]
    elif style == "rope":
        o = [*[B(x, 0, -.4, .09, .09, h + .5, mat) for x in span(.045, L - .045, 1.4)], *[N.geo.cylinder(.035, L, 6, 0, 1, mat).rot("Y", 90).move(0, 0, q) for q in (h * .5, h * .92)]]
    else:
        o = [B(L / 2, 0, h - .06, L, .08, .06, mat), B(L / 2, 0, .09, L, .045, .05, mat), *[B(x, 0, .1, .035, .035, h - .15, mat) for x in span(.1, L - .1, .17)], *[B(x, 0, 0, .09, .09, h + .1, mat) for x in span(.045, L - .045, 2.2)]]
    o = nc(o)
    o[0].col = [geo.corners((0, -.04, 0), (L, .04, h))]
    return at(o, x0, y0, z, r)


def stair(x, y, w, z, r=0, mat="PaintedWood#7a5236", rails=True, z0=0., tread=.27):
    """Wooden flight from the landing edge (x, y, z) down to z0, going -Y (r turns it)."""
    n = max(1, math.ceil((z - z0) / .265) - 1)
    o = N.ak.stair(w, z - z0, n, tread, mat, .85 if rails else 0, mat)
    a = math.radians(r)
    it.KEEP.append((x + .5 * math.sin(a), y - .5 * math.cos(a), z, .7))
    it.KEEP.append((x - .5 * math.sin(a), y + .5 * math.cos(a), z, .7))
    return at(o, x, y, z0, r)


def steps(x, y, w, z, r=0, mat="Concrete#c9c5bc", z0=0., tread=.32, round_=False):
    """Solid steps; the top edge is at (x, y, z)."""
    n = max(1, math.ceil((z - z0) / .2) - 1)
    h, o = (z - z0) / (n + 1), []
    for i in range(n):
        q = h * (n - i)
        if round_:
            k = N.geo.cylinder(w / 2 + tread * (i + 1), q, 28, 0, 1, mat).move(0, .02 * i, 0)
            k.col = [geo.corners((-(w / 2 + tread * i) * .8, -(w / 2 + tread * (i + .6)) * .8, 0), ((w / 2 + tread * i) * .8, 0, q))]
            o.append(k)
        else:
            o.append(B(0, -tread * (i + .5) + .01, 0, w, tread + .02, q, mat))
    return at(o, x, y, z0, r)


# ---------------------------------------------------------------- plants and household things

def pot(x, y, z, s=1., kind="fern", clay="a8623a"):
    o = [N.geo.lathe([(0, 0), (.13 * s, 0), (.2 * s, .3 * s), (.21 * s, .34 * s), (.17 * s, .33 * s), (0, .3 * s)], 10, f"Clay#{clay}").nocol()]
    return at(o + bush(0, 0, .3 * s, s * .8, kind), x, y, z)


def bush(x, y, z, s=1., kind="fern"):
    t = {"fern": "#8fbf5a", "dark": "#5f8f4a", "red": "#b8504a", "lime": "#a9d06a", "flower": "#7fae5a"}[kind]
    if N.HD:
        import ultra
        g = ultra.leaves(np.array((0, 0, .45 * s)), np.array((.38 * s, .38 * s, .42 * s)), int(34 + 26 * s), .26 * s ** .5, t)
        o = [g]
    else:
        o = [N.cards((0, 0, .42 * s), (.36 * s, .36 * s, .4 * s), 16, .24 * s ** .6, "Leaf", t)]
    if kind == "flower":
        o += [N.cards((0, 0, .55 * s), (.42 * s, .42 * s, .42 * s), 30 if N.HD else 14, .1 * s ** .5, "Flower", "#ef6fa8")]
    return at(o, x, y, z)


def tree(x, y, z, h=2.6, r=1.3, kind="frangipani"):
    """Small garden tree of its own house: bare branches and tufts of leaves with flowers."""
    o, rng = [], np.random.default_rng(int(h * 100))
    for i in range(7):
        a, q = i * 2.4, r * rng.uniform(.45, .95)
        p = (q * math.cos(a), q * math.sin(a), h - .35 * rng.uniform(0, 1.6))
        o.append(N.geo.sweep([(0, 0, -.1), (p[0] * .22, p[1] * .22, h * .42), (p[0] * .7, p[1] * .7, h * .72), p], .075, 6, "Bark#b9ab98", taper=lambda t: 1.2 - .75 * t).nocol())
        o += bush(p[0], p[1], p[2] - .3, 1.15, "dark")
        if kind == "frangipani":
            o += [N.cards((p[0], p[1], p[2] + .3), (.4, .4, .2), 7, .1, "Flower", "#fff2c8")]
    return at(o, x, y, z)


def vine(x0, x1, y, z0, z1, n=26, tint="#8fbf5a"):
    return [N.cards(((x0 + x1) / 2, y, (z0 + z1) / 2), (abs(x1 - x0) / 2, .16, (z1 - z0) / 2), n * (4 if N.HD else 1), .13 if N.HD else .24, "Leaf", tint)]


def banana(x, y, z, h=2.6):
    return at([g.nocol() for g in N.banana(h, 8)] + [g.move(.5, .3, 0) for g in N.banana(h * .7, 6)], x, y, z)


def jar(x, y, z=0, s=1., c="9a5a34"):
    return [N.geo.lathe([(0, 0), (.24 * s, .0), (.4 * s, .36 * s), (.36 * s, .66 * s), (.25 * s, .76 * s), (.28 * s, .82 * s), (0, .8 * s)], 14, f"Clay#{c}").move(x, y, z)]


def basket(x, y, z=0, s=1.):
    return nc([N.geo.lathe([(0, 0), (.2 * s, 0), (.27 * s, .4 * s), (.22 * s, .4 * s), (0, .08 * s)], 12, "Straw#c79a56").move(x, y, z)])


def coop(x, y, z=0, s=1.):
    """Round basket for the fighting cock."""
    o = [N.geo.sweep([(.42 * s * math.cos(a), .42 * s * math.sin(a), 0), (.46 * s * math.cos(a), .46 * s * math.sin(a), .3 * s), (.12 * s * math.cos(a), .12 * s * math.sin(a), .62 * s)], .012, 4, "PaintedWood#b58b4c") for a in np.arange(12) * math.pi / 6]
    o += [N.geo.sweep([(r * s * math.cos(a), r * s * math.sin(a), q * s) for a in np.linspace(0, 6.28, 13)], .012, 4, "PaintedWood#b58b4c") for r, q in ((.43, .02), (.46, .28), (.3, .5), (.13, .62))]
    return nc([g.move(x, y, z) for g in o])


def net(x, y, z, w=1.8, h=1.5, r=0):
    """Fishing net hung up to dry."""
    o = []
    for i in range(10):
        a, b = -w / 2 + w * i / 9, 0
        k = .28 * math.sin(math.pi * i / 9)
        o.append(N.geo.sweep([(a, 0, h - k * .8), (a * .92, .1, h * .5), (a * .7, .02, .1 + k * .2)], .006, 3, "Fabric#b7a688"))
        del b
    for j in range(8):
        q = j / 7
        o.append(N.geo.sweep([(-w / 2 * (1 - .3 * q), .0, h - h * .92 * q), (0, .1, h - .24 * (1 - q) - h * .92 * q), (w / 2 * (1 - .3 * q), 0, h - h * .92 * q)], .006, 3, "Fabric#b7a688"))
    o += [N.geo.cylinder(.035, h + .35, 6, 0, 1, "PaintedWood#8a6a4c").move(s * w / 2, 0, -.2) for s in (-1, 1)]
    return at(nc(o), x, y, z, r)


def canoe(x, y, z, L=4.2, c="8a2f24", r=0):
    f = lambda s, k, q: (s * L / 2, k * .38 * math.cos(s * math.pi / 2.15) ** .7, .32 * abs(s) ** 3 + q)  # noqa: E731
    n = 13 if N.HD else 7
    V = [f(s, k, q) for s in np.linspace(-1, 1, n) for k, q in ((-1, .34), (-.72, .04), (.72, .04), (1, .34))]
    F = [(4 * i + j, 4 * i + 4 + j, 4 * i + 5 + j, 4 * i + 1 + j) for i in range(n - 1) for j in range(3)]
    import ultra
    U = [[(V[k][0], V[k][1] + V[k][2]) for k in q] for q in F]
    a = ultra.mesh(V, F, U, f"PaintedWood#{c}")
    b = ultra.mesh(V, [q[::-1] for q in F], [u[::-1] for u in U], "PaintedWood#7a4a30").move(0, 0, .02)
    rim = [N.geo.sweep([(p[0], p[1], p[2]) for p in V[k::4]], .025, 5, "PaintedWood#5a2a1c") for k in (0, 3)]
    return at(nc([a, b, *rim, *[B(q * L, 0, .2, .2, .6, .03, "PaintedWood#7a4a30") for q in (-.22, .05, .28)]]), x, y, z, r)


def haystack(x, y, h=2.4, r=1.2):
    return nc([N.geo.lathe([(0, h * 1.02), (r * .16, h * .98), (r * .55, h * .72), (r * .92, h * .36), (r, 0), (0, 0)], 18, "Straw#c9a050").move(x, y, 0), N.geo.cylinder(.04, .4, 6, 0, 1, "PaintedWood#8a6a4c").move(x, y, h)])


def bales(x, y, z=0, nx=3, nz=2):
    return [B(x + (i - (nx - 1) / 2) * .85, y, z + .42 * j, .82, .5, .4, "Straw#d2ad58", .03) for i in range(nx) for j in range(nz)]


def laundry(x0, x1, y, z, cs=("d9d2c2", "a8c8dc", "c98a7a"), h=1.6, poles=True):
    o = [N.geo.sweep([(x0, y, z + h), ((x0 + x1) / 2, y, z + h - .06), (x1, y, z + h)], .01, 4, "Fabric#e8e4da")]
    if poles:
        o += [N.geo.cylinder(.03, h + .1, 6, 0, 1, "PaintedWood#8a6a4c").move(x, y, z) for x in (x0, x1)]
    k = len(cs)
    for i, c in enumerate(cs):
        x, w = x0 + (x1 - x0) * (i + .5) / k, (x1 - x0) / k * .72
        o.append(geo.sheet(lambda u, v: (x + w * (u - .5), y + .03 * math.sin(u * 9 + i), z + h - .05 - .75 * (1 - v)), 6 if N.HD else 3, 1, .012, f"Fabric#{c}"))
    return nc(o)


def furniture(x, y, z, r=0, c="c79a62", n=2):
    """Garden table with chairs."""
    o = [*it.table(1.2, .75, .72, f"PaintedWood#{c}", f"PaintedWood#{c}")]
    for i in range(n):
        o += [g.rot("Z", 180 * i).move((i % 2 - .5) * .0, .75 * (1 if i == 0 else -1), 0) for g in it.chair(c)]
    return at(o, x, y, z, r)


def lounge(x, y, z, r=0, c="e2d8c4", w=1.7):
    return at([B(0, 0, .12, w, .78, .16, "PaintedWood#a5744a"), B(0, -.03, .28, w - .08, .7, .14, f"Fabric#{c}", .03), B(0, .3, .42, w - .08, .16, .36, f"Fabric#{c}", .03), *nc(B(s * w / 2, 0, 0, .07, .78, .55, "PaintedWood#a5744a") for s in (-1, 1))], x, y, z, r)


def lampo(x, y, z):
    return nc([B(x, y, z, .12, .12, .22, "PaintedMetal#fff0c4*"), B(x, y, z + .22, .16, .16, .04, "Steel")])
