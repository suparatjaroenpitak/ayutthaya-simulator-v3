"""The fifty houses, numbers as in the reference pictures: 1-10 Thai houses on posts, 11-20 on the water, 21-30 in the country,
31-40 old town, 41-50 new ones. Every one can be entered, its doors open and close, and its rooms are furnished.
Houses 11-20 stand on the bank with the front to the river: their floor lies .25 above the land, a gangway leads back to it."""
import interiors as it
from housekit import (B, Door, N, NS, at, bales, banana, basket, begin, block, bush, canoe, cap, coop, deck, door, flat, furniture, gable, hip, haystack, jar, lampo, laundry, leaves,  # noqa: F401
                      lounge, nc, net, plane, posts, pot, rail, screen, shutter, skirt, span, spandrel, stair, steps, thai, thatch, tree, two, vine, wall)

W, P, K, M = "PaintedWood#", "Plaster#", "Concrete#", "PaintedMetal#"


def w(c, a=1., h=1.1, z=.85, k="u", **e):
    """Window: middle, width, height, sill. u = open with two shutters, a = propped up, w = glass, j = louvres."""
    return (k, c, z, a, h, e)


def d(c, a=1.1, h=2.1, **e):
    return ("d", c, 0, a, h, e)


def o(c, a, h, z=0, k="o", **e):
    return (k, c, z, a, h, e)


# ---------------------------------------------------------------- 1-10: Thai houses

def teak(wall_, dark, shutter_=None, **k):
    return dict(ribs=True, trim=W + dark, fr=W + dark, sh=shutter_ or dark, shut="panel", door=("panel", dark), **k)


def h01():
    F, c, k = 1.9, W + "b8742e", W + "7a4a24"
    q = posts((-1.9, 0, 1.9), (-3.2, -1.2, 1, 3.2), F, k) + block(0, .9, 4.2, 4.8, 2.4, F, c, teak(c, "7a4a24", "a5662c"), f=[d(-.6)], l=[w(.9), w(-1)], r=[w(.9), w(-1)], b=[w(0)], rooms=[(1, "thai")])
    q += deck(-2.1, 2.1, -3.4, -1.5, F, k) + rail(-.6, -3.35, 2.05, -3.35, F, mat=k) + rail(2.05, -3.35, 2.05, -1.5, F, mat=k) + rail(-2.05, -3.35, -2.05, -1.5, F, mat=k)
    q += [B(x, -3.3, F, .12, .12, 2.3, k) for x in (-2, 2)] + stair(-1.35, -3.4, 1.3, F, mat=k)
    q += thai(6.8, 4.2, F + 2.4, "RoofTile#c65a24", y=0, turn=90, wall_mat=c, trim=k, out=.6)
    return q + jar(.6, -2.6, 0, 1.1) + bush(-2.9, -2.2, 0, 1.5, "flower") + bush(1.5, 2.6, 0, .9) + bush(2.6, -1.8, 0, 1.)


def h02():
    F, c, k = 1.5, W + "4f3026", W + "5a382a"
    q = posts(span(-5.2, 5.2, 2.6), (-3.4, -1.3, 1, 3.2), F, k) + block(0, .9, 10.8, 4.8, 2.4, F, c, teak(c, "5a382a"), f=[d(-1.6), w(-3.9), d(3.6), w(1), w(.0, .01, .01)][:4], l=[w(0, k="a")], r=[w(.6, k="a"), w(-1.2, k="a")], b=[w(-3.4), w(0), w(3.4)], rooms=[(3, "bed"), (4, "thai"), (3, "bed")])
    q += deck(-5.4, 5.4, -3.6, -1.5, F, k) + rail(-5.35, -3.55, 3.5, -3.55, F, mat=k) + rail(-5.35, -3.55, -5.35, -1.5, F, mat=k) + rail(5.35, -3.55, 5.35, -1.5, F, mat=k)
    q += [B(x, -3.5, F, .12, .12, 2.1, k) for x in span(-5.3, 5.3, 2.12)] + stair(4.5, -3.6, 1.5, F, mat=k)
    q += thai(10.8, 4.8, F + 2.4, "RoofTile#4a4c52", y=.9, wall_mat=c, trim=k, out=.8) + [plane((-5.9, -4.1, F + 2.0), (5.9, -4.1, F + 2.0), (5.9, -1.5, F + 2.55), (-5.9, -1.5, F + 2.55), "RoofTile#4a4c52")]
    return q + pot(3.1, -4.2, 0, 1.5) + vine(3, 3.4, -3.7, .6, 2.6, 16) + vine(-4.8, -4.4, -3.7, 1.5, 3.2, 14) + basket(1.2, -2.6, 0, 1.4) + basket(-.6, -2.4, 0, 1.2) + bush(-4.6, -2.4, 0, .9) + bush(-1.9, -2.5, 0, .8)


def h03():
    F, c, k = 1.8, W + "d29a34", W + "7a4a2a"
    q = posts((-6, -4, -1.9, 1.9, 4, 6), (-2.9, 0, 2.9), F, k)
    for s in (-1, 1):
        q += block(s * 4.05, 0, 4.2, 6, 2.4, F, c, teak(c, "7a4a2a", "a5703a"), f=[w(0, 1.1)], b=[w(0)], **{"r" if s < 0 else "l": [d(.2 * s)], "l" if s < 0 else "r": [w(-1.4), w(1.4)]}, rooms=[(1, "thai" if s < 0 else "bed")])
        q += thai(6, 4.2, F + 2.4, "RoofTile#b8502a", x=s * 4.05, turn=90, wall_mat=W + "8a2f24", trim=k, out=.8)
        q += rail(s * 1.1, -2.65, s * 1.95, -2.65, F, mat=k) + pot(s * 1.6, -2.2, F, .9)
    q += deck(-1.95, 1.95, -2.7, 2.7, F, k) + rail(-1.95, 2.65, 1.95, 2.65, F, mat=k) + stair(0, -2.7, 2.1, F, mat=k)
    return q + jar(2.6, -3.4, 0, 1.1) + bush(-5.7, -3.4, 0, 1.4) + bush(5.2, -3.4, 0, 1.2) + bush(3.8, -3.3, 0, .9)


def h04():
    F, c, k = 1.1, "Straw#b89c68", W + "a5834e"
    q = posts((-3.6, -1.6, .4, 2.0, 4.6), (-2, 0, 2), F, k, .13, None) + block(-.8, 0, 5.6, 4.2, 2.2, F, c, dict(trim=k, fr=k, sh="c4a468", shut="plank", door=("bamboo", "b8945a"), t=.1), f=[d(1.0, 1.0), w(-1.2, 1.3, 1, k="a")], r=[d(0, .95)], b=[w(0, 1.2, .9)], l=[w(0, 1.1, .9, k="a")], rooms=[(1, "hut")], ceil="Straw#cdb27a")
    q += deck(2.0, 4.7, -1.9, 1.9, F, k) + [B(4.6, y, F, .12, .12, 1.65, k) for y in (-1.8, 1.8)] + stair(.2, -2.1, .9, F, mat=k, rails=False)
    q += thatch(5.6, 4.2, 1.9, F + 2.2, .7, x=-.8) + [plane((2.0, -2.5, F + 2.15), (5.1, -2.3, F + 1.65), (5.1, 2.3, F + 1.65), (2.0, 2.5, F + 2.15), "Straw#9a7a48", .14)]
    q += nc([B(3.7, 1.2, F, 1.4, .7, .55, k)]) + nc([it.S("wok", 3.5, 1.2, F + .57), it.S("mortar", 4.1, 1.2, F + .56), it.S("stockpot", 2.7, 1.4, F)])
    return q + coop(1.9, -2.7, 0, 1.2) + bush(-2.2, -2.5, 0, .7) + bush(3.9, -2.4, 0, .6)


def h05():
    F, c, k = 1.6, W + "7a2a26", W + "5f2a20"
    q = posts((-5, -2.9, 0, 2.9, 5), (-2.6, .4, 3.4), F, k)
    q += block(-3.95, -.2, 3.8, 7, 2.5, F, c, teak(c, "5f2a20", "8f3a30"), f=[w(0, 1.2)], l=[w(-1.7), w(1.7)], r=[d(-.9)], rooms=[(1, "bed")]) + block(3.95, -.2, 3.8, 7, 2.5, F, c, teak(c, "5f2a20", "8f3a30"), f=[w(0, 1.2)], r=[w(-1.7), w(1.7)], l=[d(.9)], rooms=[(1, "bed")], seed=2)
    q += block(0, 1.75, 4.1, 3.1, 2.5, F, c, teak(c, "5f2a20", "8f3a30"), f=[d(0, 1.3)], b=[w(0, 1.2)], rooms=[(1, "thai")])
    q += deck(-2.05, 2.05, -3.4, .2, F, k) + rail(-.55, -3.35, 2.0, -3.35, F, mat=k) + rail(-2, -3.35, -1.95, -3.35, F, mat=k) + stair(-1.3, -3.4, 1.3, F, mat=k)
    R = "RoofTile#8f5a3c"
    q += thai(7, 3.8, F + 2.5, R, rise=2.9, x=-3.95, y=-.2, turn=90, wall_mat=c, trim=k, out=.8) + thai(7, 3.8, F + 2.5, R, rise=2.9, x=3.95, y=-.2, turn=90, wall_mat=c, trim=k, out=.8)
    q += gable(8, 3.1, 2.8, F + 2.6, R, .7, y=1.75, ends=0, sag=.15)
    return q + tree(1.2, -2.6, F - .2, 2.2, 1.15) + jar(.9, -4, 0, 1.1) + pot(1.9, -4, 0, 1.2) + pot(-3.3, -4, 0, 1.2) + bush(-4.8, -4, 0, 1.1)


def h06():
    F, c, k = 1.8, W + "7f3a30", W + "6a2c22"
    q = posts((-2.6, 0, 2.6), (-1.8, .7, 3.2, 5.0), F, k) + block(0, 1.6, 5.6, 7.2, 2.5, F, c, teak(c, "6a2c22", "a5503f"), f=[d(-1.3, 1.2)], r=[w(-2, 1.1, k="a"), w(.4, 1.1, k="a"), w(2.4, .9, k="a")], l=[w(-2, k="a"), w(1.6, k="a")], b=[w(0)], rooms=[(1, "thai")])
    q += deck(-2.8, 2.8, -3.2, -2, F, k) + stair(-1.3, -3.2, 1.7, F, mat=k) + rail(-.4, -3.15, 2.75, -3.15, F, mat=k) + rail(2.75, -3.15, 2.75, -2, F, mat=k) + rail(-2.75, -3.15, -2.75, -2, F, mat=k)
    R = "RoofTile#7f8286"
    q += thai(7.2, 5.6, F + 2.5, R, y=1.6, turn=90, wall_mat=c, trim=k, carve=True) + thai(3.6, 2.7, F + 1.75, R, x=-1.3, y=-4.0, turn=90, wall_mat=c, trim=k, out=.45, carve=True, fin=-1)
    q += [B(-1.3 + s * 1.2, y, 0 if y < -3.3 else F, .16, .16, F + 1.95 if y < -3.3 else 2, k) for s in (-1, 1) for y in (-5.5, -3.1)] + nc([B(-1.3 + s * 1.2, -5.5, 0, .32, .32, .45, K + "c9c5bc") for s in (-1, 1)])
    return q + jar(.4, -4, 0, 1.1) + bush(1.4, -4, 0, 1.2) + pot(-3, -5, 0, .9) + bush(2.4, -3.4, 0, .7)


def h07():
    F, c, k = 1.3, W + "b0803a", W + "7a5a3a"
    q = posts(span(-4.6, 4.6, 2.3), (-3.3, -1.2, 1, 3), F, k) + block(0, .9, 9.4, 4.6, 2.3, F, c, teak(c, "7a5a3a", "a5743c"), f=[d(-1.2), w(-3.3), w(1.1), d(3.4)], l=[w(0, 1.1, k="a")], r=[d(-.6, .95)], b=[w(-3), w(0), w(3)], rooms=[(3, "bed"), (4, "home"), (3, "bed")])
    q += deck(-4.7, 4.7, -3.5, -1.4, F, k) + rail(-4.65, -3.45, -3.0, -3.45, F, mat=k) + rail(-1.4, -3.45, 4.65, -3.45, F, mat=k) + rail(-4.65, -3.45, -4.65, -1.4, F, mat=k) + stair(-2.2, -3.5, 1.4, F, mat=k) + [B(x, -3.4, F, .12, .12, 2.05, k) for x in span(-4.6, 4.6, 2.3)]
    q += thai(9.4, 4.6, F + 2.3, "RoofTile#8f8578", rise=3.2, y=.9, wall_mat=c, trim=k, out=.6) + [plane((-5.2, -4, F + 1.85), (5.2, -4, F + 1.85), (5.2, -1.4, F + 2.5), (-5.2, -1.4, F + 2.5), "RoofTile#8a7c6c", .08)]
    q += deck(4.7, 7.6, -1.9, 1.6, F, k) + posts((7.4,), (-1.7, 1.4), F + 1.55, k, .13, None) + [plane((4.6, -2.4, F + 2.1), (8, -2.4, F + 1.5), (8, 2.1, F + 1.5), (4.6, 2.1, F + 2.1), "RoofTile#8a7c6c", .08)] + stair(6.2, -1.9, 1.1, F, mat=k, rails=False)
    q += nc([it.S("stockpot", 6.9, .9, F, k=1.5), it.S("grill", 5.8, 1.1, F), it.S("dragonjar", 7.0, -.9, F, k=.7)])
    return q + banana(-6, -1.8, 0, 3) + laundry(2.4, 3.6, -3.2, F + .6, ("f0ece0", "e8e0cc"), 1.2, False) + jar(0, -4, 0, .7) + jar(4.2, -3.9, 0, .7) + basket(1.2, -2.6, 0, 1.3) + basket(2.6, -2.5, 0, 1.2) + bush(-5.6, -3.6, 0, .9)


def h08():
    F, c, k, R = 1.7, W + "7a2c28", W + "682c22", "RoofTile#c0582c"
    q = posts((-7.3, -5.2, -3.1, 0, 3.1, 5.2, 7.3), (-3.8, -1.2, 1.4, 4.4), F, k)
    for s in (-1, 1):
        q += block(s * 5.3, -1.2, 4.2, 5.6, 2.4, F, c, teak(c, "682c22", "8f3a30"), f=[w(0, 1.2)], b=[w(0)], **{"r" if s < 0 else "l": [d(.8 * s)], "l" if s < 0 else "r": [w(-1.3), w(1.3)]}, rooms=[(1, "bed" if s < 0 else "thai")])
        q += thai(5.6, 4.2, F + 2.4, R, x=s * 5.3, y=-1.2, turn=90, wall_mat=c, trim=k, out=.7) + rail(s * 1.4, -3.55, s * 3.2, -3.55, F, mat=k)
        q += bush(s * 7, -4.8, 0, 1.5) + pot(s * 2.1, -4.5, 0, 1.1)
    q += block(0, 3.6, 8.4, 3.8, 2.5, F, c, teak(c, "682c22", "8f3a30"), f=[d(-1.6, 1.3), w(1.4), w(-3.4), w(3.4)], b=[w(-2.4), w(2.4)], l=[w(0)], r=[w(0)], rooms=[(5, "live"), (3, "bed")]) + thai(8.4, 3.8, F + 2.5, R, y=3.6, wall_mat=c, trim=k, out=.6)
    q += deck(-3.2, 3.2, -3.6, 1.7, F, K + "b5a893") + stair(0, -3.6, 2.7, F, mat=k) + rail(-3.2, 1.62, -3.15, 1.62, F, mat=k)
    q += rail(-7.0, 1.72, -4.25, 1.72, F, mat=k)[:0] + rail(-3.2, 1.55, -3.2, 1.7, F, mat=k)
    return q + pot(1.9, .9, F, 1.4)


def h09():
    F, c, k = 3.0, W + "8f8272", W + "7a6a58"
    q = posts((-1.9, 0, 1.9), (-2, 0, 2), F, k, .2) + block(0, 0, 4.4, 4.6, 2.3, F, c, dict(planks=True, trim=k, fr=k, sh="8f8272", shut="plank", door=("plank", "7a6a58")), f=[d(1.0, 1.0), w(-1.1, 1.0, .9, k="a")], l=[w(0, 1.1, .9, k="a")], b=[w(0, .9, .8)], rooms=[(1, "barn")])
    q += gable(4.4, 4.6, 2.0, F + 2.3, "RoofTile#8f5a3e", .75, wall_mat=c, trim=k) + stair(1.0, -2.3, 1.0, F, mat=k) + deck(-2.2, 2.2, -2.36, -2.3, F, k)[:1]
    q += posts((-4.4,), (-1.9, 0, 1.9), 1.7, k, .13, None, top=0) + [plane((-4.8, 2.4, 1.6), (-4.8, -2.4, 1.6), (-2.0, -2.4, 2.65), (-2.0, 2.4, 2.65), "RoofTile#8a6a52", .08)]
    q += at([N.geo.sweep([(.62 * __import__("math").cos(a), 0, .62 * __import__("math").sin(a)) for a in [i * 6.2832 / 16 for i in range(17)]], .045, 6, k)] + [N.geo.cylinder(.025, 1.2, 6, 0, 1, k).move(0, 0, -.6).rot("Y", 30 * i) for i in range(6)] + [N.geo.cylinder(.1, .16, 8, 0, 1, k).rot("X", 90).move(0, .08, 0)], -.9, -2.2, .66)
    q += at(it.table(1.3, .6, .55), -3.3, -.6) + nc([it.S("firewood", .9, -.6, 0), it.S("firewood", .9, .4, 0)])
    return nc(q[-0:0]) + q + pot(-4, -2.3, 0, 1.4)


