"""The fifteen people of the town (and a grandmother), drawn after the user's three sheets: who wears what. -> Person(parts, hold, height)
Generic invented faces; pendants are plain plates, no holy pictures."""
import numpy as np
from wardrobe import *  # noqa: F401,F403
from wardrobe import AY, AZ, FX, SHOE, SIDES, Body, Hair, _mirror, barefoot, boots, cloth, decorate, denim, face, gs, head_parts, jeans, laces, leatherboot, line, loafers, outline, patchon, placket, pocket, rigid, sandals, shaft, sneakers, sole, tank, tear, upper, whiskers  # noqa: E501
from folk import C0, PI, Head, Part, ball, blossom, box, dirt, drape, fbm, folds, frond, hx, ink, lathe, lay, leafy, mix, n3, only, over, pakama, plain, pw, ridge, rope, rotm, scatter, skinpaint, spire, st2, step, stripes, sweep, tube, unit, w_arm, w_foot, w_head, w_hips, w_leg, w_torso, weave  # noqa: E501

ALLP = {}


class Cast:
    def __init__(s, parts, hold=(), height=1., tint=()):
        s.parts, s.hold, s.height, s.tint = parts, list(hold), height, tint


def character(fn):
    ALLP[fn.__name__] = fn
    return fn


# ---------------------------------------------------------------- shared bits
def shins(b, z0=.52, z1=.075, tattoo=None):
    sk = skinpaint(b.tone, b.seed + 3, tattoo=tattoo)

    def p(q):
        col, h = sk(q)
        P = q.P
        k = gs(P[..., 2] - .50, .035) * step(-.2, .7, np.cos(q.a))                          # the kneecap, the shin, the ankles
        h = h + .0035 * k + .0020 * gs(P[..., 2] - .30, .12) * gs(q.a, .25)
        h = h + .0035 * gs(P[..., 2] - .092, .014) * gs(np.abs(q.a) - 1.5, .35)
        return mix(col, hx(b.tone) * [1.05, .84, .76], k * .35), h
    return [Part(lambda u, v, g=g: b.legs(z0 + (z1 - z0) * v, (u - .5) * 2 * PI, 0., g), (32, 34), p, w_leg(sd), "Skin", 3, 1., low=.38, far=.2) for sd, g in SIDES]


def chestskin(b, z0=1.16, z1=1.49, tattoo=None):
    sk = skinpaint(b.tone, b.seed, tattoo=tattoo)

    def p(q):
        col, h = sk(q)
        X, z, fr = np.abs(q.P[..., 0]), q.P[..., 2], q.P[..., 1] < .018
        c = .5 * fr * gs(z - (1.418 + .13 * (X - .03)), .0065) * step(.012, .03, X) * step(.15, .11, X)
        c2 = .5 * fr * gs(z - (1.404 + .13 * (X - .03)), .009) * step(.02, .05, X)
        mid = fr * gs(X, .006) * step(1.40, 1.36, z) * step(1.14, 1.22, z)
        return col * (1 - .06 * c2 - .05 * mid)[..., None], h + .0010 * c - .0008 * c2 - .0008 * mid
    return p if z0 is None else b.torso(p, z0, z1, 0., lay_="Skin", slot=3)


def opening(z0, k, tone, seed=0, z1=1.50):
    """A wedge of bare skin in front, from the height z0 upwards, k = half width per metre."""
    sk = skinpaint(tone, seed)

    def f(q, col, h):
        P = q.P
        d = np.where(P[..., 1] < 0, (P[..., 2] - z0) * k - np.abs(P[..., 0]), -1.)
        m = step(-.0018, .0018, d)
        c2, h2 = sk(q)
        sh = np.exp(-np.clip(d, 0, 1) / .005) * m
        rim = np.exp(-(d / .0035) ** 2) * (1 - m)
        return mix(col * (1 - .0 * rim)[..., None], c2 * (1 - .45 * sh)[..., None], m), h * (1 - m) + (h2 - .002) * m + .0008 * rim
    return f


def fray(z, c="#8d98a4", w=.012):
    """Worn white threads at the lower end."""
    def f(q, col, h):
        ax = q.P[..., 2] if np.ptp(q.P[..., 2]) > .1 else np.abs(q.P[..., 0])
        m = step(z + w, z, ax) * step(.35, .6, n3(st2(q.s, 0 * q.s), 420, 5) + .25)
        return mix(col, hx(c), m * .75), h + .001 * m * n3(st2(q.s, 0 * q.s), 500, 3)
    return f


def sweepstrap(pts, N, w, c, fn, lay_="Leather", th=.003, lv=0, res=24):
    return Part(sweep(pts, w / 2, th / 2, ups=N, n=5), (12, res), c if callable(c) else plain(c), fn, lay_, 0, .8, low=.5, far=.34, lv=lv)


def webbing(c, stitch=None):
    def p(q):
        col = hx(c) * (.78 + .44 * n3(st2(q.s, q.t), 480, 2))[..., None] * (.85 + .3 * fbm(q.P, 20, 3, 3))[..., None]
        e = np.abs(np.abs(q.u - .5) - .17)
        if stitch:
            col = mix(col, hx(stitch), step(.02, .01, e) * stripes(q.t, .006, .6, .1) * .7)
        return col, .0
    return p


def watchstrap(b, sd, c="#17181a"):
    return b.watch(sd, c)


def cargo(b, paint, z=.62, w=.10, h=.15, d=.018, off=.022, slot=2, sides=SIDES):
    """Bellows pockets with a flap on the outside of the thighs."""
    o = []
    for sd, g in sides:
        def f(u, v, g=g):
            c = box((0, 0, 0), (w, d, h), .008, puff=.006)(u, v)
            zz = z + c[..., 2]
            a = 1.35 + c[..., 0] / .088
            return b.legs(zz, a, off + np.clip(-c[..., 1], -.016, 1) * 1. + d / 2 - .006, g)

        f.st = lambda u, v: (lambda c: (c[..., 0] + .3, c[..., 2] + z))(box((0, 0, 0), (w, d, h), .008)(u, v))

        def pt(q):
            col, r = paint(q)
            x, y = (q.u), q.P[..., 2] - z
            fl = y - (h / 2 - .046)
            m = step(-.0006, .0006, fl)
            col = col * (1 - .5 * np.exp(-((fl + .0015) / .0022) ** 2))[..., None]
            edge = step(.0011, .0005, np.abs(np.abs(y) - h / 2 + .006)) + step(.0011, .0005, np.abs(fl - .005))
            return mix(col, col * 1.5, np.clip(edge, 0, 1) * .5), r + .003 * m
        o.append(Part(f, (28, 10), pt, w_leg(sd), "Fabric", slot, 1., low=.5, far=.4))
        fl = lambda u, v, g=g: b.legs(z + h / 2 - .006 - .046 * v, 1.35 + (u - .5) * (w + .010) / .088, off + d + .006 + .004 * np.sin(v * PI), g)  # noqa: E731
        o.append(Part(fl, (10, 4), pt, w_leg(sd), "Fabric", slot, 1., wrap=False, hint=(g, 0, 0), lv=1, low=.5))
    return o


def tubeband(b, z, off, h, paint, fn=None, lay_="Fabric", slot=1, res=(64, 8), thick=.006, lv=0):
    """A ring round the body: hem, rolled waistband."""
    return Part(lambda u, v: b.surf((u - .5) * 2 * PI, z + h * (v - .5), off + thick * np.sqrt(np.clip(1 - (2 * v - 1) ** 2, 0, 1))), res, paint, fn or rigid(w_torso, (0, 0, z)), lay_, slot, 1., low=.4, far=.24, lv=lv)


def binoculars(c=(0, -.165, 1.19), s=1., col="#23272a", worn="#8d6f45"):
    c = np.array(c, float)
    o = []
    R = rotm("X", 6)

    def p(q):
        m = step(.55, .75, fbm(q.P, 45, 4, 4))
        return mix(hx(col) * (.7 + .6 * n3(q.P, 300, 2))[..., None], hx(worn), m * .55), 0.
    for g in (-1, 1):
        pr = np.array([[0, -.058], [.017, -.058], [.027, -.056], [.028, -.020], [.0235, -.012], [.0225, .018], [.0165, .030], [.0160, .048], [.0185, .050], [.0185, .062], [0, .062]]) * s
        o.append(Part(lathe(pr, c + [g * .031 * s, 0, 0], R), (20, 10), p, rigid(w_torso, c), "Rubber", 0, 1.2, low=.55, far=.4, share="bino"))
    o.append(Part(box(c + [0, 0, .004], (.030 * s, .022 * s, .050 * s), .006), (12, 5), p, rigid(w_torso, c), "Rubber", 0, 1., lv=1))
    return o


def neckstrap(b, x, zc, z1, c="#1d1b18", w=.014, off=.03):
    """From the thing at the height z1 up over the shoulders and round the neck."""
    o = []
    for g in (-1, 1):
        L = [b.at(("f", g * x, z1), off), b.at(("f", g * (x + .018), (z1 + 1.40) / 2), off - .006), b.at(("f", g * (x + .032), 1.395), .020)]
        P = [p for p, _ in L] + [np.array([g * .074, .014, 1.498]), np.array([g * .042, .078, 1.508]), np.array([0, .088, 1.510])]
        N = [n for _, n in L] + [np.array([g * .6, 0, .8]), np.array([g * .3, .8, .4]), np.array([0, 1, .3])]
        o.append(Part(sweep(P, w / 2, .0014, ups=N, n=4), (8, 28), webbing(c), w_torso, "Leather", 0, .7, low=.5, far=.34, share="nst"))
    return o


def blade(p, top, bot, tilt=0., c="#5b2d1e", grip="#6a4427", metal=None, w=.046, steel=False):
    """A long knife in a leather sheath at the belt (right hip). p = place of the mouth of the sheath."""
    p = np.array(p, float)
    R = rotm("Y", tilt)
    fn = rigid(w_hips, p + [0, 0, -.05])
    k = lambda x, z: p + R @ np.array([x, 0, z])  # noqa: E731

    def lp(q):
        col = hx(c) * (.65 + .6 * fbm(q.P, 34, 3, 4))[..., None]
        e = np.abs(np.abs(q.a) - PI / 2)
        return mix(col, hx("#b98f5e"), step(.16, .08, np.abs(e - .38)) * stripes(q.t, .007, .6, .1) * .7), .001 * step(.5, .9, fbm(q.P, 60, 5, 2))

    def gp(q):
        return hx(grip) * (.7 + .5 * fbm(q.P, (90, 90, 14), 3, 3))[..., None], 0.
    o = [Part(sweep([k(0, .004), k(0, -bot * .5), k(.004, -bot * .85), k(.010, -bot)], w / 2, .010, up=(0, -1, 0), n=2.6, taper=lambda v: np.interp(v, [0, .7, .9, 1], [1, 1.12, .95, .35])), (14, 20), lp, fn, "Leather", 0, 1.1, low=.5, far=.4),
         Part(sweep([k(0, 0), k(0, top * .5), k(-.004, top)], .0135, .0115, up=(0, -1, 0), taper=lambda v: np.interp(v, [0, .1, .5, .9, 1], [.9, 1.1, .95, 1.2, .9])), (12, 12), gp, fn, "Wood", 0, 1.1, low=.6, far=.5)]
    if metal:
        o += [Part(box(k(0, .006), (.060, .016, .010), .004, R), (12, 4), plain(metal), fn, "Steel", 0, 1., lv=1), Part(ball(k(-.004, top + .004), (.016, .013, .010)), (12, 8), plain(metal), fn, "Steel", 0, 1., lv=1)]
    else:
        o.append(Part(sweep([k(-.02, .002), k(.02, .002), k(.02, -.014), k(-.02, -.016), k(-.02, -.030), k(.02, -.032)], .007, .007), (8, 30), rope("#c2a06a", .010), fn, "Straw", 0, .7, lv=1))
    return o


def pouch(b, a, z, c, size=(.075, .038, .10), flap=.5, off=.022, button="#9a8a63", lay_="Fabric", fn=None):
    """A box at the belt, at the angle a (0 = front, positive = the person's left)."""
    p, n = b.surf(np.array(a), np.array(z), off + size[1] / 2), None
    R = rotm("Z", np.degrees(a))
    w = rigid(fn or w_hips, p)

    def pt(q):
        L = (q.P - p) @ R
        col = hx(c) * (.72 + .5 * fbm(q.P, 30, 3, 4))[..., None]
        y = L[..., 2] - size[2] * (.5 - flap) + .010 * np.cos(L[..., 0] / size[0] * 6)
        fr = L[..., 1] < 0
        col = col * (1 - .55 * fr * np.exp(-((y + .0012) / .002) ** 2))[..., None]
        bt = fr * step(.0062, .0050, np.hypot(L[..., 0], y - .011))
        col = mix(col, hx(button), bt)
        e = np.minimum(size[0] / 2 - np.abs(L[..., 0]), size[2] / 2 - np.abs(L[..., 2]))
        return mix(col, col * 1.6, step(.0012, .0005, np.abs(e - .005)) * stripes(L[..., 0] + L[..., 2], .006, .6, .1) * .6), .0024 * fr * step(-.0006, .0006, y) + .001 * bt
    return Part(box(p, size, .011, R, .004), (28, 8), pt, w, lay_, 0, 1., low=.5, far=.3)


def radio(p, fn, R=np.eye(3), s=1.):
    p = np.array(p, float)

    def pt(q):
        L = (q.P - p) @ R / s
        fr = L[..., 1] < -.008
        col = np.broadcast_to(hx("#1c1e20"), q.P.shape) * (.8 + .5 * n3(q.P, 200, 3))[..., None]
        g = fr * (L[..., 2] < .012) * (L[..., 2] > -.040) * (np.abs(L[..., 0]) < .018) * stripes(L[..., 2], .0065, .45, .1)
        scr = fr * (L[..., 2] > .018) * (L[..., 2] < .036) * (np.abs(L[..., 0]) < .017)
        return mix(mix(col, hx("#050505"), g), hx("#55604f"), scr), -.0012 * g
    return [Part(box(p, np.array([.050, .028, .098]) * s, .006, R), (28, 8), pt, fn, "Plastic", 0, 1.4, low=.5, far=.3),
            Part(sweep([p + R @ np.array([-.015, 0, .045]) * s, p + R @ np.array([-.015, 0, .085]) * s, p + R @ np.array([-.017, 0, .150]) * s], .0042 * s, taper=lambda v: np.interp(v, [0, .4, .45, 1], [1.3, 1.3, .8, .7])), (8, 10), plain("#161718"), fn, "Rubber", 0, .8, low=.6, lv=1),
            Part(lathe([(0, 0), (.006, 0), (.006, .010), (0, .010)], p + R @ np.array([.014, 0, .048]) * s), (10, 3), plain("#2a2c2e"), fn, "Plastic", 0, .8, lv=2)]


def carabiner(p, fn, c="#b9bec2", s=1., up=(0, -1, 0)):
    p = np.array(p, float)
    L = [(0, 0), (.013, -.006), (.016, -.030), (.011, -.056), (0, -.062), (-.010, -.054), (-.012, -.020), (-.009, -.004)]
    return Part(sweep([p + np.array([x, 0, z]) * s for x, z in L], .0036 * s, closed=True, up=up), (8, 32), plain(c), fn, "Steel", 0, .8, low=.5, lv=1)


def coil(c, R, r, n, rx, rz, tint="#b5854f", ax=1, seed=1, fn=w_torso, squash=1., res=40, pitch=.018, lv=0):
    """Loops of rope hanging at the place c: n loops of radii rx, rz, a little out of line."""
    rng = np.random.default_rng(seed)
    o = []
    for i in range(n):
        a = np.arange(14) * 2 * PI / 14
        k = (i - (n - 1) / 2)
        j = rng.normal(0, .006, 3)
        q = np.stack([rx * (1 + .03 * k) * np.sin(a), k * r * 1.5 * squash + 0 * a + .006 * np.sin(a * 2 + i), rz * (1 + .035 * (i % 3)) * np.cos(a) - .012 * (i % 3)], -1) + j
        o.append(Part(sweep(q @ R.T + np.array(c, float), r, closed=True, up=tuple(R @ np.array([0, 1, 0]))), (8, res), rope(tint, pitch), fn, "Straw", 0, .7, low=.5, far=.4, share="coil", lv=lv))
    return o


