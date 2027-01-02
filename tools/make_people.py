"""The sixteen people of the game, sculpted after the reference sheets: real anatomy (anatomy.py: the CC0 base mesh of MakeHuman on the skeleton of
character-tpose-rigging), faces fitted to the pictures and painted from them (portrait.py), clothes cut, draped and painted (wardrobe.py, cast.py,
drape.py), and the clips (character-animation). -> people.pack/json, u_people.pack/json, clips.pack, tex/p_*.webp, texu/p_*.webp
    python tools/make_people.py            builds everyone (four at a time)
    python tools/make_people.py clips      only the movements
    python tools/make_people.py one NAME   only the pieces of one person, kept in the work folder
Vertex layout = pack.VT, 4 bone indices, 4 weights (u1). c = metres per unit of the picture / 24 (two) and the mean of its slot; l = layer, person + 16 (+ 32: hair, cut
out by its opacity), slot: 1 shirt, 2 trousers or skirt, 3 skin, 4 hair."""
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
import paths
import bpy  # noqa: F401
import numpy as np
from im3d import anim, rig
import hands
import pack

NAMES = "farmer mechanic islander auntie rider scout biker boss bruiser runner ranger medic officer diver climber grandma".split()
SIZE = 1024                                      # of the picture of a person (the half of it for everyone below ultra)
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
T = json.loads((paths.SK / "character-tpose-rigging/templates/joints.json").read_text())["joints"]
sk = rig.Skeleton({k: v for k, v in T.items() if not any(f in k for f in rig.FINGERS)})
BODY = sk.names                                  # the clips move these 26; the game itself moves the fingers and the twist of the forearms
BONES = [*BODY, *[b for b, _, _ in hands.EXTRA]]
UP = {b: p for b, p, _ in hands.EXTRA}


def custom():
    st = lambda **k: k  # noqa: E731,F841
    both = lambda f: {k: v for s, g in (("l", 1), ("r", -1)) for k, v in f(s, g).items()}  # noqa: E731
    legs = both(lambda s, g: {f"thigh_{s}": [-96, 0, g * 7], f"calf_{s}": [43, 0, 0], f"foot_{s}": [6, 0, 0]})      # stretched towards the pedals: the floor of a car is higher than that of a chair
    drive = {**legs, **both(lambda s, g: {f"upperarm_{s}": [-52, 0, 0], f"lowerarm_{s}": [0, 0, -g * 28]}), "spine_02": [-6, 0, 0]}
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