def h10():
    F, c, k = 1.3, W + "c08a42", W + "7f4a2c"
    q = posts((-1.4, .8, 3, 5.4), (-1.2, 1, 3.4), F, k) + posts((-5.2, -3, -1), (-4, -1.6), F, k) + block(2, 1.1, 7.2, 5, 2.5, F, c, teak(c, "7f4a2c", "b0763a"), f=[d(-2.2), w(.2, 1.1), w(2.2, 1.1)], r=[w(-1, 1), w(1.2, 1)], b=[w(-2), w(1.6)], l=[w(1, 1)], rooms=[(5, "thai"), (4, "bed")])
    q += deck(-5.4, .9, -4.2, -1.4, F, k) + deck(-5.4, -1.6, -1.4, 1.0, F, k) + stair(1.6, -2.8, 1.3, F, 90, mat=k)[:0] + stair(0, -4.2, 1.4, F, mat=k)
    q += rail(-5.35, -4.15, -.75, -4.15, F, mat=k) + rail(-5.35, -4.15, -5.35, .95, F, mat=k) + rail(-5.35, .95, -1.65, .95, F, mat=k) + rail(.85, -4.15, .85, -1.4, F, mat=k)
    q += [B(x, y, F, .14, .14, 2.1, k) for x in (-5.1, -2.2) for y in (-3.9, .7)] + thai(4.8, 3.2, F + 2.1, "RoofTile#8a5a40", x=-3.65, y=-1.6, turn=90, wall_mat=c, trim=k, out=.6)
    q += thai(7.2, 5, F + 2.5, "RoofTile#3f4248", x=2, y=1.1, wall_mat=c, trim=k, out=.8) + at(it.mat_low(), -3.6, -1.7, F)
    return q + pot(-1.4, -3.4, F, .9) + pot(-4.7, -.2, F, 1.1) + jar(1.6, -3.6, 0, .9, "3f8a6a") + pot(2.4, -3.4, 0, 1.0) + bush(-6, -3.6, 0, 1.4) + bush(4.4, -2.4, 0, .9)


# ---------------------------------------------------------------- 11-20: by the river

FL = .25                                                          # floor of the decks above the land
DEEP = 5.2                                                        # length of the posts below that floor


def piles(xs, ys, mat=W + "6f5c48", w_=.2, top=0.):
    return nc([B(x, y, FL - DEEP, w_, w_, DEEP + top, mat) for x in xs for y in ys])


def gangway(x, y0, y1, mat=W + "7f6a52", wd=1.5, z=FL):
    q = deck(x - wd / 2, x + wd / 2, y0, y1, z, mat) + piles((x - wd / 2 + .1, x + wd / 2 - .1), span(y0 + .4, y1 - .4, 2.6), mat, .15)
    return q + rail(x - wd / 2 + .05, y0, x - wd / 2 + .05, y1 - .3, z, "rope", mat) + rail(x + wd / 2 - .05, y0, x + wd / 2 - .05, y1 - .3, z, "rope", mat)


def h11():
    z, c, k = -1.35, "Straw#bfa272", W + "a5834e"
    q = [N.geo.cylinder(.17, 9.6, 9, 0, 1, W + "a88a55").rot("Y", 90).move(-4.8, y, z - .3).nocol() for y in span(-3.4, 3.4, .42)] + nc([N.geo.cylinder(.14, 7.2, 8, 0, 1, W + "9a7a48").rot("X", 90).move(x, 3.6, z - .55) for x in span(-4.2, 4.2, 2.1)])
    q += deck(-4.6, 4.6, -3.4, 3.4, z, k, beam=False) + block(.2, .4, 6.8, 4.2, 2.1, z, c, dict(trim=k, fr=k, sh="c4a468", shut="plank", door=("bamboo", "b8945a"), t=.1), f=[w(-.6, 1.9, 1.2, .6), d(1.2, 1.0)], b=[d(-1.4, 1.0), w(1.4, 1.1, .9)], l=[w(0, 1)], r=[w(0, 1)], rooms=[(1, "hut")], ceil="Straw#cdb27a")
    q += thatch(6.8, 4.2, 2.1, z + 2.1, .95, x=.2, y=.4) + [plane((-4.9, 2.4, z + 1.7), (-4.9, -2.6, z + 1.7), (-2.9, -2.0, z + 2.5), (-2.9, 2.0, z + 2.5), "Straw#9a7a48", .14)] + nc([B(x, y, z, .1, .1, 1.75, k) for x in (-4.4,) for y in (-2.3, 2.1)])
    q += nc([at(shutter(1.9, .7, "c4a468", "plank"), -1.35, -2.0, z + 1.35)]) + gangway(-1.4, 3.4 + 1.9, 13, z=FL) + stair(-1.4, 5.35, 1.3, FL, 0, k, True, z)
    return q + canoe(2.4, -4.2, -1.95) + pot(-3.8, -2.7, z, 1, "flower") + pot(-3.2, -2.9, z, .9, "flower") + basket(2.9, -2.4, z, 1.2) + coop(3.8, -2.2, z, 1.) + basket(3.3, -1.9, z, 1.)


def h12():
    F, c, k = 2.65, W + "5fa0a0", W + "6f6256"
    q = piles((-3, -1, 1.2, 3), (-2.2, 0, 2.2), k, .2, F - FL) + deck(-4.6, 3.4, -4.2, -2.3, FL, k) + piles((-4.4, -2, .6, 3.2), (-4, -2.5), k, .16, .9)
    q += deck(-3.3, 3.3, -2.4, 2.6, F, k) + block(0, 0, 6.4, 4.8, 2.3, F, c, dict(trim=W + "4f8a8a", fr=W + "6f5a42", sh="b08a5a", door=("panel", "6f5a42"), planks=True), f=[d(-1.7, 1.2), w(.8), w(2.4, .8)], r=[d(0, 1)], l=[w(-1), w(1.1)], b=[w(-1.6), w(1.4)], rooms=[(5, "home"), (4, "bed")])
    q += deck(-3.2, -.0, -3.3, -2.4, F, k) + rail(-3.15, -3.25, -.95, -3.25, F, mat=k)[:0] + rail(-1.4, -3.25, -.05, -3.25, F, mat=k) + rail(-.05, -3.25, -.05, -2.4, F, mat=k) + rail(-3.15, -3.25, -3.15, -2.4, F, mat=k)
    q += stair(-2.3, -3.3, 1.3, F, 0, k, True, FL, .2) if False else []
    q += at([], 0) + gable(6.4, 4.8, 1.6, F + 2.3, "Corrugated#a8603f", .8, wall_mat=c, trim=k) + deck(3.3, 6.2, -2.2, 2.2, F, k) + piles((6,), (-2, 0, 2), k, .16, F - FL + 1.75)
    q += [plane((3.1, -2.7, F + 2.25), (6.6, -2.7, F + 1.7), (6.6, 2.7, F + 1.7), (3.1, 2.7, F + 2.25), "Corrugated#a8755a", .04)] + rail(6.1, -2.1, 6.1, 2.1, F, "rope", k) + rail(3.4, -2.1, 6.1, -2.1, F, "rope", k)
    q += stair(4.6, 2.2, 1.2, F, 180, k, True, FL) + gangway(4.6, 2.0, 13, k) + deck(3.4, 5.4, -4.2, 2.3, FL, k)
    q += stair(-2.3, -3.3, 1.2, F, 0, k, True, FL) + deck(-3.2, -1.4, -7.0, -4.2, FL, k) + piles((-3, -1.6), (-6.8,), k, .16, .9)
    return q + net(1.8, -4.1, FL + .1, 2.4, 1.6) + basket(5.4, -1.4, F, 1.2) + basket(4.6, -1.5, F, 1.1) + laundry(3.6, 5.8, -.4, F, ("c9d8dc", "4f7f9a"), 1.55, False) + pot(-4.2, -3.8, FL, 1.1) + pot(-2.9, -2.9, F, .8) + bush(-3.8, -3.2, FL, .8)


def h13():
    F, c, k, R = 1.5, W + "6a3a2a", W + "5a3022", "RoofTile#c0522a"
    q = piles((-4.6, -2.4, 0), (-2, .4, 2.6), k, .22, F - FL) + piles((1.4, 4.2), (-3.2, -.4, 2.6), k, .2, F - FL) + block(-2.3, .3, 5.6, 5.4, 2.5, F, c, teak(c, "5a3022", "7a4030"), f=[w(-1.5), w(1.2)], l=[w(-1), w(1.2)], r=[d(.2, 1.2)], b=[w(0)], rooms=[(1, "thai")])
    q += deck(.5, 4.5, -3.4, 2.9, F, k) + rail(.55, -3.35, 4.45, -3.35, F, mat=k) + rail(4.45, -3.35, 4.45, 2.85, F, mat=k) + rail(1.9, 2.85, 4.45, 2.85, F, mat=k) + [B(x, y, F, .15, .15, 2.1, k) for x in (.8, 4.2) for y in (-3.1, .4)]
    q += thai(5.4, 5.6, F + 2.5, R, rise=3.7, x=-2.3, y=.3, turn=90, wall_mat=c, trim=k) + thai(3.6, 3.4, F + 2.1, R, x=2.5, y=-1.35, turn=90, wall_mat=c, trim=k, out=.6)
    q += stair(1.2, 2.9, 1.3, F, 180, k, True, FL) + deck(.2, 2.4, 2.9, 6.6, FL, k) + gangway(1.2, 6.4, 13, k)
    q += deck(-5.2, .4, -4.2, -2.6, FL, K + "a8a498") + [B(-2.4, -3.4, FL - DEEP, 5.4, 1.4, DEEP - .1, "OldStucco#9a9484")]
    lot = lambda x: jar(x, -3.5, FL, 1.0) + bush(x, -3.5, FL + .55, .9, "flower")  # noqa: E731
    return q + lot(-1.6) + lot(-.2) + pot(-4.4, -3.5, FL, 1.4) + bush(-4.9, -3.1, FL, 1)


def plinth(x0, x1, y0, y1, mat="OldStucco#a8a090", z=FL):
    return [B((x0 + x1) / 2, (y0 + y1) / 2, z - DEEP, x1 - x0, y1 - y0, DEEP - .02, mat), B((x0 + x1) / 2, (y0 + y1) / 2, z - .16, x1 - x0 + .12, y1 - y0 + .12, .16, K + "c4beb0")]


def lace(x0, x1, y, z, c="f2f0e8", h=.32, r=0):
    """White fretwork below the eaves: a board with scallops and holes."""
    L = x1 - x0
    n = max(2, round(L / .32))
    pts = [(0, h)] + [q for i in range(n) for q in ((L * i / n, .1), (L * (i + .5) / n, 0), (L * (i + .5) / n + .001, 0))] + [(L, .1), (L, h)]
    g = [N.geo.prism(pts[::-1], .03, 0, 1, W + c).nocol(), B(L / 2, 0, h - .03, L, .07, .07, W + c).nocol()]
    return at(g, x0, y, z, r)


def h14():
    c, k = P + "e6cc7c", W + "f0eee4"
    q = plinth(-5.6, 5.6, -4.2, 4.2) + block(0, .9, 10, 5.8, 2.9, FL, c, dict(trim=k, fr=k, sh="4f8a5a", door=("panel", "4f8a5a")), f=[w(-3.8, 1.1, 1.5), d(-1.1, 1.3, 2.3), w(1.3, 1.1, 1.5), w(3.7, 1.1, 1.5)], l=[w(-1.2, 1, 1.4), w(1.3, 1, 1.4)], r=[w(-1.2, 1, 1.4), w(1.3, 1, 1.4)], b=[d(1.1, 1.1), w(-2.4, 1, 1.4), w(3.4, 1, 1.4)], rooms=[(4, "live"), (3, "kitchen"), (3, "bed")], floor="Paving")
    q += [B(x, -3.8, FL, .16, .16, 2.75, k) for x in (-5, -2.9, -.2, 2.3, 5)] + rail(-5, -3.8, -2.9, -3.8, FL, "x", k) + rail(-.2, -3.8, 5, -3.8, FL, "x", k) + rail(-5, -3.8, -5, -2.1, FL, "x", k) + rail(5, -3.8, 5, -2.1, FL, "x", k) + lace(-5, 5, -3.8, FL + 2.4)
    q += hip(10, 7.6, 2.2, FL + 2.9, "RoofTile#4f7f5a", .8, y=0) + steps(-1.55, -4.2, 2.6, FL, z0=-1.9) + gangway(-1.1, 4.2, 13, W + "8a7a62")
    return q + jar(2.6, -3.2, FL, 1.) + pot(3.6, -3.9 + .6, FL, 1.4, "flower") + pot(-4.4, -3.2, FL, 1.4) + pot(-3.4, -3.3, FL, 1.) + pot(1.6, -3.3, FL, .7) + bush(5.2, 3, FL, 1.2)


def h15():
    c, k = W + "8a7f72", W + "75695a"
    q = piles(span(-4.6, 4.8, 1.9), (-3.4, -1, 1.4, 3), k) + deck(-4.8, 5, -3.6, 3.2, FL, k) + block(0, .7, 8.2, 4.6, 2.3, FL, c, dict(planks=True, trim=k, fr=k, sh="7a6e60", shut="plank", door=("plank", "8a6a4c")), f=[d(-2.6, 1), w(-.7, .9, 1.1, k="j"), d(1.6, 1), w(3, 1.1, .9, k="a")], l=[w(0, .9)], r=[w(0, .9)], b=[d(1, 1), w(-2, .9)], rooms=[(4, "home"), (4, "bed")])
    q += gable(8.2, 4.6, 1.3, FL + 2.3, "Corrugated#9a6048", .6, y=.7, wall_mat=c) + [plane((.2, -3.7, FL + 1.95), (5.2, -3.7, FL + 1.95), (5.2, -1.3, FL + 2.55), (.2, -1.3, FL + 2.55), "Corrugated#b0603c", .04), plane((-5.1, 2.8, FL + 1.8), (-5.1, -2.2, FL + 1.8), (-3.9, -2.2, FL + 2.3), (-3.9, 2.8, FL + 2.3), "Corrugated#8a5a48", .04)]
    q += nc([B(x, -3.4, FL, .1, .1, 2, k) for x in (.4, 2.6, 4.8)] + [B(-4.7, y, FL, .1, .1, 1.85, k) for y in (-2, 2.6)])
    q += deck(-7.2, -4.8, -3.6, -2.2, FL, k) + piles((-7, -5.6), (-3.5, -2.3), k, .16, .8) + rail(-7.2, -3.55, -4.9, -3.55, FL, "rope", k) + gangway(-1, 3.2, 13, k)
    return q + pot(-3.6, -2.3, FL, 1.3) + pot(.2, -2.6, FL, 1.7, "lime") + nc([N.geo.cylinder(.29, .9, 14, .02, 1, "Plastic#2f6fb0").move(1.0, -2.9, FL)]) + coop(2.2, -2.9, FL, .9) + basket(3.3, -2.8, FL, 1.2) + laundry(2.8, 4.6, -3.3, FL, ("a8c4c8", "d99a8c"), 1.75, False) + basket(4.6, -2.4, FL, .8)


def h16():
    k = W + "6a3226"
    S = (dict(trim=k, fr=k, sh="7a3a2a", door=("panel", "7a3a2a")), dict(trim=k, fr=k, sh="7a4232", door=("louver", "7a4232")))
    q, z2 = two(0, .6, 9.6, 6, (2.8, 2.6), FL, (P + "e2d8c0", W + "6a4232"), S, dict(f=[d(-3.1, 1.6, 2.2), d(0, 1.6, 2.2), d(3.1, 1.6, 2.2)], r=[w(-1, .9, k="j"), w(1.2, .9, k="j")], l=[w(0, .9, k="j")], b=[d(3.4, 1.1)]),
                dict(f=[d(-3.1, 1.2), w(-1.2, 1.1, 1.4, .5), d(1, 1.2), w(3.2, 1.1, 1.4, .5)], r=[w(-1.4, .9, k="j"), w(.8, .9, k="j")], l=[w(-1, .9), w(1.2, .9)], b=[w(-3.2, 1)]), rooms=([(5, "kitchen"), (5, "goods")], [(3.3, "bed"), (5.7, "live")]))
    q += deck(-5, 5, -4.2, 3.7, FL, W + "7f6a52") + piles(span(-4.8, 4.8, 2.4), (-4, -2, .8, 3.4), top=0) + nc([B(x, -4.1, FL - .4, .14, .14, 1, W + "6f5c48") for x in span(-4.9, 4.9, 2.45)]) + [B(0, .6, FL - DEEP, 9.6, 6, DEEP - .14, "OldStucco#a8a090")]
    q += deck(-4.8, 4.8, -3.7, -2.4, z2, k) + rail(-4.75, -3.65, 4.75, -3.65, z2, mat=k) + rail(-4.75, -3.65, -4.75, -2.4, z2, mat=k) + rail(4.75, -3.65, 4.75, -2.4, z2, mat=k) + [B(x, -3.6, z2, .13, .13, 2.5, k) for x in span(-4.7, 4.7, 2.35)]
    q += gable(9.6, 7.2, 2.1, z2 + 2.6, "RoofTile#c05a34", .6, y=0, wall_mat=W + "6a4232") + lace(-4.7, 4.7, -3.6, z2 + 2.2, "8a5a42", .26) + gangway(-3.4, 3.7, 13)
    return q + pot(4.3, -3.2, z2, 1.2, "flower") + pot(-4.3, -3.2, z2, 1.2, "flower") + jar(-4.3, -3.2, FL, 1.2) + basket(-1.7, -3.1, FL, 1.) + pot(4.4, -3.2, FL, 1.3)


