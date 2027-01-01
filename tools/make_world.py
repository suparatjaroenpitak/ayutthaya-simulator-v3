"""Buildings, ruins, trees, street furniture and vehicles, built with the im3d kits (mesh-first-modeling, realistic-architecture,
realistic-hard-surface). Metres, Z up, front = -Y.
python tools/make_world.py buildings|houses|props|trees|vehicles|farm|things [--ultra]
--ultra builds the same models with the modelled detail of tools/ultra.py into u_*.pack (only the ultra quality level loads them)."""
import math
import sys
import paths  # noqa: F401
import bpy  # noqa: F401  (first: makes bmesh importable)
import bmesh
import numpy as np
from im3d import geo
import architecture_kit as ak
import hard_surface_kit as hk
from pack import Pack, flat, run
import ultra
import cars
import interiors as it
import things
import houses
from interiors import put, room, slab, part, Flight

HD = False                                       # True while the ultra version of a model is being built

B = lambda x, y, z, w, d, h, m, bv=0: geo.box(w, d, h, bv, 1, m, base=True).move(x, y, z)  # noqa: E731  x,y centre, z bottom
R = np.random.default_rng(7)
it.NS = things.NS = globals()
__import__("housekit").NS = globals()


def raw(quads, mat):
    """Free quads: [(4 points, 4 uvs)], UV used as given."""
    bm = bmesh.new()
    lay = bm.loops.layers.uv.new(geo.UV)
    for P, U in quads:
        f = bm.faces.new([bm.verts.new(p) for p in P])
        for lp, uv in zip(f.loops, U):
            lp[lay].uv = uv
    g = geo.Geo(bm, mat, None, True)
    g.uvraw = True
    return g


def fit_uv(g, u0=0, v0=0, u1=1, v1=1, ax=(0, 2)):
    a, b = g.bounds()
    lay = g.bm.loops.layers.uv[geo.UV]
    for f in g.bm.faces:
        for lp in f.loops:
            c = lp.vert.co
            lp[lay].uv = (u0 + (u1 - u0) * (c[ax[0]] - a[ax[0]]) / max(b[ax[0]] - a[ax[0]], 1e-6), v0 + (v1 - v0) * (c[ax[1]] - a[ax[1]]) / max(b[ax[1]] - a[ax[1]], 1e-6))
    g.uvraw = True
    return g


def sign(k, w, h, x, y, z, t=.08):
    """Lit shop sign number k of the atlas, facing -Y, centre bottom at x, y, z."""
    c, r = k % 2, k // 2
    f = fit_uv(geo.box(w, .02, h, 0, 1, "Sign*", True), c / 2 + .004, 1 - (r + 1) / 8 + .004, (c + 1) / 2 - .004, 1 - r / 8 - .004)
    f.keep = True
    return [B(x, y, z - .03, w + .08, t, h + .06, "Steel"), f.move(x, y - t / 2 - .012, z)]


def far(g):
    """Opening filler: seen from afar it becomes a flat plate on the wall."""
    g.far = "pane"
    return g


def wall(L, H, t, ops, mat, trim="Plaster", frame="PaintedMetal#6b6f73", win="Window*"):
    """Wall along X from 0, outside -Y. ops: (kind, x, z, w, h); kinds: w window, d door, s roller shutter, o open."""
    out = [geo.panel(L, H, t, [o[1:] for o in ops], 0, 1, mat)]
    out[0].far = "box"
    for k, x, z, w, h in ops:
        c = x + w / 2
        if k == "w":
            g = far(fit_uv(B(c, .02, z, w, .03, h, win)))
            out += [g, B(c, -t / 2 - .04, z - .07, w + .16, .16, .07, trim)]
            if z < 1.4 and w <= 3.2:       # within reach: sashes that open, the plate only for the far levels
                g.ghost = g.win = True
                out += __import__("housekit").sash(c, z, w, h, t, {"Wood": "7a4a2c", "Gold": "a8782c"}.get(frame, frame.partition("#")[2][:6] or "6b6f73"))
            else:
                out += [B(c, 0, z, .05, .08, h, frame), B(c, 0, z + h * .68, w, .07, .05, frame)]
        elif k in "dsg":
            out += it.opening(k, x, z, w, h, t, frame, far)
    return out


def at(gs, x=0, y=0, z=0, r=0):
    return [g.rot("Z", r).move(x, y, z) for g in flat(gs)]


def shell(w, d, h, t, mat, f=(), b=(), l=(), r=(), z=0, **k):  # noqa: E741
    X, Y = w / 2, d / 2
    return at(wall(w, h, t, f, mat, **k), -X, -Y + t / 2, z) + at(wall(w, h, t, b, mat, **k), X, Y - t / 2, z, 180) + \
        at(wall(d - 2 * t, h, t, r, mat, **k), X - t / 2, -Y + t, z, 90) + at(wall(d - 2 * t, h, t, l, mat, **k), -X + t / 2, Y - t, z, -90)


def slope(L, run, rise, mat="RoofTile#b5532f!", sag=0, t=.12, n=5):
    """One roof plane falling to -Y from the ridge at the origin."""
    return geo.sheet(lambda u, v: (L * (u - .5), -run * (1 - v), -rise * (1 - v) - sag * math.sin(math.pi * v)), 1, n if sag else 1, t, mat).nocol()


def gable(L, run, rise, z, mat="RoofTile#b5532f!", sag=0, wall_mat=None, over=.5, ridge="Plaster#d9d2c4", trim=None, yr=0):
    """Ridge along X."""
    out = [slope(L, run, rise, mat, sag).move(0, yr, z), slope(L, run, rise, mat, sag).rot("Z", 180).move(0, yr, z), B(0, yr, z - .06, L + .1, .3, .2, ridge)]
    for s in (-1, 1):
        if wall_mat:
            out.append(geo.prism([(-run + over, -rise * (1 - over / run) - .1 - sag * .3), (run - over, -rise * (1 - over / run) - .1 - sag * .3), (0, -.12)], .12, 0, 1, wall_mat).rot("Z", 90).move(s * (L / 2 - over), yr, z))
        if trim:
            out += [g.rot("Z", 90).move(s * L / 2, yr, z + .05) for g in ak.bargeboard(run, rise, trim, .3, .1, .9)]
    return out


# ---------------------------------------------------------------- everyday buildings

def shophouse(units=4, fl=3, wood=False, signs=(1, 2, 3, 11)):
    u, d, h, W = 4.0, 12.0, 3.3, 4.0 * units
    m = "PaintedWood#c9a77a!" if wood else "Plaster!"
    o = [B(0, 0, 0, W + .3, d + 1.6, .16, "Paving")]
    for f in range(fl):
        z = .16 + f * h
        fr = []
        for i in range(units):
            x = i * u
            fr += [("s" if (i + f) % 3 else "g", x + .35, .02, u - .7, 2.6)] if f == 0 else [("w", x + .55, .9, 1.2, 1.5), ("w", x + 2.25, .9, 1.2, 1.5)]
        bk = [("w", i * u + 1.4, 1, 1.2, 1.2) for i in range(units)] + ([] if f else [("d", i * u + .35, .02, .85, 2.1) for i in range(units)])
        o += shell(W, d, h, .18, m, fr, bk, [("w", 1.3, .95, 1.1, 1.4), ("w", 3.6, .95, 1.1, 1.4)], [("w", 7.0, .95, 1.1, 1.4), ("w", 9.3, .95, 1.1, 1.4)], z=z)
        up = [Flight(-W / 2 + u * (i + 1) - (.2 if i == units - 1 else .09), 1.0, h) for i in range(units)]
        o += slab(-W / 2 + .2, W / 2 - .2, -d / 2 + .2, d / 2 - .2, z + h - .15, .15, "Concrete", [q.hole for q in up] if f < fl - 1 else [])
        o += [B(-W / 2 + i * u, 0, z, .14, d - .4, h - .16, "Plaster") for i in range(1, units)]
        for i, q in enumerate(up):
            x = -W / 2 + u * (i + .5)
            o += q.steps(z) if f < fl - 1 else []
            o += (it.flat_room(i + f, x, z, d, h, wood) + q.guard(z)) if f else it.shop_room(it.USE.get(signs[i % len(signs)], "goods"), x, z, d, h)
            room(x - .6, 3.2, z, "home" if f else it.USE.get(signs[i % len(signs)], "goods"))
            if f:
                room(x + .3, -3.4, z, "bed")
        if f:
            o += [B(0, -d / 2 - .45, z - .12, W, .9, .12, "Concrete"), B(0, -d / 2 - .87, z + .85, W, .05, .06, "Steel")]
            o += [B(-W / 2 + .1 + i * (W - .2) / (units * 4), -d / 2 - .87, z, .03, .03, .85, "Steel") for i in range(units * 4 + 1)]
    z = .16 + fl * h
    if wood:
        o += gable(W + .8, d / 2 + 1, 2.4, z + 2.4, "Corrugated#c58a6a", wall_mat="PaintedWood#a5835a", over=1)
    else:
        o += [B(0, -d / 2 + .1, z, W, .2, .9, m), B(0, d / 2 - .1, z, W, .2, .5, m)] + [B(s * (W / 2 - .1), 0, z, .2, d - .4, .5, m) for s in (-1, 1)]
        for i in range(units):
            x = -W / 2 + u * (i + .5)
            if i % 2 == 0:
                o += [geo.cylinder(.6, 1.5, 14, 0, 1, "Steel").move(x, 2, z + .6), B(x, 2, z, 1, 1, .6, "Steel")]
            o += [B(x + 1, -d / 2 - .35, .16 + h + 2.5, .8, .3, .55, "Plastic")]
    n0 = len(o)
    for s in (-1, 1):                                            # the end walls: two-tone paint, pipes, vents, air conditioners
        e = lambda a, y, z, w, h, m, t=.05: B(s * (W / 2 + t / 2 + a), y, z, t, w, h, m).nocol()  # noqa: E731
        o += [e(0, 0, .16, d - .1, 1.25, "PaintedWood#7a5a40" if wood else "Plaster#8fa39a", .02), e(0, 0, 1.41, d - .1, .06, "Concrete", .05), *[e(0, 0, .16 + f * h - .18, d - .1, .16, m if wood else "Concrete", .06) for f in range(1, fl)]]
        o += [geo.cylinder(.05, fl * h, 7, 0, 1, "Plastic#c9cccc").move(s * (W / 2 + .08), y, .16) for y in (-3.4, 4.6)]
        for f in range(1, fl):
            q = .16 + f * h
            o += [e(0, y, q + 2.3, .5, .3, "Shutter", .05) for y in (-1.6, 2.6)] + [e(.12, 1.0 if f % 2 else -4.6, q + .5, .82, .56, "Plastic#e6e6e0", .3), e(0, 1.0 if f % 2 else -4.6, q + .44, .7, .05, "Steel", .4)]
    for g in o[n0:]:
        g.trim = True
    for i in range(units):
        x = -W / 2 + u * (i + .5)
        o += sign(signs[i % len(signs)], 3.4, .85, x, -d / 2 - .95, .16 + h - .75)
        a = slope(3.8, 1.5, .5, ["Fabric#c9302c", "Fabric#2f6fb5", "Fabric#e0b23a", "Fabric#3b8b5a"][i % 4], 0, .04)
        o += [a.move(x, -d / 2 - .9, 2.95)]
        if HD:
            o += [geo.cylinder(.045, fl * h, 10, 0, 1, "Plastic#b9bcbc").move(x + 1.9, -d / 2 - .06, .16), geo.sweep([(x - 1.9, -d / 2 - .1, h * 1.02 + .3), (x, -d / 2 - .14, h * 1.02 + .18), (x + 1.9, -d / 2 - .1, h * 1.02 + .3)], .016, 6, "Rubber")]
            for f in range(1, fl):                              # air conditioners with fan guards, plants on the balcony
                q = .16 + f * h
                o += [B(x + 1.05, -d / 2 - .55, q + .02, .8, .32, .56, "Plastic#e9e9e4", .025), *[geo.sweep([(x + .93 + r * math.cos(a), -d / 2 - .72, q + .3 + r * math.sin(a)) for a in np.arange(13) * math.pi / 6], .006, 5, "Steel") for r in (.08, .2)]]
                o += [geo.lathe([(0, 0), (.12, 0), (.17, .26), (.19, .27), (.17, .24), (0, .22)], 12, "Clay#b5623a").move(x - 1.3 + .55 * k, -d / 2 - .62, q) for k in range(2)]
                o += [ultra.weeds([(x - 1.3 + .55 * k, -d / 2 - .62, q + .22) for k in range(2)], 14, "#7fae5a")]
    return o


def house_modern():
    m = "Plaster!"
    o = [B(0, 0, 0, 11, 9, .4, "Concrete")]
    up = Flight(-.4, 3.82, 3.18, 90, wall=1, t=.18)               # climbs to the left along the back wall
    o += shell(10, 8, 3, .16, m, [("d", 4.3, 0, 1.1, 2.2), ("w", 1, .8, 2.2, 1.4), ("w", 6.6, .5, 2.4, 1.8)], [("w", 2, .9, 1.4, 1.2), ("w", 6, .9, 1.4, 1.2)], [("w", 3, .9, 1.6, 1.3), ("w", 5.6, .9, 1.3, 1.3)], [("w", 3, .9, 1.6, 1.3), ("w", .7, .9, 1.3, 1.3)], .4)
    o += [*slab(-5.15, 5.15, -4.15, 4.15, 3.4, .18, "Concrete", [up.hole])]
    o += up.steps(.4) + up.guard(3.58)
    o += part(1.2, -3.84, 7.66, 2.98, [(1.0, 1.1), (5.2, 1.1)], "Plaster", 90, .4) + part(1.2, .6, 3.6, 2.98, [], "Plaster", 0, .4)
    o += put(it.sofa(2, "7a8f6a"), -4.3, -1.4, .4, 90) + put(it.table(.9, .5, .4), -3.1, -1.4, .4) + put(it.tv(1.4), .85, -.9, .4, -90) + put(it.rug(2.2, 2.4), -2.6, -1.4, .4) + put(it.table(1.4, .8), -3.6, 1.3, .4)
    o += [g for a, y, q in ((-4, .7, 180), (-3.2, .7, 180), (-4, 1.9, 0), (-3.2, 1.9, 0)) for g in put(it.chair(), a, y, .4, q)] + put(it.plant(), -4.5, -3.4, .4)
    o += put(it.bed(1.6, "b0624f"), 3.7, -1.0, .4) + put(it.wardrobe(1.3), 2.2, .25, .4) + put(it.picture(), 4.78, -2.8, 1.7, -90)
    o += put(it.kitchen(2.2), 3.2, 3.5, .4) + put(it.fridge(), 4.5, 2.4, .4, -90) + put(it.table(1, .6), 3.4, 1.0, .4) + [g for a, b in ((-2, -1.4), (3.2, -1.6), (3, 2.2)) for g in put(it.lamp(2.98), a, b, .4)]
    room(-1.5, -1.5, .4)
    room(2.2, -2.6, .4, "bed")
    room(2.6, 2.4, .4, "kitchen")
    o += at(shell(7, 7, 2.9, .16, m, [("w", 1, .3, 2, 2.1), ("w", 4.2, .8, 1.6, 1.4)], [("w", 2.5, .9, 1.6, 1.3)], [("w", 2.6, .9, 1.4, 1.3)], [("d", 1.6, 0, 1.1, 2.15)], 3.58), -1.4, .4)
    o += [B(-1.4, .4, 6.4, 6.7, 6.7, .08, "PaintedWood#efe9dc")] + part(-4.74, .9, 6.68, 2.8, [(4.9, 1.1)], "Plaster", 0, 3.58)
    o += put(it.bed(1.6), -3.8, -.2, 3.58) + put(it.wardrobe(1.4), -1.6, .5, 3.58) + put(it.desk(1.2), -.2, -2.6, 3.58, 180) + put(it.chair(), -.2, -1.9, 3.58) + put(it.rug(1.8, 1.4, "4f7fb0"), -1.9, -1.1, 3.58) + put(it.lamp(2.8), -1.6, -1, 3.58) + put(it.lamp(2.8), 0, 2.2, 3.58)
    room(-1.4, -1, 3.58, "bed")
    room(.9, 2.6, 3.58)
    room(3.4, -.5, 3.58, "terrace")
    o += [g.move(-1.4, .4) for g in gable(8.6, 4.6, 2.1, 6.48 + 1.95, wall_mat=m, over=.9)]
    o += [B(3.5, -2.2, 3.58, .05, 3.6, .9, "Steel"), B(3.5, -4, 3.58, 2.9, .05, .9, "Window")]
    o += [B(-5.4, -7.6, 0, .2, .2, 2.6, m), B(-1.5, -7.6, 0, .2, .2, 2.6, m), slope(4.6, 4.2, .4, "Corrugated").move(-3.4, -4, 3.05)]
    o += [B(x, -3.95, 0, 1.6, .8, z, "Concrete") for x, z in ((0, .2),)]
    return o


def house_thai():
    """The raised timber house of the realistic-architecture skill, simplified for a game."""
    w, d, F, H = 9., 6.2, 2.3, 2.7
    X, Y = w / 2, d / 2
    m = "PaintedWood#8a5a34!"
    o = [B(x, y, 0, .24, .24, F, "Wood") for x in (-X + .2, -1.5, 1.5, X - .2) for y in (-Y - 2.3, -Y + .2, Y - .2)]
    o += [B(x, y, 0, .5, .5, .25, "Concrete") for x in (-X + .2, -1.5, 1.5, X - .2) for y in (-Y - 2.3, -Y + .2, Y - .2)]
    o += [B(-X + (w + .4) / 10 * (i + .5) - .2, -1.25, F - .1, (w + .4) / 10 - .02, d + 2.7, .12, "Wood") for i in range(10)]
    o += shell(w, d, H, .12, m, [("d", 4, 0, 1.1, 2.1), ("w", 1.2, .8, 1.3, 1.2), ("w", 6.6, .8, 1.3, 1.2)], [("w", 2, .8, 1.2, 1.2), ("w", 5.6, .8, 1.2, 1.2)], [("w", 2.3, .8, 1.2, 1.2)], [("w", 2.3, .8, 1.2, 1.2)], F, frame="Wood", trim="Wood")
    o += [B(0, 0, F + H - .05, w - .1, d - .1, .05, "PaintedWood#b98850").nocol()] + part(1.35, -Y + .12, d - .24, H - .05, [(3.4, 1.1)], "PaintedWood#a5713f", 90, F) + put(it.bed(1.5, "a34a4a", True), 3.4, 1.7, F) + put(it.wardrobe(1.2), 4.1, -1.2, F, -90) + put(it.mat_low(), -2.4, .2, F) + put(it.rug(2.8, 2.6), -2.4, .2, F)
    o += put(it.wardrobe(1.5, 1.1), -2.6, Y - .45, F) + put(it.jar(.6), -4, 2.4, F) + put(it.jar(.45), -4, 1.7, F) + put(it.picture(.7, .5, "c9a24a"), -.9, Y - .1, F + 1.35) + put(it.picture(.7, .5, "c9a24a"), .1, Y - .1, F + 1.35) + put(it.lamp(H - .05), -1.5, 0, F) + put(it.lamp(H - .05), 3, 0, F)
    o += put([it.S("bamboolamp")], -2.4, .2, F + H - .05)
    room(-1, -1.2, F)
    room(2.2, -.6, F, "bed")
    for i in range(1, 9):
        o += [B(-X + i, s * (Y + .02), F, .07, .05, H, "Wood") for s in (-1, 1)]
    o += gable(w + 1.5, Y + .9, 3.7, F + H + 3.15, "RoofTile#a3532f!", .28, m, .85, "RoofTile#7a3a22", "PaintedWood#5a2616")
    o += [slope(w + .8, 2.9, .75, "RoofTile#a3532f!").move(0, -Y + .1, F + H + .1)]
    o += [B(x, -Y - 2.5, F, .12, .12, H - .55, "Wood") for x in (-X, 0, X)]
    o += [B(-2.6, -Y - 2.55, F + z, 4.6, .06, .08, "Wood") for z in (.3, .8)] + [B(3.5, -Y - 2.55, F + z, 2.2, .06, .08, "Wood") for z in (.3, .8)]
    o += [g.move(1.1, -Y - 2.55, 0) for g in ak.stair(1.5, F, 8, .27, rail=0)]
    if HD:
        for x0, w0 in ((-X, 5.0), (2.0, 2.5)):
            o += [g.move(x0, -Y - 2.55, F) for g in ak.balustrade(w0, .85, int(w0 * 4), "Wood")]
        o += [geo.box(.05, .05, H * 1.2, .005, 1, "Wood").move(-X - .02 + i * 1.12, s * (Y + .08), F + H * .5) for i in range(9) for s in (-1, 1)]
        o += [geo.lathe([(0, 0), (.17, .0), (.22, .22), (.2, .24), (0, .2)], 14, "Clay#a8562f").move(-X + .5 + i * .55, -Y - 2.3, F) for i in range(3)] + [ultra.weeds([(-X + .5 + i * .55, -Y - 2.3, F + .2) for i in range(3)], 24, "#86b45c")]
    o += [geo.lathe([(.0, 0), (.34, .02), (.48, .4), (.42, .75), (.30, .85), (.30, .92), (0, .92)], 14, "RuinBrick#c97b4a").move(x, Y - 1, 0) for x in (-1, 0)]
    return o


