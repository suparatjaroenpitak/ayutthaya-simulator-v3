"""The 20 vehicles of the reference sheets (01 sedan ... 20 tow truck), the frog-head tuk-tuk of Ayutthaya, plus the police car and the demolition truck built on them.
Used by make_world.py; bodywork from carkit.py, wheels and small parts from the realistic-hard-surface skill. Front = -Y, metres."""
import math
import numpy as np
from im3d import geo
import hard_surface_kit as hk
from carkit import AMB, BK, CH, DK, DRL, HOUSE, LAMP, PT, RB, RED, Body, Green, pch, poly, skin

WHITE, SEAL = "PaintedMetal#f1f1ee", "PaintedMetal#0b0c0e"


def bx(q, x, y, z, w, d, h, m, bv=.0, rx=0, rz=0):
    """Box: centre x, y, bottom z."""
    b = min(bv, .45 * min(w, d, h)) if q > 1 else 0
    g = geo.box(w, d, h, b, (1, 1, 1, 3)[q] if b > .015 else 1, m)
    if rx:
        g.rot("X", rx)
    if rz:
        g.rot("Z", rz)
    return g.move(x, y, z + h / 2)


def two(L):
    return [k for g in L for k in (g, g.copy().mirror())]


def bar(q, P, r, m=CH, n=None, soft=0):
    if soft and q > 1:
        P = geo.fillet_path(P, soft, 4 if q == 2 else 8)
    return geo.sweep(P, r, n or (3, 4, 6, 12)[q], m)


