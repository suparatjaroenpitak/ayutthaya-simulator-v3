"""Turns im3d Geo parts into the game's compact mesh pack, with LODs, baked vertex AO and fracture chunks.
Material string: Layer[#rrggbb][!][*]  # = tint, ! = repainted per instance, * = emissive at night."""
import json
import math
import sys
import paths
import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from im3d import geo

LAYERS = {l["name"]: i for i, l in enumerate(json.loads((paths.OUT / "layers.json").read_text()))}
TILE = {l["name"]: l["tile"] for l in json.loads((paths.OUT / "layers.json").read_text())}
CAP = {"Plaster": "BrickNew", "PaintedWood": "Wood", "OldStucco": "RuinBrick", "PaintedMetal": "Steel", "Window": "Glass"}
VT = np.dtype([("p", "<f4", 3), ("uv", "<f4", 2), ("n", "i1", 4), ("c", "u1", 4), ("l", "u1", 4)])
DIRS = [Vector((math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t))) for i in range(20)
        for a, t in [(i * 2.39996, math.acos(1 - 2 * (i + .5) / 20))]]


def flat(g):
    if g is None:
        return []
    return [g] if isinstance(g, geo.Geo) else [x for k in g for x in flat(k)]


def parse(mat):
    flags = 0
    while mat[-1] in "!*":
        flags |= 1 if mat[-1] == "!" else 2
        mat = mat[:-1]
    name, _, c = mat.partition("#")
    col = [int(c[i:i + 2], 16) for i in (0, 2, 4)] if c else [255] * 3
    return name, col, flags


def srgb_lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def decimate(bm, ratio):
    """Planar dissolve, then collapse (what the game-ready-optimization skill does)."""
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(4), verts=bm.verts[:], edges=bm.edges[:], delimit={"UV"})
    if ratio < 1 and len(bm.faces) > 40:
        me = bpy.data.meshes.new("d")
        bm.to_mesh(me)
        o = bpy.data.objects.new("d", me)
        bpy.context.scene.collection.objects.link(o)
        m = o.modifiers.new("d", "DECIMATE")
        m.ratio = ratio
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        bm.clear()
        bm.from_mesh(e)
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)


def soup(geos, bvh=None, reach=4.0, height=None):
    """-> (vertex array, index array); duplicate corners merged."""
    rows, idx, n = [], [], 0
    for g in geos:
        name, col, flags = parse(g.mat)
        me = bpy.data.meshes.new("s")
        g.bm.to_mesh(me)
        if not len(me.polygons):
            bpy.data.meshes.remove(me)
            continue
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(getattr(g, "smooth", 38)))
        me.calc_loop_triangles()
        nl = len(me.loops)
        co = np.zeros(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        lv = np.zeros(nl, int)
        me.loops.foreach_get("vertex_index", lv)
        nr = np.zeros(nl * 3, np.float32)
        me.corner_normals.foreach_get("vector", nr)
        uv = np.zeros(nl * 2, np.float32)
        me.uv_layers[geo.UV].data.foreach_get("uv", uv)
        tr = np.zeros(len(me.loop_triangles) * 3, int)
        me.loop_triangles.foreach_get("loops", tr)
        mi = np.zeros(len(me.polygons), int)
        me.polygons.foreach_get("material_index", mi)
        lp = np.zeros(nl, int)
        for p in me.polygons:
            if mi[p.index]:
                lp[p.loop_start:p.loop_start + p.loop_total] = 1
        co, nr, uv = co.reshape(-1, 3)[lv], nr.reshape(-1, 3), uv.reshape(-1, 2)
        if hasattr(g, "puff"):                                   # leaves: soft normals from the crown centre
            d = co - np.array(g.puff)
            nr = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-6) * .8 + np.array([0, 0, .45])
            nr /= np.linalg.norm(nr, axis=1, keepdims=True)
        v = np.zeros(nl, VT)
        cap = CAP.get(name, name)
        tile = np.where(lp, TILE[cap], TILE[name])[:, None]
        v["p"] = np.round(np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1), 4)
        v["uv"] = np.round(uv if getattr(g, "uvraw", False) else uv / tile, 4)
        ao = np.ones(nl)
        if bvh:
            key = {}
            for i in range(nl):
                k = (lv[i], *np.round(nr[i], 1))
                if k not in key:
                    N = Vector(nr[i].tolist())
                    o = Vector(co[i].tolist()) + N * .03
                    hit = tot = 0
                    for D in DIRS:
                        w = D.dot(N)
                        if w > .05:
                            tot += w
                            h = bvh.ray_cast(o, D, reach)
                            if h[0] is not None:
                                hit += w * (1 - h[3] / reach)
                            elif D.z < 0 and o.z + D.z * reach < 0:
                                hit += w * .5
                    key[k] = 1 - .85 * hit / max(tot, 1e-6)
                ao[i] = key[k]
        v["n"][:, :3] = np.round(np.stack([nr[:, 0], nr[:, 2], -nr[:, 1]], 1) * 127)
        v["n"][:, 3] = np.round(ao * 127)
        v["c"][:, :3] = np.where(lp[:, None], 255, np.round(srgb_lin(col) * 255))
        v["c"][:, 3] = 255
        v["l"][:, 0] = np.where(lp, LAYERS[cap], LAYERS[name])
        v["l"][:, 1] = np.where(lp, 0, flags)
        v["l"][:, 2] = getattr(g, "slot", 0)
        rows.append(v)
        idx.append(tr + n)
        n += nl
        bpy.data.meshes.remove(me)
    if not rows:
        return np.zeros(0, VT), np.zeros(0, np.uint32)
    V, I = np.concatenate(rows), np.concatenate(idx)
    u, inv = np.unique(V.view(np.dtype((np.void, VT.itemsize))), return_inverse=True)
    order = np.full(len(u), len(V))
    np.minimum.at(order, inv.ravel(), np.arange(len(V)))
    rank = np.argsort(np.argsort(order))
    return V[np.sort(order)], rank[inv.ravel()][I].astype(np.uint32)