def house_wood():
    m = "PaintedWood#9fb0a8!"
    o = [B(0, 0, 0, 8.4, 7.4, .3, "Concrete")]
    o += shell(8, 7, 2.9, .12, m, [("d", 3.4, 0, 1, 2.1), ("w", 1, .9, 1.4, 1.2), ("w", 5.4, .9, 1.4, 1.2)], [("w", 3, .9, 1.4, 1.2)], [("w", 2.6, .9, 1.3, 1.2)], [("w", 2.6, .9, 1.3, 1.2)], .3, frame="Wood", trim="Wood")
    o += [B(0, 0, 3.14, 7.9, 6.9, .05, "PaintedWood#e4ddcc").nocol()] + part(1.3, -3.38, 6.76, 2.84, [(3.6, 1.1)], "PaintedWood#c9d2c8", 90, .3) + put(it.bed(1.5, "6a8f5a"), 3.0, -2.2, .3, 180) + put(it.wardrobe(1.2), 2.4, 3.05, .3) + put(it.sofa(1.7, "b0624f"), -3.4, .2, .3, 90) + put(it.tv(1.1), .95, -1.4, .3, -90)
    o += put(it.rug(1.8, 1.6), -1.7, .2, .3) + put(it.kitchen(2), -2.8, 3.05, .3) + put(it.fridge(), -1.2, 3.0, .3) + put(it.table(1.1, .7), -2.5, 1.7, .3) + put(it.chair(), -1.6, 1.7, .3, -90) + put(it.lamp(2.84), -1.5, 0, .3) + put(it.lamp(2.84), 2.6, 0, .3)
    room(-.8, -1.5, .3)
    room(2.4, 1.2, .3, "bed")
    o += gable(9.4, 4.4, 1.9, 5.1, "Corrugated!", wall_mat=m, over=.9, ridge="Steel")
    o += [slope(8, 2.6, .5, "Corrugated").move(0, -3.4, 3.1), B(-3.8, -5.9, 0, .12, .12, 2.6, "Wood"), B(3.8, -5.9, 0, .12, .12, 2.6, "Wood")]
    return o


def store():
    o = [B(0, 0, 0, 14.6, 12, .18, "Paving")]
    o += shell(14, 10, 4, .2, "Plaster", [("g", .5, 0, 5, 2.8), ("g", 6, 0, 2.2, 2.8), ("g", 8.7, 0, 4.8, 2.8)], [("d", 1.0, 0, 1.0, 2.2), ("w", 2.6, 1.2, 1.0, 1.2)], [("w", .7, 1.0, 1.8, 1.5)], [("w", 7.1, 1.0, 1.8, 1.5)], z=.18)
    o += [B(0, 0, 4.18, 14.2, 10.2, .25, "Concrete"), B(0, -5.3, 3.1, 14.2, .8, 1.35, "PaintedMetal#f4f4f0")]
    for i, c in enumerate(("e8641b", "0b7a4b", "c4161c")):
        o.append(B(0, -5.72, 3.2 + i * .13, 14.2, .03, .1, f"PaintedMetal#{c}*"))
    o += sign(0, 5, 1.0, 0, -5.75, 3.6)
    for i in range(4):
        o += put(it.shelf(3.6, 1.6, i * 2, .8, 4, both=True), -4.9 + i * 2.2, .6, .18, 90)
    o += [g for i in range(8) for g in put(it.fridge(1.1, True), -5.6 + i * 1.15, 4.5, .18)] + put(it.counter(3.2, "0b7a4b"), 5.2, -.8, .18, 90) + put(it.shelf(3, 2, 3), 6.6, -.8, .18, -90) + put(it.glasscase(1.4, 4), 5.1, 2.2, .18, 90)
    o += [g for a in (-4.5, 0, 4.5) for b in (-2, 2.4) for g in put(it.lamp(3.95, 1.8), a, b, .18)]
    room(-3.8, .6, .18)
    room(4, 3, .18)
    return o + [B(5, 3, 4.43, 1.4, 1.2, .9, "Steel")]


def office(fl=6):
    W, D, h = 22., 15., 3.5
    o = [B(0, 0, 0, W + 2, D + 2, .3, "Paving")]
    for f in range(fl):
        z = .3 + f * h
        fr = [("g", 1, .1, 6, 2.8), ("g", 8, .1, 6, 2.8), ("g", 15, .1, 6, 2.8)] if f == 0 else [("w", .9 + i * 3, .8, 2.2, 1.9) for i in range(7)]
        sd = [("w", 1.1 + i * 3.4, .8, 2.2, 1.9) for i in range(4)]
        o += shell(W, D, h, .22, "Plaster!", fr, [("d", 3 * i + 1.3, 0, 1.4, 2.4) if i == 5 and not f else ("w", .9 + i * 3, .8, 2.2, 1.9) for i in range(7)], sd, sd, z)
        up = Flight(-2.2, D / 2 - .24, h, -90, w=1.3, wall=-1, t=.2)          # along the back wall
        o += slab(-W / 2 + .25, W / 2 - .25, -D / 2 + .25, D / 2 - .25, z + h - .2, .2, "Concrete", [up.hole] if f < fl - 1 else [])
        o += (up.steps(z, "Concrete", "Steel") if f < fl - 1 else []) + (up.guard(z, "Steel") if f else [])
        room(-1, 1, z)
        if f:
            o += part(4.2, -D / 2 + .24, D - .48, h - .2, [(3, 1.2), (10, 1.2)], "Plaster", 90, z) + part(4.25, .4, 6.5, h - .2, [], "Plaster", 0, z)
            o += [g for i in range(3) for j in range(2) for g in put(it.desk(1.4), -9 + i * 3.4, -5.2 + j * 2.6, z) + put(it.chair("30343a"), -9.1 + i * 3.4, -5.9 + j * 2.6, z, 180)]
            o += put(it.table(3.2, 1.2), 7.8, -3.6, z) + [g for i in range(4) for g in put(it.chair("30343a"), 6.5 + i * .9, -4.6, z, 180) + put(it.chair("30343a"), 6.5 + i * .9, -2.6, z)]
            o += put(it.desk(1.8), 8.4, 4.6, z) + put(it.chair("5b1a1a"), 8.3, 5.4, z) + put(it.sofa(1.8, "3a3f45"), 6.4, 1.2, z, 180) + [g for i in range(3) for g in put(it.books(1.3, 1.9, i + f), -10.5, -4 + i * 1.6, z, 90)]
            room(6, -1.6, z)
            room(6, 3.2, z)
        else:
            o += put(it.counter(4, "5a4636"), 6, 3.4, z) + put(it.sofa(2.2, "3a3f45"), -9.6, -2.2, z, 90) + put(it.sofa(2.2, "3a3f45"), -9.6, 1.2, z, 90) + put(it.table(1, .6, .42), -8, -.5, z) + put(it.rug(3, 4, "4a5a6a"), -8, -.5, z) + [g for a in (-10, 10) for g in put(it.plant(), a, -6, z)] + put(it.picture(3, 1.4, "7fa6b8"), 6, D / 2 - .3, z + 1.3)
        o += [g for a in (-8, -2.5, 2.5, 8) for b in (-4.5, 2) for g in put(it.lamp(h - .2, 1.6), a, b, z)]
        o += [B(0, -D / 2 - .2, z + h - .3, W + .3, .5, .3, "Concrete")]
        o += [B(x, y, z, .5, .5, h - .2, "Concrete") for x in (-6.5, 0, 6.5) for y in (-3, 3)]
    z = .3 + fl * h
    o += [B(0, s * (D / 2 - .11), z, W, .22, 1, "Plaster!") for s in (-1, 1)] + [B(s * (W / 2 - .11), 0, z, .22, D - .44, 1, "Plaster!") for s in (-1, 1)]
    o += [B(5, 2, z, 5, 5, 2.6, "Plaster"), geo.cylinder(1.2, 2.2, 16, 0, 1, "Steel").move(-6, 2, z), B(0, -D / 2 - 1.6, 3.3, 9, 3.2, .3, "Concrete"), B(-4, -D / 2 - 2.9, 0, .35, .35, 3.3, "Concrete"), B(4, -D / 2 - 2.9, 0, .35, .35, 3.3, "Concrete")]
    return o


def school():
    W, D, h = 40., 9., 3.4
    o = [B(0, 0, 0, W + 1, D + 3.4, .3, "Concrete")]
    for f in range(3):
        z = .3 + f * h
        fr = []
        for i in range(5):
            fr += [("d", 8 * i + .6, 0, 1, 2.2), ("w", 8 * i + 2.3, .9, 2.2, 1.4), ("w", 8 * i + 5.1, .9, 2.2, 1.4)]
        o += shell(W, D, h, .2, "Plaster#f3e6b8!", fr, [("w", 1 + 4 * i, .9, 2.4, 1.4) for i in range(10)] + ([] if f else [("d", 8 * i + 3.7, 0, 1.0, 2.2) for i in range(5)]), [("w", 1.4, .9, 1.8, 1.4), ("w", 5.2, .9, 1.8, 1.4)], [("w", 1.4, .9, 1.8, 1.4), ("w", 5.2, .9, 1.8, 1.4)], z=z)
        up = Flight(3.88, -1.9, h, 0, w=1.6, tread=.27, t=.2)
        o += slab(-W / 2, W / 2, -D / 2 - 2.1, D / 2 + .1 - .15, z + h - .2, .2, "Concrete", [up.hole] if f < 2 else [])
        o += (up.steps(z, "Concrete", "Steel") if f < 2 else []) + (up.guard(z, "Steel") if f else [])
        for i in range(5):
            a = -W / 2 + 8 * i
            room(a + 1.6, -2.6, z)
            if i == 2:
                o += put(it.books(1.6, 1.8), a + 1.2, 4.1, z) + put(it.picture(1.6, .9, "4a7a5a"), a + 1.4, 4.24, z + 2)
                continue
            o += put(it.soft([B(0, 0, .9, 3.4, .05, 1.2, "PaintedWood#2f5a45"), B(0, -.05, .88, 3.4, .08, .05, "Wood")]), a + 7.85, 0, z, -90) + put(it.desk(1.3, False), a + 6.6, 2.4, z, 90)
            o += [g for m in range(4) for n in range(3) for g in put(it.table(.62, .45, .7), a + 1.6 + m * 1.15, -1 + n * 1.7, z) + put(it.chair("c79a62"), a + 1.15 + m * 1.15, -1 + n * 1.7, z, 90)]
            o += put(it.books(1.4, 1.5, i), a + .4, 3.4, z, 90) + [g for b in (-1.5, 2) for g in put(it.lamp(h - .2, 1.6), a + 4, b, z)]
        o += [B(-W / 2 + 8 * i, 0, z, .16, D - .5, h - .2, "Plaster") for i in range(1, 5)]
        o += [B(-W / 2 + 4 * i + (.15 if i == 0 else -.15 if i == 10 else 0), -D / 2 - 2, z, .3, .3, h - .2, "Plaster") for i in range(11)]
        if f:
            o += [B(0, -D / 2 - 2, z, W, .1, .95, "Plaster#5f8fb8")]
    return o + gable(W + 1.4, 7, 2.8, .3 + 3 * h + 2.8, "RoofTile#8f3a2c", wall_mat="Plaster#f3e6b8!", over=1.2, yr=-.9) + sign(8, 9, 1.4, 0, -D / 2 - 2.2, .3 + 2 * h + 1.0)


def market():
    W, D = 34., 22.
    o = [B(0, 0, 0, W + 1, D + 1, .2, "Concrete")]
    for x in np.linspace(-W / 2 + .5, W / 2 - .5, 6):
        for y in (-D / 2 + .5, 0, D / 2 - .5):
            o.append(B(x, y, .2, .22, .22, 5 if y else 7.6, "PaintedMetal#3f6f5a"))
        for s in (-1, 1):
            o.append(geo.sweep([(x, 0, 7.7), (x, s * (D / 2), 5.1)], .09, 4, "PaintedMetal#3f6f5a"))
    o += gable(W + 1.6, D / 2 + 1, 3, 8.1, "Corrugated!", ridge="Steel")
    c = ["Fabric#c9302c", "Fabric#2f6fb5", "Fabric#e0b23a", "Fabric#3b8b5a", "Fabric#b0538f"]
    k = 0
    for x in np.linspace(-13.5, 13.5, 7):
        for y in (-7.4, -2.6, 2.6, 7.4):
            o += [B(x, y, .2, 2.8, 1.5, .75, "Wood"), B(x, y, .95, 2.9, 1.6, .06, "PaintedMetal#b9c2c4"), slope(3.2, 2.2, .4, c[k % 5], 0, .04).move(x, y + 1.1, 2.7)]
            for i in range(3):
                o.append(geo.sphere(.33, 8, 5, ["Plastic#d9482b", "Plastic#7aa83a", "Plastic#e8b52c", "Plastic#a34a8c"][(k + i) % 4], .6).move(x - .9 + i * .9, y, 1.05))
            o += [B(x + s, y - 1, .2, .06, .06, 2.1, "Steel") for s in (-1.4, 1.4)]
            k += 1
    return o + sign(7, 12, 1.9, 0, -D / 2 - .95, 5.4, .2)


