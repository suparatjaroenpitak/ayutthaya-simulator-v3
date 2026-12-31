"""Puts the props of things.py into the rooms: on table tops, along walls, on walls. The rules come from the gamedev skill (set dressing):
things belong to the use of the room, stand in groups, a little turned, and nothing may block a door, a stair or a way through.
Every room keeps the same walkable cells as before, apart from the place of the prop itself."""
import math
import numpy as np
from mathutils import Matrix, Vector
from im3d import geo
import interiors as it
import things

C = .15                                          # size of a floor cell
THEMES = {   # f = on the floor along the walls, t = on tables and counters, w = on the wall, n = props per ten square metres of floor
    "home": dict(n=8, f="rattanchair glasscabinet sewing dragonjar cushion bougain_pot woodtable reedmat bookshelf standfan palmpot plantstand woodstool retrotv broomset basketstack nightstand", t="radio tablefan telephone tiffin waterfilter kettle ricecooker teajar flowervase bookstack teaset fruitbowl mealset", w="wallclock shutters picchedi picriver picflower calendar wallshelf mirror clothesrail ngophat wallfan"),
    "bed": dict(n=7, f="rattanchair cushion sewing reedmat backpack woodtable bedroll nightstand standfan bookshelf woodstool palmpot laundryrack sandals", t="tablefan radio telephone compass flowervase bookstack teaset", w="wallclock shutters mirror clothesrail picflower picriver calendar wallshelf picchedi"),
    "kitchen": dict(n=8, f="ricesack dragonjar glasscabinet cooler redstool stepladder woodstool broomset basketstack retrofridge woodtable", t="ricecooker steamer mortar tiffin kettle waterfilter stockpot leafpacket bottles mealset fruitbowl teaset", w="wallclock platerack wallshelf calendar platerack picflower"),
    "thai": dict(n=8, f="cushion dragonjar reedmat glasscabinet rattanchair fishtrap rabbit fern basketstack woodstool palmpot standfan broomset woodtable", t="tiffin kettle mortar radio waterfilter steamer teaset flowervase fruitbowl mealset", w="wallclock shutters ngophat picchedi picriver calendar wallshelf mirror platerack"),
    "hut": dict(n=9, f="fishtrap rabbit reedmat ricesack bedroll firewood lantern basketstack woodstool broomset dragonjar", t="tiffin kettle lantern mortar radio canteen mealset", w="wallclock ngophat calendar wallshelf clothesrail platerack"),
    "terrace": dict(n=6, f="bougain_pot campchair fern woodtable cooler plantstand sandals laundryrack dragonjar rattanchair broomset woodstool palmpot reedmat basketstack bicycle", t="teaset tiffin fruitbowl flowervase", w="ngophat wallshelf"),
    "front": dict(n=3.5, f="bench bougain_pot palmpot plantstand fern bin dragonjar bougain_pot bench", t="flowervase", w="noticeboard"),
    "food": dict(n=8, f="cooler redstool ricesack pinecrate extinguisher displaycase bananas woodstool woodtable standfan basketstack broomset retrofridge", t="teajar steamer leafpacket mortar iceshaver bananas mangoes scale bottles mealset fruitbowl teaset", w="wallclock menuboard calendar wallfan platerack picriver menuboard"),
    "goods": dict(n=8, f="ricesack cooler pinecrate crate extinguisher displaycase stepladder basketstack standfan broomset woodstool drum", t="cashregister scale radio tablefan telephone mangoes bottles fruitbowl", w="wallclock calendar noticeboard wallshelf wallfan ngophat"),
    "clothes": dict(n=7, f="sewing rattanchair extinguisher displaycase standfan woodstool palmpot woodtable", t="cashregister telephone tablefan flowervase", w="wallclock mirror clothesrail picflower clothesrail calendar"),
    "gold": dict(n=6, f="rattanchair extinguisher bougain_pot palmpot displaycase standfan woodstool", t="scale cashregister telephone flowervase", w="wallclock mirror picchedi calendar picriver"),
    "drug": dict(n=6.5, f="extinguisher rattanchair glasscabinet stepladder standfan palmpot woodstool displaycase", t="cashregister firstaid scale telephone bottles deskfiles", w="wallclock calendar wallshelf noticeboard picflower"),
    "repair": dict(n=8, f="toolcabinet compressor bigtyre trolleyjack drum generator stepladder extinguisher workbench woodstool standfan broomset", t="vise drill hardhat flashlight radio drillpress ropebundle", w="wallclock calendar noticeboard wallfan"),
    "office": dict(n=5, f="extinguisher bougain_pot bin fern glasscabinet woodtable rattanchair bench crate bookshelf palmpot standfan bookshelf", t="telephone tablefan radio firstaid typewriter deskfiles bookstack flowervase teaset", w="wallclock noticeboard calendar picchedi picriver wallfan"),
    "school": dict(n=4.6, f="extinguisher glasscabinet fern bin backpack woodtable bench firstaid bookshelf palmpot standfan broomset bookshelf", t="bookstack bookstack compass bookstack deskfiles bookstack flowervase", w="wallclock noticeboard calendar picchedi picriver wallfan picflower"),
    "depot": dict(n=5.5, f="forklift palletjack crate drum ibc cabledrum bigtyre workbench toolcabinet compressor generator pallet wheelbarrow stepladder trolleyjack extinguisher ricesack broomset", t="telephone hardhat drill vise ropebundle flashlight drillpress radio deskfiles", w="wallclock noticeboard calendar wallfan"),
    "guns": dict(n=5.5, f="backpack crate bedroll extinguisher toolcabinet stepladder campchair standfan woodstool", t="binoculars flashlight compass canteen cashregister campstove deskfiles", w="wallclock noticeboard calendar picriver"),
    "den": dict(n=4.6, f="drum crate rattanchair cooler extinguisher bin cabledrum scooter bench standfan woodstool palmpot broomset", t="telephone radio tablefan flashlight cashregister bottles teaset", w="wallclock picriver mirror wallfan calendar"),
    "gas": dict(n=7, f="drum extinguisher trolleyjack bigtyre toolcabinet cooler compressor standfan broomset", t="cashregister radio telephone bottles", w="wallclock calendar noticeboard"),
    "station": dict(n=5.5, f="backpack extinguisher bougain_pot postbox bench shoulderpole cooler bin bicycle palmpot basketstack standfan", t="telephone cashregister firstaid scale typewriter deskfiles", w="wallclock noticeboard picchedi calendar picriver wallfan"),
    "police": dict(n=5.5, f="cone barrier extinguisher glasscabinet fern bin bench bookshelf standfan palmpot", t="telephone flashlight firstaid radio tablefan typewriter deskfiles teaset", w="wallclock noticeboard calendar wallfan picriver"),
    "temple": dict(n=2.4, f="cushion reedmat dragonjar fern extinguisher palmpot standfan broomset", t="flowervase", w="wallclock"),
    "barn": dict(n=6.5, f="ricesack fishtrap wheelbarrow shoulderpole firewood stepladder crate pallet basketstack broomset", t="scale ropebundle lantern", w="ngophat"),
    "mill": dict(n=4.5, f="pallet palletjack drum ricesack toolcabinet compressor wheelbarrow stepladder extinguisher forklift generator broomset basketstack", t="telephone scale tablefan hardhat deskfiles", w="wallclock noticeboard calendar"),
    "market": dict(n=0, f="", t="scale mangoes bananas pinecrate leafpacket mortar teajar steamer iceshaver tiffin wok bottles fruitbowl basketstack mealset", w=""),
}
HANG = dict(wallclock=2.05, shutters=.85, picchedi=1.45, picriver=1.45, picflower=1.35, calendar=1.4, wallshelf=1.35, mirror=1.2, ngophat=1.5, wallfan=1.85, clothesrail=1.0, noticeboard=1.2, menuboard=1.15, platerack=1.25)      # height over the floor
HOUSE = {"shop3": "home", "shop4": "home", "shopwood": "home", "modern": "home", "thai": "thai", "woodhouse": "home", "store": "goods", "office": "office", "school": "school", "warehouse": "depot", "gas": "gas",
         "station": "station", "policestation": "police", "gunshop": "guns", "den": "den", "ubosot": "temple", "bophit": "temple", "hut": "hut", "barn": "barn", "mill": "mill", "market": "market"}