def tree_of(geos):
    vs, fs = [], []
    for g in geos:
        if hasattr(g, "puff"):
            continue
        b = len(vs)
        g.bm.verts.index_update()
        vs += [v.co.copy() for v in g.bm.verts]
        fs += [[v.index + b for v in f.verts] for f in g.bm.faces]
    return BVHTree.FromPolygons(vs, fs) if fs else None


def side(bm, co, no, keep_pos):
    """Copy of the part of a closed solid on one side of a plane, with the cut capped."""
    b = bm.copy()
    r = bmesh.ops.bisect_plane(b, geom=b.verts[:] + b.edges[:] + b.faces[:], plane_co=co, plane_no=no, clear_inner=keep_pos, clear_outer=not keep_pos)
    ed = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
    if ed:
        new = bmesh.ops.holes_fill(b, edges=ed, sides=0)["faces"]
        lay = b.loops.layers.uv[geo.UV]
        b.normal_update()
        for f in new:
            f.material_index = 1
            ax = max(range(3), key=lambda k: abs(f.normal[k]))
            u, w = [k for k in range(3) if k != ax]
            for lp in f.loops:
                lp[lay].uv = (lp.vert.co[u], lp.vert.co[w])
    return b


def fracture(geos, size, seed=1):
    """Break the solids along slightly tilted planes about `size` metres apart -> {cell: [Geo]}."""
    r = np.random.default_rng(seed)
    B = np.array([g.bounds() for g in geos])
    lo, hi = B[:, 0].min(0), B[:, 1].max(0)
    planes = []
    for ax in range(3):
        n = max(1, round((hi[ax] - lo[ax]) / (size[ax] if hasattr(size, "__len__") else size)))
        for i in range(1, n):
            no = np.eye(3)[ax] + r.normal(0, .13, 3) * (np.arange(3) != ax)
            c = (lo + hi) / 2
            c[ax] = lo[ax] + (hi[ax] - lo[ax]) * (i + r.uniform(-.16, .16)) / n
            planes.append((ax, Vector(c), Vector(no).normalized()))
    cells = {}
    for g in geos:
        a, b = g.bounds()
        parts = [([0, 0, 0], g.bm.copy())]
        small = (b - a).max() < 1.1 or hasattr(g, "puff") or getattr(g, "whole", False)
        for ax, co, no in planes:
            out = []
            for k, bm in parts:
                d = np.array([(v.co - co).dot(no) for v in bm.verts])
                up = [*k]
                up[ax] += 1
                if small:
                    out.append((up if d.mean() > 0 else k, bm))
                elif d.min() > -.02:
                    out.append((up, bm))
                elif d.max() < .02:
                    out.append((k, bm))
                else:
                    out += [(up, side(bm, co, no, True)), (k, side(bm, co, no, False))]
                    bm.free()
            parts = out
        for k, bm in parts:
            if len(bm.faces):
                q = geo.Geo(bm, g.mat, None, True)
                for f in ("puff", "smooth", "uvraw", "slot"):
                    if hasattr(g, f):
                        setattr(q, f, getattr(g, f))
                cells.setdefault(tuple(k), []).append(q)
    return cells


