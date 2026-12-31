"""Buildings, ruins, trees, street furniture and vehicles, built with the im3d kits (mesh-first-modeling, realistic-architecture,
realistic-hard-surface). Metres, Z up, front = -Y. Run: python tools/make_world.py [name ...] (names = quick partial build)"""
import math
import sys
import paths  # noqa: F401
import bpy  # noqa: F401  (first: makes bmesh importable)
import bmesh
import numpy as np
from im3d import geo
import architecture_kit as ak
import hard_surface_kit as hk
from pack import Pack, flat

B = lambda x, y, z, w, d, h, m, bv=0: geo.box(w, d, h, bv, 1, m, base=True).move(x, y, z)  # noqa: E731  x,y centre, z bottom
R = np.random.default_rng(7)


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
            out += [far(fit_uv(B(c, .02, z, w, .03, h, win))), B(c, -t / 2 - .04, z - .07, w + .16, .16, .07, trim), B(c, 0, z, .05, .08, h, frame),
                    B(c, 0, z + h * .68, w, .07, .05, frame)]
        elif k == "d":
            out += [far(B(c, .02, z, w - .06, .05, h - .04, "Wood")), B(c - w / 2 + .04, 0, z, .08, t + .04, h, frame), B(c + w / 2 - .04, 0, z, .08, t + .04, h, frame),
                    B(c + w * .36, -.03, z + 1, .04, .1, .12, "Steel")]
        elif k == "s":
            out += [far(B(c, .04, z, w, .03, h, "Shutter")), B(c, -t / 2 - .1, z + h - .02, w, .28, .3, "PaintedMetal#8d9296")]
        elif k == "g":
            out += [far(B(c, 0, z, w, .03, h, "Window*"))] + [B(x + w * i / 4, 0, z, .05, .08, h, "Steel") for i in range(5)]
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
        bk = [("w", i * u + 1.4, 1, 1.2, 1.2) for i in range(units)]
        o += shell(W, d, h, .18, m, fr, bk, z=z)
        o += [B(0, 0, z + h - .15, W - .4, d - .4, .15, "Concrete")]
        o += [B(-W / 2 + i * u, 0, z, .14, d - .4, h - .16, "Plaster") for i in range(1, units)]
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
    for i in range(units):
        x = -W / 2 + u * (i + .5)
        o += sign(signs[i % len(signs)], 3.4, .85, x, -d / 2 - .95, .16 + h - .75)
        a = slope(3.8, 1.5, .5, ["Fabric#c9302c", "Fabric#2f6fb5", "Fabric#e0b23a", "Fabric#3b8b5a"][i % 4], 0, .04)
        o += [a.move(x, -d / 2 - .9, 2.95)]
    return o


def house_modern():
    m = "Plaster!"
    o = [B(0, 0, 0, 11, 9, .4, "Concrete")]
    o += shell(10, 8, 3, .16, m, [("d", 4.3, 0, 1.1, 2.2), ("w", 1, .8, 2.2, 1.4), ("w", 6.6, .5, 2.4, 1.8)], [("w", 2, .9, 1.4, 1.2), ("w", 6, .9, 1.4, 1.2)], [("w", 3, .9, 1.6, 1.3)], [("w", 3, .9, 1.6, 1.3)], .4)
    o += [B(0, 0, 3.4, 10.3, 8.3, .18, "Concrete"), B(0, .2, .4, .14, 7, 2.9, "Plaster"), B(-2.6, 0, .4, 4.6, .14, 2.9, "Plaster")]
    o += at(shell(7, 7, 2.9, .16, m, [("w", 1, .3, 2, 2.1), ("w", 4.2, .8, 1.6, 1.4)], [("w", 2.5, .9, 1.6, 1.3)], [("w", 2.6, .9, 1.4, 1.3)], [("w", 2.6, .9, 1.4, 1.3)], 3.58), -1.4, .4)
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
    for i in range(1, 9):
        o += [B(-X + i, s * (Y + .02), F, .07, .05, H, "Wood") for s in (-1, 1)]
    o += gable(w + 1.5, Y + .9, 3.7, F + H + 3.15, "RoofTile#a3532f!", .28, m, .85, "RoofTile#7a3a22", "PaintedWood#5a2616")
    o += [slope(w + .8, 2.9, .75, "RoofTile#a3532f!").move(0, -Y + .1, F + H + .1)]
    o += [B(x, -Y - 2.5, F, .12, .12, H - .55, "Wood") for x in (-X, 0, X)]
    o += [B(-2.6, -Y - 2.55, F + z, 4.6, .06, .08, "Wood") for z in (.3, .8)] + [B(3.5, -Y - 2.55, F + z, 2.2, .06, .08, "Wood") for z in (.3, .8)]
    o += [g.move(1.1, -Y - 2.55, 0) for g in ak.stair(1.5, F, 8, .27, rail=0)]
    o += [geo.lathe([(.0, 0), (.34, .02), (.48, .4), (.42, .75), (.30, .85), (.30, .92), (0, .92)], 14, "RuinBrick#c97b4a").move(x, Y - 1, 0) for x in (-1, 0)]
    return o


