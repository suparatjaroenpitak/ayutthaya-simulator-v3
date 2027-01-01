"""Everything behind the front doors: open doors, floors with stair wells, stairs, partitions and furniture.
Same conventions as make_world.py (metres, Z up, front = -Y). Furniture is tagged `inside`: it is its own mesh range that the game
draws only near a building. `ghost` parts (closed doors) exist only in the far detail levels, where a wall is a plain slab."""
import math
from im3d import geo


NS = {}                                          # namespace of make_world.py: its B, geo, HD change with the detail level
KEEP = []                                        # (x, y, z, r): places in front of stairs and doorways that stay free
ROOMS = []                                       # one point per room, on its floor; a test walks to every one of them
USE = {1: "food", 2: "gold", 3: "food", 10: "repair", 11: "drug", 13: "food", 14: "repair"}      # what the shop behind a sign sells
GOODS = ("d9482b", "3a7ec2", "e8b52c", "59a14f", "a34a8c", "f0ece0", "e07b39", "2f8f8a")


def flat(g):
    return [g] if isinstance(g, geo.Geo) else [x for k in g for x in flat(k)]


def B(x, y, z, w, d, h, m, bv=0):
    """Box, z = underside. On the ultra level only big furniture gets rounded edges: there are thousands of these."""
    if NS.get("HD") and min(w, d, h) > .1 and max(w, d, h) > .7:
        bv = max(bv, .012)
    return geo.box(w, d, h, bv, 1, m, base=True).move(x, y, z)


def tag(gs, **k):
    gs = flat(gs)
    for g in gs:
        for n, v in k.items():
            setattr(g, n, v)
    return gs


def room(x, y, z, theme=None):
    ROOMS.append((x, y, z, theme))


def S(*a, **k):
    """A prop of things.py as part of the furniture, see dress.py."""
    import dress
    return dress.S(*a, **k)


# ---------------------------------------------------------------- doors in outer walls (used by both versions of wall())

def opening(kind, x, z, w, h, t, frame, far):
    """Parts of a door d, a roller shutter s (up when the game begins), or a glass front with a door g. Wall along X, inside = +Y."""
    import housekit as hk
    c, o = x + w / 2, []
    if kind == "d":
        n = 2 if w > 1.5 else 1
        o += hk.leaf("panel", c, z, w, h, t, "8a5a34", n)
        o += [B(c + s * (w / 2 - .04), 0, z, .08, t + .06, h, frame).nocol() for s in (-1, 1)] + [B(c, 0, z + h - .08, w, t + .06, .08, frame).nocol()]
        o += tag(far(B(c, .02, z, w - .06, .05, h - .04, "Wood")), ghost=True)
    elif kind == "s":
        o += [B(c, .04, z + h - .3, w, .03, .3, "Shutter").nocol(), B(c, -t / 2 - .1, z + h - .02, w, .28, .3, "PaintedMetal#8d9296")]
        o += [B(c + s * (w / 2 - .03), .02, z, .06, .1, h, "Steel").nocol() for s in (-1, 1)] + tag(far(B(c, .04, z, w, .03, h, "Shutter")), ghost=True) + hk.leaf("roller", c, z, w - .1, h, t, "a4a9ac", 1)
    elif kind == "g":
        d, top = 1.25, min(2.25, h - .1)
        a = (w - d) / 2
        for s in (-1, 1):
            q = c + s * (d / 2 + a / 2)
            o += [far(B(q, 0, z, a, .03, h, "Window*")), B(c + s * w / 2, 0, z, .05, .08, h, "Steel"), B(c + s * d / 2, 0, z, .05, .08, h, "Steel")] + ([B(q, 0, z, .05, .08, h, "Steel")] if a > 1.4 else [])
        o += [far(B(c, 0, z + top, d, .03, h - top, "Window*")), B(c, 0, z + top, d, .08, .05, "Steel")] + tag(far(B(c, 0, z, d, .03, top, "Window*")), ghost=True)
        o += hk.leaf("glass", c, z, d - .05, top, .0, "8d9296", 1)
    return o


# ---------------------------------------------------------------- floors, stairs, partitions