def fists():
    """Bare hands: right, left, and a kick with the right foot. Hands and feet go to points in space by the IK of the skill; the hips and the chest turn with them."""
    base, mv0 = anim.idle(sk)["frames"][0]
    base = {b: (rig.rot(*q) if isinstance(q, tuple) else q) for b, q in base.items()}
    A, B = sk.J["foot_r"] * [1.1, 1, 1], sk.J["ball_r"] * [1.1, 1, 1]
    L0, R0 = sk.J["foot_l"] * [1.1, 1, 1] + [0, -.17, 0], B + rig.rot(X, 16) @ (A - B) + np.array([0, .17, 0])
    R, L = (-.13, -.27, 1.37), (.11, -.33, 1.40)                     # the guard in front of the face
    G = dict(r=R, l=L, turn=-14, lean=6, y=0, z=-.05, foot=R0, up=16)
    hi, mid = np.array([-.10, -.30, .66]), np.array([-.07, -.79, .92])
    sets = {
        "Punch": [(0, G), (.10, {**G, "r": (-.19, -.17, 1.33), "turn": -26}), (.21, {**G, "r": (-.01, -.66, 1.42), "turn": 30, "lean": 11, "y": -.07}), (.28, {**G, "r": (-.01, -.66, 1.42), "turn": 30, "lean": 11, "y": -.07}), (.5, G)],
        "PunchL": [(0, G), (.09, {**G, "l": (.17, -.22, 1.36), "turn": -2}), (.20, {**G, "l": (0, -.68, 1.43), "turn": -36, "lean": 10, "y": -.07}), (.27, {**G, "l": (0, -.68, 1.43), "turn": -36, "lean": 10, "y": -.07}), (.48, G)],
        "Kick": [(0, G), (.17, {**G, "foot": hi, "up": 30, "lean": 0, "y": -.05, "z": -.03}), (.30, {**G, "foot": mid, "up": -48, "lean": -16, "turn": 8, "y": -.10, "z": -.03, "l": (.20, -.24, 1.36), "r": (-.26, -.08, 1.20)}), (.38, {**G, "foot": mid, "up": -48, "lean": -16, "turn": 8, "y": -.10, "z": -.03, "l": (.20, -.24, 1.36), "r": (-.26, -.08, 1.20)}), (.55, {**G, "foot": hi, "up": 20, "lean": 0, "y": -.03}), (.78, G)],
    }
    out = {}
    for n, K in sets.items():
        fr = []
        for i in range(round(K[-1][0] * anim.FPS) + 1):
            t = i / anim.FPS
            j = next((k for k in range(1, len(K)) if t <= K[k][0]), len(K) - 1)
            u = min(1, (t - K[j - 1][0]) / (K[j][0] - K[j - 1][0]))
            u = u * u * (3 - 2 * u)
            q = {k: np.asarray(K[j - 1][1][k], float) * (1 - u) + np.asarray(K[j][1][k], float) * u for k in G}
            p, mv = dict(base), np.array([0, q["y"], q["z"]])
            p["spine_02"] = p.get("spine_02", np.eye(3)) @ rig.rot(X, q["lean"])
            for b, f in (("pelvis", .25), ("spine_03", .3), ("spine_05", .45)):
                p[b] = p.get(b, np.eye(3)) @ rig.rot(Z, q["turn"] * f)
            p = anim.legs(sk, p, mv, {"l": (L0, 0, 0), "r": (q["foot"], float(q["up"]), -float(q["up"]) if q["up"] > 0 and q["foot"][2] < .3 else 0)})
            for s, g in (("l", 1), ("r", -1)):
                H = sk.fk(p, mv)[f"upperarm_{s}"][1]
                U, W = anim.limb(sk, f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", H, q[s] + mv, (g * .7, .2, -1), (0, 1, 0))
                anim.set_global(sk, p, mv, f"upperarm_{s}", U)
                anim.set_global(sk, p, mv, f"lowerarm_{s}", W)
                p[f"hand_{s}"] = np.eye(3)
            fr.append((anim.level_head(sk, p, mv), mv))
        out[n] = {"frames": fr, "loop": False, "speed": 0, "planted": False}
    return out


def table():
    """At the food stall: sitting, eating with chopsticks from the table, eating while standing, cooking, carrying a bowl and putting it down."""
    def posed(base, mv0, q, sit):
        p, mv = dict(base), np.array(mv0, float) + (0, q["y"], q["z"])
        for b, f in (("spine_02", .4), ("spine_03", .35), ("spine_04", .25)):
            p[b] = p.get(b, np.eye(3)) @ rig.rot(X, q["lean"] * f)
        if sit == "squat":                                             # the feet stay where they are, one a little in front
            p = anim.legs(sk, p, mv, {s: (sk.J[f"foot_{s}"] * [1.25, 1, 1] + [0, (-.10 if s == "l" else .10) * min(1, -q["z"] / .3), 0], 0, 0) for s in "lr"})
        elif sit:
            p = anim.legs(sk, p, mv, {s: (np.array([g * .135, -.43, sk.J[f"foot_{s}"][2]]), 0, 0) for s, g in (("l", 1), ("r", -1))})
        for s, g in (("l", 1), ("r", -1)):
            H = sk.fk(p, mv)[f"upperarm_{s}"][1]
            U, W = anim.limb(sk, f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", H, np.array(q[s], float), (g * .6, .25, -1), (0, 1, 0))
            anim.set_global(sk, p, mv, f"upperarm_{s}", U)
            anim.set_global(sk, p, mv, f"lowerarm_{s}", W)
            p[f"hand_{s}"] = np.eye(3)
        nod = rig.rot(X, q["nod"])
        p = anim.level_head(sk, p, mv)
        p["head"] = p.get("head", np.eye(3)) @ nod
        return p, mv

    still = lambda L: [({b: (rig.rot(*q) if isinstance(q, tuple) else q) for b, q in p.items()}, mv) for p, mv in L]  # noqa: E731
    idle, walk = still(anim.idle(sk)["frames"]), still(anim.walk(sk)["frames"])

    def act(K, loop, sit=False):
        fr = []
        for i in range(round(K[-1][0] * anim.FPS) + 1):
            t = i / anim.FPS
            j = next((k for k in range(1, len(K)) if t <= K[k][0] + 1e-6), len(K) - 1)
            u = min(1, (t - K[j - 1][0]) / (K[j][0] - K[j - 1][0]))
            u = u * u * (3 - 2 * u)
            q = {k: np.asarray(K[j - 1][1][k], float) * (1 - u) + np.asarray(K[j][1][k], float) * u for k in K[0][1]}
            fr.append(posed(*idle[0], {**q, "lean": float(q["lean"]), "nod": float(q["nod"]), "y": float(q["y"]), "z": float(q["z"])}, sit))
        return {"frames": fr, "loop": loop, "speed": 0, "planted": False}

    Z0 = -.365                                                       # the hips of a person of 175 cm on a stool of 45 cm
    S = dict(r=(-.13, -.27, .655), l=(.13, -.27, .655), lean=3, nod=4, y=0, z=Z0)
    dip = dict(r=(-.18, -.33, .90), l=(.15, -.31, .80), lean=14, nod=16, y=0, z=Z0)
    bite = dict(r=(-.20, -.29, 1.02), l=(.15, -.31, .80), lean=17, nod=8, y=0, z=Z0)
    U = dict(r=(-.20, -.30, 1.30), l=(.15, -.25, 1.20), lean=4, nod=12, y=0, z=-.006)
    Ub = dict(U, r=(-.21, -.25, 1.38), nod=4)
    C = dict(r=(-.11, -.36, 1.08), l=(.11, -.36, 1.08), lean=2, nod=8, y=0, z=-.006)
    D = dict(r=(-.11, -.60, .90), l=(.11, -.60, .90), lean=26, nod=14, y=.05, z=-.03)
    O = dict(r=(-.24, -.52, .98), l=(.24, -.52, .98), lean=20, nod=12, y=.04, z=-.02)
    E = dict(r=(-.26, -.06, .84), l=(.26, -.06, .84), lean=0, nod=0, y=0, z=-.006)
    k1, k2 = dict(C, r=(-.14, -.44, 1.34), l=(.18, -.36, 1.10), nod=14, lean=6), dict(C, r=(-.14, -.46, 1.16), l=(.18, -.36, 1.10), nod=18, lean=9)

    def lying(up, thigh, calf, foot, l, r, z):
        """On the back, hips at the origin, head away from the front. l, r = places of the wrists, up = how far the shoulders are raised."""
        fr, n = [], 4 * anim.FPS
        for i in range(n):
            b = math.sin(2 * math.pi * i / n)                              # breath
            p, mv = {k: v for k, v in idle[0][0].items() if "thigh" not in k and "calf" not in k and "foot" not in k}, np.array([0, 0, z - sk.J["pelvis"][2]])
            p["pelvis"] = rig.rot(X, -90 + up * .3)
            for k, f in (("spine_02", .3), ("spine_03", .25), ("spine_04", .15)):
                p[k] = rig.rot(X, up * f + (.8 * b if k == "spine_03" else 0))
            p["neck_01"], p["head"] = rig.rot(X, 8 + up * .3), rig.rot(X, 6)
            for s, g in (("l", 1), ("r", -1)):
                e = 9 if s == "l" and thigh else 0                         # the knees are not exactly alike
                p[f"thigh_{s}"], p[f"calf_{s}"], p[f"foot_{s}"] = rig.rot(Y, -g * 4) @ rig.rot(X, thigh - up * .3 + e), rig.rot(X, calf - e * 1.5), rig.rot(X, foot + e * .5)
            for s, t, g in (("l", l, 1), ("r", r, -1)):
                H = sk.fk(p, mv)[f"upperarm_{s}"][1]
                U, W = anim.limb(sk, f"upperarm_{s}", f"lowerarm_{s}", f"hand_{s}", H, np.array(t, float) + (0, 0, .006 * b), (g, .1, -.25), (0, 1, 0))
                anim.set_global(sk, p, mv, f"upperarm_{s}", U)
                anim.set_global(sk, p, mv, f"lowerarm_{s}", W)
                p[f"hand_{s}"] = np.eye(3)
            fr.append((p, mv))
        return {"frames": fr + [fr[0]], "loop": True, "speed": 0, "planted": False}

    # the one who keeps the hens: a basket hangs from the left hand, the right one takes grain and strews it, or picks eggs out of the nest
    B = dict(r=(.10, -.27, .93), l=(.17, -.27, 1.10), lean=6, nod=12, y=0, z=-.006)
    up_, out_, end_ = dict(B, r=(-.06, -.36, 1.10), lean=4, nod=6), dict(B, r=(-.40, -.52, 1.04), lean=10, nod=10), dict(B, r=(-.50, -.26, .96), lean=5, nod=8)
    W0 = dict(r=(-.25, -.07, .84), l=(.27, -.08, .86), lean=0, nod=2, y=0, z=-.006)
    low_ = dict(r=(-.06, -.60, .36), l=(.33, -.24, .56), lean=40, nod=4, y=.10, z=-.36)
    egg_, lay_ = dict(low_, r=(-.02, -.52, .50), lean=36), dict(low_, r=(.24, -.25, .44), lean=34, nod=10)

    def tote():
        fr = []
        for p, mv in walk:
            p = dict(p)
            H = sk.fk(p, mv)["upperarm_l"][1]
            U, W = anim.limb(sk, "upperarm_l", "lowerarm_l", "hand_l", H, np.array((.27, -.05, .87)) + mv, (.6, .4, -1), (0, 1, 0))
            anim.set_global(sk, p, mv, "upperarm_l", U)
            anim.set_global(sk, p, mv, "lowerarm_l", W)
            p["hand_l"] = np.eye(3)
            fr.append((p, mv))
        return {"frames": fr, "loop": True, "speed": 1.35, "planted": True}

    return {
        "Sit": act([(0, S), (1.5, {**S, "lean": 4.5, "nod": 2}), (3, S)], True, True),
        "Eat": act([(0, dip), (.3, {**dip, "r": (-.16, -.35, .89)}), (.55, dip), (1.0, bite), (1.3, bite), (1.9, dip), (2.4, dip)], True, True),
        "EatUp": act([(0, U), (.3, {**U, "r": (-.18, -.32, 1.28)}), (.5, U), (.9, Ub), (1.2, Ub), (1.8, U), (2.4, U)], True),
        "Cook": act([(0, k1), (.35, k2), (.7, k1), (1.05, k2), (1.4, k1), (1.9, {**k1, "r": (.02, -.44, 1.27)}), (2.4, k1)], True),
        "Hold": act([(0, C), (1, {**C, "lean": 3}), (2, C)], True),
        "Carry": {"frames": [posed(p, mv, {**C, "z": 0}, False) for p, mv in walk], "loop": True, "speed": 1.35, "planted": True},
        "Serve": act([(0, C), (.45, D), (.6, D), (.75, O), (1.15, E)], False),
        "Rest": lying(0, 0, 3, 34, (.06, .16, .26), (-.33, .02, .09), .125),
        "Lounge": lying(26, -62, 116, 30, (.09, .15, .29), (-.09, .20, .30), .13),
        "Tote": tote(),
        "Feed": act([(0, B), (.15, B), (.55, up_), (.85, out_), (1.1, end_), (1.35, end_), (2.0, B), (2.2, B)], True),
        "Gather": act([(0, W0), (.7, low_), (.9, low_), (1.15, egg_), (1.5, lay_), (1.65, lay_), (2.0, low_), (2.15, low_), (2.35, egg_), (2.65, lay_), (2.8, lay_), (3.5, W0)], False, "squat"),
    }


def one(n):
    """Everything about one person -> work folder, pictures."""
    from PIL import Image
    import cast
    import drape
    import folk
    folk.BONES[:] = BONES
    c = cast.ALLP[n]()
    parts = c.parts + c.hold
    drape.dress(parts)
    C, H, R, lum, _ = folk.bake(parts, SIZE)
    for d, k in (("texu", 1), ("tex", 2)):
        im = Image.fromarray((C * 255).clip(0, 255).round().astype(np.uint8))
        h = Image.fromarray(((H / .008 + .5) * 255).clip(0, 255).round().astype(np.uint8))
        for q, x, ql in ((im, "c", 90), (h, "h", 86)):
            (q if k == 1 else q.resize((SIZE // k,) * 2, Image.LANCZOS)).save(paths.OUT / d / f"p_{n}_{x}.webp", quality=ql, method=6)
    tree = folk.tree_of(parts)
    id_, tile = {q["name"]: i for i, q in enumerate(json.loads((paths.OUT / "layers.json").read_text()))}, {q["name"]: q["tile"] for q in json.loads((paths.OUT / "layers.json").read_text())}
    tile["Hair"], id_["Hair"] = tile["Fabric"], id_["Fabric"]
    o = {"height": c.height}
    for name, L, lv in (("h", c.parts, 2), ("0", c.parts, 1), ("1", c.parts, 0), ("xh", c.hold, 2), ("x0", c.hold, 1), ("x1", c.hold, 0)):
        if not any(True for p in folk._parts(L, lv)):
            continue
        m = folk.mesh(L, lv, R, SIZE, tree)
        k = len(m["p"])
        V = np.zeros(k, pack.VT)
        V["p"], V["uv"] = m["p"] @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).T, m["uv"]
        nn = m["n"] @ np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).T
        V["n"][:, :3] = np.round(nn / (np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9) * 127)
        V["n"][:, 3] = np.round(m["ao"] * 127)
        # the weave of the material: metres per unit of the picture, from the triangles
        tile["Fabric"] = tile["Hair"] = .35
        t = np.array([tile[q] for q in m["layer"]])
        I = m["i"]  # noqa: E741
        g = np.full((k, 2), 1.5)
        for a in range(2):
            du, dt = np.ptp(m["uv"][I][:, :, a], axis=1), np.ptp(m["t"][I][:, :, a], axis=1)
            ok = du > 1e-4
            for c_ in range(3):
                g[I[ok, c_], a] = (dt / np.maximum(du, 1e-9))[ok]
        V["c"][:, :2] = np.clip(np.round(g / t[:, None] / 24 * 255), 1, 255)
        V["c"][:, 2] = [max(3, round(lum.get(int(q), .3) * 255)) for q in m["slot"]]
        V["l"][:, 0] = [id_[q] for q in m["layer"]]
        V["l"][:, 1] = 16 + NAMES.index(n) + 32 * (m["layer"] == "Hair")
        V["l"][:, 2] = m["slot"]
        W = m["w"]
        top = np.argsort(-W, 1)[:, :4]
        tw = np.take_along_axis(W, top, 1)
        tw = np.round(tw / tw.sum(1, keepdims=True) * 255)
        tw[:, 0] += 255 - tw.sum(1)
        # neighbours in the list are neighbours on the card (and in the zip)
        o["V" + name], o["I" + name], o["W" + name] = V, I.astype(np.uint32), np.concatenate([top, tw], 1).astype(np.uint8)
    np.savez(paths.WORK / f"person_{n}.npz", **o)
    print(f"{n:9s}", *[f"{q[1:]}:{len(o[q]) :6d}" for q in o if q[0] == "I"], "tris", flush=True)


def everyone():
    """Four at a time, then the two packs."""
    def go(n):
        r = subprocess.run([sys.executable, __file__, "one", n], capture_output=True, text=True, env={**os.environ, "OMP_NUM_THREADS": "1"})
        if r.returncode:
            raise SystemExit(f"{n}: {r.stdout[-800:]}{r.stderr[-2000:]}")
        print([q for q in r.stdout.splitlines() if "tris" in q][0], flush=True)
    if "pack" not in sys.argv:
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(go, NAMES))
    D = {n: dict(np.load(paths.WORK / f"person_{n}.npz")) for n in NAMES}
    out = []
    for levels, holds in ((("0", "1"), ("x0", "x1")), (("h",), ("xh",))):
        Vs, Is, Ws, nv, ni, models = [], [], [], 0, 0, {}
        for i, n in enumerate(NAMES):
            e = models[n] = {"kind": "person", "pic": i, "height": float(D[n]["height"]), "lod": [], "hold": []}
            for q in (*levels, *holds):
                if "V" + q not in D[n]:
                    continue
                V, I, W = D[n]["V" + q], D[n]["I" + q], D[n]["W" + q]  # noqa: E741
                e["hold" if q[0] == "x" else "lod"].append([nv, len(V), ni, I.size])
                Vs.append(V)
                Is.append(I.ravel())
                Ws.append(W)
                nv += len(V)
                ni += I.size
        out.append((np.concatenate(Vs), np.concatenate(Is), np.concatenate(Ws), models))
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
    clips.update(fists())                                              # last again, for the same reason
    clips.update(table())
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
    if "clips" in sys.argv:                                            # only the movements: the people stay as they are
        import gzip
        old = np.frombuffer(gzip.decompress((paths.OUT / "clips.pack").read_bytes()), np.float32).reshape(-1, len(BODY), 3, 4)
        same = min(len(old), info["Punch"]["start"])
        print("largest change of an older frame", float(np.abs(old[:same] - M[:same]).max()), same)
        paths.squeeze("clips.pack", M.tobytes())
        for q in ("people.json", "u_people.json"):
            d = json.loads((paths.OUT / q).read_text())
            (paths.OUT / q).write_text(json.dumps({**d, "clips": info, "frames": len(M)}, separators=(",", ":")))
        return
    paths.squeeze("clips.pack", M.tobytes())
    sets = everyone()
    V, _, W, models = sets[0]
    v0, nv = models["rider"]["lod"][0][:2]
    P, W = V["p"][v0:v0 + nv].astype(float), W[v0:v0 + nv]
    P = np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)
    W26 = np.zeros((nv, len(BODY)))                                    # the check knows the body only: fingers count as the hand
    for k in range(4):
        for i, b in enumerate(BONES):
            while b in UP:
                b = UP[b]
            W26[:, BODY.index(b)] += W[:, 4 + k] / 255 * (W[:, k] == i)
    for n, c in clips.items():                                         # a skinned mesh must stay sane in every clip
        r = anim.check(sk, c, P, W26)
        print(f"{n:6s} {info[n]['frames']:4d} frames", r["issues"])
    J = {b: [round(float(x), 5) for x in C @ sk.J[b]] for b in BODY}
    E = [[b, BONES.index(p), *[round(float(x), 5) for x in C @ j]] for b, p, j in hands.EXTRA]
    for pre, (V, I, W, models) in zip(("", "u_"), sets):  # noqa: E741
        paths.squeeze(pre + "people.pack", V.tobytes() + I.tobytes() + W.tobytes())
        (paths.OUT / (pre + "people.json")).write_text(json.dumps({"vertices": len(V), "indices": len(I), "models": models, "bones": BODY, "extra": E, "joints": J, "clips": info, "frames": len(M), "fps": anim.FPS}, separators=(",", ":")))
        print(pre + "people", len(V), "vertices;", len(I) // 3, "triangles;", len(M), "frames;", len(BONES), "bones")


if sys.argv[1:2] == ["one"]:
    one(sys.argv[2])
else:
    main()