def house_wood():
    m = "PaintedWood#9fb0a8!"
    o = [B(0, 0, 0, 8.4, 7.4, .3, "Concrete")]
    o += shell(8, 7, 2.9, .12, m, [("d", 3.4, 0, 1, 2.1), ("w", 1, .9, 1.4, 1.2), ("w", 5.4, .9, 1.4, 1.2)], [("w", 3, .9, 1.4, 1.2)], [("w", 2.6, .9, 1.3, 1.2)], [("w", 2.6, .9, 1.3, 1.2)], .3, frame="Wood", trim="Wood")
    o += gable(9.4, 4.4, 1.9, 5.1, "Corrugated!", wall_mat=m, over=.9, ridge="Steel")
    o += [slope(8, 2.6, .5, "Corrugated").move(0, -3.4, 3.1), B(-3.8, -5.9, 0, .12, .12, 2.6, "Wood"), B(3.8, -5.9, 0, .12, .12, 2.6, "Wood")]
    return o


def store():
    o = [B(0, 0, 0, 14.6, 12, .18, "Paving")]
    o += shell(14, 10, 4, .2, "Plaster", [("g", .5, 0, 5, 2.8), ("g", 6, 0, 2.2, 2.8), ("g", 8.7, 0, 4.8, 2.8)], z=.18)
    o += [B(0, 0, 4.18, 14.2, 10.2, .25, "Concrete"), B(0, -5.3, 3.1, 14.2, .8, 1.35, "PaintedMetal#f4f4f0")]
    for i, c in enumerate(("e8641b", "0b7a4b", "c4161c")):
        o.append(B(0, -5.72, 3.2 + i * .13, 14.2, .03, .1, f"PaintedMetal#{c}*"))
    o += sign(0, 5, 1.0, 0, -5.75, 3.6)
    for i in range(4):
        o += [B(-4.5 + i * 3, 1.5, .18, .8, 5, 1.6, "PaintedMetal#dfe5e8"), B(-4.5 + i * 3, 1.5, 1.2, .9, 4.6, .3, ["Plastic#d9482b", "Plastic#3a7ec2", "Plastic#e8b52c", "Plastic#59a14f"][i])]
    return o + [B(5, 3, 4.43, 1.4, 1.2, .9, "Steel")]