def slab(x0, x1, y0, y1, z, t, mat="Concrete", holes=()):
    """Floor plate (z = underside) with rectangular holes (x0, x1, y0, y1)."""
    xs = sorted({x0, x1, *[min(max(v, x0), x1) for h in holes for v in h[:2]]})
    out = []
    for a, b in zip(xs, xs[1:]):
        if b - a < .02:
            continue
        y = y0
        for h in sorted((h for h in holes if h[0] < (a + b) / 2 < h[1]), key=lambda h: h[2]):
            if h[2] - y > .02:
                out.append(B((a + b) / 2, (y + h[2]) / 2, z, b - a, h[2] - y, t, mat))
            y = max(y, h[3])
        if y1 - y > .02:
            out.append(B((a + b) / 2, (y + y1) / 2, z, b - a, y1 - y, t, mat))
    return out


class Flight:
    """Straight stair that climbs towards +Y (r turns it), wall on its right-hand side (x = 0), body at x -w..0; y = 0 is the first riser."""
    def __init__(s, x, y, rise, r=0, w=1.1, n=None, tread=.25, t=.15, wall=1):
        s.n = n or round(rise / .24) - 1
        s.x, s.y, s.rise, s.r, s.w, s.tread, s.t, s.wall, s.run = x, y, rise, r, w, tread, t, wall, s.n * tread
        s.h0 = max(0, s.run * (rise - t - 1.75) / rise - .45)                  # head room starts here

    def turn(s, x, y):
        a = math.radians(s.r)
        return s.x + s.wall * x * math.cos(a) - y * math.sin(a), s.y + s.wall * x * math.sin(a) + y * math.cos(a)

    @property
    def hole(s):
        (a, b), (c, d) = s.turn(.03, s.h0), s.turn(-s.w - .18, s.run)
        return min(a, c), max(a, c), min(b, d), max(b, d)

    def _at(s, gs, z):
        out = []
        for g in flat(gs):
            if s.wall < 0:
                g.scale(-1, 1, 1)
            out.append(g.rot("Z", s.r).move(s.x, s.y, z))
        return out

    def steps(s, z, mat="Wood", rail="Wood"):
        h, w = s.rise / (s.n + 1), s.w
        KEEP.extend([(*s.turn(-w / 2, -.45), z, .6), (*s.turn(-w / 2, s.run + .45), z + s.rise, .6)])
        o = [B(-w / 2, s.tread * (i + .5), h * (i + 1) - .05, w - .06, s.tread + .03, .05, mat) for i in range(s.n)]
        for x in (-.03, -w + .03):
            o.append(geo.prism([(0, 0), (s.tread, 0), (s.run + .02, s.rise - h - .05), (s.run + .02, s.rise - .06), (0, h * .8)], .05, 0, 1, mat).rot("Z", 90).move(x, 0, 0).nocol())
        o.append(geo.sweep([(-w + .03, .05, h + .85), (-w + .03, s.run, s.rise + .85)], .028, 6, rail).nocol())
        o += [B(-w + .03, y, h * (y / s.tread), .04, .04, .9, rail).nocol() for y in [s.run * k / 4 + .06 for k in range(4)]]
        return tag(s._at(o, z), inside=True)

    def guard(s, z, mat="Wood"):
        """Railing round the hole in the upper floor."""
        a, b, x = s.h0, s.run, -s.w - .2
        o = [B(x, (a + b) / 2, .86, .06, b - a, .06, mat), B(x / 2, a - .03, .86, s.w + .2, .06, .06, mat)]
        o += [B(x, a + (b - a) * k / 6, 0, .035, .035, .86, mat) for k in range(7)] + [B(x * k / 4, a - .03, 0, .035, .035, .86, mat) for k in range(4)]
        p = [geo.box(.05, b - a, .9, 0, 1, mat, True).move(x, (a + b) / 2, 0), geo.box(s.w + .2, .05, .9, 0, 1, mat, True).move(x / 2, a - .03, 0)]
        for g, q in zip(o, p):                                                # the railing stops people like a panel would
            g.col = q.col
        for g in o[2:]:
            g.nocol()
        return tag(s._at(o, z), inside=True)