def lod(geos, min_size, ratio):
    out = []
    for g in geos:
        a, b = g.bounds()
        if (b - a).max() < min_size and not getattr(g, "keep", False):
            continue
        q = geo.Geo(g.bm.copy(), g.mat, None, True)
        for f in ("puff", "smooth", "uvraw", "slot"):
            if hasattr(g, f):
                setattr(q, f, getattr(g, f))
        if getattr(g, "far", None) == "box":                     # wall with openings -> plain slab
            q = geo.box(*(b - a), 0, 1, g.mat).move(*((a + b) / 2))
        elif getattr(g, "far", None) == "pane":                  # window -> plate that stands out of that slab
            ax, c = int(np.argmin(b - a)), (a + b) / 2
            for v in q.bm.verts:
                v.co[ax] = c[ax] + (.16 if v.co[ax] > c[ax] else -.16)
        if not hasattr(g, "puff"):
            decimate(q.bm, ratio)
        out.append(q)
    return out


def boxes(geos):
    """Walk/drive collision: y-up boxes [x0, y0, z0, x1, y1, z1]; boxes inside another one are dropped."""
    q = []
    for g in geos:
        for c in g.col:
            a = np.array(c)
            lo, hi = a.min(0), a.max(0)
            if (hi - lo).max() > .45 and np.sort(hi - lo)[1] > .2:
                q.append([lo[0], lo[2], -hi[1], hi[0], hi[2], -lo[1]])
    q.sort(key=lambda b: -(b[3] - b[0]) * (b[4] - b[1]) * (b[5] - b[2]))
    out = []
    for b in q:
        if not any(all(b[i] >= o[i] - .02 and b[i + 3] <= o[i + 3] + .02 for i in range(3)) for o in out):
            out.append(b)
    return [[round(float(v), 2) for v in b] for b in out]


class Pack:
    def __init__(s, only=None):
        s.v, s.i, s.nv, s.ni, s.m = [], [], 0, 0, {}

    def _put(s, geos, bvh, reach):
        V, I = soup(geos, bvh, reach)
        r = [s.nv, len(V), s.ni, len(I)]
        s.v.append(V)
        s.i.append(I)
        s.nv += len(V)
        s.ni += len(I)
        return r

    def add(s, name, geos, kind="prop", chunk=None, l1=(.7, .5), l2=(1.9, .25), lods=None, reach=4.0, **meta):
        geos = flat(geos)
        B = np.array([g.bounds() for g in geos])
        lo, hi = B[:, 0].min(0), B[:, 1].max(0)
        bvh = tree_of(geos)
        lv = [geos, *(lods if lods else [lod(geos, *l1), lod(geos, *l2)])]
        e = {"kind": kind, "size": [round(float(x), 3) for x in (hi - lo)], "min": [round(float(x), 3) for x in (lo[0], lo[2], -hi[1])],
             "max": [round(float(x), 3) for x in (hi[0], hi[2], -lo[1])], "lod": [s._put(flat(g), bvh, reach) for g in lv], **meta}
        if kind in ("building", "temple", "ruin"):
            e["col"] = boxes(geos)
        if chunk:
            cells = fracture(geos, chunk, len(name))
            e["chunks"] = []
            for k in sorted(cells):
                q = np.array([g.bounds() for g in cells[k]])
                a, b = q[:, 0].min(0), q[:, 1].max(0)
                r = s._put(cells[k], None, reach)
                e["chunks"].append([*r, *(round(float(x), 2) for x in (a[0], a[2], -b[1], b[0], b[2], -a[1]))])
        s.m[name] = e
        print(f"{name:16s} tris {[r[3] // 3 for r in e['lod']]} chunks {len(e.get('chunks', []))} size {e['size']}", flush=True)

    def save(s, stem):
        V, I = np.concatenate(s.v), np.concatenate(s.i)
        paths.squeeze(f"{stem}.pack", V.tobytes() + I.tobytes())
        (paths.OUT / f"{stem}.json").write_text(json.dumps({"vertices": len(V), "indices": len(I), "models": s.m}, separators=(",", ":")))
        print(stem, len(V), "vertices", round((V.nbytes + I.nbytes) / 1e6, 1), "MB")