def grip_space(sd):
    """A thing drawn upright around the origin of the hanging fist -> the T-pose of that hand."""
    g = 1 if sd == "l" else -1

    def put(f):
        def h(u, v):
            L = f(u, v)
            x, y, z = L[..., 0], L[..., 1], L[..., 2]
            return np.stack([g * .800 - g * z, AY - .004 + y, AZ - .030 + g * x], -1)
        h.k = getattr(f, "k", None)
        return h
    return put


def held(sd, L):
    """L = Parts in the space of the fist."""
    put = grip_space(sd)
    o = []
    for p in L:
        f0, paint = p.f, p.paint
        o.append(Part(put(f0), p.res, _local(paint, f0), only(f"hand_{sd}"), p.layer, p.slot, p.den, p.wrap, p.lv, p.keys, p.share, None if p.hint is None else _hint(p.hint, sd), p.low, p.far, p.lift))
    return o


def _hint(h, sd):
    g = 1 if sd == "l" else -1
    return (-g * h[2], h[1], g * h[0])


def _local(paint, f0):
    def p(q):
        q.P = f0(q.u, q.v)
        return paint(q)
    return p


def sh(f, res, paint, lay_="Fabric", **k):
    return Part(f, res, paint, None, lay_, k.pop("slot", 0), k.pop("den", 1.), **k)


def shirtcollar(b, paint, **k):
    return b.collar(paint, **k)


def patchwork(z, *fs):
    return fs


# ---------------------------------------------------------------- sheet 1
@character
def farmer():
    b = Body(cinch=.985, sh=.97, waist=.93, arm=.90, leg=.95, muscle=.35, tone="#96603f", neck=.92, seed=1)
    ind = cloth("#2b3a56", .0045, .30, .40, joints=[(1.02, .07, .9), (1.24, .05, .4), (.44, .05, .8)], seed=1, fade="#7f93ad", low=(.95, .80))

    def frogs(q, col, h):
        P = q.P
        fr = P[..., 1] < 0
        col, h2 = line(np.where(fr, P[..., 0], 1), col, h, None, .0015, .003)
        return col, h2
    top = decorate(ind, frogs, opening(1.385, .55, b.tone), pocket(.085, 1.285, .085, .085, thread="#8a9ab0"), patchon(-.085, 1.10, .060, .055, "#34476a", thread="#c9c3b0"), patchon(-.075, .93, .05, .05, "#24324c", thread="#c9c3b0"))
    b.add(b.neckpart(skinpaint(b.tone, 3, age=.8)), b.arm(skinpaint(b.tone, 2, age=.5), .40))
    b.add(b.torso(decorate(top, fray(.835)), .835, 1.492, .019, flare=.016, res=(72, 60)), b.sleeve(decorate(ind, fray(0)), .470, .017, .004, .008))
    b.add(Part(tube([(0, .016, 1.440, .150, .142), (0, .012, 1.462, .134, .132), (0, .008, 1.490, .126, .130), (0, .008, 1.488, .118, .122)], n=2.), (36, 8), decorate(ind, opening(1.40, .75, b.tone)), w_torso, "Fabric", 1, 1., far=.3))
    for i, z in enumerate((1.375, 1.285, 1.190, 1.095)):
        y = [b.surf(np.array(0.), np.array(z), .026)[1]]
        b.add(Part(sweep([b.at(("f", x, z + .004 * np.sin(x * 90)), .0225)[0] for x in np.linspace(-.042, .042, 7)], .0042, .0032, up=(0, -1, 0), taper=lambda v: 1 + .45 * np.cos(v * 4 * PI)), (8, 20), rope("#cdbb95", .006), w_torso, "Straw", 0, .8, lv=1, low=.5, share="frog"), Part(ball((0, y[0], z), (.0062, .005, .0062)), (10, 8), plain("#d9c8a2"), rigid(w_torso, (0, 0, z)), "Straw", 0, .8, lv=1, share="knob"))
    b.add(b.sash(z=.985, x=.070, tail=.30, off=.032))
    tr = cloth("#2f2d2c", .0055, .18, .55, joints=[(.50, .07, .8), (.32, .05, 1.)], seed=3, fade="#77706a", low=(.60, .25))
    b.add(b.trousers(tr, .300, .012, .018, .012, ankle=.012), shins(b, .40, .20))
    rub = lambda q: dirt(q, hx("#4a5050") * (.75 + .4 * fbm(q.P, 20, 3, 4))[..., None], .75, "#8a7452", 12, (.16, .0))  # noqa: E731
    b.add(upper(SHOE, lambda q: (rub(q), .0), "Rubber", share="shoe"), shaft(b, .285, .019, lambda q: (rub(q), .002 * stripes(q.P[..., 2] - .27, .03, .3, .1) * (q.P[..., 2] > .25)), "Rubber", .004), sole(0, .028, plain("#3a3a36"), .007))
    b.add(b.hands())
    # the woven fish basket on its strap
    c = np.array([-.245, .060, .990])
    fn = rigid(w_hips, c + [0, 0, .1])
    b.add(Part(lathe([(0, -.155), (.055, -.150), (.092, -.110), (.108, -.050), (.104, .010), (.078, .060), (.056, .085), (.060, .100), (.066, .108), (.058, .108), (.048, .09), (0, .07)], c, rotm("Y", -6), (.82, 1, 1), sharp=False), (32, 26), weave("#b08a54", .012, .010), fn, "Straw", 0, 1.1, low=.5, far=.3))
    b.add(b.strap([("s", -.97, 1.06), ("f", -.150, 1.20), ("f", -.120, 1.35), ("t", -.112), ("b", -.120, 1.34), ("b", -.150, 1.20), ("s", -1.1, 1.05)], .030, .004, .030, weave("#b4935f", .008, .006), "Straw"))
    # head
    H = b.head()
    hr = Hair(H, "#4a4642", grey=.75, grey_c="#b9b4aa", high=-.004)
    b.add(head_parts(H, face(b.tone, 1, "#6a645c", .9, "#8e5546", stub=.25, old=1., smile=.45, shade=(hr.mask(), "#4a4642", .8)), b.tone))
    b.add(hr.cap(.006), hr.finish([*hr.down(90, lambda a: np.interp(abs(a), [0, 1.0, 1.3, 1.9, 3.2], [1.70, 1.66, 1.600, 1.585, 1.545]), off=.006, w=.012, th=.005, th0=(.55, .74), wave=.003, skip=lambda a: abs(a) < 1.12), *whiskers(H, hr, 60, "mous", 3, 1.1), *whiskers(H, hr, 40, "goat", 4, .7)]))
    hat = weave("#c29a5c", .013, .010, .55, .002)
    rng = np.random.default_rng(3)

    def cone(u, v):
        a = (u - .5) * 2 * PI
        r, z = np.interp(v, [0, .06, .20, .30, .80, .84, 1], [0, .012, .030, .070, .195, .197, .150]), np.interp(v, [0, .06, .20, .30, .80, .84, 1], [1.842, 1.840, 1.812, 1.778, 1.690, 1.684, 1.712])
        w = 1 + .05 * np.sin(a * 3 + 1) * v + .022 * np.sin(a * 11) * step(.4, .8, v)
        return np.stack([r * w * np.sin(a), -.008 - r * w * np.cos(a), z + .010 * np.sin(a * 2 + .6) * v + .004 * np.sin(a * 7) * v], -1)
    b.add(Part(cone, (64, 30), hat, only("head"), "Straw", 0, 1., low=.4, far=.22, lift=1.5))
    L = []
    for i in range(34):
        a = i / 34 * 2 * PI + rng.normal(0, .05)
        r0 = .193 * (1 + .05 * np.sin(a * 3 + 1))
        p = np.array([r0 * np.sin(a), -.008 - r0 * np.cos(a), 1.688 + .010 * np.sin(a * 2 + .6)])
        d = np.array([np.sin(a), -np.cos(a), -.3 - rng.random()])
        L.append(Part(sweep([p, p + d * .010 + rng.normal(0, .003, 3), p + d * (.016 + .020 * rng.random())], .0035, .002), (5, 6), plain("#b48d52"), only("head"), "Straw", 0, .6, lv=1, share="fr", low=.7))
    b.add(L)
    # a sheaf of rice
    rng = np.random.default_rng(5)
    R = []
    for i in range(46):
        a, q = rng.random() * 2 * PI, np.sqrt(rng.random())
        d = np.array([np.cos(a) * q, np.sin(a) * q * .8 - .25, 0]) * .13
        gold = i % 5 != 0
        l = .30 + .16 * rng.random() if gold else .22 + .1 * rng.random()  # noqa: E741
        P = [np.array([d[0] * .10, d[1] * .10, .09 + .03 * rng.random()]), d * .12, d * .45 + [0, 0, -.10], d * (1.0) + [0, 0, -.20], d * 1.25 + [0, -.01, -l]]
        cs = ("#c99a3a", "#dcb14f", "#b98a2e") if gold else ("#8fa544", "#a9b65a", "#7d933a")
        R.append(sh(sweep(P, .0035, .0016, up=(0, -1, 0), taper=lambda v: np.interp(v, [0, .7, 1], [1, 1.2, .1])), (4, 10), plain(cs[2] if gold else cs[i % 3]), "Straw", den=.5, lv=0 if i % 3 == 0 else 1, share=f"st{gold}", low=.8, far=.8, lift=0))
        if gold:
            def ear(q):
                k = stripes(q.t + .003 * np.round(q.u * 4) % 1, .0075, .55, .2)
                return mix(hx("#9a6f22"), hx("#e6bd5e"), k) * np.ones((*q.u.shape, 3)), .0
            R.append(sh(sweep([P[2] + [0, 0, -.02], P[3], P[4], P[4] + d * .12 + [0, -.006, -.05]], .0085, .006, taper=lambda v: np.sin(np.clip(v * .9 + .08, 0, 1) * PI) ** .5 * (1 + .25 * np.sin(v * 70))), (6, 26), ear, "Straw", den=.8, lv=0 if i % 3 == 0 else 1, share="ear", low=.6, far=.45, lift=0))
    R.append(sh(sweep([(.02, 0, 0), (0, -.02, 0), (-.02, 0, 0), (0, .02, 0)], .005, closed=True), (6, 16), rope("#9a8a4a", .006), "Straw", den=.5, lv=1))
    return Cast(b.P, held("r", R), .97)


@character
def mechanic():
    b = Body(True, .98, .96, .96, 0, .98, .93, .95, .55, "#ba7f54", seed=2)
    rib = cloth("#d39a25", .0030, .15, .30, joints=[(1.10, .06, 1.), (1.20, .04, .5)], seed=2, fade="#f0cf7a", gc="#54453a")

    def ribs(q, col, h):
        s_ = stripes(q.s, .0052, .5, .3)
        sm = sum(gs(np.hypot(q.P[..., 0] - x, q.P[..., 2] - z), r) * step(.35, .6, fbm(q.P, 40, 6, 4)) for x, z, r in ((-.035, 1.205, .035), (.02, 1.130, .05), (.07, 1.17, .02)))
        return mix(col * (.90 + .14 * s_)[..., None], hx("#3a3029"), np.clip(sm, 0, 1) * .7 * (q.P[..., 1] < 0)), h + .0006 * s_
    b.add(b.neckpart(skinpaint(b.tone, 3)), b.arm(skinpaint(b.tone, 2, freckle=.3)))
    b.add(b.torso(tank(b, decorate(rib, ribs), chestskin(b, None), 1.345, .125, 1.37, "#6b5a3a", .072, .006), 1.00, 1.49, .002, slot=1))
    nv = cloth("#2d3040", .0060, .25, .45, joints=[(.50, .07, .9), (.15, .06, 1.), (.80, .05, .6)], seed=4, fade="#6c7284", low=(.55, .08))
    b.add(b.trousers(decorate(nv, pocket(-.085, .800, .105, .130, thread="#7a8096")), .135, .012, .020, .014, ankle=.014), cargo(b, nv, .60, .105, .15, off=.024))
    # the upper half of the coverall, tied round the hips
    b.add(tubeband(b, 1.005, .018, .060, nv, slot=2, thick=.018), tubeband(b, .965, .020, .060, nv, slot=2, thick=.020))

    def flap(u, v):
        a = .75 + u * (2 * PI - 1.5)
        return b.surf(a, .985 - .135 * v * (1 - .5 * np.cos(a) ** 2 * (np.cos(a) > 0)), .030 + .020 * v + .006 * np.sin(a * 9) * v)
    b.add(Part(flap, (60, 12), nv, w_hips, "Fabric", 2, 1., wrap=False, low=.4, far=.25))
    p = b.at(("f", .045, .985), .045)[0]
    b.add(Part(ball(p, (.036, .024, .030)), (24, 14), nv, rigid(w_torso, (0, 0, .97)), "Fabric", 2, 1., low=.45))
    for dx, l, k in ((.030, .22, 1), (-.045, .26, -1)):  # noqa: E741
        b.add(Part(sweep([p + [0, 0, 0], p + [dx * .7, -.004, -.05], p + [dx * 1.3, .004, -.13], p + [dx * 1.5, .012, -l]], .030, .010, up=(0, -1, 0), n=2.4, taper=lambda v: np.interp(v, [0, .2, .8, 1], [.5, .9, 1.1, 1.05])), (16, 18), nv, w_hips, "Fabric", 2, 1., low=.45, far=.35))
    rag = decorate(cloth("#c5ad95", .004, .2, .6, seed=8), lambda q, c, h: (mix(c, hx("#8a5c4c"), step(.5, .42, n3(q.P, 75, 9)) * .6), h))
    c0 = b.surf(np.array(.95), np.array(.93), .045)
    b.add(Part(lambda u, v: c0 + np.stack([(u - .5) * .085 * (.5 + v) + .010 * np.sin(v * 5), -.014 + .012 * np.sin(u * 9) * (.3 + v) - .010 * v, -.235 * v - .018 * np.sin(u * 7) * v], -1), (16, 16), rag, w_hips, "Fabric", 0, 1., wrap=False, hint=(.3, -1, 0), low=.45, far=.3))
    for i, (x, c, h_) in enumerate(((-.118, "#b9bcbd", .055), (-.095, "#b8502e", .045), (-.066, "#c0271f", .060))):
        q = b.legs(np.array(.855), np.array((abs(x) - .1) / .09), .030, -1)
        b.add(Part(sweep([q, q + [0, -.002, h_ * .6], q + [0, -.002, h_]], .0075 if i else .0045, .0065, taper=lambda v: np.interp(v, [0, .4, .5, 1], [.6, .6, 1.2, 1.1])), (8, 10), plain(c), w_hips, "Plastic" if i else "Steel", 0, .8, lv=1, low=.6))
    b.add(boots(b, "#33291f", .215, "#8b6f4a", .7), b.hands(), b.watch("l"), b.bangles("r", [(.665, .0036, "#5a1f1c"), (.680, .0032, "#2a1c16"), (.694, .0036, "#6e2a22")]), b.necklace(1.335))
    H = b.head()
    hr = Hair(H, "#1d1511", seed=2, high=-.002)
    K = np.array([0, .085, 1.735])
    b.add(head_parts(H, face(b.tone, 2, "#1d120d", .95, "#b2564c", smile=1., make=.55, smut=.55, fr=.5, tilt=1.5, shade=(hr.mask(), "#1d1511", .9)), b.tone, ring="#d9b455"))
    wisps = hr.strands([[H.at(g * .55, np.array(.80 * PI), .004), H.at(g * .80, np.array(.68 * PI), .010), H.at(g * 1.0, np.array(.52 * PI), .010), H.at(g * 1.05, np.array(.40 * PI), .014) + [0, 0, -.02 - .01 * i]] for g in (-1, 1) for i in range(4)])
    b.add(hr.cap(.006), hr.finish([*hr.back_to(K, 84, w=.014), *hr.tail(K + [0, .015, 0], 46, .27, .055, .016, (-.030, .070, 0), .016, .28), *wisps]))
    rib_ = lambda q: (pakama(q, "#a02c2a", "#d9a58e"), .0)  # noqa: E731
    a = np.arange(10) * 2 * PI / 10
    b.add(Part(sweep(K + [0, -.004, 0] + np.stack([.030 * np.sin(a), .008 * np.cos(a * 2), .030 * np.cos(a)], -1), .012, .009, closed=True, up=(0, 1, 0)), (10, 28), rib_, only("head"), "Fabric", 0, 1., low=.5))
    st = plain("#b4b8ba", n=.25)

    def spanner(u, v):
        return box((0, 0, 0), (.016, .007, .26), .003)(u, v) + [0, 0, -.085]
    W = [sh(spanner, (16, 6), st, "Steel", den=1.), sh(sweep([(.020, 0, -.232), (0, 0, -.212), (-.020, 0, -.232), (0, 0, -.252)], .0085, .0055, closed=True, up=(0, 1, 0), n=3), (8, 24), st, "Steel", den=1., low=.6, far=.5), sh(box((.012, 0, .052), (.011, .009, .030), .003, rotm("Y", 20)), (12, 4), st, "Steel"), sh(box((-.012, 0, .052), (.011, .009, .030), .003, rotm("Y", -20)), (12, 4), st, "Steel")]
    return Cast(b.P, held("r", W), .955)


