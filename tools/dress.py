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
    "home": dict(n=4.2, f="rattanchair glasscabinet sewing dragonjar cushion bougain_pot woodtable reedmat", t="radio tablefan telephone tiffin waterfilter kettle ricecooker teajar", w="wallclock shutters"),
    "bed": dict(n=3.2, f="rattanchair cushion sewing reedmat backpack woodtable bedroll", t="tablefan radio telephone compass", w="wallclock shutters"),
    "kitchen": dict(n=4.2, f="ricesack dragonjar glasscabinet cooler redstool stepladder", t="ricecooker steamer mortar tiffin kettle waterfilter stockpot leafpacket", w="wallclock"),
    "thai": dict(n=5, f="cushion dragonjar reedmat glasscabinet rattanchair fishtrap rabbit fern", t="tiffin kettle mortar radio waterfilter steamer", w="wallclock shutters"),
    "hut": dict(n=4.5, f="fishtrap rabbit reedmat ricesack bedroll firewood lantern", t="tiffin kettle lantern mortar radio canteen", w="wallclock"),
    "terrace": dict(n=3.5, f="bougain_pot campchair fern woodtable cooler", t="", w=""),
    "food": dict(n=4, f="cooler redstool ricesack pinecrate extinguisher displaycase bananas", t="teajar steamer leafpacket mortar iceshaver bananas mangoes scale", w="wallclock"),
    "goods": dict(n=4, f="ricesack cooler pinecrate crate extinguisher displaycase stepladder", t="cashregister scale radio tablefan telephone mangoes", w="wallclock"),
    "clothes": dict(n=3.2, f="sewing rattanchair extinguisher displaycase", t="cashregister telephone tablefan", w="wallclock"),
    "gold": dict(n=3, f="rattanchair extinguisher bougain_pot", t="scale cashregister telephone", w="wallclock"),
    "drug": dict(n=3, f="extinguisher rattanchair glasscabinet stepladder", t="cashregister firstaid scale telephone", w="wallclock"),
    "repair": dict(n=5.0, f="toolcabinet compressor bigtyre trolleyjack drum generator stepladder extinguisher", t="vise drill hardhat flashlight radio drillpress", w="wallclock"),
    "office": dict(n=2.8, f="extinguisher bougain_pot bin fern glasscabinet woodtable rattanchair bench crate", t="telephone tablefan radio firstaid", w="wallclock"),
    "school": dict(n=2.6, f="extinguisher glasscabinet fern bin backpack woodtable bench firstaid", t="compass radio tablefan telephone", w="wallclock"),
    "depot": dict(n=4.2, f="forklift palletjack crate drum ibc cabledrum bigtyre workbench toolcabinet compressor generator pallet wheelbarrow stepladder trolleyjack extinguisher ricesack", t="telephone hardhat drill vise ropebundle flashlight drillpress radio", w="wallclock"),
    "guns": dict(n=3.4, f="backpack crate bedroll extinguisher toolcabinet stepladder campchair", t="binoculars flashlight compass canteen cashregister campstove", w="wallclock"),
    "den": dict(n=2.6, f="drum crate rattanchair cooler extinguisher bin cabledrum scooter bench", t="telephone radio tablefan flashlight cashregister", w="wallclock"),
    "gas": dict(n=4, f="drum extinguisher trolleyjack bigtyre toolcabinet cooler compressor", t="cashregister radio telephone", w="wallclock"),
    "station": dict(n=3, f="backpack extinguisher bougain_pot postbox bench shoulderpole cooler bin bicycle", t="telephone cashregister firstaid scale", w="wallclock"),
    "police": dict(n=3.2, f="cone barrier extinguisher glasscabinet fern bin bench", t="telephone flashlight firstaid radio tablefan", w="wallclock"),
    "temple": dict(n=1.4, f="cushion reedmat dragonjar fern extinguisher", t="", w="wallclock"),
    "barn": dict(n=3.6, f="ricesack fishtrap wheelbarrow shoulderpole firewood stepladder crate pallet", t="scale ropebundle lantern", w=""),
    "mill": dict(n=2.6, f="pallet palletjack drum ricesack toolcabinet compressor wheelbarrow stepladder extinguisher forklift generator", t="telephone scale tablefan hardhat", w="wallclock"),
    "market": dict(n=0, f="", t="scale mangoes bananas pinecrate leafpacket mortar teajar steamer iceshaver tiffin wok", w=""),
}
HOUSE = {"shop3": "home", "shop4": "home", "shopwood": "home", "modern": "home", "thai": "thai", "woodhouse": "home", "store": "goods", "office": "office", "school": "school", "warehouse": "depot", "gas": "gas",
         "station": "station", "policestation": "police", "gunshop": "guns", "den": "den", "ubosot": "temple", "bophit": "temple", "hut": "hut", "barn": "barn", "mill": "mill", "market": "market"}