def part(x, y, L, H, ops, mat="Plaster", r=0, z=0, t=.1, frame="PaintedWood#7a4a2a"):
    """Inner wall from (x, y) along +X (r = 90: along +Y) with doorways [(x, w)]."""
    o = [geo.panel(L, H, t, [(a, 0, w, min(2.15, H - .15)) for a, w in ops], 0, 1, mat)]
    for a, w in ops:
        q = math.radians(r)
        KEEP.append((x + (a + w / 2) * math.cos(q), y + (a + w / 2) * math.sin(q), z, .75))
        h = min(2.15, H - .15)
        o += [B(a + .03, 0, 0, .06, t + .05, h, frame).nocol(), B(a + w - .03, 0, 0, .06, t + .05, h, frame).nocol(), B(a + w / 2, 0, h - .06, w, t + .05, .06, frame).nocol()]
    return tag([g.rot("Z", r).move(x, y, z) for g in flat(o)], inside=True)


# ---------------------------------------------------------------- furniture: built at the origin, back to +Y, then put()

def put(gs, x, y, z=0, r=0):
    return tag([g.rot("Z", r).move(x, y, z) for g in flat(gs)], inside=True)


def soft(gs):
    return [g.nocol() for g in flat(gs)]


def legs(w, d, h, s=.05, mat="Wood"):
    return [B(a * (w / 2 - s), b * (d / 2 - s), 0, s, s, h, mat).nocol() for a in (-1, 1) for b in (-1, 1)]


def table(w=1.2, d=.7, h=.74, top="Wood", leg="Wood"):
    return [B(0, 0, h - .04, w, d, .04, top)] + legs(w, d, h - .04, .05, leg)


def chair(c="8a5a34"):
    m = f"PaintedWood#{c}"
    return soft([B(0, 0, .42, .42, .42, .04, m), B(0, .2, .5, .42, .035, .42, m)] + legs(.42, .42, .42, .04, m))


def pew(w=1.9):
    return [B(0, 0, .4, w, .5, .06, "Wood"), B(0, .24, .5, w, .05, .5, "Wood")] + legs(w, .5, .4, .07)


def stool(c="d9482b"):
    return [S("redstool")]


def dining():
    """Table of an eatery with a stool at each end. Its back stands at the wall, the cook serves from the front (-Y); only the sauces stand on it, so that there is room for the food."""
    top = tag(table(.9, .75, .74, "PaintedMetal#e9ecec", "Steel"), top=False)
    sauce = soft([geo.cylinder(.035, .15, 9, 0, 1, c).move(x, .29, .74) for x, c in ((0, "Plastic#e8b52c"), (.1, "Plastic#c9302c"), (-.1, "Clay#f0ece0"))])
    return [top[0], sauce[0], *top[1:], *sauce[1:], *[g.move(s * .64, 0, 0) for s in (-1, 1) for g in stool()]]


def stove():
    """The kitchen of an eatery: the cook stands in front of it."""
    return kitchen(1.7)


def bed(w=1.5, c="4f7fb0", post=False):
    o = [B(0, 0, .12, w, 2, .2, "Wood"), B(0, -.02, .32, w - .06, 1.92, .18, "Fabric#f2efe6"), B(0, -.35, .47, w - .02, 1.3, .06, f"Fabric#{c}").nocol(), B(0, 1.0, 0, w, .06, .95, "Wood")]
    o += soft([B(s * w / 4, .72, .5, w / 2 - .12, .36, .11, "Fabric#ffffff", .03) for s in ((-1, 1) if w > 1.2 else (0,))] + [B(a * (w / 2 - .06), b * .92, 0, .08, .08, .14, "Wood") for a in (-1, 1) for b in (-1, 1)])
    if post:                                                                  # mosquito-net frame
        o += soft([B(a * (w / 2 - .03), b * .97, .3, .04, .04, 1.7, "Wood") for a in (-1, 1) for b in (-1, 1)] + [B(0, 0, 1.98, w, 2, .03, "Fabric#eef2f2")])
    return o


def wardrobe(w=1.2, h=2, m="Wood"):
    return [B(0, 0, 0, w, .55, h, m)] + soft([B(s * w / 4, -.285, .1, w / 2 - .04, .02, h - .16, m + ("#e6c9a0" if "#" not in m else "")) for s in (-1, 1)] + [B(s * .05, -.31, h * .5, .02, .03, .16, "Steel") for s in (-1, 1)])