def hawaiian(q):
    """Green shirt: towers, palms and flowers."""
    s, t = q.s, q.t
    col = np.broadcast_to(hx("#2f5a50"), q.P.shape) * (.82 + .3 * fbm(q.P, 12, 3, 3))[..., None]
    col = lay(col, scatter(s + .03, t, .17, 3, spire(.125, "#c87f2e", "#6e3f18"), .3, .8))
    col = lay(col, scatter(s, t + .05, .115, 7, frond(.085, "#b9a05c"), .6, .8))
    col = lay(col, scatter(s + .05, t + .02, .105, 9, blossom(.034, "#ecc987", "#c9742c", 5), .7, .9))
    return col


@character
def islander():
    b = Body(False, 1.12, 1.16, 1.16, .30, 1.06, 1.14, 1.08, .85, "#a9693f", neck=1.14, seed=3)
    sk = skinpaint(b.tone, 2)
    wh = cloth("#d8d0c0", .0032, .2, .35, joints=[(1.05, .08, .8)], seed=3)
    b.add(b.neckpart(sk), b.arm(sk), shins(b), b.torso(tank(b, wh, chestskin(b, None), 1.345, .14, 1.42, None, .080, .006), .93, 1.49, .003, slot=0))
    hw = cloth("#2f5a50", .0050, .12, .22, hawaiian, joints=[(1.00, .08, .8), (1.22, .05, .4)], seed=3, fade="#a8b8a0")
    op = lambda z: np.interp(z, [.80, .95, 1.10, 1.25, 1.38, 1.47], [.42, .34, .30, .34, .46, .55])  # noqa: E731
    b.add(b.torso(decorate(hw, pocket(.120, 1.275, .095, .105)), .815, 1.487, .022, op, res=(76, 60), flare=.018, hang=.014), b.sleeve(hw, .405, .024, .016), b.collar(hw, .50, .052, big=.008, off=.014))
    b.add(b.sash(z=.975, x=-.012, tail=.25, off=.018, h=.06))
    je = decorate(denim("#3f5468", joints=[(.80, .08, .7)], seed=5, grime=.45, low=(.62, .44)), jeans(), fray(.435, "#b9c0c4", .016), tear(.125, .535, .075, .030, b.tone))
    b.add(b.trousers(je, .435, .020, .020, 0, fray=.022))
    b.add(barefoot(b, b.tone), sandals(b, "#33261d"), b.hands(), b.watch("l"), b.necklace(1.285, "#1b1510", "#6f6a5c", .0028))
    b.add(coil((-.158, .0, 1.285), rotm("Z", 74), .0115, 8, .135, .240, "#a87c4a", fn=w_torso, squash=.72))
    b.add(blade((-.135, -.165, .905), .115, .21, 14, "#5a3220", "#7a4f2c", None, .052))
    H = b.head()
    hr = Hair(H, "#15110f", seed=3, high=-.004)
    b.add(head_parts(H, face(b.tone, 3, "#15100d", 1.35, "#96523f", stub=.55, old=.25, smile=.15, shade=(hr.mask(), "#15110f", .9)), b.tone))
    b.add(hr.cap(.020, curls=.006), hr.finish([*hr.down(210, lambda a: np.interp(abs(a), [0, .6, 1.1, 1.5, 3.2], [1.722, 1.715, 1.672, 1.630, 1.575]), off=.019, w=.015, th=.009, th0=(.62, .99), curl=.0085, rand=.012, jit=.35), *whiskers(H, hr, 110, "mous", 3, 1.5)]))
    return Cast(b.P, [], 1.02)


def florals(ground, petal, heart, leaf, cell=.105, r=.040, seed=4):
    def p(q):
        col = np.broadcast_to(hx(ground), q.P.shape) * (.84 + .3 * fbm(q.P, 14, 3, 3))[..., None]
        col = lay(col, scatter(q.s, q.t + .03, cell * .8, seed + 1, leafy(.055, leaf, petal), .7, .55))
        return lay(col, scatter(q.s, q.t, cell, seed, blossom(r, petal, heart, 5), .6, .95))
    return p


def ikat(q):
    """Woven skirt: bands of small ornaments in red, gold and violet."""
    t, s = q.P[..., 2], q.s
    base = np.broadcast_to(hx("#4a1f2f"), q.P.shape) * (.85 + .3 * n3(q.P, (200, 200, 30), 3))[..., None]
    p = .066
    k = np.floor(t / p)
    y = (t / p) % 1
    tone = np.array([hx("#6e2438"), hx("#3d2136"), hx("#7c2f2c")])[(k.astype(int)) % 3]
    col = mix(base, tone, .8)
    zig = np.abs(((s / .024) % 1) - .5) * 2
    col = mix(col, hx("#c08a3a"), step(.06, .03, np.abs(y - .5 - .16 * (zig - .5))) * .85 + step(.05, .02, np.abs(y - .5 + .20 * (zig - .5))) * .6)
    col = mix(col, hx("#d9a94e"), step(.022, .010, np.abs(y - .06)) + step(.022, .010, np.abs(y - .94)) + stripes(s, .008, .5, .1) * step(.035, .02, np.abs(y - .84)) * .8 + stripes(s, .008, .5, .1) * step(.035, .02, np.abs(y - .16)) * .8)
    return mix(col, base, step(.72, .78, t) * .8)


def sarong(b, paint, z1=.245, off=.014, slot=2):
    def f(u, v):
        a = (u - .5) * 2 * PI
        z = .985 + (z1 - .985) * v
        P = b.surf(a, np.maximum(z, .86), off)
        k = np.clip((.86 - z) / .6, 0, 1)
        w, d = np.interp(k, [0, .3, 1], [.0, .004, .006]), np.interp(k, [0, .4, 1], [0, .0, .006])
        pl = .012 * k * np.sin(a * 6 + .5) * (np.cos(a) > 0) + .006 * k * np.sin(a * 11)
        P = np.stack([P[..., 0] * (1 - .06 * k) + w * np.sin(a) + pl * np.sin(a), .012 + (P[..., 1] - .012) * (1 - .04 * k) - d * np.cos(a) - pl * np.cos(a), z + 0 * a], -1)
        m = step(.985, 1, v)
        P[..., :2] = P[..., :2] * (1 - .05 * m[..., None])
        return P
    from wardrobe import w_dress
    return Part(f, (80, 60), paint, w_dress, "Fabric", slot, 1., low=.36, far=.2)


@character
def auntie():
    return _auntie()


@character
def grandma():
    return _auntie(True)


def _auntie(old=False):
    b = Body(True, 1.10, 1.14, 1.34, .36, 1.18, 1.16, 1.08, .6, "#c0875c" if not old else "#a9744d", neck=1.14, seed=4, bust=1.15, who="grandma" if old else "auntie")
    sk = skinpaint(b.tone, 2, age=.5 if old else .1)
    fl = florals("#a84a44", "#f0cfae", "#c98a4a", "#7c2f34") if not old else florals("#d9d2c2", "#7c93b4", "#d9b45e", "#5f7a5a", .07, .022)
    ct = cloth("#a84a44", .0045, .1, .15, fl, joints=[(1.05, .08, .7), (1.22, .05, .5)], seed=4)
    b.add(b.neckpart(sk), b.arm(sk, .30), shins(b, .40))
    b.add(b.torso(decorate(ct, placket(0, "#e9dcc0", 5, 1.0, 1.34), opening(1.365, .42, b.tone)), .865, 1.496, .019, flare=.014), b.sleeve(ct, .400, .022, .012), b.collar(ct, .34, .046, off=.010))
    b.add(sarong(b, decorate(cloth("#4a1f2f", .004, .08, .15, ikat, seed=4))))
    if not old:
        dn = denim("#242c3c", fold=.0035, seed=6, grime=.5, wear=.22)

        def border(q, c, h):
            e = np.minimum(np.minimum(q.u, 1 - q.u) * q.s.ptp() if hasattr(q.s, "ptp") else np.minimum(q.u, 1 - q.u) * np.ptp(q.s), np.minimum(q.v, 1 - q.v) * np.ptp(q.t))
            return mix(c, hx("#9a4a3c"), step(.0052, .0045, e) * .8), h + .002 * step(.0055, .0045, e)

        def bib(u, v):                                                         # from the breast to above the knees
            z = 1.335 - .775 * v
            wd = np.interp(z, [.56, .60, .95, 1.06, 1.20, 1.335], [1.20, 1.32, 1.34, 1.24, .74, .58])
            a = (u - .5) * 2 * wd
            P = b.surf(a, np.maximum(z, .88), .027 + .020 * step(1.10, .98, z))
            k = np.clip((.88 - z) / .32, 0, 1)
            P[..., 1] += -.016 * k + .008 * k * np.sin(a * 7)
            P[..., 2] = z
            return P
        b.add(Part(bib, (56, 52), decorate(dn, border, pocket(-.105, .790, .130, .140, thread="#b0452f"), pocket(.100, .790, .135, .140, thread="#c0472f"), pocket(0., 1.235, .10, .0)), w_dressy(b), "Fabric", 0, 1.1, wrap=False, hint=(0, -1, 0), low=.42, far=.22))
        for g in (-1, 1):
            b.add(b.strap([("f", g * .085, 1.325), ("f", g * .088, 1.39), ("t", g * .085), ("b", g * .070, 1.36), ("b", g * .02, 1.16)], .020, .003, .026, webbing("#262f40"), "Fabric", res=22))
        b.add(tubeband(b, 1.045, .024, .022, dn, slot=0, thick=.003, lv=1))
        rag = cloth("#cdb79a", .005, .2, .5, lambda q: mix(np.broadcast_to(hx("#cdb79a"), q.P.shape), hx("#a06a52"), step(.44, .36, n3(q.P, 90, 9)) * .6), seed=8)
        c0 = b.surf(np.array(-.42), np.array(.90), .066)
        b.add(Part(lambda u, v: c0 + np.stack([(u - .5) * .075 * (.7 + .7 * v), -.012 + .010 * np.sin(u * 9) * (.3 + v), .030 - .215 * v - .02 * np.sin(u * 7) * v], -1), (16, 16), rag, w_hips, "Fabric", 0, 1., wrap=False, hint=(0, -1, 0), low=.45, far=.3))
        q0 = b.surf(np.array(-.40), np.array(.86), .070)
        b.add(Part(sweep([q0, q0 + [0, -.004, .08], q0 + [.010, -.010, .15]], .0042, .0026), (8, 10), plain("#b5b7b5"), w_hips, "Steel", 0, .8, lv=1), Part(lathe([(0, -.014), (.014, -.010), (.022, .0), (.021, .0), (.013, -.008), (0, -.011)], q0 + [.012, -.018, .165], rotm("X", 70)), (18, 6), plain("#c4c6c4"), w_hips, "Steel", 0, .8, lv=1))
        for i in range(2):
            b.add(Part(sweep([q0 + [-.022 - .012 * i, 0, 0], q0 + [-.024 - .012 * i, -.004, .075]], .0036, .0022), (6, 6), plain("#b5b7b5"), w_hips, "Steel", 0, .6, lv=1))
        p = b.surf(np.array(.42), np.array(.875), .050)
        b.add(Part(ball(p, (.032, .018, .034), 2.4), (18, 12), lambda q: (mix(hx("#c8321e") * (.7 + .6 * n3(q.P, 160, 3))[..., None], hx("#e6ded6"), step(p[2] + .008, p[2] + .016, q.P[..., 2]) * .8), .0), rigid(w_hips, p), "Plastic", 0, 1., lv=1))
    else:
        shawl = lambda q: (pakama(q, "#4f6a8a", "#e0d8c6") * (.85 + .25 * fbm(q.P, 30, 2, 3))[..., None], folds(q, .005, 30, 4, 4))  # noqa: E731
        b.add(b.strap([("f", -.085, 1.00), ("f", -.095, 1.25), ("t", -.095), ("b", -.100, 1.25), ("b", -.10, 1.02)], .070, .008, .030, shawl, "Fabric", res=36))
    b.add(barefoot(b, b.tone), sandals(b, "#2a211c", "slide"), b.hands(), b.bangles("l", [(.680, .0028, "#dcb04a"), (.692, .0028, "#dcb04a")], "Gold"), b.bangles("r", [(.676, .0026, "#dcb04a"), (.686, .0026, "#dcb04a"), (.696, .0026, "#dcb04a")], "Gold"))
    H = b.head()
    hr = Hair(H, "#2a2320" if not old else "#8e8a84", grey=.45 if not old else .95, grey_c="#8c857c" if not old else "#d6d3cc", seed=4, high=-.001)
    b.add(head_parts(H, face(b.tone, 4, "#2a1d16" if not old else "#77706a", .75, "#a4524a", old=.45 if not old else 1., smile=.55, make=.2, shade=(hr.mask(), "#3a322d", .8)), b.tone, ring="#dcb04a"))
    K = np.array([0, .030, 1.795])
    wisps = hr.strands([[H.at(g * 1.0, np.array(.70 * PI), .006), H.at(g * 1.15, np.array(.58 * PI), .012), H.at(g * 1.2, np.array(.47 * PI), .012), H.at(g * 1.2, np.array(.42 * PI), .016) + [0, 0, -.012 * i]] for g in (-1, 1) for i in range(3)])
    b.add(hr.cap(.010), hr.finish([*hr.back_to(K, 92, w=.018, off=.009), *hr.bun(K + [0, .006, .012], .036, 26), *wisps]), hr.ball(K + [0, .006, .012], .030))
    b.add(Part(sweep([K + [-.075, -.012, .020], K + [0, -.014, .022], K + [.090, -.010, .034]], .0028, taper=lambda v: np.interp(v, [0, .9, 1], [.6, 1, 1.7])), (8, 10), plain("#6a4020"), only("head"), "Wood", 0, .8, lv=1))
    # the rice basket
    c = np.array([0, 0, -.150])
    bam = weave("#bd8f4c", .012, .012)
    open_ = lambda q: (lambda c_, h: (mix(c_, hx("#5a3c1c"), np.clip(stripes(q.s + q.t, .026, .42, .1) * stripes(q.s - q.t, .026, .42, .1), 0, 1) * .8), h))(*bam(q))  # noqa: E731
    L = [sh(lathe([(0, -.085), (.088, -.085), (.092, -.075), (.092, .030), (0, .030)], c), (36, 10), open_, "Straw", low=.5, far=.35), sh(lathe([(.096, .024), (.098, .034), (.094, .044), (.080, .064), (.045, .078), (0, .082)], c), (36, 10), bam, "Straw", low=.5, far=.35)]
    a = np.arange(16) * 2 * PI / 16
    for z, r in ((-.080, .0055), (.026, .0060), (.040, .0050)):
        L.append(sh(sweep(c + np.stack([.095 * np.sin(a), .095 * np.cos(a), z + 0 * a], -1), r, closed=True), (6, 36), rope("#a87c3e", .012), "Straw", den=.6, lv=1, share="hoop"))
    L.append(sh(sweep([c + [0, -.094, .02], c + [0, -.085, .09], c + [0, -.040, .145], c + [0, 0, .152], c + [0, .040, .145], c + [0, .085, .09], c + [0, .094, .02]], .0055), (8, 26), rope("#9c6f36", .012), "Straw", den=.7, low=.6, far=.5))
    return Cast(b.P, held("r", L) if not old else [], .935 if not old else .90)


