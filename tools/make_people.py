"""Game characters built from scratch with im3d.geo lofts (mesh-first-modeling), a T-pose skeleton (character-tpose-rigging) and
clips (character-animation). Generic people: nobody's photo or likeness is used. -> people.pack/json, clips.pack
Vertex layout = pack.VT followed by 4 bone indices + 4 weights (u1). Slots: 1 shirt, 2 trousers/skirt, 3 skin, 4 hair."""
import json
import sys
import math
import paths
import bpy  # noqa: F401
import numpy as np
from im3d import anim, geo, rig
import hands
import pack
from pack import soup, tree_of, flat

ULTRA = "--ultra" in sys.argv                    # one very dense level of the same people: u_people.pack
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
T = json.loads((paths.SK / "character-tpose-rigging/templates/joints.json").read_text())["joints"]
sk = rig.Skeleton({k: v for k, v in T.items() if not any(f in k for f in rig.FINGERS)})
BODY = sk.names                                  # the clips move these 26; the game itself moves the fingers and the twist of the forearms
BONES = [*BODY, *[b for b, _, _ in hands.EXTRA]]
UP = {b: p for b, p, _ in hands.EXTRA}


def oval(x, y, z, w, d, n=2.4, seg=16):
    return [(x + px, y + py, z) for px, _, py in geo.superellipse(0, 0, w, d, n, seg)]


def fine(rows, n=0):
    """Ultra: a curve through the rows instead of straight pieces between them (three rings for one)."""
    if not ULTRA or len(rows) < 3:
        return rows
    Q = [np.array([*r[:5], *([r[5] if len(r) > 5 else n] if n else [])], float) for r in rows]
    out = []
    for i in range(len(Q) - 1):
        a, b, c, d = Q[max(0, i - 1)], Q[i], Q[i + 1], Q[min(len(Q) - 1, i + 2)]
        for t in (0, 1 / 3, 2 / 3):
            v = .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            out.append(tuple(np.clip(v, np.minimum(b, c), np.maximum(b, c)) if t else b))       # never beyond the two rows
    return [*out, tuple(Q[-1])]


def tube(rows, mat, slot, n=2.4, seg=16):
    rows = fine(rows, n)
    g = geo.loft([oval(*r[:5], r[5] if len(r) > 5 else n, seg) for r in rows], mat)
    g.slot, g.smooth = slot, 70
    return g


def limb(rows, mat, slot, seg=10):
    """Along +X: rows (x, y, z, height, depth)."""
    rows = fine(rows)
    g = geo.loft([[(x, y + p, z + q) for p, _, q in geo.superellipse(0, 0, d, h, 2.3, seg)] for x, y, z, h, d in rows], mat)
    g.slot, g.smooth = slot, 70
    return g