def sofa(w=1.8, c="7a8f6a"):
    m = f"Fabric#{c}"
    return [B(0, 0, .08, w, .8, .34, m, .03), B(0, .32, .4, w, .2, .45, m, .03)] + soft([B(s * (w / 2 - .08), -.04, .4, .16, .72, .2, m, .03) for s in (-1, 1)])


def tv(w=1.3):
    return [B(0, 0, 0, w, .4, .5, "Wood")] + [S("retrotv", 0, .03, .5)]


def shelf(w=1.2, h=1.8, k=0, d=.38, n=4, m="PaintedMetal#dfe5e8", both=False):
    """Shop shelf full of goods."""
    o = [B(0, 0 if both else d / 2 - .015, 0, w, .03, h, m), B(0, 0, 0, w, d, .1, m)]
    o[0].col = geo.box(w, d, h, 0, 1, m, True).col
    o += soft([B(s * (w / 2 - .015), 0, 0, .03, d, h, m) for s in (-1, 1)])
    for i in range(n):
        z = .1 + (h - .15) * i / n
        o += soft([B(0, 0, z + .0, w - .04, d - .02, .025, m)] if i else [])
        q, x, j = (h - .15) / n, -w / 2 + .05, 0
        while x < w / 2 - .12:
            a = min(w / 2 - .05 - x, .24 + .09 * ((i * 5 + j * 3 + k) % 4))
            o += soft([B(x + a / 2, -.02, z + .025, a - .02, d * .74, q * (.5 + .09 * ((i + j * 2 + k) % 4)), f"Plastic#{GOODS[(i * 3 + j + k) % 8]}")])
            x, j = x + a, j + 1
    return o


def books(w=1.2, h=1.9, k=0):
    return shelf(w, h, k, .32, 5, "Wood")


def counter(w=1.8, c="b98a5a", till=True):
    o = [B(0, 0, 0, w, .55, .92, f"PaintedWood#{c}"), B(0, 0, .92, w + .08, .63, .05, "PaintedMetal#e8e8e4")]
    return o + ([S("cashregister", -w / 4, 0, .97, 180)] if till else [])


def glasscase(w=1.4, k=0):
    return [B(0, 0, 0, w, .5, .55, "PaintedMetal#c9a24a" if k == 2 else "PaintedMetal#dfe5e8"), B(0, 0, .56, w, .5, .4, "Glass#dff0f2")] + soft([B(-w / 2 + .15 + i * .22, 0, .58, .14, .3, .1 + .05 * (i % 3), "Gold" if k == 2 else f"Plastic#{GOODS[(i + k) % 8]}") for i in range(int((w - .1) / .22))])


def fridge(w=.7, glass=False):
    if not glass:
        return [S("retrofridge")]
    return [B(0, 0, 0, w, .65, 1.75, "PaintedMetal#eef1f1")] + soft([B(0, -.34, .12, w - .1, .02, 1.5, "Window*"), B(w / 2 - .08, -.36, .9, .03, .04, .4, "Steel")])


def kitchen(w=1.8):
    o = [B(0, 0, 0, w, .58, .85, "PaintedWood#d8cdb8"), B(0, 0, .85, w + .02, .62, .04, "Concrete#d5d0c8")]
    return o + soft([B(-w / 4, 0, .89, .62, .36, .07, "Steel"), *[geo.cylinder(.09, .03, 8, 0, 1, "Rubber").move(-w / 4 + s * .16, 0, .96) for s in (-1, 1)],
                    B(w / 4, 0, .86, .5, .4, .045, "Steel#8d9296"), geo.sweep([(w / 4, .22, .89), (w / 4, .22, 1.15), (w / 4, .05, 1.15)], .015, 5, "Steel"), B(0, .16, 1.5, w, .3, .55, "PaintedWood#e6dcc6")]) + [S("ricecooker", .02, .1, .89, k=.8), S("wok", -w / 4 - .16, -.02, .985, 90), S("stockpot", -w / 4 + .17, 0, .99, 90, .8)]