def w_dressy(b):
    """An apron: on the body above, with the skirt below."""
    from wardrobe import w_dress

    def w(P):
        k = np.clip((.94 - P[:, 2]) / .06, 0, 1)[:, None]
        return w_torso(P) * (1 - k) + w_dress(P) * k
    return w


@character
def rider():
    b = Body(False, .97, .93, .92, 0, .95, .88, .92, .4, "#c48d64", neck=.90, seed=5)
    sk = skinpaint(b.tone, 2)
    nv = cloth("#1f2633", .0042, .2, .15, joints=[(.44, .05, 1.1), (.56, .03, 1.2), (1.02, .07, .8)], seed=5, fade="#66718a")
    b.add(b.neckpart(sk), b.arm(sk, .58), b.torso(nv, .900, 1.492, .010, sim=False), b.sleeve(nv, .600, .010, .004, .003))

    def refl(q, c, h):
        P = q.P
        z = P[..., 2]
        m = step(.0006, -.0006, np.abs(z - 1.165) - .0175) + step(.0006, -.0006, np.abs(z - 1.395) - .015) * (np.abs(P[..., 0]) > .060)
        tape = hx("#c9cdcb") * (.82 + .22 * stripes(P[..., 0] + z, .004, .5, .2) * 1 + .15 * (fbm(P, 60, 3, 3) - .5))[..., None]
        fr = P[..., 1] < 0
        c, h = mix(c, tape, np.clip(m, 0, 1)), h + .0012 * np.clip(m, 0, 1)
        zipm = fr * step(.0075, .0065, np.abs(P[..., 0]))
        c = mix(c, hx("#17181b"), zipm)
        c = mix(c, hx("#8d9092"), fr * step(.0030, .0024, np.abs(P[..., 0])) * stripes(z, .0042, .5, .1))
        # the edge binding of the arm holes and the lower end
        e = np.minimum(.152 - np.abs(P[..., 0]) + .5 * np.clip(1.25 - z, 0, 1), z - .943)
        return mix(c, hx("#20242c"), step(.0055, .0045, e) * (z < 1.45)), h
    ves = cloth("#e0601c", .0035, .15, .25, joints=[(1.04, .07, .7)], seed=6, fade="#f6a064", gc="#5a4636")
    zp = lambda cx, cz, w: lambda q, c, h: (mix(c, hx("#1b1c1f"), (q.P[..., 1] < 0) * step(.0045, .0035, np.abs(q.P[..., 2] - cz)) * (np.abs(q.P[..., 0] - cx) < w / 2)), h)  # noqa: E731
    vp = decorate(ves, pocket(.082, 1.275, .085, .095, thread="#3a2a20"), pocket(-.085, 1.265, .060, .105, thread="#3a2a20"), pocket(.085, 1.030, .125, .135, thread="#3a2a20"), pocket(-.085, 1.030, .125, .135, thread="#3a2a20"), zp(.082, 1.310, .08), zp(.085, 1.085, .115), zp(-.085, 1.085, .115), refl)

    def vestcut(z):                                                                          # narrow at the shoulders: under the sleeve it dives into the body
        return 0
    b.add(Part(lambda u, v: _vest(b, u, v, .942, 1.484, .024, .150), (80, 60), vp, w_torso, "Fabric", 1, 1.15, low=.38, far=.2))
    je = decorate(denim("#5a5c5c", joints=[(.50, .06, 1.), (.14, .06, 1.1), (.80, .05, .6)], seed=7, fade="#b5b6b0", grime=.3), jeans(), tear(-.110, .545, .070, .026, b.tone), tear(.112, .330, .060, .016, b.tone))
    b.add(b.trousers(je, .060, .013, .012, 0, ankle=.010), b.belt("#3a332a", .972, .030, .015, "#8a8a84"))
    b.add(sneakers(b, "#22262a", lace="#e6dfcf"), b.hands(), b.watch("l", "#15161a"))
    # the bag and its strap from the left shoulder to the right hip
    can = decorate(cloth("#665f42", .004, .25, .35, seed=9, fade="#a59c78"), lambda q, c, h: (c, h))
    c = np.array([-.190, -.075, .985])
    b.add(b.strap([("s", -.72, 1.055), ("f", -.120, 1.13), ("f", -.030, 1.25), ("f", .060, 1.37), ("t", .088), ("b", .060, 1.36), ("b", -.04, 1.22), ("b", -.13, 1.08), ("s", -1.15, 1.03)], .040, .004, .038, webbing("#6d6346", "#a89a70"), "Fabric", res=48))
    R = rotm("Z", -48) @ rotm("Y", -6)
    fn = rigid(w_torso, (0, 0, .96))
    b.add(Part(box(c, (.190, .072, .165), .030, R, .012), (36, 12), can, fn, "Fabric", 0, 1.1, low=.5, far=.34))
    b.add(Part(lambda u, v, c=c: (np.stack([(u - .5) * .200 * (1 - .12 * (2 * v - 1) ** 4 * (v > .5)), -.045 - .010 * np.sin(v * PI) + .035 * step(.14, 0, v), .088 - .105 * v + .018 * (2 * u - 1) ** 2 * v], -1)) @ R.T + c, (18, 12), can, fn, "Fabric", 0, 1.1, wrap=False, hint=R @ np.array([0, -1, .2]), low=.5, far=.34))
    b.add(Part(box(c + R @ np.array([0, -.056, -.030]), (.022, .006, .034), .003, R), (10, 4), plain("#3b3226"), fn, "Leather", 0, 1., lv=1))
    b.add(Part(sweep([(-.085, -.145, .955), (-.083, -.158, .935), (-.088, -.152, .915), (-.090, -.142, .935)], .0018, closed=True), (6, 20), plain("#b9bcbe"), w_hips, "Steel", 0, .8, lv=1), *[Part(box((-.085 + x, -.152, .895), (.010, .0025, .034), .002, rotm("Y", a)), (10, 3), plain("#b0a070" if a else "#b9bcbe"), w_hips, "Steel", 0, 1., lv=1) for x, a in ((-.008, 14), (.006, -10), (0, 0))])
    # scarf
    sc = cloth("#6a4450", .006, .2, .1, lambda q: mix(np.broadcast_to(hx("#6a4450"), q.P.shape), hx("#b9a2a0"), np.clip(stripes(q.s + q.t, .016, .2, .1) + stripes(q.s - q.t, .016, .2, .1), 0, 1) * .6), seed=3, along=40)
    a = np.arange(14) * 2 * PI / 14
    for i, (r, z, k) in enumerate(((.079, 1.463, .026), (.086, 1.448, .024), (.070, 1.486, .020))):
        b.add(Part(sweep(np.stack([(r + .006 * np.sin(a * 3 + i)) * np.sin(a) * 1.05, .006 - (r + .004) * np.cos(a), z - .020 * np.cos(a) * (1 + .4 * i) + .005 * np.sin(a * 2 + i)], -1), k * .62, k * .60, closed=True, twist=3. + i), (14, 48), sc, w_torso, "Fabric", 0, 1., low=.45, far=.28, share="scarf"))
    b.add(Part(sweep([(.030, -.088, 1.440), (.022, -.118, 1.405), (.030, -.130, 1.365)], .026, .010, up=(0, -1, 0), taper=lambda v: np.interp(v, [0, .4, 1], [.8, 1, .5])), (14, 12), sc, w_torso, "Fabric", 0, 1., low=.5, lv=1))
    H = b.head()
    hr = Hair(H, "#171311", seed=5, high=-.006)
    b.add(head_parts(H, face(b.tone, 5, "#17110e", 1.1, "#a8615a", stub=.22, fr=.6, tilt=1.3, shade=(hr.mask(), "#171311", .9)), b.tone, ring="#cfae62"))
    b.add(hr.cap(.014), hr.finish(hr.down(170, lambda a: np.interp(abs(a), [0, .35, .7, 1.05, 1.5, 2.1, 3.2], [1.692, 1.686, 1.668, 1.628, 1.598, 1.560, 1.520]), off=.018, flare=.007, flick=.008, w=.018, th=.007, th0=(.74, .99), wave=.005, wf=1.2, rand=.011, jit=.3, part=.25)))
    # an open-face helmet
    c = np.array([.035, -.035, -.175])
    Rh = rotm("X", -20)

    def shellf(u, v):
        a = (u - .5) * 2 * PI
        t = PI * np.interp(v, [0, .50, .56, .64, 1], [1, .36, .335, .35, .55])
        fr = step(.15, .75, np.cos(a))
        t = np.maximum(t, PI * (.35 + .28 * fr) * np.interp(v, [0, .5, .56, .64, 1], [0, 1, .96, 1, 1.]))
        r = np.interp(v, [0, .50, .56, .64, 1], [.125, .125, .121, .108, .105])
        return np.stack([r * np.sin(t) * np.sin(a) * .92, -r * np.sin(t) * np.cos(a) * 1.05, -r * np.cos(t)], -1) @ Rh.T + c

    def hp(q):
        chip = step(.62, .68, fbm(q.P, 34, 4, 5))
        col = mix(hx("#2f7f86") * (.8 + .35 * fbm(q.P, 12, 2, 3))[..., None], hx("#b9a88a"), chip * .7)
        return mix(col, hx("#1a1b1d"), step(.49, .50, q.v)), -.001 * chip
    L = [sh(shellf, (44, 28), hp, "Plastic", low=.5, far=.34)]
    L.append(sh(sweep([c + [-.11, 0, .02], c + [-.080, 0, .12], c + [-.03, .02, .178], c + [.04, .02, .12], c + [.10, 0, .02]], .010, .0015, up=(0, -1, 0), n=4), (8, 20), webbing("#1b1c1e"), "Fabric", lv=0, low=.6, far=.5))
    for g in (-1, 1):
        L.append(sh(lathe([(0, 0), (.010, 0), (.009, .004), (0, .005)], c + Rh @ np.array([g * .108, -.03, .0]), rotm("Y", g * 90)), (12, 3), plain("#b9bcbe"), "Steel", lv=1))
    return Cast(b.P, held("l", L), .99)


def _vest(b, u, v, z0, z1, off, half):
    """A sleeveless jacket: full round the chest, narrower over the shoulders."""
    a = (u - .5) * 2 * PI
    k = np.clip(v / .97, 0, 1)
    z = z0 + (z1 - z0) * k
    P = b.surf(a, z, off)
    lim = half + .5 * np.clip(1.27 - z, 0, 1)
    X = np.abs(P[..., 0])
    ex = np.clip(X - lim, 0, 1)
    P[..., 0] = np.sign(P[..., 0]) * (np.minimum(X, lim) + .15 * ex)
    m = np.clip((.02 - v) / .02, 0, 1)[..., None]
    c = np.array([0, .015, 0])
    return P * [1, 1, 1] - m * (P - c) * [.04, .04, 0]


# ---------------------------------------------------------------- sheet 2
@character
def scout():
    b = Body(False, .98, .90, .90, 0, .94, .90, .92, .5, "#966342", cinch=.965, neck=.90, seed=6)
    sk, tt = skinpaint(b.tone, 2), skinpaint(b.tone, 2, tattoo=lambda q: ink("wave", 3)(q) * step(.20, .21, np.abs(q.P[..., 0])) * step(.395, .385, np.abs(q.P[..., 0])))
    arm = lambda sd: tt if sd == "r" else sk  # noqa: E731
    arm.sided = True
    mesh = cloth("#54202c", .0045, .15, .25, joints=[(1.00, .08, 1.)], seed=6, fade="#8a4a54", extra=lambda q, c, h: (c * (1 - .30 * step(.0016, .0009, np.hypot((q.s % .0058) - .0029, (q.t % .0058) - .0029)))[..., None], h))

    def hem(q, c, h):
        m = step(.022, .020, q.P[..., 2] - .855)
        return mix(c, hx("#cbb894"), m * .9), h + .001 * m
    b.add(b.neckpart(sk), b.arm(arm), shins(b), b.torso(tank(b, decorate(mesh, hem), chestskin(b, None), 1.375, .140, 1.42, "#d6c6a4", .070, .010), .855, 1.49, .006, flare=.022, slot=1))
    b.add(b.sash(z=.965, x=.045, tail=.34, off=.030))
    sh_ = decorate(cloth("#4b4f54", .0055, .25, .5, joints=[(.60, .08, .9)], seed=7, fade="#8f9296", low=(.6, .32)), fray(.325, "#a7a59c", .016))
    b.add(b.trousers(sh_, .325, .014, .020, .002, fray=.030, ankle=.006), cargo(b, sh_, .58, .115, .15, off=.026))
    b.add(barefoot(b, b.tone), sandals(b, "#2c211b", "flip", .016), b.hands(), b.watch("l", "#17181a"), b.necklace(1.290, "#1b1510", "#a8894a"), binoculars((0.03, -.168, 1.125), .98, "#3a3228"), neckstrap(b, .035, 0, 1.165, "#1c1d22", .014, .040))
    H = b.head()
    hr = Hair(H, "#33261d", grey=.35, grey_c="#8d7a66", seed=6)
    b.add(head_parts(H, face(b.tone, 6, "#2a1d15", 1.1, "#8e5244", stub=.55, old=.45, shade=(hr.mask(), "#2b2019", .8), fr=.3), b.tone, ring="#cfae62"))
    b.add(hr.cap(.014), hr.finish([*hr.down(160, lambda a: np.interp(abs(a), [0, .5, .8, 1.1, 1.6, 3.2], [1.60, 1.57, 1.535, 1.505, 1.475, 1.455]), off=.016, flare=.014, wave=.014, wf=1.7, w=.017, th=.008, th0=(.80, .99), rand=.02, part=.12, jit=.3, clear=.95), *whiskers(H, hr, 60, "mous", 3, .9), *whiskers(H, hr, 36, "goat", 4, .6)]))
    return Cast(b.P, [], .985)