TOPS = {"woodtable": (.74, 2), "workbench": (.86, 2), "displaycase": (.9, 1), "crate": (.9, 1), "nightstand": (.545, 0), "bookshelf": (1.5, 1), "drum": (.88, 1)}      # props that carry others: height, how many
LOOSE = {"rattanchair", "redstool", "campchair", "backpack", "cooler", "fishtrap", "crate", "ricesack", "drum", "woodstool", "sandals", "basketstack", "standfan", "palmpot"}   # nobody puts these down exactly square


class Slot(geo.Geo):
    """A prop that stands in a building: the game draws the prop's own mesh there."""
    def __init__(s, name, solid=None):
        s.name, s.mat, s.M = name, "Slot", Matrix()
        lo, hi = things.extent(name)
        s.box = Vector(lo), Vector(hi)
        s.solid = name in things.SOLID if solid is None else solid

    def xform(s, m):
        s.M = m @ s.M
        return s

    def move(s, x=0, y=0, z=0):
        return s.xform(Matrix.Translation((x, y, z)))

    def rot(s, axis, deg, at=(0, 0, 0)):
        return s.xform(Matrix.Rotation(math.radians(deg), 4, axis))

    def scale(s, x=1, y=1, z=1):
        s.M = s.M @ Matrix.Scale(min(abs(x), abs(y), abs(z)), 4)
        return s

    def nocol(s):
        s.solid = False
        return s

    def bounds(s):
        a, b = s.box
        p = np.array([s.M @ Vector((x, y, z)) for x in (a.x, b.x) for y in (a.y, b.y) for z in (a.z, b.z)])
        return p.min(0), p.max(0)

    @property
    def col(s):
        if not s.solid:
            return []
        a, b = s.bounds()
        b[2] = min(b[2], a[2] + 1.75)
        return [geo.corners(a, b)]

    def row(s):
        """[model, x, y, z, yaw, scale] in the axes of the game."""
        p, f = s.M.translation, s.M.to_3x3() @ Vector((1, 0, 0))
        return [s.name, round(p.x, 3), round(p.z, 3), round(-p.y, 3), round(math.atan2(f.y, f.x), 3), round(f.length, 3)]


