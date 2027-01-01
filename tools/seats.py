"""Where people can sit and lie in the buildings: chairs, sofas, benches and beds that are part of the furniture mesh.
Builds the base geometry again with the same dice, finds those pieces in it and writes public/assets/seats.json:
{model: [[kind, x, y, z, yaw, width, height], ...]} in the axes of the game, y = floor under the piece, yaw = the way a sitter faces.
Eateries: `dining` is a table with a stool at each end, `stove` the kitchen; both face the side where the cook stands, see eat.js.
In a bed the head lies at the end behind (-yaw). Props that stand on their own (stools, rattan chairs) are in `slots` already.
python tools/seats.py            after every change of furniture in interiors.py, housekit.py, houses.py or make_world.py"""
import json
import math
import sys
sys.argv[1:] = ["buildings"]
import make_world as W  # noqa: E402
import housekit  # noqa: E402
import interiors as it  # noqa: E402
import paths  # noqa: E402
from pack import Pack, flat  # noqa: E402

KINDS = {"chair": (it, 1, .42), "sofa": (it, 1, .08), "pew": (it, 1, .4), "bed": (it, 3, .12), "lounge": (housekit, 2, .12), "dining": (it, 1, .7), "stove": (it, 7, 0)}      # which part is the back (or the headboard); underside of the first part


def mark(kind, mod, back, low):
    f = getattr(mod, kind)

    def g(*a, **k):
        o = flat(f(*a, **k))
        o[0].spot = (kind, o[back], low, o[1] if kind in ("bed", "lounge") else o[0])
        return o
    setattr(mod, kind, g)
    for m in (W, W.houses, housekit, it):
        if getattr(m, kind, None) is f:
            setattr(m, kind, g)


class Look(Pack):
    def add(s, name, geos, kind="prop", *a, **k):
        if kind != "building" and kind != "temple":
            return
        for g in s._make(name, geos, False):
            q = getattr(g, "spot", None)
            if not q:
                continue
            what, back, low, seat = q
            c, b, top = sum(g.bounds()) / 2, sum(back.bounds()) / 2, seat.bounds()[1][2]
            a = math.atan2(c[1] - b[1], c[0] - b[0])                  # from the back to the front, Z up
            lo, hi = g.bounds()
            across = abs((hi - lo)[0] * math.sin(a)) + abs((hi - lo)[1] * math.cos(a)) if abs(math.sin(2 * a)) < .1 else max((hi - lo)[:2])
            if what == "chair":
                across = .42
            z = g.bounds()[0][2] - low
            s.out.append((name, [what, *(round(float(x), 3) for x in (c[0], z, -c[1], math.atan2(math.cos(a), -math.sin(a)), across, top - z))]))


if __name__ == "__main__":
    for k, m in KINDS.items():
        mark(k, *m)
    P, out = Look(vars(W)), {}
    for part, f in (("buildings", W.buildings), ("houses", W.houses.add), ("farm", W.farm)):
        W.PART = part
        f(P)
    for name, row in P.out:
        out.setdefault(name, []).append(row)
    (paths.OUT / "seats.json").write_text(json.dumps(out, separators=(",", ":")))
    print(len(P.out), "places in", len(out), "models", {k: sum(r[1][0] == k for r in P.out) for k in KINDS})