def h17():
    F, c, k = 2.75, W + "a8cfb0", W + "e8ece0"
    q = nc([B(x, y, FL - DEEP, .32, .32, DEEP + F - FL, K + "b5b0a2") for x in (-2, 0, 2) for y in (-2.8, 0, 2.4)]) + deck(-2.4, 2.4, -3.4, 2.8, F, c) + block(0, .5, 4.6, 4.5, 2.4, F, c, dict(trim=k, fr=k, sh="86b896", door=("grid", "7fb08c")), f=[d(-.9, 1.0), w(1.0, .9)], r=[w(-1, .8, 1.2), w(.9, .8, 1.2)], l=[w(-1, .8, 1.2), w(.9, .8, 1.2)], b=[w(0)], rooms=[(1, "home")])
    q += rail(-2.35, -3.35, 1.1, -3.35, F, mat=k) + rail(-2.35, -3.35, -2.35, -1.75, F, mat=k) + [B(x, -3.3, F, .11, .11, 2.35, k) for x in (-2.3, 1.1, 2.3)] + gable(6.1, 4.6, 1.7, F + 2.4, "Corrugated#3f7f56", .55, y=-.3, turn=90, wall_mat=W + "bcdcc0", trim=k)
    q += stair(1.75, -3.4, 1.1, F, 0, k, True, FL) + deck(.4, 3.4, -7.6, -5.9, FL, W + "7f6a52") + piles((.6, 3.2), (-7.4,), top=.9) + deck(2.5, 3.9, -7.6, 4, FL, W + "7f6a52") + piles((2.7, 3.7), (-6, -3, 0, 3)) + gangway(3.2, 4, 13)
    q += deck(-2.4, 2.5, -3, 2.6, FL, W + "7f6a52")
    return q + lounge(-.6, .8, FL, 0) + pot(-2.1, -3.1, F, 1.1, "flower") + pot(2.9, -2.6, FL, 1.3) + pot(-1.6, 1.8, FL, 1)


def h18():
    k, c = W + "6a4a38", P + "ded4bc"
    S = (dict(trim=K + "c4beb0", fr=k, sh="6f8f80", door=("panel", "7a4a34")), dict(trim=k, fr=k, sh="7a5a48", door=("panel", "7a4a34")))
    q = plinth(-6.2, 6.2, -5.2, 4.4)
    a, z2 = two(-2.2, 1.2, 7.4, 5.6, (2.7, 2.5), FL, (c, W + "7a5644"), S, dict(f=[w(-2.6, .9), d(-.4, 1.4, 2.2), w(2, 1.2)], l=[w(0)], b=[d(2.4, 1.1)]), dict(f=[w(-2.3, 1.2, k="w"), w(.4, 1.2, k="j")], l=[w(-1), w(1)], r=[d(0, 1)], b=[w(-2.4, 1)]), rooms=([(1, "live")], [(1, "bed")]))
    b, _ = block(3.6, -.4, 4.2, 6.4, 2.7, FL, c, S[0], f=[w(.2, 1.1, k="w")], l=[d(1.7, 1.1)], r=[w(-1.5), w(1.5)], rooms=[(1, "kitchen")], ceil=None), 0
    q += a + b + it.slab(1.51, 5.69, -3.59, 2.79, FL + 2.7, .15) + block(3.6, -.4, 4.2, 6.4, 2.5, z2, W + "7a5644", S[1], f=[w(0, 1.3, k="w")], r=[w(-1.5), w(1.5)], b=[w(0)], l=[o(-1.6, 1, 2.1)], rooms=[(1, "bed")], floor=None)
    # upstairs the wing opens on the main house through a small landing
    R = "RoofTile#4f6f9a"
    q += gable(8.4, 5.6, 1.9, z2 + 2.5, R, .7, x=-1.7, y=1.2, wall_mat=W + "7a5644") + gable(6.4, 4.2, 1.75, z2 + 2.5, R, .7, x=3.6, y=-.4, turn=90, wall_mat=W + "7a5644")
    q += [plane((-2.9, -2.9, FL + 2.3), (1.4, -2.9, FL + 2.3), (1.4, -1.55, FL + 2.75), (-2.9, -1.55, FL + 2.75), "Corrugated#8f9aa0", .04)] + rail(-6, -5, -2.2, -5, FL, "stone", K + "cfc8b8") + rail(2.0, -5, 6, -5, FL, "stone", K + "cfc8b8") + rail(-6, -5, -6, -1.7, FL, "stone", K + "cfc8b8") + rail(6, -5, 6, -3.7, FL, "stone", K + "cfc8b8")
    q += steps(0, -5.2, 3, FL, round_=True, z0=-1.9, tread=.36) + gangway(-4.6, 4.4, 13, W + "8a7a62")
    return q + furniture(-.4, -3.4, FL, 90, "8a6a4c") + jar(1.2, -3.2, FL, .9) + pot(-2.6, -4.4, FL, 1.3) + banana(3.4, -4.4, FL, 2.4) + bush(-5.4, -3.2, FL, 1.8)


def h19():
    c, k = W + "2f5a94", W + "8a7a66"
    q = piles(span(-4.6, 4.6, 2.3), (-3.2, -.6, 1.6, 3), k) + deck(-4.9, 4.9, -3.5, 3.2, FL, k) + block(0, .7, 8.6, 4.8, 2.3, FL, c, dict(planks=True, trim=W + "b8a888", fr=W + "b8a888", sh="3a6aa8", shut="plank", door=("plank", "8a6a4c")), f=[w(-2.6, 1.3, k="a"), d(.3, 1.2), w(2.5, 1.1, sh="3a6aa8", k="u")], r=[w(0, 1, k="a")], l=[w(0, 1)], b=[d(1.6, 1), w(-1.8, 1)], rooms=[(5, "home"), (4, "bed")])
    q += [plane((-5.1, -3.3, FL + 2.05), (5.1, -3.3, FL + 2.05), (5.1, 3.4, FL + 3.5), (-5.1, 3.4, FL + 3.5), "Corrugated#a8b0b4", .05)] + nc([N.geo.prism([(-1.7, FL + 2.3), (3.1, FL + 2.3), (3.1, FL + 3.35), (-1.7, FL + 2.38)], .1, 0, 1, c).rot("Z", 90).move(s * 4.24, 0, 0) for s in (-1, 1)] + [B(0, 3.04, FL + 2.3, 8.6, .1, 1.05, c)])
    q += nc([B(x, -3.2, FL, .11, .11, 2.0, k) for x in span(-1.6, 4.7, 2.1)]) + gangway(-1.6, 3.2, 13, k)
    return q + canoe(1.6, -4.4, -1.55, 4.8) + net(3.9, -3.0, FL, 1.5, 1.7) + coop(-3.6, -2.6, FL, 1.1) + coop(-1.2, -2.5, FL, .9) + basket(-.9, -3.0, FL, 1.1) + basket(2.1, -2.6, FL, 1.1) + bush(-4.7, -2.6, FL, 1.5, "flower")


def arcade(L, H, t, mat, n, z, y, w_=1.7, h=2.55, x=0, trim=None):
    """Row of arches along X."""
    a = L / n
    return at(wall(L, H, t, [("A", -L / 2 + a * (i + .5), 0, w_, h) for i in range(n)], mat, dict(trim=trim or mat, fr=mat, sh="8a5a34", door=("panel", "7a4a2a"))) + nc([B(a * i, 0, 0, .34, t + .1, H, trim or mat) for i in range(1, n)] + [B(a * i, 0, h - w_ / 2 - .08, .46, t + .16, .1, trim or mat) for i in range(1, n)]), x - L / 2, y, z)


def h20():
    c, k = P + "dba894", P + "eed8c8"
    S = (dict(trim=k, fr=W + "6f9a7c", sh="6f9a7c", door=("panel", "4a4038"), t=.2),) * 2
    q = plinth(-7, 7, -5.6, 5.2)
    a, z2 = two(0, 1.2, 12.4, 7.2, (3.1, 2.9), FL, (c, c), S, dict(f=[d(0, 1.5, 2.3, frame=1), w(-2.4, 1.1, 1.5), w(2.4, 1.1, 1.5), w(-4.9, 1.1, 1.5), w(4.9, 1.1, 1.5)], l=[w(-2, 1, 1.5), w(1.4, 1, 1.5)], r=[w(-2, 1, 1.5), w(1.4, 1, 1.5)], b=[d(3.6, 1.1)]),
                dict(f=[w(-4.9, 1.1, 1.5), w(-2.4, 1.1, 1.5), d(0, 1.2), w(2.4, 1.1, 1.5), w(4.9, 1.1, 1.5)], l=[w(-2, 1, 1.5), w(1.4, 1, 1.5)], r=[w(-2, 1, 1.5), w(1.4, 1, 1.5)], b=[w(-4, 1, 1.4)]), rooms=([(3, "kitchen"), (4, "live"), (4, "home")], [(3, "bed"), (3, "bed"), (4, "live")]))
    q += a + arcade(12.4, 3.1, .28, c, 5, FL, -4.1, 1.6, 2.6, trim=k) + it.slab(-6.2, 6.2, -4.25, -2.4, z2 - .15, .15, "Paving")
    q += block(0, -3.35, 7.2, 1.9, 2.9, z2, c, S[0], f=[w(-2.4, 1.1, 1.5), w(0, 1.1, 1.5), w(2.4, 1.1, 1.5)], rooms=[(1, "none")], floor=None, walls="flr")
    q += [plane((s * 4.9 - 1.35, -4.9, z2 + 2.55), (s * 4.9 + 1.9 - .55, -4.9, z2 + 2.55), (s * 4.9 + 1.35, -2.2, z2 + 3.2), (s * 4.9 - 1.35, -2.2, z2 + 3.2), "RoofTile#c26238", .1) for s in (-1, 1)] + [g for s in (-1, 1) for g in rail(s * 3.65, -4.1, s * 6.15, -4.1, z2, "stone", k) + rail(s * 6.15, -4.1, s * 6.15, -2.4, z2, "stone", k)]
    q += hip(12.4, 7.2, 2.4, z2 + 2.9, "RoofTile#c26238", .75, y=1.2) + hip(7.2, 3.6, 1.5, z2 + 2.9, "RoofTile#c26238", .6, y=-2.6) + nc([B(0, -4.28, z2 - .2, 12.5, .1, .14, k), B(0, -4.32, z2 + 2.72, 7.3, .1, .18, k)])
    q += [g for s in (-1, 1) for g in rail(s * 2.1, -5.4, s * 6.8, -5.4, FL, "stone", k) + rail(s * 6.8, -5.4, s * 6.8, -.4, FL, "stone", k)] + steps(0, -5.6, 3.6, FL, z0=-1.9, tread=.36) + gangway(-3.6, 5.2, 13, W + "8a7a62")
    return q + pot(-3.4, -5, FL, 1.2) + pot(3.4, -5, FL, 1.1) + bush(6.3, -4.6, FL, 1.5, "flower") + bush(-6.3, -4.6, FL, 1.8)


# ---------------------------------------------------------------- 21-30: in the country

def h21():
    F, c, k = .9, "Straw#a8906a", W + "8a7048"
    q = posts((-2.2, 0, 2.2), (-1.8, 0, 1.8), F, k, .15, None) + deck(-2.4, 2.4, -2.9, 2, F, k) + block(0, .3, 4.4, 3.4, 2.1, F, c, dict(trim=k, fr=k, sh="a88a55", shut="plank", door=("bamboo", "a88a55"), t=.1), f=[d(.7, 1.0), w(-1.1, 1.2, 1.1, .6, bare=1)], r=[w(0, .9, .9)], l=[w(0, .9, .9)], b=[w(0, 1, .9)], rooms=[(1, "hut")], ceil="Straw#a8906a")
    q += thatch(4.4, 3.4, 2.0, F + 2.1, .7, y=.3, wall_mat=c, mat="Straw#8a7046") + [plane((-2.9, -3.1, F + 1.75), (2.9, -3.1, F + 1.75), (2.9, -1.2, F + 2.3), (-2.9, -1.2, F + 2.3), "Straw#8a7046", .16)] + [B(x, -2.8, F, .11, .11, 1.8, k) for x in (-2.3, 2.3)]
    q += nc([at(shutter(2.2, 1.0, "c79a50", "plank"), -2.2, -2.88, F + .8)]) + stair(.6, -2.9, 1.2, F, mat=k, rails=False)
    return q + nc([N.geo.cylinder(.36, .05, 14, 0, 1, "Straw#c9a862").rot("Y", 90).move(2.22, .9, F + 1.4)]) + haystack(4.1, .2) + banana(-3.4, 1.2, 0, 2.9) + coop(-2.6, -3.3, 0, 1.2) + basket(1.7, -2.4, F, 1.1)


def h22():
    c, k = P + "e6e0d2", W + "5a3e2e"
    S = (dict(trim=k, fr=W + "3a3430", sh="8a4a2a", door=("panel", "6a3a24")), dict(trim=k, fr=k, sh="b0683a", door=("panel", "6a3a24"), shut="panel", planks=True))
    q, z2 = two(0, .9, 9.4, 6, (2.7, 2.4), .3, (c, k), S, dict(f=[w(-2.9, 1.3, 1.2, k="j"), d(-.4, 1.2), w(2.3, 1.6, 1.2, k="j")], r=[w(-1.2, .9, 1.2, k="j"), w(1.2, .9, 1.2, k="j")], l=[w(0, 1, 1.2, k="j")], b=[d(3, 1)]), dict(f=[w(-3, 1.2, .95), w(0, 1.3, .95), w(3, 1.2, .95)], r=[w(-1, 1, .95), w(1.2, 1, .95)], l=[w(0, 1, .95)], b=[w(-3, 1, .95)]), rooms=([(4, "kitchen"), (5, "home")], [(4, "bed"), (5, "bed")]))
    q += [B(0, 0, 0, 10, 8.8, .3, K + "c4beb2")] + [B(x, -4.1, .3, .24, .24, 2.35, P + "d8d4c8") for x in span(-4.7, 4.7, 3.1)] + [plane((-5.3, -4.7, 2.55), (5.3, -4.7, 2.55), (5.3, -2.0, 3.2), (-5.3, -2.0, 3.2), "Corrugated#b03a34", .05)]
    q += hip(9.4, 6, 1.7, z2 + 2.4, "Corrugated#b03a34", .8, y=.9) + at(it.table(1.2, .5, .5), -2.9, -2.7, .3)
    return q + pot(-2.1, -3.7, .3, 1.) + pot(1.2, -3.7, .3, 1.) + jar(3.0, -3.7, .3, .7) + nc([N.geo.cylinder(.31, .95, 14, .02, 1, "Plastic#2566ac").move(4.0, -3.4, .3)]) + pot(4.6, -4.6, 0, 1.1) + bush(-5.4, -3.4, 0, 1.1) + bush(5.6, 1, 0, 1.2)


def h23():
    c, k = P + "bfdcae", W + "6a3a26"
    q = [B(0, 0, 0, 8.6, 8.6, .35, K + "b8b4aa")] + block(0, 1.2, 8, 5.8, 2.7, .35, c, dict(trim=P + "d8e8cc", fr=k, sh="6a3a26", door=("panel", "5a3020")), f=[w(-2.0, 2.4, 1.3, n=4), d(1.0, 1.1), w(2.9, 1, 1.3)], r=[w(-1.2, 1, 1.2, k="j"), w(1.2, 1, 1.2, k="j")], l=[w(-1, 1, 1.2), w(1.3, 1, 1.2)], b=[d(-1.8, 1), w(2, 1, 1)], rooms=[(5, "home"), (4, "bed")], floor="Paving")
    R = "RoofTile#2450b8"
    q += gable(8, 5.8, 1.7, 3.05, R, .7, y=1.2, wall_mat=c) + gable(4.4, 6.6, 1.55, 2.85, R, .5, x=-.7, y=-2.0, turn=90, wall_mat=c, trim=k) + [B(x, -3.9, .35, .3, .3, 2.5, c) for x in (-3.7, 2.3)] + [B(-.7, -3.9, 2.45, 6.3, .3, .4, c)]
    q += rail(-3.6, -3.95, .4, -3.95, .35, "stone", P + "eef2e4", .8) + rail(-3.75, -3.9, -3.75, -1.7, .35, "stone", P + "eef2e4", .8) + steps(1.35, -4.3, 1.8, .35, mat="Paving") + at(screen(0, 0, 5.0, .3, .1, P + "eef2e4", .16), -.9, -1.86, 2.55)[:0]
    q += [B(5.9, .4, 0, 3.2, 7, .08, K + "c4beb2")] + [B(7.3, y, .08, .12, .12, 2.2, "Steel#8d9296") for y in (-2.8, 3.6)] + [plane((4.0, -3.4, 2.75), (7.7, -3.4, 2.3), (7.7, 4, 2.3), (4.0, 4, 2.75), "Corrugated#a8b0b4", .04)]
    return q + pot(-3.9, -4.7, 0, 1.4) + pot(-2.8, -4.7, 0, .9) + pot(-2.0, -4.7, 0, .9) + pot(2.9, -4.7, 0, 1.6, "red") + pot(3.6, -4.4, 0, 1.) + bush(-5, -2, 0, 1.2)