def desk(w=1.2, pc=True, c="c79a62"):
    o = [B(0, 0, .7, w, .62, .04, f"PaintedWood#{c}"), B(w / 2 - .2, 0, 0, .36, .55, .7, "PaintedMetal#c9ced0")] + soft([B(-w / 2 + .04, 0, 0, .04, .55, .7, "PaintedMetal#c9ced0")])
    o[0].col = geo.box(w, .62, .74, 0, 1, "Wood", True).col
    return o + (soft([B(-.1, .14, .84, .5, .04, .32, "Plastic#15181b"), B(-.1, .115, .87, .46, .01, .26, "Window*"), B(-.1, .16, .74, .18, .14, .1, "Plastic#15181b"), B(-.1, -.14, .74, .42, .15, .025, "Plastic#30343a")]) if pc else [])


def lamp(z, w=1.1):
    return soft([B(0, 0, z - .06, w, .12, .05, "PaintedMetal#fff4d2*")])


def picture(w=.6, h=.45, c="7fa6b8"):
    return soft([B(0, 0, 0, w, .03, h, "Wood"), B(0, -.02, .04, w - .08, .02, h - .08, f"Fabric#{c}")])


def rug(w, d, c="a5432f"):
    return soft([B(0, 0, 0, w, d, .012, f"Fabric#{c}"), B(0, 0, .002, w - .25, d - .25, .013, "Fabric#e3cfa0")])


def plant():
    return [geo.lathe([(0, 0), (.13, 0), (.19, .32), (.16, .32), (0, .28)], 9, "Clay#b5623a").nocol()] + soft([geo.sphere(.24, 7, 5, "Leaf#7fae5a", 1.3).move(0, 0, .58)])


def jar(h=.9):
    return [S("dragonjar", k=h / .86)]


def sacks(nx, ny, n=3, c="e9dfc4"):
    return [B((i - (nx - 1) / 2) * .82, (j - (ny - 1) / 2) * .56 + .04 * (k % 2), .32 * k, .78, .5, .31, f"Fabric#{c}", .06) for i in range(nx) for j in range(ny) for k in range(max(1, n - (i + j) % 2))]


def rack(w=1.4, k=0):
    """Clothes on a rail."""
    o = soft([B(s * w / 2, 0, 0, .04, .45, .04, "Steel") for s in (-1, 1)] + [B(s * w / 2, 0, 0, .03, .03, 1.5, "Steel") for s in (-1, 1)] + [B(0, 0, 1.48, w, .03, .03, "Steel")])
    o += soft([B(-w / 2 + .12 + i * .13, 0, .72 + .08 * (i % 3), .06, .42, .74 - .08 * (i % 3), f"Fabric#{GOODS[(i + k) % 8]}") for i in range(int(w / .13) - 1)])
    o[0].col = geo.box(w, .4, 1.4, 0, 1, "Steel", True).col
    return o


def mat_low(k=0):
    """Low table with floor cushions."""
    o = [B(0, 0, .28, .9, .6, .04, "Wood")] + legs(.9, .6, .28, .06) + soft([B(x, y, 0, .4, .4, .08, f"Fabric#{GOODS[(k + i) % 8]}", .02) for i, (x, y) in enumerate(((-.8, 0), (.8, 0), (0, -.65), (0, .65)))])
    return o + soft([geo.cylinder(.09, .06, 9, 0, 1, "Clay#e8e0d0").move(-.2, .05, .32), geo.cylinder(.06, .16, 8, 0, 1, "Steel").move(.2, 0, .32)])


# ---------------------------------------------------------------- rooms of the shop-houses