def S(name, x=0, y=0, z=0, r=0, k=1, solid=None):
    q = Slot(name, solid)
    if k != 1:
        q.scale(k, k, k)
    return q.rot("Z", r).move(x, y, z)


def spread(mask, stop, n=10000):
    """Flood fill."""
    for _ in range(n):
        q = mask.copy()
        q[1:] |= mask[:-1]
        q[:-1] |= mask[1:]
        q[:, 1:] |= mask[:, :-1]
        q[:, :-1] |= mask[:, 1:]
        q &= ~stop
        if (q == mask).all():
            break
        mask = q
    return mask


def dress(name, geos, rooms):
    """-> the extra slots of a building; rooms = [(x, y, z, theme or None)]."""
    if name not in HOUSE and not name.startswith("h"):
        return []
    rng, out = np.random.default_rng(sum(map(ord, name)) + 5), []
    real = [g for g in geos if not getattr(g, "ghost", False)]
    bnd = np.array([[*g.bounds()[0], *g.bounds()[1]] for g in real])
    col = np.array([[*np.array(c).min(0), *np.array(c).max(0)] for g in real for c in g.col])
    out_ = np.array([not getattr(g, "inside", False) for g in real for c in g.col])
    ghost = np.array([[*g.bounds()[0], *g.bounds()[1]] for g in geos if getattr(g, "ghost", False) and not getattr(g, "win", False)]).reshape(-1, 6)
    panes = [g.bounds() for g in geos if getattr(g, "win", False) and getattr(g, "far", None) == "pane"]
    bags = {}

    def draw(th, kind):
        """Next prop of a shuffled bag, so that a building shows all of its kinds before one comes back."""
        L = THEMES[th][kind].split()
        if not L:
            return None
        q = bags.setdefault((th, kind), [])
        if not q:
            q += list(rng.permutation(L))
        return str(q.pop())

    x0, y0 = bnd[:, :2].min(0) - 1
    nx, ny = (int(v / C) + 1 for v in bnd[:, 3:5].max(0) + 1 - (x0, y0))
    X, Y = x0 + (np.arange(nx) + .5) * C, y0 + (np.arange(ny) + .5) * C

    def paint(m, b, e=0.):
        i0, j0 = (max(0, int(v)) for v in np.floor((b[:2] - e - (x0, y0)) / C + .5))
        i1, j1 = (max(0, int(v)) for v in np.floor((b[3:5] + e - (x0, y0)) / C + .5))
        m[i0:max(i1, i0 + 1), j0:max(j1, j0 + 1)] = True

    def bag_wall(w, z0, z1, tall, x, y, r):
        """Is there a flat wall behind (x, y) over the whole width ? r = direction of the back."""
        a = math.radians(r)
        u, v = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a)))
        for t in np.linspace(-w / 2, w / 2, max(3, int(w / .2) + 1)):
            p = np.array((x, y)) + u * t + v * .04
            for z in (z0, (z0 + z1) / 2, z1):
                if not (((tall[:, :2] < p) & (tall[:, 3:5] > p)).all(1) & (tall[:, 2] < z) & (tall[:, 5] > z)).any():
                    return False
        return True

    for z in sorted({r[2] for r in rooms}):
        R = [r for r in rooms if r[2] == z]
        low = (bnd[:, 2] < z + 1.75) & (bnd[:, 5] > z + .06)
        stop, walk0, keep = np.zeros((nx, ny), bool), np.zeros((nx, ny), bool), np.zeros((nx, ny), bool)
        solid = col[(col[:, 2] < z + 1.7) & (col[:, 5] > z + .3)]
        tall = col[(col[:, 5] - col[:, 2] > 1.9) & (np.minimum(col[:, 3] - col[:, 0], col[:, 4] - col[:, 1]) < np.where(out_, 1.3, .16)) & (col[:, 2] < z + 1) & (col[:, 5] > z + 1)]
        for g, b in zip(real, bnd):
            if g.col and not isinstance(g, Slot):
                continue
            if b[2] < z + (1.75 if getattr(g, "inside", False) else 1.5) and b[5] > z + .06 and min(b[3] - b[0], b[4] - b[1]) < 4 and not (b[5] - b[2] > .4 and min(b[3] - b[0], b[4] - b[1]) > 1.2 and not getattr(g, "inside", False)):      # low eaves are no obstacle
                paint(stop, b, .02)
        ground = np.zeros((nx, ny), bool)                          # nothing floats: there has to be a floor below
        for b in col[np.abs(col[:, 5] - z) < .12]:
            paint(ground, b)
        stop |= ~ground
        for b in solid:
            paint(stop, b)
            paint(walk0, b, .37)
        door = np.zeros((nx, ny), bool)
        for b in ghost[(ghost[:, 2] < z + 1) & (ghost[:, 5] > z + 1)]:
            paint(door, b, .12)
            paint(keep, b, 1.0)
        for x, y, zz, r in it.KEEP:
            if abs(zz - z) < .3:
                paint(keep, np.array((x, y, 0, x, y, 0)), r)
        seed = lambda r: (int((r[0] - x0) / C), int((r[1] - y0) / C))  # noqa: E731
        reach, roots = np.zeros((nx, ny), bool), []                # one starting point for all rooms that hang together: a way between two of them must stay open
        for r in R:
            paint(keep, np.array((r[0], r[1], 0, r[0], r[1], 0)), .45)
            i, j = seed(r)
            m = np.zeros((nx, ny), bool)
            m[i - 1:i + 2, j - 1:j + 2] = True
            m &= ~walk0
            if m.any() and not (reach & m).any():
                roots.append((i, j))
                reach |= spread(m, walk0)
        # which room a cell belongs to: all rooms grow at the same speed, closed doors hold them back
        own, wall = np.full((nx, ny), -1), walk0.copy()
        wall |= door
        wall_ = np.zeros((nx, ny), bool)
        for b in solid[(solid[:, 5] - solid[:, 2]) > 1.9]:
            paint(wall_, b)
        for b in col[out_ & (col[:, 2] < z + 1.2) & (col[:, 5] > z + .1) & (col[:, 5] - col[:, 2] > .25)]:       # below the windows
            paint(wall_, b)
        for g, b in zip(real, bnd):
            if g.mat.startswith("Window") and not getattr(g, "inside", False) and b[2] < z + 1.7 and b[5] > z + .1:
                paint(wall_, b, .03)
        for a, b in panes:
            if a[2] < z + 1.7 and b[2] > z + .1:
                paint(wall_, np.array([*a, *b]), .03)
        wall_ |= door
        for n, r in enumerate(R):
            own[seed(r)] = n

        def grow(own, steps=400):
            for _ in range(steps):
                q = own.copy()
                for a, b in (((slice(1, None),), (slice(None, -1),)), ((slice(None, -1),), (slice(1, None),)), ((slice(None), slice(1, None)), (slice(None), slice(None, -1))), ((slice(None), slice(None, -1)), (slice(None), slice(1, None)))):
                    m = (q[a] < 0) & (own[b] >= 0) & ~wall_[a]
                    q[a] = np.where(m, own[b], q[a])
                if (q == own).all():
                    break
                own = q
            return own

        own = grow(own)
        # the terrace, balcony or pavement outside a door is a room of its own; the top of its steps stays free
        for b in col[(col[:, 5] > z - .42) & (col[:, 5] < z - .08) & (np.minimum(col[:, 3] - col[:, 0], col[:, 4] - col[:, 1]) < .62)]:
            paint(keep, b, .45)
        first = len(R)
        if name != "market":
            for b in ghost[(ghost[:, 2] < z + 1) & (ghost[:, 5] > z + 1)]:
                c, thin = (b[:2] + b[3:5]) / 2, int(b[3] - b[0] > b[4] - b[1])
                for sg in (-1, 1):
                    p = c.copy()
                    p[thin] += sg * .85
                    i, j = seed(p)
                    if 0 < i < nx - 1 and 0 < j < ny - 1 and own[i, j] < 0 and ground[i, j] and not walk0[i, j]:
                        R.append((p[0], p[1], z, "front" if name in ("ubosot", "bophit", "office", "school", "station", "policestation") else "terrace"))
                        own[i, j] = len(R) - 1
                        own = grow(own, 60)
                        if not reach[i, j]:
                            m = np.zeros((nx, ny), bool)
                            m[i, j] = True
                            roots.append((i, j))
                            reach |= spread(m, walk0)
        theme = lambda n: R[n][3] or HOUSE.get(name, "home")  # noqa: E731

        def fits(n, w, d, x, y, r, solid_):
            """The place is free, and people still get everywhere."""
            nonlocal walk0, reach
            if r % 180:
                w, d = d, w
            b = np.array((x - w / 2, y - d / 2, 0, x + w / 2, y + d / 2, 0))
            m = np.zeros((nx, ny), bool)
            paint(m, b, -.01)
            if (m & (stop | keep)).any() or (own[m] != n).any():
                return False
            q = walk0.copy()
            paint(q, b, .37)
            i = np.zeros((nx, ny), bool)
            for a, c in roots:
                i[a - 1:a + 2, c - 1:c + 2] = True
            i = spread(i & ~q, q)
            zone = np.zeros((nx, ny), bool)
            paint(zone, b, .55)
            if (reach & ~i & ~zone).any():
                return False
            walk0, reach = q, i
            stop[:] |= m
            return True

        for n in range(len(R)):
            th = THEMES[theme(n)]
            cells = np.argwhere((own == n) & ~stop & ~keep)
            area = len(cells) * C * C
            want = min(16 if n >= first else 34, int(round(th["n"] * area / 10 + .3)))
            miss = 0
            while want > 0 and miss < 46 and len(cells):
                p = draw(theme(n), "f")
                if not p:
                    break
                a, b = (np.array(v) for v in things.extent(p))
                w, d = b[0] - a[0], b[1] - a[1]
                ok = False
                for i, j in cells[rng.permutation(len(cells))[:90]]:
                    for r in rng.permutation((0, 90, 180, 270)):
                        v = np.array((-math.sin(math.radians(r)), math.cos(math.radians(r))))
                        # push the prop back against the wall behind this cell
                        P = np.array((X[i], Y[j]))
                        hit = [k for k in np.arange(0, d + .5, .05) if (((tall[:, :2] < P + v * k) & (tall[:, 3:5] > P + v * k)).all(1)).any()]
                        if not hit:
                            continue
                        q = P + v * (hit[0] - .05)
                        if not bag_wall(w * .8, z + .3, z + min(1.2, b[2]), tall, *(q + v * .03), r):
                            continue
                        c = q - v * (d / 2 + .05)
                        if fits(n, w, d + .06, *c, r, True):
                            u = np.array((math.cos(math.radians(r)), math.sin(math.radians(r))))
                            o = c - u * (a[0] + b[0]) / 2 - v * (a[1] + b[1]) / 2
                            e = rng.uniform(-9, 9) if p in LOOSE else 0
                            out.append(S(p, o[0], o[1], z, r + e))
                            for k_ in range(TOPS.get(p, (0, 0))[1]):       # and something on it
                                t = draw(theme(n), "t")
                                if t and np.subtract(*things.extent(t)[::-1])[:2].max() < min(w / TOPS[p][1], d) + .06:
                                    m = (k_ - (TOPS[p][1] - 1) / 2) * w * .5
                                    out.append(S(t, *(c + u * m), z + TOPS[p][0], r + rng.uniform(-15, 15), solid=False))
                            ok = True
                            break
                    if ok:
                        break
                want -= ok
                miss += not ok
            # clocks, pictures, shelves, on free pieces of wall
            hung, near = set(), [*bnd[(bnd[:, 2] < z + 2.6) & (bnd[:, 5] > z + .8)], *(np.array([*q.bounds()[0], *q.bounds()[1]]) for q in out)]
            for _ in range(min(9, 1 + int(area / 5)) if len(cells) and th["w"] else 0):
                p = draw(theme(n), "w")
                if p in hung:
                    continue
                a, b = (np.array(v) for v in things.extent(p))
                h, w, deep = z + HANG[p], b[0] - a[0] + .04, b[1] - a[1] + .02
                z0, z1 = h + a[2] - .04, h + b[2] + .04
                N = np.array([v for v in near if v[2] < z1 and v[5] > z0]).reshape(-1, 6)
                for i, j in cells[rng.permutation(len(cells))[:120]]:
                    r = int(rng.integers(4)) * 90
                    v, u = np.array((-math.sin(math.radians(r)), math.cos(math.radians(r)))), np.array((math.cos(math.radians(r)), math.sin(math.radians(r))))
                    P = np.array((X[i], Y[j]))
                    hit = [k for k in np.arange(0, 1.6, .02) if (((tall[:, :2] < P + v * k) & (tall[:, 3:5] > P + v * k)).all(1)).any()]
                    if not hit:
                        continue
                    q = P + v * (hit[0] - .02)
                    e = np.array((q - u * w / 2 - v * deep, q + u * w / 2 - v * deep, q - u * w / 2 - v * .02, q + u * w / 2 - v * .02))
                    lo, hi = e.min(0), e.max(0)
                    f = np.array((*(q - u * w / 2 - v * .45), *(q + u * w / 2 - v * .45)))       # and nothing tall stands in front of it
                    l2, h2 = np.minimum(lo, np.minimum(f[:2], f[2:])), np.maximum(hi, np.maximum(f[:2], f[2:]))
                    if ((N[:, :2] < h2) & (N[:, 3:5] > l2)).all(1).any() or not bag_wall(w, z0, z1, tall, *(q + v * .03), r):
                        continue
                    if any(np.all(np.array(d_[1][:2]) > lo) and np.all(np.array(d_[0][:2]) < hi) and d_[1][2] > z0 and d_[0][2] < z1 for d_ in panes):
                        continue
                    out.append(S(p, *(q + v * .012), h, r, solid=False))
                    near.append(np.array((*lo, z0, *hi, z1)))
                    hung.add(p)
                    break

        # table tops, counters, desks, stalls
        for g, b in zip(real, bnd):
            w, d, t = b[3] - b[0], b[4] - b[1], b[5]
            if isinstance(g, Slot) or not (getattr(g, "inside", False) or name == "market") or getattr(g, "top", None) is False or not z + .5 < t < z + 1.1 or min(w, d) < .4 or w * d < .24 or w * d > 6 or g.mat.split("#")[0] in ("Fabric", "Glass", "Leather", "Rubber") or len(g.bm.faces) > 60:
                continue
            i, j = min(nx - 1, max(0, int(((b[0] + b[3]) / 2 - x0) / C))), min(ny - 1, max(0, int(((b[1] + b[4]) / 2 - y0) / C)))
            k = own[i, j]
            if k < 0:
                k = min(range(len(R)), key=lambda q: math.dist(R[q][:2], ((b[0] + b[3]) / 2, (b[1] + b[4]) / 2)))
            over = [*bnd[(bnd[:, 2] < t + .5) & (bnd[:, 5] > t + .012)]]
            for _ in range(max(1, min(7, int(w * d / .2 + rng.uniform(0, .6))))):
                p = draw(theme(k), "t")
                if not p:
                    break
                lo, hi = (np.array(v) for v in things.extent(p))
                for _ in range(24):
                    r = rng.choice((0, 90, 180, 270)) if name == "market" or w < .9 or d < .9 else (0 if w > d else 90) + 180 * rng.integers(2)
                    q = S(p, 0, 0, 0, r + rng.uniform(-14, 14))
                    lo, hi = q.bounds()
                    m = (hi - lo)[:2]
                    if (m > np.array((w, d)) - .03).any():
                        continue
                    c = rng.uniform(b[:2] + m / 2 + .012, b[3:5] - m / 2 - .012) - (lo + hi)[:2] / 2
                    A, D = lo[:2] + c - .015, hi[:2] + c + .015
                    if any((v[0] < D[0]) & (v[3] > A[0]) & (v[1] < D[1]) & (v[4] > A[1]) for v in over):
                        continue
                    q.move(*c, t - lo[2]).nocol()
                    out.append(q)
                    over.append(np.array((*A, t, *D, t + .5)))
                    break
        # what the floor above needs to know
        real += [o for o in out if o not in real]
        bnd = np.array([[*g.bounds()[0], *g.bounds()[1]] for g in real])
    return out