def h24():
    F, c, k, r_ = 2.3, W + "9a958c", W + "5f544a", W + "8a3a34"
    q = posts((-.8, 1.4, 3.6), (-2.2, 0, 2.2), F, k, .22) + posts((-4.8, -2.6), (-2.2, 0, 2.2), F, k, .15) + block(1.4, 0, 5, 4.9, 2.4, F, c, dict(planks=True, trim=W + "8a857a", fr=W + "8a857a", sh="a8a398", shut="plank", door=("plank", "857c70")), f=[d(-1.2, 1.1), w(1.2)], r=[w(-1.1, .9, 1.2), w(1, .9, 1.2)], l=[d(-.4, 1)], b=[w(0)], rooms=[(1, "home")])
    q += deck(-5, -1.1, -2.4, 2.4, F, r_) + rail(-4.95, -2.35, -1.2, -2.35, F, mat=r_) + rail(-4.95, -2.35, -4.95, 2.35, F, mat=r_) + rail(-4.95, 2.35, -1.2, 2.35, F, mat=r_) + [B(x, y, F, .13, .13, 1.85, r_) for x in (-4.9, -3) for y in (-2.3, 2.3)]
    q += deck(-1.1, 1.1, -3.4, -2.45, F, k) + stair(-.6, -3.4, 1.1, F, mat=k) + rail(0, -3.35, 1.05, -3.35, F, mat=k) + rail(1.05, -3.35, 1.05, -2.45, F, mat=k) + rail(-1.1, -3.35, -1.1, -2.45, F, mat=k)[:0]
    q += gable(5, 4.9, 1.8, F + 2.4, "Corrugated#a86a4c", .65, x=1.4, wall_mat=c, trim=k) + [plane((-5.4, -2.8, F + 1.85), (-.9, -2.8, F + 1.85), (-.9, 0, F + 2.5), (-5.4, 0, F + 2.5), "Corrugated#b06a4a", .04), plane((-.9, 2.8, F + 1.85), (-5.4, 2.8, F + 1.85), (-5.4, 0, F + 2.5), (-.9, 0, F + 2.5), "Corrugated#b06a4a", .04)]
    return q + bales(2.4, -.6) + bales(2.4, .4) + jar(-3.6, -1.6, 0, 1.2) + nc([N.geo.cylinder(.22, .3, 12, 0, 1, "Steel").move(-2.7, -1.8, 0)]) + banana(5, 1.2, 0, 2.7) + bush(-5.2, 1, 0, 1.2)


def walking_tractor(x, y, z=0, r=0):
    o_ = [B(0, 0, .55, .5, .9, .35, M + "c23a2c", .03), B(0, -.55, .5, .4, .35, .45, M + "c23a2c", .03), *[N.geo.sweep([(s * .2, .35, .8), (s * .28, 1.2, 1.0), (s * .32, 1.9, 1.05)], .025, 6, "Steel") for s in (-1, 1)], N.geo.cylinder(.03, .4, 6, 0, 1, "Steel").move(.15, -.4, .9)]
    for s in (-1, 1):
        o_ += [N.geo.pipe(.42, .24, .2, 18, 0, "Rubber").rot("Y", 90).move(s * .45 - .1, .05, .42), N.geo.cylinder(.24, .1, 12, 0, 1, M + "d8a83a").rot("Y", 90).move(s * .45 - .05, .05, .42)]
        o_ += [N.geo.pipe(.2, .1, .1, 12, 0, "Rubber").rot("Y", 90).move(s * .25 - .05, -.75, .2)]
    return at(nc(o_), x, y, z, r)


def h25():
    c, k = W + "6fa0b8", W + "8a7c6a"
    F = .5
    q = posts(span(-2, 5.6, 1.9), (-1.8, 0, 2.2), F, k, .16) + block(1.8, .2, 8, 4.6, 2.4, F, c, dict(trim=W + "a89c88", fr=W + "8a7c6a", sh="b0b4b0", door=("plank", "8a4a2c")), f=[w(-2.6, 1.3, 1.1, vent=1), d(-.4, 1), w(1.4, 1.2, 1.1, vent=1), w(3.1, 1, 1.1, vent=1)], r=[w(0, 1)], b=[w(-2.6), d(0, 1), w(2.4)], rooms=[(4, "home"), (3, "bed")]) + stair(1.4, -2.1, 1.1, F, mat=k, rails=False) + stair(1.8, 2.5, 1.1, F, 180, mat=k, rails=False)
    R = "Corrugated#a8aeb0"
    q += [plane((-6, -2.9, 2.83), (6.4, -2.9, 2.83), (6.4, 3.2, 4.28), (-6, 3.2, 4.28), R, .05)] + nc([N.geo.prism([(-2.1, F + 2.4), (2.5, F + 2.4), (2.5, 3.96), (-2.1, 2.92)], .1, 0, 1, c).rot("Z", 90).move(x, 0, 0) for x in (-2.14, 5.74)] + [B(1.8, 2.45, F + 2.4, 8, .1, 1.0, c)])
    q += posts((-5.8, -4, -2.4), (-2.6, 2.8), 2.7, k, .14, None, top=0) + [plane((-6.6, 2.9, 2.2), (-6.6, -2.8, 2.2), (-5.6, -2.8, 2.65), (-5.6, 2.9, 2.65), R, .04)] + [B(-4.1, .1, 0, 3.8, 5.6, .06, "Soil")]
    return q + walking_tractor(-4.4, -1.4, .06, 20) + laundry(-1.7, .9, -2.9, 0, ("d8a89c", "f0ece4", "8a3440")) + jar(3.6, -3, 0, 1.2) + nc([N.geo.cylinder(.22, .3, 12, 0, 1, "Steel").move(4.4, -3, 0), N.geo.cylinder(.3, .04, 14, 0, 1, "Straw#c9a862").rot("Y", 90).move(-2.24, .4, 1.8)]) + pot(5.2, -3, 0, 1.) + pot(6, -2.7, 0, 1.2) + pot(-.5, -3.3, 0, .8) + bush(6.6, .6, 0, 1.4)


def h26():
    F, c, k = .85, W + "e8cc7a", W + "f2f0e6"
    q = posts(span(-4.4, 4.4, 2.2), (-3.6, -1, 1, 3.4), F, K + "c4c0b4", .28, None) + block(0, .9, 9, 5.6, 2.7, F, c, dict(trim=k, fr=k, sh="f2ecd8", door=("grid", "e8dcc0")), f=[w(-2.8, 1.2, 1.3), d(-.7, 1.2, 2.2), w(2.6, 1.4, 1.3, vent=1)], r=[w(-1.2, 1, 1.3, vent=1), w(1.2, 1, 1.3, vent=1)], l=[w(-1, 1, 1.3), w(1.2, 1, 1.3)], b=[w(-2), w(2)], rooms=[(5, "live"), (4, "bed")])
    q += deck(-4.5, 4.5, -4, -1.9, F, W + "a88a66") + rail(-4.45, -3.95, -2.2, -3.95, F, "x", k) + rail(-.4, -3.95, 4.45, -3.95, F, "x", k) + rail(-4.45, -3.95, -4.45, -1.9, F, "x", k) + rail(4.45, -3.95, 4.45, -1.9, F, "x", k) + [B(x, -3.9, F, .13, .13, 2.6, k) for x in (-4.4, -2.2, -.4, 2, 4.4)] + lace(-4.4, 4.4, -3.9, F + 2.3)
    q += steps(-1.3, -4, 1.7, F) + rail(-2.2, -4, -2.2, -5.2, .25, "x", k, .8) + rail(-.4, -4, -.4, -5.2, .25, "x", k, .8) + hip(9, 7.6, 2.3, F + 2.7, "RoofTile#4f6652", .8, y=-.1) + gable(4.2, 3, 1.15, F + 2.95, "RoofTile#4f6652", .5, x=-1.3, y=-2.4, turn=90, wall_mat=c, trim=k, vent="d8c48a")
    return q + furniture(1.2, -3, F, 0, "8a5a34") + tree(-4.2, -4.8, 0, 1.6, .8, "x") + bush(-4.2, -4.8, .9, 1.7, "flower") + pot(-3.2, -4.8, 0, 1.) + pot(1.2, -4.7, 0, 1.5) + pot(2.2, -4.6, 0, .8) + bush(5.4, -1, 0, 1.4)


def h27():
    c, k, m = W + "857a6c", W + "75695a", "BrickNew#b86a48"
    S = (dict(trim=K + "a8a296", fr=k, sh="9a8a74", door=("plank", "6f5a42")), dict(trim=k, fr=k, sh="4f9a84", door=("louver", "4f9a84"), planks=True))
    q, z2 = two(.8, .6, 6.8, 5.6, (2.7, 2.4), .15, (m, c), S, dict(f=[d(-.6, 1.5, 2.2), w(2.2, 1)], r=[w(-.6, 1.1, 1.2, k="j")], l=[d(.2, 1)], b=[w(-1.8, 1)]), dict(f=[d(-1.2, 1.3, 2.1), w(1.8, 1.1)], r=[w(-.6, 1.2, 1.2)], b=[w(-2, .9)], l=[w(0, .9)]), rooms=([(1, "home")], [(1, "bed")]))
    q += [B(0, 0, 0, 10.6, 8.2, .15, "Soil")] + deck(-2.6, 4.2, -3.9, -2.2, z2, k) + rail(-2.55, -3.85, 4.15, -3.85, z2, mat=k) + rail(-2.55, -3.85, -2.55, -2.2, z2, mat=k) + rail(4.15, -3.85, 4.15, -2.2, z2, mat=k) + [B(x, -3.8, .15, .22, .22, z2 - .27, K + "b0aa9c") for x in (-2.4, .8, 4)] + [B(x, -3.8, z2, .12, .12, 2.3, k) for x in (-2.4, .8, 4)]
    R = "Corrugated#a8644a"
    q += gable(6.8, 7.2, 1.7, z2 + 2.4, R, .5, x=.8, y=-.2, wall_mat=c, trim=k)
    q += block(-4.2, .8, 3.2, 4.6, 2.3, .15, m, S[0], f=[d(.4, 1)], l=[w(0, .8, 1, k="j")], rooms=[(1, "kitchen")]) + [plane((-6.2, -1.9, 2.3), (-2.6, -1.9, 2.3), (-2.6, 3.4, 3.6), (-6.2, 3.4, 3.6), R, .05), plane((-6.2, -3.4, 2.05), (-2.7, -3.4, 2.05), (-2.7, -1.5, 2.6), (-6.2, -1.5, 2.6), "Corrugated#9aa4a8", .04)] + nc([B(-6, -3.2, .15, .1, .1, 1.9, k), B(-4.2, 3.06, 2.45, 3.2, .1, 1.0, m)])
    return q + jar(-3.2, -2.6, .15, 1.4) + at(it.table(1.3, .6, .7), 3, -2.9, .15) + nc([N.geo.cylinder(.3, .04, 14, 0, 1, "Straw#c9a862").rot("X", 90).move(x, -2.26, 1.9) for x in (3.9, 1.35)]) + basket(-1.7, -2.8, .15, 1.2) + bush(5, .6, 0, 1.6) + pot(4.8, -2.8, 0, 1.1) + bush(-6, -1.2, 0, .8)


def h28():
    c, k, R = P + "e4cc9c", W + "5a3424", "Corrugated#4a5058"
    q = [B(-2.2, .4, 0, 6.6, 7.4, .3, K + "b8b4aa"), B(3.6, -.2, 0, 5.4, 6.2, .55, K + "a8a49a")] + block(-2.2, .4, 6, 6.8, 2.8, .3, c, dict(trim=k, fr=k, sh="4a4640", door=("glass", "4a2c20")), f=[w(-1.7, 1.7, 1.9, .6, k="w", n=3), w(2.2, .9, 1.6, .7, k="j")], l=[w(-1.4, 1, .6, 1.6, k="w"), w(1.6, 1, 1.2, k="w")], b=[w(0, 1.6, 1.2, k="w")], r=[d(-1.4, 1.1)], rooms=[(1, "live")])
    q += block(2.4, 1.6, 3.2, 3.8, 2.6, .55, c, dict(trim=k, fr=k, sh="4a4640", door=("glass", "4a2c20")), f=[d(-.5, 1.5, 2.2)], r=[w(0, 1.4, 1.2, k="w")], b=[w(0, 1, 1, k="w")], rooms=[(1, "bed")])
    q += [B(-.3 + .16 * i, -3.12, .4, .07, .12, 2.6, W + "7a4a34").nocol() for i in range(9)] + [plane((-5.7, 4.5, 3.05), (-5.7, -3.9, 3.05), (1.3, -3.9, 5.0), (1.3, 4.5, 5.0), R, .1), plane((6.7, -3.5, 4.2), (6.7, 4, 4.2), (.7, 4, 3.05), (.7, -3.5, 3.05), R, .1)]
    q += nc([N.geo.prism([(-5.2, 3.1), (.8, 3.1), (.8, 4.72), (-5.2, 3.13)], .12, 0, 1, c).move(0, y, 0) for y in (-2.93, 3.73)] + [B(.73, .4, 3.1, .12, 6.8, 1.6, c)]) + [B(.8, .4, 3.75, .06, 5.6, .8, "Window*").nocol()] + nc([N.fit_uv(B(-.7, -3.02, 3.72, 2.3, .04, .5, "Window*"))])
    q += [B(6.1, y, .55, .2, .2, 3.4, W + "c09a68") for y in (-2.9, 2.7)] + rail(6.1, -2.9, 6.1, 2.7, .55, "bars", "Steel#3a3f44") + nc([B(6.1, -.1, .55 + 2.2 + .2 * i, .06, 5.4, .1, k) for i in range(5)]) + steps(2.0, -3.3, 2.6, .55, mat=K + "a8a49a") + rail(3.6, -3.2, 6.1, -3.2, .55, "bars", "Steel#3a3f44")
    return q + furniture(4.6, -1.9, .55, 90, "8a5a3a") + furniture(5.0, .2, .55, 0, "8a5a3a") + pot(-4.9, -3.9, 0, 1.6) + pot(-3.8, -3.8, 0, .9) + pot(-3.1, -3.9, 0, 1.) + bush(-1.7, -4, .1, 1.1) + bush(-.8, -4, .1, 1.) + pot(3.8, -3.9, 0, 1.) + pot(4.6, -4, 0, 1.1) + bush(7, .4, 0, 1.4)


def h29():
    F, c, k = 1.1, W + "7a6a5c", W + "8a745c"
    q = posts(span(-4.4, 3.0, 1.85), (-3.6, -1.4, 1, 3.2), F, k, .24) + block(-.6, .9, 7.6, 4.8, 3, F, c, dict(planks=True, trim=W + "6a5a4c", fr=W + "6a5a4c", sh="a07a50", shut="plank", door=("plank", "a07a50")), f=[d(0, 2.2, 2.4)], l=[w(0, .9, .8, 1.4)], b=[w(-2, .9, .8, 1.4), w(2, .9, .8, 1.4)], r=[d(.6, 1)], rooms=[(1, "barn")], ceil=None)
    q += deck(-4.6, 3.4, -3.8, -1.5, F, k) + rail(-4.55, -3.75, -1.5, -3.75, F, "bars", k) + rail(.3, -3.75, 3.35, -3.75, F, "bars", k) + rail(-4.55, -3.75, -4.55, -1.5, F, "bars", k) + stair(-.6, -3.8, 1.5, F, mat=k, rails=False)
    q += gable(7.6, 4.8, 2.9, F + 3, "RoofTile#8a5a3c", .85, x=-.6, y=.9, wall_mat=c, trim=k)
    q += posts((3.6, 5.6), (-.8, 1, 2.6), F, k, .2) + block(4.6, 1.1, 2.8, 4, 1.95, F, c, dict(planks=True, trim=k, fr=k), rooms=[(1, "barn")], l=[d(-.4, 1, 1.85)], ceil=None) + [plane((6.6, -1.4, F + 1.75), (6.6, 3.6, F + 1.75), (3.0, 3.6, F + 2.85), (3.0, -1.4, F + 2.85), "Corrugated#8a5a42", .05)]
    return q + coop(-3.0, -3, F, 1.2) + basket(3.9, -1.8, 0, 1.4) + basket(4.7, -1.7, 0, 1.2) + bush(-5, .4, 0, 1.1) + bush(6.4, -.6, 0, .9)


