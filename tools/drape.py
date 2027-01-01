"""Real folds: the garments of cast.py fall in Blender's cloth simulation (skill cloth-sim: pin groups with a soft edge, a simple body as collider,
settle, then bake). The settled cloth replaces the surface of the part, so every level of detail and the painting get the same folds."""
import hashlib
import numpy as np
import bpy
from scipy import ndimage
import paths

PRE = {"soft": (.25, .15), "mid": (.3, .8), "stiff": (.4, 3.)}            # mass, bending


def _mesh(name, P, wrap):
    h, k = P.shape[:2]
    if wrap:
        P, k = P[:, :-1], k - 1
    i = np.arange(h * k).reshape(h, k)
    j = np.roll(i, -1, 1) if wrap else i[:, 1:]
    a = i if wrap else i[:, :-1]
    F = np.stack([a[:-1].ravel(), j[:-1].ravel(), j[1:].ravel(), a[1:].ravel()], 1)
    m = bpy.data.meshes.new(name)
    m.from_pydata(P.reshape(-1, 3).tolist(), [], F.tolist())
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    return o


def settle(f, res, wrap, pins, colliders, gravity=(0, 0, -9.8), grow=.06, kind="mid", frames=26, scale=4.):
    """f(u, v) -> the same cloth after it has fallen, as rows of points. pins(u, v) = 0..1. Worked at four times the size: steadier."""
    u, v = np.meshgrid(np.linspace(0, 1, res[0] + 1), np.linspace(0, 1, res[1] + 1))
    P = f(u, v)
    key = hashlib.sha1(b"4" + np.round(P, 4).tobytes() + pins(u, v).tobytes() + b"".join(np.round(c, 4).tobytes() for c in colliders) + repr((gravity, grow, kind, frames)).encode()).hexdigest()[:20]
    (paths.WORK / "drape").mkdir(parents=True, exist_ok=True)
    fn = paths.WORK / "drape" / f"{key}.npy"
    if fn.exists():
        return P, np.load(fn)
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc.gravity = gravity
    sc.frame_start, sc.frame_end = 1, frames
    for C in colliders:
        N = np.cross(np.gradient(C, axis=1), np.gradient(C, axis=0))                     # a collider only pushes outwards: its faces must look that way
        if np.sum(N * (C - C.mean((0, 1)))) < 0:
            C = C[:, ::-1]
        c = _mesh("COL", C * scale, False)
        c.modifiers.new("c", "COLLISION")
        c.collision.thickness_outer, c.collision.cloth_friction = .012, 12
    o = _mesh("cloth", P * scale, wrap)
    w = pins(u, v)
    w = (w[:, :-1] if wrap else w).ravel()
    g = o.vertex_groups.new(name="PIN_Cloth")
    for i, x in enumerate(w):
        if x > 0:
            g.add([i], float(x), "REPLACE")
    m = o.modifiers.new("cloth", "CLOTH")
    s, q = m.settings, m.collision_settings
    s.quality, s.mass, s.bending_model = 7, PRE[kind][0], "ANGULAR"
    s.bending_stiffness = PRE[kind][1]
    s.tension_stiffness = s.compression_stiffness = 18
    s.shear_stiffness, s.air_damping = 6, 2.5
    s.vertex_group_mass, s.pin_stiffness = "PIN_Cloth", 1.5
    s.shrink_min = -grow
    q.use_collision, q.distance_min, q.collision_quality = True, .008, 3
    q.use_self_collision = False
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    for i in range(1, frames + 1):
        sc.frame_set(i)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    X = np.empty(len(e.data.vertices) * 3)
    e.data.vertices.foreach_get("co", X)
    X = X.reshape(P.shape[0], -1, 3) / scale
    if wrap:
        X = np.concatenate([X, X[:, :1]], 1)
    bad = ~np.isfinite(X).all() or np.abs(X - P).max() > .25
    X = P.copy() if bad else X
    if bad:
        print("  cloth ran away, kept as drawn")
    np.save(fn, X.astype(np.float32))
    return P, X


def surface(X, wrap):
    """Rows of points -> f(u, v), smooth between them."""
    h, k = X.shape[:2]
    C = [ndimage.spline_filter(X[..., i], order=3, mode="nearest") for i in range(3)]

    def f(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        c = np.stack([np.clip(v, 0, 1) * (h - 1), np.clip(u, 0, 1) * (k - 1)]).reshape(2, -1)
        return np.stack([ndimage.map_coordinates(q, c, order=3, mode="nearest", prefilter=False).reshape(u.shape) for q in C], -1)
    return f


def dress(parts):
    """Let all parts with .sim fall. Afterwards part.f is the settled cloth and part.fold(u, v) how far it stands out (+) or in (-)."""
    for p in parts:
        k = getattr(p, "sim", None)
        if not k:
            continue
        P, X = settle(p.f, k.get("res", (72, 84)), p.wrap, k["pins"], k["col"](), k.get("gravity", (0, 0, -9.8)), k.get("grow", .06), k.get("kind", "mid"), k.get("frames", 26))
        from folk import normals
        d = np.sum((X - P) * normals(P, p.wrap, p.hint), -1)
        md = "wrap" if p.wrap else "nearest"
        lo = ndimage.gaussian_filter(d, 5, mode=("nearest", md))
        q = ndimage.gaussian_filter(d, .6, mode=("nearest", md)) - lo
        h, w = q.shape
        p.redo(surface(X, p.wrap))
        p.fold = lambda u, v, q=q, h=h, w=w: ndimage.map_coordinates(q, np.stack([np.clip(v, 0, 1) * (h - 1), np.clip(u, 0, 1) * (w - 1)]).reshape(2, -1), order=1).reshape(np.shape(u))
    over(parts)


def over(parts):
    """Straps lie on the cloth as it has settled."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    from folk import through, unit
    V, F, b = [], [], 0
    for p in parts:
        if not getattr(p, "sim", None):
            continue
        X = p.f(*np.meshgrid(np.linspace(0, 1, 73), np.linspace(0, 1, 73)))
        a = np.arange(73 * 73).reshape(73, 73) + b
        V.append(X.reshape(-1, 3))
        F.append(np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], -1).reshape(-1, 4))
        b += 73 * 73
    if not V:
        return
    t = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())
    for p in parts:
        if not hasattr(p, "way"):
            continue
        P, N, shape, h = p.way
        v = np.linspace(0, 1, 36)
        P, N = through(P, v), unit(through(N, v))
        u = np.zeros(36)
        for i in range(36):
            r = t.ray_cast(Vector(P[i] + N[i] * .07), Vector(-N[i]), .11)
            u[i] = .07 - r[3] + h if r[0] is not None else 0
        u = np.maximum(ndimage.gaussian_filter1d(ndimage.maximum_filter1d(u, 3), 1.2), u)
        p.redo(shape(P + N * u[:, None], N))