def shop_room(kind, x, z, d, h):
    """Ground floor of a 4 m unit, centre x; stairs are at the back on the right."""
    f, o = -d / 2 + .2, []
    if kind == "food":
        for i in range(2):
            y = f + 2.0 + i * 1.9
            o += put(table(.9, .75, .74, "PaintedMetal#e9ecec", "Steel"), x - 1.05, y, z) + sum([put(stool(GOODS[i]), x - 1.05 + a, y + b, z) for a, b in ((0, -.6), (0, .6))], [])
            o += soft(put([geo.cylinder(.05, .16, 7, 0, 1, "Plastic#e8b52c"), geo.cylinder(.1, .07, 9, 0, 1, "Clay#f0ece0").move(.2, .1, 0)], x - 1.05, y, z + .74))
        o += put([S("bamboolamp")], x - 1.05, f + 2.95, z + h - .18) + put(kitchen(1.7), x + .9, f + 4.9, z, -90) + put(glasscase(1.2, 1), x + 1.3, f + 1.4, z, 90)
    elif kind == "clothes":
        o += put(rack(1.6, 0), x - 1.45, f + 1.8, z, 90) + put(rack(1.6, 3), x - 1.45, f + 4.0, z, 90) + put(rack(1.5, 5), x + 1.45, f + 2.0, z, 90) + put(counter(1.4, "d9b7a0"), x + 1.3, f + 4.4, z, 90)
        o += put(soft([B(0, 0, .2, .7, .03, 1.7, "Window")]), x - 1.8, f + 5.6, z, 90)
    elif kind == "gold":
        o += [g for i in range(3) for g in put(glasscase(1.5, 2), x - 1.35, f + 1.5 + i * 1.55, z, 90)] + put(counter(1.4, "b3151b"), x + 1.3, f + 3.2, z, 90) + put(soft([B(0, 0, 0, 3.6, .04, 1.3, "PaintedWood#b3151b"), *[B(-1.5 + .33 * i, -.03, .2 + .4 * (i % 2), .1, .03, .5, "Gold") for i in range(10)]]), x - 1.83, f + 3.05, z + 1.25, 90)
    elif kind == "drug":
        o += put(shelf(2.2, 2, 5), x - 1.65, f + 2.0, z, 90) + put(shelf(2.2, 2, 2), x - 1.65, f + 4.4, z, 90) + put(glasscase(1.6, 6), x + 1.3, f + 1.7, z, 90) + put(counter(1.4, "e8f0ea"), x + 1.3, f + 4.2, z, 90)
    elif kind == "repair":
        o += put([S("workbench")], x - 1.5, f + 2.2, z, 90) + put([S("vise", .5, -.08), S("drill", 0, .05, r=60), S("drillpress", -.5, 0)], x - 1.5, f + 2.2, z + .86, 90) + put(shelf(1.8, 1.8, 1, .4, 4, "PaintedMetal#7a4a2a"), x - 1.6, f + 4.6, z, 90) + put([S("bigtyre")], x + 1.55, f + 1.4, z)
        o += put([S("toolcabinet")], x + 1.6, f + 3.2, z, -90)
    else:
        o += put(shelf(2, 1.8, 0), x - 1.65, f + 1.9, z, 90) + put(shelf(2, 1.8, 3), x - 1.65, f + 4.1, z, 90) + put(shelf(1.6, 1.3, 6, .6, 3, both=True), x + .15, f + 3.0, z, 90) + put(fridge(.8, True), x + 1.5, f + 4.6, z, -90) + put(counter(1.3), x + 1.45, f + 1.6, z, 90)
    o += put(lamp(h - .16), x, f + 2.6, z) + put(lamp(h - .16), x - .6, 3, z)
    o += put([B(0, 0, 0, .9, .55, .45, "Clay#e8e4da")] + soft([geo.cylinder(.2, .36, 10, 0, 1, "Clay#f4f2ec").move(.9, 0, 0)]), x - 1.2, d / 2 - .6, z)      # washing corner
    return o


def flat_room(i, x, z, d, h, wood=False):
    """Upper floor of a unit: bedroom in front, living room behind the partition."""
    f, m = -d / 2 + .2, "PaintedWood#d8c3a0" if wood else "Plaster#e9e2d2"
    c = ("4f7fb0", "b0624f", "6a8f5a", "8a6aa0")[i % 4]
    o = part(x - 1.92, -.7, 3.84, h - .17, [(1.55, 1.0)], m, z=z)
    o += put(bed(1.4, c), x - 1.15, f + 3.1, z) + put(wardrobe(1.1), x + 1.55, f + 3.0, z, -90) + put(rug(1.2, 1.6, c), x + .5, f + 1.6, z)
    o += put(sofa(1.7, ("7a8f6a", "9a5f4a", "5f7f9a", "b09a5a")[i % 4]), x - 1.45, 1.4, z, 90) + put(tv(1.1), x - 1.15, -.42, z, 180) + put(kitchen(1.7), x - 1.0, d / 2 - .5, z)
    o += put(picture(), x - 1.85, 3.4, z + 1.4, 90) + put(lamp(h - .16), x, f + 2.4, z) + put(lamp(h - .16), x - .7, 2, z)
    return o