def person(f=False, police=False, skirt=False, hat=None, seg=16):
    """f: female proportions. Returns [(Geo, weight function)]."""
    o = []
    s = seg / 16
    A = max(6, int(10 * s))
    w = .93 if f else 1
    skin, cloth = "Plastic", "Fabric"

    def torso(P):
        z = P[:, 2]
        ks = [("pelvis", .90), ("spine_02", 1.03), ("spine_03", 1.12), ("spine_04", 1.22), ("spine_05", 1.36)]
        W = chain(z, ks)
        a = np.clip((np.abs(P[:, 0]) - .145) / .09, 0, 1) * np.clip((z - 1.24) / .1, 0, 1)
        for i, sd in enumerate("lr"):
            q = a * ((P[:, 0] > 0) == (i == 0))
            W[:, BONES.index(f"clavicle_{sd}")] += q * .5
            W[:, BONES.index(f"upperarm_{sd}")] += q * .5
        return W * np.where(a > 0, 1, 1)[:, None] - mask(W, ["spine_05", "spine_04"], a)

    def mask(W, names, a):
        out = np.zeros_like(W)
        for n in names:
            i = BONES.index(n)
            out[:, i] = W[:, i] * a
        return out

    def chain(v, ks, width=.05):
        W = np.zeros((len(v), len(BONES)))
        for i, (b, c) in enumerate(ks):
            up = np.ones(len(v)) if i == 0 else np.clip((v - (c + ks[i - 1][1]) / 2) / width + .5, 0, 1)
            dn = np.zeros(len(v)) if i == len(ks) - 1 else np.clip((v - (c + ks[i + 1][1]) / 2) / width + .5, 0, 1)
            W[:, BONES.index(b)] += up - dn
        return W

    def head(P):
        return chain(P[:, 2], [("spine_05", 1.40), ("neck_01", 1.485), ("neck_02", 1.525), ("head", 1.60)], .04)

    def only(b):
        def fn(P):
            W = np.zeros((len(P), len(BONES)))
            W[:, BONES.index(b)] = 1
            return W
        return fn

    def arm(sd):
        def fn(P):
            return blend(np.abs(P[:, 0]), [(f"clavicle_{sd}", None), (f"upperarm_{sd}", .185), (f"lowerarm_{sd}", .448), (f"twist_{sd}", .60), (f"hand_{sd}", .712)], {f"twist_{sd}": .13})
        return fn

    def leg(sd):
        def fn(P):
            return blend(-P[:, 2], [("pelvis", None), (f"thigh_{sd}", -.93), (f"calf_{sd}", -.49), (f"foot_{sd}", -.085)], .07)
        return fn

    def blend(v, ks, width):
        width = [width] * len(ks) if not isinstance(width, dict) else [width.get(b, .05) for b, _ in ks]
        W = np.zeros((len(v), len(BONES)))
        st = [np.ones(len(v))] + [np.clip((v - c) / q + .5, 0, 1) for (_, c), q in zip(ks[1:], width[1:])] + [np.zeros(len(v))]
        for i, (b, _) in enumerate(ks):
            W[:, BONES.index(b)] += st[i] - st[i + 1]
        return W

    def named(w, sd, n):
        W = np.zeros((n, len(BONES)))
        for b, a in w.items():
            W[:, BONES.index(f"{b}_{sd}")] += a
        return W

    def foot(sd):
        def fn(P):
            return blend(-P[:, 1], [(f"foot_{sd}", None), (f"ball_{sd}", .125)], .04)
        return fn

    def dress(P):
        t = np.clip((.90 - P[:, 2]) / .22, 0, 1) * .9
        l = np.clip(P[:, 0] / .14 + .5, 0, 1)  # noqa: E741
        W = np.zeros((len(P), len(BONES)))
        W[:, BONES.index("pelvis")], W[:, BONES.index("thigh_l")], W[:, BONES.index("thigh_r")] = 1 - t, t * l, t * (1 - l)
        return W
    shirt = "Fabric"
    ch = [(0, .02, .93, .335 * w + (.03 if f else 0), .235), (0, .02, 1.0, .33 * w, .225), (0, .022, 1.10, (.29 if f else .325), .215), (0, .018, 1.22, .345 * w, .24 + (.035 if f else 0)), (0, .02, 1.32, .37 * w, .235 + (.02 if f else 0)), (0, .02, 1.395, .37 * w, .19),
          (0, .018, 1.445, .24 * w, .15), (0, .015, 1.468, .15, .135)]
    o.append((tube(ch, shirt, 1, seg=seg), torso))
    o.append((tube([(0, .015, 1.43, .118 * w, .118), (0, .008, 1.50, .108 * w, .115), (0, -.005, 1.56, .112 * w, .125)], skin, 3, 2, seg), head))
    hw = .97 if f else 1
    hd = [(0, -.035, 1.535, .060, .075), (0, -.034, 1.548, .098, .128), (0, -.026, 1.575, .126 * hw, .165), (0, -.018, 1.610, .143 * hw, .188), (0, -.014, 1.650, .150 * hw, .196), (0, -.012, 1.690, .149, .196), (0, -.008, 1.725, .132, .172), (0, -.006, 1.748, .092, .125), (0, -.006, 1.758, .03, .05)]
    o.append((tube(hd, skin, 3, 2.25, seg), only("head")))
    # hair: cap that leaves the face free
    hr = [(0, .022, 1.598, .150, .128), (0, .015, 1.640, .166, .152), (0, .008, 1.690, .168, .186), (0, -.010, 1.722, .162, .206), (0, -.010, 1.752, .124, .156), (0, -.008, 1.772, .05, .07)]
    if f:
        hr = [(0, .062, 1.40, .15, .05), (0, .055, 1.47, .172, .075), (0, .040, 1.56, .180, .115)] + hr[1:]
    o.append((tube(hr, "Fabric", 4, 2.3, seg), head if f else only("head")))
    if seg >= 14:
        nose = geo.loft([oval(0, -.112, 1.598, .032, .03, 2, 8), oval(0, -.114, 1.612, .030, .036, 2, 8), oval(0, -.106, 1.645, .016, .02, 2, 8)], skin)
        nose.slot, nose.smooth = 3, 80
        o.append((nose, only("head")))
        for sx in (-1, 1):
            e = geo.sphere(.0135, 8, 6, "Glass#ffffff").move(sx * .031, -.098, 1.648)
            e.mat = "Plastic#f4f0ea"
            i = geo.sphere(.0075, 7, 5, "Plastic#1c120c").move(sx * .031, -.1068, 1.648)
            b = geo.box(.036, .012, .006, .002, 1, "Fabric#15100d").rot("Y", sx * 5).move(sx * .032, -.103, 1.672)
            ear = geo.sphere(.024, 8, 6, skin, 1.35).scale(.45, .8, 1).move(sx * .074, .0, 1.635)
            ear.slot = 3
            o += [(g, only("head")) for g in (e, i, b, ear)]
        lip = geo.sphere(.02, 8, 5, "Plastic#a8564a", .30).scale(1, .5, 1).move(0, -.108, 1.578)
        o.append((lip, only("head")))
    for sd, g in (("l", 1), ("r", -1)):
        def put(m, fn, g=g):
            sm, sl = m.smooth, m.slot
            m = m if g > 0 else m.mirror("X")
            m.smooth, m.slot = sm, sl
            o.append((m, fn))
        y, z = -.0107, 1.4047
        k = .88 if f else 1
        put(limb([(.135, y + .02, z - .012, .13 * k, .13 * k), (.20, y, z - .006, .125 * k, .125 * k), (.30, y, z - .004, .112 * k, .115 * k), (.385, y, z - .004, .114 * k, .118 * k), (.39, y, z - .004, .09 * k, .09 * k)], shirt, 1, A), arm(sd))
        put(limb([(.34, y, z, .080 * k, .082 * k), (.42, y, z, .073 * k, .075 * k), (.448, y, z, .072 * k, .076 * k), (.50, y, z, .074 * k, .076 * k), (.60, y, z, .058 * k, .062 * k), (.70, y, z, .040 * k, .052 * k), (.73, y, z, .036 * k, .06 * k)], skin, 3, A), arm(sd))
        if seg > 8:
            for kind, g_, w_ in hands.mesh(seg, .9 if f else 1):
                fn = lambda P, w_=w_, sd=sd: named(w_(P * [1 if sd == "l" else -1, 1, 1]), sd, len(P))  # noqa: E731
                if kind == "skin":
                    m = geo.loft(g_, skin)
                    m.slot = 3
                else:                                             # a nail: a flat shell on the back of the finger
                    c, d, q = g_
                    d = d / np.linalg.norm(d)
                    top = np.array([0, 0, 1.]) - d * d[2]
                    top /= np.linalg.norm(top)
                    m = geo.sphere(1, 12, 8, "Plastic#e2b79c")
                    M = np.stack([d * q * .95, np.cross(top, d) * q * .72, top * q * .30], 1)
                    for v in m.bm.verts:
                        v.co = tuple(c + top * q * .78 + M @ np.array(v.co))
                    m.slot = 0
                m.smooth = 80
                put(m, fn)
        else:                                                     # far away: a mitten that closes, and a thumb
            put(limb([(.70, y, z, .036, .05), (.745, y - .004, z - .002, .032, .083), (.80, y - .002, z - .004, .030, .084), (.845, y, z - .008, .024, .074), (.885, y, z - .012, .018, .06), (.900, y, z - .014, .012, .045)], skin, 3, 8), lambda P, sd=sd: blend(np.abs(P[:, 0]), [(f"hand_{sd}", None), (f"middle_01_{sd}", .818), (f"middle_02_{sd}", .852)], .012))
            th = geo.sweep([(.725, y - .03, z - .004), (.765, y - .058, z - .020), (.800, y - .078, z - .040)], .0125, 6, skin, taper=lambda t: 1 - .3 * t)
            th.slot, th.smooth = 3, 80
            put(th, only(f"thumb_01_{sd}"))
        if seg >= 30:                                             # ultra: cuffs
            cf = limb([(.368, y, z - .004, .122 * k, .126 * k), (.392, y, z - .004, .122 * k, .126 * k)], shirt, 1, A)
            put(cf, arm(sd))
        lx = .105
        tr = [(.085, .02, .955, .165, .22), (.095, .018, .90, .182, .225), (lx, .01, .78, .172, .19), (lx + .003, -.005, .62, .142, .16), (lx + .004, -.022, .49, .124, .135), (lx + .006, -.008, .34, .122, .138), (lx + .008, .008, .16, .112, .128), (lx + .009, .012, .075, .118, .132)]
        if skirt:
            put(tube([(lx + .003, -.005, .62, .125, .14), (lx + .004, -.022, .49, .098, .108), (lx + .006, .004, .34, .098, .112), (lx + .008, .012, .16, .062, .076), (lx + .009, .012, .06, .06, .08)], skin, 3, 2.2, A), leg(sd))
        else:
            put(tube(tr, cloth, 2, 2.3, max(8, int(12 * s))), leg(sd))
        sh = geo.loft([[(lx + .010 + (.006 * i) + p, yy, zc + q) for p, _, q in geo.superellipse(0, 0, ww, hh, 2.8, A)] for i, (yy, ww, hh, zc) in enumerate(((.072, .05, .06, .035), (.06, .078, .09, .047), (.0, .086, .10, .052), (-.07, .098, .068, .036), (-.13, .100, .056, .030), (-.175, .078, .044, .024), (-.19, .04, .03, .02)))], "Leather#3a2e28" if not police else "Leather#1a1a1c")
        sh.slot, sh.smooth = 0, 60
        put(sh, foot(sd))
    if skirt:
        o.append((tube([(0, .02, .985, .325, .23), (0, .02, .90, .37, .26), (0, .01, .74, .385, .27), (0, .0, .60, .40, .29), (0, .0, .56, .405, .295)], cloth, 2, 2.4, seg), dress))
    else:
        o.append((tube([(0, .02, .87, .30, .22), (0, .02, .93, .335 * w + .008, .24), (0, .02, .965, .33 * w, .232)], cloth, 2, 2.4, seg), only("pelvis")))
    if seg >= 30:
        for i in range(5):                                        # shirt placket, buttons, collar, pocket
            b = geo.cylinder(.0055, .003, 12, .0008, 1, "Plastic#e9e4d8").rot("X", 90).move(0, -(.098 + .012 * (i in (1, 2, 3)) + (.012 if f and i > 2 else 0)), 1.02 + i * .085)
            o.append((b, torso))
        for sx in (-1, 1):
            c = geo.sheet(lambda u, v, sx=sx: (sx * (.006 + .066 * u) * (1 + .12 * v), -.062 + .075 * u - .018 * v, 1.468 - .012 * u - .040 * v * (1 - .5 * u)), 6, 3, .004, shirt)
            c.slot, c.smooth = 1, 60
            o.append((c, head))
            for k in range(26):                                   # locks of hair
                a = sx * (.25 + 2.7 * k / 26)
                q = [(.074 * math.sin(a) * t, .012 - .096 * math.cos(a) * t, h) for t, h in ((.35, 1.776), (.80, 1.758), (1.06, 1.716), (1.10, 1.672 if abs(a) > .9 else 1.700))]
                h = geo.sweep(q, .0095, 6, "Fabric", taper=lambda t: 1.1 - .75 * t)
                h.slot, h.smooth = 4, 70
                o.append((h, only("head")))
    bl = tube([(0, .02, .955, .345 * w + .01, .246), (0, .02, .992, .345 * w + .004, .24)], "Leather#241c18", 0, 2.4, seg)
    o.append((bl, only("pelvis")))
    if police:
        cap = [geo.lathe([(0, 1.71), (.098, 1.71), (.100, 1.745), (.135, 1.785), (.128, 1.80), (0, 1.812)], seg, "Fabric#6b5a3c").move(0, -.008, 0), geo.cylinder(.085, .008, 12, 0, 1, "Leather#17130f").scale(1, .9, 1).move(0, -.075, 1.708), geo.sphere(.014, 6, 5, "Gold").move(0, -.115, 1.752)]
        o += [(c, only("head")) for c in cap] + [(geo.box(.045, .012, .055, .004, 1, "Gold").move(-.085, -.108, 1.33), only("spine_05")), (geo.box(.05, .06, .11, .01, 1, "Leather#17130f").move(-.18, .02, .92), only("pelvis"))]
    if hat == "ngob":
        o.append((geo.lathe([(.0, 1.86), (.05, 1.852), (.13, 1.80), (.235, 1.715), (.225, 1.712), (.12, 1.775), (0, 1.80)], seg, "Fabric#d9bf83"), only("head")))
    if hat == "cap":
        o += [(geo.lathe([(0, 1.70), (.098, 1.70), (.098, 1.735), (.082, 1.775), (.03, 1.796), (0, 1.797)], seg, "Fabric#c9302c").move(0, -.008, 0), only("head")), (geo.cylinder(.08, .008, 12, 0, 1, "Fabric#a82420").scale(1, .95, 1).move(0, -.092, 1.70), only("head"))]
    return o


