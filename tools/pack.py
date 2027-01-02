"""Turns im3d Geo parts into the game's compact mesh pack, with LODs, baked vertex AO and fracture chunks.
Material string: Layer[#rrggbb][!][*][^]  # = tint, ! = repainted per instance, * = emissive at night, ^ = polished car paint."""
import json
import math
import os
import sys
import paths
import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from im3d import geo
import ultra
import interiors
import dress
import things
import hens
import housekit
from housekit import Door

KEEP = ("puff", "smooth", "uvraw", "slot", "fine", "field", "dye")
LAYERS = {l["name"]: i for i, l in enumerate(json.loads((paths.OUT / "layers.json").read_text()))}
TILE = {l["name"]: l["tile"] for l in json.loads((paths.OUT / "layers.json").read_text())}
CAP = {"Plaster": "BrickNew", "PaintedWood": "Wood", "OldStucco": "RuinBrick", "PaintedMetal": "Steel", "Window": "Glass"}
VT = np.dtype([("p", "<f4", 3), ("uv", "<f4", 2), ("n", "i1", 4), ("c", "u1", 4), ("l", "u1", 4)])
LIFT, USED = 8, 16                               # flags: the tint counts four times; old and used (rust, grime, worn edges: see src/assets.js)
SCAN = json.loads((paths.OUT.parents[1] / "tools/data/scan.json").read_text())      # colours measured in the reference pictures: {model: {material as written in the source: #rrggbb}}
CLEAN = {"Glass", "Window", "Leaf", "Palm", "Grass", "Flower", "Blade", "GGrass", "Sign", "Gold", "Skin"}
AGED = {"thai", "woodhouse", "shopwood", "shop3", "shop4", "market", "warehouse", "gas", "station", "school", "den", "sala", "hut", "barn", "mill", "farmstand", "tractor", "harvester", "sack", "hoe", "sickle", "can", "pump", "board",
        "forsale", "scarecrow", "henfeeder", "henstep", "nestbox", "henwater", "boat", "motorbike", "hammer", "rail", "bridge"}
FRESH = {"mangoes", "pinecrate", "bananas", "leafpacket", "fern", "bougain_pot", "teajar", "fruitbowl", "flowervase", "mealset", "palmpot", "compass"}      # food and plants: not old
NOW = ["", False]                                # model that is being packed, and whether it is an old one
MEAN = {}
IDS = {} if os.environ.get("IM3D_IDS") else None                  # for tools/scan_colour.py: numbers the materials of every model (not for the game)


def mean(name):
    """Average linear colour of a texture."""
    if name not in MEAN:
        from PIL import Image
        MEAN[name] = srgb_lin(np.asarray(Image.open(paths.OUT / "tex" / f"{name}_c.webp").convert("RGB").resize((64, 64)))).mean((0, 1))
    return MEAN[name]


DIRS = [Vector((math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t))) for i in range(20)
        for a, t in [(i * 2.39996, math.acos(1 - 2 * (i + .5) / 20))]]


def flat(g):
    if g is None:
        return []
    return [g] if isinstance(g, geo.Geo) else [x for k in g for x in flat(k)]


def parse(mat):
    flags = 0
    while mat[-1] in "!*^":
        flags |= {"!": 1, "*": 2, "^": 4}[mat[-1]]
        mat = mat[:-1]
    mat = SCAN.get(NOW[0], {}).get(mat, mat)
    name, _, c = mat.partition("#")
    col = [int(c[i:i + 2], 16) for i in (0, 2, 4)] if c else [255] * 3
    return name, col, flags