def h30():
    c, k, b = P + "ece0c0", W + "7a4a2a", P + "d8876a"
    S = (dict(trim=P + "f2ead6", fr=k, sh="7a4a2a", door=("grid", "7a4a2a"), t=.18),) * 2
    q = [B(0, .2, 0, 11.6, 10, .4, K + "c4beb2")]
    a, z2 = two(0, 1.2, 10.6, 7, (2.9, 2.8), .4, (c, c), S, dict(f=[w(-2.9, 2.2, 1.4, k="w", n=4), w(.1, 1.2, 1.4, k="w"), d(3.0, 1.6, 2.3, frame=1)], l=[w(-1.5, 1.2, k="w"), w(1.5, 1.2, k="w")], r=[w(-1.5, 1.2, k="w"), w(1.5, 1.2, k="w")], b=[d(3.4, 1), w(-1, 1, .7, 1.3, k="w")]),
                dict(f=[d(-2.9, 2.0, 2.2, door=("glass", "7a4a2a")), w(.1, 1.2, 1.4, k="w"), d(3.0, 1.6, 2.2, door=("glass", "7a4a2a"))], l=[w(-1.5, 1.2, k="w"), w(1.5, 1.2, k="w")], r=[w(-1.5, 1.2, k="w"), w(1.5, 1.2, k="w")], b=[w(-3.6, 1.2, k="w")]), rooms=([(5, "live"), (6, "kitchen")], [(5, "bed"), (6, "live")]))
    q += a + nc([B(0, -2.33, .4, 10.7, .08, .8, b), B(0, -2.34, z2 - .3, 10.7, .1, .3, b)])
    # round balcony on the left, portico with an arch on the right
    q += [B(-2.9, -3.0, z2 - .15, 4.2, 1.5, .15, "Paving")] + [N.geo.cylinder(2.1, .35, 26, 0, 1, b).scale(1, .45, 1).move(-2.9, -3.55, z2 - .36).nocol()]
    n = 9
    arc = [(-2.9 - 2.1 * __import__("math").cos(__import__("math").pi * i / n), -3.5 - .95 * __import__("math").sin(__import__("math").pi * i / n)) for i in range(n + 1)]
    q += [B(-2.9, -3.7, z2 - .13, 3.4, .8, .13, "Paving")] + [g for u, v in zip(arc, arc[1:]) for g in rail(*u, *v, z2, "stone", P + "f4ecda", .85)] + rail(-5, -3.5, -5, -2.3, z2, "stone", P + "f4ecda") + rail(-.8, -3.5, -.8, -2.3, z2, "stone", P + "f4ecda")
    q += [B(x, -4.3, .4, .42, .42, z2 + 2.1, c) for x in (1.5, 4.7)] + nc([B(x, -4.3, .4, .5, .5, .9, b) for x in (1.5, 4.7)]) + at(wall(3.6, .9, .36, [("A", 0, -.0, 2.6, .62, dict(rise=.6))], c, {**S[0]}), 1.3, -4.3, z2 + 2.0) + [B(3.1, -3.35, z2 - .15, 3.4, 2.1, .15, "Paving")] + rail(1.6, -4.25, 4.6, -4.25, z2, "iron", W + "7a4a2a") + rail(4.7, -4.2, 4.7, -2.3, z2, "iron", W + "7a4a2a") + rail(1.5, -4.2, 1.5, -2.3, z2, "iron", W + "7a4a2a")
    R = "RoofTile#d0602a"
    q += hip(10.6, 7, 2.2, z2 + 2.8, R, .8, y=1.2) + hip(4.4, 4, 1.3, z2 + 2.8, R, .7, x=-2.9, y=-2) + hip(4.0, 3.4, 1.2, z2 + 2.9, R, .6, x=3.1, y=-3) + steps(3.1, -4.8, 3.2, .4)
    q += [g for x in (1.5, 4.7, -.9) for g in lampo(x, -4.6 if x > 0 else -2.45, 2.3)]
    return q + tree(-5.4, -3.6, 0, 1.6, .7, "x") + bush(-5.4, -3.6, .9, 1.9) + bush(-3.8, -4.6, 0, 1.1) + bush(-2.7, -4.6, 0, 1., "flower") + bush(-1.7, -4.6, 0, 1., "flower") + tree(-.2, -4.4, 0, 1.3, .5, "x") + bush(-.2, -4.4, .6, 1.7) + pot(1.0, -5, 0, 1.2) + bush(5.8, -4, 0, 1.5) + bush(5.6, -4.8, 0, 1.)


# ---------------------------------------------------------------- 31-40: the old town

def h31():
    k, c = W + "5a3624", W + "7f4f30"
    S = (dict(trim=k, fr=k, sh="7a4a2e", door=("gate", "7a4a30")), dict(trim=k, fr=k, sh="6f4228", door=("panel", "6a3a24")))
    q, z2 = two(0, .5, 11, 7, (2.9, 2.4), .16, (c, c), S, dict(f=[d(x, 2.35, 2.5) for x in (-3.95, -1.3, 1.35, 4.0)], l=[d(1.4, 1, door=("panel", "6f4228")), w(-1.4, .9)], r=[w(0, .9)], b=[d(4, 1, door=("panel", "6f4228"))]), dict(f=[w(x, 1.15, 1.2) for x in (-4, -1.4, 1.4, 4)], l=[w(-1.5, 1, 1.2), w(1.5, 1, 1.2)], r=[w(-1.5, 1, 1.2), w(1.5, 1, 1.2)], b=[w(-3.8, 1)]), rooms=([(5, "goods"), (6, "food")], [(5, "bed"), (6, "home")]))
    q += [B(0, 0, 0, 11.6, 8.8, .16, "Paving")] + gable(11, 7, 2.3, z2 + 2.4, "Corrugated#9a5644", .6, y=.5, wall_mat=c, trim=k) + [plane((-6.6, 4.2, 2.35), (-6.6, -3.2, 2.35), (-5.4, -3.2, 2.95), (-5.4, 4.2, 2.95), "Corrugated#8a5040", .04)]
    n = 22
    q += [plane((-5.4 + 10.8 * i / n, -4.4, 2.35), (-5.4 + 10.8 * (i + 1) / n, -4.4, 2.35), (-5.4 + 10.8 * (i + 1) / n, -3, 2.95), (-5.4 + 10.8 * i / n, -3, 2.95), "Fabric#" + ("c86a54", "e8dcc0", "7fa08c", "e8dcc0")[i % 4], .03) for i in range(n)] + nc([B(-5.4 + 10.8 * (i + .5) / n, -4.4, 2.14, 10.8 / n, .02, .22, "Fabric#" + ("c86a54", "e8dcc0", "7fa08c", "e8dcc0")[i % 4]) for i in range(n)])
    return q + basket(-5.2, -3.6, .16, 1.4) + basket(-4.4, -3.7, .16, 1.2) + basket(2.7, -3.7, .16, 1.) + coop(3.6, -3.7, .16, .8) + pot(5, -3.7, .16, 1.5)


def h32():
    c, k, g = P + "e8dcc0", P + "f0e8d4", "3f7a50"
    S = (dict(trim=k, fr=W + g, sh=g, door=("fold", g), t=.2), dict(trim=k, fr=W + g, sh=g, door=("louver", g), t=.2))
    q, z2 = two(0, .6, 6, 9, (3.1, 2.9), .16, (c, c), S, dict(f=[d(0, 4.4, 2.6)], r=[w(1.5, .9, .5, 2.2, k="j")], b=[d(2.1, 1, door=("panel", g))]), dict(f=[w(-1.7, 1.1, 1.5, .6), d(0, 1.1, 2.2), w(1.7, 1.1, 1.5, .6)], r=[w(-2.4, 1.1, 1.3, k="j", vent=1), w(1.2, .9, k="j")], b=[w(-1.6, 1)]), rooms=([(1, "goods")], [(1, "home")]))
    q += [B(0, 0, 0, 6.6, 11, .16, "Paving"), B(0, -4.4, z2 - .15, 5.6, 1.2, .15, "Concrete#d8ccb0")] + rail(-2.75, -4.95, 2.75, -4.95, z2, "bars", P + "f0e8d4", .8) + rail(-2.75, -4.95, -2.75, -3.9, z2, "bars", P + "f0e8d4", .8) + rail(2.75, -4.95, 2.75, -3.9, z2, "bars", P + "f0e8d4", .8)
    z = z2 + 2.9
    q += [B(0, .6, z, 6, 9, .16, "Concrete"), *[B(s * 2.9, .6, z + .16, .2, 9, .55, c) for s in (-1, 1)], B(0, 5, z + .16, 5.8, .2, .5, c), B(0, -4.1, z + .02, 6.5, .7, .1, k), N.geo.prism([(-3, 0), (3, 0), (3, .7), (2.1, .7), (2.0, 1.0), (1.35, 1.05), (1.2, 1.35), (.6, 1.5), (0, 1.55), (-.6, 1.5), (-1.2, 1.35), (-1.35, 1.05), (-2.0, 1.0), (-2.1, .7), (-3, .7)], .24, 0, 1, c).move(0, -3.8, z + .1).nocol(), *nc(B(x, -3.95, z + .75, .12, .08, .5, W + "3f4a40") for x in (-.3, 0, .3))]
    q += nc([B(s * 2.85, -3.98, .16, .3, .16, z, k) for s in (-1, 1)] + [B(s * 2.7, -4.0, .16, .62, .06, .9, P + "6f9a7c") for s in (-1, 1)] + [N.geo.cylinder(.05, z, 7, 0, 1, "Plastic#c9cccc").move(3.08, -3.0, .16)])
    return q + pot(-2.6, -4.7, .16, 1.5) + pot(2.6, -4.7, .16, 1.)


def h33():
    c, k = P + "e6dcc6", W + "5f2028"
    q = [B(0, 0, 0, 9.6, 8.4, .2, K + "b0aa9c")] + block(0, .9, 8.4, 5.8, 3, .2, c, dict(trim=K + "a8a296", fr=k, sh="5f2028", door=("fold", "6a2430"), t=.26, mats=dict(f=W + "6a2430")), f=[d(-2.7, 2.0, 2.4), d(0, 1.6, 2.4, door=("panel", "6a2430")), d(2.7, 2.0, 2.4)], r=[w(0, .9, 1.2, k="j")], l=[w(0, .9, 1.2, k="j")], b=[d(-2, 1, door=("panel", "6a2430"))], rooms=[(5, "goods"), (4, "live")])
    q += [B(x, -3.3, .2, .2, .2, 2.75, k) for x in (-1.4, 1.4)] + gable(8.0, 7.6, 2.1, 3.0, "RoofTile#c2703a", .1, y=.2, ends=.0) + [B(0, -3.3, 2.9, 8.2, .2, .2, k).nocol()]
    prof = [(-4.1, 0), (4, 0), (4, 3.2), (3.7, 3.6), (3.1, 3.7), (2.6, 4.2), (2.0, 4.3), (1.5, 4.9), (.9, 5.05), (.6, 5.6), (0, 5.85), (-.6, 5.6), (-.9, 5.05), (-1.5, 4.9), (-2.0, 4.3), (-2.6, 4.2), (-3.1, 3.7), (-3.8, 3.6), (-4.1, 3.2)]
    for s in (-1, 1):
        g = N.geo.prism(prof, .16, 0, 1, c).rot("Z", 90).move(s * 4.26, .2, .2)
        cx = [(p[0], p[1]) for p in prof[2:]]
        g = N.geo.panel(1.5, 3, .2, [], 0, 1, c).rot("Z", 90).move(s * 4.26, -3.6, .2), N.geo.prism([(a, max(b, 3.0)) for a, b in prof], .2, 0, 1, c).rot("Z", 90).move(s * 4.26, .2, .2).nocol()
        q += [*g, *nc(N.geo.sweep([(s * 4.26, .2 + a[0], .22 + a[1]), (s * 4.26, .2 + b[0], .22 + b[1])], .15, 5, K + "9a958a") for a, b in zip(cx, cx[1:]))]
        q += nc([B(s * 4.4, y, z, .04, .5, .3, "BrickNew#b86a48") for y, z in ((-3, .4), (-1.4, 1.9), (2.4, .3))])
    return q + jar(-3.2, -3.6, .2, 1.1) + jar(3.2, -3.6, .2, 1.1) + pot(-4.2, -3.8, .2, 1.4) + at(it.table(1.2, .35, .42), 1.0, -3.7, .2)[:0] + nc([it.S("bench", 1.0, -3.5, .2, 180)])


def h34():
    F, c, k = .8, W + "f4b2ae", W + "f4f0e8"
    S = (dict(trim=k, fr=k, sh="f0e8da", door=("panel", "e8dcc0")),) * 2
    q = [B(0, .4, 0, 8.6, 7.6, F - .13, P + "d8d0c0")]
    a, z2 = two(0, .6, 8.2, 6.8, (2.7, 2.6), F, (c, c), S, dict(f=[w(-2.6, 1.8, 1.3, k="w", n=4), d(.6, 1.1, 2.2, frame=1), w(2.9, 1.1, 1.3)], r=[w(-1.8, 1, 1.3, k="a"), w(.8, 1, 1.3, k="a")], l=[w(-1.4, 1, 1.3), w(1.4, 1, 1.3)], b=[d(2.4, 1)]), dict(f=[w(-2.7, 1.2, 1.2, k="a"), w(-.6, .8, 1.2, k="w"), w(1.0, .8, 1.2), w(2.7, 1.2, 1.2, k="a")], r=[w(-1.8, 1, 1.2, k="a"), w(.8, 1, 1.2, k="a")], l=[w(-1.4, 1, 1.2), w(1.4, 1, 1.2)], b=[w(-2.6, 1)]), rooms=([(1, "live")], [(1, "bed")]))
    R = "RoofTile#5a7060"
    q += a + skirt(8.2, 6.8, 1.0, .5, z2 + .1, R, y=.6) + hip(8.2, 6.8, 2.0, z2 + 2.6, R, .9, y=.6) + [g for s in (-1, 1) for g in lace(-5, 5, .6 + s * 4.3, z2 + 1.72)] + [g for s in (-1, 1) for g in lace(-4.3, 4.3, 0, 0) if False] + at(lace(-4.3, 4.3, 0, z2 + 1.72), 5, .6, 0, 90) + at(lace(-4.3, 4.3, 0, z2 + 1.72), -5, .6, 0, 90)
    q += [B(.6, -3.6, 0, 3, 1.7, F, P + "d8d0c0")] + [B(.6 + s * 1.35, -4.25, F, .16, .16, 2.4, k) for s in (-1, 1)] + gable(2.6, 3.0, 1.1, F + 2.4, R, .45, x=.6, y=-3.4, turn=90, wall_mat=k, trim=k) + steps(.6, -4.45, 1.9, F, mat="Clay#c9846a") + [g for s in (-1, 1) for g in rail(.6 + s * 1.35, -4.2, .6 + s * 1.35, -2.8, F, "stone", k, .75) + rail(.6 + s * 1.15, -4.5, .6 + s * 1.15, -5.4, .2, "stone", k, .8)]
    return q + nc([N.geo.cylinder(.04, .5, 6, 0, 1, k).move(0, .6, z2 + 4.6)]) + tree(2.9, -4.4, 0, 1.8, .7, "x") + bush(2.9, -4.4, 1, 2., "flower") + pot(-3.6, -4.2, 0, 1.4) + pot(-1.6, -4.2, 0, 1.3) + pot(1.9, -5.4, 0, .9)


def h35():
    c, k = P + "e2b65a", P + "eed9a4"
    S = (dict(trim=k, fr=W + "3f6680", sh="4a7494", door=("panel", "35566e"), t=.22),) * 2
    q, z2 = two(0, 1.4, 9, 5.8, (3.1, 2.9), .16, (c, c), S, dict(f=[d(-3, 1.3, 2.3), d(0, 1.5, 2.3), d(3, 1.3, 2.3)], r=[w(-1.2, 1, 1.5, .7, k="j"), w(1.2, 1, 1.5, .7, k="j")], l=[w(0, 1, 1.5, .7, k="j")], b=[d(3, 1)]), dict(f=[d(-3, 1.3, 2.3, door=("louver", "4a7494")), d(0, 1.3, 2.3, door=("louver", "4a7494")), d(3, 1.3, 2.3, door=("louver", "4a7494"))], r=[w(-1.2, 1, 1.5, .7), w(1.2, 1, 1.5, .7)], l=[w(0, 1, 1.5, .7)], b=[w(-3, 1)]), rooms=([(4, "food"), (5, "goods")], [(3.3, "bed"), (5.7, "live")]))
    q += [B(0, .2, 0, 9.8, 9, .16, "Paving")] + arcade(9, 3.1, .3, c, 3, .16, -3.4, 2.1, 2.7, trim=k) + at(arcade(1.9, 3.1, .3, c, 1, 0, 0, 1.2, 2.5, trim=k), 4.35, -2.4, .16, 90) + at(arcade(1.9, 3.1, .3, c, 1, 0, 0, 1.2, 2.5, trim=k), -4.35, -2.4, .16, 90)
    q += it.slab(-4.5, 4.5, -3.9, -1.5, z2 - .15, .15, "Paving") + rail(-4.4, -3.8, 4.4, -3.8, z2, "iron", W + "3f3a38", .85) + rail(-4.4, -3.8, -4.4, -1.5, z2, "iron", W + "3f3a38", .85) + rail(4.4, -3.8, 4.4, -1.5, z2, "iron", W + "3f3a38", .85) + nc([B(x, -3.7, z2 - .5, .16, .4, .35, k) for x in (-4.3, -1.5, 1.5, 4.3)])
    q += nc([B(x, -1.55, z2, .34, .16, 2.6, k) for x in (-4.3, -1.5, 1.5, 4.3)] + [B(0, -1.6, z2 + 2.42, 9.2, .2, .2, k)] + [B(4.53, y, z, .03, a, b, "BrickNew#b86a48") for y, z, a, b in ((-1.1, .4, .6, .5), (3.4, 2, .5, .6), (-.6, 3.0, .7, .35))]) + hip(9, 5.8, 2.1, z2 + 2.9, "RoofTile#b8623c", .7, y=1.4)
    return q + [g for x in (-3, 0, 3) for g in lampo(x, -2.4, 2.6)] + nc([it.S("bench", -3.0, -2.9, .16, 180)])[:0] + pot(-4.6, -3.9, .16, 1.5) + pot(-4, -4, .16, 1.2) + pot(2.2, -4, .16, .9) + pot(4.3, -4, .16, 1.4)