TOPS = {"woodtable": (.74, 2), "workbench": (.86, 2), "displaycase": (.9, 1), "crate": (.9, 1), "glasscabinet": (1.74, 0)}      # props that carry others: height, how many
LOOSE = {"rattanchair", "redstool", "campchair", "backpack", "cooler", "fishtrap", "crate", "ricesack", "drum"}   # nobody puts these down exactly square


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
    ghost = np.array([[*g.bounds()[0], *g.bounds()[1]] for g in geos if getattr(g, "ghost", False)]).reshape(-1, 6)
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
            if b[2] < z + (1.75 if getattr(g, "inside", False) else 1.5) and b[5] > z + .06 and min(b[3] - b[0], b[4] - b[1]) < 4:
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
        wall_ |= door
        for n, r in enumerate(R):
            own[seed(r)] = n
        for _ in range(400):
            q = own.copy()
            for a, b in (((slice(1, None),), (slice(None, -1),)), ((slice(None, -1),), (slice(1, None),)), ((slice(None), slice(1, None)), (slice(None), slice(None, -1))), ((slice(None), slice(None, -1)), (slice(None), slice(1, None)))):
                m = (q[a] < 0) & (own[b] >= 0) & ~wall_[a]
                q[a] = np.where(m, own[b], q[a])
            if (q == own).all():
                break
            own = q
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
            want = min(22, int(round(th["n"] * area / 10 + .3)))
            miss = 0
            while want > 0 and miss < 40 and len(cells):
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
            # one clock or shutter to a room, on a free piece of wall
            p = draw(theme(n), "w")
            if p:
                a, b = (np.array(v) for v in things.extent(p))
                h, w = (z + 2.05, .5) if p == "wallclock" else (z + .85, 1.2)
                z0, z1 = h + a[2] - .06, h + b[2] + .06
                near = bnd[(bnd[:, 2] < z1) & (bnd[:, 5] > z0)]
                for i, j in cells[rng.permutation(len(cells))[:200]]:
                    r = int(rng.integers(4)) * 90
                    v, u = np.array((-math.sin(math.radians(r)), math.cos(math.radians(r)))), np.array((math.cos(math.radians(r)), math.sin(math.radians(r))))
                    P = np.array((X[i], Y[j]))
                    hit = [k for k in np.arange(0, 1.6, .02) if (((tall[:, :2] < P + v * k) & (tall[:, 3:5] > P + v * k)).all(1)).any()]
                    if not hit:
                        continue
                    q = P + v * (hit[0] - .02)
                    lo, hi = np.minimum(q - u * w / 2 - v * .16, q + u * w / 2 - v * .02), np.maximum(q - u * w / 2 - v * .16, q + u * w / 2 - v * .02)
                    if ((near[:, :2] < hi) & (near[:, 3:5] > lo)).all(1).any() or not bag_wall(w, z0, z1, tall, *(q + v * .03), r):
                        continue
                    out.append(S(p, *(q + v * .012), h, r))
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
            for _ in range(max(1, min(4, int(w * d / .42 + rng.uniform(0, .6))))):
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