@character
def biker():
    b = Body(True, .98, .96, .95, 0, .98, .92, .97, .5, "#bd8359", seed=7)
    sk = skinpaint(b.tone, 2)
    tk = cloth("#26282c", .0035, .15, .1, joints=[(1.05, .07, .9)], seed=7, fade="#5a5e66")
    b.add(b.neckpart(sk), b.arm(sk, .58), b.torso(tank(b, tk, chestskin(b, None), 1.335, .125, 1.40, None, .080, .005), .93, 1.49, .003, slot=0))

    def lea(q):
        n = fbm(q.P, 26, 3, 4)
        cr = ridge(fbm(q.P, (36, 36, 60), 8, 4)) ** 6
        f = folds(q, .0045, 22, 5, 3) + drape(q, .002, 20, 3, 7)
        col = hx("#86131b") * (.62 + .7 * n)[..., None]
        col = mix(col, hx("#d8585a"), np.clip(f / .0045, 0, 1) * .45)
        return mix(col, hx("#3a0a0c"), cr * .6), f - .0010 * cr

    def knit(z0, z1):
        def f(q, c, h):
            ax = q.P[..., 2] if np.ptp(q.P[..., 2]) > .25 else np.abs(q.P[..., 0])
            m = step(z0 - .001, z0, ax) * step(z1 + .001, z1, ax)
            return mix(c, hx("#701018") * (.55 + .7 * stripes(q.s, .0055, .5, .3))[..., None], m), h * (1 - m) + .0016 * m * stripes(q.s, .0055, .5, .3)
        return f

    def zips(q, c, h):
        fr = q.P[..., 1] < .02
        for cx, cz, a, l in ((-.105, 1.315, .12, .060), (-.115, 1.100, 1.1, .085), (.115, 1.100, -1.1, .085)):  # noqa: E741
            x, z = q.P[..., 0] - cx, q.P[..., 2] - cz
            u, w = x * np.cos(a) + z * np.sin(a), -x * np.sin(a) + z * np.cos(a)
            m = fr * (np.abs(u) < l / 2)
            c = mix(c, hx("#1a0d0e"), m * step(.0055, .0045, np.abs(w)))
            c = mix(c, hx("#c9cbcc"), m * step(.0028, .0022, np.abs(w)) * stripes(u, .004, .55, .1))
        e = np.minimum(q.u, 1 - q.u) * np.ptp(q.s)
        c = mix(c, hx("#c9cbcc"), step(.0070, .0062, e) * step(.0018, .0024, e) * stripes(q.P[..., 2], .0045, .6, .1))
        return c, h
    op = lambda z: np.interp(z, [.93, 1.05, 1.25, 1.40, 1.47], [.62, .55, .46, .48, .55])  # noqa: E731

    def sl(q, c, h):                                                        # two cream stripes down the sleeve
        d = np.abs(np.abs(q.a - PI / 2) * .055 - .0135)
        m = step(.0092, .0084, d) * (np.abs(q.P[..., 0]) < .565)
        return mix(c, hx("#e2d3b4") * (.8 + .35 * fbm(q.P, 40, 4, 3))[..., None], m * (.75 + .25 * step(.35, .5, fbm(q.P, 60, 9, 3)))), h + .0012 * m

    def sho(q, c, h):
        P = q.P
        m = step(.0085, .0077, np.abs(np.abs(P[..., 1] - .006) - .0135)) * (np.abs(P[..., 0]) > .068) * (P[..., 2] > 1.385)
        return mix(c, hx("#e2d3b4") * (.8 + .3 * fbm(P, 40, 4, 3))[..., None], m), h + .0012 * m
    b.add(b.torso(decorate(lea, zips, sho, knit(.9, .975)), .935, 1.490, .024, op, "Leather", res=(76, 56), hang=.012), b.sleeve(decorate(lea, sl, knit(.575, .7)), .612, .021, -.004, .0, lay_="Leather"))
    b.add(Part(lambda u, v: _stand(u, v, .50, .070), (40, 8), lea, w_torso, "Leather", 1, 1., wrap=False, low=.45, far=.3))
    je = decorate(denim("#24242a", joints=[(.50, .06, 1.), (.24, .05, 1.1), (.80, .05, .6)], seed=7, fade="#62626c", grime=.25), jeans(), patchon(-.112, .550, .085, .095, "#6b6146"))
    b.add(b.trousers(je, .190, .006, .0, .003), b.belt("#3a2b20", .972, .036, .010, "#bdb7a8"))
    b.add(boots(b, "#2b2520", .255, "#4a4038", .5), b.hands(glove="#17161a"), b.necklace(1.330, "#1b1510", "#8a7c58", shape="disc"))
    for sd, g in SIDES:
        b.add(Part(lambda u, v, g=g: b.arms(.655 + .060 * v, (u - .5) * 2 * PI, .0045, g), (28, 6), plain("#1a191d", n=.5), w_arm(sd), "Leather", 0, 1., low=.5, far=.3))
    for z in (.640,):                                                       # strap round the right thigh
        b.add(Part(lambda u, v: b.legs(z + .030 * (v - .5) + .02 * np.sin((u - .5) * 2 * PI), (u - .5) * 2 * PI, .012, -1), (32, 3), webbing("#3a322a"), w_leg("r"), "Leather", 0, 1., low=.5, far=.3))
    b.add(pouch(b, -.95, .885, "#4a3c2c", (.080, .034, .115), lay_="Leather"), carabiner(b.at(("f", -.050, .955), .020)[0], w_hips, "#c2c5c6", 1.1))
    p = b.at(("f", -.050, .875), .022)[0]
    b.add(Part(box(p, (.022, .006, .034), .004), (12, 4), plain("#c8a24e"), w_hips, "Gold", 0, 1., lv=1))
    L = [b.at(("f", x, z), .018)[0] for x, z in ((-.050, .950), (-.085, .900), (-.125, .905), (-.155, .950))]
    b.add(Part(sweep(L, .0024, taper=lambda v: 1 + .5 * np.sin(v * 150)), (6, 60), plain("#a8743a"), w_hips, "Steel", 0, .6, lv=1, low=.6))
    H = b.head()
    hr = Hair(H, "#171312", seed=7, streak="#b8391c")
    b.add(head_parts(H, face(b.tone, 7, "#17110f", 1., "#93403a", make=1.1, tilt=1.7, fr=.3, shade=(hr.mask(), "#171312", .9)), b.tone, ring="#cfd0d0"))
    b.add(hr.cap(.014), hr.finish([*hr.down(190, lambda a: np.interp(abs(a), [0, .5, .75, .95, 3.2], [1.685, 1.680, 1.62, 1.530, 1.500]), off=.015, flare=.014, flick=.010, w=.018, th=.007, th0=(.84, .99), wave=.003, rand=.008, jit=.12, face=.62)]))
    gl = lambda q: (np.broadcast_to(hx("#15171a"), q.P.shape) * (1 + .8 * gs(q.v - .7, .1))[..., None], 0.)  # noqa: E731
    for g in (-1, 1):
        c = H.at(g * .34, np.array(.815 * PI), .024)
        R = rotm("Z", g * 16) @ rotm("X", -38)
        b.add(Part(ball(c, (.026, .006, .020), 2.5, R), (20, 10), gl, only("head"), "Plastic", 0, 1., low=.5, far=.4))
        b.add(Part(sweep([c + [g * .024, .004, 0], H.at(g * 1.0, np.array(.74 * PI), .022), H.at(g * 1.55, np.array(.62 * PI), .020)], .0025), (6, 12), plain("#131416"), only("head"), "Plastic", 0, .6, lv=1))
    c = H.at(0, np.array(.825 * PI), .024)
    b.add(Part(sweep([c + [-.008, 0, 0], c + [0, -.002, .003], c + [.008, 0, 0]], .003), (6, 6), plain("#131416"), only("head"), "Plastic", 0, .6, lv=1))
    return Cast(b.P, [], .96)


def _stand(u, v, op, r0, z0=1.445, h=.050):
    """A standing collar, open in front."""
    a = op + u * (2 * PI - 2 * op)
    k = np.interp(v, [0, .45, .5, .55, 1], [0, 1, 1.04, 1, .1])
    r = r0 + np.interp(v, [0, .45, .55, 1], [.012, .008, -.001, .003])
    return np.stack([r * np.sin(a), .012 - r * np.cos(a), z0 + h * k - .026 * np.clip(np.cos(a), 0, 1)], -1)


def goldflowers(q):
    s, t = q.s, q.t
    col = np.broadcast_to(hx("#33212a"), q.P.shape) * (.85 + .3 * fbm(q.P, 14, 3, 3))[..., None]
    col = lay(col, scatter(s, t, .052, 21, leafy(.060, "#7c4f17", "#b98634"), .8, .95))
    col = lay(col, scatter(s + .03, t + .04, .070, 23, leafy(.085, "#a87420", "#33212a"), .8, .95))
    col = lay(col, scatter(s + .06, t, .150, 25, blossom(.040, "#6f2226", "#b98634", 8), .6, .6))
    return lay(col, scatter(s, t + .07, .140, 27, blossom(.046, "#b07c26", "#5c1e1e", 9), .6, .6))


@character
def boss():
    b = Body(False, 1.10, 1.14, 1.22, .42, 1.05, 1.10, 1.02, .6, "#b67f58", neck=1.12, seed=8)
    sk = skinpaint(b.tone, 2, age=.3)
    gd = cloth("#33212a", .0055, .1, .05, goldflowers, joints=[(1.0, .1, .8), (1.22, .05, .5), (.45, .05, .8)], seed=8)
    b.add(b.neckpart(sk), b.arm(sk, .44))
    b.add(b.torso(decorate(gd, placket(0, "#2a1d16", 4, .90, 1.22), opening(1.225, .30, b.tone)), .800, 1.494, .022, flare=.020, res=(76, 64)), b.sleeve(gd, .505, .024, .008, .008), b.collar(gd, .46, .060, big=.010, off=.012))
    sl = cloth("#232226", .0035, .08, .03, joints=[(.14, .05, .9), (.80, .06, .6)], seed=9, fade="#55545c", extra=lambda q, c, h: (c * (1 + .5 * step(.03, .0, np.abs(q.a)) * (q.P[..., 2] < .85))[..., None], h + .0022 * np.exp(-(q.a / .05) ** 2) * (q.P[..., 2] < .85)))
    b.add(b.trousers(sl, .050, .016, .020, 0, ankle=.006), loafers(), b.hands(), b.necklace(1.290, "#d8ad4a", "#d8ad4a", .0042, off=.014, lay_="Gold", beads=46))
    b.add(shins(b, .15, .07))
    b.add(b.watch("l", "#c79a3c", "#e6dcc0"), b.bangles("r", [(.690, .0036, "#d8ad4a")], "Gold"))
    H = b.head()
    hr = Hair(H, "#3b3735", grey=.60, grey_c="#a9a59e", seed=8, high=.004)
    b.add(head_parts(H, face(b.tone, 8, "#2b2522", 1.3, "#965a4a", stub=.5, old=.8, shade=(hr.mask(), "#3b3735", .8)), b.tone))
    b.add(hr.cap(.012), hr.finish([*hr.back_to((0, .105, 1.645), 210, w=.021, th=.0035, off=.012), *hr.down(50, lambda a: np.interp(abs(a), [1.5, 3.2], [1.585, 1.535]), off=.012, w=.015, th0=(.55, .70), skip=lambda a: abs(a) < 1.55, rand=.01), *whiskers(H, hr, 70, "mous", 3, 1.1), *whiskers(H, hr, 60, "goat", 4, 1.05), *whiskers(H, hr, 150, "full", 6, 1.)]))
    gold = plain("#d8ad4a", n=.2)

    def orn(q):
        x = fbm(q.P, 90, 3, 3)
        return hx("#d3a641") * (.5 + .8 * ridge(x))[..., None], .003 * (ridge(x) - .5)
    L = [sh(sweep([(0, 0, .0), (0, 0, -.35), (0, 0, -.77)], .0095), (12, 12), lambda q: (hx("#5b2415") * (.6 + .8 * fbm(q.P, (60, 60, 5), 3, 4))[..., None], 0.), "Wood", low=.6, far=.5), sh(lathe([(.0100, -.075), (.016, -.070), (.014, -.055), (.020, -.03), (.0225, .0), (.021, .022), (.026, .030), (.022, .040), (0, .044)], (0, 0, 0)), (20, 16), orn, "Gold", low=.6, far=.4), sh(lathe([(0, -.79), (.011, -.79), (.0115, -.745), (.0095, -.743)], (0, 0, 0)), (12, 4), gold, "Gold", lv=1)]
    return Cast(b.P, held("r", L), 1.0)


@character
def bruiser():
    b = Body(False, 1.22, 1.20, 1.16, .16, 1.06, 1.28, 1.10, 1.25, "#aa714b", neck=1.28, seed=9)
    tt = skinpaint(b.tone, 2, tattoo=lambda q: np.maximum(ink("orn", 3)(q) * step(.30, .31, np.abs(q.P[..., 0])), ink("wave", 5)(q) * step(.30, .29, np.abs(q.P[..., 0]))) * step(.625, .615, np.abs(q.P[..., 0])) * step(.17, .18, np.abs(q.P[..., 0])))
    dt = cloth("#cdbfa4", .0035, .15, .6, joints=[(1.05, .08, .8)], seed=9, gc="#6e5236")
    b.add(b.neckpart(skinpaint(b.tone, 3)), b.arm(tt), b.torso(tank(b, dt, chestskin(b, None), 1.330, .135, 1.42, None, .085, .006), .93, 1.49, .003, slot=0))
    dn = decorate(denim("#26303e", joints=[(1.02, .08, .7)], seed=10, grime=.35), pocket(-.130, 1.300, .100, .110, .035, "#7c8796", "#b0a890"), pocket(.130, 1.300, .100, .110, .035, "#7c8796", "#b0a890"), pocket(-.140, 1.060, .100, .110, thread="#7c8796"), pocket(.140, 1.060, .100, .110, thread="#7c8796"), lambda q, c, h: line(q.P[..., 2] - 1.368, c, h, "#7c8796", two=True))
    op = lambda z: np.interp(z, [.85, 1.0, 1.25, 1.40, 1.47], [.62, .56, .50, .52, .58])  # noqa: E731
    b.add(b.torso(dn, .865, 1.488, .026, op, res=(76, 56), hang=.012), b.collar(dn, .56, .062, big=.012, off=.016))
    b.add(b.sleeve(decorate(denim("#26303e", seed=11), fray(0)), .200, .012, .002))
    rng = np.random.default_rng(4)
    L = []
    for sd, g in SIDES:
        for i in range(44):
            a = i / 44 * 2 * PI
            p = b.arms(np.array(.192), np.array(a), .018, g)
            o = np.array([g * 1., rng.normal(0, .5), rng.normal(0, .5)])
            L.append(Part(sweep([p, p + o * .010, p + o * (.014 + .018 * rng.random()) + [0, 0, -.006]], .0022, .0012), (4, 5), plain("#a9b2ba"), w_arm(sd), "Fabric", 0, .5, lv=1, share="thr", low=.8))
    b.add(L)
    ol = cloth("#4e4b33", .0065, .25, .5, joints=[(.50, .07, 1.), (.30, .05, 1.)], seed=12, fade="#8e8a68", low=(.55, .2))
    b.add(b.trousers(ol, .270, .014, .022, .014, ankle=.014), cargo(b, ol, .615, .125, .165, .022, off=.030), b.belt("#4c4a30", .975, .046, .018, "#9a927c", "Fabric"))
    b.add(boots(b, "#3a2f25", .275, "#a3231c", .6), b.hands(wraps="#cdbd9f"), b.necklace(1.300, "#15110e", "#8d7c58", .0042, beads=34))

    def wr(q):
        k = (np.abs(q.P[..., 0]) / .014 + .5 * np.sin(q.a)) % 1
        return hx("#cdbd9f") * (.72 + .3 * k)[..., None] * (.8 + .3 * fbm(q.P, 60, 4, 3))[..., None], .0012 * k
    b.add([Part(lambda u, v, g=g: b.arms(.625 + .098 * v, (u - .5) * 2 * PI, .004, g), (30, 10), wr, w_arm(sd), "Fabric", 0, 1., low=.5, far=.3) for sd, g in SIDES])
    b.add(blade((-.175, -.150, .930), .125, .255, 12, "#4f2018", "#6a3b22", "#b9a06a", .058))
    H = b.head()
    hr = Hair(H, "#171310", seed=9)
    b.add(head_parts(H, face(b.tone, 9, "#1c1410", 1.15, "#8e5040", stub=.5, old=.35, shade=(hr.mask(.010), "#4a3a30", .22)), b.tone))
    b.add(hr.finish([*whiskers(H, hr, 60, "goat", 4, 1.1), *whiskers(H, hr, 40, "mous", 3, .55)]))
    return Cast(b.P, [], 1.055)