def weighted(parts, bvh=None):
    """soup() per part, so that each vertex gets the weights of its own part."""
    V, I, WW, n = [], [], [], 0
    for g, fn in parts:
        for s in ("slot", "smooth"):
            if not hasattr(g, s):
                setattr(g, s, 0 if s == "slot" else 40)
        v, i = soup([g], bvh, .5)
        P = np.stack([v["p"][:, 0], -v["p"][:, 2], v["p"][:, 1]], 1).astype(float)
        w = np.clip(fn(P), 0, None)
        w = rig.limit(w / w.sum(1, keepdims=True), 4)
        V.append(v)
        I.append(i + n)
        WW.append(w)
        n += len(v)
    return np.concatenate(V), np.concatenate(I).astype(np.uint32), np.concatenate(WW)


# ---------------------------------------------------------------- clips

def custom():
    st = lambda **k: k  # noqa: E731,F841
    both = lambda f: {k: v for s, g in (("l", 1), ("r", -1)) for k, v in f(s, g).items()}  # noqa: E731
    sit = both(lambda s, g: {f"thigh_{s}": [-82, 0, g * 8], f"calf_{s}": [78, 0, 0]})
    drive = {**sit, **both(lambda s, g: {f"upperarm_{s}": [-52, 0, 0], f"lowerarm_{s}": [0, 0, -g * 28]}), "spine_02": [-6, 0, 0]}
    ride = {**both(lambda s, g: {f"thigh_{s}": [-62, 0, g * 16], f"calf_{s}": [82, 0, 0], f"upperarm_{s}": [-50, 0, g * 8], f"lowerarm_{s}": [0, 0, -g * 26]}), "spine_02": [8, 0, 0]}
    M = [0, 0, -.006]
    K = lambda t, pose, move=M: {"time": t, "pose": pose, "move": move}  # noqa: E731
    up = {"upperarm_r": [-165, 0, 0], "lowerarm_r": [0, 0, 70], "upperarm_l": [-150, 0, 0], "lowerarm_l": [0, 0, -60], "spine_03": [-14, 0, 0]}
    dn = {"upperarm_r": [-48, 0, 0], "lowerarm_r": [0, 0, 18], "upperarm_l": [-46, 0, -14], "lowerarm_l": [0, 0, -20], "spine_02": [16, 0, 0], "spine_03": [16, 0, 0]}
    aim = {"upperarm_r": [-64, 0, 0], "lowerarm_r": [0, 0, 74], "upperarm_l": [-78, 0, -22], "lowerarm_l": [0, 0, -34], "spine_03": [0, 0, -8]}
    fear = {**both(lambda s, g: {f"upperarm_{s}": [-120, 0, 0], f"lowerarm_{s}": [0, 0, -g * 95]}), "spine_02": [14, 0, 0], "spine_04": [12, 0, 0], "head": [14, 0, 0]}
    lie = {"pelvis": [-88, 0, 0], **both(lambda s, g: {f"upperarm_{s}": [0, -g * 38, 0], f"thigh_{s}": [4, -g * 8, 0], f"calf_{s}": [8, 0, 0], f"foot_{s}": [30, 0, 0]}), "head": [10, 0, 0]}
    work = {"upperarm_r": [-46, 0, 0], "lowerarm_r": [0, 0, 60], "upperarm_l": [-40, 0, 0], "lowerarm_l": [0, 0, -55], "spine_02": [6, 0, 0], "head": [10, 0, 0]}
    work2 = {**work, "upperarm_r": [-58, 0, 8], "lowerarm_r": [0, 0, 40], "head": [6, 0, 8]}
    swim = [{"pelvis": [68, 0, 0], "upperarm_l": [-170 + a, 0, 0], "upperarm_r": [-170 + 180 - a, 0, 0], "thigh_l": [-14 * s, 0, 0], "thigh_r": [14 * s, 0, 0], "calf_l": [12, 0, 0], "calf_r": [12, 0, 0], "head": [-40, 0, 0]} for a, s in ((0, 1), (90, -1), (180, 1), (90, -1), (0, 1))]
    bend = {"spine_02": [26, 0, 0], "spine_03": [22, 0, 0], "spine_04": [14, 0, 0], "thigh_l": [-48, 0, 4], "calf_l": [62, 0, 0], "thigh_r": [-44, 0, -4], "calf_r": [58, 0, 0], "upperarm_r": [-74, 0, 0], "lowerarm_r": [0, 0, 16], "upperarm_l": [-62, 0, 0], "lowerarm_l": [0, 0, -24], "head": [6, 0, 0]}
    pour = {"upperarm_r": [-50, 0, 0], "lowerarm_r": [-30, 0, 22], "upperarm_l": [-14, 0, 0], "spine_02": [8, 0, 0], "spine_03": [8, 0, 0], "head": [12, 0, 0]}
    c = lambda n, keys, loop=False, feet=False: {"name": n, "loop": loop, "start": "stand", "feet_on_ground": feet, "keys": keys}  # noqa: E731
    dz = -.80
    return [
        c("Drive", [K(0, drive, [0, 0, dz]), K(1, {**drive, "head": [0, 0, 6]}, [0, 0, dz]), K(2, drive, [0, 0, dz])], True),
        c("Ride", [K(0, ride, [0, 0, dz]), K(1, {**ride, "head": [0, 0, 5]}, [0, 0, dz]), K(2, ride, [0, 0, dz])], True),
        c("Swing", [K(0, {}), K(.28, up, [0, .03, -.006]), K(.5, dn, [0, -.06, -.08]), K(.62, dn, [0, -.06, -.08]), K(.95, {})], feet=True),
        c("Throw", [K(0, {}), K(.36, {"upperarm_r": [50, 0, -60], "lowerarm_r": [0, 0, 95], "upperarm_l": [-60, 0, 0], "spine_03": [-6, 0, -26]}), K(.68, {"upperarm_r": [-110, 0, 10], "lowerarm_r": [0, 0, 8], "spine_02": [10, 0, 14], "spine_03": [8, 0, 14]}, [0, -.08, -.04]), K(1.15, {})], feet=True),
        c("Hoe", [K(0, {}), K(.32, up, [0, .03, -.006]), K(.6, {**dn, "spine_02": [26, 0, 0]}, [0, -.06, -.10]), K(.78, {**dn, "spine_02": [24, 0, 0], "upperarm_r": [-34, 0, 0], "upperarm_l": [-32, 0, -14]}, [0, -.04, -.09]), K(1.05, {})], feet=True),
        c("Plant", [K(0, {}), K(.35, bend, [0, .10, -.30]), K(.55, {**bend, "upperarm_r": [-88, 0, 6]}, [0, .10, -.33]), K(.7, bend, [0, .10, -.30]), K(1.05, {})], feet=True),
        c("Water", [K(0, {}), K(.25, pour), K(.55, {**pour, "spine_03": [8, 0, 12]}), K(.85, {**pour, "spine_03": [8, 0, -10]}), K(1.05, {})], feet=True),
        c("Reap", [K(0, {}), K(.3, {**bend, "upperarm_r": [-60, 0, -34], "lowerarm_r": [0, 0, 20]}, [0, .10, -.28]), K(.55, {**bend, "upperarm_r": [-62, 0, 34], "lowerarm_r": [0, 0, 62], "spine_04": [0, 0, 12]}, [0, .10, -.30]), K(1.0, {})], feet=True),
        c("Aim", [K(0, aim), K(1, {**aim, "spine_03": [1, 0, -8]}), K(2, aim)], True, True),
        c("Fear", [K(0, fear, [0, 0, -.16]), K(.2, {**fear, "spine_03": [3, 4, 0]}, [0, 0, -.17]), K(.4, fear, [0, 0, -.16])], True, True),
        c("Fall", [K(0, {}), K(.22, {"pelvis": [-34, 0, 0], "spine_03": [18, 0, 0], "upperarm_l": [-70, -30, 0], "upperarm_r": [-70, 30, 0], "thigh_l": [-26, 0, 0], "calf_l": [36, 0, 0]}, [0, .22, -.20]), K(.5, lie, [0, .5, -.80]), K(.6, lie, [0, .5, -.76]), K(.75, lie, [0, .5, -.80])]),
        c("Lie", [K(0, lie, [0, .5, -.80]), K(1, {**lie, "spine_04": [-1.5, 0, 0]}, [0, .5, -.80]), K(2, lie, [0, .5, -.80])], True),
        c("Work", [K(0, work), K(.5, work2), K(1, work), K(1.6, {**work, "head": [2, 0, -14]}), K(2.2, work)], True, True),
        c("Swim", [K(.35 * i, p, [0, 0, -.25]) for i, p in enumerate(swim)], True),
        c("Wai", [K(0, {}), K(.4, {**both(lambda s, g: {f"upperarm_{s}": [-40, 0, -g * 18], f"lowerarm_{s}": [-38, 0, -g * 92]}), "head": [16, 0, 0], "spine_03": [8, 0, 0]}), K(1.1, {**both(lambda s, g: {f"upperarm_{s}": [-40, 0, -g * 18], f"lowerarm_{s}": [-38, 0, -g * 92]}), "head": [16, 0, 0], "spine_03": [8, 0, 0]}), K(1.6, {})], feet=True),
    ]