def office(fl=6):
    W, D, h = 22., 15., 3.5
    o = [B(0, 0, 0, W + 2, D + 2, .3, "Paving")]
    for f in range(fl):
        z = .3 + f * h
        fr = [("g", 1, .1, 6, 2.8), ("g", 8, .1, 6, 2.8), ("g", 15, .1, 6, 2.8)] if f == 0 else [("w", .9 + i * 3, .8, 2.2, 1.9) for i in range(7)]
        sd = [("w", 1.1 + i * 3.4, .8, 2.2, 1.9) for i in range(4)]
        o += shell(W, D, h, .22, "Plaster!", fr, [("w", .9 + i * 3, .8, 2.2, 1.9) for i in range(7)], sd, sd, z)
        o += [B(0, 0, z + h - .2, W - .5, D - .5, .2, "Concrete"), B(0, -D / 2 - .2, z + h - .3, W + .3, .5, .3, "Concrete")]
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
        o += shell(W, D, h, .2, "Plaster#f3e6b8!", fr, [("w", 1 + 4 * i, .9, 2.4, 1.4) for i in range(10)], z=z)
        o += [B(0, -1, z + h - .2, W, D + 2.2, .2, "Concrete")] + [B(-W / 2 + 8 * i, 0, z, .16, D - .5, h - .2, "Plaster") for i in range(1, 5)]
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
    o += shell(W, D, 6.5, .15, "Corrugated!", [("s", 4, 0, 5, 4.6), ("s", 21, 0, 5, 4.6), ("d", 13, 0, 1.1, 2.2)], [("s", 12, 0, 6, 4.6)], [("w", 4, 4, 11, 1.2)], [("w", 4, 4, 11, 1.2)], .2)
    for x in np.linspace(-W / 2 + .4, W / 2 - .4, 6):
        o += [B(x, s * (D / 2 - .4), .2, .3, .3, 6.4, "Steel") for s in (-1, 1)] + [geo.sweep([(x, 0, 9), (x, s * (D / 2 - .3), 6.6)], .14, 4, "Steel") for s in (-1, 1)]
    o += gable(W + .8, D / 2 + .5, 2.6, 9.4, "Corrugated!", wall_mat="Corrugated!", over=.4, ridge="Steel")
    for i in range(12):
        o.append(B(-11 + (i % 6) * 4, 3 + 3 * (i // 6), .2, 2.2, 2.2, 1.4 + .6 * (i % 3), "Wood"))
    return o


def gas():
    o = [B(0, 0, 0, 26, 20, .12, "Concrete")] + at(store_small(), 0, 6.4, .12)
    o += [B(x, -3, .12, .5, .5, 5, "PaintedMetal#f0f0f0") for x in (-7, 7)] + [B(0, -3, 5.1, 20, 9, .7, "PaintedMetal#f4f4f4"), B(0, -7.52, 5.2, 20.05, .06, .5, "PaintedMetal#1257a5*"), B(0, 1.52, 5.2, 20.05, .06, .5, "PaintedMetal#1257a5*")]
    for x in (-5, 0, 5):
        o += [B(x, -3, .12, 1.4, 5.5, .2, "Concrete")]
        for y in (-4.6, -1.4):
            o += [B(x, y, .32, .9, .6, 1.9, "PaintedMetal#c4161c"), B(x, y - .31, 1.35, .7, .03, .5, "Window*"), B(x + .5, y, 1.1, .1, .12, .4, "Rubber")]
    return o + sign(6, 5, 1.2, 0, -7.6, 5.95) + [B(-11.5, -8.5, .12, .4, .4, 6, "Steel")] + sign(6, 3.6, 1.5, -11.5, -8.75, 6)


def store_small():
    return shell(12, 5, 3.4, .18, "Plaster", [("g", .6, 0, 4.6, 2.5), ("g", 6.8, 0, 4.6, 2.5)]) + [B(0, 0, 3.4, 12.6, 5.6, .3, "Concrete")]


def station():
    W, D = 30., 9.
    o = [B(0, 0, 0, 44, 18, .5, "Paving")]
    fr = [("d", 14, 0, 2, 2.7)] + [("w", x, .9, 1.6, 1.7) for x in (1.5, 4.5, 7.5, 10.5, 17.9, 20.9, 23.9, 26.9)]
    m = "PaintedWood#e8d6a6"
    o += shell(W, D, 4, .2, m, fr, fr, [("w", 3, .9, 1.6, 1.7)], [("w", 3, .9, 1.6, 1.7)], .5, trim="PaintedWood#7a2f22", frame="PaintedWood#7a2f22")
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
        o += shell(18.6, 11, 3.4, .2, "Plaster#efe6d2", fr, w, s, s, .5 + f * 3.4) + [B(0, 0, .5 + f * 3.4 + 3.2, 18.2, 10.6, .2, "Concrete")]
        o += [B(x, 0, .5 + f * 3.4, .16, 10, 3.2, "Plaster") for x in (-4, 4)]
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
        o += [B(s * (L / 2 + 2.6 + .5 * i), 0, 0, .5, 4, 1.5 - .3 * i, "Plaster") for i in range(5)]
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
    return o


def ruinwall():
    o, x = [], -8.
    while x < 8:
        w = min(R.uniform(1.4, 2.6), 8 - x)
        a, b = R.uniform(1, 2.6, 2)
        o.append(geo.prism([(0, 0), (w, 0), (w, a), (w / 2, max(a, b) + .15), (0, b)], .8, 0, 1, "RuinBrick").move(x, 0, 0))
        x += w
    return o + [B(R.uniform(-8, 8), R.choice([-1, 1]) * R.uniform(.9, 2), 0, *R.uniform(.3, .8, 2), R.uniform(.15, .4), "RuinBrick") for _ in range(9)]


def sala():
    o = [B(0, 0, 0, 6.6, 6.6, .5, "Paving"), B(0, 0, .5, 5.8, 5.8, .1, "Wood")] + [B(x, y, .6, .24, .24, 3, "PaintedWood#8c2f1f") for x in (-2.5, 0, 2.5) for y in (-2.5, 2.5)]
    o += [B(0, s * 2.3, .6, 4.8, .4, .45, "Wood") for s in (-1, 1)]
    o += gable(7.2, 3.7, 2.8, 6.2, "RoofTile#b0441f", .25, "PaintedWood#8c2f1f", .7, "Gold", "Gold")
    return o


# ---------------------------------------------------------------- street furniture

def props(P):
    P.add("lamp", [B(0, 0, 0, .4, .4, .5, "Concrete"), geo.cylinder(.09, 7.4, 8, 0, 1, "Steel", .06), geo.sweep([(0, 0, 7.2), (0, -.8, 7.7), (0, -2, 7.8)], .05, 6, "Steel"), B(0, -2.1, 7.68, .3, .9, .14, "PaintedMetal#8f9598"),
                   B(0, -2.1, 7.64, .22, .7, .04, "PaintedMetal#fff2cf*")], "pole", radius=.25, mass=140)
    P.add("powerpole", [geo.prism([(-.17, 0), (.17, 0), (.11, 10), (-.11, 10)], .24, 0, 1, "Concrete"), B(0, 0, 9.2, 2.6, .14, .16, "Concrete"), B(0, 0, 8.1, 1.8, .14, .16, "Concrete"),
                        *[geo.cylinder(.06, .24, 6, 0, 1, "Plastic#7d4a33").move(x, 0, 9.36) for x in (-1.2, -.6, .6, 1.2)], geo.cylinder(.34, 1, 12, 0, 1, "Steel").move(.5, 0, 6.6)], "pole", radius=.28, mass=500)
    lamp3 = lambda y: [B(0, y - .12, 5.05 + .32 * i, .22, .04, .22, f"PaintedMetal#{c}*") for i, c in enumerate(("1fae4b", "e8a21a", "d9261c"))]  # noqa: E731
    P.add("trafficlight", [geo.cylinder(.1, 5.8, 8, 0, 1, "PaintedMetal#caa21a"), B(0, -.12, 4.95, .36, .16, 1.1, "PaintedMetal#1c1f22"), *lamp3(-.1)], "pole", radius=.25, mass=160)
    P.add("bench", [B(0, 0, .42, 1.7, .45, .06, "Wood"), B(0, .24, .6, 1.7, .05, .35, "Wood"), B(-.7, 0, 0, .1, .45, .42, "Concrete"), B(.7, 0, 0, .1, .45, .42, "Concrete")], "prop", radius=.7, mass=45)
    P.add("bin", [geo.lathe([(0, 0), (.24, 0), (.3, .8), (.32, .86), (.2, 1), (0, 1.02)], 12, "Plastic#2f7d4a!")], "prop", radius=.32, mass=14)
    P.add("spirithouse", [B(0, 0, 0, .9, .9, .15, "Plaster"), geo.lathe([(0, .15), (.2, .15), (.13, .5), (.13, 1), (.34, 1.2), (0, 1.2)], 10, "Plaster"), B(0, 0, 1.2, .9, .9, .08, "Gold"), B(0, .05, 1.28, .5, .45, .5, "Plaster#f4e3c0"),
                          *gable(.95, .45, .5, 2.2, "RoofTile#b0441f", ridge="Gold"), geo.cylinder(.05, .6, 6, 0, 1, "Gold", .01).move(0, 0, 2.2), *[geo.sphere(.05, 6, 4, "Plastic#e8b52c").move(x, -.36, 1.33) for x in (-.2, 0, .2)]], "prop", radius=.5, mass=160)
    for i, c in enumerate(("c9302c", "2f6fb5")):
        P.add(f"cart{i}", [B(0, 0, .55, 1.8, .9, .5, "Steel"), fit_uv(B(-.3, -.1, 1.05, 1.1, .6, .55, "Window")), slope(2.3, 1.0, .25, f"Fabric#{c}", 0, .04).move(0, 0, 2.35), slope(2.3, 1.0, .25, f"Fabric#{c}", 0, .04).rot("Z", 180).move(0, 0, 2.35),
                           *[B(x, y, .55, .04, .04, 1.65, "Steel") for x in (-.88, .88) for y in (-.42, .42)], *[g.move(x, 0, .3) for x in (-.7, .7) for g in hk.tyre(.3, .06, .22, 0, segs=12)], geo.cylinder(.28, .35, 12, 0, 1, "Steel").move(.6, 0, 1.05), *sign((1, 3)[i], 1.7, .42, 0, -.5, .58, .03)], "prop", radius=1.0, mass=120)
    P.add("barrier", [geo.prism([(-.3, 0), (.3, 0), (.2, .25), (.09, .8), (-.09, .8), (-.2, .25)], 2, .02, 1, "PaintedMetal#e8641b").rot("Z", 90)], "prop", radius=.9, mass=60)
    P.add("crate", [B(0, 0, 0, .9, .9, .9, "Wood", .02), *[B(s * .4, -.46, .02, .1, .03, .86, "Wood#c9a77a") for s in (-1, 1)]], "prop", radius=.55, mass=30)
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
    P.add("coin", [geo.cylinder(.3, .05, 18, .01, 1, "Gold").rot("X", 90).move(0, .025, 0)], "tool")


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
    bk.append(geo.sweep([(0, 0, -.3), (.05 * h * .3, 0, top * .5), (0, 0, top)], trunk, 8, "Bark", taper=lambda t: 1.35 - .6 * t))
    for c, r in crowns:
        c = np.array(c) * h
        r = np.array(r) * h
        bk.append(geo.sweep([(0, 0, top * .8), tuple(np.array([0, 0, top]) * .5 + c * .5 - [0, 0, r[2] * .3]), tuple(c)], trunk * .5, 6, "Bark", taper=lambda t: 1 - .75 * t))
        a = float(r[0] * r[1] + r[0] * r[2] * 2)
        for i, (n, s) in enumerate(((1.5, 1), (.55, 1.6), (.16, 2.9))):
            lv[i].append(cards(c, r, max(2, round(a * dens * n)), card * s, mat, tint))
    low = [geo.sweep([(0, 0, -.3), (0, 0, h * .6)], trunk, 4, "Bark", taper=lambda t: 1.2 - .6 * t)]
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
    tr = geo.sweep([(-lean, 0, -.3), (-lean * .3, 0, h * .5), (0, 0, h)], r, 8, "Bark#cfc4b4", taper=lambda t: 1.25 - .4 * t)
    lo = geo.sweep([(-lean, 0, -.3), (0, 0, h)], r, 4, "Bark#cfc4b4")
    ex = [geo.sphere(.2, 7, 5, nuts).move(.32 * math.cos(a), .32 * math.sin(a), h - .3) for a in range(0, 6)] if nuts else []
    P.add(name, [tr, crown(n, 5), *ex], "tree", lods=[[lo, crown(n * 2 // 3, 3)], [lo, crown(max(6, n // 3), 2)]], radius=r * 1.3, mass=450, **k)


def trees(P):
    broadleaf(P, "raintree", 14, .55, [((.28, 0, .72), (.33, .30, .13)), ((-.27, .12, .70), (.32, .30, .13)), ((0, -.27, .74), (.32, .27, .13)), ((.02, .22, .82), (.32, .28, .13))], dens=1.9, card=1.25)
    broadleaf(P, "bodhi", 12, .5, [((.14, 0, .66), (.24, .24, .20)), ((-.16, .08, .64), (.24, .24, .20)), ((0, -.02, .84), (.22, .22, .16))], "#d8f0b0", dens=2.0, card=1.05)
    broadleaf(P, "mango", 7.5, .26, [((0, 0, .66), (.34, .34, .30))], "#b8d49a", dens=2.6, card=.75)
    broadleaf(P, "bougainvillea", 2.6, .07, [((0, 0, .55), (.5, .5, .42))], mat="Flower", dens=8, card=.42)
    broadleaf(P, "flametree", 9, .32, [((.14, 0, .72), (.36, .34, .14)), ((-.18, .1, .70), (.34, .34, .14))], "#ff9a6a", mat="Flower", dens=2.4, card=.9)
    palmtree(P, "coconut", 11, .19, 20, 4.2, .85, 1.7, nuts="Plastic#7f8f3a")
    palmtree(P, "sugarpalm", 15, .32, 26, 2.3, 1.05, .9, "#c4d8b8", nuts="Plastic#2c2420")
    palmtree(P, "banana", 2.6, .13, 9, 2.5, .42, 1.5, "#dcff9a")
    bush = [cards((0, 0, .5), (.8, .8, .5), n, s, "Leaf", "#c8e09a") for n, s in ((16, .55), (8, .8), (3, 1.2))]
    P.add("bush", [bush[0]], "plant", lods=[[bush[1]], [bush[2]]])
    for i, (n, s, m) in enumerate(((5, .55, "Grass"), (6, .85, "Grass#e8e07a"))):
        def tuft(n):
            q = []
            for j in range(n):
                a, x, y = R.uniform(0, 3.14), *R.normal(0, s * .5, 2)
                c, t = math.cos(a) * s, math.sin(a) * s
                q.append(([(x - c, y - t, 0), (x + c, y + t, 0), (x + c, y + t, s * 1.1), (x - c, y - t, s * 1.1)], [(0, 0), (1, 0), (1, 1), (0, 1)]))
            g = raw(q, m)
            g.puff = (0, 0, -3)
            return g
        P.add(f"grass{i}", [tuft(n)], "plant", lods=[[tuft(3)], [tuft(1)]])


# ---------------------------------------------------------------- vehicles (front = -Y)

def wheel(P, name, r, w, spokes=5, rim="Steel"):
    P.add(name, [hk.tyre(r, w, r * .62, 0, segs=20), hk.rim(r * .64, w * .86, spokes, rim, segs=16), [geo.box(w * .7, .03, .02, 0, 1, "Rubber").move(0, 0, r).rot("X", a) for a in range(0, 360, 20)]], "part", l1=(.2, .35), l2=(.4, .12))


def car(P, name, L, W, zb, belt, H, cab, wb, r, wh, paint="PaintedMetal!", extra=(), bed=None, **k):
    """zb underside, belt = window line, cab = (windscreen foot, roof front, roof rear, rear glass foot) as y."""
    n = 28
    hood = belt - .06
    f, b = -L / 2, L / 2
    st = [(f, W * .80, .34, zb + .34, 5), (f + .08, W * .92, .50, zb + .36, 5), (f + .35, W * .985, hood - zb - .1, (zb + hood - .1) / 2, 6), (cab[0], W, belt - zb, (zb + belt) / 2, 6),
          (cab[3], W, belt - zb, (zb + belt) / 2, 6), (b - .3, W * .985, belt - zb - .05, (zb + belt - .05) / 2, 6), (b - .06, W * .93, .56, zb + .40, 5), (b, W * .84, .40, zb + .40, 5)]
    ax = (-wb / 2, wb / 2)
    body = hk.body_shell(st, mat=paint, n=n)
    cut = [hk.arch_cutter(r * 1.17, .34, 18).move(s * (W / 2 - .1), y, r) for y in ax for s in (-1, 1)]
    if bed:
        cut.append(geo.box(W - .16, bed[1] - bed[0], .6, 0, 1, "Steel", True).move(0, (bed[0] + bed[1]) / 2, belt - .48))
    body = geo.cut(body, *cut)
    body.smooth = 32
    ye = lambda y, w, z, q=5: [(x, y, zz) for x, _, zz in geo.superellipse(0, z, w, 0, q, 20)]  # noqa: E731,F841

    def frustum(ins, z0, z1, mat, y0=0.):
        def rect(y1, y2, w, z):
            c = .07
            return [(-w + c, y1, z), (w - c, y1, z), (w, y1 + c, z), (w, y2 - c, z), (w - c, y2, z), (-w + c, y2, z), (-w, y2 - c, z), (-w, y1 + c, z)]
        t0, t1 = (z0 - belt) / (H - belt), (z1 - belt) / (H - belt)
        q = lambda t: (cab[0] + (cab[1] - cab[0]) * t + ins, cab[3] + (cab[2] - cab[3]) * t - ins, W / 2 - .05 - .16 * t - ins)  # noqa: E731
        return geo.loft([rect(*q(t0), z0), rect(*q(t1), z1)], mat)
    o = [body, frustum(.025, belt - .05, H - .05, "Glass"), frustum(-.01, H - .07, H, paint)]
    q = lambda t, s, e: (s * (W / 2 - .05 - .16 * t), (cab[0] + (cab[1] - cab[0]) * t) if e == 0 else (cab[3] + (cab[2] - cab[3]) * t), belt + (H - belt) * t)  # noqa: E731
    for s in (-1, 1):
        for e in (0, 1):
            o.append(geo.sweep([q(-.04, s, e), q(.97, s, e)], .045, 5, paint))
        ym = (cab[1] + cab[2]) / 2
        o.append(geo.sweep([(s * (W / 2 - .055), ym, belt), (s * (W / 2 - .2), ym, H - .03)], .04, 5, "PaintedMetal#15171a"))
        o += [B(s * (W / 2 + .07), cab[0] + .25, belt + .02, .2, .1, .14, paint, .02), B(s * W * .36, f + .06, zb + .42, .38, .12, .15, "PaintedMetal#fff6dc*", .03), B(s * W * .37, b - .05, zb + .5, .34, .1, .16, "PaintedMetal#d9261c*", .02),
              B(s * (W / 2 - .01), ym - .2, belt - .16, .03, .16, .03, "Steel")]
    o += [B(0, f + .02, zb + .22, W * .55, .1, .14, "Plastic#1b1d20"), B(0, f + .02, zb + .06, W * .84, .12, .14, "Plastic#33373b"), B(0, b - .02, zb + .08, W * .86, .12, .2, "Plastic#33373b"), B(0, 0, zb - .02, W * .8, L * .86, .1, "Plastic#222222"),
          B(0, f - .035, zb + .1, .36, .02, .12, "PaintedMetal#f2f2f2"), B(0, b + .045, zb + .28, .36, .02, .12, "PaintedMetal#f2f2f2")]
    P.add(name, o + list(extra), "vehicle", l1=(.3, .5), l2=(.9, .22), wheels=[[s * (W / 2 - .13), round(r, 3), round(-y, 3)] for y in ax for s in (-1, 1)], wheel=wh, **k)


def tuktuk(P):
    """Ayutthaya's round-nosed three-wheeler."""
    p = "PaintedMetal!"
    nose = geo.loft([geo.superellipse(0, z, w, h, 3, 24, y=y) for y, w, h, z in ((-1.55, .35, .3, .62), (-1.48, .75, .62, .66), (-1.25, 1.12, .86, .72), (-.95, 1.26, .92, .74), (-.72, 1.28, .92, .74))], p)
    o = [nose, B(0, .35, .32, 1.3, 2.3, .12, p, .02), B(0, 1.45, .4, 1.3, .1, .62, p, .02), *[B(s * .63, .75, .4, .06, 1.4, .5, p, .02) for s in (-1, 1)],
         B(0, -.42, .44, .8, .5, .4, "Leather#7a2320", .04), B(0, -.14, .84, .8, .08, .42, "Leather#7a2320", .03), *[B(s * .42, .72, .44, .4, 1.3, .36, "Leather#7a2320", .04) for s in (-1, 1)], *[B(s * .59, .72, .85, .07, 1.3, .4, "Leather#7a2320", .03) for s in (-1, 1)]]
    o += [geo.sweep([(s * .56, -.92, 1.1), (s * .56, -.72, 1.85)], .025, 6, "Steel") for s in (-1, 1)] + [geo.sweep([(s * .62, y, .85), (s * .6, y, 1.85)], .025, 6, "Steel") for s in (-1, 1) for y in (-.1, 1.45)]
    o += [fit_uv(geo.box(1.06, .02, .62, 0, 1, "Glass", True).rot("X", -14).move(0, -.93, 1.14)), geo.sheet(lambda u, v: (1.5 * (u - .5), -1.05 + 2.7 * v, 1.86 + .16 * math.sin(math.pi * u)), 6, 1, .05, p)]
    o += sign(14, .9, .2, 0, -1.06, 1.84, .03) + [geo.sphere(.12, 10, 6, "PaintedMetal#fff6dc*").move(s * .38, -1.42, .86) for s in (-1, 1)] + [B(s * .5, 1.51, .75, .18, .03, .1, "PaintedMetal#d9261c*") for s in (-1, 1)]
    o += [geo.sweep([(-.3, -.72, 1.12), (0, -.8, 1.06), (.3, -.72, 1.12)], .018, 6, "Rubber"), B(0, .3, .2, .7, 1.6, .16, "Plastic#222222")]
    P.add("tuktuk", o, "vehicle", l1=(.3, .5), l2=(.9, .25), wheels=[[0, .24, 1.2], [-.58, .24, -.95], [.58, .24, -.95]], wheel="wheel_s", mass=650, power=9, top=19, seat=[0, .42, .38])


def vehicles(P):
    wheel(P, "wheel_c", .32, .22)
    wheel(P, "wheel_t", .40, .27, 6)
    wheel(P, "wheel_s", .24, .14, 4)
    wheel(P, "wheel_b", .29, .09, 6)
    wheel(P, "wheel_l", .52, .34, 8, "PaintedMetal#d8d8d8")
    bar = [B(0, .1, 1.46, 1.1, .3, .05, "Plastic#222222"), B(-.33, .1, 1.5, .4, .26, .12, "PaintedMetal#e0201c*"), B(.33, .1, 1.5, .4, .26, .12, "PaintedMetal#2350e8*")]
    car(P, "sedan", 4.55, 1.78, .22, .92, 1.45, (-.95, -.25, .95, 1.55), 2.65, .32, "wheel_c", mass=1250, power=13, top=38, seat=[.36, .25, .1])
    car(P, "hatch", 3.75, 1.68, .22, .95, 1.52, (-.95, -.4, 1.2, 1.66), 2.42, .30, "wheel_c", mass=950, power=11, top=33, seat=[.34, .27, .15])
    car(P, "pickup", 5.25, 1.88, .38, 1.12, 1.78, (-1.15, -.5, .52, .72), 3.1, .40, "wheel_t", bed=(.9, 2.52), mass=1900, power=12, top=34, seat=[.38, .45, .3])
    car(P, "van", 5.0, 1.92, .30, 1.15, 2.15, (-2.05, -1.35, 2.2, 2.42), 3.0, .36, "wheel_t", mass=2000, power=9, top=30, seat=[.4, .45, 1.1])
    car(P, "police", 4.55, 1.78, .22, .92, 1.45, (-.95, -.25, .95, 1.55), 2.65, .32, "wheel_c", "PaintedMetal#6e1f22", bar + [B(s * .885, .3, .45, .03, 2.0, .3, "PaintedMetal#f2f2f2") for s in (-1, 1)], mass=1350, power=16, top=43, seat=[.36, .25, .1])
    # demolition truck
    y = "PaintedMetal#e0a21a"
    t = [B(0, -2.55, .75, 2.4, 1.9, 1.0, y, .06), geo.loft([[(-1.2, -3.5, 1.75), (1.2, -3.5, 1.75), (1.2, -1.6, 1.75), (-1.2, -1.6, 1.75)], [(-1.1, -3.1, 2.75), (1.1, -3.1, 2.75), (1.1, -1.65, 2.75), (-1.1, -1.65, 2.75)]], "Glass"), B(0, -2.35, 2.72, 2.3, 1.6, .1, y, .02),
         *[geo.sweep([(s * 1.17, -3.46, 1.74), (s * 1.08, -3.08, 2.76)], .06, 5, y) for s in (-1, 1)], *[geo.sweep([(s * 1.17, -1.64, 1.74), (s * 1.08, -1.68, 2.76)], .06, 5, y) for s in (-1, 1)], B(0, .4, .62, 1.1, 7, .3, "Plastic#26282b"),
         B(0, 1.2, .95, 2.45, 4.8, .15, "Steel"), *[B(s * 1.2, 1.2, 1.1, .1, 4.8, 1.0, y) for s in (-1, 1)], B(0, -1.15, 1.1, 2.4, .1, 1.5, y), B(0, 3.55, 1.1, 2.4, .1, 1.0, y),
         B(0, -4.0, .35, 2.7, .25, 1.05, "Steel", .03), B(0, -4.14, .35, 2.8, .08, .16, "PaintedMetal#c4161c"), *[B(s * .9, -3.52, 1.0, .35, .08, .22, "PaintedMetal#fff6dc*") for s in (-1, 1)], *[B(s * 1.0, 3.62, .9, .25, .05, .14, "PaintedMetal#d9261c*") for s in (-1, 1)], *[B(s * .6, -3.75, .55, .2, .6, .2, "Steel") for s in (-1, 1)]]
    P.add("truck", t, "vehicle", l1=(.3, .5), l2=(.9, .3), wheels=[[s * 1.02, .52, v] for v in (2.5, -1.5, -2.7) for s in (-1, 1)], wheel="wheel_l", mass=9000, power=7, top=25, seat=[.5, .95, 2.2])
    m = "PaintedMetal!"
    P.add("motorbike", [geo.loft([geo.superellipse(0, z, w, h, 3, 14, y=y) for y, w, h, z in ((-.42, .10, .3, .62), (-.3, .26, .42, .62), (-.05, .22, .26, .50), (.25, .28, .34, .60), (.72, .18, .16, .72), (.86, .06, .08, .76))], m), geo.box(.27, .72, .09, .03, 1, "Leather#2b2624").move(0, .28, .80),
                       geo.box(.36, .05, .5, .02, 1, m).rot("X", -20).move(0, -.45, .62), geo.sweep([(-.32, -.36, 1.02), (0, -.45, .98), (.32, -.36, 1.02)], .016, 6, "Rubber"), *[geo.sweep([(s * .07, -.42, .95), (s * .07, -.62, .29)], .02, 5, "Steel") for s in (-1, 1)], geo.box(.2, .1, .14, .03, 1, "PaintedMetal#fff6dc*").move(0, -.5, .92),
                       geo.box(.14, .05, .08, .01, 1, "PaintedMetal#d9261c*").move(0, .86, .74), geo.box(.24, .34, .26, .03, 1, "Steel").move(0, .05, .34), geo.sweep([(.13, .05, .28), (.15, .75, .34)], .035, 6, "Steel"), geo.box(.12, .5, .04, .01, 1, "Plastic#222222").move(0, -.62, .62), geo.box(.06, .5, .06, 0, 1, "Steel").move(-.1, .4, .3)],
          "vehicle", l1=(.12, .6), l2=(.4, .3), wheels=[[0, .29, .62], [0, .29, -.62]], wheel="wheel_b", mass=130, power=14, top=28, seat=[0, .42, -.22])
    hull = lambda u, v: ((u * 2 - 1) * (.78 * math.sin(math.pi * min(1, .04 + v * .62 + .10)) ** .8), -5 + 9.4 * v, .62 * abs(u * 2 - 1) ** 2.4 - .22 + 1.25 * max(0, (.24 - v) / .24) ** 2 + .15 * max(0, v - .8))  # noqa: E731
    b = [geo.sheet(hull, 8, 18, .05, "Wood"), *[B(0, y, .22, 1.2, .3, .05, "Wood") for y in (-2, -.9, .2, 1.3)], *[B(s * .62, y, .3, .04, .04, 1.5, "Steel") for s in (-1, 1) for y in (-2.4, 1.6)], geo.sheet(lambda u, v: (1.7 * (u - .5), -2.7 + 4.6 * v, 1.78 + .22 * math.sin(math.pi * u)), 6, 1, .04, "Fabric!"),
         geo.box(.45, .7, .45, .03, 1, "Steel").move(0, 3.7, .78), geo.cylinder(.12, .5, 8, 0, 1, "PaintedMetal#c4161c").move(0, 3.5, .95), geo.sweep([(0, 3.9, .7), (0, 6.6, -.35)], .035, 6, "Steel"), geo.cylinder(.16, .03, 8, 0, 1, "Steel").rot("X", 70).move(0, 6.6, -.35), geo.sweep([(0, 3.5, 1.0), (.1, 2.5, 1.15)], .025, 5, "Steel"),
         *[geo.sweep([(0, -4.75, 1.0), (.03 * i, -4.85, .55)], .035, 5, f"Fabric#{c}") for i, c in enumerate(("e23b3b", "f2c230", "3b8b5a"))]]
    P.add("boat", b, "vehicle", l1=(.3, .6), l2=(.9, .35), wheels=[], wheel=None, mass=600, power=5, top=17, boat=True, seat=[0, .3, -2.4])
    tuktuk(P)


def buildings(P):
    P.add("shop3", shophouse(), "building", (4, 4, 3.3), title="ตึกแถว")
    P.add("shop4", shophouse(4, 4, signs=(10, 12, 13, 15)), "building", (4, 4, 3.3), title="ตึกแถว 4 ชั้น")
    P.add("shopwood", shophouse(4, 2, True, (13, 11, 1, 3)), "building", (4, 4, 2.4), title="ห้องแถวไม้")
    P.add("modern", house_modern(), "building", (2.8, 2.8, 2.6), title="บ้านปูน")
    P.add("thai", house_thai(), "building", (2.5, 2.5, 2.3), title="เรือนไทย")
    P.add("woodhouse", house_wood(), "building", (2.4, 2.4, 2.2), title="บ้านไม้")
    P.add("store", store(), "building", (2.9, 2.9, 2.2), title="ร้านสะดวกซื้อ")
    P.add("office", office(), "building", (4.4, 5, 3.5), title="อาคารสำนักงาน")
    P.add("school", school(), "building", (5, 5, 3.4), title="โรงเรียน")
    P.add("market", market(), "building", (5, 5.5, 4), title="ตลาดเจ้าพรหม")
    P.add("warehouse", warehouse(), "building", (4.5, 4.5, 3.3), title="โกดัง")
    P.add("gas", gas(), "building", (4, 4, 3), title="ปั๊มน้ำมัน")
    P.add("station", station(), "building", (5, 4.5, 3), title="สถานีรถไฟอยุธยา")
    P.add("policestation", police(), "building", (4, 4, 3.4), title="สถานีตำรวจ")
    P.add("ubosot", ubosot(), "temple", (5, 5, 4.5), title="พระอุโบสถ")
    P.add("bophit", ubosot(34, 17, roof="RoofTile#c0502a", edge="RoofTile#c0502a"), "temple", (6, 6, 5), title="วิหารพระมงคลบพิตร")
    P.add("chedi", chedi(), "ruin", (5.2, 5.2, 5), title="เจดีย์ทรงระฆัง")
    P.add("chedi_white", chedi(60, "Plaster#f2efe6", "Plaster#efeae0", "Plaster#f2efe6"), "ruin", (8, 8, 7.5), title="เจดีย์ภูเขาทอง")
    P.add("chedi_s", chedi(11, stairs=False), "ruin", (2.6, 2.6, 2.4), title="เจดีย์ราย")
    P.add("chedi_b", chedi(15, "RuinBrick", stairs=False, jit=.12)[:5], "ruin", (3, 3, 2.6), title="เจดีย์ราย (ปรักหักพัง)")
    P.add("prang", prang(), "ruin", (4.8, 4.8, 4.8), title="พระปรางค์")
    P.add("prang_b", prang(broken=True), "ruin", (4.8, 4.8, 4.5), title="พระปรางค์ (ยอดหัก)")
    P.add("prang_s", prang(13), "ruin", (2.6, 2.6, 2.6), title="ปรางค์บริวาร")
    P.add("wihan", wihan(), "ruin", (4, 4, 3.4), title="วิหารราย")
    P.add("ruinwall", ruinwall(), "ruin", (2, 2, 1.4), title="กำแพงโบราณ")
    P.add("sala", sala(), "building", (2.2, 2.2, 2.2), title="ศาลา")


if __name__ == "__main__":
    part = sys.argv[1]
    P = Pack()
    {"buildings": buildings, "props": props, "trees": trees, "vehicles": vehicles}[part](P)
    P.save(part)