@character
def runner():
    b = Body(True, .93, .90, .92, 0, .93, .86, .90, .35, "#ba8158", seed=10, bust=.85)
    sk = skinpaint(b.tone, 2)
    b.add(b.neckpart(sk), b.arm(sk), b.torso(tank(b, cloth("#22252a", .003, .1, .1, seed=7), chestskin(b, None), 1.345, .12, 1.40, None, .075, .005), .93, 1.49, .003, slot=0))
    te = cloth("#1f4f4d", .0055, .3, .35, joints=[(1.02, .08, .9)], seed=10, fade="#7aa39a")
    op = lambda z: np.interp(z, [.88, 1.0, 1.25, 1.40, 1.47], [.34, .36, .46, .50, .56])  # noqa: E731
    b.add(b.torso(decorate(te, pocket(-.105, 1.03, .09, .12), pocket(.105, 1.03, .09, .12)), .885, 1.488, .024, op, res=(76, 56), hang=.014, flare=.008), b.sleeve(decorate(te, fray(0)), .200, .012, .002))

    def hood(u, v):                                                         # thrown back: a fat roll round the neck that hangs on the back
        a = .62 + u * (2 * PI - 1.24)
        t = v * 2 * PI
        bk = np.clip(-np.cos(a), 0, 1) ** .8
        R = .100 + .022 * bk
        r1, r2 = .022 + .030 * bk, .018 + .046 * bk
        e = np.sin(np.clip(np.minimum(u, 1 - u) / .10, 0, 1) * PI / 2)
        return np.stack([(R + r1 * e * np.cos(t)) * np.sin(a) * 1.06, .012 + .010 * bk - (R + r1 * e * np.cos(t)) * np.cos(a) * .94, 1.440 + .018 * bk - .030 * np.clip(np.cos(a), 0, 1) + r2 * e * np.sin(t)], -1)
    b.add(Part(lambda u, v: hood(v, u), (20, 48), te, w_torso, "Fabric", 1, 1., low=.5, far=.3))
    gr = cloth("#4f4e4e", .0060, .25, .45, joints=[(.50, .08, .9), (.17, .05, 1.)], seed=13, fade="#908e88", low=(.5, .1))
    b.add(b.trousers(gr, .125, .014, .032, .024, ankle=.014), cargo(b, gr, .60, .115, .155, off=.038), b.belt("#3b3a3a", .975, .030, .018, "#6a6a66", "Fabric"), shins(b, .22))
    b.add(sneakers(b, "#2c5f5e", lace="#e6dfcf"), b.hands(), b.watch("l"), b.bangles("r", [(.680, .0045, "#1b1a1a")]))
    # chest bag
    og = decorate(cloth("#b8481f", .003, .25, .35, seed=12, fade="#e08a5c"), lambda q, c, h: (mix(c, hx("#2a1a14"), step(.0030, .0022, np.abs(q.P[..., 2] - 1.178 + .22 * (q.P[..., 0] - .03)))), h))
    c = np.array([.030, -.170, 1.150])
    R = rotm("Y", 12)
    fn = rigid(w_torso, (0, 0, 1.17))
    b.add(Part(box(c, (.165, .060, .100), .020, R, .008), (36, 10), og, fn, "Leather", 0, 1.1, low=.5, far=.34), Part(box(c + R @ np.array([0, -.034, -.014]), (.120, .018, .055), .009, R, .003), (28, 8), decorate(plain("#a83f1b", n=.4), lambda q, c_, h: (c_, h)), fn, "Leather", 0, 1., low=.5, lv=1))
    for x in (-.032, .032):
        b.add(Part(box(c + R @ np.array([x, -.046, -.004]), (.014, .006, .060), .002, R), (8, 4), plain("#5a2a18"), fn, "Leather", 0, .8, lv=1))
    b.add(b.strap([("f", -.045, 1.165), ("f", -.085, 1.30), ("t", -.092), ("b", -.060, 1.33), ("b", .06, 1.18), ("s", 1.2, 1.10), ("f", .125, 1.125), ("f", .095, 1.13)], .030, .004, .034, webbing("#8a4a30"), "Fabric", res=48))
    p = b.at(("f", -.118, 1.215), .050)[0]
    b.add(radio(p, rigid(w_torso, (0, 0, 1.2)), rotm("Y", -8) @ rotm("Z", -20), .95))
    b.add(carabiner(b.at(("f", -.105, .935), .026)[0], w_hips, "#c0c3c4", 1.25), Part(sweep([b.at(("f", -.105, .865), .03)[0], b.legs(np.array(.80), np.array(-.05), .05, -1), b.legs(np.array(.76), np.array(.1), .05, -1)], .0026), (6, 14), plain("#2a2a2a"), w_hips, "Steel", 0, .6, lv=1))
    p = b.legs(np.array(.735), np.array(.12), .056, -1)
    b.add(Part(lathe([(0, -.010), (.022, -.010), (.027, -.004), (.027, .004), (.022, .010), (0, .010)], p, rotm("X", 90)), (22, 6), lambda q: (mix(hx("#b8922f"), hx("#3a3420"), step(.017, .016, np.hypot(q.P[..., 0] - p[0], q.P[..., 2] - p[2])))*np.ones((*q.u.shape, 3)), 0.), rigid(w_hips, p), "Gold", 0, 1., lv=1))
    # headphones round the neck
    a = np.linspace(-2.2, 2.2, 11)
    b.add(Part(sweep(np.stack([.098 * np.sin(a), .010 + .085 * np.cos(a), 1.492 + .006 * np.cos(a)], -1), .008, .006, up=(0, 0, 1)), (10, 30), plain("#2a2826"), w_torso, "Plastic", 0, .8, low=.5, lv=0, far=.4))
    for g in (-1, 1):
        cc = np.array([g * .062, -.085, 1.452])
        Rr = rotm("Z", g * 30) @ rotm("X", 78)
        b.add(Part(lathe([(0, -.016), (.030, -.016), (.036, -.006), (.036, .006), (.030, .014), (.018, .018), (0, .016)], cc, Rr), (24, 8), lambda q, cc=cc, Rr=Rr: (mix(hx("#2b2927") * np.ones((*q.u.shape, 3)), hx("#a8842f"), step(.022, .020, np.hypot(*np.moveaxis(((q.P - cc) @ Rr)[..., :2], -1, 0))) * (((q.P - cc) @ Rr)[..., 2] > .008)), 0.), w_torso, "Plastic", 0, 1., low=.5, far=.4))
    H = b.head()
    hr = Hair(H, "#1a1311", seed=10)
    K = np.array([0, .018, 1.800])
    b.add(head_parts(H, face(b.tone, 10, "#1a110d", 1., "#a8564c", smile=.45, tilt=1.6, fr=.7, make=.35, shade=(hr.mask(), "#1a1311", .9)), b.tone, ring="#cfd0d0"))
    wisps = hr.strands([[H.at(g * .50, np.array(.82 * PI), .004), H.at(g * .72, np.array(.70 * PI), .012), H.at(g * .92, np.array(.52 * PI), .012), H.at(g * .98, np.array(.36 * PI), .018) + [0, 0, -.018 * i]] for g in (-1, 1) for i in range(5)], .0055)
    b.add(hr.cap(.007), hr.finish([*hr.back_to(K, 88, w=.014, off=.008), *hr.bun(K + [0, .004, .020], .040, 34, .8), *wisps]), hr.ball(K + [0, .004, .020], .032))
    return Cast(b.P, [], .945)


# ---------------------------------------------------------------- sheet 3
def fatigue(c, seed, **k):
    return cloth(c, .0055, .28, .5, seed=seed, **k)


@character
def ranger():
    b = Body(False, 1.0, .98, .96, 0, .98, .96, .98, .5, "#98633f", neck=.96, seed=11)
    sk = skinpaint(b.tone, 2)
    g1 = fatigue("#39402b", 11, joints=[(1.04, .08, .8), (1.22, .05, .5), (.45, .05, .9)], fade="#767c5a")
    b.add(b.neckpart(sk), b.arm(sk, .44))
    b.add(b.torso(decorate(g1, placket(0, "#2b2a1e", 5, 1.02, 1.32, thread="#6a7050"), opening(1.335, .40, b.tone), pocket(-.095, 1.275, .100, .110, .036, "#6a7050", "#2b2a1e"), pocket(.095, 1.275, .100, .110, .036, "#6a7050", "#2b2a1e")), .900, 1.494, .016), b.sleeve(g1, .480, .018, .004, .009), b.collar(g1, .42, .055, off=.010))
    tr = fatigue("#434530", 12, joints=[(.50, .07, 1.), (.32, .05, 1.1)], fade="#87886a", low=(.60, .22))
    b.add(b.trousers(tr, .300, .012, .018, .010, ankle=.012), cargo(b, tr, .610, .120, .155, off=.026), b.belt("#45341f", .975, .042, .018, "#9a8e6c"))
    # gaiters
    can = cloth("#7c6a47", .005, .2, .6, seed=14, low=(.25, .05))
    b.add(Part(sweep([(0, 0, 0), (1, 0, 0)], .001), (3, 1), can, w_torso, "Fabric", 0, .1, lv=2))
    b.P.pop()
    b.add(boots(b, "#4a3a28", .17, "#5a4a34", .85), shaft(b, .315, .024, decorate(can, lambda q, c, h: (c * (1 - .35 * step(.006, .003, np.abs(((q.P[..., 2] - .10) % .050) - .025)))[..., None], h + .0022 * step(.009, .007, np.abs(((q.P[..., 2] - .10) % .050) - .025)))), "Fabric", .004, z0=.115))
    b.add(b.sash(("#9a2f34", "#c98a86"), .955, .035, .22, .026, True, .03), b.hands(), b.watch("r", "#2a241c"), b.bangles("l", [(.690, .0045, "#201c18")]))
    b.add(b.strap([("f", -.085, .985), ("f", -.100, 1.25), ("t", -.108), ("b", -.095, 1.25), ("b", -.07, .985)], .034, .004, .026, webbing("#7d6b45"), "Fabric", res=36), b.strap([("f", .085, .985), ("f", .100, 1.25), ("t", .108), ("b", .095, 1.25), ("b", .07, .985)], .034, .004, .026, webbing("#7d6b45"), "Fabric", res=36))
    b.add(b.strap([("s", -.80, 1.03), ("f", -.110, 1.09), ("f", .0, 1.20), ("f", .065, 1.34), ("t", .078), ("b", .04, 1.33), ("b", -.07, 1.16), ("s", -1.15, 1.03)], .030, .004, .038, webbing("#6a5a3a"), "Fabric", res=48))
    b.add(pouch(b, -1.02, 1.000, "#7c6c47", (.150, .065, .150), .55, .020, fn=w_torso), pouch(b, .98, .960, "#5f4a2c", (.065, .034, .085), lay_="Leather"))
    b.add(binoculars((.030, -.170, 1.165), 1.), neckstrap(b, .030, 0, 1.205, "#4a3a26", .012, .042))
    b.add(blade((-.118, -.155, .930), .03, .20, 8, "#6b4426", "#4a2f1c", "#a8925c", .046), b.necklace(1.325, "#1b1510", "#6f6a5c", .0022))
    # rifle on the back
    c = np.array([-.170, .165, 1.16])
    R = rotm("Y", 9)
    wood = lambda q: (hx("#6a3a1e") * (.55 + .9 * fbm(q.P, (70, 70, 7), 3, 4))[..., None], 0.)  # noqa: E731
    fn = rigid(w_torso, (0, 0, 1.15))
    k = lambda x, y, z: c + R @ np.array([x, y, z])  # noqa: E731
    b.add(Part(sweep([k(.0, .05, -.470), k(0, .045, -.38), k(0, .020, -.22), k(0, .005, -.14), k(0, .0, .0), k(0, -.002, .22), k(0, -.002, .34)], .032, .018, up=(1, 0, 0), n=3, taper=lambda v: np.interp(v, [0, .1, .25, .36, .45, .8, 1], [1.35, 1.35, 1.0, .62, .85, .68, .5])), (14, 34), wood, fn, "Wood", 0, 1., low=.5, far=.4), Part(sweep([k(0, .012, -.10), k(0, .014, .10), k(0, .012, .46)], .0095, taper=lambda v: np.interp(v, [0, .3, .35, 1], [1.5, 1.4, 1., .85])), (10, 14), plain("#24262a"), fn, "Steel", 0, .8, low=.6, far=.5), Part(box(k(0, .035, -.05), (.018, .028, .10), .005, R), (12, 4), plain("#2b2d31"), fn, "Steel", 0, .8, lv=1), Part(box(k(0, .026, .44), (.005, .018, .012), .002, R), (8, 4), plain("#24262a"), fn, "Steel", 0, .8, lv=1))
    H = b.head()
    hr = Hair(H, "#1f1916", grey=.2, seed=11)
    b.add(head_parts(H, face(b.tone, 11, "#1f1713", 1.15, "#8a5040", stub=.5, old=.6, shade=(hr.mask(), "#1f1916", .8), smut=.3), b.tone))
    b.add(hr.cap(.007), hr.finish([*hr.down(70, lambda a: np.interp(abs(a), [0, 1.0, 1.4, 3.2], [1.70, 1.66, 1.60, 1.545]), off=.007, w=.013, th=.005, th0=(.55, .70), wave=.003, skip=lambda a: abs(a) < 1.05), *whiskers(H, hr, 80, "mous", 3, .95), *whiskers(H, hr, 24, "goat", 4, .5)]))
    hat = cloth("#454a30", .003, .3, .5, seed=15, fade="#8a8c68")

    def bucket(u, v):
        a = (u - .5) * 2 * PI
        r, z = np.interp(v, [0, .22, .30, .52, .56, .80, .83, 1], [0, .084, .095, .109, .113, .160, .160, .112]), np.interp(v, [0, .22, .30, .52, .56, .80, .83, 1], [1.808, 1.802, 1.792, 1.722, 1.712, 1.676, 1.671, 1.708])
        w = step(.55, .8, v)
        return np.stack([r * (1 + .03 * np.sin(a * 3) * w) * np.sin(a), -.006 - r * 1.10 * (1 + .03 * np.sin(a * 2 + 1) * w) * np.cos(a), z + (.014 * np.sin(a * 2 + .8) + .007 * np.sin(a * 5)) * w], -1)
    b.add(Part(bucket, (60, 34), decorate(hat, lambda q, c, h: (c * (1 - .3 * stripes(q.t, .011, .12, .1) * step(.55, .57, q.v) - .5 * np.exp(-((q.v - .55) / .01) ** 2))[..., None], h), lambda q, c, h: (mix(c, hx("#2c2e1e"), step(.032, .026, np.abs(q.v - .49))), h + .001 * step(.032, .026, np.abs(q.v - .49)))), only("head"), "Fabric", 0, 1., low=.42, far=.24))
    return Cast(b.P, [], .985)