def h36():
    c, t_, k = P + "d8d2c4", "Paving#8fb4cc", K + "c9c4b8"
    S = (dict(trim=k, fr=M + "4a5a68", sh="6f7a80", door=("roller", "9aa0a4"), t=.18), dict(trim=k, fr=M + "4a5a68", sh="6f7a80", door=("glass", "5a6a74"), t=.18))
    q, z2 = two(0, .6, 7.6, 8.4, (3, 2.8), .16, (c, c), S, dict(f=[d(-1.2, 3.8, 2.6), d(2.5, 1.2, 2.3, door=("iron", "7a848a"))], r=[w(0, .8, 1.2, k="w")], b=[d(2.4, 1, door=("panel", "8a8f92"))]), dict(f=[d(-2.3, 1.7, 2.2), w(.2, 1.9, 1.4, k="w")], r=[w(-2, .8, 1.2, k="w"), w(1, .8, 1.2, k="w")], b=[w(-2.2, 1.2, k="w")]), rooms=([(1, "goods")], [(1, "home")]))
    # the stair to the third floor stands on the same wall one flight further to the front: an own room box
    z3 = z2 + 2.95
    q += it.slab(-3.75, 3.75, -3.55, 4.75, z3 - .15, .15) + block(0, .6, 7.6, 8.4, 2.7, z3, c, S[1], f=[d(-2.3, 1.7, 2.2), w(.2, 1.9, 1.4, k="w")], r=[w(-2, .8, 1.2, k="w"), w(1, .8, 1.2, k="w")], b=[w(0, 1.2, k="w")], rooms=[(1, "bed")], floor=None)
    del it.ROOMS[-1]
    q += [B(0, .1, 0, 8.2, 10.6, .16, "Paving")]
    for z in (z2, z3):
        q += [B(-.95, -4.3, z - .15, 5.6, 1.5, .15, k), B(-.95, -4.98, z, 5.6, .12, .75, t_), B(-3.7, -4.3, z, .12, 1.4, .75, t_), B(1.8, -4.3, z, .12, 1.4, .75, t_)] + nc([B(-.95, -4.98, z + .85, 5.6, .06, .06, "Steel")])
    q += at(screen(0, 0, 1.7, z3 + 2.6 - z2, .2, k, .3), 2.85, -4.0, z2) + nc([B(s, -4.0, z2 - .1, .2, .5, z3 + 2.9 - z2, c) for s in (1.95, 3.7)]) + [B(0, .1, z3 + 2.7, 7.9, 10, .2, k), B(0, -4.85, z3 + 2.9, 7.9, .16, .4, c), *[B(s * 3.86, .1, z3 + 2.9, .16, 10, .4, c) for s in (-1, 1)]]
    q += [B(.6, -4.7, z3 + .2 - 2.95 + 2.95, .85, .32, .58, "Plastic#e9e9e4").nocol(), N.geo.cylinder(.2, .02, 14, 0, 1, "Plastic#b0b4b4").rot("X", 90).move(.6, -4.86, z3 + .5).nocol()]
    return q + pot(-3.3, -4.6, .16, 1.4, clay="8d9296") + pot(-2.6, -4.7, .16, 1., clay="8d9296") + pot(3.3, -4.6, .16, 1.3, clay="8d9296")


def h37():
    c, k = W + "a4d0b8", W + "6a5a48"
    q = [B(0, -.2, 0, 10.6, 7.8, .2, K + "b8b2a4")] + block(0, .8, 9.6, 5, 2.6, .2, c, dict(trim=k, fr=k, sh="6f9a84", door=("panel", "5f9a80")), f=[d(-3.6, 1.7, 2.2), d(-1.3, 1.0, 2.1), w(.9, 2.3, 1.1, .95, k="a", sh="8a7a66"), w(3.4, 1.0, 1.2, vent=1)], l=[w(-1, 1, 1.3, k="j", vent=1), d(1.2, 1.0)], r=[w(0, 1)], b=[d(1, 1), w(-2.6, 1)], rooms=[(1, "food"), (1, "home")])
    q += gable(9.6, 5, 1.9, 2.8, "Corrugated#9a948a", .7, y=.8, wall_mat=c, trim=k, vent="6f9a84") + [plane((-5.3, -3.7, 2.3), (5.3, -3.7, 2.3), (5.3, -1.6, 2.9), (-5.3, -1.6, 2.9), "Corrugated#a87a62", .04)] + nc([N.geo.sweep([(x, -1.7, 1.7), (x, -3.2, 2.35)], .05, 5, k) for x in (-4.7, -2.4, 2.4, 4.7)])
    q += [B(.9, -1.95, 1.05, 2.7, .5, .06, W + "a87c52").nocol(), *nc(B(.9 + s * 1.2, -1.9, .2, .07, .4, .85, k) for s in (-1, 1))] + [g for x in (.1, .9, 1.7) for g in nc([N.geo.cylinder(.17, .05, 12, 0, 1, W + "8a5a34").move(x, -2.7, .82), *[N.geo.sweep([(x + a * .1, -2.7 + b * .1, .82), (x + a * .17, -2.7 + b * .17, .2)], .018, 5, W + "8a5a34") for a in (-1, 1) for b in (-1, 1)]])]
    return q + jar(-4.5, -2.8, .2, 1.1) + pot(-5, -2.2, .2, 1.4) + pot(4.0, -2.8, .2, 1.) + pot(4.8, -2.8, .2, 1.3)


def h38():
    c, k, r_ = P + "eadfc4", P + "f2ead6", P + "c9694a"
    S = (dict(trim=k, fr=M + "5a6468", sh="6f7a80", door=("iron", "4a5458"), t=.2),) * 2
    q, z2 = two(.6, .4, 8.4, 6.8, (3, 2.8), .16, (c, c), S, dict(f=[d(-3.2, 1.2, 2.3), w(.2, 1.8, 1.3, k="w"), w(2.8, 1.4, 1.3, k="w")], r=[w(-1, 1, .9, k="j"), w(1.4, 1, k="w")], b=[d(2.6, 1, door=("panel", "8a7a62"))], l=[o(1.9, 1.2, 2.2)]), dict(f=[w(-.6, 1.7, 1.5, k="w"), w(2.2, 1.7, 1.5, k="w")], r=[w(-1, 1, .5, 1.6, k="j"), w(1.4, 1, k="w")], b=[w(-2.6, 1.2, k="w")], l=[o(1.9, 1.2, 2.2)]), rooms=([(1, "goods")], [(1, "live")]))
    import math
    # the round corner: a drum of narrow wall panels
    R, cx, cy, n = 2.6, -3.5, -.4, 9
    P0 = [(cx + R * math.cos(a), cy + R * math.sin(a)) for a in [math.pi / 2 + math.pi * i / n for i in range(n + 1)]]
    for z, h, op in ((.16, 3, (.9, 1.3)), (z2, 2.8, (.8, 1.5))):
        for i, (u, v) in enumerate(zip(P0, P0[1:])):
            L = math.dist(u, v)
            q += at(wall(L, h, .2, [("w", 0, op[0], L - .12, op[1], dict(n=1, bare=1))], c, S[0]), u[0], u[1], z, math.degrees(math.atan2(v[1] - u[1], v[0] - u[0])))
        q += [N.geo.cylinder(R, .15, 28, 0, 1, "Concrete").move(cx, cy, z + h).nocol(), N.geo.cylinder(R + .32, .12, 28, 0, 1, r_).move(cx, cy, z + h - .12).nocol(), *it.slab(cx - 1.9, cx + .3, cy - 1.8, cy + 1.8, z - .12 if z < 1 else z - .15, .12 if z < 1 else .15)]
        it.room(cx + .2, cy, z, "home")
    top = z2 + 2.8
    q += [B(.6, .4, top, 8.4, 6.8, .15, "Concrete"), *[B(.6, .4 + s * 3.3, top + .15, 8.4, .2, .5, c) for s in (-1, 1)], B(4.7, .4, top + .15, .2, 6.8, .5, c), N.geo.pipe(R, R - .2, .5, 28, 0, c).move(cx, cy, top + .15).nocol()] + nc([B(.6, -3.05, z - .1, 8.6, .22, .12, r_) for z in (z2, top + .6)] + [B(4.86, .4, z - .1, .22, 7, .12, r_) for z in (z2, top + .6)])
    q += [B(0, 0, 0, 12.6, 8.2, .16, "Paving"), plane((-2.6, 2.6, top + 1.9), (-2.6, -2.6, top + 1.9), (4.2, -2.6, top + 2.5), (4.2, 2.6, top + 2.5), "Corrugated#8f9aa0", .04)] + nc([B(x, y, top + .15, .07, .07, 1.8 + (x + 2.4) * .08, "Steel") for x in (-2.4, 1, 4) for y in (-2.4, 2.4)])
    q += at(nc(N.slope(3.6, 1.1, .5, "Fabric#2f66b0", 0, .03)) if N.HD else [N.slope(3.6, 1.1, .5, "Fabric#2f66b0", 0, .03)], 2.4, -3.0, 2.95) + at([N.slope(2.8, 1.0, .5, "Fabric#2f66b0", 0, .03)] if not N.HD else N.slope(2.8, 1.0, .5, "Fabric#2f66b0", 0, .03), cx - 1.45, cy - 2.15, 2.75, -34)
    return q + pot(-4.6, -3.5, .16, 1.2) + pot(-3.8, -3.7, .16, 1.) + pot(4.6, -3.5, .16, 1.) + pot(3.9, -3.6, .16, .9) + pot(-5.4, -2.9, .16, 1.)


def h39():
    m, c, k = "BrickNew#c07a4c", W + "6f4630", W + "5a3624"
    S = (dict(trim=k, fr=k, sh="7a4a30", door=("grid", "7a4a30"), t=.2), dict(trim=k, fr=k, sh="8a5638", door=("louver", "8a5638"), mats=dict(l=m, r=m)))
    q, z2 = two(0, .8, 8.6, 6.2, (3, 2.6), .16, (m, c), S, dict(f=[d(-2.9, 2.0, 2.4, n=2), d(-.2, 2.0, 2.4, n=2), d(2.7, 2.0, 2.4, n=2)], r=[w(-1.4, 1, 1.3), w(1.2, 1, 1.3)], l=[w(0, 1, 1.3)], b=[d(3, 1, door=("panel", "6a3a24"))]), dict(f=[w(-3.2, 1.1, 1.4, .6), d(-1.1, 1.2), w(1.1, 1.1, 1.4, .6), d(3.1, 1.2)], r=[w(-1.4, 1, 1.3), w(1.2, 1, 1.3)], l=[w(0, 1, 1.3)], b=[w(-3, 1)]), rooms=([(4, "food"), (5, "goods")], [(3.3, "bed"), (5.7, "home")]))
    q += [B(0, 0, 0, 9.4, 8.8, .16, "Paving")] + deck(-4.3, 4.3, -3.5, -2.3, z2, k) + rail(-4.25, -3.45, 4.25, -3.45, z2, mat=k) + rail(-4.25, -3.45, -4.25, -2.3, z2, mat=k) + rail(4.25, -3.45, 4.25, -2.3, z2, mat=k) + [B(x, -3.4, z2, .12, .12, 2.5, k) for x in span(-4.2, 4.2, 2.8)] + nc([N.geo.sweep([(x, -2.35, z2 - 1.0), (x, -3.3, z2 - .15)], .06, 5, k) for x in span(-4.2, 4.2, 2.8)])
    q += gable(8.6, 7.4, 2.2, z2 + 2.6, "RoofTile#8a867c", .5, y=.2, wall_mat=c, trim=k)
    return q + [B(-4.0, -3.7, .16, 1.0, .7, .45, "BrickNew#b0a090")] + tree(-4, -3.7, .6, 2.0, .9, "x") + bush(-4, -3.7, 1.6, 1.8, "lime") + pot(-2.9, -3.9, .16, .9) + pot(4.2, -3.8, .16, 1.2)


def h40():
    F, c, g, k = .9, W + "ece0c8", P + "a8c8a0", W + "f4ecdc"
    S = (dict(trim=k, fr=k, sh="86a890", door=("panel", "7f9a88"), t=.2), dict(trim=k, fr=k, sh="9ab0a4", door=("louver", "9ab0a4")))
    q = [B(0, .4, 0, 15, 10.4, F - .13, P + "b8ccb0")]
    a, z2 = two(0, 1.6, 14, 7.6, (3, 2.8), F, (g, c), S, dict(f=[d(0, 1.6, 2.3, frame=1), *[w(x, 1.1, 1.6, .7) for x in (-5.4, -2.9, 2.9, 5.4)]], l=[w(-1.8, 1, 1.5), w(1.6, 1, 1.5)], r=[w(-1.8, 1, 1.5), w(1.6, 1, 1.5)], b=[d(4.6, 1.1), w(-1.6, 1, 1.4)]), dict(f=[d(0, 1.6, 2.2, door=("grid", "8a9a8c")), *[w(x, 1.1, 1.5, .7, vent=1) for x in (-5.4, -2.9, 2.9, 5.4)]], l=[w(-1.8, 1, 1.4), w(1.6, 1, 1.4)], r=[w(-1.8, 1, 1.4), w(1.6, 1, 1.4)], b=[w(-5, 1, 1.3)]), rooms=([(4, "kitchen"), (5, "live"), (5, "home")], [(4, "bed"), (4, "bed"), (5, "live")]))
    q += a + arcade(14, 3, .28, g, 7, F, -4.0, 1.45, 2.6, trim=k) + it.slab(-7, 7, -4.14, -2.2, z2 - .15, .15, "Wood") + nc([B(0, -4.2, z2 - .2, 14.1, .12, .2, k)])
    q += [g_ for s in (-1, 1) for g_ in rail(s * 2.1, -4.0, s * 6.95, -4.0, z2, "x", k) + rail(s * 6.95, -4.0, s * 6.95, -2.2, z2, "x", k) + [B(s * x, -3.95, z2, .15, .15, 2.7, k) for x in (2.1, 4.5, 6.9)]] + rail(-2.1, -4.6, 2.1, -4.6, z2, "stone", k) + rail(-2.1, -4.6, -2.1, -4.0, z2, "stone", k) + rail(2.1, -4.6, 2.1, -4.0, z2, "stone", k)
    q += [B(0, -4.45, z2 - .15, 4.4, .75, .15, "Wood"), *[B(x, -4.6, F, .22, .22, z2 + 2.7 - F, k) for x in (-2.1, 2.1)], *[B(x, -4.65, z2, .11, .11, 2.7, k) for x in (-1.0, 1.0)]] + at(spandrel(0, 0, 1.8, 2.6, .08, k, .6), 0, -4.65, z2) + lace(-6.9, 6.9, -3.95, z2 + 2.35)
    R = "RoofTile#7a2f3c"
    q += hip(14, 9.4, 2.7, z2 + 2.8, R, .8, y=.7) + gable(5, 4.2, 1.7, z2 + 2.8, R, .5, y=-2.8, turn=90, wall_mat=k, trim=k) + at(lace(-2.3, 2.3, 0, z2 + 3.0, h=.4), 0, -5.36) + nc([N.geo.sweep([(q_ * .5 + .22 * math_c(a_), -5.34, z2 + 3.75 - abs(q_) * .25 + .22 * math_s(a_)) for a_ in range(9)], .03, 4, W + "d8c8a4") for q_ in (-1, 0, 1)])
    q += steps(0, -4.8, 2.8, F) + [g_ for s in (-1, 1) for g_ in rail(s * 1.55, -4.8, s * 1.55, -6.0, .3, "stone", k, .8)] + nc([N.geo.cylinder(.04, .6, 6, 0, 1, k).move(0, .7, z2 + 5.4)])
    return q + [g_ for s in (-1, 1) for g_ in bush(s * 3, -5.2, 0, 1.2, "flower") + bush(s * 4.4, -5.2, 0, 1.5) + bush(s * 5.8, -5.2, 0, 1.2, "flower") + bush(s * 6.9, -5.1, 0, 1.6)]


def math_c(i):
    return __import__("math").cos(i * .7854)


def math_s(i):
    return __import__("math").sin(i * .7854)


# ---------------------------------------------------------------- 41-50: new houses

def h41():
    c, k, m = P + "ebe4d4", K + "b8b4aa", "BrickNew#d8a868"
    q = [B(0, 0, 0, 13.4, 8.6, .12, K + "c4beb2"), B(1.6, .7, 0, 9, 7, .42, k)] + block(1.8, 1.1, 8.4, 6, 2.8, .42, c, dict(trim=k, fr=M + "e8ecec", sh="6a4028", door=("grid", "6a3a22"), t=.18), f=[d(-1.6, 1.6, 2.3, fr=W + "6a3a22"), w(2.0, 2.2, 1.5, .8, k="w", n=4, m=2)], r=[w(-1.4, 1, 1.4, k="w"), w(1.2, 1, 1.4, k="w")], b=[d(-2.4, 1, door=("panel", "8a8f92")), w(1.6, 1.4, k="w")], l=[w(1.2, 1.2, k="w")], rooms=[(5, "live"), (4, "bed")], floor="Paving")
    q += [B(x, -3.1, .12, .55, .55, 2.95, m) for x in (-1.3, 1.6)] + [B(.15, -2.6, 0, 3.6, 1.6, .42, k)] + steps(.15, -3.4, 2.2, .42) + [B(x, y, .12, .3, .3, 2.75, c) for x in (-6, -3.4) for y in (-2.9, 3.4)]
    R = "RoofTile#474a52"
    q += hip(12, 6.8, 2.5, 3.2, R, .7, x=0, y=.7) + hip(4.4, 4.4, 1.5, 3.05, R, .5, x=.15, y=-1.6) + [B(-4.4, .5, 2.86, 3.0, 6.2, .08, W + "ece6d8").nocol()] + lampo(-3.4, -3.12, 1.9)
    return q + pot(-1.9, -3.9, .1, 1.1) + bush(2.6, -3.0, .1, 1.3) + bush(3.6, -3.1, .1, 1., "lime") + bush(4.6, -3.0, .1, 1.4, "red") + bush(-4.8, 3.6, .1, 1.2)