# ---------------------------------------------------------------- wheels (outer face +X)
def wheel(q, r, w, k, style, n=10, col="Steel", hub=None, knobs=0, cal=None):
    R, h, o = r * k, w / 2, []
    seg = (10, 18, 36, 72)[q]
    if q == 0:
        return [geo.cylinder(r, w, 10, 0, 1, RB).rot("Y", 90).move(-h), geo.cylinder(R, .02, 10, 0, 1, col if style != "multi" else "Steel#9a9c9f").rot("Y", 90).move(h - .01)]
    o += hk.tyre(r, w, R, {1: 0, 2: 0, 3: 46}[q] if not knobs else {1: 0, 2: knobs // 2, 3: knobs}[q], segs=seg) if style != "slick" else [geo.lathe([(R, -h * .9), (r * .9, -h), (r, -h * .85), (r, h * .85), (r * .9, h), (R, h * .9), (R * .97, 0)], seg, RB, True).rot("Y", 90)]
    lip = "PaintedMetal#d2d5d8" if style in ("multi", "wire") else col
    o.append(geo.lathe([(R * .93, -h * .8), (R * 1.01, -h * .8), (R * 1.01, h * .8), (R * 1.03, h * .93), (R * .95, h * .95), (R * .92, h * .55)], seg, lip, True).rot("Y", 90))
    f = h * .74                                                  # plane of the spokes
    if style in ("multi", "wire", "split", "five", "slick"):
        o.append(geo.cylinder(R * .72, .02, seg // 2, 0, 1, "Steel#6d7074").rot("Y", 90).move(f - .11))
        o.append(geo.cylinder(R * .93, .01, seg // 2, 0, 1, DK).rot("Y", 90).move(f - .16))
        if cal and q > 1:
            o.append(geo.box(.07, .26 * R, .5 * R, .02, 1, cal).move(f - .10, R * .62, 0))

        def spoke(a, wa, wb, tw=0., d=.03):
            s = [(R * .14, wa, -.012), (R * .55, (wa + wb) / 2, 0), (R * .95, wb, .008)]
            if q == 1:
                s = s[::2]
            rg = []
            for i, (z, ww, dx) in enumerate(s):
                c = tw * R * (z / R - .14)
                rg.append([(f + dx - d, c - ww / 2, z), (f + dx - .004, c - ww / 2, z), (f + dx, c - ww * .3, z), (f + dx, c + ww * .3, z), (f + dx - .004, c + ww / 2, z), (f + dx - d, c + ww / 2, z)])
            g = geo.loft(rg, col)
            g.smooth = 25
            return g.rot("X", a)
        for i in range(n):
            a = 360 / n * i
            if style in ("split", "five"):
                o += [spoke(a, .03 + R * .05, R * (.11 if style == "five" else .07), t) for t in ((.17, -.17) if style == "split" else (.10, -.10))]
            else:
                o.append(spoke(a, R * 2.2 / n if style == "multi" else .008, R * 2.6 / n if style == "multi" else .01, d=.02))
        o.append(geo.lathe([(0, f - .05), (R * .24, f - .05), (R * .22, f + .004), (R * .10, f + .012), (0, f + .012)], seg // 2, hub or col).rot("Y", 90))
        if q > 1:
            o += [geo.cylinder(.009, .008, 6, 0, 1, "Steel").rot("Y", 90).move(f + .002, R * .16 * math.cos(a), R * .16 * math.sin(a)) for a in np.arange(5) * 1.2566]
    else:                                                        # pressed steel wheel, hub cap, plastic cover
        d = f if style == "cover" else f - .035
        o.append(geo.lathe([(0, d + .02), (R * .30, d + .02), (R * .40, d - .02), (R * .62, d + .02), (R * .80, d - .005), (R * .95, d - .03), (R * .95, d - .05), (0, d - .05)], seg, col).rot("Y", 90))
        for i in range(n if q > 1 else 0):
            a = 360 / n * i
            g = geo.cylinder(R * .085, .006, 12, 0, 1, DK).scale(1 if style != "cover" else 1.9, 1, 1) if style != "cover" else geo.prism([(-R * .07, 0), (R * .07, 0), (R * .16, R * .38), (-R * .16, R * .38)], .008, 0, 1, DK).rot("Z", 90).move(0, 0, R * .42)
            if style != "cover":
                g.rot("Y", 90).move(d + .006, 0, R * .70)
            else:
                g.move(d + .012)
            o.append(g.rot("X", a))
        if style == "cap":
            o.append(geo.lathe([(R * .52, d - .01), (R * .50, d + .03), (R * .25, d + .055), (0, d + .06)], seg // 2, CH).rot("Y", 90))
            o.append(geo.lathe([(R * 1.0, h * .80), (R * .82, h * .72), (R * .82, h * .78), (R * 1.0, h * .9)], seg, CH, True).rot("Y", 90))
        else:
            o.append(geo.lathe([(R * .2, d), (R * .19, d + .05), (R * .1, d + .065), (0, d + .065)], seg // 3, hub or "Steel#8b8d90").rot("Y", 90))
            if q > 1 and style == "steel":
                o += [geo.cylinder(.011, .02, 6, 0, 1, "Steel").rot("Y", 90).move(d + .01, R * .28 * math.cos(a), R * .28 * math.sin(a)) for a in np.arange(6) * math.pi / 3]
    return o


def steer_wheel(q, x, y, z, tilt=28, r=.18, m=BK):
    if q < 2:
        return []
    c = [(r * math.cos(a), 0, r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13 if q == 2 else 33)[:-1]]
    o = [geo.sweep(c, .014, 5 if q == 2 else 10, m, closed=True), geo.box(.13, .04, .10, .015, 1, m), geo.box(r * 1.9, .016, .03, .004, 1, m), geo.cylinder(.025, .3, 8, 0, 1, m).rot("X", -90)]
    return [g.rot("X", -tilt).move(x, y, z) for g in o]


def seat(q, x, y, z, w, m, head=True, back=.60, ribs=0):
    """z = top of the cushion."""
    if q < 2:
        return []
    o = [bx(q, x, y, z - .15, w, .50, .15, m, .05), bx(q, x, y + .27, z - .05, w * .96, .13, back, m, .05, -10)]
    if head:
        n = max(1, round(w / .55))
        o += [bx(q, x + (i - (n - 1) / 2) * w / n, y + .36, z + back - .03, .26, .10, .17, m, .04, -8) for i in range(n)]
    if q == 3 or ribs:
        k = ribs or max(4, round(w / .09))
        o += [bx(q, x + (i - (k - 1) / 2) * w * .86 / (k - 1), y - .005, z - .004, w * .8 / k, .42, .014, m, .006) for i in range(k)] + [bx(q, x + (i - (k - 1) / 2) * w * .86 / (k - 1), y + .185, z + .06, w * .8 / k, .02, back * .75, m, .008, -10) for i in range(k)]
    return o


class Car:
    """Collects the parts. o = solid parts, glass = see-through panes (drawn blended near the camera, solid far away)."""
    def __init__(s, q, L, W, ax, r, H, sill, nose, tail, side, front, rear, ra=None, flat=.8, paint=PT, arch=None, plan=None, **k):
        s.q, s.L, s.W, s.ax, s.r, s.o, s.panes, s.f, s.b = q, L, W, ax, r, [], [], -L / 2, L / 2
        w = W / 2
        out = [(0, -L / 2), (w * .62, -L / 2 + nose[0] * .38, .5), (w * nose[2], -L / 2 + nose[0], nose[1]), (w, ax[0] + .1, flat), (w, ax[1] - .1, flat), (w * tail[2], L / 2 - tail[0], tail[1]), (w * .62, L / 2 - tail[0] * .38, .5), (0, L / 2)]
        out = plan or out
        s.B = Body(q, out, H, sill, side, front, rear, arch=[(y, r, ra or r * 1.12) for y in ax] if arch is None else arch, paint=paint, **k)
        s.o += s.B.geo
        s.belt = lambda y: s.B.at(s.B.ps(y), 9)[2]

    def green(s, *a, **k):
        s.G = Green(s.q, s.B, *a, **k)
        s.o += s.G.geo
        if s.G.pane:
            s.panes.append(s.G.pane)
        return s.G

    def under(s, z=None, w=.72, m="Plastic#141517"):
        z = z or s.B.zs(0)
        s.o += [bx(s.q, 0, 0, z - .02, s.W * w, s.L * .74, .12, m)]
        if s.q > 1:
            s.o += [bx(s.q, 0, y, s.r - .05, s.W * .62, .10, .10, "Steel#55585c", .02) for y in s.ax]

    def seams(s, doors, z0=None, top=None, w=.007, hood=None, fuel=None):
        """doors: list of [(y, z), ...] lines on the side."""
        if s.q < 1:
            return
        B = s.B
        for d in doors:
            s.o += B.strip([(B.ps(y), z) for y, z in d], w if s.q > 1 else .012, SEAL, .0016)
        if fuel:
            P = [(B.ps(fuel[0] + .085 * math.cos(a)), fuel[1] + .085 * math.sin(a)) for a in np.linspace(0, 6.283, 9 if s.q < 3 else 25)]
            s.o += B.strip(P, .005, SEAL, .0016, both=False)

    def door(s, y0, y1, z, r=.10):
        """Closed door outline from the belt down to z."""
        t = lambda y: s.belt(y) - .012  # noqa: E731
        return [(y0, t(y0)), (y0, z + r), (y0 + r * .3, z + r * .3), (y0 + r, z), (y1 - r, z), (y1 - r * .3, z + r * .3), (y1, z + r), (y1, t(y1))]

    def handle(s, y, z, m=PT, w=.19):
        if s.q < 1:
            return
        B, p = s.B, s.B.ps(y)
        a = B.at(p, z)
        s.o += B.patch([(p - w * .4, z - .025), (p + w * .4, z - .025)], [(p - w * .4, z + .02), (p + w * .4, z + .02)], DK, .002)
        s.o += two([bx(s.q, a[0] + .016, y, z - .012, .018, w, .026, m, .008)])

    def mirror(s, y, z, m=PT, x=None, size=(.21, .10, .14), stalk=.10):
        if s.q < 1:
            return
        w, d, h = size
        x = x or s.B.at(s.B.ps(y), 9)[0]
        g = geo.sphere(.5, *((8, 6), (8, 6), (14, 9), (28, 16))[s.q], m)
        for v in g.bm.verts:                                     # rounded shell with a flat back for the glass
            v.co.x, v.co.z = (math.copysign(abs(2 * c) ** .62 / 2, c) for c in (v.co.x, v.co.z))
            v.co.y = min(v.co.y, .22)
        g = g.scale(w, d * 1.3, h).move(x + stalk + w / 2 - .02, y, z + h * .55)
        L = [g, bar(s.q, [(x - .03, y + .01, z - .01), (x + stalk + .03, y, z + h * .2)], .016, BK)]
        if s.q > 1:
            L.append(geo.box(w * .84, .006, h * .78, .002, 1, "Steel#b9c4cc").move(x + stalk + w / 2 - .02, y + d * .3, z + h * .55))
        s.o += two(L)

    def dash(s, y, z, m=BK, d=.42, w=None, wheel=True, x=-.38, wy=None, wz=None, r=.18):
        """y = middle of the dashboard, z = its top."""
        if s.q < 2:
            return
        w = w or s.G.pt("s", 0, 0)[0] * 2 - .10
        s.o += [bx(s.q, 0, y, z - .26, w, d, .24, m, .06), bx(s.q, x, y + d * .30, z - .05, .36, .16, .09, m, .03), bx(s.q, 0, y + d * .52, z - .16, .24, .02, .12, "PaintedMetal#10222c*", .004)]
        if s.q == 3:
            s.o += [bx(s.q, k * w * .4, y + d * .51, z - .10, .13, .02, .06, "Plastic#33363a", .004) for k in (-1, 1)]
        if wheel:
            s.o += steer_wheel(s.q, x, wy or y + d * .5 + .20, wz or z - .02, r=r)

    def cabin(s, y0, y1, z, m=BK, card=None, belt=None):
        """Floor, door linings."""
        if s.q < 2:
            return
        w = s.W / 2 - .10
        zc = max([z] + [a[1] + a[2] + .01 for a in s.B.arch if y0 - a[2] < a[0] < y1 + a[2]])      # linings stay above the wheel arches
        h = (belt or s.belt((y0 + y1) / 2)) - zc - .03
        s.o += [bx(s.q, 0, (y0 + y1) / 2, z - .03, w * 2, y1 - y0, .03, "Fabric#2a2b2e")] + two([bx(s.q, w - .02, (y0 + y1) / 2, zc, .05, y1 - y0, h, card or m, .02)]) + [bx(s.q, 0, y0 + .02, z, w * 2, .04, h + zc - z - .02, m), bx(s.q, 0, y1 - .02, z, w * 2, .04, h + zc - z, m)]

    def wipers(s, x=(.05, -.62), v=.05, L=.62, seg_t=.0):
        if s.q < 2:
            return
        G = s.G
        w = G.pt("f", 1, .1)[0]
        for x0 in x:
            P = [G.pt("f", min(.9, abs(x0 + L * k) / w), v + .16 * k) * ((1 if x0 + L * k > 0 else -1), 1, 1) + (0, -.022, .0) for k in np.linspace(.12, 1, 6)]
            s.o += [bar(s.q, [tuple(p) for p in P], .009, RB, 5), bar(s.q, [tuple(P[0] * (1, 1, 1) + (-.05, -.02, -.05)), tuple(P[3] + (0, -.012, 0))], .008, BK, 5)]

    def plate(s, z, rear=True, front=True, m="PaintedMetal#f4f4f4", dy=.030):
        if s.q < 1:
            return
        for y, k in ((s.B.at(0, z)[1] - dy, front), (s.B.at(s.B.p[-1], z)[1] + dy, rear)):
            if k:
                s.o.append(bx(s.q, 0, y, z - .06, .34, .014, .12, m, .004))

    def lamp(s, lo, hi, house=HOUSE, eyes=(), drl=None, at="f", off=.006, both=True):
        """Lamp in the shell: dark housing, projector lenses [(x, z, r)], light line [(x, z), ...]."""
        B = s.B
        P = {"f": B.pf, "r": B.pr, "s": B.ps}[at]
        c = lambda L: [(P(a) if not isinstance(a, tuple) else B.ps(a[0]), z) for a, z in L]  # noqa: E731
        s.o += B.patch(c(lo), c(hi), house, off, both)
        if s.q:
            for x, z, r in eyes if s.q > 1 else ():
                p = B.at(P(x), z)
                n = B.nrm(P(x), z)
                yaw = math.degrees(math.atan2(n[0], -n[1] if at == "f" else n[1]))
                e = [geo.lathe([(0, 0), (r * 1.25, 0), (r * 1.2, .012), (r, .014)], (0, 0, 12, 28)[s.q], CH), geo.sphere(r, *((0, 0), (0, 0), (10, 6), (24, 14))[s.q], LAMP, .45)]
                s.o += two([g.rot("X", 90 if at == "f" else -90).rot("Z", yaw * (1 if at == "f" else -1)).move(*(p + n * off)) for g in e]) if both else []
            if drl:
                s.o += B.strip(c(drl[0]), drl[1], DRL if at == "f" else RED, off + .004, both)

    def grille(s, lo, hi, m=DK, rows=0, cols=0, mesh=0, bar_m=CH, w=.012, frame=None, fw=.018, off=.004, at="f"):
        """lo, hi: [(x, z)] over the full width."""
        B = s.B
        P = B.pf if at == "f" else B.pr
        lo, hi = [(P(a), z) for a, z in lo], [(P(a), z) for a, z in hi]
        s.o += B.patch(lo, hi, m, off, False)
        if s.q < 1:
            return
        n = 24
        a, b = poly(lo, n), poly(hi, n)
        g = lambda u, v: (lambda i, t: (a[i] * (1 - t) + a[min(n, i + 1)] * t) * (1 - v) + (b[i] * (1 - t) + b[min(n, i + 1)] * t) * v)(min(n - 1, int(u * n)), u * n - min(n - 1, int(u * n)))  # noqa: E731
        e = off + .008
        for i in range(rows):
            v = (i + .5) / rows
            s.o += B.strip([g(u, v) for u in np.linspace(.02, .98, 5 if s.q < 3 else 15)], w, bar_m, e, False)
        for i in range(cols if s.q > 1 else cols // 2):
            c = cols if s.q > 1 else cols // 2
            s.o += B.strip([g((i + .5) / c, v) for v in (.03, .5, .97)], w * (1 if s.q > 1 else 2), bar_m, e, False)
        if mesh and s.q > 1:                                     # honeycomb: two crossed families of thin bars
            k = mesh if s.q == 3 else mesh // 2
            ww = abs(lo[-1][0] - lo[0][0])
            hh = max(.05, abs(np.mean([z for _, z in hi]) - np.mean([z for _, z in lo])))
            sl = hh / ww * .6
            for i in range(-1, k + 1):
                for d in (-1, 1):
                    u0 = (i + .5) / k
                    P2 = [(u0 + d * sl * (v - .5), v) for v in np.linspace(.02, .98, 5)]
                    P2 = [c for c in P2 if .005 < c[0] < .995]
                    if len(P2) > 1:
                        s.o += B.strip([g(*c) for c in P2], .006, bar_m if bar_m != CH else BK, e, False)
        if frame:
            L = [*a[::2 if s.q > 1 else 6], *b[::-1][::2 if s.q > 1 else 6], a[0]]
            s.o += B.strip(L, fw, frame, e + .003, False)

    def out(s):
        return [g for g in s.o if g], [g for g in s.panes if g]


# ---------------------------------------------------------------- shapes shared by the modern passenger cars
SIDE = [(0, .085), (.05, .035), (.16, .012), (.30, .030), (.46, .022), (.66, .0), (.80, .010), (.92, .040), (1, .10)]
FRONT = [(0, .14), (.10, .03), (.28, 0), (.50, .015), (.78, .05), (.93, .13), (1, .24)]
REAR = [(0, .16), (.12, .02), (.40, 0), (.62, .05), (.88, .06), (.96, .09), (1, .15)]


def modern_cabin(c, tan, y0, y1, floor, front, rear=None, dash=None, third=None):
    q = c.q
    c.cabin(y0, y1, floor)
    c.dash(*dash)
    for x in (-.38, .38):
        c.o += seat(q, x, front[0], front[1], .52, tan)
    for r in (rear, third):
        if r:
            c.o += seat(q, 0, r[0], r[1], min(1.36, c.W - .46), tan, back=.50)
    if q > 1:
        c.o += [bx(q, 0, front[0] - .05, floor, .22, .9, front[1] - floor + .05, BK, .03)]


def sedan(q, police=False):
    H = [(-2.5, .74), (-2.2, .84), (-1.5, .94), (-1.0, .985), (0, 1.0), (1.4, 1.03), (2.2, 1.045), (2.5, 1.03)]
    c = Car(q, 5.0, 1.90, (-1.55, 1.45), .355, H, [(-2.5, .24), (-1.9, .19), (1.9, .19), (2.5, .28)], (.30, .30, .90), (.26, .28, .90), SIDE, FRONT, REAR, crown=.055, holes=[(.74, -.85, 1.45)],
            swell=[(-1.55, .5, .62, .3, .022), (1.45, .55, .66, .3, .026)])
    B, f, b = c.B, c.f, c.b
    G = c.green((-1.22, 1.86), (-.42, .98), (.80, .83, .72), (.60, .62, .56), [(-.45, 1.36), (.2, 1.415), (1.0, 1.35)], [(0, 0), (.035, .05), (.395, .44), (.425, .475), (.72, .86), (.745, .885), (.93, .955), (1, 1)], "pgbgbgp", front=(.94, .03, .95), rear=(.9, .08, .95))
    c.o += B.arches()
    c.under()
    c.seams([c.door(-1.0, .16, .30), c.door(.17, 1.12, .30), [(f + .55, B.H(.75, f + .55) - .05), (-1.05, c.belt(-1.05) - .02)]], fuel=(1.7, .84))
    for y in (-.02, .98):
        c.handle(y, .83)
    c.mirror(-.86, .98)
    c.o += B.strip([(B.ps(-1.02), .275), (B.ps(1.0), .275)], .018, CH, .006) + G.trim(.02, .965, .05) + G.trim(.05, .965, .94, .010)
    # upright grille of 21 chrome bars, slim lamps with a light line, side vents
    c.grille([(-.50, .40), (-.40, .36), (0, .35), (.40, .36), (.50, .40)], [(-.56, .67), (-.3, .69), (0, .695), (.3, .69), (.56, .67)], cols=22, w=.018, frame=CH, fw=.022)
    c.lamp([(.58, .60), (.74, .60), (.86, .63)], [(.58, .68), (.74, .71), (.86, .735)], eyes=[(.66, .645, .026), (.74, .652, .026), (.81, .665, .024)], drl=([(.58, .694), (.74, .722), (.87, .745)], .016))
    c.grille([(-.60, .235), (0, .23), (.60, .235)], [(-.50, .325), (0, .315), (.50, .325)], rows=3, bar_m=BK, w=.014)
    c.o += B.patch([(B.pf(.66), .29), (B.pf(.80), .30)], [(B.pf(.72), .47), (B.pf(.835), .49)], DK) + B.strip([(B.pf(.83), .29), (B.pf(.855), .50)], .014, CH, .012)
    c.o += B.strip([(B.pf(-.8), .225), (B.pf(0), .215), (B.pf(.8), .225)], .014, CH, .008, False)
    c.lamp([(.42, .80), (.7, .79), (.86, .78)], [(.42, .88), (.7, .895), (.86, .91)], "PaintedMetal#7a0c12*", at="r", drl=([(.05, .86), (.5, .87), (.86, .89)], .012))
    c.o += B.patch([(B.pr(-.7), .26), (B.pr(.7), .26)], [(B.pr(-.6), .38), (B.pr(.6), .38)], BK, .006, False) + two([bx(q, .52, b - .17, .24, .2, .12, .06, CH, .015)])
    c.plate(.31, rear=False)
    c.plate(.64, front=False)
    c.wipers()
    modern_cabin(c, "Leather#b0713c", -1.0, 1.55, .27, (-.05, .56), (.74, .58), (-.92, .98))
    if police:
        w = "PaintedMetal#f4f4f2"
        c.o += B.patch([(B.ps(-.98), .33), (B.ps(1.1), .33)], [(B.ps(-.98), .80), (B.ps(1.1), .80)], w, .003) + sum(([bx(q, x, .25, 1.475, .42, .26, .11, m, .03)] for x, m in ((-.32, "PaintedMetal#e0201c*"), (.32, "PaintedMetal#2350e8*"))), []) + [bx(q, 0, .25, 1.44, 1.12, .3, .04, BK, .01), bx(q, 0, .25, 1.475, .2, .24, .10, "Steel", .02)]
        c.o += B.strip([(B.ps(-.98), .56), (B.ps(1.1), .56)], .05, "PaintedMetal#c9a227", .006)
    return c.out()


def hatch(q):
    f, b = -2.15, 2.15
    H = [(f, .73), (-1.85, .83), (-1.2, .945), (-.8, .98), (.6, 1.02), (1.7, 1.06), (b, 1.03)]
    c = Car(q, 4.3, 1.82, (-1.32, 1.30), .335, H, [(f, .22), (-1.6, .19), (1.6, .19), (b, .28)], (.30, .30, .90), (.24, .26, .90), SIDE, FRONT, REAR, crown=.055, holes=[(.70, -.70, 1.75)],
            swell=[(-1.32, .48, .62, .3, .026), (1.3, .5, .64, .3, .032)])
    B = c.B
    G = c.green((-1.02, 2.0), (-.26, 1.48), (.76, .79, .72), (.58, .61, .56), [(-.3, 1.37), (.2, 1.42), (1.0, 1.40), (1.5, 1.34)], [(0, 0), (.035, .05), (.385, .39), (.415, .42), (.69, .74), (.715, .765), (.80, .90), (1, 1)], "bgbgbgp", front=(.94, .03, .95, "b"), rear=(.88, .16, .90), roof="PaintedMetal#0b0c0e", top="b")
    c.o += B.arches()
    c.under()
    c.seams([c.door(-.84, .24, .30), c.door(.25, 1.02, .30), [(f + .5, B.H(.7, f + .5) - .05), (-.88, c.belt(-.88) - .02)]], fuel=(1.52, .86))
    for y in (.08, .92):
        c.handle(y, .84)
    c.mirror(-.70, .98, SEAL)
    c.grille([(-.50, .575), (0, .565), (.50, .575)], [(-.56, .665), (0, .68), (.56, .665)], mesh=26, frame=BK, bar_m=BK)
    c.grille([(-.60, .25), (0, .235), (.60, .25)], [(-.52, .43), (0, .445), (.52, .43)], mesh=26, bar_m=BK, frame=BK, fw=.012)
    c.lamp([(.56, .575), (.70, .585), (.83, .62)], [(.57, .67), (.70, .70), (.84, .735)], eyes=[(.64, .63, .026), (.72, .64, .026), (.79, .66, .022)], drl=([(.56, .562), (.70, .572), (.845, .61)], .014))
    c.o += B.patch([(B.pf(.66), .29), (B.pf(.80), .33)], [(B.pf(.70), .43), (B.pf(.83), .46)], DK) + B.strip([(B.pf(-.8), .225), (B.pf(0), .21), (B.pf(.8), .225)], .03, BK, .012, False)
    c.o += B.strip([(B.ps(-.95), .235), (B.ps(.95), .235)], .045, BK, .010)
    c.lamp([(.50, .83), (.68, .82), (.83, .81)], [(.50, .93), (.68, .94), (.83, .95)], "PaintedMetal#8c0f15*", at="r", drl=([(.50, .88), (.68, .885), (.83, .89)], .014))
    c.o += B.patch([(B.pr(-.68), .27), (B.pr(.68), .27)], [(B.pr(-.6), .42), (B.pr(.6), .42)], BK, .006, False) + two([geo.cylinder(.045, .12, (6, 6, 14, 28)[q], 0, 1, CH).rot("X", 90).move(.5, b - .12, .30)])
    c.o += [bx(q, 0, 1.58, 1.375, 1.16, .22, .025, SEAL, .01, 6), bx(q, 0, 1.15, 1.445, .035, .13, .05, SEAL, .015)]
    c.plate(.34, rear=False)
    c.plate(.62, front=False)
    c.wipers()
    modern_cabin(c, "Leather#1c1d20", -.82, 1.55, .27, (.02, .57), (.92, .60), (-.74, .97))
    return c.out()


def wagon(q):
    f, b = -2.45, 2.45
    H = [(f, .74), (-2.12, .84), (-1.45, .94), (-1.0, .98), (.6, 1.01), (1.8, 1.05), (b, 1.03)]
    c = Car(q, 4.9, 1.88, (-1.5, 1.42), .355, H, [(f, .24), (-1.85, .20), (1.8, .20), (b, .28)], (.30, .30, .90), (.22, .26, .91), SIDE, FRONT, REAR, crown=.055, holes=[(.73, -.80, 2.0)], swell=[(-1.5, .5, .62, .3, .022), (1.42, .55, .66, .3, .024)])
    B = c.B
    G = c.green((-1.18, 2.30), (-.40, 1.72), (.79, .82, .76), (.60, .63, .58), [(-.4, 1.37), (.3, 1.42), (1.2, 1.41), (1.75, 1.36)], [(0, 0), (.03, .045), (.34, .355), (.365, .38), (.60, .64), (.622, .662), (.90, .95), (1, 1)], "pgbgbgp", front=(.94, .03, .95), rear=(.9, .12, .92), roof=SEAL)
    c.o += B.arches()
    c.under()
    c.seams([c.door(-.98, .17, .30), c.door(.18, 1.08, .30), [(f + .55, B.H(.74, f + .55) - .05), (-1.0, c.belt(-1.0) - .02)]], fuel=(1.62, .85))
    for y in (.0, .96):
        c.handle(y, .84)
    c.mirror(-.84, .98)
    c.o += G.trim(.02, .955, .05) + G.trim(.04, .96, .94, .010) + B.strip([(B.ps(-1.0), .28), (B.ps(.95), .28)], .018, CH, .006)
    c.o += two([bar(q, [(.57, -.15, 1.40), (.57, .0, 1.475), (.57, 1.3, 1.468), (.545, 1.62, 1.385)], .016, CH, soft=.08)])
    c.grille([(-.50, .42), (0, .40), (.50, .42)], [(-.60, .66), (0, .69), (.60, .66)], rows=7, w=.014, frame=CH, fw=.02)
    c.lamp([(.61, .61), (.75, .61), (.86, .635)], [(.62, .69), (.75, .715), (.865, .74)], eyes=[(.68, .65, .024), (.75, .658, .024), (.81, .67, .022)], drl=([(.61, .597), (.75, .598), (.865, .625)], .014))
    c.grille([(-.56, .245), (0, .24), (.56, .245)], [(-.50, .345), (0, .34), (.50, .345)], rows=2, bar_m=BK)
    c.o += B.patch([(B.pf(.62), .29), (B.pf(.82), .30)], [(B.pf(.62), .39), (B.pf(.835), .43)], DK) + B.strip([(B.pf(.60), .275), (B.pf(.83), .285), (B.pf(.85), .44), (B.pf(.62), .405)], .012, CH, .010)
    c.o += B.strip([(B.pf(-.8), .22), (B.pf(0), .21), (B.pf(.8), .22)], .014, CH, .008, False)
    c.lamp([(.52, .82), (.70, .81), (.85, .80)], [(.52, .90), (.70, .915), (.85, .93)], "PaintedMetal#8c0f15*", at="r", drl=([(.05, .87), (.5, .875), (.85, .885)], .012))
    c.o += B.patch([(B.pr(-.7), .26), (B.pr(.7), .26)], [(B.pr(-.6), .38), (B.pr(.6), .38)], BK, .006, False) + [bx(q, 0, 1.84, 1.372, 1.1, .16, .02, SEAL, .008, 8)]
    c.plate(.30, rear=False)
    c.plate(.62, front=False)
    c.wipers()
    modern_cabin(c, "Leather#a06a3c", -.95, 2.0, .28, (-.02, .57), (.95, .60), (-.88, .97))
    return c.out()


def mpv(q):
    f, b = -2.55, 2.55
    H = [(f, .92), (-2.3, 1.0), (-1.75, 1.10), (-1.3, 1.16), (0, 1.15), (1.6, 1.17), (b, 1.15)]
    side = [(0, .08), (.05, .03), (.16, .010), (.30, .022), (.5, .012), (.7, 0), (.84, .010), (.94, .035), (1, .09)]
    c = Car(q, 5.1, 1.92, (-1.6, 1.48), .36, H, [(f, .24), (-1.9, .20), (1.9, .20), (b, .28)], (.26, .28, .91), (.14, .22, .94), side, [(0, .12), (.10, .02), (.3, 0), (.6, .02), (.86, .06), (.95, .11), (1, .2)], [(0, .12), (.12, .02), (.4, 0), (.7, .02), (1, .07)], crown=.05,
            holes=[(.78, -1.35, 2.2)], swell=[(-1.6, .5, .5, .3, .02), (1.48, .5, .5, .3, .02)])
    B = c.B
    G = c.green((-1.72, 2.40), (-.72, 2.10), (.82, .86, .83), (.68, .71, .68), [(-.75, 1.76), (.1, 1.835), (1.4, 1.83), (2.15, 1.77)], [(0, 0), (.022, .012), (.10, .06), (.125, .085), (.34, .30), (.362, .322), (.645, .625), (.665, .645), (.955, .955), (1, 1)], "pgpgbgbgp", front=(.95, .03, .96), rear=(.92, .06, .90))
    c.o += B.arches()
    c.under()
    c.seams([c.door(-1.02, -.02, .30), c.door(-.01, 1.05, .30), [(1.06, .93), (2.35, .94)], [(f + .4, B.H(.75, f + .4) - .05), (-1.5, c.belt(-1.5) - .02)]], fuel=(2.0, .72))
    c.handle(-.16, .95)
    c.handle(.13, .95)
    c.mirror(-1.05, 1.14)
    c.o += G.trim(.13, .955, .05) + B.strip([(B.ps(-1.05), .28), (B.ps(.98), .28)], .02, CH, .006)
    c.grille([(-.60, .35), (0, .33), (.60, .35)], [(-.74, .82), (0, .85), (.74, .82)], rows=9, w=.020, frame=CH, fw=.02)
    c.lamp([(.60, .71), (.76, .74), (.87, .79)], [(.72, .845), (.80, .86), (.885, .885)], eyes=[(.72, .775, .024), (.79, .80, .024), (.845, .825, .02)], drl=([(.60, .698), (.76, .727), (.885, .78)], .013))
    c.o += B.patch([(B.pf(.72), .29), (B.pf(.84), .30)], [(B.pf(.80), .56), (B.pf(.875), .57)], DK) + B.strip([(B.pf(.70), .285), (B.pf(.785), .57)], .014, CH, .010)
    c.grille([(-.62, .24), (0, .235), (.62, .24)], [(-.55, .315), (0, .31), (.55, .315)], rows=2, bar_m=BK)
    c.lamp([(.66, .86), (.78, .85), (.88, .85)], [(.66, 1.04), (.78, 1.05), (.88, 1.05)], "PaintedMetal#8c0f15*", at="r", drl=([(-.66, .95), (0, .955), (.66, .95)], .016))
    c.o += B.patch([(B.pr(-.72), .27), (B.pr(.72), .27)], [(B.pr(-.66), .40), (B.pr(.66), .40)], BK, .006, False)
    c.plate(.42, rear=False)
    c.plate(.68, front=False)
    c.wipers(L=.66)
    modern_cabin(c, "Leather#cdb79a", -1.35, 2.2, .32, (-.38, .74), (.68, .76), (-1.18, 1.17), (1.62, .78))
    return c.out()


def micro(q):
    f, b = -1.65, 1.65
    H = [(f, .76), (-1.4, .88), (-1.0, .985), (-.6, 1.01), (.4, 1.01), (1.2, 1.0), (b, .92)]
    side = [(0, .09), (.06, .035), (.2, .008), (.4, .0), (.62, .012), (.8, .03), (.92, .06), (1, .12)]
    c = Car(q, 3.3, 1.62, (-1.08, 1.08), .295, H, [(f, .24), (-1.2, .19), (1.2, .19), (b, .26)], (.34, .42, .86), (.30, .38, .88), side, [(0, .13), (.12, .02), (.35, 0), (.6, .03), (.85, .12), (1, .26)], [(0, .13), (.12, .02), (.35, 0), (.65, .05), (.9, .12), (1, .2)], crown=.07,
            holes=[(.60, -.55, 1.15)], swell=[(-1.08, .40, .5, .3, .04), (1.08, .42, .5, .3, .05)])
    B = c.B
    cream = "PaintedMetal#efe7d2"
    G = c.green((-.86, 1.42), (-.42, 1.02), (.66, .69, .62), (.55, .58, .54), [(-.45, 1.45), (.1, 1.515), (.6, 1.51), (1.05, 1.45)], [(0, 0), (.04, .05), (.56, .56), (.60, .60), (.79, .80), (1, 1)], "bgbgx".replace("x", "p"), front=(.94, .03, .94, "b"), rear=(.84, .12, .86), paint=cream, roof=cream, bow=(.16, .08, .16, .10), crown=.05)
    c.o += B.arches()
    c.under()
    c.seams([c.door(-.64, .55, .29, .12), [(f + .42, B.H(.6, f + .42) - .06), (-.72, c.belt(-.72) - .02)]], fuel=(1.12, .80))
    c.handle(.40, .84, CH)
    c.mirror(-.50, .98, cream, size=(.19, .11, .14))
    for s in (1,):
        c.o += B.round(.50, .70, .105, SEAL, "PaintedMetal#c7ced4*", .045)
        if q:
            c.o += two([geo.lathe([(.078, .0), (.096, .0), (.096, .012), (.078, .012)], (0, 10, 18, 40)[q], DRL, True).rot("X", 90).move(.50, B.at(B.pf(.5), .70)[1] - .052, .70)])
    c.grille([(-.36, .335), (0, .32), (.36, .335)], [(-.40, .445), (0, .455), (.40, .445)], mesh=22, bar_m=BK, frame=CH, fw=.012)
    c.o += B.round(.60, .80, .055, CH, RED, .02)[:0] + two([geo.cylinder(.07, .03, (6, 8, 18, 36)[q], 0, 1, RED).rot("X", -90).move(.55, B.at(B.pr(.55), .76)[1] - .005, .76)])
    c.o += B.patch([(B.pr(-.5), .27), (B.pr(.5), .27)], [(B.pr(-.5), .38), (B.pr(.5), .38)], BK, .006, False)
    c.plate(.27, rear=False)
    c.plate(.55, front=False)
    c.wipers(L=.5, x=(.05, -.52))
    modern_cabin(c, "Leather#c9b491", -.62, 1.12, .27, (.08, .60), (.72, .62), (-.50, .99))
    return c.out()


def supercar(q):
    f, b = -2.28, 2.28
    H = [(f, .50), (-2.0, .60), (-1.5, .70), (-1.0, .77), (-.2, .80), (.6, .86), (1.3, .92), (1.9, .92), (b, .86)]
    side = [(0, .03), (.06, .0), (.2, .02), (.38, .06), (.56, .045), (.74, .0), (.86, .006), (.94, .035), (1, .10)]
    c = Car(q, 4.56, 2.0, (-1.38, 1.32), .355, H, [(f, .14), (-1.6, .12), (1.6, .13), (b, .24)], (.52, .42, .84), (.22, .24, .93), side, [(0, .0), (.1, .03), (.3, .09), (.55, .12), (.8, .24), (1, .46)], [(0, .18), (.15, .04), (.5, .02), (.8, .0), (1, .06)], crown=[(f, .03), (0, .03), (1, .05), (b, .02)],
            hump=[(.76, .20, -1.34, .50, .125), (.78, .22, 1.30, .65, .085)], holes=[(.62, -.55, .78)], swell=[(1.32, .55, .6, .3, .04), (-1.38, .5, .6, .3, .035)], ra=.39)
    B = c.B
    G = c.green((-1.16, 1.62), (-.20, .52), (.72, .72, .46), (.50, .52, .42), [(-.25, 1.085), (.15, 1.115), (.55, 1.085)], [(0, 0), (.035, .06), (.50, .70), (.55, .78), (.70, .93), (1, 1)], "pgbgp", bow=(.24, .12, .06, .04), front=(.93, .03, .95, "b"), rear=(.85, .30, .93), roof=SEAL, crown=.045, bulge=.05, top="b")
    c.o += B.arches(.02)
    c.under(.13)
    c.seams([[(-.72, c.belt(-.72)), (-.80, .45), (-.70, .30), (.18, .26), (.38, .45), (.42, c.belt(.42))]], fuel=None)
    c.mirror(-.62, .86, size=(.23, .10, .12), stalk=.12)
    # big side intakes behind the doors, sill blade, splitter
    c.o += B.patch([(B.ps(.42), .36), (B.ps(.80), .40)], [(B.ps(.62), .76), (B.ps(.90), .80)], DK, .004) + B.strip([(B.ps(.34), .34), (B.ps(.55), .80)], .05, PT, .035)
    if q > 1:
        c.o += [g for i in range(5) for g in B.strip([(B.ps(.48 + .04 * i), .42 + .08 * i), (B.ps(.82 + .015 * i), .44 + .08 * i)], .008, BK, .012)]
    c.o += two([bx(q, .955, -.02, .115, .09, 1.86, .035, SEAL, .01)]) + [skin([[(x0, y0 - .05, .125), (x1, y1 - .05, .125), (x1, y1 + .22, .13), (x0, y0 + .22, .13)] for (x0, y0, _), (x1, y1, _) in zip(E, E[1:])], SEAL, (0, 0, 1)) for E in [[B.at(k, .15) for k in np.linspace(-B.pf(.86), B.pf(.86), (4, 8, 16, 40)[q])]]]
    c.grille([(-.34, .17), (0, .165), (.34, .17)], [(-.25, .29), (0, .30), (.25, .29)], mesh=20, bar_m=BK, frame=SEAL, fw=.012)
    for a in (1, -1):
        c.o += []
    c.o += B.patch([(B.pf(.42), .17), (B.pf(.82), .21)], [(B.pf(.46), .35), (B.pf(.85), .43)], DK, .004) + B.strip([(B.pf(.38), .16), (B.pf(.43), .37), (B.pf(.86), .45)], .035, PT, .022)
    if q > 1:
        c.o += [g for i in range(9) for d in (-1, 1) for g in B.strip([(B.pf(.47 + .042 * i - .03 * d), .20), (B.pf(.47 + .042 * i + .03 * d), .345)], .006, BK, .010)]
    c.lamp([(.56, .485), (.72, .50), (.86, .56)], [(.60, .55), (.74, .60), (.875, .67)], eyes=[(.68, .53, .026), (.76, .565, .026), (.83, .605, .022)], drl=([(.55, .475), (.72, .488), (.875, .55)], .013))
    c.o += B.strip([(B.ps(-1.84), .50), (B.ps(-1.72), .50)], .018, AMB, .005)
    # rear: full-width light, diffuser, exhausts, engine cover slats
    c.o += B.patch([(B.pr(-.86), .60), (B.pr(.86), .60)], [(B.pr(-.86), .80), (B.pr(.86), .80)], DK, .004, False) + B.strip([(B.pr(-.87), .73), (B.pr(0), .74), (B.pr(.87), .73)], .022, RED, .012, False)
    c.o += B.patch([(B.pr(-.74), .26), (B.pr(.74), .26)], [(B.pr(-.8), .42), (B.pr(.8), .42)], SEAL, .006, False) + [bx(q, .16 * i, b - .10, .16, .015, .28, .16, SEAL) for i in range(-3, 4)] + two([geo.cylinder(.06, .10, (6, 8, 18, 36)[q], 0, 1, CH).rot("X", 90).move(.24, b + .03, .50)])
    c.o += [bx(q, 0, .98 + .13 * i, .985 - .035 * i, .72 - .05 * i, .085, .012, SEAL, .004, 14) for i in range(4)] + two([bx(q, .60, .86, B.H(.60, .86) - .012, .16, .30, .035, SEAL, .01, 0, 12)])
    c.o += [skin([[(-.84, b - .30, .885), (.84, b - .30, .885), (.88, b - .02, .945), (-.88, b - .02, .945)]], PT, (0, 0, 1)), bx(q, 0, b - .03, .86, 1.72, .03, .085, PT, .01)]
    c.plate(.55, front=False)
    c.wipers(L=.6)
    c.cabin(-.55, .72, .17)
    c.dash(-.50, .80, r=.165, x=-.34)
    for x in (-.34, .34):
        c.o += seat(q, x, .16, .33, .50, "Leather#17181a") + [bar(q, [(x + k * .23, .02, .35), (x + k * .22, .38, .50), (x + k * .17, .50, .92)], .008, "Fabric#c3131a", soft=.05) for k in (-1, 1) if q > 1]
    return c.out()


def coupe(q):
    f, b = -2.36, 2.36
    H = [(f, .66), (-2.05, .77), (-1.4, .87), (-.8, .90), (0, .90), (1.0, .95), (1.8, .985), (b, .93)]
    c = Car(q, 4.72, 1.94, (-1.42, 1.38), .355, H, [(f, .20), (-1.7, .17), (1.7, .17), (b, .26)], (.40, .40, .86), (.30, .32, .88), SIDE, [(0, .10), (.10, .02), (.28, 0), (.5, .02), (.78, .08), (.93, .18), (1, .32)], REAR, crown=.05,
            hump=[(.70, .22, -1.35, .6, .055), (.72, .2, 1.4, .6, .05)], holes=[(.68, -.65, 1.10)], swell=[(-1.42, .5, .6, .3, .035), (1.38, .6, .62, .3, .06)])
    B = c.B
    G = c.green((-1.02, 1.95), (-.18, .78), (.75, .75, .56), (.55, .57, .50), [(-.2, 1.225), (.25, 1.265), (.8, 1.215)], [(0, 0), (.035, .06), (.51, .60), (.535, .63), (.79, .93), (1, 1)], "pgbgp", bow=(.18, .09, .10, .05), front=(.94, .03, .95), rear=(.88, .10, .95), crown=.05, bulge=.045)
    c.o += B.arches()
    c.under(.18)
    c.seams([c.door(-.80, .62, .27, .14), [(f + .6, B.H(.72, f + .6) - .05), (-.9, c.belt(-.9) - .02)]], fuel=(1.62, .84))
    c.handle(.44, .79, CH)
    c.mirror(-.62, .90)
    c.o += G.trim(.02, .80, .04) + G.trim(.05, .93, .94, .010) + B.strip([(B.ps(-.98), .245), (B.ps(.92), .235)], .016, CH, .006)
    c.o += B.patch([(B.ps(-.94), .60), (B.ps(-.70), .62)], [(B.ps(-.94), .69), (B.ps(-.66), .66)], DK, .004) + B.strip([(B.ps(-.94), .645), (B.ps(-.52), .64)], .014, CH, .012)
    c.grille([(-.44, .36), (-.34, .315), (0, .30), (.34, .315), (.44, .36)], [(-.42, .55), (-.30, .60), (0, .615), (.30, .60), (.42, .55)], rows=6, cols=19, w=.008, bar_m="Steel#c9ccd0", frame=CH, fw=.022)
    c.lamp([(.56, .53), (.70, .55), (.83, .61)], [(.60, .60), (.72, .645), (.85, .715)], eyes=[(.66, .575, .026), (.75, .61, .026)], drl=([(.56, .518), (.70, .537), (.85, .60)], .014), house="PaintedMetal#3a4048")
    c.o += B.patch([(B.pf(.54), .22), (B.pf(.80), .25)], [(B.pf(.52), .30), (B.pf(.83), .36)], DK) + B.patch([(B.pf(-.5), .20), (B.pf(.5), .20)], [(B.pf(-.46), .27), (B.pf(.46), .27)], DK, .005, False) + B.strip([(B.pf(-.82), .19), (B.pf(0), .18), (B.pf(.82), .19)], .02, SEAL, .012, False)
    c.lamp([(.42, .74), (.65, .735), (.84, .73)], [(.42, .79), (.65, .80), (.84, .82)], "PaintedMetal#8c0f15*", at="r", drl=([(.42, .765), (.65, .768), (.84, .775)], .012))
    c.o += B.patch([(B.pr(-.66), .24), (B.pr(.66), .24)], [(B.pr(-.62), .38), (B.pr(.62), .38)], BK, .006, False) + two([geo.cylinder(.05, .1, (6, 8, 18, 36)[q], 0, 1, CH).rot("X", 90).move(.5, b - .14, .28)])
    c.plate(.55, front=False)
    c.wipers(L=.6)
    modern_cabin(c, "Leather#7a4a2a", -.65, 1.05, .22, (.16, .44), None, (-.60, .89))
    if q > 1:
        c.o += seat(q, 0, .72, .50, 1.1, "Leather#7a4a2a", False, .4)
    return c.out()


def roadster(q):
    f, b = -2.1, 2.1
    H = [(f, .56), (-1.85, .70), (-1.3, .82), (-.7, .855), (0, .85), (.7, .86), (1.4, .88), (1.9, .82), (b, .70)]
    side = [(0, .09), (.07, .04), (.22, .010), (.42, 0), (.62, .006), (.8, .025), (.92, .06), (1, .13)]
    c = Car(q, 4.2, 1.68, (-1.24, 1.20), .335, H, [(f, .28), (-1.5, .22), (1.4, .22), (b, .34)], (.42, .46, .84), (.44, .44, .82), side, [(0, .14), (.15, .02), (.4, 0), (.7, .06), (.9, .17), (1, .28)], [(0, .14), (.15, .03), (.4, 0), (.7, .04), (.9, .11), (1, .2)], crown=.09,
            hump=[(.62, .17, -1.22, .60, .085), (.62, .18, 1.15, .55, .07)], holes=[(.60, -.42, .72)], swell=[(-1.24, .45, .55, .32, .035), (1.2, .5, .55, .32, .05)])
    B = c.B
    c.o += B.arches()
    c.under(.22)
    c.seams([c.door(-.42, .48, .32, .10), [(f + .75, B.H(.55, f + .75) - .03), (-.62, c.belt(-.62) - .02)]])
    c.handle(.34, .74, CH, .12)
    # windscreen in a chrome frame
    P = [np.array((x, -.62 + .16 * (abs(x) / .62) ** 2, B.H(x, -.6) - .01)) for x in np.linspace(-.66, .66, (3, 5, 9, 25)[q])]
    T = [p + (-.07 * p[0] / .66, .20, 1.17 - p[2]) for p in P]
    if q > 1:
        c.panes.append(skin([[a, b_, d, e] for a, b_, d, e in zip(P, P[1:], T[1:], T)], "Glass", (0, -1, .4)))
    c.o += [bar(q, [tuple(p) for p in [P[0], *T, P[-1]]], .015, CH), bar(q, [tuple(p) for p in P], .012, CH)] + [bar(q, [(0, -.30, 1.10), (0, -.42, 1.16)], .006, BK)] + [bx(q, 0, -.30, 1.05, .2, .03, .06, CH, .01)]
    if q < 2:
        c.o.append(skin([[a, b_, d, e] for a, b_, d, e in zip(P, P[1:], T[1:], T)], "Glass", (0, -1, .4)))
    c.o += two([geo.sphere(.055, *((6, 4), (8, 5), (14, 9), (26, 16))[q], CH).move(.74, -.62, 1.0), bar(q, [(.72, -.60, .84), (.74, -.60, .98)], .009, CH)])
    # oval grille, round lamps in the wings, split bumper with overriders
    e = lambda a0, a1, n=11: [(.40 * math.cos(a), .475 + .095 * math.sin(a)) for a in np.linspace(a0, a1, n)]  # noqa: E731
    c.grille(e(math.pi + .12, 2 * math.pi - .12), e(math.pi - .12, .12), rows=5, cols=15, w=.007, bar_m="Steel#8d9094", frame=CH, fw=.022)
    c.o += B.round(.60, .66, .10, CH, LAMP, .07) + two([geo.sphere(.03, *((5, 3), (6, 4), (12, 7), (20, 12))[q], AMB).move(.64, B.at(B.pf(.64), .47)[1] - .012, .47)])
    for k, z in ((-1, .385), (1, .46)):
        P = [B.at(B.pf(x) if k < 0 else B.pr(x), z) + (0, .05 * k, 0) for x in np.linspace(.20 if k < 0 else 0, .78, (3, 4, 8, 20)[q])]
        P.append(B.at(B.ps(-1.72 if k < 0 else 1.72), z) + (.035, 0, 0))
        c.o += two([bar(q, [tuple(p) for p in P], .033, CH, (4, 5, 8, 14)[q])]) + two([bx(q, .26, P[0][1] + .015 * k, z - .09, .055, .07, .2, CH, .025)])
    c.o += B.patch([(B.pr(.52), .58), (B.pr(.66), .58)], [(B.pr(.52), .69), (B.pr(.66), .69)], RED, .012)
    c.plate(.55, front=False)
    tan = "Leather#b9743a"
    if q > 0:
        c.cabin(-.42, .72, .26, "Leather#1b1c1e", belt=.82) if q > 1 else c.o.append(bx(q, 0, .15, .5, 1.2, 1.1, .02, BK))
        q2 = max(q, 2)
        c.o += [bx(q2, 0, -.36, .66, 1.24, .22, .15, "Leather#1b1c1e", .04)] + steer_wheel(q2, -.32, -.08, .82, r=.175, m="Wood#8a5a30")
        for x in (-.32, .32):
            c.o += seat(q2, x, .22, .46, .48, tan)
        c.o += [bx(q2, 0, .80, .83, 1.16, .26, .10, "Fabric#17181a", .05)]
    return c.out()


def muscle(q):
    f, b = -2.48, 2.48
    H = [(f, .80), (-2.3, .87), (-1.6, .93), (-.9, .955), (0, .955), (1.2, .985), (2.0, .99), (b, .93)]
    side = [(0, .11), (.06, .05), (.2, .015), (.42, 0), (.58, .008), (.74, .004), (.88, .022), (.95, .05), (1, .11)]
    c = Car(q, 4.96, 1.92, (-1.48, 1.42), .345, H, [(f, .32), (-1.9, .23), (1.9, .23), (b, .34)], (.14, .16, .94), (.20, .24, .92), side, [(0, .14), (.12, .04), (.35, .02), (.55, .05), (.8, .02), (.93, .02), (1, .08)], [(0, .14), (.15, .04), (.5, .02), (.8, .0), (1, .07)], crown=.05,
            hump=[(.0, .36, -1.5, .7, .028)], holes=[(.72, -.55, 1.15)], swell=[(-1.48, .45, .55, .3, .03), (1.42, .75, .62, .3, .055)])
    B = c.B
    G = c.green((-.92, 2.08), (-.24, .86), (.78, .78, .62), (.57, .59, .54), [(-.3, 1.29), (.25, 1.33), (.9, 1.285)], [(0, 0), (.035, .05), (.47, .55), (.49, .575), (.70, .80), (1, 1)], "pgbgp", bow=(.16, .08, .06, .04), front=(.94, .03, .95), rear=(.86, .22, .93), crown=.045, bulge=.045)
    c.o += B.arches(.022, CH, .006)
    c.under(.23)
    c.seams([c.door(-.76, .62, .33, .06), [(f + .22, B.H(.8, f + .22) - .03), (-.84, c.belt(-.84) - .02)]], fuel=None)
    c.handle(.46, .82, CH)
    c.o += two([geo.sphere(.06, *((6, 4), (8, 5), (14, 9), (26, 16))[q], CH).scale(1.2, .6, .9).move(.92, -.62, 1.05), bar(q, [(.84, -.60, .93), (.92, -.60, 1.03)], .01, CH)])
    c.o += G.trim(.02, .74, .04, .008) + G.trim(.04, .9, .94, .008)
    # two black stripes over bonnet, roof and boot
    top = lambda x, y: B.H(x, y) + (.004 if q > 1 else .012)  # noqa: E731
    n = (2, 3, 10, 30)[q]
    for y0, y1 in ((f + .20, -.98), (2.12, b - .12)):
        for s in (-1, 1):
            Y = np.linspace(y0, y1, n + 1)
            c.o.append(skin([[(s * x0, a, top(x0, a)), (s * x1, a, top(x1, a)), (s * x1, b_, top(x1, b_)), (s * x0, b_, top(x0, b_))] for a, b_ in zip(Y, Y[1:]) for x0, x1 in ((.09, .23), (.23, .38))], SEAL, (0, 0, 1)))
    c.grille([(-.50, .60), (0, .60), (.50, .60)], [(-.50, .80), (0, .80), (.50, .80)], rows=7, w=.008, bar_m="Steel#7c7f83", frame=CH, fw=.012)
    c.o += B.patch([(B.pf(.50), .60), (B.pf(.87), .60)], [(B.pf(.50), .80), (B.pf(.87), .80)], "PaintedMetal#23262a", .004)
    for x in (.595, .775):
        c.o += B.round(x, .70, .072, CH, LAMP, .03)
    # chrome bumpers
    for k, z in ((-1, .47), (1, .52)):
        P = [B.at(B.pf(x) if k < 0 else B.pr(x), z) + (0, .07 * k, 0) for x in np.linspace(-.86, .86, (3, 5, 11, 31)[q])]
        E = [B.at(B.ps(k * 2.12), z) + (.03, 0, 0)]
        P = [E[0] * (-1, 1, 1), *P, E[0]]
        sec = [(-.015, -.075), (.02, -.05), (.03, 0), (.02, .06), (-.015, .075)] if q > 1 else [(-.015, -.07), (.025, 0), (-.015, .07)]
        c.o.append(geo.sweep([tuple(p) for p in P], section=[(-k * -a * 1.0, z_) for a, z_ in sec] if False else [(z_, a) for a, z_ in sec], mat=CH))
    c.o += B.patch([(B.pf(.58), .38), (B.pf(.74), .38)], [(B.pf(.58), .43), (B.pf(.74), .43)], AMB, .02) + B.patch([(B.pr(.35), .66), (B.pr(.84), .66)], [(B.pr(.35), .77), (B.pr(.84), .77)], RED, .01) + B.strip([(B.pr(-.86), .64), (B.pr(.86), .64)], .012, CH, .01, False)
    c.o += two([geo.cylinder(.035, .3, (5, 6, 12, 24)[q], 0, 1, CH).rot("X", 90).move(.45, b - .16, .27)])
    c.plate(.36, rear=False)
    c.plate(.40, front=False)
    c.wipers(L=.6)
    modern_cabin(c, "Leather#161719", -.55, 1.15, .28, (.10, .50), None, (-.52, .94))
    if q > 1:
        c.o += seat(q, 0, .80, .54, 1.2, "Leather#161719", False, .4)
    return c.out()


def suv(q):
    f, b = -2.45, 2.45
    H = [(f, .92), (-2.2, 1.02), (-1.5, 1.10), (-1.0, 1.13), (.6, 1.14), (1.8, 1.18), (b, 1.16)]
    c = Car(q, 4.9, 1.98, (-1.46, 1.42), .395, H, [(f, .32), (-1.8, .27), (1.8, .27), (b, .36)], (.30, .30, .90), (.22, .26, .91), SIDE, FRONT, REAR, crown=.055, ra=.445, holes=[(.78, -.80, 2.05)], swell=[(-1.46, .5, .6, .3, .03), (1.42, .55, .62, .3, .035)])
    B = c.B
    G = c.green((-1.16, 2.32), (-.42, 1.80), (.84, .86, .80), (.64, .67, .62), [(-.42, 1.62), (.3, 1.68), (1.2, 1.67), (1.85, 1.61)], [(0, 0), (.03, .045), (.34, .355), (.365, .38), (.61, .64), (.632, .662), (.90, .95), (1, 1)], "pgbgbgp", front=(.94, .03, .95), rear=(.9, .12, .92))
    c.o += B.arches(.035, BK, .010)
    c.under(.28)
    c.seams([c.door(-.96, .18, .42), c.door(.19, 1.08, .42), [(f + .5, B.H(.8, f + .5) - .05), (-1.0, c.belt(-1.0) - .02)]], fuel=(1.62, .96))
    for y in (.02, .96):
        c.handle(y, .95)
    c.mirror(-.82, 1.12, size=(.23, .11, .15))
    c.o += G.trim(.02, .955, .05) + G.trim(.04, .96, .94, .010) + B.strip([(B.ps(-.98), .36), (B.ps(.94), .36)], .02, CH, .012) + B.strip([(B.ps(-1.0), .31), (B.ps(.96), .31)], .07, BK, .008)
    c.o += two([bar(q, [(.61, -.2, 1.65), (.61, -.02, 1.735), (.61, 1.35, 1.728), (.585, 1.70, 1.635)], .017, CH, soft=.08)])
    c.grille([(-.50, .56), (0, .545), (.50, .56)], [(-.62, .83), (0, .86), (.62, .83)], rows=5, w=.022, frame=CH, fw=.02)
    c.lamp([(.62, .75), (.76, .76), (.885, .80)], [(.64, .85), (.77, .87), (.89, .90)], eyes=[(.70, .80, .026), (.78, .81, .026), (.845, .83, .022)], drl=([(.62, .863), (.77, .883), (.895, .912)], .013))
    c.grille([(-.58, .40), (0, .39), (.58, .40)], [(-.50, .49), (0, .485), (.50, .49)], rows=3, bar_m=BK)
    c.o += B.patch([(B.pf(.62), .43), (B.pf(.82), .45)], [(B.pf(.64), .56), (B.pf(.85), .62)], DK) + B.strip([(B.pf(.60), .415), (B.pf(.83), .435), (B.pf(.87), .60)], .016, CH, .012) + B.strip([(B.pf(-.74), .345), (B.pf(0), .335), (B.pf(.74), .345)], .035, "Steel#b9bcc0", .014, False)
    c.lamp([(.50, .92), (.72, .91), (.89, .90)], [(.50, 1.02), (.72, 1.035), (.89, 1.05)], "PaintedMetal#8c0f15*", at="r", drl=([(.05, .97), (.5, .975), (.89, .985)], .014))
    c.o += B.patch([(B.pr(-.74), .36), (B.pr(.74), .36)], [(B.pr(-.68), .54), (B.pr(.68), .54)], BK, .006, False) + [bx(q, 0, 1.93, 1.612, 1.18, .16, .02, PT, .008, 8)]
    c.plate(.46, rear=False)
    c.plate(.74, front=False)
    c.wipers()
    modern_cabin(c, "Leather#cbb694", -.95, 2.05, .40, (-.02, .76), (.92, .79), (-.86, 1.13))
    return c.out()


def bed(c, x, y0, y1, z, m, rail=True):
    """Load bed: liner inside the opening of the body."""
    q = c.q
    zt = c.B.H(x, (y0 + y1) / 2)
    if q < 1:
        c.o.append(bx(q, 0, (y0 + y1) / 2, z, x * 2, y1 - y0, .04, m))
        return
    c.o += [bx(q, 0, (y0 + y1) / 2, z - .04, x * 2 + .04, y1 - y0 + .04, .04, m), bx(q, 0, y0 - .02, z, x * 2 + .08, .04, zt - z + .01, m), bx(q, 0, y1 + .02, z, x * 2 + .08, .04, zt - z - .01, m)] + two([bx(q, x + .02, (y0 + y1) / 2, z, .04, y1 - y0, zt - z, m)])
    c.o += [bx(q, (i - 4) * x * .22, (y0 + y1) / 2, z, x * .10, y1 - y0 - .04, .014, m, .004) for i in range(9)] if q > 1 else []
    c.o += two([bx(q, x - .16, c.ax[1], z, .30, .62, .16, m, .05)])


def pickup(q):
    f, b = -2.72, 2.72
    H = [(f, 1.04), (-2.5, 1.10), (-1.9, 1.19), (-1.3, 1.225), (.8, 1.22), (.95, 1.24), (b, 1.26)]
    side = [(0, .09), (.05, .04), (.16, .015), (.3, .035), (.5, .025), (.68, 0), (.84, .008), (.94, .03), (1, .085)]
    c = Car(q, 5.44, 1.98, (-1.62, 1.60), .43, H, [(f, .50), (-2.1, .44), (2.0, .44), (b, .56)], (.26, .26, .92), (.10, .14, .96), side, [(0, .12), (.14, .02), (.35, 0), (.7, .03), (.9, .07), (1, .17)], [(0, .1), (.15, .03), (.5, .015), (.9, .01), (1, .05)], crown=[(f, .05), (.7, .05), (.95, .015), (b, .015)], ra=.50,
            hump=[(.0, .5, -1.9, .5, .02)], holes=[(.76, -.95, .66), (.77, .98, 2.53)], swell=[(-1.62, .5, .55, .3, .03), (1.6, .55, .55, .3, .03)])
    B = c.B
    G = c.green((-1.36, .86), (-.68, .52), (.83, .85, .83), (.66, .68, .66), [(-.7, 1.79), (-.1, 1.84), (.55, 1.80)], [(0, 0), (.045, .06), (.44, .42), (.475, .46), (.90, .90), (1, 1)], "pgbgp", bow=(.16, .08, .05, .04), front=(.94, .03, .95), rear=(.86, .12, .88), crown=.05)
    c.o += B.arches(.085, BK, .030)
    c.under(.46)
    c.seams([c.door(-1.10, -.10, .56), c.door(-.09, .74, .56), [(.90, 1.20), (.90, .58)], [(f + .42, B.H(.8, f + .42) - .05), (-1.2, c.belt(-1.2) - .02)]], w=.009, fuel=None)
    for y in (-.25, .60):
        c.handle(y, 1.03)
    c.mirror(-.98, 1.22, size=(.25, .13, .19))
    c.o += B.strip([(B.ps(-1.15), .50), (B.ps(1.0), .50)], .10, BK, .012)[:0] + two([bx(q, 1.03, .02, .42, .17, 1.92, .05, BK, .02)]) + (two([bx(q, 1.03, -.8 + .2 * i, .468, .13, .11, .012, "Plastic#2b2e31", .004) for i in range(9)] + [bx(q, .92, y, .44, .2, .07, .05, BK) for y in (-.7, .0, .7)]) if q > 1 else [])
    c.grille([(-.60, .76), (0, .75), (.60, .76)], [(-.64, .95), (0, .97), (.64, .95)], mesh=22, bar_m="Plastic#25272b", frame=BK, fw=.045)
    c.lamp([(.66, .78), (.80, .79), (.915, .82)], [(.67, .94), (.80, .955), (.92, .965)], eyes=[(.74, .87, .034), (.82, .875, .034)], drl=([(.90, .955), (.68, .945), (.665, .79), (.80, .795), (.915, .825)], .018))
    c.o += B.patch([(B.pf(-.62), .56), (B.pf(.62), .56)], [(B.pf(-.56), .70), (B.pf(.56), .70)], BK, .006, False) + B.patch([(B.pf(-.40), .59), (B.pf(.40), .59)], [(B.pf(-.38), .68), (B.pf(.38), .68)], DK, .012, False)
    c.o += B.strip([(B.pf(-.76), .54), (B.pf(-.5), .515), (B.pf(0), .51), (B.pf(.5), .515), (B.pf(.76), .54)], .085, "Steel#c6c9cc", .035, False) + B.patch([(B.pf(.70), .60), (B.pf(.88), .62)], [(B.pf(.72), .71), (B.pf(.90), .72)], BK) + two([geo.cylinder(.035, .02, (5, 8, 16, 32)[q], 0, 1, LAMP).rot("X", 90).move(.80, B.at(B.pf(.80), .66)[1] - .004, .66)])
    bed(c, .77, .98, 2.53, .78, BK)
    c.o += two([bx(q, .86, 1.80, 1.235, .15, 1.72, .03, BK, .012)]) + [bx(q, 0, 2.60, 1.245, 1.62, .13, .03, BK, .012)]
    c.lamp([(.82, .88), (.94, .88)], [(.82, 1.16), (.94, 1.16)], "PaintedMetal#a01218*", at="r")
    c.o += B.strip([(B.pr(-.78), .74), (B.pr(.78), .74)], .006, SEAL, .002, False) + [bx(q, 0, b + .02, .52, 1.7, .16, .15, BK, .03), bx(q, 0, b - .0, 1.02, .28, .03, .06, BK, .01), bx(q, 0, .1, 1.865, .04, .14, .055, SEAL, .015)]
    c.plate(.63, rear=False)
    c.plate(.60, front=False, dy=.13)
    c.wipers(L=.62)
    modern_cabin(c, "Leather#1b1c1f", -1.12, .68, .52, (-.32, .86), (.38, .88), (-1.02, 1.22))
    return c.out()


def offroad(q):
    f, b = -1.92, 1.92
    H = [(f, 1.13), (-1.7, 1.14), (-.9, 1.16), (-.6, 1.18), (.3, 1.18), (1.0, 1.18), (b, 1.18)]
    side = [(0, .03), (.08, .012), (.3, .0), (.6, 0), (.82, .004), (.95, .012), (1, .03)]
    fl = [(0, .03), (.2, .0), (.8, 0), (.95, .01), (1, .035)]
    c = Car(q, 3.84, 1.66, (-1.18, 1.16), .42, H, [(f, .60), (-1.6, .55), (1.6, .55), (b, .60)], (.02, .05, .99), (.02, .05, .99), side, fl, fl, crown=.02, ra=.50, holes=[(.72, -.55, 1.80)])
    B = c.B
    blk = "PaintedMetal#16181a"
    G = c.green((-.66, .42), (-.40, .36), (.78, .78, .78), (.69, .70, .70), [(-.4, 1.82), (.4, 1.83)], [(0, 0), (.07, .09), (.86, .86), (1, 1)], "pgp", bow=(.03, .03, .01, .01), front=(.92, .07, .93), rear=(.86, .1, .9), crown=.03, bulge=.008)
    # wide black arches, box section
    for a in B.arch:
        P = B.arc(a, a[2] + .01)
        if q:
            E = [B.at(*p) for p in P]
            c.o += two([skin([[e0, e1, e1 + (.13, 0, -.015), e0 + (.13, 0, -.015)] for e0, e1 in zip(E, E[1:])], BK, lambda p, a=a: (0, p[1] - a[0], p[2] - a[1])),
                        skin([[e0 + (.13, 0, -.015), e1 + (.13, 0, -.015), (e1[0] + .13, *(np.array(a[:2]) + (e1[1:] - a[:2]) * .88)), (e0[0] + .13, *(np.array(a[:2]) + (e0[1:] - a[:2]) * .88))] for e0, e1 in zip(E, E[1:])], BK, (1, 0, 0))])
    c.o += B.arches(0)
    c.under(.56, .7)
    c.seams([c.door(-.56, .36, .62, .05), [(-.72, 1.15), (-.72, .98)]], w=.009)
    c.handle(.24, .98, blk, .12)
    c.mirror(-.52, 1.18, blk, size=(.17, .07, .24), stalk=.12)
    # face: slatted grille, round lamps, winch bumper
    y = f - .01
    c.grille([(-.42, .74), (.42, .74)], [(-.42, 1.06), (.42, 1.06)], rows=6, w=.034, bar_m="PaintedMetal#3a3d41", frame=blk, fw=.03)
    c.o += B.patch([(B.pf(.45), .72), (B.pf(.80), .72)], [(B.pf(.45), 1.09), (B.pf(.80), 1.09)], blk, .010) + B.round(.61, .93, .095, CH, LAMP, .05) + two([geo.cylinder(.030, .035, (5, 7, 14, 28)[q], 0, 1, AMB if z < .9 else LAMP).rot("X", 90).move(.755, y - .004, z) for z in (.80, 1.02)])
    c.o += [bx(q, 0, f - .15, .52, 1.72, .20, .17, blk, .02)] + two([bx(q, .42, f - .27, .53, .05, .08, .16, blk, .01), bx(q, .78, f - .27, .56, .10, .06, .07, blk, .01)]) + two([geo.lathe([(.022, -.01), (.04, -.01), (.04, .01), (.022, .01)], (0, 6, 12, 24)[q], "PaintedMetal#b3261e", True).rot("Y", 90).move(.42, f - .33, .60)] if q > 1 else [])
    c.o += two([bx(q, .87, 0, .50, .12, 1.32, .05, blk, .02)]) + [bx(q, 0, b + .08, .56, 1.6, .14, .14, blk, .02)]
    # outside roll cage, roof rack, spare wheel
    R = .024
    Z = 1.93
    cage = [bar(q, [(.82, -.74, 1.15), (.80, -.50, Z), (.80, 1.02, Z), (.82, 1.42, 1.18)], R, blk, soft=.14), bar(q, [(.80, .40, Z), (.82, .44, 1.18)], R, blk), bar(q, [(.82, .48, 1.30), (.82, 1.36, 1.30)], R * .9, blk)]
    c.o += two(cage) + [bar(q, [(-.80, y_, Z), (.80, y_, Z)], R, blk) for y_ in (-.48, .40, 1.0)]
    for z in (2.00, 2.09):
        c.o.append(bar(q, [(-.62, -.42, z), (.62, -.42, z), (.62, .98, z), (-.62, .98, z), (-.62, -.42, z)], .013, blk))
    if q:
        c.o += [bar(q, [(-.62, -.42 + .14 * i, 2.0), (.62, -.42 + .14 * i, 2.0)], .010, blk) for i in range(0, 11, 1 if q > 1 else 3)] + [bar(q, [(x, y_, 1.93), (x, y_, 2.09)], .012, blk) for x in (-.62, 0, .62) for y_ in (-.42, .28, .98) if x or y_ != .28]
        c.o += [g.rot("Z", 90).move(0, b + .13, 1.24) for g in wheel(q, .42, .26, .56, "split", 8, "PaintedMetal#1b1d20", knobs=26)]
        c.o += two([bx(q, .72, b + .01, .84, .10, .03, .2, blk, .01), geo.cylinder(.035, .03, (5, 6, 14, 28)[q], 0, 1, RED).rot("X", -90).move(.72, b + .02, 1.0), geo.cylinder(.035, .03, (5, 6, 14, 28)[q], 0, 1, AMB).rot("X", -90).move(.72, b + .02, .90)])
    c.o += B.round(0, .9, .01)[:0] + [bx(q, 0, f + .85, 1.17, 1.2, .02, .012, SEAL)]
    c.wipers(L=.5, x=(.08, -.55), v=.08)
    c.cabin(-.55, 1.80, .66, card=PT)
    c.dash(-.46, 1.17, d=.25)
    if q > 1:
        for x in (-.36, .36):
            c.o += seat(q, x, .12, .92, .48, "Leather#2a2b2d")
        c.o += two([bx(q, .52, 1.15, .66, .34, .95, .26, "Leather#2a2b2d", .04)])
    return c.out()


def panelvan(q):
    f, b = -2.72, 2.72
    H = [(f, 1.06), (-2.45, 1.18), (-2.0, 1.33), (-1.7, 1.38), (0, 1.38), (b, 1.38)]
    side = [(0, .05), (.05, .02), (.2, 0), (.5, .008), (.75, 0), (.92, .008), (1, .03)]
    c = Car(q, 5.44, 2.06, (-1.78, 1.62), .36, H, [(f, .30), (-2.2, .26), (2.2, .28), (b, .36)], (.32, .30, .90), (.05, .12, .975), side, [(0, .10), (.1, .02), (.3, 0), (.6, .03), (.85, .10), (1, .24)], [(0, .04), (.1, .0), (1, .0)], crown=.03, holes=[(.90, -1.75, -.62)], ra=.42)
    B = c.B
    G = c.green((-2.06, 2.70), (-1.18, 2.62), (.95, .99, .99), (.80, .84, .84), [(-1.2, 2.34), (-.7, 2.42), (2.6, 2.42)], [(0, 0), (.075, .03), (.24, .135), (.262, .155), (.50, .50), (1, 1)], "pgppp", bow=(.24, .12, .02, .02), front=(.96, .03, .84), rear=(.5, .25, .6, "p", "p"), crown=.10, bulge=.05, v=(.04, .60), sink=.03)
    c.o += B.arches(.03, BK, .008)
    c.under(.28)
    c.seams([c.door(-1.36, -.42, .40), [(-.40, 1.33), (-.40, .40), (.62, .40), (.62, 1.33)], [(.64, 1.33), (.64, .42)]])
    E = lambda t, v: G.pt("s", t, v) + (.003, 0, 0)  # noqa: E731
    if q > 1:                                                    # pressed panels and door joints continue above the belt
        for t in (.268, .49, .74, .985):
            P = [E(t - (.10 * v if t < .3 else 0), v) for v in np.linspace(.02, .93, 8 if q == 2 else 24)]
            c.o += two([skin([[a, b_, b_ + (0, .008, 0), a + (0, .008, 0)] for a, b_ in zip(P, P[1:])], SEAL, (1, 0, 0))])
        for t0, t1 in ((.285, .475), (.51, .725), (.755, .97)):
            P = [E(t, v) for t, v in [(t0 + .01, .08), (t0, .16), (t0, .72), (t0 + .01, .80), (t1 - .01, .80), (t1, .72), (t1, .16), (t1 - .01, .08), (t0 + .01, .08)]]
            c.o += two([bar(q, [tuple(p) for p in P], .007, WHITE, 5 if q == 2 else 8)])
    c.handle(-.56, 1.14, BK)
    c.handle(-.25, 1.14, BK)
    c.mirror(-1.42, 1.36, BK, size=(.22, .13, .34), stalk=.10)
    # black lower face
    c.o += B.patch([(-B.ps(-2.26), .32), (B.pf(0), .30), (B.ps(-2.26), .32)], [(-B.ps(-2.26), .72), (B.pf(-.62), .62), (B.pf(0), .62), (B.pf(.62), .62), (B.ps(-2.26), .72)], BK, .008, False)
    c.grille([(-.56, .66), (0, .65), (.56, .66)], [(-.70, .90), (0, .94), (.70, .90)], rows=5, w=.018, bar_m="Plastic#4a4e53", frame=BK, fw=.03)
    c.grille([(-.60, .38), (0, .37), (.60, .38)], [(-.56, .54), (0, .54), (.56, .54)], rows=3, w=.014, bar_m="Plastic#33363a", off=.012)
    c.lamp([(.64, .80), (.80, .79), (.93, .84)], [(.70, .96), (.82, 1.03), (.945, 1.07)], eyes=[(.75, .89, .04), (.86, .93, .036)], house="PaintedMetal#8f979e")
    c.o += B.strip([(B.ps(-1.32), .46), (B.ps(1.18), .46)], .13, BK, .012) + B.strip([(B.ps(2.08), .46), (B.ps(2.66), .46)], .13, BK, .012) + [g for y in (-1.25, .1, 1.05, 2.15) for g in B.strip([(B.ps(y - .04), .47), (B.ps(y + .04), .47)], .05, AMB, .018)]
    yb = b + .005
    c.o += [bx(q, 0, yb - .006, .5, .01, .012, 1.86, SEAL), bx(q, 0, yb - .006, .52, 1.8, .012, .01, SEAL)] + two([bx(q, .955, yb - .01, .95, .09, .04, .55, RED, .01), bx(q, .955, yb - .01, .86, .09, .04, .09, AMB, .01), bx(q, .05, yb + .01, 1.05, .03, .03, .22, BK, .008)] + [bx(q, .97, yb, z, .05, .04, .10, BK, .01) for z in (.62, 1.6, 2.1)]) + [bx(q, 0, b + .03, .32, 1.96, .14, .20, BK, .03)]
    c.o.append(bar(q, [(0, -1.0, 2.50), (0, -.82, 2.80)], .006, RB))
    c.plate(.58, rear=False, dy=.03)
    c.plate(.70, front=False, dy=.02)
    c.wipers(L=.72, x=(.05, -.74))
    c.cabin(-1.72, -.60, .52, belt=1.32)
    c.dash(-1.62, 1.36, d=.36, x=-.46, r=.20)
    if q > 1:
        for x in (-.46, .46):
            c.o += seat(q, x, -.92, .88, .54, "Fabric#2c2e31")
        c.o.append(bx(q, 0, -.55, .5, 1.52, .03, 1.84, "Plastic#6d7074"))
    return c.out()


def camper(q):
    f, b = -2.22, 2.22
    cream = "PaintedMetal#efe6cf"
    H = [(f, 1.16), (-1.9, 1.19), (0, 1.20), (b, 1.20)]
    side = [(0, .09), (.06, .035), (.2, .005), (.45, 0), (.7, .004), (.9, .014), (1, .03)]
    c = Car(q, 4.44, 1.76, (-1.22, 1.20), .335, H, [(f, .36), (-1.7, .28), (1.7, .28), (b, .38)], (.30, .42, .86), (.16, .28, .92), side, [(0, .14), (.12, .03), (.4, 0), (.75, .01), (1, .05)], [(0, .14), (.12, .03), (.4, 0), (.75, .01), (1, .04)], crown=.012, ra=.40, holes=[(.74, -1.62, 1.6)])
    B = c.B
    G = c.green((-2.12, 2.14), (-1.80, 1.98), (.75, .845, .80), (.62, .72, .68), [(-1.8, 1.80), (-1.3, 1.85), (1.9, 1.85)], [(0, 0), (.03, .035), (.285, .29), (.33, .335), (.60, .605), (.645, .65), (.90, .905), (1, 1)], "pgpgpgp", bow=(.30, .26, .16, .12), front=(.95, .08, .90), rear=(.7, .2, .82), crown=.09, bulge=.03, v=(.12, .86), paint=cream)
    c.o += B.arches(.02)
    c.under(.28)
    c.seams([c.door(-1.62, -.78, .40, .10), c.door(-.66, .42, .36, .08)], fuel=None)
    for y in (-.90, -.56):
        c.handle(y, .98, CH, .13)
    # cream belt band, dipping in front
    c.o += B.strip([(B.ps(-1.9), 1.165), (B.ps(2.0), 1.165)], .07, cream, .006) + B.strip([(B.pf(-.86), 1.12), (B.pf(-.4), 1.12), (B.pf(0), 1.12), (B.pf(.4), 1.12), (B.pf(.86), 1.12)], .05, cream, .006, False)
    c.o += B.round(.60, .80, .105, CH, LAMP, .06) + B.patch([(B.pf(.50), .545), (B.pf(.72), .545)], [(B.pf(.50), .605), (B.pf(.72), .605)], AMB, .014)
    c.grille([(-.36, .985), (.36, .985)], [(-.36, 1.065), (.36, 1.065)], cols=22, w=.010, bar_m=CH, frame=CH, fw=.012)
    for k, z in ((-1, .44), (1, .45)):
        P = [B.at(B.pf(x) if k < 0 else B.pr(x), z) + (0, .08 * k, 0) for x in np.linspace(-.80, .80, (3, 5, 11, 31)[q])]
        E = B.at(B.ps(k * 1.85), z) + (.045, 0, 0)
        c.o.append(geo.sweep([tuple(p) for p in [E * (-1, 1, 1), *P, E]], section=[(-.075, -.012), (-.05, .02), (.05, .02), (.075, -.012)], mat=cream))
        c.o += two([bx(q, .42, P[len(P) // 2][1] + (.03 * k), z - .13, .07, .09, .27, cream, .03)])
    c.o += B.patch([(B.pr(.62), .66), (B.pr(.76), .66)], [(B.pr(.62), .90), (B.pr(.76), .90)], RED, .015) + B.strip([(B.pr(-.6), .58), (B.pr(-.6), 1.02), (B.pr(.6), 1.02), (B.pr(.6), .58), (B.pr(-.6), .58)], .008, SEAL, .002, False)
    c.o += two([geo.cylinder(.085, .03, (6, 10, 20, 40)[q], .008 if q > 1 else 0, 1, CH).rot("X", 90).move(1.02, -1.62, 1.33), bar(q, [(.80, -1.58, 1.22), (.92, -1.62, 1.30), (1.02, -1.61, 1.33)], .010, CH)])
    if q > 1:                                                    # air slots at the back, curtains
        c.o += two([bx(q, .795 - .003 * i, 1.62 + .055 * i, 1.38 + .0 * i, .02, .022, .30, SEAL, .005) for i in range(6)])
        for t0, t1 in ((.36, .42), (.535, .60), (.68, .74), (.84, .90)):
            P = [[G.pt("s", t, v) - (.045 + .012 * math.sin(i * 1.57), 0, 0) for v in (.13, .85)] for i, t in enumerate(np.linspace(t0, t1, 9))]
            c.o += two([skin([[a[0], b_[0], b_[1], a[1]] for a, b_ in zip(P, P[1:])], "Fabric#e5cfa4", (1, 0, 0), 70)])
    # pop-up roof: hinged at the back, canvas sides
    y0, y1 = -1.35, 1.45
    lid = [[(k * .60, y, 1.955 + (y1 - y) * (.17 if True else 0) * 1.0 + (.05 if abs(k) < .9 else 0) + .02) for k in (-1, -.85, 0, .85, 1)] for y in np.linspace(y1, y0, 5)]
    lid = [[(x, y, 1.98 + (y - y0) / (y1 - y0) * .42 + (.05 if abs(x) < .55 else 0)) for x, _, _ in r] for r, y in zip(lid, np.linspace(y0, y1, 5))]
    rg = [[(x, y, z) for x, _, z in r] + [(.60, y, r[-1][2] - .07), (-.60, y, r[0][2] - .07)] for r, y in zip(lid, np.linspace(y0 - .1, y1 + .1, 5))]
    c.o.append(geo.loft(rg, cream, bevel=.03 if q > 1 else 0))
    zl = lambda y: 1.91 + (y - y0) / (y1 - y0) * .42  # noqa: E731
    cv = "Fabric#c9a873"
    for s in (-1, 1):
        c.o.append(skin([[(s * .55, y0, 1.88), (s * .55, y1 - .1, 1.90), (s * .55, y1, zl(y1)), (s * .55, y0, zl(y0))]], cv, (s, 0, 0)))
        if q > 1:
            c.o += [skin([[(s * .556, .35, 1.98), (s * .556, 1.22, 1.98), (s * .556, 1.22, 2.18), (s * .556, .95, 2.17), (s * .556, .6, 2.12)]], "Fabric#5a5348", (s, 0, 0)), bar(q, [(s * .57, -.2, 1.90), (s * .57, .25, 2.10)], .014, BK)]
    c.o.append(skin([[(-.55, y1 - .1, 1.90), (.55, y1 - .1, 1.90), (.55, y1, zl(y1)), (-.55, y1, zl(y1))]], cv, (0, 1, 0)))
    c.plate(.62, front=False)
    c.wipers(L=.5, x=(.06, -.58), v=.09)
    c.cabin(-1.62, 1.6, .46, "PaintedWood#b99a6a", belt=1.18)
    c.dash(-1.72, 1.19, PT, d=.2, x=-.42, r=.21, wy=-1.42, wz=1.12, w=1.4)
    if q > 1:
        tan = "Fabric#c8ad7f"
        for x in (-.42, .42):
            c.o += seat(q, x, -.98, .86, .52, "Leather#3a3530")
        c.o += seat(q, 0, 1.05, .80, 1.4, tan, False, .5) + [bx(q, .56, .15, .46, .42, 1.0, .72, "PaintedWood#b99a6a", .02)]
    return c.out()


# ---------------------------------------------------------------- working vehicles
def old_pickup(q, songthaew=True):
    """Small red pick-up of the 1980s with the passenger canopy of a Thai songthaew."""
    f, b = -2.45, 2.45
    H = [(f, .93), (-2.25, .95), (-1.5, .985), (-1.05, 1.01), (.2, 1.02), (.35, 1.02), (b, 1.02)]
    side = [(0, .06), (.05, .03), (.2, .008), (.45, .0), (.66, .008), (.72, .0), (.88, .008), (.95, .02), (1, .05)]
    c = Car(q, 4.9, 1.70, (-1.55, 1.35), .335, H, [(f, .40), (-1.9, .34), (1.9, .34), (b, .42)], (.06, .10, .97), (.03, .06, .98), side, [(0, .10), (.2, .03), (.4, .02), (.8, .01), (.95, .02), (1, .06)], [(0, .06), (.2, .02), (1, .02)], crown=[(f, .035), (.2, .035), (.4, .01), (b, .01)], ra=.40,
            holes=[(.68, -.80, .12), (.72, .36, 2.52)])
    B = c.B
    G = c.green((-1.22, .26), (-.62, .10), (.74, .76, .75), (.60, .62, .61), [(-.65, 1.50), (-.2, 1.53), (.12, 1.51)], [(0, 0), (.06, .07), (.80, .84), (1, 1)], "pgp", bow=(.10, .06, .02, .02), front=(.94, .04, .94), rear=(.84, .15, .86), crown=.035, bulge=.015)
    c.o += B.arches(.02)
    c.under(.36)
    c.seams([c.door(-1.04, .10, .42, .06), [(.30, .98), (.30, .42)], [(f + .10, B.H(.7, f + .1) - .03), (-1.1, c.belt(-1.1) - .02)]])
    c.handle(-.04, .87, BK, .14)
    c.mirror(-.86, 1.02, BK, size=(.15, .08, .12))
    c.grille([(-.47, .67), (.47, .67)], [(-.47, .85), (.47, .85)], rows=5, w=.010, bar_m="Plastic#5a5e63", frame=CH, fw=.012)
    c.o += B.patch([(B.pf(.49), .675), (B.pf(.70), .675)], [(B.pf(.49), .845), (B.pf(.70), .845)], "PaintedMetal#cfd6da*", .010) + B.strip([(B.pf(.49), .665), (B.pf(.72), .665), (B.pf(.72), .855), (B.pf(.49), .855), (B.pf(.49), .665)], .012, CH, .014) + B.patch([(B.pf(.735), .68), (B.pf(.80), .68)], [(B.pf(.735), .84), (B.pf(.80), .84)], AMB, .012)
    c.o += [bx(q, 0, f - .07, .47, 1.68, .12, .15, CH, .02)] + two([bx(q, .81, f + .12, .47, .05, .40, .15, CH, .015), bx(q, .56, f - .135, .515, .16, .02, .05, AMB, .005)]) + [bx(q, 0, f - .06, .36, 1.4, .06, .10, BK)]
    c.plate(.55, rear=False, dy=.145)
    c.wipers(L=.5, x=(.05, -.58))
    c.cabin(-.80, .10, .46, belt=.99)
    c.dash(-.80, 1.01, d=.28, r=.19)
    if q > 1:
        c.o += seat(q, 0, -.22, .72, 1.3, "Fabric#3a3c40", False, .5)
    bed(c, .72, .36, 2.50, .62, "Steel#a9acb0")
    if songthaew:
        zr = 2.06
        o = two([bar(q, [(.80, y, 1.0), (.80, y, zr)], .018, "Steel#d5d7da") for y in (.36, .95, 1.55, 2.12, 2.46)] + [bar(q, [(.80, .34, z), (.80, 2.48, z)], r_, m) for z, r_, m in ((1.20, .012, "Steel#d5d7da"), (1.46, .012, "Steel#d5d7da"))])
        o += two([bx(q, .80, 1.40, 1.33, .03, 2.12, .09, PT, .01), bx(q, .80, 1.40, 1.02, .035, 2.14, .05, "Steel#d5d7da", .01)])
        # roof: forehead over the cab, rounded edges
        R = []
        for y, hw, z, h in ((-1.02, .66, 1.75, .06), (-.98, .76, 1.70, .17), (-.55, .83, 1.70, .30), (.3, .85, 1.90, .19), (1.4, .85, 1.92, .185), (2.42, .85, 1.92, .17), (2.50, .82, 1.95, .11)):
            R.append([(x, y, zz) for x, _, zz in geo.superellipse(0, z + h / 2 + .10, hw * 2, h, 5, (10, 14, 24, 48)[q])])
        o.append(geo.loft(R, PT))
        o += [bx(q, 0, -.25, 1.50, 1.56, 1.1, .34, PT, .03), bx(q, 0, .325, 1.0, 1.6, .05, .92, PT, .01)] + two([bx(q, .80, -.25, 1.52, .02, .9, .02, "Steel")])
        o += [bx(q, 0, -1.005, 1.835, .66, .03, .10, DK, .01, 14), *[bx(q, x, -.55, 2.115, .07, .06, .05, AMB, .02) for x in (-.55, 0, .55)]]
        # luggage rail
        for z in (2.21, 2.30):
            o.append(bar(q, [(-.66, .10, z), (.66, .10, z), (.66, 2.1, z), (-.66, 2.1, z), (-.66, .10, z)], .013, "Steel#d5d7da", soft=.08))
        o += [bar(q, [(x, y, 2.10), (x, y, 2.30)], .011, "Steel#d5d7da") for x in (-.66, .66) for y in (.15, .8, 1.45, 2.05)]
        # benches along the sides, step and grab bars at the back
        o += two([bx(q, .55, 1.42, 1.0, .34, 2.1, .08, "Leather#7a2320", .03), bx(q, .74, 1.42, 1.12, .06, 2.1, .30, "Leather#7a2320", .02), bar(q, [(.42, 1.42, .64), (.42, 1.42, 1.0)], .02, "Steel")])
        o += two([bar(q, [(.72, 2.48, .55), (.72, 2.80, .55), (.72, 2.80, 1.30), (.76, 2.48, 1.36)], .016, "Steel#d5d7da", soft=.08)]) + [bx(q, 0, 2.66, .42, 1.3, .34, .04, "Steel#a9acb0", .01), bar(q, [(-.2, .45, 1.99), (-.2, 2.4, 1.99)], .012, "Steel"), bar(q, [(.2, .45, 1.99), (.2, 2.4, 1.99)], .012, "Steel")]
        c.o += o
    c.o += two([bx(q, .76, b + .01, .70, .09, .04, .24, RED, .01), bx(q, .76, b + .012, .62, .09, .04, .07, AMB, .01)])
    c.plate(.55, front=False, dy=.03)
    if q > 1:
        c.o += two([bx(q, .74, 1.82, .16, .20, .015, .30, RB), bx(q, .74, -1.08, .18, .18, .015, .26, RB)])
    return c.out()


def bus(q):
    """Cream-and-red city bus. RHD, passenger door on the left (+X)."""
    f, b = -5.4, 5.4
    cream = "PaintedMetal#efe4c4"
    H = [(f, 1.45), (b, 1.45)]
    side = [(0, .04), (.05, .01), (.2, 0), (1, 0)]
    c = Car(q, 10.8, 2.5, (-2.75, 2.75), .50, H, [(f, .36), (b, .42)], (.10, .22, .955), (.06, .18, .97), side, [(0, .05), (.1, .01), (.5, 0), (1, .02)], [(0, .05), (.1, 0), (1, .02)], crown=.002, ra=.60, holes=[(1.12, -5.0, 5.0)], cuts=[(-4.55, -3.55, .40, 1.46)] if q > 1 else ())
    B = c.B
    n = 9
    e0, e1 = .215, .985
    cols, kinds = [(0, 0), (.012, .012), (.072, .072), (.079, .079), (.171, .171), (.18, .18)], ["b", "g", "p", "g" if q < 2 else "o", "p"]
    for i in range(n):
        a = .19 + (e1 - .19) * i / n
        cols += [(a, a), (a + (e1 - .19) / n - .010, ) * 2]
        kinds += ["p", "g"]
    cols.append((1, 1))
    kinds.append("p")
    cols = [cols[0], *sorted(set(cols[1:]))]
    kinds = kinds[:len(cols) - 1]
    # rebuild the kind list from the positions (posts are 1 % wide)
    kinds = ["g" if (b_[0] - a[0]) > .03 else "p" for a, b_ in zip(cols, cols[1:])]
    if q > 1:
        kinds[[i for i, (a, b_) in enumerate(zip(cols, cols[1:])) if a[0] < .1 < b_[0]][0]] = "o"
    G = c.green((f + .02, b - .02), (f + .16, b - .10), (1.19, 1.245, 1.21), (1.10, 1.16, 1.12), [(f, 2.74), (-4.8, 2.80), (b, 2.80)], cols, kinds, bow=(.12, .10, .06, .06), front=(.965, .03, .80), rear=(.80, .18, .72), crown=.16, bulge=.02, v=(.06, .70), paint=cream, sink=.0)
    c.o += B.arches(.03, RED.replace("*", "") if False else PT)
    c.under(.42, .8)
    c.o += B.strip([(B.ps(-3.5), 1.27), (B.ps(5.3), 1.27)], .34, cream, .003, True) + B.strip([(B.ps(-5.25), 1.27), (B.ps(-4.62), 1.27)], .34, cream, .003) + B.strip([(B.pf(-1.1), 1.30), (B.pf(0), 1.30), (B.pf(1.1), 1.30)], .28, cream, .003, False) + B.strip([(B.pr(-1.1), 1.27), (B.pr(1.1), 1.27)], .34, cream, .003, False)
    # face: paired lamps, slatted grille, two-piece screen, destination board
    c.grille([(-.48, .78), (.48, .78)], [(-.48, 1.08), (.48, 1.08)], rows=7, w=.022, bar_m="PaintedMetal#7c1a18", frame=PT, fw=.03)
    c.o += B.patch([(B.pf(.58), .80), (B.pf(1.06), .80)], [(B.pf(.58), 1.06), (B.pf(1.06), 1.06)], "PaintedMetal#2a2c2f", .006)
    for x in (.71, .93):
        c.o += B.round(x, .93, .085, CH, LAMP, .035)
    c.o += B.patch([(B.pf(.80), .54), (B.pf(.98), .54)], [(B.pf(.80), .62), (B.pf(.98), .62)], AMB, .014) + [bx(q, 0, f - .015, .72, .34, .012, .01, SEAL)]
    y = lambda v: G.pt("f", 0, v)  # noqa: E731
    c.o += [bar(q, [tuple(y(.03) + (0, -.008, 0)), tuple(y(.80) + (0, -.008, 0))], .022, BK), bx(q, 0, G.pt("f", .3, .9)[1] - .045, 2.62, 1.5, .05, .24, "PaintedMetal#f3f0e4*", .03, -3), bx(q, 0, G.pt("f", .3, .9)[1] - .035, 2.59, 1.6, .05, .30, SEAL, .04, -3)]
    c.o += [bx(q, x, f + .32, 2.86, .09, .07, .06, AMB, .02) for x in (-.8, 0, .8)] + [bx(q, 0, yy, 2.93, .9, .8, .12, cream, .04) for yy in (-2.4, .6, 3.4)]
    c.wipers(L=.78, x=(.08, -.90), v=.05)
    c.o += two([bx(q, 1.36, f + .02, 1.66, .10, .16, .42, BK, .03), bar(q, [(1.18, f + .2, 2.2), (1.36, f + .02, 2.12), (1.36, f + .02, 1.9)], .016, BK)])
    # folding door on the left, painted panel in its place on the right
    x = 1.235
    dm = "PaintedMetal#ece2c6"
    for k in range(4):
        yy = -4.425 + .25 * k
        c.o += [bx(q, x - .01, yy + .115, .42, .035, .028, 2.0, dm, .006), bx(q, x - .01, yy - .115, .42, .035, .028, 2.0, dm, .006), bx(q, x - .01, yy, .42, .035, .23, .10, dm), bx(q, x - .01, yy, 2.34, .035, .23, .08, dm)]
        (c.panes if q > 1 else c.o).append(bx(1, x - .01, yy, .52, .008, .21, 1.82, "Glass"))
    if q > 1:
        c.o += [bx(q, -1.225, -4.05, .40, .04, 1.0, 1.06, PT), bx(q, -1.228, -4.05, 1.10, .045, 1.0, .35, cream), bx(q, -1.17, -4.05, 2.26, .03, 1.0, .10, cream)]
        g = skin([[G.pt("s", t, v) * (-1, 1, 1) for t, v in ((.079, .06), (.171, .06), (.171, .70), (.079, .70))]], "Glass", (-1, 0, 0))
        c.panes.append(g)
    c.seams([[(yy, .46), (yy, 1.08)] for yy in (-1.6, -.6, .4, 1.4, 3.9, 4.6)] + [[(-3.4, .62), (-3.4, .60)]], w=.008)
    c.o += two([bx(q, 1.245, 4.95, .70 + .055 * i, .02, .5, .022, "PaintedMetal#4a1210") for i in range(8 if q else 0)])
    c.o += B.patch([(B.pr(.80), .70), (B.pr(1.06), .70)], [(B.pr(.80), .96), (B.pr(1.06), .96)], RED, .015) + [bx(q, 0, b + .03, .44, 2.3, .10, .2, BK, .03)] + [bx(q, 0, b + .002, .68 + .06 * i, 1.2, .01, .025, "PaintedMetal#4a1210") for i in range(6 if q else 0)]
    c.plate(.47, rear=False)
    c.plate(1.12, front=False)
    if q > 1:                                                    # inside: floor, seats two and two, rails, driver
        c.o += [bx(q, 0, 0, .78, 2.36, 10.3, .05, "Rubber#77797c")] + two([bx(q, 1.17, .85, 1.11, .03, 8.7, .36, "PaintedMetal#cfc6aa")])
        for i in range(10):
            for s in (-1, 1):
                c.o += [bx(q, s * .73, -2.9 + .82 * i, 1.14, .82, .42, .09, "Leather#a4552a", .03), bx(q, s * .73, -2.67 + .82 * i, 1.18, .82, .08, .62, "Leather#a4552a", .03, -8), bx(q, s * .73, -2.9 + .82 * i, .83, .06, .06, .32, "Steel")]
        c.o += [bar(q, [(s * .32, -4.4, 2.62), (s * .32, 4.8, 2.62)], .016, "Steel#e2c33a") for s in (-1, 1)] + [bar(q, [(s * .32, yy, .83), (s * .32, yy, 2.62)], .016, "Steel#e2c33a") for s in (-1, 1) for yy in (-3.3, 0, 3.2)]
        c.o += seat(q, -.72, -4.45, 1.18, .5, "Leather#2a2b2d") + [bx(q, 0, -5.02, 1.18, 2.2, .3, .3, BK, .05)] + steer_wheel(q, -.72, -4.80, 1.46, 55, .24)
    return c.out()


def cab(q, W=2.05, y0=-3.3):
    """Cab-over lorry cab of the box and tow trucks: body to the belt plus greenhouse. Returns the collector."""
    f, b, L = y0, y0 + 1.75, 1.75
    # the panel kit is centred on y = 0: build there, move afterwards
    H = [(-L / 2, 1.42), (L / 2, 1.46)]
    side = [(0, .05), (.05, .02), (.2, 0), (.6, .008), (.9, .0), (1, .02)]
    s = Car(q, L, W, (-.2, .2), .1, H, [(-L / 2, .52), (-.3, .52), (L / 2, .62)], (.14, .22, .93), (.03, .06, .98), side, [(0, .06), (.1, .01), (.35, 0), (.6, .02), (.8, .05), (1, .10)], [(0, .02), (1, .02)], crown=.01, holes=[(W / 2 - .12, -.72, .78)], arch=[(.125, .42, .52)])
    s.o += s.B.arches(.03)
    G = s.green((-.84, .86), (-.52, .80), (W / 2 - .115, W / 2 - .03, W / 2 - .03), (W / 2 - .17, W / 2 - .15, W / 2 - .15), [(-.55, 2.16), (-.2, 2.22), (.85, 2.20)], [(0, 0), (.05, .06), (.60, .60), (1, 1)], "bgp", bow=(.14, .10, .02, .02), front=(.95, .04, .90, "b"), rear=(.7, .3, .8), crown=.05, bulge=.03, v=(.05, .84))
    return s


def lorry(q, yellow=False):
    """Shared cab with its details, in place (front at y = -3.3)."""
    s = cab(q)
    B, G, f = s.B, s.G, s.f
    s.o += B.patch([(B.pf(-.74), 1.00), (B.pf(0), .98), (B.pf(.74), 1.00)], [(B.pf(-.80), 1.13), (B.pf(0), 1.13), (B.pf(.80), 1.13)], BK, .008, False) if q else []
    s.grille([(-.66, .94), (0, .92), (.66, .94)], [(-.70, 1.10), (0, 1.10), (.70, 1.10)], rows=2, w=.03, bar_m=BK if not yellow else "Plastic#3b3e42", frame=BK, fw=.03)
    s.lamp([(.66, .82), (.80, .80), (.95, .84)], [(.72, 1.02), (.83, 1.08), (.965, 1.14)], eyes=[(.78, .92, .05), (.89, .95, .045)], house="PaintedMetal#aab3b9")
    s.o += B.strip([(B.pf(-.9), .79), (B.pf(0), .775), (B.pf(.9), .79)], .012, SEAL, .003, False) + B.patch([(B.pf(-.46), .575), (B.pf(.46), .575)], [(B.pf(-.46), .655), (B.pf(.46), .655)], BK, .008, False) + B.patch([(B.pf(.62), .60), (B.pf(.80), .60)], [(B.pf(.62), .68), (B.pf(.80), .68)], BK, .010) + B.patch([(B.pf(.66), .615), (B.pf(.76), .615)], [(B.pf(.66), .665), (B.pf(.76), .665)], LAMP, .016)
    if yellow and q:                                             # warning stripes on the bumper corners
        for x in (.50, .60, .70, .80, .90):
            s.o += B.patch([(B.pf(x), .56), (B.pf(x + .05), .56)], [(B.pf(x + .06), .76), (B.pf(x + .11), .76)], SEAL, .004)
    s.seams([s.door(-.56, .44, .98, .05)])
    s.handle(.30, 1.20, BK, .15)
    s.o += B.patch([(B.ps(-.72), 1.10), (B.ps(-.60), 1.10)], [(B.ps(-.72), 1.16), (B.ps(-.60), 1.16)], AMB, .012)
    s.o += two([bx(q, 1.18, f + .02, 1.62, .15, .10, .34, BK, .03), bar(q, [(.98, f + .22, 2.02), (1.18, f + .04, 2.0), (1.18, f + .04, 1.85)], .015, BK), bar(q, [(.98, f + .2, 1.45), (1.18, f + .04, 1.55)], .015, BK), bx(q, 1.18, f + .075, 1.65, .12, .006, .28, "Steel#b9c4cc")])
    s.plate(.72, rear=False)
    s.wipers(L=.66, x=(.06, -.74), v=.05)
    s.cabin(-.70, .76, .74, belt=1.42)
    s.dash(-.56, 1.44, d=.26, w=1.4, x=-.46, r=.21)
    if q > 1:
        s.o += seat(q, -.46, .20, 1.10, .52, "Fabric#33363a") + seat(q, .30, .20, 1.10, .86, "Fabric#33363a")
    dy = -3.3 - f
    o, g = [k.move(0, dy, 0) for k in s.o if k], [k.move(0, dy, 0) for k in s.panes if k]
    # chassis: frame rails, wheel arches of the cab, tanks, axles
    o += two([bx(q, .40, .35, .62, .09, 6.0, .20, "PaintedMetal#1b1d20")]) + [bx(q, 0, y, .66, .8, .09, .12, "PaintedMetal#1b1d20") for y in (-1.2, 0, 1.4, 3.1)]
    if q:
        o += [geo.cylinder(.07, 1.3, 10, 0, 1, "Steel#55585c").rot("Y", 90).move(-.65, y, .42) for y in (-2.3, 1.45)]
        o += [bx(q, -.80, -.55, .42, .42, .9, .42, "Steel#9a9da1", .06), bx(q, .80, -.5, .46, .36, .7, .34, "Plastic#1b1d20", .03)]
    return o, g


def boxtruck(q):
    o, g = lorry(q)
    al = "PaintedMetal#d3d7da"
    y0, y1, z0, z1, w = -1.42, 3.35, 1.0, 3.12, 1.10
    n = (0, 8, 22, 44)[q]
    if q < 2:
        o.append(bx(q, 0, (y0 + y1) / 2, z0, w * 2, y1 - y0, z1 - z0, "Corrugated#eceef0"))
    else:                                                        # horizontal ribs of the aluminium sheet
        z = np.linspace(z0 + .1, z1 - .1, n * 2 + 1)
        for s in (-1, 1):
            P = [[(s * (w - .012 * (i % 2)), y, zz) for i, zz in enumerate(z)] for y in (y0 + .06, y1 - .06)]
            o.append(skin([[P[0][i], P[0][i + 1], P[1][i + 1], P[1][i]] for i in range(len(z) - 1)], al, (s, 0, 0), 20))
        P = [[(x, y0 + .012 * (i % 2), zz) for i, zz in enumerate(z)] for x in (-w + .06, w - .06)]
        o.append(skin([[P[0][i], P[0][i + 1], P[1][i + 1], P[1][i]] for i in range(len(z) - 1)], al, (0, -1, 0), 20))
        o += [bx(q, 0, (y0 + y1) / 2, z1 - .04, w * 2 - .04, y1 - y0 - .04, .035, "Steel#e6e8ea", .01), bx(q, 0, y1 - .04, z0, w * 2 - .06, .03, z1 - z0, "PaintedMetal#dadee1")]
    r = .055
    o += two([bx(q, w - .02, (y0 + y1) / 2, z, .07, y1 - y0, .11, al, .02) for z in (z0, z1 - .10)] + [bx(q, w - .03, y, z0, .10, .10, z1 - z0, al, .03) for y in (y0 + .03, y1 - .03)]) + [bx(q, 0, y, z, w * 2, .08, .11, al, .02) for y in (y0 + .02, y1 - .02) for z in (z0, z1 - .10)]
    # rear doors with lock bars and hinges, lamps, side guards
    if q:
        o += [bx(q, 0, y1 + .002, z0 + .1, .014, .012, z1 - z0 - .2, SEAL)] + two([bar(q, [(x, y1 + .03, z0 + .04), (x, y1 + .03, z1 - .06)], .014, "Steel") for x in (.22, .72)] + [bx(q, x, y1 + .02, z0 + .75, .16, .03, .04, "Steel", .008) for x in (.28, .66)] + [bx(q, w - .06, y1 + .01, z0 + .25 + .5 * i, .12, .03, .07, "Steel", .008) for i in range(4)])
    o += two([bx(q, x, y, z, .10, .04, .05, m, .01) for x, y, z, m in ((w - .10, y1 + .035, z1 - .09, RED), (w - .10, y0 - .03, z1 - .09, AMB))] + [bx(q, .80, y1 - .02, .72, .30, .05, .12, RED, .01), bx(q, w + .02, y1 - .15, z1 - .09, .03, .10, .05, AMB, .01), bx(q, w + .02, y0 + .15, z0 + .03, .03, .10, .05, AMB, .01)])
    o += two([bx(q, 1.0, -.10, z, .035, 1.65, .07, al, .01) for z in (.52, .72)] + [bx(q, 1.0, -.10 + .7 * k, .50, .04, .05, .52, al) for k in (-1, 0, 1)]) + [bx(q, 0, y1 - .02, .50, 1.9, .07, .12, BK, .02), bx(q, .62, y1 + .10, .62, .5, .20, .05, BK, .01)]
    if q:
        o += two([bx(q, .84, y, .12, .42, .015, .46, RB) for y in (2.05,)]) + [bx(q, 0, y1 + .02, .78, .34, .014, .12, WHITE)]
    return o, g


def hazard(q, x, y0, y1, z0, z1, s=1, n=9):
    """Black slanted stripes on a side panel."""
    d = (y1 - y0) / n
    return [skin([[(x, y0 + d * i, z0), (x, y0 + d * (i + .5), z0), (x, min(y1, y0 + d * (i + 1)), z1), (x, y0 + d * (i + .5), z1)] for i in range(n)], SEAL, (s, 0, 0))]


def towtruck(q):
    o, g = lorry(q, True)
    st, y0, y1 = "PaintedMetal#2a2c2f", -1.45, 2.75
    # light bar with orange beacons on the cab
    o += [bx(q, 0, -2.55, 2.30, 1.30, .26, .05, BK, .01), *[bx(q, x, -2.55, 2.35, .40, .24, .13, "PaintedMetal#ff7a0a*", .04) for x in (-.45, .45)], bx(q, 0, -2.55, 2.35, .46, .22, .11, "PaintedMetal#f3f3f0", .03)] + two([bx(q, .5, -2.55, 2.22, .06, .2, .1, BK)])
    # headboard, body with lockers, deck
    o += [bx(q, 0, y0 + .02, .92, 2.02, .12, 1.0, PT, .02)] + two([bx(q, .93, y0 + .03, 1.88, .16, .14, .55, PT, .03), bx(q, .62, y0 + .03, 1.88, .5, .10, .20, PT, .03)])
    hb = [(y0 + .1, .62), (.86, .62), (.98, .98), (1.95, .98), (2.05, .62), (y1, .62), (y1, 1.32), (y0 + .1, 1.32)]
    for s in (-1, 1):
        g0 = geo.prism([(-y, z) for y, z in hb], .46, .012 if q > 1 else 0, 1, PT).rot("Z", -90).move(s * .84, 0, 0)
        o.append(g0)
        o += hazard(q, s * 1.074, y0 + .14, y1 - .04, 1.14, 1.29, s)
    o += [bx(q, 0, (y0 + y1) / 2 + .05, .98, 1.26, y1 - y0 - .1, .05, "Steel#8f9296"), bx(q, 0, y1 - .04, .72, 1.3, .08, .58, PT, .015)]
    if q:
        for y, w in ((-.86, .62), (-.16, .62), (.45, .46), (2.42, .5)):
            P = [(1.072, y - w / 2, .70), (1.072, y + w / 2, .70), (1.072, y + w / 2, 1.08), (1.072, y - w / 2, 1.08), (1.072, y - w / 2, .70)]
            o += two([bar(q, P, .006, SEAL, 4), bx(q, 1.075, y + w * .28, .90, .012, .05, .08, "Steel", .003)])
    o += two([bx(q, 1.06, y1 - .02, 1.0, .06, .04, .16, RED, .01), bx(q, .84, y1 + .01, .76, .30, .04, .12, RED, .01), bx(q, 1.075, y0 + .16, .84, .02, .10, .05, AMB)])
    # winch and crane: pedestal, telescopic jib, rams, rope, hook
    dirn = np.array((0, 2.45, 1.52)) / np.hypot(2.45, 1.52)
    p0 = np.array((0, .15, 1.66))
    ang = math.degrees(math.atan2(1.52, 2.45))

    def beam(a, L, w, h, m):
        c = p0 + dirn * (a + L / 2)
        return geo.box(w, L, h, .015 if q > 1 else 0, 1, m).rot("X", ang).move(*c)
    o += two([geo.prism([(-.35, 1.02), (.55, 1.02), (.18, 1.86), (-.22, 1.86)], .05, .01 if q > 1 else 0, 1, PT).rot("Z", 90).rot("Z", 180).move(.22, .05, 0)]) + [beam(-.25, 1.75, .30, .28, PT), beam(1.4, 1.05, .22, .20, PT), beam(2.35, .40, .15, .14, "Steel#b9bcc0")]
    tip = p0 + dirn * 2.85
    seg = (6, 8, 18, 36)[q]
    o += [geo.cylinder(.17, .16, seg, .01 if q > 1 else 0, 1, PT).rot("Y", 90).move(-.08, *tip[1:]), geo.cylinder(.11, .22, seg, 0, 1, "Steel").rot("Y", 90).move(-.11, *tip[1:])]
    o += two([bar(q, [(.20, .95, 1.10), (.20, *(p0 + dirn * .75 - (0, .1, .14))[1:])], .055, st), bar(q, [(.20, *(p0 + dirn * .72 - (0, .1, .14))[1:]), (.20, *(p0 + dirn * 1.22 - (0, 0, .13))[1:])], .032, "Steel")])
    o += [geo.cylinder(.15, .42, seg, 0, 1, "Steel#3c3f43").rot("Y", 90).move(-.21, -.42, 1.72), *two([geo.cylinder(.21, .03, seg, 0, 1, PT).rot("Y", 90).move(.21, -.42, 1.72)]), bx(q, 0, -.42, 1.02, .5, .36, .56, PT, .02), bx(q, .34, -.42, 1.62, .16, .2, .2, st, .03)]
    if q > 1:
        o += [geo.lathe([(.165, -.18 + .03 * i), (.178, -.165 + .03 * i), (.165, -.15 + .03 * i)], seg, "Steel#8a8c8f", True).rot("Y", 90).move(0, -.42, 1.72) for i in range(12)]
    o += [bar(q, [(0, -.42, 1.89), tuple(tip + (0, -.03, .19))], .010, "Steel#3a3c3f", 5)]
    hz = tip[2] - .75
    for dx in (-.05, .05):
        o.append(bar(q, [(dx, tip[1] + .12, tip[2]), (dx, tip[1] + .12, hz + .10)], .008, "Steel#3a3c3f", 5))
    hk_ = [(0, tip[1] + .12 + .075 * math.cos(a), hz - .13 + .085 * math.sin(a)) for a in np.linspace(math.pi * .5, -math.pi * .95, (4, 6, 10, 24)[q])]
    o += [bx(q, 0, tip[1] + .12, hz - .05, .12, .10, .17, "PaintedMetal#c3131a", .03), bar(q, hk_, .020, "PaintedMetal#c3131a")]
    # wheel lift folded out behind
    o += [bx(q, 0, y1 + .55, .60, .16, 1.15, .14, st, .02), bx(q, 0, y1 + 1.05, .62, 1.7, .13, .12, st, .02)] + two([bx(q, .80, y1 + 1.18, .60, .10, .34, .10, st, .02), bx(q, .52, y1 + 1.12, .74, .14, .10, .10, PT, .02), bar(q, [(.12, y1 + .02, 1.0), (.10, y1 + .60, .72)], .04, "Steel")])
    return o, g


def dumper(q):
    """The demolition lorry: the same yellow cab with a steel ram and a tipper body."""
    o, g = lorry(q, True)
    y0, y1 = -1.40, 3.30
    o += [bx(q, 0, (y0 + y1) / 2, .95, 2.24, y1 - y0, .12, "Steel#6b6e72"), bx(q, 0, y0 + .05, 1.0, 2.26, .10, 1.35, PT, .02), bx(q, 0, y1 - .04, 1.05, 2.2, .08, .85, PT, .02), bx(q, 0, y0 - .30, 2.30, 2.0, .75, .06, PT, .02)]
    o += two([bx(q, 1.10, (y0 + y1) / 2, 1.0, .07, y1 - y0, .95, PT, .015), bx(q, 1.12, (y0 + y1) / 2, 1.93, .12, y1 - y0 + .04, .09, PT, .02)] + [bx(q, 1.15, y0 + .3 + .58 * i, 1.0, .06, .09, .95, PT, .015) for i in range(8 if q else 0)])
    for s in (-1, 1):
        o += hazard(q, s * 1.145, y0 + .1, y1 - .1, 1.06, 1.20, s, 12) if q else []
    o += [bx(q, 0, -3.62, .40, 2.35, .16, .95, "Steel#8d9094", .03), bx(q, 0, -3.70, .42, 2.4, .06, .13, "PaintedMetal#c4161c", .01)] + two([bx(q, x, -3.72, .55, .10, .10, .72, "Steel#6b6e72", .02) for x in (.3, .9)] + [bx(q, .6, -3.45, .55, .16, .5, .2, "Steel", .02), bx(q, .80, y1 + .02, .78, .30, .04, .12, RED, .01)])
    o += [skin([[(x, -3.703, 1.2), (x + .12, -3.703, 1.2), (x + .24, -3.703, 1.33), (x + .12, -3.703, 1.33)] for x in np.arange(-1.1, .95, .24)], SEAL, (0, -1, 0))] if q else []
    o += [bx(q, x, -2.55, 2.28, .30, .2, .12, "PaintedMetal#ff7a0a*", .04) for x in (-.5, .5)]
    return o, g


def tuktuk(q):
    """Blue Bangkok-style three-wheeler with red and yellow lining."""
    red, yel, o = "PaintedMetal#b3151b", "PaintedMetal#f0a81c", []
    ss = "Steel#dfe2e5"
    f = -1.55
    # cowl: rounded shield narrowing forwards
    side = [(0, .06), (.1, .02), (.3, 0), (.7, 0), (1, .015)]
    s = Car(q, .80, 1.24, (-.2, .2), .1, [(-.4, 1.10), (.4, 1.12)], [(-.4, .36), (.4, .30)], (.34, .44, .74), (.02, .04, .99), side, [(0, .10), (.2, .03), (.5, 0), (.8, .02), (1, .08)], [(0, 0), (1, 0)], crown=.01, arch=())
    B = s.B
    dy = f + .52 + .4
    s.o += B.strip([(-B.ps(.34), 1.02), (-B.pf(.4), 1.0), (0, .99), (B.pf(.4), 1.0), (B.ps(.34), 1.02)], .05, red, .006, False)
    s.o += B.strip([(-B.ps(.34), .985), (-B.pf(.4), .965), (0, .955), (B.pf(.4), .965), (B.ps(.34), .985)], .016, yel, .008, False)
    s.o += [k for a, w, m, of in ((.33, .05, red, .006), (.295, .014, yel, .008)) for k in B.strip([(B.ps(a), 1.0), (B.ps(a), .44), (B.ps(a - .10), .37)], w, m, of)] + B.strip([(B.ps(.30), .385), (B.pf(.45), .43)], .045, red, .006)
    # lamps: big chrome headlight on a pod, two amber ones
    ff = B.at(0, .86)[1]
    seg = (8, 10, 22, 44)[q]
    lamp = [geo.lathe([(0, -.26), (.09, -.22), (.155, -.05), (.165, .03), (.15, .055), (.135, .05)], seg, CH), geo.lathe([(0, .045), (.137, .048), (.10, .072), (0, .085)], seg, LAMP)]
    s.o += [k.rot("X", 90).move(0, ff - .16, .88) for k in lamp]
    s.o += two([k.rot("X", 90).move(.40, B.at(B.pf(.40), .88)[1] - .07, .88) for k in (geo.lathe([(0, -.14), (.05, -.12), (.078, -.02), (.082, .02), (.066, .03)], seg, CH), geo.lathe([(0, .02), (.068, .025), (.04, .045), (0, .052)], seg, AMB))])
    o += [k.move(0, dy, 0) for k in s.o if k]
    # windscreen frame: red with yellow line, see-through pane, wide top
    w0, w1, y0, y1, z0, z1 = .56, .52, dy - .20, dy + .06, 1.10, 1.70
    fr = [(-w0, y0 + .12, z0), (-w0 * .6, y0 + .02, z0), (0, y0, z0), (w0 * .6, y0 + .02, z0), (w0, y0 + .12, z0), (w1, y1 + .06, z1), (w1 * .6, y1 - .0, z1 + .02), (0, y1 - .02, z1 + .025), (-w1 * .6, y1, z1 + .02), (-w1, y1 + .06, z1)]
    o += [geo.sweep([*fr, fr[0]][:-1], .034, (4, 5, 8, 14)[q], red, closed=True), geo.sweep([(x * .94, y - .022, z + (.035 if z < 1.4 else -.035)) for x, y, z in fr], .009, (3, 4, 5, 8)[q], yel, closed=True)]
    pane = skin([[fr[i], fr[i + 1], fr[8 - i], fr[9 - i]] for i in range(4)], "Glass", (0, -1, .4), 60)
    # mudguard on the fork, sprung fork
    ay = -1.20
    P = lambda a, x: (x, ay - .325 * math.cos(a), .29 + .325 * math.sin(a) + (.03 if abs(x) < .06 else 0))  # noqa: E731
    A = np.linspace(-.05, math.pi * .80, (4, 6, 12, 32)[q])
    X = np.linspace(-.15, .15, (3, 3, 7, 15)[q])
    o.append(skin([[P(a, x), P(a, x1), P(b_, x1), P(b_, x)] for a, b_ in zip(A, A[1:]) for x, x1 in zip(X, X[1:])], PT, lambda c: (0, c[1] - ay, c[2] - .29), 50))
    for x, m in ((.15, red), (.135, yel)):
        o += two([bar(q, [P(a, x) for a in A], .010, m, 5)])
    if q:
        o += two([bar(q, [(.115, ay, .28), (.115, ay + .16, .80)], .020, CH), bar(q, [(.115, ay + .05, .44), (.115, ay + .13, .68)], .036, "Steel#c9ccd0")])
        o += two([geo.lathe([(.036, .0), (.044, .008), (.036, .016)], 10 if q == 2 else 20, "Steel", True).rot("X", -17).move(.115, ay + .05 + .0125 * i, .44 + .04 * i) for i in range(6)]) if q > 1 else []
    # floor, engine box, rear body in blue with a yellow/red line
    o += [bx(q, 0, .30, .30, 1.26, 2.1, .06, "Steel#c3c6c9", .01), bx(q, 0, .4, .20, .7, 1.8, .12, BK)] + two([bx(q, .63, -.05, .285, .03, 1.35, .075, ss, .01)])
    if q > 1:
        o += [bx(q, x, -.45 + .12 * i, .36, .05, .018, .006, ss, 0, 0, 45 if (i + j) % 2 else -45) for i in range(10) for j, x in enumerate((-.52, -.42, .42, .52))]
    o += [bx(q, 0, -.16, .36, .62, .46, .30, PT, .02), bx(q, 0, .16, .36, 1.16, .22, .40, PT, .02), bx(q, 0, .165, .70, 1.18, .225, .03, yel, .005)] + two([bx(q, .34, -.20, .36, .10, .34, .22, "Steel#a9acb0", .03)])
    hb = [(.56, .56), (.66, .80), (1.55, .80), (1.55, .50), (1.24, .50), (1.24, .56)]
    for sg in (-1, 1):
        o.append(geo.prism([(-y, z) for y, z in hb], .05, .008 if q > 1 else 0, 1, PT).rot("Z", -90).move(sg * .635, 0, 0))
        o += [bx(q, sg * .66, 1.10, .755, .014, .88, .030, yel), bx(q, sg * .66, 1.10, .728, .014, .88, .020, red)]
    o += [bx(q, 0, 1.53, .48, 1.30, .06, .34, PT, .02), bx(q, 0, 1.565, .74, 1.30, .012, .03, yel), bx(q, 0, .95, .50, 1.2, 1.1, .06, BK)]
    # chrome arches over the rear wheels
    A = np.linspace(-.15, math.pi + .1, (4, 6, 14, 34)[q])
    for sg in (-1, 1):
        R = lambda a, r: (0, .97 - r * math.cos(a), .29 + r * math.sin(a))  # noqa: E731
        o.append(skin([[(sg * (.60 if j == 0 else .78), *R(a, .33)[1:]) for j, a in ((0, a), (1, a), (1, b_), (0, b_))] for a, b_ in zip(A, A[1:])] + [[(sg * .78, *R(a, r)[1:]) for a, r in ((a, .33), (b_, .33), (b_, .30), (a, .30))] for a, b_ in zip(A, A[1:])], CH, lambda c: (sg * .2, c[1] - .97, c[2] - .29), 40))  # noqa: B023
    o += two([bx(q, .62, 1.60, .46, .22, .12, .10, ss, .02), bx(q, .52, 1.60, .60, .18, .025, .09, RED, .01), bx(q, .68, 1.36, .14, .2, .014, .28, RB)]) + [bx(q, 0, 1.60, .44, 1.0, .08, .07, ss, .02), bx(q, 0, 1.60, .60, .34, .014, .12, WHITE)]
    # seats: black driver's, pleated red bench for passengers
    bk, rd = "Leather#17181a", "Leather#a8161e"
    o += [bx(q, 0, -.20, .66, .50, .46, .12, bk, .04), bx(q, 0, .06, .76, .48, .11, .52, bk, .045, -8)]
    o += [bx(q, 0, .78, .76, 1.16, .50, .13, rd, .04), bx(q, 0, 1.18, .84, 1.20, .14, .56, rd, .05, -12)]
    if q > 1:
        n = 15 if q == 2 else 24
        o += [bx(q, (i - (n - 1) / 2) * 1.12 / n, 1.085, .90, 1.0 / n, .03, .46, rd, .012, -12) for i in range(n)] + [bx(q, (i - (n - 1) / 2) * 1.08 / n, .78, .882, .96 / n, .44, .018, rd, .007) for i in range(n)]
    # stainless frame, side rails with a ring, hood of black vinyl
    posts = [(.60, .42), (.60, 1.50)]
    o += two([bar(q, [(.60, y, .70), (.60, y, 1.80)], .020, ss) for _, y in posts] + [bar(q, [(.54, dy + .12, 1.14), (.57, -.36, 1.80)], .018, ss)])
    if q:
        o += two([bar(q, [(.62, .62, .84), (.62, .62, 1.10), (.62, 1.48, 1.10)], .014, ss, soft=.08), bar(q, [(.62, .66, .92), (.62, 1.48, .92)], .010, ss), bar(q, [(.62, .62, 1.0), (.62, 1.48, 1.0)], .010, ss),
                  geo.sweep([(.62, .92 + .07 * math.cos(a), .96 + .07 * math.sin(a)) for a in np.linspace(0, 6.283, 9 if q < 3 else 21)[:-1]], .009, 5, ss, closed=True), bar(q, [(.62, .14, .80), (.62, .14, 1.02), (.62, .40, 1.02)], .012, ss, soft=.05)])
    nu, nv = ((4, 2), (6, 4), (12, 14), (30, 42))[q]
    roof = lambda u, v: ((u - .5) * 2 * .72, dy - .12 + (1.66 - dy + .12) * v, 1.80 + (.17 + .015 * abs(math.sin(math.pi * v * 4))) * (1 - abs(2 * u - 1) ** 3.2) - .05 * max(0, .12 - v) / .12)  # noqa: E731
    vin = "Leather#1b1c1f"
    pts = [[roof(i / nu, j / nv) for i in range(nu + 1)] for j in range(nv + 1)]
    o.append(skin([[pts[j][i], pts[j][i + 1], pts[j + 1][i + 1], pts[j + 1][i]] for j in range(nv) for i in range(nu)], vin, (0, 0, 1), 50))
    o.append(bar(q, [(-.71, dy - .10, 1.77), (-.71, 1.65, 1.80), (.71, 1.65, 1.80), (.71, dy - .10, 1.77)], .014, ss))
    ed = [[(sg * .72, y, z) for z in (1.80, 1.70)] for sg in (1,) for y in np.linspace(dy - .06, 1.66, 4)]
    o += two([skin([[a[0], b_[0], b_[1], a[1]] for a, b_ in zip(ed, ed[1:])], vin, (1, 0, 0))]) + [skin([[(-.72, 1.66, 1.80), (.72, 1.66, 1.80), (.72, 1.66, 1.68), (-.72, 1.66, 1.68)], [(-.5, 1.66, 1.80), (0, 1.66, 1.985), (.5, 1.66, 1.80)]], vin, (0, 1, 0)), skin([[(-.72, dy - .12, 1.75), (.72, dy - .12, 1.75), (.60, dy - .12, 1.86), (0, dy - .12, 1.93), (-.60, dy - .12, 1.86)]], vin, (0, -1, 0))]
    if q > 1:
        o += [bar(q, [roof(u, v) for u in np.linspace(0, 1, 9 if q == 2 else 25)], .012, vin, 6) for v in (.25, .5, .75, .995)]
        o += two([geo.sphere(.014, 8, 5, ss).move(.725, y, 1.72) for y in np.linspace(dy, 1.6, 6)])
    # handlebar, mirrors
    o += [bar(q, [(-.36, -.52, 1.06), (-.12, -.66, 1.08), (.12, -.66, 1.08), (.36, -.52, 1.06)], .014, CH, soft=.08), bar(q, [(0, -.66, 1.08), (0, -.85, .6)], .025, BK)] + two([bar(q, [(.36, -.53, 1.06), (.25, -.585, 1.065)], .021, RB)])
    o += two([bar(q, [(.55, dy - .04, 1.16), (.72, dy - .10, 1.30)], .008, CH), geo.sphere(.5, *((6, 4), (8, 6), (14, 9), (26, 16))[q], CH).scale(.13, .06, .17).move(.745, dy - .10, 1.42), geo.sphere(.5, *((6, 4), (8, 6), (12, 8), (22, 14))[q], "Steel#aeb9c1").scale(.10, .02, .14).move(.745, dy - .068, 1.42)])
    if q < 2:
        o.append(pane)
    return [k for k in o if k], [pane] if q > 1 else []


def huakob(q):
    """Ayutthaya's own three-wheeler, the frog-head tuk-tuk: one wheel under a round nose, lamps on shoulders like the eyes of a frog,
    a closed cab with doors, and behind it an open bed with two red benches under one long black roof. Made after a photograph."""
    f, b, ay = -1.80, 1.80, 1.12
    ss, red, vin, rd = "Steel#dfe2e5", "PaintedMetal#b3151b", "Leather#1b1c1f", "Leather#a8161e"
    H = [(f, .60), (-1.55, .73), (-1.25, .86), (-1.0, .94), (-.8, .965), (.26, .965), (.40, .90), (b, .88)]
    side = [(0, .055), (.07, .018), (.22, .004), (.45, .0), (.74, .004), (.9, .014), (1, .05)]
    c = Car(q, 3.6, 1.50, (-.55, 1.25), .28, H, [(f, .36), (-1.3, .29), (.6, .25), (b, .29)], (.84, .80, .80), (.04, .09, .985), side,
            [(0, .17), (.12, .055), (.35, 0), (.58, .025), (.78, .11), (.91, .23), (1, .40)], [(0, .05), (.15, .01), (1, .012)], crown=[(f, .11), (-1.0, .07), (.28, .05), (.42, .008), (b, .008)],
            plan=[(0, f), (.22, f + .012, .5), (.43, f + .12, .5), (.575, f + .42, .8), (.685, f + .90, .8), (.75, f + 1.45, .9), (.75, 1.15, .8), (.74, b - .05, .09), (.46, b - .02, .5), (0, b)], arch=[(ay, .285, .335)], holes=[(.60, -.78, .22), (.66, .42, 1.72)], swell=[(ay, .40, .36, .32, .075)])
    B = c.B
    G = c.green((-1.06, .30), (-.60, .27), (.60, .70, .71), (.57, .62, .63), [(-.62, 1.60), (-.2, 1.64), (.28, 1.645)], [(0, 0), (.055, .07), (.86, .87), (1, 1)], "pgp", bow=(.20, .11, .02, .02),
                front=(.93, .045, .95), rear=(.84, .15, .86), crown=.03, bulge=.02)
    o = c.o
    # underneath: dark pan, frame, fork of the front wheel
    o += [bx(q, 0, .15, .24, 1.04, 2.3, .10, "Plastic#141517"), bx(q, 0, -1.30, .385, .66, .60, .02, "Plastic#141517")]
    if q:
        o += [bx(q, 0, ay, .25, 1.0, .09, .09, "Steel#55585c", .02)] + two([bar(q, [(.115, -1.40, .27), (.115, -1.26, .62)], .022, "Steel#8b8f93")])
    # wheel lips and the ribbed skirt along the sill
    o += B.arches(.045, off=.016)
    for i, z in enumerate((.335, .385, .435) if q > 1 else (.385,)):
        o += B.strip([(B.ps(y), z + .03 * max(0, -.5 - y) ** 1.5) for y in np.linspace(-1.16, ay - .35, 9 if q < 3 else 19)], .034 if q > 1 else .10, PT, .012 - .002 * i)
    o += B.patch([(B.ps(ay + .375), .30), (B.ps(b - .07), .31)], [(B.ps(ay + .385), .42), (B.ps(b - .07), .45)], PT, .022)
    # doors: outline with the soft step at the bottom, pressed line, handle, lock
    d0, d1 = -.80, .20
    door = [[(d0, c.belt(d0) - .012), (d0, .50)], [(d0, .505), (d0 + .03, .47), (d0 + .24, .485), (d0 + .42, .52), (d0 + .56, .50), (d0 + .80, .475), (d1 - .03, .48), (d1, .515)], [(d1, .51), (d1, c.belt(d1) - .012)], [(.36, .89), (.36, .47)]]
    for L in door if q else ():
        o += B.strip(poly([(B.ps(y), z) for y, z in L], (1, 12, 44, 90)[q]), .0055 if q > 1 else .012, SEAL, (.004, .004, .006, .004)[q])
    if q > 1:
        o += B.strip([(B.ps(y), .80) for y in np.linspace(d0 + .03, d1 - .03, 15)], .010, PT, .009)
    c.handle(.06, .83, PT, .15)
    if q > 1:
        a = B.at(B.ps(.06), .745)
        o += two([geo.cylinder(.012, .012, 10 if q == 2 else 24, 0, 1, CH).rot("Y", 90).move(a[0] + .004, .06, .745)])
    # shoulders with the lamps: the eyes of the frog
    sg = (8, 12, 26, 56)[q]
    R = [(y, x, z, w, h) for y, x, z, w, h in ((-1.455, .505, .735, .165, .165), (-1.43, .507, .740, .200, .200), (-1.27, .535, .775, .215, .225), (-1.07, .575, .820, .200, .215), (-.93, .610, .852, .15, .165), (-.79, .640, .878, .06, .08))]
    if q > 1:
        t = np.linspace(0, 1, 9 if q == 2 else 25)
        cv = [pch([(r[0], r[k]) for r in R]) for k in range(1, 5)]
        R = R[:1] + [(y, *(float(k(y)) for k in cv)) for y in -1.43 + .64 * t]
    o += two([geo.loft([geo.superellipse(x, z, w, h, 4.2, sg, y=y) for y, x, z, w, h in R], PT)])
    o += two([bx(q, .505, -1.456, .660, .156, .024, .150, CH, .010), bx(q, .505, -1.468, .678, .120, .020, .114, LAMP, .012)])
    if q > 1:
        o += two([bx(q, .505 + dx, -1.480, .684, .003, .004, .102, "PaintedMetal#c9d0d4*") for dx in np.linspace(-.05, .05, 5 if q == 2 else 11)])
    # indicators on the outer side of the shoulders
    o += two([bx(q, .672, -1.06, .790, .022, .165, .070, CH, .008), bx(q, .680, -1.06, .799, .022, .140, .052, AMB, .008)])
    if q:                                                        # lines pressed into the nose, the flap in front of the windscreen
        P = lambda L: [tuple(B.H(x, y) * (i == 2) + (x, y, .002)[i] for i in range(3)) for x, y in L]  # noqa: E731
        o += two([bar(q, P([(.16, -1.62), (.20, -1.40), (.26, -1.15)]), .010, PT, 5)]) + [bar(q, P([(-.34, -1.17), (-.30, -1.31), (0, -1.35), (.30, -1.31), (.34, -1.17)]), .005, SEAL, 4)]
    # windscreen: red band at the top, paper on the inside, wipers
    if q:
        T = np.linspace(-.86, .86, 9 if q < 3 else 25)
        g = lambda t, v: G.pt("f", abs(t), v) * (-1 if t < 0 else 1, 1, 1) + (0, -.006, .002)  # noqa: E731
        o.append(skin([[g(a, .80), g(a2, .80), g(a2, .935), g(a, .935)] for a, a2 in zip(T, T[1:])], red, (0, -1, .5), 60))
        o.append(skin([[g(.42, .10), g(.74, .10), g(.74, .30), g(.42, .30)]], WHITE, (0, -1, .5), 60))
    c.wipers(L=.44, x=(.06, -.50))
    c.mirror(-.72, .99, "Steel#8f9498", size=(.13, .09, .20), stalk=.07)
    # cab
    c.W = 1.38                                                   # the cab narrows towards the nose
    c.cabin(-.76, .22, .36, belt=.94)
    c.dash(-.74, .985, d=.26, w=1.10, x=-.29, r=.165)
    o += seat(q, 0, -.10, .68, 1.10, "Leather#17181a", False, .52)
    if q > 1:
        o += [bar(q, [(-.10, -.46, .37), (-.08, -.36, .68)], .010, CH), geo.sphere(.024, 12, 8, BK).move(-.08, -.36, .69)]
    # steel panels behind the doors, lining of the bed, trim and side rails
    for s in (-1, 1):
        o.append(geo.prism([(-y, z) for y, z in ((.30, .93), (.50, .93), (.37, 1.70), (.27, 1.70))], .018, .003 if q > 1 else 0, 1, ss).rot("Z", -90).move(s * .695, 0, 0))
    bed(c, .66, .42, 1.72, .46, "PaintedMetal#c3c7ca")
    o += two([bx(q, .705, 1.09, .878, .075, 1.38, .030, ss, .008)]) + [bx(q, 0, b - .035, .872, 1.40, .07, .030, ss, .008)]
    rails = [bx(q, .705, 1.10, 1.045, .022, 1.24, .125, ss, .005)]
    if q > 1:
        rails += [bx(q, .719, .80, 1.075, .006, .52, .065, "Steel#a9acb0", .002), bx(q, .719, 1.40, 1.075, .006, .52, .065, "Steel#a9acb0", .002), bar(q, [(.705, .47, 1.05), (.705, 1.76, 1.05)], .013, ss), bar(q, [(.705, .47, 1.175), (.705, 1.76, 1.175)], .013, ss)]
    posts = [bar(q, [(.705, y, .90), (.735, y + dy, 1.71)], .017, "PaintedMetal#cdd1d5") for y, dy in ((.80, -.02), (1.24, -.02), (1.72, .12))]
    if q:
        rails += [bar(q, [(.66, 1.76, .55), (.66, 1.98, .55), (.69, 1.98, 1.15), (.735, 1.80, 1.50)], .015, ss, soft=.10)]
    o += two(rails + posts)
    # two red benches face to face
    o += two([bx(q, .48, 1.09, .74, .34, 1.26, .09, rd, .035), bx(q, .655, 1.09, .85, .05, 1.26, .20, rd, .02)])
    if q > 1:
        n = 11 if q == 2 else 18
        o += two([bx(q, .475, 1.09 + (i - (n - 1) / 2) * 1.22 / n, .822, .30, 1.10 / n, .016, rd, .007) for i in range(n)] + [bar(q, [(.34, y, .48), (.34, y, .74)], .014, ss) for y in (.55, 1.09, 1.63)])
    # the long roof: black sheet, crowned across, red edge, lining, forehead over the windscreen
    nu, nv = ((4, 2), (8, 4), (18, 12), (40, 40))[q]
    hw = pch([(-1.04, .67), (-.85, .745), (-.4, .785), (.4, .80), (1.94, .80)])
    ze = pch([(-1.04, 1.665), (-.8, 1.685), (-.2, 1.70), (1.94, 1.70)])
    top = lambda u, y, k=0: ((2 * u - 1) * hw(y), y, ze(y) + k + .105 * (1 - abs(2 * u - 1) ** 2.6) * min(1, .55 + (y + 1.04) * 1.2))  # noqa: E731
    Y = np.linspace(-1.04, 1.94, nv + 1)
    for k, m, n in ((0, vin, (0, 0, 1)), (-.03, "Fabric#8d8a84", (0, 0, -1))):
        A = [[top(i / nu, y, k) for i in range(nu + 1)] for y in Y]
        o.append(skin([[A[j][i], A[j][i + 1], A[j + 1][i + 1], A[j + 1][i]] for j in range(nv) for i in range(nu)], m, n, 50))
    E = np.linspace(-1.04, 1.94, (4, 6, 14, 40)[q])
    edge = lambda z0, z1, dx, m: two([skin([[(hw(a) + dx, a, ze(a) + z0), (hw(e) + dx, e, ze(e) + z0), (hw(e) + dx, e, ze(e) + z1), (hw(a) + dx, a, ze(a) + z1)] for a, e in zip(E, E[1:])], m, (1, 0, 0))])  # noqa: E731
    o += edge(-.045, .004, .002, red)
    U = np.linspace(0, 1, (5, 7, 13, 33)[q])
    for y, n in ((-1.04, -1), (1.94, 1)):
        o.append(skin([[(*top(a, y)[:2], ze(y) - .045), (*top(e, y)[:2], ze(y) - .045), top(e, y), top(a, y)] for a, e in zip(U, U[1:])], vin, (0, n, 0)))
        o.append(bar(q, [(*top(a, y)[:2], ze(y) - .03) for a in U], .024, red, 6))
    if q:
        o += two([bar(q, [(hw(y) + .004, y, ze(y) + .002) for y in E], .012, vin, 6), bar(q, [(hw(y) - .02, y, ze(y) - .05) for y in E], .011, ss, 6)]) + [bar(q, [top(u, y, .004) for u in U], .009, vin, 5) for y in ((-.45, .30, .84, 1.38) if q > 1 else ())]
    o.append(geo.loft([[(x, y, zz) for x, _, zz in geo.superellipse(0, z, w, h, 5, (8, 10, 22, 44)[q])] for y, z, w, h in ((-.99, 1.655, 1.24, .03), (-.80, 1.655, 1.34, .075), (-.45, 1.685, 1.36, .07), (.20, 1.70, 1.38, .04))], red))
    # yellow sign on the forehead, plate at the back, number on the sides (any number: this one is from the picture)
    num = {"4": [[(.74, 0), (.74, 1.5), (0, .48), (1, .48)]], "1": [[(.18, 1.16), (.55, 1.5), (.55, 0)]], "8": [[(.5 + r * math.cos(a), z + r * .98 * math.sin(a)) for a in np.linspace(0, 6.2832, 13 if q < 3 else 25)] for z, r in ((.38, .42), (1.13, .36))]}
    o.append(bx(q, .30, -1.062, 1.655, .32, .016, .15, "PaintedMetal#f0a81c", .004))
    if q > 1:
        o += [bar(q, [(.215 + .065 * i + x * .042, -1.071, 1.688 + z * .055) for x, z in L], .006, SEAL, 4) for i, k in enumerate("481") for L in num[k]]
    if q:
        for s in (-1, 1):
            for i, k in enumerate("481"):
                for L in num[k]:
                    P = [(s * B.ps((1.40 if s > 0 else 1.59) + s * (-.02 + .075 * i + x * .050)), .665 + z * .085) for x, z in L]
                    P = poly(P, 9 if q < 2 else 30)
                    o += B.strip(P, .040, SEAL, .004, False) + B.strip(P, .023, WHITE, .007, False)
    # lamps at the back corners: black louvre with red bars, a lamp each side, bumper and step
    a0, a1 = B.ps(b - .145), B.ps(b - .075)
    o += two([bx(q, .60, b + .004, .56, .15, .03, .20, SEAL, .01), bx(q, .60, b + .012, .655, .125, .03, .09, RED, .008), bx(q, .60, b + .012, .575, .125, .03, .06, AMB, .008)])
    if q > 1:
        o += B.patch([(a0 - .045, .47), (a1 + .010, .46)], [(a0 - .055, .69), (a1 + .004, .68)], SEAL, .004)
        o += [k for i in range(4) for k in B.patch([(a0 - .010 * i, .50 + .045 * i), (a1 - .004 * i, .49 + .045 * i)], [(a0 - .010 * i, .525 + .045 * i), (a1 - .004 * i, .515 + .045 * i)], RED, .010)]
    o += [bx(q, 0, b + .05, .30, 1.34, .10, .10, PT, .03), bx(q, 0, b + .13, .36, .80, .16, .025, ss, .006)]
    c.plate(.54, front=False)
    if q > 1:
        o += two([bx(q, .62, ay + .42, .12, .19, .014, .22, RB)]) + [bar(q, [(.30, .6, .22), (.34, 1.4, .22), (.34, b + .10, .24)], .022, "Steel#8b8f93")]
    return c.out()


def formula(q):
    """Open-wheel racing car in white, blue and turquoise."""
    wh, bl, tq, cb, o = "PaintedMetal#f2f4f6", "PaintedMetal#1450b8", "PaintedMetal#17b3ad", "PaintedMetal#121316", []
    n = (10, 14, 26, 56)[q]

    def hull(S, m, bands=()):
        """bands: [(from degree, to degree, colour)] round the right side, 0 = widest, -90 = keel."""
        k = {0: 1, 1: 1, 2: 3, 3: 8}[q]
        fs = [pch([(s[0], s[i]) for s in S]) for i in (1, 2, 3, 4)]
        Y = [a + (b_ - a) * j / k for a, b_ in zip([s[0] for s in S], [s[0] for s in S][1:]) for j in range(k)] + [S[-1][0]]
        rg = [[np.array(p) for p in geo.superellipse(0, fs[2](y), fs[0](y), fs[1](y), fs[3](y), n, y)] for y in Y]
        col = {}
        for i in range(n):
            a = (i + .5) * 360 / n
            a = a - 360 if a > 270 else 180 - a if a > 90 else a
            mm = next((c for lo, hi, c in bands if lo <= a < hi), m)
            col.setdefault(mm, []).extend([[r0[i], r1[i], r1[(i + 1) % n], r0[(i + 1) % n]] for r0, r1 in zip(rg, rg[1:])])
        col[m] = col.get(m, []) + [rg[0], rg[-1]]
        return [skin(L, c, lambda p: (p[0], 0, p[2] - fs[2](p[1])), 50) for c, L in col.items()]
    # y, width, height, centre height, squareness
    o.append(hull([(-2.62, .10, .05, .30, 2.4), (-2.45, .19, .11, .32, 2.6), (-1.9, .30, .22, .40, 3), (-1.3, .42, .34, .47, 3.4), (-.75, .60, .46, .50, 3.6), (-.35, .74, .50, .50, 3.6)], wh, [(-90, -12, bl), (-12, 6, tq)]))
    o.append(hull([(.42, .74, .52, .50, 3.6), (.7, .66, .66, .57, 3), (1.1, .52, .58, .54, 2.6), (1.6, .36, .42, .47, 2.6), (2.1, .22, .26, .42, 2.6)], wh))
    o += [bx(q, 0, .02, .24, .72, .80, .05, cb)] + two([bx(q, .345, .03, .27, .06, .82, .47, wh, .025), bx(q, .29, .03, .70, .10, .80, .07, cb, .03)])
    # side pods with intakes, floor, engine cover fin, air box
    for s in (-1, 1):
        S = [(-.50, .10, .30, .50), (-.42, .34, .36, .48), (.1, .40, .38, .46), (.9, .32, .30, .40), (1.6, .14, .18, .32)]
        k = {0: 1, 1: 1, 2: 3, 3: 8}[q]
        fs = [pch([(a[0], a[i]) for a in S]) for i in (1, 2, 3)]
        Y = [a + (b_ - a) * j / k for a, b_ in zip([a[0] for a in S], [a[0] for a in S][1:]) for j in range(k)] + [S[-1][0]]
        xc = pch([(-.5, .52), (.1, .54), (.9, .46), (1.6, .26)])
        o.append(geo.loft([geo.superellipse(s * xc(y), fs[2](y), fs[0](y), fs[1](y), 4, n, y) for y in Y], wh))
        o += [bx(q, s * .54, -.515, .40, .28, .03, .22, DK, .02), bx(q, s * .60, .1, .30, .31, .9, .10, bl, .03), bx(q, s * .735, -.02, .48, .02, .7, .07, tq, .008)]
    fl = [(0, -.75), (.40, -.75), (.72, -.35), (.78, .2), (.78, 1.0), (.52, 1.55), (.52, 2.2), (0, 2.2)]
    o += [geo.prism([(x, -y) for x, y in [*fl, *[(-x, y) for x, y in fl[::-1]]]], .025, 0, 1, cb).rot("X", 90).move(0, 0, .13)]
    o += [hull([(.34, .26, .30, .86, 3), (.50, .32, .34, .86, 3), (.9, .22, .30, .80, 2.6), (1.5, .08, .22, .66, 2.4)], wh), bx(q, 0, .325, .78, .20, .02, .19, DK, .04), bx(q, 0, .45, 1.04, .30, .10, .05, cb, .02), bx(q, 0, 1.25, .66, .014, .95, .26, bl, .004)]
    # wings: four elements in front, two behind, end plates

    def foil(w, y, z, c, t, a, m, bend=0.):
        P = [(-.5, 0), (-.38, .5), (-.1, .62), (.5, .06), (.5, -.04), (-.1, -.38), (-.4, -.36)]
        r = []
        for x in np.linspace(-w / 2, w / 2, (3, 3, 7, 19)[q]):
            dz = bend * (abs(x) / (w / 2)) ** 2
            r.append([(x, y + c * u * math.cos(a) + t * v * math.sin(a), z + dz + c * u * math.sin(a) + t * v * math.cos(a)) for u, v in P])
        return geo.loft(r, m)
    for i, m in enumerate((bl, wh, bl, cb)[::-1] if False else (bl, wh, bl, bl)):
        o.append(foil(1.84, -2.62 + .13 * i, .13 + .035 * i, .17, .022, .12 + .16 * i, m, .02))
    o += two([bx(q, .93, -2.44, .09, .022, .58, .24, tq, .008), bx(q, .93, -2.72, .09, .024, .05, .2, bl, .008), bar(q, [(.09, -2.45, .30), (.09, -2.52, .16)], .014, wh)])
    o += [foil(1.0, 2.16, .82, .34, .04, .14, bl), foil(1.0, 2.38, .92, .17, .025, .55, bl)] + two([bx(q, .51, 2.18, .34, .02, .60, .68, bl, .008), bx(q, .522, 2.24, .72, .008, .46, .28, tq), bx(q, .07, 2.05, .40, .02, .24, .42, cb)]) + [bx(q, 0, 2.32, .30, .10, .04, .14, RED, .01), bx(q, 0, 2.15, .15, .9, .4, .10, cb, .02)]
    # suspension arms, halo, mirrors, wheel, seat
    for yy, xi, xo, zi in ((-1.72, .15, .72, .44), (1.70, .14, .66, .42)):
        for dy, z, z2 in ((-.24, zi + .05, .50), (.24, zi + .05, .50), (-.26, zi - .12, .24), (.26, zi - .12, .24), (.05, zi - .04, .33)):
            o += two([bar(q, [(xi, yy + dy, z), (xo, yy, z2)], .013, cb, 5)])
    ha = [(.33, .30, .78), (.31, -.05, .90), (.20, -.36, .93), (0, -.46, .93), (-.20, -.36, .93), (-.31, -.05, .90), (-.33, .30, .78)]
    o += [bar(q, ha, .030, cb, soft=.12), bar(q, [(0, -.46, .93), (0, -.58, .72)], .022, cb)]
    o += two([bx(q, .47, -.42, .78, .16, .05, .06, bl, .02), bar(q, [(.30, -.36, .72), (.44, -.41, .80)], .008, cb)])
    o += [bx(q, 0, .16, .29, .44, .44, .06, cb, .02), bx(q, 0, .36, .32, .44, .10, .48, cb, .04, -18)] + ([bx(q, 0, -.24, .60, .26, .03, .13, cb, .03)] if q > 1 else [])
    return [k for g in o for k in (g if isinstance(g, list) else [g]) if k], []


# name: builder, wheels [(x, y)], radii, wheel kinds, game data
W = lambda x, a, b: [(-x, a), (x, a), (-x, b), (x, b)]  # noqa: E731
CARS = {
    "sedan": (sedan, W(.82, -1.55, 1.45), (.355, .355), "w_multi", dict(mass=1500, power=13, top=40, seat=[.38, 0.29, .03])),
    "hatch": (hatch, W(.78, -1.32, 1.30), (.335, .335), "w_black", dict(mass=1150, power=12.5, top=37, seat=[.38, 0.30, -.04])),
    "wagon": (wagon, W(.81, -1.50, 1.42), (.355, .355), "w_multi", dict(mass=1550, power=12, top=37, seat=[.38, 0.30, 0])),
    "mpv": (mpv, W(.83, -1.60, 1.48), (.36, .36), "w_grey", dict(mass=2000, power=10.5, top=34, seat=[.38, 0.47, .36])),
    "micro": (micro, W(.68, -1.08, 1.08), (.295, .295), "w_cover", dict(mass=850, power=9, top=28, seat=[.38, 0.33, -.10])),
    "supercar": (supercar, W(.85, -1.38, 1.32), (.355, .355), "w_super", dict(mass=1400, power=22, top=58, seat=[.34, 0.00, -.18])),
    "coupe": (coupe, W(.83, -1.42, 1.38), (.355, .355), "w_multi", dict(mass=1600, power=18, top=50, seat=[.38, 0.17, -.18])),
    "roadster": (roadster, W(.71, -1.24, 1.20), (.335, .335), "w_wire", dict(mass=1050, power=15, top=43, seat=[.32, 0.19, -.24])),
    "muscle": (muscle, W(.82, -1.48, 1.42), (.345, .345), "w_five", dict(mass=1650, power=18, top=48, seat=[.38, 0.23, -.12])),
    "formula": (formula, [(-.80, -1.72), (.80, -1.72), (-.76, 1.70), (.76, 1.70)], (.35, .36), ("w_f1", "w_f1r"), dict(mass=800, power=28, top=66, seat=[0, -.07, -.10])),
    "pickup": (pickup, W(.84, -1.62, 1.60), (.43, .43), "w_mud", dict(mass=2100, power=12.5, top=38, seat=[.38, 0.59, .30])),
    "suv": (suv, W(.84, -1.46, 1.42), (.395, .395), "w_suv", dict(mass=2000, power=12.5, top=38, seat=[.38, 0.49, 0])),
    "offroad": (offroad, W(.77, -1.18, 1.16), (.42, .42), "w_mud2", dict(mass=1800, power=11, top=30, seat=[.36, 0.65, -.14])),
    "van": (panelvan, W(.88, -1.78, 1.62), (.36, .36), "w_steel", dict(mass=2200, power=9.5, top=32, seat=[.46, 0.72, .90])),
    "camper": (camper, W(.74, -1.22, 1.20), (.335, .335), "w_cap", dict(mass=1500, power=7.5, top=25, seat=[.42, 0.66, .96])),
    "tuktuk": (tuktuk, [(0, -1.20), (-.60, .97), (.60, .97)], (.29, .29), "w_tuk", dict(mass=650, power=9, top=20, seat=[0, 0.42, .20])),
    "huakob": (huakob, [(0, -1.40), (-.64, 1.12), (.64, 1.12)], (.27, .285), ("w_frog", "w_frog2"), dict(mass=780, power=9.5, top=22, seat=[.29, 0.45, .08])),
    "songthaew": (old_pickup, W(.71, -1.55, 1.35), (.335, .335), "w_steel_s", dict(mass=1500, power=9, top=28, seat=[.36, 0.45, .20])),
    "bus": (bus, W(1.06, -2.75, 2.75), (.50, .50), "w_bus", dict(mass=9500, power=6, top=24, seat=[.72, 1.06, 4.43])),
    "boxtruck": (boxtruck, W(.86, -2.30, 1.45), (.42, .42), ("w_lorry", "w_lorry2"), dict(mass=4500, power=7, top=26, seat=[.46, 0.92, 2.22])),
    "towtruck": (towtruck, W(.86, -2.30, 1.45), (.42, .42), ("w_lorry", "w_lorry2"), dict(mass=5000, power=7.5, top=27, seat=[.46, 0.92, 2.22])),
    "police": (lambda q: sedan(q, True), W(.82, -1.55, 1.45), (.355, .355), "w_grey", dict(mass=1600, power=17, top=46, seat=[.38, 0.29, .03])),
    "truck": (dumper, W(.86, -2.30, 1.45), (.42, .42), ("w_lorry", "w_lorry2"), dict(mass=9000, power=7, top=26, seat=[.46, 0.92, 2.22])),
}
SILVER, GUN = "PaintedMetal#c6c9cd", "PaintedMetal#6c6f74"
WHEELS = {
    "w_multi": (.355, .235, .74, "multi", 20, SILVER), "w_black": (.335, .225, .72, "split", 10, "PaintedMetal#17191c", None, 0, "PaintedMetal#b3151b"), "w_grey": (.36, .225, .72, "split", 10, "PaintedMetal#9ea2a7"),
    "w_cover": (.295, .185, .68, "cover", 6, "PaintedMetal#f1efe8", DK), "w_super": (.355, .29, .77, "split", 5, GUN, None, 0, "PaintedMetal#d3141b"), "w_wire": (.335, .195, .70, "multi", 16, SILVER),
    "w_five": (.345, .235, .62, "five", 5, GUN), "w_f1": (.35, .32, .62, "slick", 0, GUN), "w_f1r": (.36, .40, .60, "slick", 0, GUN), "w_mud": (.43, .285, .60, "split", 6, GUN, None, 34), "w_suv": (.395, .25, .74, "five", 5, SILVER),
    "w_mud2": (.42, .285, .56, "split", 8, "PaintedMetal#1b1d20", None, 26), "w_steel": (.36, .215, .62, "steel", 12, "PaintedMetal#c3c6c9"), "w_cap": (.335, .175, .66, "cap", 0, "PaintedMetal#efe6cf"), "w_tuk": (.29, .165, .62, "steel", 10, "PaintedMetal#d2d4d7"),
    "w_frog": (.27, .15, .62, "steel", 10, "PaintedMetal#e0a01c"), "w_frog2": (.285, .185, .68, "split", 6, "PaintedMetal#b3151b"),
    "w_steel_s": (.335, .20, .62, "steel", 10, "PaintedMetal#d2d4d7"), "w_bus": (.50, .30, .62, "steel", 10, "PaintedMetal#c9ccd0"), "w_lorry": (.42, .23, .62, "steel", 8, "PaintedMetal#d5d8da"),
}


def dual(q):
    """Twin rear tyres with the deep dish."""
    a = [g.move(.02) for g in wheel(q, .42, .20, .62, "steel", 8, "Steel#d5d8da")]
    return a + ([geo.lathe([(.26, -.36), (.40, -.36), (.42, -.33), (.42, -.18), (.40, -.15), (.26, -.15)], (8, 14, 28, 56)[q], RB, True).rot("Y", 90)] if q else [])


def polish(L):
    """Everything painted on a car is glossy (^), lamps excepted."""
    for g in L:
        if g and g.mat.startswith("PaintedMetal") and g.mat[-1] != "*":
            g.mat += "^"
    return L


def add_all(P, ns):
    """Register wheels and vehicles; ns["HD"] is True while the ultra version is being built."""
    q = lambda: 3 if ns["HD"] else 2  # noqa: E731
    for k, a in WHEELS.items():
        P.add(k, lambda a=a: polish(wheel(q(), *a)), "part", lods=lambda a=a: [polish(wheel(1, *a)), polish(wheel(0, *a))], reach=.6)
    P.add("w_lorry2", lambda: dual(q()), "part", lods=lambda: [dual(1), dual(0)], reach=.6)
    for name, (fn, pos, r, wk, meta) in CARS.items():
        wk = wk if isinstance(wk, tuple) else (wk, wk)
        rr = lambda i, r=r, n=len(pos): r[0] if i < n - 2 else r[1]  # noqa: E731
        P.add(name, lambda fn=fn: polish(fn(q())[0]), "vehicle", lods=lambda fn=fn: [polish(sum(fn(i), [])) for i in (1, 0)], reach=2.2,
              wheels=[[x, rr(i), round(-y, 3)] for i, (x, y) in enumerate(pos)], wheel=wk[0], **({"wheel2": wk[1]} if wk[1] != wk[0] else {}), **meta, **({"glass": name + "_g"} if name != "formula" else {}))
        if name != "formula":
            P.add(name + "_g", lambda fn=fn: fn(q())[1], "glass", lods=lambda: [[], []], reach=1)