@character
def medic():
    b = Body(True, .97, .96, 1., 0, .98, .94, .97, .45, "#c38a62", seed=12)
    sk = skinpaint(b.tone, 2, freckle=.3)
    bl = cloth("#5a6a85", .0050, .28, .22, joints=[(1.02, .08, .8), (1.22, .05, .5)], seed=12, fade="#a8b4c8")
    b.add(b.neckpart(sk), b.arm(sk, .28))
    und = cloth("#cdbfa6", .002, .1, .1, seed=3)

    def under(q, c, h):
        u, _ = und(q)
        m = (q.P[..., 1] < 0) * step(1.372, 1.368, q.P[..., 2] - .1 * np.abs(q.P[..., 0])) * step(0, .001, (q.P[..., 2] - 1.275) * .36 - .006 - np.abs(q.P[..., 0]))
        return mix(c, u, m), h
    b.add(b.torso(decorate(bl, placket(0, "#d5d2c6", 5, .90, 1.24, thread="#93a0b6"), opening(1.275, .36, b.tone), under, pocket(-.085, 1.275, .085, .095, thread="#93a0b6"), pocket(.085, 1.275, .085, .095, thread="#93a0b6"), pocket(-.095, .955, .095, .10, thread="#93a0b6"), lambda q, c, h: (c, h)), .840, 1.494, .020, flare=.014, res=(74, 62)), b.sleeve(bl, .385, .020, .016, .003), b.collar(bl, .44, .052, off=.010))
    nv = cloth("#272b3d", .0058, .25, .45, joints=[(.50, .07, 1.), (.17, .05, 1.)], seed=13, fade="#6d738c", low=(.5, .1))
    b.add(b.trousers(nv, .165, .012, .018, .012, ankle=.012), cargo(b, nv, .610, .105, .15, off=.026), cargo(b, nv, .360, .085, .11, .012, off=.022))
    b.add(boots(b, "#211f20", .225, "#4a4744", .5), b.hands(), b.watch("l"), b.bangles("r", [(.690, .0035, "#2a1f1a")]))
    # stethoscope
    for g, e in ((-1, 1.295), (1, 1.270)):
        P = [(0, .088, 1.494), (g * .045, .075, 1.492), (g * .075, .010, 1.474)] + [tuple(b.at(("f", g * x, z), .034)[0]) for x, z in ((.088, 1.390), (.080, 1.31), (.062, e))]
        b.add(Part(sweep(P, .0042), (8, 30), plain("#2c3038"), w_torso, "Rubber", 0, .7, low=.5, far=.4, share="stet"))
    p = b.at(("f", .060, 1.235), .034)[0]
    b.add(Part(sweep([b.at(("f", .062, 1.27), .034)[0], p], .0032), (6, 4), plain("#c2c5c8"), w_torso, "Steel", 0, .6, lv=1), Part(lathe([(0, -.006), (.019, -.006), (.022, 0), (.019, .005), (.006, .010), (0, .010)], p + [0, -.004, -.012], rotm("X", 90)), (20, 6), plain("#c9ccce"), rigid(w_torso, p), "Steel", 0, 1., lv=0, low=.5, far=.4))
    for x, z in ((-.062, 1.285), (-.090, 1.280)):
        b.add(Part(sweep([b.at(("f", -.072, 1.31), .034)[0], b.at(("f", x, z), .032)[0]], .0022), (6, 4), plain("#c2c5c8"), w_torso, "Steel", 0, .6, lv=1))
    for i, c in enumerate(("#e0ded6", "#c8862c")):
        q = b.at(("f", .065 + .014 * i, 1.322), .024)[0]
        b.add(Part(sweep([q + [0, 0, -.02], q + [0, 0, .018]], .0034), (8, 4), plain(c), w_torso, "Plastic", 0, .6, lv=1))
    # the red bag at the left hip, its strap over the right shoulder... and the red cross left out: a plain pale stripe
    c = np.array([.205, -.110, .935])
    R = rotm("Z", 42)
    fn = rigid(w_torso, (0, 0, .96))

    def rb(q):
        L = (q.P - c) @ R
        col = hx("#7a1a26") * (.65 + .6 * fbm(q.P, 26, 3, 4))[..., None]
        fr = L[..., 1] < -.02
        col = mix(col, hx("#d9d2c0") * (.8 + .3 * fbm(q.P, 50, 5, 3))[..., None], fr * step(.0006, -.0006, np.abs(L[..., 2] + .030) - .012) * (L[..., 0] > -.07) * (L[..., 0] < .085))
        zl = np.abs(L[..., 2] - .060)
        col = mix(col, hx("#17131a"), step(.0052, .0044, zl))
        col = mix(col, hx("#a9a9a8"), step(.0016, .0011, zl) * stripes(L[..., 0] + L[..., 1], .005, .55, .1))
        return mix(col, hx("#2a1016"), step(.0052, .0042, np.abs(np.abs(L[..., 0]) - .108)) * fr), folds(q, .002, 30, 8, 3)
    b.add(Part(box(c, (.240, .110, .175), .022, R, .010), (44, 14), rb, fn, "Fabric", 0, 1.3, low=.5, far=.34), Part(box(c + R @ np.array([.0, -.066, -.022]), (.170, .022, .095), .010, R, .004), (30, 8), rb, fn, "Fabric", 0, 1.2, low=.5, lv=1))
    b.add(Part(sweep([c + R @ np.array([-.05, 0, .085]), c + R @ np.array([-.04, 0, .112]), c + R @ np.array([.04, 0, .112]), c + R @ np.array([.05, 0, .085])], .011, .004, up=(0, 0, 1), n=4), (10, 14), webbing("#26161a"), fn, "Fabric", 0, .8, lv=1))
    b.add(Part(lathe([(0, -.045), (.017, -.045), (.018, -.040), (.018, .020), (.009, .034), (.009, .046), (0, .046)], c + R @ np.array([-.132, -.030, .0])), (16, 8), lambda q: (mix(hx("#b9c8d2"), hx("#e8e8e4"), step(c[2] + .03, c[2] + .034, q.P[..., 2])) * np.ones((*q.u.shape, 3)), 0.), fn, "Plastic", 0, 1., lv=1))
    s0 = c + R @ np.array([.055, -.082, .040])
    for g in (-1, 1):
        a = np.arange(8) * PI / 4
        b.add(Part(sweep(s0 + (np.stack([g * .015 + .012 * np.sin(a), 0 * a, .020 + .015 * np.cos(a)], -1)) @ R.T, .0036, closed=True, up=tuple(R @ np.array([0, 1, 0]))), (6, 20), plain("#b5281c"), fn, "Plastic", 0, .7, lv=1))
    b.add(Part(box(s0 + [0, 0, -.030], (.010, .004, .060), .002, R), (8, 4), plain("#b9bcbe"), fn, "Steel", 0, .7, lv=1))
    b.add(b.strap([("s", .70, 1.03), ("f", .125, 1.12), ("f", .050, 1.27), ("f", -.030, 1.375), ("t", -.080), ("b", -.050, 1.36), ("b", .05, 1.20), ("b", .13, 1.08), ("s", 1.15, 1.03)], .036, .004, .038, webbing("#6e1822"), "Fabric", res=48))
    H = b.head()
    hr = Hair(H, "#16120f", seed=12)
    b.add(head_parts(H, face(b.tone, 12, "#19110d", 1., "#a35a50", tilt=1.3, fr=.7, make=.25, shade=(hr.mask(), "#16120f", .9)), b.tone))
    b.add(hr.cap(.014), hr.finish(hr.down(170, lambda a: np.interp(abs(a), [0, .5, .85, 1.1, 3.2], [1.62, 1.60, 1.560, 1.525, 1.505]), off=.017, flare=.012, wave=.010, wf=1.3, w=.018, th=.008, th0=(.84, .99), rand=.012, jit=.25, part=-.22, clear=.92)))
    return Cast(b.P, [], .955)


@character
def officer():
    b = Body(False, 1.06, 1.06, .96, 0, .98, 1.04, 1.02, .9, "#a46c48", neck=1.06, seed=13)
    kh = cloth("#6d5a3f", .0034, .12, .05, joints=[(1.02, .06, .8), (1.22, .05, .4), (.44, .05, .9), (.57, .03, .8)], seed=13, fade="#a8937044"[:7])
    sk = skinpaint(b.tone, 2)
    b.add(b.neckpart(sk), b.arm(sk, .62))
    b.add(b.torso(decorate(kh, placket(0, "#8d7a56", 6, 1.02, 1.39), opening(1.405, .50, b.tone), pocket(-.095, 1.285, .105, .115, .038, "#4f4029", "#a08a5c", pleat=True), pocket(.095, 1.285, .105, .115, .038, "#4f4029", "#a08a5c", pleat=True)), .910, 1.496, .012), b.sleeve(kh, .655, .010, .003, .003), b.collar(kh, .30, .046, off=.008))
    tr = cloth("#6d5a3f", .0034, .12, .08, joints=[(.14, .05, .8), (.80, .05, .6), (.50, .05, .5)], seed=14, extra=lambda q, c, h: (c * (1 + .10 * step(.05, .0, np.abs(q.a)) * (q.P[..., 2] < .85))[..., None], h + .0022 * np.exp(-(q.a / .05) ** 2) * (q.P[..., 2] < .85)))
    b.add(b.trousers(decorate(tr, jeans(pockets=False)), .055, .013, .010, 0, ankle=.004), b.belt("#3c2015", .978, .044, .015, "#c9c6ba"))

    def blk(q):
        d = -q.P[..., 1] - .135
        col = np.broadcast_to(hx("#1a1716"), q.P.shape) * (.8 + .6 * fbm(q.P, 16, 3, 3))[..., None]
        return line(d, col, np.zeros_like(d), None, .0016, .0016)
    b.add(upper(SHOE, blk, share="shoe"), sole(0, .020, plain("#100f0f"), .004), shaft(b, .125, .002, blk, top=.001))
    b.add(b.hands(), b.watch("l", "#1a1a1c"))
    # epaulettes, badges, cord, radio
    for g in (-1, 1):
        L = [b.at(("t", g * x), .0125) for x in (.078, .105, .135, .158)]
        b.add(Part(sweep([p for p, _ in L], .024, .004, ups=[n for _, n in L], n=5), (14, 14), lambda q: (mix(np.broadcast_to(hx("#14161c"), q.P.shape), hx("#d8d3c2"), step(.0030, .0022, np.abs(np.abs(q.P[..., 0]) - .140)) + step(.0068, .0055, np.hypot(np.abs(q.P[..., 0]) - .124, q.P[..., 1] - .012)) + step(.0030, .0022, np.abs(np.abs(q.P[..., 0]) - .148))), 0.), w_torso, "Fabric", 0, 1.2, low=.55, far=.4))
        p = b.at(("f", g * .052, 1.418), .024)[0]
        b.add(Part(lathe([(0, 0), (.0070, 0), (.0060, .003), (0, .004)], p, rotm("X", 90)), (12, 3), plain("#c9c6ba"), rigid(w_torso, p), "Steel", 0, 1., lv=1))
    p = b.at(("f", .110, 1.375), .034)[0]
    b.add(radio(p, rigid(w_torso, p), rotm("Z", 12), .82))
    b.add(Part(sweep([p + [0, -.004, -.045], b.at(("f", .118, 1.27), .040)[0], b.at(("f", .135, 1.16), .034)[0], b.at(("s", .85, 1.02), .03)[0]], .0048, taper=lambda v: 1 + .22 * np.sin(v * 260)), (6, 90), plain("#151617"), w_torso, "Rubber", 0, .6, lv=1, low=.5))
    for k_ in (0, 1):
        b.add(Part(sweep([b.at(("t", .150), .020)[0], b.at(("f", .150, 1.37), .030 + .008 * k_)[0], b.at(("f", .150 + .016 * k_, 1.28), .034)[0], b.at(("s", .78 + .1 * k_, 1.20), .030)[0], b.at(("s", 1.2, 1.28), .030)[0]], .0052, taper=lambda v: 1 + .16 * np.sin(v * 190)), (7, 60), rope("#8a1820", .010), w_torso, "Fabric", 0, .7, lv=0 if k_ else 1, low=.5, far=.34))
    for a, c_, sz in ((-.62, 0, (.060, .036, .095)), (-.98, 0, (.055, .036, .090)), (.66, 0, (.050, .034, .085)), (.98, 0, (.055, .040, .110)), (-1.5, 0, (.070, .050, .15))):
        b.add(pouch(b, a, .955 if abs(a) < 1.4 else .90, "#17161a", sz, .45, .020, "#b9b5a6", "Leather"))
    H = b.head()
    hr = Hair(H, "#14110f", seed=13, high=.003)
    b.add(head_parts(H, face(b.tone, 13, "#15100d", 1.3, "#925243", stub=.3, old=.12, shade=(hr.mask(.008), "#14110f", .96)), b.tone))
    b.add(hr.cap(.0042, buzz=True, res=(120, 84)))
    # the peaked cap under the arm
    c = np.array([-.030, -.030, -.085])
    Rr = rotm("Y", -62) @ rotm("X", -12)

    def capp(q):
        col, h = kh(q)
        col = mix(col, hx("#6a1420"), step(.60, .61, q.v) * step(.80, .79, q.v))
        return mix(col, hx("#1a1512"), step(.80, .81, q.v)), h
    L = [sh(lathe([(0, .060), (.070, .062), (.115, .052), (.128, .036), (.118, .022), (.092, .004), (.091, -.022), (.084, -.022), (.08, .0), (0, .02)], c, Rr, (1, 1.08, 1), sharp=False), (40, 22), capp, low=.5, far=.34),
         sh(lambda u, v: (np.stack([(.090 + .050 * v) * np.sin((u - .5) * 2.1), -(.096 + .060 * v) * np.cos((u - .5) * 2.1), -.020 - .030 * v + .008 * np.cos((u - .5) * 3) * v], -1)) @ Rr.T + c, (24, 6), plain("#111114"), "Plastic", wrap=False, hint=Rr @ np.array([0, -.3, 1]), low=.5, far=.4),
         sh(lathe([(0, 0), (.019, 0), (.021, .003), (.012, .005), (.011, .008), (0, .008)], c + Rr @ np.array([0, -.118, .018]), Rr @ rotm("X", 78)), (20, 6), plain("#c9c6ba"), "Steel", lv=1)]
    return Cast(b.P, held("r", L), 1.03)