def srgb_lin(c):
    c = np.asarray(c, float) / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def decimate(bm, ratio, flat=True):
    """Planar dissolve, then collapse (what the game-ready-optimization skill does). flat=False: sculpted skin, only collapse."""
    if flat:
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
        if name == "BrickNew" and not getattr(g, "uvraw", False):    # courses lie level on every wall, whatever the longest side of the part is
            for p in me.polygons:
                if abs(p.normal.z) < .5 and not mi[p.index]:
                    q = slice(p.loop_start, p.loop_start + p.loop_total)
                    uv[q] = np.stack([co[q, 1 if abs(p.normal.x) > abs(p.normal.y) else 0], co[q, 2]], 1)
        if hasattr(g, "puff"):                                   # leaves: soft normals from the crown centre
            d = co - np.array(g.puff)
            nr = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-6) * .8 + np.array([0, 0, .45])
            nr /= np.linalg.norm(nr, axis=1, keepdims=True)
        if hasattr(g, "field"):                                  # sculpted: the normals of the clay itself, whatever is left of its triangles
            nr = g.field(co).astype(np.float32)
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
                            elif D.z < 0 and not things.AIR and o.z + D.z * reach < 0:
                                hit += w * .5
                    key[k] = 1 - .85 * hit / max(tot, 1e-6)
                ao[i] = key[k]
        v["n"][:, :3] = np.round(np.stack([nr[:, 0], nr[:, 2], -nr[:, 1]], 1) * 127)
        v["n"][:, 3] = np.round(ao * 127)
        tint = srgb_lin(col)
        if things.EXACT and "#" in g.mat and name not in ("Glass", "Skin", "Leaf"):      # a prop has the colour that was asked for, not that colour times the texture
            tint = tint / mean(name)
            if tint.max() > 1:
                tint, flags = np.minimum(1, tint / 4), flags | LIFT
        v["c"][:, :3] = np.where(lp[:, None], 255, np.round(tint * 255))
        if hasattr(g, "dye"):                                    # sculpted: a second and third tone run softly into the first
            v["c"][:, :3] = np.round(np.clip(tint * g.dye(co), 0, 1) * 255)
        v["c"][:, 3] = 255
        v["l"][:, 0] = np.where(lp, LAYERS[cap], LAYERS[name])
        v["l"][:, 1] = np.where(lp, 0, flags) + (USED if NOW[1] and name not in CLEAN and not flags & 2 and not hasattr(g, "puff") else 0)
        v["l"][:, 2] = getattr(g, "slot", 0)
        if IDS is not None:
            L = IDS.setdefault(NOW[0], [])
            if g.mat not in L:
                L.append(g.mat)
            v["l"][:, 3] = min(255, L.index(g.mat))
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


def planes_of(geos, size, seed=1):
    """Slightly tilted cutting planes about `size` metres apart."""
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
    return planes


def fracture(geos, planes):
    """Break the solids along the planes -> {cell: [Geo]}."""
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
                for f in KEEP:
                    if hasattr(g, f):
                        setattr(q, f, getattr(g, f))
                cells.setdefault(tuple(k), []).append(q)
    return cells


def lod(geos, min_size, ratio):
    out = []
    for g in geos:
        if getattr(g, "near", False):                            # loose straws: only a shimmer from further away
            continue
        a, b = g.bounds()
        if (b - a).max() < min_size and not getattr(g, "keep", False):
            continue
        q = geo.Geo(g.bm.copy(), g.mat, None, True)
        for f in KEEP:
            if hasattr(g, f):
                setattr(q, f, getattr(g, f))
        if getattr(g, "far", None) == "box":                     # wall with openings -> plain slab
            q = geo.box(*(b - a), 0, 1, g.mat).move(*((a + b) / 2))
        elif getattr(g, "far", None) == "pane":                  # window -> plate that stands out of that slab
            ax, c = int(np.argmin(b - a)), (a + b) / 2
            for v in q.bm.verts:
                v.co[ax] = c[ax] + (.16 if v.co[ax] > c[ax] else -.16)
        if not hasattr(g, "puff"):
            decimate(q.bm, ratio, not hasattr(g, "field"))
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


def roofs(geos):
    """Sloping roofs have no walking collision; for the camera and for shots they are a staircase of boxes."""
    out = []
    for g in geos:
        a, b = g.bounds()
        if g.col or hasattr(g, "puff") or np.sort(b - a)[1] < 1.2:
            continue
        best = None
        for ax in (0, 1):
            q, n = [], 5
            for i in range(n):
                lo, hi = Vector(a), Vector(a)
                lo[ax], hi[ax] = a[ax] + (b[ax] - a[ax]) * i / n, a[ax] + (b[ax] - a[ax]) * (i + 1) / n
                no = Vector(np.eye(3)[ax])
                m = side(g.bm, lo, no, True)
                k = side(m, hi, no, False)
                P = np.array([v.co for v in k.verts])
                m.free()
                k.free()
                if len(P):
                    q.append((P.min(0), P.max(0)))
            t = sum(v[2] - u[2] for u, v in q)
            if best is None or t < best[0]:
                best = (t, q)
        out += [[round(float(v), 2) for v in (u[0], u[2], -w[1], w[0], w[2], -u[1])] for u, w in best[1]]
    return out


