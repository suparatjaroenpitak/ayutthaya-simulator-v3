"""The hand of the game's people: finger joints from the T-pose template (character-tpose-rigging), two twist bones of the forearm, and its pose
as plain matrices. Used by make_people.py (mesh, weights) and grips.py (how a hand holds a gun). Blender axes: palm down = -Z, fingers = +-X, thumb = -Y."""
import json
import numpy as np
import paths
from im3d import rig

T = json.loads((paths.SK / "character-tpose-rigging/templates/joints.json").read_text())["joints"]
SIZE = .92                                       # of the template's hand, which is long for 175 cm
FING = ("index", "middle", "ring", "pinky")
ALL = ("thumb", *FING)
RAD = {"thumb": (.0125, .0108, .0098, .0082), "index": (.0100, .0092, .0084, .0068), "middle": (.0102, .0094, .0086, .0070), "ring": (.0098, .0090, .0082, .0067), "pinky": (.0088, .0080, .0073, .0060)}


def _joints():
    o, h = {}, np.array(T["hand_l"], float)
    for f in ALL:
        for k in ("01", "02", "03", "03_end"):
            p = h + (np.array(T[f"{f}_{k}_l"], float) - h) * SIZE
            o[f"{f}_{k}"] = p
    return o


L = _joints()
HAND = np.array(T["hand_l"], float)
MIR = np.array([-1, 1, 1.])


def joint(f, k, s):
    return L[f"{f}_{k}"] * (MIR if s == "r" else 1)


# bones after the 26 of the body: name, parent, joint
EXTRA = []
for s in ("l", "r"):
    EXTRA.append((f"twist_{s}", f"lowerarm_{s}", np.array(T["lowerarm_l"], float) * (MIR if s == "r" else 1)))
    for f in ALL:
        for i, k in enumerate(("01", "02", "03")):
            EXTRA.append((f"{f}_{k}_{s}", f"hand_{s}" if i == 0 else f"{f}_0{i}_{s}", joint(f, k, s)))


def rv(v):
    """Rotation from a vector (axis times radians)."""
    a = float(np.linalg.norm(v))
    return np.eye(3) if a < 1e-9 else rig.rot(v, np.degrees(a))


def flex(s, a):
    """Bend towards the palm by a radians."""
    return np.array([0, a if s == "l" else -a, 0])


_d = L["thumb_03"] - L["thumb_02"]
THUMB = np.cross(_d, np.array([.55, .35, -.75]))
THUMB /= np.linalg.norm(THUMB)                   # axis about which the two outer joints of the left thumb bend: towards the palm and the fingers


def thumbflex(s, a):
    v = THUMB * a
    return v if s == "l" else np.array([v[0], -v[1], -v[2]])


def pose(f, s, V):
    """Three rotation vectors -> the skin matrices (R, t) of the three bones in the space of the resting hand."""
    R, t, o = np.eye(3), np.zeros(3), []
    for k, v in zip(("01", "02", "03"), V):
        j, Q = joint(f, k, s), rv(v)
        t = R @ (j - Q @ j) + t
        R = R @ Q
        o.append((R, t))
    return o


def points(f, s, V, n=4):
    """Balls along the posed finger: (segment, place, radius)."""
    o = []
    for i, (R, t) in enumerate(pose(f, s, V)):
        a, b = joint(f, f"0{i + 1}", s), joint(f, f"0{i + 2}" if i < 2 else "03_end", s)
        r0, r1 = RAD[f][i], RAD[f][i + 1]
        if i == 2:
            b = b - (b - a) / np.linalg.norm(b - a) * r1
        for u in np.linspace(.25 if i == 0 else .12, 1, n):
            o.append((i, R @ (a + (b - a) * u) + t, r0 + (r1 - r0) * u))
    return o


# how far the skin of the palm lies below each of those places (0.1 mm): measured on the sculpted hands (anatomy.py)
DOWN = [147, 248, 252, 181, 137, 114, 169, 195, 169, 133, 161, 195, 162, 194, 169, 141, 157, 166, 134, 177, 165, 143, 136, 119, 191, 220, 239, 176, 131]


def palm(s):
    """Balls of the palm."""
    o, h = [], HAND
    for f, w in (("index", .25), ("middle", .1), ("ring", -.1), ("pinky", -.3)):
        b = L[f"{f}_01"]
        a = h + np.array([.012, (b[1] - h[1]) * .55, 0])
        o += [(a + (b - a) * u, .0135 - .0025 * u) for u in np.linspace(0, .97, 6)]
    a, b = h + np.array([.02, -.014, -.003]), L["thumb_01"] + np.array([0, .003, 0])
    o += [(a + (b - a) * u, .0145) for u in (.3, .7, 1)]
    a, b = L["thumb_01"], L["index_01"]
    o += [(a + (b - a) * u + np.array([0, .006, 0]), .009) for u in (.35, .65)]        # the web between thumb and finger
    return [((p - [0, 0, max(0, d * 1e-4 - r)]) * (MIR if s == "r" else 1), r) for (p, r), d in zip(o, DOWN)]