def low(lean, armsfree=True):
    """Crouched: still (one foot in front, the heel of the other one up) and creeping. Feet stay on the ground by the leg IK of the skill."""
    out, n = [], 60
    A, B = sk.J["foot_r"] * [1.1, 1, 1], sk.J["ball_r"] * [1.1, 1, 1]
    up, back = 34, np.array([0, .21, 0])
    feet = {"l": (sk.J["foot_l"] * [1.15, 1, 1] + [0, -.17, 0], 0, 0), "r": (B + rig.rot(X, up) @ (A - B) + back, up, -up)}
    for i in range(n):
        a = 2 * math.pi * i / n
        b = math.sin(a)
        p = anim.trunk(anim.arms(sk, 70, (34 + b, 30 + b), (64, 60)), 4, lean - .8 * b)
        p["pelvis"] = rig.rot(X, lean * .35)
        mv = np.array([0, .05, -.40 + .002 * b])
        anim.level_head(sk, p, mv, 2 * math.sin(a), 0)
        out.append((anim.legs(sk, p, mv, feet), mv))
    still = {"frames": out + [out[0]], "loop": True, "speed": 0, "planted": True}
    drop = anim.reach_drop
    anim.reach_drop = lambda *a: drop(*a) + .30                     # the same gait with the hips lower: the knees stay bent
    creep = anim.gait(sk, 1.1, 1.0667, .62, 6, 24, .07, .008, lean + 4, 16, (58, 6), 5, 70, .95)
    anim.reach_drop = drop
    return still, creep