def cell_centre(geos):
    q = np.array([g.bounds() for g in geos])
    a, b = q[:, 0].min(0), q[:, 1].max(0)
    return (a + b) / 2


class Pack:
    """shard = (k, n): build only every n-th model. ns = namespace of the caller, so that base and ultra versions can be switched."""
    def __init__(s, ns, hd=False, shard=(0, 1), only=()):
        s.ns, s.hd, s.shard, s.only, s.k, s.out = ns, hd, shard, only, -1, []
        s.v, s.i, s.nv, s.ni = [], [], 0, 0

    def _clear(s, geos, all_=False):
        """Glass that can be looked through is a mesh of its own (drawn last): cases and doors indoors, everything of a prop."""
        q = [g for g in geos if g.mat.startswith("Glass") and g.mat[-1] != "*" and (all_ or getattr(g, "inside", False))]
        return q, [g for g in geos if g not in q]

    def _put(s, geos, bvh, reach):
        return s._arr(*soup(geos, bvh, reach))

    def _arr(s, V, I):
        r = [s.nv, len(V), s.ni, len(I)]
        s.v.append(V)
        s.i.append(I)
        s.nv += len(V)
        s.ni += len(I)
        return r

    def _make(s, name, geos, hd):
        """geos may be a function: then it is built with the same dice every time."""
        if callable(geos):
            ultra.install(s.ns, hd)
            s.ns["R"] = np.random.default_rng(sum(map(ord, name)))
            ultra.RH = np.random.default_rng(len(name))
            interiors.ROOMS.clear()
            interiors.KEEP.clear()
            housekit.begin()
            geos = geos()
        return flat(geos)

    def add(s, name, geos, kind="prop", chunk=None, l1=(.7, .5), l2=(1.9, .25), lods=None, reach=4.0, **meta):
        s.k += 1
        if s.k % s.shard[1] != s.shard[0] or (s.only and name not in s.only):
            return
        geos0 = s._make(name, geos, False)
        rooms = [[round(x, 2), round(z, 2), round(-y, 2)] for x, y, z, _ in interiors.ROOMS]
        doors = [g.row() for g in geos0 if isinstance(g, Door)]
        slots, geos0 = [g for g in geos0 if isinstance(g, dress.Slot)], [g for g in geos0 if not isinstance(g, (dress.Slot, Door))]
        if not s.hd:
            slots += dress.dress(name, geos0 + slots, interiors.ROOMS or ([(0, 0, .2, None)] if name == "market" else []))
        s.v, s.i, s.nv, s.ni = [], [], 0, 0
        things.EXACT, things.AIR = s.ns["PART"] in ("things", "houses", "arms") or name in things.OLD or name in hens.NAMES, s.ns["PART"] == "arms"
        NOW[:] = name, name not in FRESH and (s.ns["PART"] in ("things", "arms") or name in things.OLD or name in AGED or (name[0] == "h" and name[1:].isdigit() and int(name[1:]) <= 40))
        planes = planes_of([g for g in geos0 if not getattr(g, "inside", False)], chunk, len(name)) if chunk else None
        e = s._ultra(name, geos0, [g for g in s._make(name, geos, True) if not isinstance(g, (dress.Slot, Door))], planes, reach) if s.hd else s._base(name, geos0, kind, planes, l1, l2, lods, reach, meta)
        if rooms and not s.hd:
            e["rooms"] = rooms
        if slots and not s.hd:                                     # props that stand in here: their own meshes, their own boxes
            e["slots"], e["col"] = [g.row() for g in slots], e["col"] + boxes(slots)
        if doors and not s.hd:
            e["doors"] = doors
        if s.hd:
            for g in geos0:
                if g.bm.is_valid:
                    g.bm.free()
        s.out.append((s.k, name, e, np.concatenate(s.v), np.concatenate(s.i)))
        print(f"{name:16s} tris {[r[3] // 3 for r in e['lod']]} inside {e.get('in', [0] * 4)[3] // 3} slots {len(e.get('slots', []))} boxes {len(e.get('col', []))} chunks {len(e.get('chunks', []))} {e.get('size', '')}", flush=True)

    def _base(s, name, geos, kind, planes, l1, l2, lods, reach, meta):
        whole, (pane, geos) = geos, s._clear(geos, s.ns["PART"] == "things" or name in things.OLD or name in hens.NAMES) if kind != "vehicle" and kind != "glass" else ([], geos)
        shell_ = [g for g in whole if not getattr(g, "inside", False)]           # closed doors included: for the far levels
        inner, geos = [g for g in geos if getattr(g, "inside", False)], [g for g in geos if not getattr(g, "ghost", False)]
        B = np.array([g.bounds() for g in shell_ if not getattr(g, "trim", False)])      # trim (air conditioners) does not count: the size lays out the town, and saved games depend on it
        lo, hi = B[:, 0].min(0), B[:, 1].max(0)
        bvh = tree_of(geos)
        lods = [flat(x) for x in lods()] if callable(lods) else lods
        lv = [[g for g in geos if g not in inner] if inner else geos, *(lods if lods else [lod(shell_, *l1), lod(shell_, *l2)])]
        if kind in ("building", "temple", "ruin"):                # seen from several hundred metres: only what makes the outline
            m = min(1.3, .09 * float(max(hi - lo)))
            big = [g for g in shell_ if np.sort(np.subtract(*g.bounds()[::-1]))[1] > m]
            q, tri = lod(big or shell_, 0, .12), lambda G: sum(len(f.verts) - 2 for g in flat(G) for f in g.bm.faces)
            if tri(q) < .8 * tri(lv[2]):
                lv.append(q)
        e = {"kind": kind, "size": [round(float(x), 3) for x in (hi - lo)], "min": [round(float(x), 3) for x in (lo[0], lo[2], -hi[1])],
             "max": [round(float(x), 3) for x in (hi[0], hi[2], -lo[1])], "lod": [s._put(flat(g), bvh if i == 0 or not lods else tree_of(flat(g)), reach) for i, g in enumerate(lv)], **meta}
        if kind in ("building", "temple", "ruin"):
            e["col"] = boxes(geos + pane)
            if kind != "ruin":
                e["top"] = roofs([g for g in geos if g not in inner])
        if pane:
            e["pane"] = s._put(pane, None, reach)
        if inner:
            e["in"] = s._put(inner, bvh, reach)
        if planes is not None:
            cells = fracture(geos, planes)
            e["chunks"] = []
            for k in sorted(cells):
                q = np.array([g.bounds() for g in cells[k]])
                a, b = q[:, 0].min(0), q[:, 1].max(0)
                r = s._put(cells[k], None, reach)
                e["chunks"].append([*r, *(round(float(x), 2) for x in (a[0], a[2], -b[1], b[0], b[2], -a[1]))])
        return e

    def _ultra(s, name, base, geos, planes, reach):
        """One vertex block; the index list is sorted by fracture chunk (same numbering as the base model), so the whole model
        and every broken state are ranges of the same data. Big faces are really cut, fine relief is shared out by triangle."""
        base, geos = ([g for g in s._clear(q, s.ns["PART"] == "things" or name in things.OLD or name in hens.NAMES)[1] if not getattr(g, "ghost", False)] for q in (base, geos))
        bvh = tree_of(geos)
        if planes is None:
            return {"lod": [s._put(geos, bvh, reach)]}
        def cut(gs):                                             # one part at a time: thousands of open meshes do not fit in memory
            for g in gs:
                cells = fracture([g], planes)
                g.bm.free()
                yield cells
                for q in cells.values():
                    for x in q:
                        x.bm.free()
        ref = {k for c in cut(base) for k in c}
        keys = sorted(ref)
        near = lambda k: keys.index(k) if k in ref else int(np.argmin(((np.array(k) - keys) ** 2).sum(1)))  # noqa: E731
        V, I, C, n = [], [], [], 0
        coarse, fine = [g for g in geos if not getattr(g, "fine", False)], [g for g in geos if getattr(g, "fine", False)]
        for cells in cut(coarse):
            for k, q in cells.items():
                v, i = soup(q, bvh, reach)
                V.append(v)
                I.append(i + n)
                C.append(np.full(len(i) // 3, near(k)))
                n += len(v)
        if fine:
            v, i = soup(fine, bvh, reach)
            p = np.stack([v["p"][:, 0], -v["p"][:, 2], v["p"][:, 1]], 1)[i].reshape(-1, 3, 3).mean(1)
            cell = np.zeros((len(p), 3), int)
            for ax, co, no in planes:
                cell[:, ax] += (p - np.array(co)) @ np.array(no) > 0
            u, inv = np.unique(cell, axis=0, return_inverse=True)
            V.append(v)
            I.append(i + n)
            C.append(np.array([near(tuple(int(x) for x in q)) for q in u])[inv.ravel()])
        V, I, C = np.concatenate(V), np.concatenate(I).reshape(-1, 3), np.concatenate(C)
        for g in fine:
            g.bm.free()
        o = np.argsort(C, kind="stable")
        r = s._arr(V, I[o].ravel().astype(np.uint32))
        cnt = np.bincount(C, minlength=len(keys))
        st = np.concatenate([[0], np.cumsum(cnt)])
        return {"lod": [r], "chunks": [[0, len(V), int(st[k]) * 3, int(cnt[k]) * 3] for k in range(len(keys))]}


def run(part, fn, ns, argv):
    """Build a part on 4 processes and save it (--ultra: u_ prefix)."""
    import pickle
    import subprocess
    hd, only = "--ultra" in argv, [a for a in argv if a[0] != "-"]
    paths.WORK.mkdir(exist_ok=True)
    tmp = lambda k: paths.WORK / f"_{'u_' if hd else ''}{part}_{k}.pkl"  # noqa: E731
    sh = [a for a in argv if a.startswith("--shard=")]
    if sh:
        k = int(sh[0][8:])
        P = Pack(ns, hd, (k, 4), only)
        ultra.install(ns, hd)
        fn(P)
        tmp(k).write_bytes(pickle.dumps(P.out))
        if IDS is not None:
            (paths.WORK / f"ids_{part}_{k}.json").write_text(json.dumps(IDS))
        return
    bad = 0
    for ks in ((0, 1), (2, 3)) if hd else (range(4),):               # the ultra models need several GB each
        bad += sum(p.wait() != 0 for p in [subprocess.Popen([sys.executable, *sys.argv, f"--shard={k}"]) for k in ks])
    if bad:
        sys.exit(f"{part}: a build process failed")
    res = sorted((x for k in range(4) for x in pickle.loads(tmp(k).read_bytes())), key=lambda x: x[0])
    for k in range(4):
        tmp(k).unlink()
    V, I, M, nv, ni = [], [], {}, 0, 0
    for _, name, e, v, i in res:
        for r in e["lod"] + e.get("chunks", []) + [e[k] for k in ("in", "pane") if k in e]:
            r[0] += nv
            r[2] += ni
        M[name] = e
        V.append(v)
        I.append(i)
        nv += len(v)
        ni += len(i)
    stem = ("../../build/" if IDS is not None else "") + ("u_" if hd else "") + part + ("_ids" if IDS is not None else "_try" if only else "")
    V, I = np.concatenate(V), np.concatenate(I)
    paths.squeeze(f"{stem}.pack", V.tobytes() + I.tobytes())
    (paths.OUT / f"{stem}.json").write_text(json.dumps({"vertices": len(V), "indices": len(I), "models": M}, separators=(",", ":")))
    print(stem, len(V), "vertices", ni // 3, "triangles", round((V.nbytes + I.nbytes) / 1e6, 1), "MB,", round((paths.OUT / f"{stem}.pack").stat().st_size / 1e6, 1), "MB packed")