@character
def diver():
    b = Body(False, 1.06, 1.05, .94, 0, .97, 1.06, 1.04, 1.05, "#ae7048", neck=1.06, seed=14)
    tt = skinpaint(b.tone, 2, tattoo=lambda q: ink("wave", 8)(q) * step(.47, .48, np.abs(q.P[..., 0])) * step(.62, .61, np.abs(q.P[..., 0])))
    sk = skinpaint(b.tone, 2)
    arm = lambda sd: tt if sd == "r" else sk  # noqa: E731
    arm.sided = True

    def neo(lines=True):
        def p(q):
            col = np.broadcast_to(hx("#22262a"), q.P.shape) * (.82 + .35 * fbm(q.P, 18, 3, 4) + .15 * (n3(q.P, 500, 2) - .5))[..., None]
            h = folds(q, .0016, 24, 6, 5)
            if lines:
                P = q.P
                if np.ptp(P[..., 2]) > .25 and P[..., 2].max() < 1.0:
                    d = np.minimum(np.abs(np.abs(q.a) - 1.0 - .5 * (P[..., 2] - .7)), np.abs(np.abs(q.a) - 2.3)) * .08
                else:
                    d = np.abs(np.abs(P[..., 0]) - .11 - .15 * np.abs(P[..., 2] - 1.2)) if np.ptp(P[..., 2]) > .25 else np.abs(np.abs(q.a) - 1.2) * .05
                col = mix(col, hx("#8a9094"), step(.0016, .0009, d) * .7)
                h = h - .001 * np.exp(-(d / .002) ** 2)
            return dirt(q, col, .12, "#9a8a70"), h
        return p
    b.add(b.neckpart(sk), b.arm(arm), shins(b, .56), b.torso(neo(), .90, 1.492, .005, slot=0), b.sleeve(neo(), .370, .005, 0, .0015, slot=0), b.trousers(neo(), .530, .005, 0, 0, slot=0, lay_="Rubber"))
    b.add(Part(tube([(0, .014, 1.435, .150, .145), (0, .010, 1.465, .130, .130), (0, .007, 1.487, .124, .128), (0, .007, 1.484, .116, .120)], n=2.), (36, 6), neo(False), w_torso, "Rubber", 0, 1., far=.3))

    def life(q, c, h):
        P = q.P
        z, fr = P[..., 2], P[..., 1] < .0
        for zz in (1.300, 1.205, 1.105):
            m = step(.0006, -.0006, np.abs(z - zz) - .013)
            c, h = mix(c, hx("#17181b") * (.8 + .4 * n3(P, 300, 3))[..., None], m), h + .002 * m
        h = h - .004 * np.exp(-((z - 1.255) / .004) ** 2) - .004 * np.exp(-((z - 1.155) / .004) ** 2)
        c = c * (1 - .35 * np.exp(-((z - 1.255) / .003) ** 2) - .35 * np.exp(-((z - 1.155) / .003) ** 2))[..., None]
        m = fr * step(.0006, -.0006, np.abs(np.abs(P[..., 0]) - .095) - .026) * step(.0006, -.0006, np.abs(z - 1.372) - .014)
        c = mix(c, hx("#d4d6d0") * (.85 + .2 * stripes(P[..., 0] + z, .005, .5, .2))[..., None], m)
        zi = fr * step(.0080, .0070, np.abs(P[..., 0]))
        c = mix(c, hx("#1a1b1e"), zi)
        e = .150 - np.abs(P[..., 0]) + .5 * np.clip(1.27 - z, 0, 1)
        return mix(c, hx("#1c1d20"), step(.007, .006, np.minimum(e, z - 1.045))), h
    ov = decorate(cloth("#d8561c", .003, .15, .25, seed=6, fade="#f3955e", gc="#5a4636"), life)
    b.add(Part(lambda u, v: _vest(b, u, v, 1.045, 1.484, .040 - .012 * np.clip((v - .75) / .25, 0, 1), .150), (80, 54), ov, w_torso, "Fabric", 1, 1.2, low=.38, far=.2))
    for zz in (1.300, 1.205, 1.105):
        y = b.surf(np.array(0.), np.array(zz), .046)
        b.add(Part(box(y, (.060, .016, .030), .005), (16, 6), lambda q: (hx("#121315") * (1 + 1.2 * stripes(q.P[..., 0], .02, .3, .1))[..., None], 0.), rigid(w_torso, y), "Plastic", 0, 1., lv=1))
    p = b.at(("f", -.090, 1.205), .050)[0]
    b.add(Part(box(p, (.065, .026, .105), .009, rotm("Z", -24), .004), (26, 8), lambda q: (mix(hx("#cf5018") * (.8 + .3 * fbm(q.P, 40, 3, 3))[..., None], hx("#d9d8cc"), step(.008, .007, np.abs(q.P[..., 0] - p[0] + .014))), 0.), rigid(w_torso, p), "Fabric", 0, 1., low=.5, far=.34))
    p = b.at(("f", .105, 1.265), .050)[0]
    b.add(Part(box(p, (.022, .012, .045), .005), (14, 6), plain("#e2c81c"), rigid(w_torso, p), "Plastic", 0, 1., lv=1))
    p = b.at(("f", .100, 1.155), .046)[0]
    b.add(Part(box(p, (.030, .012, .080), .004, rotm("Z", 22)), (16, 6), plain("#d9d8cc"), rigid(w_torso, p), "Fabric", 0, 1., lv=1))
    b.add(b.belt("#17181b", .985, .034, .012, "#3a3c40", "Fabric"), carabiner(b.at(("f", -.060, 1.02), .030)[0], w_torso, "#b9bec2", 1.2), carabiner(b.at(("f", .125, .985), .026)[0], w_hips, "#8d9094", .8))
    b.add(Part(sweep([b.at(("f", -.060, .945), .022)[0], b.legs(np.array(.88), np.array(.0), .03, -1), b.legs(np.array(.83), np.array(.2), .03, -1)], .012, .002, up=(0, -1, 0), n=4), (8, 10), webbing("#3c3a36"), w_hips, "Fabric", 0, .8, lv=1))
    # mask round the neck
    m0 = np.array([0, -.105, 1.425])

    def mask(u, v):
        P = box((0, 0, 0), (.150, .050, .078), .024, rotm("X", -14))(u, v)
        P[..., 1] += 8.5 * P[..., 0] ** 2
        nose = np.exp(-(P[..., 0] / .016) ** 2)
        P[..., 2] += .014 * nose * (P[..., 2] < 0) * -1
        return P + m0

    def mp(q):
        L = q.P - m0
        fr = L[..., 1] - 8.5 * L[..., 0] ** 2 < -.012
        x = np.abs(L[..., 0])
        g = fr * step(.0015, -.0015, np.maximum(np.abs(x - .036) - .027, np.abs(L[..., 2] - .004) - .024 + .2 * np.clip(.02 - x, 0, 1)))
        col = np.broadcast_to(hx("#17191c"), q.P.shape)
        return mix(col, mix(hx("#4a6670"), hx("#9fb6ba"), step(-.01, .03, L[..., 2] + .5 * L[..., 0]) * .6) * np.ones((*q.u.shape, 3)), g), -.002 * g
    b.add(Part(mask, (40, 12), mp, rigid(w_torso, (0, 0, 1.42)), "Plastic", 0, 1.3, low=.5, far=.34))
    b.add(Part(sweep([(-.070, -.075, 1.425), (-.088, .01, 1.462), (-.05, .085, 1.488), (0, .097, 1.49), (.05, .085, 1.488), (.088, .01, 1.462), (.070, -.075, 1.425)], .012, .002, up=(0, 0, 1), ups=[(-1, 0, 0), (-1, 0, 0), (-.5, 1, 0), (0, 1, 0), (.5, 1, 0), (1, 0, 0), (1, 0, 0)], n=4), (8, 34), webbing("#1b1c1e"), w_torso, "Rubber", 0, .8, low=.5, far=.4))
    bt = neo(False)
    b.add(upper(SHOE, bt, "Rubber", share="shoe"), sole(0, .020, lambda q: (dirt(q, plain("#1d1c1b")(q)[0], .8, "#7d6446"), 0.), .004), shaft(b, .200, .006, bt, "Rubber", .002), b.hands(), b.watch("l"))
    H = b.head()
    hr = Hair(H, "#d8c07a", seed=14, high=.002)
    b.add(head_parts(H, face(b.tone, 14, "#3a2818", 1.15, "#a05c4a", stub=.3, tilt=1.2, fr=.2, shade=(hr.mask(.008), "#8f7444", .9)), b.tone))
    b.add(hr.cap(.011, curls=.005), hr.finish(hr.down(150, lambda a: np.interp(abs(a), [0, .8, 1.3, 3.2], [1.735, 1.71, 1.655, 1.60]), off=.007, w=.010, th=.007, th0=(.62, .99), curl=.0035, rand=.008, jit=.5), .6, .0))
    # a pair of fins
    L = []
    for i, x in enumerate((-.014, .018)):
        c = np.array([x, .0 + .018 * i, 0])
        R = rotm("Y", 4 - 8 * i)

        def fin(u, v, c=c, R=R):
            z = .055 - .50 * v
            w = np.interp(v, [0, .05, .22, .34, .60, .97, 1], [.02, .036, .042, .046, .078, .092, .088]) * 1.
            d = np.interp(v, [0, .05, .22, .34, .42, 1], [.02, .030, .032, .020, .007, .003])
            a = (u - .5) * 2 * PI
            P = np.stack([d * pw(np.cos(a), 3), -w * pw(np.sin(a), 3) * 1., z - .010 * np.cos(6 * u * PI) * step(.95, 1, v)], -1)
            return P @ R.T + c

        def fp(q):
            y = (q.P[..., 1])
            r = np.abs(np.abs(np.sin(q.a)) - .42)
            col = mix(np.broadcast_to(hx("#1d2023"), q.P.shape), hx("#e0c020"), step(.10, .07, r) * step(.38, .42, q.v) * step(.97, .94, q.v))
            return dirt(q, col, .2), .003 * step(.06, .03, np.abs(np.abs(np.sin(q.a)) - .74)) * step(.3, .4, q.v) + 0 * y
        L.append(sh(fin, (28, 24), fp, "Rubber", low=.5, far=.34, share="fin"))
        L.append(sh(sweep([c + [0, -.034, .02], c + [0, -.030, .085], c + [0, 0, .105], c + [0, .030, .085], c + [0, .034, .02]], .008, .003, up=(1, 0, 0), n=4), (8, 18), plain("#1a1b1d"), "Rubber", den=.7, lv=1))
    return Cast(b.P, held("r", L), 1.02)


@character
def climber():
    b = Body(True, 1.0, .97, .95, 0, .98, .97, .98, .6, "#b67d54", seed=15)
    sk = skinpaint(b.tone, 2, freckle=.3)
    b.add(b.neckpart(sk), b.arm(sk), b.torso(tank(b, cloth("#212226", .0035, .15, .15, joints=[(1.05, .07, .9)], seed=7), chestskin(b, None), 1.330, .122, 1.40, None, .078, .006), .93, 1.49, .003, slot=0))
    kv = decorate(cloth("#8b7248", .0045, .28, .4, joints=[(1.02, .08, .7)], seed=15, fade="#c4b08a"), pocket(-.118, 1.275, .085, .095, .032, "#5a4828", "#4a3a22"), pocket(.118, 1.275, .085, .095, .032, "#5a4828", "#4a3a22"), pocket(-.120, 1.055, .095, .115, .036, "#5a4828", "#4a3a22"), pocket(.120, 1.055, .095, .115, .036, "#5a4828", "#4a3a22"))
    op = lambda z: np.interp(z, [.93, 1.05, 1.25, 1.40, 1.47], [.60, .54, .48, .50, .58])  # noqa: E731

    def vest(u, v):
        z = .945 + (1.484 - .945) * v
        k = op(z)
        a = k + u * (2 * PI - 2 * k)
        e = np.minimum(u, 1 - u)
        P = b.surf(a, z, .022 + .012 * np.exp(-(e / .07) ** 2) * (1 - v) - .012 * np.exp(-(e / .006) ** 2))
        lim = .142 + .5 * np.clip(1.27 - z, 0, 1)
        X = np.abs(P[..., 0])
        P[..., 0] = np.sign(P[..., 0]) * (np.minimum(X, lim) + .15 * np.clip(X - lim, 0, 1))
        return P
    b.add(Part(vest, (76, 56), kv, w_torso, "Fabric", 1, 1., wrap=False, low=.38, far=.2))
    kp = cloth("#8f7a50", .0060, .28, .5, joints=[(.50, .07, 1.), (.22, .05, 1.1)], seed=16, fade="#c9b88e", low=(.5, .1))
    b.add(b.trousers(kp, .215, .012, .019, .012, ankle=.012), cargo(b, kp, .610, .110, .155, off=.026), b.belt("#3d2b1c", .975, .040, .016, "#a59a80"))
    b.add(boots(b, "#3a2c20", .255, "#6a563c", .75), b.hands(), b.necklace(1.320, "#1b1510", "#7a705a", .0022, "disc"), b.bangles("r", [(.655, .0036, "#33241a"), (.670, .0042, "#4a2c1e"), (.686, .0036, "#231a14")]))

    def br(q):
        t = np.abs(np.abs(q.a) - 2.4) * .04
        col = hx("#4a2416") * (.65 + .6 * fbm(q.P, 34, 3, 4))[..., None]
        o = ridge(fbm(q.P, 60, 4, 3)) ** 5
        return mix(mix(col, col * .45, o * .7), hx("#a8936a"), step(.0035, .0025, np.hypot(t, (np.abs(q.P[..., 0]) % .018) - .009))), -.001 * o
    b.add(Part(lambda u, v: b.arms(.540 + .145 * v, (u - .5) * 2 * PI, .007 * (1 - np.abs(2 * v - 1) ** 10) + .001, 1), (30, 12), br, w_arm("l"), "Leather", 0, 1.1, low=.5, far=.3))
    # backpack with its bed roll
    c = np.array([0, .215, 1.215])
    fn = rigid(w_torso, (0, 0, 1.2))
    gp = cloth("#4a4a33", .005, .25, .4, seed=17, fade="#87866a")
    b.add(Part(box(c, (.300, .165, .400), .055, None, .020), (44, 16), decorate(gp, lambda q, col, h: (col * (1 - .5 * np.exp(-((q.P[..., 2] - 1.315) / .003) ** 2))[..., None], h)), fn, "Fabric", 0, .9, low=.5, far=.34), Part(box(c + [0, .090, -.055], (.200, .070, .200), .028, None, .010), (30, 10), gp, fn, "Fabric", 0, .8, low=.5, lv=1))
    for g in (-1, 1):
        b.add(Part(box(c + [g * .165, .010, -.080], (.060, .100, .170), .022, None, .006), (24, 8), gp, fn, "Fabric", 0, .8, low=.5, lv=1))
        b.add(b.strap([("f", g * .135, 1.06), ("f", g * .122, 1.22), ("f", g * .108, 1.36), ("t", g * .100), ("b", g * .090, 1.36)], .036, .008, .032, webbing("#55543c"), "Fabric", res=30))
        b.add(Part(sweep([c + [g * .080, -.080, .205], c + [g * .080, .0, .320], c + [g * .080, .075, .260], c + [g * .080, .100, .05], c + [g * .080, .100, -.15]], .010, .002, ups=[(0, -1, .5), (0, 0, 1), (0, 1, .5), (0, 1, 0), (0, 1, 0)], n=4), (8, 26), webbing("#2f2e24"), fn, "Fabric", 0, .7, lv=1))
    def roll(q):
        L = q.P - c - [0, 0, .255]
        e = np.abs(L[..., 0]) > .196
        col, h = cloth("#8a7a56", .004, .2, .35, seed=18)(q)
        r, a = np.hypot(L[..., 1], L[..., 2]), np.arctan2(L[..., 1], L[..., 2])
        sp = np.abs(((r / .017 + a / (2 * PI)) % 1) - .5) * 2
        return np.where(e[..., None], col * (.45 + .7 * step(.15, .5, sp))[..., None], col), h
    b.add(Part(lathe([(0, -.200), (.056, -.200), (.062, -.192), (.062, .192), (.056, .200), (0, .200)], c + [0, 0, .255], rotm("Y", 90)), (30, 14), roll, fn, "Fabric", 0, 1., low=.5, far=.34))
    # rope and hooks at the belt
    p = b.surf(np.array(.50), np.array(.955), .035)
    b.add(carabiner(p + [0, -.008, .03], w_hips, "#b9bec2", 1.4), carabiner(p + [-.030, -.006, .025], w_hips, "#8d9094", 1.1))
    b.add(coil(p + [.012, -.010, -.140], rotm("Z", 62) @ rotm("X", 90) @ rotm("X", -90), .0055, 7, .032, .125, "#a8402a", fn=w_hips, seed=3, squash=1.1, pitch=.012))
    b.add(pouch(b, -.85, .925, "#6a6040", (.095, .055, .125)), pouch(b, 1.25, .945, "#4a3a26", (.070, .04, .10), lay_="Leather"), carabiner(b.surf(np.array(-.80), np.array(1.0), .05), w_hips, "#a9adb0", 1.))
    H = b.head()
    hr = Hair(H, "#1f1612", seed=15)
    b.add(head_parts(H, face(b.tone, 15, "#1c120e", 1.1, "#a3554a", tilt=1.5, fr=1., make=.35, smut=.2, shade=(hr.mask(), "#1f1612", .9)), b.tone))
    K = np.array([.050, .060, 1.560])
    L = hr.back_to(K, 50, w=.015, off=.006)
    L += hr.strands([[H.at(g * .60, np.array(.76 * PI), .008), H.at(g * .85, np.array(.62 * PI), .014), H.at(g * 1.02, np.array(.46 * PI), .014), H.at(g * 1.05, np.array(.34 * PI), .020) + [0, 0, -.022 * i]] for g in (-1, 1) for i in range(5)], .007)
    # the plait over the left shoulder
    way = np.array([(.050, .060, 1.560), (.078, .035, 1.510), (.098, -.040, 1.465), (.098, -.118, 1.395), (.094, -.152, 1.300), (.090, -.160, 1.200), (.088, -.162, 1.140)])
    from folk import spline
    v = np.linspace(0, 1, 34)
    C = spline(way, v)
    for k_ in range(3):
        ph = v * 21 + k_ * 2 * PI / 3
        L.append((C + np.stack([.0135 * np.sin(ph), .002 * np.sin(ph * 2), 0 * ph], -1) + np.stack([0 * ph, -.0085 * np.sin(2 * ph), .004 * np.cos(ph)], -1), .022, .016, {"fn": hr._tailw, "grow": .9, "tip": .5, "n": 64, "solid": True}))
    for i in range(8):
        L.append(([C[-1], C[-1] + np.array([.006 * np.sin(i), -.003, -.025]), C[-1] + np.array([.014 * np.sin(i * 1.3), -.002, -.060])], .010, .006, {"fn": hr._tailw, "grow": .8}))
    b.add(hr.cap(.006), [p_ for p_ in _keepbraid(hr, L)])
    b.add(Part(sweep([C[-1] + [-.011, 0, .004], C[-1] + [0, -.011, .004], C[-1] + [.011, 0, .004], C[-1] + [0, .011, .004]], .004, closed=True), (6, 16), plain("#5a2018"), hr._tailw, "Fabric", 0, .6, lv=1))
    bd = cloth("#8c1f26", .003, .15, .1, lambda q: lay(np.broadcast_to(hx("#8c1f26"), q.P.shape), scatter(q.s, q.t, .024, 5, blossom(.0070, "#dcc4a4", "#8c1f26", 4), .2, .9) + scatter(q.s + .012, q.t + .012, .024, 6, lambda x, y, k, *_: (step(.0022, .0014, np.hypot(x, y)), np.broadcast_to(hx("#dcc4a4"), (*x.shape, 3))), .1)), seed=19)

    def kerch(u, v):
        a = (u - .5) * 2 * PI
        t = PI * (.995 - v * (.995 - np.interp(np.abs(a), [0, .5, 1.1, 1.6, 2.2, PI], [.775, .765, .700, .610, .520, .50])))
        return H.at(a, t, .019 + .002 * np.sin(a * 9) * v - .012 * step(.97, 1, v))
    b.add(Part(kerch, (72, 30), bd, only("head"), "Fabric", 0, 1., low=.42, far=.24))
    k0 = H.at(PI * .93, np.array(.53 * PI), .024)
    b.add(Part(ball(k0, (.022, .016, .018)), (16, 10), bd, only("head"), "Fabric", 0, .8, lv=1))
    for dx in (-.02, .025):
        b.add(Part(sweep([k0, k0 + [dx, .020, -.04], k0 + [dx * 1.6, .022, -.105]], .018, .003, up=(0, 1, 0), taper=lambda v: np.interp(v, [0, .5, 1], [.5, 1, .2])), (10, 12), bd, w_head, "Fabric", 0, .8, lv=1))
    return Cast(b.P, [], .975)


def _keepbraid(hr, L):
    """The plait is needed at every distance; the rest as usual."""
    n = [x for x in L if x[3].get("n") == 64]
    o = hr.finish([x for x in L if x[3].get("n") != 64])
    for P, w, th, k in n:
        p = hr.lock(P, w, th, **k)
        p.low, p.far = .5, .42
        o.append(p)
    return o