def h42():
    F, c, k = 2.7, P + "ece6d8", W + "8a4a28"
    q = [B(0, 0, 0, 9, 9.6, .14, K + "c4beb2")] + [B(x, y, .14, .32, .32, F - .4, P + "dcd8cc") for x in (-3.8, 0, 3.8) for y in (-3.8, 0, 3.9)] + [B(0, 0, F - .28, 8.4, 9, .28, P + "e4ddcc")]
    q += block(0, .9, 8, 6.8, 2.6, F, c, dict(trim=k, fr=M + "3a3634", sh="8a4a28", door=("glass", "3f3a38")), f=[d(0, 2.2, 2.2), w(-2.8, 1.6, 1.6, .5, k="w"), w(2.8, 1.6, 1.6, .5, k="w")], r=[w(-1, .9, 1.4, k="w"), d(1.6, 1, door=("panel", "8a4a28"))], l=[w(-1, 1.2, 1.4, k="w"), w(1.6, 1.2, 1.4, k="w")], b=[w(-2, 1.2, k="w"), w(2, 1.2, k="w")], rooms=[(5, "live"), (4, "bed")])
    q += rail(-1.6, -4.35, 1.6, -4.35, F, "bars", "Steel#3a3634") + nc([g for s in (-1, 1) for x in (s * 2.15, s * 3.4) for g in at(shutter(1.25, 2.35, "8f5030"), x - .62, -4.36, F + .05)] + [B(s * 4.05, y, F + .05, .05, 1.4, 2.35, "Shutter#8f5030") for s in (-1, 1) for y in (-3.6,)])
    q += [B(s * x, -4.35, F, .16, .16, 2.6, k) for s in (-1, 1) for x in (1.6, 4.0)] + gable(9, 8, 3.3, F + 2.6, "RoofTile#cc6034", .9, turn=90, wall_mat=W + "9a5a34", trim=k, vent=None) + nc([B(x, -4.5, F + 2.75, .9, .04, 1.2, "Shutter#a5643a") for x in (-1.0, 1.0)])
    q += deck(4.0, 5.4, 1.2, 4.3, F, k) + stair(4.7, 1.2, 1.2, F, 0, "Steel#4a4440", True, .14) + rail(5.35, 1.2, 5.35, 4.3, F, "bars", "Steel#3a3634") + rail(4.0, 4.25, 5.35, 4.25, F, "bars", "Steel#3a3634") + [B(5.2, 4.1, .14, .16, .16, F - .26, "Steel#4a4440")]
    q += lounge(-1.4, .6, .14, 0, "e8dcc4", 1.9) + lounge(-2.9, -1, .14, 90, "e8dcc4", 1.5) + lounge(.6, -1, .14, -90, "e8dcc4", 1.) + at(it.table(1.2, .6, .4), -1.3, -1.1, .14) + nc([N.geo.lathe([(.04, .5), (.3, .1), (.32, .0), (.29, .0), (0, .46)], 14, "Straw#e0a85a").move(1.6, -.4, 1.75), N.geo.cylinder(.008, .3, 4, 0, 1, "Rubber").move(1.6, -.4, 2.2)])
    return q + pot(-3.3, -3.8, .14, 1.2) + pot(-2.4, -3.9, .14, 1.3) + pot(-1.2, -3.8, F, 1.2) + pot(2.9, 3, .14, 1.2) + bush(4.6, 4.3, .1, .9)


def h43():
    m, k = "BrickNew#bc6a44", K + "c4beb4"
    S = dict(trim=k, fr=M + "35302e", sh="8a5230", door=("slat", "9a5c34"), t=.24)
    z = .24
    q = [B(0, 0, 0, 10, 8.8, z, K + "a8a49c")] + block(-2.6, 1.9, 4.2, 4.4, 2.7, z, m, S, f=[d(.7, 1, door=("glass", "3a3634")), w(-1, 1, 1.4, k="w")], l=[w(0, 1, 1.4, k="w")], r=[d(-1.3, 1, door=("slat", "9a5c34"))], b=[w(0, 1.2, k="w")], rooms=[(1, "bed")], floor="Paving") + block(2.6, .4, 4.4, 7.4, 2.7, z, m, S, f=[], r=[w(-1.6, .8, 1.4, k="w"), w(.6, .8, 1.4, k="w"), w(2.4, .8, 1.4, k="w")], l=[d(1.9, 1.5, 2.3), w(-1.2, 1.6, 1.5, k="w")], rooms=[(1, "live")], floor="Paving")
    q += at(screen(0, 0, 3.6, 2.2, .2, m, .24), -2.7, -3.2, z + .3) + [B(-2.7, -3.2, z, 4, .24, .3, m), B(-2.7, -3.2, z + 2.5, 4, .24, .3, m), B(-4.6, -1.7, z, .24, 3.2, 2.8, m), B(-.62, -3.2, z, .3, .26, 2.8, m)]
    w_ = wall(1.0 + .0, 2.8, .24, [("d", 0, 0, .98, 2.2, dict(door=("slat", "9a5c34")))], m, {**__import__("housekit").ST, **S})
    q += at(w_, -.5 + .0, -2.7, z) + [B(-.55, -2.95, z, .24, .5, 2.8, m)]
    top = z + 2.75
    q += [B(-2.6, 2.4, top, 4.7, 4.1, .24, k), B(2.75, .4, top, 5, 8, .24, k), B(-2.3, -3.1, top, 5.2, .9, .24, k), B(-4.55, -1.2, top, .6, 3.4, .24, k)]
    q += tree(-2.6, -1.6, z, 4.6, 2.0) + [B(-2.7, -4.0, z - .02, 1.5, .45, .42, k).nocol()] + lampo(-.62, -3.4, 1.9)
    return q + jar(.3, -3.9, z, .9) + bush(.3, -3.9, z + .55, .8) + pot(1.6, -4, 0, 1.4, "lime") + bush(-4.7, -3.8, 0, 1.8) + bush(-3.9, -4.2, 0, .9)


def h44():
    c, k, bl = P + "f0eeea", M + "2f3236", P + "4a4c50"
    S = (dict(trim=bl, fr=k, sh="3a3a3a", door=("slat", "a8642e"), t=.2), dict(trim=c, fr=k, sh="3a3a3a", door=("glass", "2f3236"), t=.2))
    q, z2 = two(0, .6, 8, 7, (2.8, 2.7), .2, (bl, c), S, dict(f=[w(-2.2, 2.6, 1.8, .5, k="w", n=3), d(1.7, 1.4, 2.3)], r=[w(-1, .7, 1.2, k="w"), w(.8, .7, 1.2, k="w")], b=[d(2.4, 1, door=("panel", "55585c"))]), dict(f=[w(-2, 2.2, 1.7, .5, k="w", n=3), d(2.0, 2.2, 2.2)], r=[w(-1, 1.1, .7, 1.2, k="w")], b=[w(-2.6, 1, k="w")]), rooms=([(1, "live")], [(1, "bed")]))
    z = z2 + 2.7
    q += [B(0, 0, 0, 9, 9, .2, K + "b0aca4"), B(0, -3.6, z2 - .25, 8.4, 1.6, .25, c), B(0, -3.6, z, 8.4, 1.6, .22, c), B(-4.1, -3.6, z2, .2, 1.6, 2.7, c), B(4.1, -3.6, z2, .2, 1.6, 2.7, c), B(0, -3.6, z2, .2, 1.6, 2.7, c)] + nc([B(-3.95 + .2 * i, -4.3, z2 + .02, .07, .14, 2.66, k) for i in range(20)]) + rail(.1, -4.3, 4, -4.3, z2, "glass")
    q += [B(0, .6, z, 8.4, 7, .22, c)] + [g for a in ((-4.1, -4.3, 4.1, -4.3), (4.1, -4.3, 4.1, 4), (-4.1, -4.3, -4.1, 4), (-4.1, 4, 4.1, 4)) for g in rail(*a, z + .2, "bars", k, .7)] + [B(x, y, z + .2, .09, .09, 2.1, k) for x in (-.6, 3.4) for y in (-2.2, 2.4)] + nc([B(1.4, .1 + .32 * i, z + 2.3, 4.6, .07, .1, k) for i in range(-8, 9)] + [B(x, .1, z + 2.22, .1, 5.2, .1, k) for x in (-.6, 3.4)])
    q += [g for i, x in enumerate((-3.5, -2.6, -1.4, 0, 1.2, 2.4, 3.5)) for g in bush(x, -3.8, z + .3, 1.1 + .3 * (i % 2), ("fern", "lime")[i % 2])] + steps(1.7, -2.9, 2, .2) + lampo(2.8, -3.0, 1.9)
    return q + vine(3.0, 3.8, -4.45, z2 - .5, z2 + 1.3, 22) + pot(3.2, -3.7, .2, 1.4) + pot(-3.9, -3.8, .2, 1.4) + bush(-3.2, -4.1, .1, .9) + pot(3.4, -3.8, z2, 1.2)


def h45():
    F, c, k = .8, W + "9ab89e", W + "8a5a38"
    q = posts((-4.4, -2, 0, 2, 4.4), (-3.6, -1, 1.2, 3.2), F, K + "b8b2a6", .3, None) + block(-1.4, .9, 6.6, 5, 2.5, F, c, dict(trim=k, fr=k, sh="8a5a38", door=("grid", "8a4a26")), f=[d(-.9, 1.6, 2.2), w(1.9, .9, 1.5, .6, k="w")], l=[w(0, 1.2, 1.2, k="w")], b=[w(-1.8, 1.1, k="w"), w(1.6, 1.1, k="w")], rooms=[(1, "home")])
    q += block(3.4, .3, 3.1, 6.2, 2.5, F, c, dict(trim=k, fr=k, sh="b8a888", door=("grid", "8a4a26")), l=[d(2.3, .95)], f=[w(0, 1, 1.4, k="w")], r=[w(-.6, 1.8, 1.1, k="a"), w(1.9, .9, k="w")], b=[w(0, 1, k="w")], rooms=[(1, "bed")])
    q += deck(-4.7, 1.8, -3.9, -1.6, F, k) + deck(1.8, 5, -3.9, -2.8, F, k) + rail(-4.65, -3.85, -3.6, -3.85, F, mat=k) + rail(-1.4, -3.85, 4.95, -3.85, F, mat=k) + rail(-4.65, -3.85, -4.65, -1.6, F, mat=k) + rail(4.95, -3.85, 4.95, -2.8, F, mat=k) + stair(-2.5, -3.9, 2.0, F, mat=k, rails=False) + [B(x, -3.8, F, .13, .13, 2.2, k) for x in (-4.6, -1.4, 1.4, 4.9)]
    R = "Corrugated#a8aeb0"
    q += gable(6.6, 5, 2.2, F + 2.5, R, .6, x=-1.4, y=.9, turn=0, wall_mat=c, trim=k) + gable(6.2, 3.1, 1.7, F + 2.5, R, .7, x=3.4, y=.3, turn=90, wall_mat=c, trim=k) + gable(3.0, 3.8, 1.5, F + 2.55, R, .5, x=-2.8, y=-1.3, turn=90, wall_mat=c, trim=k) + [plane((-5.1, -4.3, F + 2.1), (-1.2, -4.3, F + 2.1), (-1.2, -2.6, F + 2.6), (-5.1, -2.6, F + 2.6), R, .04)]
    q += nc([B(-1.5 + .55 * i, -2.9, F + 2.3, .07, 2.4, .1, k) for i in range(12)] + [B(1.7, y, F + 2.22, 6.6, .1, .1, k) for y in (-3.8, -2.2)]) + vine(-.6, 4.8, -3.7, F + 2.0, F + 2.6, 40, "#9fce6a") + vine(3.6, 4.2, -3.9, .2, F + 2.3, 26, "#9fce6a")
    return q + at(it.chair("c9a262"), -3.8, -2.5, F, 160) + pot(-4.3, -3.3, F, .9) + pot(-5.2, -3.6, 0, 1.) + pot(-4.9, -4.4, 0, 1.) + pot(-5.4, -2.8, 0, 1.2) + bush(5.6, .2, 0, 1.2)


def h46():
    c, k, sl = P + "ece2cc", W + "6a4028", W + "9a5c34"
    S = (dict(trim=k, fr=M + "35302e", sh="6a4028", door=("glass", "35302e"), t=.18),) * 2
    q, z2 = two(0, 1.4, 10.4, 7, (2.9, 2.7), .3, (c, c), S, dict(f=[d(-2.6, 2.2, 2.4), w(-4.6, 1, 2, .3, k="w"), d(4.2, 1.1, door=("slat", "9a5c34"))], r=[w(-1.6, .8, 1.4, k="w"), w(1.2, .8, 1.4, k="w")], l=[w(-1, 1.4, 1.4, k="w")], b=[d(3.4, 1, door=("panel", "8a5a3a"))]), dict(f=[d(-2.6, 2.2, 2.3), w(4.1, .9, 1.4, k="w")], r=[w(-1.6, .8, 1.4, k="w"), w(1.2, .8, 1.4, k="w")], l=[w(-1, 1.4, 1.4, k="w")], b=[w(-3.4, 1.2, k="w")]), rooms=([(5, "live"), (5, "kitchen")], [(5, "bed"), (5, "live")]))
    q += [B(1, 0, 0, 14.6, 10.4, .3, K + "c4beb2")] + [B(x, -4.3, .3, .34, .34, z2 - .55, c) for x in (-5.0, -.4)] + [B(-2.6, -3.4, z2 - .25, 5.8, 2.8, .25, c)] + rail(-5.4, -4.7, .2, -4.7, z2, "glass") + rail(-5.4, -4.7, -5.4, -2.1, z2, "glass") + rail(.2, -4.7, .2, -2.1, z2, "glass") + [B(x, -4.3, z2, .22, .22, 2.6, k) for x in (-5.0, -.1)]
    R = "RoofTile#6a4a3c"
    q += [plane((-6.2, -5.5, z2 - .55), (1.0, -5.5, z2 - .55), (.4, -4.7, z2 - .2), (-5.6, -4.7, z2 - .2), R, .08)] + nc([B(1.0 + .19 * i, -2.75, .35, .08, .16, z2 + 2.3, sl) for i in range(12)] + [B(2.05, -2.7, z, 2.4, .1, .08, k) for z in (z2 - .1, z2 + 2.6)] + [B(1.0, -2.4, .3, .1, .7, z2 + 2.4, k), B(3.2, -2.4, .3, .1, .7, z2 + 2.4, k)])
    q += hip(10.4, 7, 2.0, z2 + 2.7, R, .9, y=1.4) + hip(6, 5.4, 1.7, z2 + 2.7, R, .8, x=-2.6, y=-2.0) + hip(4.2, 5.6, .9, 2.9, R, .5, x=6.5, y=.8) + [B(8.0, y, .3, .32, .32, 2.6, c) for y in (-1.6, 3.2)]
    q += lounge(-3.4, -3.0, .3, 0) + at(it.table(1, .55, .4), -3.3, -3.9, .3) + steps(-2.6, -5.0, 4.0, .3) + lounge(-4.0, -2.9, z2, 0, "d8d4c8", 1.4)
    return q + pot(-.9, -4.6, .3, 1.2) + pot(.4, -4.4, .3, 1.5) + [g for i in range(5) for g in bush(1.2 + .5 * i, -3.9, .2, .8, ("fern", "lime")[i % 2])] + pot(-5.6, -4.7, .3, 1.3) + bush(-6.0, -4.0, .2, 1.4) + pot(-4.9, -4.2, z2, .9) + bush(8, -2.4, .2, 1.2)