def warehouse():
    W, D = 30., 20.
    o = [B(0, 0, 0, W + 1, D + 1, .2, "Concrete")]
    o += shell(W, D, 6.5, .15, "Corrugated!", [("s", 4, 0, 5, 4.6), ("s", 21, 0, 5, 4.6), ("d", 13, 0, 1.1, 2.2), ("w", 10, 1.1, 2.0, 1.3), ("w", 15.4, 1.1, 2.0, 1.3), ("w", 18.2, 1.1, 2.0, 1.3)], [("s", 12, 0, 6, 4.6), ("w", 2, 1.1, 2.2, 1.3), ("d", 5.4, 0, 1.1, 2.2), ("w", 7.6, 1.1, 2.2, 1.3), ("w", 20, 1.1, 2.2, 1.3), ("w", 23, 1.1, 2.2, 1.3), ("w", 26, 1.1, 2.2, 1.3)], [("w", 4, 4, 11, 1.2)], [("w", 4, 4, 11, 1.2)], .2)
    for x in np.linspace(-W / 2 + .4, W / 2 - .4, 6):
        o += [B(x, s * (D / 2 - .4), .2, .3, .3, 6.4, "Steel") for s in (-1, 1)] + [geo.sweep([(x, 0, 9), (x, s * (D / 2 - .3), 6.6)], .14, 4, "Steel") for s in (-1, 1)]
    o += gable(W + .8, D / 2 + .5, 2.6, 9.4, "Corrugated!", wall_mat="Corrugated!", over=.4, ridge="Steel")
    for i in range(12):
        o.append(B(-12.6 + (i % 6) * 3.4 + (5.2 if i % 6 > 2 else 0), 1 + 2.8 * (i // 6), .2, 2.2, 2.2, 1.4 + .6 * (i % 3), "Wood"))
    o += put(it.counter(2.4, "e07b39"), 2.6, -6.4, .2, 90) + [g for i in range(3) for g in put(it.shelf(2.6, 2.6, i, .7, 4, "PaintedMetal#2f6fb5"), -14.2, -7.6 + 2.8 * i, .2, 90) + put(it.shelf(2.6, 2.6, i + 3, .7, 4, "PaintedMetal#2f6fb5"), 14.2, -7.6 + 2.8 * i, .2, -90)]
    o += [g for a in (-9, 0, 9) for b in (-9.7, 9.7) for g in put(it.lamp(5.9, 2), a, b, .2)]
    room(0, 0, .2)
    room(9, -4, .2)
    return o


def gunshop():
    """Licensed gun shop of the town: sales room on the left, an 8 m shooting range behind a wall on the right. Same plot as a row of shop-houses."""
    W, D, H, z = 16., 12., 3.9, .16
    o = [B(0, 0, 0, W + .3, D + 1.6, z, "Paving")]
    o += shell(W, D, H, .2, "Plaster#cfc8b8", [("g", .5, 0, 7, 2.9), ("w", 9.4, 1.3, 1.6, 1.2), ("w", 12.6, 1.3, 1.6, 1.2)], [("d", 1.0, 0, 1.0, 2.2)], l=[("w", 8.6, 1.3, 1.4, 1.2)], z=z)
    o += [B(0, 0, z + H, W, D, .22, "Concrete"), B(0, -D / 2 + .1, z + H + .22, W, .2, .75, "Plaster#cfc8b8"), B(0, D / 2 - .1, z + H + .22, W, .2, .4, "Plaster#cfc8b8")] + [B(s * (W / 2 - .1), 0, z + H + .22, .2, D - .4, .4, "Plaster#cfc8b8") for s in (-1, 1)]
    o += [B(0, -D / 2 - .5, z + 3.0, W, 1.1, .14, "PaintedMetal#2f3b34"), *[B(x, -D / 2 - .06, z, .34, .14, H, "BrickNew#b98a6a") for x in (-7.8, .0, 7.8)]] + sign(9, 6.4, 1.15, -3.9, -D / 2 - .2, z + 3.2) + [B(4, -D / 2 - .13, z + 3.3, 6.4, .06, .1, "PaintedMetal#e9b53a*")]
    # sales room: x -7.8..0
    a = [B(.0, 0, z, .16, D - .4, H, "Plaster#d8d2c4")]
    a[0] = geo.panel(D - .4, H, .16, [(1.6, 0, 1.1, 2.15)], 0, 1, "Plaster#d8d2c4").rot("Z", 90).move(0, -D / 2 + .2, z)
    a += put([B(0, 0, 0, 5.4, .06, 2.0, "Wood#7a4f30"), *[B(0, -.05, .25 + .55 * k, 5.2, .06, .05, "Wood#5f3b20") for k in range(4)]], -4.6, D / 2 - .26, z + .75)
    n = 0
    for k in range(3):                                          # long guns on the wall behind the counter
        for i in range(4):
            a += it.tag(it.soft([g.rot("Z", 90).move(-6.6 + 1.3 * i, D / 2 - .37, z + 1.18 + .55 * k) for g in long_gun(n)]), inside=True)
            n += 1
    a += [g for i in range(3) for g in put(gun_case(1.55, i), -5.7 + 1.6 * i, 3.1, z)] + put(it.counter(1.5, "3f4a3c"), -1.1, 3.1, z)
    a += put(gun_case(1.9, 3), -7.45, -1.2, z, 90) + put(gun_case(1.9, 4), -7.45, 1.0, z, 90)
    a += put(it.shelf(2.0, 1.9, 4, .4, 4, "PaintedMetal#3b4238"), -.35, .6, z, -90) + put(it.sofa(1.7, "5b4636"), -5.4, -5.1, z, 180) + put(it.rug(3, 2, "3f5a46"), -3.8, -1.6, z)
    a += put(it.picture(.8, .55, "c9b27a"), -2.9, D / 2 - .23, z + 3.0) + [g for x in (-6, -2.4) for y in (-3, 1.6) for g in put(it.lamp(H - .02, 1.6), x, y, z)]
    # range: x 0..7.8, shooters at y -3, targets at y +5
    a += [B(x, -1.95, z, .06, 1.5, 2.1, "PaintedMetal#5b655c") for x in (.18, 2.05, 3.95, 5.85, 7.72)] + [B(x, -1.4, z + .9, 1.8, .4, .05, "Wood") for x in (1.1, 3.0, 4.9, 6.8)]
    a += it.soft([B(x, 2.4, z, 1.0, 5.6, .012, "PaintedMetal#c9a227") for x in (2.05, 3.95, 5.85)][:0]) + [B(3.95, D / 2 - .5, z, 7.5, .5, 2.6, "Rubber#8a8a8a")] + it.soft([B(3.95, D / 2 - .77, z + .1 + .5 * k, 7.5, .06, .06, "Wood#5f3b20") for k in range(5)])
    a += it.soft([B(x, 2.2, z, .05, 6.4, .01, "PaintedMetal#e9b53a") for x in (2.05, 3.95, 5.85)]) + [g for x in (2, 6) for y in (-4, 0, 3.6) for g in put(it.lamp(H - .02, 1.6), x, y, z)]
    a += put(it.table(1.6, .6, .8), 6.4, -5.2, z) + put(it.shelf(1.4, 1.8, 2, .4, 4, "PaintedMetal#3b4238"), 3.4, -5.5, z, 180)
    it.KEEP += [(x, y, z, .95) for x in (1.1, 3.0, 4.9, 6.8) for y in (-2.3, -1, .4, 1.8, 3.2, 4.6)]              # nothing may stand in the booths or in the line of fire
    room(-3.8, .8, z)
    room(-3.8, 4.2, z)
    room(3, -3.6, z)
    room(6.8, -3.6, z)
    return o + it.tag(a, inside=True)


def long_gun(i):
    m, w = "PaintedMetal#24272b", ("Wood#8a5a34", "Plastic#4a5140", "Wood#6a4428")[i % 3]
    return [B(0, -.3, .05, .022, .62, .022, "Steel#3a3d40"), B(0, .06, .02, .034, .26, .06, m), B(0, -.22, .018, .036, .2, .036, w), side([(.18, .02), (.44, -.04), (.44, .07), (.18, .075)], .032, w), B(0, .1, -.07, .026, .04, .09, w)] + ([B(0, -.0, -.09, .022, .05, .1, "Steel")] if i % 3 == 1 else [])


def gun_case(w, k):
    """Glass counter with pistols and boxes of cartridges."""
    o = [B(0, 0, 0, w, .55, .6, "PaintedWood#3f4a3c"), B(0, 0, .6, w, .55, .36, "Glass#dff0f2"), B(0, 0, .96, w + .04, .59, .03, "PaintedMetal#c9a24a")]
    n = int((w - .2) / .3)
    for i in range(n):
        x = -w / 2 + .25 + i * .3
        o += it.soft([B(x, 0, .61, .2, .4, .02, "Fabric#7a1f1a"), B(x, 0, .635, .026, .17, .035, "Steel#8b9096"), B(x + .02, .06, .635, .09, .035, .03, "Plastic#1f2225")] if (i + k) % 3 else [B(x, .02, .61, .16, .1, .07, "Plastic#c9302c"), B(x, -.12, .61, .16, .1, .07, "Plastic#e8b52c"), B(x, .14, .61, .16, .1, .12, "Plastic#2f6fb5")])
    return o


def den():
    """Illegal gambling den in an old warehouse: card tables, machines, a bar, and the boss's office with a safe. Same plot as a warehouse."""
    W, D, H, z = 30., 20., 5.2, .2
    red = "PaintedMetal#c4161c*"
    o = [B(0, 0, 0, W + 1, D + 1, z, "Concrete")]
    o += shell(W, D, H, .2, "BrickNew#d8c2b6", [("d", 13.7, 0, 2.6, 2.6), ("w", 3, 2.6, 3, 1), ("w", 24, 2.6, 3, 1), ("w", 17.4, 1.2, 1.6, 1.3), ("w", 20.2, 1.2, 1.6, 1.3)], [("d", 22, 0, 1.2, 2.2), ("w", 5.6, 1.1, 2.0, 1.4), ("w", 18.6, 1.1, 2.0, 1.4)], [("w", 6, 2.8, 3, .9)], [("w", 6, 2.8, 3, .9)], z)
    o += gable(W + .8, D / 2 + .5, 2.2, z + H + 2.2, "Corrugated#6f6a66", wall_mat="Corrugated#6f6a66", over=.4, ridge="Steel")
    o += [B(0, -D / 2 - .7, z + 2.9, 4.4, 1.5, .14, "PaintedMetal#26211f"), B(0, -D / 2 - 1.46, z + 2.9, 4.4, .05, .14, red), *[B(s * 2.1, -D / 2 - 1.3, z, .1, .1, 2.9, "Steel") for s in (-1, 1)], *[B(x, -D / 2 - .06, z + H - .5, 6, .06, .08, red) for x in (-10, 10)]]
    a = [B(0, 0, z, W - .5, D - .5, .015, "Fabric#6e4a46").nocol()]
    seat = lambda x, y, c="7a1f1a": put([geo.cylinder(.2, .06, 9, 0, 1, f"Leather#{c}").move(0, 0, .45), geo.cylinder(.03, .45, 6, 0, 1, "Steel"), geo.cylinder(.17, .02, 9, 0, 1, "Steel")], x, y, z)  # noqa: E731
    for i, (x, y) in enumerate(((-9.5, -4.5), (-9.5, 1.0), (-4.2, -4.5), (-4.2, 1.0))):        # card tables with chips
        t = [geo.cylinder(1.05, .08, 20, .02, 1, "Wood#5f3b20").move(0, 0, .72), geo.cylinder(.93, .012, 20, 0, 1, "Fabric#1c5e3a").move(0, 0, .8).nocol(), geo.cylinder(.16, .72, 10, 0, 1, "Wood#5f3b20", .1), geo.cylinder(.45, .05, 12, 0, 1, "Wood#5f3b20")]
        for k in range(9):
            q = k * .7
            t += it.soft([geo.cylinder(.035, .02 + .012 * (k % 4), 8, 0, 1, f"Plastic#{('c9302c', 'f4f4f0', '2f6fb5', 'e8b52c')[k % 4]}").move(.62 * math.cos(q), .62 * math.sin(q), .812), B(.35 * math.cos(q + .3), .35 * math.sin(q + .3), .812, .06, .09, .002, "Plastic#f4f4f0")])
        a += put(t, x, y, z) + [g for k in range(5) for g in it.soft(seat(x + 1.45 * math.cos(k * 1.256 + .3), y + 1.45 * math.sin(k * 1.256 + .3)))] + put(it.lamp(3.0, .9), x, y, z) + it.soft(put([B(0, 0, 3.0, .03, .03, 2.2, "Rubber")], x, y, z))
    for i in range(7):                                          # machines along the front wall and the left wall
        x, y, r = ((-13.6 + 1.05 * i, -9.2, 180) if i < 7 else (0, 0, 0))
        a += put([B(0, 0, 0, .75, .6, .8, f"PaintedMetal#{('7a1f1a', '23314f', '5b3a7a')[i % 3]}"), B(0, .08, .8, .75, .44, .95, f"PaintedMetal#{('7a1f1a', '23314f', '5b3a7a')[i % 3]}")] + it.soft([B(0, -.15, .95, .56, .02, .42, "Window*"), B(0, -.15, 1.45, .6, .02, .2, "PaintedMetal#e9b53a*"), B(0, -.32, .72, .3, .04, .05, "Gold")]), x, y, z, r)
    # bar on the right
    a += put([B(0, 0, 0, 5, .6, 1.05, "Wood#5f3b20"), B(0, 0, 1.05, 5.1, .75, .06, "Wood#8a5a34"), B(0, -.32, .15, 5, .02, .06, red)], 6.6, -4.2, z, 0) + put(it.shelf(4.6, 2.2, 5, .4, 5, "Wood"), 6.6, -9.4, z, 180) + [g for k in range(5) for g in it.soft(seat(4.6 + k, -3.4, "26211f"))]
    a += put(it.sofa(2.2, "6a1f22"), 13.6, -4, z, -90) + put(it.table(1, .6, .45), 12.2, -4, z, 90)
    # boss's office at the back right
    a += it.part(1.5, 2.6, 13.3, H - .5, [(1.2, 1.2)], "PaintedWood#a58a6c", z=z) + it.part(1.5, 2.6, 7.2, H - .5, [], "PaintedWood#a58a6c", 90, z)
    a += put(it.desk(2.2, True, "6a4428"), 8.4, 6.6, z) + put(it.chair("26211f"), 8.4, 7.6, z, 0) + put(it.rug(4.4, 3, "7a1f1a"), 8.4, 5.2, z) + put(it.sofa(2.0, "26211f"), 13.9, 5.4, z, -90)
    a += put([B(0, 0, 0, 1.1, .8, 1.4, "PaintedMetal#4b5157", .02), *it.soft([B(0, -.41, .08, .96, .03, 1.24, "Steel"), geo.cylinder(.13, .05, 14, 0, 1, "Gold").rot("X", 90).move(0, -.42, .75)])], 3.0, 8.9, z)
    a += it.soft(put([B(-.5 + .2 * (i % 6), .1 * (i // 6), .02 * (i // 12), .16, .08, .07 + .03 * (i % 3), f"Fabric#{('9fc4a0', 'c9b27a', '9fb4c8')[i % 3]}") for i in range(12)], 7.9, 6.5, z + .75))
    a += [g for i in range(3) for g in put([B(0, 0, 0, .9, .9, .9, "Wood", .02), *it.soft([B(s * .4, -.46, .02, .1, .03, .86, "Wood#c9a77a") for s in (-1, 1)])], 5.2 + 1.05 * i, 9.1, z)]
    a += [g for x, y in ((-7, -7.4), (0, -5.5), (0, 0), (9, -6.4), (8.4, 5.4), (-7, 6), (12, -1)) for g in put(it.lamp(3.9, 1.6), x, y, z)] + [g for x, y in ((-12, 7.5), (-9.6, 7.5), (-5, 8)) for g in put(it.table(1.6, .8, .74), x, y, z) + it.soft(put([B(-.4 + .4 * k, 0, 0, .3, .24, .12, "PaintedMetal#8a7650") for k in range(3)], x, y, z + .74))]
    room(0, -6, z)
    room(-6.8, -1.8, z)
    room(-7, 5, z)
    room(8.4, 5, z)
    return o + it.tag(a, inside=True)


def gas():
    room(-3, 6.4, .12)
    room(3.4, 6.4, .12)
    o = [B(0, 0, 0, 26, 20, .12, "Concrete")] + at(store_small(), 0, 6.4, .12)
    o += [B(x, -3, .12, .5, .5, 5, "PaintedMetal#f0f0f0") for x in (-7, 7)] + [B(0, -3, 5.1, 20, 9, .7, "PaintedMetal#f4f4f4"), B(0, -7.52, 5.2, 20.05, .06, .5, "PaintedMetal#1257a5*"), B(0, 1.52, 5.2, 20.05, .06, .5, "PaintedMetal#1257a5*")]
    for x in (-5, 0, 5):
        o += [B(x, -3, .12, 1.4, 5.5, .2, "Concrete")]
        for y in (-4.6, -1.4):
            o += [B(x, y, .32, .9, .6, 1.9, "PaintedMetal#c4161c"), B(x, y - .31, 1.35, .7, .03, .5, "Window*"), B(x + .5, y, 1.1, .1, .12, .4, "Rubber")]
    return o + sign(6, 5, 1.2, 0, -7.6, 5.95) + [B(-11.5, -8.5, .12, .4, .4, 6, "Steel")] + sign(6, 3.6, 1.5, -11.5, -8.75, 6)


def store_small():
    return shell(12, 5, 3.4, .18, "Plaster", [("g", .6, 0, 4.6, 2.5), ("g", 6.8, 0, 4.6, 2.5)], [("d", 2.9, 0, 1.0, 2.1), ("w", 1.0, 1.1, 1.0, 1.1)], [("w", .4, 1.0, 1.1, 1.2)], [("w", 3.2, 1.0, 1.1, 1.2)]) + [B(0, 0, 3.4, 12.6, 5.6, .3, "Concrete")] + \
        [g for i in range(6) for g in put(it.fridge(1, True), -5.2 + i * 1.05, 1.95, 0)] + put(it.shelf(2, 1.5, 1, .7, 4, both=True), -4.8, 0, 0, 90) + put(it.shelf(2, 1.5, 4, .7, 4, both=True), -1.2, 0, 0, 90) + \
        put(it.counter(2.4, "1257a5"), 4.4, .3, 0, 90) + put(it.shelf(2.4, 1.9, 2), 5.6, .3, 0, -90) + put(it.lamp(3.4, 1.8), -3, 0, 0) + put(it.lamp(3.4, 1.8), 3, 0, 0)


def station():
    W, D = 30., 9.
    o = [B(0, 0, 0, 44, 18, .5, "Paving")]
    fr = [("d", 14, 0, 2, 2.7)] + [("w", x, .9, 1.6, 1.7) for x in (1.5, 4.5, 7.5, 10.5, 17.9, 20.9, 23.9, 26.9)]
    m = "PaintedWood#e8d6a6"
    o += shell(W, D, 4, .2, m, fr, fr, [("w", 3, .9, 1.6, 1.7)], [("w", 3, .9, 1.6, 1.7)], .5, trim="PaintedWood#7a2f22", frame="PaintedWood#7a2f22")
    o += [B(0, 0, 4.42, 29.8, 8.8, .07, "PaintedWood#efe6cc").nocol()] + part(-6, -4.28, 8.56, 3.9, [(3.6, 1.4)], m, 90, .5) + part(6, -4.28, 8.56, 3.9, [(3.6, 1.4)], m, 90, .5) + put(it.counter(3, "7a2f22"), -4.4, 2.4, .5) + put(it.soft([B(0, 0, 0, 3, .04, 1.1, "PaintedMetal#23314f")]), -4.2, 4.2, 2.2)
    o += [g for a in (-13, -10.5, -8) for b in (-2.4, 2.4) for g in put([B(0, 0, .4, 1.9, .5, .06, "Wood"), B(0, .24, .5, 1.9, .05, .5, "Wood")] + it.legs(1.9, .5, .4, .07), a, b, .5)] + [g for i in range(2) for g in put(it.desk(1.4), 9 + 3 * i, -2.4, .5) + put(it.chair(), 9 + 3 * i, -3.1, .5, 180)]
    o += [g for i in range(3) for g in put(it.books(1.5, 1.9, i), 8.4 + 1.8 * i, 4, .5)] + [g for a in (-11, -4, 4, 11) for g in put(it.lamp(3.9, 1.6), a, 0, .5)] + put(it.plant(), 5, -3.4, .5)
    room(0, 0, .5)
    room(-10.5, 0, .5)
    room(10, .5, .5)
    o += gable(W + 2, 5.9, 3.2, 7.6, "RoofTile#a8462c", wall_mat=m, over=1)
    o += gable(8, 5, 3.4, 8.6, "RoofTile#a8462c", wall_mat=m, over=.8, yr=-.6)
    for s in (-1, 1):
        o += [slope(42, 3.6, .7, "RoofTile#a8462c").rot("Z", 0 if s < 0 else 180).move(0, s * 4.4, 4.4)] + [B(x, s * 7.6, .5, .2, .2, 3.1, "PaintedWood#7a2f22") for x in np.linspace(-20, 20, 9)]
    return o + sign(5, 7, 1.0, 0, -8.05, 3.75)


def police():
    return house_modern_big() + sign(4, 7, 1.1, 0, -7.7, 3.5)


def house_modern_big():
    o = [B(0, 0, 0, 19, 13, .5, "Concrete")]
    for f in range(2):
        w = [("w", 1.2 + i * 2.6, .9, 1.7, 1.5) for i in range(7)]
        fr = [x for i, x in enumerate(w) if f or i != 3] + ([] if f else [("d", 8.3, 0, 1.9, 2.4)])
        s = [("w", 1.4 + i * 3, .9, 1.7, 1.5) for i in range(3)]
        o += shell(18.6, 11, 3.4, .2, "Plaster#efe6d2", fr, w if f else [("d", 14.3, 0, 1.1, 2.2) if i == 5 else x for i, x in enumerate(w)], s, s, .5 + f * 3.4)
        z, up = .5 + f * 3.4, Flight(3.88, 1.2, 3.4, 0, w=1.2, t=.2)
        o += slab(-9.1, 9.1, -5.3, 5.3, z + 3.2, .2, "Concrete", [] if f else [up.hole]) + (up.guard(z, "Steel") if f else up.steps(z, "Concrete", "Steel"))
        o += [g for x in (-4, 4) for g in part(x, -5.3, 10.6, 3.2, [(2.2, 1.2)], "Plaster", 90, z)] + [g for a in (-6.5, 0, 6.5) for g in put(it.lamp(3.2, 1.6), a, -1, z)]
        o += [g for i in range(3) for g in put(it.desk(1.4), -8.2 + 1.9 * i, 2.2, z) + put(it.chair("5b1a1a"), -8.3 + 1.9 * i, 3, z)] + put(it.books(1.6, 1.9, f), -8.7, -1, z, 90)
        for x in (0, -6.5, 6):
            room(x, -1.6, z)
        if f:
            o += put(it.table(3, 1.2), 6.6, 1.6, z) + [g for i in range(4) for b, q in ((.7, 180), (2.5, 0)) for g in put(it.chair("5b1a1a"), 5.4 + .8 * i, b, z, q)] + put(it.sofa(2, "5b1a1a"), -1.6, 4.6, z)
        else:
            o += put(it.counter(4, "5b1a1a"), -.8, .4, z) + put(it.soft([B(0, 0, 0, 3.4, .04, 1, "PaintedMetal#5b1a1a"), geo.cylinder(.3, .06, 16, 0, 1, "Gold").rot("X", 90).move(0, -.03, .5)]), -1.6, 5.2, z + 1.6)
            bars = [B(4.2 + .16 * i, 1.6, 0, .03, .03, 2.6, "Steel").nocol() for i in range(30) if not 7 < i < 15] + [B(4.7, 1.6, 2.6, 1.2, .05, .06, "Steel"), B(7.75, 1.6, 2.6, 2.7, .05, .06, "Steel")]
            bars[-2].col, bars[-1].col = geo.box(1.2, .06, 2.6, 0, 1, "Steel", True).move(4.7, 1.6).col, geo.box(2.7, .06, 2.6, 0, 1, "Steel", True).move(7.75, 1.6).col
            o += put(bars, 0, 0, z) + put(it.bed(.9, "8d9296"), 8.4, 4.1, z)                                # cell with its door open
            room(5.9, 3.4, z)
    o += gable(20.4, 6.6, 2.6, 7.3 + 2.4, "RoofTile#6f2b22", wall_mat="Plaster#efe6d2", over=1)
    return o + [B(0, -7, 3.1, 8, 3.2, .3, "Concrete")] + [B(x, -8.3, 0, .35, .35, 3.1, "Plaster") for x in (-3.6, 3.6)]


# ---------------------------------------------------------------- temples and ruins

def ubosot(L=22, W=11, white=True, roof="RoofTile#b0441f", edge="RoofTile#1f6b43"):
    """Living temple hall: three stacked roofs, gilded gables, cho fa."""
    H, z0 = 6.5, 1.5
    m = "Plaster"
    o = [B(0, 0, 0, L + 5, W + 5, .7, "Paving"), B(0, 0, .7, L + 2.6, W + 2.6, .8, "Plaster")]
    side = [("w", 2 + i * (L - 4) / 6, 1.3, 1.3, 2.7) for i in range(6)]
    o += shell(L, W, H, .5, m, side, side, [("d", W / 2 - 1.5, 0, 2, 3.6)], [("d", W / 2 - 1.5, 0, 2, 3.6)], z0, frame="Gold", trim="Gold")
    for x in np.linspace(-L / 2 - .7, L / 2 + .7, 8):
        o += [B(x, s * (W / 2 + .9), z0, .55, .55, H - 1.2, m) for s in (-1, 1)] + [B(x, s * (W / 2 + .9), z0 + H - 1.2, .75, .75, .3, "Gold") for s in (-1, 1)]
    o += [g for x in np.linspace(-L / 2 + 4, L / 2 - 6, max(3, round(L / 6))) for s in (-1, 1) for g in put([geo.cylinder(.3, H - .2, 12, 0, 1, "PaintedWood#8c1f1c"), B(0, 0, 0, .8, .8, .3, "Gold").nocol(), B(0, 0, H - .6, .7, .7, .3, "Gold").nocol()], x, s * W * .27, z0)]
    o += put([B(0, 0, 0, 1.6, 5, .5, "Plaster"), B(.2, 0, .5, 1.1, 4, .4, "PaintedWood#8c1f1c"), B(.35, 0, .9, .7, 3, .35, "Gold")] + it.soft([g for y in (-1.1, 0, 1.1) for g in (geo.cylinder(.04, .4, 7, 0, 1, "PaintedMetal#fff2b8*").move(.1, y, 1.25), geo.lathe([(0, 0), (.1, 0), (.16, .22), (0, .2)], 9, "Gold").move(.45, y + .5, 1.25), geo.sphere(.15, 7, 5, "Fabric#f2c53a").move(.45, y + .5, 1.55))]), -L / 2 + 5.2 - (3 if L < 30 else 0) + .6, W * .0, z0)
    o += put(it.rug(L * .55, W * .4, "8c1f1c"), 1.2, 0, z0) + [g for a in np.linspace(-L * .22, L * .34, 4) for g in put(it.lamp(H, 1.4), a, 0, z0)] + [B(0, 0, z0 + H - .05, L - 1.2, W - 1.2, .1, "PaintedWood#8c1f1c").nocol()]
    room(L / 2 - 3, 0, z0)
    room(-L / 2 + 5, W * .38, z0)
    zt = z0 + H + 6.4
    for i, (k, dz) in enumerate(((1, 0), (.74, .75), (.46, 1.5))):
        l = (L + 4) * k  # noqa: E741
        for s in (0, 180):
            o += [slope(l, 4.3, 4.6, roof, .55, .16, 6).rot("Z", s).move(0, 0, zt + dz), slope(l + .5, .9, .9, edge, 0, .2).move(0, -3.6, -3.95).rot("Z", s).move(0, 0, zt + dz)]
        o.append(B(0, 0, zt + dz - .1, l + .2, .35, .3, "Gold"))
        for s in (-1, 1):
            o.append(geo.prism([(-3.9, -4.5), (3.9, -4.5), (0, -.2)], .18, 0, 1, "Gold" if i == 0 else "PaintedWood#8c1f1c").rot("Z", 90).move(s * (l / 2 - .5), 0, zt + dz))
            o += [g.rot("Z", 90).move(s * l / 2, 0, zt + dz + .1) for g in ak.bargeboard(4.3, 4.7, "Gold", .4, .14, 1.4)]
            o += [g.scale(2.6, 2.6, 1).rot("Z", 90 * s).move(s * l / 2, 0, zt + dz) for g in ak.finial(2.4, "Gold")]
    for s in (0, 180):
        o += [slope(L + 4, 3.4, 1.7, roof, .2, .16, 3).move(0, -3.7, z0 + H + 1.5).rot("Z", s), slope(L + 4.4, .7, .4, edge, 0, .2).move(0, -6.7, z0 + H - .1).rot("Z", s)]
    for s in (-1, 1):
        o.append(B(s * (L / 2 + 1.85), 0, .7, 1.12, 4, .8, "Plaster"))
        o += [B(s * (L / 2 + 2.6 + .5 * i), 0, 0, .5, 4, 1.5 - .3 * i, "Plaster") for i in range(5)]
    if HD:
        for x in np.linspace(-L / 2 - .7, L / 2 + .7, 8):           # lotus capitals and column bases
            for s in (-1, 1):
                q = (x, s * (W / 2 + .9))
                o += [geo.lathe([(.3, 0), (.42, .12), (.5, .45), (.44, .5), (.36, .3), (.3, .3)], 10, "Gold", True).move(*q, z0 + H - 1.7), B(*q, z0, .72, .72, .28, "Plaster", .05), B(*q, z0 + .28, .64, .64, .12, "Gold", .03)]
        for s in (-1, 1):
            o += [g.move(-L / 2 - 1.2, s * (W / 2 + 1.25), z0) for g in ak.balustrade(L + 2.4, .85, int(L * 1.5), "Plaster")]
            for i in range(9):                                      # gilded ornament on the gables
                for j in range(9 - i):
                    y, z = (j - (8 - i) / 2) * .72, -4.1 + i * .43
                    o.append(geo.prism([(-.22, 0), (0, -.2), (.22, 0), (0, .3)], .1, .03, 1, "Gold#ffdf9a").rot("Z", 90).move(s * (L / 2 + 1.62), y, zt + z))
        for x in np.linspace(-L / 2 + 2, L / 2 - 2, 6):               # pointed window crowns
            for s in (-1, 1):
                o += [geo.prism([(-.95 + .3 * k, 0), (.95 - .3 * k, 0), (.4 - .1 * k, .5), (0, 1.3 - .3 * k), (-.4 + .1 * k, .5)], .16 + .08 * k, .03, 1, "Gold").move(x + (.0), s * (W / 2 + .1), z0 + 4.1) for k in (0, 1)]
    return o


def ring(rs, mat, seg=28, jit=0):
    g = geo.lathe(rs, seg, mat)
    if jit:
        for v in g.bm.verts:
            v.co.x += R.normal(0, jit)
            v.co.y += R.normal(0, jit)
            v.co.z += R.normal(0, jit * .6) if v.co.z > .2 else 0
    g.smooth = 50
    return g


def chedi(h=38., mat="OldStucco", base="RuinBrick", tip="OldStucco", stairs=True, jit=.05):
    """Sri Lankan style bell chedi of Ayutthaya (as at Wat Phra Si Sanphet)."""
    k = h / 38
    globals()["FINE"] = max(.65, .34 / k)                       # relief of about 35 cm on small chedis, coarser on big ones
    o = [ring([(0, 0), (12.6, 0), (12.6, 1.2), (11.9, 1.6), (11.9, 3.2), (12.2, 3.6), (0, 3.6)], base, 8, jit),
         ring([(0, 3.6), (10.6, 3.6), (10.6, 5.6), (10.9, 6), (9.8, 6.3), (9.4, 8.2), (9.7, 8.6), (0, 8.6)], base, 8, jit)]
    pr = []
    for i in range(3):
        r, z = 8.6 - i * .85, 8.6 + i * 1.5
        pr += [(r, z), (r + .25, z + .5), (r + .25, z + .9), (r - .2, z + 1.4)]
    o.append(ring([(0, 8.6), *pr, (0, 13)], mat, 32, jit * .5))
    o.append(ring([(0, 13), (6.5, 13), (6.7, 13.4), (6.0, 14), (5.5, 15.4), (5.1, 17), (4.7, 18.6), (4.0, 20), (2.9, 20.8), (0, 21)], mat, 32, jit * .5))
    o.append(geo.box(4.6, 4.6, 2.2, 0, 1, mat, True).move(0, 0, 20.8))
    o += [geo.cylinder(.32, 1.4, 8, 0, 1, mat).move(1.5 * math.cos(a), 1.5 * math.sin(a), 23) for a in np.arange(8) * math.pi / 4] + [geo.cylinder(.9, 1.4, 10, 0, 1, mat).move(0, 0, 23)]
    rr = [(0, 24.4)]
    for i in range(12):
        r, z = 2.2 * (1 - i / 13.5), 24.4 + i * .62
        rr += [(r, z), (r, z + .36), (r * .84, z + .44), (r * .84, z + .62)]
    o.append(ring([*rr, (.28, 31.9), (.22, 35), (.38, 35.4), (.10, 38), (0, 38)], tip, 16))
    if HD:
        ped = [(q * math.cos(a), q * math.sin(a), z) for q, z in ((12.1, 3.5), (12.1, 1.55), (10.2, 6.1), (8.7, 10.0), (13.6, 0)) for a in np.arange(40) * math.pi / 20]
        o += [ultra.weeds(ped, 60)] if "Stucco" in mat or "Brick" in mat else []
        o += ultra.bricks(ped, 40, .25, "RuinBrick") if "Brick" in base else []
        pet = [(5.95 * math.cos(a), 5.95 * math.sin(a), a) for a in np.arange(36) * math.pi / 18]          # lotus row under the bell
        o += [geo.prism([(-.48, 0), (.48, 0), (.4, .5), (0, 1.0), (-.4, .5)], .16, .04, 1, mat).rot("X", -14).rot("Z", math.degrees(a) + 90).move(x, y, 13.35) for x, y, a in pet]
        o += [geo.lathe([(6.35, 0), (6.6, .06), (6.6, .2), (6.35, .26)], 40, mat, True).move(0, 0, z) for z in (12.9,)]
    if stairs:
        for a in range(4):
            o += at([B(0, -12.4 + 1.35 - i * -.42, 0, 2.6, 1.6, .55 * (i + 1), base) for i in range(0, 15, 2)] + [B(0, -8.4, 8.4, 3.4, 3.6, 4.6, mat), geo.prism([(-2.1, 0), (2.1, 0), (0, 2.6)], 3.8, 0, 1, mat).move(0, -8.4, 13), B(0, -10.25, 8.6, 1.5, .1, 3, "RuinBrick#554a42")], r=90 * a)
    return [g.scale(k, k, k) for g in o]


def redent(w, n=3, z=0, s=.10):
    """Square plan with stepped corners, as on a prang."""
    q = []
    for i in range(n + 1):
        q += [(w / 2 - w * s * i, w / 2 - w * s * (n - i))]
        if i < n:
            q += [(w / 2 - w * s * (i + 1), w / 2 - w * s * (n - i))]
    out = []
    for a in range(4):
        c, t = [(1, 0), (0, 1), (-1, 0), (0, -1)][a]
        out += [(x * c - y * t, x * t + y * c, z) for x, y in q]
    return out


def prang(h=34., mat="RuinBrick", top="OldStucco", broken=False):
    k = h / 34
    o = [geo.loft([redent(w, 3, z) for w, z in sec], mat) for sec in
         ([(19, 0), (19, 1.4), (18.4, 1.8), (18.4, 3.2), (18.9, 3.6)], [(16, 3.6), (16, 5), (15.4, 5.4), (15.2, 7), (15.8, 7.4)], [(12.6, 7.4), (12.4, 8.6), (11.6, 9), (11.2, 11), (11.8, 11.5)])]
    tw = [(8.6, 11.5), (8.6, 12.4), (8.0, 12.8), (7.8, 17.2), (8.8, 17.7), (8.8, 18.2)]
    o.append(geo.loft([redent(w, 3, z) for w, z in tw], top))
    n = 4 if broken else 7
    for i in range(n):
        t = i / 7
        w, z, hh = 8.3 * math.sqrt(max(.05, 1 - t ** 2.1)), 18.2 + i * 2.0, 2.0
        o.append(geo.loft([redent(w * a, 3, z + hh * b) for a, b in ((.94, 0), (.94, .55), (1.03, .68), (1.03, .85), (.88, 1))], top))
    if not broken:
        o.append(geo.lathe([(0, 32), (1.7, 32), (1.3, 32.8), (.3, 33.2), (.12, 35.6), (0, 35.6)], 12, top))
    else:
        o += [B(R.uniform(-2.4, 2.4), R.uniform(-2.4, 2.4), 26, R.uniform(1, 2.4), R.uniform(1, 2.4), R.uniform(.8, 3), mat) for _ in range(7)]
    for a in range(4):
        o += at([B(0, -4.8, 11.5, 4.4, 2.6, 5, top), geo.prism([(-2.8, 0), (2.8, 0), (1.5, 1.6), (0, 3.6), (-1.5, 1.6)], 2.8, 0, 1, top).move(0, -4.8, 16.5), B(0, -6.13, 11.6, 1.9, .1, 3.6, "RuinBrick#4b4039")]
                + [B(0, -9.4 + .5 * i - .9, 0, 3.4, 1.2, .76 * (i + 1), mat) for i in range(0, 15, 2)], r=90 * a)
    for g in o:
        g.smooth = 30
    if HD:
        o = [ultra.erode(g, max(.75, .36 / k), .05, .3 if "Brick" in g.mat else 0) for g in o]
        for i in range(n):
            t = i / 7
            w = 8.3 * math.sqrt(max(.05, 1 - t ** 2.1))
            o += ultra.petals(w * 1.02, 18.2 + i * 2.0 + 1.7, 1.25 * (1 - .4 * t), top)
        o += ultra.petals(8.9, 18.1, 1.3, top) + ultra.petals(12, 11.4, .9, mat, 7)
        for a in range(4):                                          # pilasters and mouldings of the shrine body
            o += [g.rot("Z", 90 * a) for g in ([B(x, -4.05, 12.8, .3, .3, 4.4, top, .05) for x in (-2.75, 2.75)] + [B(0, -5.1, z, 5.1, 2.8, .16, top, .05) for z in (11.9, 12.5, 15.9)])]
        led = [(q * sx, y, z) for q, z in ((9.0, 3.6), (7.6, 7.4), (5.8, 11.5)) for sx in (-1, 1) for y in np.linspace(-q, q, 12)] + [(y, q * sx, z) for q, z in ((9.0, 3.6), (7.6, 7.4), (5.8, 11.5)) for sx in (-1, 1) for y in np.linspace(-q, q, 12)]
        o += [ultra.weeds(led, 70)] + ultra.bricks(led + [(x * 1.12, y * 1.12, 0) for x, y, z in led if z < 4], 60, .2)
    return [g.scale(k, k, k) for g in o]


def wihan(L=34, W=14, h=7.):
    """Roofless brick hall with broken walls and two rows of columns."""
    o = [B(0, 0, 0, L + 3, W + 3, 1.1, "RuinBrick"), B(0, 0, 1.1, L + .4, W + .4, .3, "RuinBrick#c8b8a4")]
    for s in (-1, 1):
        x = -L / 2
        while x < L / 2 - 1:
            w = min(R.uniform(2, 3.6), L / 2 - x)
            hh = h * R.uniform(.35, 1)
            p = [(0, 0), (w, 0), (w, hh * R.uniform(.7, 1)), (w * .6, hh), (w * .3, hh * R.uniform(.8, 1)), (0, hh * R.uniform(.7, 1))]
            o.append(geo.prism(p, 1.0, 0, 1, "RuinBrick" if R.random() < .6 else "OldStucco").move(x, s * (W / 2 - .5), 1.4))
            x += w + (R.uniform(.9, 1.4) if R.random() < .5 else 0)
        for x in (np.arange(8) - 3.5) * L / 9:
            hh = h * R.choice([.3, .55, .9, 1.05])
            o += [geo.cylinder(.55, hh, 8, 0, 1, "OldStucco" if R.random() < .4 else "RuinBrick").move(x, s * W * .24, 1.4), B(x, s * W * .24, 1.4, 1.5, 1.5, .4, "RuinBrick")]
        o.append(geo.prism([(0, 0), (4.4, 0), (4.2, h * .9), (3.2, h * 1.3), (0, h * 1.7)] if s > 0 else [(-4.4, 0), (0, 0), (0, h * 1.6), (-3, h * 1.1), (-4.2, h * .6)], 1.2, 0, 1, "RuinBrick").rot("Z", 90).move(L / 2 - .6, s * 1.6 - s * .2, 1.4))
    o += [B(-L / 2 + 4, 0, 1.4, 4, 5.4, 1.5, "RuinBrick"), B(-L / 2 + 4, 0, 2.9, 3, 4.2, .7, "OldStucco")] + [B(L / 2 + 1.8 + .45 * i, 0, 0, .45, 4, 1.1 - .28 * i, "RuinBrick") for i in range(4)]
    if HD:
        tops = []
        for g in o:
            a, b = g.bounds()
            if b[2] - a[2] > 1.2:
                ultra.erode(g, .55, .06, .22 if "Brick" in g.mat else 0)
                tops += [tuple(v.co) for v in g.bm.verts if v.normal.z > .55 and v.co.z > a[2] + 1]
        floor = [(x, y, 1.42) for x in np.linspace(-L / 2, L / 2, 18) for y in np.linspace(-W / 2, W / 2, 7)]
        o += ultra.bricks(tops, 260, .05) + ultra.bricks(floor, 90, .5) + [ultra.weeds(tops, 60), ultra.weeds(floor, 120)]
    return o


def ruinwall():
    o, x = [], -8.
    while x < 8:
        w = min(R.uniform(1.4, 2.6), 8 - x)
        a, b = R.uniform(1, 2.6, 2)
        o.append(geo.prism([(0, 0), (w, 0), (w, a), (w / 2, max(a, b) + .15), (0, b)], .8, 0, 1, "RuinBrick").move(x, 0, 0))
        x += w
    o += [B(R.uniform(-8, 8), R.choice([-1, 1]) * R.uniform(.9, 2), 0, *R.uniform(.3, .8, 2), R.uniform(.15, .4), "RuinBrick") for _ in range(9)]
    if HD:
        o = [ultra.erode(g, .35, .05, .2) for g in o]
        tops = [tuple(v.co) for g in o for v in g.bm.verts if v.normal.z > .55 and v.co.z > .7]
        foot = [(x, s * 1.1, 0) for x in np.linspace(-8, 8, 20) for s in (-1, 1)]
        o += ultra.bricks(tops, 90, .04) + ultra.bricks(foot, 50, .35) + [ultra.weeds(tops, 20), ultra.weeds(foot, 40)]
    return o


def sala():
    o = [B(0, 0, 0, 6.6, 6.6, .5, "Paving"), B(0, 0, .5, 5.8, 5.8, .1, "Wood")] + [B(x, y, .6, .24, .24, 3, "PaintedWood#8c2f1f") for x in (-2.5, 0, 2.5) for y in (-2.5, 2.5)]
    o += [B(0, s * 2.3, .6, 4.8, .4, .45, "Wood") for s in (-1, 1)]
    o += gable(7.2, 3.7, 2.8, 6.2, "RoofTile#b0441f", .25, "PaintedWood#8c2f1f", .7, "Gold", "Gold")
    for k, x, y, z, r in (("teaset", -.8, 2.3, 1.05, 0), ("flowervase", 1.7, 2.32, 1.05, 0), ("radio", .8, 2.35, 1.05, 0), ("bookstack", -1.6, -2.3, 1.05, 180), ("cushion", 1.2, 2.25, 1.05, 0), ("cushion", -1.9, 2.25, 1.05, 0),
                          ("reedmat", 1.9, -.6, .6, 90), ("palmpot", -2.1, -1.9, .6, 0), ("palmpot", 2.1, 1.75, .6, 0), ("waterfilter", 1.7, -2.3, 1.05, 180), ("fruitbowl", .4, -2.3, 1.05, 0), ("sandals", 1.2, -1.75, .6, 180), ("fern", -2.1, 1.7, .6, 0)):
        o += put([it.S(k)], x, y, z, r)
    return o


# ---------------------------------------------------------------- street furniture

def side(pts, w, mat, bv=.003):
    """Side view (y, z) of a part, w wide."""
    return geo.prism(pts, w, bv, 2 if HD else 1, mat).rot("Z", 90)


def tube_y(r, y0, y1, z, mat="Steel", ri=0, seg=0):
    """Round bar or barrel along Y."""
    n = seg or (28 if HD else 10)
    g = geo.pipe(r, ri, y1 - y0, n, .001, mat) if ri else geo.cylinder(r, y1 - y0, n, .001, 1, mat)
    return g.rot("X", 90).move(0, y1, z)


def guns(P):
    """Hand-held things of the town's dark side. Origin = the grip, muzzle to -Y. Generic shapes, no real product."""
    blk, gry, wood = "PaintedMetal#24272b", "Steel#8b9096", "Wood#8a5a34"
    n = 26 if HD else 7
    guard = lambda y, z, r=.03: geo.sweep([(0, y + r * math.cos(a), z + r * .8 * math.sin(a)) for a in np.linspace(.2, -math.pi - .2, 13 if HD else 7)], .004, 8 if HD else 5, blk)  # noqa: E731
    ribs = lambda y0, y1, k, w, z, h, m: [B(0, y, z, w, .0035, h, m) for y in np.linspace(y0, y1, k)]  # noqa: E731
    P.add("pistol", [side([(-.165, .03), (.05, .03), (.05, .062), (.044, .068), (-.165, .068)], .028, gry), side([(-.16, .012), (.035, .012), (.045, .03), (-.16, .03)], .024, blk),
                     side([(-.028, .014), (.036, .014), (.058, -.095), (.004, -.1)], .03, "Plastic#1f2225"), side([(-.0, -.1), (.06, -.095), (.058, -.107), (-.004, -.112)], .032, blk),
                     tube_y(.0085, -.172, -.1, .05, "Steel#3a3d40", .0055), guard(-.052, .012), side([(-.05, .012), (-.044, .012), (-.05, -.012), (-.056, -.01)], .007, gry),
                     B(0, -.155, .068, .005, .008, .008, blk), B(0, .038, .068, .018, .008, .008, blk), side([(.05, .034), (.062, .05), (.058, .064), (.05, .06)], .008, blk),
                     *ribs(.012, .042, n, .0305, .034, .026, blk), *[B(s * .0145, -.02, .02 + 0 * s, .003, .02, .006, blk) for s in (-1, 1)]]
          + ([B(s * .0155, .015 + .009 * k, -.02 - .0095 * j, .001, .005, .005, "Plastic#33373b") for s in (-1, 1) for k in range(3) for j in range(7)] if HD else []), "tool")
    P.add("shotgun", [tube_y(.0125, -.72, -.02, .06, blk, .0095), tube_y(.0115, -.62, -.02, .033, blk), side([(-.06, .012), (.12, .008), (.12, .06), (.1, .076), (-.06, .076)], .036, gry),
                      side([(.1, .066), (.16, .05), (.2, .02), (.42, -.005), (.43, -.13), (.4, -.135), (.18, -.035), (.13, -.012), (.1, .01)], .036, wood, .008), B(0, .436, -.13, .038, .014, .125, "Rubber"),
                      tube_y(.021, -.44, -.22, .033, wood, .0125), *[tube_y(.0222, y, y + .006, .033, "Wood#5f3b20", .0125) for y in np.linspace(-.43, -.24, 14 if HD else 6)], guard(.075, .008), side([(.07, .01), (.077, .01), (.072, -.014), (.066, -.012)], .007, gry),
                      B(0, -.71, .072, .004, .006, .007, "Gold"), tube_y(.016, -.6, -.585, .046, blk), B(.0185, .02, .045, .004, .06, .018, "Steel#3a3d40")], "tool")
    P.add("rifle", [side([(-.12, .012), (.14, .012), (.16, .03), (.16, .075), (-.12, .075)], .042, blk), tube_y(.009, -.56, -.1, .05, "Steel#3a3d40", .0055), tube_y(.014, -.62, -.55, .05, blk, .006),
                    side([(-.36, .03), (-.12, .026), (-.12, .078), (-.36, .072)], .046, "Plastic#4a5140", .006), *[B(s * .0235, y, .046, .002, .034, .01, blk) for s in (-1, 1) for y in np.linspace(-.33, -.15, 5)],
                    side([(-.01, .014), (.036, .014), (.066, -.09), (.024, -.1)], .03, "Plastic#1f2225"), side([(-.1, .014), (-.045, .014), (-.052, -.06), (-.075, -.15), (-.125, -.14), (-.108, -.06)], .025, gry),
                    side([(.16, .035), (.3, .04), (.39, -.05), (.39, .07), (.16, .072)], .034, "Plastic#4a5140", .006), B(0, .394, -.052, .036, .01, .124, "Rubber"), guard(-.03, .012, .028), side([(-.032, .014), (-.026, .014), (-.03, -.01), (-.036, -.008)], .007, gry),
                    B(0, -.02, .075, .02, .22, .009, blk), *ribs(-.12, .08, 30 if HD else 8, .022, .083, .004, blk), side([(-.005, .087), (.075, .087), (.075, .1), (-.005, .1)], .016, blk), tube_y(.019, -.02, .09, .115, blk, .014), B(0, -.5, .055, .005, .012, .045, blk), tube_y(.011, -.51, -.49, .05, blk),
                    B(.0215, .03, .046, .003, .07, .016, "Steel#3a3d40")], "tool")
    P.add("bat", [geo.lathe([(0, -.12), (.022, -.12), (.022, -.1), (.015, -.09), (.016, .15), (.03, .5), (.033, .68), (.024, .72), (0, .725)], 24 if HD else 9, "Wood#b98a55"), geo.cylinder(.0172, .2, 14 if HD else 8, 0, 1, "Fabric#2b2b2b").move(0, 0, -.08)], "tool")
    P.add("ledger", [B(0, 0, 0, .3, .22, .012, "Leather#7a1f1a"), B(.004, 0, .012, .29, .205, .035, "Fabric#f0ead8"), B(0, 0, .047, .3, .22, .012, "Leather#7a1f1a"), B(-.151, 0, 0, .012, .22, .059, "Leather#5f1512"), B(.02, 0, .059, .12, .07, .002, "Gold")], "tool")
    P.add("coin", [geo.cylinder(.15, .022, 28, 0, 1, "Gold#ffc02e*").rot("X", 90).move(0, .011, .19), *[geo.lathe([(.132, 0), (.16, 0), (.164, .008), (.16, .03), (.132, .03), (.128, .015)], 28, "Gold#ffd35a*", True).rot("X", 90).move(0, .015, .19)],
                   *[B(x, y, z, w, .008, h, "Gold#c98a12") for y in (-.014, .014) for x, z, w, h in ((-.045, .12, .018, .14), (.0, .12, .08, .016), (.0, .182, .08, .016), (-.005, .244, .07, .016), (.045, .133, .018, .05), (.04, .196, .018, .05), (0, .095, .012, .19))]], "small", l1=(.01, .3), l2=(.03, .2))
    P.add("target", [B(0, .02, 0, .5, .34, .05, "Steel"), B(0, .03, .05, .05, .04, .75, "Steel"), geo.loft([[(x, y, z) for x, _, y in geo.superellipse(0, 0, w, .025, 6, 14)] for z, w in ((.78, .34), (.9, .46), (1.35, .5), (1.45, .4), (1.5, .16), (1.55, .2), (1.68, .24), (1.78, .18), (1.82, .06))], "PaintedWood#2b2f33"),
                     *[geo.cylinder(r, .004, 28 if HD else 16, 0, 1, f"PaintedWood#{c}").rot("X", 90).move(0, -.013 - .002 * i, 1.18) for i, (r, c) in enumerate(((.19, "f4ecd9"), (.135, "a8231c"), (.08, "f4ecd9"), (.035, "a8231c")))]], "tool")


def props(P):
    things.add(P, True)
    P.add("cart1", lambda: things.noodlecart("Fabric#c9302c", "PaintedMetal#c9a24a", True), "prop", l1=(.1, .5), l2=(.3, .22), radius=1.0, mass=120)
    things.meals(P)
    P.add("lotus", [geo.cylinder(r, .02, 9, 0, 1, "Fabric#4f8f3a").move(x, y, .03) for x, y, r in ((0, 0, .5), (.9, .3, .4), (-.6, .8, .45), (.3, -1, .36))] + [geo.lathe([(0, .05), (.1, .1), (.2, .32), (.06, .3), (0, .25)], 7, "Plastic#e77fb0").move(x, y, 0) for x, y in ((.4, .5), (-.3, .3))], "plant")
    P.add("pier", [B(0, i * 1.0 - 5.5, .9, 3, .96, .1, "Wood") for i in range(12)] + [geo.cylinder(.14, 5.4, 8, 0, 1, "Wood").move(x, y, -4) for x in (-1.4, 1.4) for y in (-5.6, -1.8, 1.8, 5.6)], "prop0")
    # one 12 m bridge piece, deck top at z=0, road along Y, 11 m wide
    P.add("bridge", [B(0, 0, -.5, 11.4, 12, .42, "Concrete"), *[B(s * 5.45, 0, -.1, .3, 12, .95, "Concrete") for s in (-1, 1)], *[B(s * 3.4, 0, -1.7, .8, 12, 1.2, "Concrete") for s in (-1, 1)]], "prop0")
    P.add("bridgepier", [B(0, 0, -11, 9.6, 1.4, 9.4, "Concrete"), B(0, 0, -1.9, 10.6, 1.8, .4, "Concrete")], "prop0")
    P.add("rail", [B(s * .5, 0, .12, .07, 12, .14, "Steel#a58b78") for s in (-1, 1)] + [B(0, -5.6 + i * .8, 0, 2, .24, .13, "Concrete") for i in range(15)], "prop0")
    P.add("haystack", [geo.lathe([(0, 0), (1.5, 0), (1.7, .6), (1.2, 1.7), (.2, 2.5), (0, 2.5)], 12, "GDirt#ffe39a")], "prop", radius=1.6, mass=80)
    P.add("rubble", [geo.box(*R.uniform(.25, 1.1, 3), 0, 1, str(R.choice(["Concrete", "BrickNew", "RuinBrick"]))).rot("X", R.uniform(0, 60)).rot("Z", R.uniform(0, 90)).move(R.normal(0, 1), R.normal(0, 1), .15) for _ in range(12)], "prop0")
    # tools
    P.add("hammer", [geo.cylinder(.022, .95, 8, 0, 1, "Wood").move(0, 0, -.2), geo.box(.13, .3, .13, .012, 1, "Steel").move(0, 0, .72)], "tool")
    P.add("bomb", [geo.cylinder(.06, .26, 10, .008, 1, "Plastic#a8231c"), geo.cylinder(.035, .05, 8, 0, 1, "Steel").move(0, 0, .26), B(0, -.06, .08, .08, .03, .08, "PaintedMetal#ffcc33*")], "tool")
    P.add("launcher", [geo.pipe(.075, .06, 1.25, 12, 0, "PaintedMetal#55603f").rot("X", 90).move(0, .5, 0), geo.cylinder(.10, .2, 12, 0, 1, "PaintedMetal#3c4430").rot("X", 90).move(0, .55, 0), B(0, -.1, -.2, .04, .07, .18, "Plastic#222222"), B(0, .15, -.18, .04, .07, .16, "Plastic#222222"), B(.09, 0, .05, .03, .14, .09, "Plastic#222222")], "tool")
    P.add("rocket", [geo.lathe([(0, -.35), (.045, -.35), (.045, .1), (.075, .18), (.05, .36), (0, .46)], 10, "PaintedMetal#59683f").rot("X", 90)], "tool")
    guns(P)


# ---------------------------------------------------------------- trees

def cards(c, r, n, size, mat="Leaf", tint=""):
    """n leaf cards inside an ellipsoid crown."""
    q = []
    for i in range(n):
        d = R.normal(size=3)
        d /= np.linalg.norm(d)
        p = np.array(c) + d * np.array(r) * R.uniform(.45, 1) ** .6
        u = np.cross(d, R.normal(size=3))
        u /= np.linalg.norm(u)
        v = np.cross(d + R.normal(0, .5, 3), u)
        v /= np.linalg.norm(v)
        s = size * R.uniform(.75, 1.25)
        q.append(([tuple(p + s * (a * u + b * v)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 0), (1, 0), (1, 1), (0, 1)]))
    g = raw(q, mat + tint)
    g.puff = tuple(np.array(c) - [0, 0, r[2] * .5])
    return g


def broadleaf(P, name, h, trunk, crowns, tint="", mat="Leaf", dens=1.0, card=1.5, **k):
    bk, lv = [], [[], [], []]
    top = h * .42
    if HD:
        o = [ultra.trunk(top + .2, trunk, (.03 * h, 0))]
        for c, r in crowns:
            c, r = np.array(c) * h, np.array(r) * h
            a = float(r[0] * r[1] + r[0] * r[2] * 2)
            o += ultra.crown(globals(), c, r, round(a * dens * 10), card * .46, mat, tint, (.02 * h, 0, top * .9), trunk)
        P.add(name, o, "tree")
        return
    low = [geo.sweep([(0, 0, -.3), (.05 * h * .3, 0, top * .5), (0, 0, top)], trunk, 5, "Bark", taper=lambda t: 1.35 - .6 * t)]
    bk.append(geo.sweep([(0, 0, -.3), (.05 * h * .3, 0, top * .5), (0, 0, top)], trunk, 8, "Bark", taper=lambda t: 1.35 - .6 * t))
    for c, r in crowns:
        c = np.array(c) * h
        r = np.array(r) * h
        bk.append(geo.sweep([(0, 0, top * .8), tuple(np.array([0, 0, top]) * .5 + c * .5 - [0, 0, r[2] * .3]), tuple(c)], trunk * .5, 6, "Bark", taper=lambda t: 1 - .75 * t))
        low.append(geo.sweep([(0, 0, top * .8), tuple(c)], trunk * .5, 3, "Bark", taper=lambda t: 1 - .75 * t))      # boughs also from afar
        a = float(r[0] * r[1] + r[0] * r[2] * 2)
        for i, (n, s) in enumerate(((1.5, 1), (1.0, 1.22), (.42, 1.85))):        # fewer and larger, but the same leaf area and outline: the crown keeps its gaps
            lv[i].append(cards(c, r, max(2, round(a * dens * n)), card * s, mat, tint))
    P.add(name, bk + lv[0], "tree", lods=[low + lv[1], low + lv[2]], radius=trunk * 1.2, mass=700, **k)


def palmtree(P, name, h, r, n, L, w, droop, tint="", nuts=None, **k):
    def crown(n, seg):
        q = []
        for i in range(n):
            a, up = i * 2.39996, .95 - 1.35 * i / n
            pts, p, e = [np.zeros(3)], np.zeros(3), up
            for _ in range(seg):
                p = p + L / seg * np.array([math.cos(e), 0, math.sin(e)])
                e -= droop / seg
                pts.append(p)
            for j in range(seg):
                for s in (-1, 1):
                    A, B_ = pts[j], pts[j + 1]
                    ed = np.array([0, s * w, -w * .35])
                    q.append(([A, B_, B_ + ed, A + ed][:: s], [(j / seg, .5), ((j + 1) / seg, .5), ((j + 1) / seg, .5 + s * .5), (j / seg, .5 + s * .5)][:: s]))
                    c, t = math.cos(a), math.sin(a)
                    q[-1] = ([(x * c - y * t, x * t + y * c, z + h) for x, y, z in q[-1][0]], q[-1][1])
        g = raw(q, "Palm" + tint)
        g.puff = (0, 0, h - 1.5)
        return g
    lean = h * .05
    if HD:
        o = [ultra.trunk(h, r, (0, 0), 1.7)] if name != "banana" else [geo.sweep([(-lean, 0, -.3), (-lean * .3, 0, h * .5), (0, 0, h)], r * 1.1, 10, "Blade#b9c98a", taper=lambda t: 1.3 - .6 * t)]
        if name == "banana":
            for i in range(n + 2):
                o.append(ultra.big_leaf(L * ultra.RH.uniform(.85, 1.1), w * .95, droop, 1.15 - 1.1 * i / n, "#a9d06a", 40, split=.10).rot("Z", math.degrees(i * 2.39996)).move(0, 0, h - .1))
        else:
            o += ultra.palm_crown(h, L, w, droop, n + 8, 90 if n < 24 else 64, "#8fb35e" if name == "coconut" else "#9db884")
            o += [geo.lathe([(r * 1.02, 0), (r * 1.12, .05), (r * 1.02, .1)], 14, "Bark#8a7a64", True).scale(k, k, 1).move(0, 0, z) for z, k in ((z, 1.24 - .53 * z / h) for z in np.arange(.8, h - .3, .34))]
        if nuts:
            o += [geo.sphere(.15 * q, 6, 4, nuts, 1.2).move((.30 + .1 * (i % 2)) * math.cos(i * .8), (.30 + .1 * (i % 2)) * math.sin(i * .8), h - .25 - .22 * (i % 3)) for i, q in enumerate(ultra.RH.uniform(.8, 1.1, 14))]
        P.add(name, o, "tree")
        return
    tr = geo.sweep([(-lean, 0, -.3), (-lean * .3, 0, h * .5), (0, 0, h)], r, 8, "Bark#cfc4b4", taper=lambda t: 1.25 - .4 * t)
    lo = geo.sweep([(-lean, 0, -.3), (0, 0, h)], r, 4, "Bark#cfc4b4")
    ex = [geo.sphere(.2, 7, 5, nuts).move(.32 * math.cos(a), .32 * math.sin(a), h - .3) for a in range(0, 6)] if nuts else []
    P.add(name, [tr, crown(n, 5), *ex], "tree", lods=[[lo, crown(n * 2 // 3, 3)], [lo, crown(max(6, n // 3), 2)]], radius=r * 1.3, mass=450, **k)


def trees(P):
    broadleaf(P, "raintree", 14, .55, [((.28, 0, .72), (.33, .30, .13)), ((-.27, .12, .70), (.32, .30, .13)), ((0, -.27, .74), (.32, .27, .13)), ((.02, .22, .82), (.32, .28, .13))], dens=1.9, card=1.25)
    broadleaf(P, "bodhi", 12, .5, [((.14, 0, .66), (.24, .24, .20)), ((-.16, .08, .64), (.24, .24, .20)), ((0, -.02, .84), (.22, .22, .16))], "#d8f0b0", dens=2.0, card=1.05)
    broadleaf(P, "mango", 7.5, .26, [((0, 0, .66), (.34, .34, .30))], "#b8d49a", dens=5.2 if HD else 2.6, card=.75)
    broadleaf(P, "bougainvillea", 2.6, .07, [((0, 0, .55), (.5, .5, .42))], mat="Flower", dens=8, card=.42)
    broadleaf(P, "flametree", 9, .32, [((.14, 0, .72), (.36, .34, .14)), ((-.18, .1, .70), (.34, .34, .14))], "#ff9a6a", mat="Flower", dens=2.4, card=.9)
    palmtree(P, "coconut", 11, .19, 20, 4.2, .85, 1.7, nuts="Plastic#7f8f3a")
    palmtree(P, "sugarpalm", 15, .32, 26, 2.3, 1.05, .9, "#c4d8b8", nuts="Plastic#2c2420")
    palmtree(P, "banana", 2.6, .13, 9, 2.5, .42, 1.5, "#dcff9a")
    if HD:
        o = [cards((0, 0, .5), (.8, .8, .5), 300, .19, "Leaf", "#c8e09a")] + [ultra.tube([(0, 0, 0), (.3 * math.cos(a), .3 * math.sin(a), .3), (.6 * math.cos(a), .6 * math.sin(a), .7)], .03, .008, 6) for a in range(7)]
        P.add("bush", o, "plant")
        def lawn(n, h, tint):                                        # 2 x 2 m of short blades
            V, F, U = [], [], []
            for x, y in R.uniform(-1.05, 1.05, (n, 2)):
                a, l, b, o = R.uniform(0, 6.28), h * R.uniform(.5, 1.3), R.uniform(.2, .9), len(V)  # noqa: E741
                c, s, w = math.cos(a), math.sin(a), .0075
                V += [(x - s * w, y + c * w, 0), (x + s * w, y - c * w, 0), (x + c * l * b * .35 - s * w * .8, y + s * l * b * .35 + c * w * .8, l * .6), (x + c * l * b * .35 + s * w * .8, y + s * l * b * .35 - c * w * .8, l * .6), (x + c * l * b, y + s * l * b, l * (1 - .25 * b))]
                F += [(o, o + 1, o + 3, o + 2), (o + 2, o + 3, o + 4)]
                U += [((0, 0), (1, 0), (1, .6), (0, .6)), ((0, .6), (1, .6), (.5, 1))]
            return ultra.mesh(V, F, U, "Blade" + tint, uvraw=True, puff=(0, 0, -6), fine=True)
        P.add("lawn", [lawn(1000, .13, "#86a552")], "plant")
        P.add("grass0", [ultra.tuft(90, .55, "#8fae5e")], "plant")
        P.add("grass1", [ultra.tuft(110, .85, "#c9c46a")], "plant")
        return
    bush = [cards((0, 0, .5), (.8, .8, .5), n, s, "Leaf", "#c8e09a") for n, s in ((16, .55), (8, .8), (3, 1.2))]
    P.add("bush", [bush[0]], "plant", lods=[[bush[1]], [bush[2]]])
    P.add("lawn", [B(0, 0, 0, .01, .01, .01, "Blade")], "plant")
    def blades(n, s, w, seg, tint):                                  # single bent blades in three or four small bunches: no cards, no straight edges
        V, F, U = [], [], []
        C = R.normal(0, s * .52, (max(2, round(n / 7)), 2))
        for k in range(n):
            (cx, cy), a = C[k % len(C)], R.uniform(0, 6.28)
            x, y = R.normal((cx, cy), s * .17)
            c, q, l, bend, o = math.cos(a), math.sin(a), s * R.uniform(.5, 1.25), R.uniform(.2, .85), len(V)  # noqa: E741
            for t in [i / seg for i in range(seg)]:
                r, z, h = l * bend * t ** 1.7, l * t * (1 - .35 * bend * t), w * (1 - t * .75)
                V += [(x + c * r + q * h, y + q * r - c * h, z), (x + c * r - q * h, y + q * r + c * h, z)]
            V.append((x + c * l * bend, y + q * l * bend, l * (1 - .35 * bend)))
            for i in range(seg - 1):
                F.append((o + 2 * i, o + 2 * i + 2, o + 2 * i + 3, o + 2 * i + 1))
                U.append([(0, i / seg), (0, (i + 1) / seg), (1, (i + 1) / seg), (1, i / seg)])
            F.append((o + 2 * seg - 2, o + 2 * seg, o + 2 * seg - 1))
            U.append([(0, 1 - 1 / seg), (.5, 1), (1, 1 - 1 / seg)])
        return ultra.mesh(V, F, U, "Blade" + tint, uvraw=True, puff=(0, 0, -3), fine=True)
    for i, (s, tint) in enumerate(((.55, "#8fae5e"), (.85, "#c9c46a"))):
        P.add(f"grass{i}", [blades(56, s, .013 + .006 * i, 3, tint)], "plant", lods=[[blades(30, s, .034, 2, tint)], [blades(9, s, .07, 1, tint)]])


# ---------------------------------------------------------------- vehicles (front = -Y)

def wheel(P, name, r, w, spokes=5, rim="Steel"):
    if HD:
        P.add(name, [hk.tyre(r, w, r * .62, 44, segs=64), hk.rim(r * .64, w * .86, spokes, rim, segs=48), [geo.cylinder(.012, .012, 6, 0, 1, "Steel").rot("Y", 90 * s).move(s * w * .36, r * .16 * math.cos(a), r * .16 * math.sin(a)) for a in np.arange(5) * 1.2566 for s in (-1, 1)],
                     geo.cylinder(r * .42, .02, 36, .002, 1, "Steel#9a9a9a").rot("Y", 90).move(-.01, 0, 0)], "part")
        return
    P.add(name, [hk.tyre(r, w, r * .62, 0, segs=20), hk.rim(r * .64, w * .86, spokes, rim, segs=16), [geo.box(w * .7, .03, .02, 0, 1, "Rubber").move(0, 0, r).rot("X", a) for a in range(0, 360, 20)]], "part", l1=(.2, .35), l2=(.4, .12))


def vehicles(P):
    wheel(P, "wheel_b", .29, .09, 6)
    cars.add_all(P, globals())
    m = "PaintedMetal!"
    if HD:
        geo.curvy = True
    P.add("motorbike", [geo.loft([geo.superellipse(0, z, w, h, 3, 14, y=y) for y, w, h, z in ((-.42, .10, .3, .62), (-.3, .26, .42, .62), (-.05, .22, .26, .50), (.25, .28, .34, .60), (.72, .18, .16, .72), (.86, .06, .08, .76))], m), geo.box(.27, .72, .09, .03, 1, "Leather#2b2624").move(0, .28, .80),
                       geo.box(.36, .05, .5, .02, 1, m).rot("X", -20).move(0, -.45, .62), geo.sweep([(-.32, -.36, 1.02), (0, -.45, .98), (.32, -.36, 1.02)], .016, 6, "Rubber"), *[geo.sweep([(s * .07, -.42, .95), (s * .07, -.62, .29)], .02, 5, "Steel") for s in (-1, 1)], geo.box(.2, .1, .14, .03, 1, "PaintedMetal#fff6dc*").move(0, -.5, .92),
                       geo.box(.14, .05, .08, .01, 1, "PaintedMetal#d9261c*").move(0, .86, .74), geo.box(.24, .34, .26, .03, 1, "Steel").move(0, .05, .34), geo.sweep([(.13, .05, .28), (.15, .75, .34)], .035, 6, "Steel"), geo.box(.12, .5, .04, .01, 1, "Plastic#222222").move(0, -.62, .62), geo.box(.06, .5, .06, 0, 1, "Steel").move(-.1, .4, .3)],
          "vehicle", l1=(.12, .6), l2=(.4, .3), wheels=[[0, .29, .62], [0, .29, -.62]], wheel="wheel_b", mass=130, power=14, top=28, seat=[0, .42, -.22])
    hull = lambda u, v: ((u * 2 - 1) * (.78 * math.sin(math.pi * min(1, .04 + v * .62 + .10)) ** .8), -5 + 9.4 * v, .62 * abs(u * 2 - 1) ** 2.4 - .22 + 1.25 * max(0, (.24 - v) / .24) ** 2 + .15 * max(0, v - .8))  # noqa: E731
    b = [geo.sheet(hull, 8, 18, .05, "Wood"), *[B(0, y, .22, 1.2, .3, .05, "Wood") for y in (-2, -.9, .2, 1.3)], *[B(s * .62, y, .3, .04, .04, 1.5, "Steel") for s in (-1, 1) for y in (-2.4, 1.6)], geo.sheet(lambda u, v: (1.7 * (u - .5), -2.7 + 4.6 * v, 1.78 + .22 * math.sin(math.pi * u)), 6, 1, .04, "Fabric!"),
         geo.box(.45, .7, .45, .03, 1, "Steel").move(0, 3.7, .78), geo.cylinder(.12, .5, 8, 0, 1, "PaintedMetal#c4161c").move(0, 3.5, .95), geo.sweep([(0, 3.9, .7), (0, 6.6, -.35)], .035, 6, "Steel"), geo.cylinder(.16, .03, 8, 0, 1, "Steel").rot("X", 70).move(0, 6.6, -.35), geo.sweep([(0, 3.5, 1.0), (.1, 2.5, 1.15)], .025, 5, "Steel"),
         *[geo.sweep([(0, -4.75, 1.0), (.03 * i, -4.85, .55)], .035, 5, f"Fabric#{c}") for i, c in enumerate(("e23b3b", "f2c230", "3b8b5a"))]]
    P.add("boat", b, "vehicle", l1=(.3, .6), l2=(.9, .35), wheels=[], wheel=None, mass=600, power=5, top=17, boat=True, seat=[0, .3, -2.4])


# ---------------------------------------------------------------- the farm

def hut():
    """Poor farmer's hut on short posts: bamboo walls, thatch."""
    w, d, F, H = 5.4, 4.4, .9, 2.2
    X, Y = w / 2, d / 2
    m = "PaintedWood#a58c5c!"
    o = [B(x, y, 0, .16, .16, F + H, "Wood") for x in (-X, 0, X) for y in (-Y, Y)] + [B(0, -.7, F - .12, w + .3, d + 1.6, .12, "Wood")]
    o += shell(w, d, H, .08, m, [("d", 2.1, 0, 1.15, 1.95), ("w", .6, .8, .9, .9), ("w", 3.9, .8, .9, .9)], [("w", 2.2, .8, .9, .9)], [("w", 1.7, .8, .9, .9)], [("w", 1.7, .8, .9, .9)], F, frame="Wood", trim="Wood")
    o += [B(0, 0, F + H - .03, w - .1, d - .1, .03, "Straw#d8c08a").nocol()] + put(it.bed(1.1, "b0624f"), 1.9, .95, F) + put(it.soft([B(0, 0, 0, 1.3, 1.9, .03, "Straw#d8c890")]), -1.7, .5, F) + put(it.jar(.5), -2.3, 1.7, F) + put(it.table(.7, .45, .4), -1.4, 1.75, F)
    room(0, .3, F)
    o += gable(w + 1.4, Y + 1.0, 2.2, F + H + 1.72, "Straw#e8cf98", .12, m, .7, "Straw#c9a862")
    o += [slope(w + 1.2, 1.7, .5, "Straw#e8cf98", .03).move(0, -Y - .1, F + H + .05)] + [B(x, -Y - 1.4, 0, .12, .12, F + H - .35, "Wood") for x in (-X, X)]
    o += [g.move(0, -Y - 1.45, 0) for g in ak.stair(1.2, F, 3, .26, rail=0)]
    o += [geo.lathe([(0, 0), (.34, .02), (.48, .4), (.42, .75), (.30, .85), (.30, .92), (0, .92)], 14, "Clay#a8562f").move(X + .75, -Y + .3 + k, 0) for k in (0, 1.1)]
    if HD:
        o += [geo.cylinder(.03, H, 8, .004, 1, "PaintedWood#c2a868").move(-X + .1 + i * .21, s * (Y + .07), F) for i in range(26) for s in (1,)]
        th = [(x, s * (Y + .98), F + H + 1.72 - 2.2 - .05) for x in np.linspace(-X - .7, X + .7, 60) for s in (-1, 1)]
        o += [ultra.mesh([v for q in th for v in ((q[0] - .035, q[1], q[2] + .1), (q[0] + .035, q[1], q[2] + .1), (q[0] + ultra.RH.normal(0, .02), q[1] * 1.03, q[2] - ultra.RH.uniform(.1, .28)))], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(th))], [((0, 0), (.1, 0), (.05, .3))] * len(th), "Straw#e8cf98", fine=True)]
    return o


def barn():
    """Rice barn: closed loft on posts, open bay for sacks and carts."""
    w, d, F, H = 9., 7., 2.9, 2.6
    m = "PaintedWood#8f5f3a!"
    up = Flight(w / 2 - .5, -1.6, F - .02, 0, t=.16)
    o = [B(0, 0, 0, w + 1, d + 1, .18, "Concrete")] + [B(x, y, .18, .28, .28, F - .2, "Wood") for x in (-w / 2 + .2, 0, w / 2 - .2) for y in (-d / 2 + .2, d / 2 - .2)] + [*slab(-w / 2, w / 2, -d / 2, d / 2, F, .16, "Wood", [up.hole])] + up.steps(.18) + up.guard(F + .16)
    o += put(it.sacks(4, 3, 3), -2.2, 1.6, F + .16) + put(it.shelf(1.8, 1.6, 2, .5, 3, "Wood"), -3.9, -1.8, F + .16, 90) + put(it.lamp(H, 1), 0, 0, F + .16)
    room(-1, -1.6, F + .16)
    room(0, 0, .18)
    o += shell(w, d, H, .12, m, [("d", 3.8, 0, 1.4, 2.0), ("w", 1.2, .9, 1.4, 1.0), ("w", 6.4, .9, 1.4, 1.0)], [("w", 1.2, .9, 1.4, 1.0), ("w", 6.4, .9, 1.4, 1.0)], [("w", 2.6, 1.2, 1.4, .8)], [("w", 2.6, 1.2, 1.4, .8)], F + .16, frame="Wood", trim="Wood")
    o += gable(w + 1.4, d / 2 + .9, 2.5, F + H + 2.1, "Corrugated#c98a6a", wall_mat=m, over=.8, ridge="Steel")
    o += [B(-3.4 + i * .8, 2.4 - .8 * (j % 2) * .5, .18 + .32 * j, .72, .48, .32, "Fabric#e9dfc4", .1) for i in range(5) for j in range(3)]
    return o


def mill():
    """Rice mill: big shed, two silos with elevator, sign."""
    W, D = 26., 16.
    m = "Corrugated#cfd8dc!"
    o = [B(0, 0, 0, W + 14, D + 6, .15, "Concrete")] + at(shell(W, D, 6.6, .15, m, [("o", 3, 0, 5, 4.6), ("s", 11, 0, 4.4, 4.4), ("d", 18, 0, 1.2, 2.2), ("w", 20.5, 1.0, 3.2, 1.4)], [("s", 10, 0, 5, 4.4), ("w", 2, 1.1, 2.2, 1.3), ("w", 6, 1.1, 2.2, 1.3), ("d", 17, 0, 1.2, 2.2), ("w", 20, 1.1, 2.2, 1.3)], [("w", 3, 3.6, 9, 1.2)], [("w", 3, 3.6, 9, 1.2)], .15), -5, 0)
    o += [g.move(-5) for g in gable(W + .8, D / 2 + .6, 2.6, 9.4, m, wall_mat=m, over=.4, ridge="Steel")]
    for a, b in ((-9, 3), (-3.6, 3)):                             # husking and polishing machines
        o += put([B(0, 0, 0, 2.4, 1.6, 1.3, "PaintedMetal#2f7f5a", .02), geo.lathe([(0, 1.3), (.3, 1.3), (.9, 2.5), (0, 2.5)], 12, "Steel"), geo.cylinder(.35, .3, 14, 0, 1, "Steel").rot("Y", 90).move(1.2, 0, .8), geo.sweep([(-1, 0, 1.2), (-1.8, 0, 2), (-1.8, 0, 2.7)], .14, 7, "Steel").nocol(), B(0, -1.4, .5, .7, 1.2, .08, "Rubber")], a, b, .15)
    o += put(it.sacks(4, 3, 4), 4.6, 4.4, .15) + put(it.desk(1.4), 5.4, -5, .15, 90) + put(it.chair(), 6.2, -5, .15, -90) + [g for a in (-13, -5, 3) for b in (-7.7, 7.7) for g in put(it.lamp(5.9, 2), a, b, .15)]
    room(-7, -3, .15)
    room(3, -2, .15)
    for y in (-3.4, 3.4):
        o += [geo.cylinder(2.7, 9, 28, 0, 1, "Corrugated").move(12.4, y, .9), geo.lathe([(0, 11.6), (.4, 11.6), (2.85, 9.9), (2.7, 9.8), (0, 9.8)], 28, "Steel"
              ).move(12.4, y, 0)] + [B(12.4 + 2 * math.cos(a), y + 2 * math.sin(a), .15, .3, .3, .9, "Steel") for a in np.arange(6) * math.pi / 3]
        o += [geo.lathe([(r, 0), (r + .07, .04), (r, .08)], 28, "Steel", True).move(12.4, y, 1.4 + 1.2 * i) for r in (2.7,) for i in range(7)] if HD else []
    o += [B(9.2, 0, .15, .9, .9, 13.4, "PaintedMetal#d9a21b"), geo.sweep([(9.2, 0, 13.3), (12.4, 3.4, 11.5)], .16, 6, "Steel"), geo.sweep([(9.2, 0, 13.3), (12.4, -3.4, 11.5)], .16, 6, "Steel")]
    o += [B(-13.5 + (i % 4) * 1.0, -1 + (i // 4) * .8, .15 + .35 * k, .9, .6, .35, "Fabric#efe6cf", .1) for i in range(12) for k in range(3 - (i % 2))]
    o += [B(-1, -D / 2 - 3.4, .15, 3.2, 3.2, .12, "Steel"), B(1.1, -D / 2 - 3.4, .15, .25, .25, 1.3, "PaintedMetal#3b6ea5"), B(1.1, -D / 2 - 3.5, 1.4, .5, .12, .35, "PaintedMetal#101418*")]
    return o + sign(12, 11, 2.2, -5, -D / 2 - .2, 5.0, .2)


def farmstand():
    o = [B(0, 0, 0, 5, 3, .12, "Wood")] + [B(x, y, .1, .12, .12, 2.5, "Wood") for x in (-2.3, 2.3) for y in (-1.3, 1.3)]
    o += [slope(5.6, 2.1, .5, "Straw#e8cf98", .03).move(0, .2, 3.1), slope(5.6, 1.6, .5, "Straw#e8cf98", .03).rot("Z", 180).move(0, .2, 3.1), B(0, -1.0, .12, 4.6, 1.0, .75, "PaintedWood#7fae7a"), B(0, -1.0, .87, 4.8, 1.2, .06, "Wood"), B(0, 1.1, .12, 4.6, .5, 1.4, "Wood")]
    for i, (c, r, k) in enumerate((("Clay#ffb52e", .1, 9), ("Plastic#2f6b2a", .19, 4), ("Plastic#e9c33a", .1, 9), ("Plastic#8a9a3a", .17, 4))):
        o += [B(-1.7 + i * 1.13, -1.0, .93, 1.0, .8, .12, "Wood#d9b98a")] + [geo.sphere(r, 9, 6, c).move(-2.05 + i * 1.13 + (j % 3) * .34 * (1 if k > 5 else 1.05), -1.25 + (j // 3) * (.25 if k > 5 else .42), 1.05 + r) for j in range(k)]
    for k, x, y, r in (("basketstack", -1.7, .1, 0), ("ricesack", 2.0, .1, 0), ("woodstool", .7, .3, 0), ("woodstool", -.5, .4, 0), ("pinecrate", 1.3, .2, 90)):
        o += put([it.S(k)], x, y, .12, r)
    return o + sign(15, 3.4, .7, 0, -1.45, 2.3, .06)


def blades(pts, h, n, tint, lean=.35, w=.012, seg=3):
    """Modelled leaf blades growing from the points."""
    V, F, U = [], [], []
    for x, y in pts:
        for _ in range(n):
            a, l, b, o = R.uniform(0, 6.28), h * R.uniform(.7, 1.15), lean * R.uniform(.4, 1.6), len(V)  # noqa: E741
            c, s = math.cos(a), math.sin(a)
            px, py = x + R.normal(0, .025), y + R.normal(0, .025)
            for k in range(seg + 1):
                t = k / seg
                r, z = l * b * t ** 1.8, l * t * (1 - .35 * b * t)
                for m in (-1, 1):
                    V.append((px + c * r - s * w * m * (1.02 - t), py + s * r + c * w * m * (1.02 - t), z))
            for k in range(seg):
                F.append((o + 2 * k, o + 2 * k + 1, o + 2 * k + 3, o + 2 * k + 2))
                U.append([(0, k / seg), (1, k / seg), (1, (k + 1) / seg), (0, (k + 1) / seg)])
    return ultra.mesh(V, F, U, "Blade" + tint, uvraw=True, puff=(0, 0, -3), fine=True)


def ears(pts, h, tint, n=3, grains=9):
    """Drooping rice panicles: grains as small double pyramids."""
    V, F, U = [], [], []
    for x, y in pts:
        for _ in range(n):
            a = R.uniform(0, 6.28)
            c, s, l = math.cos(a), math.sin(a), h * R.uniform(.92, 1.1)
            for k in range(grains):
                t = k / grains
                r, z = .05 + .20 * t, l + .06 * math.sin(math.pi * min(1, t * 1.1)) - .16 * t * t
                p, o, q = np.array([x + c * r + R.normal(0, .012), y + s * r + R.normal(0, .012), z]), len(V), .011
                V += [tuple(p + d) for d in ((0, 0, .022), (q, 0, 0), (0, q, 0), (-q, 0, 0), (0, -q, 0), (0, 0, -.022))]
                for i in range(4):
                    F += [(o, o + 1 + i, o + 1 + (i + 1) % 4), (o + 5, o + 1 + (i + 1) % 4, o + 1 + i)]
                    U += [((0, 0), (.1, 0), (0, .1))] * 2
    return ultra.mesh(V, F, U, "Clay" + tint, uvraw=True, fine=True)


def standing(n, h, tint, mat="Grass"):
    """Cards for a crop tile seen from afar."""
    q = []
    for i in range(n):
        a = i * 1.1
        x, y, c, s = (i % 3 - 1) * .95, (i // 3 % 3 - 1) * .95, math.cos(a) * .8, math.sin(a) * .8
        q.append(([(x - c, y - s, 0), (x + c, y + s, 0), (x + c, y + s, h), (x - c, y - s, h)], [(0, 0), (2, 0), (2, 1), (0, 1)]))
    g = raw(q, mat + tint)
    g.puff = (0, 0, -3)
    return g


def rows(k, s=3.0):
    return [((i + .5) / k * s - s / 2 + R.normal(0, .02), (j + .5) / k * s - s / 2 + R.normal(0, .02)) for i in range(k) for j in range(k)]


def fruit_tree(h, r, n, fruit=None, tint="#b8d49a"):
    """Orchard tree in one 3 m tile."""
    o = [ultra.trunk(h * .45, .035 * h, (0, 0), 1.5)] if HD else [geo.sweep([(0, 0, -.1), (0, 0, h * .5)], .035 * h, 6, "Bark")]
    c, q = (0, 0, h * .68), (r, r, h * .32)
    for i in range(7 if HD else 4):
        a = i * 2.4
        o.append(geo.sweep([(0, 0, h * .36), (r * .4 * math.cos(a), r * .4 * math.sin(a), h * .55), (r * .8 * math.cos(a), r * .8 * math.sin(a), h * (.6 + .05 * (i % 3)))], .018 * h, 5, "Bark", taper=lambda t: 1 - .8 * t))
    o.append(cards(c, q, int(n * (9 if HD else 1.6)), .26 * h ** .5 * (.44 if HD else 1.15), "Leaf", tint))
    if fruit:
        for i in range(16 if HD else 9):
            a, e = i * 2.4, -.5 + .9 * ((i * 7) % 10) / 10
            p = (r * .93 * math.cos(a) * math.cos(e), r * .93 * math.sin(a) * math.cos(e), h * .64 + h * .3 * math.sin(e))
            if fruit == "mango":
                o += [geo.sphere(.085, 8, 6, "Clay#ffb52e", 1.45).move(p[0], p[1], p[2] - .12), geo.sweep([(p[0], p[1], p[2]), (p[0] * .9, p[1] * .9, p[2] + .18)], .006, 4, "Bark")]
            elif i % 2 == 0:
                o += durian(.17, (p[0] * .7, p[1] * .7, p[2] - .15))
    return o


def durian(r, at_, n=0):
    n = n or (220 if HD else 34)
    V, F, U = [], [], []
    for i in range(n):
        z = 1 - 2 * (i + .5) / n
        a, q = i * 2.39996, math.sqrt(1 - z * z)
        d = np.array([q * math.cos(a), q * math.sin(a), z])
        u = np.cross(d, [.3, .2, 1])
        u /= np.linalg.norm(u)
        v, w, o = np.cross(d, u), r * 2.1 / math.sqrt(n), len(V)
        sc = np.array([1, 1, 1.25])
        V += [tuple((d * r * .97 + (u * a1 + v * b1) * w) * sc + at_) for a1, b1 in ((1, 0), (0, 1), (-1, 0), (0, -1))] + [tuple(d * r * 1.28 * sc + at_)]
        for k in range(4):
            F.append((o + k, o + (k + 1) % 4, o + 4))
            U.append(((0, 0), (.1, 0), (.05, .1)))
    return [geo.sphere(r, 10, 7, "Clay#7d8a35", 1.25).move(*at_), ultra.mesh(V, F, U, "Clay#8f9a3c", fine=True, smooth=20)]


def melon(x, y, r=.19):
    o = [geo.sphere(r, 16, 10, "Clay#4f8f3c", .95).move(x, y, r * .9)]
    for i in range(9):
        a = i * math.pi / 4.5
        o.append(geo.sweep([(x + r * 1.006 * math.sin(t) * math.cos(a), y + r * 1.006 * math.sin(t) * math.sin(a), r * .9 + r * .955 * math.cos(t)) for t in np.linspace(.25, 2.9, 8)], .017, 4, "Clay#17401c", taper=lambda t: .35 + .65 * math.sin(math.pi * t)))
    return o


def vines(n, k):
    """Creeping vines with lobed leaves."""
    V, F, U, st = [], [], [], []
    for i in range(n):
        a, p, q = i * 6.28 / n + R.uniform(-.2, .2), np.array([0., 0, .03]), []
        for j in range(k):
            q.append(tuple(p))
            a += R.normal(0, .35)
            p = p + np.array([math.cos(a), math.sin(a), 0]) * .22
            p[:2] = np.clip(p[:2], -1.4, 1.4)
            b, s, o, h = R.uniform(0, 6.28), R.uniform(.09, .17), len(V), R.uniform(.06, .2)
            V.append((p[0], p[1], h + .02))
            for e in range(10):
                l = s * (1 if e % 2 == 0 else .62)  # noqa: E741
                V.append((p[0] + l * math.cos(b + e * .628), p[1] + l * math.sin(b + e * .628), h - .03 * (e % 2)))
            for e in range(10):
                F.append((o, o + 1 + e, o + 1 + (e + 1) % 10))
                U.append(((.5, .5), (.3, .9), (.7, .9)))
        if len(q) > 1:
            st.append(geo.sweep(q, .009, 4, "Blade#7fa850"))
    return [ultra.mesh(V, F, U, "Blade#7fae58", uvraw=True, puff=(0, 0, -4), fine=True), *st]


def pineapple(x, y, k, fruit=False):
    V, F, U = [], [], []
    m = 26 if HD else 14
    for i in range(m):
        a, e = i * 2.39996, 1.25 - 1.0 * i / m
        l, o, c, s = k * R.uniform(.8, 1.1), len(V), math.cos(a), math.sin(a)  # noqa: E741
        for j in range(4):
            t = j / 3
            r, z = l * math.cos(e) * t + .05, l * (math.sin(e) * t - .25 * t * t)
            for q in (-1, 1):
                w = .028 * (1.05 - t) * q
                V.append((x + c * r - s * w, y + s * r + c * w, z + .02))
        for j in range(3):
            F.append((o + 2 * j, o + 2 * j + 1, o + 2 * j + 3, o + 2 * j + 2))
            U.append([(0, j / 3), (1, j / 3), (1, (j + 1) / 3), (0, (j + 1) / 3)])
    o = [ultra.mesh(V, F, U, "Blade#8fae7a", uvraw=True, puff=(x, y, -.3), fine=True)]
    if fruit:
        o += [geo.lathe([(0, .30), (.06, .31), (.095, .38), (.10, .48), (.085, .57), (.04, .62), (0, .63)], 12, "Clay#d98f2b").move(x, y, 0)]
        for i in range(60 if HD else 0):
            a, z = i * 2.39996, .33 + .27 * i / 60
            r = .098 * math.sin(math.pi * min(1, (z - .27) / .40)) ** .4
            o.append(geo.box(.026, .026, .022, .006, 1, "Clay#e0a23a").rot("Z", math.degrees(a)).move(x + r * math.cos(a), y + r * math.sin(a), z))
        o.append(blades([(x, y)], .2, 14, "#7fa860", .9, .012, 2).move(0, 0, .6))
    return o


def banana(h, n, bunch=False):
    o = [geo.sweep([(0, 0, -.1), (.03, 0, h * .5), (0, .02, h)], .10 * h ** .5 * .75, 8, "Blade#b9c98a", taper=lambda t: 1.25 - .6 * t)]
    for i in range(n):
        o.append(ultra.big_leaf(h * .75 * R.uniform(.85, 1.1), .11 * h, 1.5, 1.2 - 1.1 * i / n, "#a9d06a", 32 if HD else 5, split=.12 if HD else 0).rot("Z", math.degrees(i * 2.39996)).move(0, 0, h * .96))
    if bunch:
        o.append(geo.sweep([(0, 0, h * .97), (.28, 0, h * 1.02), (.42, 0, h * .86), (.42, 0, h * .42)], .03, 6, "Blade#a9b46a"))
        o.append(geo.lathe([(0, 0), (.05, .03), (.065, .1), (.03, .2), (0, .22)], 8, "Leather#7a2340").move(.42, 0, h * .42 - .2))
        for j in range(6):
            for i in range(9 if HD else 6):
                a = i * 6.283 / (9 if HD else 6) + j * .3
                c, s, z = math.cos(a), math.sin(a), h * (.80 - .06 * j)
                o.append(geo.sweep([(.42 + .05 * c, .05 * s, z), (.42 + .13 * c, .13 * s, z + .01), (.42 + .155 * c, .155 * s, z + .09)], .019, 5, "Plastic#e9c33a", taper=lambda t: .55 + .8 * math.sin(math.pi * min(1, t * .9 + .05))))
    return o


def buffalo(lie=False):
    m = "Leather#8b817c"
    se = lambda y, w, h, z: geo.superellipse(0, z, w, h, 2.4, 18, y=y)  # noqa: E731
    dz = -.62 if lie else 0
    o = [geo.loft([se(1.02, .2, .3, 1.12 + dz), se(.92, .5, .62, 1.06 + dz), se(.55, .74, .82, 1.0 + dz), se(.1, .82, .90, .96 + dz), se(-.4, .74, .84, 1.0 + dz), se(-.78, .52, .66, 1.08 + dz), se(-1.0, .34, .48, 1.12 + dz)], m)]
    hy, hz = (-1.5, 1.12 + dz * .7) if lie else (-1.42, .74)
    o += [geo.sweep([(0, -.85, 1.14 + dz), (0, -1.15, (1.14 + dz + hz) / 2 + .12), (0, hy + .1, hz + .08)], .25, 14, m, taper=lambda t: 1.15 - .42 * t)]
    hd = geo.loft([geo.superellipse(0, 0, w, h, 2.4, 14, y=y) for y, w, h in ((.17, .2, .2), (.08, .30, .30), (-.06, .30, .31), (-.20, .23, .24), (-.31, .21, .19), (-.37, .22, .17), (-.41, .13, .1))], m)
    o.append(hd.rot("X", 50 if not lie else 24).move(0, hy, hz))
    for s in (-1, 1):
        o += [geo.sweep([(s * .1, hy + .12, hz + .15), (s * .40, hy + .22, hz + .17), (s * .62, hy + .44, hz + .24), (s * .58, hy + .70, hz + .36), (s * .44, hy + .86, hz + .46)], .055, 8, "Plastic#5a5248", taper=lambda t: 1 - .8 * t)]
        o += [geo.sphere(.1, 8, 6, m, .45).scale(1.2, .6, 1).move(s * .24, hy + .08, hz + .02), geo.sphere(.02, 6, 5, "Plastic#0c0a0a").move(s * .115, hy - .02, hz + .06)]
        for y in (-.62, .72):
            if lie:
                o.append(geo.sweep([(s * .3, y, .35), (s * .5, y - .25, .16), (s * .42, y - .65, .09)], .1, 8, m, taper=lambda t: 1 - .45 * t))
            else:
                o += [geo.sweep([(s * .24, y, .95), (s * .24, y + (.05 if y > 0 else -.02), .5), (s * .24, y, .06)], .12, 10, m, taper=lambda t: 1.1 - .62 * t), geo.cylinder(.075, .09, 10, .01, 1, "Plastic#1c1a19").move(s * .24, y - .01, 0)]
    o.append(geo.sweep([(0, 1.0, 1.2 + dz), (.02, 1.12, .95 + dz * .6), (0, 1.1, .55 + dz * .4)], .025, 6, m, taper=lambda t: 1 - .5 * t))
    for g in o:
        g.smooth = 70
    return o


def egret():
    w = "Plastic#f7f6f1"
    o = [geo.loft([geo.superellipse(0, z, a, b, 2.2, 10, y=y) for y, a, b, z in ((.26, .03, .02, .36), (.12, .10, .10, .39), (-.02, .13, .14, .42), (-.14, .06, .07, .47))], w), geo.sweep([(0, -.12, .47), (0, -.2, .56), (0, -.13, .68), (0, -.2, .76)], .019, 6, w), geo.sphere(.03, 8, 6, w).move(0, -.21, .77), geo.sweep([(0, -.23, .77), (0, -.34, .755)], .008, 5, "Plastic#e2a81f", taper=lambda t: 1 - .8 * t)]
    o += [geo.cylinder(.007, .33, 5, 0, 1, "Plastic#1e1e1c").move(s * .03, 0, 0) for s in (-1, 1)]
    for g in o:
        g.smooth = 80
    return o


def tractor():
    p = "PaintedMetal#d9541e"
    o = [geo.loft([geo.superellipse(0, z, w, h, 5, 20, y=y) for y, w, h, z in ((-1.62, .5, .5, .98), (-1.55, .6, .62, .98), (-1.0, .64, .68, 1.0), (-.35, .66, .70, 1.02))], p), B(0, -1.1, .5, .5, 1.3, .3, "Steel#5a5d60"), B(0, .35, .55, .62, 1.3, .35, "Steel#5a5d60"), B(0, -.22, .72, .74, .2, .75, p, .03)]
    o += [B(0, .62, .95, .5, .5, .12, "Leather#1c1c1e", .04), B(0, .88, 1.05, .5, .1, .5, "Leather#1c1c1e", .04), geo.sweep([(0, -.1, 1.3), (0, .12, 1.52)], .025, 8, "Steel"), geo.sweep([(.19 * math.cos(a), .12 + .10 * math.sin(a), 1.52 + .16 * math.sin(a)) for a in np.arange(17) * math.pi / 8], .016, 6, "Rubber")]
    for s in (-1, 1):
        o += [geo.sheet(lambda u, v, s=s: (s * (.42 + .42 * u), .62 + .72 * math.cos(math.pi * (.12 + .8 * v)), .62 + .78 * math.sin(math.pi * (.12 + .8 * v))), 1, 10, .03, p), geo.sweep([(s * .5, 1.05, 1.0), (s * .5, 1.05, 2.25)], .03, 8, "Steel"), geo.sphere(.07, 10, 6, "PaintedMetal#fff6dc*").move(s * .2, -1.6, 1.05), B(s * .44, .3, .5, .34, .5, .04, "Steel")]
    o += [geo.sweep([(-.5, 1.05, 2.25), (.5, 1.05, 2.25)], .03, 8, "Steel"), geo.sheet(lambda u, v: (1.5 * (u - .5), -.35 + 1.75 * v, 2.28 + .06 * math.sin(math.pi * u)), 5, 1, .04, p), geo.sweep([(.5, -.3, 1.2), (.5, -.35, 2.25)], .022, 6, "Steel"), geo.sweep([(-.5, -.3, 1.2), (-.5, -.35, 2.25)], .022, 6, "Steel"), geo.sweep([(.22, -1.0, 1.3), (.22, -1.0, 1.95)], .035, 8, "Steel")]
    o += [B(0, -1.65, .62 + .09 * i, .44, .03, .04, "Plastic#17181a") for i in range(7)]
    o += [B(0, 1.75, .62, 1.9, .55, .1, "PaintedMetal#1f5fa8", .02), B(0, 2.02, .3, 1.9, .04, .4, "PaintedMetal#1f5fa8"), geo.cylinder(.05, 1.8, 8, 0, 1, "Steel").rot("Y", 90).move(-.9, 1.75, .3), B(0, 1.3, .55, .1, .7, .1, "Steel")]       # rotary tiller
    for i in range(12):
        for k in range(4):
            a = k * math.pi / 2 + i * .4
            o.append(geo.sweep([(-.82 + i * .15, 1.75, .3), (-.82 + i * .15, 1.75 + .17 * math.cos(a), .3 + .17 * math.sin(a)), (-.78 + i * .15, 1.75 + .22 * math.cos(a + .3), .3 + .22 * math.sin(a + .3))], .014, 4, "Steel"))
    return o


def harvester():
    p = "PaintedMetal#c9302c"
    o = [B(0, .5, 1.0, 2.0, 3.4, 1.25, p, .06), B(0, 1.2, 2.25, 1.9, 1.9, .55, p, .06), B(0, -.35, .75, 1.7, 4.4, .3, "Steel#5a5d60"), geo.loft([[(-.95, -1.85, 1.45), (.15, -1.85, 1.45), (.15, -.95, 1.45), (-.95, -.95, 1.45)], [(-.9, -1.65, 2.75), (.1, -1.65, 2.75), (.1, -.95, 2.75), (-.9, -.95, 2.75)]], "Glass"), B(-.4, -1.3, 2.75, 1.2, .95, .1, p, .03), B(-.4, -1.4, 1.0, 1.15, .95, .47, p, .04)]
    for s in (-1, 1):                                               # crawler tracks
        P = [(s * .85, 1.75 * math.cos(a) * (1 if abs(math.cos(a)) > .1 else 1), .38 + .34 * math.sin(a)) for a in np.arange(24) * math.pi / 12]
        P = [(x, max(-1.5, min(1.5, y * 1.0)) + (.25 * (y / 1.75) if abs(y) > 1.2 else 0), z) for x, y, z in P]
        o += [geo.sweep(P, .1, 4, "Rubber", section=[(-.05, -.22), (.05, -.22), (.05, .22), (-.05, .22)], closed=True)] + [geo.cylinder(.26, .3, 14, 0, 1, "Steel#6a6d70").rot("Y", 90).move(s * .85 - .15, y, .38) for y in (-1.35, -.65, 0, .65, 1.35)]
    o += [geo.prism([(-2.55, .25), (-2.2, .25), (-2.2, .95), (-2.35, .95)], 2.5, 0, 1, p).rot("Z", 90), B(0, -2.05, .55, .8, 1.0, .5, p)]
    for i in range(6):                                              # reel
        a = i * math.pi / 3
        o += [geo.sweep([(-1.2, -2.75 + .48 * math.cos(a), 1.0 + .48 * math.sin(a)), (1.2, -2.75 + .48 * math.cos(a), 1.0 + .48 * math.sin(a))], .025, 5, "PaintedMetal#e8b52c")] + [B(x, -2.75 + .48 * math.cos(a), .82 + .48 * math.sin(a), .012, .012, .2, "Steel") for x in np.linspace(-1.1, 1.1, 9)]
        o += [geo.sweep([(x, -2.75, 1.0), (x, -2.75 + .48 * math.cos(a), 1.0 + .48 * math.sin(a))], .018, 4, "Steel") for x in (-1.2, 1.2)]
    o += [geo.sweep([(s * 1.22, -2.75, 1.0), (s * 1.22, -2.0, 1.2)], .04, 5, p) for s in (-1, 1)] + [geo.sweep([(.8, 1.8, 2.7), (.8, 1.8, 3.3), (1.6, 2.6, 3.5)], .1, 8, "Steel")] + [geo.sphere(.08, 8, 5, "PaintedMetal#fff6dc*").move(x, -1.88, 1.25) for x in (-.8, 0)]
    return o


def farm(P):
    P.add("hut", lambda: hut(), "building", (2.2, 2.2, 1.9), title="กระท่อม")
    P.add("barn", lambda: barn(), "building", (2.6, 2.6, 2.4), title="ยุ้งข้าว")
    P.add("mill", lambda: mill(), "building", (4.6, 4.6, 3.6), title="โรงสีข้าวเฮงเจริญ")
    P.add("farmstand", lambda: farmstand(), "building", (1.7, 1.6, 1.4), title="แผงขายของ")
    k = 8 if HD else 6
    C = lambda name, f, far_, near=9: P.add(name, f, "crop", lods=[[far_], [far_]])  # noqa: E731
    C("rice1", lambda: [blades(rows(k), .24, 18 if HD else 5, "#a8dc62", .5, .008)], standing(9, .24, "#b8ff7a"))
    C("rice2", lambda: [blades(rows(k), .62, 28 if HD else 8, "#86c64e", .4, .010)], standing(9, .6, "#9af06a"))
    C("rice3", lambda: [blades(rows(k), .92, 28 if HD else 9, "#8fbf4e", .4, .010), ears(rows(k), .84, "#8fa04a", 2 if HD else 1, 8 if HD else 5)], standing(9, .95, "#b0e070"))
    C("rice4", lambda: [blades(rows(k), .86, 24 if HD else 8, "#e0c45a", .5, .010), ears(rows(k), .86, "#f1dc9c", 3 if HD else 2, 11 if HD else 6)], standing(9, .98, "#ffd86a"))
    C("melon1", lambda: vines(5, 2), standing(2, .1, "#8fd060"))
    C("melon2", lambda: vines(9, 6), standing(5, .2, "#8fd060"))
    C("melon3", lambda: vines(9, 6) + [g for x, y in ((-.8, -.6), (.7, -.8), (.1, .2), (-.6, .8), (.9, .7)) for g in melon(x, y)], standing(5, .24, "#8fd060"))
    Q = [(x, y) for x in (-.95, 0, .95) for y in (-.95, 0, .95)]
    C("pine1", lambda: [g for x, y in Q for g in pineapple(x, y, .26)], standing(4, .25, "#a8c890"))
    C("pine2", lambda: [g for x, y in Q for g in pineapple(x, y, .55)], standing(6, .5, "#a8c890"))
    C("pine3", lambda: [g for x, y in Q for g in pineapple(x, y, .6, True)], standing(6, .6, "#c8c880"))
    C("ban1", lambda: banana(.9, 5), standing(3, .9, "#b0ff70"))
    C("ban2", lambda: banana(2.3, 9), standing(5, 2.2, "#b0ff70"))
    C("ban3", lambda: banana(2.6, 10, True), standing(5, 2.5, "#c8f070"))
    for n, f, t in (("mango", "mango", "#b8d49a"), ("durian", "durian", "#a9c88a")):
        far_ = lambda h, r: [geo.sweep([(0, 0, -.1), (0, 0, h * .5)], .035 * h, 4, "Bark"), cards((0, 0, h * .68), (r, r, h * .32), 14, .9, "Leaf", t)]  # noqa: E731,B023
        P.add(f"{n}1", lambda: fruit_tree(1.1, .4, 14, None, t), "crop", lods=[far_(1.1, .4)[:1] + [cards((0, 0, .75), (.4, .4, .35), 6, .3, "Leaf", t)]] * 2)
        P.add(f"{n}2", lambda: fruit_tree(2.8, 1.15, 90, None, t), "crop", lods=[far_(2.8, 1.15)] * 2)
        P.add(f"{n}3", lambda: fruit_tree(3.3, 1.35, 110, f, t), "crop", lods=[far_(3.3, 1.35)] * 2)
    # ground of one 3 x 3 m tile: ridges and furrows, "!" = darker when wet
    nx, ny = (72, 24) if HD else (24, 4)
    ridge = lambda u, v: (3 * (u - .5), 3 * (v - .5), .02 + .13 * (.5 + .5 * math.cos(u * 2 * math.pi * 6)) ** .8 + (.03 * ultra.noise.noise(ultra.Vector((u * 21, v * 17, 3))) if HD else 0))  # noqa: E731

    def bed():
        n, m = nx + 1, ny + 1
        g = ultra.mesh([ridge(i / nx, j / ny) for j in range(m) for i in range(n)], [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(ny) for i in range(nx)],
                       [[(3 * (i + a) / nx, 3 * (j + b) / ny) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))] for j in range(ny) for i in range(nx)], "Soil!", smooth=70)
        return [g] + ([ultra.erode(geo.box(.12 * q, .1 * q, .08 * q, 0, 1, "Soil!").move(*R.uniform(-1.4, 1.4, 2), .12), .06, .012) for q in R.uniform(.5, 1.3, 26)] if HD else [])
    P.add("bed", bed, "crop", lods=[[fit_uv(B(0, 0, 0, 3, 3, .09, "Soil!"), 0, 0, 2, 2, (0, 1))]] * 2)
    P.add("flood", [fit_uv(geo.box(3, 3, .02, 0, 1, "Glass#8a7a5c", True).move(0, 0, .13))], "crop", lods=[[fit_uv(geo.box(3, 3, .02, 0, 1, "Glass#8a7a5c", True).move(0, 0, .13))]] * 2)
    P.add("bund", lambda: [geo.prism([(-.42, 0), (.42, 0), (.2, .24), (-.2, .24)], 3.1, .03, 1, "Soil#c9b98a").rot("Z", 90)] + ([blades([(x, y) for x, y in zip(R.uniform(-.3, .3, 40), R.uniform(-1.5, 1.5, 40))], .3, 7, "#9fc06a", .8, .009).move(0, 0, .12)] if HD else []), "crop", lods=[[geo.prism([(-.42, 0), (.42, 0), (.2, .24), (-.2, .24)], 3.1, 0, 1, "Soil#c9b98a").rot("Z", 90)]] * 2)
    # goods and tools
    sack = lambda t="#efe6cf": [geo.loft([[(x, y, z) for x, _, y in geo.superellipse(0, 0, w, d, 3, 16)] for z, w, d in ((0, .40, .28), (.05, .50, .36), (.3, .54, .40), (.55, .50, .34), (.66, .34, .16), (.72, .40, .10))], "Fabric" + t)]  # noqa: E731
    P.add("sack", sack(), "tool")
    crate = [B(0, 0, 0, .62, .44, .03, "Wood#d9b98a")] + [B(0, s * .21, z, .62, .02, .09, "Wood#d9b98a") for s in (-1, 1) for z in (.04, .16)] + [B(s * .30, 0, z, .02, .44, .09, "Wood#d9b98a") for s in (-1, 1) for z in (.04, .16)]
    for n, c, r in (("mango", "Clay#ffb52e", .075), ("ban", "Plastic#e9c33a", .06), ("pine", "Clay#d98f2b", .09)):
        P.add("box_" + n, [g.copy() for g in crate] + [geo.sphere(r, 9, 6, c, 1.3).move(-.21 + .14 * (i % 4), -.12 + .12 * (i // 4 % 3), .12 + .1 * (i // 12)) for i in range(20)], "tool")
    P.add("box_melon", [g.copy() for g in crate] + melon(-.14, 0, .15) + melon(.15, .02, .15), "tool")
    P.add("box_durian", [g.copy() for g in crate] + durian(.13, (-.14, 0, .2), 60) + durian(.13, (.15, .02, .2), 60), "tool")
    P.add("hoe", [geo.cylinder(.018, 1.25, 8, 0, 1, "Wood").move(0, 0, -.25), geo.box(.17, .012, .22, .003, 1, "Steel").rot("X", 62).move(0, -.11, .93)], "tool")
    P.add("can", [geo.cylinder(.11, .2, 14, .008, 1, "PaintedMetal#2f7fb5").move(0, 0, -.28), geo.sweep([(0, -.1, -.24), (0, -.3, -.08), (0, -.34, -.04)], .018, 7, "PaintedMetal#2f7fb5"), geo.lathe([(0, 0), (.05, 0), (.018, .06), (0, .06)], 10, "Steel").rot("X", 130).move(0, -.36, -.03), geo.sweep([(0, .1, -.12), (0, .08, .02), (0, -.08, .02), (0, -.1, -.1)], .011, 6, "PaintedMetal#2f7fb5")], "tool")
    P.add("sickle", [geo.cylinder(.015, .17, 8, 0, 1, "Wood").move(0, 0, -.08), geo.sweep([(0, 0, .09), (0, .06, .2), (0, .02, .33), (0, -.12, .4), (0, -.24, .36)], .012, 5, "Steel", section=[(-.003, -.018), (.003, -.018), (.001, .018), (-.001, .018)], taper=lambda t: 1.1 - .8 * t)], "tool")
    P.add("bundle", lambda: [blades([(R.normal(0, .02), R.normal(0, .02)) for _ in range(14)], .42, 3, "#a8dc62", .35, .007).move(0, 0, -.1), geo.cylinder(.035, .03, 10, 0, 1, "Straw").move(0, 0, 0)], "tool")
    P.add("sheaf", lambda: [blades([(R.normal(0, .03), R.normal(0, .03)) for _ in range(16)], .7, 3, "#e0c45a", .35, .008).move(0, 0, -.3), ears([(0, 0)] * 6, .3, "#f1dc9c", 3, 8)], "tool")
    P.add("scarecrow", [B(0, 0, 0, .06, .06, 1.9, "Wood"), geo.box(1.5, .05, .05, 0, 1, "Wood").move(0, 0, 1.35), geo.loft([[(x, y, z) for x, _, y in geo.superellipse(0, 0, w, d, 3, 12)] for z, w, d in ((.75, .52, .3), (1.2, .46, .26), (1.45, .4, .2))], "Fabric#3a6ea5"), geo.sweep([(-.68, 0, 1.33), (.68, 0, 1.36)], .09, 8, "Fabric#3a6ea5"), geo.sphere(.14, 10, 7, "Straw").move(0, 0, 1.68), geo.lathe([(0, .16), (.05, .15), (.3, 0), (.29, -.01), (0, .1)], 14, "Straw").move(0, 0, 1.76)], "prop", radius=.2, mass=20)
    P.add("pump", [B(0, 0, 0, 1.1, .7, .12, "Concrete"), B(-.1, 0, .12, .55, .42, .42, "PaintedMetal#2f6fb5", .04), geo.cylinder(.16, .2, 14, .01, 1, "Steel").rot("Y", 90).move(.22, 0, .36), geo.sweep([(.4, 0, .36), (.7, 0, .36), (.9, 0, .2), (1.6, 0, .1)], .07, 9, "Plastic#2b6ea8"), geo.sweep([(.32, 0, .5), (.32, 0, 1.2), (.32, .5, 1.3), (.32, 1.1, 1.0)], .06, 9, "Plastic#2b6ea8"), geo.sweep([(-.2, 0, .54), (-.2, 0, .8)], .03, 7, "Steel")], "prop", radius=.7, mass=120)
    P.add("board", [B(s * .8, 0, 0, .1, .1, 2.1, "Wood") for s in (-1, 1)] + [B(0, 0, .95, 1.8, .06, 1.05, "Wood"), slope(2.1, .4, .18, "RoofTile#a3532f", 0, .05).move(0, .05, 2.25), slope(2.1, .4, .18, "RoofTile#a3532f", 0, .05).rot("Z", 180).move(0, .05, 2.25)] + [B(-.55 + .4 * i, -.045, 1.1 + .45 * (i % 2), .32, .012, .4, f"Plastic#{c}") for i, c in enumerate(("f7f2df", "fbe9a8", "f7f2df", "dff0df"))], "prop", radius=.9, mass=60)
    P.add("forsale", [B(0, 0, 0, .08, .08, 1.5, "Wood"), B(0, -.05, .9, 1.0, .04, .55, "PaintedWood#f3e7c4")], "prop", radius=.2, mass=15)
    P.add("buffalo", lambda: buffalo(), "prop", radius=.8, mass=600)
    P.add("buffalo_lie", lambda: buffalo(True), "prop", radius=1.0, mass=600)
    P.add("egret", lambda: egret(), "tool")
    if HD:
        geo.curvy = True
    P.add("tractor", tractor(), "vehicle", l1=(.3, .5), l2=(.9, .3), wheels=[[s * .62, .62, -.62] for s in (-1, 1)] + [[s * .48, .36, 1.12] for s in (-1, 1)], wheel="wheel_r", wheel2="wheel_f", mass=1600, power=6, top=9, seat=[0, .62, -.6])
    P.add("harvester", harvester(), "vehicle", l1=(.3, .5), l2=(.9, .3), wheels=[], mass=3200, power=5, top=6.5, seat=[.4, 1.15, 1.25])
    for n, r, w, k in (("wheel_r", .62, .36, 22), ("wheel_f", .36, .2, 16)):
        lug = [geo.box(w * .52, .05, .055, .008, 1, "Rubber").rot("Z", s * 28).move(s * w * .24, 0, r + .008).rot("X", a * 360 / k + (180 / k if s > 0 else 0)) for a in range(k) for s in (-1, 1)]
        P.add(n, [hk.tyre(r, w, r * .55, 0, segs=48 if HD else 20), hk.rim(r * .57, w * .8, 6, "PaintedMetal#e8d9b0", segs=40 if HD else 14), lug], "part", l1=(.2, .35), l2=(.4, .15))


def buildings(P):
    P.add("shop3", lambda: shophouse(), "building", (4, 4, 3.3), title="ตึกแถว")
    P.add("shop4", lambda: shophouse(4, 4, signs=(10, 11, 13, 14)), "building", (4, 4, 3.3), title="ตึกแถว 4 ชั้น")
    P.add("shopwood", lambda: shophouse(4, 2, True, (13, 11, 1, 3)), "building", (4, 4, 2.4), title="ห้องแถวไม้")
    P.add("modern", lambda: house_modern(), "building", (2.8, 2.8, 2.6), title="บ้านปูน")
    P.add("thai", lambda: house_thai(), "building", (2.5, 2.5, 2.3), title="เรือนไทย")
    P.add("woodhouse", lambda: house_wood(), "building", (2.4, 2.4, 2.2), title="บ้านไม้")
    P.add("store", lambda: store(), "building", (2.9, 2.9, 2.2), title="ร้านสะดวกซื้อ")
    P.add("office", lambda: office(), "building", (4.4, 5, 3.5), title="อาคารสำนักงาน")
    P.add("school", lambda: school(), "building", (5, 5, 3.4), title="โรงเรียน")
    P.add("market", lambda: market(), "building", (5, 5.5, 4), title="ตลาดเจ้าพรหม")
    P.add("warehouse", lambda: warehouse(), "building", (4.5, 4.5, 3.3), title="โกดัง")
    P.add("gas", lambda: gas(), "building", (4, 4, 3), title="ปั๊มน้ำมัน")
    P.add("station", lambda: station(), "building", (5, 4.5, 3), title="สถานีรถไฟอยุธยา")
    P.add("policestation", lambda: police(), "building", (4, 4, 3.4), title="สถานีตำรวจ")
    P.add("gunshop", lambda: gunshop(), "building", (4, 4, 4.1), title="ร้านปืนลุงชาติ")
    P.add("den", lambda: den(), "building", (4.5, 4.5, 3.3), title="บ่อนลับ")
    P.add("ubosot", lambda: ubosot(), "temple", (5, 5, 4.5), title="พระอุโบสถ")
    P.add("bophit", lambda: ubosot(34, 17, roof="RoofTile#c0502a", edge="RoofTile#c0502a"), "temple", (6, 6, 5), title="วิหารพระมงคลบพิตร")
    P.add("chedi", lambda: chedi(), "ruin", (5.2, 5.2, 5), title="เจดีย์ทรงระฆัง")
    P.add("chedi_white", lambda: chedi(60, "Plaster#f2efe6", "Plaster#efeae0", "Plaster#f2efe6"), "ruin", (8, 8, 7.5), title="เจดีย์ภูเขาทอง")
    P.add("chedi_s", lambda: chedi(11, stairs=False), "ruin", (2.6, 2.6, 2.4), title="เจดีย์ราย")
    P.add("chedi_b", lambda: chedi(15, "RuinBrick", stairs=False, jit=.12)[:5], "ruin", (3, 3, 2.6), title="เจดีย์ราย (ปรักหักพัง)")
    P.add("prang", lambda: prang(), "ruin", (4.8, 4.8, 4.8), title="พระปรางค์")
    P.add("prang_b", lambda: prang(broken=True), "ruin", (4.8, 4.8, 4.5), title="พระปรางค์ (ยอดหัก)")
    P.add("prang_s", lambda: prang(13), "ruin", (2.6, 2.6, 2.6), title="ปรางค์บริวาร")
    P.add("wihan", lambda: wihan(), "ruin", (4, 4, 3.4), title="วิหารราย")
    P.add("ruinwall", lambda: ruinwall(), "ruin", (2, 2, 1.4), title="กำแพงโบราณ")
    P.add("sala", lambda: sala(), "building", (2.2, 2.2, 2.2), title="ศาลา")


if __name__ == "__main__":
    what = PART = sys.argv[1]
    run(what, {"buildings": buildings, "props": props, "trees": trees, "vehicles": vehicles, "farm": farm, "things": lambda P: things.add(P, False), "houses": houses.add, "arms": __import__("arms").add}[what], globals(), sys.argv[2:])