# ---------------------------------------------------------------- mesh of the left hand (the right one is its mirror)
def _ring(c, d, r, w, seg, flat_=1.0):
    """Ellipse around the direction d; flat_ = height : width."""
    d = d / np.linalg.norm(d)
    u = np.cross(d, [0, 0, 1.])
    u /= np.linalg.norm(u)
    v = np.cross(u, d)
    a = np.arange(seg) * 2 * np.pi / seg
    return [tuple(c + u * np.cos(k) * r * w + v * np.sin(k) * r * flat_) for k in a]


def _smooth(x, c, w):
    return np.clip((x - c) / w + .5, 0, 1)


def finger(f, seg, thin=1.0):
    """-> (rings, weight function(P) -> {bone: weight}, direction of the last piece)"""
    J = [L[f"{f}_{k}"] for k in ("01", "02", "03", "03_end")]
    rad = [r * thin for r in RAD[f]]
    hd = seg > 9
    root = HAND + np.array([.016, -.012, -.002]) if f == "thumb" else J[0] + np.array([-.020, 0, .001])
    Q = [root, *J]
    rr = [rad[0] * (1.22 if f == "thumb" else .96), *rad]
    at, rows = [0.], []
    for a, b in zip(Q, Q[1:]):
        at.append(at[-1] + float(np.linalg.norm(b - a)))
    for i in range(4):
        u_ = (0, .3, .62, .86) if hd else (0, .5) if i else (0, .7)
        for u in u_:
            s = at[i] + (at[i + 1] - at[i]) * u
            if i == 3 and u > .7:
                continue
            bump = 1 + (.05 if hd and i and u == 0 else 0) - (.05 if hd and .2 < u < .7 else 0)
            rows.append((s, (rr[i] + (rr[i + 1] - rr[i]) * u) * bump))
    e, r = at[4], rr[4]
    rows += [(e - r * k, r * q) for k, q in (((1.1, 1.0), (.62, .90), (.28, .68), (.06, .34)) if hd else ((.8, .95), (.1, .45)))]
    P = np.array(Q)

    def place(s):
        i = min(3, max(0, int(np.searchsorted(at, s, side="right")) - 1))
        return P[i] + (P[i + 1] - P[i]) * ((s - at[i]) / (at[i + 1] - at[i])), i

    def tang(s):
        a, b = place(max(0, s - .006))[0], place(min(at[4], s + .006))[0]
        return b - a
    rings = [_ring(place(s)[0], tang(s), q, 1.0, seg, .94) for s, q in rows]

    def along(X):
        """Distance along the finger of free points."""
        best, o = np.full(len(X), 9.), np.zeros(len(X))
        for i in range(4):
            d = P[i + 1] - P[i]
            k = at[i + 1] - at[i]
            u = (X - P[i]) @ d / k
            c = np.clip(u, 0 if i else -1, k if i < 3 else 1)
            dist = np.linalg.norm(X - P[i] - np.outer(c / k, d), axis=1)
            w = dist < best - 1e-6
            best[w], o[w] = dist[w], at[i] + c[w]
        return o

    def weight(X):
        s = along(X)
        a, b, c = _smooth(s, at[1], .016), _smooth(s, at[2], .010), _smooth(s, at[3], .009)
        return {"hand": 1 - a, f"{f}_01": a - a * b, f"{f}_02": a * b - a * b * c, f"{f}_03": a * b * c}
    return rings, weight, (P[4] - P[3]) / (at[4] - at[3])


def mesh(seg, thin=1.0):
    """Parts of the left hand: [(kind, rings or (centre, direction, radius), weight function)], kind = skin | nail."""
    from im3d import geo
    hd = seg >= 30
    o = []
    y = -.0107
    rows = [(.700, y, 1.4047, .037, .052), (.722, y - .001, 1.4045, .036, .057), (.745, y - .003, 1.4035, .036, .070), (.770, y - .0035, 1.4025, .034, .080), (.795, y - .0035, 1.402, .030, .083), (.812, y - .003, 1.4025, .026, .081), (.824, y - .003, 1.4025, .016, .070)]
    k = max(8, seg // 2) if hd else 10
    o.append(("skin", [[(x, yy + p, z + q) for p, _, q in geo.superellipse(0, 0, d * (thin if x > .72 else 1), h * (thin if x > .72 else 1), 2.5, k)] for x, yy, z, h, d in rows], lambda X: {"hand": np.ones(len(X))}))
    for f in ALL:
        rings, w, d = finger(f, 14 if hd else 6, thin)
        o.append(("skin", rings, w))
        if hd:
            tip = L[f"{f}_03_end"]
            o.append(("nail", (tip - d * RAD[f][3] * 1.15, d, RAD[f][3] * thin), w))
    return o
