"""Scans painted and cast ornament in the reference pictures into outlines: unrolls the surface it sits on, separates the colour,
follows the edges. Result: tools/data/art.json {ornament: {"hi"|"lo": [[outline, hole, ...], ...]}}, coordinates in metres on the unrolled
surface (x along, y up). python tools/trace_art.py FOLDER_WITH_CUT_OUT_REFERENCES [preview.png]"""
import json
import math
import sys
from pathlib import Path
import cv2
import numpy as np

REF = Path(sys.argv[1])


def load(n):
    r = cv2.imread(str(REF / f"{n}.png"), -1)
    a = r[..., 3:] / 255.
    return (r[..., :3] * a + 235 * (1 - a)).astype(np.float32)


def sample(im, X, Y):
    return cv2.remap(im, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def grid(x0, x1, y0, y1, s):
    """Unrolled surface, s samples per metre, top row = y1."""
    return np.meshgrid(np.arange(x0, x1, 1 / s), np.arange(y1, y0, -1 / s))


def barrel(im, cx, hw, R, ybot, pitch, box, s):
    """Front of a round vessel: cx, hw = axis and half width in pixels, R = radius in metres, ybot = pixel row of height 0 on the axis side."""
    X, Y = grid(*box, s)
    a, px = X / R, hw / R
    return sample(im, cx + hw * np.sin(a), ybot - Y * px * math.cos(pitch) + hw * math.sin(pitch) * np.cos(a))


def plane(im, src, dst, box, s):
    """Flat surface from four pixel points and the same points in metres."""
    H = cv2.getPerspectiveTransform(np.float32(dst), np.float32(src))
    X, Y = grid(*box, s)
    q = np.stack([X, Y, np.ones_like(X)], -1) @ H.T
    return sample(im, q[..., 0] / q[..., 2], q[..., 1] / q[..., 2])


def outlines(m, box, s, eps, least):
    """Edges of a soft mask (0.5 = edge): [[outline, holes...], ...]"""
    m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), s * .0012 if s > 900 else 1.6)
    c, h = cv2.findContours((m > .5).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    fix = lambda q: [[round(box[0] + float(x) / s, 4), round(box[3] - float(y) / s, 4)] for x, y in q[:, 0]]  # noqa: E731
    out = []
    for i, q in enumerate(c):
        if h[0][i][3] >= 0 or cv2.contourArea(q) < least * s * s:
            continue
        p = cv2.approxPolyDP(q, eps * s, True)
        if len(p) < 3:
            continue
        o, j = [fix(p)], h[0][i][2]
        while j >= 0:
            k = cv2.approxPolyDP(c[j], eps * s, True)
            if len(k) > 2 and cv2.contourArea(c[j]) > least * s * s * .6:
                o.append(fix(k))
            j = h[0][j][0]
        out.append(o)
    return out


def local(im, size, bias):
    """Light lines on a dark ground, whatever the lighting does."""
    g = im @ np.float32([.1, .45, .45])
    return (g > cv2.GaussianBlur(g, (0, 0), size) + bias).astype(np.float32)


def main():
    art, show = {}, []

    def keep(name, im, m, box, s, hi, lo):
        art[name] = {"hi": outlines(m, box, s, *hi), "lo": outlines(m, box, s, *lo)}
        v = np.full((*m.shape, 3), 40, np.uint8)
        for o in art[name]["hi"]:
            cv2.fillPoly(v, [np.int32([[(x - box[0]) * s, (box[3] - y) * s] for x, y in q]) for q in o], (60, 190, 250))
        show.append(np.hstack([np.clip(im, 0, 255).astype(np.uint8), v]))
        print(name, {k: (len(q), sum(len(p) for o in q for p in o)) for k, q in art[name].items()})

    im = load("dragonjar")
    box, s = (-.45, .45, .235, .69), 1400
    q = barrel(im, 115.5, 108, .39, 222, math.radians(17), box, s)
    hsv = cv2.cvtColor(np.clip(q, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
    keep("dragon", q, ((hsv[..., 2] - 128) + .22 * (hsv[..., 0] - cv2.GaussianBlur(hsv[..., 0], (0, 0), 60)) > 32).astype(np.float32), box, s, (.0011, .00002), (.0032, .0002))

    im = load("manhole")
    box, s = (-.285, .285, -.285, .285), 1500
    k = 267 / 620
    q = plane(im, [(312 * k, 47 * k), (535 * k, 216 * k), (305 * k, 415 * k), (80 * k, 216 * k)], [(0, .31), (.31, 0), (0, -.31), (-.31, 0)], box, s)
    X, Y = grid(*box, s)
    m = local(q, 22, 2) * (np.hypot(X, Y)[:q.shape[0], :q.shape[1]] < .272)
    keep("lotuslid", q, m, box, s, (.0011, .00003), (.003, .0002))

    im = load("ricecooker")
    k, box, s = 245 / 620, (-.118, -.012, .066, .158), 4000
    q = barrel(im, 335 * k, 246 * k, .138, 524 * k - 1, math.radians(14), box, s)
    b, g, r = (q[..., i] for i in range(3))
    keep("hibiscus", q, (r - .5 * (g + b) > 46).astype(np.float32), box, s, (.0004, 4e-6), (.0012, 2e-5))
    keep("hibiscus_leaf", q, (g - .5 * (r + b) > 9).astype(np.float32), box, s, (.0004, 4e-6), (.0012, 2e-5))

    im = load("waterfilter")
    k, box, s = 257 / 620, (-.145, .135, .172, .325), 2400
    q = barrel(im, 225 * k, 180 * k, .138, 596 * k, math.radians(8), box, s)
    keep("waterlily", q, (q[..., 2] > 112).astype(np.float32), box, s, (.0006, 8e-6), (.0018, 5e-5))

    im = load("rabbit")
    k, box, s = 245 / 620, (-.035, .31, .1, .275), 1800
    P = [(190, 480), (540, 400), (540, 250), (190, 305)]
    q = plane(im, [(x * k, y * k) for x, y in P], [(0, .09), (.37, .09), (.37, .255), (0, .265)], box, s)
    b, g, r = (q[..., i] for i in range(3))
    keep("rabbit_flower", q, (r - .5 * (g + b) > 72).astype(np.float32), box, s, (.0007, 1e-5), (.002, 6e-5))
    keep("rabbit_leaf", q, ((g - r > -6) & (g + r + b < 330)).astype(np.float32), box, s, (.0007, 2e-5), (.002, 6e-5))

    im = load("spirithouse")
    k, box, s = 262 / 620, (-.075, .075, 0, .32), 1800
    q = plane(im, [(x * k, y * k) for x, y in ((186, 482), (250, 482), (244, 308), (186, 308))], [(-.075, 0), (.075, 0), (.075, .32), (-.075, .32)], box, s)
    b, g, r = (q[..., i] for i in range(3))
    keep("gold_leaf", q, (r - b > 84).astype(np.float32), box, s, (.001, 3e-5), (.003, 1.5e-4))

    im = load("iceshaver")
    k, box, s = 261 / 620, (-.05, .05, -.05, .05), 3600
    q = plane(im, [(x * k, y * k) for x, y in ((181, 131), (230, 79), (282, 129), (230, 183))], [(-.05, 0), (0, .05), (.05, 0), (0, -.05)], box, s)
    b, g, r = (q[..., i] for i in range(3))
    X, Y = grid(*box, s)
    keep("ice_red", q, ((r - .5 * (g + b) > 95) & (np.hypot(X, Y) < .043)).astype(np.float32), box, s, (.0006, 6e-6), (.0015, 3e-5))
    keep("ice_blue", q, (b - r > 30).astype(np.float32), box, s, (.0006, 6e-6), (.0015, 3e-5))

    (Path(__file__).parent / "data/art.json").write_text(json.dumps(art, separators=(",", ":")))
    if len(sys.argv) > 2:
        H = 360
        t = [cv2.resize(v, (int(v.shape[1] * H / v.shape[0]), H), interpolation=cv2.INTER_AREA) for v in show]
        W, rows, row = 1900, [], []
        for v in t + [None]:
            if v is None or sum(x.shape[1] for x in row) + v.shape[1] > W:
                r = np.hstack(row)
                rows.append(np.hstack([r, np.zeros((H, W - r.shape[1], 3), np.uint8)]))
                row = []
            if v is not None:
                row.append(v)
        cv2.imwrite(sys.argv[2], np.vstack(rows))


main()