def h47():
    c, k = K + "b0ada6", W + "8a5a38"
    R = "Corrugated#8a9298"
    q = [B(0, .4, 0, 9.4, 7.4, .28, K + "a8a49c"), B(.6, -3.7, 0, 5.4, 1.4, .28, "Clay#c9744a")] + block(-1.4, .6, 6.2, 6.4, 2.6, .28, c, dict(trim=K + "c4c0b8", fr=M + "2f3236", sh="3a3a3a", door=("plank", "e0a020"), t=.18), f=[w(-1.4, 1.9, 1.3, k="w", n=4, m=3), d(1.0, 1.05, 2.15)], l=[w(-1.4, .7, 1.4, k="w"), w(.6, .7, 1.4, k="w")], b=[w(0, 1.4, k="w")], r=[d(1.2, 1, door=("plank", "8a5a38"))], rooms=[(5, "live"), (4, "bed", .9)], ceil=None, inner=None) if False else [B(0, .4, 0, 9.4, 7.4, .28, K + "a8a49c"), B(.6, -3.7, 0, 5.4, 1.4, .28, "Clay#c9744a")]
    q += block(-1.4, .6, 6.2, 6.4, 2.6, .28, c, dict(trim=K + "c4c0b8", fr=M + "2f3236", sh="3a3a3a", door=("plank", "e0a020"), t=.18), f=[w(-1.4, 1.9, 1.3, k="w", n=4, m=3), d(1.0, 1.05, 2.15)], l=[w(-1.4, .7, 1.4, k="w"), w(.6, .7, 1.4, k="w")], b=[w(0, 1.4, k="w")], r=[d(.6, 1, door=("plank", "8a5a38"))], rooms=[(1, "home")])
    q += nc([N.geo.prism([(-4.5, 2.88), (1.7, 2.88), (1.7, 4.9), (-4.5, 3.4)], .16, 0, 1, c).move(0, y, 0) for y in (-1.0, 3.72)] + [B(1.62, 1.4, 2.88, .16, 4.8, 2.0, c), B(-4.42, 1.4, 2.88, .16, 4.8, .5, c)]) + nc([N.fit_uv(B(-.2, -1.1, 3.4, 3.2, .06, .7, "Window*")), *[B(-1.8 + .8 * i, -1.12, 3.4, .05, .1, .7, M + "2f3236") for i in range(5)]])
    q += [plane((-5.4, 4.4, 3.25), (-5.4, -1.9, 3.25), (2.3, -1.9, 5.15), (2.3, 4.4, 5.15), R, .1), plane((-4.3, -4.2, 2.75), (.6, -4.2, 3.35), (.6, -.7, 3.45), (-4.3, -.7, 2.9), R, .08), plane((5.2, -4.2, 2.7), (5.2, 3.6, 2.7), (.6, 3.6, 3.4), (.6, -4.2, 3.4), R, .08)]
    q += at(screen(0, 0, 2.2, 2.0, .16, K + "d0cdc6", .28), 3.6, -3.1, .28) + [B(4.75, .4, .28, .16, 6.8, 2.2, K + "b8b5ae")] + [B(2.5, -3.1, .28, .14, .14, 2.8, k), B(4.72, -3.1, .28, .14, .14, 2.5, k)] + at(it.kitchen(2.4), 3.4, 3.2, .28) + nc([B(4.5, 1.2, z, .3, 1.8, .04, k) for z in (1.5, 1.9)] + [N.geo.cylinder(.06, .16, 8, 0, 1, "Clay#d8d0c0").move(4.5, .6 + .3 * i, 1.54) for i in range(5)])
    q += nc([it.S("bamboolamp", .2, -3.0, 2.9)])[:0] + at(it.table(1.6, .4, .44, W + "a8703e", W + "a8703e"), -1.6, -3.4, .28) + steps(.6, -4.4, 5.4, .28, mat="Clay#c9744a")
    it.room(3.2, .6, .28, "terrace")
    return q + banana(-3.8, -3.6, 0, 2.2) + pot(-3.9, -3.5, 0, 1.2) + pot(-2.8, -4.4, 0, 1.4, "red") + pot(3.4, -3.8, 0, 1.4)


def h48():
    k, R, sl, m = M + "2c3036", "Corrugated#3a4048", W + "a5683c", "BrickNew#b8694a"
    S = dict(trim=k, fr=k, sh="a5683c", door=("glass", "2c3036"), t=.14)
    F = .6
    q = [B(-3.2, .2, 0, 7, 7.4, F - .12, m), B(4.6, .6, 0, 5, 6, F - .12, m), B(1.2, .8, 0, 2.2, 4, F - .12, m), B(1, -2.4, F - .14, 9, 1.8, .14, K + "c4c0b8"), B(1, -2.4, 0, 9, 1.8, F - .14, m)]
    g_ = lambda xs, h=2.2: [w(x, 1.25, h, .1, k="w", bare=1, m=1) for x in xs]  # noqa: E731
    q += block(-3.2, .4, 6, 6.4, 2.6, F, k, S, f=[*g_((-2.0, -.55)), d(1.6, 2.1, 2.3)], l=g_((-2.2, -.7, .8, 2.3)), b=g_((-1.6, 1.6)), r=[d(.4, 1.2, 2.2)], rooms=[(1, "live")]) + block(4.7, .8, 4, 5, 2.4, F, k, S, f=g_((-1.0,)) + [d(.9, 1.2, 2.2)], r=g_((-1.4, .2)), b=g_((0,)), l=[d(-.0, 1.2, 2.2)], rooms=[(1, "bed")])
    q += block(1.25, .8, 2.9, 2.6, 2.3, F, k, S, f=g_((-.7, .7)), b=g_((-.7, .7)), walls="fb", rooms=[(1, "none")])
    q += [B(1.25, .8, F + 2.32, 3.1, 3, .14, k)] + gable(6.4, 6, 4.2, F + 2.6, R, .35, x=-3.2, y=.4, turn=90, ends=.6, wall_mat=k, trim=k) + gable(5, 4, 2.7, F + 2.4, R, .3, x=4.7, y=.8, turn=90, ends=.5, wall_mat=k, trim=k)
    for x, y, W_, r_, z in ((-3.2, -2.86, 6, 4.2, F + 2.6), (4.7, -1.76, 4, 2.7, F + 2.4)):
        n = int(W_ / .2)
        q += nc([B(x + (i / n - .5) * W_, y, z, .08, .12, max(.05, r_ * (1 - abs(i / n - .5) * 2) - .12), sl) for i in range(1, n) if x > 0 or i < n * .62] + ([B(x + W_ * (.62 + .04 * i), y, z, .05, .1, max(.05, r_ * (1 - (.24 + .08 * i)) - .1), k) for i in range(0, 9, 3)] if x < 0 else []))
        if x < 0:
            q += nc([N.geo.prism([(x + .75, z + .02), (x + 2.9, z + .02), (x + .75, z + 3.0)], .05, 0, 1, "Window*").move(0, y - .01, 0)])
        else:
            q += nc([B(x + s * 1.1, -1.77, F, 1.2, .1, 2.4, sl) for s in ()])
    q += steps(1.0, -3.3, 4.4, F, mat=K + "b8b4aa") + [B(s * 3.9 + 1, -3.0, 0, 1.8, .6, F, m).nocol() for s in (-1, 1)]
    q += tree(-6.6, -3.4, 0, 1.8, .9, "x") + bush(-6.6, -3.4, 1, 2.) + bush(-6.2, -4, 0, 1.) + tree(3.6, -4.0, 0, 1.6, .8, "x") + bush(3.6, -4.0, .9, 1.8) + bush(4.8, -3.8, 0, 1.) + tree(1.6, 3.2, 0, 2.6, 1.2, "x") + bush(1.6, 3.2, 1.8, 2.2, "lime")
    return q


def h49():
    c, g, m, k = P + "d8d2c4", P + "9ab45a", "BrickNew#cc7a50", M + "3a3f44"
    S = (dict(trim=c, fr=k, sh="8a5230", door=("slat", "8f5630"), t=.2), dict(trim=c, fr=k, sh="8a5230", door=("glass", "3a3f44"), t=.2))
    q, z2 = two(0, .8, 6.4, 7.6, (2.9, 2.8), .16, (c, c), S, dict(f=[d(-.1, 5.2, 2.5, door=("slat", "8f5630"))], r=[w(-1, .8, 1.1, k="w"), w(1.2, .8, .5, 1.7, k="w")], b=[d(2.1, 1, door=("panel", "8a8f92"))]), dict(f=[w(-1.5, 2, 1.6, .5, k="w"), d(1.6, 1.8, 2.2)], r=[w(-1.8, .8, 1.3, k="w"), w(.6, .8, 1.3, k="w")], b=[w(-1.8, 1, k="w")]), rooms=([(1, "goods")], [(1, "bed")]))
    z = z2 + 2.8
    q += [B(0, 0, 0, 7, 9.8, .16, K + "b0aca4"), B(0, -3.6, z2 - .2, 6.4, 1.3, .2, c), B(0, -3.6, z, 6.4, 1.3, .2, c), B(3.1, -3.6, z2, .2, 1.3, 2.8, c), B(-3.1, -3.6, z2, .2, 1.3, 2.8, m), B(.25, -3.6, z2, .16, 1.3, 2.8, g)] + nc([B(1.65, -3.02, z2, 2.7, .04, 2.8, g), B(2.98, -3.6, z2, .04, 1.2, 2.8, g)]) + at(screen(0, 0, 3.2, 2.7, .2, m, .2, .82), -1.45, -4.15, z2 + .05)
    q += rail(.35, -4.15, 3, -4.15, z2, "bars", k) + [B(0, .2, z, 6.4, 8.6, .2, c)] + [g_ for a in ((-3.1, -4.1, 3.1, -4.1), (3.1, -4.1, 3.1, 4.4), (-3.1, -4.1, -3.1, 4.4), (-3.1, 4.4, 3.1, 4.4)) for g_ in rail(*a, z + .2, "iron", k, .95)] + [B(1.6, 2.6, z + .2, 2.8, 3.0, 2.3, c), plane((-1.9, 3.6, z + 2.2), (-1.9, -.6, z + 2.2), (.6, -.6, z + 2.5), (.6, 3.6, z + 2.5), "Corrugated#9aa4a8", .04)] + nc([B(-1.7, y, z + .2, .06, .06, 2, k) for y in (-.4, 3.4)])
    q += [plane((-3.4, -4.6, 2.75), (3.3, -4.6, 2.75), (3.3, -3.4, 3.05), (-3.4, -3.4, 3.05), "Corrugated#4a5058", .05)] + vine(1.0, 2.8, -4.25, z2 - 1.0, z2 + .9, 34) + lampo(-3.0, -3.1, 2.1) + lampo(3.0, -3.1, 2.1)
    return q + pot(-1.6, -3.6, z2, 1.2) + pot(-3, -4.3, .16, 1.3) + pot(2.4, -3.7, z2, 1.) + [g_ for x in (-2.4, -.6, 1.2, 2.5) for g_ in pot(x, -3.5, z + .2, 1.2)]


def h50():
    k, br, R, c = W + "5a3222", "BrickNew#b8664a", "RoofTile#cc6438", P + "ece4d4"
    S = (dict(trim=k, fr=M + "35302e", sh="5a3222", door=("glass", "3a302a"), t=.2, mats=dict(l=br, r=br)), dict(trim=k, fr=k, sh="5a3222", door=("louver", "5a3222"), t=.16))
    F = .45
    q = [B(0, .4, 0, 16.6, 10.6, F - .12, K + "c4beb2")]
    a, z2 = two(-2.4, 2.2, 10.8, 6, (2.9, 2.5), F, (c, W + "5f3828"), S, dict(f=[d(-3.0, 2.0, 2.3), w(-.4, 2.0, 2.1, .2, k="w"), d(2.6, 2.0, 2.3)], l=[w(-1, 1, 1.4, k="w"), w(1.2, 1, 1.4, k="w")], b=[d(3.6, 1, door=("panel", "5a3222")), w(-1.2, 1, k="w")]), dict(f=[w(x, 1.5, 1.3, .7, k="w" if i % 2 else "j", n=3) for i, x in enumerate((-4.1, -2.0, .2, 2.4))], l=[w(-1, 1.2, 1.3, k="j"), w(1.2, 1.2, 1.3, k="j")], b=[w(-3.6, 1.2, k="j")]), rooms=([(5, "live"), (6, "kitchen")], [(5, "bed"), (6, "live")]))
    q += a + block(5.4, .2, 4.8, 8.6, 2.9, F, c, {**S[0], "mats": dict(f=br, r=br)}, f=[w(0, 1.1, 1.9, .3, k="w")], r=[w(-2.6, .9, 1.6, k="w"), w(0, 1.1, 1.6, k="w"), w(2.4, 1.1, 1.6, k="w")], l=[d(2.2, 1.6, 2.3)], rooms=[(1, "home")], ceil=None) + it.slab(3.01, 7.79, -4.09, 4.49, F + 2.9, .15, "Wood") + block(5.4, .2, 4.8, 8.6, 2.5, z2, W + "5f3828", {**S[1], "mats": {}}, f=[w(0, 2.0, 1.3, .7, k="w")], r=[w(-2.6, 1.2, 1.3, k="j"), w(0, 1.2, 1.3, k="j"), w(2.4, 1.2, 1.3, k="j")], b=[w(0, 1.2, k="j")], rooms=[(1, "bed")], floor=None)
    del it.ROOMS[-1]
    q += [plane((-8.6, -2.6, z2 - .35), (2.6, -2.6, z2 - .35), (3.2, -.7, z2 + .35), (-7.8, -.7, z2 + .35), R, .1), plane((2.2, -5.4, z2 - .35), (8.6, -5.4, z2 - .35), (7.9, -4.0, z2 + .3), (3.0, -4.0, z2 + .3), R, .1), plane((8.7, -5.4, z2 - .35), (8.7, 5.4, z2 - .35), (7.7, 4.6, z2 + .3), (7.7, -4.2, z2 + .3), R, .1), plane((2.2, -2.6, z2 - .35), (2.2, -5.4, z2 - .35), (3.1, -4.1, z2 + .3), (3.1, -.7, z2 + .35), R, .1), plane((-8.7, 6, z2 - .35), (-8.7, -2.6, z2 - .35), (-7.7, -.7, z2 + .3), (-7.7, 5.2, z2 + .3), R, .1)]
    q += [B(x, -2.3, F, .34, .34, 2.7, c) for x in (-7.6, -5.2, -2.6, 0)] + [B(2.6, y, F, .34, .34, 2.7, c) for y in (-3.4, -4.9)] + hip(10.8, 6, 1.9, z2 + 2.5, R, .8, x=-2.4, y=2.2) + hip(4.8, 8.6, 1.6, z2 + 2.5, R, .8, x=5.4, y=.2)
    q += steps(-3.0, -4.9, 9, F)[:0] + steps(-3, -4.9, 7, F) + lounge(-5.8, -1.4, F, 0) + furniture(-1.6, -1.6, F, 0, "8a5a38") + lounge(1.6, -1.5, F, 0, "e2d8c4", 1.1)
    palm = [N.geo.sweep([(3.0, -5.8, 0), (3.05, -5.8, 1.4), (3.0, -5.75, 3.0)], .12, 8, "Bark#b0a48e").nocol()] + ([g for g in __import__("ultra").palm_crown(3.0, 1.9, .5, 1.5, 12, 26, "#8fbf6a")] if N.HD else [__import__("ultra").big_leaf(1.9, .22, 1.7, 1.0 - .12 * i, "#9fc46a", 5).rot("Z", 137.5 * i) for i in range(9)])
    for g_ in palm[1:]:
        g_.move(3.0, -5.8, 0 if N.HD else 3.0)
    return q + nc(palm) + [g for x in (-7.8, -6.6, 1.4, 4.4, 5.8, 7.2) for g in bush(x, -5.2, .1, 1.3, "fern")] + pot(.9, -5.2, .3, 1.1) + jar(-6.0, -5.3, .3, .8) + bush(8.2, -3.8, 0, 1.6)


TITLES = """เรือนไทยหลังเล็ก|เรือนไทยระเบียงยาว|เรือนแฝดชานกลาง|กระท่อมไม้ไผ่|เรือนไทยสามหลังล้อมชาน|เรือนไทยมุขบันได|เรือนครัวไฟ|เรือนหมู่ขุนนาง|ยุ้งข้าวใต้ถุนสูง|เรือนไทยศาลาหน้า|เรือนแพ|บ้านริมน้ำสีฟ้า|เรือนไทยริมน้ำ|บ้านขนมปังขิงริมน้ำ|บ้านชาวประมง|เรือนแถวริมน้ำ|บ้านเสาสูงริมน้ำ|บ้านสวนริมน้ำ|บ้านไม้สีน้ำเงิน|คฤหาสน์ริมน้ำ|กระท่อมปลายนา|บ้านครึ่งปูนครึ่งไม้|บ้านชั้นเดียวหลังคาน้ำเงิน|บ้านไม้ใต้ถุนสูง|บ้านยาวชาวนา|บ้านไม้สีเหลือง|บ้านระเบียงสังกะสี|บ้านเพิงหมาแหงน|ยุ้งฉาง|บ้านสองชั้นระเบียงโค้ง|ห้องแถวไม้โบราณ|ตึกแถวอาร์ตเดโค|ตึกจีนหน้าจั่ว|บ้านขนมปังขิงสีชมพู|ตึกโคโลเนียล|ตึกแถวสามชั้น|ร้านกาแฟไม้|ตึกหัวมุมโค้ง|ห้องแถวอิฐ|บ้านคหบดี|บ้านชั้นเดียวทรงปั้นหยา|บ้านไทยร่วมสมัยยกพื้น|บ้านอิฐลานลั่นทม|บ้านกล่องสวนดาดฟ้า|บ้านไม้เฉลียงรอบ|บ้านทรอปิคอล|บ้านปูนเปลือย|บ้านจั่วกระจก|ทาวน์เฮาส์อิฐช่องลม|บ้านสวนหลังใหญ่""".split("|")


def add(P):
    for k, g in leaves().items():                                              # first: made without dice
        P.add("leaf_" + k, (lambda k: lambda: leaves()[k])(k), "prop", l1=(.05, .6), l2=(.3, .4), solid=False)

    def make(i):
        def f():
            begin()
            return flat(globals()[f"h{i:02d}"]())
        return f
    for i in range(1, 51):
        P.add(f"h{i:02d}", make(i), "building", (2.8, 2.8, 2.5), l1=(.75, .45), l2=(1.9, .22), house=i, title=TITLES[i - 1], **({"river": True} if 11 <= i <= 20 else {}))