def armed(clips):
    """Standing and walking with a pistol in both hands or a long gun at the shoulder: legs from Idle and Walk, arms by two-bone IK to the grips."""
    out = {}
    for n, turn, grip in (("Gun", 0, {"r": (-.03, -.47, 1.36), "l": (.03, -.45, 1.33)}), ("Rifle", -34, {"r": (-.12, -.27, 1.28), "l": (-.075, -.52, 1.33)})):
        for m, base in ((n, "Idle"), (n + "Walk", "Walk"), (n + "Crouch", "_still"), (n + "Creep", "_creep")):
            if base not in clips:
                continue
            fr = []
            for p, mv in clips[base]["frames"]:
                p = {b: (rig.rot(*q) if isinstance(q, tuple) else q) for b, q in p.items()}
                p["spine_05"] = p.get("spine_05", np.eye(3)) @ rig.rot(Z, turn)
                for s, g in (("l", 1), ("r", -1)):
                    H = sk.fk(p, mv)[f"upperarm_{s}"][1]
                    U, L = anim.limb(sk, f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", H, np.array(grip[s]) + mv, (g * .55, .1, -1), (0, 1, 0))
                    anim.set_global(sk, p, mv, f"upperarm_{s}", U)
                    anim.set_global(sk, p, mv, f"lowerarm_{s}", L)
                    p[f"hand_{s}"] = np.eye(3)
                fr.append((anim.level_head(sk, p, mv), mv))
            out[m] = {**clips[base], "frames": fr}
    return out


def main():
    paths.WORK.mkdir(exist_ok=True)
    clips = {"Idle": anim.idle(sk), "Walk": anim.walk(sk), "Run": anim.run(sk), "Jump": anim.jump(sk), "Wave": anim.wave(sk)}
    for c in custom():
        p = paths.WORK / f"clip_{c['name']}.json"
        p.write_text(json.dumps(c))
        n, k = anim.from_json(sk, p)
        clips[n] = k
    clips.update(armed(clips))
    # crouching came later: at the end, so that the numbers of the other clips stay as they are
    clips["Crouch"], clips["Creep"] = low(30)
    a, b = low(9)
    clips.update({k: v for k, v in armed({**clips, "_still": a, "_creep": b}).items() if k not in clips})
    # bone matrices per frame, y-up: v' = M v, 3 rows of 4
    C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    rows, info = [], {}
    for n, c in clips.items():
        fr = c["frames"]
        info[n] = {"start": len(rows), "frames": len(fr), "loop": bool(c["loop"]), "speed": c["speed"]}
        for pose, mv in fr:
            pose = {b: (rig.rot(*q) if isinstance(q, tuple) else q) for b, q in pose.items()}
            fk = sk.fk(pose, mv)
            m = np.zeros((len(BODY), 3, 4), np.float32)
            for i, b in enumerate(BODY):
                R, H = fk[b]
                m[i, :, :3] = C @ R @ C.T
                m[i, :, 3] = C @ (H - R @ sk.J[b])
            rows.append(m)
    M = np.array(rows, np.float32)
    if not ULTRA:
        paths.squeeze("clips.pack", M.tobytes())
    kinds = {"man": {}, "man_cap": dict(hat="cap"), "woman": dict(f=True), "woman_skirt": dict(f=True, skirt=True), "vendor": dict(f=True, skirt=True, hat="ngob"), "officer": dict(police=True), "farmer": dict(hat="ngob")}
    Vs, Is, Ws, nv, ni, models = [], [], [], 0, 0, {}
    for n, k in kinds.items():
        e = {"kind": "person", "lod": []}
        for seg in ((72,) if ULTRA else (18, 8)):
            parts = person(**k, seg=seg)
            V, I, W = weighted(parts, tree_of([g for g, _ in parts]) if seg > 8 else None)
            top = np.argsort(-W, 1)[:, :4]
            tw = np.take_along_axis(W, top, 1)
            tw = np.round(tw / tw.sum(1, keepdims=True) * 255)
            tw[:, 0] += 255 - tw.sum(1)
            e["lod"].append([nv, len(V), ni, len(I)])
            Vs.append(V)
            Is.append(I)
            Ws.append(np.concatenate([top, tw], 1).astype(np.uint8))
            nv += len(V)
            ni += len(I)
        # check: skinned mesh must stay sane in every clip
        P = np.stack([V["p"][:, 0], -V["p"][:, 2], V["p"][:, 1]], 1).astype(float)
        models[n] = e
        print(n, [q[3] // 3 for q in e["lod"]], "tris")
    W26 = np.zeros((len(W), len(BODY)))                                # the check knows the body only: fingers count as the hand
    for i, b in enumerate(BONES):
        while b in UP:
            b = UP[b]
        W26[:, BODY.index(b)] += W[:, i]
    for n, c in clips.items():
        r = anim.check(sk, c, P, W26)
        print(f"{n:6s} {info[n]['frames']:4d} frames", r["issues"])
    V, I, W = np.concatenate(Vs), np.concatenate(Is), np.concatenate(Ws)
    paths.squeeze(("u_" if ULTRA else "") + "people.pack", V.tobytes() + I.tobytes() + W.tobytes())
    J = {b: [round(float(x), 5) for x in C @ sk.J[b]] for b in BODY}
    E = [[b, BONES.index(p), *[round(float(x), 5) for x in C @ j]] for b, p, j in hands.EXTRA]
    (paths.OUT / (("u_" if ULTRA else "") + "people.json")).write_text(json.dumps({"vertices": len(V), "indices": len(I), "models": models, "bones": BODY, "extra": E, "joints": J, "clips": info, "frames": len(M), "fps": anim.FPS}, separators=(",", ":")))
    print("people", len(V), "vertices;", len(M), "frames;", len(BONES), "bones")


main()
